# Passage d'une vidéo YouTube (IE-218) — plan de réalisation

> **Pour l'exécutant :** SOUS-SKILL REQUIS : superpowers:subagent-driven-development ou superpowers:executing-plans, tâche par tâche. Les étapes se cochent (`- [ ]`).

**But :** ne récupérer d'une vidéo YouTube que la partie entre deux temps, sans réencodage.

**Architecture :** `core/youtube.py` lit les temps, construit la commande (`--download-sections`) et arrête tout l'arbre de processus. Un nouveau module, `core/passage.py`, recale les sous-titres et les intègre au fichier produit. `YouTubeScreen` gagne un champ Fin.

**Pile :** Python 3.11+, Textual, yt-dlp, ffmpeg / ffprobe.

**Conception :** `conception_passage_youtube_2026-12-19.md`

## Contraintes générales

- Travail dans `D:\_Claude\IRIS_Encode` seulement ; ne jamais lire `config.toml`.
- Fins de ligne CRLF préservées (`.po` et `.pot` en LF ; `CHANGELOG.md` est mixte).
- Variables de deux lettres au minimum dans le code neuf.
- Tout texte affiché passe par `_()` / `N_()`, source en anglais US, traduction dans le `.po`, puis `python outils/i18n.py tout`.
- Chaque nouveau test échoue d'abord sur le comportement, pas sur un import : poser la signature avec un corps neutre avant de le lancer.
- Une seule version pour l'ensemble : `0.9.3.40`. Pas de commit sans accord de l'utilisateur ; un seul commit proposé à la fin.

## Points à surveiller

1. `nan` ou `inf` saisi comme temps (`float` les accepte) : refusé, pas transmis à yt-dlp → tâche 1.
2. Même passage téléchargé deux fois : le fichier est refait, pas doté de sous-titres en double → tâche 2 (`--force-overwrites`).
3. Fin changée après la lecture de la page : c'est la valeur affichée qui sert → tâche 4.
4. Réplique à cheval sur une borne : rognée, pas perdue → tâche 3.
5. `Échap` pendant l'intégration des sous-titres : aucun fichier laissé, aucun retour à l'accueil → tâche 4.

---

### Tâche 1 : lire les temps

**Fichiers :** modifier `core/youtube.py` ; tester dans `tests/test_youtube_passage.py` (créer).

**Produit :**
- `lire_adresse(texte: str) -> tuple[str, float | None] | None` : (identifiant, temps en secondes) ; `None` si ce n'est pas une adresse de vidéo YouTube.
- `@dataclass(frozen=True) class Passage: debut: float; fin: float`, avec la propriété `longueur`.
- `lire_passage(url: str, fin: str, video: Video) -> Passage | None` : `None` si `fin` est vide ; lève `ErreurAffichable` sur un refus.

- [ ] **Étape 1 : tests**

```python
@pytest.mark.parametrize("texte, attendu", [
    ("https://www.youtube.com/watch?v=abc123&t=93s", ("abc123", 93.0)),
    ("https://youtu.be/abc123?si=xx&t=93", ("abc123", 93.0)),
    ("https://www.youtube.com/watch?t=1m33s&v=abc123", ("abc123", 93.0)),
    ("https://youtu.be/abc123?t=1h2m3s", ("abc123", 3723.0)),
    ("https://www.youtube.com/embed/abc123?start=93", ("abc123", 93.0)),
    ("https://www.youtube.com/shorts/abc123", ("abc123", None)),
    ("https://youtu.be/abc123#t=93", ("abc123", 93.0)),
    ("1:43", None), ("https://example.com/watch?v=abc123&t=3", None)])
def test_lire_adresse(texte, attendu):
    assert youtube.lire_adresse(texte) == attendu

@pytest.mark.parametrize("url, fin, attendu", [
    (URL + "&t=93", "https://youtu.be/abc123?t=103", (93, 103)),
    (URL + "&t=93", "1:43", (93, 103)),
    (URL, "1:43", (0, 103))])
def test_passage(url, fin, attendu):
    pa = youtube.lire_passage(url, fin, VIDEO)
    assert (pa.debut, pa.fin) == attendu

def test_fin_vide_la_video_entiere():
    assert youtube.lire_passage(URL + "&t=93", "  ", VIDEO) is None

@pytest.mark.parametrize("fin", ["abc", "nan", "inf", "-5", "1:33", "0:10",
    "2:00:00", "https://youtu.be/abc123", "https://youtu.be/autre?t=103"])
def test_fin_refusee(fin):
    with pytest.raises(ErreurAffichable):
        youtube.lire_passage(URL + "&t=93", fin, VIDEO)
```
`VIDEO` : durée 5400 s, `ident="abc123"` ; `URL = "https://www.youtube.com/watch?v=abc123"`.

- [ ] **Étape 2 :** lancer `python -m pytest tests/test_youtube_passage.py -q` ; échec attendu sur les valeurs.
- [ ] **Étape 3 :** réaliser avec `urllib.parse`. Le temps saisi passe par `core.sync.lire_timecode`, suivi de `math.isfinite`. L'identifiant se compare à `video.ident`. Durée inconnue : pas de contrôle de fin de vidéo. Messages :
  - `N_("End time not understood: {text}")`
  - `N_("The end address has no time in it.")`
  - `N_("The end address is for another video.")`
  - `N_("The end must come after the start ({start}).")`
  - `N_("The end is past the end of the video ({duration}).")`
- [ ] **Étape 4 :** relancer ; tout passe.

### Tâche 2 : commande du passage, arrêt complet

**Fichiers :** modifier `core/youtube.py` ; tester dans `tests/test_youtube_passage.py`.

**Produit :** `commande(..., dossier: Path, passage: Passage | None = None) -> list[str]` ; `nom_passage(passage: Passage) -> str`, qui rend `"1m33s-1m43s"` (heures : `1h02m03s`).

- [ ] **Étape 1 : tests**

```python
def test_commande_d_un_passage(tmp_path):
    cmd = youtube.commande(Y, D, "ff", VIDEO, 1080, SUBS, tmp_path,
                           youtube.Passage(93.0, 103.0))
    assert cmd[cmd.index("--download-sections") + 1] == "*93.0-103.0"
    assert cmd[cmd.index("-o") + 1] == "%(title)s [%(id)s] [1m33s-1m43s].%(ext)s"
    assert "--force-overwrites" in cmd and "--write-subs" in cmd
    assert "--embed-subs" not in cmd and "--force-keyframes-at-cuts" not in cmd

def test_sans_passage_la_commande_ne_change_pas(tmp_path):
    cmd = youtube.commande(Y, D, "ff", VIDEO, 1080, SUBS, tmp_path)
    assert "--embed-subs" in cmd and "--download-sections" not in cmd

def test_annuler_arrete_aussi_les_enfants(tmp_path):
    # Faux yt-dlp : lance un enfant Python qui hérite du tube, écrit son PID
    # dans un fichier et dort 30 s ; puis « IRIS-PROGRES 10.0% » et dort.
    # Annuler à la première progression.
    assert produit is None
    assert duree < 10
    assert not enfant_vivant
```

- [ ] **Étape 2 :** lancer ; les trois comportements neufs échouent (le dernier dure alors 30 s : le tube reste ouvert).
- [ ] **Étape 3 :** réaliser. Une méthode privée `Telechargement._tuer()` remplace les trois `kill()` : sous Windows, `taskkill /T /F /PID <pid>` puis `kill()` en repli ; ailleurs, `kill()` seul. Après l'arrêt, `_nettoyer` réessaie pendant 2 s au plus un fichier encore verrouillé.
- [ ] **Étape 4 :** lancer en parallèle `tests/test_youtube_passage.py`, `tests/test_youtube.py` et `tests/test_youtube_chaine.py` ; tout passe.

### Tâche 3 : sous-titres du passage

**Fichiers :** créer `core/passage.py` ; modifier `core/sous_titres.py` (ajout seulement) ; tester dans `tests/test_passage_sous_titres.py` (créer).

**Consomme :** `Passage`, `SousTitre`, `sous_titres._repliques`, `sous_titres._horodatage`.

**Produit :**
- `sous_titres.couper_srt(texte: str, debut: float, fin: float, ecart: float) -> str` : SRT renuméroté, `""` si rien ne reste.
- `passage.ecart_image_son(fichier: Path, ffprobe: str) -> float`
- `passage.integrer_sous_titres(fichier: Path, choisis: list[SousTitre], passage: Passage, ffmpeg: str, ffprobe: str) -> None`

- [ ] **Étape 1 : tests**

```python
def test_couper_recale_et_rogne():
    # Répliques : 80-90, 92-95, 100-110, 120-125 ; passage 93-103, écart 1,663.
    # Reste, dans le fichier : 1,663-3,663 et 8,663-11,663.
    assert temps(couper_srt(TEXTE, 93, 103, 1.663)) == [
        ("00:00:01,663", "00:00:03,663"), ("00:00:08,663", "00:00:11,663")]

def test_replique_vide_ou_hors_passage_ecartee():
    # YouTube intercale des répliques d'une espace pendant 10 ms.
    assert couper_srt(VIDES, 93, 103, 0) == ""

def test_integration_reelle(tmp_path):
    # ffmpeg réel (tests/outils_reels.py) : MKV de 11,7 s, son décalé de 1,663 s,
    # plus « <nom>.fr.srt » de 60 min à côté.
    assert abs(ecart_image_son(mkv, ffprobe) - 1.663) < 0.03
    integrer_sous_titres(mkv, [FR], Passage(93, 103), ffmpeg, ffprobe)
    assert codecs(mkv) == [*codecs_avant, "subrip"]
    assert langue_sous_titre(mkv) == "fre"
    assert duree(mkv) < 12.5
    assert not list(tmp_path.glob("*.srt"))
```

- [ ] **Étape 2 :** lancer ; échec attendu sur les valeurs.
- [ ] **Étape 3 :** réaliser.
  - Écart : `pts_time` du premier paquet de `a:0` moins celui de `v:0`, jamais négatif.
  - yt-dlp pose les SRT sous `<nom du mkv>.<clé>.srt`. Copie de tous les flux vers `<nom>.tmp.mkv`, puis `os.replace`.
  - Langue : `muxer.guess_language(Path(f"x.{langue}.srt"))`, à défaut le code de YouTube. Titre de piste : `SousTitre.nom`.
  - SRT demandé mais absent, ou échec de ffmpeg : `ErreurAffichable`. Le MKV d'origine est gardé ; SRT et fichier temporaire sont retirés dans tous les cas.
- [ ] **Étape 4 :** relancer ; tout passe.

### Tâche 4 : l'écran

**Fichiers :** modifier `tui/screens/youtube.py` ; tester dans `tests/test_youtube_passage_ecran.py` (créer) ; `locales/` ; `tests/test_youtube_ecran.py` seulement si son `query_one(Input)` devient ambigu (viser `#yt-url`).

**Consomme :** `lire_passage`, `commande(..., passage)`, `integrer_sous_titres`.

- [ ] **Étape 1 : tests** (sur le modèle de `_parcours`, `Telechargement.lancer` et `integrer_sous_titres` remplacés)

```python
def test_les_deux_adresses_donnent_le_passage():   # t=93, puis ?t=103
    assert "1:33" in ligne and "1:43" in ligne
    assert "*93.0-103.0" in commande
def test_fin_changee_apres_lecture():              # 1:43 devient 1:50
    assert "*93.0-110.0" in commande
def test_fin_refusee_rien_ne_part():
    assert commandes == [] and "start" in etat
def test_fin_vide_video_entiere():
    assert "--download-sections" not in commande
def test_echap_pendant_l_integration():
    assert not produit.exists() and coches == set()
```

- [ ] **Étape 2 :** lancer ; échec attendu.
- [ ] **Étape 3 :** réaliser.
  - Champ `#yt-fin`, libellé `_("End (optional): address or time")` ; ligne `#yt-passage`, `_("Section: {start} → {end} ({length})")`, recalculée à chaque `Input.Changed` une fois la page lue. Un refus s'affiche sur cette même ligne.
  - `↵` dans l'un ou l'autre champ lit la page de l'adresse ; si elle est déjà lue, il passe à la définition.
  - Note sous la ligne : `_("May start a few seconds early, without sound.")`.
  - Passage : `ProgressBar.update(total=None)` ; vidéo entière : `total=100`.
  - Après l'intégration, si `dl.annule` : retirer le produit et ne rien rendre. Si l'intégration échoue : la vidéo est rendue, avec une notification.
- [ ] **Étape 4 :** traduire dans le `.po`, puis `python outils/i18n.py tout`.
- [ ] **Étape 5 :** lancer en parallèle les tests YouTube, `tests/test_i18n.py`, `python tests/smoke_tui.py en` et `python tests/smoke_tui.py fr` ; tout passe.

### Tâche 5 : essai réel, documentation, version

- [ ] **Étape 1 :** sur `aqz-KE-bpKQ`, par le code d'IRIS et dans le scratchpad : passage 195 à 205 s avec `en-orig`, en 1080p puis en 2160p. Attendu : codecs d'origine, première réplique à `écart + 0,19 s` (± 0,05 s), durée inférieure à 16 s.
- [ ] **Étape 2 :** arrêt réel après 3 s d'un passage long. Attendu : ni `yt-dlp` ni `ffmpeg` de cet essai encore vivant, aucun morceau.
- [ ] **Étape 3 :** wiki : relevé dans `raw/`, sa page source, `yt-dlp.md` (faits *supposés* devenus *mesurés*), `questions-ouvertes.md`, `index.md`, `log.md`.
- [ ] **Étape 4 :** `version.py` 0.9.3.40, `CHANGELOG.md`, spec (§ 9.9, § 20, en-tête), `GUIDE` § 3.8 et `README` dans les deux langues.
- [ ] **Étape 5 :** suite complète `python -m pytest tests`, répartie en lots lancés en parallèle ; tout passe, hors échec connu du dépôt.
- [ ] **Étape 6 :** montrer le diff et demander l'accord pour le commit, puis pour la publication. Sans publication, la copie installée ne change pas.

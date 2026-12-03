# Conception — presets, choix au lancement et débits mesurés (IE-207 + IE-208) — 2026-11-29

**Statut** : à valider par l'utilisateur, puis plan d'implémentation.
Décisions sources : `conception_profils_2026-11-27.md` § 2 (liste cible, choix
de l'utilisateur du 2026-11-29), `rapport_conversion_h264_2026-11-29.md`,
`docs/determination-debit.fr.md` (débits mesurés). Ce document dit **comment**
les appliquer ; il ne rouvre pas les choix.

## 1. Ce qui change, en une page

| Aujourd'hui | Demain |
|---|---|
| 19 profils (12 livrés), chaque variante = un profil | **4 presets livrés** + profils personnels (Video Basic) |
| `basic` / `std` / `high` = trois profils | **niveau** choisi au lancement, porté par le preset |
| `delete_source` dans le profil | **suppression** choisie au lancement, pour la session |
| `upscale` dans le profil, 720p et SD | **agrandissement** choisi au lancement, **SD seulement**, ≈ 2 500k |
| Mode manuel = écrans libres | + **toutes les options du preset** réglables pour la session |
| 4K → 1080p au débit de la source (CAS 2) | `min(palier ; max(2 000k ; 0,85 × source))` |
| H.264 : palier au-dessus, 0,70 × s dessous, plancher 2 500k | `min(palier ; max(0,70 s ; min(0,85 s ; 4 250k)))`, plancher 3 000k, des deux côtés du palier |
| DV → SDR (tone mapping processeur) sur certains profils | DV → **HDR10** partout ; tone mapping sur carte graphique pour le `"sdr"` restant (lot final) |

## 2. Les presets livrés

`data/profiles.default.toml` est réécrit. Valeurs par niveau
(basic / standard / high) :

| Preset | 1080p | 4K | 4K source | 720p (H.264, mesuré) |
|---|---|---|---|---|
| **Série** | 2 000 / 2 500 / 3 500k | — | → 1080p | 1 500 / 2 000 / 2 500k |
| **Série 4K** | 2 000 / 2 500 / 3 500k | 4 000 / 6 000 / 8 000k | gardée | 1 500 / 2 000 / 2 500k |
| **Film 1080p** | 2 000 / 3 500 / 5 000k | — | → 1080p | 2 000 / 3 000 / 4 000k |
| **Film 4K HDR10** | 2 000 / 3 500 / 5 000k | 4 000 / 8 000 / 12 000k | gardée | 2 000 / 3 000 / 4 000k |

Communs aux quatre : preset d'encodage `medium` en basic et standard, `slow`
en high ; `dolby_vision = "hdr10"`, `hdr10_quality = "compat"` ;
`convert_h264 = true` ; `audio_aac_fallback = true` ; `ass_to_srt = true`.
Audio par type : séries AC3 448k / 7.1 640k ; films E-AC3 640k / 768k
(valeurs des profils actuels). `audio_languages`, `subtitle_languages` : ceux
des profils actuels (`fre`, `eng`).

**Video Basic** n'est pas livré : c'est le profil personnel de l'utilisateur,
écrit par la migration (§ 7). Un seul niveau : 1080p 2 000k, preset `fast`,
4K → 1080p, pas d'agrandissement, `convert_h264`, `dolby_vision = "hdr10"`,
**pistes recopiées telles quelles** (§ 5).

Le profil de secours codé en dur (`_PROFIL_DEFAUT`, `core/profiles.py:82`)
reste tel quel, `"sdr"` compris : il sert quand rien d'autre n'est lisible.

### Noms

« Série », « Série 4K », « Film 1080p », « Film 4K HDR10 », « Video Basic ».
L'identifiant d'un profil est la clé TOML ; elle sert d'étiquette (barre du
profil), de valeur `active_profile` dans `config.toml`, et de clé de
`RENOMMAGES_LIVRES`. **Vérifié le 2026-11-29** : `ID_PATTERN`
(`core/profiles.py:47`, `^[a-zA-Z0-9_-]{1,32}$`) refuse espace et accent. Le
repli s'applique donc : clé technique (`serie`, `serie_4k`, `film_1080p`,
`film_4k_hdr10`, `video_basic`) et une clé `nom` affichée. Plan :
`plan_presets_2026-11-29.md`.

## 3. Modèle : preset, niveaux, profil effectif

### Format

Le niveau est une sous-table du preset ; seules les clés qui changent avec le
niveau y figurent :

```toml
["Film 1080p"]
keep_4k = false
dolby_vision = "hdr10"
convert_h264 = true
# … audio, sous-titres

["Film 1080p".niveaux.basic]
bitrate_720p_kbps = 2000
bitrate_1080p_kbps = 2000
preset_encoder = "medium"

["Film 1080p".niveaux.standard]
bitrate_720p_kbps = 3000
bitrate_1080p_kbps = 3500
preset_encoder = "medium"

["Film 1080p".niveaux.high]
bitrate_720p_kbps = 4000
bitrate_1080p_kbps = 5000
preset_encoder = "slow"
```

Un profil sans `niveaux` (Video Basic, ou un ancien profil personnel) garde
ses clés à plat : le choix de niveau ne s'y applique pas et la barre l'affiche
« — ». `_CONTROLES` contrôle les clés de chaque niveau comme celles du profil.

### Réglages de session

Un objet de session, sur l'application, jamais écrit sur disque :

```python
@dataclass
class ReglagesSession:
    niveau: str = "standard"           # basic | standard | high
    agrandir: bool = False
    supprimer: bool = False
    surcharges: dict[str, Any] = field(default_factory=dict)  # mode manuel
```

Remis à zéro au lancement d'IRIS ; `surcharges` aussi quand on change de
preset (`F4`) — des réglages faits pour un preset n'ont pas de sens sur un
autre, et les garder en silence tromperait.

### Profil effectif

Une seule fonction, `core/profiles.py` :

```python
def profil_effectif(preset: Profile, reglages: ReglagesSession) -> Profile:
    """preset à plat ← niveau choisi ← choix de session ← surcharges du mode manuel."""
```

Elle rend un `Profile` ordinaire (même `id`, `data` fusionnées, `upscale` et
`delete_source` posés depuis la session). **`core/decision.py`, l'encodeur et
l'écran de lancement continuent de lire `profile.get(...)`** : le reste du code
ne sait rien des niveaux. Les appelants qui passent aujourd'hui
`app.profiles[app.active_profile_id]` à `decide` passent le profil effectif ;
un accesseur `app.profil_actif()` le centralise (relevé à faire dans le plan :
`tui/screens/browser.py`, `wizard.py`, `tracks.py`, `dryrun.py`, `run.py`).

## 4. Règles de débit (`core/decision.py`)

### 4K ramenée en 1080p

Aujourd'hui, CAS 2 : `target_bitrate = info.bitrate`. Demain, pour une source
4K réduite (`info.is_4k` et `bucket_h == 1080`) :

```python
cible = min(target_bps, max(2_000_000, int(info.bitrate * 0.85)))
```

Le CAS 1 (source au-dessus du palier + 10 %) ne change pas : il donne déjà le
palier, que la formule rend aussi. Constantes nommées
(`RATIO_REDUCTION_4K = 0.85`, `PLANCHER_REDUCTION_KBPS = 2000`), avec le
renvoi au document de débit.

### Conversion H.264 → HEVC

`cible_conversion_h264` devient la règle unique d'un H.264 avec
`convert_h264`, et passe **avant** le CAS 1 :

```python
def cible_h264(s):           # bps
    return max(0.70 * s, min(0.85 * s, 4_250_000))

# H.264, convert_h264, action ENCODE_HEVC, tranche ≥ 1080 :
if s >= plancher (3 000k) or s > palier × 1,10:
    cible = min(palier, cible_h264(s)) arrondie au k
else:
    gardé (suite des cas : CAS 2, CAS 3…)
```

- Une source sous le plancher mais au-dessus du palier + 10 % (palier basic
  2 000k, H.264 à 2 800k) est réencodée comme aujourd'hui : `min(2 000k ;
  0,85 × 2 800k)` = 2 000k.
- `h264_to_hevc_ratio` disparaît (trois paramètres au lieu d'un) : la clé est
  ignorée au chargement, retirée par la migration. `h264_min_kbps` reste, défaut
  3 000.
- La raison affichée dit le rapport appliqué (« H.264 4 000k → HEVC 3 400k
  (85 %) »).

### Agrandissement

- `decide_video` n'agrandit que si la session le demande **et** que la source
  est SD : `min(largeur, hauteur) ≤ 576`. Une 720p reste native, tranche 720p.
- Débit d'une SD agrandie : `bitrate_upscale_sd_kbps`, défaut **2 500**, au
  lieu du palier 1080p (`profile.bitrate_for_height(cible.palier)`).
- `upscale_passes` reste une clé de profil (réglable en mode manuel).

## 5. « Pistes recopiées telles quelles » (Video Basic)

Nouvelle clé booléenne `copier_pistes` (défaut `false`). Vraie :

- toutes les pistes audio et sous-titres gardées, **quelles que soient les
  langues** (`audio_languages`, `subtitle_languages` ignorés) ;
- chaque piste audio **recopiée** (`AudioAction.COPY`), DTS et pistes sans perte
  comprises ; aucune piste AAC de secours ;
- aucun sous-titre converti : ni ASS → SRT, ni OCR ; les PGS gardés même
  doublés ;
- le conteneur suit la règle actuelle : MKV dès qu'une piste ne tient pas en
  MP4.

Points d'entrée : `decide_codec_audio` (`core/decision.py:1594`),
`_poser_secours_aac` (`:1559`), la sélection par langue, `ocr_prevu`
(`:2003`), `ass_converti` (`:2015`), `_pgs_doubles` (`:2027`). Le choix par
fichier de l'écran Pistes reste prioritaire.

## 6. Interface

### Choix au lancement

Barre du profil (`tui/screens/browser.py:847`), ligne 1 :
`F4 🎬 Film 1080p 🎬 • standard • 1080p 3 500k · 4K → 1080p · DV hdr10 · preset medium`,
ligne 2 : `agrandissement SD : non · suppression : non`, avec « ⚠ SUPPRESSION »
en `bold dark_orange` quand elle est active (la règle actuelle, liée à la
session et non plus au profil).

Trois touches, sur l'accueil, en assistant comme en manuel :
- **niveau** : fait tourner basic → standard → high ; décisions recalculées ;
- **agrandissement** : bascule ;
- **suppression** : bascule ; l'activer passe par `ConfirmModal`.

Touches exactes : à choisir dans le plan, après relevé des liaisons libres de
l'accueil et de l'assistant (aucune ne doit en détourner une existante ;
`tests/smoke_tui.py` et une capture `shots_tui.py` pour le vérifier).

### Mode manuel : options du preset

En mode manuel seulement, une touche ouvre **« Options de la session »** : le
formulaire de profil (`tui/widgets/profile_form.py`) pré-rempli avec le profil
effectif, toutes options réglables (garder la 4K, paliers, preset d'encodage,
DV, audio, sous-titres, passes d'agrandissement…). Valider pose les
différences avec le preset dans `ReglagesSession.surcharges` ; rien n'est
écrit. Un bouton **« Enregistrer comme profil… »** demande un nom et écrit un
nouveau profil personnel (chemin de « + New profile », `tui/screens/config.py:191`).
La barre signale une session surchargée (« ✎ options modifiées »).

### Écran Pistes

`VideoOverride.delete_source` et `delete_source_override` restent : le choix
par fichier l'emporte sur celui de la session. La valeur de référence
affichée (« suivre le profil ») devient « suivre la session »
(`tui/screens/tracks.py:238, 508, 676, 741, 748`).

## 7. Migration du `profiles.toml` personnel

Une fois, au premier chargement par la version qui livre ce changement :

1. copie du fichier en `profiles.toml.avant-presets` (refus de migrer si la
   copie échoue) ;
2. les quatre presets livrés ajoutés (ou remplacés s'ils portent déjà ces
   noms) ;
3. `video_basic_delete` → **« Video Basic »**, réglé comme au § 2 ;
4. les autres profils **retirés** (décision de l'utilisateur, § 11) : ils
   restent dans la copie ;
5. `active_profile` repointé si son profil a disparu ou changé de nom ;
6. un message au démarrage dit ce qui a été fait, nomme les profils retirés
   et dit où est la copie.

## 8. Tone mapping sur carte graphique et `libplacebo` (dernier lot)

- Tout SDR tiré d'un HDR10 ou d'un DV passe par `libplacebo` (Vulkan, BT.2390,
  RPU appliqué), comme `filtre_p5` (`core/encoder.py:151`) ; repli sur
  `_SDR_TONEMAP_FILTER` (processeur, Hable) sans ffmpeg à `libplacebo`.
- Preflight : l'« outil Dolby Vision » (`_offer_dv_install`,
  `core/preflight.py:665`) devient l'outil `libplacebo`, présenté pour ce qu'il
  sert : tone mapping SDR, agrandissement, profil 5. Testé à chaque
  lancement (c'est déjà le cas), proposé à l'installation s'il manque.
- Avant de livrer : planches Hable contre BT.2390 sur deux sources HDR10 et un
  DV, jugées par l'utilisateur.

## 9. Ce qui accompagne le code

- Tests : profil effectif (niveau, session, surcharges, profil sans niveaux) ;
  règle de réduction ; règle H.264 aux bornes (2 999k, 3 000k, 4 999k, 5 000k,
  6 071k, palier + 10 %) et **continuité** (la cible ne baisse jamais quand la
  source monte, par balayage) ; agrandissement 720p refusé, SD à 2 500k ;
  `copier_pistes` ; migration (copie, `_delete`, Video Basic, `active_profile`,
  refus si la copie échoue). Chaque test contre-vérifié sur le code d'avant.
- `tests/smoke_tui.py` (fr, en) après les écrans ; captures à la demande.
- Catalogue de traduction : tout nouveau texte par `_()`, `.po` français,
  `outils/i18n.py tout`.
- Documentation : `iris_encode_spec.md`, `GUIDE.md`/`GUIDE.fr.md` (choix au
  lancement, options de session, presets), `README.md`/`README.fr.md` (arbre
  de décision : `keep_4k`, débits, agrandissement), `docs/determination-debit*.md`
  (« retenues » → « appliquées »), `CHANGELOG.md`, version (BUILD).
- Arbre de décision PDF : la décision change (CAS 1, 1 ter, 2, agrandissement)
  → le proposer à l'utilisateur en fin d'implémentation (`CLAUDE.md` du projet).

## 10. Découpage proposé

Chaque lot se livre seul (version, CHANGELOG, tests verts) :

1. **Noms** : vérification espaces/accents (§ 2), repli si besoin.
2. **Règles de débit** (§ 4) : réduction 4K, H.264, agrandissement SD — moteur
   seul, sur les clés actuelles.
3. **Preset, niveaux, session, profil effectif** (§ 3) + presets livrés
   (§ 2) + migration (§ 7).
4. **Interface** : barre, trois touches, écran Pistes (§ 6, sans les options).
5. **Options de session** en mode manuel + « Enregistrer comme profil ».
6. **`copier_pistes`** (§ 5).
7. **Tone mapping `libplacebo`** et preflight (§ 8).

## 11. Questions ouvertes

1. ~~Migration : garder les anciens profils~~ — **tranché (utilisateur,
   2026-11-29) : retirés.** Le § 7, point 4, devient : les autres profils sont
   retirés ; ils restent dans la copie `profiles.toml.avant-presets`, et le
   message de démarrage les nomme.
2. ~~Niveau au démarrage~~ — **tranché : `standard` à chaque lancement**, rien
   de mémorisé.
3. Paliers 720p : **mesurés le 2026-11-29** (`h264_nvenc`,
   [[2026-11-29-palier-720p]]). **Tranché (utilisateur, 2026-11-29)** : films
   2 000 / 3 000 / 4 000k (confirmés), séries **1 500 / 2 000 / 2 500k**.

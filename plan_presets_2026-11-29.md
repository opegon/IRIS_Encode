# Presets, choix au lancement et débits mesurés — plan d'implémentation (IE-207 + IE-208)

> **Pour l'exécutant :** suivre superpowers:executing-plans (ou subagent-driven-development), tâche par tâche. Cases `- [ ]` à cocher.

**But :** remplacer la multiplication des profils par 4 presets à niveaux, des choix de session (niveau, agrandissement, suppression) et des options du mode manuel, et appliquer les règles de débit mesurées.

**Architecture :** un `Profile` effectif est calculé (preset → niveau → session → surcharges) par une seule fonction de `core/profiles.py` ; `core/decision.py` et l'encodeur continuent de lire `profile.get(...)`. Les choix de session vivent sur l'application (`IrisEncodeApp.reglages`), jamais sur disque.

**Stack :** Python 3.11+, Textual, ffmpeg, pytest.

**Conception :** `conception_presets_2026-11-29.md` (à lire avec ce plan) ; débits : `docs/determination-debit.fr.md`.

## Contraintes globales

- Identifiants de profil : `ID_PATTERN = ^[a-zA-Z0-9_-]{1,32}$` (`core/profiles.py:47`) — **inchangé**. Les presets prennent les ids `serie`, `serie_4k`, `film_1080p`, `film_4k_hdr10`, `video_basic` et une clé `nom` affichée : « Série », « Série 4K », « Film 1080p », « Film 4K HDR10 », « Video Basic » (repli prévu au § 2 de la conception).
- Tout texte affiché par `_()` / `N_()` ; anglais source ; `.po` français ; `python outils/i18n.py tout`.
- Pas de `bold red` : `bold dark_orange`.
- Pas de commit ni de git sans demande de l'utilisateur : l'étape finale de chaque tâche est une **livraison** (BUILD + 1 dans `version.py`, section datée en tête de `CHANGELOG.md`, en-tête et § 20 de `iris_encode_spec.md`, en-têtes de `README.md`, `README.fr.md`, `GUIDE.md`, `GUIDE.fr.md`), vérifiée par `py -3 -m pytest tests -q -p no:cacheprovider`.
- Chaque nouveau test contre-vérifié : lancé sur le code d'avant, il échoue **sur le comportement**.
- Après une tâche qui change une décision (1, 3, 6, 7) : **proposer** à l'utilisateur la mise à jour de l'arbre de décision PDF (`CLAUDE.md` du projet), sans la faire d'office.
- Après toute tâche qui touche un écran (4, 5) : `py -3 tests/smoke_tui.py`.

## Points de vigilance (non couverts par les tests de base, ajoutés aux tâches)

1. Un `config.toml` dont `active_profile` désigne un profil retiré par la migration → l'application démarre sur `film_1080p`, sans trace Python (tâche 3).
2. Changement de profil **par fichier** dans l'écran Pistes (`tui/screens/tracks.py:817`) → le profil choisi reçoit les choix de session, pas le preset brut (tâche 4).
3. Migration lancée une seconde fois, ou copie `profiles.toml.avant-presets` déjà présente → pas de nouvelle migration, l'ancienne copie n'est jamais écrasée (tâche 3).
4. Vidéo verticale SD (480×854) → agrandissement possible (le seuil 576 se lit sur le petit côté) ; 720×1280 → refusé (tâche 1).
5. Touche de niveau sur un profil sans `niveaux` (Video Basic) → rien ne change, la barre affiche « — » (tâche 4).

---

### Tâche 1 : règles de débit du moteur

Moteur seul, sur les clés actuelles. Conception § 4.

**Fichiers :**
- Modifier : `core/decision.py:882-913` (`cible_conversion_h264`), `:1097-1151` (`decide_video`), `:1236-1279` (ordre CAS 1 / 1 ter, CAS 2)
- Modifier : `core/profiles.py:213-224` (`_CONTROLES` : `bitrate_upscale_sd_kbps` entier positif ; `h264_to_hevc_ratio` retiré du contrôle)
- Modifier : `tui/widgets/profile_form.py:637,703` (champ `#field-h264-ratio` retiré)
- Test : `tests/test_debits_mesures.py` (nouveau) ; corriger les tests existants qui figent l'ancienne règle (`grep -rn "h264_to_hevc_ratio\|0.70\|CAS 2" tests`)

**Interfaces produites :**
- `RATIO_REDUCTION_4K = 0.85`, `PLANCHER_REDUCTION_KBPS = 2000`, `PLANCHER_H264_KBPS_DEFAUT = 3000`, `RATIO_H264_HAUT = 0.70`, `RATIO_H264_BAS = 0.85`, `RACCORD_H264_KBPS = 4250`, `SEUIL_AGRANDISSEMENT_SD = 576`, `DEBIT_UPSCALE_SD_KBPS_DEFAUT = 2500` (`core/decision.py`)
- `cible_h264(source_bps: int) -> int` : `max(0.70 s, min(0.85 s, 4 250 000))`, arrondi au kilo-bit inférieur
- `cible_conversion_h264(info, profile, action, target_bps) -> Optional[int]` : même signature, nouvelle règle

- [ ] **Étape 1 : écrire les tests qui échouent** (`tests/test_debits_mesures.py`, sur le modèle des fabriques de `VideoInfo` des tests de décision existants)

```python
# Réduction 4K → 1080p (profil keep_4k = false, palier 1080p 3 500k)
def test_reduction_4k_085_de_la_source():          # 4K 3 000k → 2 550k
def test_reduction_4k_plancher_2000k():            # 4K 2 000k → 2 000k (pas 1 700k)
def test_reduction_4k_jamais_au_dessus_du_palier(): # 4K 3 900k (≤ palier + 10 %) → 3 315k ; 4K 20 000k → 3 500k (CAS 1)
def test_reduction_4k_source_sous_plancher_garde_son_debit():  # 4K 1 500k → 1 500k (jamais au-dessus de la source)

# H.264 1080p, convert_h264 = true, palier 3 500k
@pytest.mark.parametrize("src,attendu", [
    (2_999_000, None),          # sous le plancher 3 000k : suite des cas
    (3_000_000, 2_550_000),
    (4_000_000, 3_400_000),
    (5_000_000, 3_500_000),     # min(palier, 4 250k)
    (6_071_000, 3_500_000),
    (12_000_000, 3_500_000),    # au-dessus du palier + 10 % : la règle s'applique aussi (avant CAS 1)
])
def test_regle_h264(src, attendu):
def test_regle_h264_continue():  # palier 5 000k : de 3 000k à 9 000k par pas de 25k, la cible ne baisse jamais
def test_h264_sous_plancher_au_dessus_du_palier_reencode_au_palier():  # palier 2 000k, src 2 800k → 2 000k (CAS 1)
def test_h264_raison_dit_le_pourcentage():  # "H.264 4000k → HEVC 3400k (85% of the source)"

# Agrandissement
def test_agrandissement_refuse_une_720p():        # 1280×720, upscale demandé → classique, tranche 720
def test_agrandissement_sd_a_2500k():             # 720×400 → target_bitrate 2 500 000
def test_agrandissement_sd_debit_du_profil():     # bitrate_upscale_sd_kbps = 3000 → 3 000 000
def test_agrandissement_sd_verticale():           # 480×854 → agrandie ; 720×1280 → refusée
```

- [ ] **Étape 2 : lancer, constater l'échec sur les valeurs**

Run : `py -3 -m pytest tests/test_debits_mesures.py -q -p no:cacheprovider` — attendu : échecs d'assertion (2 550 000 ≠ 3 000 000, etc.), aucun ImportError (importer les constantes dans les tests seulement après l'étape 3, ou les recopier en littéraux).

- [ ] **Étape 3 : implémenter**
  - `cible_conversion_h264` : `None` sans `convert_h264`, hors `ENCODE_HEVC` ou hors H.264 ; `None` si `bitrate < plancher` **et** `not debit_au_dessus_de_la_cible(...)` ; sinon `min(target_bps, cible_h264(info.bitrate))`. `h264_to_hevc_ratio` n'est plus lu.
  - Dans `_decide_video_classique`, l'appel à `cible_conversion_h264` passe **avant** le CAS 1 (après le CAS 1 bis) ; commentaires mis à jour (le CAS 1 ne voit plus de H.264 converti).
  - CAS 2 : si `info.is_4k and bucket_h == 1080`, `target_bitrate = min(target_bps, max(PLANCHER_REDUCTION_KBPS*1000, int(info.bitrate * RATIO_REDUCTION_4K)) // 1000 * 1000, info.bitrate)` ; sinon inchangé.
  - `decide_video` : si `min(info.largeur_affichee, info.height) > SEUIL_AGRANDISSEMENT_SD`, retour au classique (avant `palier_cible`) ; débit d'une SD agrandie : `profile.get("bitrate_upscale_sd_kbps", DEBIT_UPSCALE_SD_KBPS_DEFAUT) * 1000`.

- [ ] **Étape 4 : tests verts** — même commande, puis la suite complète ; corriger les tests existants qui figent l'ancienne règle (le diff de chacun doit citer la conception § 4).

- [ ] **Étape 5 : livraison** (contraintes globales) ; spec : sections décision vidéo (CAS 1 ter, CAS 2, agrandissement) ; `docs/determination-debit*.md` : « retenues » → « appliquées depuis vX » pour ces trois règles ; proposer l'arbre PDF.

---

### Tâche 2 : niveaux, réglages de session, profil effectif

Conception § 3. Modèle seul, sans écran.

**Fichiers :**
- Modifier : `core/profiles.py` (classe `Profile`, `_CONTROLES`, `_controler`)
- Test : `tests/test_profil_effectif.py` (nouveau)

**Interfaces produites (`core/profiles.py`) :**
- `NIVEAUX: tuple[str, ...] = ("basic", "standard", "high")`
- `@dataclass class ReglagesSession: niveau: str = "standard"; agrandir: bool = False; supprimer: bool = False; surcharges: dict[str, Any] = field(default_factory=dict)`
- `Profile.a_niveaux -> bool` (propriété : `"niveaux"` est une table non vide)
- `Profile.nom -> str` (propriété : `data["nom"]` sinon `id`)
- `profil_effectif(preset: Profile, reglages: ReglagesSession) -> Profile` : même `id` ; `data` = preset sans `niveaux` ← `niveaux[reglages.niveau]` (si `a_niveaux`) ← `{"upscale": agrandir, "delete_source": supprimer}` ← `surcharges`. Ne modifie jamais `preset.data`.

- [ ] **Étape 1 : tests qui échouent**

```python
def test_niveau_choisi_ecrase_les_cles_a_plat():      # niveaux.high.bitrate_1080p_kbps = 5000 → 5000
def test_cle_absente_du_niveau_vient_du_preset():     # keep_4k du preset conservé
def test_profil_sans_niveaux_ignore_le_niveau():      # Video Basic, niveau "high" → data identiques (hors upscale/delete_source)
def test_session_pose_upscale_et_delete_source():
def test_surcharges_l_emportent_sur_tout():           # surcharges bitrate_1080p_kbps = 2800 → 2800 au niveau high
def test_preset_non_modifie():                        # preset.data inchangé après appel (deepcopy des listes de langues)
def test_niveaux_absents_du_profil_effectif():        # "niveaux" not in effectif.data
def test_niveau_invalide_ecarte_au_chargement():      # niveaux.high.bitrate_1080p_kbps = "5000" → retiré, signalé dans corrigees() comme "p.niveaux.high.bitrate_1080p_kbps"
def test_nom_affiche():                               # nom absent → id
```

- [ ] **Étape 2 : échec constaté** (`ImportError` sur `profil_effectif` n'est **pas** un échec de comportement : écrire d'abord une ébauche qui rend `preset` tel quel, puis constater les échecs d'assertion).

- [ ] **Étape 3 : implémenter** ; `_controler` contrôle chaque table de `niveaux` avec `_CONTROLES` (clés inconnues des niveaux : `nom` interdit dans un niveau) ; `_CONTROLES["nom"]` : chaîne non vide.

- [ ] **Étape 4 : tests verts** (fichier, puis suite complète).

- [ ] **Étape 5 : livraison** ; spec : section profils (format `niveaux`, `nom`, profil effectif).

---

### Tâche 3 : presets livrés et migration du fichier personnel

Conception § 2 et § 7. Décisions : anciens profils **retirés** ; niveau `standard` à chaque lancement.

**Fichiers :**
- Réécrire : `data/profiles.default.toml` (5 tables : les 4 presets + `video_basic`)
- Modifier : `core/profiles.py` (`load_all`, nouvelle `_migrer_presets`), `core/config.py:324-347` (`get_active_profile` : repli `film_1080p`)
- Modifier : `tui/app.py` (message de migration au démarrage, comme `corrigees()`)
- Test : `tests/test_migration_presets.py` (nouveau), `tests/test_profils_livres.py` (ou l'équivalent existant)

**Valeurs des presets** (basic / standard / high) :

| id | `bitrate_720p_kbps` | `bitrate_1080p_kbps` | `bitrate_4k_kbps` | `keep_4k` |
|---|---|---|---|---|
| `serie` | 1500 / 2000 / 2500 | 2000 / 2500 / 3500 | — | false |
| `serie_4k` | 1500 / 2000 / 2500 | 2000 / 2500 / 3500 | 4000 / 6000 / 8000 | true |
| `film_1080p` | 2000 / 3000 / 4000 | 2000 / 3500 / 5000 | — | false |
| `film_4k_hdr10` | 2000 / 3000 / 4000 | 2000 / 3500 / 5000 | 4000 / 8000 / 12000 | true |

`preset_encoder` : medium / medium / slow. Communs : `dolby_vision = "hdr10"`, `hdr10_quality = "compat"`, `convert_h264 = true`, `audio_aac_fallback = true`, `ass_to_srt = true`, `audio_copy_compatible = true`, `container = "auto"`, langues `["fre", "eng"]`, `audio_stereo_kbps = 192`. Séries : `audio_hd_codec = "ac3"`, `audio_surround_kbps = 448`, `audio_surround_7_1_kbps = 640` ; films : `"eac3"`, 640, 768. Pas de `delete_source`, pas d'`upscale`.

`video_basic` (sans `niveaux`) : `nom = "Video Basic"`, `bitrate_1080p_kbps = 2000`, `bitrate_720p_kbps = 1500`, `preset_encoder = "fast"`, `keep_4k = false`, `convert_h264 = true`, `dolby_vision = "hdr10"`, `copier_pistes = true` (clé lue à la tâche 6).

**Interfaces produites :**
- `COPIE_AVANT_PRESETS = APP_DIR / "profiles.toml.avant-presets"`
- `_migrer_presets(raw: dict) -> tuple[dict, list[str]] | None` : `None` si le fichier contient déjà `film_1080p` ; sinon (nouveau contenu = les 5 tables livrées, `video_basic` pris de l'ancien `video_basic_delete` s'il existe — ses réglages vidéo remplacés par ceux ci-dessus, sans `delete_source`), liste des profils retirés.
- `migration() -> tuple[str, list[str]] | None` : (chemin de la copie, profils retirés) du dernier chargement, pour le message.

- [ ] **Étape 1 : tests qui échouent**

```python
def test_profils_livres_valides():        # 5 tables, aucune valeur écartée par _controler, nom présent
def test_migration_copie_puis_reecrit():  # ancien fichier (3 profils) → copie identique octet pour octet, nouveau = 5 ids
def test_migration_nomme_les_retires():
def test_migration_refusee_si_copie_impossible():  # copie levant OSError → fichier intact, profils chargés tels quels
def test_migration_ne_recommence_pas():    # second load_all : pas de réécriture, copie non touchée
def test_copie_existante_jamais_ecrasee(): # .avant-presets déjà là → copie en .avant-presets.1
def test_fichier_illisible_pas_de_migration():
def test_active_profile_disparu_repli_film_1080p():  # config active_profile = "movie_std" → "film_1080p"
```

- [ ] **Étape 2 : échec constaté.**
- [ ] **Étape 3 : implémenter** ; la migration passe par `_ecrire` (atomique) après `shutil.copy2` ; `RENOMMAGES_LIVRES` reste pour les fichiers déjà migrés autrement.
- [ ] **Étape 4 : tests verts** + suite complète (les tests qui lisent les anciens ids livrés sont mis à jour).
- [ ] **Étape 5 : livraison** ; GUIDE / README : liste des profils livrés ; proposer l'arbre PDF (DV → HDR10 par défaut).

---

### Tâche 4 : choix au lancement dans l'interface

Conception § 6 (sans les options de session).

**Fichiers :**
- Modifier : `tui/app.py` (`self.reglages = ReglagesSession()` ; `profil_actif() -> Profile`, `profil_effectif_de(pid: str) -> Profile` ; le setter d'`active_profile_id` vide `reglages.surcharges`)
- Modifier : `tui/screens/browser.py:585` (`_active_profile` → `self._app.profil_actif()`), `:847-898` (barre), `BINDINGS` (trois touches)
- Modifier : `tui/common.py:642-655` (résumé du profil lu sur le profil effectif)
- Modifier : `tui/screens/tracks.py:238,508,676,741,748,817` (« suivre la session » ; changement de profil par fichier via `profil_effectif_de`)
- Modifier : `tui/screens/run.py:926-928` (inchangé dans sa logique : `dec.profile` est déjà effectif — vérifier par test)
- Test : `tests/test_choix_session.py` (pilote Textual headless, sur le modèle des tests d'écran existants)

**Touches :** relever d'abord les liaisons libres de l'accueil et de l'assistant (`grep -n "Binding(" tui/screens/browser.py tui/screens/wizard.py`) ; proposées : `N` niveau, `U` agrandissement, `X` suppression — à remplacer si l'une est prise. Activer la suppression passe par `ConfirmModal` ; la désactiver, non.

- [ ] **Étape 1 : tests qui échouent**

```python
async def test_touche_niveau_fait_tourner_et_recalcule():   # standard → high : décision 1080p à 5 000k (film_1080p)
async def test_niveau_sur_video_basic_sans_effet():          # barre "—", décisions inchangées
async def test_suppression_demande_confirmation():           # X → ConfirmModal ; refus → reglages.supprimer False
async def test_changer_de_preset_vide_les_surcharges():
async def test_profil_par_fichier_recoit_la_session():       # écran Pistes, autre profil choisi → dec.profile.get("delete_source") == reglages.supprimer
async def test_barre_signale_la_suppression():                # "⚠" et style bold dark_orange
```

- [ ] **Étape 2 : échec constaté.**
- [ ] **Étape 3 : implémenter** ; tout libellé par `_()`, `.po`, `outils/i18n.py tout`.
- [ ] **Étape 4 : tests verts**, suite complète, `py -3 tests/smoke_tui.py`, puis `py -3 tests/shots_tui.py` (accueil, fr et en) regardé pour les troncatures.
- [ ] **Étape 5 : livraison** ; GUIDE / GUIDE.fr : choix au lancement, touches.

---

### Tâche 5 : options de session en mode manuel, « Enregistrer comme profil »

Conception § 6, « Mode manuel ».

**Fichiers :**
- Créer : `tui/screens/options_session.py` (`OptionsSessionScreen(ModalScreen[dict | None])` : `ProfileForm` pré-rempli du profil effectif ; rend les différences avec le preset, ou `None`)
- Modifier : `tui/widgets/profile_form.py` (mode « session » : identifiant non modifiable, `delete_source` et agrandissement absents — ils ont leurs touches)
- Modifier : `tui/screens/browser.py` (touche, visible seulement si `app.wizard_mode` est faux ; « ✎ » dans la barre si `reglages.surcharges`)
- Test : `tests/test_options_session.py`

**Interfaces produites :**
- `differences(preset_effectif: dict, saisi: dict) -> dict` (`tui/screens/options_session.py`, fonction pure) : clés dont la valeur saisie diffère.
- « Enregistrer comme profil… » : demande un id (`ID_PATTERN`) et un `nom`, écrit `Profile(id, profil_effectif(...).data sans upscale ni delete_source)` par `save_all` ; refusé si `illisible()`.

- [ ] **Étape 1 : tests qui échouent**

```python
def test_differences_ne_garde_que_le_modifie():
async def test_touche_absente_en_assistant():
async def test_valider_pose_les_surcharges_et_recalcule():   # bitrate_1080p_kbps 2800 → décisions à 2 800k
async def test_annuler_ne_change_rien():
async def test_enregistrer_comme_profil_ecrit_sans_suppression():
```

- [ ] **Étape 2 : échec constaté.** **Étape 3 : implémenter.** **Étape 4 : tests verts, smoke, captures.**
- [ ] **Étape 5 : livraison** ; GUIDE / GUIDE.fr : mode manuel, options de session.

---

### Tâche 6 : `copier_pistes` (pistes recopiées telles quelles)

Conception § 5.

**Fichiers :**
- Modifier : `core/decision.py` — sélection par langue, `_poser_secours_aac` (`:1559`), `decide_codec_audio` (`:1594`), `ocr_prevu` (`:2003`), `ass_converti` (`:2015`), `_pgs_doubles` (`:2027`)
- Modifier : `core/profiles.py` (`copier_pistes` booléen dans `_CONTROLES`), `tui/widgets/profile_form.py` (case à cocher)
- Test : `tests/test_copier_pistes.py`

- [ ] **Étape 1 : tests qui échouent** (profil `copier_pistes = true`, fichier : DTS-HD jpn, TrueHD eng, AAC fre ; ASS fre ; PGS eng ×2 ; SRT ita)

```python
def test_toutes_les_langues_gardees():           # 3 audio, 4 sous-titres
def test_audio_recopie_sans_transcodage():       # toutes AudioAction.COPY
def test_aucun_secours_aac():
def test_aucune_conversion_de_sous_titres():     # ni ass_converti ni ocr_prevu
def test_pgs_doubles_gardes():
def test_conteneur_mkv():                        # DTS/TrueHD/PGS → mkv
def test_choix_par_fichier_l_emporte():          # TracksSelection qui retire une piste → retirée
```

- [ ] **Étape 2 : échec constaté.** **Étape 3 : implémenter** (un garde-fou en tête de chaque fonction citée). **Étape 4 : tests verts.**
- [ ] **Étape 5 : livraison** ; proposer l'arbre PDF.

---

### Tâche 7 : tone mapping SDR sur la carte graphique, outil `libplacebo`

Conception § 8. Dernier lot.

**Fichiers :**
- Modifier : `core/encoder.py:142` (`_SDR_TONEMAP_FILTER` gardé en repli), `:151` (`filtre_p5` : son chemin `libplacebo` BT.2390 réutilisé pour tout HDR10 / DV → SDR)
- Modifier : `core/preflight.py:624` (`_dv_manquant`), `:665` (`_offer_dv_install`) : textes « outil libplacebo — tone mapping SDR, agrandissement, profil 5 »
- Test : `tests/test_tonemap_gpu.py` (commande construite, sans ffmpeg) ; un test réel marqué comme ceux de `tests/outils_reels.py`

**Interfaces produites :**
- `filtre_tonemap_sdr(decision: FileDecision) -> str` (`core/encoder.py`) : `libplacebo` (`tonemapping=bt.2390`, `apply_dolbyvision=1` pour un DV, sortie BT.709 `yuv420p`) si `dovi.ffmpeg_dv()` existe, sinon `_SDR_TONEMAP_FILTER`.

- [ ] **Étape 1 : tests qui échouent**

```python
def test_sdr_depuis_hdr10_passe_par_libplacebo():     # ffmpeg_dv() simulé présent
def test_sdr_depuis_dv_applique_le_rpu():
def test_repli_processeur_sans_libplacebo():          # ffmpeg_dv() → None : _SDR_TONEMAP_FILTER
def test_commande_initialise_vulkan():                # "-init_hw_device vulkan" présent avec libplacebo
```

- [ ] **Étape 2 : échec constaté.** **Étape 3 : implémenter.** **Étape 4 : tests verts, encodage réel d'un extrait HDR10 et d'un DV.**
- [ ] **Étape 5 : planches Hable contre BT.2390** (deux HDR10, un DV) **soumises à l'utilisateur avant la livraison.**
- [ ] **Étape 6 : livraison** ; spec, GUIDE (preflight) ; proposer l'arbre PDF.

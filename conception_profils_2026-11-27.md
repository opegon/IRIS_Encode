# Note de conception : débits et factorisation des profils — 2026-11-27

État d'une discussion en cours avec l'utilisateur (reprise prévue le
2026-11-28). Rien n'est appliqué : ni `profiles.toml`, ni le code, ni les
profils livrés. Entrées liées : IE-207 (débits), IE-208 (factorisation) dans
`D:\_Claude\TODO.md`.

## 1. Débits optimisés selon les mesures (IE-207) — proposition, non validée

Sources : [[2026-11-16-nvenc-options-vmaf]] (presets à 3 500k, IE-201) et
[[2026-11-26-vmaf-debits]] + [[2026-11-27-vmaf-debits-complement]] (2 000 à
8 000k en `medium`). RTX A4500, `hevc_nvenc` main10, 1080p uniquement.

### Ce que rapporte le preset

| Passage | Gain VMAF à débit égal | Équivalent débit (interpolé) | Coût en temps |
|---|---|---|---|
| `fast` → `medium` | 0 sur 3 extraits, +0,7 sur tos_sombre | ≈ −12 % sur scène sombre | ≈ nul (13-17 × temps réel des deux côtés, mesure bruitée) |
| `medium` → `slow` | +0,07 à +0,25 | ≈ −5 à −8 % | ≈ 3 × plus lent (5 × au lieu de 15 ×) |

Conclusion : `fast` n'a pas de raison d'être ; `slow` = arbitrage place
(≈ 6 %) contre temps (× 3).

### Paliers (1080p, `medium`, mesurés)

| Palier | Débit | tos_sombre VMAF (P1) | SDR typiques | HDR10 |
|---|---|---|---|---|
| basique | 2 500k | 93,6 (74,1) | 95,2 – 98,4 | 95,1 – 96,8 |
| standard | 3 500k | 95,4 (80,8) | 96,5 – 99,2 | 95,6 – 97,4 |
| haut | 5 000k | 97,1 (86,4) | 97,4 – 99,6 | 96,1 – 97,8 |
| maximal | 8 000k | 98,8 (91,8) | 98,3 – 99,7 | 96,7 – 98,3 |

### Proposition par profil (débit 1080p)

| Profil | Actuel | Proposé |
|---|---|---|
| movie_1080p_high | `slow` 8 000k | `slow` 5 000k |
| movie_1080p_std (+ `_delete`) | `medium` 5 000k | `medium` 3 500k |
| movie_1080p_basic | `fast` 3 500k | `medium` 3 000k (qualité actuelle, −14 %) |
| movie_4k_* (sortie 1080p) | 8 000 / 5 000 / 3 500k | 5 000 / 3 500 / 3 000k |
| series_high (+ `_delete`) | `slow` 3 000k | `medium` 3 500k |
| series_std (+ `_delete`) | `medium` 2 500k | inchangé |
| series_basic | `fast` 2 200k | `medium` 2 200k |
| series_1080p_hdr | `medium` 3 000k | inchangé, en attente du contrôle à l'œil sur le G3 |
| video_basic_delete | `fast` 2 000k | `medium` 2 000k |
| anime, upscale_1080p, music_hdr | — | inchangés (contenu non mesuré) |

Limites : 4K non mesurée (débits 2160p inchangés ; banc 2160p proposé,
5 000 à 15 000k sur les extraits *Blade Runner 2099*) ; aucun film à grain ;
baisser une cible fait réencoder des fichiers jusqu'ici laissés tels quels
(seuil SKIP ≈ 1,1 × la cible) ; huit extraits seulement.

## 2. Factorisation des profils (IE-208) — en cours de conception

Motif (utilisateur) : 19 profils, le choix est devenu illisible, « on s'y perd ».

### Constat sur `D:\Extract\IRIS_Encode\profiles.toml`

Quatre axes mélangés : type de contenu (film / série / anime / musique /
vidéo quelconque — audio 640k EAC3 ou 448k AC3, `ass_to_srt`, japonais),
niveau (débit + preset), 4K gardée (`movie_4k_*` = `movie_1080p_*` +
`keep_4k`), suppression de la source (cinq `_delete`).

- `series_std_delete`, `movie_1080p_std_delete` : copies exactes + suppression.
- `series_high_delete` : `series_high` + suppression **+ `convert_h264` +
  `audio_aac_fallback`** (différences cachées).
- `series_1080p_hdr` = `series_high_delete` en `medium`, sans suppression.
- `movie_4k_high_copie` = `movie_4k_high` en `medium`, HDR10 `compat` (essai ?).
- `convert_h264`, `audio_aac_fallback` posés seulement sur les profils récents.

### Décidé par l'utilisateur

**Option B** : la suppression de la source sort des profils et devient un
choix au lancement (plutôt que A, simple ménage des données qui garde des
profils `_delete`).

**2026-11-29 — usages réels et liste cible.** L'utilisateur emploie trois
usages : **série**, **film 4K → 1080p**, **film 4K DV → HDR10** ; les autres
profils sont nés des variantes « avec / sans suppression » puis « avec / sans
agrandissement ». Décidé :

- **Trois profils livrés** (quatre ensuite, voir « Série 4K ») : série, film 1080p (4K ramenée en 1080p), film
  4K HDR10 (`keep_4k`, `dolby_vision = "hdr10"`, `hdr10_quality = "compat"`).
- **Niveau choisi au lancement** (basic / standard / high), comme la
  suppression : il n'est plus démultiplié en profils.
- **Agrandissement choisi au lancement**, désactivé au démarrage ; réservé aux
  SD (≤ 576 lignes), ≈ 2 500k (IE-207).
- `convert_h264` activé dans les trois profils (IE-207).
- Profils spécifiques toujours possibles, créés par l'utilisateur : par
  exemple un `video_basic` (ex-`video_basic_delete`), ou un profil qui garde
  le TrueHD et le Dolby Vision.

**Série 4K** (2026-11-29) : une série peut être en 4K à la source et
l'utilisateur peut vouloir la garder. Proposé : « garder la 4K » choisi au
lancement (profils = type de contenu seulement, Film 1080p et Film 4K
fusionnés). **Retenu « pour le moment » : un quatrième profil livré
« Série 4K »** (`keep_4k = true`, paliers 4K **4 000 / 6 000 / 8 000k**,
non mesurés : un cran sous les films comme en 1080p). L'option « au
lancement » reste ouverte pour plus tard. Profils livrés : Série, Série 4K,
Film 1080p, Film 4K HDR10 ; profil spécifique : Video Basic.

**Dolby Vision** (2026-11-29) : « le cas échéant, pour tous les profils on
ramène un DV en HDR10 » — `dolby_vision = "hdr10"` dans les quatre profils
livrés **et Video Basic** (qui était en `"sdr"`). Le tone mapping sur la carte
graphique (plus bas) ne sert donc plus aux profils livrés ; il reste utile au
réglage `"sdr"`, que garde le profil de secours embarqué (`_PROFIL_DEFAUT`,
`core/profiles.py:94`, choisi pour se lire partout). Sa priorité baisse : à
garder dans le plan, en dernier, ou à sortir en tâche séparée.

**Presets et mode manuel** (2026-11-29) : les profils sont des **presets**.
Le mode manuel est celui qui existe (touche `W`, GUIDE § 1bis : l'assistant
guide un fichier en cinq étapes, le manuel donne accès à chaque écran). Ajout
demandé : **en mode manuel, le choix des options s'ouvre en plus** — on part
du preset et toutes ses options deviennent réglables pour la session (garder la
4K, paliers, preset d'encodage, audio, sous-titres…), sans modifier le preset.
En mode assistant, seuls le niveau, l'agrandissement et la suppression se
choisissent. À concevoir : l'écran (réemploi de `tui/widgets/profile_form.py`
sur un profil temporaire), et un « enregistrer comme profil » éventuel.

Tranché ensuite le même jour : paliers 1080p **film** 2 000 / 3 500 /
5 000k, **série** 2 000 / 2 500 / 3 500k ; 4K 4 000 / 8 000 / 12 000k ;
preset `medium` en basic et standard, `slow` en high. Dans les trois profils :
`audio_aac_fallback = true` (une piste AAC stéréo par langue gardée qui n'en a
pas, écrite en premier et par défaut) et `ass_to_srt = true` (films compris ;
les pistes de panneaux et chansons restent en ASS). Les sous-titres image
passent déjà en SRT par OCR (français et anglais, si seconv est installé).
Limite connue, à signaler : ni l'OCR ni `ass_to_srt` ne s'appliquent sur les
chemins qui écrivent la sortie sans `encoder.build_command` (retrait du DV,
réencodage DV, titre de disque) — `core/decision.py:2008`, `:2021`.

**Profil spécifique gardé : `video_basic_delete`, renommé « Video Basic »**
(utilisateur, 2026-11-29 ; à la conception : vérifier qu'un nom avec espace et
majuscules passe partout — clé TOML entre guillemets, barre du profil,
`RENOMMAGES_LIVRES` — et décider si les trois profils livrés prennent aussi des
noms sobres) :
- 1080p à 2 000k, preset `fast`, un seul niveau (le choix de niveau au
  lancement ne s'y applique pas, *à confirmer à la conception*) ;
- 4K ramenée en 1080p (règle de réduction IE-207) ; pas d'agrandissement ;
- `convert_h264` avec la règle retenue (0,85 / 0,70 lissé, plancher 3 000k) ;
- **audio et sous-titres recopiés tels quels** : toutes les pistes, toutes
  langues, sans transcodage (DTS et TrueHD compris → MKV au besoin), sans
  piste AAC ajoutée, sans conversion ASS ni OCR. Aujourd'hui impossible : le
  DTS est transcodé (`decide_codec_audio`, il n'est ni AAC ni AC3 ni E-AC3) et
  `audio_languages` filtre — une option « tout recopier » est à créer ;
- suppression de la source : **choisie au lancement comme partout** (option B
  stricte). L'utilisateur avait d'abord demandé que le profil la pré-active,
  puis est revenu dessus le même jour ; le nom du profil perdra donc son
  `_delete` à la migration ;
- `dolby_vision = "sdr"` gardé, mais **le tone mapping passe sur la carte
  graphique** (utilisateur, 2026-11-29 : « on passe sur gpu »). Aujourd'hui,
  le SDR d'une source HDR ou DV (hors profil 5) passe par `zscale` +
  `tonemap=hable` sur le processeur (`core/encoder.py:142`,
  `_SDR_TONEMAP_FILTER`), lent ; le profil 5 passe déjà par `libplacebo` sur
  Vulkan (`filtre_p5`, tone mapping BT.2390, RPU appliqué). Proposé : même
  chemin `libplacebo` pour tout SDR tiré d'un HDR10 ou d'un DV, repli sur le
  processeur sans ffmpeg à `libplacebo`. Le rendu change (BT.2390 au lieu de
  Hable) : planches à comparer avant de livrer. Vaut pour tout profil en
  `"sdr"`, pas seulement celui-ci. **Au lancement** (utilisateur) : tester la
  présence de `libplacebo` et l'installer si elle manque. Existant : le
  preflight teste déjà le ffmpeg principal (`_dv_manquant`,
  `core/preflight.py:624`) et propose « l'outil Dolby Vision » (ffmpeg BtbN
  dans `bin/dv/`, ≈ 190 Mo, `_offer_dv_install`), présenté comme optionnel et
  limité au profil 5. À revoir : le présenter comme l'outil du tone mapping
  SDR (et de l'agrandissement), le proposer dès qu'un profil le demande, et
  faire passer le tone mapping par ce ffmpeg (`core/dovi.py`, `ffmpeg_dv`).

Reste à trancher à la conception : la migration du `profiles.toml` personnel
(profils `_delete`, variantes de niveau, profils spécifiques gardés).

### Proposé, à confirmer

- Réglage de **session**, désactivé au démarrage, jamais mémorisé.
- Une touche l'active, avec confirmation (`ConfirmModal`) ; la barre du
  profil garde le « ⚠ SUPPRESSION » (`tui/screens/browser.py:874-892`), lié
  à la session.
- Le choix par fichier de l'écran des pistes (`delete_source_override`,
  `tui/screens/tracks.py`, appliqué par `tui/screens/run.py:926`) reste
  prioritaire.
- La clé `delete_source` disparaît des profils ; migration au chargement :
  les `_delete` copies exactes fusionnés avec leur jumeau, les autres gardés
  pour ce qu'ils ont de différent.
- `convert_h264` et `audio_aac_fallback` harmonisés par type de contenu.

### Code concerné (relevé)

`core/profiles.py` (clé, contrôles, `summary_fields`, migration des noms),
`core/config.py:333` (profil actif au lancement qui évitait un `_delete`),
`core/decision.py` (`delete_source_override`), `tui/screens/run.py:926`,
`tui/screens/tracks.py` (238, 508, 580, 676, 741, 748),
`tui/screens/browser.py` (874, 889, 1913), `tui/common.py:642`,
`tui/widgets/profile_form.py` (639, 705), `outils/arbre_decision.py` (97, 694 :
schémas à refaire), tests citant `delete_source` (une quinzaine).

### Prochaine étape

Question posée, sans réponse : **parmi les 19 profils, lesquels l'utilisateur
emploie-t-il vraiment, et pour quoi ?** (ex. `series_1080p_hdr` contre
`series_high`, usage de `video_basic_delete`). La liste cible en dépend.
Restera ensuite : revoir aussi les 12 profils livrés
(`data/profiles.default.toml`) ou non ; puis document de conception
(`docs/superpowers/specs/`), plan, implémentation.

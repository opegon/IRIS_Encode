---
type: entite
categorie: outil
maj: 2026-12-12
sources:
  - "[[source-2026-11-13-sous-titres-81]]"
  - "[[source-2026-11-13-revue]]"
  - "[[source-2026-11-07-sar-manquant-the-kid]]"
  - "[[source-2026-11-04-libplacebo-shader-chemin]]"
  - "[[source-2026-11-01-dv-p5-libplacebo]]"
  - "[[source-2026-10-29-raccord-qsv-passe-dv]]"
  - "[[source-2026-10-29-fichier-colle]]"
  - "[[source-2026-10-28-qsv-decodage]]"
  - "[[source-2026-10-28-nvdec-tout-carte]]"
  - "[[source-2026-10-28-nvdec-dv-plage]]"
  - "[[source-2026-10-20-ts-aac-corrompu]]"
  - "[[source-2026-10-08-disques]]"
  - "[[source-2026-10-06-sar-scale]]"
  - "[[source-spec]]"
  - "[[source-changelog]]"
  - "[[source-2026-09-24-diagnostic]]"
  - "[[source-2026-09-26-nvenc-pilote]]"
  - "[[source-2026-10-04-mov-text]]"
  - "[[source-2026-12-12-cadence-fausse]]"
---

# ffmpeg

Moteur d'encodage, de remux, d'extraction et de décodage (pour la mesure de
décalage). Outil **essentiel**. Voir aussi [[ffprobe]] et [[sous-processus]].

## Versions

| Version | Où | Relevé |
|---|---|---|
| 8.1.2 essentials (gyan.dev) | `bin/` | 2026-09-24 |
| build git N-125365 (winget) | `PATH` du poste | 2026-09-24 |
| n8.1.3 BtbN gpl | `PATH` du poste (`C:\Program Files\ffmpeg\bin`) | 2026-09-26 |

`get_tool_path` prend le `PATH` **avant** `bin/`.

Capacités disque : le gyan « essentials » n'a ni libbluray ni libdvdnav, le
BtbN GPL les a (`-buildconf`, 2026-10-08, *mesuré*) — voir [[disques-optiques]].
De même pour le filtre `libplacebo` (Vulkan), seul à appliquer le RPU d'un
Dolby Vision profil 5 : absent du gyan 8.1.2, présent dans le BtbN n8.1.3
(2026-11-01, *mesuré*) — voir [[hdr-dolby-vision]]. Un BtbN posé dans `bin/dv/`
encode lui-même : la règle de pilote NVENC ci-dessous s'y applique.

## NVENC et version du pilote

Chaque build embarque une version de l'API NVENC, qui fixe un pilote minimal.
Un pilote trop ancien fait refuser **tous** les encodeurs NVENC. *(mesuré,
pilote 597.16 = API 13.0, [[source-2026-09-26-nvenc-pilote]])*

| Build | API exigée | Sous le pilote 597 |
|---|---|---|
| git master N-126856 (2026-09-25) | 13.1 (pilote ≥ 610) | refusé |
| gyan.dev 8.1.2 essentials | 13.1 | refusé |
| BtbN n9.0 | 13.1 | refusé |
| BtbN n8.1.3 | ≤ 13.0 | accepté |

Le numéro de ffmpeg ne dit donc rien : deux builds 8.1 divergent. La cause
n'apparaît qu'en `-loglevel verbose` (« Driver does not support the required
nvenc API version ») ; sans, seulement « Function not implemented ». Test :
`ffmpeg -loglevel verbose -f lavfi -i testsrc2=d=1 -c:v hevc_nvenc -f null -`.

Build installé par le preflight : *essentials* (~30 Mo), gyan.dev ou BtbN,
SHA256 vérifié — gyan.dev publie `<archive>.sha256` à côté de chaque ZIP, et son
URL roulante (`ffmpeg-release-essentials.zip.sha256`) redirige (303) vers celui du
build courant ; BtbN, comme toute release GitHub, porte un `digest` par asset
*(mesuré le 2026-10-09)*. Sans empreinte, le preflight refuse le téléchargement. Licence GPL (libx265 inclus). Un ffmpeg peut être construit
sans libx265 : `ffmpeg -encoders | findstr x265`.

## Filtres de flux (`-bsf:v`)

- `hevc_mp4toannexb` : de la forme conteneur (hvcC) au flux brut Annex-B,
  celui qu'attend [[dovi-tool]]. Sur une copie vers MP4, il fait aussi
  reconstruire au muxeur une `hvcC` complète depuis les paramètres du flux,
  quand celle de la source n'en a aucun (IE-205, [[conteneurs]]). En sortie
  Matroska, ffmpeg refuse alors d'écrire l'en-tête *(mesuré)*.
- `dovi_rpu=strip=1` (**7.1+**, HEVC et AV1) : retire le RPU Dolby Vision et
  l'enregistrement de configuration DV, **horodatages de la source
  conservés**. Présence : `ffmpeg -h bsf=dovi_rpu`. *(mesuré, voir
  [[hdr-dolby-vision#Retrait du RPU]])* Retrait de la couche d'amélioration
  d'un profil 7 : non vérifié ([[questions-ouvertes]]).

## Comportements à connaître

- **Un chemin de fichier dans `-vf` est relu deux fois** : par le graphe
  (`, ; [ ]` séparent les filtres), puis par les options du filtre (`:` les
  sépare). Chaque niveau retire une barre d'échappement : `C:\…` s'écrit
  `'C\:/…'` entre apostrophes, ou `C\\:/…` sans ; `C\:/…` sans
  apostrophes et `'C:/…'` échouent (« No option name near »). IRIS échappe
  deux fois (`super_resolution.chemin_filtre`), ce qui passe aussi avec
  `' , [ ] ;` dans le chemin. *(mesuré, BtbN n8.1.3, 2026-11-04,
  [[source-2026-11-04-libplacebo-shader-chemin]])*
- **`libplacebo` sans Vulkan utilisable** ne se voit pas dans `-filters` :
  seul un essai (`-init_hw_device vulkan`, une image, le shader) le dit, en
  2 à 3,5 s. *(mesuré, même source)*
- **Muxer un flux brut en MP4 perd les horodatages** : PTS = DTS sur chaque
  image (« pts has no value »), même avec `-r`. Partir d'un fichier
  conteneurisé. *(mesuré, [[conteneurs#Horodatages]])*
- **`-itsoffset` négatif** : ffmpeg refuse des horodatages négatifs et décale
  **tout le fichier** (`start_time = 2.5 s` pour −2 500 ms). Traduire en `-ss`
  sur l'entrée du donneur. Un positif est sans risque. *(mesuré)*
- **Spécificateurs de flux** : `-c:a:1`, `-b:a:1`, `-ar:a:1` visent la
  deuxième piste audio ; `-ar:1` vise le deuxième flux **tous types
  confondus**. *(mesuré, [[audio]])*
- `-c copy` suivi de `-c:s mov_text` : avertissement « Multiple -codec
  options specified », sans conséquence. L'option la plus précise l'emporte.
- **Replie seul du 7.1 en 5.1** pour `ac3`/`eac3`, à l'octet près avec ou sans
  `-ac`. *(mesuré)*
- **Piste audio vidée** quand un même appel décode du sans perte et mappe un
  sous-titre tardif, avec un code retour 0. *(mesuré, [[audio]])*
- `atrim` découpe à l'échantillon près ; `-c copy` se cale sur la trame la plus
  proche. `concat` exige fréquence et disposition identiques.
- **`mov_text` après un silence de plus de 2³¹ µs** (35 min 47 s) : temps
  écrasés à l'écriture en MP4/MOV, en 8.1.2 comme en 8.1.3. Le MKV n'a pas
  le défaut. *(mesuré, [[sous-titres#Long silence en MP4]])*
- **`scale` avec `force_original_aspect_ratio` rattrape l'arrondi par un SAR** :
  3832×1600 → 1920×802 en 192079:192000, 1918×802 → 1920×802 en 959:960.
  Ajouter `setsar=1` pour des pixels carrés. *(mesuré, [[jellyfin]])*
  `decrease` **agrandit** aussi une source plus petite que la boîte : ne poser
  `scale` que si la source la dépasse. *(mesuré)*
- **Un paquet marqué corrompu est transmis, pas écarté** : le démuxeur MPEG-TS
  le signale (« Packet corrupt ») et le passe à la suite, où un filtre comme
  `aac_adtstoasc` peut arrêter toute la sortie. `-fflags +discardcorrupt` en
  entrée l'écarte. *(mesuré, [[audio]])*
- Chapitres d'un MP4 : piste `bin_data` (voir [[conteneurs#Chapitres]]).
- Écrit **`hev1`** par défaut pour du HEVC en MP4 ; `-tag:v hvc1` le change sans toucher au flux, et IRIS le passe depuis la v0.8.9.39 ([[conteneurs]]).
- Lit `stdin` pour son clavier interactif (`q` l'arrête) : voir [[sous-processus]].
- **`+faststart` réécrit tout le MP4, sans rien dire** : le fichier écrit, ffmpeg
  le recopie pour mettre l'index en tête. Pendant ce temps, aucune ligne, la
  taille du fichier ne bouge pas ; seuls les octets écrits par le processus
  avancent. 5,5 Go réécrits à ~5 Mo/s sur un partage SMB : un quart d'heure
  muet *(mesuré, ffmpeg 8.1, 2026-11-01)*. IRIS le suit par les compteurs
  d'E/S du processus (`EncoderProcess.finalisation`).
- Sous `-loglevel error`, **pas de ligne de progression sans `-stats`**
  (CR-21). Au-delà de 1000x, la vitesse s'écrit en notation scientifique :
  `speed=1.06e+03x` *(mesuré, remux d'une mire en local)*.
- **Matroska refuse un `mov_text` recopié** : `-c:s copy` d'un sous-titre
  `mov_text` vers `.mkv` échoue à l'écriture de l'en-tête (« Subtitle codec
  mov_text (94213) is not supported » ; code 218 en 6.1.1, 127 en 8.1.2).
  `-c:s:N srt` sur cette piste seule la convertit, texte et langue intacts.
  *(mesuré, ffmpeg 6.1.1 et 8.1.2, 2026-11-13, [[source-2026-11-13-revue]],
  [[source-2026-11-13-sous-titres-81]])*
- **Un `.srt` UTF-16 à BOM se lit sans `-sub_charenc`, pas avec** : ffmpeg
  reconnaît le BOM (LE comme BE) et en tire de l'UTF-8. Lui annoncer un jeu
  le détruit, sans erreur : `CP1252` réinterprète cet UTF-8 (« Ã‰tÃ© »,
  code 0), `UTF-16` le rend illisible. Ne rien dire pour un fichier à BOM.
  *(mesuré, ffmpeg 6.1.1 et 8.1.2, 2026-11-13, [[source-2026-11-13-sous-titres-81]])*
- Vers un flux brut (`-f hevc`), sans horodatage, ffmpeg redouble les images
  pour tenir la cadence **déclarée** de la source : 5 999 images pour 750 sur
  un fichier qui annonce 200 i/s au lieu de 25. En Matroska, non. `-r` en
  sortie corrige les deux. *(mesuré, ffmpeg 8.1, 2026-12-12)*

## Encodeurs

Voir [[codecs-video#Encodeurs]] : NVENC, libx265, libx264, `av1_nvenc`
(RTX 40 et plus, sans option `-profile`).

## Diagnostic d'un échec

ffmpeg annonce la cause **avant** de constater l'échec : la dernière ligne
(« Error opening output files: Invalid argument ») est la seule qui n'apprend
rien. Chercher dans les ~40 lignes précédentes. Exemple réel : « Subtitle
encoding currently only possible from text to text or bitmap to bitmap » pour
un PGS forcé en `mov_text`. *(mesuré)*

Hors de la passe principale, IRIS ne gardait la cause qu'en mémoire : la
colonne État la coupe à 60 caractères. Depuis la v0.9.1.10, le bilan de fin
de lot et le journal (`~/.iris_encode/iris_encode.log`) la donnent en entier.
Un sous-titre inconnu de ffmpeg (`codec_name=unknown`) : voir
[[sous-titres#Formats texte qu'on croit lire]].

## Conversion HDR → SDR et pixels carrés

- La chaîne `zscale=t=linear…tonemap…zscale=t=bt709` exige une source dont
  primaires et courbe sont étiquetées : sur un HEVC PQ aux étiquettes
  `unknown`, « code 3074: no path between colorspaces », échec (*mesuré*,
  ffmpeg du projet, 2026-10-09). Étiquetée (`bt2020`, `smpte2084`), la sortie
  H264 est en `bt709`. Pour fabriquer une source PQ d'essai, les options
  `-color_trc` seules ne suffisent pas avec libx265 : `setparams` et
  `-x265-params colorprim/transfer/colormatrix`.
- `scale=trunc(iw*sar/2)*2:trunc(ih/2)*2,setsar=1` ramène un anamorphique en
  pixels carrés : 720×480 en 32:27 → 852×480 en 1:1 (*mesuré*, 2026-10-09).

## Mise à l'échelle matérielle et SAR

- `scale=W:H:force_original_aspect_ratio=decrease:force_divisible_by=2`
  arrondit la dimension calculée **au pair le plus proche, mi-chemin vers le
  haut** : 3832×1600 → 1920×802 (801,67), 3840×1606 → 1920×804 (803),
  4096×2160 → 3840×2026 (2025). *(mesuré, ffmpeg 8.1.2, 70 tailles)*
  `encoder.dimensions_reduites` le reproduit pour `vpp_qsv` et `scale_cuda`.
- Une mise à l'échelle matérielle garde le **SAR compensateur** de l'arrondi :
  `scale_cuda=w=1920:h=802` sur 3832×1600 en 1:1 sort en 192079:192000, que
  Jellyfin traite comme anamorphique. `-aspect 1920:802` en sortie rend 1:1.
  *(mesuré, 2026-10-28)* `setsar` n'est pas disponible quand les images
  restent en mémoire graphique.
- Une source **sans SAR** (`N/A`) : `scale=trunc(iw*sar/2)*2` y lit 0 ; il
  faut un `setsar=8/9` (ou autre) avant. En copie de flux, `-c copy -aspect
  4:3` écrit la proportion dans le conteneur, MKV comme MP4 (720×480 → SAR
  8:9, DAR 4:3). *(mesuré, ffmpeg 8.1.3, 2026-11-07)*
- `cropdetect` sur les seules images clés (`-skip_frame nokey`) mesure un
  film AVI entier en 8 points en ~2 s ; une scène sombre rend une zone plus
  petite, les bandes jamais : prendre le maximum par dimension. *(mesuré,
  2026-11-07)* Voir [[source-2026-11-07-sar-manquant-the-kid]].
- Image de comparaison : `-ss` puis `thumbnail=150` (la plus représentative
  de 150 images), `split`, `setsar` + `scale` par moitié, `hstack` : ~0,4 s
  sur un AVI SD. `drawtext` demande `fontfile` sous Windows, deux-points
  échappés dans le chemin et le texte (`'C\:/Windows/Fonts/arial.ttf'`,
  `'4\:3'`). *(mesuré, ffmpeg 8.1.3, 2026-11-08)*
- `-hwaccel qsv` laisse les images dans la mémoire de la puce : un filtre
  processeur (`scale`) derrière échoue, « Impossible to convert between the
  formats … src: qsv ». Soit tout sur la puce (`vpp_qsv`), soit le décodage
  au processeur. *(observé, i5-1135G7)*
- `-hwaccel cuda` **sans** `-hwaccel_output_format cuda` redescend chaque
  image en mémoire centrale : `scale` au processeur marche, mais le décodage
  matériel ne fait alors rien gagner. Avec `-hwaccel_output_format cuda`, le
  filtre doit être `scale_cuda` (`format=nv12|p010le`, conversion 8 ↔ 10 bits
  comprise) ; pas de `-pix_fmt`. *(mesuré, RTX A4500, 2026-10-28)*
- Ni `scale` ni `scale_cuda` ne convertissent la plage pleine (`yuvj420p`) :
  valeurs 0-255 gardées, flux étiqueté `pc`. *(mesuré, mire, 2026-10-28)*
- Un flux qui change de paramètres en cours de route (deux encodages collés :
  espace couleur non précisé, puis `tv / bt709`) fait reconstruire les
  filtres. Avec `-hwaccel_output_format cuda`, la reconstruction échoue :
  « Impossible to convert … src: cuda », « Error reinitializing filters! »,
  l'encodage s'arrête au raccord. `-reinit_filter 0` et un `setparams` en tête
  n'y changent rien ; images en mémoire centrale, ça passe. Le décodage seul
  (`-f null`) ne signale rien. IRIS relance alors hors puce
  (`encoder.relancer_hors_puce`). *(mesuré, ffmpeg 8.1.2, RTX A4500,
  2026-10-29)* Avec `vpp_qsv`, le même fichier passe sans reprise, durées
  vidéo et audio identiques à la source *(observé, i5-1135G7)*. Sans aucun filtre (passe vidéo DV, `-hwaccel_output_format
  cuda`), l'arrêt est le même : c'est la reconstruction de la chaîne, pas
  `scale_cuda`, qui échoue *(mesuré, mire HEVC 10 bits collée)*.

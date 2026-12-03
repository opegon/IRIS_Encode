# Suivi : débit d'une 720p agrandie en 1080p — 2026-11-29

**Série terminée le 2026-11-29** (note figée) : 24 points fabriqués, 16 points
sur sources natives (2 SD, 2 vraies 720p), 4 planches. Synthèse en fin de
section « Résultats ».

## Question

Un profil 1080p avec `upscale` activé agrandit une 720p en 1080p par
super-résolution (`core/decision.py:1097`, `decide_video`), puis l'encode au
**palier 1080p du profil** (`core/decision.py:1145`), quel que soit le débit
de la source : une 720p à 1 500k ressortirait à 3 500k en « standard ».
Objectif de l'utilisateur (même que [[2026-11-29-reduction-4k-1080p]]) : taille
optimisée par rapport aux données de la source, sans perte de qualité
ressentie. Deux questions :
1. Quel débit faut-il à la 1080p agrandie ?
2. Vaut-elle mieux que la 720p gardée telle quelle et agrandie par le lecteur ?

Lancé sans nouvelle question, à la suite du banc 4K → 1080p (demande de
l'utilisateur du 2026-11-29).

## Méthode

- Sources **fabriquées** (pas de 720p native disponible au départ) : références
  1080p sans perte du banc SDR de [[2026-11-28-debits-basic]] (60 s FFV1),
  réduites en 1280 px (lanczos) puis compressées comme une 720p WEB :
  `libx264 -preset slow -b:v 2000k -maxrate 3000k -bufsize 4000k`.
  La vraie 1080p reste la référence de VMAF : on mesure ce que la chaîne
  restitue. Limite : une 720p réduite proprement est plus facile qu'une 720p
  native ; les 720p natives en cours de copie serviront à l'œil.
- Points, contre la 1080p d'origine (`vmaf_v0.6.1`) :
  - `lecteur` : 720p agrandie en lanczos, sans réencodage ;
  - `sr` : filtre IRIS (`setparams` BT.709, `libplacebo` + ArtCNN C4F16, une
    passe, `ewa_lanczos`), sans perte ;
  - `sr_hevc` : `sr` encodé en `hevc_nvenc medium main10`, règle IRIS, à
    1 500 / 2 000 / 2 500 / 3 500k.
- Extraits : `redux_clair` (3 480 s), `redux_moyen` (4 500 s), `eeaao_moyen`
  (2 400 s, drone en mouvement), `eeaao_clair` (1 140 s).

## Résultats

Banc lancé le 2026-11-29 à la fin du banc 4K → 1080p. VMAF moyen (1er
centile) contre la 1080p d'origine ; `lecteur` = 720p à ≈ 2 000k gardée
telle quelle :

| Extrait | lecteur | sr (sans perte) | sr 3 500k | sr 2 500k | sr 2 000k | sr 1 500k |
|---|---|---|---|---|---|---|
| redux_clair | 92,83 (83,44) | 94,21 (85,00) | 93,31 (82,74) | 92,67 (81,03) | 91,97 (79,39) | 90,77 (77,08) |
| redux_moyen | 93,17 (89,75) | 93,95 (90,04) | 93,61 (89,53) | 93,39 (89,30) | 93,18 (88,94) | 92,89 (88,41) |
| eeaao_moyen | 94,08 (87,72) | 94,76 (87,77) | 94,42 (86,91) | 94,15 (86,29) | 93,82 (85,11) | 93,27 (82,79) |
| eeaao_clair | 93,38 (88,21) | 94,61 (89,72) | 94,15 (89,46) | 93,83 (88,98) | 93,47 (88,33) | 92,88 (87,68) |

Banc fabriqué complet (24 points) le 2026-11-29. Synthèse VMAF :
- gain de la super-résolution sans perte sur le lecteur : +0,7 à +1,4 ;
- à débit égal (2 000k), SR encodée contre 720p laissée au lecteur :
  −0,9 à +0,1 ; **aucun gain** ;
- à 3 500k (palier standard 1080p, ce qu'IRIS pose aujourd'hui) : +0,3 à
  +0,8, pour 75 % de débit en plus ;
- l'encodage HEVC de la 1080p agrandie perd 0,3 à 0,9 point dès 3 500k :
  la netteté ajoutée par le shader coûte cher à encoder.
Limite : lecteur = lanczos ; un téléviseur agrandit souvent moins bien, ce
que la planche des SD natives doit permettre de juger.

Sources natives copiées par l'utilisateur le 2026-11-29 : ce sont des **SD**,
pas des 720p — `Le.Grand.Tournoi.1996.FRENCH.DVDRip.XViD.avi` (720×400,
MPEG-4 ASP, 1 845k total, 91 min) et `Épisode 03 - Opération Luciole.avi`
(544×448, MPEG-4 ASP, 1 016k total, 48 min). Sans référence HD : planches
seulement (lecteur contre super-résolution, puis débits).

Premier constat (redux_clair) : la super-résolution apporte +1,4 point sans
perte, mais l'encodage en mange la plus grande part ; **à 2 500k et en
dessous, la 1080p agrandie fait moins bien que la 720p (2 000k) laissée au
lecteur**. Seul 3 500k la dépasse, de +0,5, pour 75 % de débit en plus.

## Sources SD natives (préparé)

`banc_sd.py` : extrait de 60 s (*Tournoi* à 1 500 s, *Luciole* à 1 200 s),
cible IRIS 1920×1066 et 1310×1080, colorimétrie BT.601 posée comme
`colorimetrie_source`. Points : `lecteur` (libplacebo ewa_lanczos sans
shader, même chaîne de couleur), `sr` sans perte, `sr` encodé à 3 500 /
2 500 / 2 000 / 1 500k (perte VMAF contre `sr` sans perte, `resultats/sd.jsonl`).
Planches : `banc_sd.py <travail> planches` (lecteur / sr / 2 500k / 1 500k).

Vraies 720p copiées ensuite par l'utilisateur, ajoutées au même script :
`Le petit Baigneur … 1968 HDTV 720p` (1280×720, H.264 ≈ 2 000k vidéo,
BT.709 déclaré ; extrait à 1 800 s → 1920×1080) et `OSS 117 Se Déchaine 1963
NB … BDrip 720p` (1280×768, x264 ≈ 1 500k, **noir et blanc**, sans
étiquette → BT.709 ; extrait à 1 800 s → 1800×1080).

Perte de l'encodage contre `sr` sans perte (VMAF moyen, 1er centile) :

| Extrait | 3 500k | 2 500k | 2 000k | 1 500k |
|---|---|---|---|---|
| tournoi (DVDRip XviD) | 95,07 (85,96) | 92,93 (76,34) | 91,03 (70,11) | 88,78 (64,35) |
| luciole (544×448) | 95,48 (90,50) | 93,48 (86,28) | 92,06 (83,98) | 89,85 (79,69) |
| baigneur (vraie 720p HDTV) | 97,19 (94,04) [3 770k] | 96,56 (92,39) [2 709k] | 95,90 (90,64) [2 142k] | 94,87 (88,32) [1 639k] |

| oss117 (vraie 720p BDrip N&B) | 97,28 (95,10) [3 783k] | 96,68 (93,94) [2 735k] | 96,12 (92,76) [2 195k] | 95,22 (91,25) [1 690k] |

Planches des vraies 720p (`planches/sd_baigneur_2500_1500.png`,
`sd_oss117_…`), regard de Claude :

| Extrait (image) | lecteur | SR sans perte | SR 2 500k | SR 1 500k |
|---|---|---|---|---|
| baigneur (661, foule dans une église, couleur) | déjà propre | visages et barreaux de chaises un peu plus nets | ≈ SR sans perte | un peu plus doux, fumée lissée |
| oss117 (739, intérieur sombre, N&B) | ≈ SR | à peine plus net (dossier de chaise) | ≈ SR | grain un peu lissé |

Sur une vraie 720p, le gain de la super-résolution est **faible à l'œil**,
comme le banc fabriqué le mesurait (+0,7 à +1,4 VMAF sans perte, effacé par
l'encodage à débit égal). Sur une SD, il se voit.

## Synthèse (2026-11-29)

1. **720p → 1080p** : la super-résolution ne paie pas. À débit égal la
   1080p agrandie ne fait pas mieux que la 720p laissée au lecteur ; au
   palier 1080p (3 500k, ce qu'IRIS pose), +0,3 à +0,8 VMAF pour 75 % de
   débit en plus, à peine visible. Proposition (non décidée) : ne pas
   agrandir une 720p, ou ne régler `upscale` que pour les sources SD.
2. **SD (≤ 576 lignes) → 1080p** : le gain se voit (détail fin, contours).
   2 500k le garde presque entier, 1 500k en perd une partie sans faire pire
   que le lecteur. Proposition : débit d'un agrandissement SD ≈ 2 500k, pas
   le palier 1080p.
3. Un agrandissement plus fort est plus cher à encoder : à 3 500k, VMAF
   contre la SR sans perte 95,1–95,5 pour les SD (×2,4–2,7), 97,2–97,3 pour
   les vraies 720p (×1,4–1,5). (Le banc fabriqué mesure autre chose — écart
   à la vraie 1080p — et ne se compare pas chiffre à chiffre.)

*Petit Baigneur* : premier passage faux (549k obtenus pour 3 500k, cadence
déclarée 200 i/s, voir [[2026-11-29-cadence-declaree-fausse]]) ; point retiré
de `sd.jsonl`, extrait refait avec `-r 25`. *OSS 117* : premier lancement en
échec, nom de fichier en Unicode décomposé (« De » + U+0301) ; le script le
trouve désormais par motif.

À comparer au banc fabriqué (perte de 0,3 à 0,9 point seulement à 3 500k) :
une SD agrandie ×2,4–2,7 est **bien plus chère à encoder** (−4,5 à −5 points
dès 3 500k), le shader inventant du détail haute fréquence.

Planches SD (`planches/sd_tournoi_2500_1500.png`, `sd_luciole_…`), image la
plus dégradée à 1 500k, moitié centrale à 1:1, regard de Claude :

| Extrait (image) | lecteur | SR sans perte | SR 2 500k | SR 1 500k |
|---|---|---|---|---|
| tournoi (289, filet, chaîne, visage) | mou, mailles du filet floues, crénelage | net : mailles, maillons, rides du visage | ≈ SR sans perte, filet un peu adouci | filet empâté, visage lissé ; ≈ lecteur en netteté |
| luciole (681, palmiers en ombre chinoise au couchant, dessin animé) | contours mous | contours des palmes nets | ≈ SR sans perte | un peu plus doux, sans bloc |

Contrairement au banc 720p fabriqué, le gain de la super-résolution **se
voit** sur une SD (×2,4–2,7) ; 2 500k le garde presque entier, 1 500k le
perd en partie sur le détail fin (le filet) mais ne fait pas pire que le lecteur.
Travail : même dossier `agrandi\` du scratchpad.

## Où sont les choses

- Script : `resources_files/bancs/scripts/banc_agrandi.py` (utilise `banc.py`).
- Résultats : `resources_files/bancs/resultats/agrandi.jsonl`.
- Travail (effaçable) :
  `D:\_Claude\Scratchpad\claude\aaa390907b04cdca\df4241c5-b325-4e4c-8093-d2c60f2272ec\scratchpad\agrandi\`
  — `seg/` (références, 720p, `lecteur`, `sr`), `out/` (encodages).

## Reprise si la session se coupe

`py -3 -I resources_files/bancs/scripts/banc_agrandi.py <travail>` : refait ce
qui manque (références recopiées depuis l'ancien scratchpad, ou réextraites des
films), saute les points déjà dans `agrandi.jsonl`.

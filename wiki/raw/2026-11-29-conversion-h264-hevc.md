# Suivi : rapport de la conversion H.264 → HEVC (IE-202) — 2026-11-29

**Note de travail en cours**, tenue au fil de la session pour pouvoir reprendre
si elle se coupe. Elle se fige quand la série est finie.

## Question

Cas type de l'utilisateur : H.264 1080p à 4 000k. Avec les paliers retenus
(1080p 2 000 / 3 500 / 5 000k), `core/decision.py` donne :

- basic : 4 000 > 2 200 → CAS 1, HEVC au palier 2 000k ;
- standard : 4 000 > 3 850 (palier + 10 %) → CAS 1, HEVC **3 500k** ;
- high : sous la cible → CAS 1 ter (`cible_conversion_h264`, si
  `convert_h264`), HEVC à 0,70 × 4 000 = 2 800k ; sinon SKIP.

Discontinuité en standard : un H.264 à 3 800k (sous la tolérance) sort à
2 660k, un H.264 à 4 000k à 3 500k. Le CAS 1 ignore le codec. Correction
envisagée : pour un H.264 et `convert_h264`, cible = min(palier, rapport ×
source) aussi au-dessus du palier. **L'utilisateur veut d'abord mesurer le
rapport, en restant conservateur** (le 0,70 du 2026-11-16 est un choix, pas une
mesure : [[codecs-video]]).

## Méthode

Référence = la source H.264 décodée (on ne fait pas mieux que la source).
HEVC `hevc_nvenc -preset medium -profile:v main10`, règle de débit IRIS, à
0,85 / 0,70 / 0,55 du débit source. VMAF (`vmaf_v0.6.1`) moyen et 1er
centile, puis planches sur la pire image (`vignettes.py … h264 …`). Critère
fixé avant la fin du banc : on retient le rapport le plus bas **sans défaut
visible sur aucune planche** ; sinon 0,85.

## Résultats

**Déjà mesuré, banc SDR du 2026-11-28** (`resultats_sdr.jsonl`, mêmes
réglages, H.264 décodé en référence). Débit H.264 de chaque extrait mesuré
ce jour :

| Extrait | H.264 | HEVC 3 500k | HEVC 2 500k |
|---|---|---|---|
| eeaao_sombre | 5 009k | ×0,70 → 96,64 (93,32) | ×0,50 → 96,11 (92,79) |
| eeaao_moyen | 4 975k | ×0,70 → 96,58 (91,92) | ×0,50 → 95,97 (90,48) |
| eeaao_clair | 5 057k | ×0,69 → 96,24 (93,29) | ×0,49 → 95,46 (91,92) |
| redux_sombre | 5 997k | ×0,58 → 95,97 (93,71) | ×0,42 → 95,40 (92,67) |
| redux_moyen | 6 956k | ×0,50 → 95,81 (92,96) | ×0,36 → 95,13 (91,71) |
| redux_clair | 10 144k | ×0,35 → 96,50 (89,49) | ×0,25 → 95,42 (86,65) |

**Planète B** (2024, WEB-DL H.264 1916×800, vidéo 10 022k en moyenne),
`banc_h264.py`, cible = rapport × débit **moyen du film** :

| Extrait (débit local) | ×0,85 (8 500k) | ×0,70 (7 000k) | ×0,55 (5 500k) |
|---|---|---|---|
| h1_lourd, 1 560 s (14 148k) | 95,63 (86,27) | 95,22 (85,00) | 94,66 (83,82) |
| h1_median, 3 180 s (10 442k) | 98,59 (94,81) | 98,40 (93,99) | 98,10 (93,15) |

Planches h1_lourd (scène sombre très granuleuse) : aucun bloc, aucune
bouillie, même à 0,55. Ce qui part est le **grain** : un peu dès 0,85, un peu
plus à 0,70, presque tout à 0,55 (mur sombre en aplat, image 617). La chute du
VMAF dans cette scène mesure ce lissage.

**Sources réelles à 3-5 Mb/s** (`banc_h264.py`, même méthode) :

| Extrait (débit local) | ×0,85 | ×0,70 | ×0,55 |
|---|---|---|---|
| ecole_des_lourd (5 055k ; film 4 971k, quasi constant) | 4 200k : 97,20 (94,00) | 3 500k : 96,93 (93,47) | 2 700k : 96,54 (92,55) |
| ecole_des_median (4 979k) | 96,96 (94,57) | 96,67 (94,14) | 96,23 (93,58) |
| the_2024_lourd (5 060k ; film **2 861k**) | 2 400k : 95,60 (89,65) | 2 000k : 95,05 (88,40) | 1 600k : 94,18 (86,49) |
| the_2024_median (2 608k) | 96,83 (94,22) | 96,64 (93,67) | 96,27 (92,21) |

Débit obtenu : +1 à +9 % de la cible (le plus fort écart sur the_2024_lourd,
scène à 1,8 × le débit moyen du film).

Planches the_2024_lourd (extérieur jour, feuilles mortes, branches nues,
caméra en mouvement) :

| Image | ×0,85 (2 400k) | ×0,70 (2 000k) | ×0,55 (1 600k) |
|---|---|---|---|
| 1529 (tapis de feuilles, toile de jute) | ≈ source, feuilles un peu plus douces | **perte nette** : feuilles empâtées, trame de la jute perdue — début d'aquarelle | — |
| 733 (branches devant façade, gilet en maille) | ≈ source | — | **défaut** : branches en escalier, blocs le long d'une branche, maille lissée |

Premier constat qui compte : sur une source **déjà serrée** (≈ 2,9 Mb/s), le
0,70 se voit sur la texture fine en mouvement ; sur les sources ≥ 5 Mb/s il
ne coûtait que du grain.

**Sources fabriquées à 3-5 Mb/s** (`banc_h264_fab.py`, en cours) : x264
`slow` deux passes à 3 000 / 4 000 / 5 000k depuis h1_lourd, h1_median,
redux_clair, redux_moyen ; puis HEVC à 0,85 / 0,70 / 0,55.

**Sources réelles à 3-5 Mb/s** : copiées par l'utilisateur le 2026-11-29,
`banc_h264.py` lancé (noms d'extraits stables tirés du fichier : `ecole_des_*`,
`the_2024_*` ; `h1_*` reste Planète B). Écartés par le filtre ≥ 1 800 px :
*Time Wars* (720p WEB-DL, 1484×620), *La Servante écarlate* et *Final
Fantasy* (DVDRip SD).

## Consigne de restitution (utilisateur, 2026-11-29)

« Note bien tout. » Une fois les données rassemblées : **rapport** avec les
titres neutralisés, comme pour les paliers des profils
(`resultats/courbes_debit.html`). Puis document indépendant du dépôt
« Détermination du bon débit », référencé par `README.md` (suivi : IE-207 dans
`D:\_Claude\TODO.md`).

Correspondance (interne, ne pas publier) :

| Source | Libellé neutre |
|---|---|
| Everything Everywhere (France.TV, H.264 CBR 5 Mb/s) | Vidéo WEB 1080p SDR, H.264 à débit constant 5 Mb/s |
| Redux Redux (WEB-DL H.264 7,4 Mb/s) | Vidéo WEB-DL 1080p SDR, H.264 7 Mb/s |
| Planète B (WEB-DL H.264 10 Mb/s) | Vidéo WEB-DL 1080p SDR, H.264 10 Mb/s, grain marqué |
| L'école des espions (WEB H.264 5,6 Mb/s) | Vidéo WEB 1080p SDR, H.264 ≈ 5 Mb/s |
| The G (WEB H.264 3,2 Mb/s) | Vidéo WEB 1080p SDR, H.264 ≈ 3 Mb/s |
| Sources fabriquées | H.264 x264 `slow` 2 passes à 3 / 4 / 5 Mb/s, tiré d'une WEB-DL |

**Sources fabriquées, résultats** (`resultats/h264_fab.jsonl`, 36 points) et
planches : voir le rapport. Planches regardées le 2026-11-29 :

| Id rapport | Fichier (`scripts/planches/`) | Image |
|---|---|---|
| A-1 | `h264_h1_lourd_8500_7000.png`, `…_8500_5500.png` | 871, 617 |
| B-1 | `h264_ecole_des_lourd_4200_3500.png` | 131 |
| B-2 | `h264_ecole_des_lourd_4200_2700.png` | 1433 |
| C-1 | `h264_the_2024_lourd_2400_2000.png`, `…_2400_1600_i1529.png` | 1529 |
| C-2 | `h264_the_2024_lourd_2400_1600.png`, `…_2400_2000_i733.png` | 733 |
| F3-1 | `h264_x3k_pb_median_2600_2100.png`, `…_2600_1700.png` | 847 |
| F3-2 | `h264_x3k_redux_clair_2600_2100.png` | 198 |
| F4-1 | `h264_x4k_pb_median_3400_2800.png` | 843 |

Correspondance des Id de source du rapport : A = Planète B, B = L'école des
espions (logo France 3 et « -10 » visibles sur les planches : ne pas publier),
C = The G, D = Everything Everywhere, E = Redux Redux.

## Synthèse (2026-11-29)

Rapport : `IRIS_Encode/rapport_conversion_h264_2026-11-29.md` (titres
neutralisés, courbes `resultats/h264_{p1,moyen,regle}_{fr,en}.svg` par
`scripts/courbes_h264.py`). Conclusion : **0,85** est le seul rapport sans
défaut visible sur aucune planche ; 0,70 se voit sur les sources ≤ 4 Mb/s
(C-1, F3-1, F4-1), pas au-dessus de 5 Mb/s ; 0,55 casse dès que la source est
serrée. Avec la règle `min(palier ; r × source)`, r ne joue qu'entre le
plancher et palier ÷ r, soit la zone des sources serrées. **Non décidé** :
rapport, règle continue, plancher 2 500k, `convert_h264` par défaut (rapport
§ 7).

**Décisions de l'utilisateur (2026-11-29)** :
1. Rapport 0,85 sous 5 Mb/s, 0,70 au-dessus. Pour éviter le saut à 5 Mb/s
   (profil high : 4 900k → 4 165k mais 5 100k → 3 570k), lissage accepté :
   `cible = min(palier ; max(0,70 × s ; min(0,85 × s ; 4 250k)))`.
2. Règle continue acceptée : la même formule pour tout H.264 avec
   `convert_h264`, que la source soit au-dessus ou au-dessous de palier
   + 10 % (le CAS 1 ne prend plus le palier tel quel pour un H.264).
3. Plancher : à mesurer. Banc lancé : x264 à 2 000 et 2 500k depuis les
   quatre maîtres, HEVC à 0,85 (`banc_h264_fab.py … 2000,2500 0.85`).
4. `convert_h264` activé par défaut dans les profils livrés (avec IE-208).

**Banc du plancher (fait)** : `h264_fab.jsonl`, sources x2k / x2.5k. 1er
centile VMAF à 0,85 sur pb_median : 88,6 (3 000k) → 84,9 (2 500k) → 80,7
(2 000k). Planches image 847 (pb_median) et 229 (redux_clair) : traînées
verticales dans le pointillé dès 2 500k → 2 100k, fortes à 2 000k. Passe de vérification à
2 750k (x2.75k_*) : p1 86,35 sur pb_median, traînées déjà visibles (moins
qu'à 2 500k) ; broussailles ≈ source. La source réelle C (2 861k) passait
à 0,85. Recommandé : plancher 3 000k
(rapport § 10). **Décidé par l'utilisateur : plancher 3 000k.**

## Où sont les choses

Scripts et résultats durables : `resources_files/bancs/` — `banc_h264.py`,
`banc_h264_fab.py`, `resultats/h264.jsonl`, `resultats/h264_fab.jsonl`,
`scripts/planches/h264_*.png`. `vignettes.py` : mode `h264` ajouté ; largeur
des cases paire et bandeau à la largeur des rangées (une image de 1 916 px
cassait l'assemblage).

Données de travail (scratchpad, effaçable) :
`D:\_Claude\Scratchpad\claude\aaa390907b04cdca\a08d3282-e322-435c-86a2-ae2f01d0089d\scratchpad\h264\`
(`seg/` références et H.264 fabriqués, `out/` encodages). Les références
Redux viennent du travail du banc SDR :
`…\562a1ad6-0946-49af-9c12-a493374d9111\scratchpad\debits\sdr\seg\`.

Suite : palier 720p, jamais mesuré, [[2026-11-29-palier-720p]].

Document public (titres neutralisés) : `docs/determination-debit.md` (EN) et
`.fr.md` (FR), courbes `docs/img/` par `scripts/courbes_doc.py` (paliers,
réduction, agrandissement, règle H.264, plancher, rapports).

## Reprise

1. `py -3 -I scripts/banc_h264_fab.py <travail h264> <travail debits>` :
   reprend (points déjà dans `h264_fab.jsonl` sautés, H.264 fabriqués gardés).
2. Sources réelles : `py -3 -I scripts/banc_h264.py <travail h264>`.
3. Planches : `py -3 -I scripts/vignettes.py <travail h264> h264 <extrait>
   <kbps 0,85> <kbps 0,70|0,55>`.

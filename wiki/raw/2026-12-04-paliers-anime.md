# Banc : paliers de débit du profil Anime — 2026-12-04

## Question

L'utilisateur prépare un profil « Anime » à côté de Film et Série. Il encodait
l'animation à 2 000 ou 2 200k, sans mesure. Quels paliers basic / standard /
high ?

## Méthode

`resources_files/bancs/scripts/banc_anime.py` (étapes `carte`, `refs`, `1080`,
`720`), RTX A4500, ffmpeg du poste.

- Carte de chaque source : débit (paquets) et luminance (images clés,
  `signalstats`) par fenêtre de 60 s, pas de 30 s, hors générique (épisode :
  3 min au début, 2,5 min à la fin ; film : 5 et 10 min). Retient la minute la
  plus lourde, une scène sombre (luminance > 25), une minute médiane.
- Références FFV1 ; 4K HDR10 réduites en 1080p (`scale=1920:-2:lanczos`, PQ
  conservé).
- 1080p : `hevc_nvenc -preset medium -profile:v main10`, VBR, maxrate 1,5 ×,
  bufsize 2 × maxrate ; VMAF `vmaf_v0.6.1` + PSNR en 10 bits, apparié par rang
  d'image.
- 720p : `h264_nvenc` high, `yuv420p` ; VMAF après agrandissement bicubique à
  1080 lignes.
- CAMBI (`libvmaf feature=name=cambi`) : calculé **sur la première entrée
  seulement**, et **en 8 bits**. Essai : la même référence 8 bits donne 3,85 en
  `yuv420p10le` et 1,30 en `yuv420p` (ses marches de 8 bits lues comme du
  banding). *(mesuré)*

Premier lancement à 60 s, tous extraits, 11 débits : ≈ 80 s par point, ≈ 10 h.
Arrêté pendant les références et **resserré pour tenir en une heure** :
extraits de 30 s (début de la fenêtre retenue), `n_subsample=2`, extraits et
débits réduits. Durée réelle : ≈ 55 min, ≈ 28 s par point.

## Sources

| Nom | Titre | Vidéo | Famille | Extraits |
|---|---|---|---|---|
| edge1 | *Cyberpunk Edgerunners* E01, WEB x264 | 1080p H.264, 2,7 Mb/s | 2D (témoin) | lourde |
| hazbin1 | *Hazbin Hotel* E01, WEB | 1080p H.264, 6,1 Mb/s | 2D | lourde, sombre |
| primal2 | *Primal* S02E01, WEB-DL | 1920×816 H.264, 8,3 Mb/s | 2D | lourde, sombre |
| nimh | *The Secret of NIMH* (1982), BluRay x264 | 1920×1040 H.264, 5,8 Mb/s | grain | lourde, sombre |
| roi | *Le Roi et l'Oiseau* (1980), BluRay réencodé HEVC | 1488×1080 HEVC 8 bits, 2,6 Mb/s | 2D (témoin) | lourde |
| gundam | *Gundam Requiem for Vengeance* E01, NF WEB | 1080p HEVC 10 bits, 2,0 Mb/s | 3D (témoin) | lourde |
| dragon3 | *Dragons 3*, HDLight x264 | 1920×816 H.264, 2,5 Mb/s | 3D (témoin) | lourde |
| nezha | *New Gods: Nezha Reborn*, WEB x264 | 1080p H.264, 4,6 Mb/s | 3D | lourde, sombre |
| arcane | *Arcane* S01E07, UHD BluRay remux, DV + HDR10 | 2160p HEVC 10 bits, 92,8 Mb/s | 2D (peint) | lourde |
| rohirrim | *The War of the Rohirrim*, WEBRip x265, HDR10 | 3840×1606 HEVC, 3,1 Mb/s | grain | lourde |
| mars | *Mars Express*, UHD réencodé AV1, HDR10 | 3840×1920 AV1, 5,6 Mb/s | 2D | lourde |
| wallace | *Wallace et Gromit, la Palme de la vengeance*, WEB-DL 720p | 1280×720 H.264, 5,0 Mb/s | 720p natif | lourde |
| luciole | « Opération Luciole », DVDRip | 544×448 MPEG-4, 0,9 Mb/s | SD natif | lourde |

Écartés : *Lupin III* (déjà réencodé par IRIS), *Primal* S03 (HEVC 1,5 et
2,2 Mb/s), *Final Fantasy* DVDRip, seconds épisodes d'Edgerunners et Hazbin
Hotel (temps de banc).

## Résultats 1080p (moyenne des extraits)

| Cible | 2D : moyen | 2D : 1 % pires | Grain/3D : moyen | Grain/3D : 1 % pires |
|---|---|---|---|---|
| 1 200k | 93,29 | 78,07 | 79,65 | 60,04 |
| 1 500k | 94,59 | 81,20 | 82,75 | 63,56 |
| 2 000k | 95,90 | 85,29 | 86,95 | 70,33 |
| 2 200k | 96,21 | 86,60 | 88,05 | 72,21 |
| 2 500k | 96,57 | 87,63 | 89,51 | 74,90 |
| 3 500k | 97,32 | 90,21 | 92,79 | 80,76 |

2D : edge1, hazbin1 ×2, primal2 ×2, roi, arcane, mars (8). Grain/3D : nimh ×2,
rohirrim, nezha ×2, gundam, dragon3 (7). Détail par extrait :
`resources_files/bancs/resultats/anime_1080.jsonl`.

CAMBI des encodages : 1,2 à 1,6 en moyenne de 1 200 à 3 500k, au plus 4,0
(primal2 lourde, 3,5 à 3 500k) ; presque insensible au débit. *(mesuré)*

## Résultats 720p (VMAF moyen)

| Extrait | 1 000k | 1 500k | 2 000k | 3 000k |
|---|---|---|---|---|
| hazbin1 lourde réduite | 91,79 | 96,30 | 97,74 | 98,74 |
| nimh lourde réduite | 74,94 | 79,57 | 82,68 | 86,52 |
| wallace | 93,20 | 94,54 | 95,16 | 95,61 |
| luciole | 80,66 | 89,03 | 93,96 | 98,70 |

CAMBI 720p : référence mesurée à sa définition, encodage après agrandissement
à 1080 lignes — les deux ne se comparent pas entre eux.

## Planches (`vignettes.py anime …`)

- edge1 lourde, 2 500/2 000 et 2 000/1 500 : trame en points sur un effet
  lumineux, empâtée par plaques aux trois débits ; pas d'écart net.
- hazbin1 sombre, 2 500/2 000 : bruit façon VHS effacé aux deux débits ;
  traits et aplats intacts.
- nezha lourde, 3 500/2 000 : flammes en 3D empâtées à 2 000k ; 3 500k
  indiscernable de la référence.

## Décision de l'utilisateur

Paliers du profil Série : 1080p 2 000 / 2 500 / 3 500k, 720p 1 500 / 2 000 /
2 500k. Documenté en v0.9.3.26 (`docs/determination-debit*.md` § 5,
`docs/conception-debits.md` § 12). Le profil n'est pas encore livré.

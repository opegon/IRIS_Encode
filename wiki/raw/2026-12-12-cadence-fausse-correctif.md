# Cadence déclarée fausse : essai dans IRIS et correctif — 2026-12-12

Suite de [[2026-11-29-cadence-declaree-fausse]]. ffmpeg de `bin/`, RTX A4500,
*Le petit Baigneur* (H.264 720p, 200 i/s déclarées, 25 réelles).

## Dans la chaîne d'IRIS

`scan` → `decide` → `build_command`, 60 s à partir de 1 800 s, `h264_nvenc`,
cible 1 000k :

| Version | Cadence retenue | Images estimées (film) | Sortie | Débit obtenu |
|---|---|---|---|---|
| 0.9.3.32 | 200/1 | 1 069 601 | 200/1, 1 500 images | **144k** |
| 0.9.3.33 | 25/1 | 133 700 | 25/1, 1 500 images | **1 086k** |

## Flux brut

30 s, `hevc_nvenc` 1 000k, `-f hevc` (la passe vidéo du Dolby Vision) :

| Commande | Images sorties (750 attendues) |
|---|---|
| telle quelle | **5 999** |
| avec `-r 25` | 750 |

Un flux brut n'a pas d'horodatage : ffmpeg y redouble les images pour tenir la
cadence déclarée. En Matroska il ne le fait pas, seul le débit est faux.

## Relevé sur la collection de test

135 fichiers de `resources_files/` (dont `vidtests/`), cadence déclarée contre
écart médian de 100 paquets au milieu du fichier : une seule contradiction, le
fichier ci-dessus. Toutes les autres sources déclarent 60 i/s au plus. La
moyenne brute de la fenêtre, elle, trompe (21,2 pour 24 sur un HEVC, 16,4 pour
25 sur un AVI) : images B manquantes aux bords, ou fenêtre à trou. Coût : 0,1 à
0,5 s par lecture, fichiers sur disque local.

---
type: entite
categorie: outil
maj: 2026-12-19
sources:
  - "[[source-2026-12-19-read-intervals]]"
  - "[[source-2026-12-15-sous-titre-long-sans-duration]]"
  - "[[source-spec]]"
  - "[[source-changelog]]"
  - "[[source-2026-09-24-diagnostic]]"
---

# ffprobe

Analyse des fichiers. Livré avec [[ffmpeg]], même version. Outil **essentiel**.

## Débit vidéo

`bit_rate` du flux vidéo est presque toujours **absent en Matroska**. Ordre
fiable :

1. `bit_rate` du flux ;
2. tag `BPS` posé par [[mkvmerge]], exact **seulement si mkvmerge a écrit le
   fichier en dernier** : [[ffmpeg]] (8.1.2 vérifié) recopie `BPS` et
   `NUMBER_OF_BYTES` de la source sans les recalculer. Un tag qui dépasse le
   débit du conteneur est périmé et écarté (v0.9.3.1, IE-199) ; un tag périmé
   mais plausible ne se détecte pas. Depuis v0.9.3.1, IRIS vide ces tags sur
   les pistes qu'il réencode (`-metadata:s:v:0 BPS=` : une valeur vide retire
   le tag, vérifié en 8.1.2). Le tag `ENCODER` du conteneur ne dit pas
   qui a écrit en dernier : un remux mkvmerge garde le `Lavf…` d'origine ;
3. débit du conteneur **moins** chaque piste non vidéo, résolues de la même
   façon (`bit_rate`, `BPS`, `NUMBER_OF_BYTES ÷ DURATION`).

Le `bit_rate` du format vaut taille ÷ `format.duration`, durée de la piste la
plus longue, sous-titres compris. Un sous-titre qui dépasse l'image l'abaisse :
Genius S01E10, 10 013k de conteneur sur 3 219 s, soit 8 733k de vidéo après
soustraction, pour 9 446k à la somme des paquets vidéo sur les 3 004 s de
l'image *(mesuré, [[source-2026-12-15-sous-titre-long-sans-duration]])*. IRIS
reprend la taille sur la durée de l'image et du son : 9 448k (v0.9.3.38,
IE-216).

Une pochette embarquée (second flux vidéo) ne se soustrait pas. Un TrueHD ou
DTS-HD MA n'annonce jamais de `bit_rate`. Pourquoi c'est important :
[[codecs-video#Mesurer le débit vidéo]].

## Champs utiles

| Besoin | Commande ou champ |
|---|---|
| Sous-profil Dolby Vision | `-show_entries stream_side_data=dv_profile,dv_bl_signal_compatibility_id` |
| Horodatages | `-select_streams v:0 -read_intervals "%+2" -show_entries packet=pts_time,dts_time,flags` |
| Nombre d'images | `-count_packets` puis `nb_read_packets` |
| Variante DTS | champ `profile` (« DTS-HD MA »), pas `codec_name` (toujours `dts`) |
| Métadonnées HDR10 | SEI du flux : master display, MaxCLL ([[hdr-dolby-vision]]) |
| Tag HEVC en MP4 | `codec_tag_string` (`hev1`, `hvc1`) |

Numérotation **par type** (`a:0`, `s:2`), incompatible avec l'ID global de
[[mkvmerge]].

## Compter les NAL d'un flux HEVC

Extraire en Annex-B avec `hevc_mp4toannexb`, parcourir les codes de début
`00 00 01`, type = `(octet suivant >> 1) & 0x3F`. RPU Dolby Vision = 62,
couche d'amélioration = 63, SEI préfixe = 39. Méthode employée dans
[[source-2026-09-24-diagnostic]].

## Piège d'encodage

Sa sortie est en UTF-8 : la lire en cp1252 fait disparaître un fichier de la
liste sans message ([[sous-processus]]).

## Intervalles de lecture

- `-read_intervals` recule à l'image clé qui précède l'instant demandé. Une
  longueur relative (`617%+60`) se compte **depuis cette image clé** : la fin
  manque. Une fin absolue (`617%677`) lit jusqu'au bout. *(mesuré le
  2026-12-19, IE-219)*

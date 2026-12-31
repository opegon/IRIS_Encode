---
type: concept
maj: 2026-12-31
sources:
  - "[[source-spec]]"
  - "[[source-2026-09-30-hev1-hvc1]]"
  - "[[source-changelog]]"
  - "[[source-2026-09-24-diagnostic]]"
---

# Conteneurs

## MP4 contre Matroska

| | MP4 | MKV |
|---|---|---|
| Sous-titres image (PGS, VobSub) | ✗ | ✓ |
| ASS / SSA stylés | ✗ | ✓ |
| Audio sans perte (TrueHD, DTS-HD MA) | ✗ (en pratique) | ✓ |
| SRT | en `mov_text` | tel quel |
| Écrit par | ffmpeg | mkvmerge (n'écrit **que** du Matroska), ffmpeg |
| Lecteurs | les plus stricts l'acceptent | « capricieux » sur le client LG webOS *(observé, README)* |

Politique d'IRIS (`container = "auto"`) : **MP4 quand tout y tient, MKV quand
quelque chose serait perdu**. Conséquence à connaître : une source WEB-DL en
E-AC3 + SRT sort en MP4, même traitée par un retrait du Dolby Vision. Une
piste greffée n'impose le MKV que si son codec l'exige (ASS, PGS) ; un mux
seul (rien à réencoder) sort toujours en MKV, le format de mkvmerge (spec
§ 8.6, corrigé en v0.8.9.97). Un Dolby Vision conservé, copié ou
réencodé, sort en MP4 `hvc1` avec sa boîte `dvcC` depuis la v0.8.9.57
(IE-108) : le G3 le lit en lecture directe, alors que le MKV plante l'appli
([[hdr-dolby-vision]], [[lg-oled-g3]]). Détail : spec § 7.4 et § 8.6.

## Horodatages

Les problèmes d'horodatage produisent des fichiers **parfaits sur PC,
illisibles sur téléviseur** : les lecteurs de bureau (mpv, VLC) normalisent
en silence, les décodeurs matériels pas toujours. *(observé)*

- **Un flux brut (Annex-B, `.hevc`) n'a aucun horodatage.**
  - mkvmerge les reconstitue correctement, avec `--default-duration 0:<fps>p`.
    *(mesuré : paquets identiques à la source)*
  - ffmpeg vers MP4, même avec `-r`, écrit PTS = DTS sur chaque image
    (« pts has no value »). Faux dès qu'il y a des images B.
    *(mesuré, v0.8.8.15)*
  - **Ne jamais muxer un flux brut en MP4 avec ffmpeg** : partir d'un fichier
    conteneurisé, qui porte ses horodatages.
- **DTS négatifs en tête.** Un flux à images B commence avec des DTS négatifs.
  Le muxeur MP4 sait les porter (liste d'éditions), à condition de recevoir de
  vrais horodatages. Sur un flux brut, il jetait les premières images
  (2 268 sur 2 270). *(mesuré, v0.8.1.20)*
- **`start_time` décalé.** Un `-itsoffset` négatif fait refuser à ffmpeg des
  horodatages négatifs : il décale **tout le fichier** (vidéo à
  `start_time = 2.5 s` pour −2 500 ms). Certains décodeurs de téléviseur
  refusent la lecture. Traduire un décalage négatif en `-ss` sur l'entrée du
  donneur. *(mesuré, v0.8.1.0)*

## Chapitres

ffprobe voit, sur un MP4 issu d'une source chapitrée, un flux de plus que
demandé : `bin_data`, `codec_tag_string=text`, `handler_name=SubtitleHandler`,
une trame par chapitre. **C'est la piste de chapitres** : le MP4 ne sait porter
les chapitres que sous forme de piste texte QuickTime. `-map_chapters -1` la
fait disparaître, et les chapitres avec. *(mesuré, v0.8.2.9)*

## Tag HEVC en MP4 : `hev1` ou `hvc1`

ffmpeg écrit **`hev1`** par défaut pour du HEVC en MP4 (paramètres VPS/SPS/PPS
dans le flux). Les sources WEB-DL MP4 le portent aussi (Film D). *(mesuré)*

`hvc1` (paramètres dans l'en-tête seulement) est exigé par les lecteurs
Apple. Sur le [[lg-oled-g3|G3]] via Jellyfin, les deux passent en **lecture
directe**, sauts quasi instantanés : même fichier, seule l'étiquette changée,
en SDR comme en HDR10. *(observé, 2026-09-30)*

IRIS écrit donc **`hvc1`** sur toutes ses sorties HEVC en MP4 depuis la
v0.8.9.39 (`-tag:v hvc1`, sans effet sur le flux). *(mesuré : `ffprobe` →
`hevc,hvc1`)*

**Piège : `hvc1` sur une copie dont l'en-tête est vide (IE-205).** Certains
WEB-DL (MKV ou MP4 venus de `hev1`) ont une `hvcC` réduite à ses 23 octets
fixes, sans aucun tableau VPS/SPS/PPS : `ffprobe` → `extradata_size=23`.
Recopiés en MP4 sous `-tag:v hvc1`, ffmpeg 8.1.2 écrit une `hvcC` **de
8 octets** (vide : ni paramètres, ni taille des préfixes de NAL), **code de
retour 0** ; plus rien ne lit le fichier, ffprobe compris (`extract_extradata:
No start code is found` → `Invalid data found`), et mkvmerge n'y voit pas de
vidéo. Sous `hev1`, ou en sortie MKV, l'en-tête vide reste lisible. Remède
mesuré : `-bsf:v hevc_mp4toannexb` sur la copie — depuis l'Annex B, le muxeur
MP4 reconstruit une `hvcC` complète. Le filtre `dovi_rpu=strip=1` (retrait DV)
en fait autant de lui-même : le retrait DV vers MP4 n'a pas le défaut. *(mesuré, 2026-11-24, source fabriquée
et sortie réelle de *3 Body Problem* S01E01)* Les images restent intactes,
paramètres compris dans le premier échantillon : `outils/reparer_hvcc.py`
refait la boîte et recale les `stco`.

## Réécrire un MKV

mkvmerge ne sait pas ajouter une piste **en place** : il réécrit le conteneur
entier. Un film de 30 Go veut dire une copie complète, une à trois minutes sur
SSD, et la place pour les deux fichiers le temps de l'opération. *(mesuré)*

Les intermédiaires volumineux (flux bruts, pistes audio) s'écrivent **à côté
de la source**, sur le même volume, pas dans le dossier temporaire du système.

## Coller des parties

`mkvmerge fichier1 + fichier2` : le `+` **enchaîne** en recalant les
horodatages de chaque partie. Sans lui, mkvmerge **superpose** les pistes.
Le démultiplexeur `concat` de ffmpeg exige des paramètres de flux strictement
identiques et gère mal les pistes multiples. *(documenté, spec § 9bis)*

mkvmerge refuse d'apparier des codecs ou des définitions différents. Si une
partie porte plus ou moins de pistes, il n'apparie que les rangs communs,
**sans refuser**. Deux parties inversées donnent un fichier de la bonne durée,
donc faux sans que rien ne le signale.

## AVI au fourcc nul

Un AVI peut porter du HEVC en Annex B sans le déclarer (fourcc `0x0000`) :
ffprobe y voit un flux `rawvideo` (`bgr24`, débit absurde pour de l'image
brute), et ffmpeg n'en décode aucune image — « Conversion failed! » après
`frame=0`. Le premier paquet le trahit (`00 00 00 01 40 01`, un VPS HEVC).
`-c:v hevc` **avant** `-i` répare l'encodage comme la recopie ; ffprobe, lui,
refuse `-codec:v hevc` sur ce flux (« Codec type or id mismatches »). Mesuré
sous ffmpeg 8.1.2 sur un concert en AVI (v0.9.1.11).

## Matroska troué

Un MKV incomplet garde sa taille, ses trous remplis de zéros. Mesuré sur un épisode
(26 trous multiples de 4 Mio, 38 % du fichier, 41 % de la durée), ffmpeg 8.1.3 :

- le démultiplexeur écrit une ligne par trou, « 0x00 at pos N … invalid as first byte
  of an EBML number », et reprend plus loin ;
- **audio recopié** : le paquet AC-3 coupé fait échouer le multiplexeur MP4
  (« Error submitting a packet to the muxer », « Conversion failed! ») ;
- **audio converti** : code 0, durée intacte, passages perdus. Ni le code ni la durée
  ne le montrent ;
- mpv saute le trou sans s'arrêter (« Corrupt file detected. Trying to resync ») ;
- mkvmerge aussi, code 1 : son MKV se convertit, sans rien récupérer.

## Titre global

- **ffmpeg et mkvmerge recopient le titre de la source** (mkvmerge même
  quand la source n'est que la deuxième entrée, derrière un flux brut). Celui
  d'une release décrit la release : une sortie 1080p HDR10 s'annonçait
  « … 2160p DOLBY VISION … x265-QTZ ». `-metadata title=` (ffmpeg) et
  `--title ""` (mkvmerge) le retirent, en MP4 comme en Matroska ; sans titre,
  les lecteurs affichent le nom du fichier. *(mesuré, ffmpeg 8.1.2, IE-198)*
- **« UDTA parsing failed retrying raw »** (ffmpeg 8.1.2, à la lecture d'un
  MP4) vient du **titre d'une piste**, que ffmpeg écrit dans une boîte `name`
  du `udta` de la piste — pas du titre global : un MP4 fabriqué de zéro avec
  une seule piste audio titrée suffit, le retirer le fait taire. Le titre est
  relu (ffprobe le rend sous `name`) : l'avertissement est sans effet.
  *(mesuré 2026-11-14)*
- **Un nom de piste se perd de MP4 à MP4** : écrit depuis `title`, relu sous
  `name`, et ffmpeg ne recopie pas `name` vers la boîte ; seul un
  `-metadata:s:a:N title=…` explicite le garde. Vers le Matroska, il finit en
  étiquette `NAME`, pas en titre. Constaté sur une sortie 1080p tirée d'un MP4
  IRIS : 7 pistes, plus aucun nom. Corrigé en v0.9.3.53 (IE-230).
  Jellyfin 12.4 affiche bien le `name` d'un MP4. *(mesuré 2026-12-28, ffmpeg 8.1.2)*
  mkvmerge, lui, lit ce `name` et le garde.
- **Un MP4 se renomme sans réécrire ses données** : écrire en fin de fichier une
  copie du `moov` avec les noms ajoutés, puis changer le type de l'ancien en
  `free`. Le `mdat` ne bouge pas, ses adresses restent justes ; flux identiques,
  noms relus. Prix : l'index passe en fin de fichier (`faststart` perdu).
  *(mesuré 2026-12-29 sur un MP4 factice de 60 s, ffmpeg 8.1.2 ; ni gros
  fichier, ni Dolby Vision, ni téléviseur essayés)*

## MP4 coupé en cours d'écriture

ffmpeg écrit l'index (`moov`) à la fin : tué avant, il laisse un MP4 que rien ne lit,
« moov atom not found » (*mesuré* le 2026-12-31, ffmpeg tué pendant l'encodage). Six
sorties de ce genre ont été trouvées dans la bibliothèque le 2026-12-30 ; les originaux
avaient survécu à la coupure. Depuis la v0.9.3.54 la sortie s'écrit sous
`.iris_encours` (IE-232).

Sous Windows, renommer un fichier en lui-même échoue tant que ffmpeg l'écrit et
réussit une fois ffmpeg mort (*mesuré*, disque local) : c'est ainsi qu'IRIS distingue
un encodage en cours ailleurs du reste d'une coupure.

## Voir aussi

[[ffmpeg]] · [[mkvmerge]] · [[lg-oled-g3]] · [[sous-titres]] · [[audio]] · [[hdr-dolby-vision]]

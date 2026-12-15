---
type: entite
categorie: outil
maj: 2026-12-15
sources:
  - "[[source-2026-12-15-sous-titre-long-sans-duration]]"
  - "[[source-2026-11-13-sous-titres-81]]"
  - "[[source-spec]]"
  - "[[source-2026-10-08-disques]]"
  - "[[source-changelog]]"
  - "[[source-2026-09-24-diagnostic]]"
---

# mkvmerge

Remux Matroska (MKVToolNix). Outil **optionnel** : greffe de pistes, collage,
retrait et réencodage Dolby Vision. N'écrit **que** du Matroska.

Version en place : v103.0 (`bin/`, relevé le 2026-11-13 ; v102.0 au
2026-09-24). ZIP officiel statique, sans DLL, 22 Mo. Licence GPL-2.0.

## Comportements à connaître

- **`--gui-mode`**, absent de `--help`, fonctionne : il émet
  `#GUI#progress N%` et `#GUI#error <message>` sur stdout.
- **ID global** des pistes (vidéo, audio, sous-titres confondus), là où
  [[ffprobe]] compte par type. Une piste audio unique est `id=1` ici, `a:0`
  chez ffprobe. Ne jamais croiser les deux sans traduction. *(mesuré)*
- `mkvmerge -J` décrit un fichier en JSON. À mettre en cache par (chemin,
  taille, date) : vingt traductions d'index lançaient vingt-six processus.
  *(mesuré, IE-55)*
- **Reconstitue les horodatages d'un flux brut** avec
  `--default-duration 0:<fps>p` : sortie aux paquets identiques à la source.
  *(mesuré, [[source-2026-09-24-diagnostic]])*
- **Pose d'office le drapeau « par défaut »** sur le premier sous-titre qu'on
  lui donne. Émettre `--default-track-flag TID:0`. *(mesuré, [[sous-titres]])*
- `--sync TID:<ms>,<num>/<den>` : décalage et étirement
  ([[synchronisation]]).
- Donneur : `--no-video --no-subtitles` si seul l'audio est voulu, sinon il
  entre en entier.
- **Réécrit tout le conteneur** : pas d'ajout en place. 30 Go veut dire une
  copie complète, une à trois minutes sur SSD, et la place pour deux fichiers.
- **`a.mkv + b.mkv`** enchaîne (collage) ; sans le `+`, les pistes se
  superposent. Refuse d'apparier des codecs ou définitions différents ;
  n'apparie que les rangs communs si le nombre de pistes diffère, **sans
  refuser** ([[conteneurs#Coller des parties]]).
- Pose les tags de statistiques `BPS`, `NUMBER_OF_BYTES`, `DURATION` :
  seule source du débit d'une piste sans perte ([[audio]]).
  `--disable-track-statistics-tags` les supprime, mais **reprend** ceux d'un
  MKV en entrée (ffmpeg en écrit toujours) : pour fabriquer un Matroska sans
  `DURATION`, partir d'un MP4. Certaines releases n'en ont aucun *(mesuré,
  [[source-2026-12-15-sous-titre-long-sans-duration]])*.
- Sur un `.m2ts` de Blu-ray, lit les langues dans le `.clpi` voisin, là où
  ffprobe n'en donne aucune (*mesuré*, [[disques-optiques]]).
- **`--chapters <playlist>.mpls`** lit les marques de chapitre d'une playlist de
  Blu-ray : trois marques à 0, 2 et 4 s donnent trois chapitres « Chapter 01 »
  à « 03 » sur un Matroska de 5 s, la dernière fermée à la fin du fichier
  (*mesuré*, mkvmerge v102.0, playlist de synthèse, 2026-10-09). Un `.m2ts` seul
  n'en porte aucun ([[disques-optiques]]).
- **Un `.srt` à BOM UTF-16 est lu juste quel que soit `--sub-charset`**
  (absent, `UTF-16` ou `CP1252`) : le BOM l'emporte, à l'inverse de ffmpeg
  ([[ffmpeg#Comportements à connaître]]). *(mesuré, v103.0, 2026-11-13,
  [[source-2026-11-13-sous-titres-81]])*
- **Convertit seul le `mov_text` d'un MP4** : `-J` le nomme « Timed Text »,
  et le Matroska produit le porte en SubRip. *(mesuré, v103.0, 2026-11-13)*

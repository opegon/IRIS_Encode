---
type: source
maj: 2026-12-15
ingere: 2026-12-15
---

# Source : sous-titre plus long que l'image, sans étiquette DURATION

**Où** : [[2026-12-15-sous-titre-long-sans-duration]],
[[2026-12-15-debit-video-duree-image]]
**Nature** : mesures de la session, ffmpeg / ffprobe et mkvmerge du `bin/`,
sur un épisode réel rapporté par l'utilisateur et sur un fichier fabriqué

Le correctif d'IE-211 lisait la durée des pistes d'image et de son dans
ffprobe ou dans l'étiquette Matroska `DURATION`. Une release qui n'a pas ces
étiquettes (Genius S01E10, CiELOS) n'en donne aucune : la durée du conteneur,
allongée de 215 s par un sous-titre, restait la durée attendue, et la sortie
MP4 complète était effacée. Un MKV écrit par ffmpeg porte toujours des
`DURATION`, que mkvmerge reprend : pour fabriquer le cas, passer par un MP4.
Corrigé en v0.9.3.37 (IE-215) : la fin des derniers paquets se mesure.

La même durée de conteneur abaissait le débit vidéo déduit du conteneur :
8 733k pour 9 446k à la somme des paquets. Corrigé en v0.9.3.38 (IE-216) :
9 448k.

## Pages alimentées

[[sous-titres]] · [[pieges-et-lecons]] · [[mkvmerge]] · [[ffprobe]]

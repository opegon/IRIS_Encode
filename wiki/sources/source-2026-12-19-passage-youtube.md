---
type: source
maj: 2026-12-19
ingere: 2026-12-19
---

# Source : passage d'une vidéo YouTube

**Où** : [[2026-12-19-passage-youtube]]
**Nature** : mesures de la session sur une vraie vidéo publique, yt-dlp
2026.10.26 et ffmpeg du `bin/`

Premier essai du téléchargement sur une vraie page. `--download-sections` coupe
sans réencoder : l'image part de l'image clé précédente, le son de l'instant
demandé ; les sous-titres ne sont pas coupés. Tuer `yt-dlp.exe` ne tue pas ses
enfants. Livré en v0.9.3.40 (IE-218).

## Pages alimentées

[[yt-dlp]] · [[questions-ouvertes]]

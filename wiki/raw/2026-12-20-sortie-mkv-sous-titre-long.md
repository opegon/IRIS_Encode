# Relevé : sortie MKV et sous-titre plus long que l'image (2026-12-20)

ffprobe et ffmpeg du `bin/`. Trois épisodes de Steven Universe ([SUF], H.264
1080p, deux pistes AAC, un sous-titre ASS, étiquettes `DURATION` présentes).
Message d'IRIS 0.9.3.43 rapporté par l'utilisateur : « la sortie dure 677 s au
lieu de… », 690 s pour les deux autres. Fins en secondes, lues sur les paquets :

| Épisode | Image | Son | Sous-titre | Conteneur |
|---|---|---|---|---|
| S01E04 | 662,880 | 662,932 | 676,740 | 676,740 |
| S01E06 | 661,280 | 661,333 | 690,360 | 690,360 |
| S01E09 | 654,840 | 654,890 | 690,360 | 690,360 |

Tous les flux recopiés en MKV par ffmpeg (`-map 0 -c copy`) : conteneur de
sortie à 676,740, 690,360 et 690,360 s.

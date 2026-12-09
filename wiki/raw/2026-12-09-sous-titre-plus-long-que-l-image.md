# Sous-titre plus long que l'image : sortie MP4 jugée écourtée

Relevé du 2026-12-09, ffmpeg / ffprobe 8.1.x (C:\Program Files\ffmpeg\bin),
IRIS 0.9.3.29 installé (D:\Extract\IRIS_Encode).

Symptôme rapporté : trois fichiers « sortent en erreur » (lancés depuis le
portable, puis depuis le poste fixe, même profil, sortie MP4). Rien au journal.
Observé en direct : le MP4 de la Servante (1 475 454 700 octets) écrit par
ffmpeg, puis effacé dès la fin du processus.

## Durées des sources (ffprobe, étiquettes Matroska DURATION)

| Fichier | Vidéo | Audio | Sous-titre le plus long | format.duration |
|---|---|---|---|---|
| The Purge S01E02 | 00:41:37.954 | 00:41:37.984 | 00:42:45.520 (eng [CC]) | 2566.651 |
| The Purge S01E03 | 00:40:50.115 | 00:40:50.176 | 00:41:52.118 (eng [CC]) | 2513.162 |
| La Servante Écarlate S05E03 | 00:46:41.840 | 00:46:41.888 | 00:53:59.200 (fre Forced) | 3239.200 |

Dernier paquet du sous-titre anglais de Purge E03 : pts 2512.161, durée 1.001.

## Remux d'IRIS (`-c:v copy`, AAC stéréo + E-AC3 copiées, `-c:s mov_text`, MP4)

Purge E03 : code 0. Durées de la sortie :

```
stream|index=0|codec_name=h264|codec_type=video|duration=2450.113000
stream|index=1|codec_name=aac|codec_type=audio|duration=2450.176000
stream|index=2|codec_name=eac3|codec_type=audio|duration=2450.176000
stream|index=3|codec_name=aac|codec_type=audio|duration=2450.144000
stream|index=4|codec_name=eac3|codec_type=audio|duration=2450.144000
stream|index=5|codec_name=mov_text|codec_type=subtitle|duration=1182.891000
stream|index=6|codec_name=mov_text|codec_type=subtitle|duration=2381.963000
stream|index=7|codec_name=mov_text|codec_type=subtitle|duration=2513.162000
format|duration=2450.176000
```

`encoder.defaut_sortie(sortie, 2513.162)` :
`the output lasts 2450 s, 2513 s expected: it is incomplete`.
`pistes_audio_vides` : rien.

## Après correction (0.9.3.30, `scanner._duree_image_et_son`)

Durées attendues : Purge E02 2497.984, Purge E03 2450.176, Servante 2801.888,
Friends S01E01 (témoin) 1368.448. `defaut_sortie` sur le MP4 de Purge E03 : "".
Avec 600 s de plus attendues : `the output lasts 2450 s, 3050 s expected`.

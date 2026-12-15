# Sous-titre plus long que l'image, source sans étiquette DURATION

Relevé du 2026-12-15, ffmpeg / ffprobe du `bin/` du dépôt (8.1.x), mkvmerge du
`bin/`, IRIS 0.9.3.36 (dépôt et copie installée).

Symptôme rapporté : `Genius.S01E10.FiNAL.MULTi.1080p.WEB.H264-CiELOS.mkv` « ne
se réencode pas avec le profil série normal ». Journal d'IRIS sans aucune
mention du fichier.

## Source

```
stream|index=0|codec_name=h264|profile=High|width=1920|height=960|r_frame_rate=24000/1001|field_order=progressive
stream|index=1|codec_name=eac3|channels=6|tag:language=fre|tag:title=French
stream|index=2|codec_name=eac3|channels=6|tag:language=eng|tag:title=English
stream|index=3|codec_name=subrip|tag:language=fre|tag:title=French (Forced)
stream|index=4|codec_name=subrip|tag:language=fre|tag:title=French
stream|index=5|codec_name=subrip|tag:language=eng|tag:title=English
format|duration=3219.041000|size=4029088857|bit_rate=10013140
```

Aucune étiquette `DURATION` (ni `BPS`) sur aucune piste ; ffprobe ne donne
pas de `duration` par piste.

Derniers paquets (`-read_intervals 2900%`) :

| Piste | pts | durée |
|---|---|---|
| v:0 | 3004.168 | 0.041 |
| a:0 | 3004.256 | 0.032 |
| s:1 (French) | 3215.171 | 1.460 |

## Décision et encodage d'IRIS (0.9.3.36)

Décision Series : `ENCODE_HEVC`, « H.264 8733k → HEVC 2500k (29% of the
source) ». Scan : `duration = 3219.041`.

Commande d'IRIS rejouée en entier (`hevc_nvenc`, MP4) : code 0, avertissements
`track 2: codec frame size is not set` et `track 4` (E-AC3 recopiées). Sortie :

```
stream|index=0|codec_name=hevc|duration=3004.251000
stream|index=1|codec_name=aac|duration=3004.288000
stream|index=2|codec_name=eac3|duration=3004.288000
stream|index=5|codec_name=mov_text|duration=3002.041000
stream|index=6|codec_name=mov_text|duration=3216.631000
stream|index=7|codec_name=mov_text|duration=3219.041000
format|duration=3004.288000|size=1597012095
```

`encoder.defaut_sortie(sortie, 3219.041)` :
`the output lasts 3004 s, 3219 s expected: it is incomplete`.

## Reproduction synthétique

Un MKV intermédiaire écrit par ffmpeg porte des `DURATION`, que mkvmerge
reprend même avec `--disable-track-statistics-tags`. Depuis un MP4
intermédiaire (testsrc2 6 s + sine) et un `.srt` finissant à 102 s, mkvmerge
`--disable-track-statistics-tags` donne : vidéo et audio sans durée,
sous-titre 102 s, `format.duration` 102. IRIS 0.9.3.36 : durée attendue 102.

## Après correction (0.9.3.37, `scanner._fin_image_et_son`)

Scan de l'épisode : `duration = 3004.288`, `frame_count = 72030`, 0,6 s pour
le script entier. `defaut_sortie(sortie, 3004.288)` : `""`. Synthétique : 6 s.

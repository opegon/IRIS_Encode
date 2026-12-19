# Relevé : passage d'une vidéo YouTube avec yt-dlp (2026-12-19)

yt-dlp 2026.10.26, Deno 2.9.8, ffmpeg du `bin/`. Vidéo publique `aqz-KE-bpKQ`
(Big Buck Bunny, 635 s, 2160p60).

## Page

- `-J` sur `…&t=90s` : `start_time` 90, `end_time` nul.
- `format_note` : « 2160p60 », « 1080p60 » pour les formats https ; nul pour les
  formats m3u8, dont la hauteur est donnée.
- Sous-titres : aucun déposé ; automatiques, clé `en-orig` présente.
- Un défi « n » échoue avec Deno (`TypeError: a.addOnDisposeCallback is not a
  function`, lecteur 32ecd6ef) ; les formats jusqu'en 2160p sont tout de même
  listés et téléchargés. yt-dlp 2026.12.12 existe, non essayé.

## `--download-sections "*93-103"`

- 299+140 (H.264 1080p) et 401+140 (AV1 2160p) : codecs conservés, image de
  11,7 s depuis 0, premier paquet audio à 1,663 s. 12 s pour la 2160p.
- `"*195-205"` : premier paquet audio à 1,245 s.
- Avec `--embed-subs` : SRT de la vidéo entière, durée du fichier 621,88 s.
- Avec `--force-keyframes-at-cuts` : 10,0 s, H.264 (libx264) et Vorbis ; un
  premier essai sorti en `ffmpeg exited with code 3436169992` (voir plus bas).
- Progression : 0,0 % trois fois, puis 100 %.

## Serveurs muets

22 essais réussis ou non du passage 195-205 s en 2160p, yt-dlp 2026.10.26 et
2026.12.12 : 8 restent sans une image au bout de 45 à 55 s. Sur les 10 dont le
serveur est noté, les 3 bloqués sont sur `rr1---sn-u125g5-5q.googlevideo.com`,
les 7 réussis sur `rr5---sn-2o25g5-55`. `-rw_timeout` et `-reconnect` n'y
changent rien. Le code 3436169992 de ffmpeg est `AVERROR_HTTP_FORBIDDEN` (403).
La 2026.12.12 résout le défi « n » où la 2026.10.26 échoue.

## SRT automatique converti

`1\n00:03:15,192 --> 00:03:59,722\n\n[music]\n\n2\n…` : une ligne vide entre
l'horodatage et le texte, et des répliques d'une espace pendant 10 ms.

## Arrêt

`kill()` sur `yt-dlp.exe` : un second `yt-dlp.exe` et `ffmpeg.exe`, ses
descendants, survivent ; le tube de sortie reste ouvert ; `.mkv.part` reste.
`taskkill /T /F` : tout s'arrête en 0,1 s.

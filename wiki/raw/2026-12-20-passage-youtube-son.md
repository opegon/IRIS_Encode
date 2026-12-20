# Relevé : le son absent au début d'un passage YouTube (2026-12-20)

Signalé par l'utilisateur : un passage pris de `?t=113`
à `?t=150` commence par plus d'une seconde de silence ; pris depuis 0, non.

Vidéo de 305 s, formats 616 (1080p) + 140. `--download-sections`, sans réencodage.
Écart = premier paquet du son moins premier paquet de l'image.

| Section demandée | Écart |
|---|---|
| `*113.0-150.0` | 3,021 s |
| `*109.979-150.0` (113 − 3,021) | 0,003 s |
| `*110.029-150.0` (le même + 0,05) | 0,049 s |
| `*113.0-114.0` (une seconde seulement) | 3,021 s |
| `*150.0-151.0` | 4,745 s |
| `*145.305-170.0` (150 − 4,745 + 0,05) | 0,054 s |

Contenu, paquets comparés par empreinte MD5 à ceux de la vidéo entière
(`ffprobe -show_data_hash md5`) : décalage constant, le même pour l'image et le
son, 109,967 s pour le premier passage et 145,233 s pour le second. Le son n'est
donc pas décalé ; il manque au début.

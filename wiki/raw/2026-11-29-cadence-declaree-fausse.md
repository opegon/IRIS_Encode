# Cadence déclarée fausse : débit NVENC divisé par 8 — 2026-11-29

Trouvé pendant le banc [[2026-11-29-agrandissement-720p]].

## Fichier

`Le petit Baigneur (Louis de Funès) 1968 HDTV 720p AC-3 Fr Diablo.mkv`
(H.264 1280×720, muxé par `Lavf56.36.100`). ffprobe (ffmpeg 8.1) :
`r_frame_rate=200/1`, `avg_frame_rate=200/1`, `time_base=1/1000`, chaque
paquet `duration_time=0.005`. Cadence réelle *mesurée* : 250 paquets en 10 s
à partir de 1 800 s, horodatages espacés de 40 ms → **25 i/s**. La piste
déclare une durée d'image de 5 ms (200 i/s).

## Effet (mesuré, RTX A4500)

30 s à partir de 1 800 s, commande du chemin IRIS « tout sur la carte »
(`-hwaccel cuda`, `scale_cuda=format=p010le`, `hevc_nvenc` VBR 2 000k,
maxrate 3 000k, medium, main10) :

| Commande | Cadence de sortie | Débit obtenu |
|---|---|---|
| telle quelle | 200/1 | **272k** pour 2 000k demandés |
| avec `-r 25` en sortie | 25/1, 750 images (aucune dupliquée ni perdue) | 2 125k |

NVENC répartit la cible sur la cadence déclarée : le budget par image est
divisé par 8, le fichier sort 8 fois trop léger et dégradé. Le même extrait
encodé à « 3 500k » dans le banc est sorti à 549k, VMAF 83 contre sa source.

## Dans IRIS (relevé du code, non essayé sur l'application)

`core/scanner.py:1081` lit `r_frame_rate` (estimation du nombre d'images
quand `nb_frames` manque : ×8 ici, donc progression et ETA faussées aussi) ;
`core/encoder.py` ne pose ni `-r` ni `-fps_mode`. *Supposé* : un réencodage
IRIS de ce fichier sort à environ 1/8 du débit cible. À vérifier dans
l'application, puis corriger (détection par l'écart entre la cadence
déclarée et l'espacement des horodatages ; `-r <cadence réelle>`).

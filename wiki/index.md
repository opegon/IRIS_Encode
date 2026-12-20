---
type: index
maj: 2026-12-20
---

# Index du wiki IRIS ENCODE

Catalogue de toutes les pages, une ligne chacune. Tenu à jour à chaque
ingestion. Conventions et opérations : [[SCHEMA]]. Historique : [[log]].

## Synthèses

| Page | Résumé |
|---|---|
| [[chaine-de-diffusion]] | Schéma de la chaîne, Jellyfin (transcodage sur le GPU) → LG G3 : le seul jeu de formats accepté partout, ce qui fait transcoder, diagnostic d'une lecture qui échoue |
| [[pieges-et-lecons]] | Défauts silencieux rencontrés, règles qui en sont sorties, hypothèses infirmées |
| [[questions-ouvertes]] | Ce qui reste à vérifier, et comment le trancher |

## Concepts

| Page | Résumé |
|---|---|
| [[codecs-video]] | Codecs lus sans transcodage, encodeurs, 10 bits, contrôle de débit NVENC et x265, super-résolution |
| [[hdr-dolby-vision]] | HDR10, HDR10+, profils DV, RPU et couche d'amélioration ; retrait, réencodage, SDR |
| [[audio]] | Formats acceptés, plafonds AC3/E-AC3, repli 7.1, Atmos, pièges ffmpeg |
| [[sous-titres]] | Texte contre image, incrustation, drapeaux, codes de langue `fra`/`fre` |
| [[conteneurs]] | MP4 contre MKV, horodatages, chapitres, `hev1`/`hvc1`, collage, AVI au fourcc nul |
| [[synchronisation]] | Décalage, dérive PAL, montages différents, recalage par plages |
| [[noms-de-release]] | Marques d'un nom de fichier, pièges d'analyse, ce qu'une conversion rend faux |
| [[localisation]] | Ce qui se traduit ou jamais, formats, choix de la langue, noms de piste selon la langue de la piste, glossaire et ses arbitrages |
| [[disques-optiques]] | DVD et Blu-ray : IFO, playlists, langues, titres plutôt que fichiers, ISO monté en lecture seule, `.ts` TNT |
| [[sous-processus]] | Règles pour lancer un outil externe : chemin, `stdin`, UTF-8, tubes, codes retour ; `.bat` réécrit en cours d'exécution |

## Entités

| Page | Résumé |
|---|---|
| [[ffmpeg]] | Encodage et remux ; API NVENC contre pilote ; filtres `dovi_rpu` et `hevc_mp4toannexb`, pièges d'horodatage et de spécificateurs |
| [[ffprobe]] | Analyse ; débit vidéo réel, sous-profil DV, paquets, comptage des NAL |
| [[mkvmerge]] | Remux Matroska ; `--gui-mode`, ID global des pistes, drapeau par défaut, collage |
| [[dovi-tool]] | Dolby Vision ; `extract-rpu`, `remove`, `inject-rpu`, `info` en JSON |
| [[mpv]] | Lecteur de contrôle ; délais audio et sous-titres, tolérance trompeuse |
| [[jellyfin]] | Serveur de l'utilisateur ; méthodes de lecture, causes de transcodage, diagnostic |
| [[lg-oled-g3]] | Téléviseur de l'utilisateur ; formats acceptés, symptômes constatés |
| [[opensubtitles]] | Service de sous-titres ; empreinte, pagination, quotas |
| [[github]] | Releases : API « Latest », empreinte `digest`, 60 appels par heure, archives d'IRIS |
| [[yt-dlp]] | Téléchargement YouTube : Deno comme moteur JavaScript, paliers lus dans la note du format, sous-titres `-orig`, liste à plat d'une chaîne |

## Sources

| Page | Résumé |
|---|---|
| [[source-spec]] | `iris_encode_spec.md` : ce que fait le code, mesures de développement |
| [[source-changelog]] | `CHANGELOG.md` : pourquoi chaque chose a changé, défauts silencieux |
| [[source-guide]] | `GUIDE.md` : procédures et cas rencontrés |
| [[source-readme]] | `README.md` : chaîne de diffusion de référence, prérequis |
| [[source-conception-upscaling]] | Note de conception de la super-résolution : pièges de `libplacebo`, gains VMAF selon le facteur, vitesse, jugement à l'œil |
| [[source-2026-09-24-diagnostic]] | Relevés du diagnostic « son sans image » sur le retrait DV |
| [[source-2026-09-24-utilisateur]] | Déclarations de l'utilisateur : G3, Jellyfin sans transcodage matériel |
| [[source-2026-09-24-mise-a-jour]] | Relevés d'`updater.py` : cmd.exe et les `.bat` réécrits, essai réel contre GitHub |
| [[source-2026-09-26-nvenc-pilote]] | NVENC refusé après réinstallation : API NVENC du build contre version du pilote |
| [[source-2026-09-30-hev1-hvc1]] | `hev1` contre `hvc1` sur le G3 : les deux en lecture directe |
| [[source-2026-10-06-sar-scale]] | SAR non carré après `scale`, transcodage Jellyfin « anamorphique » |
| [[source-2026-09-30-lecture]] | Politique du PGS forcé, réglage de débit du client webOS |
| [[source-2026-10-01-entrelacement]] | Audio écrite par blocs loin de la vidéo : arrêt à 32 s sur TV |
| [[source-2026-10-03-dv81-mp4]] | DV 8.1 en MP4 `hvc1` lu en direct sur le G3 ; `dvh1` et MKV refusés |
| [[source-2026-10-04-mov-text]] | `mov_text` : temps écrasés après un silence de plus de 2³¹ µs |
| [[source-2026-10-08-disques]] | ISO DVD / Blu-ray et `.ts` : builds ffmpeg, langues, lecteur monté en lecture seule |
| [[source-2026-10-20-ts-aac-corrompu]] | `.ts` IPTV : un paquet AAC corrompu fait échouer la recopie en MP4, `discardcorrupt` |
| [[source-2026-10-21-mesure-vo-vf]] | Audio anglaise contre VF du même montage : confiance 0,86 ; la VF du donneur comme témoin |
| [[source-2026-10-29-raccord-qsv-passe-dv]] | Raccord : `vpp_qsv` passe ; la passe vidéo DV sur NVIDIA s'arrête comme le chemin standard |
| [[source-2026-10-29-fichier-colle]] | Fichier collé : la chaîne tout-carte échoue au raccord, le chemin processeur passe |
| [[source-2026-10-29-nvenc-preset-slow]] | DV → HDR10 par NVENC : aucune donnée DV en sortie ; en `slow` 4K, rien à gagner sur la carte |
| [[source-2026-10-28-qsv-passe-dv]] | Passe DV sur la puce Intel : 38 s contre 51, mêmes images, PSNR 62,5 dB |
| [[source-2026-10-28-nvdec-dv-plage]] | Passe DV sur la carte 1,6 × plus rapide, identique bit à bit ; `scale_cuda` garde la plage pleine comme `scale` |
| [[source-2026-10-28-nvdec-tout-carte]] | Décodage NVDEC : `-hwaccel cuda` + `scale` ne gagne rien, tout-carte `scale_cuda` 5 × plus rapide |
| [[source-2026-10-28-qsv-decodage]] | Décodage matériel QSV : `d3d11va` plus lent, tout-puce 3,3 × plus rapide, SAR et arrondi de `scale` |
| [[source-2026-10-28-qsv-portable]] | Intel Quick Sync sur un i5-1135G7 : codecs encodés, réserves HDR |
| [[source-2026-11-01-dv-p5-libplacebo]] | DV profil 5 vert et violet en HDR10 ; `libplacebo` applique le RPU, absent du gyan |
| [[source-2026-11-04-libplacebo-shader-chemin]] | Chemin du shader dans `-vf` échappé à deux niveaux ; sonde Vulkan ; chaîne SR de bout en bout |
| [[source-2026-11-07-sar-manquant-the-kid]] | AVI issu de DVD sans SAR : pas de métadonnée, bandes indécidables, format Wikidata décisif ; `-aspect` en copie |
| [[source-2026-12-03-sdr-metadonnees-hdr]] | Sortie SDR : écran de mastering et MaxCLL suivaient les images à travers le tone mapping ; `sidedata=mode=delete` les retire |
| [[source-2026-11-08-yt-dlp-ejs]] | yt-dlp : moteur JavaScript requis pour YouTube (Deno par défaut), scripts inclus dans l'exe ; releases et empreintes de première installation |
| [[source-2026-11-13-revue]] | Revue du 2026-11-13 : Matroska refuse un `mov_text` recopié, `.srt` UTF-16 pris pour du cp1252, `idet` sur une mire progressive (ffmpeg 6.1.1) |
| [[source-2026-12-05-transcodage-gpu]] | Le serveur Jellyfin transcode sur le GPU (×1,6 à ×8,9) ; un PGS incrusté en 4K reste intenable (×0,06 à ×0,9) ; schéma de la chaîne repris dans `docs/img/` |
| [[source-2026-12-12-cadence-fausse]] | Une cadence déclarée fausse divise le débit et multiplie les images d'un flux brut ; vérifiée sur les horodatages et imposée par `-r` (IE-209) |
| [[source-2026-12-09-sous-titre-long]] | Un sous-titre qui finit après l'image allonge le conteneur ; la sortie MP4, qui ne le compte pas, passait pour écourtée et était effacée |
| [[source-2026-12-15-sous-titre-long-sans-duration]] | Release sans étiquette `DURATION` : la durée du conteneur, allongée par un sous-titre, restait attendue et la sortie MP4 était encore effacée ; fin des paquets mesurée (IE-215) |
| [[source-2026-12-19-passage-youtube]] | Passage d'une vidéo YouTube : coupe sans réencodage, sous-titres non coupés, enfants de yt-dlp |
| [[source-2026-12-20-passage-youtube-son]] | Passage YouTube muet au début : partir de l'image clé, située par une seconde téléchargée d'abord |
| [[source-2026-12-20-sortie-mkv-sous-titre-long]] | Une sortie MKV garde la durée de son sous-titre : complète, elle était jugée trop longue et effacée (IE-223) |
| [[source-2026-12-19-read-intervals]] | ffprobe : une longueur relative se compte depuis l'image clé, la fin du fichier manquait |
| [[source-2026-11-13-transcodekiller]] | Sortie IRIS « qui plante » dans Chrome : remux HLS (E-AC3 non lu) tué par le greffon TranscodeKiller du serveur, ffmpeg sans erreur |
| [[source-2026-11-13-sous-titres-81]] | Les deux relevés de la revue rejoués en ffmpeg 8.1.2 : `-c:s:N srt` pour un `mov_text` vers MKV, UTF-16 à BOM lu seul ; mkvmerge non concerné |
| [[source-2026-10-04-localisation]] | Audit de localisation et décisions de l'utilisateur : politique de traduction, glossaire |

## Brut (`raw/`, immuable)

| Fichier | Contenu |
|---|---|
| [[2026-09-24-diagnostic-retrait-dv]] | Commandes et sorties du diagnostic, telles quelles |
| [[2026-09-24-declarations-utilisateur]] | Citations de l'utilisateur |
| [[2026-09-24-mise-a-jour-application]] | Expérience cmd.exe, sortie de la mise à jour réelle |
| [[2026-09-26-nvenc-pilote]] | Builds ffmpeg essayés sous le pilote 597, sorties NVENC, sonde d'IRIS |
| [[2026-09-30-hev1-hvc1-g3]] | `hev1` et `hvc1` sur le G3 : paires testées, citations de l'utilisateur |
| [[2026-09-30-declarations-lecture]] | PGS forcé, débit du client webOS : citations de l'utilisateur |
| [[2026-10-01-entrelacement-audio]] | *Film K* : relevés d'entrelacement, variantes ffmpeg mesurées |
| [[2026-10-03-essai-dv81-mp4]] | Essai DV 8.1 MP4/MKV sur le G3 : citations de l'utilisateur, variantes audio |
| [[2026-10-04-mov-text-silence]] | *Film J* : VF forcée désynchronisée, seuil mesuré, contournement |
| [[2026-10-06-sar-scale]] | Transcodage « anamorphique » de deux sorties ; SAR mesurés avec et sans `setsar=1` |
| [[2026-10-07-decisions-choix-langue]] | Choix de la langue (IE-92) : catalogues présents nommés dans leur langue, anglais par défaut, message au redémarrage |
| [[2026-10-07-decisions-console]] | Lanceurs et console (IE-91) : langue chargée avant la bannière, `build.bat` inclus |
| [[2026-10-07-decisions-formats]] | Formats localisés (IE-90) : point fixe, octets TB/GB, « 12% » partout, quota brut |
| [[2026-10-06-declaration-ie72]] | Retrait DV en MP4 confirmé sur le G3 : citation de l'utilisateur |
| [[2026-10-07-declaration-ie79]] | Téléchargement OpenSubtitles vérifié : citation de l'utilisateur |
| [[2026-10-07-piste-vide-ffmpeg-81]] | Piste sans perte vidée : plus reproduite en ffmpeg 8.1.2 / 8.1.3, passe gardée |
| [[2026-10-08-sondage-disques]] | Sondage ffprobe / mkvmerge des deux ISO et des deux `.ts`, demandes de l'utilisateur |
| [[2026-10-04-decisions-localisation]] | Choix de l'utilisateur après l'audit de localisation : citations et options retenues |
| [[2026-10-20-ts-aac-corrompu]] | Trois `.ts` IPTV : paquet AAC corrompu, échec `aac_adtstoasc`, `discardcorrupt`, reproduction synthétique |
| [[2026-10-21-mesure-vo-contre-vf]] | *The Thirteenth Floor* : audio anglaise et VF du donneur mesurées contre une VFF, sorties brutes |
| [[2026-10-29-raccord-qsv-durees]] | Sortie Quick Sync du fichier collé : durées identiques à la source |
| [[2026-10-29-raccord-qsv-passe-dv]] | Raccord sur Quick Sync (observé) et passe vidéo DV NVIDIA (mire HEVC 10 bits collée) |
| [[2026-10-29-fichier-colle-tout-carte]] | Fichier collé : arrêt de `scale_cuda` au raccord, variantes essayées, chemin processeur |
| [[2026-10-29-nvenc-preset-slow-dv-hdr10]] | Commande IRIS DV → HDR10 4K `slow`, NAL 62, actuel contre carte |
| [[2026-10-28-qsv-passe-dv]] | Passe DV sur i5-1135G7 (processeur, puce), images, HDR10, hachage, PSNR |
| [[2026-10-28-nvdec-dv-plage]] | Passe DV (actuel, carte, processeur), mire en plage pleine, `signalstats`, étiquette `pc` |
| [[2026-10-28-nvdec-tout-carte]] | Essais NVDEC sur RTX A4500 (processeur, `-hwaccel cuda`, `scale_cuda`), ffprobe, PSNR, commande d'IRIS |
| [[2026-10-28-qsv-decodage-materiel]] | Essais de décodage QSV (processeur, `d3d11va`, `qsv`, tout-puce), ffprobe de la sortie, SAR de `scale_cuda` |
| [[2026-10-28-qsv-portable]] | Essais QSV du portable (i5-1135G7), encodeurs du ffmpeg fourni |
| [[2026-10-28-qsv-essai-plafond]] | Plafond de débit QSV à 1 ×, 1,5 × et 2 × la cible : 74 %, 93-96 %, 91-95 % |
| [[2026-10-28-qsv-av1-refuse]] | `av1_qsv` sur i5-1135G7 : « Current codec type is unsupported », 8 et 10 bits |
| [[2026-10-28-qsv-source-hdr10]] | MediaInfo de la source 4K HDR10 de l'essai QSV : sans MaxCLL |
| [[2026-10-28-qsv-portable-encodages]] | Deux encodages QSV d'IRIS v0.9.0.9 : SDR et HDR10, débit à 92-93 % |
| [[2026-11-01-dv-p5-libplacebo]] | Smile 2 en P5 : sortie verte, filtres des deux builds, essais `libplacebo` |
| [[2026-11-04-libplacebo-shader-chemin]] | Valeurs de `custom_shader_path` essayées, noms de `setparams`, durées |
| [[2026-11-07-sar-manquant-the-kid]] | En-tête AVI de The Kid, mesures `cropdetect`, requêtes Wikidata, `-aspect` en copie, encodage 640×480 |
| [[2026-11-08-yt-dlp-ejs]] | Page EJS de yt-dlp (Deno, scripts inclus), releases et empreintes de yt-dlp 2026.10.26 et Deno 2.9.8 |
| [[2026-11-13-revue-code]] | Relevés de la revue : messages de ffmpeg 6.1.1 (`mov_text` vers MKV, `-sub_charenc`), mire classée entrelacée, suite de tests hors Windows |
| [[2026-11-13-jellyfin-transcodekiller]] | Journal Jellyfin 10.11.11 : remux HLS d'une sortie IRIS tué par TranscodeKiller dans Chrome, ffmpeg à code 0 |
| [[2026-11-13-sous-titres-ffmpeg-81]] | `.srt` UTF-16 (LE, BE) et `mov_text` vers MKV sous ffmpeg 8.1.2 et mkvmerge v103.0 : commandes et résultats |
| [[2026-11-16-nvenc-options-vmaf]] | IE-201 : VMAF de `hevc_nvenc` à 3500k, main10 SDR et options de qualité une à une, presets `fast`/`medium`/`slow` (RTX A4500, *Tears of Steel*, *Sintel*) |
| [[2026-11-26-vmaf-debits]] | VMAF de `hevc_nvenc` `medium` de 2 000 à 5 000k, 1080p SDR (extraits d'IE-201) et HDR10 (épisode DV P5 via `libplacebo`) |
| [[2026-11-27-vmaf-debits-complement]] | Les 56 encodages du banc du 2026-11-26, 2 200k et 8 000k compris : débit obtenu, VMAF moyen, 5e et 1er centiles, PSNR-Y |
| [[2026-11-28-vmaf-debits-4k]] | VMAF de `hevc_nvenc` `medium` de 3 000 à 20 000k en 2160p HDR10 (mêmes extraits DV P5), modèles 4K et HD |
| [[2026-11-28-debits-basic]] | *En cours.* Palier « basic » : HDR 1080p et 4K vers le bas, planches à l'œil (1 500k / 3 000k retenus), banc SDR 1080p et 4K (*Tears of Steel*), points de reprise |
| [[2026-11-29-reduction-4k-1080p]] | Débit d'une 4K peu dense ramenée en 1080p (*Equalizer 2* HDR10, *Jurassic World Rebirth* SDR), 1 600–3 300k, planches ; « source ÷ 2 » trop agressif en SDR, proposition 0,75 × source |
| [[2026-11-29-agrandissement-720p]] | Super-résolution 720p et SD → 1080p : 720p fabriquée (VMAF contre la vraie 1080p), SD et vraies 720p (planches) ; ne paie pas en 720p, paie en SD vers 2 500k |
| [[2026-11-29-conversion-h264-hevc]] | Rapport de débit d'une conversion H.264 → HEVC (IE-202) : sources réelles 2,9–10 Mb/s et x264 fabriquées 3–5 Mb/s, 0,85 / 0,70 / 0,55, planches ; 0,70 se voit sous 4 Mb/s, 0,85 proposé ; rapport daté à la racine |
| [[2026-11-29-palier-720p]] | Palier de débit 720p (sortie H.264, aussi SD gardées natives) : 720p propres réduites d'une 1080p, vraies 720p et SD, h264_nvenc 750–4 000k ; coude 2 000–3 000k ; décidé : films 2 000 / 3 000 / 4 000k, séries 1 500 / 2 000 / 2 500k |
| [[2026-12-04-paliers-anime]] | Paliers du profil Anime : onze sources d'animation 1080p (dont trois 4K HDR10 réduites) et quatre extraits 720p, `hevc_nvenc` 1 200–3 500k, VMAF et CAMBI (8 bits) ; 2D numérique pliée à 2 000k, grain et 3D pas avant 3 500k ; décidé : paliers des séries |
| [[2026-12-03-sdr-metadonnees-hdr]] | Sorties SDR d'une source fabriquée et de deux DV réelles : mastering et CLL gardés, retirés par `sidedata` (NVENC, libx265, MKV, MP4) |
| [[2026-11-29-cadence-declaree-fausse]] | MKV déclarant 200 i/s pour 25 : `hevc_nvenc` sort à 1/8 du débit cible ; `-r` corrige (IE-209) |
| [[2026-12-05-transcodage-gpu-serveur]] | Serveur Jellyfin : GPU donné à la VM, chaîne NVDEC → `tonemap_cuda` → NVENC, mesures avec et sans PGS incrusté en 4K, essai NVENC sous pilote 620 |
| [[2026-12-12-cadence-fausse-correctif]] | Même fichier dans la chaîne d'IRIS : 144k puis 1 086k pour 1 000k ; flux brut à huit fois trop d'images ; relevé des cadences sur 135 fichiers |
| [[2026-12-09-sous-titre-plus-long-que-l-image]] | Trois épisodes à sous-titre plus long que l'image : durées des pistes, remux MP4, verdict du contrôle de sortie avant et après IE-211 |
| [[2026-12-15-debit-video-duree-image]] | Genius S01E10 : débit vidéo déduit du conteneur (8 733k), repris sur la durée de l'image (9 448k), somme des paquets (9 446k) |
| [[2026-12-19-passage-youtube]] | yt-dlp 2026.10.26 sur une vraie vidéo : `--download-sections`, SRT automatiques, arrêt |
| [[2026-12-20-passage-youtube-son]] | Écart entre image et son selon le début demandé, sur la vidéo signalée ; empreintes des paquets |
| [[2026-12-20-sortie-mkv-sous-titre-long]] | Trois épisodes de Steven Universe : fins de l'image, du son, du sous-titre, et durée d'une recopie MKV |
| [[2026-12-19-read-intervals-image-cle]] | Trois formes de `-read_intervals` sur Ed, Edd n Eddy S01E25 |
| [[2026-12-15-sous-titre-long-sans-duration]] | Genius S01E10 sans `DURATION` : derniers paquets, encodage complet, verdict du contrôle avant et après IE-215, reproduction par mkvmerge depuis un MP4 |

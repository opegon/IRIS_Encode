---
type: entite
categorie: outil
maj: 2026-12-20
sources:
  - "[[source-2026-11-08-yt-dlp-ejs]]"
  - "[[source-2026-12-19-passage-youtube]]"
  - "[[source-2026-12-20-passage-youtube-son]]"
  - "[[source-spec]]"
---

# yt-dlp (et Deno)

Téléchargeur de vidéos en ligne. Usage dans IRIS : télécharger une vidéo
YouTube pour l'encoder (v0.9.1.31, IE-180). Posé avec Deno dans `bin/yt-dlp/`
([[sous-processus]] pour les règles d'appel).

## Moteur JavaScript

- YouTube impose des défis JavaScript ; yt-dlp les résout par un moteur
  externe. **Deno** est celui par défaut (2.3.0 au moins), désignable par son
  chemin : `--js-runtimes deno:<chemin>`. *(documenté)*
- `yt-dlp.exe` sous Windows **embarque** ses scripts de résolution
  (`yt-dlp-ejs`) : seul Deno est à ajouter. *(documenté)*
- YouTube change souvent ce que yt-dlp doit contourner : une version ancienne
  cesse de fonctionner. D'où la mise à jour suivie plutôt qu'épinglée.
  *(supposé, d'après le rythme des releases)*
- La 2026.10.26 échoue sur un défi « n » d'une vraie page ; les formats
  jusqu'en 2160p se téléchargent quand même. La 2026.12.12 le résout.
  *(mesuré le 2026-12-19)*

## Formats de YouTube

- La 1440p et la 2160p ne sont servies qu'en VP9 ou AV1 ; H.264 s'arrête à
  1080p. L'AAC natif est le format 140 (128 kb/s). *(supposé, noté avant
  IE-180 ; non revérifié)*
- Un film en 2,39:1 publié en « 2160p » a une image de 3840 × 1608 : le palier
  se lit dans la note du format (`format_note`, « 2160p60 HDR »), pas dans la
  hauteur. *(mesuré le 2026-12-19 pour la forme de la note, « 2160p60 » ; le cas
  2,39:1 reste supposé)* Les formats m3u8 n'ont pas de note.
- Les sous-titres automatiques sont proposés traduits dans une centaine de
  langues ; la transcription d'origine porte la clé `<langue>-orig`.
  *(clé `en-orig` mesurée le 2026-12-19)*

## Options utiles

- `-J` : la description complète de la page, en JSON ; formats listés du
  moins bon au meilleur.
- `--print after_move:<gabarit>` rend yt-dlp silencieux : `--progress` garde
  la progression. *(documenté)*
- `--no-config` : ignorer une configuration personnelle.

## Passage d'une vidéo (IE-218, v0.9.3.40)

*Mesuré le 2026-12-19, yt-dlp 2026.10.26.*

- `--download-sections "*93-103"` ne télécharge que le passage, par ffmpeg, sans
  réencoder. L'image part de l'image clé précédente (1,2 à 4,7 s plus tôt) ; le
  son, de l'instant demandé : l'écart se lit entre les premiers paquets. Il n'est
  pas décalé, il manque au début.
- Demander la section à partir de l'image clé donne les deux ensemble. Une
  seconde téléchargée d'abord suffit à la situer ; ajouter 0,05 s, car l'écart se
  mesure à un paquet audio près. *(mesuré le 2026-12-20 ; IE-222, v0.9.3.43)*
- Les sous-titres ne sont **pas** coupés : intégrés, ils gardent les temps de la
  vidéo entière et allongent la durée du fichier.
- `--force-keyframes-at-cuts` coupe juste, mais réencode en H.264 et Vorbis.
- Aucune progression entre 0 et 100 %.
- La page désigne un serveur au hasard ; l'un d'eux ne répondait pas (environ un
  essai sur trois), et ffmpeg l'attend sans fin, `-rw_timeout` compris. Relancer
  yt-dlp en désigne un autre. Code ffmpeg 3436169992 : HTTP 403.
- Un SRT tiré des sous-titres automatiques a une ligne vide entre l'horodatage
  et le texte : un découpage par blocs perd le texte.

## Arrêt

- `yt-dlp.exe` relance un second processus, parent de ffmpeg : tuer le premier
  laisse les autres télécharger et le tube ouvert. `taskkill /T /F` arrête tout.
  *(mesuré le 2026-12-19)*

## Liste d'une chaîne (IE-181, v0.9.2.5)

- `--flat-playlist -J` liste les vidéos sans lire leur page : titre,
  identifiant, durée, mais **ni formats ni date exacte**. *(documenté)*
- `--extractor-args youtubetab:approximate_date` ajoute à chaque entrée une
  date approchée, déduite de « il y a 3 semaines ». *(documenté)*
- `--playlist-items 101:200` lit une tranche de la liste ; on suppose que
  yt-dlp s'arrête de paginer une fois la tranche lue. *(supposé)*
- L'adresse nue d'une chaîne (`/@nom`) liste ses **onglets** (Vidéos, Shorts,
  Directs) plutôt que ses vidéos : IRIS vise `/@nom/videos`. *(supposé, d'après
  le comportement annoncé de yt-dlp depuis 2023 ; non revérifié)*
- Les entrées portent `availability` (`subscriber_only`, `needs_auth`…) et
  `live_status` (`is_upcoming`…), qui servent à écarter ce qui ne se télécharge
  pas sans compte. *(supposé ; à confirmer sur une vraie chaîne)*

## Voir aussi

[[sous-titres]] · [[codecs-video]] · [[conteneurs]] · [[github]]

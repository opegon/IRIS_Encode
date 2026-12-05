---
type: entite
categorie: materiel
maj: 2026-12-05
sources:
  - "[[source-2026-12-05-transcodage-gpu]]"
  - "[[source-2026-11-13-transcodekiller]]"
  - "[[source-2026-10-06-sar-scale]]"
  - "[[source-2026-09-30-lecture]]"
  - "[[source-2026-09-24-utilisateur]]"
  - "[[source-readme]]"
---

# Jellyfin

Serveur multimédia de l'utilisateur, en Docker dans une VM. **Transcodage sur
le GPU** (RTX 3070 Mobile, NVDEC, `tonemap_cuda`, NVENC) ; jusqu'en novembre
2026, transcodage logiciel seulement. *(observé,
[[source-2026-12-05-transcodage-gpu]])*
Place dans la chaîne : [[chaine-de-diffusion]].

## Ce qu'il fait d'un fichier

| Méthode | Coût |
|---|---|
| **Lecture directe** | aucun : le fichier part tel quel |
| Flux direct / remux | réempaquetage (HLS), léger mais source de coupures audio sur le client webOS |
| **Transcodage** | décodage, conversion en SDR et réencodage sur le GPU, à chaque lecture (×1,6 à ×8,9) ; un sous-titre image à incruster le fait tomber sous le temps réel en 4K (×0,06 à ×0,9) |

Tout format que le client ne déclare pas lisible déclenche un transcodage,
**à chaque lecture**. *(observé, README)*

## Ce qui le fait transcoder

- sous-titre image sélectionné : **incrustation**, donc transcodage vidéo
  complet ([[sous-titres]]) ;
- audio sans perte, ou DTS pour le [[lg-oled-g3]] ([[audio]]) ;
- E-AC3 et AC3 dans le client web sous Chrome — d'où la piste AAC de
  secours ([[audio#Piste AAC de secours pour les navigateurs]]) ;
- Dolby Vision profil 8 vers le client webOS : remux HLS ;
- débit au-dessus de la limite du client ;
- vidéo **anamorphique** — tout SAR différent de 1:1, même 959:960 *(observé,
  sur deux sorties d'IRIS avant v0.8.9.79 ; [[ffmpeg]])*.

Qu'un PGS marqué forcé soit choisi d'office à côté d'un SRT forcé de même
langue est **supposé**, pas observé : IRIS ne lui en laisse plus l'occasion
([[sous-titres#Drapeaux par défaut et forcé|Sous-titres]]).

## Greffon TranscodeKiller

Le serveur porte le greffon **TranscodeKiller** : il arrête les sessions qui
transcodent, y compris un remux HLS dont seul l'audio est converti. Le
2026-11-13, dans le client web sous Chrome (qui ne lit pas l'E-AC3), il a tué
le ffmpeg 1,3 s après son lancement, puis sa relance, et la lecture s'est
arrêtée à 0 ms ; l'utilisateur l'a vu comme un fichier qui « plante au bout
de quelques secondes ». *(observé, [[source-2026-11-13-transcodekiller]])*

Sa règle *(documenté : `KillerEntrypoint.cs` du dépôt
`jellyfin/jellyfin-plugin-transcodekiller`)* : à chaque rapport de
progression, il tue la session si la méthode de lecture est **Transcode** —
un remux dont l'audio est converti en fait partie — **et** si la largeur ou
la hauteur **de l'élément** dépasse le réglage (ici 1920 × 1080). Il lit les
dimensions de l'élément de la bibliothèque (`Item.Width`, `Item.Height`), pas
celles de la version lue : un film regroupé en plusieurs versions est jugé sur
sa version principale. Le 2026-11-13, la version 1080p (1920 × 800) jouée
avait un identifiant de source différent de celui de l'élément — elle n'en
était pas la version principale, vraisemblablement la 2160p (3840 × 1600).
*(supposé pour la version principale, à confirmer dans la page du film)*

Un arrêt de lecture dans un navigateur se lit donc d'abord dans le journal du
serveur : une ligne `TranscodeKiller … Killing transcode process` met le
fichier hors de cause.

## Fichiers qu'il dépose

Une fois une vidéo référencée, Jellyfin écrit à côté d'elle des fichiers
nommés sur elle *(observé sur la bibliothèque de l'utilisateur, 2026-10-07)* :

```
<nom>.mkv
<nom>.nfo
<nom>-poster.jpg  <nom>-backdrop.jpg  <nom>-landscape.jpg  <nom>-logo.png
<nom>-thumb.jpg   (épisodes, et certains films)
<nom>.trickplay\  (vignettes de la barre de lecture, si enregistrées à côté du média)
season.nfo        (dossier de saison : à la saison, pas à un épisode)
```

Films côte à côte dans un dossier commun (`F:\_Aventures\Thunderbirds`) et
épisodes d'une saison (`S:\_Historiques\Un Village Français\Saison 1`)
suivent le même format. Quand IRIS supprime une source, ces annexes partent
avec elle (`core/annexes.py`, IE-116) ; `season.nfo`, les `.srt` et la sortie
restent — choix de l'utilisateur du 2026-10-07, pas d'option séparée : la
suppression suit `delete_source`.

## Diagnostiquer

Pendant la lecture, **tableau de bord → Activité** (appareils actifs) :
méthode de lecture et, en cas de transcodage, sa raison. Les journaux
`FFmpeg.Transcode-*.log` du serveur donnent la commande exacte.
*(documenté, fonctionnalité standard de Jellyfin)*

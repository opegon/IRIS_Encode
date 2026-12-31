---
type: log
---

# Journal du wiki

Registre chronologique, **en ajout seul** : une entrée par opération, la plus
récente en bas. Format fixe, lisible par `grep "^## \[" wiki/log.md` :

```
## [AAAA-MM-JJ] ingest|query|lint | titre
```

## [2026-09-24] ingest | Spécification, CHANGELOG, GUIDE, README

Première compilation du wiki à partir des quatre documents du dépôt
(spec v0.8.8.15, CHANGELOG jusqu'à v0.8.8.15). Pages créées : concepts
(codecs vidéo, HDR et DV, audio, sous-titres, conteneurs, synchronisation,
noms de release), synthèses (chaîne de diffusion, pièges et leçons, questions
ouvertes). Sources : [[source-spec]], [[source-changelog]], [[source-guide]],
[[source-readme]].

## [2026-09-24] ingest | Diagnostic du retrait Dolby Vision

Relevés de la session « son sans image puis plantage » : MKV sain, MP4 aux
horodatages perdus, filtre `dovi_rpu` vérifié, profils DV et sous-titres des
fichiers de test. Source : [[source-2026-09-24-diagnostic]]. Pages touchées :
[[hdr-dolby-vision]], [[conteneurs]], [[ffmpeg]], [[ffprobe]], [[mkvmerge]],
[[dovi-tool]], [[sous-titres]], [[lg-oled-g3]], [[pieges-et-lecons]],
[[questions-ouvertes]].

## [2026-09-24] ingest | Déclarations de l'utilisateur

LG OLED G3 ; Jellyfin sans transcodage matériel ; préférence des suffixes en
minuscules. Source : [[source-2026-09-24-utilisateur]]. Pages touchées :
[[chaine-de-diffusion]], [[jellyfin]], [[lg-oled-g3]], [[noms-de-release]].

## [2026-09-24] query | Pourquoi le téléviseur joue le son sans l'image

Réponse versée au wiki : la lecture directe est le seul critère sur un serveur
sans transcodage matériel ; les causes qui en font sortir ; la méthode de
diagnostic par le tableau de bord Jellyfin. Pages : [[chaine-de-diffusion]],
[[jellyfin]]. Réponse de l'utilisateur en attente ([[questions-ouvertes]]).

## [2026-09-24] lint | Alignement sur le modèle « LLM Wiki » de Karpathy

Réorganisation en couches : `raw/` immuable, pages de sources, entités,
concepts, synthèses ; [[index]] et journal ; frontmatter YAML ; liens
`[[…]]`. La page « Outils » est éclatée en entités ([[ffmpeg]], [[ffprobe]],
[[mkvmerge]], [[dovi-tool]], [[mpv]]) et en un concept ([[sous-processus]]) ;
[[jellyfin]], [[lg-oled-g3]] et [[opensubtitles]] reçoivent leur page. Les
conventions passent dans le schéma (`CLAUDE.md`). Contrôle automatique :
`tests/test_wiki.py` (liens, orphelins, index, frontmatter, journal).

## [2026-09-24] lint | Le schéma rejoint le wiki

Les conventions et les opérations quittent le `CLAUDE.md` du projet, exclu du
dépôt, pour [[SCHEMA]] : un clone du dépôt a désormais le wiki et son mode
d'emploi. `CLAUDE.md` n'en garde qu'un renvoi.

## [2026-09-24] ingest | Mise à jour de l'application

Relevés d'`updater.py` (v0.8.9.1) : cmd.exe reprend un `.bat` remplacé à
l'ancienne position, un bloc `( … )` protège la relance ; essai réel contre
l'API des releases GitHub, empreinte `digest` conforme. Source :
[[source-2026-09-24-mise-a-jour]]. Pages touchées : [[github]] (créée),
[[sous-processus]], [[pieges-et-lecons]].


## [2026-09-26] ingest | NVENC refusé après réinstallation du poste

Poste Shadow réinstallé, pilote 597.16 (API NVENC 13.0) : le ffmpeg git master,
gyan.dev 8.1.2 et BtbN n9.0 exigent l'API 13.1 (pilote ≥ 610) et refusent tout
NVENC ; BtbN n8.1.3 passe, 8 et 10 bits. Hypothèse « une release 8.1 suffit »
infirmée. Source : [[source-2026-09-26-nvenc-pilote]]. Pages touchées :
[[ffmpeg]], [[codecs-video]], [[pieges-et-lecons]], [[questions-ouvertes]].


## [2026-09-29] ingest | Arrêter un encodage en cours

UX-01/UX-02 (v0.8.9.5) : quitter l'écran d'encodage ne tuait pas ffmpeg,
et rien n'empêchait l'étape suivante de démarrer après un arrêt. Règle
ajoutée à [[sous-processus]]. Constat annexe, non généralisé : un worker
Textual relancé depuis un écran déjà dépilé ne démarre pas toujours (test
intermittent) — ne pas y placer un nettoyage.


## [2026-09-29] ingest | Formulaire de profil sous Textual 8

UX-03 (v0.8.9.7) : `Select.BLANK` ne vaut plus que `False`, la valeur vide
est `Select.NULL` ; un débit hors liste (3500k de `serie_basic`) laissait le
champ vide, et `tomli_w` refusait d'écrire la sentinelle. Pages touchées :
[[pieges-et-lecons]].


## [2026-09-30] ingest | WebVTT illisible par ffprobe dans un MKV

UX-21 (v0.8.9.28) : un `.vtt` muxé par mkvmerge 102 dans un MKV sort
`codec_name=unknown` sous ffprobe 8.1.2 ; mkvmerge le nomme « WebVTT ». Le nom
affiché passe par `nom_codec()` (« ? »). La copie par ffmpeg reste à
vérifier. Pages touchées : [[questions-ouvertes]].


## [2026-09-30] ingest | File d'encodage et modes Textual

IE-100 (v0.8.9.34 à v0.8.9.36) : le lot d'encodage vit dans son propre mode
Textual, la navigation dans un autre ; basculer suspend sans démonter, ffmpeg
continue. Deux pièges : Textual ne revient pas au mode `_default`, et `F11`
est captée par Windows Terminal — la bascule prend `F12`. Pages touchées :
[[pieges-et-lecons]].


## [2026-09-30] ingest | `hev1` contre `hvc1` sur le G3

IE-74 : deux paires (Clip musical SDR, Film L HDR10 8 bits),
original `hev1` et copie `hvc1` ; les quatre en lecture directe via Jellyfin,
sauts quasi instantanés. Question retirée. Pages touchées : [[conteneurs]],
[[lg-oled-g3]], [[questions-ouvertes]].


## [2026-09-30] ingest | IRIS écrit `hvc1` (v0.8.9.39)

v0.8.9.39 : `-tag:v hvc1` sur toutes les sorties HEVC en MP4, suite d'IE-74.
Pages touchées : [[conteneurs]], [[ffmpeg]].


## [2026-09-30] ingest | PGS forcé écarté, débit du client webOS

IE-73 tranché en politique : un PGS forcé doublé par un SRT forcé de même
langue est écarté (v0.8.9.40) ; seul forcé de sa langue, il reste. IE-76 :
client en « Auto », manuel de 8 à 120 Mb/s ; la question se resserre sur ce
qu'« Auto » laisse passer. Pages touchées : [[sous-titres]], [[jellyfin]],
[[questions-ouvertes]].


## [2026-10-01] ingest | Audio mal entrelacée (v0.8.9.41)

*Film K* : lecture arrêtée à 32 s, son perdu après un saut. Fichier
complet et décodable, mais audio écrite par blocs, jusqu'à ~1 150 s de la vidéo
correspondante. Cause reproduite : audio d'une seconde entrée, sous-titres
clairsemés lus avec la vidéo. Parade : entrée dédiée aux sous-titres.
Validée sur le film entier : 0,23 s de retard audio au plus.
Pages touchées : [[audio]], [[pieges-et-lecons]].


## [2026-10-01] ingest | Marque `-iris`, groupe de release retiré (v0.8.9.44)

Demande de l'utilisateur : la sortie ne garde plus le groupe de la source
(`-GROUPE`, ` - GROUPE`), et la marque `.IRIS`, jugée criarde, devient `-iris`.
Tranché : caractéristique conservée (`.hevc-iris`), ancienne marque plus
reconnue, groupe retiré seulement d'un nom qui porte une marque de release.
Pages touchées : [[noms-de-release]].


## [2026-10-02] ingest | PGS complet doublé écarté (v0.8.9.47)

Demande de l'utilisateur : comme le PGS forcé, un PGS doublé par un sous-titre
texte de même langue arrive décoché. La nature (forcé / complet) doit
concorder. Pages touchées : [[sous-titres]].


## [2026-10-03] ingest | `HDR10Plus` reconnu comme `HDR10+` (v0.8.9.48)

IE-81 corrigé. Le constat du 2026-09-24 visait le mauvais cas : garder
`HDR10Plus` au passage en HDR10 est voulu ; les vrais défauts étaient la
sortie SDR et le suffixe redondant. Pages touchées : [[noms-de-release]].


## [2026-10-03] ingest | DV 8.1 en MP4 `hvc1` lu en direct sur le G3 (IE-75)

MP4 `hvc1` : lecture directe, logo Dolby Vision. `dvh1` ne se lance pas, le
MKV témoin plante l'application. Nouvelle question : son instable avec deux
pistes E-AC3. Pages touchées : [[lg-oled-g3]], [[questions-ouvertes]],
[[source-2026-10-03-dv81-mp4]].


## [2026-10-03] ingest | Son à deux pistes : non reproduit (IE-107)

Relecture du MP4 DV à deux pistes E-AC3 : lecture directe, son propre. Le
« wobble » du premier essai ne revient pas. Pages touchées : [[lg-oled-g3]],
[[questions-ouvertes]], [[source-2026-10-03-dv81-mp4]].


## [2026-10-03] ingest | `dvcC` en MP4 : `-strict unofficial` (v0.8.9.49)

Mesuré : sans l'option, ffmpeg n'écrit pas la configuration DV en MP4 ;
depuis un flux brut, jamais. Copie DV d'IRIS corrigée (IE-109). Décisions
d'IE-108 consignées. Pages touchées : [[hdr-dolby-vision]],
[[source-2026-10-03-dv81-mp4]].


## [2026-10-03] ingest | Réencodage DV en MP4 (IE-108, v0.8.9.57)

Le réencodage DV ne force plus le MKV : mkvmerge puis remux MP4 par ffmpeg.
Mesuré sur l'extrait Apes : `hvc1`, `dvcC` P8 compat. 1, RPU intact
(2 270 images). Pages touchées : [[conteneurs]], [[hdr-dolby-vision]].

## [2026-10-04] ingest | `mov_text` désynchronisé après un long silence (v0.8.9.62)

VF forcée de *Film J* affichée dès les premières images : le muxeur
MP4 de ffmpeg écrase les temps d'un `mov_text` après plus de 2³¹ µs de
silence. Seuil mesuré, MKV indemne, contournement par répliques invisibles.
Source : [[source-2026-10-04-mov-text]]. Pages touchées : [[sous-titres]],
[[ffmpeg]], [[pieges-et-lecons]].

## [2026-10-04] ingest | Localisation : politique de traduction et glossaire (v0.8.9.73)

Audit de localisation (82 constats) et décisions de l'utilisateur : ce qui ne se
traduit jamais, noms de piste selon la langue de la piste, console de démarrage
en anglais seul, arbitrages du glossaire (SKIP invariant, Dry run, Guided,
« lossless » gardé). Glossaire dans `locales/glossaire.fr.csv`.
Source : [[source-2026-10-04-localisation]]. Pages touchées : [[localisation]].

## [2026-10-06] ingest | SAR non carré après `scale` (v0.8.9.79)

*Titre-Film* 3832×1600 ramené en 1080p, puis un 1918×802 H264 réencodé en HEVC :
Jellyfin transcode, vidéo jugée anamorphique. `scale` compensait l'arrondi par un
SAR de 192079:192000 et 959:960 ; `setsar=1` ajouté. Source :
[[source-2026-10-06-sar-scale]]. Pages touchées : [[ffmpeg]], [[jellyfin]],
[[pieges-et-lecons]].

## [2026-10-06] ingest | Retrait DV en MP4 confirmé sur le G3 (IE-72)

L'utilisateur confirme que la correction d'IE-69 tient sur le téléviseur. Question
retirée de [[questions-ouvertes]]. Source : [[2026-10-06-declaration-ie72]].
Pages touchées : [[lg-oled-g3]].

## [2026-10-07] ingest | Formats localisés arbitrés (IE-90)

Quatre choix de l'utilisateur : point décimal fixe, octets TB/GB/MB/KB en
anglais, « 12% » sans espace dans toutes les langues, quota OpenSubtitles laissé
brut. Source : [[2026-10-07-decisions-formats]]. Pages touchées : [[localisation]].

## [2026-10-07] ingest | Lanceurs et console arbitrés (IE-91)

Deux choix de l'utilisateur : la langue se charge avant la bannière, qui suit
donc `[app] language` ; `launcher/build.bat` passe en anglais avec les autres
lanceurs. Source : [[2026-10-07-decisions-console]]. Pages touchées :
[[localisation]].

## [2026-10-07] ingest | Choix de la langue arbitré (IE-92)

Trois choix de l'utilisateur : langues proposées = catalogues livrés, nommés
dans leur langue ; anglais si Windows est dans une langue non traduite ; message
seulement après un changement. Source : [[2026-10-07-decisions-choix-langue]].
Pages touchées : [[localisation]].

## [2026-10-07] ingest | Anglais source relu (IE-93)

Relecture des 883 messages contre le glossaire et captures de tous les écrans en
anglais : conventions US et noms d'écrans fixés, deux troncatures propres à
l'anglais corrigées. Pas de source brute : décisions prises pendant la
relecture, consignées dans la page. Pages touchées : [[localisation]].

## [2026-10-07] ingest | Annexes Jellyfin d'une vidéo (IE-116)

Format des `.nfo` et images que Jellyfin dépose à côté d'une vidéo, relevé sur
deux dossiers de la bibliothèque. Choix de l'utilisateur : ils partent avec la
source (après encodage et `Ctrl+D`), sans option séparée ; les `.srt` restent.
Pages touchées : [[jellyfin]].

## [2026-10-07] ingest | Tests de la localisation (IE-94)

Smoke, captures, guide et planchers de colonnes dans les deux langues ;
garde-fous structurels. Trois textes français en dur trouvés et corrigés.
Pages touchées : [[localisation]].

## [2026-10-07] ingest | Documentation en deux langues (IE-95)

README et GUIDE en anglais, versions françaises en `.fr.md`. Dérives du guide
français corrigées au passage. Pages touchées : [[localisation]].

## [2026-10-07] query | Hors scope de la spec arbitré (IE-82)

Six lignes gardées hors scope avec leur raison, cinq retirées parce que faites,
l'analyse récursive en parallèle placée en v0.9.0 (IE-117). Fait relevé : pas
de corbeille Windows sur un partage réseau, d'où le refus d'une corbeille pour
`Ctrl+D`. Spec § 19. Pages touchées : aucune.

## [2026-10-07] ingest | Téléchargement OpenSubtitles vérifié (IE-79)

L'utilisateur déclare le téléchargement fonctionnel, sans relevé du parcours.
Question retirée de [[questions-ouvertes]] ; les refus 401/406/429 restent
éprouvés en simulation seulement. Source : [[2026-10-07-declaration-ie79]].
Pages touchées : [[opensubtitles]].

## [2026-10-07] ingest | Piste sans perte vidée : plus reproduite (IE-80)

Défaut du 2026-08-28 rejoué sous ffmpeg 8.1.2 et 8.1.3 : flux synthétiques et
réels, fichier du signalement, commande complète d'IRIS sans passe — aucune
piste vidée. Passe préalable gardée par choix de l'utilisateur. Question
retirée de [[questions-ouvertes]]. Source : [[2026-10-07-piste-vide-ffmpeg-81]].
Pages touchées : [[audio]], [[pieges-et-lecons]].

## [2026-10-08] ingest | Sources disque et `.ts` (IE-118)

Sondage des deux ISO et des deux `.ts` d'essai : capacités des builds ffmpeg,
langues absentes hors mkvmerge, lecteur monté en lecture seule, encodages
courts réussis. Nouvelle page [[disques-optiques]]. Source :
[[2026-10-08-sondage-disques]]. Pages touchées : [[ffmpeg]], [[mkvmerge]].

## [2026-10-08] ingest | Langues des `.m2ts`, cœur AC-3, sous-titres TNT (IE-119)

Une langue complétée par mkvmerge doit être écrite par `-metadata`, ffmpeg ne
la voyant pas ; la TrueHD et son cœur AC-3 partagent un PID ; libzvbi présent
dans le BtbN seulement. Pages touchées : [[disques-optiques]].

## [2026-10-08] ingest | Titres de Blu-ray (IE-120)

Playlists `.mpls` du disque d'essai lues sans outil, validées contre mkvmerge ;
doublons à chapitres différents ; assemblage mkvmerge d'une playlist de deux
clips ; chapitres posés par FFMETADATA ; signature AACS des clips. Pages
touchées : [[disques-optiques]].

## [2026-10-08] ingest | Titres de DVD et outil DVD (IE-121)

IFO du DVD d'essai lus sans outil, validés contre ffprobe `dvdvideo` ; chemin
`VIDEO_TS` exigé par libdvdread à la racine d'un lecteur ; extraction MKV
mesurée ; BtbN n9.0 installé et éprouvé. Pages touchées : [[disques-optiques]].

## [2026-10-08] ingest | Entrelacement des sources disque et TNT (IE-122)

`field_order` et `idet` sur le DVD et les deux `.ts` : un `.ts` déclaré
progressif est entrelacé par passages ; bwdif mesuré sur le DVD, et un artefact
de la détection « multi » d'`idet` sur les scènes sombres. Pages touchées :
[[disques-optiques]].

## [2026-10-08] lint | Conteneur d'une greffe (IE-123, CR-15)

La page disait qu'une piste externe impose le MKV ; le code ne l'impose que pour
un codec qui l'exige, et un mux seul sort toujours en MKV. Corrigé avec la spec.
Pages touchées : [[conteneurs]].

## [2026-10-09] ingest | Greffes : jeu de caractères, drapeaux, polices (IE-125)

Constats CR-20, 23, 25, 50 de la revue, reproduits en tests de bout en bout
(ffmpeg et mkvmerge de `bin/`). Pages touchées : [[sous-titres]].

## [2026-10-09] ingest | Greffes : langue dans le nom, long silence (IE-125 2/3)

Mots de titre pris pour des langues (CR-26) ; sous-titre greffé tardif en MP4
reproduit de bout en bout, décalage négatif par `-ss` vérifié sur un `.srt`.
Pages touchées : [[sous-titres]].

## [2026-10-09] ingest | Formats texte et extraction (IE-125 3/3)

MicroDVD refusé par mkvmerge et ffmpeg, WebVTT sans heures, horodatage à
quatre chiffres, extraction d'un sous-titre embarqué sans délai fixe.
Pages touchées : [[sous-titres]].

## [2026-10-09] ingest | Chapitres d'une playlist par mkvmerge (IE-126 2/3)

`mkvmerge --chapters` accepte une `.mpls` et y lit les marques (mesuré, v102.0) :
les chemins Dolby Vision d'un titre de Blu-ray gardent ainsi leurs chapitres.
Pages touchées : [[mkvmerge]].

## [2026-10-09] ingest | Playlist partielle d'un clip (IE-127 1/3)

Une playlist peut ne jouer qu'une partie de son clip ; mkvmerge respecte ses
bornes (mesure de la revue de code). Pages touchées : [[disques-optiques]].

## [2026-10-09] ingest | Cellules d'un DVD et LPCM (IE-127 2/3)

Table C_PBKT validée sur le DVD d'essai (lue dans l'ISO) ; `pcm_dvd` refusé
par Matroska en copie, accepté en PCM. Pages touchées : [[disques-optiques]].

## [2026-10-09] ingest | DTS:X IMAX (IE-128)

Troisième variante sans perte du profil DTS de ffmpeg. Pages touchées : [[audio]].

## [2026-10-09] ingest | zscale et étiquettes, SAR (IE-130)

La conversion SDR échoue sans étiquettes de couleur ; filtre de pixels carrés
mesuré. Pages touchées : [[ffmpeg]].

## [2026-10-09] ingest | Empreintes publiées des outils (IE-132 1/3)

Mesuré : gyan.dev publie `<archive>.sha256` (l'URL roulante redirige en 303 vers
celui du build courant), BtbN et quietvoid/dovi_tool un `digest` par asset
(absent sur dovi_tool 2.1.0, antérieure), MKVToolNix un `sha256sums.txt` par
release. Page mise à jour : [[ffmpeg]].

## [2026-10-09] ingest | Lanceurs sous Windows (IE-132 2/3)

Essais réels, ancien et nouveau lanceur : `launch.bat` dans `Test!x` (le `!`
effacé fait démarrer le `main.py` du dossier courant), `l'essai` (bandeau sans
version), lanceur C# dans `A;B` (`wt.exe` coupe au `;`, `\;` passe), raccourci
de `build.bat` avec apostrophe. Page mise à jour : [[pieges-et-lecons]].

## [2026-10-09] ingest | Lanceur C# et `NoDefaultCurrentDirectoryInExePath` (IE-132 3/3)

Mesuré : avec la variable définie, `cmd /c launch.bat` ne trouve pas le script
du dossier courant, par `wt.exe` comme par le repli `cmd.exe` ; `.\launch.bat`
passe. Page mise à jour : [[pieges-et-lecons]].

## [2026-10-09] lint | Release v0.9.0

`tests/test_wiki.py` passé. Questions ouvertes relues pour la release : tout ce
qui reste attend un essai sur le G3 ou un échantillon, reporté après la v0.9.0
(décision de l'utilisateur) ; trois questions de la revue IE-114 ajoutées.
Page mise à jour : [[questions-ouvertes]].

## [2026-10-20] ingest | `.ts` IPTV et paquet AAC corrompu (v0.9.0.5)

Mesuré, ffmpeg n8.1.3 : trois `.ts` IPTV fournis par l'utilisateur échouent à
la recopie de l'AAC en MP4 (`aac_adtstoasc`) sur un paquet marqué corrompu ;
`-fflags +discardcorrupt` les sauve. Reproduit sur un `.ts` de synthèse (136
cas sur 143). Pages mises à jour : [[audio]], [[ffmpeg]].

## [2026-10-21] ingest | Audio anglaise contre VF, et vérification depuis l'assistant (v0.9.0.6)

Mesuré, code v0.9.0.5 : une E-AC-3 anglaise contre une VFF du même montage sort
à +260 ms, confiance 0,86, tiers à 10 ms ; la VF du donneur confirme à 1,00.
L'assistant ne permettait pas de vérifier une mesure refusée : `R` ouvre
désormais le recalage (IE-142). Page mise à jour : [[synchronisation]].

## [2026-10-28] ingest | Intel Quick Sync sur le portable (v0.9.0.9)

Observé sur un i5-1135G7 : QSV encode H.264, HEVC 8 et 10 bits, VP9, pas
l'AV1. IRIS retient désormais QSV sur sondage quand il n'y a pas de NVIDIA.
Restent à mesurer sur la puce : débit contre cible, HDR10, `-hwaccel qsv`.
Page mise à jour : [[codecs-video]].

## [2026-10-28] ingest | Premiers encodages QSV sur le portable

Observé : SDR et HDR10 corrects en `hevc_qsv`, HDR10 conservé ; débit à
92-93 % de la cible avec la marge de NVENC. Page mise à jour : [[codecs-video]].

## [2026-10-28] ingest | Plafond de débit QSV

Observé sur le portable : plafond = cible → 74 % ; 1,5 × → 93-96 % ; 2 × →
91-95 %. La règle de NVENC reste la bonne pour QSV. Page mise à jour :
[[codecs-video]].

## [2026-10-28] ingest | Source HDR10 de l'essai QSV

La source n'a pas de MaxCLL/MaxFALL ; l'écran de mastering est identique en
sortie. Le HDR10 passe entier à travers `hevc_qsv`. Page : [[codecs-video]].

## [2026-10-28] ingest | AV1 refusé par Quick Sync sur Tiger Lake

Observé : `av1_qsv` refusé en 8 et 10 bits (« Current codec type is
unsupported »). Le message de refus d'IRIS citait NVENC : corrigé en
v0.9.0.10. Page : [[codecs-video]].

## [2026-10-28] ingest | Décodage matériel Quick Sync (v0.9.0.11)

Observé sur le portable : `d3d11va` ralentit (76 s contre 60), la chaîne
tout-puce (`vpp_qsv`) accélère (18 s), HDR10 conservé. Mesuré ici : SAR
compensateur d'une mise à l'échelle matérielle, arrondi de `scale`. Pages
mises à jour : [[codecs-video]], [[ffmpeg]].

## [2026-10-28] ingest | Décodage NVDEC et `scale_cuda` (v0.9.0.12)

Mesuré sur la RTX A4500 : `-hwaccel cuda` avec `scale` au processeur ne
gagne rien (28 s, comme sans décodage matériel) ; tout sur la carte avec
`scale_cuda` : 5,6 s, sorties identiques. Pages mises à jour :
[[codecs-video]], [[ffmpeg]].

## [2026-10-28] ingest | Passe DV sur la carte, plage pleine (v0.9.0.13)

Mesuré sur la RTX A4500 : la passe vidéo du réencodage DV, gardée sur la
carte, passe de 21 s à 13,5 s, flux identique bit à bit. `scale_cuda` garde
la plage pleine comme `scale`. Pages mises à jour : [[codecs-video]],
[[ffmpeg]].

## [2026-10-28] ingest | Passe DV sur la puce Intel (v0.9.0.14)

Observé sur le portable : la passe vidéo du réencodage DV, gardée sur la
puce, passe de 51 s à 38 s, mêmes images, HDR10 conservé, PSNR 62,5 dB.
Page mise à jour : [[codecs-video]].

## [2026-10-29] ingest | DV → HDR10 en 4K, preset slow (v0.9.1.1)

Mesuré sur la RTX A4500 : un réencodage DV → HDR10 ne garde aucune donnée
DV ; en preset `slow` 4K, garder les images sur la carte ne gagne rien
(38 s). README nuancé. Page mise à jour : [[codecs-video]].

## [2026-10-29] ingest | Fichier collé, reprise hors puce (v0.9.1.2)

Mesuré sur la RTX A4500 : un fichier de deux encodages collés arrête la
chaîne tout-carte au raccord (« Error reinitializing filters! ») ; le chemin
processeur passe. Pages mises à jour : [[ffmpeg]], [[pieges-et-lecons]].

## [2026-10-29] ingest | Raccord : Quick Sync et passe vidéo DV

Observé par l'utilisateur : `vpp_qsv` passe le fichier collé sans reprise.
Mesuré : la passe vidéo DV sur NVIDIA s'arrête au raccord comme le chemin
standard, sans reprise dans IRIS. Page mise à jour : [[ffmpeg]].

## [2026-11-01] ingest | AMD AMF, expérimental (v0.9.1.9)

Écrit sans carte AMD. Lu dans `ffmpeg -h encoder=hevc_amf` (gyan.dev
8.1.2) : `-quality` au lieu de `-preset`, `p010le` et pas `yuv420p10le`,
`-rc vbr_peak`. Mesuré sur le Shadow : la sonde refuse en code 171 ; les
options générées passent l'analyse de ffmpeg. Pages mises à jour :
[[codecs-video]], [[questions-ouvertes]].

## [2026-11-01] ingest | WebVTT `S_TEXT/WEBVTT` illisible par ffmpeg (v0.9.1.10)

Constaté sur un encodage de l'utilisateur (cérémonie de clôture JO 2024) :
« sous-titres : préparation échouée ». Mesuré : ffmpeg 8.1.2 et 8.1.3 ne
lisent ni ne copient la piste ; ffprobe en lit les paquets. Question ouverte
de UX-21 tranchée (retirée de [[questions-ouvertes]]). Pages mises à jour :
[[sous-titres]], [[ffmpeg]].

## [2026-11-01] ingest | AVI au fourcc nul : HEVC pris pour de l'image brute (v0.9.1.11)

Constaté sur un encodage de l'utilisateur (un concert en AVI,
« Conversion failed! »). Mesuré : ffprobe dit `rawvideo`, le premier paquet
est un VPS HEVC ; `-c:v hevc` avant `-i` fait passer encodage et recopie.
Page mise à jour : [[conteneurs]].

## [2026-11-01] ingest | DV profil 5 converti : vert et violet ; libplacebo (v0.9.1.12)

Signalé par l'utilisateur (Smile 2 en HDR10 « vert »). Mesuré : source en
profil 5 (compat 0), sortie sans balise de couleur ; `libplacebo` du BtbN
n8.1.3 rend des couleurs justes en HDR10 et en SDR. Pages mises à jour :
[[hdr-dolby-vision]], [[ffmpeg]].

## [2026-11-02] ingest | FLAC et PCM sans perte (v0.9.1.13)

Signalé par l'utilisateur (concert FLAC, profil `preserve_hd_audio = true`,
sortie en AC3). Lu dans le code : FLAC ni sans perte ni compatible, donc
transcodé. Page mise à jour : [[audio]].

## [2026-11-02] ingest | Emplacements : partages SMB de l'accueil (v0.9.1.14)

Demandé par l'utilisateur (IE-161). Mesuré : `WNetAddConnection2W` refuse un
partage inexistant (67) sans délai ; `WNetOpenEnumW` liste les connexions de
la session. Page mise à jour : [[sous-processus]].

## [2026-11-02] ingest | Gestion des emplacements (v0.9.1.15)

IE-162. Mesuré : `CredWriteW` en `CRED_TYPE_DOMAIN_PASSWORD` depuis un
processus ordinaire, `CredReadW` rend le compte, `CredDeleteW` le retire
(vérifié par `cmdkey /list`). Page mise à jour : [[sous-processus]].

## [2026-11-04] ingest | Super-résolution, chaîne libplacebo (v0.9.1.19)

IE-168. Mesuré : échappement à deux niveaux d'un chemin dans `-vf`, durée de
la sonde Vulkan, encodage de bout en bout en une et deux passes. Page mise à
jour : [[ffmpeg]].

## [2026-11-05] ingest | Super-résolution : note de conception, extrait de comparaison (v0.9.1.21)

IE-170. Ingérée : la note `conception_upscaling_2026-11-03.md` (mesures des
2026-11-03 et 2026-11-04, jugement de l'utilisateur, contrôle TV confirmé).
Mesuré : extrait de comparaison en 154 s sur RTX A4500. Pages mises à jour :
[[codecs-video]], [[noms-de-release]], [[questions-ouvertes]].

## [2026-11-06] ingest | Remux des fichiers à la vidéo bonne (v0.9.1.22)

IE-175. Une source SKIP dont une piste audio retenue est convertie, ou dont un
PGS est doublé par un SRT, passe en `REMUX` (vidéo recopiée). Page mise à jour :
[[audio]].

## [2026-11-06] ingest | Forfait multicanal en E-AC3 (v0.9.1.23)

Mesuré : AC3 demandé à 768k sort à 640 000 b/s sans erreur ; E-AC3 5.1 à 768k
sort à 767 615 b/s. Page mise à jour : [[audio]].

## [2026-11-06] lint | Plafond E-AC3 : la doc annonçait 6 144k au lieu de 1 024k

Le plafond est descendu à 1 024k en v0.8.1.26 ; le guide, le formulaire de
profil, la spec § 8.5 et [[audio]] disaient encore « un TrueHD à 3 501k sort à
3 501k ». Alignés sur `CODEC_MAX_BPS`.

## [2026-11-07] ingest | OCR des PGS (v0.9.1.25)

Mesures nOCR / Tesseract sur quatre films, politique retenue : [[sous-titres]].

## [2026-11-07] ingest | OCR des VobSub (v0.9.1.26)

Essai seconv sur les VobSub de *L'Égyptien*, extraction en `.mks` : [[sous-titres]].

## [2026-11-08] ingest | SAR manquant, The Kid (v0.9.1.27)

Indices de proportion d'un AVI issu de DVD, `cropdetect`, Wikidata P2061, `-aspect` en copie : [[ffmpeg]].

## [2026-11-08] ingest | Image de comparaison des proportions (v0.9.1.29)

`thumbnail`, `hstack`, `drawtext` avec `fontfile` échappé sous Windows : [[ffmpeg]].

## [2026-11-08] ingest | Télécinéma inverse (v0.9.1.30, IE-174)

*The Kid* et *Cure in Orange* sondés par `idet`, `fieldmatch`, `mpdecimate` :
télécinéma irrégulier contre vraie vidéo, marqueurs absents ou faux.
Pages touchées : [[disques-optiques]].

## [2026-11-08] ingest | yt-dlp et Deno (v0.9.1.31, IE-180)

Page EJS de yt-dlp et releases GitHub : moteur JavaScript, scripts inclus,
empreintes. Pages touchées : [[yt-dlp]], [[questions-ouvertes]].

## [2026-11-08] ingest | Revue d'interface sur captures (v0.9.1.32)

Vingt-huit captures de la v0.9.1.31 : la touche `Home` se lisait « Accueil »
en français, faute de contexte (même `msgid` que l'écran d'accueil). Pages
touchées : [[localisation]].

## [2026-11-10] ingest | Liste d'une chaîne YouTube (v0.9.2.5, IE-181)

Options de yt-dlp pour lister une chaîne sans compte (`--flat-playlist`,
`--playlist-items`, `youtubetab:approximate_date`) et champs supposés des
entrées à plat. Pages touchées : [[yt-dlp]], [[questions-ouvertes]].

## [2026-11-10] query | Plans Linux et macOS (IE-183, IE-184)

Note `conception_portabilite_2026-11-10.md` : état des lieux du code propre à
Windows, sources des outils par système, ordre de livraison. Huit décisions
attendues de l'utilisateur. Pages touchées : [[questions-ouvertes]].

## [2026-11-13] ingest | Revue de code et d'interface (v0.9.2.6)

Rapport `revue_code_2026-11-13.md` (CR-113 à CR-148). Trois comportements de
ffmpeg 6.1.1 relevés en reproduisant les constats : `mov_text` refusé en
copie vers Matroska, `.srt` UTF-16 converti de travers sous `-sub_charenc
CP1252`, mire progressive classée entrelacée. Pages touchées : [[ffmpeg]],
[[questions-ouvertes]].

## [2026-11-13] ingest | Sous-titres UTF-16 et `mov_text` rejoués en ffmpeg 8.1.2

Les deux relevés ffmpeg de la revue se reproduisent dans le 8.1.2 de `bin/` :
`mov_text` recopié vers Matroska refusé (code 127), converti juste par
`-c:s:N srt` ; `.srt` UTF-16 à BOM lu juste sans `-sub_charenc`, détruit avec
`CP1252` comme avec `UTF-16`. mkvmerge v103.0 suit le BOM quel que soit
`--sub-charset` et convertit seul un « Timed Text ». Question ouverte retirée.
Corrigé en v0.9.2.9 (IE-187) et dans IE-188. Pages touchées : [[ffmpeg]],
[[mkvmerge]], [[sous-titres]], [[questions-ouvertes]].

## [2026-11-13] ingest | Lecture arrêtée par le greffon TranscodeKiller

Une sortie IRIS « plante au bout de quelques secondes » dans le client web
(Chrome 151, Windows). Le journal du serveur montre le greffon TranscodeKiller
tuant le remux HLS (audio E-AC3 converti pour Chrome) 1,3 s après son
lancement, puis sa relance ; ffmpeg sort avec le code 0. Pages touchées :
[[jellyfin]], [[chaine-de-diffusion]].

## [2026-11-13] query | Règle du greffon TranscodeKiller

Lue dans son code source : il tue une session **Transcode** (un remux à audio
converti compte) quand l'**élément** dépasse 1920 × 1080 — dimensions de la
version principale, pas de la version lue. Explique la coupure d'une version
1080p regroupée avec une 2160p. Page touchée : [[jellyfin]].

## [2026-11-14] ingest | Tag `BPS` périmé recopié par ffmpeg

Un épisode HEVC à 2 554k au total (vidéo ≈ 2 042k) annonçait `BPS=4691353`
et `NUMBER_OF_BYTES=1346444314` pour un fichier de 735 Mo : statistiques
écrites par mkvmerge v79 sur la source H264, recopiées par ffmpeg
(`hevc_nvenc`) lors du réencodage. Essai contrôlé avec ffmpeg 8.1.2 : une
source mkvmerge transcodée en HEVC 500k garde `BPS=2883688`. Le tag `ENCODER`
du conteneur ne désigne pas le dernier outil (un remux mkvmerge garde
`Lavf…`). IRIS ne retire pas ces tags de ses sorties. Corrigé côté lecture en
v0.9.3.1 (IE-199). Pages touchées : [[ffprobe]], [[audio]].

## [2026-11-14] ingest | Statistiques vidées des sorties

Avec ffmpeg 8.1.2, `-metadata:s:v:0 BPS=` (valeur vide) retire le tag de la
sortie Matroska ; une piste recopiée garde ses statistiques mkvmerge, justes.
IRIS vide désormais `BPS`, `NUMBER_OF_BYTES`, `NUMBER_OF_FRAMES` et
`_STATISTICS_*` sur les pistes réencodées (v0.9.3.1, IE-199). Page touchée :
[[ffprobe]].

## [2026-11-14] ingest | Titre global recopié, avertissement UDTA

Avec ffmpeg 8.1.2 et le mkvmerge de `bin/`, le titre global de la source passe
dans la sortie (mkvmerge le prend même sur une entrée seconde) ;
`-metadata title=` et `--title ""` le retirent, en MP4 comme en Matroska.
« UDTA parsing failed retrying raw », relevé sur la sortie d'*Alien*
([[source-2026-11-13-transcodekiller]]), vient du titre d'une piste en MP4
(boîte `name`), relu malgré l'avertissement. IRIS vide le titre global de ses
sorties en v0.9.3.3 (IE-198). Page touchée : [[conteneurs]].
## [2026-11-16] ingest | Options de qualité NVENC mesurées en VMAF (IE-201)

Relevé brut [[2026-11-16-nvenc-options-vmaf]] : 92 encodages `hevc_nvenc` à
3500k sur quatre extraits libres (*Tears of Steel*, *Sintel*), VMAF et PSNR
contre la source. `fast` = P1, `medium` = P4, `slow` = P7 + multipasse
(vérifié bit à bit). Main10 en SDR seul gain net (+0,1 à +0,4 VMAF) ;
`-b_ref_mode` et `-multipass` sans effet en `fast`/`medium`. Décision de
l'utilisateur en attente : [[codecs-video]] sera complété une fois tranché.

## [2026-11-16] ingest | Conversion H.264 → HEVC opt-in (IE-202)

Décisions de l'utilisateur : ratio 0,70, plancher 2 500k, rien sous 1080p,
clés exposées dans l'éditeur de profils. Livré en v0.9.3.5. Page touchée :
[[codecs-video]].

## [2026-11-16] ingest | Main10 en SDR pour HEVC NVENC retenu (IE-201)

Décision de l'utilisateur : proposition 1 seule (main10 pour toute sortie
HEVC NVENC ouverte en 10 bits au sondage). Lookahead, preset de
`movie_1080p_basic` : non retenus pour l'instant. Mesuré au passage :
`scale_cuda=format=p010le` garde la plage pleine. Livré en v0.9.3.6. Page
touchée : [[codecs-video]].

## [2026-11-17] ingest | Une sortie SDR en main10 garde son `10bits` (v0.9.3.7)

Conséquence d'IE-201, relevée en livrant celle-ci : le nom d'une sortie SDR
retirait `10bit` alors que le HEVC de NVENC la réencode en main10. Le
retrait ne joue plus que pour une sortie en 8 bits ; une seule règle
(`encoder.hevc_sdr_en_10_bits`) décide du format et du nom. Pages touchées :
[[hdr-dolby-vision]], [[noms-de-release]].

## [2026-11-17] query | Sous-titres d'une piste mal entrelacée, muets dans mpv

Cas *The Odyssey (2026)* 2160p (`resources_files/`, écrit par `mkvmerge
v103.0`, pas par IRIS_Encode) : dans mpv, la piste « Français (complet) »
n'affiche que sa 1re réplique ; le lecteur multimédia de Windows les affiche
toutes. Contenu sain (2 137 répliques). Cause, mesurée avec `ffprobe
-show_entries packet=pts_time,pos` : 1re réplique (0:33) à l'octet 48 Mo,
les suivantes (0:40 → 2:52) entassées vers 17 419 Mo, soit vers 2:45 du film ;
mpv lit dans l'ordre et ne les trouve qu'au générique. Réparé par remux
(piste extraite puis regreffée par mkvmerge, qui range chaque réplique à son
instant ; marquages « forcé » inversés corrigés au passage) : `….remux.mkv`,
réplique de 1:24:52 affichée dans mpv. Détection dans l'outil : IE-203.

## [2026-11-23] ingest | Silo : E-AC3 transcodé par le client web, piste AAC de secours

Sortie IRIS de Silo S01E01 (E-AC3 5.1 Atmos fre + eng) transcodée par
Jellyfin dans un navigateur. Décision de l'utilisateur : AAC stéréo avant
chaque piste, par défaut (v0.9.3.12, `audio_aac_fallback`). Pages
modifiées : [[audio]], [[jellyfin]].

## [2026-11-24] ingest | Remux MP4 illisibles : `hvcC` vide sous `hvc1` (IE-205)

Signalement : un répertoire passé en v0.9.3.12 avec un profil `*_delete`,
tous les fichiers illisibles, sources supprimées. Cas mesuré : *3 Body
Problem* S01E01 (`…H265.remux-iris.mp4`), remux « AAC » : `hvcC` de 8 octets.
Reproduit sur une source fabriquée (`hvcC` à 0 tableau, MKV et MP4). Deux
causes : la copie sous `-tag:v hvc1`, et `defaut_sortie` qui prenait le refus
de ffprobe pour une durée illisible. Corrigé en v0.9.3.14 ; sorties réparées
par `outils/reparer_hvcc.py` (décodage complet sans erreur). Pages
modifiées : [[conteneurs]], [[ffmpeg]], [[pieges-et-lecons]].

## [2026-11-24] query | Le retrait DV vers MP4 a-t-il le défaut d'IE-205 ?

Non. `build_strip_mp4` impose `hvc1` à une copie, mais `dovi_rpu=strip=1`
réécrit l'en-tête depuis les paramètres du flux : `hvcC` complète, sortie
décodée sans erreur, sur la source fabriquée à `hvcC` vide. Sans le filtre,
même copie illisible. Test de garde ajouté. Page modifiée : [[conteneurs]].

## [2026-11-26] ingest | VMAF de NVENC selon le débit, 1080p SDR et HDR10

Relevé brut [[2026-11-26-vmaf-debits]] : 40 encodages `hevc_nvenc` `medium`
main10 de 2 000 à 5 000k, sur les extraits SDR d'IE-201 et quatre extraits
HDR10 1080p d'un épisode WEB en DV profil 5 (référence FFV1 par le filtre
`libplacebo` d'IRIS). De 2 500k à 3 500k : +0,5 VMAF en HDR, +0,7 à +1,8
en SDR, +6,7 sur le 1er centile d'une scène sombre SDR. Courbe HDR presque
plate, peut-être par insensibilité de VMAF au PQ (supposé). Pages
modifiées : [[codecs-video]], [[questions-ouvertes]].

## [2026-11-27] ingest | VMAF de NVENC selon le débit : données complètes

Relevé brut [[2026-11-27-vmaf-debits-complement]] : les 56 encodages du banc
du 2026-11-26, dont 16 à 2 200k et 8 000k absents du premier relevé, avec
5e centile et PSNR-Y. De 5 000k à 8 000k : +0,4 à +0,6 VMAF en HDR, +0,2 à
+1,7 en SDR ; constats du 2026-11-26 inchangés. Page modifiée :
[[codecs-video]].

## [2026-11-28] ingest | VMAF de NVENC selon le débit, 2160p HDR10

Relevé brut [[2026-11-28-vmaf-debits-4k]] : 32 encodages `hevc_nvenc`
`medium` main10 de 3 000 à 20 000k sur les quatre extraits HDR10 du banc
1080p, gardés en 2160p. Banc lancé le 2026-11-26, interrompu à 29 points,
achevé ce jour ; jamais consigné jusque-là. Modèle 4K : 97,1 à 8 000k,
97,9 à 12 000k, 98,8 à 20 000k, sans coude ; 1er centile de la scène sombre
+2,7 de 8 000 à 12 000k. Page modifiée : [[codecs-video]].

## [2026-11-28] ingest | Palier « basic » : HDR mesuré et vu, SDR en cours

Note de suivi [[2026-11-28-debits-basic]], tenue au fil de la série. HDR vers
le bas (1 000-1 800k en 1080p, 1 500-2 500k en 4K) et planches à l'œil :
VMAF ne voit pas la bouillie en HDR 1080p, l'œil si. Limites basses retenues
par l'utilisateur, non appliquées : 1 500k (1080p), 3 000k (4K). SDR 1080p
(*Everything Everywhere*, *Redux Redux*) et 4K (*Tears of Steel*, master Xiph)
en cours.

## [2026-11-29] ingest | Débit d'une 4K ramenée en 1080p (banc lancé)

Note de suivi [[2026-11-29-reduction-4k-1080p]], tenue au fil du banc. Cas de
l'utilisateur : 4K HEVC à environ 3 300k, profil 1080p ; la règle actuelle
réencode au débit de la source (taille inchangée). Hypothèse testée : cible =
source ÷ 2, bornée 2 000k – palier. Sources : *The Equalizer 2* (HDR10) et
*Jurassic World Rebirth* (SDR), trois extraits chacun, 1 600 à 3 300k.

## [2026-11-29] ingest | Cadence déclarée fausse (200 i/s pour 25)

Relevé brut [[2026-11-29-cadence-declaree-fausse]] : un MKV HDTV 720p déclare
une durée d'image de 5 ms ; NVENC répartit la cible sur 200 i/s et sort à
272k pour 2 000k demandés. `-r 25` corrige (2 125k, aucune image perdue).
IRIS ne pose pas de cadence : défaut *supposé*, entrée TODO IE-209.
Aussi : bancs [[2026-11-29-reduction-4k-1080p]] (complet) et
[[2026-11-29-agrandissement-720p]] (en cours).

## [2026-11-29] ingest | Bancs réduction 4K → 1080p et agrandissement : terminés

Notes figées [[2026-11-29-reduction-4k-1080p]] (24 points, 4 planches) et
[[2026-11-29-agrandissement-720p]] (40 points, 4 planches). Réduction :
« source ÷ 2 » fait des blocs en SDR (*Jurassic World*, scène de nuit sur
l'eau) ; proposition non décidée : cible = min(palier, max(2 000k, 0,75 ×
source)). Agrandissement : en 720p, la super-résolution ne fait pas mieux que
le lecteur à débit égal et à peine mieux au palier 1080p ; en SD, le gain se
voit, 2 500k le garde. Pages de synthèse non mises à jour : les propositions
attendent la décision de l'utilisateur (IE-207 / IE-208).

## [2026-11-29] ingest | Conversion H.264 → HEVC : quel rapport (banc terminé)

Décisions de l'utilisateur (soir), non appliquées : réduction 4K → 1080p à
`min(palier, max(2 000k, 0,85 × source))` (« conservateur en qualité » ; 0,75
n'avait pas été vu à l'œil) ; pas de super-résolution en 720p, SD agrandie
vers ≈ 2 500k. Puis question sur un H.264 1080p à 4 000k : le CAS 1 ignore le
codec (saut de sortie en profil standard). Note [[2026-11-29-conversion-h264-hevc]] :
rapport 0,85 / 0,70 / 0,55 mesuré sur sources réelles et fabriquées, planches ;
0,85 seul sans défaut visible. Rapport daté
`rapport_conversion_h264_2026-11-29.md` (titres neutralisés, courbes SVG).
[[codecs-video]] non mis à jour : décision attendue (IE-207).

## [2026-12-03] ingest | Sortie SDR : écran de mastering et MaxCLL de la source gardés

Constat d'IE-208 reproduit (chemin processeur, ffmpeg 8.1.2) : une source
HDR10 ou DV passée en SDR sortait en BT.709 avec l'écran de mastering et le
MaxCLL de la source, dans le conteneur et les SEI. Relevé
[[2026-12-03-sdr-metadonnees-hdr]], source
[[source-2026-12-03-sdr-metadonnees-hdr]] ; [[hdr-dolby-vision]] § Conversion
en SDR. `sidedata=mode=delete` les retire ; IRIS le pose en v0.9.3.23. Chemin
`libplacebo` non mesuré (outil absent du poste). La phrase du TODO qui citait
la spec v0.8.8.9 (« les marques HDR partent ») visait les marques du nom de
fichier, pas les métadonnées du flux.

## [2026-12-04] ingest | Dossier .trickplay de Jellyfin

Nom et emplacement des vignettes trickplay enregistrées à côté du média, lus
dans le code de Jellyfin (`PathManager.GetTrickplayDirectory`,
`TrickplayManager`) : `<nom sans dernière extension>.trickplay\<largeur> - <l>x<h>\<i>.jpg`.
La page de documentation trickplay répondait 404. Page mise à jour :
[[jellyfin]]. Code : `core/annexes.py` (v0.9.3.24).

## [2026-12-04] ingest | Paliers du profil Anime

Banc `banc_anime.py` (onze sources d'animation en 1080p, quatre extraits en
720p, VMAF et CAMBI), resserré à une heure. La 2D numérique plie à 2 000k, le
grain pellicule et la 3D pas avant 3 500k ; CAMBI ne se lit qu'en 8 bits sur
une source 8 bits. Décision : paliers des séries. Relevé :
[[2026-12-04-paliers-anime]] ; page mise à jour : [[codecs-video]].

## [2026-12-04] ingest | Preset Anime : le SRT puis l'ASS

IE-210 livré en v0.9.3.27. Avec `ass_keep_original`, un ASS converti sort en
SRT (drapeaux de la piste), puis en ASS d'origine sans « défaut », polices
gardées. Il suffit de mapper deux fois la même piste source (vérifié de bout en bout
avec ffmpeg 8.1.2). Page mise à jour : [[sous-titres]].

## [2026-12-05] ingest | Schéma de la chaîne de diffusion, transcodage sur le GPU

Le schéma de la stack Jellyfin et de la chaîne vidéo, venu du dossier
d'infrastructure de l'utilisateur, entre dans le dépôt, rendu neutre (ni
domaine, ni adresse, ni numéro de VM) : `docs/img/chaine_diffusion_fr.svg`
et `_en.svg`, affichés dans les deux README et dans [[chaine-de-diffusion]].
Il contredisait le wiki, qui disait le serveur « sans transcodage matériel » :
corrigé dans [[chaine-de-diffusion]], [[jellyfin]] et [[sous-titres]]. Le GPU tient
le temps réel (×1,6 à ×8,9) ; un PGS incrusté en 4K ne le tient toujours pas
(×0,06 à ×0,9). Relevé : [[2026-12-05-transcodage-gpu-serveur]] ; source :
[[source-2026-12-05-transcodage-gpu]].

## [2026-12-09] ingest | Sous-titre plus long que l'image, sortie MP4 effacée

Trois épisodes rapportés « en erreur », rien au journal : leur sous-titre
finit une à sept minutes après l'image, la durée du conteneur aussi. La
sortie MP4, complète, ne compte que l'image et le son ; le contrôle de sortie
la jugeait écourtée et l'effaçait. IE-211 livré en v0.9.3.30 : la durée
attendue est celle de l'image et du son. Relevé :
[[2026-12-09-sous-titre-plus-long-que-l-image]] ; source :
[[source-2026-12-09-sous-titre-long]] ; pages mises à jour : [[sous-titres]],
[[pieges-et-lecons]].

## [2026-12-12] ingest | Cadence déclarée fausse : défaut confirmé et corrigé

Le défaut *supposé* le 2026-11-29 est confirmé dans la chaîne d'IRIS (144k
pour 1 000k) et corrigé en v0.9.3.33 (IE-209). Appris en plus : un flux brut
sort avec huit fois trop d'images. Relevé :
[[2026-12-12-cadence-fausse-correctif]] ; source :
[[source-2026-12-12-cadence-fausse]] ; pages mises à jour : [[codecs-video]],
[[ffmpeg]], [[pieges-et-lecons]].

## [2026-12-14] ingest | Anime fondu dans Series et Series 4K

Décision de l'utilisateur (2026-12-13) : Anime n'avait que les débits de
Series ; le japonais et l'ASS gardé après son SRT passent dans Series et
Series 4K, Anime est retiré, et tout `profiles.toml` existant est migré une
fois (v0.9.3.36, IE-214). Les paliers mesurés sur l'animation restent valables
pour Series. Source : [[source-changelog]] ; pages mises à jour :
[[sous-titres]], [[codecs-video]].

## [2026-12-15] ingest | Sortie MP4 encore effacée : release sans étiquette DURATION

Genius S01E10 « ne se réencodait pas » en Series : encodage complet, puis
sortie effacée par le contrôle de sortie. Sans étiquette `DURATION`, la durée
attendue restait celle du conteneur, allongée de 215 s par un sous-titre.
IE-215 livré en v0.9.3.37 : la fin des derniers paquets d'image et de son se
mesure. Relevé : [[2026-12-15-sous-titre-long-sans-duration]] ; source :
[[source-2026-12-15-sous-titre-long-sans-duration]] ; pages mises à jour :
[[sous-titres]], [[pieges-et-lecons]], [[mkvmerge]].

## [2026-12-15] ingest | Débit vidéo repris sur la durée de l'image

Même épisode : le débit vidéo déduit du conteneur (taille sur sa durée, moins
l'audio) valait 8 733k pour 9 446k à la somme des paquets. IE-216 livré en
v0.9.3.38 : la taille se divise par la durée de l'image et du son, 9 448k.
Relevé : [[2026-12-15-debit-video-duree-image]] ; source :
[[source-2026-12-15-sous-titre-long-sans-duration]] ; page mise à jour :
[[ffprobe]].

## [2026-12-16] query | ffmpeg mort sans message sur le portable (Berlin Station)

Deux AVI XviD échouent sur le portable, cause affichée : la dernière
progression. Rejoués sur le poste fixe avec la commande d'IRIS : complets, code
0 ; sources saines. IE-217 livré en v0.9.3.39 : le code retour d'un ffmpeg
muet est donné. Cause à établir sur le portable : page mise à jour
[[questions-ouvertes]].

## [2026-12-19] ingest | Passage d'une vidéo YouTube

Premier essai du téléchargement sur une vraie page. La coupe de yt-dlp ne
réencode pas, mais laisse les sous-titres entiers ; `Échap` n'arrêtait pas les
enfants de yt-dlp. IE-218 livré en v0.9.3.40. Relevé :
[[2026-12-19-passage-youtube]] ; source : [[source-2026-12-19-passage-youtube]] ;
pages mises à jour : [[yt-dlp]], [[questions-ouvertes]].

## [2026-12-19] ingest | Fin de fichier manquée par `-read_intervals`

Deux épisodes d'Ed, Edd n Eddy jugés « incomplets » après un encodage complet :
la durée attendue était mesurée 8 s trop courte. IE-219 livré en v0.9.3.41.
Relevé : [[2026-12-19-read-intervals-image-cle]] ; source :
[[source-2026-12-19-read-intervals]] ; page mise à jour : [[ffprobe]].

## [2026-12-20] ingest | Passage YouTube muet au début

L'image part de l'image clé, le son du début demandé : 3,0 et 4,7 s de silence
sur la vidéo signalée. IE-222 livré en v0.9.3.43. Relevé :
[[2026-12-20-passage-youtube-son]] ; source :
[[source-2026-12-20-passage-youtube-son]] ; page mise à jour : [[yt-dlp]].

## [2026-12-20] ingest | Sortie MKV allongée par un sous-titre

Trois épisodes de Steven Universe jugés « incomplets » après un encodage
complet : la durée attendue ne comptait pas le sous-titre, celle de la sortie MKV
si. IE-223 livré en v0.9.3.44. Relevé :
[[2026-12-20-sortie-mkv-sous-titre-long]] ; source :
[[source-2026-12-20-sortie-mkv-sous-titre-long]] ; pages mises à jour :
[[sous-titres]], [[pieges-et-lecons]].

## [2026-12-22] ingest | Images ISO sans montage à la main

DVD lu dans l'image par `subfile` et `dvdvideo`, Blu-ray monté sans lettre de lecteur :
ce que chaque outil accepte. IE-224 livré en v0.9.3.46. Page mise à jour :
[[disques-optiques]].

## [2026-12-22] ingest | Pool de fils de Textual épuisé

`R` refusé quand la file est longue : chaque ajout prenait un fil de plus, et le
scan ne démarrait pas. IE-225 livré en v0.9.3.47. Page mise à jour :
[[pieges-et-lecons]].

## [2026-12-22] ingest | Matroska troué

Un épisode incomplet, « Conversion failed! » à l'audio recopié, succès trompeur à
l'audio converti. IE-228 livré en v0.9.3.50. Page mise à jour : [[conteneurs]].

## [2026-12-22] ingest | AAC multicanal et disposition

AC3 et DTS 5.1 convertis en AAC : disposition inconnue sans `-ac`. IE-229 livré en
v0.9.3.51. Page mise à jour : [[audio]].

## [2026-12-28] query | Noms de pistes absents dans Jellyfin

Question de l'utilisateur. Le nom d'une piste se perd quand la source est un
MP4 ; reproduit sur un fichier minimal. Correction proposée, code inchangé.
Page mise à jour : [[conteneurs]].

## [2026-12-29] ingest | Noms de pistes, et renommage d'un MP4 sur place

IE-230 livré en v0.9.3.53. Prototype de renommage sans réécriture, pour le stock
(IE-231). Page mise à jour : [[conteneurs]].

## [2026-12-31] ingest | MP4 coupé et nom provisoire

Six sorties tronquées trouvées par les journaux de Jellyfin. IE-232 livré en
v0.9.3.54 : nom `.iris_encours` jusqu'aux contrôles. Page mise à jour : [[conteneurs]].

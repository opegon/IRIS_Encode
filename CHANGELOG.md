# CHANGELOG — IRIS ENCODE

## [v0.9.3.54] — 2026-12-31

### Une sortie ne prend son nom qu'une fois finie (IE-232)

- **Une session coupée ne laisse plus un fichier tronqué sous le nom d'une sortie
  réussie.** Pendant l'encodage, le fichier s'appelle `<sortie>.iris_encours.mp4` (ou
  `.mkv`) ; il prend son nom après les contrôles, avant la suppression de la source.
  Vaut pour l'encodage, le remux, les chemins Dolby Vision, l'ajout de pistes,
  l'écran de mux (`F3`) et la jonction.
- **Le réessai reprend le bon nom** au lieu d'écrire un `(2)` : il remplace le reste
  de la coupure. Un provisoire qu'un autre IRIS ENCODE est en train d'écrire est laissé.
- Un renommage impossible est un échec annoncé : sortie complète et source gardées.
- Une jonction en échec efface son fichier partiel, comme le mux.
- Arbre de décision relevé sur cette version (`IRIS_Encode_arbre_de_decision_v0.9.3.54.pdf`
  et sa vue A3) : pièces 1, 5.3, 7.2, 8.3, 8.4 et 10, renvois de ligne repris.
- La source était déjà protégée d'une coupure : cela ne change pas.
- Tests : `tests/test_sortie_encours.py`. Spec § 12.4.

## [v0.9.3.53] — 2026-12-29

### Les pistes de la sortie portent un nom (IE-230)

- **Noms perdus de MP4 à MP4** : ffmpeg range le nom d'une piste MP4 sous `name` et
  ne le recopie pas ; l'application ne lisait que `title`. Il est lu et réécrit.
- **Une piste sans nom en reçoit un**, d'après ce que le fichier déclare :
  « Français – E-AC3 5.1 », « English – AAC 2.0 », « Français – Forcés ». La langue
  s'écrit dans la langue de la piste. VFF, VFQ et VFI ne sont pas devinés.
- Un nom présent est toujours gardé. Vaut pour l'encodage, le remux, les chemins
  Dolby Vision, l'ajout de pistes et les pistes greffées.
- Les fichiers déjà produits ne changent pas (IE-231).
- Tests : `tests/test_noms_pistes.py`. Spec § 8.5.

## [v0.9.3.52] — 2026-12-22

### Arbre de décision relevé sur la v0.9.3.51

- `IRIS_Encode_arbre_de_decision_v0.9.3.51.pdf` et sa vue A3 remplacent ceux de
  la v0.9.3.44. Pièce 3.1 : un `.iso` s'ouvre (IE-224). Pièces 5.2, 6.3 et 7.2 :
  Video Basic sort son audio en AAC (IE-229). Pièce 10 : une source trouée est
  gardée (IE-228). Renvois de ligne repris sur le code.
- Aucun changement de l'application.

## [v0.9.3.51] — 2026-12-22

### Video Basic sort tout son audio en AAC (IE-229)

- **`copier_pistes`** garde toujours toutes les pistes, mais ne recopie plus que
  l'audio déjà en AAC. Le reste (MP3, AC3, E-AC3, DTS, sans perte) est converti en
  AAC, canaux gardés, au forfait du profil (mono 64k, stéréo 192k, 5.1 448k, 7.1
  640k) sans dépasser le débit de la source. Une piste greffée suit la même règle.
- La clé ne change pas : un `profiles.toml` existant n'a rien à modifier.
- Un fichier dont la vidéo convient est remuxé si son audio n'est pas en AAC.
- Une piste sans perte n'impose plus le MKV sous ce profil.
- Un AC3 ou un DTS 5.1 sort en 5.1 déclaré : sans `-ac`, l'AAC n'annonçait aucune
  disposition connue.
- Tests : `tests/test_copier_pistes.py`. Spec § 6.1, § 8.5, § 8.6.

## [v0.9.3.50] — 2026-12-22

### Une source abîmée est nommée, et gardée (IE-228)

- **Constat** : un MKV incomplet (38 % de zéros, en 26 trous) finissait sur
  « Conversion failed! », alors que mpv le lit en sautant les trous.
- **Échec** : l'écran et le bilan disent « Source abîmée vers 00:01:14 », cinq
  endroits au plus, puis leur nombre.
- **Succès trompeur, corrigé du même coup** : si l'audio est converti, ffmpeg va au
  bout, code 0 et durée intacte, avec 41 % du film en moins. La source pouvait être
  supprimée. Elle est gardée, et le bilan le dit.
- Limites : fichiers Matroska ; temps approchés ; un trou sauté par un mux préalable
  de mkvmerge (piste étirée) n'est pas vu.
- Tests : `tests/test_source_abimee.py`. Spec § 14, guide § 4.0.

## [v0.9.3.49] — 2026-12-22

### Deux IRIS ouverts n'écrivent plus les mêmes fichiers temporaires (IE-227)

- **Constat** : l'extrait de contrôle portait le seul nom de la source dans le
  dossier temporaire du système. Deux IRIS sur des sources de même nom visaient le
  même fichier. Même défaut pour la comparaison des passes, l'image de proportion et
  la piste extraite pour le recalage.
- **Correction** (`core/temporaire.py`) : un dossier `iris_encode_…` par IRIS.
- **Ce qui change** : ces fichiers sont effacés à la sortie d'IRIS ; ils restaient
  sur le disque.
- Test : `tests/test_dossier_temporaire.py`. Spec § 8.7.

## [v0.9.3.48] — 2026-12-22

### Tests : l'état de l'application ne passe plus d'un fichier à l'autre (IE-226)

- **Constat** : `test_remux.py` lancé après `test_youtube_chaine_ecran.py` échouait.
- **Cause** : une fixture de module construit l'application avant que
  `tests/conftest.py` ne garde les variables de module ; l'outil d'OCR restait posé
  pour les fichiers suivants.
- **Correction** : elles sont aussi gardées et rétablies autour de chaque fichier.
- Aucun changement de l'application.

## [v0.9.3.47] — 2026-12-22

### Correction : `R` refusé quand la file d'encodage est longue (IE-225)

- **Constat** : en ajoutant des séries à la file l'une après l'autre par `R`, il
  finit par répondre « déjà en cours » et ne lance plus rien.
- **Cause** : chaque ajout relançait, dans un fil de plus, le calcul des colonnes
  Lecture / Filtre / Encodage de toute la file. Une fois tous les fils pris, le scan
  demandé attendait son tour, et le `R` suivant était refusé.
- **Correction** (`RunScreen._prevoir_chaines`) : un seul fil par lot, qui prend
  aussi les fichiers ajoutés entre-temps. Chaque fichier n'est plus calculé qu'une
  fois.
- Test : `tests/test_fil_workers.py`. Spec § 12.1.

## [v0.9.3.46] — 2026-12-22

### Ouvrir directement un `.iso` (IE-224)

- **`↵` sur un `.iso`** montre les titres du disque, le film coché. Plus besoin de
  le monter à la main.
- **DVD** : lu dans l'image, sans montage. L'outil DVD reste nécessaire.
- **Blu-ray** : monté par IRIS sans lettre de lecteur, démonté à la sortie. Une
  image montée par l'utilisateur est reprise et reste montée. Windows seulement.
- **Sortie** à côté du `.iso` et à son nom, au lieu de l'étiquette du disque et
  d'un dossier à choisir.
- Un `.iso` sans disque vidéo, abîmé ou refusé par Windows : un message dit
  pourquoi. Le mode récursif ignore les `.iso`.
- Non vérifié : un vrai Blu-ray (essai sur une image fabriquée), une image sur un NAS.
- Tests : `tests/test_iso.py`, `tests/test_iso_navigateur.py`. Spec § 15.7.

## [v0.9.3.45] — 2026-12-20

### Arbre de décision relevé sur la v0.9.3.44

- `IRIS_Encode_arbre_de_decision_v0.9.3.44.pdf` et sa vue A3 remplacent ceux de
  la v0.9.3.38. Pièce 10 : la sortie se mesure comme la source (IE-223), et un
  ffmpeg mort sans message donne son code de retour (IE-217). Renvois de ligne
  repris sur le code ; schémas inchangés.
- Aucun changement de l'application.

## [v0.9.3.44] — 2026-12-20

### Correction : une sortie MKV à long sous-titre jugée incomplète (IE-223)

- **Constat** : trois épisodes de Steven Universe (sous-titre ASS finissant 14 à
  35 s après l'image) échouent en fin d'encodage : « la sortie dure 677 s au lieu
  de 663 s ». La sortie était complète, et elle était effacée.
- **Cause** : depuis IE-211, la durée attendue est celle de l'image et du son ;
  celle de la sortie restait celle du conteneur, qu'un sous-titre allonge en MKV.
  Les corrections précédentes visaient des sorties MP4, qui l'ignorent.
- **Correction** (`encoder.defaut_sortie`) : la sortie se mesure comme la source,
  par `scanner._duree_image_et_son`.
- **Effet inverse, corrigé du même coup** : une sortie réellement écourtée, dont
  le sous-titre était entier, passait pour complète ; la source pouvait alors être
  supprimée.
- Tests : `tests/test_duree_utile.py`. Spec § 14.7.

## [v0.9.3.43] — 2026-12-20

### Correction : un passage YouTube commençait sans son (IE-222)

- **Constat** : un passage qui ne part pas du début de la vidéo s'ouvrait sur
  plusieurs secondes d'image muette (3,0 s et 4,7 s sur les deux cas signalés).
- **Cause** : sans réencodage, l'image part de l'image clé qui précède le début
  demandé, et le son du début lui-même.
- **Correction** (`passage.caler_sur_l_image`) : une seconde téléchargée d'abord
  situe l'image clé ; le passage est demandé à partir d'elle, son compris. Écart
  restant : 0,05 s. Le fichier commence toujours un peu avant le temps demandé,
  mais avec son son ; son nom garde le passage demandé.
- **Coût** : un téléchargement court de plus. Aucun si le passage part de 0.
- Tests : `tests/test_youtube_passage_ecran.py`, `tests/test_passage_sous_titres.py`.
  Spec § 9.9.0.

## [v0.9.3.42] — 2026-12-19

### Correction : un lecteur réseau muet retenait la liste des volumes (IE-221)

- **Constat** : VPN coupé, l'accueil restait vide plus d'une minute, et quitter
  IRIS attendait aussi. Chaque lettre était interrogée l'une après l'autre, pour
  savoir si elle existe puis pour son espace libre.
- **Correction** : la liste s'affiche tout de suite (Windows donne la lettre et
  son type sans interroger le serveur) ; l'espace d'un lecteur réseau porte « … »
  et se remplit dès sa réponse, sans attendre les autres.
- **Ce qui change** : un lecteur réseau injoignable reste dans la liste, avec des
  tirets ; il en disparaissait.
- Tests : `tests/test_lecteurs_muets.py`. Spec § 14.

## [v0.9.3.41] — 2026-12-19

### Correction : une sortie complète jugée incomplète (IE-219)

- **Constat** : deux épisodes d'Ed, Edd n Eddy (S01E18 et S01E25, HEVC 2160p,
  sous-titres DVD, aucune étiquette `DURATION`) échouent en fin d'encodage :
  « la sortie dure 676 s, 669 s attendues ». La sortie était complète.
- **Cause** : la mesure d'IE-215 lit la dernière minute du fichier par
  `-read_intervals 617%+60`. ffprobe recule à l'image clé précédente (608,9 s) et
  compte ses 60 s de là : il s'arrêtait à 668,9 s. Plus les images clés sont
  espacées (8,3 s ici), plus il manque de secondes ; au-delà de 1 % de la durée,
  le contrôle de sortie échouait.
- **Correction** (`scanner._fin_image_et_son`) : la fenêtre a une fin absolue.
  Les deux épisodes se mesurent à 676,2 et 677,0 s.
- Test : `tests/test_duree_utile.py`
  (`test_la_fin_se_mesure_malgré_des_images_clés_espacées`).
- Spec § 14.7. Aucun seuil ni ordre de décision changé.

## [v0.9.3.40] — 2026-12-19

### Ne récupérer qu'un passage d'une vidéo YouTube (IE-218)

- **Champ Fin** sur l'écran YouTube (`U`) : le début est le temps que porte
  l'adresse de la vidéo, la fin une seconde adresse ou un temps saisi (`1:43`).
  Seul ce passage est téléchargé, sans réencodage ; il peut commencer quelques
  secondes plus tôt, sans son (image clé précédente). Sans fin, la vidéo entière.
- **Sous-titres** coupés et recalés sur le passage (`core/passage.py`) : yt-dlp
  intègre ceux de la vidéo entière.
- **Passage refait** : préparé dans un dossier temporaire, il ne remplace
  l'ancien qu'une fois terminé.
- **Serveur muet** (`Telechargement.lancer_passage`) : la page désigne parfois un
  serveur qui ne répond pas, et ffmpeg l'attend sans fin. Rien reçu en 25 s, ou
  ffmpeg refusé (HTTP 403) : yt-dlp est relancé, quatre essais au plus, puis un
  message.
- Conception : `conception_passage_youtube_2026-12-19.md`.

### Correction : `Échap` n'arrêtait pas un téléchargement YouTube

- **Constat** (essai réel) : `yt-dlp.exe` relance un second processus, qui lance
  ffmpeg ; IRIS ne tuait que le premier. Les autres continuaient à télécharger
  et les morceaux restaient. Vidéo entière, passage et chaîne concernés.
- **Correction** (`Telechargement._tuer`) : tout l'arbre est arrêté ; un fichier
  encore verrouillé est retenté pendant 2 s.
- Tests : `tests/test_youtube_passage.py`, `tests/test_passage_sous_titres.py`,
  `tests/test_youtube_passage_ecran.py`.
- Spec § 9.9, § 9.9.0. Arbre de décision non concerné.

## [v0.9.3.39] — 2026-12-16

### Correction : un ffmpeg mort sans message ne disait pas son code (IE-217)

- **Constat** : sur le portable (Intel UHD, `h264_qsv`, décodage au
  processeur), Berlin Station S01E04 et S03E01 (AVI XviD) échouent ; la cause
  affichée et écrite au journal n'est que la dernière progression
  (`frame=73957 … time=00:49:18.80`). ffmpeg est sorti en erreur sans écrire une
  ligne, ce que fait un plantage sous Windows ; le code retour, seul indice, était
  jeté. Sur le poste fixe (RTX A4500, `h264_nvenc`, ffmpeg 8.1.3, pilote 616.92),
  les deux épisodes s'encodent en entier, code 0 : la cause reste à établir sur
  le portable.
- **Correction** (`encoder.arret_muet`, passe principale de `RunScreen`) : sans
  signature connue, un code NTSTATUS de plantage (≥ `0xC0000000`) donne
  « ffmpeg a planté (code 0xC0000005) » ; un autre code non nul, quand ffmpeg
  s'est tu sur une ligne de progression, « ffmpeg s'est arrêté sans message
  d'erreur (code N) ». La dernière ligne suit, à l'écran et au journal.
- Tests : `tests/test_capacites.py` (`test_plantage_nomme_*`,
  `test_arret_sur_une_progression_donne_le_code`, `test_arret_muet_se_tait_sinon`) ;
  les quatre positifs échouent sur la fonction neutralisée.
- Spec § 14. Pas de décision changée : arbre de décision non concerné.

## [v0.9.3.38] — 2026-12-15

### Correction : débit vidéo de la source sous-estimé quand un sous-titre dépasse l'image (IE-216)

- **Constat** (reste d'IE-215) : sans `bit_rate` ni `BPS` sur la vidéo, son
  débit est celui du conteneur moins les autres pistes. Celui du conteneur est
  sa taille sur sa durée, qu'un sous-titre finissant après l'image allonge.
  Genius S01E10 : 8 733k annoncés.
- **Correction** (`scanner.scan`) : la durée de l'image et du son se calcule
  d'abord ; plus courte que celle du conteneur, elle sert de diviseur à la
  taille avant la soustraction. Genius S01E10 : 9 448k, pour 9 446k à la
  somme des paquets vidéo. Pas pour un titre de DVD, dont le débit est déjà
  calculé sur le titre.
- **Effet sur la décision** : un débit sous-estimé pouvait faire passer une
  source dans la tolérance de la cible (SKIP au lieu d'un réencodage) ou
  abaisser la cible d'une conversion H.264 (0,85 × source). Sur l'épisode,
  rien ne change : 2 500k visés dans les deux cas.
- Test : `tests/test_duree_utile.py::test_le_débit_vidéo_se_calcule_sur_la_durée_de_l_image`
  (échoue sur la 0.9.3.37 : 1 360k pour 1 411k).
- Spec § 15.1 ; wiki `ffprobe`, relevé du 2026-12-15. Arbre de décision
  relevé en 0.9.3.38 : première note de la pièce 3.2 resserrée pour dire
  IE-216 sans passer sous 7,5 pt ; PDF A4 et A3 régénérés, ceux de la
  0.9.3.37 supprimés.

## [v0.9.3.37] — 2026-12-15

### Correction : une sortie MP4 complète était encore effacée, source sans étiquette `DURATION` (IE-215)

- **Symptôme** : `Genius.S01E10.FiNAL.MULTi.1080p.WEB.H264-CiELOS.mkv`, profil
  Series, ne « se réencodait pas » : l'encodage allait au bout, puis la sortie
  MP4 disparaissait, sans rien au journal.
- **Cause** : la suite d'IE-211. Image et son finissent à 3 004 s, le
  sous-titre français à 3 216 s, le conteneur annonce 3 219 s. Cette release
  ne porte aucune étiquette `DURATION` et ffprobe ne donne pas de durée par
  piste en Matroska : `_duree_image_et_son` gardait celle du conteneur, et
  `defaut_sortie` jugeait le MP4 de 3 004 s incomplet.
- **Correction** : sans durée de piste lisible, et si d'autres pistes peuvent
  allonger le conteneur, `scanner._fin_image_et_son` mesure la fin des
  derniers paquets vidéo et audio, par fenêtres d'une minute lues à rebours
  depuis la fin (vingt minutes au plus). Rien trouvé : la durée du conteneur
  reste, comme avant. Sur l'épisode : 3 004,288 s, scan en 0,6 s ; la sortie
  réelle passe le contrôle. Le nombre d'images estimé, la progression et le
  temps restant en profitent aussi.
- Test : `tests/test_duree_utile.py::test_sans_étiquette_durée_la_fin_de_l_image_se_mesure`
  (MKV fabriqué par mkvmerge sans statistiques ; échoue sur la 0.9.3.36 avec
  102 s pour 6).
- Wiki : `sous-titres`, `pieges-et-lecons`, `mkvmerge`, relevé du 2026-12-15.
- **Arbre de décision relevé en 0.9.3.37** : la note d'IE-211 de la pièce 10
  (contrôle de sortie) dit aussi la mesure d'IE-215, source citée ; références
  de ligne de `_cadence_mesuree` et `parametres_hors_entete` (pièce 3)
  corrigées. PDF A4 et A3 régénérés, ceux de la 0.9.3.33 supprimés.
- **Reste** : le débit vidéo de la source se calcule encore sur la durée du
  conteneur (8 733k annoncés pour environ 9 450k sur l'épisode) ; traité à
  part (IE-216, v0.9.3.38).

## [v0.9.3.36] — 2026-12-14

### Anime fondu dans Series et Series 4K (IE-214)

- **Constat** : le preset Anime avait exactement les débits et les réglages
  de Series ; il n'en différait que par l'audio japonais et l'ASS gardé après
  son SRT. Décision de l'utilisateur (2026-12-13) : un preset de moins.
- **Fichier livré** (`data/profiles.default.toml`) : `anime` retiré ; `serie`
  **et** `serie_4k` passent en audio `fre`, `jpn`, `eng` avec
  `ass_keep_original = true`. Series 4K aussi, sur décision de l'utilisateur :
  un animé 4K garde sa VO et ses ASS comme un animé 1080p.
- **Migration des installations existantes** (décision de l'utilisateur) :
  `profiles.fusionner_anime`, appelée au lancement, retire `[anime]` du
  `profiles.toml`, ajoute `jpn` (après `fre`) et `ass_keep_original` à
  `serie` et `serie_4k`, après copie du fichier en
  `profiles.toml.avant-fusion-anime` (jamais écrasée). Faite une fois,
  notée dans `config.toml` (`[app] migrations_profils`) : un japonais retiré
  ensuite ne revient pas. Copie ou écriture refusée, fichier illisible : rien
  n'est fait ni noté, le lancement suivant réessaie. Annoncée par une
  notification.
- `PRESETS_AJOUTES` vide (Anime était son seul preset) ; le mécanisme
  d'ajout d'un preset livré reste, éprouvé dans les tests avec un preset
  quelconque. « Anime » retiré de `NOMS_LIVRES` ; message de la migration
  IE-208 sans Anime.
- Tests : `tests/test_fusion_anime.py` remplace `tests/test_preset_anime.py`
  (contre-éprouvés : 17 échecs sur la 0.9.3.35) ; listes de presets mises à
  jour dans `test_migration_presets.py` et `test_profil_effectif.py`.
- Docs : spec § 6, § 6.1, § 8.6 ; guides ; wiki (`concepts/sous-titres.md`,
  `concepts/codecs-video.md`). Arbre de décision : libellé seulement, la
  logique ne change pas.

## [v0.9.3.35] — 2026-12-13

### Temps restant affiché quand le Dolby Vision est gardé (IE-206)

- **Constat** : sur un réencodage qui garde le Dolby Vision, la passe vidéo,
  de loin l'étape la plus longue, n'affichait que son pourcentage : ni temps
  restant, ni vitesse.
- **Changement** (`RunScreen._encode_dv`) : la colonne État affiche « 25%
  (0:15:00 / 0:22:30 · 2.00x) », et la ligne d'avancement les images, la
  vitesse et le débit derrière le « ▶ 2/4 » de l'étape, comme un encodage
  ordinaire (`_ligne_avancement`, commune aux deux chemins). Le temps restant
  s'efface à l'étape suivante : la réinjection et le remux n'ont que leur
  pourcentage.
- **Inchangé** : la vitesse de cette passe n'entre pas dans les moyennes de la
  colonne ETA de l'accueil (voulu, spec § 12.3).
- Test : `tests/test_avancement_dv.py` (échoue sur la 0.9.3.34, et si le temps
  restant n'est pas effacé entre deux étapes).
- Arbre de décision : rien à reprendre, le changement porte sur l'affichage.

## [v0.9.3.34] — 2026-12-12

### Suites de la revue des presets : un libellé et la règle H.264 (IE-213, points 1 à 3)

- **Écran Pistes** : le sort de la source, quand il n'est pas réglé pour le
  fichier, s'affichait « (profil) ». Il suit la session depuis la 0.9.3.17
  (`X` à l'accueil) : le libellé dit « (session) ».
- **Documentation** (`docs/determination-debit`, deux langues) : un H.264 sous
  3 000k était dit « gardé tel quel ». Le code le réencode au palier quand il
  le dépasse de plus de 10 % (2 800k → 2 500k en Série standard).
- **Décidé, sans changement du code** : ce réencodage au palier demeure (le
  palier est un plafond pour toute source, sans saut à 3 000k ; l'écart à la
  formule de la note de conception ne dépasse pas 162k, en faveur du débit).
  Une SD non agrandie garde le palier 720p : sortie H.264, mesurée comme telle,
  sans comparaison directe avec les 2 500k en HEVC d'une SD agrandie.
- Test : `test_ligne_video_et_bandeau_d_aide_visibles_a_160_colonnes` attend
  « (session) » (échoue sur l'écran de la 0.9.3.33).
- Arbre de décision : rien à reprendre, aucune décision ne change.

## [v0.9.3.33] — 2026-12-12

### Une cadence déclarée fausse ne divise plus le débit (IE-209)

- **Constat** : *Le petit Baigneur* (HDTV 720p) déclare 200 i/s pour 25
  réelles. L'encodeur répartit sa cible sur la cadence déclarée : 144 kb/s
  obtenus pour 1 000 demandés, image dégradée d'autant. Le nombre d'images
  estimé était faux du même facteur. La passe vidéo d'un réencodage Dolby
  Vision, qui écrit un flux brut, sortirait huit fois trop d'images
  (5 999 pour 750, mesuré sur ce fichier, qui n'est pas Dolby Vision).
- **Changement** :
  - `scanner._cadence_mesuree` : au-delà de 60 i/s déclarées, les horodatages
    de trois fenêtres de 150 paquets donnent la cadence réelle. Elle remplace
    la déclaration dans `frame_rate` et `frame_count` ; `cadence_corrigee` le
    dit, et le journal aussi.
  - `encoder.cadence_imposee` : `-r <cadence réelle>` sur toute vidéo
    réencodée d'une telle source (4/5 après un télécinéma inverse).
- **Inchangé** : les sources à 60 i/s ou moins (aucune lecture de plus), les
  vraies cadences élevées, la cadence variable (une cadence fixe y perdrait
  des images, le défaut y demeure donc), les vidéos recopiées.
- **Mesuré** sur le fichier en cause : 1 086 kb/s pour 1 000 demandés, 1 500
  images en 60 s. Sur 135 fichiers de test, lui seul est contredit par ses
  horodatages.
- Tests : `tests/test_cadence_declaree.py` (8 tests ; les 4 qui portent sur la
  correction, écrits avant elle, échouaient sur le comportement).
- Deux tests corrigés, sans changement de l'application : le test de fumée
  attendait un refus en attente sur une piste réglée à la main (scénario de la
  0.9.3.32) ; `test_ecran_pistes_suivi` retirait le profil actif pendant que
  l'accueil chargeait encore.
- **Arbre de décision relevé en 0.9.3.33** : pièces 3.2 (cadence), 8.4 et 9
  (`-r`), bloc 2 de la vue A3, numéros de ligne recalés. PDF A4 et A3
  régénérés, ceux de la 0.9.3.30 supprimés.

## [v0.9.3.32] — 2026-12-12

### Le refus d'une mesure reste sur sa piste, et le bandeau propose le bon recours

- **Constat** (cinématique de l'injection de pistes externes, F1 à F7) :
  l'écran de recalage ne gardait qu'un candidat et qu'une série de plages.
  Mesurer une deuxième piste effaçait le refus de la première ; la cellule
  « échec » disparaissait au premier mouvement ; `F` forçait le candidat de la
  dernière piste mesurée, quel que soit le curseur ; `P` recalait une piste
  sur les plages d'un autre fichier donneur (F6, vérifié par un test sur la
  0.9.3.30 : un `.srt` étranger sortait décalé de +2000 ms). Le bandeau
  proposait toujours `F`, même quand le candidat valait 0 par défaut.
- **Changement** :
  - `ExternalTrack.mesure` garde la dernière mesure de la piste,
    `ExternalTrack.donneur` le fichier d'origine quand `P` remplace la source ;
    `refus_en_attente` : origine `NONE` et mesure refusée.
  - Colonne Origine : « refusé » tant que la piste refusée est à 0 ms.
  - `SyncResult.cause` classe un refus (montage, peu de répliques, saturation,
    peu de parole, sans alignement, rien à mesurer, désaccord avec le point de
    repère) ; le bandeau en tire le recours (`P`, `C`, `F`, `V`, `R`).
    `F` n'est plus proposé ni appliqué quand rien n'a été corrélé, et le
    compte rendu n'y affiche plus « meilleur candidat +0 ms ».
  - `F`, `G` et `P` agissent sur la piste sous le curseur. `G` et `P`
    prennent ses plages, sinon celles d'une piste du même donneur ; `P`
    refuse celles d'un autre fichier et ne refait pas une piste déjà recalée
    sur ses plages.
  - Un message du bandeau ne s'affiche que sur la piste dont il parle.
  - L'assistant range ses mesures sur les pistes ; la confirmation de sortie
    (0.9.3.31) marque « mesure refusée ».
- **Conséquence** : un sous-titre `.srt` posé à côté du donneur est un autre
  fichier ; `P` ne lui applique plus les plages de l'audio. Il se mesure seul,
  ou se recale avec `R`.
- Tests : `tests/test_refus_par_piste.py` (15 tests ; 9 échouent sur l'écran
  de la 0.9.3.31) ; `test_assistant_recalage.py`, `test_recalage_ecran.py`,
  `smoke_tui.py` et `shots_tui.py` suivent le nouvel emplacement du candidat.
- Arbre de décision : rien à reprendre, le changement porte sur l'interface.

## [v0.9.3.31] — 2026-12-11

### Une piste greffée non recalée se confirme avant de sortir

- **Constat** (cinématique de l'injection de pistes externes, point F9) : une
  mesure refusée laisse la piste à 0 ms, origine « — », sans autre trace.
  `F2`, `F3` et le lancement de l'assistant la sortaient décalée sans un mot ;
  seule la langue était contrôlée.
- **Changement** : `muxer.pistes_non_recalees` rend les pistes greffées jamais
  recalées (origine `NONE` : ni mesure acceptée, ni report, ni réglage à la
  main). `common.confirmer_greffes` les nomme dans une confirmation (focus sur
  « Revenir ») avant `F2` du recalage, de l'assistant, de l'aperçu et de
  l'accueil (`confier_a_la_file`, `BrowserScreen._confier`), avant `F3` du
  recalage et le mux de l'assistant. La question vient avant tout changement
  d'écran : « Revenir » laisse là où l'on était. L'étape 4 de l'assistant
  affiche « ⚠ N pistes greffées non recalées ».
- `K`, `V` et `F1` ne demandent rien : ce sont des contrôles.
- Tests : `tests/test_greffes_non_recalees.py` (5 tests, contre-éprouvés sur
  le code sans le changement : 4 échouent sur le comportement).
- Arbre de décision : rien à reprendre, le changement porte sur l'interface,
  pas sur une décision appliquée au fichier.

## [v0.9.3.30] — 2026-12-09

### Correction : une sortie MP4 complète était effacée (IE-211)

- **Symptôme** : des fichiers « en erreur » en sortie MP4, sans rien au
  journal ; le MP4 écrit par ffmpeg disparaissait à la fin du traitement.
  La source restait intacte.
- **Cause** : la durée attendue était celle du conteneur source, c'est-à-dire
  de sa piste la plus longue. Un sous-titre qui finit après l'image (de une à
  sept minutes sur les trois épisodes rencontrés) l'allongeait. Le MP4 ne
  compte que l'image et le son : le contrôle de sortie (`defaut_sortie`) le
  jugeait écourté et l'effaçait. En sortie MKV, la durée inclut les
  sous-titres, d'où un défaut limité au MP4.
- **Correction** : au scan, la durée est celle de la plus longue piste vidéo
  ou audio (`scanner._duree_image_et_son` : durée ffprobe, ou étiquette
  Matroska `DURATION`), sans dépasser celle du conteneur, qui reste quand
  aucune n'est lisible. La progression et le temps restant, qui partaient de
  la même durée, sont justes aussi. Une sortie réellement écourtée est
  toujours refusée.
- `tests/test_duree_utile.py` ; vérifié de bout en bout sur l'épisode réel
  (remux MP4 accepté, troncature simulée refusée).
- Wiki : `sous-titres` (section « Sous-titre plus long que l'image »),
  `pieges-et-lecons`, relevé du 2026-12-09.
- **Arbre de décision relevé en 0.9.3.30** : la pièce 10 (contrôle de sortie)
  teste la durée de l'image et du son, avec une note IE-211 ; référence de
  ligne de `parametres_hors_entete` corrigée. PDF A4 et A3 régénérés, ceux de
  la 0.9.3.27 supprimés.

## [v0.9.3.29] — 2026-12-05

### Documentation : vue d'ensemble A3 de l'arbre de décision

- **`python outils/arbre_decision.py --a3`** produit
  `IRIS_Encode_arbre_de_decision_A3_v<RELEVE>.pdf` : tout l'arbre sur une
  seule page A3 paysage. Les 22 pièces du document A4 sont condensées en
  onze blocs numérotés (lancement et entrée, analyse, vidéo en deux temps,
  audio en deux temps, sous-titres et remux, conteneur et nom, aiguillage,
  commande ffmpeg, contrôle). Chaque test est gardé, les libellés sont
  raccourcis, les seuils et exceptions renvoient aux pièces citées dans
  l'en-tête de chaque bloc.
- **Mise en page calculée** : chaque bloc est dessiné de haut en bas et de
  gauche à droite ; la page retient, parmi toutes les combinaisons,
  l'orientation et les coupures de rangées qui donnent la plus grande échelle
  commune. Corps obtenu au relevé 0.9.3.27 : 5,4 pt (alerte sous 5 pt,
  code 2). Les blocs sont écrits à la main, à revoir avec les pièces.
- Document A4 inchangé (`RELEVE` reste 0.9.3.27). Aucun changement de code
  de l'application.

## [v0.9.3.28] — 2026-12-05

### Documentation : schéma de la chaîne de diffusion

- **Nouveau schéma** `docs/img/chaine_diffusion_fr.svg` et `_en.svg` (thèmes
  clair et sombre). Il suit une vidéo du NAS jusqu'à l'écran : lecture
  directe quand le client lit le fichier tel quel, sinon transcodage sur le
  GPU (NVDEC, `tonemap_cuda`, NVENC) à chaque lecture. Il montre aussi le
  goulot des sous-titres PGS incrustés en 4K, la recherche, les reverse
  proxies et les clients. Les README (section sur la chaîne de diffusion)
  l'affichent, avec ce qu'IRIS y fait : travailler en amont pour que la
  réponse soit « oui ».
- **Wiki** : le serveur Jellyfin n'est plus « sans transcodage matériel ».
  Les pages `chaine-de-diffusion`, `jellyfin` et `sous-titres` sont
  corrigées : le GPU tient le temps réel (×1,6 à ×8,9), un PGS incrusté en
  4K ne le tient pas (×0,06 à ×0,9). Relevé
  `wiki/raw/2026-12-05-transcodage-gpu-serveur.md`.
- Aucun changement de code.

## [v0.9.3.27] — 2026-12-04

### Preset Anime (IE-210)

- **Nouveau preset `anime`** « Anime », rangé après Série 4K. Il reprend
  Série, débits compris (mesurés sur l'animation, v0.9.3.26) :
  1080p 2 000 / 2 500 / 3 500k, 720p 1 500 / 2 000 / 2 500k.
- **Audio français, japonais, anglais.** Dans un MULTi d'animé, la VF passe
  souvent en premier, et les langues de Série écartaient alors la VO
  japonaise.
- **Le SRT d'abord, l'ASS gardé** (`ass_keep_original`, décision de
  l'utilisateur). Chaque ASS de dialogue sort en SRT, avec la langue, le nom
  et les drapeaux de sa piste, puis en ASS d'origine. L'ASS perd le drapeau
  « défaut » et garde ses polices. L'écran Pistes et l'assistant affichent
  `→ SRT + ASS`. Le formulaire de profil a une case « garder l'ASS après son
  SRT ». Les pistes de panneaux et de chansons restent en ASS, comme avant.
- **Ajouté une fois.** Au premier lancement de cette version, un
  `profiles.toml` existant reçoit Anime, à sa place, et un message
  l'annonce. La liste des presets déjà proposés est gardée dans
  `config.toml` (`[app] presets_proposes`) : supprimé ensuite, Anime ne
  revient pas. Si le fichier est illisible ou ne peut être écrit, rien ne se
  fait et le lancement suivant réessaie.
- Le message de la migration vers les presets (v0.9.3.17) cite Anime parmi
  les presets livrés.
- Tests : `tests/test_preset_anime.py`, `tests/test_ass_srt.py` (ordre et
  drapeaux des pistes, de bout en bout avec ffmpeg).
- **Isolation des tests** : la migration et l'ajout des presets sont coupés
  pour toute la session pytest (`conftest.pytest_configure`). Une fixture de
  module construit l'application avant les fixtures de fonction
  (`test_accueil.parcours`) : sans cela, la suite ajoutait Anime au
  `profiles.toml` du dépôt et écrivait son `config.toml`.
- Docs : spec § 6, § 6.1, § 8.6, § 12.0 ; GUIDE et GUIDE.fr ;
  `docs/determination-debit*.md` et `docs/conception-debits.md` (Anime livré).
- **Arbre de décision relevé en 0.9.3.27** : pièce 6.1 (SRT suivi de l'ASS
  avec `ass_keep_original`) et 8.2 (ASS d'origine gardé derrière son SRT),
  numéros de ligne des sources recalés sur le code (décalés depuis la
  v0.9.3.23) ; `IRIS_Encode_arbre_de_decision_v0.9.3.27.pdf` remplace celui de
  la v0.9.3.23.

## [v0.9.3.26] — 2026-12-04

### Débits du profil Anime : mesurés et documentés

- **Demande** : préparer un profil Anime à côté de Film et Série. Les débits
  employés jusque-là pour l'animation (2 000 ou 2 200k) n'avaient pas été
  mesurés.
- **Banc** (`resources_files/bancs/scripts/banc_anime.py`, hors dépôt) :
  même méthode que les paliers Film et Série, sur onze sources d'animation en
  1080p (dont trois 4K HDR10 ramenées en 1080p) et quatre extraits en 720p.
  S'y ajoute CAMBI, le détecteur de banding de libvmaf. Le banc a été resserré
  pour tenir en une heure : extraits de 30 s, une image sur deux mesurée.
- **Constat** : l'animation forme deux familles. La 2D numérique plie à
  2 000k ; les sources à grain et en 3D ne plient pas avant 3 500k. Le banding
  reste faible à tous les débits mesurés (encodage en 10 bits).
- **Paliers retenus par l'utilisateur** : ceux du profil Série, soit 1080p
  2 000 / 2 500 / 3 500k et 720p 1 500 / 2 000 / 2 500k.
- **Documentation** : `docs/determination-debit.md` et `.fr.md`, nouveau § 5
  (les sections suivantes sont décalées d'un rang) ; `docs/conception-debits.md`,
  nouveau § 12 avec les sources, les mesures, les planches et la décision
  (Limites et Reproduire passent en § 13 et § 14) ; courbes
  `docs/img/paliers_anime_fr.svg` et `_en.svg` (`courbes_doc.py`).
- Le profil lui-même n'est pas encore livré : aucun code ne change.

## [v0.9.3.25] — 2026-12-04

### L'accueil et le scan récursif ignorent les dossiers `.trickplay`

- **Demande** : avec le trickplay de Jellyfin enregistré à côté du média,
  chaque vidéo a son dossier `<nom>.trickplay` ; l'accueil les listait tous
  parmi les sous-dossiers, alors qu'il n'y a rien à y encoder.
- **Correction** : `FileNavigator.list_subdirs` (`tui/widgets/file_tree.py`)
  écarte les dossiers dont le nom finit par `.trickplay`, sans casse.
  Restent un fichier de ce nom et un dossier nommé `trickplay` tout court.
- **Scan récursif** (`R`) : `scan_directory_recursive` (`core/scanner.py`)
  n'y entre plus. Il n'y trouvait aucune vidéo, mais listait chaque vignette,
  ce qui coûte cher sur un partage réseau. La constante `TRICKPLAY` vit
  désormais dans `core/scanner.py`, que `core/annexes.py` importe.
- Tests : `test_les_dossiers_trickplay_sont_masques` (`tests/test_accueil.py`)
  et `test_le_parcours_n_entre_pas_dans_un_trickplay`
  (`tests/test_scan_recursif.py`), contre-vérifiés sur l'ancien code (dossiers
  affichés, dossiers parcourus).

## [v0.9.3.24] — 2026-12-04

### Le dossier `.trickplay` de Jellyfin part avec la source

- **Demande** : le trickplay est activé dans Jellyfin, avec les images
  enregistrées à côté du média. Une source supprimée laissait son dossier de
  vignettes, qui ne décrit plus rien.
- **Nom du dossier**, pris dans le code de Jellyfin
  (`PathManager.GetTrickplayDirectory`) :
  `Path.ChangeExtension(<fichier>, ".trickplay")` dans le dossier de la vidéo,
  soit `Film.2020.trickplay` pour `Film.2020.mkv`, avec une sous-arborescence
  `320 - 10x10\0.jpg…`. Option désactivée, les images sont dans les données
  du serveur : rien à faire côté IRIS.
- **Correction** : `annexes_jellyfin` (`core/annexes.py`) rend aussi ce
  dossier (nom exact, sans casse) ; `supprimer_annexes` l'efface avec son
  contenu. Cela couvre tous les chemins : suppression des sources après un
  encodage ou un remux réussi (`X` pour la session, `F8` par fichier, chemins
  Dolby Vision compris), et `Ctrl+D` dans le navigateur, dont la confirmation
  le liste, suivi de `\`. Restent le `.trickplay` de la sortie et celui d'une
  autre vidéo ; si une vidéo de même nom reste (`Film.avi` à côté de
  `Film.mkv`), le dossier reste aussi (CR-24).
- Tests : trois cas dans `tests/test_annexes.py`. Contre-vérifiés sur
  l'ancien code : deux échouent (dossier absent de la liste, dossier resté),
  le troisième, qui vérifie qu'aucun autre `.trickplay` n'est pris, sert de
  garde-fou.

## [v0.9.3.23] — 2026-12-03

### Une sortie SDR ne se dit plus HDR (IE-208)

- **Écran de mastering et MaxCLL retirés** : une source HDR10 ou Dolby Vision
  passée en SDR sortait bien en BT.709, mais gardait l'écran de mastering et
  le MaxCLL de la source. Ils étaient écrits à deux endroits : dans le
  conteneur (MKV comme MP4) et dans chaque image. ffmpeg les fait suivre à
  travers le tone mapping, qui ne les retirait pas. Mesuré avec NVENC (HEVC,
  H.264) et libx265, sur une source fabriquée et sur deux sources Dolby Vision
  réelles, dont une HDR10+. Le RPU et le HDR10+, eux, ne passaient déjà pas.
- Le filtre `sidedata` les retire désormais après tout tone mapping :
  - au processeur ;
  - sur la carte graphique ;
  - pour un profil 5 rendu en SDR.

  Une sortie HDR10 garde les siens. Le chemin carte graphique n'a pas pu être
  mesuré (outil `libplacebo` absent du poste de mesure) : le retrait y est
  posé de même et n'a pas d'effet s'il n'y a rien à retirer.
- Tests : `test_sdr_sans_meta_hdr` (commande sur les quatre chemins, sortie
  HDR10 intacte, et fichier MKV et MP4 produits sans ces métadonnées).
- Wiki : relevé `2026-12-03-sdr-metadonnees-hdr`, page `hdr-dolby-vision`.
- **Arbre de décision** relevé en 0.9.3.23 : pièce 9 (le retrait suit le
  tone mapping), numéros de ligne de `core/encoder.py` recalés.
  `IRIS_Encode_arbre_de_decision_v0.9.3.23.pdf` remplace la v0.9.3.21.

## [v0.9.3.22] — 2026-12-03

### Les profils se montrent par leur nom (IE-208)

- **Nom affiché partout** : plusieurs écrans montraient l'identifiant
  technique du profil (`film_1080p`) au lieu de son nom (« Film 1080p »,
  « Movie 1080p » en anglais) — relevé sur les captures de l'accueil. Corrigés :
  - la barre d'état des volumes ;
  - la barre d'état de l'écran Pistes ;
  - la colonne Profil de l'écran Encodage ;
  - le « Profil actif » de l'assistant ;
  - la confirmation du parcours récursif ;
  - les en-têtes « Édition — », « Copie de » et le message d'enregistrement
    de l'écran Profils.

  Seul le champ **Identifiant** du formulaire montre encore l'identifiant.
- **« Film 4K HDR10 » devient « Film 4K »** (« Movie 4K » en anglais),
  demande de l'utilisateur. L'identifiant `film_4k_hdr10` ne change pas : la
  configuration et les fichiers déjà migrés le gardent. Un fichier qui porte
  encore « Film 4K HDR10 » ou « Movie 4K HDR10 » s'affiche sous le nouveau nom.
- Tests : `test_l_ecran_pistes_nomme_le_profil`,
  `test_aucun_ecran_n_affiche_l_identifiant_du_profil`
  (`test_libelles_revue`) ; `test_profils_et_options_depuis_les_volumes`
  attend le nom ; noms des presets et anciens noms dans `test_profil_effectif`.

## [v0.9.3.21] — 2026-12-03

### Suites de la revue des presets (IE-208)

Les trois points laissés à l'utilisateur par la revue finale, tranchés le
2026-11-29.

- **Noms des presets** : en anglais dans le fichier livré (Series, Series 4K,
  Movie 1080p, Movie 4K HDR10, Video Basic) et traduits à l'affichage ; en
  français, l'interface montre toujours « Série », « Film 1080p »… Un fichier
  déjà migré, qui garde les noms français écrits de v0.9.3.17 à v0.9.3.20,
  est reconnu. Le nom donné par l'utilisateur à un profil s'affiche tel quel.
- **Video Basic** reste livré, comme profil spécifique à côté des presets.
- **Pilote de l'outil libplacebo** : le ffmpeg de `bin\dv\` peut exiger un
  pilote NVIDIA plus récent que le ffmpeg principal. Il est désormais sondé au
  lancement sur les encodeurs que le principal ouvre (~0,3 s, seulement s'il
  est distinct). En cas de refus, IRIS le dit une fois (« Carte graphique »,
  avec le pilote exigé) ; le tone mapping SDR passe au processeur, un Dolby
  Vision profil 5 à convertir et l'agrandissement sont refusés dès la
  décision, avec la raison. Avant, l'échec n'arrivait qu'à l'encodage,
  fichier par fichier, au milieu d'un lot.
- **Arbre de décision** relevé en 0.9.3.21 (pièces 4.1, 4.2, 9 et outils
  absents : refus du pilote) ; `IRIS_Encode_arbre_de_decision_v0.9.3.21.pdf`
  remplace la v0.9.3.20.
- **README** (anglais et français), schémas remis au niveau du code : règle
  H.264 → HEVC avant le cas 1, débit de la 4K ramenée en 1080p, tone mapping
  SDR sur la carte graphique, profil 5 en SKIP sans outil libplacebo
  utilisable, agrandissement en choix de session.
- Tests : `test_pilote_dv` ; `test_profil_effectif` et `test_i18n` étendus.

## [v0.9.3.20] — 2026-11-29

### Corrections de la revue finale des presets (IE-208)

- **Migration des profils** : supprimer le preset Film 1080p relançait la
  migration au lancement suivant, et les profils personnels partaient dans la
  copie `profiles.toml.avant-presets`. Un fichier reste désormais tenu pour
  migré tant qu'il garde un preset livré ou un preset à niveaux.
- **Suppression des sources** : un scan récursif fini pendant qu'un autre
  écran était ouvert gardait les choix de ce moment-là. Si l'on coupait la
  suppression entre-temps, `R` ouvrait l'aperçu avec ces anciennes décisions
  et supprimait quand même les sources. Tout changement de choix de session
  (niveau, agrandissement, suppression, options) oblige désormais à refaire
  l'analyse.
- **Options de session** (mode manuel) : elles ne valent plus que pour le
  preset actif. Elles s'appliquaient aussi au profil choisi par fichier dans
  l'écran Pistes et aux débits affichés par F4. Les remettre aux valeurs du
  preset retire aussi le « ✎ ».
- **Tone mapping SDR** : la carte graphique n'est utilisée qu'après un essai
  de Vulkan, fait une fois par session (1,5 s). Sur un poste où `libplacebo`
  est présent mais où Vulkan ne répond pas (bureau distant, machine
  virtuelle), chaque passage en SDR échouait ; il repasse sur le processeur.
- **Agrandissement** : une SD se définit maintenant par ses deux côtés, 576
  lignes au plus et 1 024 pixels de large au plus. Une 720p recadrée en
  scope (1280×536) n'est plus agrandie.
- **Arbre de décision** : schémas relus sur le code. Il couvre désormais :
  - l'ordre des cas vidéo, la règle H.264 passant avant le cas 1 ;
  - les débits mesurés de la 4K réduite et de la SD agrandie ;
  - l'agrandissement réservé aux SD ;
  - `copier_pistes` ;
  - le tone mapping `libplacebo` ;
  - les choix de session et la suppression choisie.

  `IRIS_Encode_arbre_de_decision_v0.9.3.20.pdf` remplace la v0.9.3.15.
- **Document de conception** : `docs/conception-debits.md` retrace toute la
  démarche qui a fixé les débits (paliers 1080p, 4K et 720p, 4K ramenée en
  1080p, agrandissement, H.264 vers HEVC, plage dynamique) avec les courbes
  mesurées. Les sources y sont décrites par leurs caractéristiques, jamais
  par leur titre.
- Tests : `test_migration_presets`, `test_choix_session`, `test_tonemap_gpu`
  et `test_debits_mesures` couvrent ces corrections.

## [v0.9.3.19] — 2026-11-29

### Tone mapping SDR sur la carte graphique (IE-208)

- Tout SDR tiré d'un HDR10 ou d'un Dolby Vision passe par `libplacebo`
  (Vulkan) : courbe BT.2390, métadonnées Dolby Vision (RPU) appliquées pour
  une source DV. Plus rapide que le filtre processeur, et des tons moyens
  moins sombres que Hable (planches comparées sur une mire HDR10, une scène
  HDR10 4K et une scène DV, validées à l'œil).
- Sans ffmpeg à `libplacebo`, repli sur le filtre processeur (Hable), comme
  avant.
- L'« outil Dolby Vision » devient l'**outil libplacebo** : il sert au tone
  mapping SDR, à l'agrandissement et au Dolby Vision profil 5 (preflight,
  raisons de décision, README, GUIDE).
- Correction : le nom affiché des presets (v0.9.3.17) supposait un identifiant
  au profil ; il se replie sur celui que reçoit `cellules_profil`.
- Tests : `tests/test_tonemap_gpu.py` ; `test_dv_p5` recentré sur le P8.1
  converti en HDR10.

## [v0.9.3.18] — 2026-11-29

### Video Basic recopie toutes les pistes (IE-208)

- **`copier_pistes`** (vraie dans Video Basic) : toutes les pistes audio et
  de sous-titres sont gardées, quelle que soit leur langue ; l'audio est
  recopié tel quel, sans perte comprise, sans piste AAC en plus ; aucun
  sous-titre n'est converti (ni ASS → SRT, ni OCR) et les PGS doublés par un
  SRT restent. Le télétexte et les pistes illisibles restent écartés ; le
  conteneur passe en MKV quand une piste ne tient pas en MP4, y compris une
  piste sans perte greffée. La sélection de l'écran Pistes l'emporte.
- Formulaire des profils : case « recopier toutes les pistes telles
  quelles », dont la conséquence dit qu'elle prime sur les réglages de pistes.
- Tests : `tests/test_copier_pistes.py`.

## [v0.9.3.17] — 2026-11-29

### Presets à niveaux et choix au lancement (IE-208)

Conception : `conception_presets_2026-11-29.md` ; plan :
`plan_presets_2026-11-29.md` (tâches 2 à 5).

- **Quatre presets livrés** remplacent les douze profils : **Série**,
  **Série 4K**, **Film 1080p**, **Film 4K HDR10**, chacun à trois niveaux
  (basic / standard / high, sous-tables `niveaux`), et **Video Basic**. Les
  paliers 720p sont ceux mesurés (films 2 000 / 3 000 / 4 000k, séries
  1 500 / 2 000 / 2 500k). La clé `nom` donne le nom affiché.
- **Profil effectif** : preset ← niveau ← choix de session ← options du mode
  manuel. Tout écran qui décide le reçoit (accueil, Pistes, `F4`, `F5`) ; le
  preset n'est jamais modifié par la session.
- **Migration** : un `profiles.toml` antérieur est copié en
  `profiles.toml.avant-presets` (jamais écrasé), puis remplacé par les presets
  livrés ; les anciens profils sont retirés, et un message au démarrage les
  nomme avec le chemin de la copie. Une copie impossible annule la migration.
  Un profil actif disparu retombe sur Film 1080p.
- **Choix au lancement**, pour la session seulement, jamais enregistrés :
  `N` change le niveau (chaque lancement repart sur standard), `Ctrl+U`
  agrandit les SD, `X` supprime les sources — l'activer demande confirmation.
  La barre du profil montre le nom, le niveau, l'agrandissement et la
  suppression (orange). Changer de preset efface les options du mode manuel.
- **Mode manuel, `B`** : le formulaire du preset au niveau de la session ;
  `Ctrl+S` applique les valeurs changées pour la session (`✎` dans la barre),
  `Ctrl+N` les enregistre comme nouveau profil, sans suppression ni
  agrandissement.
- **Gestion des profils (`F5`)** : un preset s'édite au niveau de la session,
  et chaque valeur retourne à sa place (table du niveau ou réglage commun). Le
  formulaire perd « supprimer la source » et le choix d'agrandir ;
  `upscale_passes` ne se règle plus que dans `profiles.toml`.
- `copier_pistes` (Video Basic) est posée et contrôlée, pas encore appliquée.
- Tests : `test_profil_effectif`, `test_migration_presets`,
  `test_choix_session`, `test_reporter_saisie`, `test_options_session`
  (nouveaux) ; `test_profils_livres` vérifie chaque niveau à plat ;
  `test_bascule_selection`, `test_upscale_interface`, `test_migration_profils`
  suivent. Traduction de « 85% / 70% » recollée (`test_formats`).

## [v0.9.3.16] — 2026-11-29

### Débits mesurés appliqués à la décision (IE-207)

Règles mesurées et retenues par l'utilisateur, détaillées avec leurs courbes
dans `docs/determination-debit.md` / `.fr.md` (document public).

- **Conversion H.264 → HEVC** : `min(cible ; max(0,70 s ; min(0,85 s ;
  4 250k)))` au lieu de 0,70 × source. 0,70 se voyait sous 4 Mb/s ; 0,85 sous
  5 Mb/s, 0,70 au-dessus, raccordés à 4 250k pour que la cible ne saute
  jamais. Plancher `h264_min_kbps` porté de 2 500 à 3 000 (traînées visibles
  dès 2 750k). La règle passe **avant** le CAS 1 : elle rejoint d'elle-même la
  cible au-dessus. `h264_to_hevc_ratio` n'est plus lu ni proposé dans
  l'éditeur de profils.
- **4K ramenée en 1080p** sous son palier (CAS 2) : `min(cible ; max(2 000k ;
  0,85 × source) ; source)` au lieu du débit de la 4K, qui gaspillait.
- **Agrandissement réservé aux SD** (576 lignes au plus, sur le petit côté) :
  une 720p agrandie, encodée, ne faisait pas mieux que la 720p laissée au
  lecteur ; elle reçoit la décision classique. Une SD agrandie en 1080p vise
  `bitrate_upscale_sd_kbps` (2 500 par défaut) et non plus le palier 1080p.
- Tests : `tests/test_debits_mesures.py` (nouveau) ; `test_conversion_h264`,
  `test_upscale_paliers`, `test_upscale_interface`, `test_comparaison_sr`
  suivent les nouvelles règles.

## [v0.9.3.15] — 2026-11-24

### Arbre de décision à jour d'IE-205 ; retrait DV vers MP4 vérifié

- **Le retrait Dolby Vision vers MP4 n'a pas le défaut d'IE-205** :
  `build_strip_mp4` impose aussi `hvc1` à une copie, mais son filtre
  `dovi_rpu=strip=1` réécrit l'en-tête HEVC depuis les paramètres du flux.
  Sur une source à `hvcC` vide, la sortie est complète et se décode (mesuré) ;
  sans le filtre, la même copie sort illisible. Aucun changement de code ; un
  test de garde dans `tests/test_hvcc_sans_parametres.py` (contre-vérifié en
  retirant le filtre : `hvcC` de 0 octet).
- **Arbre de décision** : pièce 3.2 (en-tête HEVC sans paramètres relevé par
  le scanner), 8.4 (retrait DV vers MP4), 9 (`hevc_mp4toannexb` sur une copie
  vers MP4), 10 (une sortie que ffprobe refuse est un échec) et synthèse ;
  numéros de ligne de `core/encoder.py` recalés.
  `IRIS_Encode_arbre_de_decision_v0.9.3.15.pdf`, 26 pages, 22 pièces (corps de
  7,7 à 11,3 pt), remplace celui de la v0.9.3.13 ; planches 3.2, 9 et 10
  contrôlées au rendu.

## [v0.9.3.14] — 2026-11-24

### Remux MP4 illisibles : en-tête HEVC vide (IE-205)

- **Signalement** : un répertoire de WEB-DL passé en v0.9.3.12 avec un profil
  `*_delete` — tous les fichiers illisibles, sources supprimées. Sur
  `3.Body.Problem.S01E01…H265.remux-iris.mp4`, la boîte `hvcC` fait 8 octets :
  ni VPS/SPS/PPS, ni taille des préfixes de NAL. ffprobe lui-même refuse le
  fichier (`Invalid data found when processing input`).
- **Cause** : ces sources ont une `hvcC` (ou un CodecPrivate) réduite à ses
  23 octets fixes, les paramètres n'étant que dans le flux. Recopiées en MP4
  sous `-tag:v hvc1`, ffmpeg 8.1.2 écrit une `hvcC` vide, code de retour 0.
  La piste AAC de secours de la v0.9.3.12 les avait fait passer de SKIP à
  REMUX : c'était leur première recopie.
- **Correction** : le scanner repère ces sources (`parametres_hors_entete`,
  `extradata_size` ≤ 23) ; leur copie vers MP4 passe par
  `-bsf:v hevc_mp4toannexb`, qui fait reconstruire au muxeur une `hvcC`
  complète. Les autres copies ne changent pas.
- **Le contrôle de sortie ne laisse plus passer un fichier illisible** :
  `defaut_sortie` prenait le refus de ffprobe pour une « durée illisible » et
  déclarait la sortie réussie — la source partait. Une sortie que ffprobe
  refuse est désormais en ERREUR (« le fichier de sortie est illisible »), la
  source reste. Un ffprobe absent ou bloqué ne fait toujours pas échouer.
- **Réparer les fichiers déjà écrits** : `python outils/reparer_hvcc.py
  FICHIER_OU_DOSSIER… [--remplacer]`. La `hvcC` est refaite depuis les
  paramètres du premier échantillon, insérée, les offsets de toutes les pistes
  recalés ; la sortie est contrôlée (ffprobe, décodage) avant d'être gardée.
  Vérifié sur *3 Body Problem* S01E01 : 1 h 00 décodée en entier (vidéo et
  six pistes audio) sans erreur.
- `tests/test_hvcc_sans_parametres.py` (3 tests, sur source fabriquée) et
  `tests/test_sorties_protegees.py` (2 de plus) — contre-vérifiés : sans la
  correction, le remux réel rend une `hvcC` de 0 octet et le contrôle accepte
  le fichier. Le faux ffmpeg des tests d'écran ne passe plus par ffprobe.

## [v0.9.3.13] — 2026-11-23

### Arbre de décision à jour de la piste AAC de secours

- **Nouvelle pièce 5.3** : la piste AAC de secours (`audio_aac_fallback`),
  ses conditions, sa place avant la piste et le drapeau par défaut.
- Pièce 6.2 : « secours AAC à ajouter » parmi les motifs de remux ; pièce
  8.4 : la passe audio des chemins Dolby Vision tourne aussi pour un
  secours ; synthèse complétée.
- Numéros de ligne des sources recalés sur le code (24 références de
  `core/decision.py` et `core/encoder.py` décalées par la v0.9.3.12).
- `IRIS_Encode_arbre_de_decision_v0.9.3.13.pdf`, 26 pages, 22 pièces (corps
  de 7,9 à 11,3 pt), remplace celui de la v0.9.3.11 ; planches 5.3 et 6.2
  contrôlées au rendu.

## [v0.9.3.12] — 2026-11-23

### Une piste AAC stéréo avant chaque piste E-AC3 ou AC3

- **Le client web de Jellyfin transcodait l'audio** de
  `Silo.S01E01.MULTi.1080p.WEB-FW.hevc-iris.mp4` (E-AC3 5.1 Atmos fre + eng) :
  Chrome ne lit pas l'E-AC3, et Jellyfin ne bascule pas de lui-même vers une
  piste lisible. Nouvelle clé de profil **`audio_aac_fallback`** : chaque
  piste gardée qui ne sort pas en AAC est doublée d'une piste AAC stéréo
  (`audio_stereo_kbps`), écrite juste avant elle. Sur Silo : AAC fre (par
  défaut), E-AC3 fre, AAC eng, E-AC3 eng — vérifié sur le fichier réel
  (ffprobe, décodage complet de l'extrait).
- **Seule la première piste est marquée par défaut** : recopié de la source,
  le drapeau se dédoublait sur l'AAC et l'E-AC3 de même langue.
- **Une sortie sans AAC passe en REMUX** (motif « AAC ») : la vidéo est
  recopiée, les secours ajoutés. Une langue qui a déjà une piste AAC n'en
  reçoit pas d'autre : la sortie repassée reste en SKIP (vérifié).
- Les chemins Dolby Vision fabriquent le secours dans leur passe audio
  (mkvmerge ne sait pas le faire).
- `true` dans les profils livrés ; clé absente d'un profil personnel =
  comportement d'avant. Case « ajouter une piste AAC stéréo, lue en premier »
  dans le formulaire de profil.
- Le prix : un client qui lit l'E-AC3 (le G3) démarre lui aussi sur l'AAC
  stéréo ; l'E-AC3 Atmos reste au menu des pistes.
- `tests/test_aac_secours.py` : 10 tests (contre-vérifiés : 8 échouent sans la
  pose du secours ; les 2 autres gardent le comportement sans la clé).

## [v0.9.3.11] — 2026-11-22

### Document de l'arbre de décision

- **Nouveau document diffusable** : `IRIS_Encode_arbre_de_decision_v0.9.3.11.pdf`,
  25 pages A4, tous les tests et décisions appliqués à un fichier vidéo, de
  l'entrée à la sortie (analyse, profil, vidéo, Dolby Vision, audio,
  sous-titres, encodage, contrôle de sortie), en 21 schémas lisibles
  (corps de 7,9 à 11,3 pt), avec synthèse et légende.
- **`outils/arbre_decision.py`** le régénère : `python outils/arbre_decision.py`
  (`--html` garde aussi la page). Il faut Edge ou Chrome (`IRIS_NAVIGATEUR`
  pour en imposer un) et le réseau (Mermaid depuis le CDN). Le contenu est
  écrit d'après le code de la version `RELEVE` : l'outil avertit quand elle
  diffère de `version.py`, et signale tout schéma sous 7,5 pt.

## [v0.9.3.10] — 2026-11-21

### Le repère d'épisode reste visible ; colonne État à 38

- **Deux épisodes s'affichaient pareil.** Coupé au milieu, un nom de release
  perdait son `S01E02`, qui est au milieu : « Une.Serie.Vr…64-GROUPE.mkv »
  pour l'épisode 1 comme pour le 2. Le repère reste désormais en entier,
  entre le début et la fin du nom : « Une.Serie…S01E02…ROUPE.mkv »
  (`tui.common.tronquer_nom`), à l'accueil et sur l'écran Encodage. Formes
  reconnues : `S01E02`, `s1e2`, `S01E01E02`, `S01E01-E02`, `S2024E105` ; pas
  au milieu d'un mot. Sans repère, ou trop étroit pour lui, la coupe au
  milieu reste. `tronquer_milieu` ne change pas : les noms de pistes, l'en-tête
  de l'assistant et la barre d'état la gardent.
- **Écran Encodage : la colonne État passe de 50 à 38** (`LARGEUR_ETAT`) ; la
  place revient au nom de fichier. En pause, la vitesse d'avant la pause ne
  s'affiche plus : « en pause · 45% (01:23:45 / 00:45:10) » tient dans la
  colonne, avec elle il fallait 46.
- `tests/test_run_colonne_fichier.py` : 15 tests de plus (contre-vérifiés :
  ceux du repère échouent avec la seule coupe au milieu, celui de la pause
  avec la vitesse affichée).

## [v0.9.3.9] — 2026-11-21

### Écran Encodage : la colonne Fichier laisse la place aux autres

- **La colonne Fichier prenait la largeur du plus long nom.** Sur un nom de
  release, les colonnes de droite, dont l'état de l'encodage, sortaient de
  l'écran. Elle prend désormais la place que les autres colonnes laissent,
  sans dépasser le plus long nom ni descendre sous 20 caractères.
- **Le nom est coupé au milieu**, comme à l'accueil (`tronquer_milieu`).
- La colonne suit le redimensionnement de la fenêtre : la table est
  reconstruite une fois la rafale d'événements passée, et seulement si la
  largeur change.
- `tests/test_run_colonne_fichier.py` : 5 tests (contre-vérifiés : les deux
  tests de largeur échouent avec l'ancien calcul).

## [v0.9.3.8] — 2026-11-21

### Sous-titres ASS/SSA convertis en SRT (IE-204)

- **Jellyfin transcodait la vidéo pour un ASS.** Sur un client qui ne rend
  pas l'ASS, il incruste le sous-titre (observé sur Firefox, raison du
  transcodage : le sous-titre). Nouvelle clé de profil **`ass_to_srt`**
  (case « convertir l'ASS en SRT » du formulaire, défaut `false`) : un ASS
  ou SSA que la sortie garde est **remplacé** par un SRT. Activée dans les
  profils livrés `series_high`, `series_std`, `series_basic` et `anime`.
- **Styles et polices abandonnés.** Restent le texte, les retours à la
  ligne, l'italique et le gras, et `{\an8}` pour une réplique en haut ;
  couleurs, tailles, positions, effets et dessins partent. Les polices
  jointes ne sont plus recopiées quand aucun ASS ne reste ; les autres
  pièces jointes restent.
- **Conversion faite par IRIS** (`core/ass.py`), pas par ffmpeg ni seconv.
  Mesuré : ffmpeg 8.1.3 entoure chaque réplique de `<font size="48">`, garde
  les couleurs et sort un dessin ASS comme du texte (`m 0 0 l 100 0…`) ;
  seconv perd l'italique d'un style et la position haute, et laisse une
  réplique vide à la place du dessin.
- **Les pistes de panneaux et de chansons restent en ASS**, reconnues à leur
  titre (*Signs*, *Songs*, *Karaoké*, *Panneaux*, *S&S*…) : converties,
  elles empileraient en bas de l'image des textes faits pour les écriteaux.
  Elles gardent alors leurs polices, et la sortie reste en MKV.
- Un ASS à convertir fait remuxer une vidéo qui aurait été laissée telle
  quelle (« ASS » dans la raison). Écran Pistes et assistant : « → SRT » ;
  Aperçu : « ASS→SRT N ». Repli : une conversion en échec laisse l'ASS et
  l'avertissement entre au bilan.
- Non couverts, comme l'OCR : titre de disque, retrait et réencodage Dolby
  Vision (`STRIP_DV`, `ENCODE_DV`). Un ASS **greffé** reste en ASS.
- `tests/test_ass_srt.py` : 15 tests, dont un de bout en bout avec ffmpeg
  (contre-vérifiés : chacun échoue sans la règle qu'il vérifie).
  `test_dv_chemins` compte une étape `_executer` de plus,
  `test_ocr_execution` simule la nouvelle étape.

## [v0.9.3.7] — 2026-11-17

### Une sortie SDR en main10 garde son `10bits`

- **Le nom d'une sortie SDR retirait la profondeur même quand elle était
  vraie.** Depuis la v0.9.3.6 (IE-201), le HEVC de NVENC ressort en 10 bits
  même en SDR ; un `Film.2160p.10bit.DV` converti en SDR sortait pourtant en
  `Film.2160p.hevc-iris`. Il sort désormais en `Film.2160p.10bit.hevc-iris`.
- La profondeur part toujours quand le fichier ressort en 8 bits : AV1, H264,
  QSV, AMF, libx265, carte NVIDIA sans HEVC 10 bits (Maxwell), lancement sans
  sondage des encodeurs.
- Une seule règle pour le format et pour le nom : `encoder.hevc_sdr_en_10_bits`,
  déclarée à la décision au démarrage (`decision.set_hevc_sdr_10_bits`).
- `tests/test_hdr_audio_nom.py` : 8 tests (contre-vérifiés : chacun échoue
  sans la condition qu'il vérifie). `tests/conftest.py` restaure la
  déclaration après chaque test : posée par l'application d'après le vrai
  sondage, elle passait d'un test à l'autre sur une machine NVIDIA.

## [v0.9.3.6] — 2026-11-16

### HEVC NVENC en 10 bits, SDR compris (IE-201)

- **Une sortie HEVC par NVENC passe en main10 même en SDR.** Elle n'y passait
  que pour le HDR. Mesuré en VMAF sur une RTX A4500, au même débit, sur quatre
  extraits (prise de vue réelle de jour et sombre, animation claire et
  sombre) : +0,1 à +0,4 point avec `fast`, `medium` et `slow`, sans perte de
  vitesse ni écart de débit.
- **Seulement si la carte l'encode** : le sondage du lancement doit avoir
  ouvert `hevc_nvenc` en 10 bits. Une carte Maxwell (GTX 9xx), ou un
  lancement sans sondage, reste en 8 bits.
- Sur la chaîne tout-carte, `scale_cuda` convertit en `p010le` (la plage
  pleine est conservée, mesuré).
- QSV, AMF et libx265 restent en 8 bits en SDR : rien n'a été mesuré pour eux.
  Les autres options essayées (`-spatial-aq`, `-temporal-aq`,
  `-rc-lookahead`, `-b_ref_mode`, `-multipass`) ne sont pas retenues.
- `tests/test_nvenc_main10.py` (4 tests, contre-vérifiés : chacun échoue sans
  la branche ou sans la condition de sondage) ; deux tests de `test_nvdec.py`
  attendent désormais `p010le`, celui de `test_reprise_hors_puce.py`
  `yuv420p10le`.

## [v0.9.3.5] — 2026-11-16

### Conversion H.264 → HEVC à débit dérivé de la source (IE-202)

- **Un H.264 sous la cible peut être converti en HEVC.** La décision
  comparait le débit de la source à la cible du profil sans regarder le
  codec : un H.264 1080p à 5 000k, avec une cible de 8 000k, était laissé tel
  quel, alors que le HEVC tient la même image en moins de place. Un profil
  qui active `convert_h264` le convertit à 70 % de son débit (« H.264 5000k
  → HEVC 3500k (70% de la source) »), jamais au-dessus de sa propre cible.
- **Opt-in, réglable** : `convert_h264` (défaut `false`),
  `h264_to_hevc_ratio` (défaut `0.7`, strictement entre 0 et 1),
  `h264_min_kbps` (défaut `2500` : en dessous, une génération de perte pour
  trop peu de gain). Une valeur invalide est écartée et nommée au chargement.
- **Pas sous 1080p** : H.264 y reste la sortie, l'option ne change rien.
- **Pas de nouvelle conversion au scan suivant** : la sortie est du HEVC, sous
  la cible, donc ignorée.
- Une source trop grande pour le profil garde sa réduction, au débit converti
  plutôt qu'au sien. L'estimation de taille et la durée prévue suivent la
  nouvelle cible.
- **Éditeur de profils** : une case « convertir le H.264 en HEVC », la part
  gardée (60 à 80 %) et le plancher (2 000 à 4 000k), avec la ligne de
  conséquence. Une valeur hors liste du profil s'ajoute à la liste.
- `tests/test_conversion_h264.py` (20 tests ; 15 échouent sans la
  modification).

## [v0.9.3.4] — 2026-11-14

### Tests : `pytest.ini`, captures sur un clone (IE-196, points 2 et 3)

- **`pytest.ini`** : `testpaths = tests`, `--strict-markers --strict-config`,
  et `filterwarnings = error`. Un avertissement fait désormais échouer le
  test qui le provoque, au lieu de défiler dans le résumé (CR-147).
- **Les tubes des sous-processus sont fermés.** La règle a fait sortir
  seize `ResourceWarning` : lus jusqu'au bout, les tubes de ffmpeg, mkvmerge,
  dovi_tool et yt-dlp restaient ouverts jusqu'au passage du ramasse-miettes,
  un descripteur par fichier traité. `EncoderProcess.wait`,
  `MuxProcess.wait`, `TuyauRpu.wait`, le décodage, l'extraction de
  sous-titres et le recalage de `sync.py`, et le téléchargement de
  `youtube.py` les ferment, y compris sur une exception.
- **`shots_tui.py` sur un clone** : sans `resources_files/tests/`, qui n'est
  pas versionné, un jeu synthétique fabriqué par ffmpeg remplace le matériel
  réel (noms longs, deux pistes audio, sous-titres dont un forcé, un HEVC
  HDR10, un `.srt` voisin pour le donneur). 28 prises sur 28 au lieu de 7
  (CR-148).
- Reste d'IE-196 : sauter hors de Windows les tests propres à Windows.

## [v0.9.3.3] — 2026-11-14

### La sortie ne reprend plus le titre de la source (IE-198)

- **Le titre embarqué de la source n'est plus recopié.** ffmpeg et mkvmerge
  le reprenaient par défaut : une sortie 1080p HDR10 s'affichait « … 2160p
  10bit 4KLight DOLBY VISION HDR10+ BluRay DDP 5.1 x265-QTZ » dans VLC, MPC-HC
  ou les propriétés Windows. Le titre global est désormais vide, et le
  lecteur affiche le nom du fichier. Cela vaut pour l'encodage
  (`build_command`), le retrait du Dolby Vision (`build_strip_mp4`,
  `build_strip_command`) et le passage en MP4 du réencodage DV
  (`build_dv_mp4_remux`). Le mux sans réencodage n'y touche pas.
- **Les titres et les langues des pistes restent.** L'avertissement
  « UDTA parsing failed retrying raw » de ffmpeg 8.1.2 vient du titre d'une
  piste audio en MP4 : il le relit quand même, l'avertissement est sans effet.
- `tests/test_titre_sortie.py` : les quatre commandes, exécutées sur une
  source titrée comme une release.

## [v0.9.3.2] — 2026-11-14

### Pied de page allégé (IE-200)

- **`F10 Quitter` passe dans l'en-tête**, à côté de « F11 Plein écran » et de
  « H Aide ». Il était répété au pied de chaque écran, souvent seul sur sa
  ligne ; l'en-tête est visible de partout. La touche répond comme avant,
  depuis tous les écrans.
- **`A` bascule entre tout et aucun** sur l'accueil : tant qu'un fichier
  affiché reste décoché, `A` complète la sélection ; quand tout l'est, `A` la
  vide. Les sorties d'IRIS restent hors de « tout ». `N` n'est plus liée.
- `tests/test_entete_quitter.py`, `tests/test_bascule_selection.py` ; les
  tests du pied de page suivent la nouvelle convention.

## [v0.9.3.1] — 2026-11-14

### Un tag `BPS` périmé ne fait plus réencoder (IE-199)

- **Un HEVC déjà sous la cible était réencodé en HEVC.** mkvmerge pose sur
  chaque piste un tag `BPS`, exact au moment où il l'écrit ; ffmpeg le
  recopie tel quel quand il réencode. Un épisode tiré d'une source H264 à
  4 691k portait encore ces 4 691k, dans un fichier de 2 554k en tout : face à
  `series_std` (2 500k), il partait en CAS 1 et perdait une génération pour
  rien. `_video_bitrate` écarte désormais un tag qui dépasse le débit du
  fichier entier, et revient à la soustraction — ici 2 042k, gardé.
- **Les sorties d'IRIS ne mentent plus sur leur débit.** ffmpeg 8.1.2
  recopiait ces tags dans les sorties : un `.hevc-iris` tiré d'une source
  passée par mkvmerge annonçait le débit de sa source. La lecture ne le
  rattrape que s'il dépasse le débit du fichier. Les statistiques
  (`TAGS_STATISTIQUES`) sont désormais vidées sur chaque piste réencodée —
  vidéo dans `build_command`, audio dans `audio_args`. Une piste recopiée
  garde les siennes, qui restent justes.
- `tests/test_bitrate.py` : le tag périmé, et la décision qui en découle.
  `tests/test_statistiques_perimees.py` : les arguments, et une sortie réelle
  (ffmpeg + mkvmerge) sans le `BPS` de sa source.

## [v0.9.3.0] — 2026-11-13

### Release — la revue de code du 2026-11-13, traitée

Rassemble les versions 0.9.2.10 à 0.9.2.19 (IE-188 à IE-197), détaillées
ci-dessous. L'essentiel :

- **Formats et décisions.** Un MP4 à sous-titres `mov_text` s'encode en MKV ;
  une source HDR sous 1080p reste en HEVC au lieu de partir en H264 8 bits.
- **Réglages.** Un `config.toml` ou un `profiles.toml` mal typé ne ferme plus
  l'application : la valeur fautive est remplacée par défaut, et dite. Un
  préréglage hors liste survit à l'édition du profil.
- **Une interface qui ne se fige plus.** Relecture après un mux, chaîne prévue,
  pistes d'un donneur : en arrière-plan. Une erreur imprévue met le fichier en
  échec au lieu de fermer l'application.
- **Écran des pistes et assistant.** Les lignes suivent la case, `F4` refait
  toute la décision, la piste audio d'origine reste, un débit choisi sur un
  SKIP n'est plus perdu.
- **Aperçu.** Comptes et totaux suivent les lignes cochées ; une seule
  estimation, celle de l'accueil ; l'ETA ne mélange plus les encodeurs.
- **Touches et libellés.** `+/-` du formulaire de profil, plus de palette de
  commandes Textual, une touche sans effet le dit ; le guide `H` couvre toutes
  les fenêtres.
- **`R` n'entre plus dans la corbeille** d'un lecteur.

Les vitesses d'encodage mesurées se rangent désormais par encodeur : l'ETA
repart de l'estimation par défaut jusqu'au premier encodage de chacun.

## [v0.9.2.19] — 2026-11-13

### Hygiène (IE-197)

- **`R` n'entre plus dans la corbeille.** Lancé sur la racine d'un lecteur, le
  scan récursif descendait dans `$RECYCLE.BIN` et `System Volume Information`,
  et analysait les vidéos supprimées. Il saute les dossiers en `$` ou en `.` et
  ceux que Windows marque cachés ou système (CR-130).
- **Moins d'écritures et d'appels répétés.** `data/analyses.json` se réécrivait
  à chaque fichier relu le premier jour : une fois par jour suffit. Le compteur
  d'octets écrits de ffmpeg n'est plus lu à chaque ligne, seulement pour un MP4
  à finaliser. Les pistes d'un donneur se lisent sans figer l'écran, et sa liste
  de fichiers coûte un appel système par entrée au lieu de trois (CR-145).
- **Code mort retiré** : le module `logger/`, jamais branché ; des imports
  inutiles ; deux noms de codec que ffprobe ne rend jamais. Redimensionner une
  colonne de l'accueil ne réécrit plus `config.toml`, puisqu'elle repart de sa
  largeur par défaut à chaque lancement (CR-144).

Spec § 8.1, § 15.2, § 16.2. Revue de code du 2026-11-13. Test :
`tests/test_hygiene.py`.

## [v0.9.2.18] — 2026-11-13

### Tests : isolation, outils, bac à sable (IE-196)

L'application ne change pas ; ce sont ses tests.

- **Un test ne dépend plus d'un autre.** Le test de l'extraction PCM d'un DVD ne
  passait que derrière un test qui avait construit l'application sur un poste
  équipé : lancé seul, il échouait. Il pose son outil, et la remise à zéro
  entre deux tests couvre huit variables de plus (outils DVD, shader, caches,
  drapeaux d'illisibilité), dictionnaires et ensembles copiés (CR-146).
- **Les tests à outils réels cherchent les outils comme l'application** :
  `bin/` d'abord, puis le `PATH`. Sans `bin/`, 17 tests de ces fichiers étaient
  sautés ; il en reste 9, ceux qui demandent mkvmerge (CR-147).
- **Rien n'écrit plus chez l'utilisateur.** Le smoke test et les captures
  écrivent profils, `config.toml` et analyses dans un dossier temporaire ; les
  tests OpenSubtitles écrivaient dans le dossier temporaire du système ; trois
  chaînes de `test_sar.py` avaient une séquence d'échappement invalide (CR-148).

Revue de code du 2026-11-13.

## [v0.9.2.17] — 2026-11-13

### Documentation (IE-195)

- **Le guide `H` couvre toutes les fenêtres.** « Chaque touche de chaque
  écran » n'en couvrait que neuf. S'y ajoutent la proportion, le fichier donneur
  et ses pistes, OpenSubtitles, les plages, le point de repère, la fiche, YouTube
  et sa liste de chaîne, les emplacements et leur formulaire, les options et les
  clés d'API. Les confirmations et les listes de choix, qui se conduisent toutes
  pareil, sont décrites une fois dans la section commune. Un test refuse
  désormais un écran à touches oublié (CR-142).
- **Trois explications corrigées.** Le filtre `L` cite le remux, l'audio DTS et
  les sous-titres image ; sur l'écran des pistes, `↵` valide la sélection sur une
  piste et ouvre le recalage sur une piste ajoutée (le guide disait qu'il ouvrait
  la liste des valeurs) ; l'écran de recalage ne s'appelle plus de deux noms
  dans le texte anglais (CR-142).
- **Taille de fenêtre.** Les README et les guides disent que la table de
  l'accueil demande environ 145 colonnes, et ce qui se passe en dessous (CR-141,
  CR-143).
- **Commentaires à jour** : `A` (et non `Ctrl+A`) pour tout cocher, `O` pour
  trier, `scan_directory` disparue, ffprobe et non ffmpeg ; un docstring de
  `core/emplacements.py` contenait un caractère de saut de page (CR-143).

Spec § 14. Revue de code du 2026-11-13. Test : `tests/test_aide.py`.

## [v0.9.2.16] — 2026-11-13

### Interface : touches et libellés (IE-194)

- **`+` et `-` marchent dans le formulaire de profil.** Le pied de page les
  annonçait, mais elles ne faisaient rien : Textual les nomme `plus` et `minus`
  (CR-134).
- **Plus de palette de commandes Textual.** `Ctrl+P` ou un clic sur l'icône de
  l'en-tête ouvraient « Keys », « Theme », « Quit »… en anglais, hors du guide ;
  « Theme » changeait les couleurs de la session (CR-139).
- **Une touche sans effet le dit.** `␣` sur la piste audio d'origine, `+/-` sur
  le champ DV d'une source sans Dolby Vision ou d'un H264 qui impose le SDR, `P`
  pendant une étape mkvmerge de la file : un son et un message, au lieu de rien
  (CR-141).
- **Libellés.** « 2 Mo (-0%) » devient « 2 Mo (0%) » ; une langue `und`
  s'affiche « ? », comme une langue absente ; « CTRL+↑/↓ » du recalage s'écrit
  « Ctrl+↑/↓ » comme ailleurs ; la barre d'état de l'accueil coupe un chemin long
  au milieu pour laisser voir les compteurs, y compris à 80 colonnes (CR-141).

Spec § 14, § 14.1, § 14.8. Revue de code du 2026-11-13. Tests :
`tests/test_touches_et_libelles.py`, `tests/test_profile_form.py`.

## [v0.9.2.15] — 2026-11-13

### Aperçu et estimation (IE-193)

- **L'ETA ne mélange plus les encodeurs.** La vitesse mesurée se rangeait sous
  le codec : une copie Dolby Vision (plus de 100×) et un libx265 en mode
  quality (0,3×) entraient dans la même moyenne « hevc », et l'ETA suivante se
  trompait d'un ordre de grandeur. Elle se range sous l'encodeur réel
  (`hevc_nvenc`, `libx265`…), et une copie n'enregistre rien. Les anciennes
  moyennes ne sont plus lues : l'ETA repart de l'heuristique jusqu'au premier
  encodage de chaque encodeur (CR-126).
- **L'aperçu compte ce qui est coché.** Décocher une ligne laissait « 4 fichiers
  sélectionnés », la répartition par codec et les totaux inchangés (CR-137).
- **Une seule estimation.** L'aperçu avait sa copie de celle de l'accueil, avec
  une autre teinte (alerte au lieu du dégradé) et « (+0%) » pour une sortie
  recopiée ; il prend celle de l'accueil. Estim. passe à 14 colonnes avec une
  ellipse (« 435 Ko (+28% » était coupé net), Résolution à 18 avec une marque
  courte (`désentr.`, `IVTC`) au lieu de « 1280x720 · … » (CR-137).
- **L'ETA de l'aperçu lit le préréglage du profil de la décision**, pas celui du
  profil actif ; `F2` confie les lignes dans leur ordre d'affichage ; la taille
  des sources n'est plus relue sur le disque à chaque touche (CR-137).

Spec § 6.2, § 12.3, § 14.6. Revue de code du 2026-11-13. Test :
`tests/test_apercu_estimation.py`.

## [v0.9.2.14] — 2026-11-13

### Écran des pistes et assistant (IE-192)

- **Les lignes suivent la case.** `Espace` ne réécrivait que la case : une piste
  décochée restait « sélectionné », « → copie MKV » en vert, et la ligne vidéo
  gardait le MKV qu'imposait le PGS décoché. La table est reconstruite à chaque
  bascule, sur la décision que l'accueil appliquera au retour (CR-136).
- **La ligne vidéo tient sur deux lignes.** À 160 colonnes, les champs DV et
  original sortaient de l'écran tout en restant atteignables par `←/→` (CR-136).
- **Plus de « 0 kbps ».** Sans réencodage, le débit s'affiche `—` ; un codec
  choisi sur un SKIP montre le débit qu'il recevra (CR-136).
- **`F4` refait tout.** Un autre profil refaisait la décision vidéo et audio
  mais gardait les cases : une piste « ← écartée » restait cochée et `↵` rendait
  l'ancienne sélection ; `subtitle_languages` du nouveau profil ne s'appliquait
  pas. Décision entière et cases repartent du nouveau profil (CR-132).
- **Deux bandeaux enfin visibles.** L'aide de l'écran des pistes et la seconde
  ligne de la barre de profil (« Audio HD », « ⚠ SUPPRESSION ») étaient mangées
  par leur bordure (CR-135).
- **Un débit choisi sur un SKIP n'est plus perdu.** Dans l'assistant, `F7` puis
  `F2` encodait au débit de la source ; le débit choisi est gardé, et l'étape 4
  le nomme (CR-133).
- **L'assistant garde la piste audio d'origine**, comme l'écran des pistes : on
  pouvait tout écarter et sortir un fichier muet (CR-138).

Spec § 14.0, § 14.1, § 14.2. Revue de code du 2026-11-13. Test :
`tests/test_ecran_pistes_suivi.py`.

## [v0.9.2.13] — 2026-11-13

### Fil d'interface et workers (IE-191)

- **L'interface ne se fige plus après un mux.** La relecture du fichier produit
  (ffprobe, et pour une source SD sans SAR `cropdetect` et Wikidata) se faisait
  sur le fil d'interface, et l'analyse d'entrelacement attendait `F1` ou `F2` :
  jusqu'à 30 s d'écran gelé. Les deux se font maintenant dans le worker du mux,
  « Relecture du fichier muxé… » affiché pendant ce temps (CR-124).
- **L'écran d'encodage s'ouvre sans attendre.** Les colonnes Lecture / Filtres
  / Encodage étaient prévues sur le fil d'interface, en construisant la
  commande de chaque fichier (`mkvmerge -J`, ffprobe du donneur…). Elles se
  calculent en arrière-plan, un tiret en attendant (CR-124).
- **Une erreur imprévue n'arrête plus le lot.** Une `OSError` d'un dossier
  distant, un `.srt` illisible, une réponse inattendue d'un outil fermaient
  l'application au milieu d'un lot. Le fichier passe en échec (« Erreur
  imprévue : … »), la cause va au journal, le fichier suivant démarre. Même
  filet pour la recherche et le téléchargement OpenSubtitles (CR-125).
- **`R` (encoder le dossier) : un seul scan, et l'aperçu au bon endroit.** Un
  second `R` lançait un second scan ; l'aperçu s'empilait sur l'écran du
  moment — pistes, modale, vue des encodages. Il ne s'ouvre plus que sur
  l'accueil ; sinon une notification le dit, et `R` sur le même dossier l'ouvre
  sans tout réanalyser (CR-128).

Spec § 12.1, § 12.4, § 14.1, § 14.5. Revue de code du 2026-11-13. Test :
`tests/test_fil_workers.py`.

## [v0.9.2.12] — 2026-11-13

### Fichiers de réglages : types contrôlés, premier lancement sans écriture (IE-190)

- **Un `config.toml` mal typé ne ferme plus l'application.** `tui = 1`,
  `app = "x"`, une vitesse mesurée en texte ou une largeur de colonne non
  entière levaient au lancement. Chaque valeur d'un type faux revient au défaut
  de sa clé, et l'interface nomme les clés corrigées ; `password = 1234` sans
  guillemets reste le mot de passe (CR-121).
- **Les valeurs invalides de `profiles.toml` sont écartées et nommées.**
  `bitrate_1080p_kbps = "5000"` rendait chaque fichier de l'accueil
  « illisible » ; `container = "avi"`, `keep_4k = 1`… passaient sans un mot.
  La clé prend désormais le défaut du moteur. `audio_languages = "fre"` était
  lu lettre à lettre et la piste française exclue : une langue écrite seule (ou
  `"fre, eng"`) se lit comme une liste (CR-120).
- **Premier lancement dans un dossier non inscriptible.** `profiles.toml` ou le
  journal impossibles à créer sortaient en trace Python ; la session tourne sur
  les profils livrés, sans journal, et le dit (CR-122).
- **Éditer un profil garde un preset hors liste.** `preset_encoder = "slower"`
  laissait le champ vide, et `Ctrl+S` écrivait `medium` (CR-131).

Spec § 5, § 6.2, § 14.8. Revue de code du 2026-11-13. Test :
`tests/test_reglages_types.py`.

## [v0.9.2.11] — 2026-11-13

### Une source HDR sous 1080p reste en HEVC (IE-189)

Un 720p HDR10 ou HLG — fréquent depuis le téléchargement YouTube — était
encodé automatiquement en H264 8 bits, courbe HDR gardée : du banding dans
chaque dégradé, sans conversion ni avertissement. Il sort désormais en HEVC
10 bits, comme le faisait déjà le forçage d'un fichier. Choisir H264 à la main
convertit toujours en SDR, avec son avertissement (CR-118).

Spec § 8.1, § 14.0. Revue de code du 2026-11-13. Test :
`tests/test_hdr_tranche.py`.

## [v0.9.2.10] — 2026-11-13

### Sous-titres et conteneur (IE-188)

- **Un MP4 à sous-titres `mov_text` s'encode en MKV.** Avec un profil
  `container = "mkv"` (ou une piste qui impose le MKV), ffmpeg refusait
  d'écrire la sortie : « Conversion failed! ». Ces pistes passent maintenant en
  SubRip, une par une ; les autres sont recopiées telles quelles (CR-117).
- **`container = "mp4"` ne perd plus un sous-titre.** Un ASS ou un PGS n'est
  écarté que si un sous-titre texte de même langue et de même nature (forcé ou
  complet) dit la même chose. Sinon la sortie passe en MKV et garde tout. Un
  ASS français disparaissait derrière un SRT anglais (CR-119).
- **L'Aperçu nomme les pistes écartées** (codec et langue) au lieu de
  « −1 st ».

Spec § 8.6. Revue de code du 2026-11-13. Tests :
`tests/test_mov_text_mkv.py`, `tests/test_conteneur.py`.

## [v0.9.2.9] — 2026-11-13

### Recalage : un fichier par piste, extrait plus léger, `.srt` UTF-16 (IE-187)

- **Deux pistes de même langue recalées ne partagent plus leur fichier.**
  « Français (complet) » et « Français (forced) » écrivaient toutes deux
  `Film_fre.iris_recale.srt` : la seconde remplaçait la première, et la
  sortie portait deux fois le même sous-titre. Le nom est désormais numéroté
  (`iris_recale2`…) tant qu'il est pris ; un second recalage d'une même piste
  n'écrit plus dans le fichier qu'il lit (CR-115).
- **L'extrait de contrôle (`K`) ne lit plus un donneur `.mkv` en entier**
  pour y chercher la première réplique : des secondes et des centaines de Mo
  de mémoire, jusqu'au plantage sur un gros fichier (CR-116).
- **Un `.srt` enregistré en « Unicode » (UTF-16) garde ses accents.** Il était
  déclaré cp1252 : greffé à l'encodage, « Été » devenait « Ã‰tÃ© », et la
  mesure du recalage n'y lisait aucune réplique. Constaté aussi avec ffmpeg
  8.1.2 ; mkvmerge n'était pas touché (CR-123).

Spec § 9, § 12. Revue de code du 2026-11-13. Test :
`tests/test_recalage_fichiers.py`.

## [v0.9.2.8] — 2026-11-13

### Vidéos verticales, fichiers sans image, définition affichée (IE-186)

- **Une vidéo verticale n'est plus prise pour de la 4K.** Un 1080×1920
  (téléphone, Short téléchargé par `U`) était réduit à 608×1080 par un profil
  sans `keep_4k`, et jugé au débit 4K — donc souvent laissé tel quel — avec.
  Il est désormais traité comme un 1080p, à sa définition ; une 4K verticale
  se réduit en 1080×1920, une SD verticale tient dans 720×1280 (CR-114).
- **Un fichier sans image est signalé illisible** (« aucun flux vidéo ») au
  lieu de recevoir une décision d'encodage que ffmpeg refusait (CR-129).
- **L'Aperçu et l'écran des pistes affichent la définition produite**, et non
  le cadre maximal : un 720×480 s'annonçait « 1280x720 » sans être agrandi
  (CR-140).

Spec § 8. Revue de code du 2026-11-13. Test : `tests/test_geometrie.py`.

## [v0.9.2.7] — 2026-11-13

### Rien n'est écrasé, rien n'est supprimé sur un succès supposé (IE-185)

- **Le mux d'un fichier (`F3`) ne remplace plus un mux précédent.** Greffer
  une piste sur un fichier déjà muxé visait le même `Film.mux-iris.mkv` :
  mkvmerge l'écrasait, et `⌫`, `Ctrl+Début`, `F10` ou un échec pendant le mux
  l'effaçaient. Le nouveau mux s'écrit en `Film.mux-iris(2).mkv`, comme dans
  la file, et n'efface que ce qu'il a écrit (CR-113).
- **La source n'est supprimée qu'après contrôle de la sortie.** ffmpeg peut
  rendre un code nul sans avoir rien écrit : avec `delete_source`, la source
  partait quand même. La sortie doit maintenant exister, ne pas être vide et
  durer autant que la source (à 2 s ou 1 % près) ; sinon le fichier est en
  erreur et la source reste. Passe principale et chemins Dolby Vision
  (CR-127).

Spec § 9.7, § 14.7. Revue de code du 2026-11-13. Test :
`tests/test_sorties_protegees.py`.

## [v0.9.2.6] — 2026-11-10

### Les touches marchent en majuscule comme en minuscule

`W` (Maj+w, ou w sous Verr. Maj.) ne faisait rien là où `w` agissait :
Textual nomme la touche « W », et chaque raccourci était déclaré en
minuscule. L'application rejoue désormais la minuscule quand rien ne répond à
la majuscule, sur tous les écrans. Dans un champ de saisie, la lettre s'écrit
toujours telle que tapée. Spec § 14. Test : `tests/test_touches_majuscules.py`.

## [v0.9.2.5] — 2026-11-10

### Télécharger plusieurs vidéos d'une chaîne YouTube (IE-181)

`U`, puis l'adresse d'une chaîne (`https://www.youtube.com/@nom`) au lieu de
celle d'une vidéo : IRIS liste ses 100 vidéos les plus récentes, avec leur
durée et une date approchée ; `+` lit les 100 suivantes. Chaînes publiques
seulement, sans compte : les vidéos réservées aux membres et les directs à
venir sont écartés.

- La colonne **Résolution** se remplit en arrière-plan : IRIS lit la page de
  chaque vidéo, celles cochées d'abord. La date devient exacte au passage.
- Un **réglage commun** au lot : une résolution maximale (chaque vidéo prend
  la meilleure qui ne la dépasse pas, à défaut sa plus basse) et les
  sous-titres, proposés d'après les vidéos cochées, jamais cochés d'office.
- Les vidéos se téléchargent l'une après l'autre ; un échec est signalé à la
  fin sans arrêter les autres. Toutes arrivent cochées dans l'accueil.
  `Échap` arrête la vidéo en cours et garde celles déjà terminées.

Écrit et testé sur des listes fabriquées : rien n'a encore été essayé sur une
vraie chaîne (wiki, questions ouvertes). Spec § 9.9.1. Tests :
`tests/test_youtube_chaine.py`, `tests/test_youtube_chaine_ecran.py`.

## [v0.9.2.4] — 2026-11-09

### L'accueil ne reste plus figé « en attente » (IE-182)

Entrer dans un dossier pendant qu'un autre chargement tournait encore pouvait
laisser toutes les lignes « en attente » jusqu'à la fin de l'analyse : le
chargement périmé, plus lent, publiait son relevé après celui du chargement en
cours, et l'écran n'en reportait plus rien. Un relevé ne remplace plus que
celui d'un chargement plus ancien.

C'était aussi la cause de l'échec intermittent de
`tests/test_accueil_progressif.py` (une fois sur deux, depuis la v0.9.0.3 au
moins). Spec § 14.1. Test : `tests/test_accueil_chargements_croises.py`, qui
force l'ordre fautif.

## [v0.9.2.3] — 2026-11-09

### Une piste audio illisible n'arrête plus l'encodage

*1883* S01E06 (release WEB) échouait dès le lancement : « Error opening
output files: Invalid argument ». Sa piste anglaise est restée **chiffrée**
(étiquette `enca`) : ffprobe n'en connaît pas le codec, ffmpeg n'a aucun
décodeur pour elle, et le profil lui demandait un réencodage AAC.

Une piste audio de codec inconnu est désormais **écartée**, avec le motif
« codec inconnu, sans décodeur (chiffré ?) », y compris si on la coche à la
main. Si c'était la piste originale, ce rôle passe à la première piste
lisible. Le fichier s'encode avec ses autres pistes.

Spec § 8.5. Test : `tests/test_audio_illisible.py`.

## [v0.9.2.2] — 2026-11-09

### L'analyse de l'entrelacement ne bloque plus la liste

Sur un partage réseau, sonder l'entrelacement d'une source (IE-174) prenait
4 à 7 s par fichier SD et près de 30 s pour un 1080p marqué entrelacé : la
liste restait plus de 30 s incomplète, ses lignes en attente impossibles à
cocher. Cette analyse sort du listage :

- la liste se remplit avec ffprobe seul ; une **seconde passe** sonde ensuite
  les sources concernées, jauge « Analyse de l'entrelacement… n / N », lignes
  déjà utilisables ;
- `F1`, `F2`, `T` ou l'assistant sur un fichier pas encore analysé le
  disent, puis ouvrent l'écran d'eux-mêmes à la fin ; `R` analyse avant
  l'aperçu ;
- le résultat est **gardé sur disque** (`data\analyses.json` de
  l'installation, hors ZIP, donc conservé par une mise à jour) : la visite
  suivante ne le refait pas, même après un renommage ou un déplacement. Une
  entrée inutilisée depuis 180 jours disparaît.

Spec § 8.1 et § 14.1, guides. Tests : `tests/test_entrelacement.py`,
`tests/test_accueil_entrelacement.py`.

## [v0.9.2.1] — 2026-11-09

### Les clés d'API passent dans les options

Les clés d'OpenSubtitles et d'OMDb se gèrent désormais depuis les **options**
(`Ctrl+O`, ou `F5` puis `U`) : une section **Clés d'API** dont le bouton
**Changer…** ouvre la fenêtre habituelle — lien vers la page du service,
vérification avant enregistrement. Elle enregistre elle-même, sans attendre le
`Ctrl+S` des options. La touche `K` de la gestion des profils disparaît : les
clés n'appartiennent à aucun profil. La fenêtre au lancement, quand une clé
manque, ne change pas.

Les messages d'OpenSubtitles (clé absente, clé refusée, compte manquant)
renvoient à `Ctrl+O`, « Clés d'API », au lieu de `F5` puis `K`. Guides, README
et spec suivent. Un test garde le chemin (`tests/test_cles.py`).

## [v0.9.2.0] — 2026-11-08

### Options : pas de rescan inutile

Enregistrer les options par **`Ctrl+O`** depuis un dossier le relisait en
entier, quel que soit le réglage changé — coûteux sur un partage réseau. Il
n'est plus relu que si la **durée minimale des titres** a changé, seul réglage
qui modifie la liste (CR-98). Un test garde les deux cas.

Les guides et la spec indiquent désormais `Ctrl+O` pour ouvrir les options
(langue, veille, titres de disque, dossier YouTube), au lieu de `F5` puis `U`,
qui reste possible. Ils précisent aussi qu'en mode assistant, `F4`, `F5` et
`Ctrl+O` répondent dans un dossier sans y être annoncés.

## [v0.9.1.36] — 2026-11-08

### Profils et options dès le lancement

La liste des volumes, premier écran qu'on voit, annonce désormais **`F4`
Profil**, **`F5` Gérer** (les profils) et **`Ctrl+O` Options**, et sa barre
d'état nomme le profil actif. F4 et F5 y répondaient déjà, sans le dire.

**`Ctrl+O` ouvre les options directement** — langue, dossiers, après le lot,
titres de disque —, sans passer par la gestion des profils (`F5` puis `U`,
qui reste possible). Elle répond aussi dans un dossier, en mode manuel.
Pas F6 : F6 veut dire « Codec » partout ailleurs, et une touche de fonction
garde son sens d'un écran à l'autre.

## [v0.9.1.35] — 2026-11-08

### Filtrer les fichiers à convertir : DTS, sous-titres image

`L` sur l'accueil propose deux choix de plus, quand le dossier en contient,
avec leur nombre :

- **Audio DTS** : les fichiers qui ont au moins une piste DTS (toutes
  variantes, DTS-HD MA compris), pour les retrouver et les convertir.
- **Sous-titres image : PGS, VobSub** : les fichiers qui portent des
  sous-titres en images (PGS des Blu-ray, VobSub des DVD, DVB de la TNT),
  ceux qu'un MP4 ne porte pas.

Comme les autres choix du filtre, un seul à la fois ; `A` ne coche que ce qui
reste visible.

## [v0.9.1.34] — 2026-11-08

### La colonne Audio se resserre, le nom de fichier respire

La colonne Audio montre toutes les pistes depuis la v0.9.1.32, mais à 160
colonnes elle ramenait le nom de fichier à 20 caractères : `Blade.Ru…MB3R.mkv`
deux fois de suite. Les pistes d'un même format se regroupent désormais :
**`ac3 5.1 fre+eng  dts 5.1 eng`** au lieu de `ac3 5.1 fre  ac3 5.1 eng  dts
5.1 eng`. Toutes les pistes restent visibles, le format n'est plus répété.

## [v0.9.1.33] — 2026-11-08

### Le mode assistant simplifie l'écran, les volumes se distinguent

Seconde partie de la revue d'interface.

- **Mode assistant : un pied de page réduit au parcours.** L'accueil
  n'annonce plus que `↵ Préparer le fichier`, `␣ Cocher`, `⌫ Remonter`,
  `L Filtrer`, `U YouTube`, `W Passer en manuel` et `H Toutes les touches`.
  Les autres touches répondent toujours ; le mode manuel les annonce toutes.
- **Un fil d'avancement dans l'assistant** à la place de « étape 2 sur 5 » :
  `✓ Fichier ─ ● Décision ─ ○ Pistes externes ─ ○ Lancer ─ ○ Terminé`.
- **Écran d'encodage** : les colonnes s'appellent **Décodage**, **Filtres** et
  **Encodage**. « Read » n'était pas traduit, « Filt. » et « Enc. » se
  devinaient.
- **Liste des volumes** : plus de bande grise vide ni de chemin répété en
  haut ; chaque lecteur réseau affiche le partage qu'il désigne. Quatre
  lettres d'un même NAS montraient le même espace sans rien qui les distingue.
- **Les lignes grisées s'expliquent** : la barre d'état compte « 2 sorties
  d'IRIS (grisées) » quand le dossier en contient.
- **Confirmations** : le bouton actif est le seul à avoir un fond, et porte
  `▶ … ◀`. Les deux boutons avaient un fond, et l'on ne savait pas lequel
  `↵` allait presser.

## [v0.9.1.32] — 2026-11-08

### Un pied de page qu'on lit, des noms qu'on distingue

Suite d'une revue d'interface sur les captures de la v0.9.1.31.

- **Le pied de page n'annonce plus la navigation.** Début, Fin, Page ↑,
  Page ↓, et Tab, ⇧Tab, <, > pour les colonnes : huit entrées répétées sur
  chaque écran, qui portaient le pied de l'accueil à trois lignes et noyaient
  les actions propres à l'écran. Les touches répondent toujours ; le guide
  (`H`) les décrit, et la barre d'état nomme la colonne active.
- **« Accueil » ne désigne plus deux choses.** Le pied de page affichait
  « Accueil  Début » (la touche Home, aller en haut de la table) à côté de
  « Ctrl+Home  Accueil » (revenir aux volumes). La touche s'appelle
  désormais **Début**, comme sur un clavier français, et le retour aux
  volumes s'annonce **Ctrl+Début  Volumes**.
- **La colonne Audio montre toutes les pistes gardées** : elle prend la
  largeur de la plus longue du dossier. Fixée à 20, elle coupait déjà la
  deuxième piste.
- **Le nom de fichier se coupe au milieu** : `Project.Hail.Mary.20…x265-A.mkv`.
  Trois releases du même film, ou deux épisodes, se lisaient identiques une
  fois coupées à droite.
- La gestion des profils perdait « ⌫ Retour » et « Ctrl+Début Volumes » de
  son pied de page après la fermeture du formulaire d'un profil.

## [v0.9.1.31] — 2026-11-08

### Télécharger une vidéo YouTube, puis l'encoder

**`U` sur l'accueil** : on colle l'adresse d'une vidéo, on choisit la
résolution et les sous-titres, et la vidéo arrive dans son dossier, **cochée** :
`F2` l'encode avec le profil actif, comme n'importe quel fichier.

- **Résolution** : 2160p, 1440p ou 1080p, parmi celles que la vidéo propose
  (une vidéo ancienne : sa meilleure seule). Un film en 2,39:1 publié en
  « 2160p » est bien reconnu comme tel, bien que son image fasse 1608 lignes.
- **Audio AAC** de la piste d'origine, même quand la vidéo est doublée en
  plusieurs langues. Sans AAC, le meilleur audio, et l'écran le dit.
- **Sous-titres** : ceux déposés avec la vidéo, et la transcription générée
  automatiquement dans la langue d'origine, marquée comme telle et jamais
  cochée d'office. Convertis en SRT et intégrés au `.mkv`.
- **Dossier** demandé au premier usage, réglable ensuite dans Options.
- `Échap` arrête un téléchargement et retire ses fichiers partiels.

**Outils** : yt-dlp et Deno (le moteur JavaScript que YouTube impose à
yt-dlp), environ 65 Mo, proposés au lancement sous Windows et posés dans
`bin/yt-dlp/`, chacun vérifié par son empreinte. Ils sont ensuite suivis par
la vérification des mises à jour : YouTube casse régulièrement les anciennes
versions de yt-dlp.

IE-180.

## [v0.9.1.30] — 2026-11-08

### Films télécinéma : les images du film, sans peignes

Un film passé en vidéo NTSC (télécinéma) répète des demi-images : vu tel quel,
presque chaque image montre des peignes. IRIS les réapparie en images
entières (**télécinéma inverse**) au lieu de les désentrelacer, ce qui devinait
une ligne sur deux et perdait la moitié de la définition verticale.

- **L'image décide, plus seulement les marqueurs** : toute source SD
  (jusqu'à 576 lignes, 25 ou 29,97 i/s) est sondée à l'analyse, en six
  passages. Une source sans peignes : ~1 s, rien à faire. Une source en
  peignes : ~8 s de plus, pour trancher entre télécinéma et vraie vidéo
  entrelacée. Une seule fois par fichier et par session.
- **The Kid** (AVI, ne déclarait rien) n'était pas désentrelacé du tout : ses
  peignes passaient dans l'encodage. Il sort maintenant en images entières.
- **Un DVD qui se dit progressif à tort** (Cure in Orange, une vraie vidéo
  entrelacée) est désentrelacé (bwdif, toutes les images).
- **La cadence est gardée**, doublons compris : un film muet transféré à
  sa vitesse de projection (20 à 22,5 i/s) n'a pas de diviseur juste. Seul
  un pulldown 3:2 régulier sur tout le fichier est ramené à 23,976 i/s.
- L'assistant et le Dry run l'affichent : « télécinéma inverse ».

## [v0.9.1.29] — 2026-11-08

### Voir les deux proportions avant de choisir

Dans la fenêtre **`P` Proportion**, **`V` Comparer** pose la même image du
film en 4:3 (à gauche) et en 16:9 (à droite), chacune étiquetée de sa
définition, et l'ouvre dans la visionneuse de Windows. Un rond, un visage,
une roue disent tout de suite laquelle est juste.

- L'image vient du quart du film ; parmi 150 images consécutives, la plus
  représentative est retenue (pas un noir ni un fondu). Moins d'une seconde.
- Elle s'écrit dans le dossier temporaire, jamais à côté de la source.
- La fenêtre reste ouverte : on regarde, puis on choisit.

Fin d'IE-173 : les sources SD sans proportion déclarée sont repérées,
estimées, montrées et choisies.

## [v0.9.1.28] — 2026-11-08

### Choisir la proportion d'une source SD qui ne la déclare pas

La proportion estimée depuis la v0.9.1.27 se voit et se choisit.

- **Accueil** : « 720x480 ⚠ » dans la colonne Résol. tant qu'elle n'est
  qu'estimée.
- **`P` Proportion**, dans l'écran des pistes et à l'étape Décision de
  l'assistant (seulement pour ces fichiers) : la fenêtre dit l'estimation et
  ce qui la fonde (format d'origine du film, bandes noires, ou défaut), puis
  le rendu de chaque choix — 4:3, 16:9 ou laisser tel quel — avec sa
  définition de sortie et la forme de l'image utile.
- Le choix est gardé d'une analyse du dossier à l'autre, comme un codec
  choisi à la main ; il refait la décision vidéo (le cadre d'une
  super-résolution en dépend).
- L'estimation n'est plus refaite à chaque retour sur l'accueil.
- Guide : § 4.9ter. À venir : l'aperçu des deux hypothèses en image.

## [v0.9.1.27] — 2026-11-08

### Sources SD sans proportion déclarée

Un DVD converti en AVI sans redimensionnement garde son 720×480 ou 720×576
mais perd l'information qui disait comment étirer l'image : elle s'affichait
déformée (*The Kid* : 4:3 vu en 3:2) et sortait déformée de l'encodage.

- L'analyse repère ces fichiers et estime la proportion la plus probable,
  4:3 ou 16:9 : d'après le format d'origine du film (Wikidata, par le titre
  et l'année du nom de fichier) confronté à la zone d'image utile mesurée,
  ou d'après les bandes noires seules quand elles tranchent. Sans indice
  décisif, 4:3.
- L'encodage applique cette proportion : *The Kid* sort en 640×480, image
  juste. Une vidéo recopiée la reçoit dans le conteneur ; un fichier qui
  aurait été laissé tel quel est remuxé pour la recevoir.
- L'analyse d'un tel fichier prend environ 4 secondes de plus (mesure de
  l'image, trois requêtes Wikidata). Les autres fichiers ne changent pas.
- À venir : le signalement sur l'accueil et le choix de la proportion,
  avec un aperçu des deux hypothèses.

## [v0.9.1.26] — 2026-11-07

### Sous-titres de DVD (VobSub) convertis en texte

Un sous-titre VobSub, celui des DVD, est une image comme un PGS : Jellyfin
l'incruste et transcode la vidéo. Il passe désormais à l'OCR comme le PGS,
avec les mêmes règles : français et anglais, forcés compris, remplacé par
le SRT, gardé avec « ⚠ » si l'OCR échoue.

- Un fichier dont la vidéo convient et qui porte un tel VobSub est remuxé ;
  la raison le nomme (« VobSub for the playback chain → remux »).
- Essayé sur *L'Égyptien* (deux pistes françaises) : 1 479 répliques lues en
  6 secondes, une seule faute relevée (un titre en capitales).
- Les messages de l'étape ne disent plus « PGS » : « Conversion des
  sous-titres image en texte… », « le sous-titre image est gardé ».

## [v0.9.1.25] — 2026-11-07

### Sous-titres image (PGS) convertis en texte

Jellyfin incruste un sous-titre image à la lecture, donc transcode la vidéo.
Un PGS français ou anglais, forcé ou complet, devient désormais un SRT par
reconnaissance de caractères (OCR) : la télévision le lit sans transcodage.

- **L'outil** : `seconv`, la ligne de commande de Subtitle Edit (licence MIT),
  proposé au lancement sous Windows et posé dans `bin\seconv\` (environ
  45 Mo à télécharger, chaque fichier vérifié par son empreinte). Sans lui,
  rien ne change : le PGS reste.
- **La qualité**, mesurée sur quatre films : de 0,3 à 0,4 % de caractères
  faux, neuf sous-titres sur dix exacts, de 5 à 40 secondes par film. Les
  fautes restantes portent surtout sur les panneaux en capitales.
- Le SRT **remplace** le PGS et en garde la langue, le nom et les drapeaux.
  Un fichier dont la vidéo convient et qui porte un tel PGS est remuxé.
- Si l'OCR échoue sur une piste, elle garde son PGS, le fichier sort quand
  même et le bilan du lot le signale (« ⚠ »).
- L'écran Pistes et l'assistant affichent « → SRT (OCR) », l'aperçu « OCR N ».

Un sous-titre WebVTT refait en sortie MKV garde aussi désormais son nom et
ses drapeaux.

## [v0.9.1.24] — 2026-11-07

### Nouveau jeu de profils livrés

Une installation neuve reçoit douze profils, tous construits sur la même
règle : le Dolby Vision part, le HDR reste ; sous-titres et audio filtrés
(français, anglais) ; audio converti seulement quand la chaîne de lecture ne
le lit pas ; une vidéo déjà bonne est seulement remuxée.

| Profil | Débit cible |
|---|---|
| `movie_4k_high` / `_std` / `_basic` | 4K à 12 000 / 8 000 / 5 000 kbps |
| `movie_1080p_high` / `_std` / `_basic` | 1080p à 8 000 / 5 000 / 3 500 kbps |
| `series_high` / `_std` / `_basic` | 1080p à 3 000 / 2 500 / 2 200 kbps |
| `anime` | 1080p à 2 000 kbps |
| `upscale_1080p` | agrandissement vers 1080p, 3 500 kbps |
| `video_basic_delete` | tout venant, supprime la source |

Une source plus petite que la cible prend le débit du niveau correspondant
(un 1080p sous `movie_4k_high` vise 8 000 kbps). Une installation existante
garde son `profiles.toml`.

## [v0.9.1.23] — 2026-11-06

### Le forfait 5.1 / 7.1 sort en E-AC3 sur un profil E-AC3

- Avec « → E-AC3 au débit de la source » (`audio_hd_codec = "eac3"`), les
  pistes multicanal converties au forfait — FLAC, PCM, Opus, ou TrueHD / DTS
  dont le débit est illisible — sortent désormais en E-AC3, et non plus en AC3.
- Corrige au passage un débit annoncé à tort : en AC3, un forfait 7.1 de 768k
  était ramené à 640k par l'encodeur sans que l'interface le dise.
- Le profil livré `cinema_4k_dv_quality_full` (en AC3) passe son forfait 7.1
  de 768 à 640 kbps, ce qu'il produisait déjà réellement.
- **Documentation corrigée** : l'E-AC3 « au débit de la source » est plafonné à
  1 024 kbps, pas 6 144. Un TrueHD à 3 500 kbps sort à 1 024 kbps ; le
  formulaire de profil et le guide disaient 3 500.

## [v0.9.1.22] — 2026-11-06

### Remux : la vidéo est bonne, une piste ne l'est pas (IE-175)

- **Nouvelle décision `→ remux`** : un fichier dont la vidéo n'a rien à
  réencoder, mais qui porte une piste audio retenue que le profil convertit
  (DTS, TrueHD, FLAC, PCM, Opus…) ou un PGS doublé par un SRT, n'est plus
  laissé en `← SKIP`. L'image est recopiée telle quelle, les pistes suivent la
  règle du profil ; la sortie s'appelle `<nom>.remux-iris.mkv` ou `.mp4`.
- Une piste écartée par la langue ne déclenche rien, ni un PGS seul de sa
  langue (sa conversion en SRT viendra avec IE-176).
- **`L`** propose « Remux : audio / sous-titres à convertir » pour ne voir
  que ces fichiers. Coché, un remux part en remux, sans réencoder l'image.

## [v0.9.1.21] — 2026-11-04

### Super-résolution : comparer une passe et deux passes avant de choisir (IE-172)

- **Dans l'aperçu, `K`** : un extrait de deux minutes du fichier, pris au
  quart du film. La même bande centrale de l'image y est montrée deux fois,
  une passe à gauche, deux passes à droite, encodée comme le fichier final
  (même encodeur, même débit) : si la compression efface l'écart, les deux
  passes ne valent pas leur coût.
- L'avancement s'affiche en bas de l'écran ; `K` à nouveau annule. Prêt,
  l'extrait s'ouvre dans mpv, chaque côté étiqueté. Compter 2 à 3 minutes sur
  une carte NVIDIA récente, 6 à 8 sur un iGPU Intel.
- La ligne ne change pas : on choisit ensuite avec `U`.

### Documentation de la super-résolution (IE-170)

Le README présente l'agrandissement (règle, deux passes, `K`), la marque
`upscaled` du nom de sortie et le shader parmi les outils optionnels ; le wiki
reprend les mesures de la note de conception (gain selon le facteur, pièges de
`libplacebo`, vitesse sur RTX et sur iGPU Intel).

## [v0.9.1.20] — 2026-11-04

### Super-résolution : réglable dans le profil et fichier par fichier (IE-169)

- **Dans le profil** : une section « Agrandissement » du formulaire —
  non, une passe, ou deux passes (lent, avec l'avertissement de coût) — et le
  débit 480p. La liste des profils a une colonne Agrandir (`↑`, `↑ ×2`).
- **Dans l'aperçu, `U`** : agrandir une ligne ou non, en une ou deux
  passes, quel que soit le profil. Si le fichier ne peut pas l'être (source
  HDR, outil ou Vulkan absent, source déjà au cadre 1080p), une notification
  dit pourquoi.
- **Ce qui se voit** : la colonne Résolution montre `720x400→1920x1066`, et la
  durée estimée tient compte de la super-résolution, plus lente que
  l'encodeur sur un iGPU (environ 5 h pour un film de 2 h en deux passes sur
  un Intel intégré).
- **Le nom le dit** : `Film.720p.BluRay` agrandi sort en
  `Film.1080p.upscaled.BluRay.hevc-iris.mp4`, pour que Radarr et Sonarr ne le
  prennent pas pour un vrai 1080p. Un nom sans marque de définition la reçoit
  à la fin.

Aucun profil livré n'active l'agrandissement.

## [v0.9.1.19] — 2026-11-04

### Super-résolution : l'encodeur agrandit (IE-168, deuxième étape)

Une décision « agrandir » est désormais appliquée à l'encodage. Aucun profil
livré ne l'active encore : la clé `upscale` se pose à la main dans
`profiles.toml` (le formulaire et le choix par fichier viendront avec
l'interface).

- **La chaîne.** Le ffmpeg à `libplacebo` agrandit sur la carte graphique
  (Vulkan) avec le shader ArtCNN C4F16, puis l'encodeur habituel prend le
  relais (NVENC, Quick Sync, AMF ou processeur). En **deux passes**
  (`upscale_passes = 2`), l'image est doublée deux fois puis réduite au
  cadre 1080p ; plus lent (environ 0,37× le temps réel sur un iGPU Intel),
  plus net sur un DVD.
- **Couleurs justes.** La colorimétrie de la source est déclarée à
  libplacebo ; sans elle, une source sans étiquette changeait légèrement de
  teinte et de luminosité. La sortie est en BT.709.
- **Pixels non carrés** (DVD anamorphique) : un seul rééchantillonnage, fait
  par libplacebo.
- **Le shader** (210 Ko, licence MIT) est proposé au lancement, seulement si
  un ffmpeg à `libplacebo` est présent. Il est posé dans `bin/shaders/`
  sans ses conditions `//!WHEN` : sinon il ne s'exécutait pas sous ×1,3, et
  un DVD PAL (×1,25) aurait été annoncé agrandi sans l'être.
- **Essai de Vulkan** au premier fichier à agrandir (environ 3 s, une fois
  par session). S'il échoue, ou si le shader manque, le fichier garde sa
  définition et la raison le dit.

Mesuré sur Cactus Jack (720×400 → 1920×1066, RTX A4500) : 10 s de film en
5,8 s en une passe, 13,6 s en deux passes.

## [v0.9.1.18] — 2026-11-04

### Super-résolution : la règle de décision (IE-167, première étape)

Première étape de l'agrandissement par super-résolution (note
`conception_upscaling_2026-11-03.md`). **Seule la décision existe** :
l'encodeur n'agrandit pas encore, et aucun profil livré ne l'active.

- **La règle.** Une source plus petite que le cadre 1080p va au plus haut
  palier (480p, 720p ou 1080p) qu'elle atteint sans dépasser ×2,7. Un DVD va
  donc directement en 1080p (×1,875 à ×2,67). Sous ×1,2, elle garde sa
  définition. Les mesures de la note (§ 10.14) ont décidé du plafond : à
  ×2,67, le gain sur un agrandissement classique est de 4 à 6 points de
  VMAF, contre 1 à 2 à ×1,5.
- **Le débit est celui du palier atteint**, quel que soit celui de la
  source ; HEVC en 1080p, H264 en dessous. Une nouvelle tranche 480p
  (`bitrate_480p_kbps`, 1 500 par défaut) sert aux sources de 240p.
- **Activation** par la clé de profil `upscale`, ou fichier par fichier
  (la touche du Dry run viendra avec l'interface). Deux passes possibles
  (`upscale_passes = 2`), toujours vers le cadre 1080p.
- **Pas de repli** : une source HDR, ou un poste sans ffmpeg à `libplacebo`,
  garde la décision habituelle, et la raison dit pourquoi elle n'est pas
  agrandie.
- La colonne Décision affiche `→ HEVC ↑1080p` (`×2` en deux passes).

Un profil sans la clé `upscale` décide exactement comme avant.

## [v0.9.1.17] — 2026-11-02

### La liste du lancement ne réclame plus un outil dont on n'a pas besoin

Avec un ffmpeg principal qui lit déjà les DVD et convertit le Dolby Vision
profil 5 (un build BtbN, par exemple), IRIS ne propose ni l'outil DVD ni
l'outil Dolby Vision, puisqu'il n'en a pas besoin. La liste des outils, au
lancement, les marquait pourtant « ✗ (optionnel) » à chaque démarrage, comme
s'il fallait les installer. Elle affiche désormais :

```
[✓] ffmpeg_dvd   — assuré par le ffmpeg principal
[✓] ffmpeg_dv    — assuré par le ffmpeg principal
```

## [v0.9.1.16] — 2026-11-02

### Tester la connexion d'un emplacement

Un mauvais mot de passe ne se découvrait qu'en ouvrant l'emplacement depuis
l'accueil. Le formulaire d'un emplacement a désormais un bouton **Tester la
connexion** (`Ctrl+T`) : il essaie le chemin avec le compte saisi, sans rien
enregistrer, dit si le partage se lit ou pourquoi il est refusé, puis referme
ce que l'essai a ouvert. Si Windows est déjà connecté à ce partage, l'essai le
dit : un autre compte ne s'essaie pas tant que cette connexion est ouverte.

Hors Windows, IRIS ne se connecte pas aux partages : le formulaire le dit
désormais (il faut monter le partage d'abord ; compte et mot de passe ne
servent pas).

Au passage : une cause de refus qui pose une question ne reçoit plus un point
de trop (« … Windows ?. »).

## [v0.9.1.15] — 2026-11-02

### Gérer les emplacements depuis l'accueil

Les emplacements de la v0.9.1.14 se déclaraient en éditant `config.toml`, et
leur compte avec `cmdkey`. `E`, sur la liste des volumes, ouvre désormais leur
gestion : `Inser` ajoute, `↵` modifie, `Ctrl+D` supprime.

Le formulaire demande le libellé, le chemin, le compte et son mot de passe. Le
mot de passe va au Gestionnaire d'identifiants Windows, jamais dans
`config.toml`. Comme Windows n'admet qu'un compte par serveur, le compte est
celui du serveur : le formulaire dit quels autres emplacements le partagent, et
le changer vaut pour tous. Laisser le mot de passe vide garde l'identité
enregistrée ; vider le compte la retire. Supprimer un emplacement laisse
l'identité du serveur dans Windows.

Au passage : un lecteur entier déclaré comme emplacement (`E:\`) gardait mal
sa barre finale à la relecture ; `E:` aurait désigné le dossier courant du
lecteur. La colonne Volume de l'accueil s'élargit : le chemin d'un partage y
était coupé.

## [v0.9.1.14] — 2026-11-02

### Emplacements : les partages réseau sur l'accueil

Un partage du NAS s'ouvrait par une lettre de lecteur réseau, montée à la main
avec le compte du NAS. L'accueil liste désormais, sous les lecteurs, des
**emplacements** nommés — « Films » pour `\\10.0.0.10\Films` — déclarés dans
`config.toml` :

```toml
[[emplacements]]
libelle = "Films"
chemin  = '\\10.0.0.10\Films'
```

On les ouvre et on y navigue comme dans un lecteur ; le fil d'Ariane montre
« Films › Saison 1 ». IRIS s'y connecte à l'ouverture, avec le compte enregistré
pour ce serveur dans le Gestionnaire d'identifiants Windows (`cmdkey /add:10.0.0.10
/user:nas\utilisateur /pass`) : aucun mot de passe dans `config.toml`. Les
connexions qu'il a ouvertes se coupent à sa sortie ; un lecteur réseau existant
n'est pas touché. Un refus (mot de passe, serveur éteint, serveur déjà connecté
sous un autre compte) s'affiche avec sa cause.

Windows n'admet qu'un compte par serveur : deux partages du même NAS partagent
le leur. Un écran pour gérer les emplacements sans éditer le fichier suivra.

## [v0.9.1.13] — 2026-11-02

### Une piste FLAC ou PCM est recopiée avec `preserve_hd_audio`

Un concert en FLAC 5.1, avec un profil réglé pour garder l'audio sans perte
(`preserve_hd_audio = true`), ressortait en AC3 640 kb/s. Seuls TrueHD, MLP et
DTS-HD MA comptaient comme sans perte ; le FLAC et le PCM, ni sans perte ni
« compatibles », étaient transcodés quoi qu'il arrive.

Ils sont désormais sans perte : avec `preserve_hd_audio`, la piste est recopiée
telle quelle et la sortie passe en MKV, y compris pour une piste greffée. Sans
ce réglage, rien ne change : ils suivent le forfait par canaux.

## [v0.9.1.12] — 2026-11-01

### Un Dolby Vision profil 5 converti ne sort plus vert

*Smile 2* (WEB, Dolby Vision 4K) converti en HDR10 1080p sortait vert et
violet. Sa source est en **profil 5** : l'image y est stockée dans un espace
de couleur propre à Dolby (IPT), que seules les métadonnées Dolby Vision
remettent en couleurs normales. IRIS la réencodait comme du HDR10 ordinaire,
sans conversion et sans balise de couleur. Le mode SDR avait le même défaut.

La conversion d'un profil 5, en HDR10 comme en SDR, passe maintenant par le
filtre `libplacebo` de ffmpeg (Vulkan), qui applique ces métadonnées. Le
ffmpeg principal (gyan.dev « essentials ») ne l'a pas : un second ffmpeg, le
build BtbN, est proposé au lancement et installé dans `bin\dv\`. Il n'est
pas proposé si le ffmpeg principal a déjà le filtre. Sans lui, un profil 5 à
convertir est marqué `SKIP`, avec la raison, au lieu de sortir faux.

Vérifié sur *Smile 2* : HDR10 en 10 bits balisé BT.2020/PQ, SDR en BT.709,
couleurs justes dans les deux cas (NVENC).

## [v0.9.1.11] — 2026-11-01

### Un AVI sans étiquette de codec ne fait plus échouer l'encodage

Un AVI échouait sur « Conversion failed! » sans qu'aucune image ne soit
encodée. Malgré « XVID » dans son nom, le fichier contient du HEVC, mais
l'AVI ne le déclare pas (fourcc vide) : ffmpeg le prenait pour de l'image brute
non compressée et ne savait rien en tirer.

IRIS lit maintenant le début du flux pour reconnaître le HEVC ou le H.264, et
indique le bon décodeur à ffmpeg. Le fichier s'encode, et la colonne codec
affiche `hevc` au lieu de `rawvideo`.

## [v0.9.1.10] — 2026-11-01

### Les sous-titres WebVTT muxés par mkvmerge ne font plus échouer l'encodage

La cérémonie de clôture des JO 2024 (MKV, 4 h 10) échouait avant même
l'encodage sur « sous-titres : préparation échouée ». Sa piste française est
un WebVTT que mkvmerge range sous le code `S_TEXT/WEBVTT`, que ffmpeg ne
connaît pas : il ne peut ni la convertir ni la recopier, en MP4 comme en MKV.

IRIS reconnaît maintenant cette piste au scan et en reconstruit le SRT à
partir de ses répliques, que ffprobe sait lire (texte, début, durée) : 3663
répliques en 5 secondes sur ce fichier. Les balises de couleur WebVTT sont
retirées ; italique, gras et souligné sont gardés.

### La cause d'un échec se lit en entier

La colonne « État » coupait la cause à soixante caractères, et le détail
n'était affiché nulle part. En fin de lot, le bilan donne maintenant la
cause complète des fichiers en échec, et chacune est écrite dans le journal
(`%USERPROFILE%\.iris_encode\iris_encode.log`).

## [v0.9.1.9] — 2026-11-01

### Cartes AMD Radeon (AMF), en expérimental

Sans carte NVIDIA, IRIS essaie maintenant l'encodeur AMD au lancement, avant
Intel Quick Sync, et le retient s'il s'ouvre. Sur un PC avec un processeur
Intel et une Radeon, c'est la Radeon qui encode.

Cette prise en charge a été écrite sans matériel AMD : les commandes ont été
validées par ffmpeg, mais aucun encodage n'a encore tourné sur une Radeon.
Une notification le rappelle au lancement. Ni la tenue du débit ni les
métadonnées HDR10 ne sont vérifiées.

Remplacer seulement le nom de l'encodeur n'aurait pas suffi : AMF refuse le
preset des profils (`-preset medium`) et le format 10 bits `yuv420p10le`. Le
preset devient `-quality speed`, `balanced` ou `quality`, le 10 bits passe en
`p010le`, le débit en `-rc vbr_peak`. Seul l'encodage se fait sur la carte :
lecture et mise à l'échelle restent au processeur. Un AV1 refusé (Radeon
antérieure aux RX 7000) est annoncé avec un message propre à AMD.

## [v0.9.1.8] — 2026-11-01

### Une colonne « Durée » entre « Profil » et « Taille »

L'écran d'encodage montre la durée de chaque fichier source (`2:41:07`), à
côté de son profil.

## [v0.9.1.7] — 2026-11-01

### Le remux en MP4 montre où il en est

Le retrait du Dolby Vision vers un MP4, et le passage en MP4 d'un réencodage
qui garde le Dolby Vision, laissaient la barre vide d'un bout à l'autre :
ffmpeg n'y disait pas où il en était. Ils la font avancer désormais.

À la fin d'un MP4, ffmpeg réécrit tout le fichier pour en mettre l'index en
tête, sans rien dire. Sur un partage réseau, un film de 5 Go restait ainsi
un quart d'heure figé, comme bloqué (constaté le 2026-11-01, 5 Mo/s). La
ligne d'avancement affiche maintenant cette finalisation :
`Finalisation du MP4 (index placé en tête) : 1.3 Go / 5.5 Go réécrits ·
5 Mo/s · encore 14:20 environ`. Elle vaut pour toutes les sorties MP4,
réencodages compris.

Un remux très rapide (plus de 1000x, sur disque local) rendait sa vitesse en
notation scientifique, que l'écran ne lisait pas : sa dernière progression se
perdait.

## [v0.9.1.6] — 2026-10-29

### « Read » aussi en français

La colonne de l'écran d'encodage qui dit où la vidéo est décodée s'appelle
désormais « Read » en français aussi, au lieu de « Lect. ».

## [v0.9.1.5] — 2026-10-29

### La relance couvre aussi le réencodage Dolby Vision

Le réencodage qui garde le Dolby Vision encode la vidéo dans une passe à
part, elle aussi tenue sur la carte NVIDIA. Sur un film fait de deux
encodages collés, elle s'arrêtait au raccord comme l'encodage normal
(mesuré sur une mire HEVC 10 bits collée) : le fichier échouait, source
conservée. Cette passe est désormais relancée une fois avec les images au
processeur, à la même étape ; les colonnes passent à `GPU CPU GPU`.

Quick Sync n'a pas ce défaut : le fichier signalé en v0.9.1.2 passe sur la
puce Intel sans relance (constaté sur l'i5-1135G7).

## [v0.9.1.4] — 2026-10-29

### Une colonne « Filt. » entre « Lect. » et « Enc. »

L'écran d'encodage montre aussi où les images sont traitées entre le
décodage et l'encodage (mise à l'échelle, conversion de format) : `GPU` quand
elles restent sur la carte, `CPU` quand elles passent par le processeur.
Un fichier relancé hors de la carte (v0.9.1.2) se voit désormais dans le
tableau : `GPU GPU GPU` devient `GPU CPU GPU`. En anglais : **Filt.**

## [v0.9.1.3] — 2026-10-29

### L'écran d'encodage dit où passe la vidéo

Deux colonnes, entre « Action » et « État » : **Lect.** (où la vidéo est
décodée) et **Enc.** (où elle est encodée), `GPU` ou `CPU`, `—` quand elle est
seulement recopiée. Elles sont prévues dès la mise en file et prennent, au
démarrage du fichier, la chaîne réellement lancée. En anglais : **Read** et
**Enc.**

## [v0.9.1.2] — 2026-10-29

### Un fichier collé ne fait plus échouer l'encodage sur la carte

Un fichier fait de deux encodages mis bout à bout échouait au raccord avec
une carte NVIDIA : le second segment annonce ses couleurs (`bt709`), le
premier non, et ffmpeg ne sait pas reconstruire sa chaîne de filtres quand
les images restent sur la carte (« Error reinitializing filters! »). Le
fichier se décode pourtant sans erreur. Signalé sur un H264 1080p de
25 min, arrêté à 52 s.

IRIS reconnaît désormais cet échec et relance aussitôt le fichier par le
chemin classique, filtres au processeur, en l'annonçant sur la ligne ffmpeg.
Le fichier signalé passe en 90 s. Les autres fichiers gardent l'encodage
tout sur la carte. `-reinit_filter 0` et `setparams`, essayés, n'y font
rien. Même défaut supposé avec Quick Sync (`vpp_qsv`), non vérifié.

## [v0.9.1.1] — 2026-10-29

### README : le gain de vitesse dépend du preset

Les temps de la section « Accélération matérielle » sont mesurés au preset
`medium`. Le README précise désormais que le gain se réduit quand
l'encodeur est le facteur limitant : en `slow` et en 4K (profil
`cinema_4k_hdr_basic`), un réencodage Dolby Vision → HDR10 prend 38 s pour
60 s de film sur une RTX A4500, sur la carte comme avec l'ancien chemin.

## [v0.9.1.0] — 2026-10-28

### Encodage matériel nettement plus rapide

Avec une carte NVIDIA ou Intel Quick Sync, toute la chaîne vidéo reste
désormais sur la puce graphique quand le fichier s'y prête : décodage, mise
à l'échelle, encodage, et la passe vidéo du réencodage Dolby Vision.
Jusqu'ici, chaque image faisait l'aller-retour vers le processeur, au point que le
décodage matériel ne faisait souvent rien gagner. Mesuré sur 60 s de film :

| Matériel | Travail | Avant | Maintenant |
|---|---|---|---|
| NVIDIA RTX A4500 | 4K HDR10 → 1080p | 28 s | **5,6 s** (× 5) |
| NVIDIA RTX A4500 | H264 1080p → 720p | 6,1 s | **3,1 s** (× 2) |
| NVIDIA RTX A4500 | Réencodage Dolby Vision 4K, passe vidéo | 21 s | **13,5 s** (× 1,6) |
| Intel i5-1135G7 | 4K HDR10 → 1080p | 60 s | **18 s** (× 3,3) |
| Intel i5-1135G7 | Réencodage Dolby Vision 4K, passe vidéo | 51 s | **38 s** (× 1,3) |

Les fichiers produits ont les mêmes dimensions, les mêmes pixels carrés, les
mêmes métadonnées HDR10 et le même nombre d'images qu'avant. Le détail est
dans les sections v0.9.0.11 à v0.9.0.14 ci-dessous ; le README le résume
(« Accélération matérielle »).

## [v0.9.0.14] — 2026-10-28

### Intel : le réencodage Dolby Vision passe sur la puce

La passe vidéo du réencodage Dolby Vision décodait la source au processeur
avant de l'envoyer à Quick Sync. Elle reste désormais sur la puce, comme sur
NVIDIA depuis v0.9.0.13. Mesuré sur un i5-1135G7, 60 s de 4K DV 8.1 :
**38 s** au lieu de 51, même nombre d'images, HDR10 et écran de mastering
conservés. Le flux n'est pas identique bit à bit à celui d'avant (62,5 dB de
PSNR, différence invisible). Il faut une puce qui encode le HEVC en 10 bits.

## [v0.9.0.13] — 2026-10-28

### NVIDIA : le réencodage Dolby Vision reste sur la carte

Pour garder le Dolby Vision en réencodant, IRIS encode la vidéo seule, puis y
réinjecte les métadonnées DV. Dans cette passe, chaque image décodée par la
carte redescendait au processeur pour un simple changement de format, puis
remontait : sur une RTX A4500, 60 s de 4K DV 8.1 prenaient 21 s, plus que
tout au processeur (18 s). Les images restent maintenant sur la carte :
**13,5 s**, et le flux produit est identique bit à bit à celui d'avant.

### NVIDIA : le H264 en plage pleine passe aussi sur la carte

v0.9.0.12 laissait au processeur le H264 en plage pleine (`yuvj420p`), faute
d'avoir vérifié son traitement. Mesuré sur une mire noire et blanche : la
carte garde les valeurs de 0 à 255 et étiquette le flux en plage pleine,
exactement comme le chemin processeur. Ce H264 rejoint le chemin sur la
carte.

## [v0.9.0.12] — 2026-10-28

### NVIDIA : tout l'encodage sur la carte, cinq fois plus vite

Avec une carte NVIDIA, la carte décodait la source et l'encodait, mais
chaque image redescendait au processeur pour être réduite, puis remontait.
Mesuré sur une RTX A4500, 60 s de film 4K HDR10 ramenées en 1080p : 28 s,
pas mieux qu'en décodant au processeur. Décoder, réduire (`scale_cuda`) et
encoder sans quitter la carte : **5,6 s**. En H264 1080p ramené en 720p :
3,1 s au lieu de 6,1. Dimensions, pixels carrés, HDR10, écran de mastering
et nombre d'images sont identiques à ceux du chemin précédent.

C'est la chaîne qu'Intel a reçue en v0.9.0.11, pour les mêmes fichiers :
changer la taille ou non, en SDR comme en HDR10, depuis du HEVC ou du VP9 en
8 ou 10 bits, ou du H264 8 bits. L'AV1 n'y passe que sur une carte qui
encode l'AV1 (RTX 40 et après). Il faut une carte qui encode le HEVC en 10
bits (GTX 10 et après) ; une carte plus ancienne garde le chemin précédent,
comme la conversion en SDR, le désentrelacement, les pixels non carrés, les
dimensions impaires, le Dolby Vision, le H264 10 bits ou en plage pleine, et
toute source au format inconnu.

## [v0.9.0.11] — 2026-10-28

### Intel : tout l'encodage sur la puce, trois fois plus vite

Avec Quick Sync, la puce Intel encodait, mais le processeur décodait la source
et la réduisait. Mesuré sur un i5-1135G7, 60 s de film 4K HDR10 ramenées en
1080p : 60 s de travail. Décoder sur la puce sans plus (`d3d11va`) ralentit
(76 s) : chaque image fait l'aller-retour vers le processeur pour être
réduite. Décoder, réduire (`vpp_qsv`) et encoder sans quitter la puce :
**18 s**, HDR10 et écran de mastering conservés, image vérifiée à l'œil.

IRIS prend désormais ce chemin pour le cas courant : changer la taille ou non,
en SDR comme en HDR10, depuis du HEVC, du H264 8 bits, du VP9 ou de l'AV1 en
4:2:0. Restent au processeur, comme avant : la conversion en SDR, le
désentrelacement, les pixels non carrés, les dimensions impaires, le Dolby
Vision, le H264 10 bits et toute source au format inconnu. Les dimensions de
sortie sont celles du chemin processeur (même arrondi que `scale`, comparé
sur 70 tailles), et les pixels restent carrés (`-aspect`).

L'analyse relève désormais le format de pixels de la source (`pix_fmt`).

## [v0.9.0.10] — 2026-10-28

### La pause se voit

`P` suspendait l'encodage sans que rien ne change à l'écran : une pause
ressemblait à un encodage figé. Désormais, la ligne du fichier affiche
« ⏸ en pause » suivi de son avancement, la barre d'état de l'écran
« En pause — P pour reprendre », et le bandeau de l'en-tête « Encodages en
pause » quand on est revenu à l'accueil. Si le système refuse de suspendre
ou de relancer ffmpeg, un message le dit, au lieu d'afficher un état faux.

### L'AV1 refusé sur Intel parle d'Intel

Sur une puce Intel sans encodage AV1 (Tiger Lake et avant), le refus de
l'AV1 expliquait qu'il fallait une RTX 40 pour NVENC. Il dit maintenant que
l'AV1 par Quick Sync demande une carte Intel Arc ou un processeur Meteor Lake
ou plus récent. Constaté sur un i5-1135G7 : `av1_qsv` refusé en 8 et en
10 bits (« Current codec type is unsupported »).

## [v0.9.0.9] — 2026-10-28

### Intel Quick Sync sans carte NVIDIA

Sur un poste Windows sans NVIDIA, IRIS encodait tout au processeur, même quand
la puce Intel sait encoder le HEVC en 8 et 10 bits (essai sur un i5-1135G7).
Au lancement, il essaie désormais d'ouvrir `hevc_qsv` ; s'il s'ouvre, le profil
devient `hevc_qsv` / `h264_qsv` / `av1_qsv`. Comme pour NVENC, le HEVC et l'AV1
sont sondés une seconde fois en 10 bits, et un encodeur refusé (l'AV1 avant
Arc ou Meteor Lake) est annoncé indisponible dans le choix du codec.

Le décodage reste au processeur. La marge de débit est celle de NVENC
(`-maxrate` à 1,5 × la cible, qui donne du VBR chez QSV), non mesurée sur puce
Intel. La passe vidéo du réencodage Dolby Vision sort en `p010le`.

## [v0.9.0.8] — 2026-10-25

### Le filtre de l'accueil prend les codecs

`L` proposait seulement les types d'image (Dolby Vision, HDR, SDR). Il propose
désormais aussi les codecs vidéo présents dans le dossier, avec leur nombre
(« Codec : h264 (12) »). Le filtre retient un seul choix à la fois, type
d'image ou codec ; `Z` (masquer les SKIP) s'y ajoute comme avant, et une ligne
cochée reste visible. La fenêtre du choix s'intitule « Filtre ».

## [v0.9.0.7] — 2026-10-25

### L'accueil se trie

L'accueil listait les fichiers par nom seulement : retrouver les plus gros, ou
ceux qui gagneront le plus à l'encodage, demandait de lire toute la liste.

`O` (Trier) propose Fichier, Taille, Résol., Durée, Débit, Codec et Estim. Les
grandeurs se trient de la plus grande à la plus petite, le nom et le codec de
A à Z, l'estimation de la plus forte réduction de taille à la plus faible.
Rechoisir le tri en place en inverse le sens. Une valeur inconnue (un `SKIP`
n'a pas d'estimation) reste en fin de liste ; les dossiers restent en tête. Le
tri tient pour la session, comme le filtre `L`, et la barre d'état le nomme
(`Tri : Taille ▼`). Les fichiers cochés partent toujours dans l'ordre
alphabétique.

`O` a désormais deux sens, sur deux écrans sans lien : Trier sur l'accueil,
OpenSubtitles dans le choix du donneur. `S` restait réservée à « Passer le
fichier ».

## [v0.9.0.6] — 2026-10-21

### L'assistant laisse vérifier une mesure

Une mesure refusée à l'étape 3 laissait le décalage à zéro avec « à vérifier
avant de lancer », sans aucun moyen de le faire depuis l'assistant : il fallait
le quitter pour le parcours libre et tout remesurer. Une mesure acceptée mais
incertaine (« à vérifier » dans le recalage) était, elle, appliquée sans un mot.

`R` ouvre désormais l'écran de recalage sur les pistes ajoutées, la dernière
mesure déjà chargée : le curseur est sur la piste concernée, le compte rendu
affiché, et `F` (forcer le candidat), `G`/`P` (plages), `R` (point de repère),
`V`/`K` (écoute) et `+`/`-` sont disponibles sans remesurer. Les deux cas
ajoutent « `R` pour vérifier » à la note de l'étape. Ajouter une piste et lancer
restent à l'assistant : `F1`, `F2`, `F3` et `F9` ne sont pas proposés dans ce
recalage. `⌫` ramène à l'assistant.

## [v0.9.0.5] — 2026-10-20

### Un `.ts` dont l'audio a un trou s'encode

Trois enregistrements IPTV (`.TS`, H.264 720p, AAC) échouaient à quelques
secondes de la fin : « Error parsing ADTS frame header! », puis « Conversion
failed! ». Chacun porte un paquet audio tronqué — un paquet TS perdu à la
réception, que le démuxeur marque corrompu. L'AAC recopiée en MP4 passe par le
filtre `aac_adtstoasc`, qui refuse ce paquet et arrête tout l'encodage.

Une source MPEG (`.ts .m2ts .mts .mpg .mpeg .vob`) est désormais lue avec
`-fflags +discardcorrupt`, dans l'encodage comme dans la passe audio séparée :
ffmpeg écarte les paquets qu'il a lui-même marqués corrompus, déjà illisibles,
et continue. Les trois épisodes sortent entiers, audio comprise. Mesuré sur un
`.ts` de synthèse (ffmpeg n8.1.3, recopie en MP4) : sur 143 paquets audio
retirés un à un, 136 faisaient échouer la sortie ; avec l'option, aucun.

## [v0.9.0.4] — 2026-10-20

### « F11 Plein écran » dans l'en-tête

Windows Terminal bascule le plein écran par `F11`, mais rien ne le disait.
L'en-tête l'annonce désormais en haut à droite, à côté de « H Aide » :
« F11 Plein écran · H Aide · 00:12:34 ». Le rappel n'apparaît que sous
Windows Terminal (`WT_SESSION`) : c'est lui qui capte la touche, et ailleurs
elle ne ferait rien.

## [v0.9.0.3] — 2026-10-19

### Accueil : le dossier s'ouvre tout de suite

Entrer dans un dossier de nombreux fichiers laissait l'ancien affiché, sans
retour, de longues secondes : la table n'était remplie qu'une fois le dernier
fichier analysé par ffprobe. Le dossier quitté disparaît désormais à `↵`, une
jauge s'affiche, et le nouveau se montre dès son listage — sous-dossiers, puis
chaque fichier par son nom, en attente (`…` dans la colonne Décision). Les
lignes se remplissent au fil de l'analyse, relevées toutes les 0,25 s ; on
parcourt la liste pendant ce temps, et la vue finale garde le curseur où on
l'a laissé. Une ligne en attente ne se coche pas encore.

Le listage passe par `os.scandir` : sous Windows le type de chaque entrée
vient avec la liste, là où `is_dir` relisait chaque entrée — un aller-retour
réseau par fichier sur un partage.

## [v0.9.0.2] — 2026-10-18

### File d'encodage : profil et taille prévue

La liste des fichiers de la file affiche deux colonnes de plus, après le nom :
le **profil** avec lequel chaque fichier a été confié, et sa **taille source →
taille estimée** avec l'écart en pourcentage (« 4.2 GB → 2.1 GB (-50%) »),
teintée en vert quand la sortie maigrit, en orange quand elle grossit — la
même estimation que la colonne « Estim. » de l'accueil.

## [v0.9.0.1] — 2026-10-09

### Profils livrés

Les profils proposés à une installation neuve reprennent la bibliothèque de
l'auteur : un profil de plus, **`movie_basic_delete`** (comme `movie_basic`,
en supprimant la source), et `series_basic` en preset `fast`. Une
installation existante garde ses propres profils : une mise à jour ne touche
jamais `profiles.toml`.

## [v0.9.0.0] — 2026-10-09

### IRIS ENCODE 0.9.0

La version qui clôt la feuille de route 0.9.0 : une application **en anglais
et en français**, qui lit **Blu-ray, DVD et enregistrements TNT**, et qui sort
d'une **revue de code complète** (112 constats, tous traités).

Depuis la v0.8.9.96, dernière publiée :

- **Fichiers et réglages** : la décision de l'accueil ne se perd plus au rescan,
  un réglage illisible n'est jamais réécrit, le nom de sortie ne se fige qu'au
  lancement.
- **Pistes greffées** : texte en cp1252, `mov_text`, WebVTT, polices, drapeaux et
  langues ; l'audio greffée suit la règle audio du profil.
- **Dolby Vision** : un seul effacement de source, greffes et MP4 sur tous les
  chemins, dovi_tool arrêtable, pistes vides détectées.
- **Disques** : titres de Blu-ray et de DVD assemblés et vérifiés, LPCM, VTS à
  plusieurs titres, lectures mémorisées.
- **Audio et vidéo** : DTS:X IMAX gardé sans perte, pixels carrés, forçage d'un
  scope, débit inconnu, pas de H264 en HDR.
- **Arrêts** : `S` et `X` confirmés, pause, sorties ; plus d'exception qui ferme
  l'application.
- **Outils et lanceurs** : téléchargements vérifiés par empreinte, installation
  tout ou rien, dépendances bornées, dossiers aux noms à `!`, apostrophe ou `;`.
- **Services en ligne** : OMDb en HTTPS, fiches des séries, titres à année.
- **Affichage** : cause d'échec à chaque étape, progression des passes audio,
  fichiers illisibles listés, lecteurs réseau qui gardent leur lettre, guide
  intégré exact, journal en anglais et en UTF-8.

Le détail de chaque version suit. Reportés après la 0.9.0 : les vérifications
sur le téléviseur (débit « Auto », Dolby Vision profils 5 et 7, réencodage DV
sur un film entier, lecture directe d'un DVD converti) et la traduction
participative (Weblate).

**À faire après la mise à jour** : recompiler `IRIS_Encode.exe`
(`launcher\build.bat`) — le lanceur a changé.

## [v0.8.9.121] — 2026-10-09

### Code mort, et un argument qui sert enfin (IE-137)

Revue IE-114, constats CR-08, 13, 33, 46, 66, 69, 73. IE-137 est close : les
quinze entrées de la revue sont faites.

- **`launch.bat D:\Films` ouvre ce dossier.** Le chemin donné au lancement
  était vérifié, puis l'accueil partait quand même de la liste des volumes.
  Sans argument, rien ne change.
- Retirés, faute d'appelant : l'ancien enrichissement Dolby Vision au scan
  (remplacé par ffprobe depuis la v0.8.1.19) et ses fonctions, une analyse de
  dossier que plus rien n'appelait, quelques propriétés et fonctions de
  profils. La spécification ne décrit plus de fonction absente.
- L'extraction d'un titre de DVD n'a plus de repli sur un ffmpeg quelconque
  du système, qui ne savait pas lire un DVD.

## [v0.8.9.120] — 2026-10-09

### Libellés (IE-135, 3/3)

Revue IE-114, constats CR-79, 83, 97, 99. IE-135 est close.

- **Écran des pistes, sous-titres.** « défaut » marquait toujours la première
  piste ; il marque celle que la source déclare par défaut, que la sortie
  garde. La cible annonçait « copie MP4 » même pour une sortie MKV : elle dit
  le vrai conteneur.
- **Identifiant d'un profil.** Le formulaire acceptait des lettres accentuées
  que son propre message disait refuser (« Série_été ») ; il les refuse, et le
  message dit exactement ce qui est permis.
- **Interface en anglais** : la colonne SDH d'OpenSubtitles affichait « oui ».
  Les en-têtes « ETA », « DV » et « Release » passent par le catalogue de
  traduction (le français garde « ETA »).

## [v0.8.9.119] — 2026-10-09

### L'accueil et la navigation (IE-135, 2/3)

Revue IE-114, constats CR-68, 75, 78, 80, 102.

- **Un fichier illisible ne disparaît plus.** Un `.mkv` tronqué ou abîmé
  manquait à la liste sans un mot ; un dossier où tout échouait se disait
  « vide ». Il apparaît grisé, avec la cause, et la barre d'état les compte.
- **Les lecteurs réseau gardent leur lettre.** Entrer dans `Z:\Films`
  affichait le chemin réseau complet (`\\nas\media\Films`), et `⌫` remontait
  aux volumes au lieu de `Z:\`. La lettre reste.
- **L'accueil ne se fige plus** sur un NAS en veille : l'espace des volumes
  se mesure en arrière-plan.
- **`PgUp` / `PgDn` sautaient deux pages** dans l'écran des pistes et le
  recalage. Une seule.
- **Le guide intégré (`H`) dit vrai** : les profils livrés se suppriment
  (seul le dernier est protégé), `A` ne coche pas les sorties déjà produites,
  `R` part du dossier sous le curseur — et sur un fichier, il le dit
  maintenant —, `Ctrl+Home` ne demande confirmation que pour les pistes et le
  recalage.

## [v0.8.9.118] — 2026-10-09

### La file d'encodage (IE-135, 1/3)

Revue IE-114, constats CR-21, 53, 59, 62, 72, et deux arbitrages de la revue.

- **`S` demande confirmation**, comme `X` : une frappe abandonnait des heures
  d'encodage. Si le fichier se termine pendant la question, la réponse ne
  touche pas au suivant.
- **Un échec dit pourquoi, à chaque étape.** Hors de l'encodage principal —
  préparation de l'audio, sous-titres, étapes Dolby Vision, titre de DVD — un
  disque plein ne donnait que « code 1 ». La cause est nommée, comme pour
  l'encodage. Le réencodage Dolby Vision refuse une carte inutilisable avant de
  lire tout le film.
- **Les passes audio avancent.** La barre restait indéterminée pendant le
  transcodage d'une piste de trois heures ; elle progresse.
- **« 4200% »** pendant l'assemblage d'un titre de Blu-ray ou un mux préalable :
  la ligne affiche le vrai pourcentage, et la barre globale ne saute plus à 100 %.
- **Le journal** (`~/.iris_encode/iris_encode.log`) est entièrement en anglais
  et en UTF-8 : une ligne citant un nom japonais ou cyrillique n'est plus
  perdue. Le motif visible dans `powercfg /requests` passe en anglais.

## [v0.8.9.117] — 2026-10-09

### Fiches IMDB et AlloCiné (IE-133)

Revue IE-114, constats CR-47, 48, 49, 101. IE-133 est close.

- **Les séries ont de nouveau leur fiche IMDB avec une clé OMDb.** La
  recherche ne demandait que des films : dès qu'une clé était saisie, la fiche
  d'un épisode échouait (« Movie not found! »), alors qu'elle s'affichait sans
  clé. Les séries sont trouvées, et un titre qu'OMDb ignore est cherché dans
  les suggestions IMDB.
- **La clé OMDb ne circule plus en clair** : OMDb est interrogé en HTTPS,
  comme les autres services.
- **Les titres qui portent une année.** *2001 : l'odyssée de l'espace*
  (`2001.A.Space.Odyssey.1968`) et *1917* (`1917.2019`) étaient cherchés sous
  un titre vide ; *Blade Runner 2049* sous l'année 2049. Ils le sont sous leur
  vrai titre et leur vraie année — pour la fiche comme pour la recherche
  OpenSubtitles par nom.
- **Les crochets d'un nom de fichier** (`[Final Cut]`) disparaissaient de
  l'en-tête de la fiche. Ils s'affichent.
- Le mot de passe OpenSubtitles reste enregistré en clair dans `config.toml` :
  c'est un choix, désormais écrit dans la spécification.

## [v0.8.9.116] — 2026-10-09

### Lanceurs : dernières corrections (IE-132, 3/3)

Revue IE-114, constats CR-105, 106, et un défaut trouvé pendant les essais.
IE-132 est close.

- **`IRIS_Encode.exe` sur un poste réglé strictement.** Avec la variable
  `NoDefaultCurrentDirectoryInExePath` (que posent certains postes
  verrouillés), le lanceur ne trouvait pas `launch.bat` à côté de lui. Il
  l'appelle maintenant par son chemin. À recompiler avec `launcher\build.bat`.
- **Mise à jour : les fichiers personnels protégés quelle que soit la casse.**
  Une archive contenant `Config.toml` aurait écrasé `config.toml`, Windows ne
  distinguant pas les deux. Elle est refusée, comme `config.toml`.
- **Linux et macOS : la bannière dit « .venv local »** quand c'est le cas ; elle
  annonçait « system » pour le Python de l'environnement isolé.

## [v0.8.9.115] — 2026-10-09

### Lanceurs : les dossiers aux noms ordinaires, et des dépendances éprouvées (IE-132, 2/3)

Revue IE-114, constats CR-107 à CR-112. Essayés pour de vrai sous Windows,
ancien et nouveau lanceur côte à côte.

- **Un `!` dans le nom du dossier.** Dans `D:\Test!x\IRIS`, le lanceur ne
  trouvait pas son environnement et démarrait le `main.py` du dossier
  courant — n'importe lequel. Il trouve maintenant le sien.
- **Une apostrophe** (`D:\Vidéos d'été\IRIS`) faisait perdre la version du
  bandeau, et échouer la création du raccourci sur le Bureau
  (`launcher\build.bat`). Les deux marchent.
- **Un `;` dans le nom du dossier** (`A;B`) : `IRIS_Encode.exe` ouvrait
  Windows Terminal sans démarrer l'application. Corrigé — à recompiler avec
  `launcher\build.bat`.
- **Des versions de dépendances éprouvées.** `requirements.txt` ne donnait que
  des minimums trop bas : un Python du système avec un vieux Textual était
  accepté, et une installation neuve pouvait recevoir une version majeure que
  l'application n'a jamais vue. Chaque dépendance a désormais un minimum réel
  et un maximum (la version majeure suivante), contrôlés à chaque lancement ;
  un environnement hors bornes est remis à niveau.
- **Démarrage plus rapide.** Le lanceur effaçait à chaque lancement les fichiers
  compilés de toutes les bibliothèques, qui se recompilaient aussitôt —
  sensible sur une clé USB. Il ne le fait plus.

## [v0.8.9.114] — 2026-10-09

### Installation des outils : vérifiée, et jamais à moitié (IE-132, 1/3)

Revue IE-114, constats CR-38, 39, 40, 41.

- **dovi_tool, mkvmerge, mpv s'installent encore au second lancement.** Dès
  que la vérification des mises à jour avait écrit son cache, accepter l'un
  de ces outils échouait sur « URL not found in the sources » : l'installation
  lisait ce cache au lieu de ses sources. Elle ne lit plus que ses sources.
- **Chaque téléchargement est vérifié.** L'empreinte SHA256 n'était contrôlée
  que pour mpv et mkvmerge ; ffmpeg, dovi_tool et l'outil DVD passaient sans.
  Elle est lue là où l'amont la publie (fichier `.sha256` de gyan.dev,
  empreinte des releases GitHub, liste de MKVToolNix), et un téléchargement
  sans empreinte est refusé.
- **Une mise à jour ratée garde vraiment l'ancienne version.** Un disque plein
  ou un antivirus pendant l'écriture pouvait laisser un `ffmpeg.exe` neuf ou
  tronqué à côté de l'ancien `ffprobe.exe`. Les outils sont écrits à côté,
  puis remplacés tous ensemble ; en cas d'échec, rien ne change.
- **Linux : dovi_tool n'est plus une archive renommée.** Le `.tar.gz` publié
  pour Linux était écrit tel quel comme exécutable, avec « Installed ». Il est
  extrait ; la source épinglée passe en 2.3.3, comme celle de Windows.

## [v0.8.9.113] — 2026-10-09

### Vidéo et encodeurs : DVD lisibles en direct, pas de H264 en HDR (IE-130)

Revue IE-114, constats CR-14, 16, 17, 19, 22, 42, et une question de la revue
tranchée. IE-130 est close.

- **DVD, TNT SD : pixels carrés.** Une vidéo anamorphique (un DVD 16:9 est
  un 720×480 aux pixels étirés) gardait sa forme de pixels, et Jellyfin la
  transcodait. Elle sort en pixels carrés, au même rapport d'image.
- **Pas de H264 en HDR.** Choisir H264 pour une source HDR donnait une image
  en bandes dans les dégradés. La sortie est maintenant convertie en SDR, et
  l'écran le dit au moment du choix ; HEVC garde le HDR.
- **Forcer un film au format scope** (1920×800) le réencodait en H264 au même
  débit, donc en moins bonne qualité : il part en HEVC, comme la décision
  automatique. Une source HDR forcée reste en HEVC.
- **AV1 affiché « → H264 »** dans l'accueil, l'aperçu, l'assistant et la file :
  chaque codec s'affiche sous son nom.
- **Débit inconnu.** Un fichier dont le débit ne se lit pas (en cours
  d'écriture) passait pour « débit OK » ou recevait un débit inventé comme
  cible. Il est réencodé à la cible du profil, et la raison le dit.
- **Sans carte NVIDIA**, x265 recevait le réglage de débit de NVENC et ne
  dépensait que 94 % de sa cible ; il reçoit le sien.
- **Carte qui n'encode pas en 10 bits** (GTX 9xx) : un fichier HDR échouait
  en cours d'encodage sur un message obscur. Le démarrage le sait désormais,
  et le fichier est refusé d'emblée, cause nommée.

## [v0.8.9.112] — 2026-10-09

### Audio : DTS:X IMAX, et des noms qui disent ce que le fichier contient (IE-128)

Revue IE-114, constats CR-09, 10, 18. IE-128 est close.

- **DTS:X IMAX gardé sans perte.** Avec `preserve_hd_audio`, une piste
  « DTS-HD MA + DTS:X IMAX » était transcodée en AC-3 5.1 et la sortie
  partait en MP4 ; avec la suppression de la source, la piste sans perte
  était perdue. Elle est recopiée, en MKV, comme les autres DTS-HD MA.
- **`DTS5.1`, `TrueHD7.1` dans le nom.** Une famille audio collée à ses
  canaux n'était pas reconnue : le nom annonçait encore du TrueHD 7.1 Atmos
  sur un fichier en E-AC3 5.1. Il est corrigé comme `DTS.5.1` l'était.
- **Piste écartée.** Une TrueHD Atmos écartée au profit de son cœur AC-3
  laissait `TrueHD.7.1.Atmos` dans le nom d'un fichier en AC-3 5.1 : le nom
  dit maintenant `AC3.5.1`.

## [v0.8.9.111] — 2026-10-09

### Disques et dossiers : moins de lectures (IE-127, 3/3)

Revue IE-114, constats CR-02, 12. IE-127 est close.

- **Titres d'un disque lus une fois.** Analyser les titres d'un Blu-ray
  relisait toutes ses playlists pour chacun : sur une sauvegarde aux
  centaines de playlists, plusieurs minutes avant la première analyse. La
  liste est maintenant gardée tant que le disque ne change pas.
- **Mode récursif (`R`).** L'arborescence était parcourue trois fois avant
  la première analyse — sensible sur un partage réseau. Une seule fois
  désormais, sans descendre dans les dossiers d'un disque ; un disque à la
  fois Blu-ray et DVD n'est plus analysé deux fois.

## [v0.8.9.110] — 2026-10-09

### DVD : les épisodes, le « Lire tout », la piste LPCM (IE-127, 2/3)

Revue IE-114, constats CR-05, 06, 07, et une question de la revue tranchée.

- **Piste LPCM.** Un DVD dont un titre porte une piste LPCM (concert, film
  musical) ne s'extrayait pas, et le titre entier était perdu. La piste
  devient un PCM de même profondeur, sans perte.
- **Épisodes d'un même jeu de titres.** Chaque épisode affichait la taille du
  disque entier, et un débit estimé faussé d'autant ; l'aperçu `V` montrait
  le premier épisode quel que soit le titre. La taille et les fichiers d'un
  titre viennent maintenant de ses propres cellules.
- **« Lire tout » n'est plus le titre principal.** Sur un DVD de série, le
  titre qui enchaîne les épisodes, le plus long, était choisi en mode
  récursif : le disque sortait en un seul fichier. Il reste dans la liste, à
  cocher si on le veut.

## [v0.8.9.109] — 2026-10-09

### Blu-ray : une chanson n'est plus tout le concert (IE-127, 1/3)

Revue IE-114, constats CR-01, 03, 04.

- **Titre qui ne joue qu'une partie de son clip.** Un concert dont chaque
  chanson est une playlist dans le même fichier, une série dont chaque
  épisode en est une : chaque titre sortait avec le disque entier. Ces titres
  passent maintenant par mkvmerge, qui respecte leurs bornes.
- **Assemblage vérifié.** Quand mkvmerge assemble un titre sans l'une des
  pistes vues à l'analyse, l'encodage pouvait donner à une piste la langue
  d'une autre, sans erreur. Le titre est maintenant refusé, avec les pistes
  attendues et trouvées.
- **Étiquette du volume.** À la racine d'un lecteur, une étiquette comme
  « Film: Director's Cut » donnait un nom de fichier que Windows refuse ; les
  caractères interdits deviennent des espaces.

## [v0.8.9.108] — 2026-10-09

### Dolby Vision : des étapes qu'on peut arrêter, et sans délai fixe (IE-126, 3/3)

Revue IE-114, constats CR-32, 61. IE-126 est close.

- **dovi_tool sans minuterie.** Le retrait du RPU, sa réinjection et sa
  lecture étaient tués au bout de 30 min, 2 h et 1 h : sur un disque USB ou
  un partage, un remux UHD pouvait échouer après des dizaines de minutes de
  travail, sans autre explication. Ces étapes durent maintenant le temps
  qu'il faut, et la lecture du RPU affiche sa progression.
- **`X`, `S`, la pause et Quitter atteignent dovi_tool.** `X` pendant un
  retrait affichait « Arrêté » pendant que dovi_tool continuait d'écrire des
  dizaines de Go ; l'étape suivante échouait ensuite et le fichier passait
  « en échec ». dovi_tool est arrêté, et le fichier reste « passé ».
- **`S` pendant une étape mkvmerge** (assemblage d'un titre de Blu-ray, mux,
  remux Dolby Vision) ne faisait rien, sans un mot : il l'arrête. Entre deux
  étapes, un message invite à réessayer.
- **Un fichier passé ne devient plus « en échec »** quand l'étape qu'on
  vient d'interrompre se termine en erreur.

## [v0.8.9.107] — 2026-10-09

### Dolby Vision : les pistes greffées, les chapitres, les langues (IE-126, 2/3)

Revue IE-114, constats CR-55, 63, et la règle audio des greffes reportée
d'IE-125.

- **Retrait du Dolby Vision vers MP4 avec une greffe.** La VF ou le `.srt`
  ajoutés depuis l'écran des pistes disparaissaient, et l'encodage était
  annoncé réussi. Avec des greffes, le fichier est maintenant recomposé par
  mkvmerge, qui les décale et les étire, puis passé en MP4 — le chemin du
  réencodage Dolby Vision.
- **Audio greffée sur les chemins Dolby Vision.** Elle suit désormais la règle
  audio du profil, comme à l'encodage : un DTS ou un FLAC greffé n'est plus
  recopié tel quel, ce qui faisait transcoder Jellyfin.
- **Titre de Blu-ray.** Le retrait et le réencodage du Dolby Vision perdaient
  les chapitres du titre et, dès qu'une piste audio était transcodée ou la
  sortie en MP4, les langues lues sur le disque (pistes `und`). Les deux sont
  gardés.

## [v0.8.9.106] — 2026-10-09

### Dolby Vision : la source, les pistes vides, le RPU, le mux (IE-126, 1/3)

Revue IE-114, constats CR-31, 54, 65, 85.

- **Suppression de la source.** Le retrait et le réencodage du Dolby Vision
  avaient leur propre règle : ils pouvaient effacer le `.m2ts` d'un titre de
  Blu-ray, laissaient le `.nfo` et les images Jellyfin d'un fichier, et
  supprimaient la source **avant** de regarder si `S` avait abandonné le
  fichier — la sortie abandonnée était effacée ensuite, on perdait les deux.
  Une seule règle sert désormais tous les chemins.
- **Piste audio vide.** Comme la passe principale, les chemins Dolby Vision
  relisent leur sortie : une piste audio vide est un échec, pas un succès.
- **Métadonnées Dolby Vision tronquées.** Une lecture coupée en route
  (partage réseau, fichier abîmé) donnait des métadonnées partielles, acceptées
  comme complètes. L'échec de la lecture est maintenant vu.
- **Assistant.** Un retrait du Dolby Vision avec une piste greffée proposait un
  mux, qui gardait le Dolby Vision en MKV — la forme qui plante l'appli
  Jellyfin du G3. Il part maintenant par la file d'encodage.

## [v0.8.9.105] — 2026-10-09

### Écran de recalage : gros donneurs, VTT, mpv, la bonne piste (IE-125, 3/3)

Revue IE-114, constats CR-35, 36, 37, 52, 92.

- **Gros donneur.** Extraire un sous-titre d'un conteneur lit tout le
  fichier ; au-delà de deux minutes (un donneur de 20 Go sur un partage),
  l'extraction était tuée et la mesure répondait « sous-titre image » pour un
  simple SRT. Plus de limite, une barre de progression, et la vraie cause en
  cas d'échec. L'écran ne gèle plus pendant ce temps (repère `A`, correction
  par plages, aperçu mpv).
- **Une réplique 900 ms trop tôt.** Un sous-titre recalé par plages pouvait
  recevoir un horodatage à quatre chiffres de millisecondes (environ une
  réplique sur 20 000), que mkvmerge lisait 0,9 s trop tôt.
- **Sous-titres WebVTT** sans heures (`00:01.000`) : la mesure n'en lisait
  aucune réplique. Un temps comme `00:00:01,5` est lu 1,5 s, plus 1,005 s. Un
  `.sub` n'est plus lu comme du texte : la mesure dit pourquoi elle échoue.
  Un `.sub` MicroDVD reste impossible à greffer : mkvmerge ne le reconnaît pas.
- **mpv montrait la mauvaise piste** d'un donneur à plusieurs sous-titres —
  souvent la « forced » au lieu de la complète qu'on recale. Il reçoit
  désormais la piste choisie.
- **`D` pendant un recalage audio** faisait écrire la piste recalée sur la
  piste voisine. `D` attend la fin de l'opération, et le résultat va toujours à
  la piste recalée.

## [v0.8.9.104] — 2026-10-09

### Pistes greffées : les temps en MP4, la bonne langue, la bonne piste (IE-125, 2/3)

Revue IE-114, constats CR-26, 27, 34, 51.

- **Sous-titre greffé tardif en MP4.** La correction de la v0.8.9.62 (un long
  silence efface les temps d'un sous-titre en MP4) ne visait que ceux de la
  source : un sous-titre forcé greffé, première réplique à 36 min, s'affichait
  dès les premières images. Les sous-titres greffés passent maintenant par le
  même traitement, décalage et jeu de caractères compris. Au passage, le
  réencodage Dolby Vision vers MP4 ne perd plus ses sous-titres greffés quand
  ce traitement est nécessaire (une partie de CR-56) : il les lit dans le
  fichier qu'il vient de recomposer, où une VF PAL greffée est déjà étirée.
- **Langue devinée dans le nom.** « La Cité de la peur » donnait l'allemand
  (`de`), « It » l'italien, « Parasite.VO » l'anglais. Les marqueurs courts ne
  comptent plus qu'en dernière position (`Film.fr.srt`), et « VO » ne vaut plus
  l'anglais. Sans marqueur, la langue reste à saisir.
- **Sous-titres OpenSubtitles hors des huit langues courantes.** Un sous-titre
  néerlandais, polonais, suédois… sortait sans langue : le fichier téléchargé
  porte maintenant son code de langue complet.
- **Piste introuvable.** Quand mkvmerge ne retrouvait pas la piste choisie
  (partage lent, fichier changé), IRIS prenait la première du fichier, sous le
  nom de celle choisie, ou n'en gardait aucune. Le fichier est désormais refusé
  avec un message, et ce refus ne ferme plus l'application sur les chemins
  Dolby Vision.

## [v0.8.9.103] — 2026-10-09

### Pistes greffées : la règle audio du profil, les accents, les drapeaux, les polices (IE-125, 1/3)

Revue IE-114, constats CR-20, 23, 25, 50, et l'arbitrage sur l'audio externe.

- **L'audio greffée suit la règle du profil.** Une piste ajoutée d'un autre
  fichier était toujours recopiée telle quelle : un DTS, un Opus ou un FLAC
  greffés faisaient transcoder Jellyfin, quand la même piste dans la source
  était convertie. Elle passe désormais par la même règle que les pistes de la
  source (recopie si compatible, AC3/E-AC3/AAC sinon, titre corrigé). Une
  TrueHD greffée n'impose plus le MKV, sauf avec `preserve_hd_audio`. Le
  réencodage et le retrait du Dolby Vision recopient encore les greffes : ils
  seront alignés avec IE-126.
- **Accents d'un `.srt` en cp1252.** Greffé à l'encodage, il perdait toutes
  ses répliques accentuées, sans erreur. Le jeu de caractères est maintenant
  lu et donné à ffmpeg, et à mkvmerge aussi, qui le devinait d'après celui du
  système (juste sous un Windows français, faux ailleurs).
- **Une seule piste par défaut.** Une piste greffée marquée « par défaut »
  laissait le drapeau de la piste de la source : deux pistes par défaut, et le
  lecteur prenait la première. Le drapeau de la source tombe, à l'encodage
  (sous-titres compris) comme au mux.
- **Polices jointes.** L'encodage vers MKV perdait les polices d'un animé :
  ses sous-titres ASS s'affichaient dans une police de repli. Elles sont
  recopiées.

## [v0.8.9.102] — 2026-10-08

### Jonction : le bon nom, et les pistes qui s'accordent (IE-136)

Revue IE-114, constats CR-29, 30. Le mot qui numérote les parties (« part »,
« CD », « tome »…) n'est plus retiré du nom que s'il est un mot à part entière :
`Le Fantome 1` + `Le Fantome 2` donnait `Le Fan.join-iris.mkv`, il donne
`Le Fantome`. Et la jonction prévient quand deux parties n'ont pas leurs pistes
audio dans le même ordre de langues (la piste française passerait à l'anglais
au milieu du film), et refuse des fréquences différentes, que mkvmerge
refusait de toute façon avec un message brut.

## [v0.8.9.101] — 2026-10-08

### Titres de disque dans les écrans annexes (IE-134)

Revue IE-114, constats CR-86, 94, 96, 100. Sur un titre de Blu-ray fait de
plusieurs clips, la mesure d'une piste greffée ne lisait que le premier clip :
comme pour un DVD, la greffe se fait désormais sur la sortie, une fois le titre
encodé. Et la recherche OpenSubtitles (`O`) comme la fiche (`I`) d'un titre
cherchent le nom du disque, plus « 00800 » ou « TITLE 01 ».

## [v0.8.9.100] — 2026-10-08

### Arrêts et sorties sans mauvaise surprise (IE-131)

Revue IE-114, constats CR-60, 67, 70, 71, 91, 95, 103, 104.

- **Démarrage** — un lecteur dans un état inhabituel (disque non reconnu,
  volume BitLocker verrouillé, lecteur réseau à reconnecter) pouvait empêcher
  IRIS de démarrer. Il est simplement ignoré.
- **`S` sur un encodage en pause** le laissait suspendu, et le fichier suivant
  ne démarrait jamais : il est repris, puis arrêté.
- **`Ctrl+Home` pendant un mux ou une jonction** laissait mkvmerge travailler
  sans écran ; il s'arrête désormais, comme avec `⌫`. Quitter depuis la vue
  des encodages arrête aussi ce qui tourne côté navigation.
- **La confirmation de sortie**, en français, pouvait afficher l'en-tête
  technique du catalogue de traduction ; et `F10` deux fois en empilait deux.
- **Le compte à rebours d'après lot**, recouvert par un autre écran (le guide,
  la file) au moment d'agir, retirait cet écran à sa place puis faisait
  planter l'application : il attend d'être revenu devant.
- **OpenSubtitles** derrière un portail Wi-Fi ou un proxy (une page web au lieu
  de la réponse attendue) fermait l'application : c'est désormais un message.

## [v0.8.9.99] — 2026-10-08

### Plus de fichiers abandonnés sur le disque (IE-129)

Revue IE-114, constats CR-11, 24, 28, 57, 58, 89, 90, 93.

**Sorties partielles.** Un encodage en échec — disque plein, erreur NVENC —
ou passé par `S` laissait son fichier tronqué, sous le nom d'une sortie
réussie : Jellyfin l'indexait, et le réessai écrivait à côté un `(2)`. Il est
maintenant effacé, sur tous les chemins (encodage, Dolby Vision, mux).

**Fichiers intermédiaires.** Assemblage d'un titre, pistes audio préparées,
sous-titres réécrits : quand un traitement s'arrêtait avant d'encoder, ces
fichiers — parfois du poids du film — restaient. Ils sont effacés quelle que
soit l'issue. Laissés par une coupure de courant, ils ne passent plus pour des
sources : ils apparaissent grisés, comme les sorties, et ne sont ni cochés par
`A` ni encodés par `R`. Le mux préalable d'une piste étirée et la piste audio
recalée ne vont plus dans le dossier temporaire du disque système, mais à côté
de la sortie.

**mkvmerge et ses avertissements.** mkvmerge signale par le code 1 des
avertissements bénins — une réplique hors d'ordre dans un `.srt` — en écrivant
un fichier complet. IRIS le prenait pour un échec : le mux semblait raté, et
après un réencodage Dolby Vision, des heures de travail étaient jetées. Le
code 1 est désormais un succès partout.

**Annexes Jellyfin.** Avec `Film.mkv` et `Film.avi` dans un même dossier,
supprimer l'un emportait le `.nfo` et les images de l'autre : elles restent.

## [v0.8.9.98] — 2026-10-08

### Les fichiers de réglages ne s'écrasent plus (IE-124)

Revue IE-114, constats CR-43, 44, 45, 64, 77.

**Une faute de frappe ne coûte plus vos réglages.** Un `config.toml` mal
édité à la main était remplacé au lancement suivant par les valeurs par
défaut — clés d'API et mot de passe OpenSubtitles compris. Un `profiles.toml`
illisible était épargné au démarrage, mais le premier profil enregistré dans
la session remplaçait toute la bibliothèque par les profils livrés. Dans les
deux cas, la session tourne désormais sur les défauts **sans jamais réécrire
le fichier**, et le dit : dans la console, dans l'interface au démarrage, et
dans l'écran des profils.

**Un fichier verrouillé ne ferme plus l'application.** Un antivirus ou un
client de synchronisation qui tenait `config.toml` au mauvais moment faisait
quitter IRIS — y compris au milieu d'un lot, à la fin d'un encodage réussi.
L'enregistrement qui échoue est maintenant signalé, et la session continue.

## [v0.8.9.97] — 2026-10-08

### Les réglages d'un fichier ne se perdent plus (IE-123)

Première correction issue de la revue de code IE-114
(`revue_code_2026-10-08.md`, constats CR-15, 74, 76, 81, 82, 84, 87, 88, 98).

**Réglages conservés.** Pendant qu'un lot tournait, chaque retour à l'accueil
relisait le dossier et refaisait les décisions : un codec, un débit, la
suppression de la source ou une piste greffée réglés sur un fichier
disparaissaient, et `F2` encodait la décision automatique. Ces réglages sont
désormais retenus par fichier et réappliqués à chaque relecture, comme l'étaient
déjà les choix de pistes. Et l'accueil ne relit plus le dossier à chaque retour
d'écran pendant un lot, seulement quand un encodage vient de réussir.

**Retour veut dire annuler.** Changer de profil (`F4`) dans l'écran des pistes
puis revenir (`⌫`) gardait le nouveau profil, suppression de la source
comprise, sans que la liste le montre. L'écran des pistes et l'aperçu (`F1`)
travaillent maintenant sur une copie : ce qu'on abandonne est abandonné.
L'assistant, lui, garde ses choix, et la ligne de la liste les montre au retour.

**Le bon nom de sortie.** L'assistant figeait le nom dès la première étape :
une greffe ASS ou PGS, qui impose le Matroska, faisait ensuite écrire du MKV
sous un nom `.mp4`, et ffmpeg refusait. Le nom est annoncé sans être figé. Un
mux est annoncé `.mux-iris.mkv` — ce que mkvmerge écrit — et l'assistant ne
conclut plus « aucun fichier produit » après un mux réussi.

**Une greffe sur un fichier à garder.** Envoyée par `F2` depuis l'écran des
pistes, elle finissait « ignorée » sans rien écrire : la file la traite
désormais comme un mux.

**Et encore.** Renoncer au choix du dossier de sortie ne décoche plus les
fichiers ; une durée minimale de titre changée dans les options s'applique au
retour à la liste.

## [v0.8.9.96] — 2026-10-08

### Désentrelacement (IE-122)

Un DVD, un enregistrement TNT en 1080i sont souvent entrelacés : encodés tels
quels, leurs images gardaient des peignes sur tout ce qui bouge. Quand la
source se déclare entrelacée, l'encodage la désentrelace désormais (bwdif), à
la même cadence — même débit, même poids. Seules les images que la source
marque entrelacées sont traitées. L'assistant et l'aperçu le disent :
« désentrelacé ».

Une source qui se dit progressive n'est pas touchée. Certains enregistrements
TNT se trompent sur une partie de leurs images (vu sur un `.ts` de France 2 :
progressif déclaré, entrelacé par passages, sans doute les pubs) : ces
passages gardent leurs peignes. Les détecter demanderait d'analyser l'image de
chaque fichier — écarté pour l'instant.

## [v0.8.9.95] — 2026-10-08

### Les titres d'un DVD (IE-121)

**Un DVD se présente par titres.** Comme un Blu-ray depuis la version
précédente, le dossier d'un DVD — lecteur d'un ISO monté, ou dossier copié qui
contient `VIDEO_TS` — liste ses titres, lus dans ses fichiers IFO, au lieu de
tranches de VOB de 1 Go à encoder une par une. Même durée minimale (les
Options disent désormais « Titres de disque »), le plus long coché d'office,
même nommage d'après le disque, sortie à côté de `VIDEO_TS`. Un titre est
d'abord extrait sans perte dans le dossier de sortie, langues, chapitres et
palette des sous-titres compris, puis encodé comme n'importe quel fichier ;
l'extraction disparaît ensuite. Mesuré sur le DVD d'essai : 4,4 Go extraits
en 34 s, 26 chapitres.

**Un outil DVD à part.** Lire un DVD demande un ffmpeg avec libdvdnav, que le
build gyan « essentials » n'a pas. Plutôt que de changer celui qui encode, un
second ffmpeg — le build GPL de BtbN, branche publiée la plus récente — est
proposé au lancement et installé dans `bin\dvd\` (environ 190 Mo à
télécharger). Il ne fait qu'analyser et extraire ; l'encodage reste au ffmpeg
principal. Il n'est pas proposé si le ffmpeg principal lit déjà les DVD (un
BtbN dans le PATH). Sans lui, un dossier DVD le dit et montre ses VOB comme
avant.

**DVD chiffré.** Un DVD protégé (CSS) est reconnu et refusé clairement.

**Pistes externes.** Elles ne se greffent pas sur un titre de DVD — la mesure
du décalage lirait un VOB, numéroté autrement que le titre : encoder d'abord,
greffer ensuite.

## [v0.8.9.94] — 2026-10-08

### Les titres d'un Blu-ray (IE-120)

**Un disque se présente par titres.** Ouvrir le lecteur d'un ISO monté — ou le
dossier d'un Blu-ray copié, celui qui contient `BDMV` — liste les titres du
disque, une ligne par playlist, comme le font MakeMKV et HandBrake : il n'y a
plus à deviner lequel des `.m2ts` est le film. Les titres de moins de
2 minutes (menus, boucles) sont masqués, réglable dans les Options
(« Titres de Blu-ray », `0` les montre tous). Un titre publié deux fois par le
disque n'apparaît qu'une fois, sous la playlist qui porte ses chapitres.
`BDMV\STREAM` montre toujours les clips bruts.

**Nommé d'après le disque, avec ses chapitres.** La sortie prend le nom du
dossier du disque (« Film (2020) »), ou à la racine d'un lecteur son
étiquette ; les titres autres que le film y ajoutent leur numéro de playlist.
Elle s'écrit à côté de `BDMV`, jamais dedans, et garde les chapitres du disque
— quatorze sur le disque d'essai, que le `.m2ts` seul n'avait pas.

**Un titre de plusieurs clips.** mkvmerge l'assemble avant l'encodage, dans le
dossier de sortie (prévoir sa taille en espace libre) ; l'assemblage disparaît
ensuite. Éprouvé sur un titre de deux clips : sortie de la durée complète.
Le Dolby Vision d'un tel titre n'est pas pris en charge : refusé avec un
message.

**Disque chiffré.** Un Blu-ray encore protégé (AACS) est reconnu et refusé
clairement, au lieu d'échouer à l'analyse.

**Garde-fous.** Un titre n'est jamais supprimé après encodage, même avec
`delete_source`, ni par `Ctrl+D` : ses fichiers sont ceux du disque. Le mux
(`F3`) et la jonction le refusent. Le mode récursif ne retient que le film de
chaque disque.

## [v0.8.9.93] — 2026-10-08

### Langues des Blu-ray, cœur AC-3, sous-titres de la TNT (IE-119)

**Langues d'un `.m2ts`.** ffprobe n'en lit aucune : elles sont dans les
fichiers `.clpi` du disque. mkvmerge, qui les lit, les complète désormais
(0,7 s sur un `.m2ts` de 18 Go), pistes appariées par identifiant de flux, et
l'encodage les écrit dans la sortie — ffmpeg ne les y aurait pas mises. Sur le
Blu-ray d'essai, la règle des langues ne gardait qu'une piste audio ; elle
garde maintenant les trois pistes anglaises et le sous-titre.

**Une piste sans langue est gardée.** La règle des langues n'écartait pas
seulement ce qui était étranger : elle écartait aussi ce qu'elle ne savait pas
nommer, ce qui faisait perdre l'audio d'un enregistrement TNT ou d'un VOB. Elle
n'écarte plus que les langues connues et non voulues, en audio comme en
sous-titres ; un sous-titre image sans langue n'est plus dit doublé par un
texte.

**TrueHD et son cœur AC-3.** Un Blu-ray porte la TrueHD et sa compatibilité
AC-3 dans un même flux, vues comme deux pistes : la sortie avait deux fois le
même son. Avec `preserve_hd_audio`, la TrueHD seule ; sans, le cœur AC-3
recopié tel quel au lieu d'une TrueHD transcodée — même résultat, sans perte de
génération. Une sélection manuelle n'est jamais corrigée.

**Sous-titres DVB et télétexte.** Les sous-titres en images de la TNT sont
traités comme des PGS (sortie MKV, écartés s'ils sont doublés par un texte). Le
télétexte, qu'aucun conteneur de sortie ne porte, est toujours écarté ; l'écran
Pistes le dit et refuse de le cocher.

## [v0.8.9.92] — 2026-10-08

### Flux MPEG et disques montés (IE-118)

Les `.ts` (enregistrements TNT, IPTV), `.m2ts` et `.mts` (Blu-ray, AVCHD),
`.mpg`, `.mpeg` et `.vob` (DVD) apparaissent désormais dans le navigateur et
le mode récursif. La liste vidéo du choix du donneur, qui avait divergé, est
celle du scan.

Une image ISO se monte dans Windows puis se parcourt comme un dossier. Ce
dossier est en lecture seule : la sortie ne pouvait pas s'écrire à côté de la
source. La mise en file demande alors un **dossier de sortie**, proposé depuis
le nouveau réglage des Options (le dossier Vidéos par défaut) et modifiable
par navigation ; la sortie et tous les intermédiaires (pistes audio, RPU
Dolby Vision, sous-titres) y vont. Le mux (`F3`) et le collage refusent
clairement un dossier en lecture seule au lieu d'échouer dans mkvmerge.

Limites connues, objet des livraisons suivantes : les langues d'un `.m2ts`
(IE-119), les titres d'un Blu-ray (IE-120) et d'un DVD (IE-121) — un film de
DVD est encore découpé en VOB de 1 Go.

## [v0.8.9.91] — 2026-10-07

### La piste audio vidée ne se reproduit plus (IE-80)

En août, une piste TrueHD transcodée pouvait sortir vide quand un sous-titre
tardif était encodé dans le même appel de ffmpeg ; IRIS produit depuis ces
pistes dans une passe à part. Revérifié aujourd'hui avec les ffmpeg 8.1.2 et
8.1.3 : le défaut ne se reproduit plus, ni sur le film qui le déclenchait, ni
sur de vrais TrueHD et DTS-HD MA, ni sur MLP, FLAC ou PCM — même en ôtant la
passe à part. Elle est gardée : elle ne coûte qu'un transcodage audio, et un
ffmpeg plus ancien installé sur le système reste possible. Aucun changement de
comportement.

## [v0.8.9.90] — 2026-10-07

### « Encoder le dossier » analyse quatre fichiers à la fois (IE-117)

`R` analysait les fichiers d'une arborescence un par un. Sur une saison rangée
dans un partage réseau, chaque analyse attend le disque, et les attentes
s'additionnaient. Ils sont désormais analysés quatre à la fois, comme sur
l'accueil, et la barre d'état compte l'avancement au lieu d'un simple
« Scan récursif de… ». Sur 38 fichiers d'un disque local : 3 s au lieu
de 8.

## [v0.8.9.89] — 2026-10-07

### Ce qui reste hors du périmètre (IE-82)

La liste « hors scope » de la spécification a été revue ligne par ligne. Cinq
lignes disparaissent parce que c'est déjà fait : le journal des erreurs, le
Python embarqué, la mise à jour des outils au lancement, la file d'encodage
multi-dossiers, le Dolby Vision au remux mkvmerge. Six restent hors scope,
chacune avec sa raison écrite — dont la corbeille pour `Ctrl+D` : Windows n'en
a pas sur un partage réseau. L'analyse en parallèle du mode récursif (`R`) entre
dans la v0.9.0. Aucun changement de code.

## [v0.8.9.88] — 2026-10-07

### La documentation en anglais et en français (IE-95)

`README.md` (installation) et `GUIDE.md` (utilisation) sont désormais en
anglais ; leurs versions françaises deviennent `README.fr.md` et
`GUIDE.fr.md`. Chaque fichier renvoie à l'autre langue dès sa première ligne.
La version anglaise cite les écrans et les messages tels que l'interface
anglaise les affiche. `install.txt`, livré à côté des lanceurs, passe en
anglais et renvoie au README français.

La relecture a corrigé, dans les deux langues, ce qui ne correspondait plus à
l'application : la fiche AlloCiné/IMDB s'ouvre par `I` (le README annonçait
encore `F7`/`F8`) ; la raison d'une décision Dolby Vision se lit à l'étape 2 de
l'assistant (il n'y a plus de colonne « Raison ») ; le réglage des pistes
TrueHD/DTS et le mode HDR10 sont cités sous leur nom actuel ; les profils
`cinema_4k_quality` et `cinema_4k_hd`, qui n'existent plus, ne sont plus
cités ; une mesure réussie sur l'audio se reporte bien sur les sous-titres du
même fichier ; l'exemple de `profiles.toml` donne `dolby_vision = "hdr10"`.

## [v0.8.9.87] — 2026-10-07

### Tests de la localisation (IE-94)

L'interface est maintenant vérifiée dans ses deux langues. Le parcours
automatique de l'application (`tests/smoke_tui.py`) tourne en anglais puis en
français ; les captures d'écran se prennent dans la langue voulue
(`--langue en`) ; le guide des touches et les largeurs de colonnes sont testés
dans chaque langue.

De nouveaux contrôles empêchent qu'un texte échappe à la traduction. Ils ont
trouvé trois textes français affichés tels quels dans l'interface anglaise,
corrigés : « Jonction » sur la barre de progression du collage, « Choisir » et
« Annuler » dans le choix du profil. La colonne « Sync » du recalage s'élargit
d'un caractère pour tenir « copied from #10 ».

## [v0.8.9.86] — 2026-10-07

### Les fichiers Jellyfin partent avec la source (IE-116)

Une fois une vidéo référencée, Jellyfin dépose à côté d'elle un `.nfo` et des
images nommés sur elle (`<nom>.nfo`, `<nom>-poster.jpg`, `<nom>-thumb.jpg`…).
Quand la source est supprimée après un encodage réussi, ils partent désormais
avec elle : ils ne décrivaient plus rien, et Jellyfin refait les siens pour le
nouveau fichier. Il en va de même avec `Ctrl+D` à l'accueil, dont la
confirmation liste les fichiers qui partiront.

Restent en place : les sous-titres externes (`<nom>.fr.srt`), qui peuvent être
le seul exemplaire d'un sous-titre ; les fichiers du dossier (`season.nfo`,
`poster.jpg`, `movie.nfo`), qui servent aussi aux autres vidéos ; le fichier
produit. Les fichiers d'une autre vidéo au nom voisin (`Film-extended.mkv` à
côté de `Film.mkv`) ne sont pas touchés.

## [v0.8.9.85] — 2026-10-07

### Relecture de l'anglais (IE-93)

Les 883 textes anglais de l'interface ont été relus contre le glossaire et
corrigés en anglais américain : *movie* au lieu de *film*, *canceled*,
*Analyzing*, *anymore* ; les noms d'écrans prennent une majuscule (« the Tracks
screen »). Quelques termes s'écartaient du glossaire dans le guide des touches :
*ranges* et *grafts* deviennent *segments* et *added tracks*, *reference point*
devient *anchor point*. Les traductions françaises sont inchangées.

Les captures de tous les écrans en anglais ont révélé deux troncatures,
corrigées : la colonne « Sync » du recalage coupait *measured* en « meas », et
le libellé « Bitrate 1080p (kbps) » du formulaire de profil touchait son champ.

## [v0.8.9.84] — 2026-10-07

### Choisir la langue de l'interface (IE-92)

Les options (`F5`, `U`) ont une section « Langue de l'interface ». Chaque
langue disponible s'y écrit dans sa propre langue (« English », « Français ») :
on cherche la sienne, pas sa traduction. La liste suit les traductions livrées,
donc une langue ajoutée plus tard y apparaîtra sans modification du code. Le
changement prend effet au prochain lancement, et une notification le dit.

Au tout premier lancement, IRIS ENCODE prend la langue d'affichage de Windows
si elle est traduite, sinon l'anglais, et l'écrit dans `config.toml`. Ensuite,
seul le réglage choisi compte. Une installation existante, dont `config.toml` dit
déjà `language = "fr"`, ne change pas.

Le panneau des options défile désormais quand le terminal est trop bas pour
lui, au lieu de perdre ses dernières lignes.

## [v0.8.9.83] — 2026-10-07

### Lanceurs et console en anglais (IE-91)

Ce qui tourne avant que la langue de l'application soit connue s'affiche en
anglais : `launch.bat`, `bootstrap.ps1`, `launcher\build.bat`, le message
d'erreur d'`IRIS_Encode.exe` et la mise à jour automatique. L'invite devient
« Install now? [Y/n] » et accepte toujours `o` et `oui`. Les `.bat` n'écrivent
plus que de l'ASCII : sans `chcp 65001`, leurs accents et tirets cadratins
s'affichaient en caractères parasites dans la console.

`main.py` charge la langue plus tôt, avant la bannière : l'origine de Python
(« système », « .venv local ») et « Vérification des outils : » suivent la
langue, au lieu d'un en-tête anglais au-dessus de lignes françaises. Restent en
anglais la version de Python, les dépendances manquantes, `--help` et le chemin
introuvable, affichés avant la lecture de `config.toml`.

Le cadre de la bannière prend la largeur de sa plus longue ligne, comptée en
cellules : une origine traduite plus longue ne le crève plus.

`IRIS_Encode.exe` est à recompiler (`launcher\build.bat`) pour avoir son
message en anglais ; l'ancien continue de fonctionner.

## [v0.8.9.82] — 2026-10-07

### Les formats suivent la langue de l'application (IE-90)

Les tailles s'écrivent TB, GB, MB, KB en anglais et To, Go, Mo, Ko en
français. Le calcul est en multiples de 1024, comme dans l'Explorateur Windows,
qui les nomme pareil : une taille se compare à vue. Jusqu'ici l'unité française
était en dur, et l'interface anglaise aurait affiché « 1.2 Go ».

Le pourcentage est collé au nombre partout, « 12% » : l'application écrivait
tantôt « 12% », tantôt « 12 % » (raisons de décision, barre d'état de
l'encodage, occupation des volumes, aide du preset `slow`).

Ne changent pas, et sont identiques dans les deux langues : le point décimal,
les durées `H:MM:SS`, les symboles `ms`, `s`, `k`, `kbps`. Le texte de remise
du quota OpenSubtitles reste celui que l'API envoie.

## [v0.8.9.81] — 2026-10-06

### Le guide des touches suit la langue de l'application (IE-89)

Les explications du guide (`H`), les titres et résumés de ses sections passent
par le catalogue : 113 messages, écrits en anglais dans le code et traduits
au rendu. Le guide français reste identique au caractère près.

Une explication qui cite un libellé de l'interface (« ← écartée »,
« ⚠ SUPPRIMER », l'étape « Lancer », « Ne rien faire ») ou une touche le
reçoit en paramètre, avec la traduction de l'écran : le guide anglais ne
citera pas un libellé qui n'existe qu'en français. Les touches citées (W, F5,
U, E, X) sont lues dans les déclarations des écrans, plus recopiées.

Le repli des lignes compte en cellules de terminal : un caractère pleine
chasse en occupe deux, et la colonne des touches reste alignée.

## [v0.8.9.80] — 2026-10-06

### Une source qui tient dans la cible n'est plus agrandie

Le 1918×802 de la version précédente sortait en 1920×802 : le redimensionnement
s'appliquait à tout réencodage, y compris pour agrandir de deux pixels. Il n'est
plus posé que si la source dépasse la cible ; sinon la définition est gardée.
Une dimension impaire, refusée par l'encodeur, perd un pixel.

## [v0.8.9.79] — 2026-10-06

### Une vidéo redimensionnée n'est plus « anamorphique »

*Titre-Film* (3832×1600) sorti en 1080p était transcodé par Jellyfin : le
lecteur ne prend pas les vidéos anamorphiques. Le fichier n'en était pas une,
mais presque : `scale` arrondit la hauteur à 802 et compense l'écart par des
pixels de 192079:192000 au lieu de 1:1. Le redimensionnement pose désormais
`setsar=1` — pixels carrés, proportions faussées de moins de 0,05 %.
Même défaut, même remède, pour un 1918×802 H264 réencodé en HEVC : étiré à
1920 de large, il ressortait en pixels de 959:960.

## [v0.8.9.78] — 2026-10-06

### La définition n'est plus dite deux fois dans le nom

`Film (2023) 4K DV HDR10 2160p` ramené en 1080p sortait
`Film (2023) 1080p DV HDR10 1080p` : les deux marques étaient bien remplacées,
mais le doublon n'était fondu que si elles se suivaient. Désormais seule la
première marque est remplacée, les suivantes partent — `… 1080p DV HDR10`.
La règle vaut pour toutes les marques réécrites (définition, HDR, audio).

## [v0.8.9.77] — 2026-10-06

### Une 4K recadrée était prise pour un 1080p

Avec `movie_hdr` (`keep_4k = false`), *Titre-Film.…2160p.4Klight.HDR.DV* se
voyait proposer une sortie nommée `2160p.4Klight` — et ce n'était pas que le
nom : la vidéo, en 3832×1600 (scope recadré), n'atteignait ni les 3840 px de
large ni les 2160 de haut exigés pour être une 4K. Rattachée au « presque
1080p », elle gardait sa définition d'origine, encodée au débit du 1080p.
Une source est désormais 4K dès 3200 px de large ou 1700 de haut ; elle sort
en 1920×1080 (environ 1920×800 pour ce scope) et son nom dit `1080p`.

## [v0.8.9.76] — 2026-10-05

### Version de ffmpeg mal lue au démarrage

IE-115. Le preflight affichait « ffmpeg — 1.3 » pour un ffmpeg 8.1.3 : les
builds BtbN s'annoncent `n8.1.3-20260925`, et la lecture du numéro sautait
le « n8 » collé à sa lettre. La version fausse faisait aussi paraître plus
récente n'importe quelle release 8.x, d'où une mise à jour proposée à tort.
Le préfixe `n` est maintenant admis, comme l'était le `v` de mkvmerge.

## [v0.8.9.75] — 2026-10-05

### Textes de `tui/` extraits pour la traduction

IE-88. Chaque texte que l'interface affiche est désormais un message anglais,
avec sa traduction française au catalogue : environ **575 messages** de plus
(756 en tout). Le français reste celui d'avant, à quelques exceptions près :
des phrases autrefois coupées à la main (`\n`) se replient d'elles-mêmes, et
quelques pluriels s'accordent mieux (« … et 1 autre »).

- **Fichiers traités** : tous les écrans, modales et widgets de `tui/`
  (accueil, pistes, recalage, assistant, aperçu, file d'encodage, mux,
  jonction, profils, fiche, OpenSubtitles, point de repère, plages, guide) et
  `tui/common.py`, `tui/mixins.py`, `tui/app.py`. Pour `tui/screens/aide.py`,
  seuls les touches et le cadre : les explications du guide relèvent d'IE-89.
- **Descriptions de touches** (`BINDINGS`, listes du pied de page) : écrites
  en anglais, marquées `N_()`, traduites au rendu en un seul endroit (footer,
  `raccourci`) (L-39). Les bandeaux d'aide calculés à l'import (pistes,
  recalage) le sont maintenant à l'appel : ils restaient en français.
- **Largeurs** : en-têtes et intitulés mesurés sur le texte affiché, en
  cellules d'écran (L-46) ; colonne Piste des pistes et colonnes des volumes
  relevées à leur en-tête traduit ; capitales décoratives posées au rendu
  (L-52) ; libellés alignés de l'assistant calculés dans la langue (L-83).
- **Corrections au passage** : le type d'une piste greffée (« sous-titre »)
  restait en français ; l'assistant disait « E pour encoder », la touche est
  F2 ; l'écran du point de repère avait deux libellés oubliés ; deux
  variables locales `_` masquaient la traduction dans le recalage.
- `core/texte.py` est retiré : tous les pluriels passent par `ngettext` (L-37).
- **Tests** : nouveau garde-fou `test_aucun_texte_francais_en_dur_dans_tui`
  (un littéral accentué hors de `_()` dans `tui/` échoue) ; les tests qui
  comparaient une table source comparent au texte affiché.
- La palette de commandes de Textual (Ctrl+P) reste en anglais : ses textes
  ne sont pas les nôtres.

## [v0.8.9.74] — 2026-10-04

### Textes de `core/` extraits pour la traduction

IE-87. Chaque texte que `core/` affiche est désormais un message anglais, avec
sa traduction française au catalogue : **181 messages**, le français repris à
l'identique. Rien ne change à l'écran, sauf quelques pluriels désormais
accordés (« 1 seconde », « 1 repère », « 1 plage détectée »).

- **Fichiers traités** : `cles`, `decision` (raisons de décision, libellés),
  `encoder` (diagnostics d'échec), `joiner`, `meta`, `muxer`, `opensubtitles`,
  `platform`, `preflight` (console), `preview`, `profiles`, `sync` (comptes
  rendus de mesure), `updates`, `veille`.
- **Erreurs affichées** : `ErreurAffichable` (hérite de `ValueError`) au lieu
  de `ValueError`/`RuntimeError` porteurs d'une phrase française ; `str(e)`
  donne l'anglais pour le journal, l'écran affiche `texte_erreur(e)`.
  `Nn_` pour une erreur au pluriel, `ErreurAffichable.brute` pour le message
  d'un service. `ErreurOpenSubtitles` en hérite.
- **Constats de l'audit corrigés** : tables de textes marquées et traduites à
  l'affichage (L-06, L-17, L-38) ; raisons et comptes rendus en gabarits (L-11,
  L-12, L-21, L-34) ; pluriels par `ngettext` (L-20) ; niveaux de confiance
  sans accord au féminin (L-33) ; alerte NVENC en phrases entières (L-28) ;
  lettre du « oui » de la console au catalogue, `y` toujours accepté (L-29) ;
  marques et indentation hors des messages (L-30).
- `core/texte.py` ne sert plus qu'à `tui/` (IE-88).
- **Tests** : ils chargent le français (`tests/conftest.py`, smoke, captures),
  si bien que chaque test qui vérifie un message français vérifie aussi sa
  traduction. Nouveaux garde-fous : aucun `_` jetable (`for _ in …`) dans un
  module qui traduit, plus d'import de `core/texte.py` dans `core/`.
- L'extraction refuse un texte déjà composé (f-string, `+`, `%`, `.format()`)
  passé à `_()`, et ignore une variable (texte marqué ailleurs).

## [v0.8.9.73] — 2026-10-04

### Glossaire anglais → français

IE-85, préalable à l'extraction des textes : un terme anglais, une traduction,
partout. Rien ne change à l'écran.

- `locales/glossaire.fr.csv` (colonnes `source`, `target`, `explanation`) :
  écrans (Home → Accueil, Dry run → Aperçu, Guided → Assistant…), vocabulaire
  métier (track → piste, donor file → fichier donneur, segment → plage, tag →
  marque, queue → file, batch → lot…), et les termes à ne pas traduire : SKIP,
  release, noms d'outils, de formats et de services. Format importable comme
  glossaire Weblate (IE-111 point 6).
- Arbitrages de l'utilisateur : « SKIP » invariant dans toutes les langues ;
  l'Aperçu s'appelle « Dry run » en anglais, l'assistant « Guided » ;
  « lossless → copy » reste en anglais dans les raisons audio.
- Wiki : page `localisation` (ce qui ne se traduit jamais, noms de piste selon
  la langue de la piste, arbitrages), source et relevé des décisions du jour.
- `tests/test_i18n.py` : chaque terme une seule fois, un terme à ne pas
  traduire reste identique, arbitrages présents.

## [v0.8.9.72] — 2026-10-04

### Socle de la traduction

IE-86, avec les décisions d'IE-111 prises le 2026-10-04 : `.mo` versionnés,
outillage maison sans dépendance. Aucun texte n'est encore extrait (IE-87,
IE-88) : rien ne change à l'écran.

- `core/i18n.py`, sur le `gettext` de la bibliothèque standard. L'anglais est
  la langue source ; une langue sans catalogue, et tout message non traduit ou
  flou, retombe sur l'anglais. `_`, `N_`, `ngettext`, `pgettext`, `npgettext`
  (les noms que connaissent les outils de traduction), `liste()` (« a, b et
  c »), et `ErreurAffichable` : `str(e)` en anglais pour le journal,
  `e.message()` traduit pour l'écran. Les règles d'écriture des messages sont
  en tête du module.
- `main.py` charge la langue de `[app] language` juste après `config.toml`.
- `locales/` : `iris_encode.pot`, et le français (`.po` + `.mo` compilé,
  versionné, livré dans la release). `.gitattributes` : `*.mo` binaire.
- `outils/i18n.py` : `extraire` (lecture du code par AST, commentaires
  `# TRANSLATORS:` transmis), `maj` (traductions gardées, messages disparus
  conservés en obsolètes), `compiler` (format GNU, sans les messages flous
  ni vides), `tout`. Sorties déterministes. Les catalogues produits donnent
  les mêmes traductions que le `msgfmt.py` de référence de CPython.
- `tui/common.texte_style` : une phrase traduite dont certains champs (une
  touche) portent leur style, sans balise Rich dans le message.
- `tests/test_i18n.py` : repli sur l'anglais, contexte, règle de pluriel
  française, erreur affichable, lecture et réécriture des `.po`, fusion,
  extraction, refus de `_(f"…")` dans tout le code, `.pot` et `.mo` du dépôt à
  jour, mêmes `{champs}` dans chaque traduction. Spec § 2.1.

## [v0.8.9.71] — 2026-10-04

### Compteur d'étapes du retrait DV calculé

Clôture d'IE-83. L'audit de localisation avait signalé « ▶ 3/4 Transcodage des
pistes audio… » écrit en dur dans `tui/screens/run.py`, quand les étapes
voisines calculent leur total. Ce n'était pas un défaut : l'étape n'existe que
sur le chemin MKV, où le total vaut toujours 4. Le compteur se calcule
désormais comme les autres (`n_etapes`), pour ne pas mentir si le nombre
d'étapes change. Aucun changement visible.

## [v0.8.9.70] — 2026-10-04

### Noms de piste proposés selon la langue de la piste

IE-113, constat L-77 de l'audit de localisation, tranché le 2026-10-04 :
**la liste suit la langue de la piste**.

Le champ Nom du recalage proposait la même liste à toute piste greffée :
« VF », « VOSTFR », « VO », « Forcés », « Commentaires », « SDH ». Ces noms
sont écrits dans le fichier : ce sont des données, que la traduction de
l'interface ne doit pas toucher. Mais une piste anglaise se voyait proposer
« VF » et « Forcés ».

- `core/muxer.noms_proposes(langue)` :
  - `fre` (ou `fra`) → VF, VFF, VFQ, VOSTFR, Forcés, Commentaires, SDH ;
  - `eng` → English, Forced, Commentary, SDH ;
  - toute autre langue → Forced, SDH.
- `tui/screens/sync.py` : le champ Nom (`+`/`-` et la liste `↵`) lit la langue
  de la piste ; changer la langue change la liste. Un nom saisi hors liste
  reste en place tant qu'on n'y touche pas.
- « VO » disparaît de la liste : sur une piste anglaise, la liste anglaise le
  remplace par « English ».
- `tests/test_muxer.py`. Spec § 9.3.

## [v0.8.9.69] — 2026-10-04

### Exemple décimal et nom de touche alignés sur le reste

IE-113, constats L-56 et L-70 de l'audit de localisation. Deux écarts déjà
visibles en français.

- **Point de repère** (`tui/screens/ancrage.py`) : l'exemple « 13:22,5 »
  devient « 13:22.5 », comme partout ailleurs dans l'application (le point
  décimal est gardé en français, L-05). La saisie accepte toujours les deux.
  `GUIDE.md` suit.
- **Fin de jonction** (`tui/screens/join.py`) : « BACKSPACE revient au
  dossier » devient « ⌫ revient au dossier » ; la touche passe par
  `touche()`, comme toutes les autres (UX-10).
- `tests/test_revue_code.py` : ni « 13:22,5 » ni « BACKSPACE » dans un texte
  affiché.

## [v0.8.9.68] — 2026-10-04

### Libellé mort retiré de `_resolve_limits`

IE-113, constat L-14 de l'audit de localisation.

`core/decision._resolve_limits` rendait, en plus des limites de sortie, un
libellé (« Original 3840x2160 », « 1080p », « 720p ») que son seul appelant
jetait. Un texte affiché nulle part, que l'extraction aurait pourtant proposé
à la traduction. La fonction rend désormais `(limit_w, limit_h, bucket_h)`.
Aucun changement de comportement.

- `tests/test_revue_code.py` : les limites ne sont que des nombres.

## [v0.8.9.67] — 2026-10-04

### Un libellé, une source

IE-113, constats L-13, L-15, L-66, L-79 et L-81 de l'audit de localisation.
Un même libellé écrit à plusieurs endroits se traduirait plusieurs fois, et
les copies finiraient par diverger.

- **Sort du Dolby Vision** : `core/decision.DV_SORTIE` (`HDR10`, `DV`,
  `SDR ⚠`). La décision, l'aperçu et l'écran des pistes l'écrivaient chacun.
- **« → copie »** et **« exclu manuellement »** : `LIBELLE_COPIE` et
  `EXCLU_MANUELLEMENT` dans `core/decision.py`, repris par l'écran des pistes
  et l'assistant.
- **Type de piste** (« audio » / « sous-titre ») : `tui/common.libelle_type_piste`,
  au lieu de cinq copies dans quatre écrans.
- **En-têtes de colonnes fixes** : `tui/common.colonne_fixe` écrit le libellé
  une fois (il l'était deux : en-tête et calcul de largeur). Le recalage
  prend ceux de ses champs dans `_FIELD_LABELS`.
- **Défaut corrigé au passage** : la colonne audio de l'aperçu ajoutait une
  flèche à un libellé qui en portait déjà une, et affichait « (→ → copie) »
  ou « (→ → ac3 448k) ». Elle affiche « (→ copie) ».
- `tests/test_revue_code.py` : chaque libellé n'a qu'une source, aucun
  en-tête n'est écrit deux fois, pas de seconde flèche.

## [v0.8.9.66] — 2026-10-04

### L'aperçu ne montre plus de nom interne

IE-113, constat L-68 de l'audit de localisation.

Changer le codec d'un fichier dans l'aperçu écrivait la raison « Modifié
manuellement (dry-run) : ENCODE_H264 » : le nom d'une valeur du code, montré
tel quel, et l'écran nommé « dry-run » alors que partout ailleurs il
s'appelle « Aperçu ». Le débit, lui, disait « (aperçu) ».

- `tui/screens/dryrun.py` : « Choisi dans l'aperçu » et « Débit choisi dans
  l'aperçu », sur le modèle de l'assistant. La nouvelle décision se lit déjà
  dans les colonnes Action et Débit cible.
- Guide embarqué : « Aperçu de ce seul fichier », « Aperçu du fichier
  cible » au lieu de « Dry-run sur… ».
- `tests/test_revue_code.py` : ni nom d'énumération ni « dry-run » dans ce
  que l'aperçu écrit ou que le guide affiche.

## [v0.8.9.65] — 2026-10-04

### Nature de la fiche : une valeur, pas un libellé

IE-113, constat L-22 de l'audit de localisation.

`MovieMeta.kind` stockait le mot affiché (« Film », « Série », « Mini-série »,
« Téléfilm », « Épisode »), recopié dans trois tables, une par source. Une
donnée en français au cœur de `core/` : la traduire aurait voulu dire
traduire la donnée. Rien ne change à l'écran.

- `core/meta.Nature` ; `NATURE_OMDB`, `NATURE_IMDB`, `NATURE_ALLOCINE`
  ramènent les codes de chaque source à cette valeur.
- `tui/screens/meta_popup.LIBELLES_NATURE` : le seul endroit qui la met en
  mots.
- `tests/test_revue_code.py` : chaque table rend une `Nature`, chaque
  `Nature` a son libellé.

## [v0.8.9.64] — 2026-10-04

### Correspondance de la fiche : une valeur, pas un libellé

IE-113, constat L-23 de l'audit de localisation.

La fiche AlloCiné dit sur quoi repose le choix du film (UX-24). Ce choix était
un texte (« titre et année », « incertaine — le titre ne correspond pas »), et
l'écran passait la ligne en orange en testant `startswith("incertaine")` :
une traduction aurait éteint l'alerte. Rien ne change à l'écran en français.

- `core/meta.Correspondance` : `TITRE_ET_ANNEE`, `TITRE`, `INCERTAINE`.
  `choisir_allocine` et `MovieMeta.confiance` portent cette valeur.
- `tui/screens/meta_popup.py` : `LIBELLES_CORRESPONDANCE` et
  `ligne_correspondance`, seuls à connaître le texte et la couleur.
- `tests/test_revue_code.py` : niveaux rendus, couleur tirée du niveau, un
  libellé pour chaque niveau.

## [v0.8.9.63] — 2026-10-04

### Couleur « HD audio » lue sur le profil

Premier point d'IE-113, les corrections à faire avant d'extraire les textes
pour la traduction (audit de localisation, constat L-43).

Dans les tableaux de profils (choix et gestion), la colonne « HD audio »
s'allumait quand son libellé valait « oui » : la récidive d'UX-29, sur une
autre colonne. Traduit en « yes », le libellé l'aurait éteinte. Aucun
changement visible en français.

- `tui/common.cellules_profil` lit `preserve_hd_audio`, comme la colonne
  Source lit `delete_source`.
- `tests/test_config.py` : la couleur suit le profil quel que soit le
  libellé, et plus aucune comparaison à « oui »/« non » dans `core/` et
  `tui/`.

## [v0.8.9.62] — 2026-10-04

### Sous-titre forcé désynchronisé en MP4

La VF forcée de *Film J*, sortie en MP4, s'affichait dès les
premières images. Sa première réplique est à 53 min 51 s ; dans la sortie,
à 0 s, et toutes les suivantes collées derrière.

**Défaut de ffmpeg** (8.1.2 et 8.1.3), mesuré : le muxeur MP4/MOV perd les
temps d'une piste `mov_text` dès qu'un silence, avant la première réplique ou
entre deux, dépasse 2³¹ µs (2 147,48 s, 35 min 47 s). Code retour nul. Le
Matroska n'a pas le défaut. Une piste forcée y tombe presque toujours.

- `core/sous_titres.py` : avant une sortie MP4 qui garde des sous-titres
  texte, ils sont extraits en SRT (une lecture de la source). Une piste dont
  un silence dépasse 1 800 s reçoit une réplique invisible (espace
  insécable, 1 ms) par tranche ; les pistes vont alors dans un Matroska
  porteur, langue, titre et drapeaux compris, où la commande les lit à la
  place de la source. Sans long silence, rien ne change.
- Branché sur les trois chemins qui écrivent du MP4 : l'encodage
  (`build_command`), le retrait du DV (`build_strip_mp4`) et le réencodage DV
  (`build_dv_mp4_remux`).
- `SubtitleTrack.default` : le drapeau « par défaut », pour que la piste
  réécrite le garde.
- Mesuré sur le film : FR forcée à 3 231,562 s, et les quatre pistes
  complètes (16, 980, 8 et 1 234 répliques).
- `tests/test_sous_titres_mp4.py`. Spec § 8.6, wiki (`sous-titres`, `ffmpeg`).

## [v0.8.9.61] — 2026-10-04

### Forcer un réencodage Dolby Vision depuis l'assistant

*Film J* (DV 8.1, 3 Mb/s) restait en SKIP dans l'assistant, quoi
qu'on fasse :

- **`F2` à l'étape 4 ne forçait rien.** La décision SKIP partait telle quelle
  à la file, qui la marquait « ignoré ». `F2` vaut désormais la coche du
  navigateur : un SKIP est forcé (`WizardScreen._a_encoder`), et l'étape 4
  annonce la décision forcée et le nom de sortie. Un retrait du DV part tel
  quel.
- **`F6` → HEVC donnait une copie du flux à débit nul.** L'assistant, l'aperçu
  et l'écran des pistes recopiaient chacun leur règle de changement de codec,
  sans `ENCODE_DV` et, pour l'assistant, sans reprendre le débit de la source.
  `decision.choisir_codec` devient la règle unique, la coche forcée comprise :
  H264 retire le DV, HEVC avec le DV conservé passe en `ENCODE_DV` si la
  source s'y prête, une vidéo recopiée malgré tout porte le suffixe de copie.
- `tests/test_dv_reencodage.py`. Spec § 14.0, GUIDE.

## [v0.8.9.60] — 2026-10-04

### « copy indisponible ici » sur une vidéo recopiée

Avant de lancer ffmpeg, la file confronte l'encodeur vidéo de la commande aux
encodeurs sondés au démarrage. Une vidéo recopiée (Dolby Vision conservé sans
réencodage) porte `-c:v copy` : `copy` n'étant pas un encodeur sondé, le
fichier tombait en échec avant même de commencer.

- `encoder.encodeur_a_controler` rend l'encodeur à contrôler, ou rien quand
  la vidéo est recopiée ; `RunScreen` s'en sert à la place d'`encodeur_de`.
- `tests/test_capacites.py`.

## [v0.8.9.59] — 2026-10-04

### Une source Dolby Vision forcée se réencode en DV

*Film J* (DV 8.1, « 4KLight » à 3 Mb/s) passe en SKIP sous
`cinema_4k_dv_quality`, dont la cible 4K est de 12 Mb/s : c'est voulu. Mais
cochée pour forcer l'encodage, la ligne annonçait « → DV (copie) » : le flux
vidéo était recopié, sans réencodage, sous un nom `.hevc-iris`.

- `force_skip_to_encode` (`core/decision.py`) applique la même règle que
  `decide_video` : DV conservé, sortie HEVC et `peut_reencoder_en_dv` vrai →
  `ENCODE_DV`, au débit de la source. La ligne affiche « → HEVC → DV ».
- Quand le réencodage DV est impossible (outils absents, profil 5, 8.4), la
  copie reste, mais avec le suffixe de copie `.dv-iris`.
- `tests/test_dv_reencodage.py`. Spec § 14, GUIDE.

## [v0.8.9.58] — 2026-10-04

### Un lot part dans l'ordre alphabétique

Les fichiers d'un lot s'affichaient et s'encodaient dans un ordre sans
rapport avec la liste du navigateur. La sélection est un ensemble
(`BrowserScreen._selected`) : l'aperçu (`F1`), l'encodage (`F2`) et le collage
(`J`) le parcouraient tel quel, donc dans l'ordre des hachages, différent
d'une session à l'autre.

- `BrowserScreen._cochees` rend les décisions cochées triées comme le tableau
  (même tri que `FileNavigator.list_videos`). Les trois actions passent par
  lui.
- La file conserve cet ordre ; un ajout à un lot en cours se place à la suite,
  et `Ctrl+↑/↓` réordonnent toujours.
- `tests/test_ordre_lot.py`. Spec § 14.7, GUIDE.

## [v0.8.9.57] — 2026-10-03

### Réencodage Dolby Vision en MP4 (IE-108)

Sur le G3, un DV 8.1 en MP4 `hvc1` passe en lecture directe avec le Dolby
Vision ; le même extrait en MKV plante l'appli Jellyfin (IE-75). Or le
réencodage DV (`→ HEVC → DV`) forçait le Matroska, même avec
`container = "mp4"`.

- `FileDecision.needs_mkv` ne fait plus d'exception pour `ENCODE_DV` : la
  règle commune s'applique, MP4 dès que le contenu le permet en `auto`. Le
  profil 7, converti en 8.1 en chemin, est inclus.
- `_encode_dv` (`tui/screens/run.py`) gagne une étape en sortie MP4 :
  mkvmerge écrit un Matroska intermédiaire, que ffmpeg remuxe
  (`core/dovi.py`, `build_dv_mp4_remux` : `-c copy -c:s mov_text -tag:v hvc1
  -strict unofficial -movflags +faststart`). Partir du flux brut ne donne pas
  de `dvcC` ; partir du MKV, si. L'intermédiaire est effacé dans tous les cas.
- Mesuré sur l'extrait Apes (DV 8.1, 2 270 images) : `hvc1`, `dvcC` profil 8
  compat. 1, RPU de 2 270 images relu par `dovi_tool`, SRT en `mov_text`.
  Reste la lecture d'un film entier sur le G3 (IE-78).
- `tests/test_dv_reencodage.py` : le test qui exigeait le MKV devient celui de
  la règle commune ; ajout du profil 7, du contenu qui impose le MKV, et de la
  commande de remux. Spec § 7.4, README (schémas vue d'ensemble et ④), wiki.

## [v0.8.9.56] — 2026-10-03

### Profils livrés : `serie_*` devient `series_*` (IE-112)

Les noms de profils ne se traduiront pas (cadrage de la localisation) : ils
doivent être neutres, et `serie_` était le seul préfixe français. Les six
profils `series_anime`, `series_anime_delete`, `series_basic`,
`series_basic_delete`, `series_hdr` et `series_4k_hdr` remplacent leurs
homonymes dans `data/profiles.default.toml`.

- **Migration au chargement** (`core/profiles.py`, `RENOMMAGES_LIVRES`) : dans
  le `profiles.toml` existant, un ancien nom de profil livré est renommé si le
  nouveau est libre. Ordre et réglages conservés, fichier réécrit une fois.
- Un `serie_*` créé par l'utilisateur garde son nom ; un nom déjà pris bloque
  le renommage plutôt que d'écraser un profil.
- Le profil actif mémorisé suit (`core/config.py`, `get_active_profile`).
- `tests/test_migration_profils.py` ; les tests qui utilisaient `serie_basic`
  comme profil d'essai passent à `series_basic`.

## [v0.8.9.55] — 2026-10-03

### Tolérance de ±10 % sur le débit cible

Une série encodée avec `video_basic_delete`, réaffichée avec tous les
fichiers, était entièrement reproposée au réencodage : HEVC 1080p à 2 100k –
2 514k pour 2 000k visés, et un 720p H264 à 1 505k pour 1 500k, « gain »
annoncé de 1 %. L'encodeur tourne en VBR avec 50 % de marge et dépasse
légitimement sa cible de quelques pourcents ; le CAS 1 comparait en `≥` strict.

- Le CAS 1 ne se déclenche plus qu'au-delà de **la cible + 10 %**
  (`core/decision.py`, `TOLERANCE_DEBIT_PCT`, `debit_au_dessus_de_la_cible`).
  Sous la cible, rien ne change : une source n'est jamais réencodée pour son
  débit.
- La raison affichée suit : « Débit 2514k > 2000k cible +10 % » pour un
  réencodage, « Débit dans la cible ±10 % » pour un SKIP dans la tolérance.
- La tolérance ne touche ni la résolution (CAS 2) ni le codec (CAS 3).
- `tests/test_tolerance_debit.py` ; `tests/test_dv_copie.py` suit le nouveau
  libellé.

## [v0.8.9.54] — 2026-10-03

### Nouveaux profils livrés

`data/profiles.default.toml` reprend tel quel la bibliothèque de profils de
l'auteur : quatorze profils au lieu de dix.

- `serie_anime` en tête — c'est lui qui est actif au premier lancement ; il ne
  supprime pas la source.
- Variantes qui suppriment la source après un encodage réussi :
  `serie_anime_delete`, `serie_basic_delete`, `video_basic_delete`.
- `film_basic`, `film_hdr`, `film_4k_basic` deviennent `movie_basic`,
  `movie_hdr`, `movie_4k_basic` ; `cinema_4k_dv_quality_full` s'ajoute.
- Une **installation neuve** reçoit ces profils au premier lancement. Une
  **mise à jour** ne touche pas le `profiles.toml` existant (ignoré par git,
  donc absent de l'archive de release) : chacun garde ses profils.

## [v0.8.9.53] — 2026-10-03

### Après le lot : « Ne rien faire » par défaut

- **Nouveau choix « Ne rien faire »** dans les options (`F5`, `U`), en tête de
  liste et **par défaut** — la mise en veille l'était jusqu'ici.
- Avec ce choix, `E` pendant l'encodage n'arme rien : un message rappelle où
  choisir une action.
- Choisi pendant un lot où `E` était déjà coché, il désarme : plus d'annonce
  « puis … » dans l'en-tête, pas de compte à rebours, aucun appel au système.
- Une valeur inconnue dans `[energie] action_fin` vaut désormais « rien ».
- Une installation dont `config.toml` porte déjà `action_fin = "veille"`
  garde ce choix : seul le défaut change.

## [v0.8.9.52] — 2026-10-03

### Copier un profil pour en faire un nouveau

- **`C` dans l'écran Profils (`F5`)** : ouvre le formulaire de création avec
  tous les réglages du profil sous le curseur et un nom libre proposé
  (`film_hdr_copie`, puis `film_hdr_copie2`…). On modifie ce qui change,
  `Ctrl+S` enregistre le nouveau profil ; l'original n'est pas touché.
- **Un nom déjà pris est refusé à la création.** Avant, enregistrer un
  « nouveau » profil sous le nom d'un existant fusionnait en silence ses
  valeurs dans ce dernier.
- **Sélecteur de profil (`F4`) élargi** : la largeur comptait 1 caractère de
  marge par colonne au lieu de 2 ; la colonne Source sortait tronquée
  (« ⚠ supp ») avec une barre de défilement horizontale.
- Aide embarquée (`H`), GUIDE § 2.7 et spec § 14 / § 14.9 à jour ;
  `tests/test_copie_profil.py` (nom proposé, copie enregistrée, nom pris refusé).

## [v0.8.9.51] — 2026-10-03

### IRIS ENCODE passe sous licence GPL-3.0-or-later

Le dépôt n'avait aucune licence : public, mais sans cadre pour le réutiliser ni
pour y contribuer. Préalable à la traduction participative (IE-111).

- `LICENSE` : texte de la GNU GPL version 3, déclarée « ou toute version
  ultérieure ».
- README : section 13 « Licence », et `LICENSE` dans la structure des fichiers.
- Spec § 17.3 : licence d'IRIS, compatibilité des dépendances Python, et pourquoi
  les licences des binaires externes (téléchargés, lancés en sous-processus) ne
  s'étendent pas au code. Le build ffmpeg est précisé GPL-3.0.

## [v0.8.9.50] — 2026-10-03

### Le README montre comment IRIS décide

Nouvelle section « Comment IRIS décide, fichier par fichier » sur la page
d'accueil du dépôt : l'arbre de décision complet d'un fichier, en six schémas
Mermaid que GitHub affiche directement.

- Vue d'ensemble, du scan au chemin d'exécution (ffmpeg, dovi_tool, mkvmerge).
- Définition de sortie et palier de débit ; les trois questions qui décident
  d'un réencodage ; les cinq traitements du Dolby Vision (réencodage, copie,
  retrait, HDR10, SDR).
- Audio piste par piste : sélection, copie ou transcodage, débits par nombre
  de canaux et transcodage au débit de la source.
- Sous-titres (langues, PGS doublé) et conteneur (MP4 ou MKV, et pourquoi).
- Tableau des suffixes de sortie, exemples calculés par IRIS lui-même.

Établi sur le code, non sur la spec. Aucun changement de comportement.

## [v0.8.9.49] — 2026-10-03

### Une copie Dolby Vision en MP4 garde son Dolby Vision

Avec `dolby_vision = "dv"`, une source qui ne peut pas être réencodée en
gardant le RPU voit sa vidéo copiée (« → DV (copie) »). Quand cette sortie
partait en MP4, ffmpeg n'y écrivait pas l'enregistrement de configuration
Dolby Vision (`dvcC`) : le RPU restait dans le flux, mais le fichier nommé
`.dv-iris.mp4` n'était que du HDR10 pour le téléviseur (IE-109).

- `-strict unofficial` est ajouté à la commande dans ce cas : ffmpeg 8.1.2
  n'écrit `dvcC` qu'avec lui (mesuré, avec et sans l'option).
- Vérifié sur un extrait DV 8.1 : la sortie MP4 `hvc1` porte profil 8,
  compatibilité 1. Le même format passe en lecture directe avec le logo
  Dolby Vision sur le G3 (IE-75).
- Les `.dv-iris.mp4` déjà produits par ce chemin se réparent par un remux,
  sans réencodage : `ffmpeg -i f.mp4 -map 0 -c copy -tag:v hvc1 -strict
  unofficial sortie.mp4`.

`core/encoder.py` (`build_command`), `tests/test_conteneur.py`. Spec § 6,
wiki `hdr-dolby-vision`.

## [v0.8.9.48] — 2026-10-03

### `HDR10Plus` et `HDR10P` valent `HDR10+` dans les noms

Les releases écrivent le HDR10+ de trois façons ; seule `HDR10+` était
reconnue (IE-81, relevé sur Film C).

- Une sortie SDR retire désormais `HDR10Plus` / `HDR10P` comme `HDR10+` :
  le nom n'annonce plus un HDR10+ que le tone mapping a fait disparaître.
- Un nom qui porte `HDR10Plus` ou `HDR10P` annonce déjà la couche HDR10 : le
  suffixe ne la redit plus (`Film.2160p.HDR10Plus.hdr10-iris` →
  `Film.2160p.HDR10Plus-iris`).
- Au retrait du RPU, la marque reste, comme `HDR10+` : la métadonnée est
  toujours là.

`core/decision.py` (`JETONS_HDR_PLUS`), `tests/test_hdr_audio_nom.py`.
Spec § 8.7, wiki `noms-de-release`.

## [v0.8.9.47] — 2026-10-02

### Un PGS doublé par un SRT de même langue arrive décoché

La règle du PGS forcé (v0.8.9.40, IE-73) s'étend aux sous-titres complets :
quand un rip porte le même sous-titre en SRT et en PGS, le PGS n'est plus
proposé à Jellyfin, qui l'incrusterait et transcoderait la vidéo.

- Sans sélection manuelle, un sous-titre image est décoché quand un
  sous-titre texte de même langue **et de même nature** est retenu : un SRT
  forcé double un PGS forcé, un SRT complet un PGS complet.
- Un SRT forcé ne remplace jamais un PGS complet : il ne couvre que les
  passages étrangers.
- Seul de sa langue et de sa nature, le PGS reste. Le recocher suffit.

`core/decision.py` (`_pgs_doubles`, ex-`_pgs_forces_doubles`),
`tests/test_langues.py`, `tests/test_conteneur.py`. Spec § 8.6, wiki
`sous-titres`.

## [v0.8.9.46] — 2026-10-02

### Filtrer l'accueil : par type d'image, sans les SKIP

Dans un dossier chargé, retrouver les Dolby Vision ou écarter ce qui n'a rien
à faire demandait de lire la liste ligne à ligne.

- `L` filtre par type d'image : Dolby Vision (tous profils, ou un profil
  précis), HDR10 / HLG sans DV, SDR. Le choix ne propose que les types
  présents dans le dossier, avec leur nombre.
- `Z` masque ou réaffiche les fichiers dont la décision est `SKIP`.
- Les deux se cumulent et tiennent d'un dossier à l'autre pendant la session.
  La barre d'état nomme le filtre actif et compte les fichiers masqués.
- Une ligne cochée ne se masque jamais : ce qui partira à l'encodage reste
  visible. `A` ne coche que les lignes affichées.
- `F` et `S` étaient prises ailleurs (une lettre, un sens — UX-12) : d'où
  `L` et `Z`.

`tui/screens/browser.py`, `tests/test_filtre_accueil.py`. Spec § 14.

## [v0.8.9.45] — 2026-10-01

### La colonne Fichier suit la taille de la fenêtre

Sur l'accueil, Fichier prend la place que les autres colonnes laissent, mais
cette largeur n'était calculée qu'à l'entrée dans un dossier. Agrandir la
fenêtre ensuite (plein écran, bord tiré) laissait un vide à droite ; la
réduire poussait Audio hors de l'écran.

- La largeur de Fichier se recalcule à chaque changement de taille de la
  fenêtre, une fois le redimensionnement fini (0,15 s sans nouvel événement).
- Une largeur réglée au clavier (`<` `>`) dans la session reste prioritaire.

`tui/screens/browser.py` (`on_resize`), `tests/test_accueil.py`. Spec § 14.

## [v0.8.9.44] — 2026-10-01

### Des noms de sortie plus sobres : `-iris`, et sans le groupe de la source

Un fichier d'entrée finit souvent par le groupe qui a fait la release
(`Film.1080p.x265-GROUPE`, `Film 1080p - GROUPE`). Ce groupe signait la
source, et la sortie le gardait : `Film.1080p-GROUPE.hevc.IRIS.mkv`. Et la
marque `.IRIS`, en capitales, criait plus qu'elle ne signait.

- Toute sortie finit par **`-iris`** : `Film.1080p.hevc-iris.mkv`,
  `Film.mux-iris.mkv`, `Film.join-iris.mkv`. La caractéristique (`.hevc`,
  `.dv`, `.hdr10`…) reste.
- Le **groupe de la release part**, pour un encodage, une greffe ou une
  jonction. Seulement d'un nom qui porte une marque de release (`1080p`,
  `x265`, `HDR`, `BluRay`, `MULTi`…), et si le dernier terme n'en est pas
  une : `Titre-Film.mkv`, `Titre - Sous-titre.mkv` et `Film.DTS-HD.mkv`
  gardent leur fin.
- L'ancienne marque **`.IRIS` n'est plus reconnue** : ces sorties
  redeviennent des sources ordinaires, et un réencodage garde leur `.IRIS`
  dans le nom (`Film.1080p.hevc.IRIS` → `Film.1080p.IRIS.hevc-iris`).

`core/scanner.py` (`MARQUE_IRIS`, `stem_sans_groupe`, `JETONS_RELEASE`),
`core/decision.py`, `core/muxer.py`, `core/joiner.py`, `tests/test_nom_iris.py`.
Spec § 8.7, guide § 2.1, wiki `noms-de-release`.

## [v0.8.9.43] — 2026-10-01

### La machine ne se met plus en veille au milieu d'un encodage

Windows met la machine en veille après quelques minutes sans clavier ni
souris : il ne voit pas ffmpeg travailler, et un lot de nuit s'arrêtait au
premier film.

- Tant qu'un traitement tourne (encodage, mux, jonction, mesure, recalage),
  IRIS pose une demande d'alimentation, visible dans `powercfg /requests`
  (« IRIS ENCODE : encodage en cours »). L'en-tête affiche « ☾ veille
  bloquée ». L'écran peut toujours s'éteindre.
- La demande est relevée toutes les 5 s, sur les travaux que `F10` annonce
  interrompre : aucun compteur qu'une erreur pourrait déséquilibrer. Si
  l'application meurt, Windows retire la demande lui-même.
- `SetThreadExecutionState` est écarté : il est lié au thread appelant, et
  l'encodage change de thread à chaque fichier.
- Toujours possible : la veille demandée à la main (menu Démarrer, capot
  fermé), la batterie critique.

### Après le lot : veille, veille prolongée ou arrêt

- `E` dans la file d'encodage : une fois **tous** les traitements finis, la
  machine se met en veille, en veille prolongée ou s'éteint, après un compte
  à rebours de 60 s qu'on peut annuler (focus sur Annuler).
- Décoché à chaque nouveau lot. Un lot arrêté par `X` ne déclenche rien.
- L'en-tête l'annonce : « ☾ veille bloquée · puis arrêt ».

### Options

`F5` → `U` : bloquer la mise en veille (activé par défaut), et l'action
d'après lot (veille par défaut). Section `[energie]` de `config.toml`.

Windows seulement. `core/veille.py`, `tui/screens/options.py`,
`tui/screens/fin_lot.py`, `tests/test_veille.py`, spec § 5, § 14.7, § 14.8.

## [v0.8.9.42] — 2026-10-01

### Fenêtre des clés d'API : des boutons, et la case d'OMDb visible

Sur un poste sans clés, la fenêtre s'ouvrait bien, mais rien n'y disait
comment enregistrer : seul `Ctrl+S` le faisait, cité dans la ligne des
raccourcis. Et la case « Ne plus demander » d'OMDb n'apparaissait pas : la
zone des services, plafonnée à 30 lignes pour 36 de contenu, la cachait sous
le pli, sans signe qu'il fallait défiler.

- Boutons **Vérifier et enregistrer** (`Ctrl+S`) et **Plus tard** (`Échap`).
- La zone des services prend la hauteur que laisse le terminal et défile ;
  les boutons restent toujours dans le cadre.
- Fenêtre compactée (boutons « Obtenir une clé » sur une ligne, case sans
  cadre, ligne d'état masquée tant qu'elle est vide) : tout tient dès 40
  lignes, case d'OMDb comprise.

`tui/screens/cles.py`, `tests/test_cles.py`, spec § 14.8, guide § 2.3.

## [v0.8.9.41] — 2026-10-01

### L'audio ne s'interrompt plus quand elle vient d'une autre entrée

*Film K* (VC-1, DTS-HD MA, PGS + SRT) : la lecture s'arrêtait à
32 s, et un saut faisait perdre la synchronisation et le son. Le fichier était
complet, et ffmpeg comme mpv le lisaient sans erreur, mais l'audio était mal
entrelacée. Le muxeur avait écrit la vidéo seule de 31,9 s à 122,6 s, puis
l'audio en bloc, et le retard montait jusqu'à 1 150 s plus loin.

Cause : la passe audio préalable (pistes sans perte + sous-titres) fournit
l'audio par une seconde entrée, tandis que les sous-titres, clairsemés, sont
lus dans la même entrée que la vidéo. Reproduit sur 300 s de la source :
162 s de retard.

- Dès que l'audio vient d'une autre entrée que la vidéo (passe préalable ou
  piste audio greffée), les sous-titres de la source sont lus par une entrée
  à eux, la dernière : 0,2 s d'écart au plus, mesuré sur l'extrait.
- `-max_interleave_delta 0` répare aussi, mais retient en mémoire tout ce qui
  précède la réplique suivante. La piste « forced » de ce film reste muette
  2 168 s, soit environ 1 Go de mémoire. Écarté.
- Coût : une seconde lecture de la source, et seulement dans ce cas.
- Validé sur le film entier : 0,23 s de retard audio au plus.

`core/encoder.py` (`build_command`), `tests/test_prepass_audio.py`, spec
§ 12.1, wiki `audio`.

## [v0.8.9.40] — 2026-09-30

### Un PGS forcé doublé par un SRT forcé n'est plus gardé

Les rips Blu-ray MULTi portent souvent le même sous-titre forcé deux fois, en
SRT et en PGS (Film B, Film A). Jellyfin incruste un sous-titre
image, donc transcode la vidéo, et peut choisir le PGS d'office à cause de son
drapeau. Décision de l'utilisateur (IE-73) : on ne le lui laisse pas.

- Sans sélection manuelle, un sous-titre image forcé est écarté quand un
  sous-titre texte forcé de même langue est retenu, avec ou sans
  `subtitle_languages` dans le profil.
- Seul forcé de sa langue, il reste, même si d'autres sous-titres existent.
- Forcé = drapeau `forced` du conteneur, désormais lu au scan, ou « forced » /
  « forcé » dans le titre (beaucoup de rips ne posent pas le drapeau).
- Une sélection faite à la main dans l'écran des pistes n'est pas touchée.

`core/scanner.py` (`SubtitleTrack.forced`, `is_forced`), `core/decision.py`
(`decide_subtitles`, `_pgs_forces_doubles`), `tests/test_langues.py`, spec
§ 8.6, wiki `sous-titres`.

## [v0.8.9.39] — 2026-09-30

### Le HEVC en MP4 est étiqueté `hvc1`

En MP4, un flux HEVC porte l'étiquette `hev1` ou `hvc1`. ffmpeg écrit `hev1`
par défaut, que les lecteurs Apple refusent. Le test IE-74 sur le LG G3 (deux
paires de fichiers identiques à l'étiquette près, SDR et HDR10) : les quatre en
lecture directe via Jellyfin, sauts quasi instantanés. `hvc1` ne coûte donc
rien au G3 et ouvre les appareils Apple.

- Toute sortie MP4 dont la vidéo est du HEVC reçoit `-tag:v hvc1` : encodage
  `hevc_nvenc`, `libx265`, `hevc_videotoolbox`, ou copie d'une source HEVC.
  H.264 et AV1 ne sont pas concernés, le Matroska non plus.
- Le retrait du Dolby Vision en MP4 aussi.

Vérifié sur un encodage libx265 réel et sur le retrait : `ffprobe` rapporte
`hevc,hvc1`.

`core/encoder.py` (`_sortie_hevc`), `core/dovi.py` (`build_strip_mp4`),
`tests/test_conteneur.py`, spec § 8.6, wiki `conteneurs`.

## [v0.8.9.38] — 2026-09-30

### Une release publiée se voit dans l'heure

La réponse de GitHub était gardée 24 h : une installation qui venait de
vérifier ne voyait pas une release publiée peu après — une v0.8.9.33 ne
proposait pas la v0.8.9.37 sortie trois heures plus tard.

- le cache `.iris_update/release.json` dure **1 h** au lieu de 24 h — un appel
  par heure au plus, loin des 60 que GitHub accorde par IP sans jeton ;
- il retient la version installée qui l'a écrit, et n'est pas cru par une
  autre : une installation mise à jour ou remplacée réinterroge aussitôt.

Les installations antérieures gardent leur ancien updater jusqu'à leur mise à
jour : pour forcer la vérification, supprimer `.iris_update
elease.json`.

`updater.py`, `tests/test_updater.py`, spec § mises à jour, README § 5.2.

## [v0.8.9.37] — 2026-09-30

### Les clés d'API se saisissent dans l'application

Il fallait éditer config.toml pour donner les clés d'OpenSubtitles et d'OMDb
(IE-101). Au lancement, si une clé manque, une fenêtre la demande :

- **Obtenir une clé** ouvre la page du service qui la délivre ;
- on colle la clé — et, pour OpenSubtitles, identifiant et mot de passe
  (masqué) ;
- `Ctrl+S` **vérifie** auprès du service avant d'enregistrer : une clé
  refusée n'est pas enregistrée, la fenêtre dit pourquoi ;
- « Ne plus demander » écarte un service dont on ne veut pas ;
- `Esc` remet à plus tard.

La même fenêtre s'ouvre depuis la gestion des profils (`F5`, puis `K`) pour
changer une clé. Les messages d'erreur d'OpenSubtitles y renvoient, et une clé
refusée (403) est nommée comme telle.

Vérification d'OpenSubtitles : seule la connexion contrôle la clé — la
recherche accepte une clé inventée *(mesuré)*. Sans compte, on se connecte
avec un compte inventé, pour ne pas consommer les tentatives d'un compte réel.

`core/cles.py`, `tui/screens/cles.py`, `tui/app.py` (`demander_cles`),
`tui/screens/config.py`, `core/opensubtitles.py`, `core/config.py`,
`tests/test_cles.py`, GUIDE § 2.3 et 2.7, README § 9.

## [v0.8.9.36] — 2026-09-30

### La file se réordonne

Dans la vue des encodages, `Ctrl+↑` / `Ctrl+↓` avancent ou reculent d'un rang
le fichier en attente sous le curseur, `Suppr` le retire de la file (IE-100).
Le fichier en cours et ceux qui sont finis ne bougent pas : un message le dit.

`tui/screens/run.py` (`_deplacer`, `action_retirer`), `tui/screens/aide.py`,
`tests/test_arret_encodage.py`, GUIDE § 2.6.

## [v0.8.9.35] — 2026-09-30

### L'en-tête annonce la file

Tant qu'un lot d'encodage existe, l'en-tête porte au centre, sur tous les
écrans, l'état de la file et la touche pour y aller (IE-100) : « F12
Encodages en cours · 1/3 · 42 % », puis « F12 Lot terminé » ; depuis la vue
des encodages, « F12 Fichiers ». Rafraîchi chaque seconde, comme l'horloge.

`tui/widgets/entete.py` (`format_title`), `tui/app.py` (`etat_file`),
`tui/screens/run.py` (`avancement`), `tests/test_arret_encodage.py`.

## [v0.8.9.34] — 2026-09-30

### Une file d'encodage : la navigation reste libre

Un encodage bloquait l'application jusqu'à sa fin (IE-100). `F2` — accueil,
aperçu, pistes, recalage, assistant — met désormais les fichiers dans **une
file** qui démarre dès sa première entrée et les traite dans l'ordre. Pendant
qu'elle tourne, on revient aux fichiers et `F2` ajoute à la suite ; `F12`
bascule entre les fichiers et la file (`F11` est prise par Windows Terminal).

- Le lot vit dans son propre mode Textual : quitter sa vue le suspend sans le
  démonter, ffmpeg continue. `⌫`, `Esc` et `Ctrl+Home` rendent la navigation
  sans rien arrêter ; **`X` arrête tout**, après confirmation.
- Doublon refusé avec un message ; décision copiée à l'ajout, ses réglages
  figés ; fichiers confiés décochés sur l'accueil.
- Le bilan d'un lot fini attend d'être vu, puis s'efface en quittant la vue ;
  hors de la vue, une notification annonce la fin.
- `Ctrl+D` refuse un fichier en file ; `F10` annonce les fichiers en attente.
- L'en-tête de la vue ne cite plus le profil actif : les fichiers d'un lot
  peuvent venir de profils différents.

`tui/app.py` (`encoder`, `action_encodages`, modes), `tui/screens/run.py`
(`ajouter`, verrou, `X`), `tui/common.py` (`confier_a_la_file`),
`tui/screens/browser.py`, `dryrun.py`, `tracks.py`, `sync.py`, `mux_run.py`,
`wizard.py`, `aide.py`, `tests/test_arret_encodage.py`, GUIDE § 2.6.

## [v0.8.9.33] — 2026-09-30

### Le profil sans crochets sur l'écran des pistes

La barre d'état des pistes écrivait encore « Profil : [serie_basic] », oubli
d'UX-13. Le script de captures cherchait le fichier donneur sans son icône
(UX-22) : les prises du mux et de l'encodage échouaient.

`tui/screens/tracks.py`, `tests/shots_tui.py`.

## [v0.8.9.32] — 2026-09-30

### La fiche AlloCiné désigne le bon film

« Film.D.2025… » ouvrait « Autre Film (2025) », une
fiche réduite au titre (UX-24). Le choix parmi les résultats d'autocomplétion
gardait le premier, sauf si l'année figurait dans le libellé — elle n'y figure
jamais, elle est dans `data.year` —, et AlloCiné place en tête un film mis en
avant. Les séries n'étaient jamais retenues : AlloCiné les rend en `series`,
le code n'acceptait que `tvseries`.

- `choisir_allocine()` compare le titre au libellé français **et** au titre
  original (sans accents ni ponctuation), l'année départage.
- La fiche dit sur quoi repose le choix — « titre et année », « titre », ou
  « incertaine » en orange — et garde son lien en bas pour vérifier.

Éprouvé contre AlloCiné : Film D (2025), Film O (1995),
Film P (2016), fiches complètes.

`core/meta.py` (`choisir_allocine`, `MovieMeta.confiance`),
`tui/screens/meta_popup.py`, `tests/test_revue_code.py`.

## [v0.8.9.31] — 2026-09-30

### La commande du mux ne prend plus l'écran

La commande mkvmerge brute occupait tout le bas de l'écran de mux (UX-26). Elle
est repliée : chemins absolus réduits à leur nom de fichier — le dossier est
celui de la source —, zone limitée à quatre lignes. Aucun journal fichier
n'étant branché sur cet écran, la commande complète n'est pas renvoyée
ailleurs.

`tui/screens/mux_run.py` (`commande_courte`), `tests/test_muxer.py`.

## [v0.8.9.30] — 2026-09-30

### L'explorateur du donneur ressemble à l'accueil

Le choix du fichier donneur n'avait ni icônes ni tailles, remontait par une
ligne « .. », et appelait `↵` « Ouvrir / Choisir » (UX-22). Il prend les
conventions de l'accueil : 📁 dossier, 🎬 vidéo, 📄 piste isolée (`.srt`,
`.ac3`…), colonne Taille, `⌫` pour remonter, `↵` « Ouvrir ». `Esc` annule.

`tui/screens/donor_picker.py`, `tests/test_modales.py`, `tests/smoke_tui.py`.

## [v0.8.9.29] — 2026-09-30

### Le formulaire de profil a une casse

Le formulaire écrivait ses libellés techniques en minuscules — `id`,
`preset`, `traitement`, « 720p kbps » — sous des titres de section en
capitales, sauf « Identifiant » ; l'en-tête disait « Edition » sans accent
(UX-23). Titres de section en capitales, « IDENTIFIANT » compris ; libellés en
casse de phrase, unité entre parenthèses : « Identifiant », « Débit 1080p
(kbps) », « Preset », « Traitement », « Mode HDR10 », « Conteneur »,
« Stéréo (kbps) ». L'en-tête dit « Édition — serie_basic ».

`tui/widgets/profile_form.py`, `tui/screens/config.py`,
`tests/test_profile_form.py`.

## [v0.8.9.28] — 2026-09-30

### Une donnée, une forme

Les mêmes données s'affichaient sous des formes différentes (UX-21) :
« 1920x1080 » sur l'accueil, « 1920×1080 » dans l'assistant ; une langue
inconnue « — » au recalage, « ? » ailleurs ; « subrip » (ffprobe) ou
« SubRip/SRT » (mkvmerge) selon l'outil qui avait lu la piste ; un WebVTT
« unknown ».

- `nom_codec()` ramène les noms de mkvmerge à ceux de ffprobe, et « unknown »
  à « ? » ; `langue_affichee()` rend « ? » pour une langue absente. Pistes,
  donneur, assistant, recalage, aperçu les utilisent.
- Les résolutions s'écrivent « 1920x1080 » partout, messages de jonction
  compris.

Constat au passage : ffprobe 8.1.2 ne lit pas un WebVTT muxé par mkvmerge 102
(`codec_name=unknown`). L'affichage le dit « ? » ; la copie par ffmpeg reste à
vérifier (wiki, questions ouvertes).

`tui/common.py` (`nom_codec`, `langue_affichee`), `tui/screens/donor_picker.py`,
`tracks.py`, `wizard.py`, `sync.py`, `dryrun.py`, `core/joiner.py`,
`tests/test_barres.py`, wiki.

## [v0.8.9.27] — 2026-09-30

### Les profils ont une seule présentation

Le choix du profil (`F4`) et leur gestion (`F5`) montraient les mêmes profils
sous deux formes (UX-13) : « DV » / « Dolby V. », « HD audio » / « HD Audio »,
« Source » / « Suppr. », la 4K lue « → 1080p » d'un côté et « 3500k » de
l'autre, le nom entre crochets d'un seul côté ; le bandeau d'accueil l'écrivait
en capitales (`SERIE_BASIC`), et `F5` « Gérer » ouvrait « Configuration —
Profils d'encodage ».

- Une définition commune (`PROFIL_COLONNES`, `cellules_profil`,
  `largeurs_colonnes`) sert aux deux écrans : Profil, 1080p, 4K (« → 1080p »
  quand elle est ramenée, son débit quand elle est gardée), Dolby V., Preset,
  HD audio, Source (« garder » / « ⚠ suppr. »).
- Le nom s'écrit comme il se choisit, sans crochets ni capitales, bandeau
  d'accueil compris.
- L'écran de `F5` s'intitule « Gérer les profils ».

`tui/common.py`, `tui/screens/profile_picker.py`, `config.py`, `browser.py`,
`tests/test_config.py`.

## [v0.8.9.26] — 2026-09-30

### Les nombres s'accordent

« 1 fichiers », « 1/1 terminés », et « (s) » partout (UX-15). `core/texte.py`
porte l'accord — `accorde()` pour la forme, `pluriel()` pour « nombre + forme »
— et toutes les barres et messages qui comptaient passent par lui : accueil,
aperçu, mux, recalage, assistant, encodage, OpenSubtitles, jonction. Un test
refuse le retour d'un « (s) » dans un texte affiché. Au passage, les messages
de la jonction disaient encore « parties à coller » et « fichier collé ».

`core/texte.py`, `core/joiner.py`, `tui/screens/browser.py`, `dryrun.py`,
`mux_run.py`, `opensubtitles.py`, `run.py`, `sync.py`, `wizard.py`,
`tests/test_barres.py`, `tests/test_volumes.py`.

## [v0.8.9.25] — 2026-09-30

### Les décisions de piste parlent une seule langue

Sur l'écran de l'assistant, l'audio disait « → copy » et les sous-titres
« copie » ; les pistes disaient « → MKV copy » ; l'encodage « SUCCÈS » et
« ERREUR » en capitales, à côté de « en attente » et « ignoré » (UX-09).

- Audio : « → copie » ; sous-titres de l'assistant : « → copie » ; écran des
  pistes : « → copie MKV » / « → copie MP4 ».
- États d'encodage : « terminé » et « échec : … », en minuscules.

« ← SKIP » reste tel quel, par décision : terme court et connu.

`core/decision.py`, `tui/screens/tracks.py`, `wizard.py`, `run.py`,
`tests/test_audio_hd.py`.

## [v0.8.9.24] — 2026-09-30

### L'assistant ne dit ses touches qu'une fois

Sous chaque étape, une ligne d'aide redisait le pied de page avec d'autres mots
— « Espace garde ou écarte » face à « ␣ Garder », « F9 Présenter un fichier »
face à « F9 Ajouter », « ↵ Lancer le choix recommandé » face à « ↵ Continuer »
(UX-11). Le pied de page porte seul les touches, avec le libellé propre à
l'étape : « Garder / écarter » (décision), « Présenter un fichier » et
« Retirer la dernière » (pistes), « Lancer le recommandé » (lancer), « Retour à
la liste » (terminé). La ligne d'aide ne sert plus qu'aux notes de mesure.

`tui/screens/wizard.py` (`_LIBELLES_ETAPE`, `_actions_etape`),
`tests/test_touches.py`, `tests/smoke_tui.py`.

## [v0.8.9.23] — 2026-09-30

### Une seule notation de touches

Quatre notations coexistaient (UX-10) : le pied de page en glyphes (« ⇧Tab »,
« ↵ », « ␣ »), le guide `H` en toutes lettres (« SHIFT+TAB », « ENTER »,
« ESPACE »), le recalage en « Shift+↑/↓ » et « 's' », le bandeau d'accueil en
crochets (« [W] », « [F4] », « [</>] »). Tout passe par `touche()` :

- le guide `H` écrit les touches comme le pied de page (`touche_longue` et sa
  table sont retirées) ;
- `touche()` connaît `⇧↑`, `⇧↓`, `Ctrl+↑`, `Ctrl+↓` ;
- les messages du recalage citent `F`, `G`, `C`, `M`, `V`, `K` sans
  apostrophes ; le bandeau d'accueil écrit `W` et `F4`, les barres d'état
  « Col : Fichier  </> ».

Un test refuse une touche entre crochets ou entre apostrophes dans un texte
affiché.

`tui/common.py`, `tui/screens/aide.py`, `browser.py`, `dryrun.py`, `tracks.py`,
`sync.py`, `core/sync.py`, `tests/test_touches.py`, `tests/test_aide.py`,
`tests/test_sync.py`.

## [v0.8.9.22] — 2026-09-30

### Une seule forme de barre d'état

Trois séparateurs coexistaient dans les barres d'état : « · » sur l'accueil et
l'aperçu, « ── » sur le recalage, le mux et l'encodage, des blancs doublés sur
les pistes (UX-14). Toutes passent par `barre_etat()` : « Titre — élément ·
élément ». Un test refuse le retour de « ── » dans un texte affiché.

Au passage, `R` s'annonce « Encoder le dossier » dans le pied de l'accueil,
comme tranché en UX-08 (il restait « Récursif »).

`tui/common.py` (`barre_etat`), `tui/screens/browser.py`, `dryrun.py`,
`mux_run.py`, `run.py`, `sync.py`, `tracks.py`, `join.py`, `config.py`,
`tests/test_barres.py`.

## [v0.8.9.21] — 2026-09-30

### `T` Pistes s'annonce sur l'accueil

`T` ouvre l'écran des pistes quel que soit le mode, et c'est le seul accès aux
pistes en mode assistant, où `↵` ouvre l'assistant — mais la touche était
cachée du pied de page (UX-25). Elle y figure désormais, après `W`.

`tui/screens/browser.py`.

## [v0.8.9.20] — 2026-09-30

### Un nom par action

L'action d'encoder avait cinq noms — Run, Lancer, Encoder, Run récursif,
Encodage — et « Dry-run » restait en anglais (UX-08). Tranché :

- **Encoder** partout : `F2` de l'accueil, des pistes et de l'aperçu ; l'écran
  de progression s'appelle **Encodage** ;
- **Encoder le dossier** pour l'encodage récursif (`R`) ;
- **Aperçu** au lieu de « Dry-run » (`F1`, titre et bandeau de l'écran) ;
- **Joindre** / **Jonction** au lieu de « Coller » / « Collage » : touche,
  écran, colonne, messages de refus et d'avancement.

Les noms internes (classes, actions, `.join.IRIS`) ne changent pas. Ces
termes serviront de base au glossaire français → anglais (IE-85).

`tui/screens/browser.py`, `dryrun.py`, `tracks.py`, `sync.py`, `mux_run.py`,
`join.py`, `recursive_confirm.py`, `aide.py`, `tui/app.py`, `core/joiner.py`,
GUIDE, README, spec § 9bis et 14.

## [v0.8.9.19] — 2026-09-30

### Une lettre, un sens

Des écrans voisins donnaient à la même lettre des sens opposés (UX-12) : `M`
mesurait sur le recalage et muxait dans l'assistant, `S` montrait les plages
ou passait le fichier en cours d'encodage, `A` forçait un candidat ou cochait
tout.

- Assistant, étape Lancer : `F3` muxe, `F2` encode — comme sur le recalage
  (étaient `M` et `E`).
- Recalage : `G` montre les plages (était `S`), `F` force le meilleur
  candidat d'une mesure refusée (était `A`). `O` a été écarté : il ouvre
  OpenSubtitles sur l'écran du fichier donneur, voisin du recalage.

Un test vérifie que `M`, `S`, `A`, `F`, `G` et `O` n'ont qu'une action dans
toute l'application.

`tui/screens/wizard.py`, `tui/screens/sync.py`, `core/sync.py`,
`tests/test_touches.py`, `tests/test_sync.py`, GUIDE § 2, 4.

## [v0.8.9.18] — 2026-09-30

### Une touche de fonction, un seul sens

`F6` voulait dire Coller sur l'accueil et Codec partout ailleurs ; `F7`
AlloCiné ou Débit, `F8` IMDB ou Suppr. source, `F3` Récursif ou Muxer (UX-07).
Les touches de fonction suivent désormais une table unique : `F1` dry-run,
`F2` action principale, `F3` muxer, `F4` profil, `F5` gérer, `F6` codec, `F7`
débit, `F8` suppression de la source, `F9` piste externe, `F10` quitter.

Ce qui n'existait que sur l'accueil passe sur des lettres :

- `R` — encoder récursivement le dossier sous le curseur (était `F3`) ;
- `J` — **joindre** les parties cochées (était `F6`, « Coller ») ;
- `I` — la fiche du film, qui s'ouvre sur AlloCiné ; `Tab` bascule sur IMDB
  et revient (étaient `F7` et `F8`).

Un test tient la table : une touche de fonction qui prendrait un autre sens
sur un écran le fait échouer.

`tui/screens/browser.py`, `tui/screens/meta_popup.py`, `tui/screens/join.py`,
`tui/screens/recursive_confirm.py`, `tui/screens/aide.py`,
`tests/test_touches.py`, `tests/test_modales.py`, GUIDE § 2.1, 2.1bis, 3.2.

## [v0.8.9.17] — 2026-09-30

### L'alerte de suppression ne dépend plus du mot « oui »

La gestion des profils (`F5`) mettait la colonne Suppr. en orange en testant
`"oui" in libellé` (UX-29) : traduit, le libellé ne déclencherait plus
l'alerte. Le style se lit sur `delete_source` du profil (`style_suppr`).
Aucun changement visible.

`tui/screens/config.py`, `tests/test_config.py`.

## [v0.8.9.16] — 2026-09-30

### Les colonnes fixes tiennent leur en-tête

Les tables non redimensionnables fixaient leurs largeurs au caractère près :
« Langue » en 7 sur l'écran OpenSubtitles ne tiendra pas « Language », et
Textual rogne l'en-tête sans ellipse (UX-28). Toute colonne nommée à largeur
figée passe par `largeur_entete()`, qui la relève à la longueur de son libellé
à l'exécution. Un test refuse désormais toute largeur écrite en dur pour une
colonne nommée. Aucun changement visible en français.

`tui/common.py` (`largeur_entete`), `tui/screens/donor_picker.py`,
`opensubtitles.py`, `run.py`, `sync.py`, `tracks.py`, `wizard.py`,
`tests/test_troncature.py`.

## [v0.8.9.15] — 2026-09-30

### La colonne Taille tient la taille d'un film

Le dry-run affichait « 34.6 … » (UX-20) : sa colonne Taille n'avait pas de
plancher de contenu, et une largeur de six avait été persistée. `taille` entre
dans `COLUMN_MIN_WIDTHS` à 8 — « 999.9 Go » —, pour l'accueil comme pour le
dry-run, et vaut à la relecture d'une largeur déjà enregistrée.

`core/config.py`, `tests/test_troncature.py`.

## [v0.8.9.14] — 2026-09-30

### L'accueil tient dans l'écran

En 160 colonnes, Audio sortait de l'écran (UX-19) : mesurée en rendu réel, la
table occupait 188 caractères quelle que soit la largeur du terminal. Fichier
était fixé à 50, et le calcul ignorait la marge d'un caractère de chaque côté
de chaque cellule — le plafond d'élargissement d'IE-29 aussi, qui laissait
passer 24 colonnes de trop.

- Fichier prend la place que les autres colonnes laissent, sur l'accueil comme
  sur le dry-run, sauf largeur réglée au clavier dans la session. À 160
  colonnes, la table occupe 158 caractères, barre de défilement comprise.
- Le total compte les marges des cellules, les colonnes hors cycle et la barre
  de défilement ; le plafond de `>` en tient compte.
- La colonne active se repère à son en-tête **en vidéo inverse**. Le repère
  « ◄► » coûtait trois caractères à chaque colonne depuis la v0.8.9.13.

`tui/mixins.py` (`resize_header`, `resize_remplissage`, `MARGE_CELLULE`),
`tui/screens/browser.py`, `tui/screens/dryrun.py`, `tui/screens/tracks.py`,
`tui/screens/aide.py`, `tests/test_troncature.py`, `tests/test_colonnes.py`.

## [v0.8.9.13] — 2026-09-30

### Une colonne tient son en-tête

Les planchers de largeur ne tenaient compte que du contenu ; Textual rogne un
en-tête trop long sans ellipse, et le marqueur « ◄► » de la colonne active
ajoute trois caractères (UX-27). Sur l'accueil, « Dolby V. ◄► » tenait en 8,
« Débit ◄► » et « Codec ◄► » en 6. Le plancher vaut désormais au moins
`len(en-tête) + 3`, calculé depuis le libellé à l'exécution — il tiendra dans
toute langue. Il s'applique à la construction des tables de l'accueil, du
dry-run et des pistes, et au rétrécissement au clavier. L'accueil y gagne neuf
colonnes (Taille, Durée, Débit, Codec, Dolby V.), à reprendre sur le nom de
fichier : c'est UX-19.

`tui/mixins.py` (`resize_plancher`, `resize_largeur`), `tui/screens/browser.py`,
`tui/screens/dryrun.py`, `tui/screens/tracks.py`, `tests/test_troncature.py`.

## [v0.8.9.12] — 2026-09-29

### Une ligne SKIP cochée montre ce qui sera fait

Cocher une ligne `← SKIP` puis `F2` l'encodait (`force_skip_to_encode`), sans
que la colonne Décision le montre (UX-18). Dès la coche, la ligne affiche la
décision forcée — `→ HEVC`, `→ H264` —, en orange d'alerte, avec l'estimation
et l'ETA correspondantes, et une notification le dit. Même traitement pour une
ligne `→ HDR10` (retrait du Dolby Vision), que la coche fait aussi réencoder.
Décocher rend la décision automatique.

`tui/screens/browser.py` (`_est_forcee`, `_row_cells`, `_update_row_check`,
`_annoncer_forcees`), `tests/test_arret_encodage.py`, § 14.1 de la spec.

## [v0.8.9.11] — 2026-09-29

### Les touches sans effet le disent

`F1`/`F2` sans rien de coché, `F2` du dry-run sans ligne à réencoder ne
faisaient rien, sans un mot (UX-17). Une notification dit pourquoi, et comment
cocher.

`tui/screens/browser.py` (`_refus_sans_selection`), `tui/screens/dryrun.py`,
`tests/test_arret_encodage.py`.

## [v0.8.9.10] — 2026-09-29

### La fin d'un encodage dit la suite

Lot fini, le pied proposait encore Pause et « Passer le fichier », et la zone
du bas disait seulement « Terminé. » (UX-16). Le pied ne garde que la
navigation ; la zone fait le bilan — réussis, en échec, ignorés — puis donne le
chemin de chaque sortie. L'état d'une ligne perd son « ✓ »/« ✗ », déjà dans la
colonne d'icône.

`tui/screens/run.py` (`_resume`, `_on_all_done`), `tests/test_arret_encodage.py`.

## [v0.8.9.9] — 2026-09-29

### Quitter dit ce qui tourne vraiment

La confirmation annonçait « L'encodage en cours sera interrompu » même sans
encodage, et taisait une mesure ou un mux (UX-06). Elle liste désormais ce qui
tourne — encodage, mux, collage, mesure, recalage — d'après les workers actifs,
ou « Aucun traitement en cours ». Et elle tient parole : quitter arrête
l'encodage, le mux ou le collage et efface sa sortie partielle ; ffmpeg ou
mkvmerge ne survivent plus à l'application.

`tui/app.py` (`travaux_en_cours`, `_on_quit_answer`), `tui/screens/quit.py`,
`_interrompre()` extrait dans `mux_run.py` et `join.py`,
`tests/test_arret_encodage.py`.

## [v0.8.9.8] — 2026-09-29

### L'accueil suit un encodage

Revenu d'un encodage, l'accueil n'était ni relu ni décoché (UX-04) : les
sorties n'apparaissaient pas, et `F2` relançait le même lot. L'écran d'encodage
inscrit son lot dans `app.lots_encodes` ; l'accueil, revenu au premier plan,
décoche les fichiers réussis et relit le dossier. Un fichier en échec ou
interrompu reste coché. Vérifié sur l'application réelle : accueil → `F2` →
encodage → `⌫`, la sortie apparaît et la sélection est vide.

`tui/app.py`, `tui/screens/run.py`, `tui/screens/browser.py`
(`on_screen_resume`, `sources_reussies`), `tests/test_arret_encodage.py`.

## [v0.8.9.7] — 2026-09-29

### Formulaire de profil : un débit hors liste n'est plus perdu

`serie_basic` et `serie_anime` règlent leur 4K à 3500k, que la liste ne
propose pas (UX-03). Le champ restait vide, la conséquence affichait « ramené à
Select.NULLk en 4K », et `dump()` rendait `Select.NULL`. `Ctrl+S` le plaçait
dans le profil **en mémoire** ; l'écriture de `profiles.toml` échouait alors,
`tomli_w` refusant cette valeur, et le fichier gardait 3500 — le « chemin non
identifié » de la revue. La garde testait `Select.BLANK`, qui ne vaut plus que
`False` sous Textual 8.

- Une valeur hors liste s'ajoute à la liste, à sa place (`_avec_valeur`).
- `_est_vide()` reconnaît `Select.NULL` et `Select.BLANK`.

`tui/widgets/profile_form.py`, `tests/test_profile_form.py`, § 14.8 de la spec.

## [v0.8.9.6] — 2026-09-29

### `↵` ne lance plus l'encodage depuis le dry-run

Partout ailleurs, `↵` ouvre ou valide ; dans le dry-run, elle lançait des
heures d'encodage sans rien demander (UX-05). La touche n'y est plus liée :
seule `F2`, affichée dans le pied de page, lance.

`tui/screens/dryrun.py`, `tests/test_arret_encodage.py`, § 14.6 de la spec.

## [v0.8.9.5] — 2026-09-29

### Quitter un encodage en cours se confirme

Une frappe pouvait jeter des heures de travail (UX-01, UX-02) :

- `⌫`/`Esc` arrêtaient ffmpeg et effaçaient la sortie partielle **sans
  confirmation** ;
- `Ctrl+Home` dépilait l'écran et **laissait ffmpeg tourner**, invisible.

Les trois touches ouvrent désormais la même confirmation (« Arrêter » /
« Continuer », focus sur Continuer), qui dit combien de fichiers du lot ne
seront pas encodés. Confirmer arrête **le lot entier** :

- le processus en cours, ffmpeg **ou mkvmerge** (le mux préalable et le remux
  DV n'étaient jusqu'ici arrêtables par aucune touche) ;
- tout ce qui aurait suivi : chaque démarrage passe par `_demarrer()`, qui
  relit le drapeau `_abandon` après avoir lancé le processus. Un arrêt entre
  deux étapes coupe la suivante dès son départ ;
- la sortie du fichier interrompu est effacée une fois le processus sorti —
  jamais celle d'un fichier qui a fini juste avant l'arrêt (code 0). Pas en
  fin de boucle : la boucle enchaîne par un nouveau worker, et celui d'un
  écran déjà dépilé ne démarre pas toujours — le test l'a montré.

Lot terminé, `⌫` et `Ctrl+Home` repartent sans rien demander.

Au passage, l'intermédiaire d'un mux préalable échoué ou interrompu est effacé :
il pèse le poids du film et restait sur le disque.

`tui/screens/run.py` (`_demarrer`, `_arreter`, `_interrompre`, `_confirmer_arret`),
`tests/test_arret_encodage.py`, § 14.7 et § 14.11 de la spec, GUIDE § 2.6 et § 5.

## [v0.8.9.4] — 2026-09-28

### Le dégradé de la colonne Estim. se lit plus tôt

Le vert profond était sombre, et l'échelle linéaire laissait les écarts
modestes près du gris.

- **Zone grise élargie à ±5 %** (écart affiché) : un écart de cet ordre tient
  de l'incertitude de l'estimation.
- **Teintes éclaircies**, et colorées dès la sortie de la zone grise : un gain
  va du vert clair au vert vif, une perte de l'orange clair à l'orange sombre
  des alertes. Le jaune disparaît.
- **Progression logarithmique** entre le seuil et ±100 % : −30 % fait déjà
  plus de la moitié du chemin vers la teinte pleine.

`tui/screens/browser.py` (`_teinte_estimation`, `_SEUIL_NEUTRE`, `_COURBURE`,
`_TEINTE_*`), `tests/test_sorties_visibles.py`, § 14.1 de la spec.

## [v0.8.9.3] — 2026-09-28

### Redimensionner les colonnes ne relit plus le disque

Sur un partage réseau, chaque `<` ou `>` de l'accueil mettait plusieurs
secondes à s'afficher. Le redimensionnement reconstruit la table, et chaque
ligne relisait la taille de son fichier — deux `stat()` par fichier et par
frappe, un aller-retour SMB chacun. Mesuré : 30 lectures pour 3 fichiers et
5 frappes.

- La taille est relevée une fois, par le worker de scan (hors du fil de
  l'interface), et gardée par l'écran (`BrowserScreen._tailles`).
- `_estimate_output_bytes(dec, taille_source)` la reçoit au lieu de relire.

### `Ctrl+Home` ramène aux volumes

Il ramenait au dossier de travail ; il ramène à la vraie racine, la liste des
volumes du système — depuis n'importe quel écran, **et depuis l'accueil
lui-même**, où la touche ne faisait rien. La sélection est vidée.

- `FileNavigator.aller_aux_volumes()` ; `retour_accueil()` l'appelle après
  le dépilage.
- Entrer dans un volume depuis la liste n'empile plus le dossier d'avant :
  `⌫` à la racine du volume retombe sur les volumes, et non sur le dossier
  ouvert au lancement.

### `Tab` sur l'écran des volumes faisait tomber l'application

Pressé avant que la liste soit chargée, il reconstruisait la table et posait
la ligne « dossier vide » des fichiers, dix cellules, dans une table de quatre
colonnes. Les colonnes des volumes ne se redimensionnent plus. Le smoke test
échouait déjà là (étape 7).

- `tests/test_accueil.py` : six tests, dont le comptage des `stat()`.

## [v0.8.9.2] — 2026-09-26

### Un pilote NVIDIA trop ancien pour ffmpeg est nommé au lancement

Sur un poste réinstallé (RTX A4500, pilote 597.16), `hevc_nvenc` avait disparu
sans explication : le picker disait « ✗ indisponible ici », et le refus d'un
fichier parlait d'AV1 et de RTX 40. La vraie cause était dans la sortie de la
sonde, jetée :

```
Driver does not support the required nvenc API version. Required: 13.1 Found: 13.0
The minimum required Nvidia driver for nvenc is 610.00 or newer
```

Chaque build de ffmpeg embarque une version de l'API NVENC ; en dessous du
pilote qu'elle exige, **tout** NVENC est refusé. Mesuré : ffmpeg git du
2026-09-25, gyan.dev 8.1.2 et BtbN n9.0 refusent ; BtbN n8.1.3 passe.

- `sonder_encodeurs(..., refus=)` garde la sortie d'erreur des encodeurs refusés.
- `alerte_pilote_nvenc()` en tire le pilote exigé et les deux versions d'API ;
  le message est notifié au lancement (« Carte graphique ») et repris au refus
  d'un fichier NVENC.
- `diagnostiquer()` reconnaît la même cause pendant un encodage, avant le
  générique « could not open encoder ».
- GUIDE § 4.13 : le symptôme et les deux sorties (pilote ou ffmpeg).
- `tests/test_capacites.py` : quatre tests, sur les sorties relevées.

## [v0.8.9.1] — 2026-09-24

### IRIS ENCODE se met à jour depuis sa dernière release

Au lancement, avant d'ouvrir l'application, `launch.bat` demande à GitHub la
dernière release publiée (celle marquée « Latest », jamais un état
intermédiaire de `main`). Si elle est plus récente que la version installée :

```
  Mise à jour disponible : v0.8.9.1 → v0.9.0.0
  Installer maintenant ? [O/n]
```

`Entrée` installe, puis le lanceur se relance sur la version neuve, ses
dépendances revérifiées. Réglage dans `config.toml` :

| `[updates] app =` | Effet |
|---|---|
| `"ask"` (défaut) | demander, `O` présélectionné |
| `"auto"` | installer sans demander |
| `"off"` | ne rien vérifier, aucun appel réseau |

**Ce qui protège l'installation**

- L'archive est vérifiée contre l'**empreinte SHA256** que GitHub publie avec
  chaque fichier de release. Une release sans empreinte n'est pas installée.
- `config.toml`, `profiles.toml`, `bin/`, `.venv/` ne sont **jamais** touchés :
  une archive qui voudrait y écrire est refusée en bloc, comme une archive qui
  sortirait du dossier ou dont la version ne serait pas celle annoncée.
- Tout fichier remplacé est d'abord **sauvegardé** dans `.iris_update/` ; au
  moindre échec, la version précédente est restaurée.
- Un **manifeste** des fichiers livrés permet de retirer, à la mise à jour
  suivante, ce qu'une version ne livre plus.
- **Rien n'empêche le démarrage** : hors ligne, API en erreur, archive
  refusée, l'application s'ouvre dans sa version actuelle.
- Un dossier **cloné avec git** n'est jamais mis à jour ainsi.
- GitHub n'est interrogé qu'**une fois par jour** (60 appels par heure sans jeton).

**La relance tient dans un seul bloc.** cmd.exe lit un `.bat` au fil de
l'exécution, par position : remplacé pendant qu'il tourne, la suite est lue
dans le nouveau fichier à l'ancienne position, et un fragment de ligne s'exécute
comme une commande. Mesuré, puis évité : l'appel et la relance vivent dans un
bloc `( )`, que cmd lit en entier avant de l'exécuter.

**Vérifié contre GitHub** : une installation qui se croyait en 0.8.8.0 a lu la
release v0.8.9.0, l'a téléchargée, a validé son empreinte, puis l'a
**refusée** : elle ne contient pas encore `updater.py`, et l'installer aurait
retiré le mécanisme de mise à jour. Fichiers personnels intacts.

> **Depuis la v0.8.9.0 ou avant**, cette version s'installe une dernière fois à
> la main (archive extraite par-dessus le dossier). Les suivantes se font seules.

`updater.py`, `launch.bat`, `core/config.py` (`[updates] app`), `.gitignore`
(`.iris_update/`), `tests/test_updater.py` (41 tests), § 3.1.2 de la spec,
README § 5.2, GUIDE § 0. Wiki : entité `github`, piège des `.bat` dans
`sous-processus`.

## [v0.8.9.0] — 2026-09-24

**Release.** Rassemble les sept incréments 0.8.8.11 à 0.8.8.17.

### Bump de MINOR

Sur instruction explicite (règle 5.1). La série change ce que l'application
écrit sur le disque : le nom de chaque sortie, et le fichier produit par un
retrait du Dolby Vision en MP4.

- **0.8.8.11** — les sorties se nomment comme des releases et signent `.IRIS`.
- **0.8.8.12** — le dégradé de la colonne Estim. part du gris.
- **0.8.8.13** — un sous-titre OpenSubtitles.com se greffe depuis F9.
- **0.8.8.14** — la caractéristique du suffixe s'écrit en minuscules
  (`.hevc.IRIS`, `.dv.IRIS`) ; seule la marque `IRIS` est en capitales.
- **0.8.8.15** — **retrait du Dolby Vision en MP4 réparé** : le téléviseur
  jouait le son sans l'image, puis plantait. Les MP4 produits par un retrait
  avant cette version sont à refaire depuis leur source.
- **0.8.8.16** — un wiki rassemble ce que le projet a appris.
- **0.8.8.17** — le wiki suit le modèle « LLM Wiki » de Karpathy.

### Le schéma du wiki est versionné

Les conventions et les opérations du wiki vivaient dans le `CLAUDE.md` du
projet, qui est exclu du dépôt : un clone avait le wiki sans son mode
d'emploi. Elles passent dans **`wiki/SCHEMA.md`** ; `CLAUDE.md` n'en garde
qu'un renvoi. `tests/test_wiki.py` connaît le type `schema`.

## [v0.8.8.17] — 2026-09-24

### Le wiki suit le modèle « LLM Wiki » de Karpathy

Le wiki de la v0.8.8.16 rangeait bien le savoir par sujet, mais il lui
manquait ce qui le fait durer. Il est réorganisé sur le modèle publié par
Andrej Karpathy (gist « LLM Wiki », avril 2026) :

- **Trois couches.** `wiki/raw/` garde les relevés bruts et les citations de
  l'utilisateur, immuables. Les pages du wiki en sont compilées. Le schéma
  (conventions et opérations) vit dans `CLAUDE.md`.
- **Une page par source ingérée** (`wiki/sources/`) : spec, CHANGELOG, GUIDE,
  README, relevés du diagnostic du 2026-09-24, déclarations de l'utilisateur.
- **Des pages d'entités** (`wiki/entites/`), où les faits s'accumulent :
  ffmpeg, ffprobe, mkvmerge, dovi_tool, mpv, Jellyfin, LG OLED G3,
  OpenSubtitles. La page « Outils » est éclatée entre elles et un concept,
  `sous-processus`.
- **`index.md`**, catalogue de toutes les pages, et **`log.md`**, journal en
  ajout seul au format `## [AAAA-MM-JJ] ingest|query|lint | titre`.
- **Frontmatter YAML** (`type`, `maj`, `sources`) et liens **`[[…]]`**,
  lisibles dans Obsidian (graphe, Dataview).
- **Trois opérations** décrites dans `CLAUDE.md` : ingérer une source, verser
  une réponse, passer le lint.

**Le lint est un test** : `tests/test_wiki.py` refuse un lien cassé (page ou
section), une page orpheline, une page absente de l'index, un frontmatter
manquant, des sources non déclarées, un journal hors format ou hors
chronologie. Vérifié en y injectant une page fautive : quatre échecs.

Aucun changement de code applicatif.

## [v0.8.8.16] — 2026-09-24

### Un wiki rassemble ce que le projet a appris

Ce que le projet savait était dispersé entre la spec, le guide, le README et
trois mille lignes de CHANGELOG : les plafonds des encodeurs audio, le piège
`fra`/`fre`, les horodatages d'un flux brut, les profils Dolby Vision, ce que
refuse le client LG. Le dossier **`wiki/`** le range par sujet :

| Page | Sujet |
|---|---|
| `chaine-de-diffusion.md` | Jellyfin sans transcodage matériel, LG OLED G3, diagnostic d'une lecture qui échoue |
| `codecs-video.md` | codecs lisibles, encodeurs, 10 bits, contrôle de débit |
| `hdr-dolby-vision.md` | HDR10, HDR10+, profils DV, RPU, retrait, réencodage |
| `audio.md` | formats acceptés, plafonds AC3/E-AC3, repli 7.1, pièges ffmpeg |
| `sous-titres.md` | texte contre image, drapeaux, langues ISO 639-2, OpenSubtitles |
| `conteneurs.md` | MP4 contre MKV, horodatages, chapitres, `hev1` |
| `outils.md` | ffmpeg, ffprobe, mkvmerge, dovi_tool, mpv |
| `synchronisation.md` | décalage, dérive PAL, montages différents |
| `noms-de-release.md` | marques d'un nom de fichier |
| `pieges-et-lecons.md` | défauts silencieux rencontrés, règles qui en sont sorties |
| `questions-ouvertes.md` | ce qui reste à vérifier |

Chaque fait porte son niveau de preuve (mesuré, observé, documenté, supposé)
et sa source. Le wiki dit comment les formats et les outils se comportent ; la
spec reste la référence de ce que fait le code.

`CLAUDE.md` en fait la base à consulter pour chaque question, et à enrichir
dès qu'on apprend quelque chose. Aucun changement de code.

## [v0.8.8.15] — 2026-09-24

### Retrait du Dolby Vision en MP4 : le téléviseur jouait le son sans l'image

Un fichier ramené en HDR10 et sorti en MP4 démarrait sur le son seul, sans
image, et le téléviseur plantait quelques dizaines de secondes plus tard.

La cause : le MP4 était recomposé par ffmpeg à partir du flux brut que
produit `dovi_tool remove`. Un flux Annex-B ne porte aucun horodatage, et
ffmpeg écrivait PTS = DTS sur **chaque** image (« pts has no value », 1444
fois sur une minute du Film D). Pour un flux à images B, c'est un ordre
d'affichage faux et une cadence irrégulière. Avec `container = "auto"`, ce
chemin était le cas courant : une source WEB-DL en E-AC3 + SubRip sort en
MP4.

Le MP4 passe maintenant en **une seule passe ffmpeg depuis la source**, avec
le filtre `dovi_rpu=strip=1` (ffmpeg 7.1+). Mesuré sur Film C (P8.1, HDR10+) : horodatages identiques à ceux de la source, 2157
images sur 2157, plus aucun NAL de RPU, configuration DV retirée, SEI HDR10 et
HDR10+ conservés, décodage complet sans erreur. Le chemin n'écrit plus
d'intermédiaire : il gagne deux recopies du film.

- Le **profil 7** reste en MKV : le filtre ffmpeg ne retire pas sa couche
  d'amélioration, `dovi_tool remove` si.
- Un ffmpeg sans filtre `dovi_rpu` fait échouer le fichier avec un message
  explicite, au lieu d'une erreur ffmpeg.
- Le chemin **MKV** (dovi_tool + mkvmerge) est inchangé. Vérifié sur une
  sortie existante : paquets identiques à la source, seuls les NAL du RPU en
  moins.

Les fichiers MP4 déjà produits par un retrait sont à refaire depuis leur source.

`core/dovi.py` (`build_strip_mp4`, `strip_bsf_disponible` ; retire
`build_strip_remux_mp4`), `tui/screens/run.py` (`_strip_dv`),
`core/decision.py` (`needs_mkv`), `tests/test_conteneur.py`,
`tests/test_strip_audio.py`, `tests/test_strip_dv.py`, § 7.3 et § 8.6 de la
spec. En-tête de GUIDE.md remis à la version.

## [v0.8.8.14] — 2026-09-23

### Le suffixe s'écrit en minuscules, sauf `IRIS`

Ce que le traitement a fait se lit désormais en minuscules devant la marque :
`Film.2160p.hevc.IRIS`, `.h264.IRIS`, `.av1.IRIS`, `.dv.IRIS`, `.hdr10.IRIS`,
`.mux.IRIS`, `.join.IRIS`. Seule la marque reste en capitales — c'est elle
qui signe le fichier.

Les marques de la source gardent leur casse : un `Film.2160p.DV` dont le DV
est conservé sort toujours `Film.2160p.DV.IRIS`, et un `DV` réécrit en
`HDR10` reste une marque de release. `mux` et `join` se reconnaissent sans
casse : un `.MUX.IRIS` ou un `.JOIN.IRIS` produit depuis la v0.8.8.11 reste
proposé comme entrée.

`core/decision.py` (`SUFFIX_*`, `_JETONS_CARACTERISTIQUE`),
`core/scanner.py` (`ENTREES_IRIS`, `_RE_ENTREE_IRIS`), `core/joiner.py`,
`core/muxer.py`, tests de nommage, § 8.7 de la spec, GUIDE.

## [v0.8.8.13] — 2026-09-23

### Un sous-titre OpenSubtitles.com se greffe depuis F9

Dans le choix du donneur, **`O`** cherche sur OpenSubtitles.com les
sous-titres du film, dans les langues de sous-titres du profil. Deux
recherches fusionnées :

- **par empreinte** du fichier — les sous-titres déposés pour cette release
  exacte, donc déjà synchronisés. Marqués `≡`, classés en tête ;
- **par nom** — le titre tiré du nom de fichier, avec saison et épisode pour
  une série. Elle rattrape un fichier réencodé, dont l'empreinte n'est plus
  celle de sa release.

Les résultats se classent par release exacte, puis dans l'ordre des langues
du profil (le français avant l'anglais pour `fre, eng`), puis par nombre de
téléchargements ; jusqu'à cinq pages de l'API sont lues.

`↵` télécharge la ligne dans le dossier temporaire, et le `.srt` revient au
donneur comme un fichier choisi sur le disque : piste présélectionnée, langue
lue dans le nom, puis l'écran de recalage. Rien n'est écrit à côté du film.

La clé d'application et le compte se renseignent dans `config.toml`, section
`[opensubtitles]` (`api_key`, `username`, `password`). Leur absence, un refus
d'identifiants, le quota du jour épuisé ou un réseau coupé se lisent en
français dans l'écran, sans trace Python ; le quota restant est notifié après
chaque téléchargement.

`core/opensubtitles.py`, `tui/screens/opensubtitles.py`,
`tui/screens/donor_picker.py`, `core/config.py`,
`tests/test_opensubtitles.py`, smoke [21] et [21b], § 9.8 de la spec,
GUIDE § 2.3.

## [v0.8.8.12] — 2026-09-23

### Le dégradé de la colonne Estim. part du gris

L'échelle allait du vert au orange en passant par le jaune, bornée à −50 %
et +25 %. Un écart nul tombait donc en plein jaune, la teinte la plus
voyante, et tous les gains au-delà de −50 % se confondaient.

Elle part désormais du **gris à 0 %** — dès que la cellule affiche « 0% ».
Un gain glisse vers le **vert profond**, atteint à −100 %. Une sortie plus
grosse que sa source va du **jaune à l'orange** des alertes, atteint à +100 %
et gardé au-delà. Un rouge a été essayé puis écarté. Les pertes perdent le
gras.

`tui/screens/browser.py` (`_teinte_estimation`, `_DEGRADE_*`, `_TEINTE_*`),
`tests/test_sorties_visibles.py`, § 14.1 de la spec.

## [v0.8.8.11] — 2026-09-23

### Les sorties se nomment comme des releases, et signent `.IRIS`

Le `_[hevc]` accolé au nom détonnait dans une médiathèque où tout se sépare
par des points, et ne disait pas qui avait produit le fichier. Toute sortie
finit désormais par `.IRIS`, précédée de ce que le traitement a fait :

| Traitement | Avant | Après |
|---|---|---|
| Réencodage HEVC / H264 / AV1 | `_[hevc]` `_[H264]` `_[av1]` | `.HEVC.IRIS` `.H264.IRIS` `.AV1.IRIS` |
| Dolby Vision conservé | `_[dv]` | `.DV.IRIS` |
| Retrait du RPU | `_[hdr10]` | `.HDR10.IRIS` |
| Greffe de pistes | `_[mux]` | `.MUX.IRIS` |
| Collage de parties | `_[join]` | `.JOIN.IRIS` |

Une caractéristique que le nom annonce déjà n'est pas répétée :
`Film.2160p.DV` dont le DV est conservé sort `Film.2160p.DV.IRIS` ; ramené en
HDR10, son `DV` devient `HDR10` et le suffixe se réduit à `.IRIS`. `HDR10+`
vaut annonce du HDR10.

**Le filtre ne regarde plus qu'une marque.** `deja_produit` écarte tout nom
qui finit par `.IRIS` — compteur `(n)` admis, casse exigée pour qu'un
`Titre.Iris` reste un film —, `.MUX.IRIS` et `.JOIN.IRIS` exceptés : on les
encode ensuite. Réencoder une sortie remplace sa marque au lieu de l'empiler
(`Film.AV1.IRIS` → `Film.HEVC.IRIS`, `Film.JOIN.IRIS` → `Film.JOIN.HEVC.IRIS`).

**Les anciens noms ne sont plus reconnus**, à dessein : un `Film_[hevc].mkv`
déjà sur le disque redevient une source ordinaire. Réencodé, son `[hevc]`
part comme toute marque de codec.

`core/scanner.py` (`MARQUE_IRIS`, `ENTREES_IRIS`, `deja_produit`,
`stem_sans_suffixe_produit`, `porte_marque` ; `suffixes_produits` disparaît),
`core/decision.py` (`SUFFIX_BY_ACTION`, `suffixe_sans_redite`),
`core/muxer.py`, `core/joiner.py`, `tests/test_nom_iris.py`, § 8.7 et § 15.2
de la spec, GUIDE § 2.1.

## [v0.8.8.10] — 2026-09-02

### La colonne Audio d'un retrait de RPU dit ce que le fichier contiendra

`audio_summary` faisait une exception pour `STRIP_DV` : elle affichait
**toutes** les pistes de la source, commentaire à l'appui — « un remux
recopie le fichier tel quel, aucune n'est transcodée ».

C'était vrai jusqu'à la v0.8.8.0, où le retrait a appris à appliquer la
décision audio : les pistes transcodées passent par un Matroska produit à
part, les exclues par `--audio-tracks`. Depuis, c'est l'exception qui mentait
— elle promettait des pistes que le fichier n'aurait pas. Le commentaire
affirmait l'inverse du code, ce qui rendait l'écart durable.

L'exception disparaît, la branche générale s'appliquant à tout le monde.
`tests/test_strip_dv.py` verrouille désormais le sens neuf : une piste
écartée par la langue n'apparaît plus dans le résumé.

`core/decision.py` (`FileDecision.audio_summary`), `tests/test_strip_dv.py`.

## [v0.8.8.9] — 2026-09-02

### Une sortie SDR perd aussi sa profondeur

Les marques HDR partaient déjà en sortie SDR ; celle de la profondeur
restait. Or le tone mapping finit sur `format=yuv420p` — le fichier ressort
en **8 bits**, et un `10bits` dans son nom promet une précision qu'il n'a
plus. `10bit`, `10bits`, `10 bits`, `10-bit` partent donc avec le reste.

En sortie HDR10 elle reste vraie et n'est pas touchée : `yuv420p10le`, sans
quoi la courbe PQ étalerait ses dégradés sur 256 niveaux.

`Dolby Video` rejoint par ailleurs les marques Dolby Vision reconnues — un
nom qui l'écrit ainsi ne dit rien d'autre.

`core/decision.py` (`JETONS_10_BITS`), `tests/test_hdr_audio_nom.py`,
§ 8.7 de la spec.

## [v0.8.8.8] — 2026-09-02

### `UHD` est une marque de définition comme les autres

Relevé sur un vrai nom de release :
`Titre.Film.2017.2160p.UHD.BluRay…` rabattu en 1080p ressortait
`Titre.Film.2017.1080p.UHD.BluRay…` — une moitié du nom corrigée, l'autre
toujours fausse, ce qui est pire qu'un nom entièrement faux : il a l'air
juste.

`UHD` rejoint donc `JETONS_RESOLUTION_4K`. La fusion des marques voisines
devenues identiques, écrite pour le Dolby Vision à l'incrément précédent,
rend ici `1080p.BluRay` là où deux substitutions auraient écrit
`1080p.1080p.BluRay`.

`core/scanner.py`, `tests/test_resolution_nom.py`, § 8.7 de la spec.

## [v0.8.8.7] — 2026-09-02

### Le nom de sortie dit le HDR et l'audio de sortie

Les deux dernières promesses d'un nom de release. Un `Film.2160p.DV` ramené
en HDR10 n'est plus du Dolby Vision ; un `Film.TrueHD.7.1` dont la piste sort
en E-AC3 5.1 annonce un format absent du fichier — le mensonge que
`retitle()` corrige déjà dans le titre des pistes, à ceci près que le nom du
fichier est ce qu'on lit en premier.

**Dolby Vision.** `dv_action` décide : ramené en HDR10, les marques `DV`,
`DoVi`, `Dolby Vision`, `HDR` et `HDR10` deviennent `HDR10` — un
`Film.DV.HDR10` ne ressort pas `Film.HDR10.HDR10`, deux marques voisines
devenues la même sont fondues. Ramené en SDR, elles partent toutes, `HDR10+`
compris, et rien ne les remplace : une sortie SDR ne s'annonce pas.
`HDR10+` survit en revanche au passage en HDR10 — le retrait du RPU le laisse
intact, l'écraser effacerait une métadonnée présente. DV conservé : rien ne
bouge.

**Audio.** La marque de la famille transcodée devient celle du codec écrit —
`TrueHD`, `True-HD`, `MLP`, `DTS-HD MA`, `DTS-X`, `DTS`, `FLAC`, `LPCM`… →
`E-AC3` ou `AC3`, avec les mêmes jetons que les titres de pistes. Suivent ce
que la conversion emporte vraiment : la disposition si elle se replie
(`7.1` → `5.1`, les encodeurs AC3 et E-AC3 s'arrêtant au 5.1) et la mention
`Atmos`, les objets sonores ne survivant pas à la conversion. Une famille
qu'une piste conserve n'est pas touchée : sur un fichier dont l'AC3 est
recopié et le TrueHD transcodé, `AC3` reste vrai.

**SKIP est écarté d'un bloc.** La seule sortie qu'il produit est une greffe
de pistes (`_[mux]`), que mkvmerge recopie sans rien convertir — le fichier y
garde jusqu'à son RPU quand `dovi_tool` manque et que la décision retombe sur
SKIP en gardant son `dv_action`.

Les quatre réécritures — définition, codec, HDR, audio — se composent dans
`FileDecision._stem_a_jour()` : `Film.2160p.DV.HDR10.x265.TrueHD.7.1-GROUP`
ressort `Film.1080p.HDR10.E-AC3.5.1-GROUP_[hevc]`.

Elles partagent désormais une seule machinerie de marques dans le scanner —
`stem_marques_retirees()` et `stem_marques_remplacees()`, sur laquelle les
trois fonctions nommées se reposent. Trois expressions régulières presque
identiques dans un même fichier étaient le début d'une divergence. Elle porte
les précautions une fois pour toutes : le jeton le plus long d'abord (sans
quoi `DTS` l'emporterait sur `DTS-HD MA` en laissant un `.MA` orphelin), les
séparateurs interchangeables (`DTS-HD.MA`, `DTS-HD-MA`, `DTS HD MA`), le mot
entier, `HDR10+` qui ne perd pas son `HDR10`, la paire de crochets qui part
avec la marque, et le nom qui ne finit pas sur un séparateur nu.

`core/scanner.py`, `core/decision.py` (`JETONS_DV`, `JETONS_AUDIO`,
`famille_audio`, `_stem_a_jour`, `_stem_audio_a_jour`),
`tests/test_hdr_audio_nom.py`, § 8.7 de la spec.

## [v0.8.8.6] — 2026-09-02

### Le nom de sortie dit le codec de sortie

Suite du correctif précédent, sur l'autre chose qu'un nom de release
annonce. Un `Film.1080p.x264` réencodé en HEVC ressortait
`Film.1080p.x264_[hevc]` : le nom portait deux codecs, dont un que le fichier
n'a plus.

C'est le suffixe produit qui dit le codec. Les marques de la source —
`x264`, `x265`, `H264`, `H265` (avec ou sans point), `HEVC`, `AV1`, `VP9` —
partent donc du nom écrit, y compris quand elles tombent juste : un `x265`
gardé à côté de `_[hevc]` répète la même chose deux fois. Elles sont prises
comme mot entier — le `AV1` d'`AV1ator`, le `VP9` de `MVP9` ne bougent pas —
avec leur paire de crochets ou de parenthèses s'ils en ont une, et la
ponctuation du nom se recolle : `Film.1080p.x265-GROUP` donne
`Film.1080p-GROUP_[hevc]`, pas `Film.1080p.-GROUP_[hevc]`.

Les mêmes réserves que pour la définition, et pour la même raison :

- seul le **nom du fichier produit** change, jamais la source ;
- le retrait ne joue que si le suffixe nomme vraiment le codec écrit —
  `ENCODE_HEVC`, `ENCODE_H264`, `ENCODE_AV1`. Une vidéo recopiée (DV
  conservé, `-c:v copy`) et un remux HDR10 sortent dans le codec de la
  source : leur marque reste vraie, et `_[dv]` ou `_[hdr10]` ne la porte pas.

Un nom qui ne serait fait que de marques est rendu tel quel — mieux vaut un
nom redondant qu'un fichier nommé par son seul suffixe.

`core/scanner.py` (`stem_sans_marque_codec`), `core/decision.py`
(`ACTIONS_CODEC_NOMME`, `FileDecision.output_path`),
`tests/test_codec_nom.py`, § 8.7 de la spec.

## [v0.8.8.5] — 2026-09-02

### Le nom de sortie dit la définition de sortie

Un `Film.2160p.BluRay.mkv` rabattu en 1080p ressortait
`Film.2160p.BluRay_[hevc].mkv` : le nom promettait une définition que le
fichier n'a plus. Dans une médiathèque, c'est le nom — pas le conteneur — que
regarde l'utilisateur pour choisir, et deux fichiers de définitions
différentes s'y lisaient pareil.

La marque de la source est désormais remplacée par celle de la sortie :
`2160p`, `4K`, `4KLight` (avec ou sans séparateur) → `1080p`. Elle est prise
comme mot entier — le `4K` de `H4K`, le `2160` de `3840x2160` et le `24K` d'un
titre ne bougent pas — et rien n'est ajouté à un nom qui n'en porte aucune.

Deux réserves, qui sont le sens même du correctif :

- la substitution ne touche que le **nom du fichier produit**. La source n'est
  jamais renommée, et aucune autre décision ne change ;
- elle ne joue que si la définition baisse vraiment. `keep_4k` la laisse
  tranquille, et une vidéo recopiée — Dolby Vision conservé, `-c:v copy` —
  sort en 2160p quoi qu'annonce la cible du profil : y écrire `1080p` serait
  exactement le mensonge que ce renommage supprime.

`core/scanner.py` (`stem_resolution_ramenee`), `core/decision.py`
(`FileDecision.output_path`), `tests/test_resolution_nom.py`, § 8.7 de la spec.

## [v0.8.8.4] — 2026-09-01

### Dix profils livrés au lieu d'un

Le besoin d'origine était de ne pas rester bloqué au lancement si `profiles.toml`
manquait. Il était couvert, mais au minimum vital : le seul profil codé en dur,
`_default_`, semait le fichier. Une installation neuve ouvrait donc son sélecteur
(`F4`) sur une liste d'un seul élément — rien qui montre ce qu'un profil règle,
ni ce que change le fait d'en changer.

`data/profiles.default.toml` porte désormais les dix profils. Il est versionné,
donc présent dans l'archive d'une release ; `profiles.toml`, lui, reste ignoré
par git — c'est le fichier de travail de chaque poste, il n'a rien à faire dans
le dépôt.

### Trois niveaux

| | Source | Rôle |
|---|---|---|
| 1 | `profiles.toml` | le fichier de l'utilisateur — il fait foi |
| 2 | `data/profiles.default.toml` | sème le premier lancement, tient la session sur un TOML illisible |
| 3 | `_default_` | plancher codé en dur, si l'installation a perdu son fichier livré |

Le niveau 3 ne disparaît pas, il recule : il ne sert plus sur une installation
neuve mais sur une installation abîmée — archive amputée, fichier corrompu au
transfert. L'application doit encore démarrer.

Un TOML illisible tient maintenant la session sur les dix profils livrés au lieu
d'un seul. Ce qui ne change pas : **le fichier de l'utilisateur n'est pas
réécrit**. C'est sa bibliothèque, elle reste réparable à la main, et les profils
livrés ne sont chargés qu'en mémoire.

L'écriture du fichier semé passe par `save_all`, donc par l'écriture atomique
posée en v0.8.5.1 : une coupure pendant le premier lancement ne laisse pas un
TOML tronqué derrière elle.

### Ce que reçoit une installation neuve

Les dix profils sont livrés tels qu'ils sont, sans retouche.

`serie_basic` est en tête, et porte `delete_source = false` : c'est lui que
`get_active_profile` retient tant que rien n'a été choisi. `video_basic_delete`,
le seul à effacer la source, est **dernier** — il n'est jamais actif par
accident, et l'écran Config le signale « ⚠ oui ».

### Un fichier livré est une donnée, et rien d'autre ne la relit

`tests/test_profils_livres.py` en contrôle la forme — champs connus, types,
domaines — et deux cohérences de fond. Une clé inconnue est silencieuse : elle
ne fait rien, ne dit rien, et se propagerait à chaque installation neuve. Une
valeur hors domaine ne lève pas : elle retombe sur un défaut, et le profil fait
autre chose que ce qu'il annonce.

Les débits doivent croître. Un 5.1 moins bien servi qu'une stéréo est une faute
de frappe, pas un choix. Et le débit vidéo cible est un **plafond** — au-dessous,
la source est laissée telle quelle : un plafond 1080p supérieur au plafond 4K
réencoderait des 1080p en épargnant des 4K plus lourdes.

### Le smoke test n'a plus de second profil à fabriquer

`_profils_isoles()` dupliquait le plancher faute d'un second profil de référence
— la rustine d'IE-60. Il sème désormais comme une installation neuve, et exerce
donc exactement ce que reçoit un nouvel utilisateur. Le fichier livré étant
versionné, le résultat ne dépend d'aucune machine, ce qui était tout l'objet
d'IE-60. Son absence fait échouer le smoke en le disant.

### Vérification

943 tests dont 56 nouveaux, smoke `[1]` à `[20c]`.

## [v0.8.8.3] — 2026-09-01

### Les sorties de l'application restent visibles, en grisé

Depuis IE-49, `deja_produit()` écartait du scan tout fichier portant un suffixe
que l'application écrit. Le dossier de travail mentait donc sur son contenu : un
film encodé la veille n'y figurait plus du tout, et rien ne distinguait « déjà
produit » de « jamais existé ».

`FileNavigator.list_videos()` ne filtre plus. La ligne est là, grisée d'un bloc,
avec toutes ses colonnes renseignées — la case à cocher garde sa teinte, sinon
on ne verrait plus si la ligne est prise dans le lot.

La colonne Décision garde la **vraie** décision, `→ HEVC` ou `← SKIP`. La ligne
part à l'encodage comme n'importe quelle autre : un libellé « déjà traité »
mentirait sur le contenu du lot. Seul le gris dit « ceci vient d'ici ».

`Espace` la coche, `F1`/`F2` l'encodent. Seul `A` l'ignore : il coche « tout ce
qu'il y a à faire ici », et une sortie n'en est pas.

**Le garde-fou d'IE-49 n'a pas bougé.** `scan_directory` et
`scan_directory_recursive` gardent leur filtre : ce sont eux qui alimentent le
scan récursif et les lots que l'utilisateur ne compose pas lui-même. Ce qui
change est qu'un réencodage de sortie demande désormais deux gestes explicites,
là où l'application le proposait d'elle-même. `delete_source` reste actif sur ce
chemin — cocher un `_[av1]` et lancer sur un profil qui efface la source détruit
la sortie précédente, et rien ne le dit avant de valider.

Le prix : le ffprobe tourne aussi sur ces fichiers, donc un temps d'analyse
doublé sur un dossier entièrement traité. Le scan est parallélisé et son
avancement s'affiche.

### Le suffixe d'encodage se remplace au lieu de s'empiler

Réencoder un `Film_[av1].mkv` en HEVC donnait `Film_[av1]_[hevc].mkv`, puis
`Film_[av1]_[hevc]_[hevc].mkv` au passage suivant. Le nom disait par combien
d'états le fichier était passé, pas ce qu'il est. `stem_sans_suffixe_produit()`
retire le suffixe porté avant que le nouveau soit posé — dérivé de
`suffixes_produits()`, jamais recopié. `_[mux]`, `_[join]` et `_[extrait]` n'en
font pas partie : ils disent d'où vient le fichier, pas comment il a été encodé.

### Deux collisions apparaissent, et se numérotent

Remplacer découvre ce que l'empilement masquait.

| Source | Cible | Sortie |
|---|---|---|
| `Film_[av1].mkv` → HEVC | `Film_[hevc].mkv` libre | `Film_[hevc].mkv` |
| `Film_[av1].mkv` → HEVC | `Film_[hevc].mkv` déjà produit | `Film_[hevc](2).mkv` |
| `Film_[hevc].mkv` → HEVC | la cible **est** la source | `Film_[hevc](2).mkv` |

Le troisième cas est le plus courant — rebaisser le débit d'une sortie — et
c'est celui que le remplacement seul aurait cassé : le garde-fou de l'encodeur
refuse un chemin de sortie identique à la source. La numérotation le rend
possible, et rien n'est jamais écrasé. Le compteur repart avec le suffixe au
passage suivant, sans quoi l'empilement serait revenu par la porte que la
numérotation venait d'ouvrir.

**Le nom est figé une fois.** `resoudre_sorties()` est appelé à la construction
de `RunScreen`, dernier moment avant l'écriture, et résout les collisions
internes au lot dans la même passe. `output_path` ne consulte jamais le disque
de lui-même : l'écran d'encodage le relit *après* coup pour vérifier la sortie
et pour effacer un fichier partiel après un abandon, et une valeur qui
deviendrait `(3)` une fois `(2)` écrit aurait fait effacer un fichier étranger.
L'assistant appelle la même fonction avant d'annoncer un nom de sortie.

### La colonne Estim. passe à un dégradé continu

Elle n'avait que deux états : orange au-dessus de zéro, rien en dessous. Elle va
désormais du vert franc (gain de −50 % et au-delà) au jaune (autour de zéro)
puis à l'orange des alertes (perte de +25 % et au-delà), l'intensité disant
l'ampleur de l'écart et non son seul signe. L'échelle est bornée : l'œil ne
distingue pas −60 % de −80 %, et sans borne le gros du corpus deviendrait
indiscernable.

C'est une entorse assumée à la table d'emphases : le vert y dit « traité sans
réencodage », il dit ici « la sortie est plus petite », et les deux se croisent
sur une même ligne. L'exception vit dans une seule fonction.

Une vidéo **recopiée** — remux, retrait de RPU, Dolby Vision conservé — reste
hors du dégradé. Sa sortie pèse la taille de la source, son écart vaut zéro, et
l'échelle l'aurait placée en plein jaune, la teinte la plus voyante, pour un cas
où rien n'est recalculé.

### Vérification

885 tests dont 26 nouveaux (`tests/test_sorties_visibles.py`), smoke `[1]` à
`[20c]` — trois étapes ajoutées, qui montent l'écran réel sur un dossier mêlant
une source et une sortie.

## [v0.8.8.2] — 2026-08-30

### Le profil plancher ramène le Dolby Vision en SDR

`_default_` — le seul profil codé en dur, celui qui sème `profiles.toml` au
premier lancement et qui tient la session si le TOML devient illisible —
recopiait l'ancien `serie_basic` jusque dans son `dolby_vision = "hdr10"`.

Une installation neuve sortait donc du HDR10 par défaut. Sur un téléviseur qui ne
le gère pas, c'est un fichier délavé ; et c'est exactement le fichier que reçoit
quelqu'un qui n'a encore rien réglé, ou dont la session vient de retomber sur le
plancher. Le plancher passe à `"sdr"`, comme `film_basic`.

Restent, entre le plancher et `film_basic`, les débits (1500/2200/5000 contre
2000/3000/3000), la stéréo à 192 kb/s au lieu de 320, et le `hdr10_quality`
que le plancher n'a pas.

### Un profil sans la clé se rabat sur SDR, lui aussi

Cinq sites lisaient `dolby_vision` avec `"hdr10"` en défaut : la décision
(`core/decision.py`), le résumé et les colonnes de l'écran Config
(`core/profiles.py`), la pré-sélection et la lecture du formulaire de profil
(`tui/widgets/profile_form.py`). Ils passent tous à `"sdr"`.

Les déplacer ensemble n'est pas un excès de zèle : laisser l'affichage sur
`"hdr10"` pendant que la décision traite le fichier en SDR aurait écrit dans la
liste des profils une valeur que l'encodage contredit.

Une valeur *présente mais inconnue* — une faute de frappe dans le TOML — reste
traitée en `hdr10`. C'est un cas distinct d'une clé absente, et il n'était pas
dans la demande.

Trois tests du chemin HDR10 s'appuyaient sur l'ancien défaut implicite
(`test_x265_debit`, `test_capacites`, `test_revue_code`) : ils portent
désormais `dolby_vision = "hdr10"` en clair, ce qui dit mieux ce qu'ils
vérifient.

### Ce qui n'est pas touché

Aucun `profiles.toml` déjà présent n'est réécrit : le plancher ne s'écrit que
lorsqu'il n'y a pas de fichier. Un profil qui porte `dolby_vision = "hdr10"`
en clair garde son comportement — seul le silence change de sens.

861 tests, smoke vert.

## [v0.8.8.1] — 2026-08-30

### Le smoke test ne tournait pas là où il sert

`tests/smoke_tui.py` est le garde-fou de l'étape de vérification en environnement
client : on extrait l'archive publiée dans un répertoire vierge et on y rejoue le
parcours complet. Lancé sur l'archive de la v0.8.8.0, il s'arrêtait à l'étape [5] :

```
tests/smoke_tui.py:114  AssertionError: ConfirmModal != ConfigScreen
```

Le produit n'était pas en cause. Une installation neuve n'a pas de `profiles.toml`
et l'application en sème un, portant le seul profil plancher `_default_` ;
`ConfigScreen.action_delete_focused` refuse alors — à raison — d'effacer le dernier
profil, et aucune confirmation ne s'ouvre. Le dépôt de travail en porte dix, le
scénario y passait donc sans rien révéler.

Le contrôle censé attester qu'une release démarre chez l'utilisateur était donc le
seul des trois à ne pas tenir sur une installation neuve — les 856 tests et le
preflight, eux, passaient bien.

### Le smoke se donne son propre fichier de profils

`_profils_isoles()` redirige `core.profiles.PROFILES_PATH` vers un fichier
temporaire pour la durée du run, semé de deux profils : le plancher que
l'application écrit elle-même, et une copie. Le scénario ne dépend plus de ce que
la machine possède.

Deux effets de bord disparaissent au passage : le smoke n'écrit plus dans la
bibliothèque de profils de l'utilisateur, et il ne sème plus de `profiles.toml`
dans le répertoire d'une installation qu'il ne fait que tester.

Une assertion explicite précède la touche `d` — deux profils au moins, faute de
quoi l'étape ne vérifie plus rien. Le prochain glissement du même ordre échouera
en le disant, au lieu de passer en silence.

### Vérifié

861 tests, smoke vert dans le dépôt **et** sur une installation neuve — étapes [1]
à [19e]. `profiles.toml` et `config.toml` du dépôt inchangés après le run, empreinte
à l'appui.

## [v0.8.8.0] — 2026-08-30

### Réencoder sans perdre le Dolby Vision

Un profil réglé sur `dolby_vision = "dv"` gardait le Dolby Vision — et le débit
avec. Le RPU, les métadonnées DV image par image, vit *à l'intérieur* du flux
HEVC, entre les tranches : ce n'est pas une piste qu'un `-map` laisse passer, et
tout réencodage le détruit. Conserver le DV imposait donc `-c:v copy`, et le
débit cible du profil restait lettre morte. Un film de 60 Mb/s ressortait à
60 Mb/s.

`VideoAction.ENCODE_DV` sort le RPU avant l'encodage et le remet après :

```
1. ffmpeg -c:v copy -f hevc -  |  dovi_tool extract-rpu -   →  film.rpu
2. (profil 7) dovi_tool convert -m 2                        →  RPU en 8.1
3. ffmpeg -c:v hevc_nvenc -f hevc                           →  enc.hevc
4. dovi_tool inject-rpu                                     →  dv.hevc
5. mkvmerge dv.hevc + pistes de la source                   →  sortie_[dv].mkv
```

La première étape est un tuyau : `dovi_tool extract-rpu` accepte `-` en entrée,
ce qui évite de recopier trente gigaoctets sur le disque pour en tirer sept
kilo-octets de métadonnées. L'injection, elle, exige de vrais fichiers — elle
relit son entrée une première fois pour reconstituer l'ordre des images.

**La passe vidéo ne porte aucun filtre**, pas même un `scale` aux dimensions
d'origine. Le RPU est indexé image par image : l'encodage doit en rendre
exactement autant que la source en compte.

**Les métadonnées HDR10 statiques n'ont pas à être reposées.** ffmpeg recopie
primaires BT.2020, courbe PQ, master display et MaxCLL de la source vers la
sortie en SEI, y compris à travers NVENC. Mesuré avant d'écrire la première
ligne de code : c'était le point sur lequel toute la faisabilité de la route GPU
reposait.

### Trois garde-fous, parce qu'un RPU mal remis ne se voit pas

`decision.peut_reencoder_en_dv` refuse le réencodage DV et retombe sur la copie
— annoncée « → DV (copie) » depuis la v0.8.7.4 — dans trois cas :

| Refus | Pourquoi |
|---|---|
| couche de base non HDR10 (profils 5 et 8.4) | il n'y a rien à quoi rattacher le RPU ; l'injecter dans un flux HDR10 donnerait des couleurs fausses |
| résolution modifiée (`keep_4k` décoché sur une source 4K) | le RPU décrit un cadrage image par image ; redimensionner le rend faux |
| dovi_tool ou mkvmerge absents | les deux outils du pipeline |

**Le Matroska est forcé**, même sur un profil en `container = "mp4"` : le remux
passe par mkvmerge, et porter le RPU en MP4 demanderait de réécrire les
en-têtes. Sans cette contrainte, un profil MP4 aurait rendu un fichier sans
Dolby Vision — exactement ce que l'opération cherche à éviter.

**L'écran des pistes range `ENCODE_DV` avec HEVC**, pas avec SKIP comme
`STRIP_DV`. C'est bien un réencodage ; choisir « HEVC » dessus lève la surcharge
au lieu de l'imposer, ce qui aurait fait perdre le Dolby Vision sans un mot.

### L'estimation de taille suivait le même mensonge

La colonne **Estimé** et le total du dry-run partaient du débit cible même
quand la vidéo était recopiée, annonçant un fichier trois fois plus petit que
ce qui allait sortir. Une vidéo recopiée est maintenant estimée au poids de sa
source, comme un remux.

### Ce qui est mesuré, et ce qui ne l'est pas

Chaîne complète vérifiée de bout en bout, à travers l'écran d'encodage de
l'application : RPU réextrait **octet pour octet identique** après injection,
nombre d'images conservé, `DV:P8.1` reconnu par le scanner, débit 6541k →
1992k, temporaires nettoyés, source conservée.

Mais **sur 48 images de mire synthétique**, faute de source Dolby Vision réelle
sous la main. Restent non vérifiés : un film entier avec changements de plans,
le rendu sur un téléviseur Dolby Vision, et le profil 7 — éligible par
construction, converti en 8.1 au passage, jamais essayé. Le premier encodage
réel est à contrôler sur le matériel de lecture.

### Bump de MINOR

Sur instruction explicite (règle 5.1). Préserver le Dolby Vision à travers un
réencodage est une capacité nouvelle et visible, pas un correctif : elle change
ce que l'application sait produire.

Rassemble les trois incréments de la série :

- **0.8.7.2** — `profiles.toml` fait foi : les profils affichés, et leur ordre,
  sont ceux du fichier.
- **0.8.7.3** — le profil actif survit à la fermeture.
- **0.8.7.4** — la décision ne promet plus un encodage qu'elle ne fait pas.

861 tests, smoke TUI vert.

## [v0.8.7.4] — 2026-08-30

### La décision ne promet plus un encodage qu'elle ne fait pas

Le Dolby Vision n'est pas une piste. Le RPU — les métadonnées dynamiques, image
par image — vit *à l'intérieur* du flux HEVC, sous forme d'unités NAL
intercalées entre les tranches d'image. Il n'y a rien à laisser passer par un
`-map` : dès que ffmpeg réencode, il fabrique un flux neuf et le RPU disparaît.
Conserver le DV impose donc `-c:v copy`, et c'est ce que fait `encoder.py:408`
dès que `dv_action == DV`.

Mais la couche décision l'ignorait. Sur une source DV dont le débit dépasse le
plafond du profil, elle annonçait **« → HEVC → DV »** et nommait la sortie
**`_[hevc]`** — pour un fichier dont l'image n'avait pas bougé d'un bit. Un
film de 60 Mb/s ressortait à 60 Mb/s sous un nom qui promettait l'inverse, et
rien à l'écran ne permettait de comprendre pourquoi.

Ce que la décision annonce désormais, pour une source DV conservée :

| | Avant | Après |
|---|---|---|
| Libellé | `→ HEVC → DV` | `→ DV (copie)` |
| Sortie | `Film_[hevc].mkv` | `Film_[dv].mkv` |
| Raison | `Débit 60000k ≥ 12000k cible` | `… · DV conservé → vidéo copiée` |
| Emphase | ordinaire | verte — sans perte, comme un remux |

La raison garde le déclencheur *et* sa neutralisation : c'est la seule occasion
qu'a l'utilisateur de comprendre pourquoi son fichier n'a pas maigri.

**Le correctif porte sur l'annonce, pas sur ce qui est exécuté.** La commande
ffmpeg est inchangée — un test le verrouille. Écrêter le débit d'une source DV
reste impossible tant que le réencodage avec RPU n'est pas implémenté ; la
différence est qu'on ne prétend plus le faire.

**`_[dv]` est déclaré au scanner.** `suffixes_produits()` dérive de
`SUFFIX_BY_ACTION`, qui associe un suffixe à une *action* ; celui-ci dépend du
traitement DV et n'y entre pas. Oublié, le fichier produit aurait été vu comme
une source neuve au scan suivant — et sur un profil `delete_source`, l'original
aurait été effacé pour être remplacé par lui-même.

Une précision de portée : `"dv"` ne bride que les sources Dolby Vision. Une
source HDR10 ou SDR passant par le même profil est encodée normalement, au
débit cible.

## [v0.8.7.3] — 2026-08-30

### Le profil actif survit à la fermeture

Depuis que `profiles.toml` fait foi (v0.8.7.2), le profil actif au démarrage
était le premier du fichier. La conséquence n'est pas cosmétique : un profil
`delete_source = true` posé en tête devenait le profil actif au lancement, et
effaçait les sources d'un lot lancé sans regarder l'en-tête.

Le choix du profil est un état de session, pas une propriété du fichier de
profils. Il est désormais mémorisé dans `config.toml` (`[app] active_profile`),
et l'application rouvre sur le profil qu'on utilisait la dernière fois. À
défaut — premier lancement, ou profil effacé ou renommé à la main dans
`profiles.toml` depuis — elle retombe sur le premier du fichier, sans planter.

**La persistance tient dans une propriété de `IrisEncodeApp`**, non dans les
écrans. Trois d'entre eux changent le profil : le sélecteur `F4`, l'activation
depuis la liste des profils, et l'enregistrement d'un profil. Réparties, celle
qu'on oublierait serait celle qui perdrait le réglage. Le démarrage écrit la
propriété privée, pour ne pas réécrire `config.toml` à chaque lancement en y
remettant la même valeur.

### Le champ Nom ne laisse plus perdre une frappe

La v0.8.7.2 avait déverrouillé le champ **Nom** du formulaire de profil, en
retirant la distinction builtin / user qui le protégeait. Mais la sauvegarde
réenregistre un profil existant sous son ancien nom (`ProfileForm._on_key` ne
lit le champ qu'à la création) : la frappe aurait été perdue en silence. Le
champ est reverrouillé en édition. Renommer un profil se fait dans
`profiles.toml`, que l'application relit tel quel.

## [v0.8.7.2] — 2026-08-30

### `profiles.toml` fait foi

Les profils affichés dans l'écran Config, et leur ordre, ne venaient pas du
fichier. `load_all` posait d'abord neuf profils codés en dur, puis superposait
`profiles.toml` par-dessus. Deux conséquences, invisibles tant qu'on ne touche
pas au fichier :

- **L'ordre lu était celui du code**, jamais celui du fichier. Un profil écrit
  en tête de `profiles.toml` pouvait apparaître dixième dans la liste.
- **Un profil livré retiré du fichier réapparaissait à chaque lancement**, et
  l'écran Config refusait de le supprimer — il était marqué « builtin ». Un
  utilisateur ayant renommé les neuf profils livrés en voyait seize là où son
  fichier en décrivait dix, dont six qu'il ne pouvait pas faire disparaître.

Le fichier fait désormais foi : ce qu'il contient, dans son ordre, et rien
d'autre.

**Un seul profil reste codé en dur, `_default_`** — recopie des réglages de
l'ancien `serie_basic` (2200k en 1080p, 5000k en 4K, preset `medium`, `hdr10`,
sans audio HD). Il ne s'affiche pas tant que le fichier décrit autre chose. Il
sert de plancher dans deux cas : semer `profiles.toml` au premier lancement, et
tenir la session si le TOML devient illisible — sans jamais le réécrire, pour
qu'il reste réparable à la main.

**La distinction builtin / user disparaît.** Tout profil s'édite, se renomme et
s'efface. La colonne « Type » de l'écran Config, qui aurait affiché « user » sur
chaque ligne, est retirée. Seule garde restante : on refuse d'effacer le dernier
profil, une liste vide ne laissant rien à sélectionner pour encoder.

**Deux noms codés en dur qui devenaient des plantages.** `tui/app.py` posait
`serie_basic` comme profil actif au démarrage, et l'écran Config partait du même
nom pour créer un profil : dès que le fichier ne le décrivait plus, le premier
accès levait un `KeyError`. Le profil actif est maintenant le premier du
fichier, et un nouveau profil part du profil actif.

**Tests** — `test_hdr10` et `test_footer_focus` lisaient `profiles.toml`, le
fichier personnel de l'utilisateur, pour y chercher un nom de profil livré. Ils
construisent maintenant leur profil eux-mêmes, comme le reste de la suite.

## [v0.8.7.1] — 2026-08-29

### Coller les parties d'un film avant de l'encoder (`F6`)

Un film livré en `part1` / `part2` n'était pas traitable : chaque partie prise
seule sortait de son côté, avec sa propre décision, et l'application produisait
deux fichiers là où il en faut un. `F6` sur les fichiers cochés les recoud
d'abord ; le fichier produit se travaille ensuite comme n'importe quel autre.

**`core/joiner.py`** — mkvmerge en mode `append` (`part1 + part2`), qui recale
les horodatages de chaque partie sur la fin de la précédente. Aucun
réencodage : c'est une copie disque. Le démultiplexeur `concat` de ffmpeg a été
écarté — il exige des paramètres de flux strictement identiques et gère mal les
pistes multiples.

**L'ordre est la seule chose qu'on ne peut pas deviner sans risque.** Deux
parties inversées donnent un fichier de la *bonne durée*, donc faux sans que
rien ne le signale. Il est déduit des noms — avec les nombres comptés comme des
nombres, `part10` après `part2` et non entre `part1` et `part2` — puis
**montré** dans un tableau, et corrigeable par `Ctrl+↑/↓` avant de lancer.

**L'appariement est contrôlé avant la copie**, pas au bout de 30 Go. mkvmerge
distingue deux niveaux de refus, l'écran aussi : un codec vidéo, une définition
ou un format audio différents **bloquent** ; une piste audio ou de sous-titres
en trop se contente d'une **réserve** annoncée, mkvmerge n'appariant que les
rangs communs. Confondre les deux, c'est soit refuser un collage possible, soit
laisser produire un fichier amputé sans le dire — la leçon d'IE-52.

**La durée du fichier produit est comparée à la somme des parties.** Un
mkvmerge tué en cours de route laisse un fichier lisible et court, qui passerait
sinon pour un collage réussi : c'est le piège d'IE-41, où un ffmpeg mort passait
pour un film court.

Détails :

- Suffixe `_[join]`, **absent de `SUFFIX_BY_ACTION`** comme `_[mux]` et pour une
  raison plus forte : un fichier collé n'existe que pour être encodé ensuite.
  L'écarter du scan viderait la fonction de son objet.
- Nom déduit du préfixe commun aux parties, marqueur de numérotation retiré —
  `Film part1.mkv` + `Film part2.mkv` donnent `Film_[join].mkv`.
- **Rien n'est effacé** : les parties sont conservées, et le collage refuse
  d'écraser un fichier existant. `Ctrl+D` reste le seul geste qui supprime.
- L'écran s'arrête au fichier produit, sans enchaîner sur le dry-run comme le
  fait l'écran de mux : `⌫` le retrouve dans le navigateur, où toutes les
  touches valent pour lui comme pour les autres. C'était la demande — « après
  on le travaille normalement comme un autre ».
- La colonne du nom de fichier **reprend la largeur réglée sur l'accueil** :
  l'écran montre les mêmes fichiers, et une largeur propre — elle était figée à
  46 — y tronquait des noms qui se lisent entiers dans le navigateur.
- Exécution et progression reprises de `muxer.MuxProcess` : mkvmerge écrit la
  même sortie `#GUI#progress` qu'au mux, il n'y avait pas de second runner à
  écrire.

**Documentation** — spec § 9bis (module) et § 14.5bis (écran), `GUIDE.md`
§ 2.1bis, README § 4 et § 8. Le nouvel écran entre aussi dans le guide embarqué
(`H`), où les tests d'IE-30 l'attendaient : une touche déclarée doit être
expliquée et annoncée.

**30 tests dédiés** (`tests/test_collage.py`, plus la largeur de
colonne dans `tests/test_colonnes.py`), plus l'invariant de pied de page
et les tables du guide étendus au nouvel écran, et un scénario de smoke qui colle
trois clips réels : il vérifie l'ordre naturel, le réordonnancement, et le retour
du fichier collé dans l'accueil. **814 tests**, smoke TUI vert.

## [v0.8.7.0] — 2026-08-29

**Release.** Rassemble 0.8.6.1 et 0.8.6.2, et met la documentation au niveau du
lanceur qu'elle décrit.

### Un raccourci Bureau qui ouvre le bon terminal

Le rendu de l'interface dépend du **terminal hôte**, pas du shell. Un raccourci
qui vise `launch.bat` ouvre la console héritée de Windows — bordures
approximatives, glyphes manquants. Le README le déconseillait depuis toujours
au chapitre 10, sans donner le moyen de faire autrement.

`launcher/build.bat` compile désormais un lanceur d'une trentaine de lignes de
C#, avec le `csc.exe` que Windows livre déjà, et propose le raccourci
« IRIS ENCODE » sur le Bureau. Aucun binaire n'est versionné : l'exécutable et
l'icône sont produits sur place, l'icône étant conservée en base64
régénérable.

### La documentation suit

C'est ce que cette release ajoute au travail de la branche. Le lanceur existait,
mais il n'était mentionné qu'au § 5.1 du README — on pouvait dérouler toute
l'installation sans jamais le croiser.

- **README § 5** — le parcours d'installation se termine sur le raccourci, au
  lieu de s'arrêter à `launch.bat`.
- **README § 10** — le chapitre qui recommande Windows Terminal dit maintenant
  comment l'obtenir à chaque lancement, au lieu de le recommander en l'air.
- **README § 11** — trois symptômes propres au lanceur : exécutable bloqué par
  Smart App Control, `csc.exe` introuvable, console noire faute de Windows
  Terminal.
- **`GUIDE.md` § 0** — le guide s'ouvrait sur le parcours d'encodage sans dire
  comment ouvrir l'application. Il commence maintenant par là.

### Ce que 0.8.6.1 et 0.8.6.2 apportaient

- **Le guide rattaché au code** (0.8.6.1) — `GUIDE.md` était resté quinze
  incréments en arrière et annonçait `<` pour élargir une colonne, quand `<` la
  rétrécit. Quatre tests le tiennent désormais : toute touche annoncée doit
  répondre, et son en-tête suivre `version.py`.
- **Le lanceur** (0.8.6.2) — dossier `launcher/`, rebasé et renuméroté à la
  fusion, les deux branches ayant revendiqué le même numéro.

**778 tests**, smoke TUI vert.

## [v0.8.6.2] — 2026-08-29

### Un raccourci Bureau qui ouvre le bon terminal : IRIS_Encode.exe (`launcher/`)

Un raccourci qui pointe sur `launch.bat` s'ouvre dans la console héritée
(conhost) — précisément l'hôte que le README déconseille pour le rendu TUI.
Pour viser Windows Terminal il fallait écrire soi-même une cible
`wt.exe -d … cmd /c launch.bat`, sans icône propre.

Il n'existe pas de petit `.exe` open source tout fait et digne de confiance
pour ce rôle : les convertisseurs bat→exe sont non libres ou régulièrement
signalés par les antivirus, et un binaire pris sur étagère est de toute façon
invérifiable. Le dépôt embarque donc le sien, réduit à l'os :

- `launcher/IrisEncodeLauncher.cs` — une trentaine de lignes : ouvre
  `launch.bat` dans Windows Terminal via ShellExecute (`wt.exe` est un alias
  d'exécution de 0 octet que CreateProcess ne sait pas résoudre), bascule sur
  une console cmd classique s'il est absent, et refuse poliment de tourner
  loin de son dossier — le cas du fichier *copié* sur le Bureau au lieu d'un
  raccourci.
- `launcher/build.bat` — compile avec le `csc.exe` du .NET Framework 4.x
  livré avec Windows : rien à installer, aucun binaire tiers, le source du
  dépôt fait foi. Produit `IRIS_Encode.exe` à la racine (jamais versionné,
  `.gitignore`) puis propose de créer le raccourci « IRIS ENCODE » sur le
  Bureau.
- `launcher/iris.ico.b64` — l'icône, versionnée en base64 : le dépôt ne
  porte aucun binaire, `build.bat` la décode avec `certutil` (livré avec
  Windows). Générée de façon déterministe par `launcher/make_icon.py`
  (graine fixe : relancer le script reproduit le fichier à l'identique,
  l'icône reste vérifiable depuis le source).

`README.md` §5.1 documente l'usage, et l'alternative sans `.exe` — un `.lnk`
vers `wt.exe` — pour les machines où Smart App Control refuse un exécutable
sans réputation (même famille de blocages que le chapitre 1.4).

## [v0.8.6.1] — 2026-08-29

### `GUIDE.md` remis à jour, et rattaché au code

Le guide d'utilisation était resté en **0.8.1.23** — quinze incréments en
arrière. Assez pour qu'on ne sache plus ce qu'il décrit.

**Une erreur réelle trouvée en le relisant** : il annonçait `` `Tab` `<` `>` |
Choisir une colonne, l'élargir, la rétrécir ``, ce qui donne `<` pour élargir.
C'est l'inverse. `Maj+Tab`, qui remonte d'une colonne, n'était pas mentionné
non plus.

Ce que la revue a changé pour l'utilisateur y entre :

- **§ 2.1** — l'application masque du navigateur ce qu'elle a encodé
  (`_[hevc]`, `_[H264]`, `_[av1]`, `_[hdr10]`), et laisse `_[mux]` visible.
  Un fichier qui « manque » après un encodage, c'est cela.
- **§ 4.2bis** — le nouveau cas « ⚠ … → durées écartées de N % », ce qu'il
  veut dire et comment trancher.
- **§ 4.5** — le message « point d'insertion en retrait », et l'avertissement
  sur les pistes produites par `P` avant la v0.8.4.5, qui peuvent porter un
  passage en double.
- **§ 4.6** — les greffes étirées faites avant la v0.8.4.3 peuvent avoir perdu
  leur piste : à refaire.
- **§ 4.12** — « libx265 indisponible ici » sur `cinema_4k_quality`, pourquoi
  c'était le cas sur toute machine à carte graphique, et comment distinguer le
  défaut corrigé d'un ffmpeg réellement construit sans libx265.
- **§ 5** — comment couper la vérification des mises à jour au lancement, et
  depuis quand ce réglage fonctionne.

### Quatre tests rattachent le guide au code

`tests/test_aide.py` tenait déjà le guide **embarqué**, qui dérive des
`BINDINGS`. `GUIDE.md` est écrit à la main, et rien ne le rattachait : c'est
ce qui lui a permis de dériver quinze versions durant.

- Toute touche annoncée par une table du guide doit exister dans les
  `BINDINGS` de l'écran concerné, mixins compris. Vérifié : le test attrape
  bien une touche fantôme.
- L'en-tête du guide doit porter la version de `version.py` (règle 5.4).
- Un troisième test vérifie que l'extracteur trouve encore des touches à
  contrôler — un balayage devenu muet passerait au vert en silence.

Le périmètre est étroit à dessein : ces tests ne jugent pas une explication,
qui est du texte. Ils attrapent la promesse d'un geste qui ne répond plus.

**778 tests.**


## [v0.8.6.0] — 2026-08-29

**Release.** Rassemble 0.8.5.1 à 0.8.5.3 — les neuf dernières entrées de la
revue de `core/`. **Elle est close** : les quinze constats sont traités.

Comme pour la v0.8.5.0, aucun de ces défauts ne levait d'erreur, et les tests
d'alors passaient tous.

- **Tous les profils de l'utilisateur pouvaient disparaître** (IE-50) — une
  écriture tronquée de `profiles.toml`, et `load_all` ne rendait plus que les
  profils livrés. Sans recours, et un redémarrage n'y changeait rien.
- **L'application reproposait ses propres sorties au réencodage** (IE-49) — un
  `_[av1]` reparu au scan, un codec que la chaîne ne lit pas, et une décision
  qui propose de le réencoder en HEVC. Sur `basic_delete`, en effaçant
  l'original.
- **Une mesure acceptée pouvait porter une réserve que personne ne voyait**
  (IE-52) — un donneur d'un autre montage passait en silence.
- **Un réglage mort** (IE-51) — couper la vérification des mises à jour ne la
  coupait pas.
- **Une mise à jour ne rangeait pas comme une installation** (IE-54) — dovi_tool
  publié en binaire nu échouait à chaque lancement, quand une installation
  neuve de la même release réussissait.
- **Le genre AlloCiné tronqué à cinq caractères** (IE-53).
- **Trois coûts** : dix sous-processus en série au démarrage (IE-56),
  vingt-six `mkvmerge` pour un seul remux (IE-55), un prédicat écrit deux fois
  qui pouvait désynchroniser l'encodeur et l'accélération matérielle (IE-57).

### Ce que la revue a appris

**Trois des quinze défauts étaient la récidive d'une correction déjà faite
ailleurs dans le dépôt** — IE-50 pour IE-39, IE-54 pour IE-40, IE-58 pour la
disposition que trois lanceurs sur seize appliquaient déjà. À chaque fois le
correctif existait, à côté, et personne n'avait cherché les autres occurrences
de la même forme.

C'est pourquoi cinq tests de cette revue sont **structurels** plutôt que
comportementaux : ils lisent le source et refusent une forme, là où un test
d'exécution n'aurait couvert qu'un chemin. Aucun lancement de sous-processus ne
garde l'entrée du terminal ; aucun suffixe de sortie n'est écrit en dur dans un
filtre ; le sondage des encodeurs couvre ce que la commande peut demander ; le
prédicat HDR10 n'existe qu'en un exemplaire ; la ligne de touches ne s'efface
jamais.

**771 tests** — 677 au début de la revue, soit 94 de plus.

## [v0.8.5.3] — 2026-08-29

Les trois dernières entrées de la revue de `core/`. **Elle est close** : les
quinze constats sont traités.

### Le genre AlloCiné était tronqué à cinq caractères (IE-53)

`data.get("genre", [])[:5]` s'appliquait **avant** l'`isinstance(genres, str)`
qui suit. AlloCiné rend une chaîne nue quand le film n'a qu'un genre :
« Science fiction »[:5] vaut « Scien », que la normalisation emballe ensuite
consciencieusement en `["Scien"]`.

Le casting, dix lignes plus haut dans la même fonction, faisait déjà les deux
dans le bon ordre. La limite à cinq reste : elle existe pour l'affichage, et
réparer l'ordre ne devait pas la lever.

### Vingt-six processus mkvmerge pour un seul remux (IE-55)

`build_strip_command` traduit un index par piste retenue, et chaque traduction
relançait `mkvmerge -J` : six pistes audio et vingt sous-titres coûtaient
26 sous-processus — timeout de 30 s chacun — sur le même fichier, qui ne change
pas entre deux. `encoder.build_command` en relançait un par piste externe.

- `identify()` mémorise son résultat, **par état de fichier** : la clé porte le
  chemin, la taille et la date de modification. Un donneur remplacé entre deux
  passages est relu au lieu d'être servi depuis un cache qui ne le décrit plus.
  Un `stat()` contre un sous-processus, le compte est vite fait.
- Un résultat **vide** n'est pas mémorisé : c'est aussi ce que rend un mkvmerge
  absent, et l'installer en cours de session doit suffire.
- `set_mkvmerge_path()` vide le cache : ce qu'il contient a été lu par
  l'exécutable précédent.
- Le résultat est rendu en copie, pour qu'un appelant ne puisse pas vider le
  cache par inadvertance.

### Le prédicat du mode HDR10 « quality » était écrit deux fois (IE-57)

`hdr10_quality_check` et `hdr10_quality` étaient la même expression à trois
termes, mot pour mot, dans la même fonction, sans que rien entre les deux ne
change leurs entrées. Un seul nom désormais.

Ce prédicat décide **deux choses à la fois** : l'encodeur (`libx265`) et
l'absence de `-hwaccel`. Les modifier séparément aurait passé `-hwaccel` à un
encodage processeur, ou l'aurait retiré à un NVENC. Deux tests verrouillent la
bascule conjointe, un troisième refuse que l'expression réapparaisse en double.

**771 tests** (contre 757), dont quatre échouent sur le code d'avant.

## [v0.8.5.2] — 2026-08-29

Les trois entrées de `core/preflight.py`, prises d'un bloc : elles vivent dans
le même fichier et deux d'entre elles touchent le même chemin.

### `check_on_startup` était lu dans la mauvaise section (IE-51)

`check_for_updates` interrogeait `cfg["ffmpeg"]["check_on_startup"]`, alors que
la clé vit sous `[updates]` — c'est là que `config._DEFAULTS` la pose, là que
`config.toml` l'écrit, et là que la spec la documente. Le `.get(..., True)`
retombait donc toujours sur le défaut : le réglage était mort, et l'utilisateur
qui coupait la vérification pour éviter l'aller-retour réseau au lancement
continuait de le payer à chaque démarrage.

### Une mise à jour ne rangeait pas comme une installation (IE-54)

`_installer_for` appelait `_install_from_zip` en direct, sautant
`install_dovi_tool` et son `zipfile.is_zipfile` — le garde-fou posé par IE-40
précisément parce que « certaines releases publient un ZIP, d'autres
l'exécutable nu ». Sur une release en binaire nu, la mise à jour échouait à
chaque lancement (`BadZipFile`, « Mise à jour de dovi_tool échouée ») pendant
qu'une installation neuve de la même release réussissait.

- **`preflight.poser()`** est désormais le point de passage unique : il sait
  sous quelle forme chaque outil publie, et l'installation initiale comme la
  mise à jour l'appellent. Un test vérifie l'invariant plutôt que le symptôme —
  un même contenu doit donner le même résultat par les deux chemins.
- Les lambdas d'avant transformaient aussi un `_download` échoué en `b""`,
  remis à un extracteur qui n'avait plus qu'à échouer sur une archive vide, en
  nommant la mauvaise cause. Le téléchargement raté est maintenant un refus net.
- **Sur l'empreinte** : ce chemin ne vérifie aucun sha256, et il n'y en a pas à
  vérifier. `Update` n'en porte pas, parce que l'URL vient d'une découverte
  dynamique et non d'une source épinglée — c'est la limite que `_download`
  documente déjà. Rien à corriger ici, contrairement à ce que la revue laissait
  entendre.

### Le relevé des versions bloquait le démarrage (IE-56)

`check_tools` appelait `_get_version` sur les cinq outils l'un après l'autre, et
`_get_version` essaie `-version` puis `--version` avec 5 s de délai chacun.
mkvmerge et dovi_tool échouent sur le premier : jusqu'à dix lancements de
sous-processus en série — et `check_tools` repasse une seconde fois après une
installation de ffmpeg.

`platform.sonder_encodeurs`, juste à côté, énonce la position du projet — « les
sondages tournent en parallèle pour que le lancement n'en pâtisse pas » — et
emploie un `ThreadPoolExecutor` pour exactement ça. Le relevé des versions
l'emploie désormais aussi ; la localisation reste séquentielle, elle ne coûte
qu'un parcours du PATH.

**757 tests** (contre 742), dont quatre échouent sur le code d'avant.

## [v0.8.5.1] — 2026-08-29

Trois entrées de la revue de `core/`, prises par ordre de ce que l'utilisateur
perd : d'abord l'irrécupérable.

### `profiles.toml` pouvait emporter tous les profils de l'utilisateur (IE-50)

`save_all` et `_write_defaults` ouvraient le fichier en `"wb"` : **tronquer,
puis écrire**. Une coupure à mi-course laisse un TOML invalide ; `load_all`
avale l'erreur de syntaxe, affiche un avertissement et rend les seuls profils
livrés. Tout ce que l'utilisateur a créé ou modifié est perdu, sans recours, et
un redémarrage n'y change rien.

C'est mot pour mot IE-39, corrigé en v0.8.3.12 pour `config.toml` et jamais
porté ici — alors que ce fichier-là pèse plus lourd : une configuration se
refait en trois réglages, une bibliothèque de profils non.

- Écriture dans un provisoire, `flush` + `fsync`, puis `os.replace` — atomique
  sur NTFS comme sur POSIX. Le provisoire est retiré si quoi que ce soit échoue.
- Un verrou de module, comme `config.save` : deux écrans peuvent enregistrer.
- Les tests sont ceux d'IE-39, repris à la lettre : le défaut est le même, il
  doit se vérifier de la même façon aux deux endroits.

### L'application proposait de réencoder ses propres sorties (IE-49)

Le filtre « déjà produit ici » connaissait deux littéraux, `_[hevc]` et
`_[H264]`, **recopiés à quatre endroits** sans jamais dériver de
`SUFFIX_BY_ACTION`. L'application a depuis appris à écrire `_[av1]` et
`_[hdr10]`, et aucune des quatre copies n'a suivi.

Le cas coûteux est l'AV1 : ce codec n'est pas dans `CODECS_LISIBLES`, donc un
`Film_[av1].mkv` reparu au scan fait tomber la décision en CAS 3 — « codec non
lu par la chaîne » — qui propose de le réencoder en HEVC. Sur le profil livré
`basic_delete`, qui a `delete_source = true`, l'AV1 est effacé au passage :
perte de génération irréversible sur un fichier que personne n'a demandé à
retoucher.

- Un seul prédicat, `scanner.deja_produit()`, dérivé de `SUFFIX_BY_ACTION` :
  ajouter un codec au projet suffit désormais, le filtre suit.
- **`MUX_SUFFIX` en est volontairement absent**, contrairement à ce que
  proposait la revue. Un `_[mux]` n'est pas un encodage mais une greffe de
  pistes, et l'encoder ensuite est un geste légitime — l'écarter du scan
  rendrait le fichier invisible dans le navigateur. La spec § 15.2 l'affirmait
  pourtant exclu ; elle avait tort, et elle est corrigée.
- Un test refuse tout nouveau littéral `_[hevc]`/`_[H264]` dans ces filtres :
  le défaut n'était pas la valeur, c'étaient les quatre copies.

### Une mesure acceptée pouvait porter une réserve que personne ne voyait (IE-52)

`measure_audio` écrivait « durées écartées de N % — vérifiez qu'il s'agit bien
du même montage » dans `reason`, **alors que `ok` est vrai**. Or `reason` n'est
lu que sur les échecs : `label()` ne le regarde que dans sa branche
`if not self.ok`, `report()` n'y touche pas, l'assistant non plus.

Un donneur dont la durée s'écarte de plus de 6 % — donc un autre montage — était
donc accepté sans que rien ne le signale nulle part.

- Un champ `warning` distinct, porté par le compte rendu de l'écran de recalage
  et par la note de l'assistant. Un succès sous réserve s'affiche `⚠`, plus `✓`.
- `reason` garde son seul rôle : dire pourquoi une mesure a été refusée.

**742 tests** (contre 721), dont treize échouent sur le code d'avant.

## [v0.8.5.0] — 2026-08-29

**Release.** Rassemble les six incréments 0.8.4.3 à 0.8.4.8, tous issus d'une
revue `max` des 6 082 lignes de `core/` — ou de sa clôture.

Aucun de ces défauts ne levait d'erreur. Trois produisaient un fichier ou une
configuration faux en silence, deux bloquaient ou refusaient une opération
valide, un rendait une fonction réelle invisible. Les 677 tests d'alors
passaient tous : ce sont des trous de couverture, pas des régressions.

- **La piste greffée disparaissait après un mux préalable** (IE-43) — succès
  affiché, code de retour nul, fichier sans la VF qu'on venait de recaler.
- **`_deep_merge` partageait encore la moitié de ses branches** (IE-44) — la
  v0.8.1.5 n'avait corrigé qu'un sens ; un `config.toml` sans `[tui]` faisait
  planter l'ouverture du navigateur.
- **`cinema_4k_quality` refusé sur toute machine à carte graphique** (IE-45) —
  `libx265` n'était pas sondé, et « jamais sondé » valait « indisponible ».
- **`retime_audio` se bloquait pour de bon** (IE-46) — deux tubes dont un seul
  lu ; passé 64 Ko, ffmpeg reste suspendu sur son écriture.
- **Le donneur sortait en double** (IE-47) — deux points d'insertion qui se
  croisent donnent un `atrim` à l'envers, et le segment déjà écrit repart dans
  le suivant.
- **Le forçage à 48 kHz de l'AAC visait le mauvais flux** (IE-48) — un
  spécificateur nu, qui glissait d'un cran dès que la vidéo était mappée en
  tête.
- **Treize sous-processus se disputaient le clavier avec l'interface** (IE-58,
  hors revue, sorti de la clôture d'IE-46) — un `q` de passage tuait
  l'encodage.
- **Les touches qui modifient une valeur étaient les seules invisibles**
  (IE-36) — le pied de page ne les porte pas, et le bandeau les cédait à ses
  messages exactement quand elles servent.

Deux de ces défauts sont la récidive d'une correction déjà faite ailleurs et
jamais portée aux autres appels de la même forme — IE-50, encore ouverte, est
du même genre. Trois tests structurels ferment cette famille : le sondage des
encodeurs doit couvrir ce que la commande demande, aucun lancement ne garde
l'entrée du terminal, et la ligne de touches ne s'efface jamais.

**721 tests** (contre 677), dont vingt-trois échouent sur le code d'avant et
deux suspendent la suite. Smoke TUI vert, 28 captures.

## [v0.8.4.8] — 2026-08-29

### Les touches qui modifient étaient les seules que l'écran ne montrait pas (IE-36)

Signalé comme une fonction manquante : « il n'existe pas de recalage manuel de
la piste audio comme pour les sous-titres ». **Il existe** — le champ `Décalage`
de l'écran de recalage s'édite pour n'importe quelle piste, audio comprise, avec
trois pas et une liste de valeurs. Ce qui manquait, c'est sa trace à l'écran.

Deux surfaces auraient pu la porter, aucune ne le faisait :

- le **pied de page** dérive des `BINDINGS` (IE-30), et `←/→`, `+/-`,
  `Shift+↑/↓`, `Ctrl+↑/↓` y sont tous `show=False` faute de place. Les touches
  qui modifient sont exactement celles que le pied ne montre pas ;
- le **bandeau** les portait, mais dans le même emplacement que ses messages.
  Un avertissement de langue les chassait à l'arrivée sur l'écran — c'est l'état
  d'ouverture quand une piste n'a pas de langue — et un compte rendu de mesure
  les chassait juste après une mesure. Il ne restait que l'état où toutes les
  pistes ont leur langue et où rien n'a été mesuré : celui où il n'y a rien à
  régler.

Les prises de vue le confirment : ni `12-sync` ni `12b-sync-mesure` ne portait
une seule touche d'édition.

- **Le bandeau porte désormais deux choses séparées.** Première ligne : ce que
  sait faire le champ sous le curseur, qui ne s'efface jamais. Lignes suivantes :
  le message du moment. La boîte passe de quatre à cinq lignes — un refus de
  mesure en occupe trois, et les tronquer serait revenir au défaut d'IE-32.
- **La ligne est propre au champ.** Seul le décalage a trois pas ; sur les
  autres, `_change` ignore le pas et fait défiler les valeurs. Y annoncer
  « ±10 ms » enverrait chercher un réglage qui n'existe pas.
- `_set_hint` passe par la même recomposition : il écrivait directement dans le
  bandeau, ce qui aurait effacé la ligne du champ.
- **Seize tests**, dont quatre montent l'écran et relèvent le bandeau dans les
  trois états qui comptent — arrivée, après mesure, après navigation.

**Documentation** — `Ctrl+↑/↓` (livré en v0.8.3.9) et `R` (v0.8.3.x) manquaient
aux tables de touches de la spec § 14.4 et du guide § 2.4. Les deux y entrent.

**Hors périmètre, tel qu'arbitré** : le point de repère `R` reste réservé aux
sous-titres. Sur une piste audio l'application n'a aucune réplique à proposer ;
il faudrait deux instants saisis à la main, ce qui est une autre fonction que
celle-ci.

## [v0.8.4.7] — 2026-08-29

### Le forçage à 48 kHz de l'AAC tombait sur le mauvais flux (IE-48)

`audio_args` écrivait `-ar:{i}` — un spécificateur de flux **nu**, qui désigne
le flux de sortie n° i tous types confondus. Toutes les options voisines
(`-c:a:{i}`, `-b:a:{i}`, `-ac:a:{i}`) désignent au contraire la i-ème piste
audio.

`build_command` et `build_strip_remux_mp4` mappent la vidéo en premier : le flux
0 y est donc la vidéo. `-ar:0` tombait dessus et était ignoré, `-ar:1` tombait
sur la première piste audio alors qu'il avait été écrit pour la seconde. Le
réglage glissait d'un cran, et la piste AAC qui l'avait demandé ne le recevait
jamais. Aucun avertissement : une option audio posée sur un flux vidéo est
simplement inutilisée.

- `-ar:a:{i}`, la forme par type, correcte quel que soit l'ordre des `-map`.
  Un seul endroit à corriger : les trois chemins partagent `audio_args`.
- **Quatre tests**, un par contexte, tous en échec sur le code d'avant.

Le défaut était invisible sur le troisième chemin : `build_audio_command`
n'écrit que de l'audio (`-vn -sn -dn`), le flux 0 y **est** la piste 0, et la
forme nue s'y trouvait juste par accident. Une suite qui n'aurait couvert que
celui-là serait restée verte sur les trois — c'est la raison pour laquelle il a
son propre test.

## [v0.8.4.6] — 2026-08-29

### Treize sous-processus se disputaient le clavier avec l'interface (IE-58)

Relevé en clôturant IE-46, où seul `retime_audio` était en cause. Le balayage
des seize lancements du projet en a trouvé **treize** sans `stdin` redirigé :
tous héritaient de l'entrée du terminal, que l'interface Textual est en train
d'écouter.

ffmpeg lit `stdin` pour son clavier interactif — `q` l'arrête, `+`/`-` changent
sa verbosité. Deux lecteurs sur la même entrée se partagent les octets au
hasard : une frappe attrapée par ffmpeg ne parvient jamais à l'écran, et un `q`
de passage tue le décodage ou l'encodage en cours. Les fenêtres sont larges —
un décodage d'enveloppe dure plusieurs minutes, un `remove_dv` jusqu'à trente.

- **`stdin=subprocess.DEVNULL` sur les seize lancements**, ffmpeg, ffprobe,
  dovi_tool, mkvmerge, nvidia-smi et tar compris. La règle vaut aussi pour les
  outils qui ne lisent pas l'entrée aujourd'hui : aucun n'en a besoin, et c'est
  ce qui la rend vérifiable — donc tenable.
- **Un test structurel** parcourt `core/` et `tui/` en AST et refuse tout
  `subprocess.run` ou `subprocess.Popen` sans `stdin=`. Le défaut n'est pas dans
  un chemin d'exécution, il est dans ce qu'un appel **omet** : seule une lecture
  du source le voit. Deux tests l'accompagnent pour vérifier qu'il ne passe pas
  sur du vide — un fichier fautif fabriqué doit le faire échouer, et le balayage
  doit continuer de voir les seize lancements.

`EncoderProcess`, `MuxProcess` et `preview.launch` fermaient déjà `stdin` : les
trois endroits où quelqu'un s'était posé la question.

## [v0.8.4.5] — 2026-08-29

### Points d'insertion non croissants : le donneur sortait en double (IE-47)

`build_retime_command` découpe le donneur en
`atrim=start=précédente:end=celle-ci`. Une position en retrait sur la
précédente rend donc un `atrim` **dont la fin précède le début** : l'étage sort
un segment vide, et le morceau compris entre les deux positions — déjà écrit par
le segment d'avant — repart dans le suivant. Il se retrouve deux fois dans la
piste produite.

Rien n'empêchait le cas. Chaque frontière cherche son silence pour elle dans
±15 s (`CUT_SEARCH_S`), `find_silence` recule encore de la moitié de l'insert
pour le centrer, et le centre lui-même — `end_s − delay_ms` — recule dès que le
saut dépasse l'écart entre deux bascules : deux plages à 4 s d'écart séparées
par un saut de 6 s suffisent, sans qu'aucun silence n'y soit pour rien.

La piste fausse passait le code retour de ffmpeg **et** le contrôle de taille de
`retime_audio`, puis se greffait comme correcte.

- `plan_inserts` **impose la croissance** : une position en retrait est
  repoussée d'un bin sur la précédente, et la correction est signalée dans les
  réserves comme l'est déjà une frontière posée sans silence. Les durées ne
  bougent pas — on repousse le point, on n'ampute rien, ce qui garde
  l'invariant du mode : allonger n'efface jamais de contenu.
- Une position nulle est écartée par la même règle : elle rendait déjà un
  premier segment `atrim=0:0` vide.
- `build_retime_command` **refuse** un plan non croissant au lieu de fabriquer
  la commande. `plan_inserts` l'assure ; le vérifier rend l'invariant explicite,
  et rien en aval ne rattraperait un `atrim` à l'envers.
- **Six tests**, dont quatre échouent sur le code d'avant.

## [v0.8.4.4] — 2026-08-29

### `retime_audio` se bloquait quand ffmpeg remplissait le tube d'erreur (IE-46)

`stdout` et `stderr` étaient deux tubes distincts, dont un seul était lu au fil
de l'eau : `proc.stderr.read()` n'arrivait qu'après `proc.wait()`. Passé les
~64 Ko de tampon du second, ffmpeg se bloque sur son écriture — il ne sort
jamais, `stdout` n'atteint jamais sa fin, et la boucle de lecture ne rend jamais
la main.

Le graphe monté par `build_retime_command` aligne `2N+1` étages `atrim`/`asetpts`
devant un `concat` : exactement la forme qui produit un diagnostic par étage.
Vu de l'utilisateur, la barre d'avancement se fige pour de bon, sans qu'aucune
erreur ne remonte et sans autre issue que de tuer l'application.

- **Un seul tube**, `stderr=subprocess.STDOUT` — la disposition qu'emploie déjà
  `muxer.MuxProcess`. Les lignes en `clé=valeur` sont l'avancement de
  `-progress`, les autres sont gardées comme journal d'erreur, bornées aux vingt
  dernières : un graphe en défaut peut en produire des centaines, et le message
  utile est le dernier.
- **Quatre tests**, dont deux **suspendent la suite** sur le code d'avant : ils
  substituent à ffmpeg un interpréteur Python qui écrit 300 Ko sur `stderr`, et
  bornent l'appel dans un thread — sans cette borne une régression ne ferait pas
  échouer la suite, elle la figerait, exactement comme l'utilisateur.

Les deux autres `Popen` de `core/` sont hors de cause : `_decode_envelope`
écarte `stderr` sur `DEVNULL`, `EncoderProcess` ne tube que `stderr`.

**Reste ouvert au même endroit** : `retime_audio` n'impose pas
`stdin=DEVNULL`, là où `EncoderProcess` et `MuxProcess` le font — ffmpeg hérite
donc de l'entrée du terminal. Constat séparé, non traité ici.

## [v0.8.4.3] — 2026-08-29

Trois défauts relevés par une revue de `core/`. Aucun ne lève d'erreur : deux
produisent un fichier ou une configuration faux en silence, le troisième refuse
un profil au nom d'une mesure qui n'a pas eu lieu.

### La piste greffée disparaissait après un mux préalable

Une piste étirée ne peut pas entrer par ffmpeg : mkvmerge la greffe d'abord vers
un intermédiaire, ffmpeg encode celui-ci. L'écran d'encodage vidait alors
`external_tracks` — à raison, ffmpeg ne doit pas rouvrir les donneurs — mais
`build_command` ne mappait plus que les pistes de la source. Les greffées, bien
présentes dans l'intermédiaire, n'étaient reprises nulle part.

ffmpeg ne s'en plaint pas : il encode ce qu'on lui demande, rend un code de
retour nul, et l'écran affiche un succès. L'utilisateur récupérait un fichier
sans la VF qu'il venait de mesurer et de recaler.

- Les pistes passent de `external_tracks` à **`FileDecision.premuxed_tracks`** :
  elles ne sont plus des entrées, mais elles restent à mapper.
- **`muxer.premux_track_order()`** donne l'ordre dans lequel mkvmerge les écrit
  — fichier par fichier, puis par tid croissant, et non dans l'ordre où elles
  ont été choisies. Prendre le second décalait chaque piste de son étiquette.
- Leur index part du nombre de pistes de la **source entière** : mkvmerge la
  recopie sans en écarter aucune, que la décision les garde toutes ou non.
- Langue, titre, drapeaux et `-c:a copy` s'appliquent comme pour une greffe
  directe — sans le `copy`, ffmpeg réencodait la piste dans le codec par défaut
  du conteneur.
- L'intermédiaire supprimé, les pistes **reviennent** dans `external_tracks` :
  un second essai sur la même décision doit repasser par le mux préalable.

### `_deep_merge` partageait encore la moitié de ses branches

La v0.8.1.5 avait corrigé `_deep_merge({}, _DEFAULTS)` — la machine **sans**
`config.toml`. L'autre sens restait entier : la récursion ne suivait
qu'`override`, si bien que `_deep_merge(_DEFAULTS, user)` rendait telles quelles
toutes les branches que le fichier utilisateur ne mentionne pas.

Un `config.toml` présent mais sans section `[tui]` donnait donc un `cfg` dont
`['tui']` **était** celui du module. Le premier `reset_browser_columns` y
supprimait les colonnes par défaut, et l'ouverture du browser mourait sur un
`KeyError: 'columns'`.

Les valeurs de `base` sont désormais recopiées par la même récursion que celles
d'`override`.

### `cinema_4k_quality` était refusé sur toute machine à carte graphique

Le mode HDR10 « quality » encode sur processeur avec `libx265` : les métadonnées
statiques qu'il injecte passent par `-x265-params`, que les encodeurs matériels
n'exposent pas. Mais le sondage du lancement n'essayait que les trois encodeurs
de la plateforme, et `peut_encoder` ne distingue pas « sondé et refusé » de
« jamais sondé » — les deux valent `False`. Le lancement refusait donc
l'encodage avec « libx265 indisponible ici », sur une machine où ffmpeg le
livre pourtant.

**`platform.encodeurs_a_sonder()`** énumère maintenant tout ce que
`build_command` peut choisir, `libx265` compris, et l'application sonde cette
liste-là. Un test relie les deux : ce que la commande demande, le sondage le
couvre.

## [v0.8.4.2] — 2026-08-29

### `bootstrap.ps1` échouait sur une installation neuve de Windows 11

Sur une machine vierge, l'installation s'arrêtait à la dernière étape :

```
error: Failed to inspect Python interpreter from provided path at `.venv\Scripts\python.exe`
  Caused by: Une stratégie de contrôle d'application a bloqué ce fichier. (os error 4551)
  Installation des dépendances impossible.
```

**Smart App Control**, actif par défaut sur une installation *propre* de
Windows 11 — jamais sur une machine mise à niveau, ce qui explique qu'aucun
poste de développement ne l'ait vu — refuse d'exécuter les binaires sans
réputation établie auprès de l'ISG.

Ce n'est pas la signature qui décide : le CPython téléchargé par `uv` n'est pas
signé non plus, et il s'exécute sans difficulté — il est assez répandu pour
avoir une réputation. Le fichier bloqué est le `python.exe` que **`uv venv`**
pose dans `Scripts\` : un trampoline que uv fabrique à la volée, avec le chemin
de sa cible embarqué dedans. Empreinte unique à chaque environnement, donc
réputation impossible à acquérir.

- **Le `.venv` est créé par le module `venv` de l'interpréteur**, et non plus
  par `uv venv`. Ce module copie le redirecteur livré dans la distribution
  (`Lib\venv\scripts\nt\python.exe`, 262 144 octets) — mêmes octets pour tout le
  monde, réputation acquise. Vérifié : le `python.exe` du `.venv` en est la
  copie exacte. `uv` garnit ensuite cet environnement comme avant, inchangé.
- **Le `.venv` est reconstruit de zéro** dès qu'on atteint l'étape 3, `-Force`
  ou non. On n'y arrive que s'il manquait ou était incomplet, et un
  environnement laissé à moitié construit se répare mal. C'est aussi ce qui
  répare les machines déjà touchées par le blocage.
- **`Test-EnvComplet` survit à un `python.exe` inexécutable.** Il lançait
  l'interpréteur sans filet : sur un `.venv` bloqué, le script mourait sur
  l'erreur PowerShell brute au lieu de constater l'environnement incomplet.
- **L'erreur 4551 est nommée et expliquée.** L'utilisateur recevait
  « Installation des dépendances impossible », qui ne lui apprenait rien. Le
  script reconnaît maintenant le blocage dans la sortie de la commande et
  indique les deux issues : installer Python depuis python.org (binaires signés
  PSF, `launch.bat` le retiendra), ou désactiver Smart App Control — en disant
  que cette désactivation est définitive.

**Le diagnostic porte sur le texte de l'erreur, pas sur l'état du registre.**
La première version de ce correctif interrogeait
`VerifiedAndReputablePolicyState` : elle annonçait Smart App Control sur une
machine en mode *évaluation*, où rien n'est bloqué, et l'aurait fait aussi bien
sur une panne réseau. Un message qui accuse le mauvais coupable coûte plus qu'il
ne rapporte.

Vérifié de bout en bout sur la machine cliente (blocage reproduit, correctif
validé) et par une installation complète depuis zéro sur poste de développement.


## [v0.8.4.1] — 2026-08-29

### Ménage du dépôt, devenu public

- **`CLAUDE.md`** — sorti du dépôt **et de son historique**. C'est un
  aide-mémoire local pour Claude Code, pas un document du produit : il restait à
  l'état v0.8.1.5 alors que le projet est en 0.8.4.x, renvoyait à un fichier
  n'existant que sur le poste de développement, et ses échappements markdown le
  rendaient illisible sur GitHub. Le fichier reste en place localement, ignoré.
- **`audit.md`** — retiré de l'arbre. Rapport d'audit de la v0.7, rédigé le
  10 juin 2026 pour un public non technique, devenu obsolète trois versions
  mineures plus tard.

**Pourquoi les deux ne sont pas traités pareil.** `CLAUDE.md` décrivait
faussement l'état courant du projet à qui le lisait : le laisser dans
l'historique d'un dépôt public n'apportait rien. `audit.md` est un **instantané
daté** — l'historique est exactement où ce genre de document doit vivre. L'en
effacer falsifierait le fait qu'un audit a bien eu lieu à cette date.

L'archive de la v0.8.4.0 contient encore `audit.md`, et c'est correct : elle
correspond à son tag, qui n'a pas bougé.

## [v0.8.4.0] — 2026-08-29

Release. Rassemble les six incréments depuis la v0.8.3.6, dont le détail suit
plus bas. Trois choses en ressortent.

### L'application embarque son guide

`H`, depuis n'importe quel écran, ouvre la liste de **toutes** les touches avec
ce que chacune fait — y compris celles qui ne s'affichent nulle part ailleurs.
L'en-tête le rappelle en haut à droite. La liste est **dérivée des `BINDINGS`** :
seules les explications sont rédigées, et attachées à une action plutôt qu'à une
touche. Un guide écrit à côté du code dériverait comme le pied de page avait
dérivé — en pire, puisqu'on le consulte justement quand on ne connaît pas la
réponse.

### Une piste alignée n'est plus refusée par la mesure

Le classement des ratios d'étirement se faisait à la saillance seule, qui n'est
pas comparable d'un ratio à l'autre. Sur *Nom Série* S02E06, un ratio PAL
l'emportait à 160 secondes de la vérité, sur une corrélation de 0.26, pendant
que le vrai alignement — −10 ms, corrélation 0.83 — était écarté. La
corrélation choisit désormais le ratio.

Le réglage du décalage gagne au passage un **pas fin de 10 ms**
(`Ctrl+↑/↓`), pour finir d'approcher une valeur mesurée.

### Quatre défauts silencieux fermés

Revue de code complète de `core/` et `tui/`. Les quatre constats partageaient
un trait : aucun ne se signalait. Un décalage écrit sur la mauvaise piste, un
`config.toml` tronqué, un ZIP installé sous le nom d'un exécutable, un ffmpeg
mort dont l'enveloppe partielle passait pour le film entier.

Les correctifs sont couverts par douze tests dont **neuf échouent sur le code
d'avant**, mesuré en rejouant la suite contre l'ancien source.

---

**À l'installation** — rien n'a changé depuis la v0.8.3.6 : `launch.bat` installe
Python lui-même s'il n'en trouve pas (uv, un CPython, un `.venv`), sans droits
administrateur et sans rien écrire hors du dossier. La bannière nomme désormais
l'interpréteur retenu et son origine.

**677 tests**, smoke TUI de bout en bout, 28 captures d'écran.

## [v0.8.3.12] — 2026-08-29

Les quatre constats de la revue de code du 2026-08-29. Aucun ne se manifestait
par un message : c'est ce qu'ils ont en commun, et c'est ce qui les rendait
coûteux.

### IE-38 — La mesure vit sur la piste, plus sur son rang

Le worker de recalage emportait l'**index** de la piste et appliquait son
résultat à `self._tracks[i]` plusieurs minutes plus tard. Deux touches
n'étaient pas gardées pendant ce temps, alors que cinq autres l'étaient :

- **`D` retirait une piste** → les rangs glissaient. Trois pistes, mesure sur
  la deuxième, retrait de la première : le décalage s'écrivait sur la
  troisième, et `propager_recalage` le recopiait sur les sous-titres du
  **mauvais donneur**. La garde `0 ≤ i < len(...)` n'attrapait que le
  débordement, jamais le glissement.
- **`Backspace` quittait l'écran** → `dismiss` rendait la liste à l'écran des
  pistes, qui la tenait pour validée, et le worker continuait d'écrire dedans
  **après** cette validation.

La piste traverse désormais le worker, et `_rang()` la retrouve à l'arrivée —
par **identité**, pas par égalité : deux pistes du même fichier sont égales au
sens du dataclass, et comparer par égalité n'aurait fait que déplacer le
défaut. Si elle a disparu, le résultat est jeté. `_candidate` et `_segments`
suivent la même règle. Et le retour refuse pendant une mesure, comme les cinq
autres actions longues.

L'assistant gardait déjà toutes ses touches : le défaut était propre à l'écran
de recalage.

### IE-39 — `config.toml` : écriture atomique, et verrou entre threads

`save()` ouvrait en `"wb"` : **tronque, puis écrit**. Une coupure à mi-course
laissait un TOML invalide et l'application ne redémarrait plus — la famille de
la v0.8.1.4 par un autre chemin. On écrit désormais à côté, `fsync`, puis
`os.replace`, atomique sur NTFS comme sur POSIX.

Deux threads y écrivent : le worker d'encodage quand il enregistre une vitesse
mesurée, le thread d'interface quand une largeur de colonne change. Un verrou
module les sérialise.

### IE-40 — Le repli d'installation n'écrit plus un ZIP sous le nom d'un exe

L'extraction de `dovi_tool` était enveloppée d'un `except Exception: pass`, et
le repli « binaire direct » écrivait alors **les octets du ZIP** dans
`dovi_tool.exe` en annonçant « ✓ Installé ». Une erreur d'écriture pendant
l'extraction — disque plein, antivirus — produisait un exécutable corrompu
déclaré bon, dont le défaut ne se serait vu qu'au premier fichier Dolby Vision.

`zipfile.is_zipfile()` décide maintenant ce qu'est le contenu, et les erreurs
d'écriture remontent. Le repli garde sa raison d'être : certaines releases
publient l'exécutable nu.

### IE-41 — Un ffmpeg mort ne passe plus pour un film court

`_decode_envelope` appelait `proc.wait()` **sans regarder le code retour** :
fichier tronqué, ffmpeg tué, l'enveloppe partielle était rendue telle quelle et
la corrélation la prenait pour le film entier. Le recoupement par tiers
rattraperait une amputation grossière, pas quelques minutes.

Le code retour est vérifié, et un `try/except` tue le processus si la boucle
sort mal — un ffmpeg oublié décodait un film entier pour personne. L'`assert`
sur `proc.stdout` devient un vrai test : sous `python -O` il aurait disparu, et
le déréférencement aurait suivi.

### Vérification

`tests/test_revue_code.py` — douze tests, dont **neuf échouent sur le code
d'avant** (vérifié en rejouant la suite contre l'ancien source). Deux des trois
autres sont des non-régressions volontaires ; le troisième, le verrou entre
threads, passait au début sur le code défectueux — un `dump` réel dure quelques
microsecondes et huit threads peuvent se croiser sans se superposer. Une pause
rend désormais le chevauchement certain en l'absence de verrou.

677 tests, smoke TUI vert, et la mesure réelle sur *Nom Série* rend toujours
−10 ms à confiance excellente.

## [v0.8.3.11] — 2026-08-29

### Le guide nomme les touches, le pied de page les abrège

`ENTER`, `BACKSPACE`, `SHIFT+TAB`, `ESPACE`, `CTRL+HAUT` — en toutes lettres et
en capitales, là où le guide affichait `↵`, `⌫`, `⇧Tab`, `␣`, `Ctrl+↑`.

Les deux endroits n'ont pas la même contrainte. Le pied de page tient en trois
lignes : un glyphe y vaut une colonne, et c'est ce qui décide. Le guide a de la
place et le devoir inverse — « ⇧Tab » se devine, « SHIFT+TAB » se lit. Un glyphe
se cherche sur le clavier, un nom s'y trouve, et on ouvre le guide justement
parce qu'on cherche.

Les capitales suivent `raccourcis()`, qui les impose déjà dans les bandeaux : une
touche s'écrit partout de la même façon. Elles détachent aussi le nom de son
explication, ce qui compte dans une colonne de quarante lignes.

`TOUCHES_LONGUES` ne couvre que les touches dont la forme courte est un symbole ;
les autres — TAB, HOME, F1, CTRL+D — étaient déjà écrites, et `touche_longue`
retombe sur `TOUCHES`. Deux tests tiennent la règle : aucun glyphe dans la
colonne des touches, et toutes en capitales.

## [v0.8.3.10] — 2026-08-29

### Le guide d'utilisation entre dans l'application

`H` ouvre, depuis n'importe quel écran, la liste de **toutes** les touches avec
ce que chacune fait. L'en-tête le rappelle en haut à droite : « H Aide », le seul
endroit visible depuis tous les écrans, y compris ceux dont le pied de page est
déjà plein.

**La liste est dérivée des `BINDINGS`.** Seules les explications sont rédigées, et
elles sont attachées à une *action* (`measure`, `apply_segments`…), pas à une
touche : une touche qu'on déplace emporte son explication avec elle.

C'est la leçon d'IE-30 appliquée au guide. Un pied de page écrit à côté des
`BINDINGS` avait fini par ne plus les décrire, sans que personne le voie. Un
guide dériverait de la même façon, en pire : on le consulte précisément parce
qu'on ne connaît pas la réponse, donc on n'est pas en position de repérer
qu'elle est fausse.

`tests/test_aide.py` vérifie les **deux sens** : toute touche déclarée est
expliquée, et toute explication porte sur une action qui existe encore. Le
premier attrape la touche ajoutée sans un mot ; le second l'explication d'une
fonction supprimée, qui survivrait en décrivant un comportement disparu.

Le guide couvre aussi les touches `show=False` — les champs éditables, le pas
fin, la navigation — celles-là mêmes qu'IE-36 signale comme invisibles.

### Trois pièges rencontrés

- **`H` dans une saisie.** Une liaison prioritaire au niveau de l'application
  passe avant le widget focalisé : taper « h » dans un nom de profil aurait
  ouvert le guide au lieu d'écrire la lettre. La liaison est donc sans priorité,
  et `action_aide` refuse en plus d'agir quand une saisie a le focus. Le smoke
  TUI tape la touche dans un champ et vérifie que la lettre s'écrit (`[18c]`).
- **L'horloge disparue.** Deux widgets `dock: right` se recouvrent au lieu de
  s'empiler — l'horloge s'était effacée sans que rien ne le signale, repéré à la
  capture. Un seul widget porte désormais les deux : « H Aide · 00:12:34 ».
- **Le nettoyage du smoke.** L'encodage lancé au scénario 13 tournait encore
  quand le dossier temporaire était supprimé : ffmpeg tenait le fichier, et le
  harnais sortait en erreur une fois sur deux. Le processus est coupé avant de
  quitter le scénario.

662 tests, smoke TUI vert trois fois d'affilée, 28 captures.

## [v0.8.3.9] — 2026-08-29

### Un pas de 10 ms pour affiner le décalage

Le réglage n'avait que deux pas : 100 ms et 1 s. Une mesure rend souvent la
bonne valeur à quelques dizaines de millisecondes près, et on ne pouvait pas
s'en approcher — de −1 100 on passait à −1 000, sans jamais atteindre −1 050.

`Ctrl+↑` / `Ctrl+↓` déplacent le décalage de dix millisecondes.

**Sur la touche demandée.** `Ctrl+±` n'est pas transmissible de façon fiable :
Textual n'a même pas de nom pour `ctrl+plus`, et en mode terminal virtuel —
celui qu'il active aussi sous Windows — `Ctrl+=` ne produit généralement aucun
code. Seul `Ctrl+-` passe, sous le nom `ctrl+underscore` (0x1F). Un pas qui ne
marcherait que dans un sens serait pire que pas de pas du tout.

Les deux directions sont donc portées par `Ctrl+↑/↓`, séquences VT standard
toujours transmises, avec les variantes `Ctrl+±` liées en alias pour les
terminaux qui savent les envoyer. Le bandeau annonce la flèche — celle sur
laquelle on peut compter.

**Vérifié là où c'était risqué.** La question n'était pas que la liaison soit
déclarée mais qu'elle traverse le `DataTable`, qui étouffe les touches avant le
système de bindings. Le smoke TUI presse les touches et lit la valeur obtenue
(`[11a]`). `tests/test_pas_decalage.py` vérifie en plus qu'au moins un nom
**connu de Textual** figure dans chaque liaison : une liaison sur un nom inconnu
ne déclenche jamais rien, et ne le dit pas.

## [v0.8.3.8] — 2026-08-29

### Une piste audio alignée était refusée par la mesure

Signalé sur *Nom Série* S02E06 : le sous-titre se mesurait bien (−13 170 ms),
la piste audio VF était rejetée — alors que les deux fichiers durent 1:29:40 et
1:29:38, à deux secondes près.

Les deux pistes étaient en réalité **alignées à dix millisecondes près**.

`_search` essaie chaque ratio d'étirement de la grille et retenait le pic le plus
**saillant**. Sur cette paire :

| ratio | décalage | Pearson | saillance |
|---|---|---|---|
| (1, 1) | −10 ms | **0.83** | 546 |
| (24000, 25025) — PAL→film | +160 280 ms | 0.26 | **1008** |

Le ratio PAL l'emportait sur une corrélation de 0.26 — du bruit — à cent
soixante secondes de la vérité. Le recoupement par tiers refusait ensuite ce
résultat aberrant, à juste titre, et la mesure se soldait par un « montage
différent » qui n'expliquait rien.

**La saillance ne se compare pas d'un ratio à l'autre.** `_rescale` change la
longueur du signal ; la médiane et le MAD qui normalisent la saillance sont
calculés sur une courbe de corrélation d'une autre taille, donc sur une autre
échelle. Comparer ces nombres revient à comparer des degrés et des kelvins.

La corrélation choisit désormais le ratio ; la saillance garde son rôle —
dire si le pic vaut quelque chose — et départage à corrélation comparable
(0.10 d'écart). Le seuil est calé sur la situation que la grille doit
distinguer : sur une paire réellement étirée, le vrai ratio sort à 0.9955 et
son plus proche voisin — 24/25 contre 24000/25025, deux valeurs à 0.1 % l'une
de l'autre — à 0.7993.

Résultat sur la paire signalée : −10 ms, confiance **excellente** (0.83),
recoupée sur les trois tiers avec 0 ms de dispersion.

Le sous-titre, lui, reste à −13 170 ms — vérifié, la correction ne le déplace
pas. L'écart entre les deux valeurs est normal : le `.srt` vient d'un DVDRip
Netflix, une autre source que la VF 720p.

## [v0.8.3.7] — 2026-08-29

### La bannière dit quel Python tourne

```
╔═══════════════════════════════════════════╗
║  IRIS ENCODE  v0.8.3.7                    ║
║  Python 3.12.14 · .venv local             ║
╚═══════════════════════════════════════════╝
```

Depuis la v0.8.3.6, `launch.bat` choisit entre trois candidats — le `.venv`
local, le Python du PATH, celui que `bootstrap.ps1` installe. Le choix était
**silencieux** : rien à l'écran ne disait lequel avait gagné. C'est pourtant la
première chose à savoir quand une dépendance manque ou qu'une version surprend.

La version est donnée entière, correctif compris : `3.12.14`, pas `3.12`. Un
correctif de patch change des comportements, et un numéro tronqué empêche de
comparer deux postes.

Écrit dans `main.py`, pas dans `launch.bat` : `main.py` est le chemin autonome
et tourne quel que soit le lanceur. L'inscrire des deux côtés aurait dupliqué
l'information — la divergence silencieuse fermée en v0.8.3.5 pour le pied de
page et en v0.8.3.6 pour la liste des dépendances.

`tests/test_banniere.py` vérifie les deux branches de la détection, et que la
ligne tient dans le cadre — dessiné à largeur fixe, il se crèverait sur un
débordement, et c'est la première chose que voit l'utilisateur.

## [v0.8.3.6] — 2026-08-29

### L'installation ne demande plus rien

Python était le seul prérequis que l'application ne savait pas satisfaire
elle-même. Ce n'était pas un oubli mais une contrainte mécanique : le code qui
télécharge ffmpeg, mkvmerge et dovi_tool *est* du Python, et ne peut donc pas
s'exécuter avant lui.

`bootstrap.ps1` est cette exception, écrite en PowerShell. Il suit la convention
du reste de l'outillage — récupérer dans `bin/`, sans droits administrateur,
sans toucher au PATH ni au registre :

1. **`uv`** — un exécutable unique, téléchargé depuis GitHub, une dépendance de
   plus à côté de ffmpeg et mkvmerge ;
2. **un CPython 3.12**, que `uv` va chercher lui-même ;
3. **un `.venv` local**, garni depuis `requirements.txt`.

Tout tient dans le dossier de l'application. Copier le dossier sur une clé,
c'est copier l'installation entière — la portabilité que `launch.bat` protège
depuis l'origine.

`launch.bat` choisit désormais son interpréteur : le `.venv` s'il est complet,
sinon le Python du PATH s'il annonce 3.11 ou mieux, sinon le bootstrap. Un
Python système qui convient est *utilisé*, jamais remplacé — mais si `pip`
échoue dessus (poste verrouillé, dépôt interne, permissions), le lanceur bascule
sur l'environnement isolé plutôt que de s'arrêter sur un message.

Le script vérifie sa sortie en important les six modules, plutôt que de se fier
au code de retour de `uv` : une installation interrompue laisse un `.venv`
présent et incomplet, exactement l'état qu'un code de retour nul ne distingue
pas. Même principe que `pistes_audio_vides`.

Testé sur le chemin froid complet — sans uv, sans `.venv`, sans Python dans le
PATH : téléchargement, installation, vérification, lancement.

### Deux pièges rencontrés en chemin

- **La BOM.** Sans BOM UTF-8, Windows PowerShell 5.1 lit les accents du script
  en ANSI et ne parse plus les chaînes. Le fichier en porte une.
- **`for /f` et les guillemets.** L'appel qui lit `version.py` se cassait dès
  que l'exécutable *et* l'argument étaient entre guillemets — la version
  disparaissait du bandeau sans erreur. Les `^"` encadrants le corrigent.

### La liste des dépendances vit désormais en quatre endroits

Deux dans `launch.bat`, deux dans `bootstrap.ps1`, plus `main.py` — chacun
répondant à une question différente, aucun superflu. `tests/test_deps.py` exige
maintenant que **tous** disent la même chose que `requirements.txt`, et que les
quatre appels des deux scripts coïncident entre eux. C'est la même divergence
silencieuse que le pied de page en v0.8.3.5, fermée avant qu'elle s'ouvre.

## [v0.8.3.5] — 2026-08-29

Les huit constats de la revue du 2026-08-28 (IE-28 à IE-33), plus deux défauts
d'avancement rapportés en cours d'encodage.

### Ce qui déborde se voit déborder

Sept constats sur huit étaient la même famille : une valeur coupée net, qui
reste plausible une fois coupée. `→ HEVC → HDR10` rendu `→ HEVC →` se lit comme
une décision complète — le sort du Dolby Vision avait disparu sans laisser de
trace, et les trois sorties possibles s'affichaient à l'identique.

Corriger une colonne à la fois n'avait jamais suffi ; la famille revenait à
chaque version depuis IE-01. Trois garde-fous la remplacent :

- **`cellule()`** — toute cellule de table passe par elle, et elle pose
  l'ellipse. `hdmv_pgs_sub`, `→ HEVC → HDR10`, `34.6 Go` : ce qui manque se
  voit manquer.
- **Des planchers qui tiennent le contenu** — `COLUMN_MIN_WIDTHS` couvrait deux
  colonnes sur onze. Les colonnes à valeurs énumérables (décision, Dolby Vision)
  ont désormais un plancher, et `tests/test_troncature.py` énumère les libellés
  que chacune peut produire : un libellé qui s'allonge sans que le plancher
  suive fait échouer la suite.
- **Un plafond au redimensionnement** — IE-02 avait donné un plancher par
  colonne, rien ne limitait la somme. Mesuré sur le dry-run : 186 colonnes
  persistées pour un terminal de 160. `>` s'arrête à la largeur réelle, donne
  la place qui reste plutôt que rien, et dit pourquoi il s'arrête.

### Une touche déclarée s'annonce

La touche `R` du point de repère était déclarée `show=True` et n'apparaissait
nulle part : la liste du pied de page était écrite à la main, à côté des
`BINDINGS`, et les deux ont divergé en silence. L'assistant, lui, construisait
son pied de page avec `actions=[]` — ses huit touches n'étaient annoncées nulle
part.

`actions_ecran()` lit les `BINDINGS`. L'assistant filtre par étape : proposer
« Encoder » au moment de choisir le fichier n'aide personne, et `↵` garde le
même sens d'un bout à l'autre — avancer.

`tests/test_footer_bindings.py` porte sur le pied de page **complet**, bande 2
comprise, en relisant l'appel `footer_line2` de chaque `compose()`. C'est ce
test qui a rattrapé le `⌫ Retour` que la dérivation venait de faire disparaître
de quatre écrans.

### Trois défauts d'affichage dans l'écran des pistes

- `── SOUS-TI` : les intitulés de section vivaient dans une colonne de dix
  caractères. Le trait décoratif part dans les autres cellules — la ligne se lit
  comme une règle en travers de la table — et la colonne prend la largeur du
  plus long intitulé.
- La colonne **Source** portait deux sens : le motif de sélection pour l'audio,
  le titre déclaré pour les sous-titres. Les deux comptent : ce sont deux
  colonnes.
- Une piste écartée laissait une case **vide**, qui se lit comme une donnée
  manquante et non comme une décision. Elle dit `← écartée`, du même mot
  partout.

### L'avancement, rapporté en cours d'encodage

- **La barre globale restait à 0 %.** Le compte ne portait que sur les fichiers
  *achevés* : sur un encodage d'un seul fichier — le cas ordinaire depuis
  l'assistant — elle affichait 0 % pendant deux heures pendant que la ligne du
  fichier annonçait 69 %. Deux chiffres contradictoires à l'écran, dont le plus
  visible était le faux. Le fichier en cours compte désormais pour sa fraction,
  et l'en-tête dit aussi `2/7 terminés`.
- **La ligne d'avancement était chassée par la commande.** La zone du bas avait
  une hauteur fixe de cinq lignes ; la commande ffmpeg s'y enroule sur quatre ou
  plus et occupait tout, poussant hors champ frame, fps, vitesse et temps
  restant. La zone suit son contenu, et l'avancement passe devant la commande.

### Outillage

`tests/shots_tui.py` — le générateur des vingt-sept captures — est **versionné**.
Il était ignoré par git depuis la première revue : c'est pourtant lui qui a
trouvé le détournement de la touche `T`, qu'aucun test ni relecture ne voyait.
Un garde-fou qui n'existe que sur une machine disparaît au premier clone.

## [v0.8.3.4] — 2026-08-28

### `T` ouvrait l'assistant au lieu de l'écran des pistes

La bascule de mode avait été branchée sur `action_open_tracks`, qui sert à la
fois à `↵` et à `T`. Les deux touches ont été détournées d'un coup, et l'écran
des pistes devenait **inatteignable en mode assistant** — alors que la consigne
ne visait que `↵`.

Seul `↵` dépend du mode désormais ; `T` garde son sens partout.

Ni la suite de tests ni la relecture ne le voyaient. C'est le harnais de captures
qui a buté dessus pendant la revue d'interface, en cherchant `TracksScreen` et en
trouvant `WizardScreen` — et le guide, audité la veille, affirmait pourtant que
`T` fonctionnait « quel que soit le mode ». Le scénario 15 du smoke TUI le
verrouille.

## [v0.8.3.3] — 2026-08-28

### Le guide rattrape le code

Audit des tables de raccourcis contre les `BINDINGS` réellement déclarés. Sept
écarts, dont trois qui rendaient une fonction introuvable :

- la touche **`W`** — qui change ce que fait `↵` sur un fichier — n'était nulle
  part dans le tableau du browser ;
- **`R`**, le point de repère, manquait dans celui du recalage ;
- le choix des pistes d'un donneur se fait à l'**espace**, ce que la section ne
  disait pas : on pouvait croire qu'`↵` suffisait.

`Ctrl+Home` avait son propre chapitre, coincé **après** les sous-sections de
dépannage. Une touche valable partout appartient aux conventions communes : elle
y est passée, et le chapitre orphelin a disparu.

Deux affirmations devenues fausses ont été corrigées : le mode se lit désormais
à trois endroits et non plus seulement dans la barre de profil, et « le signal
d'un sous-titre est trop creux pour retrouver les plages seul » n'est plus vrai
depuis la détection par accord.

### Un chapitre « Cas d'usage »

Cinq parcours complets, du besoin au fichier produit : ajouter une VF et ses
sous-titres à une VO, réencoder une arborescence entière selon le profil, rendre
lisible un 4K Dolby Vision qui bloque à la lecture, ne garder que certaines
langues, recaler un sous-titre trouvé sur internet.

Chacun est vérifié contre le code, pas rédigé de mémoire : `F3` n'agit que sur
un dossier et écarte les fichiers déjà assez compressés — le guide le dit
maintenant, parce qu'un fichier absent de la liste inquiète.

### `subtitle_languages` devient réglable

La clé existait depuis la v0.8.2.0 mais le formulaire de profil ne l'exposait
pas : il fallait éditer `profiles.toml` à la main. Elle a désormais son champ,
sous les langues audio. **Vide = toutes**, comme avant l'existence de la clé.

Écrire un cas d'usage sur les langues est ce qui l'a révélé.

## [v0.8.3.2] — 2026-08-28

### Le point de repère propose la réplique, au lieu de la demander

La première version demandait **deux** instants : celui écrit dans le
sous-titre et celui entendu. C'était obliger à charger le fichier dans un
lecteur rien que pour relire une valeur que l'application connaît déjà.

`R` propose désormais une réplique et son horodatage ; il ne reste qu'un nombre
à trouver. `↓` et `↑` en proposent une autre — une réplique peut tomber dans un
passage muet, ou ne pas se retrouver à l'oreille.

Six répliques sont proposées, réparties dans le film. Sont écartées celles de
moins de dix-huit lettres, qui ne se repèrent pas — « Oui. » n'aide personne —
et celles des trente premières et dernières secondes, souvent des cartons de
générique communs à toutes les versions.

## [v0.8.3.1] — 2026-08-28

### Un point de repère quand la mesure ne peut pas conclure

Certains couples ne se mesurent pas, et aucun réglage n'y changera rien : un
sous-titre dont l'adaptation diffère de celle du doublage plafonne à **0,117**
pour un seuil de 0,25, *même parfaitement aligné*. La corrélation n'y est pas
fiable — mais elle reste utilisable si on lui dit **où** chercher.

`R`, sur l'écran de recalage, demande deux instants : celui écrit dans le
sous-titre, celui où on l'entend. La recherche se centre alors sur leur écart
et se resserre à ±12 s. Sur le fichier du signalement, elle retrouve les trois
plages — +280 / +1480 / +5580 ms là où la vérité établie à l'oreille est
+300 / +1500 / +5600.

**Un ancrage faux ne reste pas muet, et c'est le piège.** La recherche
mal centrée trouve un pic secondaire dont la régularité compose des plages
d'allure honnête — mesuré : +1600 ms là où l'utilisateur annonçait −8000. C'est
le **désaccord** entre les deux qui trahit l'erreur, pas l'absence de résultat.
`accord_avec_ancre()` le vérifie, et le refus nomme les deux valeurs pour que
l'utilisateur sache quoi corriger.

Deux défauts trouvés en chemin par les tests, pas à la relecture : le centre de
recherche était nommé `c`, **écrasé par la variable de corrélation** dans la
boucle — le contrôle de borne comparait un décalage à un coefficient, et ne se
déclenchait donc jamais près de zéro ni jamais loin. Et écarter un palier isolé
pouvait couper en deux un palier qui n'en formait qu'un : les plages voisines de
même décalage sont désormais recollées.

### Du code mort retiré

`decision.ambiguites()` détectait les langues revendiquées par plusieurs pistes.
La refonte de l'assistant l'a rendue inutile — sa table montre toutes les pistes
avec leur nom et se coche à l'espace — et elle n'avait plus d'appelant depuis.
Retirée avec ses tests : c'est ce changement-là qui l'avait orpheline.

## [v0.8.3.0] — 2026-08-28

Version publiée. Elle rassemble treize incréments, dont trois qui changent ce
que l'application sait faire — le détail de chacun reste dans les sections
0.8.2.5 à 0.8.2.17 ci-dessous.

**L'assistant devient un écran autonome.** Cinq étapes, `↵` pour avancer, un
fichier à la fois. `W` bascule depuis l'accueil, et le mode se lit dans la barre
de profil, dans le libellé de la touche et dans la couleur du footer. La mesure
d'une piste greffée se lance et s'applique toute seule, jauge à l'appui.

**Une piste audio transcodée pouvait disparaître sans un mot.** Deuxième
exemplaire d'un défaut ouvert puis classé faute d'explication : quand une même
invocation ffmpeg décode une piste sans perte et mappe un sous-titre au premier
repère tardif, la piste n'est pas écrite — code de retour nul, fichier amputé.
Une passe audio séparée le contourne, et la sortie est désormais relue : un
succès se vérifie, il ne se déduit pas d'un code de retour.

**Des plages de décalage détectées par accord plutôt que par force.** Certains
sous-titres plafonnent sous le seuil de confiance même parfaitement alignés ;
leur décalage est pourtant stable, et c'est cette régularité qui est lue.

Le reste : `Ctrl+Home` pour revenir à l'accueil depuis tout écran, la confiance
affichée en mots, la piste greffée qui est enfin celle qu'on a choisie, le nom
des sous-titres lu et affiché en entier, et le plafond de transcodage E-AC3
ramené au palier utile.

## [v0.8.2.17] — 2026-08-28

### Des plages détectées par accord entre fenêtres, non par force de corrélation

Certains sous-titres ne peuvent pas être validés par l'amplitude d'une
corrélation. Mesuré sur un cas réel : un `.srt` dont l'adaptation diffère de
celle du doublage plafonne à **0,117** pour un seuil de 0,25 — *même
parfaitement aligné*, vérifié à l'oreille en six points. Le texte n'obéit pas
aux mêmes contraintes qu'un doublage lip-syncé, les répliques sont découpées et
condensées autrement, et la structure des repères ne décalque plus celle de la
parole. Aucun seuil d'amplitude ne rattrapera ça.

Son décalage, lui, est stable. `_segments_par_accord()` lit cette régularité
plutôt que la force du signal, et retrouve sur ce fichier **+300 / +1400 /
+5600 ms** là où la vérité établie à l'oreille est +300 / +1500 / +5600.

Trois garde-fous, chacun mesuré :

- **la recherche est bornée à ±30 s** — un décalage de montage se compte en
  secondes ; à ±90 s, douze fenêtres rendaient douze réponses incohérentes ;
- **une fenêtre dont le pic touche la borne est écartée**, pas moyennée : c'est
  le signe qu'il n'y a pas de pic ;
- **la cohérence se compte sur tout le film**, non entre voisines immédiates.
  70 % des fenêtres partagent leur valeur sur un cas vrai, 25 % sur deux
  signaux sans rapport. Le critère par adjacence, essayé d'abord, acceptait
  deux fenêtres tombées d'accord par hasard et étendait ce palier fortuit sur
  tout le film — c'est le test qui l'a montré.

Rien n'est appliqué d'office : la fonction rend des plages, que l'utilisateur
consulte avec `S` et applique avec `P`. Le garde-fou contre un décalage faux
reste entier.

## [v0.8.2.16] — 2026-08-28

### La confiance d'une mesure s'affiche en mots

« confiance 0.09 » ne dit rien à qui n'a pas le seuil en tête — et le seuil
n'est pas fixe : il monte quand les repères se raréfient (`confidence_floor`),
si bien qu'un même chiffre n'a pas le même sens d'une mesure à l'autre. 0,30
est une bonne mesure sur un sous-titre bavard, une mauvaise sur une piste de
forcés.

Quatre niveaux, calculés **relativement au seuil** : `aucune`, `faible`,
`moyenne`, `excellente`. Les deux premiers correspondent à une mesure refusée,
les deux autres à une mesure retenue — la frontière n'est donc pas arbitraire,
c'est celle de la décision.

Le panneau de diagnostic garde les nombres derrière le mot — il existe pour
qu'un refus soit analysable — mais personne n'a plus à traduire « 0,09 » de
tête. La table des plages et le libellé compact, eux, n'affichent que le mot.

## [v0.8.2.15] — 2026-08-28

### Les touches du footer redeviennent lisibles en mode assistant

Le fond du footer passe à l'accent du thème en mode assistant, mais les noms de
touches restaient en `bold yellow` — la couleur choisie pour le bleu du mode
manuel. Deux couleurs chaudes de luminosité voisine : les touches disparaissaient
dans le fond, précisément sur les écrans où l'on découvre le parcours.

Elles passent au blanc sur ce fond, et gardent le jaune sur le bleu, qui n'avait
aucune raison de changer.

Le smoke test vérifie les deux : la couleur des touches suit le mode.

## [v0.8.2.14] — 2026-08-28

### La mesure de l'assistant visait un flux qui n'existait pas

Signalé à l'usage : mesurer une piste audio marchait en mode manuel, pas dans
l'assistant. L'écran de recalage traduisait le **tid mkvmerge en index ffmpeg**,
l'assistant passait le tid tel quel. Sur un donneur ordinaire, la première piste
audio porte le tid 1 et l'index 0 : la mesure portait sur un flux absent.

C'est le piège documenté en tête de `core/muxer.py`, et le second fichier où il
se produit — après la commande de greffe (v0.8.2.2). La cause n'était pas
l'inattention mais la duplication : la traduction vivait à deux endroits, et le
troisième appelant l'a oubliée.

`sync.measure_external_track()` devient le point d'entrée unique. Il reçoit une
piste externe, traduit, et appelle la bonne mesure. L'écran de recalage et
l'assistant s'en servent tous deux ; plus personne n'a à y penser.
`tests/test_mesure_piste.py` verrouille la traduction dans les deux sens et ses
cas limites.

### Une jauge pendant la mesure

L'assistant affichait « Mesure du décalage en cours… » et plus rien pendant
plusieurs minutes, ce qui se lit comme un blocage. Une barre d'avancement suit
désormais le décodage, chaque piste occupant sa part de la jauge — sinon elle
repartirait de zéro à chaque piste, ce qui se lit comme un recommencement.

## [v0.8.2.13] — 2026-08-28

### L'assistant rappelle sur quel fichier il travaille

Seule la première étape nommait le fichier. Les quatre suivantes parlaient d'un
codec, de pistes, d'un lancement — sans jamais redire de quoi. Le bandeau porte
désormais le nom du fichier traité à chaque étape.

Le nom seul, jamais le chemin : c'est lui qui identifie. Il est tronqué au
milieu selon la largeur disponible, pour que sa fin survive — c'est là que
vivent la résolution, le codec et le groupe qui distinguent deux versions d'un
même film.

## [v0.8.2.12] — 2026-08-28

### Le mode se lit dans le footer, et dans sa couleur

La barre de profil annonçait déjà le mode, mais le footer disait seulement
« W Mode » — ce qui n'apprend rien sur celui qui est actif. Il nomme désormais
le mode courant : `W Assistant` ou `W Manuel`.

Et le fond du footer change : le **manuel garde le code couleur par défaut**,
l'assistant prend l'accent du thème. Sur l'accueil comme sur les écrans de
l'assistant lui-même.

Une couleur se remarque sans être lue. Le mode commande ce que fait une touche
aussi banale que `↵` sur un fichier : il ne devait pas demander qu'on aille le
chercher.

## [v0.8.2.11] — 2026-08-28

### L'assistant devient un écran à lui seul

La première version enchaînait les écrans existants — pistes, donneur,
recalage — en leur donnant seulement un ordre. C'était un mélange, pas un
parcours : chaque écran gardait ses propres touches, ses propres colonnes et
ses propres détours.

L'assistant est désormais **autonome**, cinq étapes, `↵` pour avancer :

| Étape | Ce qu'on y fait |
|---|---|
| 1 — Fichier | Le nom du fichier et le profil actif |
| 2 — Décision | Codec, débit et pistes conservées, **sur un seul écran** |
| 3 — Pistes externes | Présenter un donneur ; la mesure suit aussitôt |
| 4 — Lancer | Muxer ou encoder, les deux toujours offerts |
| 5 — Terminé | Le résultat, puis retour à l'accueil |

**L'accueil ne change pas.** `W` y bascule entre assistant et parcours libre, et
la barre de profil affiche lequel est actif : le mode change ce que fait `↵` sur
un fichier, cela devait se lire sans l'essayer. En mode assistant, `↵` ouvre le
parcours — un fichier à la fois.

**La mesure ne se demande plus.** Une piste greffée sans recalage est une piste
décalée : il n'y a rien à arbitrer. L'audio est mesurée dès l'ajout et son
décalage reporté sur les sous-titres du même donneur. Une mesure refusée laisse
le décalage à zéro et le dit, plutôt que d'appliquer un candidat non confirmé.

**Les deux lancements restent offerts.** `↵` prend le recommandé, `M` et `E`
forcent l'autre. Un mux sans piste externe est refusé avec sa raison au lieu
d'être exécuté à vide.

`muxer.propager_recalage()` sort de l'écran de recalage pour que la règle
n'existe qu'une fois : l'assistant s'en sert aussi.

## [v0.8.2.10] — 2026-08-28

### `Ctrl+Home` — revenir à l'accueil d'une touche

Enchaîner plusieurs fichiers demandait de remonter les écrans un par un.
`Ctrl+Home` dépile jusqu'au browser depuis les sept écrans non modaux :
dry-run, run, mux, assistant, config, pistes et recalage.

`Home` n'était pas disponible : elle appartient à la navigation dans les tables,
et `TableNavMixin` l'intercepte avant même que les bindings soient consultés.
Lui donner un second sens aurait cassé le premier.

**Deux écrans demandent confirmation.** Le dépilage ne rend aucun résultat, donc
les rappels des écrans traversés ne sont pas appelés. Sans conséquence pour ceux
qui n'ont rien à rendre — mais les pistes et le recalage portent une sélection,
une greffe, une mesure de plusieurs minutes. Perdre cela sur deux touches n'était
pas acceptable : ils passent par la modale de confirmation.

Les bindings sont tous `priority=True` : un `DataTable` étouffe la touche avant
le système de bindings, et sans cela le raccourci ne faisait rien sur les écrans
qui affichent une table — presque tous. C'est le smoke test qui l'a montré.

Quatre cas verrouillés par le scénario 17 : retour direct depuis un écran sans
état, confirmation demandée depuis les pistes, refus respecté, et la touche sans
effet quand on est déjà à l'accueil.

## [v0.8.2.9] — 2026-08-28

### Le flux `bin_data` des sorties MP4 : c'est la piste de chapitres

Relevé en vérifiant la passe audio, sur une sortie MP4 qui portait un flux de
plus que ceux demandés. Identifié plutôt que soupçonné :
`codec_tag_string=text`, `handler_name=SubtitleHandler`, une trame par
chapitre — et `-map_chapters -1` le fait disparaître, emportant les chapitres
avec lui.

Le MP4 ne sait porter les chapitres que sous la forme d'une piste texte
QuickTime ; c'est ainsi que les lecteurs les retrouvent. Rien à corriger. C'est
noté dans la spec (§ 8.6) pour que personne ne réenquête, la mention `bin_data`
d'ffprobe ayant tout d'une piste parasite.

## [v0.8.2.8] — 2026-08-28

### La passe audio ne se paie plus que là où elle sert

Elle se déclenchait sur « transcodage + sous-titres conservés », soit la
plupart des encodages. La mesure exige davantage : la source décodée doit être
**sans perte**. Transcoder l'AC3 du même fichier, au lieu de son TrueHD, sort
indemne. Le déclencheur est donc restreint à TrueHD, MLP et DTS-HD MA.

### Un code de retour nul ne vaut plus succès

La restriction ci-dessus repose sur deux mesures — un codec sans perte qui
échoue, un codec avec perte qui passe. C'est une inférence, pas une loi. Et le
défaut qu'elle contourne est silencieux : ffmpeg rend un code nul et un fichier
amputé d'une piste.

La sortie est donc relue après chaque encodage. La durée de chaque piste audio
est comparée à celle attendue ; en dessous du dixième, le fichier est déclaré en
erreur au lieu d'être compté comme réussi, avec le nom des pistes en cause. Le
seuil est grossier à dessein : il sépare « 54 millisecondes au lieu de trois
heures et demie » de tout ce qui est légitime, une piste de commentaires
écourtée comprise.

Vérifié sur un fichier délibérément cassé : `ENG VO (eac3, 0.06 s)` signalée,
le même encodage sans le sous-titre déclaré sain. Le filet ne peut pas devenir
lui-même une cause d'échec — une sortie illisible le laisse muet.

## [v0.8.2.7] — 2026-08-28

### Le défaut d'audio tient à la simultanéité, pas à la sortie

La v0.8.2.6 décrivait le défaut comme « transcoder une piste audio **et
recopier** un sous-titre » — ce qui laissait croire que le partage d'un même
fichier de sortie était en cause. La mesure dit autre chose :

| Disposition | Paquets audio sur 60 s |
|---|---|
| une seule sortie, tout ensemble | 2 |
| deux sorties, l'audio seule dans la sienne | 2 |
| deux sorties, le sous-titre seul dans la sienne | 2 |
| sous-titre présent dans l'entrée, **non mappé** | 1 875 |
| **appel ffmpeg distinct** | 1 875 |

Il suffit que le sous-titre soit **mappé** quelque part dans l'invocation. Le
muxeur est hors de cause : aucune disposition des sorties ne sauve la piste,
seul un processus séparé le fait — ce que la parade fait déjà.

Deux facteurs de plus éliminés au passage : transcoder l'AC3 de la même source
au lieu du TrueHD sort indemne, et un sous-titre laissé dans l'entrée sans être
mappé est sans effet.

Aucun changement de comportement : la parade était juste, et pour la bonne
raison. Seule sa description l'était à moitié.

## [v0.8.2.6] — 2026-08-28

### Une piste audio transcodée pouvait disparaître sans un mot

Signalé sur une conversion refaite : la piste anglaise du fichier produit était
vide. C'est le **second** exemplaire du défaut qui avait fait ouvrir IE-12 puis
IE-16, et qui avait été classé « cause non identifiée, non reproductible ».

Elle l'est désormais. Quand une même commande ffmpeg transcode une piste audio
**et** recopie un flux de sous-titres dont le premier repère arrive tardivement,
la piste transcodée n'est pas écrite. Deux trames sortent, puis plus rien — sans
erreur, sans code de retour non nul, et le bilan de ffmpeg ne compte que l'audio
recopiée. Sur un film dont les sous-titres « forced » n'ouvrent qu'à 6 min 20,
mesuré sur soixante secondes :

| Sous-titres mappés | Paquets audio produits |
|---|---|
| aucun | 1 875 — correct |
| les denses seules (premier repère à 23 s) | 1 875 — correct |
| la seule piste « forced » (premier repère à 380 s) | **2** |

Le défaut ne dépend ni du codec — l'AC3 meurt comme l'E-AC3 — ni de la durée, et
aucun réglage n'y change rien : ni `max_muxing_queue_size`, ni
`max_interleave_delta`, ni `avoid_negative_ts`, ni `copyts`, ni l'ordre des
`-map`. Les pistes simplement recopiées survivent, et la vidéo aussi.

D'où la parade : produire les pistes finales dans une passe à part, puis les
**recopier** dans la passe d'encodage. Elle n'est payée que lorsque les deux
conditions sont réunies, et coûte un transcodage audio là où la passe vidéo se
compte en heures. Vérifié sur le fichier du signalement : la piste anglaise
passe de 2 à 1 876 paquets, avec sa langue, son titre et les six sous-titres.

### Ce que cela clôt

IE-12 et IE-16 avaient diagnostiqué un « mauvais entrelacement » et cherché la
cause dans la durée du film et le nombre de pistes. Le fichier n'était pas mal
entrelacé : **il n'avait pas de piste anglaise**, et les sondages ne trouvaient
donc aucun paquet audio. Film M, réencodé avec huit sous-titres, sortait
propre parce que tous ses sous-titres ouvrent tôt.

## [v0.8.2.5] — 2026-08-28

### Le mode « HDR10 quality » gardera son plafond serré — c'est mesuré

Le mode standard (NVENC) a reçu en v0.8.1.24 un plafond à 1,5 × la cible : son
CBR traitait le débit demandé comme un plafond qu'il n'avait pas à atteindre.
Le mode « HDR10 quality », qui passe par libx265, portait le même `-maxrate`
égal à la cible et avait été laissé en l'état faute de mesure.

La mesure dit l'inverse de l'intuition. L'ABR de x265 distribue un budget selon
son modèle de qualité ; c'est un **VBV serré qui le force à le dépenser**, là où
le CBR de NVENC n'y voyait qu'un plafond. Desserrer le plafond fait donc
sous-consommer. Sur un film 1080p 10 bits, extraits de 120 s, cible 5 000k :

| Réglage | t=1800 | t=4200 |
|---|---|---|
| `maxrate` = cible — **celui en place** | 99,9 % | 100,0 % |
| `maxrate` = 1,5 × la cible | 93,6 % | 99,9 % |
| ABR seul, sans VBV | 93,7 % | — |

Au preset `slow`, celui de `cinema_4k_basic` : 99,6 %.

Aucun changement de comportement, donc : appliquer la correction NVENC ici
aurait coûté six points. Les deux branches de `build_command` se ressemblent et
doivent différer — `tests/test_x265_debit.py` le verrouille, pour qu'une passe
d'harmonisation échoue bruyamment plutôt que de casser ce mode en silence.

## [v0.8.2.4] — 2026-08-28

### Savoir quelle piste de sous-titres est laquelle

Deux défauts se cumulaient pour rendre six pistes indiscernables.

**Le nom n'était pas lu.** `SubtitleTrack` portait l'index, le codec et la
langue ; le scanner lisait les tags du flux et jetait le titre. Or « Français
(France) », « Français (France) (forced) » et « Français (Canada) (SDH) » ont
le même codec et la même langue : **seul le titre les sépare**. L'assistant
affichait « — » sur chacune, et l'écran des pistes n'en disait rien.

**Les colonnes tronquaient par la droite**, c'est-à-dire exactement là où se
trouve ce qui distingue ces noms. La colonne `Nom` du recalage faisait quatorze
caractères : les trois variantes d'une même région s'y écrivaient toutes
« Français (Fran… ».

Le titre est désormais lu et affiché — dans l'assistant, sur l'écran des pistes,
dans le sélecteur du donneur et sur celui du recalage. Les colonnes qui le
portent ont la largeur d'un nom entier, et `tronquer_milieu` coupe au milieu
quand la place manque quand même : « França…(forced) » plutôt que
« Français (Fran… ». La fin l'emporte, parce que c'est elle qui porte le sens.

Le sélecteur du donneur passe de 84 à 104 colonnes ; son champ Codec, qui
réservait 22 caractères pour écrire « SubRip », les rend au nom.

C'est le défaut de fond derrière le signalement précédent : une piste « forced »
de vingt-trois répliques greffée à la place de la piste complète de 949.

## [v0.8.2.3] — 2026-08-28

### Le recalage mesuré se reporte seul sur les sous-titres

La piste audio est la base du recalage : c'est sur elle que la mesure tourne.
Il fallait ensuite recopier son décalage sur chaque sous-titre, avec `c`. Or le
guide affirmait déjà que ce décalage **est** le bon pour eux — des sous-titres
livrés avec une VF sont écrits sur le timing de cette VF. Une copie qui
n'apporte aucune information n'est qu'une occasion de l'oublier, et une piste
oubliée sort décalée sans que rien ne le signale.

Une mesure réussie s'applique désormais d'elle-même aux sous-titres du même
fichier donneur. Le bandeau annonce combien de pistes ont suivi ; leur colonne
d'origine affiche « repris de #N », exactement comme après un `c` manuel.

Trois garde-fous, parce qu'un report automatique doit rester un service et
jamais une surprise : il ne quitte pas le **fichier donneur** de l'audio ; il
n'écrase jamais une piste **déjà mesurée ou réglée à la main** ; et il ne part
que d'une piste **audio**. `c` reste pour tout le reste — un sous-titre venu
d'ailleurs, ou une référence choisie exprès.

Un candidat forcé (`a`) se reporte comme une mesure : c'est aussi une décision.

## [v0.8.2.2] — 2026-08-28

### La piste greffée n'était pas celle qu'on avait choisie

Signalé à l'usage : des sous-titres ajoutés apparaissaient dans le lecteur, au
bon nom, et n'affichaient rien.

Le fichier donneur entre dans ffmpeg **en entier**, et la commande mappait son
flux `:0` — ce qui suppose qu'il n'en porte qu'un. Vrai d'un `.srt` nu, faux
d'un conteneur. Un rip qui embarque six pistes françaises rendait donc toujours
la première, quelle que soit celle demandée ; et la première d'un rip est en
général la piste « **forced** », vingt-trois répliques sur un épisode entier.

Le défaut résistait à la relecture de la commande, parce que la langue, le titre
et les drapeaux venaient bien de la piste choisie : le lecteur affichait
« Français (France) » sur le contenu de « Français (France) (forced) ».

`muxer.ffmpeg_stream_index` traduit désormais le tid choisi en index ffmpeg —
c'est déjà le seul endroit du code où les deux numérotations se croisent. Un
donneur illisible retombe sur le premier flux, comme avant.

Vérifié sur les fichiers du signalement : la piste tid 3 se mappe `1:s:1` et
rend 949 repères, là où l'ancienne commande en rendait 23.

**Le chemin mkvmerge n'était pas touché** — il raisonne en tid de bout en bout.
Le défaut ne frappait que les fichiers réencodés.

## [v0.8.2.1] — 2026-08-28

### Trois défauts de l'assistant, dont deux silencieux

Signalés par un `IndexError` à l'usage. Le plantage était le moins grave des trois.

**Revenir sur l'étape des langues plantait.** En validant la dernière ambiguïté,
le compteur dépassait la fin ; `action_retour` ne le recadrait pas, parce qu'au
moment du test l'étape courante était déjà la suivante.

**Un choix révisé ne pouvait que retirer.** Les arbitrages se retranchaient de
la sélection *courante* : une piste écartée avait déjà quitté la liste, et la
recocher ne la ramenait pas — l'écran affichait pourtant sa case cochée. Les
choix repartent désormais d'une base figée avant tout arbitrage.

**Les flèches ne répondaient plus.** Masquer la table lui retire le focus :
en revenant sur l'étape, le curseur restait bloqué sur la première ligne.

Au passage, les cases partent cochées sur ce que la décision garde déjà :
valider sans rien toucher ne retire plus rien.

Scénario 16 du smoke TUI : il rejoue les trois, sur un clip fabriqué avec deux
pistes « fre » — et c'est lui qui a trouvé le troisième.

## [v0.8.2.0] — 2026-08-28

### L'assistant

L'application s'ouvre désormais sur un assistant : **un fichier, quatre étapes,
une touche pour avancer**. `F12` bascule vers le parcours libre, et le choix
tient pour la session.

Il ne calcule rien de neuf. `decide()` arbitrait déjà le codec, le débit, le
conteneur, le sort du Dolby Vision et chaque piste ; l'assistant parcourt cette
décision et rend la main aux écrans existants — sélection des pistes, choix du
donneur, recalage — pour ce qu'ils font déjà.

Deux étapes seulement sont conditionnelles :

- **les langues ambiguës**, quand plusieurs pistes revendiquent la même langue
  voulue. Le doute se définit par un **compte**, pas par une heuristique : une
  seule candidate, on la prend ; plusieurs, seul leur titre les sépare
  (« Français » contre « Français canadien »), et un titre ne se devine pas ;
- **les pistes additionnelles**. Aucun fichier donneur n'est cherché
  automatiquement : les conventions de nommage des releases sont sans limite et
  un mauvais appariement est *silencieux*. C'est l'utilisateur qui le présente,
  quand il y en a un — il peut n'y en avoir aucun.

Ce qui est retiré, c'est la navigation, jamais l'information : chaque étape
montre ce qu'elle a décidé, et l'étape 1 nomme le fichier produit. Un assistant
qui déciderait en silence remplacerait un doute de manipulation par un doute de
contenu, qui ne se voit qu'après l'encodage.

### « fra » n'était pas « fre », et une VF disparaissait sans un mot

ISO 639-2 a deux jeux de codes pour vingt langues — un bibliographique (`fre`,
`ger`, `dut`), un terminologique (`fra`, `deu`, `nld`) — et les conteneurs
emploient l'un ou l'autre sans règle. La comparaison portait sur les chaînes
brutes : `audio_languages = ["fre"]` **excluait une piste étiquetée « fra »**,
qui n'atteignait jamais le fichier produit.

Mesuré sur un épisode réel : ses sous-titres portent `fra`, `ces`, `nld`, `deu`,
`ell`, `ron`, `slk`, `zho` — huit codes terminologiques dans un seul fichier.
`scanner.normalize_language` les réconcilie ; l'affichage garde ce que le
fichier déclare.

### Les sous-titres n'étaient filtrés par rien

Le profil filtrait l'audio par langue, jamais les sous-titres :
`subtitle_indices = None` vaut « toutes », et aucune règle ne s'y appliquait.
Un épisode de rip streaming en embarque quarante-trois ; les quarante-trois
traversaient la chaîne. La clé `subtitle_languages` pose la règle, et les dix
profils intégrés la portent désormais aux mêmes langues que leur audio. Sur le
fichier de test : 43 pistes en entrée, 4 retenues.

Une clé absente ne change rien — les profils personnels gardent leur
comportement.

## [v0.8.1.27] — 2026-08-28

### La recette de greffe s'arrêtait avant les sous-titres

`GUIDE.md` § 3 menait jusqu'à la mesure de la piste audio, puis renvoyait à
« § 4 selon le résultat » — et § 4.1, le cas nominal, ne dit rien des
sous-titres. La réponse existait bien, mais éclatée : § 2.4 conseille `C`,
§ 4.3 et § 4.4 le rappellent pour les cas mesurables, § 4.5 décrit `P` pour un
montage différent. Personne ne suit une recette en la recomposant à partir de
trois sections.

L'étape 4 porte désormais une table des quatre suites possibles selon ce que la
mesure a rendu, et dit ce qui n'allait pas de soi : la mesure ne vaut que pour
la ligne sur laquelle elle a tourné. § 4.1 le répète sur place.

La recette s'ouvre aussi sur un rappel : regarder ce que la cible contient déjà.
Un rip streaming embarque trente sous-titres, français compris — il n'y a alors
qu'une piste audio à greffer.

## [v0.8.1.26] — 2026-08-28

### Le transcodage des pistes sans perte ne suit plus le débit de la source

`CODEC_MAX_BPS["eac3"]` valait 6 144k — la limite de l'encodeur ffmpeg, pas un
choix. Une piste sans perte étant transcodée **au débit présent dans la piste**,
un TrueHD 5.1 à 3 501k donnait un E-AC3 à 3 501k : 5,66 Go pour un film de
3 h 35, quand aucun décodeur ne tire quoi que ce soit d'un Dolby Digital Plus
5.1 au-delà du palier haut usuel. Le plafond passe à 1 024k, et la même piste y
pèse 1,65 Go.

Le plafond AC3 ne bouge pas : ses 640k sont ceux de l'encodeur, qui ramène
silencieusement toute demande supérieure. Les sources déjà sous le nouveau
plafond gardent leur débit — un DTS à 768k reste à 768k.

## [v0.8.1.25] — 2026-08-28

### La décision audio survit au retrait du Dolby Vision

L'écran annonçait `→ eac3 3501k` et le titre corrigé `ENG VO : E-AC3 5.1` ; la
sortie contenait un TrueHD inchangé, sous son ancien titre. Le retrait du DV
remuxait par `mkvmerge -o <sortie> <video_nodv> --no-video <source>` : aucune
décision audio ne lui était transmise. Transcodage, exclusion d'une piste par
langue et retitrage étaient perdus, en MKV comme en MP4.

Les quatre opérations n'ont pas le même prix, et le chemin le reflète
désormais. Exclure une piste audio ou un sous-titre passe par des options de la
commande mkvmerge existante — aucune étape, aucun octet recopié. Seul le
transcodage coûte une passe : une étape 3 produit les pistes finales dans un
Matroska audio, que le remux prend comme seconde entrée. Elle n'existe que
lorsqu'une piste est réellement à transcoder. En MP4, il n'y a jamais d'étape
supplémentaire : ffmpeg recompose déjà le fichier et transcode au passage.

Vérifié sur un extrait de 60 s de `Film A` 2160p DV P8.1, profil
`cinema_4k_basic` : ce que l'écran annonce et ce que `ffprobe` lit dans la
sortie coïncident piste par piste, titres compris — `ac3 6ch fre « FR VFF :
AC3 5.1 »` recopié, `eac3 6ch eng 3501k « ENG VO : E-AC3 5.1 »` transcodé, six
sous-titres conservés, RPU Dolby Vision absent, transfert `smpte2084` intact.

## [v0.8.1.24] — 2026-08-28

### Le débit demandé redevient une cible, et non un plafond

Un film pouvait sortir à 57 % du débit que le profil promet et que l'écran
affiche. La commande passait `-b:v <cible> -maxrate <cible> -rc cbr` : le débit
demandé servait à la fois de cible et de plafond. Chaque scène facile tire alors
la moyenne vers le bas, et aucune scène difficile ne peut la remonter — la
moyenne ne peut, par construction, que tomber sous la cible.

La commande passe désormais en VBR avec 50 % de marge au-dessus de la cible et
un tampon qui couvre ce plafond. Mesuré sur un extrait de 180 s d'un film en
prises de vues réelles 2160p 10 bits, cible 6 035k : **92 % du débit demandé
avant, 99 % après**.

### Ce qui n'était pas un défaut, et qui est maintenant écrit

Le même retrait, mesuré sur une animation au dessin plat, ne se comble pas : le
même extrait rend 41 % avant, 54 % après. Ce n'est pas l'encodeur qui échoue,
c'est le contenu qui n'a pas besoin de ces bits — un encodage piloté par la
qualité (`-cq 16`, quasi transparent) en dépense encore moins.

La suspicion portait sur le 10 bits, qui creuse effectivement l'écart (41 %
contre 72 % en 8 bits sur le même extrait). La mesure de fidélité renverse la
conclusion : contre la source, le 10 bits à 2 911k obtient un SSIM de **0,9991**,
le 8 bits à 4 727k un SSIM de **0,9970**. Le 8 bits consomme 62 % de bits en plus
pour un résultat nettement moins fidèle. Le retrait de débit en 10 bits ne coûte
donc pas de qualité, et la spécification le dit désormais (§ 12.1).

## [v0.8.1.23] — 2026-08-28

### Un fichier pouvait disparaître de la liste sans un mot

Un WebM déposé dans le dossier n'apparaissait pas. Ni l'extension ni le codec
n'étaient en cause : le fichier portait un tag `DESCRIPTION` contenant « ❤️ ».

ffprobe écrit sa sortie en UTF-8. La lire avec `text=True` laisse Python choisir
l'encodage de la machine — cp1252 sur un Windows français — et le premier
caractère hors de cette table lève `UnicodeDecodeError` **dans le thread de
lecture de subprocess**. L'exception n'y remonte pas jusqu'à l'appelant :
`stdout` vaut simplement `None`, `json.loads(None)` échoue, et le fichier est
écarté comme illisible. `scan_directory` avalant les erreurs par fichier, il n'en
restait rien à l'écran — une ligne de moins, sans message.

Six appels lisaient ainsi la sortie de ffprobe, ffmpeg et mkvmerge, dont les
lignes de progression citent les noms de fichiers : `scanner`, `encoder`,
`muxer` (deux), `preflight` et `sync`. Tous lisent désormais en UTF-8, les
octets invalides étant remplacés plutôt que fatals. Un test interdit le motif
`text=True` dans `core/`, et deux autres vérifient sur un fichier réel qu'un
titre hors cp1252 ne fait plus perdre le fichier.

Vu de l'utilisateur : les WebM VP9/Opus et les MKV AV1/Opus sont listés,
décidés et encodés comme le reste — VP9 et AV1 vers HEVC, Opus vers AAC ou AC3,
le HDR10 conservé en 10 bits.

## [v0.8.1.22] — 2026-08-28

### L'AV1 était cassé sur toute machine

Découvert en cherchant pourquoi il échouait sur une RTX A4500 : la commande
passait `-profile:v main` à `av1_nvenc`, **qui n'a pas d'option `profile`**.
ffmpeg refusait donc la commande avant même d'interroger la carte —
« Unable to parse "profile" option value "main" ». Le défaut ne dépendait pas
du matériel : l'AV1 n'aurait pas davantage fonctionné sur une RTX 40.

### Les capacités d'encodage sont mesurées, plus supposées

`detect()` déduisait les encodeurs du modèle de carte. Or NVENC n'encode l'AV1
qu'à partir d'Ada (RTX 40), et une carte antérieure ne le dit qu'au moment
d'échouer. Les trois encodeurs sont désormais **sondés au lancement** — ouverts
sur une image, en parallèle, ~0,7 s — et le résultat suit l'application.

Relevé sur la machine de développement : `hevc_nvenc` ✓, `h264_nvenc` ✓,
`av1_nvenc` ✗ (« No capable devices found »).

**Le choix AV1 n'est pas retiré du picker.** Une carte se remplace, un pilote se
met à jour, et masquer l'option laisserait croire qu'elle n'existe pas. Elle
s'affiche « ✗ indisponible ici », et le lancement **refuse avant d'appeler
ffmpeg**, en nommant la cause :

```
✗ ERREUR : av1_nvenc indisponible ici
Cette machine ne sait pas encoder avec « av1_nvenc » — sondé au lancement.
L'AV1 par NVENC demande une RTX 40 ou plus récente ; le HEVC et le H264
restent disponibles.
```

`peut_encoder()` rend `None` tant que rien n'a été sondé : ne rien savoir
n'autorise pas à refuser.

### Un échec d'encodage nomme sa cause

ffmpeg annonce la cause puis constate l'échec. L'écran ne gardait que la
**dernière** ligne — « Error opening output files: Invalid argument » —
c'est-à-dire la seule qui n'apprend rien.

`diagnostiquer()` cherche des signatures connues dans les quarante dernières
lignes : encodeur indisponible, pilote absent, débit hors plage, disposition de
canaux refusée, disque plein, écriture refusée. Chacune a été reproduite avant
d'être ajoutée. Sans cause reconnue, la ligne brute reste affichée : mieux vaut
un message opaque qu'un message inventé.

Correspond à l'entrée **IE-13** de `TODO.md`.

## [v0.8.1.21] — 2026-08-28

### Les sources WebM, VP9, AV1 et Opus traversent la chaîne

`.webm` était déjà une extension reconnue, et l'Opus déjà transcodé. Mais la
règle du codec non standard **ne se déclenchait qu'en dessous de 1080p** : un
VP9 ou un AV1 en 1080p ou en 4K, dont le débit et la résolution tenaient dans
les seuils du profil, ressortait en `← SKIP`. Il restait donc illisible chez le
destinataire — un fichier ne devient pas lisible parce que son débit est
raisonnable.

Le critère porte désormais sur le codec seul. `CODECS_LISIBLES` — `h264` et
`hevc` — nomme ce qu'une chaîne grand public prend sans transcodage ; tout le
reste est réencodé, à toute résolution : VP9, AV1, VC-1, MPEG-2, DivX, et un
codec que ffprobe ne reconnaît pas.

La cible suit le bucket de résolution, comme les autres cas : H264 sous 1080p
où il compresse mieux, HEVC au-dessus.

Vérifié de bout en bout sur des fichiers réels :

| Source | Sortie |
|---|---|
| WebM VP9 1080p + Opus 2.0 | **HEVC Main + AAC LC 192k**, MP4 |
| WebM AV1 720p + Opus 5.1 | **H264 High + AC3 5.1 448k**, MP4 |

Les deux se lisent en direct sur un téléviseur récent comme sur un client
mobile, sans que le serveur ait à transcoder.

Le débit et la résolution gardent la priorité : un VP9 trop gros reste traité
par le cas du débit, et le motif affiché dit lequel a tranché.

## [v0.8.1.20] — 2026-08-28

### Le conteneur de sortie se règle par profil

Il se déduisait du seul contenu. Or le choix ne s'en déduit pas : certains
lecteurs digèrent mal le Matroska, et c'est une politique, pas une propriété du
fichier. Nouvelle clé **`container`**, réglable dans l'écran des profils :

| Valeur | Effet |
|---|---|
| `auto` | Le contenu décide — comportement inchangé |
| `mkv` | Toujours du Matroska, rien n'est écarté |
| `mp4` | Les sous-titres image sont écartés, et la décision les compte |

**Deux garde-fous, parce qu'une politique ne vaut pas une perte silencieuse :**

- Si les sous-titres image sont les **seuls** du fichier, c'est le conteneur
  qui cède. Mieux vaut un MKV qu'une sortie sans sous-titres.
- Une piste audio sans perte **conservée** ramène toujours au MKV. On écarte un
  sous-titre doublé par un SubRip ; on n'échange pas contre un format une piste
  que l'utilisateur a demandé de garder.

Et l'exclusion **se voit avant le lancement** : le dry-run affiche `MP4 −3 st`
dans la colonne Conteneur, en style « modifié ». L'encodeur mappe la liste
finale au lieu de `0:s?`, sans quoi l'exclusion aurait été purement décorative.

Relevé sur le dossier de travail en mode `mp4` :

| Fichier | Sortie | Écartés |
|---|---|---|
| Film A | MP4 | 3 PGS, doublés par 3 SubRip de mêmes langues |
| Film B | MP4 | 3 PGS, doublés |
| Film F | MP4 | 1 VobSub anglais ; le SubRip néerlandais reste |
| **Film E** | **MKV** | aucun — son unique sous-titre est une piste image |

### Le retrait de Dolby Vision sait sortir en MP4

Il passait par mkvmerge, qui ne sait écrire que du Matroska : la décision
imposait donc le MKV, ce qui contredisait une politique `mp4`. Quand le
conteneur demandé est le MP4, le remux passe désormais par ffmpeg.

**Deux images étaient perdues.** Un flux HEVC brut n'a pas d'horodatage — d'où
la cadence donnée avant l'entrée — et ses premières images portent des DTS
négatifs que le muxeur MP4 refuse : il les jetait. Mesuré sur un extrait de
2 270 images, la sortie n'en avait que 2 268, et la première manquait.
`-avoid_negative_ts make_zero` décale la base au lieu de rogner.

Vérifié après correction : **2 270 images des deux côtés, et les empreintes de
200 images décodées sont identiques**.

## [v0.8.1.19] — 2026-08-28

### Le mode « HDR10 quality » n'a jamais injecté ses métadonnées

Ce mode existe pour produire un HDR10 aux métadonnées statiques correctes —
master display et MaxCLL — que certains téléviseurs exigent pour appliquer leur
tone mapping. Il ne les a **jamais** écrites.

`dovi.rpu_info()` analysait la sortie de `dovi_tool info` avec des expressions
régulières attendant du texte — `Dolby Vision Profile: 8.1`, `MaxCLL: 1000` —
alors que l'outil livré rend du **JSON**. `master_display` et `max_cll` valaient
donc toujours `None`, et les `-x265-params` sortaient sans elles.

**Trois tests passaient pourtant**, parce qu'ils fabriquaient eux-mêmes le
format attendu. C'est exactement ainsi qu'un défaut survit à une suite verte :
un test qui invente son entrée ne prouve rien sur ce que produit l'outil réel.

Les métadonnées sont désormais lues **dans les SEI du flux, par ffprobe** :

```
master-display=G(8500,39850)B(6550,2300)R(35400,14600)WP(15635,16450)L(10000000,50)
max-cll=988,382
```

Trois conséquences, toutes des améliorations :

- **Cela vaut pour toute source HDR**, avec ou sans Dolby Vision. L'ancienne
  voie ne s'activait que sur un fichier DV.
- **`dovi_tool` n'est plus requis** pour ce mode.
- **Le scan est trois fois moins cher** sur un fichier DV : l'ancienne voie
  extrayait 30 s de flux HEVC, en tirait le RPU puis l'interrogeait — 1,86 s
  par fichier, contre 0,62 s pour une lecture d'image.

Un `max_content`/`max_average` à `0,0` signifie « non mesuré » : rien n'est
injecté plutôt que d'affirmer un pic lumineux nul. `probe_file()` et
`rpu_info()`, sans appelant, sont retirés.

⚠ **Le coût du mode reste ce qu'il est** : `libx265` mesuré à 0,78 image/s en
4K, soit de l'ordre de 70 heures pour un long métrage. Il est réparé, pas rendu
praticable en 4K — l'écran des profils l'annonce.

### Ni ffprobe ni ffmpeg n'étaient trouvés sur une installation neuve

Découvert en réparant ce qui précède. Le preflight installe les binaires dans
`./bin/` **sans toucher au `PATH`**, or `scanner._ffprobe_json` et
`encoder.build_command` les appelaient par leur nom nu.

Vérifié en retirant ffprobe du `PATH` : `scan()` lève `FileNotFoundError`, et
le browser écarte alors **tous les fichiers comme illisibles**. L'encodage
aurait échoué de la même façon.

`scanner.set_ffprobe_path()` et `encoder.set_ffmpeg_path()` sont posés au
démarrage, comme `muxer.set_mkvmerge_path()` et `sync.set_ffmpeg_path()` le
faisaient déjà. Le défaut ne se voyait pas ici parce que cette machine a
ffmpeg dans son `PATH` — c'est précisément ce que le test en dossier vierge ne
pouvait pas attraper.

## [v0.8.1.18] — 2026-08-28

### Le chemin du dossier était écrit deux fois

La barre d'état donne le dossier courant ; quatre lignes plus bas, la notice
donnait le chemin **complet** du fichier survolé, qui recommence par ce même
dossier. Une quarantaine de colonnes payées deux fois — et sur un partage
réseau, il ne restait plus la place d'afficher le nom du fichier.

La notice ne montre désormais que ce que la barre d'état n'a pas déjà dit :

| Dossier courant | Fichier survolé | Notice |
|---|---|---|
| `D:\films` | `D:\films\Film A.mkv` | `Film A.mkv` |
| `D:\films` | `D:\films\2009\Film A.mkv` | `2009\Film A.mkv` |
| `D:\films` | `C:\ailleurs\Autre.mkv` | chemin complet |
| `D:
ilms` | `D:
ilms9\Film A.mkv` | `2009\Film A.mkv` |
| `D:
ilms` | `C:illeurs\Autre.mkv` | chemin complet |

Le deuxième cas compte : un scan récursif remonte des fichiers de sous-dossiers,
et là le chemin relatif dit quelque chose que la barre d'état ignore.

### Le footer passait à la ligne avant d'être plein

Les raccourcis étaient répartis en trois bandes — propres à l'écran, globaux,
touches de fonction — et **chaque bande était enroulée séparément**. Chacune
démarrait donc sa ligne, même pour une seule entrée : `⌫ Retour` au dry-run et
au mux, `F10 Quitter` à l'encodage et à la configuration.

Les bandes fixent toujours l'ordre, mais plus le découpage : elles sont
enchaînées puis enroulées ensemble, et la ligne ne se coupe qu'au débordement.

| Écran | Avant | Après |
|---|---|---|
| Encodage | 2 lignes | **1** |
| Configuration (150 col.) | 3 lignes | **1** |
| Dry-run | 3 à 4 lignes | **2** |
| Browser | 3 à 4 lignes | **3** |

**Contrepartie assumée** : la v0.8.1.2 avait rangé les raccourcis par rôle pour
qu'« une place fixe par rôle vaille mieux qu'un ordre de déclaration ». Les
touches de fonction restent en fin de séquence, mais ne démarrent plus
forcément leur propre ligne. C'est de la place rendue au contenu au prix d'un
repère un peu moins strict — arbitrage de la revue, inscrit ici pour qu'il ne
se perde pas.

Correspond aux entrées **IE-08** et **IE-09** de `TODO.md`.

## [v0.8.1.17] — 2026-08-28

### L'écran d'accueil promettait dix colonnes vides

Premier écran de l'application, il listait les volumes sous l'en-tête complet du
tableau de fichiers — Taille, Résolution, Durée, Débit, Codec, Dolby V.,
Décision, Estim., ETA, Audio — **dont aucune ne peut avoir de valeur pour un
volume**. S'y ajoutaient « 0/0 sélectionné(s) » alors que rien n'y est
sélectionnable, le bandeau détaillé du profil d'encodage alors qu'aucun fichier
n'est en vue, et un pied proposant `F1 Dry-run`, `F2 Run`, `F7 AlloCiné`.

L'écran des volumes porte désormais **ses propres colonnes** :

| Volume | Espace libre | Total | Occupé |
|---|---|---|---|
| 💾 `C:\` | 407.3 Go | 510.5 Go | 20 % |
| 💾 `D:\` | 305.0 Go | 2.0 To | 85 % |

- La barre d'état compte des volumes au lieu d'annoncer une sélection
  impossible, et ne parle plus de redimensionner des colonnes qui ne le sont
  pas.
- Le bandeau de profil attend qu'un fichier soit en vue : le profil décide de
  ce qu'on fera des fichiers, il n'a rien à dire avant.
- Le footer ne propose que **`↵ Ouvrir le volume`**. Sélectionner, encoder ou
  interroger AlloCiné n'a pas de sens ici — c'est le même défaut que le footer
  de l'écran Config corrigé en v0.8.1.15, au même endroit du raisonnement.
- **Un taux d'occupation d'au moins 90 % passe en alerte** : c'est là qu'un
  encodage échouera faute de place.
- Un volume injoignable — lecteur vide, partage réseau coupé — rend des tirets
  plutôt que de faire disparaître sa ligne : le volume existe, c'est sa mesure
  qui manque.

Le jeu de colonnes et les raccourcis basculent au changement de mode, dans les
deux sens.

### `fmt_bytes` connaît le téraoctet

Un partage réseau s'affichait `35726.4 Go`, ce qui ne se lit pas. Il rend
maintenant `34.9 To`.

Correspond à l'entrée **IE-07** de `TODO.md`.

## [v0.8.1.16] — 2026-08-28

### Une modale laisse voir l'écran sur lequel elle porte

Les modales effaçaient tout — titre, barre d'état, liste des fichiers, footer.
Il ne restait qu'une boîte au milieu du vide, au moment précis où l'on voudrait
voir sur quoi le choix va s'appliquer.

**La cause n'était pas Textual**, qui rend ses modales translucides par défaut,
mais une règle de confort de l'application : `Screen { background: $surface; }`.
`ModalScreen` héritant de `Screen`, la règle s'appliquait à elle aussi et
écrasait la transparence. Une ligne posée après elle rétablit le filigrane :

```css
ModalScreen { background: $background 40%; }
```

La boîte, elle, garde son fond opaque : **son texte ne perd rien en
lisibilité**, seul son pourtour laisse voir l'écran d'origine. Mesuré sur le
rendu : 137 fragments de texte visibles contre 9 auparavant.

### Un seul cadre

Deux familles graphiques coexistaient sans rapport avec le rôle : demi-blocs
`█ ▀ ▄` pour les listes de choix — profil, valeur, donneur, plages — et traits
`┌ ─ │` pour les confirmations et la fiche AlloCiné. Les cinq cadres en
demi-blocs passent au trait fin.

Les couleurs, elles, restent : elles portent le rôle et non la famille — le
`$warning` de l'écran des plages continue d'alerter.

Rendu vérifié sur quatre modales — confirmation, quitter, liste de valeurs,
choix de profil : parent visible, trait fin, plus aucun demi-bloc.

Correspond à l'entrée **IE-06** de `TODO.md`, dont les deux arbitrages ont été
tranchés par le propriétaire du projet.

## [v0.8.1.15] — 2026-08-28

### Le footer suivait l'écran, pas le focus

Pendant l'édition d'un profil, le footer annonçait encore les touches de
l'écran Config — `N Nouveau`, `E Éditer`, `D Supprimer`, `↵ Activer profil` —
alors que le formulaire tenait le focus et que **taper « n » écrivait un « n »
dans le champ courant**. Les vraies touches n'étaient annoncées que par un
bandeau propre au formulaire.

Le comportement était juste : `check_action` neutralisait déjà ces touches.
C'est l'affichage seul qui mentait — et un footer faux vaut moins qu'un footer
vide, puisqu'il invite à des gestes sans effet.

- Le formulaire publie ses raccourcis dans `ProfileForm.RACCOURCIS` ; l'écran
  bascule le footer dessus à l'ouverture et restaure les siens à la fermeture.
- **`F10 Quitter` reste dans les deux états**, comme la convention du projet
  l'exige — la première version le faisait disparaître avec la ligne de
  navigation, ce que le rendu à l'écran a montré.
- **Le formulaire perd son bandeau propre.** Il disait vrai pendant que le
  footer mentait ; maintenant que le footer dit vrai, deux bandeaux répétant la
  même chose, c'en est un de trop.
- La liste des raccourcis de l'écran n'est plus écrite deux fois — elle l'était
  dans les `BINDINGS` et dans la construction du footer.

Rendu vérifié à l'écran, dans les trois états :

```
liste       ↵ Activer profil   N Nouveau   E Éditer   D Supprimer   ⌫ Retour
formulaire  Tab Champ suivant   ⇧Tab Champ précédent   ↵ Ouvrir une liste …
retour      ↵ Activer profil   N Nouveau   E Éditer   D Supprimer   ⌫ Retour
```

### Les tests ne se contaminent plus entre eux

Écrire ce test a révélé un piège : construire l'application pose les chemins
d'outils en **variables de module**, qui survivaient au test et faussaient les
suivants. `test_muxer` attendait `"mkvmerge"` et recevait le chemin absolu du
binaire — selon l'ordre d'exécution, ce qui est la pire forme d'échec.

`tests/conftest.py` sauvegarde et restaure ces variables autour de chaque test.
Un test peut désormais construire l'application sans y penser.

Correspond à l'entrée **IE-05** de `TODO.md`.

## [v0.8.1.14] — 2026-08-27

### Un seul rendu pour les noms de touches

Trois notations coexistaient pour la même information :

| Endroit | Ce qui s'affichait |
|---|---|
| Footer permanent | `Space Sélect` · `Enter Ouvrir` · `Back Retour` |
| Modales et bandeaux | `Espace  Sélectionner` · `↵  Valider` · `Esc  Annuler` |
| Formulaire de profil | `Tab / Shift+Tab : champ suiv./préc.` |

Le nom anglais côtoyait le mot français, le glyphe côtoyait le mot, et
l'espacement changeait d'un écran à l'autre. **Douze bandeaux réécrivaient les
touches à la main.**

- `tui.common` porte désormais la table `TOUCHES` et les fonctions `touche()`,
  `raccourci()` et `raccourcis()` ; `SEP_TOUCHE` et `SEP_ENTREE` fixent
  l'espacement. Le footer lit la même table — son `_fmt_key` n'en est plus
  qu'un alias.
- **Les glyphes sont préférés là où ils existent** : `↵`, `⌫`, `␣`, `←`, `→`,
  `↑`, `↓`. Ils tiennent en une colonne, ce qui compte sur un footer de trois
  lignes — `Space` occupait cinq colonnes pour la même information.
- Une notation composée — `+/-`, `Shift+↑/↓` — traverse intacte : elle ne
  correspond à aucun nom de touche et n'avait pas à être défigurée.

Rendu vérifié à l'écran :

```
␣  Sélect   A  Tout   N  Aucun   ↵  Ouvrir   V  Visualiser   ⌫  Remonter
```

Un test interdit qu'une quatrième notation réapparaisse : il parcourt les
écrans à la recherche des anciennes graphies et échoue si l'une revient.

Le `␣` est le seul glyphe que le projet n'employait pas encore. S'il rend mal
dans un terminal, il se change en une ligne — c'est tout l'intérêt d'une source
unique.

Correspond à l'entrée **IE-04** de `TODO.md`.

## [v0.8.1.13] — 2026-08-27

### Une seule table de couleurs, exprimée en rôles

La même décision portait deux teintes selon l'écran : `→ HEVC` était magenta au
browser et `dark_orange` sur l'écran des pistes. Trois tables indépendantes
coloraient les mêmes notions — celle de `core/decision.py`, celle de
`tracks.py`, et `DV_VALUE_STYLES` dans `tui/common.py` — et le vert signifiait
« gain de taille » ici, « décision de piste » là.

Les couleurs se décident désormais **une fois**, en nommant leur rôle plutôt
qu'en choisissant une teinte :

| Rôle | Ce qu'il signale | Teinte |
|---|---|---|
| `INACTION` | rien ne sera fait | `dim` |
| `SANS_PERTE` | traité sans réencodage, image intacte | `green` |
| `ORDINAIRE` | le cas courant | **aucune** |
| `MODIFIEE` | l'utilisateur a écarté la décision automatique | `bold yellow` |
| `ALERTE` | coûteux, lent, ou destructeur | `bold dark_orange` |

Deux arbitrages, qui étaient les points d'attention du rapport :

- **Le cas ordinaire ne porte plus aucune couleur.** `→ HEVC` occupe presque
  chaque ligne de l'écran le plus dense et portait le magenta, la teinte la plus
  criarde. Ce qui se répète partout n'a pas à attirer l'œil.
- **`dark_orange` n'appartient plus qu'aux alertes** — le tone mapping SDR, qui
  détruit la plage dynamique, et l'AV1, qui coûte des heures. L'écran des pistes
  l'employait pour un encodage HEVC ordinaire, ce qui vidait la réserve de son
  sens.

Le vert, du coup, ne dit plus qu'une chose. La colonne d'estimation de taille
l'utilisait pour « plus petit que la source » : une réduction étant le résultat
attendu, elle ne porte plus de couleur, et seule une sortie **plus grosse** —
une anomalie — passe en alerte.

### Une décision « → HDR10 » s'affichait « ? »

`_ACTION_SHORT` n'avait pas reçu d'entrée pour `VideoAction.STRIP_DV`, introduit
en v0.8.1.6 : l'écran des pistes affichait un point d'interrogation sans couleur
sur tout fichier promis au retrait de Dolby Vision. Un test parcourt désormais
tous les membres de l'énumération.

**Vérification** — sur les huit films du dossier de travail, la décision porte
la même couleur au browser, au dry-run, à l'écran d'encodage et à l'écran des
pistes.

Hors périmètre, à traiter avec le constat 10 : les marqueurs de curseur `◄►`
restent en jaune, qui relève de la navigation et non de la décision.

Correspond à l'entrée **IE-03** de `TODO.md`.

## [v0.8.1.12] — 2026-08-27

### Toute durée d'au moins une heure perdait son dernier chiffre

`fmt_duration` rend sept caractères dès qu'il y a des heures — `3:17:24`. La
colonne en réservait six. Le résultat, `3:17:2`, s'affichait **sans ellipse** :
non pas une valeur visiblement coupée, mais une durée valide et fausse. Tous les
films étaient concernés.

Trois protections, parce que la première seule ne suffisait pas :

- **Le défaut de la colonne passe de 6 à 7.** Mesuré sur le dossier de travail,
  c'était la seule colonne dont le contenu réel dépassait sa largeur — mais
  `debit` et `estim` y tiennent tout juste, à un caractère près.
- **Les planchers remontent dans `core.config.COLUMN_MIN_WIDTHS`**, et
  s'appliquent **à la lecture** autant qu'au redimensionnement. C'est ce qui
  répare les installations existantes : un `config.toml` portant déjà
  `duree = 6`, écrit avant que le plancher existe, l'emportait sur le défaut
  corrigé. Les écrans reprennent cette table plutôt que d'en tenir une seconde.
- **Les cellules numériques portent une ellipse.** Rendu vérifié dans une vraie
  `DataTable` : `3:17:…` avec, `3:17:2` sans. Une coupe qui se voit fait perdre
  une information ; une coupe invisible en invente une.

**Vérification** — sur `resources_files/`, les neuf durées s'affichent entières,
dont le `3:35:23` du plus long film. Et la lecture du `config.toml` réel, qui
portait `duree = 6` au dry-run, rend désormais 7.

Correspond à l'entrée **IE-02** de `TODO.md`.

## [v0.8.1.11] — 2026-08-27

### Le markup Rich mangeait les noms de fichiers et de profils

`Static.update()` interprète par défaut ce qui ressemble à une balise entre
crochets. Or **la convention de nommage du projet est faite de cette syntaxe**.
Mesuré sur le rendu réel :

| Écrit | Affiché |
|---|---|
| `film_[mux].mkv` | `film_.mkv` |
| `film_[hevc].mkv` | `film_.mkv` |
| `film_[av1].mkv` · `film_[hdr10].mkv` | `film_.mkv` |
| `Profil : [serie_basic]` | `Profil :` |
| `film_[H264].mkv` | `film_[H264].mkv` — intact |

L'irrégularité aggravait le piège : `_[H264]` survivait, les autres non, Rich ne
consommant que ce qui ressemble à un nom de style valide. Deux conséquences
visibles à l'écran : **le nom du profil actif était invisible** sur l'écran des
pistes, quel que soit le profil ; et **l'écran de mux annonçait `film_.mkv`**
alors que le fichier produit s'appelait `film_[mux].mkv`.

- **Quatorze afficheurs passent en `markup=False`** — barres d'état des cinq
  écrans, sortie et état du mux, lignes de commande ffmpeg et de progression,
  notice de scan, chemin du donneur, bandeau de recalage, en-tête de
  configuration, titre des modales. Aucun n'utilisait de balise volontaire.
- **Les modales de confirmation gardent leur markup** : elles s'en servent
  réellement, et échappaient déjà les noms interpolés.
- L'audit a porté sur les 32 appels d'affichage des huit écrans concernés ;
  les sites recensés sont ceux qui interpolent un nom, un chemin ou un
  identifiant, pas l'ensemble.

**Vérifications** — le smoke TUI lit désormais ce qui est *rendu*, pas ce qui a
été demandé : le suffixe `_[mux]` doit survivre sur l'écran de mux, et le nom du
profil apparaître dans la barre d'état des pistes. Les deux contrôles ont été
falsifiés — correctif retiré, ils échouent en affichant `Profil :   ·` ; remis,
ils passent. `tests/test_markup.py` verrouille les douze autres afficheurs.

Correspond à l'entrée **IE-01** de `TODO.md`.

## [v0.8.1.10] — 2026-08-27

### L'écran des profils dit ce que chaque réglage entraîne

Un profil se réglait à l'aveugle : les champs portaient le nom de la clé TOML,
et rien ne disait ce qu'un choix impliquait. Le formulaire est réorganisé en
**six sections**, chacune suivie d'une ligne qui énonce la conséquence des
valeurs choisies — recalculée à chaque changement, pas un texte d'aide figé.

| Section | Ce que la conséquence annonce |
|---|---|
| **Quand réencoder** | les seuils en clair, et le sort réservé à une source 4K |
| **Comment encoder** | que le preset ne concerne que les fichiers réellement réencodés |
| **Dolby Vision** | retrait par remux, conservation, ou tone mapping — et l'ordre de grandeur du mode `quality` |
| **Audio sans perte** | ce que devient une piste TrueHD, et le conteneur que le choix impose |
| **Autres pistes audio** | si les pistes déjà compatibles sont recopiées ou retranscodées |
| **Fichier source** | l'irréversibilité de la suppression, en style d'alerte |

### Deux réglages audio qui se contredisaient en silence

`preserve_hd_audio` et `audio_hd_codec` étaient indépendants. Un profil pouvait
donc porter « copier sans perte » **et** « transcoder en E-AC3 », l'un
l'emportant sans que rien ne l'indique — c'est précisément ce qui a produit un
fichier gardant son TrueHD alors que l'E-AC3 était attendu.

L'écran n'expose plus qu'un **choix à quatre branches** : copier telles quelles,
transcoder en E-AC3 au débit de la source, en AC3, ou au forfait. Les deux clés
restent dans `profiles.toml` — le moteur est inchangé et les profils existants
restent lisibles — mais l'écran les écrit toujours cohérentes.

Un profil hérité portant une combinaison contradictoire s'affiche sur la branche
**qui décrit ce qui se passe réellement**, la copie, et non sur l'intention
qu'exprimait le codec.

### Documentation

- Spec § 14.8 réécrite : les six sections et la table de correspondance du choix
  audio vers le couple de clés.
- **L'historique des versions de la spec était en désordre.** Mes quatre
  dernières entrées s'étaient insérées en ordre décroissant, chacune s'ancrant
  sur la précédente, alors que le tableau se lit du plus ancien au plus récent.
  Remis en ordre.

## [v0.8.1.10] — 2026-08-27

### L'interface peut enfin être regardée sans être lancée

Travailler l'UI supposait jusqu'ici de lancer l'application et de naviguer
jusqu'à l'écran en question — ce qui rend toute comparaison impossible : on ne
voit jamais deux écrans côte à côte, et on juge de mémoire.

`tests/shots_tui.py` pilote la TUI en headless, presse les mêmes touches qu'un
utilisateur et exporte chaque écran en SVG dans `_shots/`. **Vingt prises,
couvrant les dix-sept classes d'écran** de `tui/screens/`, à grille fixe
(160 × 45) pour qu'elles soient comparables entre elles.

Le point qui compte : ce sont des rendus, pas des maquettes. Le contexte
principal tourne sur `resources_files/`, c'est-à-dire sur de vrais films — noms
de fichiers à rallonge, 4K, HDR, Dolby Vision, pistes multiples. Ce qui déborde
sur ces captures déborde réellement chez l'utilisateur. Les écrans qui écrivent
(suppression, mux, encodage) sont joués à part, dans un dossier temporaire :
aucune touche destructrice n'est pressée sur le matériel réel.

Deux écrans n'étaient pas atteignables sans matériel taillé pour eux, et le
harnais le fabrique : `RecursiveConfirmModal` exige un dossier sous le curseur,
`SegmentsScreen` n'existe qu'après une mesure ayant constaté deux montages
différents — un SRT à décalage volontairement rompu en son milieu la provoque.

Le matériel mesurable est repris de `smoke_tui.py` plutôt que redéfini.
Aucun changement dans l'application elle-même.

## [v0.8.1.9] — 2026-08-27

### Le README dit enfin à quel problème l'outil répond

Il s'ouvrait sur ses prérequis, c'est-à-dire sur le « comment » d'un « pourquoi »
que rien n'exposait. Une section d'introduction décrit désormais la chaîne de
diffusion — serveur Jellyfin, téléviseur webOS, barre en eARC, clients iOS,
sous-titres image — et **ce que chaque maillon impose**.

L'intersection de ces contraintes est étroite : HEVC en HDR10, audio E-AC3,
sous-titres texte. C'est de là que découlent les partis pris de l'outil, et la
section les énonce comme des conséquences plutôt que comme des préférences : ne
pas réencoder par défaut, retirer le Dolby Vision plutôt que le convertir,
transcoder l'audio au débit de la source, laisser le conteneur suivre le
contenu, et régler tout cela par profil parce qu'un salon et un téléphone ne
demandent pas le même fichier.

Aucun changement de code.

## [v0.8.1.8] — 2026-08-27

### Le débit comparé au seuil est celui de la vidéo, pas celui du fichier

Un profil fixe un débit **vidéo** cible, et c'est un débit vidéo que reçoit
l'encodeur (`-b:v`). Le scanner, lui, comparait le débit du **conteneur** :
vidéo, audio et sous-titres confondus. Les deux termes ne portaient pas sur la
même chose, et l'écart part directement en réencodages injustifiés — d'autant
plus grands que les pistes audio sont grosses.

Relevé sur le dossier de travail :

| Fichier | Conteneur | Vidéo réelle | Écart |
|---|---|---|---|
| Film A (TrueHD + AC3) | 9 611k | **5 364k** | **−44 %** |
| Film C | 5 658k | **4 248k** | −25 % |
| Film E (DTS-HD MA) | 12 241k | **10 209k** | −17 % |
| Film F | 11 528k | **9 608k** | −17 % |
| Film B | 8 148k | **6 784k** | −17 % |

Conséquence concrète, avec le profil `cinema_4k_basic` inchangé (seuil 4K à
8 000k) : **Film A et Film B ne partent plus en réencodage** —
leur vidéo est sous le seuil. Ils basculent sur le retrait de Dolby Vision,
soit quelques minutes et une image intacte au lieu d'heures de GPU et d'une
image dégradée.

- `_video_bitrate()` résout le débit dans l'ordre : `bit_rate` du flux vidéo
  (presque toujours absent en Matroska), puis le tag `BPS` posé par mkvmerge,
  puis le débit du conteneur **moins celui des autres pistes**.
- **Une piste dont le débit reste introuvable ne retire rien** : le résultat
  penche alors du côté prudent, celui du réencodage. Une soustraction qui
  donnerait un résultat nul ou négatif est écartée au profit du total.
- Un second flux vidéo — une pochette embarquée — n'est jamais soustrait.
- La colonne « Débit » de l'accueil affiche désormais le débit vidéo. Elle ne
  correspondra plus à ce qu'annonce un explorateur de fichiers, qui montre le
  débit du conteneur ; c'est en revanche la valeur que le seuil compare.

Le défaut existait depuis l'origine et se voyait d'autant moins que les
fichiers testés portaient de l'audio léger.

## [v0.8.1.7] — 2026-08-27

### Transcoder les pistes HD au débit de la source — `audio_hd_codec`

Le forfait par canaux (`audio_surround_kbps`, 448 kbps par défaut) convient à
une piste déjà compressée. Appliqué à un TrueHD à 3,5 Mbps, il jette beaucoup
plus que nécessaire — surtout quand la destination accepte mieux.

- **Nouvelle clé de profil `audio_hd_codec`** : `none` (défaut, comportement
  inchangé), `ac3` ou `eac3`. Les pistes **TrueHD et DTS, toutes variantes**,
  sont alors transcodées **au débit présent dans la piste**.
- **Plafonds mesurés, pas déduits de la norme.** L'encodeur AC3 de ffmpeg
  ramène en silence toute demande au-dessus de **640 kbps** — demander 6144 en
  produit 640 sans le moindre avertissement. L'E-AC3 honore jusqu'à
  **6 144 kbps** puis refuse la commande. La décision annonce donc le débit
  réellement obtenu, pas celui demandé.
- **Le débit de la source est lu même quand le flux n'en déclare pas.** Un
  TrueHD ou un DTS-HD MA rend `bit_rate=N/A` sous ffprobe : le débit est repris
  du tag Matroska `BPS`, sinon calculé par `NUMBER_OF_BYTES ÷ DURATION`. Sans
  aucune de ces sources, la piste retombe sur le forfait du profil — mieux vaut
  ça qu'une valeur inventée.
- **Réglable depuis l'écran Profils** (`F5` → éditer), à côté du débit 7.1.
- `preserve_hd_audio` garde la priorité : copier sans perte prime sur
  transcoder au débit source.

Mesuré sur les fichiers du dossier de travail :

| Source | `none` | `eac3` |
|---|---|---|
| Film A — TrueHD 5.1 @ 3 501 887 | ac3 448k | **eac3 3501k** |
| Film E — DTS-HD MA 2.0 @ 2 008 937 | aac 192k | **eac3 2008k** |
| Film F — DTS 5.1 @ 1 536 000 | ac3 448k | **eac3 1536k** |
| Film G — DTS 5.1 @ 768 000 | ac3 448k | **eac3 768k** |

### DTS-HD MA reconnu comme sans perte

ffprobe nomme `dts` toutes les déclinaisons et met la famille dans `profile` :
« DTS », « DTS-ES », « DTS-HD HR », « DTS-HD MA ». `is_lossless` ne comparait
que le nom du codec — un **DTS-HD MA passait donc pour un DTS ordinaire**, et
échappait à `preserve_hd_audio` comme à la contrainte de conteneur MKV.
`AudioTrack` porte désormais le champ `profile`, lu au scan.

### Repli 7.1 → 5.1 rendu visible

Les encodeurs `ac3` et `eac3` s'arrêtent au 5.1. ffmpeg replie une source 7.1
de lui-même — vérifié, la sortie est identique à l'octet près avec ou sans
`-ac` — mais rien ne le disait : la décision annonçait « → ac3 640k » sur une
piste 7.1 sans mentionner la perte de deux canaux. La commande pose désormais
`-ac:a:N` explicitement et la décision affiche « → ac3 5.1 640k ».

### Titres de pistes corrigés au transcodage

Le titre d'une piste survivait tel quel à sa conversion : un « ENG VO :
TrueHD 5.1 » devenu E-AC3 continuait d'annoncer un codec absent du fichier —
et c'est précisément ce que lisent les lecteurs, la seule chose que voit
l'utilisateur au moment de choisir sa piste.

- Le jeton de codec est remplacé (`TrueHD`, `DTS-HD MA`, `DDP`, `AC3`…), la
  disposition suit quand elle change, et la mention **Atmos est retirée** :
  les objets sonores ne survivent pas à une conversion vers AC3 ou E-AC3.
- **Un titre qui ne dit rien du format est laissé intact.** « English »,
  « Commentaire du réalisateur » n'ont jamais menti : les réécrire serait une
  modification gratuite. Seul ce qui devient faux est corrigé.
- Une piste **copiée** n'est jamais retitrée : rien n'a changé.

| Titre source | Après transcodage en E-AC3 |
|---|---|
| `ENG VO : TrueHD 5.1` | `ENG VO : E-AC3 5.1` |
| `VO DDP Atmos 5.1` | `VO E-AC3 5.1` |
| `VFF DDP 7.1` (→ AC3 5.1) | `VFF AC3 5.1` |
| `DTS-HD MA 7.1` | `E-AC3 5.1` |
| `English` | inchangé |

Vérifié sur un extrait réel de Film A : le fichier produit porte bien
`ENG VO : E-AC3 5.1`, et la piste AC3 recopiée garde son titre d'origine.

## [v0.8.1.6] — 2026-08-27

### Retrait du Dolby Vision sans réencodage

Un fichier Dolby Vision **profil 8.1** porte une couche de base qui *est* du
HDR10 : le RPU n'est qu'un jeu de NAL en plus. Jusqu'ici, demander « DV → HDR10 »
passait forcément par un réencodage — qui dégrade l'image, coûte des heures, et
détruit le HDR10+ au passage. Mesuré sur *Film C* (4K, 2 h 24) :
1 h 40 en NVENC, **74 h** en libx265.

- **`VideoAction.STRIP_DV`.** Quand le profil demande du HDR10 et que le fichier
  n'a par ailleurs aucune raison d'être réencodé — débit sous le seuil,
  résolution dans les clous, codec standard — la décision devient un retrait de
  RPU : ffmpeg recopie le flux HEVC, `dovi_tool remove` en retire le RPU,
  mkvmerge remuxe avec les pistes de la source. Sortie `<nom>_[hdr10].mkv`.
- **Le profil garde la main.** Dès qu'un des trois cas d'encodage s'applique,
  c'est l'encodage qui l'emporte : il supprime le RPU de lui-même, et stripper
  d'abord réécrirait le film pour rien.
- **Mesuré sur le fichier réel**, pas seulement en test unitaire : 5,7 Go
  traités en **2 min 16 s**, durée du conteneur inchangée à la milliseconde,
  image **bit à bit identique** à la source (`framemd5` concordant à 30 min et à
  1 h 10), **HDR10+ conservé**, master display et MaxCLL conservés, les deux
  pistes audio et les six sous-titres avec leurs titres et leurs drapeaux.
- **Sous-profil détecté pour de bon.** `dv_bl_signal_compatibility_id` distingue
  le 8.1 (couche de base HDR10) du 8.4 (HLG) et du 8.2 (SDR). Le browser affiche
  `DV:P8.1` au lieu de `DV:P8`. Seuls les profils **8.1 et 7** sont éligibles :
  retirer le RPU d'un profil 5 laisse une image aux couleurs fausses.
- **Rien n'est proposé qui ne puisse aboutir.** Sans `dovi_tool` *et* mkvmerge,
  la décision retombe sur `SKIP` plutôt que d'afficher une action qui échouera au
  lancement.
- **Dans les pickers de codec, le retrait de DV se range avec `SKIP`.** Ce n'est
  pas un choix de codec : `ACTION_CYCLE` ne le contient pas, et `cycle_index()`
  lui donne la position de `SKIP` — les deux voulant dire « ne pas réencoder ».
  Choisir `SKIP` sur un tel fichier lève la surcharge au lieu d'imposer un SKIP
  sec, qui laisserait le Dolby Vision en place sans que rien ne l'explique.
- Les intermédiaires sont écrits à côté de la source, pas dans le temp du
  système : ils pèsent le poids du film. Ils sont supprimés dans tous les cas.

### Sortie HDR10 en 10 bits

Le mode d'encodage standard posait `-pix_fmt yuv420p` — 8 bits — quelle que soit
la source. Sur une courbe PQ, cela étale 10 bits de dégradés sur 256 niveaux :
banding garanti dans les ciels et les fondus. Toute source HDR réencodée depuis
la v0.6 en sortait abîmée, y compris sans Dolby Vision.

- Sortie en `yuv420p10le` + `-profile:v main10` dès que le résultat est HDR
  (source PQ/HLG, ou `dv_action == HDR10`) et que l'encodeur sait le porter :
  HEVC et AV1. H264 n'a pas de profil 10 bits chez NVENC — une source HDR
  ramenée en H264 reste en 8 bits, ce qui ne concerne que les cibles < 1080p.

### Documentation

- `iris_encode_spec.md` : nouvelle section 7.3, tables de décision et d'encodage
  mises à jour, et **historique des versions complété** — il s'était arrêté à la
  0.8.0.1 alors que le CHANGELOG suivait.

## [v0.8.1.5] — 2026-08-27

- **Crash au lancement sur toute installation neuve** (v0.8.1.4 uniquement).
  `_deep_merge` ne copiait que le premier niveau : les sous-dictionnaires
  absents du fichier utilisateur étaient assignés *par référence*. Sans
  `config.toml` — donc sur toute machine qui vient de télécharger l'archive —
  `cfg["tui"]["browser"]` **était** `_DEFAULTS["tui"]["browser"]`, et la
  réinitialisation des colonnes introduite en v0.8.1.4 vidait les valeurs par
  défaut du module. Tout accès ultérieur levait `KeyError: 'columns'`.
- La fusion recurse désormais sur toute valeur de type dict, y compris absente
  du fichier utilisateur : aucune branche n'est plus partagée. Le piège
  préexistait et attendait la première écriture en configuration.
- `tests/test_config.py` verrouille l'isolation : une écriture dans la
  configuration ne doit jamais atteindre les défauts du module.

## [v0.8.1.4] — 2026-08-27

- **Largeurs de colonnes de l'accueil revues** : les colonnes numériques n'ont
  besoin que de leur contenu, et la place gagnée revient au nom de fichier et
  aux pistes audio — les deux seules qui débordent vraiment. Résolution 12→10,
  durée 12→6, débit 10→6, codec 8→6, Dolby Vision 12→8, décision 12→8,
  Estim. 16→14.
- **L'écran d'accueil repart des largeurs par défaut à chaque lancement.** La
  section `[tui.browser.columns]` de `config.toml` n'est plus lue au
  démarrage : une disposition stable, identique d'une session à l'autre, vaut
  mieux qu'un réglage qui dérive au fil des redimensionnements ponctuels. Le
  redimensionnement reste actif pendant la session, et les autres écrans
  gardent leurs largeurs mémorisées.

## [v0.8.1.3] — 2026-08-27

- La colonne **« Temps estim. »** devient **« ETA »** au browser et au dry-run,
  et sa largeur par défaut passe de 14 à 9 colonnes. Douze caractères d'en-tête
  pour une valeur qui en fait cinq, c'était de la place prise aux noms de
  fichiers. La clé `temps_estim` est inchangée : les largeurs déjà mémorisées
  dans `config.toml` restent valides.

## [v0.8.1.2] — 2026-08-27

- **Le footer ne se calait plus en bas de la fenêtre.** En passant le footer à
  hauteur variable en v0.8.1.0, son ancrage avait été retiré du browser au
  profit du `1fr` de la table — mais ce `1fr` ne s'appliquait pas : le
  sélecteur de type `DataTable` perd contre le style par défaut du widget, là
  où les autres écrans utilisent un sélecteur d'id. L'ancrage masquait le
  défaut depuis toujours. Corrigé sur le browser et le dry-run.
- La hauteur du footer est désormais posée explicitement plutôt que calculée
  en `auto` : une hauteur `auto` dépend de la largeur, qui dépend de la mise
  en page, qui dépend du `1fr` du contenu — la boucle laissait la table à
  trois lignes.
- Le footer reste dans le flux vertical, jamais ancré : ancré, il recouvrirait
  les dernières lignes de la table au lieu de lui laisser la place.
- **Les raccourcis sont rangés par rôle**, du haut vers le bas : propres à
  l'écran, globaux, puis touches de fonction `F1` à `F10` toujours en dernière
  ligne et triées par numéro. Une place fixe par rôle vaut mieux qu'un ordre
  de déclaration : l'œil apprend où regarder, et les touches qui lancent un
  encodage sont toujours au même endroit.

## [v0.8.1.1] — 2026-08-27

- **`GUIDE.md`** — guide d'utilisation : le parcours en trois temps, les
  raccourcis de chaque écran, une recette pour greffer une VF, et une section
  par cas rencontré (mesure refusée, montage différent, sous-titre image,
  étirement PAL, fichier illisible sur téléviseur…). Les raccourcis sont
  relevés depuis les `BINDINGS` du code, pas rédigés de mémoire.
- Le README précise qu'il couvre l'installation et renvoie au guide pour
  l'utilisation.

## [v0.8.1.0] — 2026-08-27

### Greffe d'une piste venue d'un autre montage

Ajouter une VF et ses sous-titres échouait dès que le donneur n'était pas le
même montage que la cible — le cas courant d'un rip broadcast face à un rip
streaming, dont les coupures publicitaires décalent tout ce qui suit.

- **Détection des plages** (`s`). Quand le recoupement par tiers constate que
  le décalage ne tient pas sur tout le film, la mesure cherche désormais s'il
  tient *par morceaux* : fenêtres de 2 min, fusion des voisines concordantes,
  affinage de chaque frontière à la seconde, puis remesure sur l'étendue
  définitive. Deux garde-fous écartent un découpage qui ne serait que du bruit
  de corrélation. Le refus nomme ce qu'il a vu au lieu d'une hypothèse
  générique.
- **Recalage des sous-titres** (`p`). Exact : il n'y a que des horodatages à
  décaler. `shift_srt()` réécrit chaque réplique avec le décalage de sa plage
  et produit un `.srt` recalé qui devient la source de la piste.
- **Recalage de l'audio** (`p`). L'opération est une **insertion**, pas une
  coupe : le décalage croissant signifie que la cible porte du contenu que le
  donneur n'a pas — celui-ci peut être plus long au total, ses minutes
  excédentaires étant dans le générique. Les insertions s'ancrent sur le
  silence le plus proche, la frontière de corrélation étant juste à une ou
  deux secondes près. Faute de silence, l'insertion est posée quand même et
  signalée : contrairement à une coupe, allonger n'efface rien.
- Les plages viennent toujours de l'audio du donneur : le signal d'un
  sous-titre est trop creux pour les retrouver seul, et les pistes d'un même
  donneur portent le même montage.
- **Sous-titres embarqués mesurables.** Une piste `mov_text` ou SRT logée dans
  un conteneur n'avait aucune réplique lisible et la mesure refusait pour
  « format inconnu ». Elle est désormais extraite vers un `.srt` temporaire.
  Un sous-titre image (PGS, VobSub) est refusé pour ce motif propre.

Vérifié sur un épisode réel : 6 plages, cinq paliers de +2 000 ms, et les
pistes produites mesurent **+0 ms de décalage résiduel** — l'audio avec une
confiance de 0,72 et trois tiers concordants à 0 ms.

### Corrections

- **Fichiers illisibles sur téléviseur après un encodage `F2` avec piste
  greffée en décalage négatif.** Un `-itsoffset` négatif rend négatifs les
  horodatages du donneur ; ffmpeg refuse de les écrire et décale *tout le
  fichier* vers l'avant. Mesuré pour −2 500 ms : la vidéo sortait avec
  `start_time = 2.5 s`. mpv et VLC normalisent sans broncher, un décodeur
  matériel de TV non. Le décalage négatif passe désormais par `-ss` sur
  l'entrée du donneur.
- **Une piste étirée n'interdit plus l'encodage.** `F2` refusait et renvoyait
  l'utilisateur muxer lui-même avant de revenir encoder — un travail que
  l'outil sait faire. mkvmerge greffe vers un intermédiaire temporaire juste
  avant l'encodage. Le surcoût n'est payé que dans ce cas ; sans mkvmerge, le
  refus a lieu en amont plutôt qu'au milieu d'un encodage.
- `tests/smoke_tui.py` mourait sur le même `UnicodeEncodeError` que `main.py`
  corrigeait en v0.8.0.2, ce point d'entrée ne passant pas par `main()`.

### Interface

- **Footer réparti sur plusieurs lignes.** Il tenait sur deux lignes fixes et
  tronquait l'excédent en silence : au-delà de ~147 colonnes, soit dès un
  1920×1080, `F1`, `F2`, `F3` et `Back` disparaissaient sans que rien ne
  signale leur existence. `KeyFooter` répartit les raccourcis sur autant de
  lignes qu'il en faut ; aucun n'est jamais coupé ni omis. Libellés raccourcis
  en complément — l'écran de recalage passe de 245 à 166 colonnes.
- **Troisième ligne du bandeau de recalage invisible.** `height: 3` avec une
  bordure haute ne laissait que deux lignes de texte, la perdue étant toujours
  celle qui renvoie vers `a` ou `s`. Défaut présent depuis la v0.8.0.
- **Le recalage audio ne donnait aucun signe d'activité** : la barre atteignait
  85 % puis restait figée pendant tout le réencodage — 65 des 82 secondes de
  l'opération. ffmpeg rapporte désormais sa progression. Le libellé annonçait
  par ailleurs « Mesure en cours » pendant un recalage.

## [v0.8.0.2] — 2026-08-26

- **Démarrage hors console corrigé.** `main.py` mourait sur un
  `UnicodeEncodeError` avant d'afficher quoi que ce soit dès que sa sortie
  n'était pas une vraie console Windows — redirection vers un fichier, pipe,
  lancement depuis Git Bash, WSL ou une tâche planifiée. Python retombe alors
  sur l'encodage local (cp1252 en français), où le cadre de la bannière et les
  coches `✓`/`✗` n'existent pas. `stdout` et `stderr` sont désormais forcés en
  UTF-8 avant le premier `print`. Le double-clic sur `launch.bat` n'était pas
  affecté, ce qui explique que le défaut ait survécu depuis la v0.7.0.

## [v0.8.0.1] — 2026-08-26

- **`Ctrl+D` — supprimer le fichier sous le curseur** depuis le browser, avec
  confirmation (`tui/screens/delete_confirm.py`, bâtie sur `ConfirmModal`, focus
  initial sur *Annuler*). Pendant de `v` : juger une source amène parfois à
  constater qu'elle ne vaut rien. Suppression définitive, sans corbeille ; la
  ligne disparaît sans re-scanner le dossier. Un fichier encore ouvert dans mpv
  fait échouer la suppression sous Windows — le message le dit.
- **Documentation** : consolidation des trois specs concurrentes en un document
  unique à nom fixe (`iris_encode_spec.md`) suivant la version.

## [v0.8.0] — 2026-08-26

### Greffe de pistes externes

Ajouter à un fichier une piste audio ou des sous-titres venus d'un autre
fichier, sans réencoder la vidéo, chaque piste portant son propre décalage.

- **`F9` — piste externe** depuis l'écran des pistes ou celui du recalage :
  choix du fichier donneur, puis de ses pistes via `mkvmerge -J`. Plusieurs
  donneurs s'enchaînent sans quitter l'écran.
- **Écran de recalage** : décalage réglable au clavier (`+/-` par 100 ms,
  `Shift+↑/↓` par seconde), facteur d'étirement PAL↔film, langue, nom,
  drapeaux défaut et forcé. `c` reprend le décalage d'une autre piste — le cas
  d'une VF et de ses sous-titres écrits sur le même timing.
- **`m` — mesure automatique du décalage** par corrélation croisée. Pour une
  piste audio, les deux enveloppes d'énergie ; pour un sous-titre, les
  répliques contre un VAD appliqué à la parole du film. Le facteur d'étirement
  est cherché sur une grille de ratios. Le résultat est recoupé sur trois
  tiers du film : un vrai alignement tient sur chacun, du bruit se disperse.
- **`v` — visualiser dans mpv** avec la piste greffée et le décalage appliqué,
  positionné sur un passage dialogué.
- **`k` — extrait de contrôle** réellement muxé, découpé par mkvmerge sur le
  flux de sortie. Deux fenêtres quand un étirement est en jeu, la dérive
  s'accumulant.
- **`F3` — mux** par mkvmerge, ou **`F2` — encodage** : ffmpeg absorbe alors
  les pistes dans la même passe, sans fichier intermédiaire.
- Après un mux, le fichier produit devient le fichier de travail.

### Outils

- **mkvmerge et mpv** rejoignent les outils optionnels, installés depuis leur
  archive portable. mpv n'étant publié qu'en `.7z`, l'extraction passe par le
  tar/libarchive livré avec Windows plutôt que par une dépendance nouvelle.
- **Vérification des mises à jour au démarrage**, au plus une fois par jour et
  sans bloquer hors ligne. `check_on_startup`, le cache des versions et la
  vérification SHA256 étaient déclarés mais inertes.

### Estimation

- Colonne **Temps estim.** au dry-run, appuyée sur une moyenne mobile de vitesse
  d'encodage relevée à chaque passe. (`Estim. (Δ%)` avait été ajoutée en v0.6.5,
  `Durée` en v0.7.1.)

### Corrections

- Le conteneur de sortie suit les pistes réellement conservées : écarter les
  sous-titres image libère le MP4. `mov_text` n'est plus proposé en Matroska.
- Les listes de dépendances de `main.py` et `launch.bat` couvrent
  `requirements.txt` ; un test les compare.
- Le preflight ne dépend plus d'un terminal interactif.
- `.gitattributes` impose le CRLF aux scripts Windows.

## [v0.7.1] — 2026-08-06

- **Dry-run : colonne « Durée »** entre Taille et Estim. (Δ%) — durée de chaque
  fichier au format h:mm:ss, redimensionnable comme les autres colonnes
  (largeur persistée dans `config.toml`).
- **Sélecteur de profils (F4) en vraie table** (`tui/screens/profile_picker.py`) :
  colonnes alignées (Profil, 1080p, 4K, DV, Preset, HD audio, Source), profil
  actif marqué ✓, valeurs DV colorées, alerte `⚠ suppr.` sur les profils qui
  suppriment la source. Remplace les chaînes paddées à la main ; le callback
  reçoit l'id du profil (plus robuste qu'un index). Utilisé par Browser et
  TracksScreen.
- Correction du crash `NoMatches` sur `Backspace` pendant un encodage.
- Gestion des événements clavier dans les modales de saisie.

---

## [v0.7.0] — 2026-06-10

### Normalisation UIX

- **Touches « Retour » unifiées** : `Backspace` / `Esc` sur tous les écrans. ConfigScreen
  utilisait `←` (et son footer affichait à tort `Backspace`) — corrigé.
- **Modale de confirmation générique** (`tui/screens/confirm.py`) : quitter, run récursif
  et suppression de profil partagent désormais le même style (bordure `$warning` si
  destructif), les mêmes touches (`←/→` focus, `↵` valide le bouton focalisé,
  `Esc`/`⌫` annule) et un rappel des touches intégré.
- **Modale Quitter sécurisée** : `Enter` validait la sortie même avec le focus sur
  *Annuler* (binding priority) — désormais `Enter` active le bouton focalisé.
- **Suppression de profil enfin câblée** : la colonne Actions de ConfigScreen affichait
  « ✕ suppr. » sans qu'aucune touche n'y mène. `D`/`Suppr` supprime le profil user
  sous le curseur (confirmation, builtins protégés avec message).
- **Footers normalisés** (`tui/common.py`) : libellés identiques pour les mêmes touches
  (Début/Fin/Page ↑/Page ↓), groupes navigation + resize partagés, `F10 Quitter`
  toujours en dernier, doublon `↵`/`F2` du dry-run supprimé.
- **Hints contextuels** : TracksScreen affiche les contrôles selon la ligne (champs
  ←/→ et +/- sur la ligne vidéo, Espace/↵ sur les pistes) — ils étaient documentés
  mais invisibles. ValuePicker affiche `↵ Choisir · Esc Annuler`.
- **Version unique** (`version.py`) : le header TUI affichait `v0.6` et la bannière
  console `v0.6.5` — les deux lisent la même constante.
- **Barre de statut commune** : classe CSS `.status-bar` au niveau App (le même bloc
  était dupliqué dans 5 écrans), couleurs DV des profils centralisées.
- ConfigScreen : compteur AV1 ajouté au résumé dry-run ; la barre profil du browser
  se rafraîchit après activation d'un profil dans ConfigScreen (elle restait sur
  l'ancien profil).

### Corrections

- **Home/End/PgUp/PgDn restaurés sur Tracks et Config** : leurs `on_key` locaux
  écrasaient celui de `TableNavMixin` (les touches scrollaient sans déplacer le
  curseur). Les écrans délèguent désormais à `super().on_key()`.
- Les erreurs de scan du browser sont logguées (`~/.iris_encode/iris_encode.log`)
  au lieu d'être avalées silencieusement.

### Optimisations

- **Scan parallèle** : le browser analyse les fichiers avec 4 workers ffprobe
  simultanés (ordre des résultats préservé) au lieu d'un scan séquentiel ; la
  navigation pendant un scan abandonne les analyses restantes au lieu de les
  terminer pour rien.
- Dry-run : un seul `stat()` par fichier (taille réutilisée entre la ligne et le
  résumé, soit 2-3× moins d'appels disque).
- **Dé-duplication** (~150 lignes) : sélecteur de profils (browser/tracks), resize
  de colonnes (`ColumnResizeMixin` — browser/tracks/dryrun), formatage
  tailles/durées, options des pickers codec/débit (`tui/common.py`).
- Code mort retiré : messages Textual jamais postés et `_update_progress` (run),
  styles `_STYLE_*` et imports inutilisés (browser), `_force_nav` (mixins),
  constante `_ROW_VALIDATE` (tracks).

### Tests

- `tests/smoke_tui.py` : smoke test headless (Textual `run_test`) — navigation,
  modales, resize, scan parallèle. Lancement manuel : `python tests/smoke_tui.py`.

---

## [v0.6.5] — 2026-06-09

### Décision d'encodage
- **Seuils `near_1080p` paramétrables** (`config.toml`, section `[decision]`, 1600×850 par défaut) : les sources rognées (typ. 1918×1040, 1920×800 HDLight) sont désormais traitées comme du 1080p — résolution d'origine conservée, codec HEVC. Auparavant rabattues en 720p H264.
- `_resolve_limits` dissocie `limit_h` (cap résolution) et `bucket_h` (référence bitrate) pour éviter les rabats incohérents quand la source est entre 720p et 1080p strict.

### Dry-run — édition par fichier
- **F6 / F7** sur l'écran dry-run : picker `Codec` (HEVC / H264 / AV1 / SKIP) et `Débit cible` (échelle dédiée si AV1), appliqués à la ligne sous le curseur.
- Cohérence garantie à la modif : `output_suffix` aligné sur le codec, `DV → HDR10` forcé si passage en H264 (RPU incompatible), débit source pré-rempli sur `SKIP → encodage`, snap d'échelle si passage à AV1, recalcul auto de l'estimation et du résumé.

### Profils
- `bitrate_4k_kbps` réduit sur `film_basic` (5000→3000), `film_hd` (8000→5000), `basic_delete` (3500→2000).

### Interne
- Constantes vidéo mutualisées dans `core/decision.py` : `ACTION_CYCLE`, `BITRATE_OPTS_KBPS`, `AV1_BITRATE_OPTS_KBPS`, `SUFFIX_BY_ACTION` (fin de duplication entre `tracks.py`, `browser.py`, `dryrun.py`).
- Spec `iris_encode_spec_v0_5.md` retirée (remplacée par v0.6 depuis `58a3923`).

---

## [v0.6] — 2026-05-14

### Intégration Dolby Vision via dovi_tool

Trois PRs internes pour intégrer pleinement `dovi_tool` dans le pipeline d'encodage.

#### PR1 — Module `core/dovi.py`
- Wrapper standalone autour de `dovi_tool` :
  - `get_path()` / `is_available()` : détection (PATH + `./bin/`)
  - `probe_file()` : extrait sous-profil DV + master display + MaxCLL en un appel (50-150ms)
  - `extract_hevc_stream()` / `extract_rpu()` / `convert_p7_to_p8()`
  - `rpu_info()` : parsing structuré de la sortie `dovi_tool info`
  - `make_x265_hdr_params()` : construction des tokens `-x265-params` HDR10
- 15 tests unitaires (mock subprocess)
- URL Linux ajoutée dans `data/ffmpeg_releases.toml` (l'install auto Windows était déjà gérée par `preflight.py`)

#### PR2 — Scanner enrichi
- `VideoInfo` gagne 3 champs optionnels : `dv_subprofile`, `hdr10_master_display`, `hdr10_max_cll`
- `scanner.scan()` appelle `dovi.probe_file()` si DV détecté et `dovi_tool` disponible — pas de surcoût sur les fichiers non-DV
- `TracksScreen` affiche désormais le sous-profil exact (`DV:P8.1`, `DV:P5`…) en colonne Source
- Avertissement inline `⚠ dovi_tool absent` si HDR10 demandé sans dovi_tool

#### PR3 — Pipeline HDR10 quality
- Nouveau champ profil `hdr10_quality` : `"compat"` (NVENC, défaut) | `"quality"` (libx265 CPU)
- Nouveau profil builtin **`cinema_4k_quality`** : `hdr10_quality = "quality"`, encodage CPU avec :
  - `libx265` + `yuv420p10le` + `profile main10`
  - `-x265-params` injecté avec `master-display`, `max-cll`, `hdr10-opt=1`, `colorprim=bt2020`, etc.
  - hwaccel désactivé automatiquement (CPU obligatoire pour metadata HDR10 fines)
- `ProfileForm` expose le champ HDR10 mode

### Reporté en v0.7
- **Conversion P7→P8 pour DV preserve** : pertinent uniquement quand `dv_action == DV` (LG préfère P8). Pour `dv_action == HDR10`, le RPU est de toute façon supprimé et la conversion P7→P8 du RPU n'apporte rien — donc non implémenté ici.

---

## [v0.5] — 2026-05-14

### Correctifs critiques
- **Garde-fou anti-écrasement source** dans `build_command` : refuse l'encodage si `output_path == input_path` (évite la corruption irréversible)
- **Fallback DV obsolète** : `profiles.py` retournait `"hdr"` (ancien nom) à la place de `"hdr10"` pour les profils sans champ explicite — styling cassé corrigé
- **Forçage SKIP : `dv_action` désormais cohérent** avec l'action forcée (H264 + source DV → HDR10 obligatoire, le RPU étant incompatible)

### Correctifs importants
- **`_eff_*` falsy bug** (`tracks.py`) : `or` retournait la valeur source quand l'override valait `0` ou `VideoAction.SKIP` (truthy). Remplacé par `is not None`.
- **Override `action` recalcule `output_suffix`** dans BrowserScreen : un passage HEVC→H264 via TracksScreen ne laisse plus un nom `_[hevc]` incorrect
- **Override SKIP→encode** : si la décision originale était SKIP (bitrate=0) et qu'on passe à une action d'encodage, le débit source est appliqué par défaut
- **Code mort retiré** : `_extract_dv_to_hdr10_json` jamais appelée — supprimée (dette technique). Réintégration prévue avec dovi_tool complet en v0.6.
- **Run récursif filtrait SKIP par `.name`** (string) au lieu d'enum — uniformisé
- **DryrunScreen footer** : `ctrl+x` (binding inexistant) → `f10`
- **Helper `_force_skip_to_encode`** : extraction de la duplication entre `action_open_dryrun` et `action_open_run`

### Nouveautés
- **DryrunScreen** : nouvelle colonne **Estim. (Δ%)** avec la taille de sortie estimée par fichier (`bitrate × durée / 8`) et le ratio de compression vs source. Summary global avec total source → estimé.
- **RunScreen** :
  - Nouveau raccourci `s` pour **passer le fichier en cours** sans annuler tout le batch
  - Le binding `enter` "Démarrer" (devenu menteur depuis le démarrage auto) a été retiré
  - Gestion propre des erreurs `build_command` (fichier en erreur, on enchaîne sur le suivant)
- **TracksScreen** : le **profil actif** est désormais affiché dans la status bar
- **Logging** : les erreurs de scan ne sont plus avalées silencieusement — fichier de log dans `~/.iris_encode/iris_encode.log` (niveau WARNING)

---

## [v0.2] — 2026-05-14

### Correctifs
- **DryrunScreen** : passage d'un `dict` au lieu d'une liste lors du lancement F1 depuis TracksScreen — corrigé avec `[dec]` (fichier courant uniquement)
- **TracksScreen** : `_make_selection()` appelée avec un argument superflu — TypeError corrigé
- **BrowserScreen** : `action_open_run()` filtrait les fichiers SKIP même s'ils étaient cochés manuellement

### Nouveautés
- **TracksScreen** : la colonne Décision affiche désormais systématiquement l'info Dolby Vision : `DV - N/A` si la source n'en a pas, `DV → HDR10 / DV → DV / DV → SDR` selon le traitement actif
- **Fichiers SKIP forcés** : sélectionner manuellement un fichier SKIP dans le navigateur l'inclut dans le dry-run/run en le forçant en HEVC (ou H264 si < 1080p) au débit source — sans jamais augmenter le débit existant
- **DryrunScreen** : raccourci `R` remplacé par `F2` pour cohérence avec les autres écrans
- **RunScreen** : l'encodage démarre automatiquement à l'ouverture — confirmation Enter supprimée

---

## [v0.1] — 2026-05-13

- Version initiale : navigateur de fichiers, décisions vidéo/audio, profils, encodage HEVC/H264, support Dolby Vision (HDR10/DV/SDR), dry-run, run, récursif, métadonnées IMDB/OMDb

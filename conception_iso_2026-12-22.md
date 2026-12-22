# Conception : ouvrir directement un fichier `.iso`

2026-12-22, sur le code v0.9.3.45. Statut : validée le 2026-12-22.

## But

Encoder un Blu-ray ou un DVD depuis son `.iso` sans passer par l'Explorateur
pour le monter puis l'éjecter.

## Approches

| | Principe | Pour | Contre |
|---|---|---|---|
| A. Montage par IRIS | `Mount-DiskImage` en lecture seule, sans lettre de lecteur, puis le chemin actuel | Les outils du Blu-ray marchent tels quels | Un montage par système |
| B. Lecture dans l'ISO | `dvdvideo` et `subfile` de ffmpeg | Aucun montage, tout système | En Blu-ray : pas de langues, mkvmerge n'ouvre pas l'ISO |
| C. Extraction préalable | Copier le contenu | Simple | 20 Go et plus par Blu-ray |

**Retenu (utilisateur, 2026-12-22) : A pour un Blu-ray, B pour un DVD.**

## Mesuré le 2026-12-22 (`CURE_IN_ORANGE.ISO`)

- Montage 960 ms, démontage 101 ms, sans droits administrateur.
- `ffprobe -f dvdvideo -title 1 -i <iso>` : pistes, langue, durée 6 572,5 s.
- Le répertoire ISO 9660 donne le secteur de chaque IFO et VOB, sans montage.
- `subfile,,start,…,end,…,,:<iso>` sur les VOB : lu par `bin/ffprobe`,
  `bin/ffmpeg` (saut à 600 s) et `bin/mpv` (code 0).

**Montage sans lettre** (`-NoDriveLetter`, racine `\\?\Volume{…}\`), sur un Blu-ray
synthétique (UDF 2.50, playlist de deux clips) avec un dossier ordinaire pour témoin :

| Accès | mkvmerge playlist | mkvmerge clip | ffmpeg / ffprobe | mpv | `dvdvideo` |
|---|---|---|---|---|---|
| Volume sans lettre | oui | oui | oui | oui | **non** |
| Jonction vers ce volume | oui | oui | oui | oui | oui |

Retenu : le volume sans lettre. Il évite qu'une lettre attribuée par Windows tombe
sur celle d'un lecteur réseau, et ne laisse aucun dossier après un plantage.
`monter(iso)` rend un dossier racine, sans hypothèse de lettre : sous Linux ou
macOS, ce sera le point de montage (`udisksctl`, `hdiutil` ; non essayés).

## Comportement

1. Le navigateur liste les `.iso` avec les dossiers. `↵` ouvre l'ISO et montre
   ses titres, comme un disque aujourd'hui ; Retour revient au dossier.
2. Type du disque : l'ISO 9660 contient `VIDEO_TS` → DVD, lu sur place. Sinon
   l'ISO est monté ; sans Blu-ray dedans, il est démonté aussitôt, avec un message.
3. Sortie à côté de l'ISO, nommée d'après lui (`Film (2020).iso` →
   `Film (2020)…`, numéro de titre hors du principal). Le choix d'un dossier
   n'est demandé que si celui de l'ISO refuse l'écriture.
4. Un ISO monté par IRIS est démonté quand on quitte l'application, encodages
   arrêtés. Un ISO que l'utilisateur avait monté est réutilisé et laissé monté.
5. Inchangé : disques chiffrés refusés, outil DVD requis, source jamais
   supprimée.

## Réalisation

- **`core/iso.py`** (nouveau) : lecture du répertoire ISO 9660 (`VIDEO_TS`
  seulement) ; montage, démontage et registre lecteur → ISO.
- **`core/dvd.py`** : lire les IFO et les VOB depuis un dossier ou un ISO, même
  analyse derrière. `entree()` donne l'ISO à `dvdvideo`.
- **`VideoInfo.lecture`** : pour un DVD en ISO, une adresse `subfile` au lieu
  d'un chemin. Une vingtaine d'emplois à relire (entrelacement, SAR, aperçu,
  comparaison, recalage), dont ceux qui en prennent `.stat()` ou `.stem`.
- **`VideoInfo.dossier`, `nom_disque`** : passer par l'ISO d'origine.
- **`tui/widgets/file_tree.py`**, navigateur et assistant : liste, entrée, retour.
- Textes au catalogue (en, fr), guides § 3.7, spec § 15, wiki, changelog, build.

## Hors périmètre

- Mode récursif : il ignore les `.iso`, comme aujourd'hui. *Proposition d'IRIS,
  non contredite.*
- Blu-ray en ISO hors de Windows : message invitant à le monter soi-même.

## Limites connues

- Après un plantage, un Blu-ray peut rester monté ; il sera réutilisé au
  lancement suivant, puis laissé à l'utilisateur.
- Un DVD gravé sans ISO 9660 est refusé avec un message : `dvdvideo` ne lit pas un
  volume sans lettre. Le monter à la main reste possible.

## Vérification

- Tests : répertoire ISO 9660 sur image fabriquée, titres identiques entre
  dossier et ISO, noms et dossiers de sortie, démontage des seuls ISO montés par
  IRIS. Chaque test contre-éprouvé.
- Réel : DVD d'essai, encodage court et aperçu.
- **À fournir** : un ISO de Blu-ray (celui d'octobre n'est plus dans
  `resources_files`) et un essai avec l'ISO sur le NAS. Le montage depuis un
  partage n'est pas vérifié.

# IRIS ENCODE — Spécification Fonctionnelle

**Version** : 0.9.3.54 — document de référence courant
**Date** : 2026-12-31
**Statut** : stable

> Ce document suit la version de l'application (`version.py`). Toute implémentation
> incrémente la dernière composante et met à jour l'en-tête ci-dessus ainsi que la
> section 20 (historique). Il remplace `iris_encode_spec_v0_6.md`,
> `iris_encode_spec_v0_7_1.md` et `iris_encode_spec_pistes_externes.md`, tous trois
> absorbés ici.

---

## 1. Contexte et objectif

Réécriture complète du script batch `reencode_hevc_v3.6.bat` en outil Python autonome
avec interface TUI (Terminal User Interface).

**Objectif :** outil portable, robuste, interactif, extensible.

Deux familles d'opérations coexistent :

- **Réencodage** (ffmpeg) — réduire la taille d'un fichier selon un profil.
- **Remux** (mkvmerge) — greffer des pistes externes sans réencoder la vidéo.

---

## 2. Architecture générale

```
iris_encode/
├── README.md                     ← présentation et installation, en anglais (§ 2.1)
├── README.fr.md                  ← la même, en français
├── GUIDE.md                      ← guide d'utilisation (procédures, cas), en anglais
├── GUIDE.fr.md                   ← le même, en français
├── launch.bat                    ← choix de l'interpréteur, point d'entrée Windows
├── dependances.py                ← bornes de requirements.txt contrôlées (lanceurs)
├── bootstrap.ps1                 ← installe uv + CPython + .venv, sans droits admin
├── main.py                       ← point d'entrée Python (autonome)
├── version.py                    ← source unique de la version
├── config.toml                   ← configuration générale (éditable à la main)
├── profiles.toml                 ← profils d'encodage (éditables à la main)
├── bin/                          ← binaires externes (créé automatiquement si besoin)
├── data/
│   ├── ffmpeg_releases.toml      ← sources statiques embarquées (fallback)
│   └── ffmpeg_releases_cache.toml← dernières versions fetchées (cache)
├── core/
│   ├── platform.py               ← abstraction OS + accélération matérielle
│   ├── preflight.py              ← vérification + installation des outils
│   ├── updates.py                ← fraîcheur des outils au démarrage
│   ├── config.py                 ← lecture/écriture config.toml
│   ├── profiles.py               ← lecture/écriture profiles.toml
│   ├── scanner.py                ← analyse fichiers via ffprobe (DV et HDR10 compris)
│   ├── bluray.py                 ← titres d'un dossier Blu-ray (playlists .mpls, AACS)
│   ├── dvd.py                    ← titres d'un dossier DVD (IFO, CSS), outil DVD
│   ├── decision.py               ← logique métier encodage
│   ├── encoder.py                ← construction commande ffmpeg + exécution
│   ├── dovi.py                   ← wrapper dovi_tool (probe, RPU, x265-params HDR10)
│   ├── muxer.py                  ← wrapper mkvmerge (identify, mux, extrait)
│   ├── noms_pistes.py            ← nom écrit sur une piste qui n'en a pas
│   ├── annexes.py                ← .nfo, images et .trickplay Jellyfin d'une vidéo (supprimés avec elle)
│   ├── sous_titres.py            ← sous-titres texte vers MP4 : longs silences comblés
│   ├── joiner.py                 ← collage bout à bout de plusieurs parties
│   ├── sync.py                   ← mesure de décalage par corrélation croisée
│   ├── preview.py                ← lancement mpv (visualisation)
│   ├── veille.py                 ← veille bloquée pendant les traitements, action d'après lot
│   ├── meta.py                   ← recherche métadonnées IMDB / AlloCiné
│   ├── opensubtitles.py          ← sous-titres OpenSubtitles.com (API REST v1)
│   └── i18n.py                   ← traduction de l'interface (gettext, § 2.1)
├── locales/
│   ├── iris_encode.pot           ← textes à traduire, extraits du code
│   ├── glossaire.fr.csv          ← glossaire anglais → français (importable dans Weblate)
│   └── fr/LC_MESSAGES/           ← iris_encode.po (traduction) et .mo (compilé, versionné)
├── outils/
│   ├── arbre_decision.py         ← PDF de l'arbre de décision, A4 par pièces ou vue d'ensemble A3 (--a3)
│   └── i18n.py                   ← extraction, mise à jour, compilation (développement)
├── tui/
│   ├── app.py                    ← application Textual principale
│   ├── common.py                 ← formatage, styles DV, groupes de footer
│   ├── mixins.py                 ← TableNavMixin, ColumnResizeMixin
│   ├── screens/
│   │   ├── browser.py            ← navigation fichiers + sélection
│   │   ├── tracks.py             ← sélection pistes + édition décision vidéo
│   │   ├── donor_picker.py       ← choix du fichier donneur + de ses pistes
│   │   ├── opensubtitles.py      ← résultats OpenSubtitles, touche O du donneur
│   │   ├── sync.py               ← recalage des pistes externes
│   │   ├── mux_run.py            ← exécution mkvmerge + progression
│   │   ├── join.py               ← ordre des parties + collage + progression
│   │   ├── dryrun.py             ← prévisualisation décisions
│   │   ├── run.py                ← encodage + progression
│   │   ├── config.py             ← gestion profils (CRUD)
│   │   ├── options.py            ← options hors profil (énergie, langue)
│   │   ├── fin_lot.py            ← compte à rebours avant l'action d'après lot
│   │   ├── profile_picker.py     ← sélection de profil (table)
│   │   ├── value_picker.py       ← modal sélection de valeur
│   │   ├── meta_popup.py         ← popup métadonnées IMDB / AlloCiné
│   │   ├── segments.py           ← plages de décalage détectées (lecture seule)
│   │   ├── confirm.py            ← ConfirmModal générique
│   │   ├── delete_confirm.py     ← confirmation suppression fichier
│   │   ├── recursive_confirm.py  ← confirmation « Encoder le dossier »
│   │   └── quit.py               ← confirmation quitter
│   └── widgets/
│       ├── file_tree.py          ← FileNavigator (navigation virtuelle + répertoires)
│       ├── footer.py             ← KeyFooter (raccourcis, hauteur variable)
│       └── profile_form.py       ← formulaire création/édition profil
├── tests/
│   ├── smoke_tui.py              ← parcours TUI headless de bout en bout
│   ├── shots_tui.py              ← inventaire visuel des écrans (export SVG)
│   ├── test_deps.py              ← cohérence des listes de dépendances
│   ├── test_dovi.py
│   ├── test_muxer.py
│   ├── test_collage.py
│   ├── test_preview.py
│   ├── test_sync.py
│   ├── test_sous_titres_mp4.py
│   └── test_updates.py
└── requirements.txt
```

### 2.1 Localisation — l'interface en anglais et en français (v0.8.9.72 → v0.8.9.88)

`core/i18n.py`, sur le `gettext` de la bibliothèque standard. **L'anglais est
la langue source** : les textes du code sont en anglais, le français est une
traduction (`locales/fr/LC_MESSAGES/iris_encode.po`). `main.py` charge la langue
de `[app] language` juste après le contrôle des dépendances et l'analyse des
arguments, **avant la bannière** : bannière (origine de Python comprise — « .venv
local » si `sys.prefix` est le `.venv` de l'application, et non d'après l'exécutable :
hors de Windows, `.venv/bin/python` est un lien vers le Python du système),
« Checking tools: », preflight et interface passent par le catalogue. Ce qui
s'affiche avant — version de Python, dépendances manquantes, `--help`, chemin
introuvable — est en anglais seul, comme tout ce qui tourne avant `main.py`
(v0.8.9.83) : `launch.bat`, `bootstrap.ps1`, `launcher/` (`build.bat`, le
lanceur C#) et `updater.py`, dont l'invite `[Y/n]` accepte aussi `o`/`oui`.
Les `.bat` n'affichent que de l'ASCII (pas de `chcp 65001`). Le cadre de la
bannière se calcule en cellules depuis son contenu. `tests/test_console_anglais.py`
garde ces règles. Une langue sans catalogue, et
tout message non traduit ou flou, retombe sur l'anglais.

| Élément | Rôle |
|---|---|
| `_`, `ngettext`, `pgettext`, `npgettext` | Traduction, pluriels (règle de chaque `.po`), contexte d'un libellé ambigu |
| `N_` | Marque un texte défini au chargement d'un module (table, `BINDINGS`), traduit à l'affichage |
| `liste(éléments)` | « a, b and c » / « a, b et c » |
| `ErreurAffichable(msgid, **params)` | Erreur montrée à l'écran (hérite de `ValueError`) : `str(e)` en anglais pour le journal, `e.message()` traduit ; au pluriel `Nn_(singulier, pluriel)` + `count` ; `ErreurAffichable.brute(texte)` pour le message d'un service, montré tel quel |
| `texte_erreur(e)` | Le texte d'une erreur pour l'écran : traduit si c'est une `ErreurAffichable`, sinon tel quel |
| `tui.common.texte_style(gabarit, **champs)` | Phrase traduite dont certains champs (une touche) sont stylés, sans balise dans le message |

Les catalogues compilés (`.mo`) sont **versionnés** et livrés dans la release :
rien n'est compilé chez l'utilisateur. `outils/i18n.py` (sans dépendance)
extrait les textes vers le `.pot` (`extraire`), met les `.po` à jour (`maj`,
traductions gardées, disparus en obsolètes) et compile les `.mo` (`compiler`) ;
`tout` enchaîne les trois. `tests/test_i18n.py` vérifie que le `.pot` et les `.mo`
du dépôt sont à jour. Le détail des règles d'écriture est en tête de
`core/i18n.py`. **Les textes de `core/` sont extraits (v0.8.9.74)** : raisons
de décision, diagnostics, refus, mesures, console du preflight (dont la lettre
du « oui », `o` en français, `y` toujours accepté). **Ceux de `tui/` aussi
(v0.8.9.75)** : écrans, modales, en-têtes, notifications ; les descriptions
de touches (`BINDINGS`, listes du pied de page) sont marquées `N_()` et
traduites au rendu, dans le footer et `raccourci`. **Le guide des touches
aussi (v0.8.9.81)** : explications, titres et résumés d'écran de `aide.py`
marqués `N_()`, traduits au rendu ; les titres reprennent les `msgid` des
écrans ; un libellé ou une touche cités sont des paramètres (`{discarded}`,
`{key_mode}`…), la touche lue dans les `BINDINGS` ; repli en cellules
(`cell_len`). `core/texte.py` est
retiré : tous les pluriels passent par `ngettext`.
Les tests chargent le français par défaut (`tests/conftest.py`) : un test qui
vérifie un message français vérifie aussi sa traduction. Depuis la v0.8.9.87
(IE-94), ce qui rend du texte se vérifie **dans chaque langue** — fixture
`langue`, smoke en anglais puis en français, captures `--langue` — et
`tests/test_i18n.py` refuse, dans `core/` comme dans `tui/`, un texte passé en
dur à un point d'affichage, un littéral accentué hors `_()` et toute comparaison
à un texte traduit (§ 18).

**Formats (v0.8.9.82)** : ils suivent `[app] language`, jamais les paramètres
régionaux de Windows (pas de module `locale`). Seule l'unité d'octets de
`fmt_bytes` est traduite (`pgettext("bytes", …)` : TB/GB/MB/KB, To/Go/Mo/Ko en
français ; multiples de 1024). Identiques dans toutes les langues, hors
catalogue : point décimal, pourcentage collé au nombre (`12%`), durées
`H:MM:SS`, symboles `ms`, `s`, `k`, `kbps`, heure de l'en-tête `%H:%M:%S`.
Le texte de remise du quota OpenSubtitles est celui de l'API.
`tests/test_formats.py` garde ces règles.

**Choix de la langue (v0.8.9.84)** : section « Langue de l'interface » de
l'écran Options (`Ctrl+O` depuis l'accueil, ou `F5` puis `U`). Les langues proposées sont l'anglais et chaque
catalogue compilé livré (`i18n.langues_disponibles`), chacune nommée dans sa
propre langue par sa traduction (`pgettext("language name", "English")`,
`i18n.nom_langue`). Le changement s'écrit dans `config.toml` et prend effet au
lancement suivant ; une notification le dit, dans la langue courante. Valeur
par défaut de `[app] language` : vide. Au premier lancement,
`config.assurer_langue` prend la langue d'affichage du système
(`GetUserDefaultUILanguage` sous Windows, `LC_ALL`/`LC_MESSAGES`/`LANG`
ailleurs), retenue si elle est traduite — exacte, puis sans variante
régionale —, sinon l'anglais : jamais un code sans catalogue. Elle est écrite
aussitôt ; un `config.toml` impossible à écrire n'empêche pas de démarrer.
`tests/test_choix_langue.py`.

Le **glossaire** (`locales/glossaire.fr.csv`, colonnes `source`, `target`,
`explanation`) fixe un terme anglais = une traduction, et les termes à ne
jamais traduire (« Do not translate » : SKIP, noms d'outils et de formats…).
Ses arbitrages et la politique de traduction sont au wiki, page `localisation`.
L'anglais source suit l'usage américain (*movie*, *canceled*, *-ize*) et cite
les écrans par leur nom, capitalisé (« the Tracks screen ») (v0.8.9.85).

**Ce qui ne se traduit pas**, quelle que soit `[app] language` :

| Quoi | Pourquoi |
|---|---|
| Termes « Do not translate » du glossaire : `SKIP`, `release`, `lossless` dans une raison, noms de formats (HEVC, DV, TrueHD…), d'outils (ffmpeg, mkvmerge…) et de services | Vocabulaire commun aux deux langues, ou nom propre |
| Noms de profils, y compris le suffixe `_copie` d'une copie ; clés de `config.toml` et `profiles.toml` | Identifiants, écrits dans des fichiers |
| Noms de piste proposés au recalage (`VF`, `Forced`, `Forcés`…) | Données écrites dans le fichier produit, choisies selon la langue **de la piste** (L-77) |
| Codes de langue des pistes (`fre`, `eng`) | Données ISO 639-2 |
| Unités et formats : `ms`, `s`, `k`, `kbps`, durées, point décimal, `%` | Règles fixes (v0.8.9.82) ; seule l'unité d'octets se traduit |
| Console avant `main.py` : `launch.bat`, `bootstrap.ps1`, `updater.py`, `launcher/` | Tournent avant que la langue soit connue : anglais seul (v0.8.9.83) |
| Messages d'un service en ligne (OpenSubtitles, OMDb) | Montrés tels que le service les envoie (`ErreurAffichable.brute`) |
| Journaux (`~/.iris_encode/iris_encode.log`), `str()` d'une erreur | Destinés au diagnostic, pas à l'écran |
| `CHANGELOG.md`, cette spec, le wiki | Documentation de développement, en français |

**Documentation utilisateur (v0.8.9.88)** : `README.md` et `GUIDE.md` sont en
anglais, `README.fr.md` et `GUIDE.fr.md` en français ; chacun renvoie à l'autre
en tête. Les deux langues sont tenues ensemble : une procédure modifiée l'est
dans les deux fichiers. L'anglais cite les libellés et messages tels que
l'interface anglaise les affiche, le français tels que l'interface française
les affiche. `tests/test_aide.py` vérifie les deux guides (toute touche annoncée
répond, en-tête à la version courante, lien croisé) et les deux README.

---

## 3. Lancement

### 3.1 Via `launch.bat` (Windows)

```bat
launch.bat
```

Choisit un interpréteur, dans cet ordre — le premier qui convient :

| Rang | Candidat | Retenu si |
|---|---|---|
| 1 | `.venv\Scripts\python.exe` | chaque paquet de `requirements.txt` est installé et dans ses bornes (`dependances.py`) |
| 2 | `python` du PATH | il est en 3.11 ou mieux (`sys.version_info`, jugé par Python lui-même) |
| 3 | `bootstrap.ps1` | les deux précédents ont échoué — il construit le rang 1 |

Le `.venv` passe devant le Python du système : c'est le seul dont les versions
de bibliothèques soient connues. Un Python système qui convient est *utilisé*,
jamais remplacé — mais si `pip` échoue dessus (poste verrouillé, dépôt interne,
permissions), le lanceur bascule sur `bootstrap.ps1` plutôt que de s'arrêter.

- Propose la mise à jour de l'application avant tout (§ 3.1.2), puis se
  relance sur la version neuve si elle a été installée
- Délègue à `main.py` en passant les arguments (`%*`)
- Utilise `%~dp0` pour garantir la portabilité du chemin, **sans expansion
  retardée** : avec elle, cmd effaçait tout `!` d'un chemin développé — dans
  un dossier `Test!x`, le `.venv` n'était pas trouvé et c'était le `main.py`
  du dossier courant qui démarrait (mesuré)
- Lit la version depuis `version.py` (aucune version en dur), avec
  l'interpréteur retenu — donc après son choix. Les `^"` encadrant l'appel
  `for /f` sont nécessaires : sans eux, une commande dont l'exécutable *et*
  l'argument sont entre guillemets se casse, et la version reste vide. Le
  dossier passe par la variable `IRIS_DIR`, jamais dans le code Python : une
  apostrophe du chemin y fermait la chaîne
- Ne purge plus les `__pycache__` : la purge descendait dans `.venv` et faisait
  recompiler toutes les dépendances à chaque lancement. Python invalide seul un
  `.pyc` dont la source a changé

**Bornes des dépendances.** `requirements.txt` porte pour chaque paquet un
plancher (ce que le code emploie : Textual 8.2) et un plafond (la version
majeure suivante, jamais éprouvée) — arbitrage du 2026-10-09, contre des
versions figées. `dependances.py`, bibliothèque standard seule, compare les
versions installées à ces bornes (`importlib.metadata`) et rend 1 sur un
paquet absent ou hors bornes ; `launch.bat` (rangs 1 et 2) et `bootstrap.ps1`
(`Test-EnvComplet`) l'appellent. Un `.venv` hors bornes est reconstruit par
`bootstrap.ps1` ; un Python du système hors bornes est remis dans les bornes
par `pip install -r requirements.txt`.

**Lanceur `IRIS_Encode.exe`** (`launcher/IrisEncodeLauncher.cs`) : le dossier
est passé à `wt.exe -d` avec ses `;` échappés en `\;` — `wt.exe` lit `;` comme
séparateur de sous-commandes, même entre guillemets (mesuré : dans `A;B`, la
TUI ne démarrait pas). Il lance `cmd /c .\launch.bat`, chemin relatif explicite :
avec la variable `NoDefaultCurrentDirectoryInExePath`, cmd ne cherche plus une
commande nue dans le dossier courant, et `launch.bat` restait introuvable
(mesuré, par `wt.exe` comme par le repli `cmd.exe`). `launcher/build.bat` passe le chemin du raccourci par
`$env:ROOT` : incrusté entre apostrophes PowerShell, un dossier `l'essai`
faisait échouer la création (mesuré).

### 3.1.1 `bootstrap.ps1` — l'environnement Python, sans droits admin

Le prérequis Python était le seul que l'application ne savait pas satisfaire
elle-même. Ce n'était pas un oubli mais une contrainte mécanique : le code qui
télécharge ffmpeg, mkvmerge et dovi_tool *est* du Python, et ne peut donc pas
s'exécuter avant lui. `bootstrap.ps1` est cette exception, écrite en PowerShell.

Il suit la convention de `core/preflight.py` — récupérer dans `bin/`, sans
droits administrateur, sans toucher au PATH ni au registre :

| Étape | Ce qui est récupéré | Où |
|---|---|---|
| 1 | `uv`, exécutable unique, depuis GitHub | `bin\uv.exe` |
| 2 | un CPython 3.12, que `uv` va chercher lui-même | `bin\python\` |
| 3 | l'environnement et `requirements.txt` | `.venv\` |

`UV_PYTHON_INSTALL_DIR` détourne l'installation de `%LOCALAPPDATA%` vers
`bin/python/` : sans elle, l'interpréteur survivrait à la suppression du dossier
et manquerait à une copie sur clé. `UV_LINK_MODE=copy` évite l'avertissement de
lien physique quand le cache de `uv` (sur `C:`) et l'application sont sur des
volumes différents — la copie *est* le comportement voulu ici.

3.12 plutôt que la version la plus récente : une version fraîche casse
régulièrement une roue binaire, et `numpy` en publie une pour 3.12.

**Le `.venv` est créé par le module `venv` de l'interpréteur, et non par
`uv venv`.** Smart App Control, actif par défaut sur une installation *propre* de
Windows 11, refuse d'exécuter les binaires sans réputation établie auprès de
l'ISG. `uv venv` pose dans `Scripts\` un trampoline qu'il fabrique à la volée,
avec le chemin de sa cible embarqué dedans : une empreinte unique par
environnement, donc aucune réputation possible, donc blocage à la première
exécution — `os error 4551`. Le module `venv` copie le redirecteur livré dans la
distribution (`Lib\venv\scripts\nt\python.exe`), identique chez tout le monde.
Ce n'est pas une affaire de signature : le CPython que `uv` télécharge n'est pas
signé non plus, et il s'exécute sans difficulté.

L'étape 3 reconstruit `.venv` de zéro à chaque fois qu'elle est atteinte — on ne
l'atteint que si l'environnement manquait ou était incomplet, et c'est ce qui
répare les postes où le trampoline avait été bloqué. Un échec dont la sortie
porte l'erreur 4551 est nommé comme tel, avec ses deux issues : un Python signé
depuis python.org, que `launch.bat` retiendra, ou la désactivation — définitive —
de Smart App Control. Le diagnostic s'appuie sur le texte de l'erreur et non sur
`VerifiedAndReputablePolicyState` : le registre dit que la politique existe, pas
qu'elle est en cause.

Le script est **idempotent** : relancé, il constate et ne retélécharge rien.
`-Force` reconstruit `.venv` de zéro.

Il vérifie sa sortie en important les six modules, plutôt que de se fier au code
de retour de `uv` — une installation interrompue laisse un `.venv` présent et
incomplet, exactement l'état qu'un code de retour nul ne distingue pas. Même
principe que `encoder.pistes_audio_vides`.

**Encodage** : le fichier porte une BOM UTF-8. Sans elle, Windows PowerShell 5.1
lit les accents en ANSI et le script ne se parse plus.

### 3.1.2 `updater.py` — mise à jour de l'application

Appelé par `launch.bat` une fois Python choisi et les dépendances vérifiées,
avant le bandeau et `main.py`. Il ne lit **que la release GitHub marquée
« Latest »** (`/repos/opegon/IRIS_Encode/releases/latest`), jamais l'état de
`main` : ce qui s'installe est exactement ce qui a été publié et vérifié.

```
1. [updates] app = "off"          → rien, aucun appel réseau
2. dossier .git présent           → rien : un clone ne s'écrase pas par une archive
3. release « Latest »             → cache .iris_update/release.json, 1 h, invalidé si version.py a changé ; délai 8 s
4. tag ≤ version.py               → rien
5. "ask" : « Install now? [Y/n] », Entrée, o, oui, y, yes valent oui ; "auto" : sans question
6. archive iris_encode_v….zip     → SHA256 comparé au `digest` publié par GitHub
7. contrôle de l'archive          → chemins, fichiers personnels, REQUIS, version
8. sauvegarde, remplacement, retrait de ce qui n'est plus livré (manifeste)
9. code 10                        → launch.bat se relance sur la version neuve
```

| Règle | Pourquoi |
|---|---|
| **Bibliothèque standard seulement** | il remplace les modules de l'application : il ne peut en importer aucun, ni une dépendance que la mise à jour changerait (`tests/test_updater.py` le vérifie) |
| **Jamais bloquant** | hors ligne, API en erreur, archive refusée : message, code 0, l'application démarre dans sa version actuelle |
| **Sans console, aucune installation** en mode `ask` | un « O » présélectionné n'est pas un consentement quand personne ne peut répondre ; Ctrl+C vaut non |
| **Empreinte obligatoire** | une release sans `digest` SHA256 n'est pas installée |
| **Fichiers personnels intouchables** | `config.toml`, `profiles.toml`, `CLAUDE.md`, et les dossiers `.venv`, `bin`, `.git`, `.iris_update`, `resources_files`, `_shots` : une archive qui voudrait y écrire est refusée en bloc. Comparés **sans la casse** (`casefold`) : NTFS l'ignore, et un `Config.toml` de l'archive écraserait `config.toml` |
| **`REQUIS`** : `version.py`, `main.py`, `launch.bat`, `updater.py` | une archive qui en manque n'est pas la nôtre, ou retirerait le mécanisme de mise à jour lui-même. La v0.8.9.0, antérieure à `updater.py`, est ainsi refusée (vérifié contre GitHub) |
| **Sauvegarde puis restauration** | tout fichier touché est copié dans `.iris_update/sauvegarde/` ; au moindre échec, il est remis et les fichiers créés sont retirés |
| **Manifeste** (`.iris_update/manifeste.txt`) | liste des fichiers livrés : ce que la version précédente livrait et que la nouvelle ne livre plus est retiré. Sans manifeste (première mise à jour), rien n'est retiré |
| **L'archive ne reste pas** | acceptée ou refusée, elle est supprimée |

**Le bloc de relance.** cmd.exe lit un `.bat` au fil de l'exécution, par
position dans le fichier. Remplacé pendant qu'il tourne, la suite serait lue
dans le nouveau fichier à l'ancienne position : un fragment de ligne exécuté
comme une commande (mesuré : `'xxx…' n'est pas reconnu en tant que commande`).
L'appel à `updater.py` et la relance (`"%~f0" %*`) tiennent donc dans **un seul
bloc `( )`**, que cmd lit en entier avant de l'exécuter. Vérifié sur un
`launch.bat` réel qu'un faux updater remplace : la nouvelle version s'exécute,
l'ancien `main.py` n'est jamais lancé.

**Le lanceur compilé** (`IRIS_Encode.exe`) n'est pas dans l'archive : si
`launcher/IrisEncodeLauncher.cs` change, l'utilisateur est invité à relancer
`launcher\build.bat`.

**Amorçage** : une installation antérieure à la v0.8.9.1 n'a pas `updater.py`.
Elle se met à jour une dernière fois à la main ; les suivantes se font seules.

### 3.2 Via `main.py` (direct)

```bash
python main.py
```

Entièrement autonome, indépendant de `launch.bat`. Aucune logique critique ne réside
dans `launch.bat`.

---

## 4. Preflight — `core/preflight.py`

### 4.1 Outils gérés

| Outil | Statut | Usage |
|---|---|---|
| `ffmpeg` | essentiel | encodage, extraction, décodage pour la mesure |
| `ffprobe` | essentiel | analyse des fichiers |
| `dovi_tool` | optionnel | Dolby Vision (probe RPU, métadonnées HDR10) |
| `mkvmerge` | optionnel | remux de pistes externes, identification `-J` |
| `mpv` | optionnel | visualisation d'un fichier ou d'un recalage |
| `ffmpeg_dvd` | optionnel | outil DVD : ffmpeg BtbN GPL dans `bin/dvd/`, analyse et extraction des titres de DVD (§ 15.6) |
| `ffmpeg_dv` | optionnel | outil libplacebo (nommé outil Dolby Vision avant v0.9.3.19) : ffmpeg BtbN GPL dans `bin/dv/` (ffmpeg seul), filtre `libplacebo` pour le tone mapping SDR sur la carte graphique et pour convertir un profil 5 (§ 8.4), et pour la super-résolution (§ 8.1) |
| shader ArtCNN | optionnel | `bin/shaders/ArtCNN_C4F16.glsl`, super-résolution (§ 8.1) ; proposé seulement si un ffmpeg à `libplacebo` est présent |
| seconv | optionnel | `bin/seconv/` : la ligne de commande de Subtitle Edit, ses deux DLL, la base nOCR `Latin.nocr` et, dans `dictionnaires/`, les listes de correction et le dictionnaire français ; OCR des PGS et VobSub (§ 8.6). Windows seulement ; `ocr.chercher_seconv` exige chaque fichier |
| `yt-dlp` | optionnel | `bin/yt-dlp/yt-dlp.exe`, téléchargement depuis YouTube (§ 9.9). Cherché là seulement. Windows seulement |
| `deno` | optionnel | `bin/yt-dlp/deno.exe`, moteur JavaScript qui résout les défis de YouTube pour yt-dlp (§ 9.9). Cherché là seulement |

Ordre de recherche : **PATH système**, puis dossier local `./bin/`. L'outil DVD
n'est cherché que dans `./bin/dvd/` (`chemin_local`) ; il n'est pas proposé
quand le ffmpeg principal a le démultiplexeur `dvdvideo` (`_dvd_manquant`).
De même, l'outil libplacebo n'est cherché que dans `./bin/dv/`, et n'est pas
proposé quand le ffmpeg principal a le filtre `libplacebo` (`_dv_manquant`).

L'absence d'un outil optionnel ne bloque jamais le lancement — elle désactive la
fonction correspondante avec un message explicite.

### 4.2 Auto-installation si absent

- Proposition à l'utilisateur (sans exiger un terminal interactif)
- Téléchargement depuis `config.toml` → `[ffmpeg] fetch_url`, ou `data/ffmpeg_releases.toml`
- **Empreinte SHA256 exigée** (`preflight._download`) : sans empreinte, rien n'est
  téléchargé ; une empreinte fausse fait rejeter l'archive. Elle est épinglée dans
  `data/ffmpeg_releases.toml` (dovi_tool, mkvmerge, mpv) ou lue chez l'amont : le
  `<url>.sha256` publié à côté de l'archive (gyan.dev, pour `fetch_url`), le `digest`
  des assets GitHub (BtbN, dovi_tool, mpv), `sha256sums.txt` de MKVToolNix
- Extraction dans `./bin/`, aplatie par nom de fichier, depuis un ZIP ou un tar
  (gz, xz — les builds Linux). dovi_tool publié en exécutable nu n'est écrit tel
  quel que s'il en a l'en-tête (`MZ`, `ELF`) : un `.tar.gz` y passait comme binaire
- **Tous ou aucun** (`preflight._poser_tous`) : chaque exécutable est écrit dans un
  provisoire du même dossier (`.iris_tmp`), puis tous sont remplacés par
  `os.replace`. Un échec d'écriture laisse les outils d'origine intacts, et
  l'archive doit contenir tous les exécutables attendus (ffmpeg **et** ffprobe)
- Build ffmpeg cible : **essentials** (~30 Mo)
- Outil DVD : `updates.latest_ffmpeg_dvd` choisit dans la release `latest` de
  BtbN le ZIP `ffmpeg-nX.Y-latest-win64-gpl-X.Y.zip` de la branche la plus
  haute (aujourd'hui n9.0), extrait `ffmpeg` et `ffprobe` dans `bin/dvd/`
  (`poser("ffmpeg_dvd")`). Les ZIP étant refaits chaque jour, seule la branche
  se compare : une mise à jour est proposée au changement de branche.
- Outil libplacebo : même source (`latest_ffmpeg_dvd`), seul `ffmpeg` extrait
  dans `bin/dv/` (`poser("ffmpeg_dv")`), même règle de mise à jour.
- Shader de super-résolution (`install_shader`) : l'asset GitHub d'ArtCNN
  v1.6.2 (`[artcnn]`, empreinte publiée), posé **sans ses lignes `//!WHEN`**
  (`super_resolution.sans_when`, D13) ; l'empreinte de la copie
  (`sha256_copie`) est vérifiée avant de l'écrire. Pas de mise à jour
  automatique : la version est épinglée.
- Outils YouTube (`install_youtube`, v0.9.1.31) : `yt-dlp.exe` (exécutable nu,
  écrit seulement s'il en a l'en-tête) et le ZIP de Deno, épinglés avec leur
  empreinte dans `[yt-dlp.windows]` et `[deno.windows]` ; les deux sont
  téléchargés et vérifiés avant que rien ne soit posé dans `bin/yt-dlp/`.
  Proposés au lancement sous Windows tant que l'un manque. La veille suit
  ensuite les releases GitHub de `yt-dlp/yt-dlp` et `denoland/deno` :
  YouTube casse yt-dlp souvent, une version figée ne tiendrait pas. Leur
  version se lit par `--version` seul (`_VERSION_LONGUE`).
- Sources : gyan.dev / BtbN (ffmpeg), GitHub quietvoid (dovi_tool),
  mkvtoolnix.download (mkvmerge), sourceforge (mpv)

**Cas particulier mpv** : publié uniquement en `.7z`. L'extraction passe par le
`tar`/libarchive livré avec Windows 10/11 plutôt que par une dépendance Python nouvelle.

### 4.3 Fetch des sources

Les dernières versions publiées sont interrogées au plus une fois par jour (§ 4.4) et
mises en cache dans `data/ffmpeg_releases_cache.toml`, avec leur URL et leur empreinte.
Ce cache ne sert **qu'aux mises à jour** : l'installation d'un outil absent lit les
seules sources statiques, `data/ffmpeg_releases.toml` (`preflight._load_releases`).
Elle lisait le cache en priorité, sous une forme qui n'est pas la sienne : dès le second
lancement, installer dovi_tool, mkvmerge ou mpv échouait sur « URL not found ».

### 4.4 Vérification des mises à jour — `core/updates.py`

Au démarrage, au plus **une fois par jour**, sans bloquer hors ligne. Compare la version
installée de chaque outil à la dernière version publiée et signale les retards.
Piloté par `[updates] check_on_startup` — lu dans cette section-là, et non sous
`[ffmpeg]` comme ce fut le cas : le réglage retombait alors toujours sur son défaut.

**Une mise à jour range comme une installation.** Les deux passent par
`preflight.poser()`, point unique qui sait sous quelle forme chaque outil publie —
dovi_tool tantôt en ZIP, tantôt en exécutable nu, mpv en 7z, le reste en ZIP. La mise à
jour appelait auparavant l'extracteur ZIP en direct : une release dovi_tool livrée en
binaire nu échouait à chaque lancement, pendant qu'une installation neuve de la même
release réussissait. L'empreinte suit la release découverte (`Release.sha256`,
`Update.sha256`), et la mise à jour la vérifie comme l'installation (§ 4.2).

**Le relevé des versions est parallèle** (`check_tools`). `_get_version` essaie deux
drapeaux à 5 s de délai chacun, et mkvmerge comme dovi_tool échouent sur le premier :
en série, un démarrage payait jusqu'à dix lancements de sous-processus l'un après
l'autre, deux fois s'il fallait installer ffmpeg. Même position que
`platform.sonder_encodeurs` pour les encodeurs (§ 11). Le numéro lu est le
premier `X.Y[.Z]` de la sortie, préfixe `v` ou `n` admis (`mkvmerge v99.0`,
ffmpeg BtbN `n8.1.3-20260925`).

### 4.5 Sortie console

```
[✓] ffmpeg      trouvé — 7.1.1
[✓] ffprobe     trouvé — 7.1.1
[✓] dovi_tool   trouvé — 2.1.0
[✓] mkvmerge    trouvé — 99.0
[✗] mpv         introuvable (optionnel)
[✓] ffmpeg_dvd   — assuré par le ffmpeg principal
[✓] ffmpeg_dv    — assuré par le ffmpeg principal
```

**Outil remplacé par le ffmpeg principal** (v0.9.1.17) — `print_status(statuses,
couverts)` : l'outil DVD absent de `bin/dvd/` quand le ffmpeg principal lit les
DVD (`_dvd_manquant` faux), l'outil libplacebo absent de `bin/dv/` quand il a
`libplacebo` (`_dv_manquant` faux), s'affichent « ✓ assuré par le ffmpeg
principal ». Ils restaient « ✗ … (optionnel) » à chaque lancement, alors
qu'aucune installation n'était proposée — à raison.

---

## 5. Configuration — `config.toml`

Fichier unique, éditable à la main, dans le dossier de l'application.

**Fichier illisible** (v0.8.9.98, CR-43) — comme `profiles.toml` (§ 6.2) : la
session tourne sur les valeurs par défaut et **ne réécrit pas** le fichier
(`config.illisible()` posé par `load()`, `save()` lève `ConfigIllisible`) ; la
console le dit avant l'interface, l'interface le redit au montage. Avant, la
langue écrite au démarrage (`assurer_langue`) remplaçait le fichier — clés
d'API et mot de passe compris — à la moindre faute de frappe.

**Valeur mal typée** (v0.9.2.12, CR-121) — un fichier syntaxiquement valide
passe ensuite par `_conformer` : toute valeur dont le type diffère de celui de
`_DEFAULTS` est ramenée au défaut de sa clé (un booléen n'est pas un nombre, un
entier vaut pour un décimal, une liste n'a que des textes) ; un nombre là où un
texte est attendu (`password = 1234`) est lu comme ce texte. Les branches sans
clés fixes sont contrôlées à part (`_conformer_libres`) : une vitesse mesurée
non numérique, une largeur de colonne qui n'est pas un entier positif, un écran
de `[tui]` qui n'est pas une table sont retirés. Les clés corrigées sont
rendues par `config.corrigees()` et notifiées au montage ; le prochain
enregistrement écrit le défaut. Avant, `tui = 1` ou `app = "x"` fermait
l'application au lancement.

**Journal impossible à ouvrir** (v0.9.2.12, CR-122) — `_setup_logging` rend la
cause au lieu de lever ; la session tourne sans journal et le dit au montage.

**Écriture refusée** (v0.8.9.98, CR-64, CR-77) — `config.enregistrer(cfg)` rend
la cause d'un échec au lieu de lever ; l'interface écrit toujours par
`tui/common.sauver_config` / `signaler_config`, qui le notifient une fois par
cause. `set_active_profile` et `set_energie` rendent la cause de même. Un
antivirus ou un client de synchronisation qui tient le fichier ne ferme plus
l'application, ni le lot en cours. La vitesse mesurée s'enregistre sur le fil
de l'interface (`call_from_thread`) : toutes les modifications de la
configuration y vivent, l'écriture ne croise plus celle d'un autre fil (CR-44).

```toml
[app]
language = "fr"          # vide : celle de Windows au premier lancement (§ 2.1)
output_dir = ""          # proposé pour une source en lecture seule (§ 14.7) ; vide : ~/Videos
youtube_dir = ""         # téléchargements YouTube (§ 9.9) ; vide : demandé au premier usage
min_title_minutes = 2    # durée minimale d'un titre de disque listé (§ 15.5, § 15.6) ; 0 : tous

[ffmpeg]
fetch_url = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
auto_install = true
bin_dir = "./bin"

[updates]
check_on_startup = true   # fraîcheur des outils externes (§ 4.4)
app = "ask"               # mise à jour d'IRIS elle-même (§ 3.1.2) : ask / auto / off

[meta]
omdb_api_key = ""       # clé gratuite sur omdbapi.com — active note + synopsis IMDB

[energie]
empecher_veille = true    # veille bloquée pendant un traitement (§ 14.7)
action_fin = "rien"       # après un lot coché « Après le lot » : rien / veille / veille_prolongee / arret

[decision]
near_1080p_min_width  = 1600    # seuils de rattachement au bucket 1080p
near_1080p_min_height = 850

[stats.encode_speed]
# Moyenne mobile de vitesse relevée à chaque passe, par encodeur (§ 12.3) —
# alimente la colonne « ETA »
hevc_nvenc = 7.49
h264_nvenc = 21.43

# L'écran d'accueil ignore cette section au lancement : il repart toujours des
# largeurs par défaut du code, pour retrouver la même disposition d'une session
# à l'autre. Le redimensionnement reste actif pendant la session.
[tui.browser.columns]
fichier = 50
taille = 8
resolution = 10
duree = 6
debit = 6
codec = 6
dolby_vision = 8
decision = 8
estim = 14
temps_estim = 9
audio = 20

[tui.dryrun.columns]
fichier = 48
conteneur = 10
audio = 54
estim = 18
action = 10
dv = 6

[tui.tracks.columns]
codec = 12
src = 26

# Partages nommés de l'accueil (§ 14.1, v0.9.1.14) — un bloc par emplacement.
# Apostrophes simples : TOML n'interprète pas les barres obliques inverses.
[[emplacements]]
libelle = "Films"
chemin  = '\\10.0.0.10\Films'
```

Les largeurs de colonnes sont réécrites automatiquement après tout redimensionnement
manuel dans l'interface.

---

## 6. Profils d'encodage — `profiles.toml`

Format TOML, éditable à la main. **Le fichier fait foi** : les profils affichés,
et leur ordre, sont ceux qu'il décrit — rien de plus, rien de moins. Tous sont
éditables et supprimables ; l'application refuse seulement d'effacer le
dernier, une liste vide ne laissant rien à sélectionner. Le nom d'un profil ne
se saisit qu'à la création — pour renommer, on édite `profiles.toml`.

Le champ `dolby_vision` accepte : `"hdr10"` (DV → HDR10), `"dv"` (DV → DV copy),
`"sdr"` (DV → SDR tone map).

**`"dv"` réencode quand il le peut, copie sinon.** Le RPU vit *à l'intérieur*
du flux HEVC, entre les tranches d'image : ce n'est pas une piste qu'on laisse
passer, et tout réencodage le détruit. Deux issues, tranchées par
`decision.peut_reencoder_en_dv` (§ 7.4) :

| | Action | Libellé | Débit cible |
|---|---|---|---|
| RPU réinjectable | `ENCODE_DV` | `→ HEVC → DV` | **appliqué** |
| sinon | `ENCODE_HEVC` + `-c:v copy` | `→ DV (copie)` | sans effet |

Les deux sorties portent le suffixe `.dv-iris` (§ 8.7) — l'une comme l'autre rendent un
fichier Dolby Vision ; ce qui les sépare est le débit, que la raison affichée
explicite. La copie qui sort en MP4 reçoit `-strict unofficial` : sans lui,
ffmpeg n'écrit pas l'enregistrement de configuration `dvcC` et le téléviseur
ne voit plus de Dolby Vision (IE-109). Les sources sans DV sont encodées normalement par ce même profil.

**Trois niveaux, du plus légitime au plus dégradé.**

| | Source | Rôle |
|---|---|---|
| 1 | `profiles.toml` | le fichier de l'utilisateur — il fait foi |
| 2 | `data/profiles.default.toml` | les **profils livrés** : sèment le fichier au premier lancement, tiennent la session si le TOML de l'utilisateur devient illisible |
| 3 | `_default_` | plancher codé en dur, dernier recours si le fichier livré manque |

**Les profils livrés** (v0.8.8.4) sont versionnés avec le code et donc
présents dans l'archive d'une release — `profiles.toml`, lui, est ignoré par
git : c'est le fichier de travail de chaque poste.

**Presets à niveaux** (v0.9.3.17, IE-208, `conception_presets_2026-11-29.md`).
Les douze profils de la v0.9.1.24 multipliaient les combinaisons (genre ×
niveau × suppression). Ils sont remplacés par quatre **presets** et un profil
à plat. Un preset porte ses réglages communs à plat, et trois sous-tables
`[id.niveaux.basic|standard|high]` pour ce qui change d'un niveau à l'autre
(débits, `preset_encoder`). La clé `nom` donne le nom affiché ; l'identifiant
reste technique (`ID_PATTERN`). Les noms des presets livrés sont en anglais
dans le fichier et traduits à l'affichage (`profiles.NOMS_LIVRES`, « Movie
1080p » → « Film 1080p » en français, v0.9.3.21) ; les noms qu'écrivait le
fichier livré avant sont reconnus (`_NOMS_LIVRES_AVANT`) : français de
v0.9.3.17 à v0.9.3.20, « Movie 4K HDR10 » en v0.9.3.21 (renommé « Movie 4K »
en v0.9.3.22, identifiant `film_4k_hdr10` inchangé). Un nom donné par
l'utilisateur s'affiche tel quel. L'interface ne montre que le nom, jamais
l'identifiant, sauf le champ **Identifiant** du formulaire (v0.9.3.22) : barre
d'état des volumes et de l'écran Pistes, colonne Profil de l'écran Encodage,
assistant, confirmation du parcours récursif, en-têtes de l'écran Profils. Aucun profil livré ne porte
`delete_source` ni `upscale` : ce sont des choix de session (§ 6.3).

| Preset | `keep_4k` | basic (720p / 1080p / 4K, preset) | standard | high | audio multicanal |
|---|---|---|---|---|---|
| `serie` « Series » | non | 1500 / 2000 / —, `medium` | 2000 / 2500 / —, `medium` | 2500 / 3500 / —, `slow` | AC3 448 / 640k |
| `serie_4k` « Series 4K » | oui | 1500 / 2000 / 4000, `medium` | 2000 / 2500 / 6000, `medium` | 2500 / 3500 / 8000, `slow` | AC3 448 / 640k |
| `film_1080p` « Movie 1080p » | non | 2000 / 2000 / —, `medium` | 3000 / 3500 / —, `medium` | 4000 / 5000 / —, `slow` | E-AC3 640 / 768k |
| `film_4k_hdr10` « Movie 4K » | oui | 2000 / 2000 / 4000, `medium` | 3000 / 3500 / 8000, `medium` | 4000 / 5000 / 12000, `slow` | E-AC3 640 / 768k |
| `video_basic` « Video Basic » | non | 1500 / 2000 / —, `fast` (sans niveaux) | | | toutes les pistes gardées, audio en AAC (`copier_pistes`, § 6.1) |

Tous retirent le Dolby Vision et gardent le HDR10 (`dolby_vision = "hdr10"`,
`hdr10_quality = "compat"`) et convertissent le H.264 (`convert_h264`). Les
quatre presets à niveaux filtrent les langues (`fre`, `eng` ; `jpn` en plus
pour les deux Series), convertissent l'ASS en SRT
et doublent d'un AAC stéréo (`audio_aac_fallback`). Les paliers 720p sont
mesurés (`wiki/raw/2026-11-29-palier-720p.md`). **Series et Series 4K
portent ce qu'avait Anime** (v0.9.3.36, IE-214 ; décision de l'utilisateur,
2026-12-13) : audio `fre`, `jpn`, `eng` (la VO japonaise d'un MULTi suit
souvent la VF, qui l'écartait) et `ass_keep_original` : chaque ASS de
dialogue sort en SRT, par défaut, suivi de l'ASS d'origine (§ 8.6). Le preset
`anime` (v0.9.3.27 à v0.9.3.35, IE-210) ne différait de Series que par ces
deux clés : ses débits, mesurés sur l'animation
(`docs/determination-debit.fr.md` § 5), sont ceux de Series. Il est retiré.

**Profil effectif.** Le moteur ne lit jamais un preset tel quel :
`profil_effectif(preset, reglages)` (`core/profiles.py`) aplatit preset ←
table du niveau choisi ← choix de session (`upscale`, `delete_source`) ←
surcharges du mode manuel, sans modifier le preset. L'application le fournit à
tout écran qui décide (`app.profil_actif()`, `profil_effectif_de(pid)`,
`profils_effectifs()`). Un profil sans `niveaux` reçoit les mêmes choix de
session. `_controler` contrôle chaque table de niveau (niveau inconnu ou
non-table écarté et nommé `profil.niveaux.x` ; `nom` et `niveaux` interdits
dans un niveau).

**Migration** (v0.9.3.17). Au premier chargement d'un `profiles.toml` qui
n'a ni preset livré ni table `niveaux` (un seul témoin, `film_1080p`, relançait
la migration quand l'utilisateur le supprimait — corrigé en v0.9.3.20),
`_migrer_presets` copie le fichier en
`profiles.toml.avant-presets` (`.1`, `.2`… si le nom est pris, jamais écrasé),
puis le remplace par le fichier livré entier : les anciens profils, livrés
comme personnels, sont retirés (décision de l'utilisateur, 2026-11-29). Une
copie qui échoue annule la migration. `migration()` rend la copie et les noms
retirés ; l'interface les annonce au montage. Un fichier illisible n'est pas
migré. `tests/test_migration_presets.py`.

**Preset livré ajouté une fois** (v0.9.3.27, IE-210). Un preset livré après
le passage aux presets (`profiles.PRESETS_AJOUTES`, vide depuis la v0.9.3.36 :
son seul preset, `anime`, est retiré) arrive dans un
`profiles.toml` existant **une seule fois** : au premier lancement de la
version qui le livre, `ajouter_presets_nouveaux` l'insère à sa place du
fichier livré (après le preset qui l'y précède) et réécrit le fichier ; la
liste des presets proposés est gardée dans `config.toml`
(`[app] presets_proposes`). Supprimé ensuite, un preset ne revient pas ;
déjà présent dans le fichier (installation neuve, migration), il est
seulement noté. Fichier illisible ou non créé, écriture refusée : rien n'est
fait ni noté, le lancement suivant réessaie. L'ajout est annoncé au montage
(« Nouveau preset livré ajouté à vos profils… »). Décision de l'utilisateur,
2026-12-04. `tests/test_fusion_anime.py`.

**Fusion d'Anime dans Series** (v0.9.3.36, IE-214). Au premier lancement
qui la connaît, `fusionner_anime` retire `anime` du `profiles.toml` existant
et, dans `serie` et `serie_4k` s'ils y sont, ajoute `jpn` aux langues audio
(après `fre` ; clé absente : `fre`, `jpn`, `eng`) et pose
`ass_keep_original = true`. Le fichier d'avant est copié en
`profiles.toml.avant-fusion-anime` (`.1`, `.2`… si le nom est pris) ; une
copie ou une écriture qui échoue annule tout. La fusion est notée dans
`config.toml` (`[app] migrations_profils`, `anime_dans_series`) : faite une
fois, un japonais retiré ensuite ne revient pas. Rien à changer (installation
neuve) : seulement notée. Fichier illisible ou non créé : ni faite ni notée.
Annoncée au montage (« Preset Anime fondu dans Série et Série 4K… »).
Profil actif `anime` : le premier du fichier reprend la main
(`get_active_profile`). Décision de l'utilisateur, 2026-12-13 : migrer tout
fichier existant. `tests/test_fusion_anime.py`.

Avant la v0.9.3.17, une mise à jour ne touchait jamais le `profiles.toml`
existant, hors renommage ci-dessous.

**Renommage `serie_*` → `series_*`** (v0.8.9.56, IE-112). Les noms de profils
ne se traduisent pas : ils doivent être neutres, et `serie_` était le seul
préfixe français. `load_all` migre le fichier de l'utilisateur au chargement
(`RENOMMAGES_LIVRES`, `_migrer_noms`) : un ancien nom de profil livré est
renommé si le nouveau est libre, dans l'ordre du fichier, réglages intacts,
et le fichier est réécrit une fois. Un `serie_*` créé par l'utilisateur garde
son nom. `config.get_active_profile` applique le même renommage au profil
actif mémorisé. `tests/test_migration_profils.py`.

Le fichier livré est une donnée, éditable à la main, que rien d'autre ne relit :
`tests/test_profils_livres.py` en contrôle la forme (champs connus, types,
domaines) et deux cohérences de fond — débits audio et vidéo croissants. Un
plafond 1080p supérieur au plafond 4K réencoderait des 1080p en épargnant des
4K plus lourdes.

**Profil plancher `_default_`** : le seul profil codé en dur. Il n'apparaît pas
tant qu'un autre niveau répond. Depuis la v0.8.8.4 il ne sème plus le premier
lancement — il ne sert que si `data/profiles.default.toml` est absent ou
illisible, c'est-à-dire sur une installation abîmée, pas sur une installation
neuve. Ses réglages recopient l'ancien profil livré `serie_basic` (2200k en
1080p, 5000k en 4K, preset `medium`, sans audio HD), à une exception près :
`dolby_vision = "sdr"` et non `"hdr10"` — il doit rendre un fichier qui se lit
partout, pas un HDR10 délavé sur un téléviseur qui ne le gère pas. **Un profil
qui n'a pas la clé `dolby_vision` se rabat sur `"sdr"`** pour la même raison ;
une valeur présente mais inconnue, elle, reste traitée en `hdr10`.

Le profil actif est **mémorisé dans `config.toml`** (`[app] active_profile`) :
l'application rouvre sur celui qu'on utilisait la dernière fois. À défaut —
premier lancement, ou profil disparu depuis (migration) — elle prend
`film_1080p` s'il existe, sinon le premier du fichier (v0.9.3.17).

### 6.1 Champs d'un profil

| Champ | Type | Rôle |
|---|---|---|
| `bitrate_480p_kbps` | int | débit cible en tranche 480p, celle des sources agrandies vers 480p (défaut 1 500) |
| `bitrate_720p_kbps` | int | débit cible en bucket 720p |
| `bitrate_1080p_kbps` | int | débit cible en bucket 1080p |
| `bitrate_4k_kbps` | int | débit cible en bucket 4K |
| `keep_4k` | bool | conserver la 4K, sinon downscale 1080p |
| `delete_source` | bool | supprimer la source après encodage réussi, avec son `.nfo`, ses images et son dossier `.trickplay` Jellyfin (§ 14.7) — posé par la session (`X`, § 6.3), jamais lu d'un preset depuis la v0.9.3.17 |
| `preset_encoder` | str | `fast` / `medium` / `slow` |
| `dolby_vision` | str | `hdr10` / `dv` / `sdr` |
| `hdr10_quality` | str | `"quality"` → libx265 CPU + métadonnées HDR10 propres |
| `preserve_hd_audio` | bool | copier TrueHD / DTS-HD MA / MLP / FLAC / PCM au lieu de transcoder |
| `audio_languages` | list | langues conservées (l'index 0 l'est toujours) |
| `audio_stereo_kbps` | int | débit AAC stéréo |
| `audio_surround_kbps` | int | débit AC3 5.1 |
| `audio_surround_7_1_kbps` | int | débit AC3 7.1 |
| `audio_copy_compatible` | bool | copier AAC / AC3 / EAC3 sans transcoder |
| `audio_aac_fallback` | bool | doubler chaque piste gardée qui n'est pas en AAC d'une piste AAC stéréo, écrite avant elle et seule par défaut (§ 8.5) ; clé absente = `false`, `true` dans les profils livrés |
| `audio_hd_codec` | str | `none` / `ac3` / `eac3` — transcoder TrueHD et DTS au débit de la source (§ 8.5) |
| `container` | str | `auto` / `mp4` / `mkv` — conteneur de sortie (§ 8.6) |
| `upscale` | bool | agrandir par super-résolution les sources SD (§ 8.1) — posé par la session (`Ctrl+U`, § 6.3) depuis la v0.9.3.17 |
| `upscale_passes` | int | `1` / `2` — deux passes ×2 puis réduction au cadre 1080p (§ 8.1) ; sans effet si `upscale` est faux |
| `convert_h264` | bool | convertir en HEVC un H.264 sous la cible, en 1080p et au-dessus (§ 8.1, CAS 1 ter) ; défaut `false` |
| `h264_min_kbps` | int | débit source sous lequel un H.264 n'est pas converti ; défaut `3000` (v0.9.3.16 ; `h264_to_hevc_ratio` n'est plus lu ni contrôlé) |
| `bitrate_upscale_sd_kbps` | int | débit d'une SD agrandie en 1080p ; défaut `2500` (v0.9.3.16) |
| `ass_to_srt` | bool | convertir en SRT les sous-titres ASS/SSA de dialogue, styles et polices abandonnés (§ 8.6) ; défaut `false`, `true` dans les quatre presets à niveaux |
| `ass_keep_original` | bool | avec `ass_to_srt`, garder l'ASS d'origine **derrière** son SRT, polices comprises ; le SRT prend les drapeaux de la piste, l'ASS perd « défaut » (§ 8.6) ; défaut `false`, `true` dans `serie` et `serie_4k` (v0.9.3.36, IE-214 ; `anime` avant) ; case « garder l'ASS après son SRT » du formulaire (v0.9.3.27, IE-210) |
| `nom` | str | nom affiché du profil (barre, `F4`, `F5`) ; à défaut, l'identifiant (v0.9.3.17) |
| `niveaux` | table | sous-tables `basic` / `standard` / `high` d'un preset (§ 6) ; chacune porte les clés qui changent avec le niveau (v0.9.3.17) |
| `copier_pistes` | bool | toutes les pistes gardées, audio en AAC (Video Basic, v0.9.3.18, v0.9.3.51) : toutes les langues audio et sous-titres gardées (`audio_languages`, `subtitle_languages` ignorés, paires TrueHD / cœur AC-3 gardées toutes deux), chaque piste audio recopiée si elle est en AAC, sinon convertie en AAC (sans perte et greffes comprises, § 8.5), aucun AAC de secours, ni ASS → SRT ni OCR, PGS doublés gardés ; le télétexte et les codecs illisibles restent écartés, le conteneur suit `needs_mkv`. La sélection de l'écran Pistes l'emporte. `true` seulement dans `video_basic` ; case « garder toutes les pistes, audio en AAC » du formulaire |

Le formulaire de gestion (`F5`) n'a plus ni « supprimer la source » ni le
choix d'agrandir (v0.9.3.17) : ce sont des choix de session. Il garde le débit
480p ; `upscale_passes` ne se règle plus que dans `profiles.toml`. Un preset à
niveaux s'y montre **au niveau de la session** (`vue_niveau`) ; à
l'enregistrement, `reporter_saisie` remet chaque clé à sa place — dans la
table du niveau si elle y figure, à plat sinon — en gardant `niveaux` et
`nom`. Une copie (`C`) ou un nouveau profil (`N`) part de cette vue à plat,
sans niveaux. La liste des profils montre les profils effectifs (niveau de la
session compris) sous leur nom affiché ; sa colonne **Agrandir** (`—`, `↑`,
`↑ ×2`) et sa colonne **Source** suivent donc la session.

La conversion H.264 → HEVC (v0.9.3.5, IE-202) occupe la section « Quand
réencoder » : une case et le plancher (2 000 à 4 000k), avec leur ligne de
conséquence. Une valeur du profil hors liste s'ajoute à la liste
(`_avec_valeur`, flottants compris).

### 6.2 Comportement quand le fichier ne fournit rien

| Cas | Ce que fait l'application |
|---|---|
| `profiles.toml` absent | écrit les **profils livrés** dans un fichier neuf, et les charge |
| `profiles.toml` absent **et** dossier non inscriptible (disque plein, dossier protégé) | tient la session sur les profils livrés, en mémoire ; `profiles.non_cree()` rend la cause, notifiée au montage (v0.9.2.12, CR-122) |
| une valeur invalide (type ou valeur hors liste : `bitrate_1080p_kbps = "5000"`, `container = "avi"`, `keep_4k = 1`…) | la clé est écartée du profil et prend le défaut du moteur ; `profiles.corrigees()` la nomme (`profil.clé`), notifiée au montage. Une clé inconnue n'est pas contrôlée, `preset_encoder` accepte tout texte non vide. Une langue écrite seule (`audio_languages = "fre"`, `"fre, eng"`) se lit comme une liste (v0.9.2.12, CR-120) |
| `profiles.toml` absent **et** fichier livré absent | écrit `[_default_]` dans un fichier neuf, et le charge |
| TOML invalide | **ne réécrit rien** — le fichier de l'utilisateur est sa bibliothèque, il reste réparable à la main — et tient la session sur les profils livrés, chargés en mémoire seulement. `save_all` refuse jusqu'à la fin de la session (`ProfilsIllisibles`, v0.8.9.98, CR-45) : l'écran de gestion le dit à l'ouverture et à chaque enregistrement, l'interface au montage |
| TOML invalide **et** fichier livré absent | ne réécrit rien, tient la session sur `_default_` |
| fichier vide, ou sans table nommée | charge `_default_` |

**Comportement sur erreur de syntaxe :**

```
⚠ profiles.toml illisible (erreur syntaxe ligne 12).
  Session tenue sur les 12 profils livrés — votre fichier n'a pas été touché.
```

L'écriture du fichier semé passe par `save_all`, donc par l'écriture atomique de
`_ecrire` (§ 6) : une coupure pendant le premier lancement ne laisse pas un TOML
tronqué derrière elle.

### 6.3 Choix de session (v0.9.3.17, IE-208)

`app.reglages` (`ReglagesSession`) tient ce qui se choisit au lancement, pour
la session seulement — rien n'en est écrit, et chaque lancement repart de
`standard`, agrandissement et suppression coupés (décision de l'utilisateur).

| Touche (accueil) | Réglage | Effet |
|---|---|---|
| `N` | `niveau` | `basic` → `standard` → `high` → `basic` ; sans effet (« Ce profil n'a qu'un niveau ») sur un profil sans niveaux |
| `Ctrl+U` | `agrandir` | `upscale` du profil effectif (`U` est YouTube, `G` les segments du recalage) |
| `X` | `supprimer` | `delete_source` ; l'activer passe par `ConfirmModal`, le couper non |
| `B` | `surcharges` | mode manuel seulement : `OptionsSessionScreen` (ci-dessous) |

Chaque changement redessine la barre du profil et relit les décisions. La
barre montre le nom affiché, le niveau (`—` sans niveaux), `✎` si des
surcharges sont posées, l'agrandissement et, en `bold dark_orange`, la
suppression. Choisir un autre preset (`F4`, `F5`) **vide les surcharges** ;
niveau, agrandissement et suppression restent. Le profil choisi pour un seul
fichier (écran Pistes, `F4`) reçoit lui aussi les choix de session, mais pas
les surcharges : `profil_effectif_de` ne les applique qu'au preset actif
(v0.9.3.20). Tout changement de choix de session vide le scan récursif gardé
(`_recursif_pret`) : `R` réanalyse plutôt que d'ouvrir des décisions prises
avec d'autres choix (v0.9.3.20).

**`OptionsSessionScreen`** (`tui/screens/options_session.py`). Le formulaire
des profils sur le preset actif, au niveau de la session, surcharges
comprises ; l'identifiant y est masqué. `Ctrl+S` rend `differences(reference,
saisi)` — les valeurs qui diffèrent de ce que le formulaire montre du preset
seul — que l'accueil pose comme surcharges ; un dictionnaire vide les retire
toutes. `Esc` ne change rien. `Ctrl+N`
enregistre le tout comme nouveau profil à plat sous l'identifiant saisi
(`validate_id`, nom libre ; ni `upscale`, ni `delete_source`, ni `niveaux`, ni
`nom`), qui devient l'actif. `tests/test_options_session.py`,
`tests/test_choix_session.py`, `tests/test_reporter_saisie.py`.

---

## 7. Dolby Vision — `core/dovi.py`

Module wrapper autour de `dovi_tool`, utilisé en deux phases :

1. **Encodage** (`make_x265_hdr_params`) : fournit les `-x265-params` du mode HDR10 quality
2. **Retrait du RPU** (`build_remove_command`) : supprime le Dolby Vision sans réencoder, quand
   la couche de base est déjà du HDR10 (§ 7.3) ; réencodage qui le garde (`TuyauRpu`,
   `build_inject_command`)

Le sous-profil DV et les métadonnées HDR10 statiques (master display, MaxCLL/FALL) sont
lus par **ffprobe** au scan (`core/scanner.py`), depuis la v0.8.1.19 : dovi_tool n'y
intervient pas. L'ancien enrichissement au scan (`probe_file`, `rpu_info`) n'existe
plus, et ses restes — `extract_hevc_stream`, `extract_rpu`, `get_temp_dir`,
`cleanup_temp_files`, `scanner.set_dovi_path` — sont retirés (v0.8.9.121, CR-33).

### 7.1 API publique

| Fonction | Description |
|---|---|
| `get_path(bin_dir)` | Chemin vers `dovi_tool` (PATH puis `./bin/`) ou None |
| `is_available(bin_dir)` | Bool |
| `build_extract_hevc_command(…)` | Commande ffmpeg de l'extraction (progression côté TUI) |
| `build_remove_command(hevc_in, hevc_out, dovi_path)` | `dovi_tool remove` : retire RPU et couche d'amélioration — lancée par l'écran, arrêtable, sans délai fixe |
| `build_inject_command(hevc_in, rpu_in, hevc_out, dovi_path)` | `dovi_tool inject-rpu`, même régime |
| `TuyauRpu(source, rpu, dovi_path, ffmpeg_path, duration)` | ffmpeg en tuyau sur `dovi_tool extract-rpu`, avec l'interface d'`EncoderProcess` (progression de ffmpeg, pause, arrêt) ; `wait()` n'est nul que si les deux le sont (CR-31) |
| `rpu_valide(rpu)` | Le RPU existe et n'est pas vide (une source sans RPU donne un fichier vide, code 0) |
| `build_strip_mp4(source, output, …)` | Retrait vers du MP4 sans greffe : une passe ffmpeg depuis la source, filtre `dovi_rpu=strip=1` ; `chapitres` (FFMETADATA) et langues complétées d'un titre de Blu-ray |
| `strip_bsf_disponible(ffmpeg_path)` | ffmpeg connaît-il le filtre `dovi_rpu` (7.1+) ? |
| `convert_p7_to_p8(…)` | Convertit RPU profil 7 → profil 8 (mode `-m 2`) |
| `make_x265_hdr_params(…)` | Liste de tokens `-x265-params` HDR10 |
| `x265_params_string(params)` | Concatène en `key=val:key=val` |

### 7.3 Retrait du Dolby Vision sans réencodage

Un profil **8.1** annonce `dv_bl_signal_compatibility_id = 1` : sa couche de base
*est* du HDR10, et le RPU n'est qu'un jeu de NAL supplémentaire. Un profil **7** a
lui aussi une couche de base HDR10, doublée d'une couche d'amélioration. Dans ces
deux cas, retirer le RPU suffit à obtenir un HDR10 valide — aucune image n'est
recalculée, et le HDR10+ éventuel survit, ce qu'aucun réencodage ne permet.

En Matroska :

```
1. ffmpeg    : extrait le flux HEVC brut     (source     → *.iris_bl.hevc)
2. dovi_tool : remove                        (*.iris_bl  → *.iris_nodv.hevc)
3. ffmpeg    : pistes audio finales          (source     → *.iris_audio.mka)
4. mkvmerge  : remux                         (→ <nom>.hdr10-iris.mkv)
```

En MP4, une seule passe, depuis la source :

```
1. ffmpeg -c copy -bsf:v dovi_rpu=strip=1   (source → <nom>.hdr10-iris.mp4)
```

En MP4 **avec des pistes greffées** (v0.8.9.107, CR-55), le chemin Matroska, puis
un remux :

```
1–4. comme en Matroska, vers                 (→ *.iris_strip.mkv)
5.   ffmpeg : remux MP4 (build_dv_mp4_remux) (→ <nom>.hdr10-iris.mp4)
```

La passe unique n'avait que la source pour entrée : VF et sous-titres greffés
disparaissaient, l'encodage était déclaré réussi. ffmpeg ne saurait pas étirer une
greffe ; mkvmerge décale, étire et nomme, et ffmpeg remuxe son Matroska comme au
réencodage DV — les horodatages du flux brut sont reconstitués par mkvmerge,
le défaut décrit plus bas ne s'y présente pas.

**Les greffes des deux chemins DV** (v0.8.9.107) passent par
`RunScreen._transcoder_greffes` avant mkvmerge : une piste audio que la règle du
profil transcode (§ 12.0) est produite par `build_audio_command` depuis son
donneur, dans un `*.iris_greffe<n>.mka` qui le remplace (piste 0) ; décalage,
étirement, langue et drapeaux restent à mkvmerge. Les pistes sont prises dans
l'ordre de `premux_track_order` : un donneur qui perd son audio garde sa place, et
les sous-titres du Matroska recomposé restent dans l'ordre que lit
`greffes_a_porter`.

**Un titre de Blu-ray** (IE-120) garde ses chapitres et ses langues sur les chemins
DV (v0.8.9.107, CR-63) : mkvmerge reçoit sa playlist en `--chapters` (il y lit les
marques, mesuré) — `_playlist_chapitres`, deux chapitres au moins comme
`ffmetadata_chapitres` ; la passe MP4 directe reçoit le fichier FFMETADATA de
`_ecrire_chapitres`. Les langues lues dans le `.clpi` sont écrites par
`build_audio_command`, dont le `.mka` remplace l'audio de la source, et par
`build_strip_mp4`.

**Pourquoi deux chemins.** mkvmerge n'écrit que du Matroska. Jusqu'à la
v0.8.8.14, le MP4 était recomposé par ffmpeg **à partir du flux brut** de
l'étape 2. Or un flux Annex-B ne porte aucun horodatage : ffmpeg écrivait
PTS = DTS sur chaque image (« pts has no value »), ce qui donne un ordre
d'affichage faux dès qu'il y a des images B. Sur téléviseur, la lecture
démarrait sur le son seul, sans image, puis plantait. mkvmerge, lui,
reconstitue les horodatages d'un flux brut ; le MKV n'a jamais eu ce défaut
(vérifié : paquets identiques à la source, seuls les NAL 62 en moins). Le MP4
lit maintenant la source, dont il garde les horodatages, et le filtre
`dovi_rpu` de ffmpeg (7.1+) retire le RPU et l'enregistrement de configuration
DV. Un ffmpeg plus ancien fait échouer le fichier avec un message explicite
(`strip_bsf_disponible`).

**Le profil 7 reste en MKV** (`needs_mkv`) : le filtre ffmpeg ne retire que le
RPU, et seul `dovi_tool remove` enlève aussi la couche d'amélioration.

Avec `container = "auto"`, le retrait ne sort en MKV que si l'audio ou les
sous-titres l'imposent (§ 8.6) : une source WEB-DL en E-AC3 + SubRip sort en MP4.

**La décision audio s'applique ici aussi.** Ce chemin ne portait que la vidéo :
mkvmerge recopiait les pistes de la source en bloc, quoi qu'ait annoncé l'écran
— un TrueHD annoncé « → E-AC3 » sortait en TrueHD, sous son ancien titre. Ce que
chaque opération coûte n'est pas le même, et le chemin le reflète :

| Opération | Comment |
|---|---|
| Exclure une piste par langue | `--audio-tracks` sur la commande existante, aucune passe |
| Écarter des sous-titres | `--subtitle-tracks`, aucune passe |
| Transcoder (TrueHD/DTS → E-AC3) | étape 3, puis `--no-audio` sur la source |
| Retitrer une piste transcodée | `-metadata` de l'étape 3 |

L'étape 3 n'existe **que** si une piste est à transcoder : mkvmerge sait ne pas
prendre une piste, et recopier des gigaoctets pour en écarter une serait absurde.
Elle produit toutes les pistes finales — les recopies comprises, pour que leur
ordre et leurs métadonnées ne dépendent pas de deux entrées différentes. En MP4,
il n'y a jamais d'étape 3 : ffmpeg recompose déjà le fichier et transcode dans
la même passe.

Mesuré sur un film 4K de 5,7 Go (2 h 24) : **2 min 16 s** au total, sortie
bit à bit identique à la source (`framemd5`). Le même fichier réencodé en
`libx265` prendrait ~74 h et perdrait le HDR10+.

Les intermédiaires sont écrits **à côté de la source**, pas dans le temp du
système : ils pèsent le poids du film, et le disque système n'a pas 30 Go à
prêter. Ils sont supprimés que l'opération aboutisse ou non.

**Exclusions** — profil 5 (couche de base IPT-PQ, illisible sans RPU) et profil
8.4 (couche de base HLG). Ces fichiers suivent le chemin de réencodage.

**Pickers de codec.** Ni `STRIP_DV` ni `ENCODE_DV` n'appartiennent à
`ACTION_CYCLE` : ce ne sont pas des codecs proposables, mais ce que la décision
retient d'elle-même. Chacun se range là où son intention le place —
`cycle_index()` rend la position de `SKIP` pour `STRIP_DV` (ne pas réencoder)
et celle d'`ENCODE_HEVC` pour `ENCODE_DV` (réencoder en HEVC). `same_intent()`
fait que choisir cette position-là lève la surcharge plutôt que de l'imposer :
un `SKIP` sec laisserait le RPU en place sans rien dire, un `ENCODE_HEVC` sec
ferait perdre le Dolby Vision. Toute action doit avoir une position dans le
cycle — un `.index()` direct lève un `ValueError` et fait tomber l'écran.

**Prérequis** — `dovi_tool` *et* `mkvmerge`. Sans les deux,
`decision.set_strip_dv_available(False)` fait retomber la décision sur `SKIP` :
proposer une action qui échouera au lancement vaut moins que ne rien proposer.

### 7.4 Réencodage préservant le Dolby Vision — `ENCODE_DV`

Écrêter le débit d'une source Dolby Vision, ou la faire passer en HEVC, sans
perdre le DV. Le RPU vit entre les tranches d'image du flux HEVC : on le sort
avant l'encodage, on le remet après.

**Éligibilité** — `decision.peut_reencoder_en_dv(info, w, h)`, trois conditions
toutes nécessaires :

| Condition | Pourquoi |
|---|---|
| couche de base HDR10 (`can_strip_dv` : profil 7, ou 8 avec `bl_compat = 1`) | réinjecter le RPU d'un profil 5 (base IPT-PQ) ou 8.4 (base HLG) dans un flux HDR10 donne des couleurs fausses |
| `w == info.width` et `h == info.height` | le RPU est indexé image par image et décrit un cadrage ; redimensionner le rend faux |
| dovi_tool **et** mkvmerge présents | les deux outils du pipeline |

À défaut, la décision retombe sur la copie du flux — libellé « → DV (copie) ».

**Le conteneur suit la règle commune** (v0.8.9.57, IE-108) : MP4 dès que le
contenu le permet avec `container = "auto"`, MKV sinon (§ 8.6). Sur le G3, un
DV 8.1 en MP4 `hvc1` passe en lecture directe avec le Dolby Vision ; le même
en MKV plante l'appli Jellyfin, et `dvh1` ne se lance pas (IE-75). Le profil 7,
converti en 8.1 à l'étape 2, sort aussi en MP4.

**Pipeline** — `tui/screens/run.py:_encode_dv`, quatre à sept étapes :

```
1. ffmpeg -c:v copy -f hevc -  |  dovi_tool extract-rpu -   →  film.rpu
2. (profil 7) dovi_tool convert -m 2                        →  RPU en 8.1
3. ffmpeg -c:v <encodeur> -f hevc                           →  enc.hevc
4. dovi_tool inject-rpu -i enc.hevc --rpu-in film.rpu       →  dv.hevc
5. (si transcodage audio) build_audio_command               →  audio.mka
6. mkvmerge dv.hevc + pistes de la source                   →  sortie.dv-iris.mkv
                                                               (ou iris_dv.mkv)
7. (sortie MP4) dovi.build_dv_mp4_remux                     →  sortie.dv-iris.mp4
```

**L'étape 7 part du Matroska, pas du flux brut.** Depuis `dv.hevc`, ffmpeg
écrit un MP4 sans boîte `dvcC`, même avec `-strict unofficial` : le RPU est
dans le flux, mais le téléviseur ne voit plus de Dolby Vision. Depuis le MKV
de mkvmerge, qui porte l'enregistrement de configuration, il la recopie —
à condition de `-strict unofficial` (IE-109). Options : `-c copy -c:s
mov_text -tag:v hvc1 -strict unofficial -movflags +faststart`, vidéo, audio et
sous-titres seuls (une pièce jointe ne tient pas en MP4). Mesuré sur un
extrait DV 8.1 de 2 270 images (2026-10-03) : `hvc1`, `dvcC` profil 8 compat. 1,
RPU de 2 270 images, SRT passés en `mov_text`. L'intermédiaire est effacé
comme les autres.

L'étape 1 est un tuyau : `dovi_tool extract-rpu` accepte `-` en entrée, ce qui
évite une recopie du film entier pour en tirer quelques kilo-octets.
L'injection, elle, exige de vrais fichiers — elle relit son entrée une première
fois pour reconstituer l'ordre des images.

**Les étapes dovi_tool sont des processus du lot** (v0.8.9.108, CR-32, CR-61) : le
tuyau (`TuyauRpu`), `remove` et `inject-rpu` passent par `RunScreen._executer`,
publiés comme ffmpeg. `S`, `X`, la pause et la sortie les atteignent ; aucun délai
fixe ne les tue — 30 min pour `remove`, 2 h pour `inject-rpu`, 1 h pour le tuyau
pouvaient ne pas suffire sur un disque USB ou un partage, et l'étape mourait après
des dizaines de minutes de travail. Seul `convert` (quelques kilo-octets de RPU)
garde un appel bloquant court.

**La passe vidéo ne porte aucun filtre**, pas même un `scale` aux dimensions
d'origine : le nombre d'images doit correspondre au RPU, et un `-vf` ajouté
plus tard sans voir la contrainte rendrait des fichiers faux sans rien dire.
Elle sort en 10 bits (`p010le` pour NVENC, `yuv420p10le` pour libx265).
Sur une carte NVIDIA ou une puce Intel sondée en 10 bits, les images
restent sur la carte (`-hwaccel cuda|qsv -hwaccel_output_format cuda|qsv`,
sans `-pix_fmt` : la carte rend déjà du `p010le`). NVIDIA : 13,5 s contre 21
pour 60 s de 4K, flux identique ; Intel : 38 s contre 51, mêmes images, PSNR
62,5 dB (§ 12.1).

**Les métadonnées HDR10 statiques n'ont pas à être reposées.** ffmpeg recopie
primaires BT.2020, courbe PQ, master display et MaxCLL de la source vers la
sortie en SEI, y compris à travers NVENC — mesuré, pas supposé.

**Coût en disque** : deux flux Annex-B coexistent (avant et après injection),
soit environ deux fois la taille de la vidéo encodée. Ils sont écrits à côté de
la source, sur le même volume, et effacés que l'opération aboutisse ou non.

### 7.5 Paramètres x265 HDR10

```python
params = [
    "hdr10-opt=1", "repeat-headers=1",
    "colorprim=bt2020", "transfer=smpte2084",
    "colormatrix=bt2020nc", "chromaloc=2",
    "master-display=G(…)B(…)R(…)WP(…)L(…)",   # si disponible
    "max-cll=MaxCLL,MaxFALL",                  # si disponible
]
```

---

## 8. Logique métier — `core/decision.py`

### 8.1 Décision encodage vidéo

| Cas | Condition | Action |
|---|---|---|
| **CAS 1 bis** | débit vidéo **inconnu** (0 : fichier en cours d'écriture, flux sans durée) | Réencodage au débit cible, raison « Débit inconnu » (v0.8.9.113, CR-19 — l'analyse posait 9 999 999 b/s, qui restait sous une cible 4K et devenait la cible d'un codec à convertir) |
| **CAS 1 ter** | profil en `convert_h264`, source `h264` au débit connu ≥ `h264_min_kbps` (défaut 3 000), sortie HEVC (tranche ≥ 1080p) ; **testé avant le CAS 1** | Conversion HEVC à `min(cible ; max(0,70 s ; min(0,85 s ; 4 250k)))` (`cible_h264`, au kilo-bit près), résolution limitée comme au CAS 2 ; raison « H.264 4000k → HEVC 3400k (85% de la source) » (v0.9.3.5, IE-202 ; règle mesurée v0.9.3.16, IE-207 — `cible_conversion_h264`, `docs/determination-debit.fr.md` § 7). Sous le plancher, une source au-dessus de la cible + 10 % reste au CAS 1 |
| **CAS 1** | bitrate source > seuil cible + 10 % (`TOLERANCE_DEBIT_PCT`) | Réencodage HEVC (ou H264 si cible < 1080p et sortie non HDR) au bitrate cible |
| **CAS 2** | bitrate OK mais résolution trop grande | Redimensionnement HEVC ; une 4K ramenée en 1080p vise `min(cible ; max(2 000k ; 0,85 × source) ; source)` (`cible_reduction_4k`, v0.9.3.16, IE-207), les autres gardent le bitrate original |
| **CAS 3** | bitrate OK, résolution OK, **codec hors `CODECS_LISIBLES`** | Réencodage, bitrate conservé — H264 sous 1080p, HEVC au-dessus (et pour toute sortie HDR) |
| **ENCODE_DV** | un des trois cas ci-dessus, profil en `dv`, et RPU réinjectable (§ 7.4) | Réencodage au débit cible, RPU sorti puis remis |
| **STRIP_DV** | aucun des cas ci-dessus, mais RPU retirable (DV 8.1 ou 7) et profil en `hdr10` | Retrait du RPU par remux, sans réencodage (§ 7.3) |
| **REMUX** | aucun des cas ci-dessus, mais une piste audio retenue que le profil convertit, un PGS doublé par un SRT, ou un PGS ou VobSub que l'OCR convertit (`motifs_remux`, qui nomme `PGS` ou `VobSub`) | Vidéo recopiée (`-c:v copy`), audio et sous-titres selon le profil, suffixe `.remux-iris` (IE-175) |
| **SKIP** | bitrate OK, résolution OK, codec H264 ou HEVC, pistes lisibles | Aucun traitement |

**Le REMUX se décide après l'audio** (v0.9.1.22, IE-175). Le SKIP laissait
telle quelle une source dont la vidéo convenait, même avec un DTS ou un TrueHD
que Jellyfin transcode à la lecture ; forcer l'encodage recalculait l'image pour
une piste. `ajuster_remux` fait passer SKIP en REMUX quand `motifs_remux` trouve
une piste retenue en `TRANSCODE` ou un PGS de `_pgs_doubles` laissé de côté, et
l'inverse quand plus rien ne le demande. `decide()` l'appelle, et tout écran qui
change les pistes après coup (Pistes, Assistant, Aperçu `U`) le rappelle. Une
piste écartée par la langue ne déclenche rien ; un PGS seul de sa langue ne
déclenche le remux que si l'OCR le convertit (§ 8.6, IE-176). Pas de remux d'un titre de disque
Dolby Vision. Sur l'accueil, une ligne REMUX cochée part en remux :
`force_skip_to_encode` ne la force pas. `build_command` la traite comme une
vidéo recopiée (pas de `-hwaccel`, pas de `-vf`, pas de conversion de profil 5),
avec `-strict unofficial` en MP4 si la source porte du Dolby Vision. Le nom
garde ses marques vidéo, seule la marque audio est réécrite (§ 8.7). Le filtre
`L` a une entrée « Remux » (`FILTRE_REMUX`).

**Le CAS 1 tolère ±10 % autour de la cible** (v0.8.9.55). La cible est une
moyenne visée : en VBR avec 50 % de marge (§ 12.1), une sortie réussie la
dépasse de quelques pourcents. Sans tolérance, une sortie à 2 100k pour
2 000k visés repartait en CAS 1 au scan suivant, pour 5 % de gain et une
génération de perte. Seul le côté haut joue : une source sous la cible n'est
jamais réencodée pour son débit. Le SKIP d'une source dans la tolérance le dit
(« Débit dans la cible ±10 % »).

**Le CAS 3 ne regarde plus la résolution.** `CODECS_LISIBLES` — `h264` et
`hevc` — énumère ce qu'une chaîne de lecture grand public prend sans
transcodage. Tout le reste (VP9, AV1, VC-1, MPEG-2, DivX, codec inconnu) est
réencodé **quelle que soit sa résolution** : un fichier illisible chez le
destinataire ne devient pas lisible parce que son débit est raisonnable. La
règle ne se déclenchait auparavant qu'en dessous de 1080p, et un WebM VP9 en
1080p ou en 4K ressortait donc en `← SKIP`.

L'AV1 y figure comme **source à convertir**, jamais comme cible implicite : son
décodage matériel n'existe que sur les modèles récents.

**Le débit comparé est celui de la vidéo seule.** Un profil fixe un débit
vidéo cible, et c'est un débit vidéo que reçoit l'encodeur (`-b:v`) : les
deux termes de la comparaison doivent porter sur la même chose. Le débit du
conteneur inclut l'audio et les sous-titres, et l'utiliser fait basculer en
réencodage des fichiers dont la vidéo tient largement sous le seuil —
d'autant plus que les pistes sont grosses. Mesuré sur un film porteur d'un
TrueHD : 9 611 kbps de conteneur pour **5 364 kbps de vidéo**, soit 44 %
d'écart. Voir `_video_bitrate` (§ 15.1).

Le seuil bitrate est calculé sur la **résolution cible** (après `keep_4k`), pas sur la
résolution source. Les seuils de rattachement au bucket 1080p sont paramétrables via
`[decision] near_1080p_min_width / near_1080p_min_height` : une source 1920×822 tombe
en bucket 1080p bien qu'elle soit techniquement sous-1080p.

Une source est **4K** dès que son grand côté atteint 3200 px ou son petit côté
1700 px (`VideoInfo.is_4k`, les seuils du « presque 1080p » à l'échelle) : un scope
recadré en 3832×1600 n'a ni 3840 de large ni 2160 de haut, et passait pour un 1080p
gardé à sa définition. Sans `keep_4k`, il est rabattu en 1920×1080 comme toute 4K.

**Vidéo verticale** (v0.9.2.8, CR-114) — les seuils (`is_4k`, `near_1080p_*`) se
lisent sur le grand et le petit côté, et `_resolve_limits` pose le cadre dans
l'orientation de la source : 1080×1920 (téléphone, Short) reste un 1080p gardé à
sa définition, une 4K verticale se réduit en 1080×1920, une SD verticale dans
720×1280. Jugée sur la largeur et la hauteur, une 1080×1920 passait pour une 4K :
608×1080 sans `keep_4k`, la tranche 4K avec. Pour une image plus large que haute,
rien ne change. L'agrandissement par super-résolution (plus bas, `palier_cible`)
reste pensé en paysage.

**Sans flux vidéo** (v0.9.2.8, CR-129) — `scan` lève « no video stream » : le
fichier (audio seul en `.mp4`, `.ts`…) s'affiche illisible avec sa cause, au
lieu de recevoir une décision d'encodage que ffmpeg refusait (`-map 0:v:0`).

**Définition affichée** (v0.9.2.8, CR-140) — l'Aperçu et l'écran des pistes
affichent `encoder.definition_sortie` : la définition produite (pixels rendus
carrés en largeur, réduction seulement au-delà du cadre, dimensions paires), pas
`target_width` × `target_height`, qui n'est que le cadre maximal (un 720×480
s'annonçait « 1280x720 »).

**Pixels carrés** : le filtre `scale=W:H:force_original_aspect_ratio=decrease:force_divisible_by=2` est suivi de `setsar=1`. Sans lui, `scale` rattrape l'arrondi par un SAR (3832×1600 → 1920×802 en 192079:192000 ; 1918×802, étiré à 1920, en 959:960) et Jellyfin transcode une vidéo qu'il croit anamorphique. Le filtre n'est posé que si la source dépasse la cible en largeur ou en hauteur : une source qui y tient garde sa définition (1918×802 était étiré en 1920×802). Seule exception, une dimension impaire, que le 4:2:0 refuse : `scale=trunc(iw/2)*2:trunc(ih/2)*2,setsar=1` lui retire un pixel.

**Source anamorphique** (v0.8.9.113, CR-14) — un DVD (720×480 en 8:9 ou 32:27, 720×576 en 16:15 ou 64:45), la TNT SD, le HDV 1440×1080 tiennent dans la cible et gardaient leur SAR : Jellyfin les transcodait. L'analyse lit `sample_aspect_ratio` (`VideoInfo.sar`, `pixels_non_carres`, `largeur_affichee`) ; une source non carrée passe d'abord par `scale=trunc(iw*sar/2)*2:trunc(ih/2)*2,setsar=1` (en largeur, rien n'est perdu en hauteur), puis par la boîte de la cible si sa largeur affichée la dépasse. Mesuré : 720×480 en 32:27 → 852×480 en 1:1, rapport 1,775 pour 1,778.

**Source SD sans SAR** (v0.9.1.27, IE-173) — un DVD converti en AVI sans redimensionnement garde son 720×480 ou 720×576 mais perd son SAR : l'image s'affiche déformée (*The Kid* : 4:3 vu en 3:2). `core/sar.py` : `sar_douteux` retient les géométries 720/704 × 480/576 dont le SAR est absent, `N/A`, `0:1` ou `1:1` (valeur par défaut de Xvid), hors titre de disque. L'analyse (`scanner._estimer_sar`) estime alors l'hypothèse 4:3 (8:9, 16:15 ; 10:11, 12:11 en 704) ou 16:9 (32:27, 64:45 ; 40:33, 16:11) :

1. **les métadonnées** — ffprobe lit déjà le SAR du conteneur et du flux (en-tête VOL MPEG-4, bloc `vprp` AVI) ; s'il y en a un, pas de doute. *The Kid* (DivX 3) n'en a nulle part ;
2. **le format d'origine** (`format_connu`) — Wikidata, propriété P2061 : recherche `<titre> haswbstatement:P2061`, puis le titre sans ses parenthèses ; retenu le premier film dont la date (P577) est à ±1 an de celle du nom de fichier ; sans année, rien (sept films s'appellent « The Kid ») ; trois requêtes, 10 s chacune au plus, résultat gardé pour la session ; réseau absent → aucun format ;
3. **la zone d'image utile** (`mesurer_cadre`) — `cropdetect` sur les images clés de 20 s en 8 points (10 % à 90 % de la durée), ~2 s pour un film ; le cadre est le maximum de chaque dimension (une scène sombre rétrécit la zone détectée, les bandes jamais).

`estimer` calcule le format de l'image utile dans chaque hypothèse. Une hypothèse est retenue (« probable ») si elle seule tombe à 5 % au plus d'un format connu du film (raison `FORMAT_CONNU`), sinon d'un format standard de cinéma ou de télévision (1,33 à 2,76 ; raison `BANDES`), l'autre à 10 % au moins. Sinon : « indéterminée », 4:3 par défaut. Une image pleine est toujours indéterminée sans format connu : elle donne 1,33 dans une hypothèse et 1,78 dans l'autre. *The Kid* : cadre 690×468, 1,31 contre 1,75, format connu 4:3 → 4:3 probable.

Le SAR retenu va dans `VideoInfo.sar_impose` (`sar_estimation` garde l'estimation) ; `sar_effectif` le fait primer sur `sar` dans `pixels_non_carres` et `largeur_affichee`, donc dans le palier de sortie et le cadre de la super-résolution. Le chemin processeur pose `setsar=<SAR>` avant la mise en pixels carrés (sans lui, `iw*sar` vaut 0) ; une vidéo recopiée reçoit `-aspect` (mesuré : MKV et MP4, 720×480 → SAR 8:9, DAR 4:3), et un fichier sinon laissé tel quel est remuxé (`motifs_remux` : « SAR »). Mesuré sur *The Kid* : 720×480 → 640×480 en 1:1, DAR 4:3. L'analyse d'un tel fichier passe de quelques dixièmes de seconde à ~4,5 s ; l'estimation est gardée pour la session par (chemin, taille, date) (`scanner._ESTIMATIONS_SAR`), l'accueil réanalysant le dossier à chaque retour d'écran.

**Choix de la proportion** (v0.9.1.28) — tant que `sar_confirme` est faux, l'accueil ajoute « ⚠ » à la colonne Résol., et l'écran des pistes à la colonne Source de la ligne vidéo, dont la décision affiche `P 4:3 ?` juste après le codec (la fin de la ligne déborde à 160 colonnes). `P` (« Proportion »), dans l'écran des pistes et à l'étape Décision de l'assistant — absente du pied de page et sans effet hors doute —, ouvre `tui/screens/sar.py` : l'estimation et sa raison (« format d'origine du film », « bandes noires », « par défaut — rien ne tranche »), le format d'origine, l'image utile, puis les trois choix de `sar.choix` (4:3, 16:9, « laisser tel quel » = SAR imposé vide) avec leur définition de sortie et le format de l'image utile ; l'estimation y est marquée. `decision.choisir_sar` pose le SAR et `sar_confirme`, refait la décision vidéo (le cadre d'une super-résolution en dépend : 1440×1080 en 4:3, 1920×1080 en 16:9 ; un codec choisi avant est perdu), efface le nom de sortie figé et réajuste le remux (pixels carrés : plus de motif « SAR »). Le choix entre dans les réglages explicites (`Reglages.sar`, « » compris) et `appliquer_reglages` le pose avant `decide` à chaque réanalyse.

**Comparer** (v0.9.1.29) — `V` dans la fenêtre de proportion : `sar.apercu` pose la même image en 4:3 (à gauche) et en 16:9 (à droite), chacune à sa largeur affichée (`largeur_affichee`, paire), séparées par un liseré de 16 px, étiquetées « 4:3  640x480 » / « 16:9  852x480 » par `drawtext` (police `C:\Windows\Fonts\arial.ttf`). L'image vient du quart du film : `-ss` à 25 % de la durée, puis `thumbnail=150` retient la plus représentative de 150 images consécutives (écarte un noir, un fondu). ~0,4 s sur The Kid, 1508×480. Écrite dans le dossier temporaire du système (`iris_proportion_<nom>.png`, jamais à côté de la source), effacée avant chaque essai ; sans la police, ou si `drawtext` échoue, refaite sans étiquettes ; échec → `RuntimeError`, cause affichée dans la ligne d'aide de la fenêtre. Ouverte dans la visionneuse du système (`os.startfile`, `open`, `xdg-open`) par un fil de travail ; la fenêtre reste ouverte pour choisir.

**Désentrelacement** (v0.8.9.96, IE-122) : `VideoInfo.field_order` (lu au
scan) en `tt`, `bb`, `tb` ou `bt` fait `entrelace` ; `FileDecision.desentrelace`
le retient quand l'image est recalculée (encodage HEVC, H264 ou AV1, pas une
copie Dolby Vision, ni SKIP, ni retrait du RPU, ni `ENCODE_DV`). `build_command`
pose alors `FILTRE_DESENTRELACEMENT` =
`bwdif=mode=send_frame:parity=auto:deint=interlaced` **avant** `scale` : une
image par image (cadence de la source, même débit cible), et seules les images
que le flux marque entrelacées sont traitées. Arbitrage de l'utilisateur : les
**marqueurs** seulement, sans sondage `idet` — une source qui se dit
progressive n'est pas touchée, même mal marquée (mesuré : un `.ts` France 2
déclaré progressif, entrelacé par passages). Avec `-hwaccel cuda`, les images
décodées redescendent en mémoire système : bwdif (processeur) s'applique comme
`scale`. Affiché dans l'assistant et l'aperçu (« désentrelacé »). Mesuré sur le
DVD d'essai (`tt`, NVENC H.264 3 Mb/s) : `idet` image par image, 686 images
entrelacées sur 899 sans le filtre, 1 avec ; sur une scène sombre, la détection
« multi » d'`idet` en compte encore 322, artefact de l'outil (les images sont
indécises, il reporte son verdict précédent).

**Télécinéma inverse et entrelacement mesuré** (v0.9.1.30, IE-174) :
`core/entrelacement.py`. Les marqueurs ne suffisent pas : un AVI ne déclare
rien (The Kid, `field_order=unknown` — jusqu'ici jamais désentrelacé), un DVD
peut se dire progressif et porter des images entrelacées (Cure in Orange).
`a_analyser` : toute source de 576 lignes au plus à 25 ou 29,97 i/s
(± 0,05), quels que soient ses marqueurs, plus toute source qui se déclare
entrelacée (arbitrage de l'utilisateur, 2026-11-08). `scanner.
analyser_entrelacement` → `VideoInfo.entrelacement` (`Analyse` : `nature`,
`ordre`, `decime`, `peigne`, `peigne_apparie`) et `entrelacement_lu` ;
fichier absent → pas d'analyse. `analyser` : 6 passages de 10 s entre
10 % et 90 % de la durée.

**Hors du listage, gardée sur disque** (v0.9.2.2). Relevé du 2026-11-09 sur
un partage réseau : 28,7 s pour un 1080p marqué entrelacé, 3,6 à 7,4 s par
source SD, contre moins de 2 s de ffprobe ; la liste restait plus de 30 s
incomplète, ses lignes en attente non cochables. Désormais :

- `scan()` ne lance pas ffmpeg pour l'entrelacement : `analyser_entrelacement(
  info, mesurer=False)` relit seulement une analyse gardée.
  `entrelacement_en_attente(info)` : `a_analyser`, pas d'analyse, pas tentée.
- L'accueil (`BrowserScreen._load_directory`) lance une seconde passe une fois
  la liste complète, `SCAN_WORKERS` à la fois, jauge « Analyse de
  l'entrelacement… n / N » ; abandonnée si le dossier change.
- `_apres_entrelacement` : `F1`, `F2`, l'assistant, l'écran des pistes (et ses
  lancements) attendent l'analyse des fichiers concernés, dans un worker, puis
  ouvrent l'écran ; une seconde touche pendant l'attente le dit sans relancer.
  `R` (dossier entier) analyse dans son worker avant l'aperçu.
- `entrelacement.filtre(info)` analyse ce qui manque encore : tout chemin vers
  l'encodage a son analyse (l'encodeur tourne hors du fil de l'interface).
- `core/analyses.py` : `data/analyses.json` de l'installation (ignoré par git,
  hors ZIP). Clé = taille, `st_mtime_ns`, durée, dimensions — **sans le
  chemin** : un fichier renommé ou déplacé garde son analyse, un fichier
  modifié se réanalyse. Chaque entrée porte `vu` (dernier jour d'usage) ;
  au chargement, celles de plus de `EXPIRATION_JOURS` (180) sont retirées
  (fichiers effacés). Une lecture marque `vu` en mémoire ; le fichier ne se
  réécrit pour ces marques qu'une fois par jour, les suivantes partant avec la
  prochaine écriture ou à la sortie (`atexit`) — il se réécrivait une fois par
  entrée lue (v0.9.2.19, CR-145). Le verrou par fichier (`verrou_de`) est
  rendu quand le dernier fil qui l'attendait le libère. Écriture par remplacement (`.tmp` puis `os.replace`) ;
  fichier illisible → départ à vide ; installation en lecture seule → mémoire
  seule. Un échec de mesure (`None`) ne s'écrit pas : retenu pour la session
  (`_ECHECS_ENTRELACEMENT`). Un verrou par clé : deux fils qui veulent la
  même analyse la mesurent une fois.

1. `idet@brut` sur l'image brute (détection « multi ») — ~0,2 s par passage.
   Part d'images en peigne < `PEIGNE_MIN` (0,10) → `PROGRESSIF`, on s'arrête.
   Ordre des trames : TFF sauf majorité BFF.
2. Sinon, `fieldmatch=order=<ordre>:combmatch=full`, puis `idet@apparie`
   (détection « single ») et `mpdecimate,idet@uniques` — ~1 s par passage.
   Part en peigne après appariement ≤ `PEIGNE_APPARIE_MAX` (0,15) →
   `TELECINE`, sinon `ENTRELACE`. `decime` : télécinéma à 29,97 i/s dont
   chaque passage garde entre 76 % et 84 % d'images uniques (3:2 : 4 sur 5).

ffmpeg écrit deux bilans par `idet`, l'un à zéro : le plus fourni compte.
Mesuré le 2026-11-08 : The Kid 99 % → 5 %, 20 à 22,5 images uniques par
seconde selon le passage (film muet transféré à sa vitesse de projection) →
`TELECINE`, non décimé ; Cure in Orange 100 % → 51 % → `ENTRELACE` ; Cactus
Jack, Le Monde du silence 0 % → `PROGRESSIF`. Coût : ~1 s sans peignes,
~9 s avec, en local ; davantage à travers un partage (voir ci-dessus).

`entrelacement.filtre(info)`, par `FileDecision.filtre_entrelacement` (mêmes
conditions que l'ancien `desentrelace`, qui en dérive ; `telecine_inverse`
quand il commence par `fieldmatch`) :

| Analyse | Filtre |
|---|---|
| `TELECINE` | `fieldmatch=order=<ordre>:combmatch=full,` + `FILTRE_BWDIF` [+ `,decimate`] |
| `ENTRELACE`, flux non déclaré entrelacé | `bwdif=mode=send_frame:parity=<ordre>:deint=all` |
| autre, ou pas d'analyse | `FILTRE_BWDIF` si le flux se déclare entrelacé, rien sinon (IE-122) |

`fieldmatch` marque entrelacées les images qu'il n'a pas su apparier ; `bwdif`
ne reprend qu'elles (34 images sur 600 modifiées sur The Kid, `framemd5`).
Après ce `bwdif`, `idet` « multi » signale des images BFF sans peignes à
l'œil (flou de mouvement) : même artefact que ci-dessus. Arbitrage de
l'utilisateur : la cadence de la source est gardée, `decimate` (→ 23,976)
seulement pour un 3:2 régulier. Le filtre précède `setsar`/`scale` et
l'agrandissement (`_avant_agrandissement`). Affiché : « télécinéma inverse »
dans l'aperçu, et dans l'assistant avec la cadence (« conservée » ou
« ramenée à 23,976 i/s »). The Kid encodé par la commande de l'application :
640×480 en 4:3, 29,97 i/s, sans peignes (contrôlé à l'œil).
`tests/test_entrelacement.py`.

**Force SKIP → encode (browser)** : un fichier SKIP sélectionné manuellement pour le run
est forcé en `ENCODE_HEVC` (ou `ENCODE_H264` si < 1080p) au débit source, sans gonflement.

**Agrandissement par super-résolution** (règle v0.9.1.18, IE-167 ; chaîne
v0.9.1.19, IE-168 ; profil, Aperçu et nommage v0.9.1.20, IE-169). Règle de
la note `conception_upscaling_2026-11-03.md` § 2. Aucun profil livré ne
l'active : clé de profil (§ 6.1) ou `U` dans l'Aperçu (§ 14.6).

- **Activation** : clé de profil `upscale` (défaut `false`), ou choix par
  fichier, dans les deux sens : `decide_video(info, profil, agrandir=…,
  passes=…)`, `None` suivant le profil (D23, D24 ; les touches du Dry run
  viendront avec IE-169). Profil sans la clé et aucun choix : la décision
  classique, à l'identique (`_decide_video_classique`).
- **Règle** (`palier_cible`) : dimensions en pixels carrés
  (`largeur_affichee`) ; une source qui touche un bord du cadre 1920×1080
  n'est pas concernée, ni une 4K. Sinon, le **plus haut** cadre parmi
  854×480, 1280×720, 1920×1080 atteint avec un facteur `f ≤ upscale_max_factor`
  (2,7) : un DVD va en 1080p. `f < upscale_min_factor` (1,2, zone morte, qui
  ne peut jouer qu'au cadre 1080p) : définition d'origine en tranche 1080p.
  Source trop petite même pour 480p (`f > 2,7`) : définition d'origine en
  tranche 480p. Les deux facteurs se lisent dans `[decision]` de
  `config.toml`.
- **En deux passes** (`upscale_passes = 2`) : cadre 1080p quel que soit le
  facteur, plafond ignoré, zone morte gardée (D15).
- **SD seulement** (v0.9.3.16, IE-207) : une source dont le petit côté
  (`min(largeur_affichee, hauteur)`) dépasse 576 lignes
  (`SEUIL_AGRANDISSEMENT_SD`), ou le grand côté 1 024 pixels
  (`SEUIL_AGRANDISSEMENT_SD_LARGEUR`, largeur d'une PAL 16:9 anamorphique ;
  v0.9.3.20 : une 720p scope 1280×536 n'est pas une SD), reçoit la décision classique, comme sans
  agrandissement — une 720p agrandie, encodée, ne fait pas mieux que la 720p
  laissée au lecteur (`docs/determination-debit.fr.md` § 6).
- **Décision** : `ENCODE_HEVC` (H264 sous le palier 1080p), dimensions de
  sortie par `dimensions_reduites` (proportions gardées, paires), **débit du
  palier atteint** quel que soit celui de la source — en 1080p,
  `bitrate_upscale_sd_kbps` (défaut 2 500, mesuré) —, `dv_action = NONE`,
  `VideoDecision.upscale = Agrandissement(palier, facteur, passes)`.
  Libellé : `→ HEVC ↑1080p`, `→ HEVC ↑1080p ×2` en deux passes. Raison :
  « Agrandi 720x576 → 1920x1080 (super-résolution ×1.88) ».
- **Refus, sans repli sur une interpolation classique** (D10) : source HDR ou
  Dolby Vision, pas de ffmpeg à `libplacebo` (`dovi.ffmpeg_dv()`), shader
  absent, ou essai Vulkan en échec (`super_resolution.refus`). La décision
  classique s'applique et sa raison se termine par « · pas
  d'agrandissement : <cause> ». L'essai (0,1 s d'image par libplacebo et le
  shader, ~3 s) n'a lieu qu'au premier fichier à agrandir, une fois par
  session et par ffmpeg.
- **Encodage** (`build_command`) : le ffmpeg à `libplacebo` avec
  `-init_hw_device vulkan`, ni `-hwaccel` ni chaîne tout-puce
  (`filtre_tout_puce` → None). Filtre (`filtre_super_resolution`) :
  `[<entrelacement>,]setparams=<colorimétrie>,libplacebo=w:h:reset_sar=1:
  custom_shader_path=…:upscaler=ewa_lanczos:downscaler=ewa_lanczos:<BT.709>:
  format=yuv420p,setsar=1`. En deux passes : deux `libplacebo` ×2 avec le
  shader en `yuv444p16le` (depuis la largeur affichée), puis un troisième
  qui réduit au cadre (`downscaler=ewa_lanczos`). Les pixels non carrés sont
  absorbés par libplacebo : pas de `scale` en amont.
- **Colorimétrie déclarée** (`colorimetrie_source`) : matrice et primaires
  de ffprobe (`VideoInfo.color_space`, `color_primaries`) si `setparams` les
  connaît, sinon d'après la hauteur (≤ 480 : `smpte170m`, ≤ 576 :
  `bt470bg`, au-delà `bt709`) ; courbe toujours `bt709` (`bt470bg` serait
  lue comme un gamma 2,8) ; plage `pc` si déclarée ou `yuvj*`. Sortie
  BT.709, plage limitée. Sans elle, libplacebo devine l'entrée d'après la
  définition et la convertit (note § 10.2).
- **Chemin du shader** (`chemin_filtre`) : `\` → `/`, puis `\ ' :` échappés
  pour les options et `\ ' [ ] , ;` pour le graphe (`C\\:/…`).
- Tranche **480p** : `Profile.bitrate_for_height` rend `bitrate_480p_kbps`
  (défaut 1 500) sous 720 ; seule la règle d'agrandissement la demande.
- Le nom du fichier produit annonce le palier atteint et `upscaled` (§ 8.7).
- `tests/test_upscale_paliers.py` : les vecteurs du § 2.2 de la note, les
  trois fichiers d'essai, les refus, le choix par fichier.

### 8.2 Bitrates vidéo cibles par résolution

| Résolution | Valeurs disponibles |
|---|---|
| **720p** | 1500, 2000k |
| **1080p** | 2000, 2200, 2500, 3000, 3500, 5000k |
| **4K** | 3000, 3500, 5000, 8000, 12000k |

### 8.3 Actions vidéo

| Enum | Description |
|---|---|
| `ENCODE_HEVC` | Réencodage HEVC (CAS 1 ou CAS 2 sur source ≥ 1080p) |
| `ENCODE_H264` | Réencodage H264 (CAS 3, cible < 1080p, ou forçage manuel) |
| `ENCODE_AV1` | AV1 — **manuel uniquement** (très gourmand CPU/GPU RTX30+) |
| `ENCODE_DV` | Réencodage HEVC préservant le Dolby Vision — RPU extrait puis réinjecté (§ 7.4) |
| `STRIP_DV` | Retrait du RPU Dolby Vision par remux — aucune image recalculée |
| `REMUX` | Vidéo recopiée, pistes audio et sous-titres rendus lisibles par la chaîne (§ 8.1, IE-175) |
| `SKIP` | Aucun traitement |

### 8.4 Gestion Dolby Vision

| Option profil | DV Action | Comportement |
|---|---|---|
| `"hdr10"` | `DVAction.HDR10` | DV → HDR10 (suppression RPU, réencodage HEVC ; profil 5 : `libplacebo`) |
| `"dv"` | `DVAction.DV` | DV → DV (copy du flux vidéo, pas de réencodage) |
| `"sdr"` | `DVAction.SDR` | DV → SDR (tone map CPU, lent ; profil 5 : `libplacebo`) |
| Aucun DV | `DVAction.NONE` | Sans effet |

**Le profil garde la main sur le réencodage.** Le retrait du RPU seul
(`VideoAction.STRIP_DV`, § 7.3) n'est proposé que lorsque le profil ne demande
*aucun* réencodage — débit sous le seuil, résolution dans les clous, codec
standard. Dès qu'un des cas 1 à 3 s'applique, c'est l'encodage qui l'emporte :
il supprime le RPU de lui-même, et stripper d'abord réécrirait le film pour
rien. Une source 8.1 ou 7 qui n'a rien à réencoder sort donc en
`<nom>.hdr10-iris.mkv` ou `.mp4` selon le conteneur retenu (§ 7.3), toutes
pistes conservées.

**Mode HDR10 quality (`hdr10_quality = "quality"`)** — activé par
`cinema_4k_quality`. Utilise `libx265` CPU + `-x265-params` avec `master-display`
et `max-cll`, pour une sortie HDR10 aux métadonnées statiques correctes.

Ces valeurs sont lues **dans les SEI du flux, par ffprobe**
(`scanner._hdr10_metadata`), et non extraites du RPU Dolby Vision : c'est là
qu'un lecteur les cherche, et cela vaut pour toute source HDR, avec ou sans
Dolby Vision. `dovi_tool` n'est plus requis pour ce mode.

Un `max_content`/`max_average` à `0,0` signifie « non mesuré » : rien n'est
injecté plutôt que d'affirmer un pic lumineux nul. Une lecture qui échoue fait
retomber le mode sur un encodage sans métadonnées fines, jamais sur une erreur.

⚠ **Coût réel** : `libx265` mesuré à 0,78 image/s sur du 4K, soit de l'ordre de
70 heures pour un long métrage. Le mode reste réservé au 1080p en pratique.

**Profil 5 vers HDR10 ou SDR** (v0.9.1.12, `decision.conversion_p5`) — la
couche de base d'un profil 5 est en IPT-PQ, propre à Dolby. Réencodée comme du
YUV BT.2020, elle sortait verte et violette, sans balise de couleur (Smile 2,
v0.9.1.11). Elle passe désormais par le filtre `libplacebo` (Vulkan), qui
applique le RPU (`encoder.filtre_p5`) :

```
-init_hw_device vulkan … -vf libplacebo=apply_dolbyvision=1[:w=…:h=…:
  force_original_aspect_ratio=decrease:force_divisible_by=2]:
  colorspace=bt2020nc:color_primaries=bt2020:color_trc=smpte2084:range=tv:
  format=yuv420p10le,setsar=1
```

En SDR : `colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv:
format=yuv420p` (tone mapping de libplacebo, BT.2390 par défaut). Ni `-hwaccel`
ni `zscale`. Les balises de couleur suivent jusqu'au flux de sortie, NVENC
compris. Le ffmpeg est celui de `dovi.ffmpeg_dv()` : `bin/dv/`, sinon le
principal s'il a le filtre (`dovi.chercher_ffmpeg_dv`, au lancement). Sans lui,
la décision est `SKIP` avec la raison ; une action forcée à la main lève une
`ErreurAffichable` à la construction de la commande. Vulkan n'est pas sondé au
lancement (1,2 s) : son absence fait échouer l'encodage avec l'erreur de ffmpeg.

Mesuré sur Smile 2 (P5, 3840×1920) : sorties HDR10 1080p en `hevc_nvenc`
(`bt2020nc`/`smpte2084`/`bt2020`, 10 bits) et SDR (`bt709`), couleurs justes.
Les métadonnées statiques (master display, MaxCLL) ne sont pas tirées du RPU :
un profil 5 n'a pas de SEI HDR10 à recopier.

**Pipeline tone mapping SDR (hors profil 5)** — `encoder.filtre_tonemap_sdr`,
ajouté après la réduction de définition quand `dv_action` vaut SDR (DV avec
`dolby_vision = "sdr"`, ou HDR10 en H264, `h264_force_sdr`).

Sur la carte graphique depuis v0.9.3.19 (IE-208), quand `dovi.ffmpeg_dv()`
existe et que Vulkan y répond (`dovi.vulkan_ok` : une image passée par
`libplacebo`, une fois par session et par ffmpeg, ~1,5 s ; v0.9.3.20) : même ffmpeg et même `-init_hw_device vulkan` que le profil 5, sans
`-hwaccel` (`_tonemap_gpu`) ; ni pour un DV gardé, ni pour un remux.

**Pilote de l'outil** (v0.9.3.21). L'outil `libplacebo` de `bin\dv\` (un
BtbN) peut exiger un pilote NVIDIA plus récent que le ffmpeg principal. Au
lancement, s'il est distinct du principal, il est sondé sur les encodeurs que
le principal ouvre (`dovi.verifier_encodeurs_dv`, `platform.sonder_encodeurs`,
~0,3 s). Un refus est notifié une fois (« Graphics card », avec le pilote
exigé s'il est lu dans l'erreur) et retenu (`dovi.refus_pilote`) : tone mapping
SDR au processeur (`dovi.ffmpeg_dv_pret` → None), Dolby Vision profil 5 en
SKIP dès la décision et agrandissement refusé (`_refus_agrandissement`), avec
la raison — au lieu d'un échec fichier par fichier au milieu d'un lot.

```
libplacebo=[apply_dolbyvision=1:]tonemapping=bt.2390:colorspace=bt709:
  color_primaries=bt709:color_trc=bt709:range=tv:format=yuv420p
```

`apply_dolbyvision=1` pour une source DV seulement (RPU appliqué). Sans ffmpeg à
`libplacebo`, ou si l'essai Vulkan échoue, repli sur le processeur (`_SDR_TONEMAP_FILTER`) :

```
zscale=t=linear:npl=100,
format=gbrpf32le,
zscale=p=bt709,
tonemap=tonemap=hable:desat=0,
zscale=t=bt709:m=bt709:r=tv,
format=yuv420p
```

Après le tone mapping, sur les deux chemins comme après le `libplacebo` d'un
profil 5 rendu en SDR, `encoder.RETRAIT_HDR_STATIQUE` (v0.9.3.23) :

```
sidedata=mode=delete:type=MASTERING_DISPLAY_METADATA,
sidedata=mode=delete:type=CONTENT_LIGHT_LEVEL
```

ffmpeg faisait suivre l'écran de mastering et le MaxCLL de la source à
travers le tone mapping : la sortie BT.709 les portait dans le conteneur (MKV,
MP4) et dans les SEI (mesuré sur le chemin processeur, NVENC et libx265 ; non
mesuré sur `libplacebo`). Une sortie HDR10 garde les siens.

Comparé le 2026-11-29 sur une mire HDR10, une scène HDR10 4K et une scène DV
(RPU) : BT.2390 rend les tons moyens plus lumineux et plus saturés que Hable,
qui assombrit ; validé à l'œil par l'utilisateur.

### 8.5 Décision encodage audio

**`copier_pistes`** (v0.9.3.18, IE-208) court-circuite ce qui suit : hors
sélection manuelle, toute piste lisible est gardée (« toutes les pistes
gardées »), sans regroupement des paires ; `_poser_secours_aac` ne pose rien.
§ 6.1. Depuis la v0.9.3.51 (IE-229), `decide_codec_audio` ne rend en `COPY` que
l'AAC ; le reste passe par `_aac_spec` : AAC, au plus petit du débit de la source
(s'il est connu) et du forfait — 64k en mono, `audio_stereo_kbps`,
`audio_surround_kbps` jusqu'à 6 canaux, `audio_surround_7_1_kbps` au-delà. Les
canaux sont gardés et `-ac` toujours posé au-delà de la stéréo : le « 5.1(side) »
d'un AC3 ou d'un DTS sortirait sinon sans disposition déclarée. Une vidéo en SKIP
passe en REMUX dès qu'une piste est convertie (`motifs_remux`).

**Sélection des pistes :**

```
Pour chaque piste audio (sauf sélection manuelle TUI, qui fait foi) :
  0. Paire sans perte + cœur (même PID) → une seule des deux (voir ci-dessous)
  1. Index 0                     → toujours conservée (langue originale)
  2. Langue inconnue (vide, und) → conservée (v0.8.9.93)
  3. Langue dans audio_languages → conservée
  4. Sinon                       → exclue
```

**TrueHD et cœur AC-3** (v0.8.9.93, IE-119) — un Blu-ray porte la TrueHD et sa
compatibilité AC-3 dans un même flux de transport, que ffprobe montre en deux
pistes de même PID (`AudioTrack.pid`, lu dans `id`). `decision._paires_coeur`
les apparie (une piste sans perte, une qui ne l'est pas). `preserve_hd_audio =
true` : la TrueHD est gardée, le cœur exclu. Sinon : la TrueHD est exclue et le
cœur suit les règles ordinaires (recopié s'il est compatible). Si la TrueHD est
la piste 0, son cœur hérite du rôle de piste originale (`locked`, ⚑ dans
l'écran Pistes).

**Piste sans décodeur** (v0.9.2.3) — une piste dont ffprobe ignore le codec
(`codec == "unknown"`) est exclue avant toute autre règle, sélection manuelle
comprise : ffmpeg ne peut ni la décoder ni la recopier, et la garder arrêtait
l'encodage avant la première image (« Decoding requested, but no decoder
found », puis « Error opening output files: Invalid argument »). Cas relevé le
2026-11-09 : audio resté chiffré d'une release WEB (étiquette `enca`). Si
c'était la piste 0, le rôle de piste originale (`locked`) passe à la première
piste lisible · `tests/test_audio_illisible.py`.

**Transcodage par piste conservée :**

```
1. Codec lossless (TrueHD / DTS-HD MA / MLP / FLAC / PCM) ?
     preserve_hd_audio = true  → copy
     preserve_hd_audio = false → appliquer règle canal
2. Codec compatible (AAC / AC3 / EAC3) ET audio_copy_compatible = true ?
     → copy
3. Sinon → transcoder selon règle canal
```

**Piste AAC de secours — `audio_aac_fallback`** (v0.9.3.12) — le client web
de Jellyfin sous Chrome ne lit ni l'E-AC3 ni l'AC3, et Jellyfin ne bascule pas
de lui-même vers une piste lisible : il prend la piste par défaut de la langue
voulue, et la transcode. Avec la clé, chaque piste gardée dont le codec de
sortie n'est pas l'AAC reçoit un secours (`AudioDecision.secours`) : AAC
stéréo à `audio_stereo_kbps` (64k pour une source mono), `-ac 2` au-delà de la
stéréo, titre réécrit par `retitle` (« FR E-AC3 5.1 Atmos » → « FR AAC 2.0 »).

- **Ordre** : le secours précède sa piste — AAC fre, E-AC3 fre, AAC eng,
  E-AC3 eng (`sorties_audio`, que parcourent `build_command`,
  `build_audio_command` et `build_strip_mp4`). `decision.audio` garde une
  ligne par piste de la source : l'écran des pistes affiche « → aac 2.0 192k
  + → copy » sur la ligne de la piste.
- **Drapeau par défaut** : la première piste écrite seule (`drapeaux_secours`) ;
  recopiés de la source, il se dédoublait. Une piste externe marquée par
  défaut garde la priorité, comme avant. Sans secours, rien n'est posé.
- **Une langue qui a déjà une piste AAC gardée n'en reçoit pas** : une sortie
  repassée reste en SKIP au lieu d'empiler les secours.
- **Remux** : un secours est un motif de `motifs_remux` (« AAC ») ; une sortie
  dont la vidéo convient passe en REMUX. Il impose aussi la passe audio des
  chemins Dolby Vision (`audio_pass_needed`) : mkvmerge ne fabrique pas d'AAC.
- Hors périmètre : les pistes audio greffées.
- `tests/test_aac_secours.py`.

**Codec et bitrate de sortie par configuration de canaux :**

| Canaux source | Codec sortie | Paramètre bitrate |
|---|---|---|
| Mono (1.0) | AAC | 64k (fixe) |
| Stéréo (2.0) | AAC | `audio_stereo_kbps` |
| Surround 5.1 | AC3 (E-AC3 si `audio_hd_codec = "eac3"`) | `audio_surround_kbps` |
| Surround 7.1 | AC3 (E-AC3 si `audio_hd_codec = "eac3"`) | `audio_surround_7_1_kbps`, replié en 5.1 |
| TrueHD / DTS-HD MA / FLAC / PCM | copy ou règle canal | selon `preserve_hd_audio` |

**Transcodage HD au débit de la source — `audio_hd_codec`**

Le forfait par canaux convient à une piste déjà compressée ; il fait perdre
inutilement sur une source HD. `audio_hd_codec = "ac3"` ou `"eac3"` transcode
les pistes **TrueHD et DTS, toutes variantes**, au **débit présent dans la
piste**, plafonné par `CODEC_MAX_BPS` :

| Codec | Plafond appliqué | Limite de l'encodeur (mesurée) |
|---|---|---|
| `ac3` | **640 000 bps** | la même : au-delà, ramené en silence (768k demandés → 640 000) |
| `eac3` | **1 024 000 bps** | 6 144 000 bps, commande refusée au-delà |

Le plafond E-AC3 est un choix, pas une limite technique (v0.8.1.26) : un TrueHD
à 3 501k donnait un E-AC3 à 3 501k, 5,66 Go de piste sur un film de 3 h 35,
contre 1,65 Go à 1 024k, sans rien d'audible en plus. Un DTS à 768k garde donc
ses 768k, un TrueHD à 3 501k ou un DTS à 1 509k sort à 1 024k.

Le débit de la source est lu dans cet ordre : `bit_rate` du flux, puis le tag
Matroska `BPS`, puis `NUMBER_OF_BYTES ÷ DURATION`. Un flux TrueHD ou DTS-HD MA
n'annonce **jamais** de `bit_rate` — sans les tags de statistiques posés par
mkvmerge, la piste retombe sur le forfait du profil plutôt que sur une valeur
inventée.

`preserve_hd_audio` garde la priorité : copier sans perte prime sur
transcoder au débit source.

**Le forfait multicanal suit l'E-AC3** (v0.9.1.23). Sur un profil en
`audio_hd_codec = "eac3"`, le forfait 5.1 / 7.1 de `_transcode_spec` sort en
E-AC3 au lieu de l'AC3 : il sert aux pistes que la règle au débit de la source
ne prend pas (FLAC, PCM, Opus, TrueHD / DTS au débit illisible). En AC3, un
`audio_surround_7_1_kbps` de 768 était ramené à 640 kbps par l'encodeur (mesuré)
sous un libellé « 768k ». En `ac3` ou `none`, rien ne change ; la stéréo reste
en AAC. Mesuré : FLAC 7.1 → `eac3` 5.1 demandé à 768k, sorti à 767 615 b/s.

**Repli des canaux.** Les encodeurs `ac3` et `eac3` s'arrêtent au 5.1. ffmpeg
replie une source 7.1 de lui-même — vérifié, sortie identique à l'octet près
avec ou sans `-ac` — mais la commande le pose explicitement pour que ce qui
s'affiche à l'écran d'encodage corresponde à ce qui sort, et la décision
annonce « → eac3 5.1 » plutôt que de laisser croire à du 7.1 préservé.

**Titre de la piste.** Un titre de piste survit au transcodage et annonce
alors un codec absent du fichier. `AudioDecision.output_title` rend le titre
corrigé, ou `None` quand il n'y a rien à corriger ; l'encodeur le pose en
`-metadata:s:a:N title=…`. La règle : remplacer le jeton de codec, suivre la
disposition si elle change, retirer la mention `Atmos` — perdue de toute façon
— et **ne rien toucher à un titre muet sur le format** (« English »), qui n'a
jamais menti. Une piste copiée n'est jamais retitrée.

**Nom des pistes de la sortie** (v0.9.3.53, IE-230). Toute piste audio ou de
sous-titres écrite porte un nom, sauf un sous-titre ni forcé ni de langue
connue. Un nom présent est gardé, corrigé comme ci-dessus. Il se lit dans
`title`, ou dans `name` / `NAME` (`scanner._nom_piste`) : ffmpeg range le nom
d'une piste MP4 dans une boîte qu'il relit sous `name` et ne recopie pas, et de
MP4 à MP4 tous les noms se perdaient. Il est donc toujours réécrit
(`AudioDecision.nom_sortie`, `SubtitleTrack.nom_sortie`). Sans nom,
`core/noms_pistes.py` en compose un : « Français – E-AC3 5.1 » (langue, codec et
canaux **de sortie**), « Français », « Français – Forcés ». La langue est
écrite dans la langue de la piste, jamais dans celle de l'application ; un code
inconnu sort tel quel, en capitales. VFF, VFQ et VFI ne sont pas devinés. Même
règle pour les pistes greffées et sur les chemins mkvmerge
(`muxer._nommer_sans_nom`, `_nom_greffe`).

**Détection des variantes DTS.** ffprobe nomme `dts` toutes les déclinaisons et
met la famille dans `profile` : « DTS », « DTS-ES », « DTS-HD HR »,
« DTS-HD MA ». `AudioTrack.profile` est donc lu au scan — sans lui, un DTS-HD MA
passait pour un DTS ordinaire et échappait à `preserve_hd_audio`. Est sans perte
tout profil qui **commence** par « DTS-HD MA » (`_PREFIXE_DTS_SANS_PERTE`,
v0.8.9.112, CR-09) : ffmpeg écrit aussi « DTS-HD MA + DTS:X » et « DTS-HD MA +
DTS:X IMAX », et ce dernier, comparé à l'égalité, était transcodé malgré
`preserve_hd_audio`, sortie en MP4.

**FLAC et PCM sont sans perte** (v0.9.1.13) : `flac` figure dans
`_LOSSLESS_CODECS`, et tout codec qui commence par `pcm` (`pcm_s16le`,
`pcm_bluray`…, `_PREFIXE_PCM`) l'est aussi. Avant, ni sans perte ni
compatibles, ils étaient transcodés même avec `preserve_hd_audio` — un concert
FLAC 5.1 ressortait en AC3 640 kb/s. Recopiés, ils imposent le MKV ; greffés,
aussi (`_MKV_ONLY_CODECS`). `audio_hd_codec` ne les vise pas (`is_hd_audio` :
TrueHD et DTS seuls) : sans `preserve_hd_audio`, ils suivent le forfait par
canaux, et la passe audio préalable (§ encodeur) s'applique à leur transcodage.

### 8.6 Sous-titres et conteneur de sortie

Avec `copier_pistes` (v0.9.3.18), `decide_subtitles` garde toutes les pistes
portables, PGS doublés compris, et `ocr_prevu` / `ass_converti` répondent non :
rien n'est converti. Une piste audio sans perte, greffée ou non, sort en AAC :
elle n'impose pas le MKV (v0.9.3.51).

- PGS / DVD / DVB (image) → conteneur MKV, `-c:s copy` (`dvb_subtitle`
  depuis la v0.8.9.93)
- Télétexte (`dvb_teletext`) → **toujours écarté** (`SubtitleTrack.portable`) :
  ni MP4 ni MKV ne le portent. `decide_subtitles` ne le retient jamais,
  `kept_subtitles` l'écarte même coché à la main, l'écran Pistes refuse de le
  cocher (« télétexte — non transportable »)
- `subtitle_languages` garde aussi une piste **sans langue** (v0.8.9.93)
- SRT (texte) → MP4 possible, `-c:s mov_text`
- ASS / SSA → MKV : le style ne survit pas à `mov_text` ; avec `ass_to_srt`,
  converti en SRT (v0.9.3.8, IE-204) : voir plus bas
- Sélection par piste depuis `TracksScreen` (par défaut : toutes conservées)
- **PGS doublé** : sans sélection manuelle, un sous-titre image est écarté
  quand un sous-titre texte de même langue **et de même nature** est retenu
  (`decision._pgs_doubles`) : un SRT forcé double un PGS forcé, un SRT complet
  un PGS complet, jamais l'un l'autre. Jellyfin incruste un sous-titre image,
  donc transcode ; le SRT dit la même chose. Seul de sa langue et de sa
  nature, le PGS reste. Sans langue déclarée, un PGS n'est jamais dit doublé.
  Forcé = `disposition.forced` ou « forced » / « forcé » dans le titre
  (`SubtitleTrack.is_forced`).
- **PGS converti en SRT par OCR** (v0.9.1.25, IE-176), **VobSub aussi**
  (v0.9.1.26, IE-179) : voir ci-dessous.

**L'OCR des sous-titres image** (`core/ocr.py`). Un PGS ou un VobSub
(`ocr.CODECS` : `hdmv_pgs_subtitle`, `dvd_subtitle` ; pas le DVB) que la sortie garde
(`subtitles_finales`), en français ou en anglais (`OCR_LANGUES`), forcé ou non,
est remplacé par un SRT quand seconv est installé (`FileDecision.sous_titres_ocr`,
`ocr_prevu` piste par piste). Pas sur un titre de disque, ni sur `STRIP_DV` et
`ENCODE_DV`, qui écrivent la sortie sans `build_command`. Le PGS d'origine
**ne reste pas** à côté du SRT ; pas de clé de profil (arbitrages de
l'utilisateur, 2026-11-07). Le conteneur ne change pas : la sortie reste en
Matroska tant qu'elle porte un PGS, ce qui permet le repli.

- Au traitement (`RunScreen._ocr_sous_titres`, appelé par `_sous_titres_refaits`
  avec la reconstruction des WebVTT) : une lecture ffmpeg extrait chaque PGS en
  `.sup` et chaque VobSub dans un Matroska d'une piste, `.mks` avec `-f matroska`
  (`build_extraction`) — il garde la palette (CodecPrivate), et ffmpeg n'écrit
  pas de `.sub`/`.idx` —, puis seconv lit chacun, même commande :
  `--ocr-engine:nocr --ocr-db:Latin.nocr
  --fix-common-errors-rules:FixCommonOcrErrors --dictionary-folder:…`
  (`build_commande_ocr`) — la correction des erreurs d'OCR seule, pas les
  quarante règles, qui toucheraient aux temps.
- Le `.srt` entre dans `build_command` comme un sous-titre refait
  (`sous_titres_refaits`, index de la piste source) ; la commande lui rend la
  langue, le nom et les drapeaux `default` / `forced` de la piste d'origine — un
  WebVTT refait les perdait aussi.
- **Repli** : extraction en échec, seconv en échec ou `.srt` sans réplique
  (`repliques_lues`) → la piste garde son PGS, le fichier continue, et
  l'échec entre dans `FileRunStatus.avertissements`, au journal et au bilan
  du lot (« ⚠ »). `S` ou `X` pendant l'OCR arrête le fichier.
- Affichage : « → SRT (OCR) » dans l'écran Pistes et l'assistant
  (`libelle_ocr`), « OCR N » dans la colonne conteneur de l'aperçu.

Mesuré le 2026-11-07 sur les PGS français de quatre films, référence = SRT
français du même fichier, alignement par temps : nOCR + correction, 0,33 à
0,43 % de caractères faux, 90 à 92 % de sous-titres exacts, 5 à 40 s par film.
Fautes résiduelles : texte en capitales des panneaux (`I` → `l`), `Ô`, espaces.
Tesseract 5.5.3 (`fra` best) : 1 à 1,6 %, tous les italiques perdus, trente à
cinquante fois plus lent — écarté. Non mesuré : un PGS anglais (la liste de
correction anglaise est intégrée à seconv). VobSub, essayé le 2026-11-07 sur
les deux pistes françaises de *L'Égyptien* (sans référence) : 51 et 1 479
répliques, 2 et 6 s, une faute relevée (`L'ÉGYPTlEN`) ; avec ou sans
`--track-number:1`, même sortie.

**ASS/SSA convertis en SRT** (`core/ass.py`, v0.9.3.8, IE-204). Jellyfin
incruste un ASS à la lecture quand le client ne le rend pas, donc transcode
la vidéo (observé sur Firefox, raison donnée par Jellyfin : le sous-titre).
Avec `ass_to_srt = true` dans le profil (case « convertir l'ASS en SRT » du
formulaire), un ASS/SSA que la sortie garde est **remplacé** par un SRT
(`FileDecision.sous_titres_ass`, `ass_converti` piste par piste), sauf une
piste de **panneaux ou de chansons**, reconnue à son titre
(`ass.piste_de_panneaux` : *signs*, *songs*, *karaoké*, *panneaux*,
*chansons*, *typeset*, *S&S*), qui reste en ASS — convertie, elle
empilerait en bas de l'image des textes faits pour les écriteaux. Mêmes
exclusions que l'OCR : titre de disque, `STRIP_DV`, `ENCODE_DV`. Un ASS
converti motive le remux d'une vidéo laissée telle quelle (« ASS » dans
`motifs_remux`). Le conteneur ne change pas : la sortie reste en Matroska,
ce qui permet le repli. Arbitrages de l'utilisateur, 2026-11-21.

- **La conversion est faite par IRIS** (`ass.ass_vers_srt`), pas par un
  outil. Mesuré le 2026-11-21 sur un ASS d'essai : ffmpeg 8.1.3 (`-c:s srt`)
  écrit `<font size="48">` autour de chaque réplique, garde les couleurs et
  sort un dessin (`{\p1}m 0 0 l …`) comme du texte ; seconv perd l'italique
  d'un style et l'alignement haut, et laisse une réplique vide à la place du
  dessin. Gardés : texte, retours à la ligne (`\N`, `\n`), espace insécable
  (`\h`), italique et gras du style ou de la ligne (`<i>`, `<b>`), `{\an8}`
  pour une réplique en haut. Retirés : couleurs, tailles, positions, effets,
  karaoké (le texte reste), dessins (`\p1` à `\p0`), lignes `Comment`.
  Répliques triées par début.
- Au traitement (`RunScreen._ass_en_srt`, appelé par `_sous_titres_refaits`
  après l'OCR) : une lecture ffmpeg recopie chaque ASS en `.ass`
  (`ass.build_extraction`), converti en `.srt` à côté (`ass.ecrire_srt`),
  qui entre dans `build_command` comme un sous-titre refait — langue, nom et
  drapeaux de la piste d'origine.
- **Repli** : extraction en échec ou SRT sans réplique → la piste garde son
  ASS (et ses polices), avertissement au bilan. `S` ou `X` arrête le fichier.
- Polices jointes : retirées quand plus aucun ASS ne sort (§ 12.0, « Polices
  jointes »).
- Affichage : « → SRT » dans l'écran Pistes et l'assistant (`libelle_srt`),
  « ASS→SRT N » dans la colonne conteneur de l'aperçu.
- **ASS gardé derrière son SRT** (`ass_keep_original`, v0.9.3.27, IE-210,
  presets Series et Series 4K depuis la v0.9.3.36, Anime avant ; décision
  de l'utilisateur, 2026-12-04). La sortie porte, à
  la place de chaque ASS converti, son SRT **puis** l'ASS d'origine
  (`build_command`, `ass_doubles`) : le SRT prend langue, nom et drapeaux de
  la piste, l'ASS recopié garde « forced » mais perd « défaut ». Un ASS
  restant, les polices restent. Une autre piste refaite (WebVTT, OCR) n'est
  pas doublée. Affichage « → SRT + ASS ».

**La clé `container`** exprime une politique de profil, parce que le choix ne
se déduit pas du seul contenu : certains lecteurs digèrent mal le Matroska.

| Valeur | Effet |
|---|---|
| `auto` | Le contenu décide. MP4 quand tout y tient. |
| `mkv` | Toujours du Matroska, rien n'est écarté. |
| `mp4` | Un sous-titre que le MP4 ne porte pas (image, ASS/SSA stylé) est **écarté s'il est doublé** : un texte que le MP4 porte, de même langue et de même nature (forcé ou complet), dit la même chose. `sous_titres_ecartes` les liste ; l'Aperçu les nomme (`MP4  −hdmv_pgs_subtitle fre`). |

**Deux garde-fous, parce qu'une politique ne vaut pas une perte silencieuse :**

1. Si **un seul** de ces sous-titres n'est pas doublé, c'est le conteneur qui
   cède et rien n'est écarté — mieux vaut un MKV qu'un sous-titre perdu
   (v0.9.2.10, CR-119). Jusque-là, tout était écarté dès qu'il restait un
   texte, quelle que soit sa langue : un ASS français disparaissait derrière un
   SRT anglais, et l'Aperçu ne disait que « −1 st ».
2. Une piste audio sans perte **conservée** ramène toujours au MKV. On écarte
   un sous-titre doublé par un SubRip ; on n'échange pas contre un format une
   piste que l'utilisateur a demandé de garder.

`subtitles_finales` donne ce qui atterrit réellement : l'encodeur mappe cette
liste au lieu de `0:s?`, et le dry-run nomme les pistes écartées (codec et
langue) en style « modifié ».

**`mov_text` vers Matroska** (v0.9.2.10, CR-117) — le muxeur Matroska de ffmpeg
refuse un `mov_text` recopié (« Subtitle codec mov_text is not supported »,
mesuré en 6.1.1 et 8.1.2). En sortie `.mkv`, `build_command` pose
`-c:s:N srt` sur chaque piste `mov_text` de la source et sur chaque greffe
« Timed Text » (nom mkvmerge), les autres restant en `-c:s copy`
(`encoder._est_mov_text`). mkvmerge convertit seul : le mux et le mux
préalable n'ont rien à faire.

**Retrait de Dolby Vision en MP4.** mkvmerge ne sait écrire que du Matroska :
quand la décision demande du MP4, ffmpeg produit le fichier en une passe depuis
la source, avec `dovi.build_strip_mp4()` (§ 7.3). Il ne lit plus le flux brut
sans horodatage, et le correctif de cadence (`-r`) et de DTS négatifs
(`-avoid_negative_ts`) que ce flux exigeait n'a plus d'objet.

**Le HEVC en MP4 est étiqueté `hvc1`.** ffmpeg écrit `hev1` par défaut
(paramètres de décodage répétés dans le flux) ; les lecteurs Apple exigent
`hvc1` (paramètres dans l'en-tête). `build_command` ajoute `-tag:v hvc1` à
toute sortie MP4 dont la vidéo est du HEVC — encodeur `hevc_*` ou `libx265`,
ou copie d'une source HEVC (`_sortie_hevc`) — et `build_strip_mp4` toujours.
Le LG G3 lit les deux étiquettes en lecture directe *(observé, IE-74)*.

**Une source HEVC sans paramètres dans son en-tête** (`hvcC` ou CodecPrivate
réduit à ses 23 octets fixes, VPS/SPS/PPS dans le flux seulement — des WEB-DL
issus de `hev1`) : `scanner` la marque `parametres_hors_entete`. Recopiée en MP4
sous `-tag:v hvc1`, ffmpeg en écrivait une `hvcC` **vide**, code de retour nul,
fichier illisible partout, ffprobe compris (IE-205, mesuré ffmpeg 8.1.2). Sur
une telle copie, `build_command` ajoute `-bsf:v hevc_mp4toannexb` : depuis le
flux Annex B, ffmpeg reconstruit une `hvcC` complète. `build_strip_mp4` (retrait
DV vers MP4) n'en a pas besoin : son filtre `dovi_rpu=strip=1` réécrit déjà
l'en-tête depuis les paramètres du flux *(mesuré ; sans le filtre, la même copie
sort illisible — `tests/test_hvcc_sans_parametres.py` le garde)*. Les sorties déjà écrites
se réparent avec `outils/reparer_hvcc.py` (la `hvcC` refaite depuis les
paramètres du premier échantillon, insérée, offsets recalés, sortie contrôlée).

**Conteneur de sortie** — `output_container` suit les pistes réellement conservées :
écarter les sous-titres image libère le MP4 ; `mov_text` n'est jamais proposé en
Matroska. Une piste externe n'impose le `.mkv` que si son codec l'exige
(`_needs_mkv_codec` : ASS, PGS…) : un `.srt` greffé sur un encodage tient en MP4.
Un **mux** (SKIP + pistes externes) s'écrit toujours en `.mux-iris.mkv`, le seul
format de mkvmerge : `output_path` rend ce nom, celui de
`muxer.mux_output_path` (v0.8.9.97, CR-15).

**Le flux `bin_data` d'un MP4 est sa piste de chapitres.** `ffprobe` rapporte,
sur une sortie MP4 issue d'une source chapitrée, un flux de plus que ceux
demandés : `bin_data`, `codec_tag_string=text`, `handler_name=SubtitleHandler`,
une trame par chapitre. Ce n'est pas une piste parasite — le MP4 ne sait porter
les chapitres que sous la forme d'une piste texte QuickTime, et c'est ainsi que
les lecteurs les retrouvent. Vérifié : `-map_chapters -1` le fait disparaître,
et les chapitres avec lui. Le Matroska, qui a un conteneur de chapitres propre,
n'affiche rien de tel.

**Un long silence dans un sous-titre texte en MP4** (v0.8.9.62,
`core/sous_titres.py`). Le muxeur MP4 de ffmpeg (8.1.2, 8.1.3) écrase les temps
d'une piste `mov_text` après un silence de plus de 2³¹ µs (2 147,48 s), avant
la première réplique ou entre deux : la suivante et toutes les autres se collent
au début, code retour nul. Une piste forcée y tombe presque toujours. Avant une
sortie MP4 qui garde du texte (`pistes_a_porter`), RunScreen extrait ces pistes
en SRT, une lecture de la source (`_porter_sous_titres`). Si l'une a un silence
de plus de `SEUIL_S` (1 800 s), une réplique `BOUCHE_TROU` (espace insécable,
1 ms ; une espace simple est retirée par le décodeur) coupe chaque tranche, et
toutes vont dans un Matroska porteur (`build_porteur`, langue, titre et
drapeaux reportés ; ffmpeg et non mkvmerge, le MKV n'ayant pas le défaut).
`build_command`, `build_strip_mp4` et `build_dv_mp4_remux` y lisent alors les
sous-titres à la place de la source. Sans long silence, pas de porteur.

**WebVTT que ffmpeg ne lit pas** (v0.9.1.10). mkvmerge range un WebVTT sous
le code Matroska `S_TEXT/WEBVTT`, inconnu de ffmpeg 8.1 (8.1.2 et 8.1.3) : la
piste sort en `codec_name=unknown`, et toute commande qui la lit échoue
(« no decoder found for: none » en conversion, « Subtitle codec none is not
supported » en copie). Le scan la reconnaît à son en-tête `WEBVTT`
(`extradata`, un appel ffprobe pour les seules pistes `unknown`,
`_reconnaitre_webvtt_brut`) : `codec="webvtt"`, `SubtitleTrack.brut`.
`ecrire_srt_webvtt_brut` en refait le SRT depuis les paquets que ffprobe lit
(`-show_data` : texte, début, durée ; balises WebVTT retirées sauf `<i>`,
`<b>`, `<u>`, entités décodées) — 5 s et 3663 répliques pour 9,5 Go sur
disque local. En MP4, `build_extraction` laisse ces pistes à part et le
porteur est **toujours** construit dès qu'il y en a une. En MKV,
`pistes_brutes_mkv` les liste, `RunScreen._refaire_webvtt` écrit leurs `.srt`
et `build_command(sous_titres_refaits=)` les mappe à la place de la source
(sortie `subrip`). Les chemins mkvmerge (Dolby Vision vers MKV, mux) recopient
la piste telle quelle.

**Les sous-titres greffés y passent aussi** (v0.8.9.104, CR-34) : un `.srt` forcé
trouvé sur OpenSubtitles, première réplique à 36 min, sortait avec ses répliques à
0 s et 2 s. `greffes_a_porter` les liste dans l'ordre de sortie — greffes directes
(donneur, index traduit, jeu de caractères, décalage) ou celles d'un mux préalable
(lues dans l'intermédiaire, à la suite des sous-titres de la source) ;
`build_extraction_greffe` les extrait une à une, décalage appliqué comme à
l'encodage (`-itsoffset`, `-ss` pour un négatif). Avec un porteur, `build_command`
les mappe depuis lui, jamais depuis leur donneur. Une greffe **étirée** n'est jamais
extraite de son donneur — ffmpeg n'y appliquerait que le décalage, une dérive de 4 %
— : le chemin principal l'a déjà absorbée par un mux préalable, et
`greffes_a_porter` refuse celle qui arriverait autrement. Le réencodage DV vers MP4
lit ses greffes dans le Matroska que mkvmerge vient de recomposer
(`greffes_a_porter(dec, recompose=mkv)`), à la suite des sous-titres gardés de la
source : décalage et étirement y sont déjà appliqués. Le retrait DV vers MP4 qui
porte des greffes recompose lui aussi un Matroska et les y lit (v0.8.9.107, CR-55,
§ 7.3) ; sans greffe, sa passe unique ne lit que la source.

### 8.7 Nommage des sorties

Depuis la v0.8.8.11, le nom suit l'usage des noms de release : les marques
sont séparées par des **points**, et toute sortie finit par **`-iris`**
(`.IRIS` jusqu'à la v0.8.9.43), précédée de la caractéristique qui dit ce que
le traitement a fait. Le tiret détache la marque comme le groupe d'une
release, dont elle prend la place (voir plus bas).

| Opération | Sortie |
|---|---|
| Réencodage HEVC | `nom.hevc-iris.mp4` / `.mkv` |
| Réencodage H264 | `nom.h264-iris.mp4` / `.mkv` |
| Réencodage AV1 | `nom.av1-iris.mp4` / `.mkv` |
| Dolby Vision conservé (copie ou RPU réinjecté) | `nom.dv-iris.mkv` |
| Retrait du RPU (remux HDR10) | `nom.hdr10-iris.mkv` |
| Greffe de pistes (mkvmerge) | `nom.mux-iris.mkv` |
| Jonction de parties (§ 9bis) | `nom.join-iris.mkv` |
| Extrait de contrôle (dossier temporaire d'IRIS) | `nom_[extrait].mkv` |

**Dossier temporaire d'IRIS** (`core/temporaire.py`, v0.9.3.49, IE-227) : un
`iris_encode_…` par processus, créé au premier besoin et effacé à la sortie. Il reçoit
l'extrait de contrôle, la comparaison des passes, l'image de proportion et la piste
extraite pour le recalage : deux IRIS ouverts sur des sources de même nom ne
partagent plus un fichier.

**Agrandissement** (`scanner.stem_agrandi`, D21) : la marque de définition
de la source (`720p`, `576p`, `576i`, `540p`, `480p`, `480i`, `360p`,
`240p`) devient celle du palier atteint suivie de `upscaled` —
`Film.720p.BluRay` → `Film.1080p.upscaled.BluRay.hevc-iris.mp4`. Sans marque
de définition, elle s'ajoute à la fin du nom ; un nom à espaces et sans point
garde ses espaces (`Cactus Jack 1080p upscaled`) ; une marque `upscaled` de la
source ne se répète pas.

`SUFFIX_BY_ACTION` porte les suffixes d'encodage, `MUX_SUFFIX` et
`JOIN_SUFFIX` les deux autres ; tous dérivent de `scanner.MARQUE_IRIS`. Depuis
la v0.8.8.14, la caractéristique ajoutée s'écrit **en minuscules**, et
depuis la v0.8.9.44 la marque aussi. Les marques de la source gardent leur
casse : un `DV` réécrit en `HDR10` reste une marque de release, pas un
suffixe. La casse de `-iris` compte : c'est ce qui distingue une sortie d'un
titre qui finirait par `-Iris`. Celle de `mux` / `join` ne compte pas, pour
que les sorties écrites en capitales avant la v0.8.8.14 restent des entrées.

**L'ancienne marque `.IRIS` n'est plus reconnue** (choix de l'utilisateur,
v0.8.9.44) : une sortie qui la porte redevient une source ordinaire, et un
réencodage la garde dans le nom comme n'importe quel mot —
`Film.1080p.hevc.IRIS` sort `Film.1080p.IRIS.hevc-iris`.

**Le groupe de la release part.** Le dernier terme d'un nom, détaché par un
tiret (`Film.1080p.x265-GROUPE`, `Film 1080p - GROUPE`), signe la source et
non le fichier produit : `scanner.stem_sans_groupe()` le retire avant toute
autre réécriture, juste après la marque `-iris` d'une sortie réencodée — sans
quoi `-iris` passerait pour un groupe. Trois gardes : le terme est un mot
seul (sans espace, point ni crochet) ; il n'est ni une marque ni un morceau
de marque (`Film.1080p-x265`, `Film.DTS-HD`, `Film.WEB-DL` le gardent) ; le
reste du nom porte au moins une marque de `scanner.JETONS_RELEASE`
(définition, codec, HDR, audio, langue, source) — sans elle, `Titre-Film` ou
`Titre - Sous-titre` sont des titres. Le retrait vaut pour les trois
sorties : encodage (`FileDecision.output_path`), greffe
(`muxer.mux_output_path`) et jonction (`joiner.join_output_path`).

**Une caractéristique que le nom annonce déjà n'est pas répétée**
(`decision.suffixe_sans_redite()`) : `Film.2160p.DV` dont le Dolby Vision est
conservé sort `Film.2160p.DV-iris`, pas `…DV.dv-iris` ; ramené en HDR10, son
`DV` devient `HDR10` (voir plus bas) et le suffixe se réduit à `-iris`. Un nom
muet la reçoit : `Film.2160p` → `Film.2160p.hdr10-iris`. `HDR10+` vaut
annonce du HDR10. La caractéristique reste quand la retirer ferait passer une
sortie d'encodage pour un collage ou une greffe (`Film.DV.join` → `.dv-iris`).

**La marque se remplace, elle ne s'empile pas.** Réencoder un
`Film.av1-iris.mkv` en HEVC donne `Film.hevc-iris.mkv`, pas
`Film.av1-iris.hevc-iris.mkv`. `scanner.stem_sans_suffixe_produit()` retire la
marque `-iris` finale (et son compteur de collision) ; la caractéristique qui
la précède est une marque comme une autre, que les réécritures ci-dessous
effacent si elle est devenue fausse — `AV1` part avec les marques de codec.
`mux` et `join` restent : ils disent d'où vient le fichier
(`Film.join-iris` → `Film.join.hevc-iris`).

Les noms de l'ancien schéma (`_[hevc]`, `_[av1]`…) ne sont plus reconnus comme
sorties : ils redeviennent des sources. Leur `[hevc]` reste une marque de
codec, qu'un réencodage efface comme un `x265`.

**La marque de résolution suit la définition de sortie.** Un `Film.2160p.mkv`
rabattu en 1080p sortait `Film.2160p.hevc-iris.mkv` : le nom promettait une
définition que le fichier n'a plus, et deux fichiers de définitions
différentes se lisaient pareil dans une médiathèque.
`scanner.stem_resolution_ramenee()` remplace la marque de la source par celle
de la sortie — `2160p`, `4K`, `4KLight` (avec ou sans séparateur), `UHD` →
`1080p` — prise comme mot entier : le `4K` de `H4K` et le `2160` de
`3840x2160` ne sont pas des marques de release. Rien n'est ajouté à un nom
qui n'en porte pas, et un nom qui en porte deux à la suite n'en garde qu'une
(`2160p.UHD.BluRay` → `1080p.BluRay`).

La substitution ne joue que sur le **nom du fichier produit**, et seulement
quand la définition baisse vraiment : `keep_4k` la laisse tranquille, et une
vidéo recopiée (DV conservé, § 6) sort à la définition d'origine quoi
qu'annoncent `target_width/height` — annoncer 1080p là serait exactement le
mensonge que ce renommage supprime. La source n'est jamais renommée.

**La marque de codec s'efface derrière le suffixe.** Même raison, autre
promesse du nom : un `Film.1080p.x264` réencodé en HEVC sortait
`Film.1080p.x264.hevc-iris`, deux codecs annoncés dont un faux.
`scanner.stem_sans_marque_codec()` retire du nom écrit les marques `x264`,
`x265`, `H264`, `H265` (avec ou sans point), `HEVC`, `AV1` et `VP9` — prises
comme mot entier, avec leur paire de crochets ou de parenthèses s'ils en ont
une, la ponctuation du nom se recollant derrière (`Film.1080p.x265-GROUP` →
`Film.1080p-GROUP`). Une marque qui tombe juste part aussi : à côté de
`.hevc-iris`, un `x265` répète la même chose deux fois.

Le retrait ne joue que pour les actions de `ACTIONS_CODEC_NOMME` —
`ENCODE_HEVC`, `ENCODE_H264`, `ENCODE_AV1` — et hors vidéo recopiée : un
remux HDR10 (`.hdr10-iris`, aucun réencodage) et une vidéo copiée pour conserver
le Dolby Vision (`.dv-iris`) sortent dans le codec de la source, que le suffixe
ne nomme pas. Un nom fait des seules marques est rendu tel quel.

**La marque HDR suit le sort du Dolby Vision.** `dv_action` décide seul :
ramené en HDR10, `DV`, `DoVi`, `Dolby Vision`, `HDR` et `HDR10` deviennent
`HDR10`, seule la première étant réécrite et les suivantes retirées
(`Film.DV.HDR10` → `Film.HDR10`, `Film 4K DV 2160p` → `Film 1080p DV`) ; ramené en SDR, elles partent toutes,
`HDR10+` compris, et rien ne les remplace — une sortie SDR ne s'annonce pas.
La profondeur (`10bit`, `10bits`, `10 bits`) part aussi quand le fichier
ressort en 8 bits (le tone mapping finit sur `format=yuv420p`), mais reste
quand une sortie HEVC est réencodée en main10, c'est-à-dire par `hevc_nvenc`
ouvert en 10 bits au sondage (§ 12, IE-201). L'application le déclare à la
décision après le sondage (`decision.set_hevc_sdr_10_bits`, valeur tirée de
`encoder.hevc_sdr_en_10_bits`, la règle même qui choisit le format) ; sans
sondage, la profondeur part (v0.9.3.7). En sortie HDR10 la profondeur reste
vraie (`yuv420p10le`) et n'est pas touchée.
`HDR10+` survit au passage en HDR10 : le retrait du RPU le laisse intact, et
l'écraser effacerait une métadonnée présente. Ses graphies `HDR10Plus` et
`HDR10P` valent `HDR10+` partout (`decision.JETONS_HDR_PLUS`). DV conservé (§ 6) : rien ne
bouge.

**La marque audio dit le format écrit.** La famille de la piste transcodée —
`TrueHD`, `True-HD`, `MLP`, `DTS-HD MA`, `DTS-X`, `DTS`, `FLAC`, `LPCM`,
`DD+`… (`JETONS_AUDIO`, mêmes jetons que les titres de pistes, § 8.5) —
devient l'étiquette du codec de sortie, `E-AC3` ou `AC3`. Suivent ce que la
conversion emporte : la disposition si elle se replie (`7.1` → `5.1`) et la
mention `Atmos`, les objets sonores ne survivant pas à une conversion vers
AC3 ou E-AC3. Une famille qu'une autre piste conserve n'est pas touchée — un
AC3 recopié à côté d'un TrueHD transcodé garde sa marque. Une piste **écartée**
dont plus aucune piste gardée ne porte la famille la cède au format de la première
piste gardée (v0.8.9.112, CR-18) : une TrueHD Atmos écartée au profit de son cœur
AC-3 laissait `TrueHD.7.1.Atmos` sur un fichier en AC-3 5.1.

**Marque collée à sa disposition** (v0.8.9.112, CR-10) — `DTS5.1`, `TrueHD7.1`,
`DDP5.1` : une marque suivie sans séparateur d'une disposition (`[1-9].[0-9]`)
reste une marque. Remplacée, elle reçoit un point (`TrueHD7.1` → `E-AC3.7.1`, puis
`E-AC3.5.1` si la disposition se replie) ; retirée, elle laisse son séparateur
(`Film.DTS5.1` → `Film.5.1`).

**SKIP est écarté d'un bloc.** La seule sortie qu'il produit est une greffe
de pistes (`.mux-iris`, § 10.4), que mkvmerge recopie sans rien convertir : le
fichier y garde jusqu'à son RPU quand `dovi_tool` manque et que la décision
retombe sur SKIP en gardant son `dv_action`.

Les quatre réécritures se composent dans `FileDecision._stem_a_jour()` :
`Film.2160p.DV.HDR10.x265.TrueHD.7.1-GROUP` ressort
`Film.1080p.HDR10.E-AC3.5.1.hevc-iris`. Elles s'appuient sur une seule
machinerie dans le scanner — `stem_marques_retirees()` et
`stem_marques_remplacees()` — qui porte les précautions une fois pour
toutes : jeton le plus long d'abord (sans quoi `DTS` l'emporterait sur
`DTS-HD MA` en laissant un `.MA` orphelin), séparateurs interchangeables
(`DTS-HD.MA`, `DTS-HD-MA`, `DTS HD MA`), mot entier, `HDR10+` qui ne perd pas
son `HDR10`, paire de crochets emportée avec la marque, et nom qui ne finit
jamais sur un séparateur nu.

**Deux collisions, une numérotation.** Remplacer fait apparaître ce que
l'empilement masquait : la cible peut être la source elle-même
(`Film.hevc-iris.mkv` réencodé en HEVC — le geste courant, rebaisser un débit), ou
un fichier déjà présent (`Film.av1-iris.mkv` réencodé en HEVC quand un
`Film.hevc-iris.mkv` existe). Dans les deux cas, `decision.resoudre_sorties()`
numérote : `Film.hevc-iris(2).mkv`. Rien n'est écrasé, rien n'est refusé. Le
compteur (IE-232 : un provisoire tenu par un autre processus compte comme un nom
pris) repart avec la marque au passage suivant — `Film.hevc-iris(2)` réencodé
redonne `Film.hevc-iris`, sans quoi l'empilement reviendrait par cette porte.

**Le nom est figé une fois.** `resoudre_sorties()` est appelé à la construction
de `RunScreen` — dernier moment avant l'écriture — et pose `output_override` sur
chaque décision du lot ; les collisions internes au lot se résolvent dans la
même passe. L'appel est idempotent. `FileDecision.output_path` ne consulte
jamais le disque de lui-même : l'écran d'encodage le relit *après* coup pour
vérifier la sortie et pour effacer un fichier partiel après un abandon, et une
valeur qui deviendrait `(3)` une fois `(2)` écrit ferait effacer un fichier
étranger. L'assistant, qui annonce le nom de sortie à trois étapes, appelle la
même fonction pour ne pas annoncer autre chose que ce qui sera écrit.

Le garde-fou « chemin de sortie identique à la source » (§ 12.4) reste en place :
la numérotation le rend inatteignable sur ce chemin, il couvre toujours le cas
d'un suffixe vide avec conteneur identique.

### 8.8 Titre global de la sortie (v0.9.3.3, IE-198)

ffmpeg et mkvmerge recopient par défaut le titre global de la source. Celui
d'une release la décrit, elle — une sortie 1080p HDR10 annonçait « … 2160p
10bit DOLBY VISION HDR10+ BluRay … x265-QTZ ». Les quatre commandes qui
écrivent une sortie finale le vident donc : `-metadata title=` dans
`encoder.build_command`, `dovi.build_strip_mp4` et `dovi.build_dv_mp4_remux`,
`--title ""` dans `muxer.build_strip_command`. Sans titre, le lecteur affiche
le nom du fichier, qui reste juste même renommé. Le mux sans réencodage
(`build_mux_command`) ne touche pas au titre : il ne change rien à la vidéo.

Les titres et langues des pistes restent. En MP4, ffmpeg écrit le titre
d'une piste dans une boîte `name` de son `udta`, et ffmpeg 8.1.2 avertit en
la relisant (« UDTA parsing failed retrying raw ») avant de la relire en
entier : l'avertissement est sans effet (mesuré le 2026-11-14).

---

## 9. Pistes externes — `core/muxer.py`

Greffer une piste audio ou un sous-titre venu d'un autre fichier dans le fichier
courant, **sans réencoder la vidéo**, chaque piste portant son propre décalage.

### 9.1 Décisions structurantes

| Sujet | Décision | Conséquence |
|---|---|---|
| **Portée** | Un fichier à la fois | Pas de batch. L'état vit dans le `FileDecision` en mémoire, de l'écran de recalage au mux. |
| **Exécution** | Opération immédiate depuis l'écran des pistes | Chemin distinct de la file d'encodage, progression propre. |
| **Multiplicité** | N pistes externes, audio et sous-titres mélangés | Chaque piste porte son décalage, réglé indépendamment. |
| **Conteneur** | Sortie MKV obligatoire | Le MP4 ne porte ni ASS ni la plupart des audio HD. |
| **Hors périmètre** | Montages divergents (version longue, censure) | Un décalage unique ne peut pas les recaler. |

### 9.2 Modèle de données

```python
class TrackKind(Enum):
    AUDIO    = auto()
    SUBTITLE = auto()

class SyncOrigin(Enum):
    NONE     = auto()   # pas encore recalé
    MEASURED = auto()   # corrélation automatique
    MANUAL   = auto()   # ajusté à la main
    COPIED   = auto()   # repris d'une autre piste externe

@dataclass
class ExternalTrack:
    source_path:  Path                   # .mkv, .ac3, .srt, .ass…
    source_tid:   int                    # ID mkvmerge DANS ce fichier
    kind:         TrackKind
    codec:        str                    # affichage seulement
    language:     str                    # obligatoire — sinon « und »
    track_name:   str  = ""              # « VF », « Forcés »…
    delay_ms:     int  = 0
    stretch:      tuple[int, int] | None = None   # (24000, 25025)
    is_default:   bool = False
    is_forced:    bool = False
    sync_origin:  SyncOrigin = SyncOrigin.NONE
    copied_from:  int | None = None      # index dans external_tracks
```

`FileDecision` porte `external_tracks: list[ExternalTrack]`. Une greffe n'impose
le `.mkv` que si son codec ne tient pas en MP4 (ASS, sous-titre image) ; une piste
audio sans perte greffée ne l'impose qu'avec `preserve_hd_audio`, seul cas où elle
est recopiée (v0.8.9.103, § 12.0).

### 9.3 API du module

| Fonction | Rôle |
|---|---|
| `identify(path)` | Pistes du fichier via `mkvmerge -J` → `list[IdentifiedTrack]`. Mémorisé par (chemin, taille, date) : traduire vingt index ne relançait pas vingt processus |
| `ffmpeg_stream_index(path, tid, kind)` | Traduit un TID mkvmerge en index ffprobe ; `mkvmerge_tid` fait l'inverse. Une piste que mkvmerge ne retrouve pas lève `ErreurAffichable` : deviner 0 greffait une autre piste sous le nom de celle choisie (CR-27) |
| `guess_language(path)` | Déduit une langue du nom de fichier (`film.VF.mka`). Le dernier fragment peut être tout marqueur connu ou un code ISO 639-2 de la table OpenSubtitles (`CODES_ISO`) ; plus à gauche, seuls les marqueurs qui ne sont pas des mots de titre (`FRENCH`, `VFF`, `eng`…) — jamais `de`, `it`, `en`, `es` (CR-26). « VO » ne désigne aucune langue |
| `noms_proposes(langue)` | Noms que le champ Nom du recalage propose, selon la langue **de la piste** : `fre` → VF, VFF, VFQ, VOSTFR, Forcés, Commentaires, SDH ; `eng` → English, Forced, Commentary, SDH ; autre → Forced, SDH. Écrits dans le fichier, ce sont des données : ils ne suivent jamais la langue de l'interface (v0.8.9.70) |
| `build_mux_command(…)` | Arguments mkvmerge complets |
| `build_sample_command(…)` | Extrait de contrôle muxé |
| `sample_windows(duration, has_stretch, …)` | Fenêtres à découper (deux si étirement). La première réplique d'un sous-titre greffé n'y entre que s'il est un fichier texte (`.srt`, `.ass`, `.ssa`, `.vtt`) : un donneur `.mkv` était lu en entier en mémoire pour l'y chercher (v0.9.2.9, CR-116) |
| `parse_progress(line)` / `parse_error(line)` | Lecture du protocole `--gui-mode` |
| `MuxProcess` | Exécution, progression, erreurs, arrêt |

### 9.4 Commande type

```bash
mkvmerge --gui-mode -o sortie.mkv \
  cible.mkv \
  --sync 0:-2450,24000/25025 --language 0:fre --track-name 0:VF \
  --default-track-flag 0:1 donneur.mka \
  --sync 0:850 --language 0:fre --track-name 0:Francais subs.srt
```

`--gui-mode` n'apparaît pas dans `--help` mais fonctionne : il émet sur stdout
`#GUI#progress N%` et `#GUI#error <message>`. C'est la sortie parsée par le runner.

### 9.5 Pièges traités

Chacun produit un résultat faux **sans erreur visible** — d'où leur coût.

| # | Piège | Traitement |
|---|---|---|
| 1 | **Deux numérotations incompatibles.** `AudioTrack.index` (ffprobe) compte par type ; mkvmerge utilise un ID global. Une piste audio unique est `id=1` chez mkvmerge, `index=0` chez ffprobe. | Tout donneur est identifié par `mkvmerge -J`. Les deux numérotations ne se croisent jamais ; `ffmpeg_stream_index()` fait la traduction explicite. |
| 2 | **Extrait découpé en copie de flux.** Avec `-c copy`, chaque fichier se cale sur son keyframe le plus proche, ce qui **modifie le décalage relatif** et invalide le test. | L'audio de l'extrait est réencodé (60 s, instantané). |
| 3 | **Donneur embarqué en entier** sans `--no-video --no-subtitles`. | Options systématiques dans `build_mux_command()`. |
| 4 | **Premier sous-titre `default` d'office.** mkvmerge le pose sans qu'on le demande : les sous-titres s'affichent chez l'utilisateur. | `--default-track-flag TID:0` émis explicitement quand `is_default` est faux. |
| 4 bis | **Deux pistes par défaut.** Une greffée marquée « par défaut » laissait le drapeau des pistes de la source de même type ; le lecteur prend la première, le choix restait sans effet (CR-25). | `types_par_defaut()` : les pistes de ce type venues de la source reçoivent `--default-track-flag TID:0` (ids par `identify`), sur l'audio produite à part quand c'est elle qui fournit l'audio. Même règle côté ffmpeg (§ 12.0). |
| 4 ter | **Jeu de caractères d'un `.srt`.** Sans BOM, mkvmerge suit celui du système : juste sous un Windows français (mesuré), un `.srt` en cp1252 tronqué à la première lettre accentuée sous Linux (CR-50). | `--sub-charset TID:<jeu>` toujours posé pour un sous-titre texte, jeu lu par `sous_titres.encodage_texte()` (UTF-8, sinon CP1252, sinon ISO-8859-1). |
| 5 | **Une seule piste audio à la fois dans mpv.** `audio-delay` et `sub-delay` sont distincts : un audio + un sous-titre se calibrent ensemble, deux audio demandent deux passes. | L'écran le dit au lieu de laisser croire à un réglage simultané. |
| 6 | **Métadonnées absentes des fichiers externes.** Un `.srt` n'a aucune langue → « und » dans tous les lecteurs. | Champs saisis dans l'écran, jamais déduits silencieusement ; `guess_language()` ne fait que pré-remplir. |
| 7 | **mkvmerge réécrit le conteneur entier.** Pas d'ajout in-place en MKV : 30 Go = copie disque complète, une à trois minutes sur SSD. | Barre de progression réelle. Les deux fichiers coexistent le temps du mux — prévoir l'espace. |
| 8 | **Dolby Vision — les deux chemins sont mesurés, sur des clips courts.** `STRIP_DV` (§ 7.3) : sortie bit à bit identique, HDR10+ conservé, sur un film 4K réel. `ENCODE_DV` (§ 7.4) : chaîne complète vérifiée — RPU réextrait octet pour octet identique après injection, nombre d'images conservé, `DV:P8.1` reconnu par le scanner, débit 6541k → 1992k. Mais sur **48 images de mire synthétique**, faute de source Dolby Vision réelle. | Restent non vérifiés : un film entier avec changements de plans, le rendu sur un téléviseur Dolby Vision, et le profil 7 — éligible par construction, converti en 8.1 au passage, jamais essayé. Le premier encodage réel est à contrôler sur le matériel de lecture. |

### 9.6 Fichier déjà en réencodage

Si le fichier part de toute façon en encodage, mkvmerge ne sert à rien : **ffmpeg absorbe
les pistes externes dans la même passe**, à coût nul et sans fichier intermédiaire.
`build_command()` lit `external_tracks` et émet les entrées supplémentaires avec
`-itsoffset`.

**Limite :** `-itsoffset` ne fait qu'un décalage constant. Une piste demandant un facteur
d'étirement passe obligatoirement par mkvmerge.

### 9.7 Après un mux

Le mux d'un fichier (`F3`, `MuxScreen`) écrit sous un nom libre au départ
(`muxer.sortie_mux_libre`, v0.9.2.7, CR-113) : `nom.mux-iris.mkv`, numéroté
`nom.mux-iris(2).mkv` s'il existe déjà, comme dans la file (§ 10). Il ne remplace
donc jamais un mux précédent, et un arrêt ou un échec n'efface que ce qu'il a
écrit. L'assistant reprend ce nom à l'écran du mux.

Le fichier produit (`nom.mux-iris.mkv`) **devient le fichier de travail** : la décision est
réindexée dessus côté browser, et les sélections de pistes faites sur l'ancien fichier
ne s'appliquent plus.

### 9.8 Sous-titres OpenSubtitles.com — `core/opensubtitles.py`

`O` dans le choix du donneur (`DonorFileScreen`, donc depuis les pistes, le
recalage et l'assistant) ouvre `OpenSubtitlesScreen`. Le `.srt` téléchargé est
rendu au donneur **comme un fichier choisi sur le disque** : pistes, langue,
recalage suivent sans rien savoir de sa provenance.

| Décision | Raison |
|---|---|
| **Deux recherches fusionnées** | Par empreinte (`moviehash`) : sous-titres déposés pour cette release exacte, donc synchronisés — marqués `≡`, classés en tête. Par nom (`meta.parse_title`, plus `season_number`/`episode_number` sur un `SxxEyy`, sinon `year`) : rattrape un fichier réencodé, dont l'empreinte n'est plus celle de sa release. Fusion par `file_id`. Tri : release exacte, puis langue dans l'ordre du profil, puis téléchargements. |
| **Pages lues jusqu'à 5** | L'API rend 50 résultats par page ; la première seule perdait des sous-titres français derrière des anglais plus téléchargés (Film Q : 44 résultats lus sur 72, contre 64 après). Au-delà de 250, la liste ne se lit plus. |
| **Langues du profil** | `subtitle_languages` (ISO 639-2) traduites au format de l'API ; `fre`/`eng` si le profil n'en dit rien. Paramètres triés : l'API redirige une requête qui ne l'est pas. |
| **Dossier temporaire** | `<tmp>/iris_opensubtitles/<stem>.<file_id>.<langue>.srt`, la langue en ISO 639-2 (`dut`, `pol`…). Le fichier ne sert qu'à la greffe : rien ne s'ajoute à la médiathèque, aucun lecteur ne l'affichera en double. La langue en dernier fragment est lue par `muxer.guess_language` ; le code de l'API (`nl`) n'y était reconnu que pour huit langues (CR-51). |
| **Sous-titres en plusieurs CD écartés** | Ils ne se greffent pas sur un fichier unique. |

Empreinte : taille du fichier + somme des mots 64 bits little-endian des 64
premiers et 64 derniers Kio, modulo 2⁶⁴, sur 16 chiffres hexadécimaux ; aucune
sous 128 Kio (algorithme de l'extension Kodi officielle).

Configuration, section `[opensubtitles]` de `config.toml` (non suivi par git) :
`api_key` (clé d'application, opensubtitles.com/consumers — exigée à chaque
appel), `username` et `password` (exigés au téléchargement seulement ; 20 par
jour en compte gratuit). Le mot de passe est enregistré **en clair** dans
`config.toml` — choix assumé (arbitrage du 2026-10-09) : poste personnel, dossier
portable sur clé USB ; le coffre de Windows (`keyring`) ajouterait une dépendance et
ne suivrait pas la clé. Il n'est jamais écrit dans le journal. Ils se saisissent dans l'application (§ 14.8,
v0.8.9.37) ; les messages d'erreur y renvoient (`F5`, `K`), plus à
config.toml. Une clé refusée répond **403**, un compte refusé **401**. `User-Agent` : `IRIS Encode v<version>`. Le jeton de
connexion vit le temps de l'écran ; un compte VIP est servi par l'hôte que
`login` annonce (`base_url`).

Les refus se lisent en français, sans trace Python : clé absente ou compte
manquant avant tout appel, 401 (identifiants), 406 (quota du jour, heure de
remise), 429 (`Retry-After`), réseau injoignable. Le quota restant est notifié
après chaque téléchargement.

### 9.9 Téléchargement YouTube — `core/youtube.py`

`U` sur l'accueil (v0.9.1.31, IE-180) ouvre `YouTubeScreen`. On colle
l'adresse d'une vidéo ; `↵` la fait lire par `yt-dlp -J` (`analyser`). On
choisit la définition et les sous-titres, puis « Télécharger ». Le fichier
produit est rendu à l'accueil, qui ouvre son dossier et le **coche** : `F2`
l'encode avec le profil actif, comme n'importe quel fichier.

| Décision | Raison |
|---|---|
| **Formats choisis par identifiant** (`_choisir_formats`) | Le palier se lit dans la note du format (« 2160p60 HDR » → 2160), à défaut la hauteur : un film en 2,39:1 publié en 2160p fait 3840 × 1608, et un filtre `height=2160` ne le trouverait pas. Paliers proposés : 2160, 1440, 1080 quand la vidéo les a ; sinon sa meilleure définition seule. Le dernier format listé d'un palier est le meilleur (yt-dlp les liste du moins bon au meilleur). Vidéo seule, sans DRM. |
| **Audio AAC de la piste d'origine** (`_choisir_audio`) | `mp4a` si la vidéo en a (le format 140, 128 kb/s, le plus souvent), sinon le meilleur audio, et l'écran le dit. Une vidéo doublée publie une piste par langue : la plus forte `language_preference` (celle d'origine) l'emporte. |
| **Sous-titres : déposés, plus la transcription d'origine** (`_choisir_sous_titres`) | YouTube traduit ses sous-titres automatiques dans une centaine de langues : seuls ceux de la langue d'origine (`<langue>-orig`, à défaut la langue de la vidéo) sont proposés, marqués « générés automatiquement » et jamais cochés d'office. `live_chat` est écarté. |
| **MKV, SRT intégrés** | `--merge-output-format mkv`, `--convert-subs srt --embed-subs` : l'accueil analyse les pistes comme celles de n'importe quel fichier. |
| **Dossier réglé** (`[app] youtube_dir`) | Demandé au premier `U` (`OutputDirScreen`, titre « Téléchargements YouTube »), changé dans Options. Un dossier disparu se redemande. Nom produit : `<titre> [<id>].mkv`. |
| **yt-dlp isolé** | `--no-config` (une configuration personnelle changerait noms et formats), `--no-playlist`, `--js-runtimes deno:<chemin>` (rien ne dépend du PATH), `--ffmpeg-location` sur le ffmpeg principal. |

Progression : `--progress-template` et `--print after_move:filepath`
écrivent des lignes marquées (`IRIS-PROGRES`, `IRIS-FICHIER`), lues sur un seul
tube. Un code de retour nul sans fichier produit est un échec. `Échap` tue
yt-dlp **et ses enfants** (`Telechargement._tuer`, `taskkill /T` sous Windows :
`yt-dlp.exe` relance un second processus, qui lance ffmpeg) ; un arrêt ou un échec retire les fichiers de cette vidéo (`[<id>]` dans
le nom) écrits pendant ce téléchargement — un téléchargement plus ancien de la
même vidéo reste. Les erreurs de yt-dlp s'affichent telles quelles (sa ligne
`ERROR:`).

#### 9.9.0 Un passage de la vidéo (v0.9.3.40, IE-218)

Le champ Fin, facultatif, restreint le téléchargement à un passage
(`lire_passage`) : du temps que porte l'adresse de la vidéo (0 sans lui) à celui
de Fin, une adresse de la même vidéo ou un temps saisi. Fin vide : la vidéo
entière, même si l'adresse porte un temps. Le temps corrigé dans l'un ou l'autre
champ après la lecture de la page compte.

| Décision | Raison |
|---|---|
| **Sans réencodage** (`--download-sections`) | Image et son d'origine. Le fichier commence à l'image clé qui précède le début. La coupe exacte de yt-dlp réencode en H.264 et Vorbis |
| **Départ à l'image clé** (`passage.caler_sur_l_image`, v0.9.3.43, IE-222) | yt-dlp fait partir l'image de l'image clé, mais le son du début demandé : jusqu'à 5 s muettes. Une seconde téléchargée d'abord, sans sous-titres, donne l'écart ; le passage est ensuite demandé à partir de l'image clé, plus 0,05 s (en deçà, la coupe reculerait à la précédente). Pas de sonde si le passage part de 0 |
| **Refusés** | Temps illisible, adresse de fin sans temps ou d'une autre vidéo, fin avant le début ou au-delà de la durée |
| **Nom** `<titre> [<id>] [1m33s-1m43s].mkv` | Ne se confond pas avec la vidéo entière |
| **Préparé à part** (dossier temporaire `.iris_…` dans celui des téléchargements) | Redemandé, un passage ne remplace l'ancien qu'une fois terminé ; un arrêt ou un échec ne laisse rien |
| **Sous-titres recalés** (`core/passage.py`, `sous_titres.couper_srt`) | yt-dlp ne les coupe pas. Posés en SRT à côté du MKV, rognés au passage, décalés de l'avance de l'image (premier paquet du son moins premier de l'image), ajoutés en copie. Une piste muette sur le passage est omise ; en cas d'échec, la vidéo est rendue sans eux, avec un avertissement |
| **Relance d'un serveur muet** (`lancer_passage`, 25 s, quatre essais) | La page désigne un serveur parmi plusieurs ; certains ne répondent pas, et ffmpeg attend sans fin. Aucun fichier `.part` au bout du délai, ou ffmpeg sorti en erreur (HTTP 403) : relancer relit la page. Toute autre erreur s'affiche aussitôt |
| **Barre indéterminée** | yt-dlp n'annonce rien entre 0 et 100 % d'un passage |

#### 9.9.1 Vidéos d'une chaîne publique (v0.9.2.5, IE-181)

L'adresse d'une chaîne collée dans `YouTubeScreen` (`url_chaine` : `@nom`,
`/channel/…`, `/c/…`, `/user/…`, onglet éventuel compris) ouvre
`ChaineYouTubeScreen` (`tui/screens/youtube_chaine.py`) sur l'onglet
« Vidéos » de la chaîne. Une adresse de vidéo, de playlist ou de Short reste
une vidéo seule.

| Décision | Raison |
|---|---|
| **Liste à plat, par pages de 100** (`lister_chaine`, `PAGE_CHAINE`) | `--flat-playlist -J --playlist-items <début>:<fin>` : titre, durée, identifiant, en quelques secondes même sur une grosse chaîne. Les plus récentes d'abord ; `+` lit la page suivante, quand la précédente était pleine (`Chaine.suite`, comptée avant le tri ci-dessous). |
| **Date approchée, puis exacte** | `--extractor-args youtubetab:approximate_date` : la liste à plat n'a sinon aucune date ; celle-ci se déduit de « il y a 3 semaines », affichée « ≈ AAAA-MM-JJ ». La page de la vidéo, une fois lue, donne la date exacte (`Video.date`, `upload_date`). |
| **Public seulement** (`lire_chaine`) | Écartées : `availability` `subscriber_only`, `premium_only`, `needs_auth` ; `live_status` `is_upcoming`, `is_live` ; les entrées qui sont des onglets (`ie_key` `YoutubeTab`). Aucun cookie, aucun compte. |
| **Définition lue en arrière-plan** | La liste à plat ne la donne pas : un worker lit la page de chaque vidéo (`analyser`, comme pour une vidéo seule), les cochées d'abord, puis dans l'ordre de la liste. La colonne passe de « … » à la meilleure définition, ou « ✗ » si la page ne se lit pas. Ces lectures resservent au téléchargement. |
| **Réglage commun au lot** | Une définition maximale (2160p par défaut) : chaque vidéo prend sa meilleure définition qui ne la dépasse pas, à défaut sa plus basse (`Video.hauteur_sous`). Les sous-titres proposés sont ceux des vidéos cochées déjà lues, une fois chacun (même clé, même origine : `sous_titres_communs`), jamais cochés d'office ; chaque vidéo reçoit ceux qu'elle a (`sous_titres_retenus`). |
| **Une vidéo après l'autre** | Même commande que la vidéo seule (`commande`, `Telechargement`). Un échec n'arrête pas les suivantes : il est notifié à la fin (titre et erreur). Les fichiers produits reviennent à l'accueil, cochés ; `Échap` arrête la vidéo en cours (ses morceaux retirés) et rend celles déjà terminées. |

La liste se lit sans compte, mais **rien n'a été essayé sur une vraie chaîne**
(`wiki/syntheses/questions-ouvertes.md`, `wiki/entites/yt-dlp.md`) : la forme des entrées à plat
(`duration`, `availability`, `live_status`, date approchée) est supposée
d'après la documentation de yt-dlp.

Ce qui n'est pas fait : les vidéos privées ou réservées à un compte (cookies
du navigateur), les onglets Shorts et Directs d'une chaîne.

---

## 9bis. Jonction de parties — `core/joiner.py`

Un film livré en `part1` / `part2` n'est pas encodable tel quel : chaque partie prise
seule produirait sa propre sortie, et le profil déciderait deux fois au lieu d'une. Le
collage recoud les parties en un fichier unique, **avant** toute décision.

Numérotation `9bis` pour ne pas renuméroter les sections suivantes — même convention
que le `1bis` du `GUIDE.md`.

### 9bis.1 Décisions structurantes

| Choix | Raison |
|---|---|
| **mkvmerge en mode `append`** (`fichier1 + fichier2`) | Sans réencodage : il recale les horodatages de chaque partie sur la fin de la précédente. Le démultiplexeur `concat` de ffmpeg exige des paramètres de flux strictement identiques et gère mal les pistes multiples. |
| **Suffixe `.join-iris`, absent de `SUFFIX_BY_ACTION`** | Le fichier collé est une *entrée* de travail, pas une sortie d'encodage : le scan doit continuer à le voir (`ENTREES_IRIS`, § 15.2). L'écarter comme un `.hevc-iris` rendrait le collage inutile. |
| **Contrôle avant lancement** | mkvmerge refuse d'apparier des pistes qui ne se correspondent pas. L'apprendre au bout d'une copie de 30 Go n'est pas une option. |
| **Ordre montré et corrigeable** | Deux parties inversées donnent un fichier de la **bonne durée**, donc faux sans que rien ne le signale. C'est la seule chose que le collage ne peut pas deviner sans risque. |
| **Les parties sont conservées** | Le collage n'efface rien. `Ctrl+D` reste le seul geste qui supprime. |

### 9bis.2 API du module

| Fonction | Rôle |
|---|---|
| `ordre_naturel(parts)` | Tri où les nombres comptent comme des nombres : `part1 < part2 < part10`. Clé faite de tuples homogènes, jamais un `int` face à une `str`. |
| `nom_commun(parts)` | Nom du tout, déduit du préfixe commun, marqueur de numérotation retiré (`part`, `CD`, `pt`, `disque`, `vol`, `tome`…). `Film part1` + `Film part2` → `Film`. |
| `join_output_path(parts)` | `<nom commun>.join-iris.mkv`, dans le dossier des parties. |
| `controler(infos)` | Rend un `Controle(blocages, avertissements)` — voir 9bis.3. |
| `build_join_command(parts, out)` | La commande mkvmerge. Lève `ValueError` sur moins de deux parties, une partie en double, ou une sortie qui écrase une partie. |
| `duree_attendue(infos)` | Somme des durées des parties. |
| `derive_duree(attendue, obtenue)` | L'écart, s'il dépasse le bruit d'arrondi (2 s ou 1 %). |

L'exécution réutilise `muxer.MuxProcess` : mkvmerge écrit la même progression
`#GUI#progress` qu'au mux, il n'y avait pas de second runner à écrire.

### 9bis.3 Deux niveaux de refus

mkvmerge lui-même en a deux, et les confondre serait soit refuser un collage possible,
soit laisser produire un fichier amputé sans le dire (même leçon qu'IE-52) :

- **Blocages** — le collage est refusé : codec vidéo différent, définition différente,
  codec ou nombre de canaux différent sur une piste audio appariée.
- **Avertissements** — le collage est possible, avec une perte annoncée : une partie
  porte plus (ou moins) de pistes audio ou de sous-titres que la référence, et mkvmerge
  n'appariera que les rangs communs.

**La première partie est la référence** : c'est elle qui donne au fichier produit ses
codecs, sa définition et son jeu de pistes.

### 9bis.4 Commande type

```
mkvmerge --gui-mode -o "D:/films/Film.join-iris.iris_encours.mkv"
         "D:/films/Film part1.mkv" + "D:/films/Film part2.mkv"
```

Le `+` est ce qui distingue un collage d'un mux : sans lui, mkvmerge **superposerait**
les pistes au lieu de les enchaîner.

### 9bis.5 Après le collage

La durée du fichier produit est relue et comparée à la somme des parties. Un mkvmerge
tué en cours de route laisse un fichier lisible et court : sans ce contrôle, il passerait
pour un collage réussi — le piège d'IE-41, où un ffmpeg mort passait pour un film court.
Un écart au-delà de 2 s ou 1 % est annoncé, le fichier n'est pas effacé.

L'écran n'enchaîne **pas** sur le dry-run ou l'encodage comme `MuxScreen` le fait
(§ 9.7) : le fichier recousu est une entrée ordinaire, et `Backspace` le retrouve dans
le navigateur, où toutes les touches valent pour lui comme pour les autres.

---

**Revue IE-114** (v0.8.9.102, IE-136) — `nom_commun` ne retire un marqueur de
numérotation (`part`, `cd`, `tome`…) que s'il est un **mot entier** — en tête ou
après un séparateur — et une seule fois : la boucle d'avant rongeait la fin du
titre (`Le Fantome 1` → `Le Fan`, CR-29). `controler` compare aussi, rang par
rang, la **langue** des pistes audio (avertissement : la piste recollée
changerait de langue en cours de route) et leur **fréquence** (blocage : mkvmerge
refuserait), lue au scan dans `AudioTrack.sample_rate` (CR-30).

## 10. Mesure du décalage — `core/sync.py`

Corrélation croisée par FFT (numpy), en Python pur — ffmpeg est déjà présent pour le
décodage.

### 10.1 Principe

Plusieurs sondes réparties dans le fichier. À chaque point, ~30 s décodées en mono 8 kHz
de part et d'autre, puis corrélation croisée.

| Sonde | Cas constant | Conf. | Cas dérive PAL | Conf. |
|---|---|---|---|---|
| 00:12:00 | −2 450 ms | 0.94 | −2 450 ms | 0.92 |
| 00:48:00 | −2 451 ms | 0.91 | −1 021 ms | 0.90 |
| 01:24:00 | −2 449 ms | 0.93 | +410 ms | 0.88 |
| 01:48:00 | −2 452 ms | 0.89 | +1 180 ms | 0.87 |
| **Verdict** | **offset −2450 ms** | | **−2450 ms + 24000/25025** | |

Décalage stable → offset constant. Décalage qui dérive → facteur d'étirement, cherché
sur une grille de ratios.

### 10.2 Deux natures de signal

| Fonction | Référence | Signal comparé |
|---|---|---|
| `measure_audio(target, donor, …)` | enveloppe d'énergie de la cible | enveloppe d'énergie du donneur |
| `measure_subtitle(video, subtitle, …, donor_track)` | VAD appliqué à la parole du film | répliques du sous-titre |

`read_cues()` lit les timings SRT, WebVTT (heure facultative) et ASS ; une fraction
de moins de trois chiffres se complète à droite (`,5` = 500 ms, CR-37).
`_speech_mask()` construit le masque de parole. Formats lus comme du texte
(`_TEXT_SUB_EXT`) : `.srt`, `.ass`, `.ssa`, `.vtt`. Un `.sub` n'en est pas : VobSub
est binaire, et un MicroDVD n'est reconnu ni par mkvmerge ni par ffmpeg (mesuré,
2026-10-09) — il ne peut donc pas être greffé.

Un sous-titre embarqué dans un conteneur n'a pas de timings lisibles tel quel :
`extract_subtitle(video, ffmpeg_index, progress, duration)` le sort d'abord vers un
`.srt` temporaire (`ffmpeg -map 0:s:N -c:s srt`). L'appelant fournit l'index via
`muxer.ffmpeg_stream_index()`. Le conteneur se lit en entier : **aucun délai fixe**
(les 120 s d'avant tuaient ffmpeg sur tout gros donneur hors SSD, CR-35), une
progression par `-progress`. L'échec lève `ExtractionImpossible` avec sa cause : un
sous-titre image (PGS, VobSub) — ffmpeg répond « only possible from text to text or
bitmap to bitmap » — est dit tel ; tout autre échec rend la dernière ligne de
ffmpeg, jamais « image ». Dans l'écran de recalage, l'extraction (repère `A`,
correction par plages, aperçu mpv) tourne hors du fil de l'écran, avec sa barre
(`SyncScreen._en_texte`).

### 10.3 Garde-fou

Le résultat porte une **confiance** (pic de corrélation normalisé) et une **saillance**.
Le seuil d'acceptation dépend du nombre d'événements comparés (`confidence_floor()`).
Le résultat est recoupé sur trois tiers du film : un vrai alignement tient sur chacun,
du bruit se disperse.

Sous le seuil, ou si les sondes se contredisent sans dériver linéairement, le résultat
est **refusé** plutôt que proposé. *Un chiffre faux est pire que pas de chiffre.*

### 10.4 Découpage en plages

Un refus par recoupement discordant a deux causes possibles : les fichiers n'ont rien
à voir, ou ce sont deux **montages** du même contenu. `_segment_lags()` tranche.

Le film est découpé en fenêtres de 2 min ; les voisines qui s'accordent à moins de
`CROSS_TOLERANCE_MS` fusionnent ; chaque frontière est ensuite affinée au pas de 1 s, en
cherchant le point de bascule qui maximise la corrélation des deux côtés — chacun à
*son* décalage. Le décalage de chaque plage est enfin repris sur son étendue
définitive, les fenêtres de la passe grossière ayant pu chevaucher une bascule.

Deux garde-fous, parce qu'un découpage inventé est pire qu'un refus sec :

- plus de la moitié des fenêtres formant leur propre plage → aucune structure, on rend `[]` ;
- confiance médiane des plages sous `MIN_CONFIDENCE` → idem.

Le calcul n'est lancé **que** lorsque le recoupement a échoué : le cas nominal ne le
paie jamais, et les enveloppes sont déjà décodées.

Mesuré sur deux rips d'un même épisode (broadcast VFF contre streaming VO) :
6 plages, cinq paliers de +2 000 ms — les noirs de coupure publicitaire — aux
confiances 0.64 à 0.87.

`--sync` de mkvmerge et `-itsoffset` de ffmpeg n'expriment qu'une transformation
linéaire : un décalage par plages ne peut pas être passé en option. Corriger suppose
donc de **fabriquer une piste corrigée**, greffée ensuite avec un décalage nul —
l'aval (mpv, extrait, mux, encodage) la traite alors comme n'importe quel fichier.

### 10.5 Correction d'un sous-titre — `shift_srt()`

Un sous-titre se corrige **exactement** : il n'y a que des horodatages à décaler,
rien à rééchantillonner. `shift_srt()` réécrit chaque cue avec le décalage de sa
plage (`delay_at()`), en ne touchant qu'aux horodatages — texte, numérotation et
balisage passent tels quels, quel que soit l'encodage du fichier source.

Au-delà de la dernière plage, celle-ci est prolongée plutôt que ramenée à zéro : un
générique de fin suit le même montage que ce qui le précède.

`_srt_stamp()` arrondit aux millisecondes **avant** de découper : arrondir la seule
fraction écrivait `00:00:05,1000` pour 5,999999999999999 s, que mkvmerge lit 5,100 s —
900 ms trop tôt (CR-36).

Le recalage d'une piste audio désigne sa piste par l'**objet**, comme la mesure :
par son rang, `D` pendant le recalage faisait écrire l'audio recalée sur la piste
voisine (CR-92). `D` est en outre refusé tant qu'une opération tourne.

Les plages viennent de l'**audio du donneur**, jamais du sous-titre lui-même : son
signal est trop creux pour les retrouver seul, et les trois pistes d'un même donneur
portent le même montage. Vérifié sur un épisode réel — le sous-titre corrigé sort à
**+0 ms de décalage résiduel, trois tiers concordants à 100 ms**, donc accepté par le
garde-fou du § 10.3 alors que sa corrélation brute (0.17) reste sous le seuil.

### 10.6 Correction d'une piste audio — `retime_audio()`

L'audio ne se corrige pas en décalant des nombres : il faut le rallonger aux points
de bascule et le réencoder.

**Sens de l'opération.** `temps_cible = temps_donneur + décalage`, et le décalage
*croît* d'une plage à l'autre : la cible porte donc du contenu que le donneur n'a
pas. Il faut **intercaler** du silence, jamais en retirer — un donneur peut être plus
long au total tout en manquant de contenu dans le corps du film, ses minutes
excédentaires étant dans le générique.

**Placement des insertions.** La frontière rendue par la corrélation est juste à une
ou deux secondes près — assez pour tomber au milieu d'une réplique. `find_silence()`
s'accroche donc au silence le plus proche (`CUT_SEARCH_S`, 15 s de fenêtre) et centre
l'insertion dessus : allonger une pause existante ne s'entend pas.

Sans silence exploitable, l'insertion est **quand même posée** sur la frontière estimée
au lieu d'abandonner : contrairement à une coupe, allonger n'efface rien — au pire on
entend une pause un peu longue. La frontière concernée est signalée.

**Les positions croissent strictement**, et rien ne l'assurait. Chaque frontière cherche
son silence pour elle dans ±15 s, `find_silence()` recule encore de la moitié de
l'insert pour le centrer, et le centre lui-même (`end_s − delay_ms`) recule dès que le
saut dépasse l'écart entre deux bascules. Une position en retrait donnait un
`atrim=start=précédente:end=celle-ci` **à l'envers** : segment vide, et le morceau
compris entre les deux — déjà écrit — reparti dans le suivant, donc présent deux fois
dans la piste produite, qui passait pourtant le code retour et le contrôle de taille.
La position est désormais repoussée d'un bin sur la précédente et la correction
signalée ; `build_retime_command()` refuse un plan non croissant plutôt que de
fabriquer la commande.

**Fabrication.** `atrim` découpe à l'échantillon près, là où une copie de flux se
calerait sur la trame la plus proche ; sur cinq jointures, ces arrondis dériveraient
audiblement. Le silence intercalé est un extrait du donneur passé à `volume=0`, et non
un `anullsrc` : il porte ainsi d'office la fréquence et la disposition de canaux que
`concat` exige identiques sur tous ses segments. Le prix est une génération de
réencodage AAC, négligeable sur une piste déjà compressée.

**Progression.** Le décodage occupe `DECODE_SHARE` de la barre, le réencodage le reste,
suivi par `-progress pipe:1` sur `out_time_ms`. Sans lui, la barre se figeait à 85 %
pendant toute la phase longue — l'opération semblait bloquée alors qu'elle tournait
(mesuré : 14 s de décodage, puis 65 s de réencodage muet sur 82 s au total).

Progression et diagnostics arrivent par **un seul tube** (`stderr=STDOUT`, comme
`muxer.MuxProcess`) : les lignes en `clé=valeur` sont l'avancement, les autres sont
gardées comme journal d'erreur. Deux tubes dont un seul est lu au fil de l'eau se
bloquent dès que le second est plein — ffmpeg reste suspendu sur son écriture, la
lecture de l'autre n'atteint jamais la fin, et la barre se fige pour de bon.

**Tout sous-processus du projet ferme son entrée standard** (`stdin=DEVNULL`), sans
exception. ffmpeg lit `stdin` pour son clavier interactif — `q` l'arrête — et hérite
sinon de celle du terminal, que l'interface écoute : les deux se disputent alors les
frappes. La règle vaut aussi pour les outils qui ne lisent pas l'entrée, parce
qu'aucun n'en a besoin et que c'est ce qui la rend vérifiable — un test parcourt les
sources et refuse tout lancement sans `stdin=`.

Vérifié sur un épisode réel — la piste produite mesure **+0 ms, confiance excellente (0,72), trois
tiers concordants à 0 ms**, et passe donc sans réserve.

Un saut négatif (donneur plus long à cet endroit) est **ignoré et signalé** : le corriger
supposerait de supprimer du contenu.

---

## 11. Abstraction plateforme — `core/platform.py`

| Paramètre | Windows/NVIDIA | Windows/AMD AMF *(expérimental)* | Windows/Intel QSV | Windows/CPU | macOS | Linux/CPU |
|---|---|---|---|---|---|---|
| hwaccel | `cuda` | *(absent)* | *(absent)* | *(absent)* | `videotoolbox` | *(absent)* |
| encoder HEVC | `hevc_nvenc` | `hevc_amf` | `hevc_qsv` | `libx265` | `hevc_videotoolbox` | `libx265` |
| encoder H264 | `h264_nvenc` | `h264_amf` | `h264_qsv` | `libx264` | `h264_videotoolbox` | `libx264` |
| encoder AV1 | `av1_nvenc` | `av1_amf` | `av1_qsv` | `libaom-av1` | `libaom-av1` | `libaom-av1` |

Détection GPU NVIDIA via `nvidia-smi`. Sans NVIDIA sur Windows, `avec_qsv()`
(appelé au lancement, une fois ffmpeg connu) essaie d'ouvrir `hevc_qsv` sur une
image : s'il s'ouvre, profil `GPU.INTEL` ; sinon, fallback CPU. Rien n'est
déduit du modèle de puce. Le profil QSV n'a pas de `hwaccel` générique : son
décodage matériel passe par la chaîne tout-puce (§ 12.1), et seulement là.
`regle_debit` lui applique la marge de NVENC, sans `-rc` — mesuré sur un
i5-1135G7 : 93-96 % de la cible, contre 74 % avec un plafond égal à la cible
et 91-95 % à 2 ×. Un `av1_qsv` refusé par la puce est annoncé par le sondage
général, comme `av1_nvenc` avant Ada, avec un message propre à Quick Sync.

**AMD AMF, expérimental** (v0.9.1.9). Sans NVIDIA, `avec_amf()` est appelé
**avant** `avec_qsv()` (`tui/app.py`) : il ouvre `hevc_amf` sur une image et,
s'il s'ouvre, rend un profil `GPU.AMD` ; `avec_qsv()` ne sonde alors plus
rien. Ordre NVIDIA → AMD → Intel → processeur. Sans carte AMD, ffmpeg refuse
en code 171. Écrit sans matériel AMD : seules les options ont été validées
par ffmpeg 8.1.2, et l'application le dit au lancement (notification
« expérimental »). Ce que la commande change pour AMF :

- `option_preset()` : AMF refuse `-preset medium` ; le preset du profil
  devient `-quality speed` (jusqu'à `fast`), `balanced` (`medium`) ou
  `quality` (`slow` et au-delà) ;
- `regle_debit()` : la marge de NVENC (1,5 ×), avec `-rc vbr_peak` — non
  mesuré ;
- sortie 10 bits en `p010le` (AMF ne prend pas `yuv420p10le`), chemin
  standard et passe vidéo DV ; sonde 10 bits étendue à `hevc_amf`, `av1_amf` ;
- pas de `hwaccel` ni de chaîne tout-puce : lecture et filtres au
  processeur (`filtre_tout_puce()` rend None hors Intel et NVIDIA) ;
- un `av1_amf` refusé est annoncé avec un message propre à AMD (Radeon
  RX 7000 et après).

Reste à mesurer sur une Radeon : tenue du débit, HDR10 conservé à travers
`hevc_amf`, puis une chaîne tout-carte (`vpp_amf`, présent dans le build).

---

## 12. Encodeur — `core/encoder.py`

### 12.0 Pistes externes absorbées en une passe

ffmpeg prend chaque piste greffée comme entrée supplémentaire et sort le fichier
final directement : **muxer au préalable est inutile** quand le fichier est de toute
façon réencodé. Le mux (`F3`) n'est pas une étape antérieure à l'encodage, c'est
l'alternative pour quand on ne veut pas toucher à la vidéo.

**Le décalage négatif ne passe pas par `-itsoffset`.** Un `-itsoffset` négatif rend
négatifs les horodatages du donneur ; ffmpeg refuse de les écrire et décale *tout le
fichier* vers l'avant. Mesuré pour −2 500 ms : la vidéo sort avec
`start_time = 2.5 s` et le conteneur gagne 2,5 s. Les lecteurs de bureau normalisent,
les décodeurs matériels de téléviseur pas toujours — d'où des fichiers qui plantent à
la lecture sur TV alors qu'ils sont parfaits sur PC.

Un décalage négatif est donc traduit en `-ss` sur l'entrée du donneur : on saute son
début au lieu de le repousser. Résultat identique, tous les flux à `start_time = 0`,
durée du conteneur correcte. Un décalage **positif** garde `-itsoffset` : il ne crée
aucun horodatage négatif, et seule la piste greffée démarre plus tard — ce que
mkvmerge produit également.

**L'étirement passe par un mux préalable, automatiquement.** ffmpeg ne sait pas le
appliquer en une passe ; mkvmerge si. `needs_premux()` le détecte, `RunScreen._premux()`
greffe les pistes vers un intermédiaire temporaire (`premux_output_path()`, hors du
dossier du film), puis ffmpeg encode celui-ci. L'utilisateur n'enchaîne plus deux écrans
à la main.

`FileDecision.encode_source` porte cet intermédiaire ; `info.path` reste la source,
dont dépendent le nom et le dossier de sortie — l'intermédiaire ne doit pas décider où
le résultat atterrit. Il est supprimé à la fin de la passe, réussie ou non.

Les pistes greffées quittent alors `external_tracks` — ffmpeg ne doit pas rouvrir les
donneurs, mkvmerge les ayant déjà absorbés — pour `premuxed_tracks`. Elles restent
entièrement à mapper : dans l'intermédiaire elles suivent celles de la source, dans
l'ordre où mkvmerge les écrit (`premux_track_order()` : fichier par fichier, puis par
tid croissant), et leur index part donc du nombre de pistes de la source, que la
décision les garde toutes ou non. Une fois l'intermédiaire supprimé, elles reviennent
dans `external_tracks` : un second essai doit repasser par le mux préalable.

Le surcoût — une écriture complète du film — n'est payé que dans ce cas. Sans mkvmerge,
l'opération est refusée en amont plutôt que d'échouer en cours d'encodage.

**Une piste audio greffée suit la règle audio du profil** (v0.8.9.103, arbitrage de
la revue IE-114) : `decision.audio_greffee()` relit le donneur par ffprobe
(`scanner.pistes_audio()`) et passe la piste par `decide_codec_audio()`, la règle des
pistes de la source. Un DTS, un Opus, un FLAC greffés étaient recopiés et faisaient
transcoder Jellyfin. Un donneur illisible est refusé plutôt que recopié. Le titre de la
piste est réécrit comme celui d'une piste de la source transcodée (`retitle`).
Les chemins Dolby Vision, qui greffent par mkvmerge, appliquent la même règle depuis
la v0.8.9.107 (`_transcoder_greffes`, § 7.3). Le mux seul (SKIP + greffes,
`_muxer`, écran du mux) recopie toujours la piste telle quelle.

**Drapeau par défaut.** Une greffée marquée « par défaut » ôte celui des pistes de la
source de même type, audio comme sous-titres (`-disposition:s:N 0`, CR-23) — même
règle que le mux (§ 9.5, piège 4 bis).

**Jeu de caractères.** ffmpeg lit un sous-titre texte en UTF-8 : un `.srt` en cp1252
perdait toutes ses répliques accentuées, code de retour nul. `-sub_charenc` précède
l'entrée quand `encodage_texte()` trouve un autre jeu (CR-50). Un **UTF-16 à BOM**
n'est pas déclaré (`encodage_texte` rend None, v0.9.2.9, CR-123) : ffmpeg et
mkvmerge le décodent d'eux-mêmes, et `-sub_charenc` le cassait — mesuré sur ffmpeg
8.1.2, `CP1252` réinterprète l'UTF-8 que ffmpeg vient d'en tirer (« Ã‰tÃ© »),
`UTF-16` le rend illisible ; mkvmerge suit le BOM quel que soit `--sub-charset`. La
mesure (`sync._read_text`) le lit aussi en UTF-16 : en cp1252, aucune réplique.

**Polices jointes.** En sortie Matroska, `-map 0:t? -c:t copy` recopie les pièces
jointes de la source : sans elles, les sous-titres ASS d'un animé s'affichaient dans
une police de repli (CR-20). Quand des ASS ont été convertis en SRT et qu'aucun ne
reste (§ 8.6, `ass_to_srt`), les polices partent (`-map -0:t:m:mimetype:…` pour
chaque type de `ass.MIME_POLICES`) ; les autres pièces jointes restent. Un ASS
gardé derrière son SRT (`ass_keep_original`) compte comme restant.

### 12.1 Modes d'encodage vidéo

| Mode | Condition | Encodeur | Notes |
|---|---|---|---|
| **Retrait DV** | `action == STRIP_DV` | aucun — dovi_tool + mkvmerge (MKV), filtre `dovi_rpu` de ffmpeg (MP4) | `build_command` retourne `[]` ; le chemin est dans `RunScreen._strip_dv` (§ 7.3) |
| **Réencodage DV** | `action == ENCODE_DV` | nvenc / libx265 | Passe vidéo seule en Annex-B, sans filtre ; RPU réinjecté après (§ 7.4) |
| **DV copy** | `dv_action == DV`, RPU non réinjectable | `-c:v copy` | Pas de réencodage, pas de hwaccel |
| **HDR10 quality** | `dv_action == HDR10` + `hdr10_quality == "quality"` | `libx265` CPU | Métadonnées via `-x265-params`, `pix_fmt yuv420p10le` |
| **SDR tone map** | `dv_action == SDR` | nvenc / libx265 (CPU) | Filtre `zscale+tonemap`, pas de hwaccel |
| **Profil 5 converti** | `conversion_p5()` : profil 5 et `dv_action` HDR10 ou SDR | nvenc / libx265 / qsv / amf | ffmpeg `dovi.ffmpeg_dv()`, `-init_hw_device vulkan`, `-vf libplacebo=apply_dolbyvision=1…`, pas de hwaccel (§ 8.4) |
| **Tout-puce Intel** | profil `GPU.INTEL`, `filtre_tout_puce()` non nul | `hevc_qsv` / `h264_qsv` / `av1_qsv` | `-hwaccel qsv -hwaccel_output_format qsv`, `-vf vpp_qsv=[w=…:h=…:]format=nv12\|p010le`, pas de `-pix_fmt`, `-aspect l:h` si réduit |
| **Tout-carte NVIDIA** | profil `GPU.NVIDIA`, `hevc_nvenc@10` sondé, `filtre_tout_puce()` non nul | `hevc_nvenc` / `h264_nvenc` / `av1_nvenc` | `-hwaccel cuda -hwaccel_output_format cuda`, `-vf scale_cuda=[w=…:h=…:]format=nv12\|p010le`, pas de `-pix_fmt`, `-aspect l:h` si réduit |
| **Standard** | Tous autres cas | nvenc / libx265 / libx264 / av1_nvenc / qsv / amf | hwaccel si disponible ; AMF : `-quality` au lieu de `-preset`, `-rc vbr_peak`, `p010le` en 10 bits |

**Tout-puce Intel** (v0.9.0.11, IE-147). Décodage, réduction et encodage sans
quitter la puce. Mesuré sur un i5-1135G7, 60 s de 4K HDR10 → 1080p :
**18 s**, contre 60 s décodé au processeur et 76 s avec `-hwaccel d3d11va`
(chaque image revient au processeur pour `scale`). `-hwaccel qsv` seul échoue :
les images restent en mémoire de la puce, et `scale` ne les lit pas. HDR10
conservé (BT.2020, PQ, écran de mastering), image vérifiée à l'œil.
`filtre_tout_puce()` n'y envoie que le cas courant : `ENCODE_HEVC/H264/AV1`,
ni SDR, ni Dolby Vision (`dv_action` ou `dv_profile`), ni `hdr10_quality`, ni
désentrelacement, ni pixels non carrés, ni dimension impaire, et une source
de `_DECODABLE_QSV` (HEVC / VP9 / AV1 en 4:2:0 8 ou 10 bits, H264 4:2:0 8
bits — `VideoInfo.pix_fmt`, vide = inconnu = processeur). Le reste garde le
chemin processeur. `dimensions_reduites()` reproduit l'arrondi de `scale`
(au pair le plus proche, mi-chemin vers le haut ; 70 tailles comparées) :
la puce et le processeur sortent les mêmes dimensions. `-aspect` remplace le
`setsar=1` : sans lui, une mise à l'échelle matérielle garde le SAR
compensateur (192079:192000 pour 3832×1600 → 1920×802, mesuré avec
`scale_cuda`), que Jellyfin transcode. `sortie_10_bits()` lit alors le
`format=p010le` de `vpp_qsv` ou de `scale_cuda`.

**Tout-carte NVIDIA** (v0.9.0.12, IE-148). Même fonction, mêmes exclusions,
filtre `scale_cuda`. Mesuré sur une RTX A4500, 60 s de 4K HDR10 → 1080p :
**5,6 s**, contre 28 s avec `-hwaccel cuda` et `scale` au processeur — pas
mieux que sans décodage matériel ; en H264 SDR 1080p → 720p, 3,1 s contre
6,1 s. Sorties identiques (dimensions, SAR, HDR10, écran de mastering,
nombre d'images), PSNR 48-53 dB. Condition : `hevc_nvenc` ouvert en 10 bits
au sondage, ce qui garantit une carte Pascal ou plus récente ; sans sondage
ou avant Pascal, chemin standard. Sources de `_DECODABLE_NVDEC` : HEVC et
VP9 en 4:2:0 8 ou 10 bits, H264 4:2:0 8 bits en plage limitée ou pleine
(`yuvj420p` : `scale_cuda` garde 0-255 et l'étiquette `pc`, comme `scale`,
v0.9.0.13) ; l'AV1
4:2:0 8 ou 10 bits seulement si `av1_nvenc` s'ouvre (Ada, qui décode l'AV1 —
NVDEC le lit dès Ampere, mais rien au sondage ne distingue Ampere de
Turing). La passe vidéo du réencodage DV (§ 7.4) reste elle aussi sur la
carte (v0.9.0.13, IE-149) : `-hwaccel cuda -hwaccel_output_format cuda`, pas
de `-pix_fmt`, quand `hevc_nvenc@10` est sondé et la source en HEVC
`yuv420p10le` — 13,5 s contre 21 s pour 60 s de 4K DV 8.1, flux identique
bit à bit ; sinon `-hwaccel cuda` et `-pix_fmt p010le` comme avant. Intel
de même (v0.9.0.14, IE-150) : `-hwaccel qsv -hwaccel_output_format qsv` quand
`hevc_qsv@10` est sondé — 38 s contre 51 sur un i5-1135G7, 1440 images de
part et d'autre, HDR10 conservé, PSNR 62,5 dB (non identique) ; sinon
décodage au processeur et `-pix_fmt p010le`.

**Reprise hors puce** (v0.9.1.2). Un fichier fait de deux encodages collés
change de paramètres en cours de route (espace couleur non précisé, puis
`tv / bt709`) : ffmpeg reconstruit ses filtres au raccord et, les images
restant sur la carte, n'y parvient pas — « Error reinitializing filters! »,
arrêt au raccord. `-reinit_filter 0` et `setparams` n'y changent rien
(mesuré, ffmpeg 8.1.2, `scale_cuda`). `relancer_hors_puce(cmd, journal)`
reconnaît cet échec sur une commande tout-puce ; l'écran d'encodage relance
alors le fichier une fois, par `build_command(…, tout_puce_permis=False)` —
le chemin standard, filtres au processeur. Pas de reprise si le fichier a été
passé (`S`) ou le lot arrêté. La passe vidéo DV sur la carte s'arrête de
même au raccord, sans aucun filtre : `build_dv_video_command(…,
sur_carte_permis=False)` la reprend une fois, images au processeur
(`-pix_fmt p010le`), à la même étape (v0.9.1.5). Avec `vpp_qsv`, le fichier
signalé passe sans reprise (observé, i5-1135G7). · `tests/test_reprise_hors_puce.py`

**Chaîne affichée** (v0.9.1.3, « Filt. » en v0.9.1.4). L'écran d'encodage
montre, entre « Action » et « État », les colonnes « Read », « Filt. » et
« Enc. » — « Read » gardé en anglais en français, à la demande de
l'utilisateur (v0.9.1.6) : `GPU`, `CPU` ou `—`. `chaine_de(cmd)`
les lit dans la commande — lecture matérielle si un `-hwaccel` précède le
`-i`, filtres sur la carte si les images y restent
(`-hwaccel_output_format`), au processeur sinon (mise à l'échelle,
conversion de format), encodage matériel si l'encodeur vidéo est
`*_nvenc`, `*_qsv`, `*_amf`, `*_videotoolbox` ou `*_vaapi`, rien si la vidéo
est recopiée (`-c:v copy`) ou s'il n'y a pas de commande ffmpeg (retrait DV,
SKIP). `chaine_prevue(decision, platform)` les prévoit à la mise en file, sur
la commande qu'on construirait (passe vidéo pour un réencodage DV) ; la
commande lancée les remplace au démarrage. La prévision tourne dans un worker
(`_prevoir_chaines`, v0.9.2.13, CR-124) — construire la commande peut lancer
`mkvmerge -J`, ffprobe ou l'analyse d'entrelacement — et un tiret tient la
place jusqu'à sa réponse ; elle ne remplace pas une chaîne déjà posée par
l'encodage. Ce worker est unique par lot (v0.9.3.47, IE-225) et prend aussi les
fichiers ajoutés pendant qu'il tourne : un par ajout remplissait le pool de fils
de Textual, et le scan récursif de `R` ne démarrait plus. Une reprise hors puce passe de
`GPU GPU GPU` à `GPU CPU GPU` : seuls les filtres changent de côté. · `tests/test_colonnes_chaine.py`

**Durée** (v0.9.1.8). Entre « Profile » et « Size → est. », la durée de la
source (`info.duration`, `fmt_duration` : `2:41:07`, `—` si inconnue). ·
`tests/test_colonne_duree.py`

**Finalisation d'un MP4** (v0.9.1.7). `+faststart` fait réécrire à ffmpeg
tout le fichier, une fois écrit, pour en mettre l'index en tête ; il ne dit
rien pendant ce temps (un quart d'heure pour 5 Go sur un partage à 5 Mo/s,
constaté). `EncoderProcess` relève, à chaque ligne de ffmpeg, les octets que
le processus a écrits (`octets_ecrits(pid)` : `GetProcessIoCounters` sous
Windows, `/proc/<pid>/io` ailleurs). `finalisation()` reconnaît la phase —
commande avec `+faststart`, pas de ligne depuis `SILENCE_FINALISATION`
(2 s), plus de `MARGE_FINALISATION` (8 Mio) écrits depuis — et rend
(réécrits, taille à la dernière ligne, débit lissé sur `FENETRE_DEBIT`,
10 s). Un partage qui ne répond plus se tait sans écrire : il n'est pas pris
pour une finalisation. L'écran d'encodage l'interroge chaque seconde (hors
pause) et l'écrit dans la ligne d'avancement, avec le temps restant. Les deux
remux MP4 de `core/dovi.py` passent `-stats` : sous `-loglevel error`, la
barre restait vide (même cause que CR-21). La vitesse se lit aussi en
notation scientifique (`speed=1.06e+03x`). · `tests/test_finalisation_mp4.py`

**Passe audio préalable.** Quand une invocation ffmpeg décode une piste audio
sans perte *et* mappe un flux de sous-titres dont le premier repère arrive
tardivement, la piste transcodée n'est pas écrite : deux trames sortent, puis
plus rien, sans erreur ni code de retour non nul. Mesuré et reproductible sur
soixante secondes.

**C'est la simultanéité, pas la sortie** — le tableau ci-dessous le tranche :

| Disposition | Paquets audio sur 60 s |
|---|---|
| une seule sortie, tout ensemble | 2 |
| deux sorties, l'audio seule dans la sienne | 2 |
| deux sorties, le sous-titre seul dans la sienne | 2 |
| sous-titre présent dans l'entrée, **non mappé** | 1 875 |
| **appel ffmpeg distinct** | 1 875 |

Aucune disposition des sorties ne sauve la piste : seul un processus séparé le
fait. La passe n'est payée que si la source décodée est **sans
perte** (TrueHD, MLP, DTS-HD MA) : transcoder l'AC3 du même fichier sort
indemne. Cette restriction repose sur deux mesures, un codec de chaque famille
— d'où le filet ci-dessous.

**Le succès se vérifie.** ffmpeg rend ici un code nul et un fichier amputé :
`encoder.pistes_audio_vides()` relit la sortie et compare la durée de chaque
piste audio à celle attendue. En dessous du dixième, le fichier est déclaré en
erreur au lieu d'être compté comme réussi. Le seuil est grossier à dessein — il
sépare « 54 millisecondes au lieu de trois heures et demie » de tout ce qui est
légitime, y compris une piste de commentaires écourtée. Le contrôle vaut pour
chaque sortie finale, chemins Dolby Vision compris (`RunScreen._audio_vide`,
v0.8.9.106, CR-65). Facteurs éliminés par mesure — le codec de sortie (l'AC3 meurt comme
l'E-AC3), la durée, l'encodage matériel, les drapeaux de piste, et six réglages
de muxeur (`max_muxing_queue_size`, `max_interleave_delta`,
`avoid_negative_ts`, `copyts`, `muxdelay`, l'ordre des `-map`). Transcoder
l'AC3 de la même source au lieu du TrueHD sort indemne, et ne mapper que les
sous-titres denses aussi.

`encoder.audio_prepass_needed()` détecte la conjonction ; les pistes finales
sont alors produites par `build_audio_command()` puis **recopiées** dans la
passe d'encodage, une copie ne se perdant jamais. Le coût est un transcodage
audio, là où la passe vidéo se compte en heures — et il n'est payé que lorsque
les deux conditions sont réunies.

**Le défaut ne se reproduit plus en ffmpeg 8.1.2 (gyan.dev) ni 8.1.3 (BtbN)**
(IE-80, 2026-10-07) : ni sur le fichier qui le déclenchait (piste forcée à
380 s), ni sur de vrais TrueHD et DTS-HD MA, ni sur MLP, FLAC ou PCM, même avec
la commande complète de `build_command` sans passe préalable. La version de
ffmpeg du 2026-08-28 n'ayant pas été notée, la correction n'est pas datée. La
passe est **gardée** (choix de l'utilisateur) : un ffmpeg plus ancien au `PATH`
reste possible, et elle ne coûte qu'un transcodage audio.

**Les sous-titres de la source ont alors leur propre entrée.** Dès que l'audio
vient d'une autre entrée que la vidéo (passe audio préalable, ou piste audio
greffée), `build_command()` rouvre la source en entrée supplémentaire, la
dernière, et y prend les sous-titres. Lus avec la vidéo, ils rendaient un
fichier dont l'audio s'interrompait : le muxeur écrivait des centaines de
secondes de vidéo seule, puis l'audio en bloc. Le fichier reste lisible par
ffmpeg et mpv, mais un lecteur matériel s'arrête quand l'audio manque, et les
sauts font perdre le son. Mesuré sur *Film K* (DTS-HD MA, ffmpeg
8.1) : aucun audio entre 31,9 s et 122,6 s du fichier, jusqu'à 1 150 s de
retard plus loin. `-max_interleave_delta 0` répare aussi, mais le muxeur garde
alors en mémoire tout ce qui précède la réplique suivante de la piste la plus
creuse — 2 168 s sur la piste « forced » de ce film. La parade retenue coûte
une seconde lecture de la source, et rien quand tout vient de l'entrée 0.

**Profondeur de bits.** Le mode standard sortait en `yuv420p` — 8 bits — quelle que
soit la source. Sur une courbe PQ, cela étale 10 bits de dégradés sur 256 niveaux :
banding garanti. La sortie passe en `yuv420p10le` + `-profile:v main10` dès que la
sortie est HDR (source PQ/HLG, ou `dv_action == HDR10`) et que l'encodeur sait le
porter — HEVC et AV1. H264 n'a pas de profil 10 bits chez NVENC : aucune sortie
HDR n'est donc confiée à H264 — la décision automatique garde la source en HEVC,
le choix manuel de H264 la passe en SDR (§ 14.0).

**HEVC NVENC en main10, SDR compris** (v0.9.3.6, IE-201). Une sortie HEVC
par `hevc_nvenc` passe aussi en `yuv420p10le` + `main10` quand elle est SDR,
à condition que le sondage du lancement ait ouvert l'encodeur en 10 bits
(`peut_encoder_10_bits` vrai) : une carte Maxwell, ou un lancement sans
sondage, reste en 8 bits. Mesuré en VMAF sur une RTX A4500, au même débit,
sur quatre extraits (prise de vue réelle de jour et sombre, animation claire
et sombre) : +0,1 à +0,4 point avec les presets `fast`, `medium` et `slow`,
sans perte de vitesse ni écart de débit
(`wiki/raw/2026-11-16-nvenc-options-vmaf.md`). Sur la carte, `scale_cuda`
convertit en `p010le` (plage pleine conservée, mesuré). Les autres options
mesurées (`-spatial-aq`, `-temporal-aq`, `-rc-lookahead`, `-b_ref_mode`,
`-multipass`) ne sont pas posées. QSV, AMF et libx265 restent en 8 bits en
SDR : rien n'a été mesuré ici pour eux.

**Contrôle de débit.** Le débit du profil est une **cible moyenne**, jamais un
plancher : NVENC ne dépense que ce que le contenu exige. Le mode standard passe
donc `-b:v <cible> -maxrate <cible × 1,5> -bufsize <2 × maxrate> -rc vbr`. La
marge de 50 % au-dessus de la cible existe pour que les scènes difficiles
compensent les scènes faciles — avec un plafond égal à la cible, seules les
pertes jouent et la moyenne ne peut que tomber en dessous. Mesuré sur 180 s de
film en prises de vues réelles 2160p 10 bits, cible 6 035k : 92 % du débit
demandé sous l'ancien réglage, 99 % sous le nouveau.

Un fichier peut rester très en dessous de sa cible sans que ce soit un défaut :
sur une animation au dessin plat, le même extrait rend 41 % (ancien) et 54 %
(nouveau), et un encodage piloté par la qualité (`-cq 16`) dépense encore moins.
La fidélité mesurée reste supérieure à celle d'un encodage 8 bits qui, lui,
consomme 62 % de bits en plus (SSIM 0,9991 contre 0,9970).

**libx265 veut le réglage inverse, et c'est mesuré.** Le mode « HDR10 quality »
(§ 12.1) garde `-maxrate` **égal** à la cible. L'ABR de x265 distribue un budget
selon son modèle de qualité ; c'est un VBV serré qui le force à le dépenser, là
où le CBR de NVENC ne voyait qu'un plafond. Desserrer le plafond y fait donc
*sous*-consommer. Mesuré sur un film 1080p 10 bits, extraits de 120 s, cible
5 000k :

| Réglage | t=1800 | t=4200 |
|---|---|---|
| `maxrate` = cible (en place) | 99,9 % | 100,0 % |
| `maxrate` = 1,5 × la cible | 93,6 % | 99,9 % |
| ABR seul, sans VBV | 93,7 % | — |

Au preset `slow`, celui de `cinema_4k_basic` : 99,6 %. Les deux branches de
`build_command` se ressemblent et **doivent différer** ; `tests/test_x265_debit.py`
fait échouer toute harmonisation. Depuis la v0.8.9.113 (CR-22), la règle suit
l'**encodeur effectif** (`encoder.regle_debit`) : sur un poste sans NVIDIA, la
branche standard et la passe vidéo du réencodage DV donnent aussi à libx265 un
`-maxrate` égal à la cible ; `-rc vbr` n'est posé que pour NVENC.

### 12.2 Pause / Reprise

- Windows : `NtSuspendProcess` / `NtResumeProcess` via ctypes
- POSIX : `SIGSTOP` / `SIGCONT`
- `pause()` / `resume()` rendent l'état obtenu (True = en pause) ; `RunScreen`
  ne se dit en pause que si le système l'a accordé, et avertit sinon.
- **La pause se voit** (v0.9.0.10) : icône `⏸` et « en pause · <avancement> »
  sur la ligne du fichier, « En pause — P pour reprendre » dans la barre d'état
  de l'écran, « Encodages en pause » dans le bandeau de l'en-tête
  (`RunScreen.en_pause`, `etat_file`). Sans cela, une pause ressemblait à un
  encodage figé.

### 12.3 Progression

Parsing de la ligne `stderr` ffmpeg :

```
frame= N fps= N q=N.N size= NkB time=HH:MM:SS.ss bitrate=N.Nkbits/s speed=Nx
```

Retourne un `ProgressInfo` (frame, fps, elapsed, bitrate, speed, percent).
`percent = -1.0` si la durée est inconnue. La vitesse relevée alimente la moyenne
mobile de `[stats.encode_speed]`, qui nourrit la colonne « ETA ».

La moyenne se range sous l'**encodeur effectif** de la commande (`encodeur_de` :
`hevc_nvenc`, `libx265`…), et rien ne s'enregistre quand la vidéo est recopiée
(`-c:v copy`) — v0.9.2.15, CR-126. Elle se rangeait sous le codec : une copie
Dolby Vision (> 100×) et un libx265 en mode quality (0,3×) entraient dans la même
moyenne « hevc ». L'ETA lit la clé de l'encodeur que prendra la décision
(`encoder.encodeur_prevu`, même prédicat du mode quality que `build_command`) ;
sans mesure, ni pour une vidéo recopiée ou un réencodage Dolby Vision (sa vidéo
passe par sa propre commande), l'heuristique codec × préréglage. Les anciennes
clés `hevc`, `h264`, `av1` ne sont plus lues.

### 12.4 Garde-fous

- Chemin de sortie identique à la source : `ValueError` levée avant lancement
- **Filet de la boucle d'encodage** (v0.9.2.13, CR-125) — `_encode_next`
  enveloppe chaque fichier (`_encoder_suivant`) : une exception imprévue
  (`OSError` d'un dossier distant, `UnicodeDecodeError` d'un `.srt`, réponse
  inattendue d'un outil) arrête le processus en cours, met le fichier en échec
  (« Erreur imprévue : … »), libère ses intermédiaires, va au journal, et le lot
  continue. Avant, le worker la propageait et l'application se fermait. Un
  fichier déjà conclu au moment de l'exception ne relance pas la suite, qu'il a
  pu lancer lui-même. Même filet dans les workers OpenSubtitles (recherche,
  téléchargement) : l'erreur s'affiche dans l'écran.
- Sortie partielle supprimée en cas d'échec — **sur tous les chemins**
  (v0.8.9.99, CR-57, CR-90) : passe principale (échec de ffmpeg, piste audio
  vidée, `S`), retrait et réencodage Dolby Vision (`finally` : état autre que
  SUCCESS), mux. Avant, seul l'arrêt (`X`, `F10`) l'effaçait.
- **Nom provisoire** (v0.9.3.54, IE-232) — la file écrit chaque sortie sous
  `<sortie>.iris_encours.<ext>` (`decision.fichier_encours`) : passe principale,
  retrait et réencodage Dolby Vision, ajout de pistes. `decision.publier` lui
  donne son nom **après** les contrôles (`defaut_sortie`, `_audio_vide`) et
  **avant** `_supprimer_source`. Une session coupée ne laisse donc jamais un
  fichier tronqué sous le nom d'une sortie réussie, et le réessai remplace le
  reste au lieu d'écrire un `(2)`. Un nom pris entre-temps n'est pas écrasé : la
  sortie est numérotée. Renommage refusé cinq fois, à une seconde d'écart : échec
  annoncé, sortie complète et source gardées. Les annexes que Jellyfin aurait
  créées pour le nom provisoire partent. L'écran de mux (`F3`) et la
  jonction suivent la même règle ; la jonction, qui n'a qu'un nom, refuse de
  partir si un autre IRIS ENCODE écrit le sien. L'aperçu garde son propre nom.
- **Intermédiaires** (v0.8.9.99) — une seule forme, `<nom>.iris_<étape>.<ext>`
  (`scanner.intermediaire`, reconnue par `est_intermediaire`) : `titre`,
  `audio`, `st`/`st<n>`, `chap`, `dv`, `enc`, `p8`, `premux`, `recale`…
  `deja_produit` les compte comme des sorties : laissés par une coupure, ils
  sont grisés, hors de `Ctrl+A` et du mode récursif, visibles pour être
  supprimés (CR-11). `RunScreen._liberer(dec, *tmps)` les efface sur **chaque**
  sortie de la passe principale, anticipée comprise (CR-58) ; il ne rend les
  greffes à `external_tracks` que si un mux préalable les avait absorbées.
  Le mux préalable (`premux_output_path(source, dossier)`) et la piste recalée
  (`SyncScreen._fichier_recale`) s'écrivent dans `dossier_sortie`, plus dans
  le temp du disque système (CR-28, CR-93 ; temp en dernier recours si le
  dossier refuse l'écriture). Une piste recalée est effacée après un encodage
  réussi, qui l'a recopiée. Son nom, `<source>_<langue>.iris_recale.<ext>`, est
  numéroté (`iris_recale2`…) tant qu'il est pris sur le disque, par une piste de
  la liste ou par la source de la piste elle-même (v0.9.2.9, CR-115) : deux
  pistes `fre` recalées écrivaient le même fichier, et un second recalage
  écrivait dans le fichier qu'il lisait. L'ancien fichier d'une piste recalée
  deux fois reste sur le disque (une décision en file peut encore y pointer) ;
  c'est un intermédiaire, reconnu et grisé.
- **Code 1 de mkvmerge** (v0.8.9.99, CR-89) — des avertissements, une sortie
  complète : `muxer.mkvmerge_reussi(code, sortie)` (0 ou 1, et la sortie
  existe) est la seule règle — mux, jonction, extrait, mux préalable,
  assemblage, remux Dolby Vision. Un `.srt` aux répliques désordonnées faisait
  jeter un réencodage DV de plusieurs heures.
- **Arrêts et sorties** (v0.8.9.100, IE-131) — `S` sur un encodage en pause
  le reprend avant de l'arrêter : sous POSIX, l'arrêt d'un processus suspendu
  restait en attente (CR-60). `Ctrl+Home` pendant un mux ou une jonction passe
  par `_interrompre`, comme `⌫` (CR-91). Quitter (`_on_quit_answer`) arrête les
  écrans de **tous** les modes (`_screen_stacks`), pas seulement la pile
  affichée (CR-71) ; une seule confirmation de sortie à la fois (CR-103) ;
  `travaux_en_cours` ne traduit que les workers de `_TRAVAUX` — `_("")` rendait
  l'en-tête du catalogue (CR-70). Le compte à rebours d'après lot
  (`FinDeLotModal`) n'agit qu'au sommet de la pile (`is_active`) et une seule
  fois : recouvert, il faisait retirer l'écran du dessus (CR-104).
  `list_volumes` interroge les lettres par `os.path.isdir`, qui ne lève jamais :
  un lecteur non reconnu ou verrouillé empêchait IRIS de démarrer (CR-67). Un
  lecteur réseau est listé sans être interrogé (`est_reseau`, type donné par
  Windows) : injoignable, il reste visible (v0.9.3.42, IE-221).
  OpenSubtitles : une réponse 200 qui n'est pas du JSON (portail captif) devient
  une `ErreurOpenSubtitles`, et les deux workers attrapent aussi `OSError`
  (CR-95).
- **`S` demande confirmation** (v0.8.9.118, arbitrage du 2026-10-09) — comme `X`,
  par `ConfirmModal` : une frappe jetait des heures d'encodage. Si le fichier
  change pendant la question (fin, échec), le « oui » ne touche à rien
  (`_passer_courant` n'agit que sur l'index de la question).
- **`S` sur une étape mkvmerge** (v0.8.9.108, CR-61) — assemblage d'un titre, mux
  préalable, mux, remux Dolby Vision : `S` l'arrête aussi (`self._mux`) ; entre deux
  étapes, un message dit d'attendre un instant au lieu de ne rien faire. **Un
  abandon reste un abandon** : l'échec d'une étape que `S` ou `X` vient
  d'interrompre ne réécrit plus l'état SKIPPED en ERROR (chemins DV,
  `_porter_sous_titres`, `_muxer`, `_remux_titre`, `_extraire_dvd`, `_premux`) — le
  bilan affiché « Arrêté » était contredit ensuite.
- **Annexes partagées** (CR-24) — `annexes_jellyfin` ne rend rien quand une
  autre vidéo du dossier porte le même nom (`Film.avi`, `Film.iso`) : Jellyfin
  rattache les annexes aux deux.

---

## 13. Métadonnées — `core/meta.py`

### 13.1 Extraction du titre

`parse_title(path)` tronque le nom au premier marqueur technique (résolution,
source, épisode…) et retourne `(titre, année)`. Avant ce marqueur, l'année est la
**dernière** année plausible (1900-2099) qui n'ouvre pas le nom ; le titre s'arrête
devant elle (et devant sa parenthèse ou son crochet). Sans année dans cette zone, une
année placée après les marqueurs date encore le film, sans toucher au titre.

```python
parse_title(Path("Titre.Film.2022.2160p.BluRay.mkv"))   # → ("Titre Film", 2022)
parse_title(Path("2001.A.Space.Odyssey.1968.1080p.mkv"))  # → ("2001 A Space Odyssey", 1968)
parse_title(Path("Blade.Runner.2049.2017.2160p.mkv"))     # → ("Blade Runner 2049", 2017)
```

L'année était prise où qu'elle soit et servait aussi de coupe : `2001.A.Space.Odyssey`
et `1917.2019` donnaient un titre vide (CR-49).

### 13.2 IMDB — deux modes

| Mode | Condition | Données |
|---|---|---|
| **OMDb API** | `omdb_api_key` renseigné | Note, synopsis, genres, réalisateurs, casting |
| **Suggestions API** | Pas de clé | Titre, année, casting partiel — ni note ni synopsis |

L'API suggestions est l'endpoint JSON `v2.sg.media-imdb.com/suggests/` — non officielle
mais stable et sans clé.

OMDb est interrogé en **HTTPS** (`https://www.omdbapi.com/`, fiche comme vérification
de la clé), **sans filtre de type** : `type=movie` excluait les séries, et saisir une
clé faisait échouer la fiche de tous les épisodes. Quand OMDb répond « not found »,
la fiche vient des suggestions IMDB ; toute autre erreur (clé refusée, limite
atteinte) est montrée telle quelle.

L'en-tête de la fiche est composé en `Text` : les crochets d'un nom de fichier
(`[Final Cut]`, `[HorribleSubs]`) s'affichent tels quels, comme la recherche envoyée.

### 13.3 AlloCiné — scraping

Deux appels HTTP : autocomplete JSON → `entity_id`, puis fiche HTML → JSON-LD.
Note sur 5.0.

### 13.4 Modèle `MovieMeta`

```python
@dataclass
class MovieMeta:
    source:     str          # "imdb" | "allocine"
    title:      str
    year:       int | None
    kind:       str          # "Film" | "Série" | "Téléfilm" | …
    rating:     float | None
    rating_max: float        # 10.0 IMDB, 5.0 AlloCiné
    genres:     list[str]
    directors:  list[str]
    cast:       list[str]
    synopsis:   str
    url:        str
```

---

## 14. Interface TUI — `tui/`

Framework : **Textual**.

**Vocabulaire affiché** (v0.8.9.20, UX-08). L'action d'encoder s'appelle
**Encoder** partout (`F2`), son écran **Encodage** (`RunScreen`) ;
l'encodage d'une arborescence, **Encoder le dossier** (`R`). Le dry-run
s'affiche **Aperçu** (`DryrunScreen`, `F1`). Le collage des parties d'un
film s'affiche **Joindre** / **Jonction** (`JoinScreen`, `core/joiner.py`).
Les noms internes — classes, actions, `dry-run` dans cette spec — ne
changent pas.

Conventions transverses :

- **Les capacités d'encodage sont mesurées, jamais supposées.** `detect()`
  déduit les encodeurs du modèle de carte, ce qui ment : NVENC n'encode l'AV1
  qu'à partir d'Ada, et une carte antérieure ne le dit qu'au moment d'échouer.
  `sonder_encodeurs()` ouvre chacun sur une image au lancement — trois
  sondages en parallèle, ~0,7 s — et remplit `PlatformProfile.encodeurs_ok`.
  `peut_encoder()` rend `None` tant que rien n'a été sondé : **ne rien savoir
  n'autorise pas à refuser**.
  Le choix n'est jamais retiré du picker — une carte se remplace, un pilote se
  met à jour — mais il est annoté « ✗ indisponible ici », et le lancement
  refuse en nommant la cause plutôt que de laisser ffmpeg échouer.
  Une vidéo recopiée (`-c:v copy`) n'est pas contrôlée : `copy` n'est pas un
  encodeur (`encodeur_a_controler`, v0.8.9.60).
  **Le 10 bits aussi** (v0.8.9.113, CR-42) : `hevc_nvenc` et `av1_nvenc` — et
  `hevc_qsv`, `av1_qsv` depuis v0.9.0.9, `hevc_amf`, `av1_amf` depuis v0.9.1.9 — sont sondés une seconde fois en `p010le` (`main10` pour le HEVC), rangés sous
  `<encodeur>@10`. Une carte qui ouvre le HEVC en 8 bits seulement (Maxwell)
  était dite capable, et un fichier HDR échouait dans ffmpeg sur un message
  inconnu. `RunScreen._refuser_encodeur` refuse alors une commande 10 bits
  (`sortie_10_bits`), cause nommée, avant la passe principale comme avant la
  passe vidéo du réencodage DV. Les encodeurs logiciels ne sont pas sondés en
  10 bits (`peut_encoder_10_bits` → None).
  La sonde garde la sortie d'erreur des refus (`refus=`) : si ffmpeg y dit que
  le pilote est trop ancien pour son API NVENC, `alerte_pilote_nvenc()` en tire
  un message (pilote exigé, API exigée et fournie), rangé dans
  `PlatformProfile.alerte_nvenc`, notifié au lancement et repris au refus d'un
  fichier NVENC. Tout NVENC tombe dans ce cas, pas seulement l'AV1.
- **Un échec d'encodage nomme sa cause.** ffmpeg annonce la cause puis constate
  l'échec ; l'écran ne gardait que la dernière ligne, la seule qui n'apprend
  rien. `encoder.diagnostiquer()` cherche des signatures connues dans les
  quarante dernières lignes — chacune reproduite avant d'être ajoutée — et
  retombe sur la ligne brute plutôt que d'inventer un message. **Un ffmpeg muet
  dit son code** (v0.9.3.39, IE-217) : sans signature connue, la passe
  principale demande à `encoder.arret_muet(code, dernière ligne)` un résumé. Un
  code NTSTATUS de plantage (≥ `0xC0000000`, lu signé ou non) donne « ffmpeg a
  planté (code 0xC0000005) » quelle que soit la dernière ligne ; un autre code non
  nul, seulement si la dernière ligne est une progression (« s'est arrêté sans
  message d'erreur (code N) »). Un plantage sous Windows n'écrit rien : l'écran et
  le journal ne gardaient que la dernière progression, et le code était perdu. **Chaque étape
  ffmpeg en dit autant** (v0.8.9.118, CR-62) : `EncoderProcess.journal` garde les
  quarante dernières lignes de tout processus, et `RunScreen._cause` met la cause en
  tête du constat — passe audio préalable, sous-titres, greffes, étapes Dolby
  Vision (HEVC, RPU, vidéo, audio, MP4), titre de DVD. Un disque plein sous les
  intermédiaires du retrait DV disait « code 1 ». Le réencodage DV refuse un
  encodeur que le sondage sait inutilisable **avant** de lire le film pour son RPU.
- **Une source abîmée est nommée, et gardée** (v0.9.3.50, IE-228).
  `EncoderProcess.trous` relève chaque position que le démultiplexeur Matroska de
  ffmpeg dit illisible (« 0x00 at pos N … invalid as first byte of an EBML number »,
  entrée 0 seulement), hors du journal de quarante lignes. `encoder.source_abimee(proc)`
  en fait un message, l'instant étant la position rapportée à la taille puis à la durée.
  En échec, il suit `diagnostiquer` et précède `arret_muet`. En succès, ffmpeg ayant
  sauté les trous, `RunScreen._supprimer_source` garde la source et ajoute un
  avertissement au bilan. Non vu : les autres conteneurs, et un trou déjà sauté par
  mkvmerge. · `tests/test_source_abimee.py`
- **Les passes audio avancent** (v0.8.9.118, CR-21) : `build_audio_command` passe
  `-stats` (sous `-loglevel error`, ffmpeg n'écrit plus sa ligne de progression —
  mesuré), et `_PROGRESS_RE` lit une ligne sans `frame=` ni `fps=` : `time=`
  suffit au pourcentage. Les étapes mkvmerge (assemblage d'un titre, mux
  préalable) ramènent leur 0–100 à l'unité : elles affichaient « 4200% » (CR-59).
- **Les binaires viennent de la configuration, jamais du `PATH`.** Le preflight
  installe ffmpeg, ffprobe, dovi_tool, mkvmerge et mpv dans `./bin/` **sans
  toucher au `PATH`**. Les appeler par leur nom nu échoue donc sur une
  installation neuve : `scanner.set_ffprobe_path()` et
  `encoder.set_ffmpeg_path()` sont posés au démarrage par `tui/app.py`, comme
  `muxer.set_mkvmerge_path()` et `sync.set_ffmpeg_path()` le faisaient déjà.
- **Deux zones ne disent pas la même chose.** La barre d'état porte le dossier
  courant ; la notice de survol ne montre donc que ce qu'elle n'a pas déjà dit —
  le nom du fichier, ou son chemin relatif quand un scan récursif le remonte
  d'un sous-dossier. Répéter le préfixe coûtait une quarantaine de colonnes.
- **Le footer ne passe à la ligne qu'au débordement.** `split_bands()` fixe
  l'ordre — propres à l'écran, globaux, touches de fonction — mais plus le
  découpage : les trois bandes sont enchaînées puis enroulées ensemble. Une
  bande d'une seule entrée n'occupe plus une ligne entière. Contrepartie
  assumée, qui revient sur un choix de la v0.8.1.2 : les touches de fonction
  restent en fin de séquence, mais ne démarrent plus forcément leur ligne.
- **Un écran ne promet que ce qu'il peut tenir.** Le browser en mode volumes
  (`start_virtual=True`) porte ses propres colonnes — Volume, Espace libre,
  Total, Occupé — et non les dix du tableau de fichiers, dont aucune ne peut
  avoir de valeur pour un volume. La barre d'état y compte des volumes plutôt
  qu'une sélection impossible, le bandeau de profil attend qu'un fichier soit
  en vue, et le footer ne propose que l'ouverture. Le jeu de colonnes et les
  raccourcis basculent dans `_refresh_view()` au changement de mode.
- **Une modale laisse voir l'écran sur lequel elle porte.** La règle globale
  `Screen { background: $surface; }` s'appliquait aussi aux modales, qui
  héritent de `Screen`, et écrasait la translucidité que Textual leur donne :
  il ne restait qu'une boîte au milieu du vide. `ModalScreen { background:
  $background 40%; }`, posée **après** elle, rétablit le filigrane. La boîte
  garde son fond opaque : son texte ne perd rien en lisibilité.
- **Un seul cadre pour toutes les modales** : le trait fin (`border: solid`).
  Les demi-blocs `█ ▀ ▄` distinguaient les listes de choix des confirmations,
  une frontière graphique qui ne correspondait à aucune différence de rôle.
- **Le footer annonce les touches qui répondent.** Un écran qui héberge un
  widget prenant le focus — `ConfigScreen` et son `ProfileForm` — bascule le
  contenu du footer par `KeyFooter.update_line()` tant que ce widget est monté.
  Le widget publie ses raccourcis (`ProfileForm.RACCOURCIS`), l'écran garde les
  siens ; `F10`, annoncé dans l'en-tête depuis v0.9.3.2, répond dans les deux
  états. Un footer faux est pire
  qu'un footer vide : il invite à des gestes sans effet.
- **Les noms de touches se rendent par `tui.common.touche()`.** Trois
  notations coexistaient — `Space Sélect` au footer, `Espace  Sélectionner`
  dans les modales, `Tab / Shift+Tab : champ suiv./préc.` au formulaire de
  profil. La table `TOUCHES` et les fonctions `touche()`, `raccourci()`,
  `raccourcis()` sont la seule source ; `SEP_TOUCHE` et `SEP_ENTREE` fixent
  l'espacement. Les glyphes (`↵`, `⌫`, `␣`, `←`) sont préférés là où ils
  existent : ils tiennent en une colonne, ce qui compte sur un footer de trois
  lignes. Une notation composée (`+/-`, `Shift+↑/↓`) traverse intacte ; derrière
  `Ctrl+` ou `Alt+`, le modificateur garde sa casse et le reste passe par
  `touche()` — le recalage affichait « CTRL+↑/↓ » à côté de « Ctrl+Début »
  (v0.9.2.16, CR-141).
- **Les couleurs porteuses de sens se décident dans `core.decision`, en rôles.**
  `Emphase` nomme ce qu'une couleur veut dire — `INACTION`, `SANS_PERTE`,
  `ORDINAIRE`, `MODIFIEE`, `ALERTE` — et `STYLE_PAR_EMPHASE` seule choisit les
  teintes. Deux arbitrages y sont inscrits : le cas ordinaire ne porte **aucune
  couleur**, parce que ce qui se répète à chaque ligne d'un écran dense ne doit
  pas attirer l'œil ; et `dark_orange` n'appartient qu'aux alertes, une réserve
  n'ayant de valeur que si rien d'autre ne l'emploie. Les écrans lisent cette
  table (`style_video`, `style_dv`) au lieu d'en tenir chacun une.
- **Une colonne ne descend pas sous ce que son contenu exige.**
  `core.config.COLUMN_MIN_WIDTHS` porte les planchers imposés par le contenu —
  `duree` et `temps_estim` à 7, parce que `fmt_duration` rend sept caractères
  dès qu'il y a des heures ; `taille` à 8, pour « 999.9 Go » (v0.8.9.15). Ils s'appliquent **à la lecture** autant qu'au
  redimensionnement : une largeur trop courte a pu être persistée avant que le
  plancher existe, et corriger le seul défaut ne répare pas ces
  configurations. Les écrans reprennent cette table dans leur `RESIZE_MIN`
  plutôt que d'en tenir une seconde. Toute cellule numérique porte en outre
  `overflow="ellipsis"` : une coupe résiduelle se voit (`3:17:…`) au lieu de
  produire une valeur plausible et fausse (`3:17:2`).
- **Une colonne redimensionnable tient son en-tête** (v0.8.9.13, UX-27).
  Textual rogne un en-tête trop long, sans ellipse. Le plancher effectif
  (`ColumnResizeMixin.resize_plancher`) est le plus grand de `RESIZE_MIN` et
  de `len(libellé)`. Calculé depuis le libellé à l'exécution, il vaut pour
  toute langue ; il s'applique à la construction de la table
  (`resize_largeur`) comme au rétrécissement. La colonne active se repère à
  son en-tête **en vidéo inverse** (v0.8.9.14) : le repère « ◄► » ajoutait
  trois caractères que chaque colonne devait réserver.
- **Une barre d'état a une forme** (v0.8.9.22, UX-14) : « Titre — élément ·
  élément », construite par `tui.common.barre_etat`. `tests/test_barres.py`
  refuse le séparateur « ── » dans un texte affiché.
- **Une colonne fixe tient aussi son en-tête** (v0.8.9.16, UX-28). Toute
  colonne nommée à largeur figée passe par `tui.common.largeur_entete`
  (`max(largeur, len(libellé))`) : « Langue » en 7 ne tiendrait pas
  « Language ». `tests/test_troncature.py` refuse une largeur littérale.
- **La table tient dans le terminal** (v0.8.9.14, UX-19). Le total compte la
  marge de chaque cellule (`MARGE_CELLULE`, un caractère de chaque côté) et,
  dans `RESIZE_FIXE`, les colonnes hors cycle avec leurs marges et la barre de
  défilement verticale : 164 colonnes déclarées en occupaient 188. Sur
  l'accueil et le dry-run, **Fichier prend la place que les autres laissent**
  (`resize_remplissage`), plancher 20, sauf largeur réglée au clavier dans la
  session ; à 160 colonnes, la table en occupe 158. Sur l'accueil, la largeur
  se recalcule à l'entrée dans un dossier et **suit la fenêtre** (v0.8.9.45) :
  `BrowserScreen.on_resize` reconstruit la table 0,15 s après le dernier
  changement de taille, si la largeur voulue pour Fichier a changé.
- **Audio entière, nom coupé au milieu** (v0.9.1.32). Sur l'accueil, Audio
  prend la largeur du plus long `audio_summary` du dossier
  (`BrowserScreen._largeur_audio`) — à 20 fixes, la deuxième piste était déjà
  coupée — sans jamais descendre Fichier sous son plancher ; Fichier prend
  ensuite le reste. `_ajuster_colonnes` reconstruit la table quand l'une des
  deux largeurs voulues change : fenêtre redimensionnée, autre dossier, ou
  analyse qui rend une piste plus longue. Une largeur réglée au clavier dans la
  session l'emporte, comme pour Fichier. Le nom se coupe **au milieu**
  (`tronquer_milieu`, `_nom_coupe`) : deux releases qui ne diffèrent que par
  la fin (`…-A.mkv`, `S01E02`) restent distinctes · `tests/test_pied_allege.py`.
  **Résumé compact** (v0.9.1.34) : `FileDecision.audio_summary` regroupe les
  pistes gardées d'un même format (codec, canaux) — `ac3 5.1 fre+eng  dts 5.1
  eng` —, dans l'ordre de la première piste de chaque format. Sans lui, Audio
  entière ramenait Fichier à son plancher de 20 à 160 colonnes.
- **Revue d'interface, suite** (v0.9.1.33) · `tests/test_revue_interface.py` :
  - En mode assistant, le pied de l'accueil se réduit à
    `BrowserScreen._RACCOURCIS_ASSISTANT` (↵ Préparer le fichier, ␣, ⌫, L, U,
    W Passer en manuel, H Toutes les touches) ; les autres touches répondent.
  - L'assistant remplace « étape 2 sur 5 » par un fil
    (`WizardScreen._fil` : ✓ fait, ● en cours, ○ à venir).
  - Écran d'encodage : colonnes `Décodage`, `Filtres`, `Encodage`
    (contexte `processing stage`).
  - Liste des volumes : sans barre de profil ni ligne d'analyse
    (`_bandeaux_suivent_la_vue`) ; un lecteur réseau affiche son partage,
    lu par `emplacements.lecteurs_reseau()` (table des connexions de la session,
    `WNetOpenEnumW`, sans interroger le serveur) dans le worker des volumes.
  - Barre d'état : « N sorties d'IRIS (grisées) » quand le dossier en montre.
  - `ConfirmModal` : seul le bouton actif a un fond (accent, ou `$warning` sur
    une confirmation dangereuse) et porte `▶ … ◀` ; l'inactif garde la même
    largeur.
- **Réglages dès le lancement** (v0.9.1.36). Le pied de la liste des volumes
  porte `BrowserScreen._FONCTIONS_REGLAGES` (`F4` Profil, `F5` Gérer, `Ctrl+O`
  Options), comme celui d'un dossier en mode manuel ; sa barre d'état nomme le
  profil actif. `Ctrl+O` (`action_open_options`) ouvre `OptionsScreen` sans passer
  par `ConfigScreen` ; au retour d'un enregistrement, un dossier n'est relu que
  si la durée minimale des titres a changé (CR-98, v0.9.2.0) — le reste des
  options ne change pas la liste, et un rescan coûte sur un partage réseau. En
  mode assistant, le pied d'un dossier n'annonce que le parcours
  (`_RACCOURCIS_ASSISTANT`) ; `F4`, `F5` et `Ctrl+O` y répondent toujours, sans
  être annoncés (choix assumé, revue du 2026-11-08).
- **Filtre de l'accueil** (v0.8.9.46). `L` choisit un type d'image
  (`browser.type_image` : profil DV `DV:P8.1`…, sinon `HDR` si la courbe est
  PQ ou HLG, sinon `SDR`) parmi ceux du dossier (`options_filtre`), ou
  « Dolby Vision » tous profils ; `Z` masque les lignes dont la décision est
  `SKIP`. `ligne_visible` applique les deux, et laisse toujours passer une
  ligne cochée. Le filtre vit sur l'écran (session, pas `config.toml`) ;
  `_dossier` garde tous les fichiers du dossier pour pouvoir refiltrer sans
  rescanner. La barre d'état nomme le filtre et compte les masqués.
  Depuis v0.9.0.8, le même choix propose aussi les **codecs vidéo** du dossier
  (`codec:<nom ffprobe en minuscules>`, `FILTRE_CODEC`), triés, avec leur
  nombre ; un seul critère à la fois, type d'image ou codec.
  Depuis v0.9.1.35, deux critères **par pistes de la source** :
  `FILTRE_DTS` (au moins une piste audio dont le codec commence par `dts`,
  `a_du_dts`) et `FILTRE_SOUS_TITRES_IMAGE` (au moins une piste
  `is_image_based` : PGS, VobSub, DVB — `a_des_sous_titres_image`). Proposés
  seulement s'ils concernent un fichier du dossier, avec leur nombre.
- **Tri de l'accueil** (v0.9.0.7). `O` choisit un critère parmi les colonnes
  Fichier, Taille, Résol., Durée, Débit, Codec et Estim. (`browser.TRIS`, qui
  porte le sens par défaut : décroissant pour les grandeurs, croissant pour le
  nom, le codec et l'écart estimé en % — le plus fort gain d'abord) ;
  rechoisir le critère en place inverse le sens. `trier` s'applique aux
  lignes visibles dans `_populate_table`, après le filtre : le nom garde
  l'ordre de `list_videos`, une valeur inconnue (`cle_tri` → `None` : taille
  non lue, durée nulle, SKIP sans estimation) reste en fin dans les deux sens,
  et une ligne SKIP ou « retrait DV » cochée est triée sur l'estimation de son
  réencodage forcé. Les dossiers restent en tête ; les lignes en attente
  d'analyse gardent l'ordre du dossier jusqu'à la vue finale. Le tri vit sur
  l'écran (session) ; la barre d'état le nomme hors ordre par défaut. L'ordre
  du lot (`F1`/`F2`) reste alphabétique. `O` sert aussi OpenSubtitles dans le
  choix du donneur : elle sort des lettres à sens unique (`S` est « Passer le
  fichier »).
- **Un afficheur qui montre un nom se construit en `markup=False`.** `Static`
  interprète par défaut ce qui ressemble à une balise entre crochets, et la
  convention de nommage du projet jusqu'à la v0.8.8.10 — `_[mux]`, `_[hevc]`,
  `_[av1]`, `_[hdr10]` — et ses fichiers temporaires `_[extrait]`, `.iris_premux`
  sont faits de cette syntaxe. Un nom affiché sans
  précaution y perd son suffixe, et un identifiant de profil écrit
  `[serie_basic]` disparaît en entier. Le piège est irrégulier : `_[H264]`
  survit, Rich ne consommant que ce qui ressemble à un nom de style valide.
  Les modales de confirmation font exception — elles utilisent du markup
  volontaire et échappent les noms interpolés par `rich.markup.escape`.
  `tests/test_markup.py` verrouille la liste des afficheurs concernés.
- **`TwoLineFooter`** — footer 2 lignes remplaçant le Footer natif. Ligne 1 : navigation.
  Ligne 2 : actions. `F10 Quitter` n'y figure plus depuis v0.9.3.2 : il est
  annoncé dans l'en-tête (`AideEtHeure`), visible de tous les écrans.
- **Touches retour normalisées** : `Backspace` / `Esc` sur tous les écrans.
- **Pas de palette de commandes** (v0.9.2.16, CR-139) :
  `IrisEncodeApp.ENABLE_COMMAND_PALETTE = False`. Celle de Textual (`Ctrl+P`,
  clic sur l'icône de l'en-tête) offrait « Keys », « Theme », « Quit »… en
  anglais dans les deux langues, hors du catalogue et du guide.
- **Le guide `H`** (`tui/screens/aide.py`) liste les touches de chaque écran,
  lues dans ses `BINDINGS`, avec une explication par action (`_PAR_ECRAN`).
  Depuis la v0.9.2.17 (CR-142) il couvre aussi les fenêtres ouvertes depuis les
  écrans principaux : proportion, donneur et ses pistes, OpenSubtitles, plages,
  point de repère, fiche, YouTube et chaîne, emplacements, options, clés d'API.
  Les confirmations et les listes de choix, de conduite commune, sont décrites
  une fois (section commune) et listées dans `NON_DOCUMENTES` avec leur raison ;
  `tests/test_aide.py` refuse un écran à touches qui ne serait ni documenté ni
  exclu.
- **Une touche sans effet le dit** (UX-17), son et notification : `␣` sur la
  piste audio d'origine (pistes, assistant), `+/-` ou `↵` sur le champ DV d'une
  source sans Dolby Vision ou d'un H264 qui impose le SDR (pistes), `P` pendant
  une étape mkvmerge de la file (v0.9.2.16, CR-141).
- **Un écart en pourcentage s'arrondit avant son signe** (`common.ecart_pct`) :
  « 2 Mo (-0%) » devient « 2 Mo (0%) ». Une langue `und` s'affiche « ? », comme
  une langue absente (`langue_affichee`, v0.9.2.16, CR-141).
- **`ConfirmModal`** (`tui/screens/confirm.py`) — toute confirmation passe par elle.
  Bordure `$warning` si destructif, `←/→` déplacent le focus, `↵` active le bouton
  focalisé (jamais de validation aveugle), `Esc`/`⌫` annulent.
- **Pas de `bold red`** : les alertes utilisent `bold dark_orange`.
- Les colonnes des tables sont redimensionnables (`Tab`/`Sh+Tab` pour choisir,
  `<`/`>` pour ajuster), largeurs persistées dans `config.toml`.

### 14.0 Écran Wizard — l'assistant

Écran **autonome**, et non un enchaînement des écrans existants. Il est le mode
d'entrée de l'application ; `W`, depuis l'accueil, bascule vers le parcours
libre, et le choix tient pour la session. La barre de profil affiche lequel des
deux est actif — le mode change ce que fait `↵` sur un fichier, cela doit se
lire sans avoir à l'essayer.

En mode assistant, `↵` sur un fichier ouvre le parcours. Un fichier à la fois.

**Le bandeau rappelle le fichier traité à chaque étape.** Sans lui, les quatre
écrans qui suivent le premier parlent d'un travail dont on a perdu le sujet. Le
chemin n'apporte rien — c'est le nom qui identifie — et il est tronqué au milieu
selon la largeur disponible, pour que sa fin survive (voir
`common.tronquer_milieu`).

**Le mode se lit à trois endroits**, parce qu'il commande ce que fait une touche
aussi banale que `↵` : la barre de profil (`W Assistant` / `W Manuel`), le
libellé de la touche `W` dans le footer, et **la couleur du footer**. Le manuel
garde le code couleur par défaut (`$primary-darken-2`) ; l'assistant prend
l'accent du thème (`KeyFooter.assistant`), sur l'accueil comme sur ses propres
écrans. Les noms de touches suivent : jaune sur le bleu,
**blanc sur l'accent** — deux couleurs chaudes de luminosité voisine rendaient
le footer illisible là où il compte le plus. Une couleur se remarque sans être lue — c'est le seul des trois qui ne
demande aucune attention.

| Étape | Ce qu'on y fait | Touches |
|---|---|---|
| 1 — Fichier | Le nom du fichier, ses caractéristiques, le profil actif | `↵` |
| 2 — Décision | Codec, débit et pistes conservées, sur un seul écran | `Espace` `F6` `F7` `↵` |
| 3 — Pistes externes | Présenter un donneur ; la mesure suit aussitôt ; la vérifier au recalage | `F9` `R` `D` `↵` |
| 4 — Lancer | Muxer ou encoder — **les deux toujours offerts** | `F3` `F2` `↵` |
| 5 — Terminé | Le résultat, puis retour à l'accueil | `↵` |

**`F2` sur un SKIP force l'encodage** (v0.8.9.61), comme une ligne cochée au
navigateur : la file l'aurait marqué « ignoré » (`WizardScreen._a_encoder`).
L'étape 4 annonce la décision forcée et le nom qui en sort. Un retrait du DV
part tel quel. Un débit choisi par `F7` sur ce SKIP est gardé au forçage, et
l'étape 4 le nomme (v0.9.2.14, CR-133) — il était remplacé par celui de la source.

**La piste audio d'origine ne s'écarte pas** (v0.9.2.14, CR-138) : `Espace` sur
la piste verrouillée (`AudioDecision.locked`) sonne et le dit, comme à l'écran des
pistes. On pouvait tout écarter et sortir un fichier sans son.

**Un codec choisi à la main** (`F6` ici, dans l'aperçu et l'écran des pistes,
et la coche forcée) passe par `decision.choisir_codec` : HEVC avec le DV
conservé devient `ENCODE_DV` quand `peut_reencoder_en_dv` l'accepte, et un débit
nul hérité d'un SKIP prend celui de la source — ou la cible du profil si le
débit est inconnu (`debit_source_ou_cible`, CR-19).

**Pas de H264 en HDR** (v0.8.9.113, question de la revue tranchée le
2026-10-09) — NVENC n'encode pas le H264 en 10 bits : une source HDR (PQ, HLG ou
Dolby Vision) en H264 sortait en PQ sur 8 bits, du banding dans chaque dégradé,
sans un mot. `h264_force_sdr` : H264 sur une source HDR sort en **SDR** (tone
mapping, `dv_action = SDR`), et chaque point de choix l'annonce
(`tui.common.avertir_h264_sdr` : assistant, aperçu, écran des pistes, dont la
colonne DV montre SDR). La coche forcée, qui n'est pas un choix de codec, garde
une source HDR en HEVC quelle que soit sa tranche ; la **décision automatique**
aussi depuis la v0.9.2.11 (`_decide_video_classique`, CR-118) — elle confiait un
720p HDR10 à H264 8 bits, PQ gardée, sans conversion ni avertissement. Seul un
Dolby Vision que le profil ramène en SDR peut y sortir en H264. Elle suit la **tranche** de
définition et non la hauteur (CR-16) : un 1920×800 au format scope se force en
HEVC, plus en H264 au même débit. Le libellé de décision nomme chaque codec
(`CODEC_PAR_ACTION`) : un AV1 s'affichait « → H264 » (CR-17). La conversion SDR
demande une source étiquetée (primaires et courbe) : sans étiquettes, zscale
répond « no path between colorspaces » (mesuré).

**La mesure passe par `sync.measure_external_track`**, seul point d'entrée pour
mesurer une piste externe. Il traduit le tid mkvmerge en index ffmpeg — les deux
numérotations se ressemblent assez pour qu'on les confonde, et une mesure lancée
sur le mauvais flux échoue sans dire pourquoi. Le défaut s'est produit deux fois
avant que la traduction ne soit centralisée. Une jauge suit l'avancement, chaque
piste occupant sa part : plusieurs minutes sans retour se lisent comme un blocage.

**La mesure ne se demande pas.** Une piste greffée sans recalage est une piste
décalée : il n'y a rien à arbitrer. L'audio est mesurée dès l'ajout, et son
décalage reporté sur les sous-titres du même donneur par
`muxer.propager_recalage()` — leur bon décalage *est* le sien. Une mesure
refusée laisse le décalage à zéro et le dit, plutôt que d'appliquer un candidat
non confirmé.

**Une mesure à vérifier se vérifie au recalage** (v0.9.0.6, IE-142). Un refus,
ou une mesure acceptée mais non sûre (`SyncResult.sure` faux, ou `warning`
posé), ajoute « `R` pour vérifier » à la note de l'étape 3 — la mesure non sûre
était jusque-là appliquée sans un mot. L'assistant garde le dernier résultat de
chaque piste (`WizardScreen._resultats`) ; `R` ouvre `SyncScreen(decision,
assistant=True, mesures=…)`, qui le reprend sans remesurer
(`_reprendre_mesure` : refus d'abord, curseur posé sur la piste, candidat `F` et
plages `G` armés comme après une mesure faite sur place). Dans ce parcours,
`check_action` refuse `F1`, `F2`, `F3` et `F9` et le pied de page ne les annonce
pas : ajouter et lancer restent à l'assistant, qui mesure ce qu'on ajoute. Au
retour, un résultat n'est gardé que si sa piste est restée dans l'état où la
mesure l'a laissée (`MEASURED` si acceptée, `NONE` si refusée).

**Les deux lancements sont toujours proposés.** `↵` prend le recommandé — mux si
rien n'est à réencoder mais qu'il y a à greffer, encodage sinon — et `F3` / `F2`
forcent l'autre. Un retrait du Dolby Vision n'est pas « rien à réencoder » : le mux
recopierait la vidéo RPU compris, en MKV Dolby Vision (CR-85) ; il part par la file,
qui greffe elle-même (`_muxable` ne vaut que pour un SKIP). Un mux sans piste externe est refusé avec sa raison, pas
exécuté à vide.

**Ce qu'on retire, c'est la navigation, jamais l'information.** Un assistant qui
déciderait en silence remplacerait un doute de manipulation par un doute de
contenu, qui ne se voit qu'après l'encodage. L'étape 2 nomme donc le fichier
produit, et chaque étape montre ce qu'elle a décidé.

**Aucun donneur n'est cherché automatiquement.** Les conventions de nommage des
releases sont sans limite, et un mauvais appariement est *silencieux* — il ne se
découvre qu'à l'écoute. C'est l'utilisateur qui présente le fichier, s'il y en a
un.

**Les bindings sont tous `priority=True`** : un `DataTable` étouffe les touches
avant le système de bindings (voir l'avertissement en tête de `tui/mixins.py`).

### 14.1 Écran Browser — navigation fichiers

```
┌─ IRIS ENCODE ────────────────────────────────── 14:22 ─┐
│ D:\Videos  ·  2/4 sélectionnés  ·  Col : Résol.  </>   │
│                                                         │
│ W Manuel │ F4 🎬 Série 🎬 • N standard • 1080p 2500k    │
│ HD audio non · Ctrl+U Agrandir SD non · X sources gardées│
│ ⏳ Analyse en cours… 2 / 4                              │
├─ ──┬─ Fichier ──────┬─ Taille ─┬─ Résol. ──┬─ Durée ─┬─ Débit ─┬─ Codec ─┬─ Dolby V. ─┬─ Décision ─┬─ Estim. (Δ%) ─┬─ ETA ─┬─ Audio ─────┤
│    │ 📁 Films/      │          │           │         │         │         │            │            │               │                │             │
│[x] │ 🎬 film1.mkv   │   8,4 Go │ 3840x2160 │ 2:05:12 │ 25000k  │  hevc   │  DV:P8.1   │  → HEVC    │ 2,1 Go (−75%) │     0:38:12    │ TrueHD 7.1  │
│[ ] │ 🎬 film2.mp4   │   1,1 Go │  720x480  │ 1:32:00 │   900k  │  h264   │  —         │  ← SKIP    │       —       │        —       │ AAC 2.0     │
│[x] │ 🎬 film3.avi   │   2,3 Go │ 1280x720  │ 0:52:00 │  3200k  │  vp9    │  —         │  → H264    │ 1,2 Go (−48%) │     0:04:51    │ AC3 5.1     │
├────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ Space Sélect  a Tout / Aucun  Enter Ouvrir  w Mode  t Pistes  v Visualiser  r Encoder le dossier  j Joindre  i Fiche  Ctrl+D Supprimer            │
│ Back Remonter  Home/End/PgUp/PgDn  F1 Aperçu  F2 Encoder  F4 Profil  F5 Gérer  Sh+Tab/Tab Col  < Rétrécir  > Élargir                              │
└────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

La barre d'état coupe le chemin au milieu (`tronquer_milieu`) pour laisser voir
les compteurs : un chemin long les poussait hors de l'écran, et à 80 colonnes il
restait seul (v0.9.2.16, CR-141).

#### Touches

| Touche | Cible | Action |
|---|---|---|
| `↑` `↓` `PgUp` `PgDn` `Home` `End` | — | Navigation |
| `Espace` | fichier | Sélection unitaire |
| `A` | — | Bascule tout / aucun (v0.9.3.2, remplace `A` et `N`) : coche tous les fichiers affichés, sauf les sorties de l'application ; décoche tout si c'est déjà fait |
| `N` / `Ctrl+U` / `X` | — | Niveau du preset, agrandissement des SD, suppression des sources (confirmée) — choix de session, § 6.3 (v0.9.3.17) |
| `B` | — | Mode manuel : options du preset pour la session, ou « Enregistrer comme profil » (§ 6.3, v0.9.3.17) |
| `↵` | dossier | Entrer |
| `↵` | fichier | Ouvre `TracksScreen` |
| `⌫` | — | Remonter au parent |
| `V` | fichier | Visualiser dans mpv |
| `Ctrl+D` | fichier | **Supprimer le fichier**, après confirmation |
| `F1` | sélection | Aperçu |
| `F2` | sélection | Encoder |
| `R` | dossier | Encoder le dossier (récursif) |
| `F4` | — | Choisir le profil actif |
| `F5` | — | Gérer les profils |
| `J` | sélection | **Joindre les parties cochées** en un fichier unique (§ 9bis) |
| `I` | fichier | Fiche du film : AlloCiné, `Tab` bascule sur IMDB |
| `U` | — | **Télécharger une vidéo YouTube** (§ 9.9), aussi depuis la liste des volumes |
| `F10` | — | Quitter |

**Ce que l'accueil montre, et d'où** (v0.8.9.119, IE-135 2/3) :

- **Les chemins tels que l'utilisateur les connaît.** `FileNavigator` normalise
  par `os.path.abspath`, jamais par `resolve()`, qui remplace la lettre d'un
  lecteur réseau ou `subst` par sa cible (mesuré : `Z:\Films` devenait le chemin
  visé) — fil d'Ariane, sorties et `⌫` suivaient ce chemin-là (CR-68).
- **Un fichier illisible reste dans la liste**, grisé, « illisible : <cause> »
  (dernière ligne de l'erreur d'analyse), jamais cochable ; la barre d'état les
  compte. Il disparaissait sans un mot, et un dossier dont tout échouait se
  disait vide (CR-75).
- **L'espace des volumes se mesure dans le worker** (`_load_directory`) :
  `disk_usage` d'un NAS en veille figeait l'écran de démarrage (CR-78). Les
  lecteurs réseau portent « … » et se remplissent chacun dès sa réponse
  (`_mesurer_reseau`, un fil `daemon` par lecteur) : un serveur muet ne retient
  ni la liste, ni les autres, ni la sortie d'IRIS (v0.9.3.42, IE-221).
- **`R` sur une ligne de fichier** le dit, au lieu de ne rien faire (UX-17,
  CR-102).

**`on_key` d'un écran : pas de `super().on_key`.** Textual appelle l'`on_key` de
chaque classe de la MRO, mixins compris ; l'appel en plus faisait traiter deux fois
`PgUp`/`PgDn` (pistes, recalage : deux pages). Pour retenir un mixin sur une touche
que l'écran consomme : `event.prevent_default()` (règle remplacée le 2026-10-09,
CR-80).

**Une touche de fonction, un seul sens** (v0.8.9.18, UX-07). Sur tous les
écrans : `F1` dry-run, `F2` action principale (encoder ; joindre sur l'écran
de collage, valider un ancrage), `F3` muxer, `F4` profil, `F5` gérer les
profils, `F6` codec, `F7` débit, `F8` suppression de la source, `F9` piste
externe, `F10` quitter. Une action propre à un écran prend une lettre —
l'accueil `R`, `J`, `I`. `tests/test_touches.py` tient la table.
Les lettres `M` (Mesurer), `S` (Passer le fichier), `A` (Tout), `F`
(Forcer), `G` (Plages) et `O` (OpenSubtitles) n'ont qu'un sens dans toute
l'application (v0.8.9.19, UX-12).

**Majuscule ou minuscule, même effet** (v0.9.2.6). Textual nomme « W » la
touche Maj+w (ou w sous Verr. Maj.), et une liaison sur « w » ne la voyait
pas. `IrisEncodeApp._check_bindings` rejoue la minuscule (`lettre_minuscule` :
« W » ou « shift+w » → « w ») quand rien ne répond à la majuscule, dans les
deux passes (prioritaire et normale). Une saisie focalisée garde la lettre
telle que tapée : Textual retire déjà de la chaîne des liaisons les touches
qu'elle consomme (`check_consume_key`). `tests/test_touches_majuscules.py`.

`F1`/`F2` sans rien de coché : notification d'avertissement, qui dit comment
cocher (v0.8.9.11). Même chose pour `F2` du dry-run quand aucune ligne retenue
n'est à réencoder.

**Ligne forcée** (v0.8.9.12) — une ligne `SKIP` ou `STRIP_DV` cochée part en
réencodage par `force_skip_to_encode()`. `_row_cells()` rend alors la décision
forcée, en `bold dark_orange`, avec l'estimation et l'ETA qui vont avec ;
`_update_row_check()` redessine la ligne entière pour ces deux actions, et la
coche (`Espace`, `A`) le notifie. Une source Dolby Vision forcée sous un profil
`dolby_vision = "dv"` part en `ENCODE_DV` (§ 7.4) quand `peut_reencoder_en_dv`
l'accepte, au débit de la source ; sinon en copie du flux, suffixe `.dv-iris`
(v0.8.9.59). Un débit posé à la main sur le SKIP (`F7` de l'assistant ou de
l'écran des pistes) est gardé : sans réencodage, une décision n'en porte aucun,
et celui-là vient de l'utilisateur (v0.9.2.14, CR-133).

**Retour d'un encodage** (v0.8.9.8) — `RunScreen` inscrit ses statuts dans
`app.lots_encodes` au montage. `BrowserScreen.on_screen_resume()` les consomme :
les sources réussies quittent la sélection (`sources_reussies()`), la vue est
relue. Un fichier en échec ou interrompu reste coché. Pendant un lot, la vue
n'est relue que lorsqu'une **nouvelle** réussite est apparue
(`_reussites_vues`) : un retour d'écran sans changement sur le disque ne
relance pas un ffprobe par fichier (v0.8.9.97, CR-74).

**La décision d'un fichier** (v0.8.9.97, IE-123) — l'accueil est le seul
propriétaire de ses `FileDecision`. L'écran des pistes reçoit une **copie**
(`deepcopy`) qui ne remplace la décision qu'au retour d'une sélection : `⌫`
n'en garde rien, pas même un profil changé par `F4` (CR-81) ; l'aperçu `F1`
travaille sur des copies, que seul `F2` met en file (CR-88). L'assistant,
parcours guidé, garde ses choix sur la décision elle-même ; la ligne est
redessinée à son retour (`_redessiner`, CR-87). Ce que l'utilisateur règle à la
main — profil propre au fichier, codec et débit, suppression de la source,
pistes greffées — est noté au retour de ces écrans dans un registre
(`decision.Reglages`, `reglages_explicites`, `BrowserScreen._retenir`) et
réappliqué après chaque `decide` du scan (`appliquer_reglages`), comme les
sélections de pistes : un rescan ne le perd plus (CR-74). La vidéo se compare à
la décision automatique du profil du fichier ; un profil supprimé entre-temps
rend la main au profil actif. Les fichiers confiés à la file ne se décochent
qu'une fois en file : renoncer au dossier de sortie ne décoche rien
(`app.encoder(…, apres=…)`, CR-76). Des options enregistrées depuis la gestion
des profils font relire le dossier au retour (CR-98).

**Nom de sortie annoncé** — l'assistant affiche `decision.sortie_prevue()` :
le nom que la file donnerait, numérotation comprise, **sans le figer** ; il ne
se fige qu'au lancement (`resoudre_sorties`). Un nom figé à l'étape 1 restait
`.mp4` après une greffe ASS qui imposait le Matroska, et ffmpeg refusait
(CR-84). Après un mux, l'assistant juge le résultat sur le rendu de
`MuxScreen` et le fichier que mkvmerge a écrit, pas sur la décision adoptée
(CR-15).

**Un SKIP muni de greffes est un mux** (v0.8.9.97, CR-82) — dans la file,
`_a_muxer(dec)` (SKIP, pistes externes, pas un titre de disque) lance
`RunScreen._muxer` : `build_mux_command` vers `output_path`, code 0 ou 1 de
mkvmerge accepté, sortie partielle effacée sur échec. Il finissait « ignoré »
sans rien écrire quand `F2` partait de l'écran des pistes.

#### Démarrage virtuel

L'application démarre en mode virtuel (`start_virtual=True`) : la première vue liste les
volumes disponibles (icône 💾), pas un chemin fixe. **Un dossier passé en argument**
(`launch.bat D:\Films`, `python main.py D:\Films`) **s'ouvre directement**
(`IrisEncodeApp(ouvrir_dossier=True)`) ; il était vérifié puis sans effet, contre son
aide (v0.8.9.121, CR-73). Normalisé par `os.path.abspath`, comme la navigation (CR-68).

#### Dossiers masqués (v0.9.3.25)

`FileNavigator.list_subdirs()` écarte les dossiers dont le nom finit par
`.trickplay` (sans casse) : les vignettes que Jellyfin range à côté de chaque
vidéo (§ 14.7), où il n'y a rien à encoder. Un fichier de ce nom n'est pas
concerné, ni un dossier nommé `trickplay` tout court. Le scan récursif (`R`,
`scan_directory_recursive`) n'y entre pas non plus, comme dans la corbeille
et les dossiers système (CR-130). Constante `TRICKPLAY` dans `core/scanner.py`.

#### Emplacements — partages réseau nommés (v0.9.1.14, IE-161 ; gestion v0.9.1.15, IE-162)

`core/emplacements.py`. Les blocs `[[emplacements]]` de `config.toml` (§ 5) —
`libelle`, `chemin` — se listent **sous les volumes** (`FileNavigator.emplacements`,
ajoutés à `list_subdirs()` en mode virtuel), icône 🌐, libellé puis chemin grisé.
Une entrée sans libellé ou sans chemin est écartée et journalisée. Le fil d'Ariane
remplace la racine par le libellé (`fil_d_ariane` : « Films › Saison 1 ») ; `⌫` à
la racine d'un partage retombe sur l'accueil (pathlib : la racine `\\srv\partage\`
est son propre parent). La barre d'état compte volumes et emplacements séparément.

- **Identité** : jamais dans `config.toml`. Elle vit dans le Gestionnaire
  d'identifiants Windows sous le nom du serveur (`cmdkey /add:<serveur>
  /user:<compte> /pass`) ; le client SMB s'en sert de lui-même.
- **Connexion** : `connecter()` dans le worker de scan (`BrowserScreen._connecter`,
  avant le listage), par `WNetAddConnection2W` sans lettre de lecteur, sans compte
  ni mot de passe, `CONNECT_TEMPORARY`. Rien n'est fait si la session est déjà
  connectée au partage (`connexions_existantes()` : `WNetOpenEnumW`,
  `RESOURCE_CONNECTED`). La connexion vaut pour la session Windows : ffmpeg,
  mkvmerge, dovi_tool et mpv lisent le chemin UNC sans rien de plus.
- **Refus** : `ConnexionRefusee(code, message)` ; la cause en clair (5, 53, 67, 86,
  1203, 1219, 1222, 1326, 1327, 1330, 1331, 1909, 2202 ; sinon « erreur Windows N »)
  est notifiée et l'accueil revient. **1219** : Windows n'admet qu'un compte par
  serveur — `10.0.0.10` et `nas` comptent cependant pour deux.
- **Espace libre** d'un partage : mesuré seulement s'il est déjà connecté
  (`_mesurer_volumes`) — le mesurer avant tenterait une connexion, et attendrait
  un serveur éteint.
- **Sortie** : `main.py` appelle `deconnecter_tout()` après `app.run()` (bloc
  `finally`) : `WNetCancelConnection2W` sans forcer, sur les seules connexions
  ouvertes par IRIS. Un partage encore utilisé ailleurs reste connecté.
- Hors Windows : aucune connexion ; le chemin doit être monté.

**Gestion** (v0.9.1.15, IE-162) — `E` sur la liste des volumes
(`BrowserScreen.action_emplacements`, sans effet dans un dossier ; annoncée par
`_RACCOURCIS_VOLUMES`, binding `show=False`) ouvre `tui/screens/emplacements.py` :

- `EmplacementsScreen` : la liste (libellé, chemin, compte du serveur ou
  « session Windows »). `Inser` ajoute, `↵` modifie, `Ctrl+D` supprime après
  `ConfirmModal` — l'identité du serveur reste dans Windows. Au retour, si
  quelque chose a changé, l'accueil relit `config.toml` et se reconstruit.
- `EmplacementForm` : libellé, chemin, compte, mot de passe (masqué).
  `valider()` refuse un libellé vide ou déjà pris (sans casse), un chemin vide,
  déjà pris, ou un `\\serveur` sans partage. Une note sous les champs dit que
  le compte vaut pour **tout le serveur**, quels emplacements le partagent, et
  le compte enregistré.
- **Règle de l'identité**, comparée au compte enregistré pour le serveur du
  chemin saisi : compte saisi différent, ou mot de passe saisi → mot de passe
  exigé, puis `enregistrer_identite` ; compte vidé alors qu'il en existe un →
  `retirer_identite` ; sinon rien. Après un changement, `deconnecter_serveur`
  coupe les connexions d'IRIS à ce serveur pour que la suivante prenne la
  nouvelle identité. L'identité s'écrit **avant** `config.toml` : un refus de
  Windows laisse tout en l'état.
- **Gestionnaire d'identifiants** (`advapi32`) : `CredWriteW`,
  `CRED_TYPE_DOMAIN_PASSWORD`, cible = nom du serveur, `CRED_PERSIST_LOCAL_MACHINE`
  (comme `cmdkey /add`, sans itinérance) ; `CredReadW` ne rend que le nom du
  compte ; `CredDeleteW` (introuvable = rien à faire).
- **Tester la connexion** (v0.9.1.16) : bouton et `Ctrl+T` du formulaire,
  `essayer(chemin, compte, mot_de_passe)` dans un worker. Même règle de mot de
  passe qu'à l'enregistrement ; sans mot de passe saisi, ni compte ni mot de
  passe ne sont passés (identité enregistrée, sinon celle de la session).
  `WNetAddConnection2W` avec les identifiants saisis, lecture du dossier,
  puis `WNetCancelConnection2W` de ce que l'essai a ouvert — même en cas
  d'échec de lecture. Partage déjà connecté : ni ouverture ni coupure, le
  constat dit qu'un autre compte ne peut s'essayer. Rien n'est enregistré.
  Dossier local, ou hors Windows : `os.path.isdir` seul. Les causes se
  ponctuent une fois (`_cause` : une cause qui pose une question garde son
  « ? »).
- **Hors Windows** (`SMB_WINDOWS` faux) : la note du formulaire dit que le
  partage doit être monté et que compte et mot de passe ne servent pas ;
  l'enregistrement n'écrit aucune identité.
- `ecrire()` enregistre un partage sans barre finale (`\\nas\films`) et garde
  celle d'un lecteur (`E:\` — `E:` désignerait le dossier courant du lecteur).

#### Colonnes

| Colonne | Clé config | Contenu |
|---|---|---|
| *(check)* | — | `[x]` / `[ ]` |
| Fichier | `fichier` | 🎬 nom (tronqué avec `…`) |
| Taille | `taille` | taille source |
| Résolution | `resolution` | `WxH` |
| Durée | `duree` | `H:MM:SS` |
| Débit | `debit` | `NNNNk` |
| Codec | `codec` | codec vidéo |
| Dolby V. | `dolby_vision` | `DV:P8.1` ou `—` |
| Décision | `decision` | `→ HEVC` (coloré) |
| Estim. (Δ%) | `estim` | taille de sortie estimée + delta |
| ETA | `temps_estim` | durée d'encodage estimée |
| Audio | `audio` | résumé des pistes conservées |

Code couleur décision : table unique `core.decision.Emphase` (§ 8.3) — le cas
ordinaire ne porte aucune couleur, le vert dit « sans réencodage », le
`dark_orange` gras est réservé aux alertes.

**La colonne Estim. porte un dégradé continu** centré sur le gris : tant que
la cellule affiche un écart de 5 % au plus (valeur arrondie, `_SEUIL_NEUTRE`),
elle est grise (`rgb(138,138,138)`). Au-delà, la teinte se lit d'emblée : un
gain part du vert clair (`rgb(120,200,120)`) vers le vert vif
(`rgb(0,230,60)`), atteint à −100 % ; une sortie plus grosse que sa source part
de l'orange clair (`rgb(255,190,90)`) vers l'orange sombre des alertes
(`rgb(255,135,0)`), atteint à +100 % et conservé au-delà. La progression entre
le seuil et la borne est **logarithmique** (`log1p(20·x) / log1p(20)`,
`_COURBURE`) : un écart de −30 % fait déjà plus de la moitié du chemin.
Interpolation RGB, bornes `_DEGRADE_GAIN` / `_DEGRADE_PERTE`.

C'est une **exception assumée** à la table d'emphases : le vert y dit « traité
sans réencodage », et il dit ici « la sortie est plus petite ». Sur une même
ligne, le vert de la colonne Décision et celui d'Estim ne parlent donc pas de la
même chose. L'exception vit dans une seule fonction, `_teinte_estimation()` ;
aucune autre couleur n'est écrite en dur dans cet écran.

Une ligne dont la vidéo est **recopiée** — remux, retrait de RPU, Dolby Vision
conservé — reste hors du dégradé : sa sortie pèsera la taille de la source,
l'écart vaut zéro ; elle s'affiche en `dim`, sans pourcentage, pour un cas où
rien n'est recalculé. Le prédicat
`_sortie_recopiee()` sert à la fois l'estimation et la couleur.

#### Les sorties de l'application restent visibles

Jusqu'à la v0.8.8.3, `deja_produit()` écartait de la vue tout fichier portant un
suffixe d'encodage : un film encodé la veille disparaissait de l'écran, et rien
ne distinguait « déjà produit » de « jamais existé ». `FileNavigator.list_videos()`
ne filtre plus — la ligne est là, **grisée d'un bloc**, toutes ses colonnes
renseignées comme les autres (le ffprobe est fait ; le prix est un temps
d'analyse doublé sur un dossier entièrement traité).

La colonne Décision garde la **vraie** décision, `→ HEVC` ou `← SKIP` : la ligne
part à l'encodage comme n'importe quelle autre, et un libellé « déjà traité »
mentirait sur le contenu du lot. Seul le gris dit « ceci vient d'ici ». La case
à cocher n'est pas grisée — sinon on ne verrait plus si la ligne est prise.

`Espace` la coche, `F1`/`F2` l'encodent. Seul `A` (tout sélectionner) l'ignore :
il coche « tout ce qu'il y a à faire ici », et une sortie n'en est pas. Le
filtre reste entier dans `core/scanner.py`, qui alimente le scan récursif et les
lots automatiques — c'est là qu'il protégeait vraiment (§ 15.2).

#### Suppression d'un fichier (`Ctrl+D`)

Disponible uniquement sur une ligne **fichier**. Ouvre `DeleteConfirmModal` (nom, taille,
dossier, annexes Jellyfin qui partiront avec lui, avertissement), focus initial sur
*Annuler*.

À la confirmation, le fichier est **définitivement supprimé** (pas de corbeille), avec
ses annexes Jellyfin (§ 14.7, mêmes règles qu'après un encodage), et sa
ligne retirée sans re-scanner le dossier. Si le dossier se vide, la vue est reconstruite
pour afficher le placeholder.

> Sous Windows, mpv garde un verrou sur un fichier ouvert : enchaîner `V` puis `Ctrl+D`
> sans fermer mpv fait échouer la suppression. Le message d'erreur est affiché en barre
> d'état.

#### Barre de profil actif (2 lignes)

**Ligne 1 :** `[F4]` + `🎬 NOM_PROFIL 🎬` · `1080p Nk` · `4K→1080p` ou `4K Nk` (vert) ·
`DV hdr10/dv/sdr` (coloré) · `preset`
**Ligne 2 :** `HD audio oui/non` · `⚠ SUPPRESSION` si `delete_source`

`#profile-bar` fait 3 lignes de haut : sa bordure basse en prend une. À 2, la
seconde ligne n'était jamais dessinée (v0.9.2.14, CR-135).

Couleurs DV : `hdr10` → jaune · `dv` → vert · `sdr` → `bold dark_orange`.

#### Scan progressif

Un pool de 4 workers scanne les fichiers en parallèle (ffprobe est I/O bound). Un compteur
d'époque invalide les résultats d'un scan devenu obsolète si l'utilisateur navigue
entre-temps.

Depuis la v0.9.0.3, l'entrée dans un dossier vide la table aussitôt (`_refresh_view`) et
montre une jauge indéterminée pendant le listage (`os.scandir`, une seule passe par
liste). Dès le listage, `_populate_table` pose les sous-dossiers et une ligne **en
attente** par fichier (`_ROW_TYPE_ATTENTE` : nom grisé, `…` en Décision ; aucune action ne
la prend). Les workers déposent leurs résultats dans un `_Releve` ; une minuterie de
l'écran (`_relever_analyse`, toutes les 0,25 s) les reporte sur place dans la table
(`_lignes_analysees` : `update_cell`, ligne retirée si le filtre la masque, illisible
grisée) et avance la jauge à droite de la notice (`#scan-count` « ⏳ Analyse en cours…
3 / 12 », `#scan-bar`). La vue finale reconstruit la table dans l'ordre définitif
(illisibles en fin de liste, coche du titre principal d'un disque) en gardant le curseur
sur la ligne où l'utilisateur l'a posé, puis masque la jauge. La notice reste libre pour le
chemin du fichier survolé, pendant l'analyse comme après.

Deux chargements peuvent se chevaucher (entrer dans un dossier pendant qu'un
autre se charge) : `_load_directory` publie son `_Releve` sous
`_verrou_releve`, et seulement s'il est plus récent que celui en place
(v0.9.2.4, IE-182). Un chargement périmé et plus lent écrasait le relevé
courant ; `_relever_analyse`, qui ne relève que l'époque courante, ne reportait
plus rien jusqu'à la vue finale · `tests/test_accueil_chargements_croises.py`.

Depuis la v0.9.2.2, une **seconde passe** suit la vue finale : l'analyse
d'entrelacement des sources SD (§ 8.1, « Hors du listage, gardée sur
disque »), jauge « Analyse de l'entrelacement… n / N ». Les lignes restent
utilisables ; `F1`, `F2`, `T` et l'assistant attendent leurs fichiers
(`_apres_entrelacement`).

#### Encoder le dossier (`R`)

Disponible uniquement sur un **dossier**. `RecursiveConfirmModal` affiche le répertoire
et le profil actif, puis lance un scan récursif illimité et un aperçu sur les fichiers à
encoder (SKIP exclus). Décisions automatiques, aucune sélection de pistes. La barre
d'état compte les fichiers analysés (« Analyzing… n / total », § 15.2).

Un seul scan à la fois (v0.9.2.13, CR-128) : `R` pendant un scan le dit et ne
propose rien. L'aperçu ne s'ouvre que si l'accueil est au premier plan ; fini
pendant qu'on est ailleurs (pistes, modale, vue des encodages), le résultat est
gardé — dossier, profil, décisions — et une notification le dit : `R` sur le
même dossier, avec le même profil actif, ouvre l'aperçu sans tout réanalyser.
Une exception du scan s'affiche dans la notice au lieu de fermer l'application.

### 14.2 Écran Tracks — pistes et décision vidéo

Un `DataTable` à quatre sections : **VIDÉO**, **AUDIO**, **SOUS-TITRES**, **EXTERNES**.

```
┌─ Pistes — film1.mkv    Profil: [cinema_4k_hd] · Audio: 2/3 · Sous-titres: 1/1 ──┐
│ ── VIDÉO ──────────────────────────────────────────────────────────────────────  │
│ ✎ HEVC  0:v:0  hevc  3840x2160  DV:P8.1   ◄→ HEVC► · ◄12000 kbps► · ◄HDR10►     │
│ ── AUDIO ──────────────────────────────────────────────────────────────────────  │
│ [x]  0:a:0 ⚑   truehd  7.1  fre  défaut          → copie                         │
│ [x]  0:a:1     ac3     5.1  fre  sélectionné     → copie                         │
│ [ ]  0:a:2     dts     5.1  deu  exclu           —                               │
│ ── SOUS-TITRES ────────────────────────────────────────────────────────────────  │
│ [x]  0:s:0   hdmv_pgs  image  fre  défaut        → copie MKV                     │
│ ── EXTERNES ───────────────────────────────────────────────────────────────────  │
│ [x]  film.VF.mka  ac3  5.1  fre  « VF »          −2450 ms (mesuré)               │
│ [ ✓ ] Valider la sélection                                                        │
├──────────────────────────────────────────────────────────────────────────────────┤
│ Space Sélect  Enter Valider  F1 Aperçu  F2 Encoder  F4 Profil  F6 Codec F7 Débit │
│ F8 Suppr./garder source   F9 Piste externe   Back Retour                         │
└──────────────────────────────────────────────────────────────────────────────────┘
```

#### Ligne VIDÉO — édition inline

Champs éditables : **action** (codec), **bitrate**, **DV**, **original**
(`delete_source`).

| Raccourci | Effet |
|---|---|
| `←` / `→` | Cycle entre les champs éditables (◄ actif ►) |
| `+` / `-` | Change la valeur du champ actif |
| `↵` | Ouvre `ValuePickerScreen` pour le champ actif |
| `F6` | Picker codec |
| `F7` | Picker débit |
| `F8` | Toggle suppression / conservation de la source |

| Champ | Valeurs |
|---|---|
| action | ENCODE_HEVC · ENCODE_H264 · ENCODE_AV1 · SKIP |
| bitrate | 500 … 12000k |
| bitrate (AV1) | 300 … 6000k |
| dv | HDR10 · DV · SDR |
| orig | Session (suivre, touche `X` de l'accueil) · Garder · Supprimer |

Un `✎` dans la colonne check signale un override actif. La colonne **Source** affiche le
sous-profil DV connu. ⚠ si HDR10 quality demandé sans `dovi_tool`.

La ligne tient sur deux lignes (v0.9.2.14, CR-136) : codec, proportion, débit,
définition et conteneur sur la première ; DV et original sur la seconde — sur une
seule, ces deux champs sortaient de l'écran à 160 colonnes. Sans réencodage (SKIP,
retrait du DV, remux), le débit s'affiche `—` ; un codec choisi sur un SKIP montre
le débit que l'accueil lui donnera (`choisir_codec` : celui de la source).

Sous la table, le bandeau d'aide (`#hint-bar`, `height: 2` : sa bordure prend une
ligne) donne les touches de la ligne courante — champs sur la ligne vidéo,
sélection sur une piste.

#### Pistes AUDIO / SOUS-TITRES

`Espace` bascule la sélection (piste audio 0 verrouillée — ⚑). Décision affichée par
piste : `→ copie` / `→ aac 192k` / `—`. Sous-titres : `→ copie <conteneur>`, le
conteneur réel de la sortie (`output_container`) — « copie MP4 » s'affichait aussi
pour un MKV (CR-83). Toutes sélectionnées par défaut. La raison « défaut » suit le
drapeau de la source (`SubtitleTrack.default`), que la sortie garde, et non la
position de la piste.

Chaque bascule reconstruit la table sur la sélection en cours (`_apercu`, v0.9.2.14,
CR-136) : la décision recalculée comme l'accueil le fera au retour (`decide_audio`
sur les pistes cochées, `subtitle_indices`, `ajuster_remux`). Le motif, la cible, le
conteneur des sous-titres et celui de la ligne vidéo suivent la case.

`F4` (autre profil) refait la décision entière — vidéo, audio, sous-titres selon
`subtitle_languages` — et les cases repartent de cette décision (v0.9.2.14, CR-132).

#### `F9` — ajouter une piste externe

Ouvre `DonorPickerScreen` (§ 14.3). Au retour, les pistes choisies rejoignent la section
EXTERNES et l'écran de recalage s'ouvre.

### 14.3 Écran DonorPicker — choix du donneur

Deux temps dans le même écran :

1. **Fichier donneur** — navigation dans le dossier courant. Le fichier cible est exclu
   de la liste.
2. **Pistes du donneur** — listées via `mkvmerge -J`. `Espace` sélectionne, `↵` valide.
   Sélection multiple dans le même fichier ; plusieurs donneurs s'enchaînent sans quitter
   l'écran.

### 14.4 Écran Sync — recalage

Une piste externe = une ligne. Champs éditables par ligne : **décalage**, **étirement**,
**langue**, **nom**, **défaut**, **forcé**.

**Le bandeau porte deux choses distinctes.** Sa première ligne dit ce que sait faire le
champ sous le curseur, et ne s'efface jamais ; les suivantes portent le message du
moment. Les deux partageaient un seul emplacement, et le message gagnait : les touches
d'édition disparaissaient sur un avertissement de langue — l'état d'arrivée quand une
piste en manque — comme sur un compte rendu de mesure, c'est-à-dire dans les deux
situations où l'on vient justement régler une valeur. Le pied de page ne les porte pas
non plus : elles y sont `show=False` faute de place. Une capacité réelle ne se signalait
donc nulle part, et a été rapportée comme absente.

La ligne est propre au champ : seul le décalage a trois pas, les autres font défiler
leurs valeurs — y annoncer un pas en millisecondes serait faux.

| Touche | Action |
|---|---|
| `←` / `→` | Champ précédent / suivant |
| `Ctrl+↑` / `Ctrl+↓` | ±10 ms sur le champ décalage — pas fin, pour finir d'approcher une mesure |
| `+` / `-` | ±100 ms sur le champ décalage |
| `Shift+↑` / `Shift+↓` | ±1 s |
| `↵` | Ouvre la liste des valeurs du champ courant |
| `M` | **Mesure automatique** (§ 10) |
| `F` | Applique le candidat mesuré |
| `R` | **Point de repère** — mesure guidée par une réplique, quand la mesure libre ne conclut pas |
| `G` | **Plages détectées** (§ 10.4) — lecture seule |
| `P` | **Applique les plages** à la piste sous le curseur — `.srt` réécrit (§ 10.5) ou piste audio rallongée et réencodée (§ 10.6). Le fichier produit devient la source, avec un décalage nul |
| `V` | **Visualiser dans mpv**, piste greffée et décalage appliqué |
| `K` | **Extrait de contrôle** réellement muxé |
| `C` | Copie le décalage d'une autre piste externe → `sync_origin = COPIED` |
| `D` | Retire la piste |
| `F1` | Aperçu |
| `F2` | Encoder (ffmpeg absorbe les pistes, § 9.6) |
| `F3` | **Muxer** (mkvmerge) |
| `F9` | Ajouter une autre piste |
| `⌫` / `Esc` | Retour sans muxer — l'état reste dans le `FileDecision` |

**Sortie d'une piste non recalée** (v0.9.3.31, F9 de la cinématique du
2026-12-11). `muxer.pistes_non_recalees` rend les pistes greffées d'origine
`NONE` : jamais mesurées, ou dont la mesure a été refusée — un refus ne laisse
pas d'autre trace. `common.confirmer_greffes` demande alors confirmation
(`ConfirmModal`, focus sur « Revenir ») en les nommant, **avant** tout
changement d'écran. Elle est appelée par `confier_a_la_file` (F2 du recalage,
de l'assistant, de l'aperçu), par `F2` de l'accueil (`BrowserScreen._confier`),
par `F3` du recalage et par le mux de l'assistant, dont l'étape 4 affiche aussi
« ⚠ N pistes greffées non recalées ». `K`, `V` et `F1` restent libres : ce sont
des contrôles. Une piste juste à 0 ms se confirme, ou se touche (`+` puis `-`)
pour passer en `MANUAL`.

**Refus par piste** (v0.9.3.32, F1 à F7 de la cinématique). La dernière mesure
vit sur la piste (`ExternalTrack.mesure`, hors comparaison), plus dans l'écran :
`_candidate` et `_segments`, uniques pour l'écran, disparaissent.
`refus_en_attente` (origine `NONE` et mesure refusée) affiche « refusé » dans
la colonne Origine et, curseur sur la piste, le bandeau montre
`message_refus` : deux lignes du compte rendu, puis `recours`, choisi par
`SyncResult.cause` (`Cause` : montage → `P`/`G` ; peu de répliques → `C` ;
saturation → `F` ; peu de parole → `V` ; sans alignement → `R` et `F` pour un
sous-titre, `F` pour une audio ; rien à mesurer — `floor` resté à 0, aucune
corrélation — → `C` ou la main ; désaccord avec le point de repère, drapeau
`anchor_mismatch` → `R`). `F` force le candidat de la piste sous le curseur,
sauf si `candidat_utile` est faux (rien à mesurer, désaccord) ; le compte rendu
d'un refus sans corrélation n'affiche plus de candidat. `G` et `P` prennent
les plages de la piste, sinon celles d'une piste du même
`fichier_donneur` — l'audio d'abord. `P` pose `donneur` avant de remplacer
`source_path` par la piste fabriquée, refuse les plages d'un autre donneur et
ne refait pas une piste qui a déjà un `donneur`. Un message du bandeau est
rattaché à sa piste (`_set_hint(…, piste=)`) et ne s'affiche que sur elle.
L'assistant range ses mesures sur les pistes ; la confirmation de sortie
marque « mesure refusée ».

> **Pourquoi `C` compte.** En ajoutant une VF *et* ses sous-titres français, les
> sous-titres ont presque toujours été écrits sur le timing du donneur : leur bon
> décalage *est* celui de la piste audio. Une mesure indépendante contre la vidéo cible
> serait du travail perdu, et souvent moins fiable.

**Visualisation (`V`)** — mpv s'ouvre sur un passage dialogué (25 % du film à défaut de
mieux), piste greffée et décalage appliqué. L'ajustement fin se fait aux touches mpv,
qui affiche la valeur en OSD :

```
audio        Ctrl++  /  Ctrl+-     pas de 100 ms
sous-titres  z  /  Z               pas de 100 ms
```

**Extrait (`K`)** — 60 s réellement passées par mkvmerge. Seule façon honnête de vérifier
un facteur d'étirement, que mpv ne prévisualise pas (`audio-delay` ne fait qu'un décalage
constant). Deux fenêtres quand un étirement est en jeu, la dérive s'accumulant.

### 14.5 Écran MuxRun — exécution du remux

Progression lue sur le protocole `--gui-mode` de mkvmerge. À la fin :

- `F1` — dry-run sur le fichier produit
- `F2` — encoder le fichier produit
- `⌫` / `Esc` — retour

Le fichier muxé devient le fichier de travail (§ 9.7). Une sortie partielle est supprimée
si le mux échoue.

Le fichier produit est relu **dans le worker du mux** (v0.9.2.13, CR-124) :
`scanner.scan` — ffprobe, et pour une source SD sans SAR, `cropdetect` et
Wikidata — puis `analyser_entrelacement`, que l'aperçu ou l'encodage auraient
lancée sur le fil d'interface (4 à 30 s figées). « Relecture du fichier
muxé… » s'affiche pendant ce temps ; `F1` / `F2` attendent qu'elle soit finie
(`_done`), pour ne pas viser la source d'origine.

### 14.5bis Écran Join — collage des parties

Ouvert par `F6` depuis l'accueil, sur les fichiers cochés (deux au minimum). Il ne
rescanne rien : les `VideoInfo` sont déjà en mémoire côté browser.

```
┌─ IRIS ENCODE ────────────────────────────────── 14:22 ─┐
│ Jonction — 3 parties ── Film.join-iris.mkv              │
├─ # ─┬─ Fichier ──────────┬─ Durée ─┬─ Pistes ─┬─ Jonction ─────┤
│  1  │ Film part1.mkv     │ 1:04:12 │ V+2A+1S  │ référence      │
│  2  │ Film part2.mkv     │ 0:58:47 │ V+2A+1S  │ ✓              │
│  3  │ Film part10.mkv    │ 0:41:03 │ V+2A+0S  │ ✓ avec réserve │
├─────────────────────────────────────────────────────────────────┤
│ Durée attendue du tout : 2:44:02                                │
│ Sortie : Film.join-iris.mkv                                     │
│ Jonction ███████████████████████░░░░░░░░░░░░  62%               │
└─────────────────────────────────────────────────────────────────┘
```

#### Touches

| Touche | Action |
|---|---|
| `Ctrl+↑` / `Ctrl+↓` | Déplace la partie sous le curseur d'un rang |
| `F2` | Joindre — lance la jonction |
| `⌫` / `Esc` | Retour. Une jonction en cours est interrompue, son fichier partiel effacé |
| `Ctrl+Début` | Accueil |

L'ordre proposé vient de `ordre_naturel()` ; le tableau est ce qui sera joint. La colonne
**Jonction** dit, partie par partie, si elle s'apparie sur la référence — le détail du
refus ou de la réserve s'affiche sous le tableau.

**La colonne du nom reprend la largeur réglée sur l'accueil** (`get_column_widths()`,
clé `fichier`), planchers compris : l'écran montre les mêmes fichiers, une largeur
propre y tronquerait des noms qui se lisent entiers dans le navigateur. Les autres
colonnes portent des libellés bornés et gardent une largeur fixe.

`F2` est refusé sur un blocage (§ 9bis.3) ou si le fichier de sortie existe déjà : le
collage n'écrase jamais rien.

### 14.6 Écran Aperçu (`DryrunScreen`)

Prévisualise les décisions de tous les fichiers sélectionnés, sans écriture disque.

**Colonnes :** Fichier · Taille · Durée · Estim. (Δ%) · Action · Conteneur · DV ·
Débit cible · Résolution · Audio

**Barre de bilan :**

```
À encoder : HEVC 3  ·  H264 1  ·  SKIP 2
·  Source : 12,4 Go  →  Estimé : 3,2 Go (−74%)
```

Le compte de la barre d'état, la répartition et les totaux ne portent que sur les
lignes retenues ; `F2` confie les lignes dans leur ordre d'affichage. Estim. suit
la règle et le dégradé de l'accueil (`browser.texte_estimation`), en 14 colonnes ;
Résolution en 18, avec une marque courte pour l'image recalculée (`désentr.`,
`IVTC`) ; toute cellule passe par `cellule()`. L'ETA lit le préréglage du profil
de la décision. La taille de chaque source n'est lue qu'une fois par écran
(v0.9.2.15, CR-137).

`Espace` désélectionne un fichier, `F6`/`F7` éditent codec et débit avant lancement,
`U` agrandit ou non la ligne (une lettre : F8 est réservée à la suppression de la source, UX-07) (non / une passe / deux passes), dans les deux
sens, en recalculant sa décision vidéo (`decide_video(…, agrandir, passes)`,
D23, D24) : un refus ou une source hors de la règle s'annonce en notification
(« Pas agrandi — <raison> »), deux passes par l'avertissement de coût (D16).
Ligne agrandie : Résolution `720x400→1920x1066`, ETA au plus long de
l'estimation habituelle et de `super_resolution.duree_agrandissement`
(images de la source à 161 / 30 i/s sur NVIDIA, 38,2 / 9,3 ailleurs, note
§ 10.15).
`K` fabrique l'**extrait de comparaison** (D17, IE-172, v0.9.1.21) : la règle
appliquée en deux passes pour l'extrait seul (`decide_video(…, agrandir=True,
passes=2)`, la ligne ne change pas ; refus en notification), puis
`encoder.build_comparaison_command` — 120 s prises au quart du film
(`fenetre_comparaison` ; tout le fichier s'il est plus court), un
`-filter_complex` qui sépare l'image après `setparams` (`split`), une passe
et deux passes (`_etapes_agrandissement`, celles du fichier final), la même
bande centrale de la moitié du cadre dans chacune (`crop`), côte à côte
(`hstack`), encodé à l'encodeur et au débit de la décision, première piste
audio recopiée, dans le dossier temporaire d'IRIS (`<nom>_[comparaison].mkv`).
Avancement dans la ligne de résumé, `K` à nouveau ou la sortie de l'écran
(et `F2`) l'arrêtent ; prêt, il s'ouvre dans mpv étiqueté par `--osd-msg1`
(`preview.open_file(…, osd=…)`). Mesuré le 2026-11-04 sur RTX A4500 : 154 s
pour l'extrait de Cactus Jack (720×400 → 1920×1066, `hevc_nvenc` 3 000 k).
`F2` passe à l'écran Encodage (SKIP exclus). `↵` n'y est pas liée (v0.8.9.6) :
partout ailleurs elle ouvre ou valide, ici elle lançait l'encodage sans confirmation.

### 14.7 Écran Encodage (`RunScreen`)

```
┌─ Encodage — 5 fichiers · Profil : cinema_4k_basic ──────────── Global : 42% ─┐
│  ✓  film1.mkv    HEVC 8000k → HDR10      ✓ SUCCÈS                            │
│     ████████████████████████████████████                                      │
│  ▶  film3.avi    H264 3200k               38%                                │
│     █████████░░░░░░░░░░░░░░░                                                  │
│  ○  film4.mkv    HEVC 12000k → DV        en attente                          │
│  [▶ Démarrer] / [⏸ Pause]   ████████████░░░░░░░░░░░░  42%                    │
├───────────────────────────────────────────────────────────────────────────────┤
│ $ ffmpeg -hwaccel cuda -i "film3.avi" -c:v h264_nvenc …                       │
│ frame= 1094 fps= 89 q=27.0 size= 36864kB time=00:00:45.58 speed=3.71x         │
└───────────────────────────────────────────────────────────────────────────────┘
```

- Une ligne par fichier : état (○ / ▶ / ✓ / ✗), nom, action, pourcentage
- **Colonne Fichier ajustée à la fenêtre** (v0.9.3.9) : elle prend la place
  que les autres colonnes laissent (`RunScreen._largeur_fichier` — marges de
  cellule et barre de défilement comptées), sans dépasser le plus long nom ni
  descendre sous 20 ; le nom est coupé comme à l'accueil (`tronquer_nom`,
  ci-dessous). Elle suit un redimensionnement, reconstruite une fois la rafale
  passée (0,15 s), seulement si sa largeur change. Elle prenait la largeur du
  plus long nom : sur un nom de release, l'état de l'encodage sortait de
  l'écran.
- **Nom coupé, repère d'épisode gardé** (v0.9.3.10, `tui.common.tronquer_nom`,
  accueil et écran Encodage) : début du nom, repère en entier, fin du nom —
  « Une.Serie…S01E02…ROUPE.mkv ». Repère : `S01E02`, `s1e2`, `S01E01E02`,
  `S01E01-E02`, `S2024E105`, jamais au milieu d'un mot. Sans repère, ou si la
  colonne ne tient pas le repère et un caractère de chaque côté : coupe au
  milieu (`tronquer_milieu`, que gardent les noms de pistes, l'en-tête de
  l'assistant et la barre d'état). Coupé au milieu, `S01E01` et `S01E02`
  s'affichaient pareil.
- **Colonne État à 38** (`LARGEUR_ETAT`, v0.9.3.10 ; 50 avant) : « échec : »
  et trente caractères de cause, ou « en pause · 45% (01:23:45 / 00:45:10) »
  — en pause, la vitesse (celle d'avant la pause) ne s'affiche pas.
- **Réencodage qui garde le Dolby Vision** (v0.9.3.35, IE-206) : la passe vidéo
  affiche temps restant et vitesse comme un encodage ordinaire, la ligne
  d'avancement derrière le « ▶ n/N » de l'étape (`_ligne_avancement`) ; les autres
  étapes du chemin n'ont que leur pourcentage, quand l'outil en donne un.
- Barre individuelle sous le fichier actif, barre globale en pied de liste
- Zone basse : commande ffmpeg complète + dernière ligne de retour (live)
- `⏸ Pause` suspend le processus (multiplateforme)
- Suppression source après succès selon `delete_source` (ou override par fichier),
  par une seule fonction pour les trois chemins — passe principale, retrait et
  réencodage du Dolby Vision (`_supprimer_source`, v0.8.9.106, CR-54) : jamais un
  titre de disque, jamais un fichier abandonné par `S`. Les chemins DV refaisaient
  leur propre règle : ils effaçaient le `.m2ts` d'un titre, oubliaient les annexes,
  et supprimaient avant de regarder `S` — la sortie abandonnée partait ensuite.
  **La sortie est contrôlée d'abord** (`encoder.defaut_sortie`, v0.9.2.7,
  CR-127), sur les trois chemins : présente, non vide, et d'une durée égale à
  celle de la source à la tolérance du collage près (`joiner.derive_duree` :
  2 s ou 1 %). La durée de la source est celle de l'**image et du son**
  (`scanner._duree_image_et_son`, v0.9.3.30, IE-211) : la plus longue des
  pistes vidéo et audio, lue dans ffprobe ou dans l'étiquette Matroska
  `DURATION`, jamais au-delà de celle du conteneur. Aucune n'est lisible et
  la source a d'autres pistes : la fin des derniers paquets d'image et de son
  se mesure (`scanner._fin_image_et_son`, v0.9.3.37, IE-215), par fenêtres
  d'une minute lues à rebours depuis la fin, sur vingt minutes au plus,
  à fin absolue (v0.9.3.41, IE-219 : ffprobe recule à l'image clé et
  compterait de là une longueur relative) ;
  rien trouvé, c'est celle du conteneur qui reste. Celle du conteneur comptait un sous-titre finissant après
  l'image : une sortie MP4, dont la durée l'ignore, passait pour écourtée
  et était effacée. La sortie se mesure de la même façon (v0.9.3.44, IE-223) :
  en MKV, le sous-titre l'allonge aussi. Sinon le fichier est en **ERREUR** et la source reste ; une
  durée absente ne fait pas échouer, mais un fichier que ffprobe refuse
  d'ouvrir, si (v0.9.3.14, IE-205 : ce refus passait pour une durée illisible,
  et la source d'un profil `delete_source` partait). Un code de retour nul de
  ffmpeg ne suffisait pas : sans sortie, la source était supprimée.
  Ses **annexes Jellyfin** partent avec elle (`core/annexes.py`, v0.8.9.86) :
  `<nom>.nfo` et `<nom>-*.jpg|jpeg|png|webp`, le format observé sur la
  bibliothèque. Restent : les fichiers du dossier (`season.nfo`, `poster.jpg`,
  `movie.nfo`), les sous-titres externes (`<nom>.fr.srt`, parfois seul
  exemplaire), la sortie et ses propres annexes. Un fichier qui répond aussi
  au nom plus long d'une autre vidéo du dossier est à celle-ci. Pas de motif
  `<nom>.*` : la sortie `<nom>.hevc-iris.mkv` y répondrait.
  Le dossier **`<nom>.trickplay`** (vignettes de la barre de lecture, option
  « Enregistrer les images trickplay à côté du média ») part aussi, avec son
  contenu (v0.9.3.24). Nom pris dans le code de Jellyfin
  (`PathManager.GetTrickplayDirectory` : `Path.ChangeExtension(<fichier>, ".trickplay")`,
  soit le nom sans sa dernière extension), comparé sans casse ; même garde
  qu'aux autres annexes quand une vidéo de même nom reste (CR-24). La
  confirmation de `Ctrl+D` le liste, suivi de `\`.
- En cas d'erreur : fichier marqué ✗, les suivants continuent, source conservée
- **La file d'encodage** (v0.8.9.34, IE-100). L'écran **est** la file, et il
  vit dans son propre mode Textual (`MODE_ENCODAGES`) ; la navigation a le
  sien (`MODE_FICHIERS`, où l'application démarre — Textual ne sait pas
  revenir au mode `_default`). Changer de mode suspend un écran sans le
  démonter : le worker et ffmpeg continuent. `F12` (liaison de l'application)
  bascule — `F11` est prise par Windows Terminal. Toute demande d'encodage
  passe par `IrisEncodeApp.encoder()` : doublon de source refusé, décision
  **copiée** (réglages figés à l'ajout), puis `RunScreen.ajouter()` si un lot
  tourne, sinon un nouveau lot qui s'affiche. Hors accueil,
  `confier_a_la_file()` ramène d'abord la navigation à la liste des fichiers.
  Les fichiers cochés partent dans l'ordre alphabétique du tableau
  (`BrowserScreen._cochees`, même tri que `list_videos`, v0.8.9.58) ; un
  ajout à un lot en cours se place à la suite.
  L'ajout et le choix du fichier suivant se font sous un verrou : sans lui, un
  ajout tombé entre « plus rien » et « lot fini » serait perdu. Aucun appel au
  fil principal sous verrou. `⌫`, `Esc` et `Ctrl+Home` rendent la navigation
  **sans rien arrêter** ; `X` arrête tout après confirmation. Le bilan d'un lot
  fini reste jusqu'à ce qu'il ait été vu, puis le mode est retiré à la sortie
  de la vue (`_liberer_lot`). `Ctrl+D` refuse un fichier en file ; `F10`
  annonce les fichiers en attente et arrête le lot, même hors de la pile
  affichée.
- **Colonnes de la file** (v0.9.0.2) : icône, fichier, **profil** de la
  décision (`dec.profile.id`, figé à l'ajout), **taille source → taille
  estimée (Δ %)**, action, état. L'estimation et son dégradé sont ceux de la
  colonne Estim de l'accueil (`_estimate_output_bytes`, `_teinte_estimation`
  de `browser.py`) : un fichier n'annonce pas deux tailles selon l'écran. Sans
  estimation (SKIP, durée inconnue), la taille source seule ; une sortie
  recopiée, sans teinte ni écart.
- **Réordonner la file** (v0.8.9.36) : `Ctrl+↑/↓` échange deux fichiers **en
  attente**, `Suppr` en retire un ; le fichier en cours et les fichiers finis
  ne bougent pas (message). Sous le même verrou que le choix du suivant : le
  worker prend toujours `_current_idx + 1`, et seules des lignes au-delà
  changent de place.
- **Le bandeau de la file** (v0.8.9.35) : `Entete.format_title` ajoute au
  titre centré l'état rendu par `IrisEncodeApp.etat_file()`, rafraîchi chaque
  seconde — « F12 Encodages en cours · 1/3 · 42 % », « F12 Lot terminé », et
  « F12 Fichiers » depuis la vue des encodages. Vide sans lot.
- **Le rappel du plein écran** (v0.9.0.4) : à droite de l'en-tête,
  `AideEtHeure` rend « F10 Quitter · F11 Plein écran · H Aide · 00:12:34 ».
  « F10 Quitter » y est toujours, et n'est plus répété au pied de page des
  écrans (v0.9.3.2). Le rappel F11
  n'apparaît que si `WT_SESSION` est posée (`entete.plein_ecran_disponible`) :
  c'est Windows Terminal qui capte F11 et bascule le plein écran, l'application
  ne la reçoit jamais ; ailleurs la touche ne ferait rien.
- **Arrêter se confirme** (v0.8.9.5, par `X` depuis la v0.8.9.34) : une
  `ConfirmModal` (« Arrêter » / « Continuer », focus sur Continuer).
  Confirmer lève `_abandon` et arrête le processus en cours, ffmpeg ou
  mkvmerge. Tout démarrage passe par `_demarrer()`, qui publie le processus
  **après** l'avoir lancé et relit le drapeau ensuite : un arrêt survenu entre
  deux étapes coupe l'étape suivante dès son départ, et `_encode_next()` ne
  démarre plus rien. `_arreter()` attend la sortie du processus puis efface la
  sortie du fichier en cours, sauf code 0 (fini juste avant l'arrêt) — pas en
  fin de boucle : le worker suivant d'un écran dépilé ne démarre pas toujours.
  Lot terminé : aucune confirmation.
- **La veille bloquée pendant les traitements** (v0.8.9.43) —
  `core/veille.py`. Windows met la machine en veille sur inactivité sans voir
  ffmpeg travailler. `GardeVeille` pose une demande d'alimentation
  (`PowerCreateRequest` + `PowerSetRequest(PowerRequestSystemRequired)`) au
  motif lisible dans `powercfg /requests` (« IRIS ENCODE: encoding, measurement in
  progress » — en anglais depuis la v0.8.9.118 : il part vers un programme, comme
  les journaux, et ne se traduit pas). **Pas `SetThreadExecutionState`** : son état appartient au thread
  appelant, et `_encode_next` est un worker qui se relance à chaque fichier —
  la demande tomberait entre deux fichiers. Elle ne sert qu'en secours, depuis
  le fil principal. `IrisEncodeApp.surveiller_veille()` relève l'état toutes
  les 5 s plutôt que de compter entrées et sorties qu'un chemin d'erreur
  déséquilibrerait : un lot non terminé, ou un worker de `_NATURES` — les
  mêmes que `_TRAVAUX`, ce que `F10` annonce interrompre (test). `maintenir()`
  est idempotent ; un nouveau motif pose la nouvelle demande **avant** de
  retirer l'ancienne ; une demande refusée n'est pas retentée au relevé
  suivant. Le processus mort, Windows la retire : rien ne peut laisser la
  machine éveillée. Hors de portée : la veille demandée à la main, la
  batterie critique, `powercfg /requestsoverride`. `ES_DISPLAY_REQUIRED`
  n'est pas demandé : l'écran s'éteint. L'en-tête affiche « ☾ veille
  bloquée » (`etat_veille()`), à droite de l'état de la file : une mesure
  sans lot la bloque aussi. Option `[energie] empecher_veille`, vraie par
  défaut. Hors Windows, `disponible()` est faux et rien n'est fait.
- **Après le lot** (v0.8.9.43) — `E` arme l'action de `[energie] action_fin`
  (veille, veille prolongée, arrêt). **« Ne rien faire » (`rien`) est le
  défaut** (v0.8.9.53) : `E` n'arme alors rien et renvoie aux options ;
  choisi pendant un lot déjà coché, il désarme (`fin_prevue()` faux, pas de
  `FinDeLotModal`, `executer_fin("rien")` n'appelle pas le système). `RunScreen.apres_lot` part de `False` à
  chaque lot, jamais hérité. Un lot fini **sans abandon** appelle
  `armer_fin_de_lot()` ; un lot arrêté par `X` ou `F10` ne déclenche rien.
  L'action attend que `natures_en_cours()` soit vide — au plus un relevé
  après la fin, puisque le worker du dernier fichier vit encore quand le lot
  se dit fini —, puis `FinDeLotModal` décompte 60 s, focus sur Annuler.
  Annuler ou `Esc` : rien. Un nouveau lot efface une action en attente.
  `executer_fin()` relâche la demande, puis : veille par
  `SetSuspendState(FALSE, …)` après activation de `SeShutdownPrivilege`,
  veille prolongée par `shutdown /h`, arrêt par `shutdown /s /t 0`. Un refus
  (veille S3 absente en Modern Standby, hibernation désactivée) s'affiche
  en notification.
- **Fin du lot** (v0.8.9.10) : le pied ne garde que la navigation (Pause et
  Passer n'ont plus d'objet), la zone de commande fait le bilan — réussis, en
  échec, ignorés, puis le chemin des sorties (six au plus, le reste compté).
  L'état d'une ligne n'a plus de symbole (« terminé », « échec : … ») : il est
  déjà dans la colonne d'icône.

**Source en lecture seule** (v0.8.9.92, IE-118) — un ISO monté, un partage
sans droit d'écriture. `app.encoder()`, seule porte de la file, passe les
décisions à `decision.sorties_bloquees()` : celles qui écrivent quelque chose
(pas un SKIP sans piste externe), sans `output_dir` ni nom figé, dont le
dossier refuse un fichier d'essai (`dossier_inscriptible()`, un essai par
dossier ; ni `os.access`, qui ne lit que l'attribut sous Windows, ni
`tempfile`, qui réessaie dix mille noms sur un refus). S'il y en a,
`OutputDirScreen` s'ouvre sur `config.get_output_dir()` — le réglage
`[app] output_dir` s'il existe, sinon `~/Videos`, sinon `~` : `↵` sur la
première ligne (« Écrire dans ce dossier ») le retient, après un essai
d'écriture ; les autres lignes y naviguent, `⌫` remonte jusqu'aux volumes,
`Esc` ne met rien en file. Le dossier choisi va dans `FileDecision.output_dir`
des décisions bloquées ; `dossier_sortie` (lui, ou le dossier de la source)
porte la sortie **et** les intermédiaires de `RunScreen` (`.iris_audio.mka`,
`.iris_st*.srt`, flux et RPU Dolby Vision). Le mux et le collage, qui écrivent
à côté de la source, refusent un dossier en lecture seule avec un message.

### 14.8 Écran Config — gestion des profils

**Options** (v0.8.9.43) — `U` ouvre `OptionsScreen` (aussi `Ctrl+O` depuis
l'accueil, v0.9.1.36) : la case « Bloquer la
mise en veille pendant les traitements » et le choix de l'action d'après lot,
écrits dans `[energie]` par `Ctrl+S` (`config.set_energie`), `Esc` annule.
Enregistrer relève aussitôt l'état (`surveiller_veille`) : décocher relâche
la machine sans attendre. `O` aurait été plus parlant, mais il est
OpenSubtitles chez le donneur (UX-12). Une action inconnue dans le fichier
vaut `rien` (v0.8.9.53 ; `veille` avant). Section « Dossier de sortie »
(v0.8.9.92) : le dossier proposé pour une source en lecture seule (§ 14.7),
changé par `OutputDirScreen`, écrit dans `[app] output_dir` au `Ctrl+S`.
Section « Titres de disque » (v0.8.9.94, étendue au DVD en v0.8.9.95) : la durée minimale d'un titre listé,
en minutes (§ 15.5), écrite dans `[app] min_title_minutes` ; une saisie non
numérique est ignorée.

**Clés d'API** (v0.8.9.37, IE-101 ; dans les options depuis v0.9.2.1, `K`
de la gestion des profils retiré) — la section « Clés d'API » d'`OptionsScreen`
(bouton **Changer…**, `IrisEncodeApp.demander_cles(tous=True)`) ouvre
`ClesScreen` pour tous les services de `core/cles.py` (OpenSubtitles : clé, identifiant, mot de passe
masqué ; OMDb : clé), champs pré-remplis. Elle enregistre elle-même, sans
attendre le `Ctrl+S` des options ; `Esc` y revient. Au lancement, hors mode sans
terminal, `IrisEncodeApp.demander_cles()` l'ouvre pour les services dont un
champ **requis** manque (la clé ; le compte OpenSubtitles ne l'est pas) et qui
ne sont pas dans `[cles] ne_plus_demander`. Chaque service : un bouton qui
ouvre sa page (`webbrowser`), une case « Ne plus demander » (au lancement
seulement), un état. Les boutons **Vérifier et enregistrer** (`Ctrl+S`) et
**Plus tard** (`Échap`) restent sous la zone des services, qui défile si le
terminal est trop bas (`on_resize` borne sa hauteur ; tout tient dès 40
lignes). `Ctrl+S` vérifie chaque service modifié, dans un worker,
avant d'enregistrer : OMDb par une requête (`401` = clé refusée) ;
OpenSubtitles par la **connexion**, seul appel qui contrôle la clé — la
recherche accepte une clé inventée *(mesuré)*. Sans compte, la connexion se
fait avec un compte inventé : `401` prouve la clé, sans consommer les
tentatives d'un compte réel. Un service refusé n'est pas enregistré et la
fenêtre reste ouverte ; une clé inchangée n'est pas re-vérifiée.

Tous les profils sont éditables et supprimables (`D` / `Suppr`, avec
confirmation) — ils viennent tous de `profiles.toml`, qui fait foi. Seule
exception : le dernier de la liste, dont la suppression est refusée par un
message explicite. Un nouveau profil (`N`) part des réglages du profil actif.
**Copier** (`C`, v0.8.9.52) ouvre le même formulaire de création avec les
réglages du profil sous le curseur et un nom libre proposé par
`nom_de_copie()` (`<nom>_copie`, puis `_copie2`…, tenu dans 32 caractères).
Le champ **Nom** n'est saisissable qu'à la création : renommer se fait dans
`profiles.toml`. Une création refuse un nom déjà pris (`ProfileForm.validate`,
`ids_pris`) : avant, `_on_profile_saved` voyait un profil existant et y
fusionnait les valeurs saisies, sans rien dire.

**Valeur hors liste** (v0.8.9.7) — un débit que la liste ne propose pas
(`serie_basic` : 3500k en 4K) s'y ajoute à sa place (`_avec_valeur()`), au lieu
de laisser le champ vide. Un texte hors liste (`preset_encoder = "slower"`)
s'ajoute en fin de liste, pour ce profil seulement (v0.9.2.12, CR-131) : avant,
`Ctrl+S` écrivait `medium` à sa place. La sentinelle « rien de choisi » est `Select.NULL`
sous Textual 8 (`Select.BLANK` n'y vaut que `False`) : `_est_vide()` teste les
deux. Sans cela, le formulaire affichait « Select.NULLk » et `dump()` rendait
`Select.NULL`, enregistré dans le profil en mémoire.

**`+` / `-`** passent à la valeur suivante / précédente de la liste focalisée
(`_cycle_focused_select`). `on_key` compare `event.character` : Textual nomme
ces touches `plus` et `minus` (`kp_plus`, `kp_minus` au pavé numérique), et la
comparaison à « + » et « - » ne trouvait rien (v0.9.2.16, CR-134).

Le formulaire `ProfileForm` est organisé en **six sections**, chacune suivie
d'une ligne qui énonce **la conséquence des valeurs choisies** — recalculée à
chaque changement, pas un texte d'aide figé :

| Section | Champs | Ce que la conséquence annonce |
|---|---|---|
| Quand réencoder | seuils 720p / 1080p / 4K, `keep_4k` | les seuils en clair, et le sort d'une source 4K |
| Comment encoder | `preset_encoder` | qu'il ne concerne que les fichiers réencodés |
| Dolby Vision | `dolby_vision`, `hdr10_quality` | retrait par remux, conservation, ou tone mapping ; l'ordre de grandeur du mode `quality` |
| Audio sans perte | choix unique (voir ci-dessous) | ce que devient une piste TrueHD, et le conteneur imposé |
| Autres pistes audio | langues, forfaits, `audio_copy_compatible` | si les pistes déjà compatibles sont recopiées |
| Fichier source | `delete_source` | l'irréversibilité, en style d'alerte |

**Le couple audio sans perte ne peut plus se contredire.** `preserve_hd_audio`
et `audio_hd_codec` étaient deux réglages indépendants dont l'un l'emportait en
silence : un profil pouvait porter « copier sans perte » *et* « transcoder en
E-AC3 », sans que rien n'indique lequel gagnait. L'écran n'expose plus qu'un
choix à quatre branches, traduit en couple à l'écriture :

| Branche affichée | `preserve_hd_audio` | `audio_hd_codec` |
|---|---|---|
| copier telles quelles | `true` | `none` |
| → E-AC3 au débit de la source | `false` | `eac3` |
| → AC3 au débit de la source | `false` | `ac3` |
| → forfait 5.1 / 7.1 | `false` | `none` |

Les deux clés restent dans `profiles.toml` : le moteur est inchangé, et un
profil écrit avant cet écran reste lisible. Un couple contradictoire hérité
s'affiche sur la branche **qui décrit ce qui se passe réellement** — la copie,
puisqu'elle l'emporte dans `decide_audio` — et non sur l'intention qu'exprimait
le codec.

### 14.9 Sélection de profil — `ProfilePickerScreen`

Vraie table : Profil · 1080p · 4K · DV · Preset · HD audio · Source. Profil actif marqué
`✓`, valeurs DV colorées, `⚠ suppr.` sur les profils qui suppriment la source. Le
callback renvoie l'**id** du profil (plus robuste qu'un index). Utilisé par Browser (F4)
et TracksScreen (F4). Largeur du panneau : somme des colonnes, plus 2 par colonne
(`cell_padding=1` de chaque côté), 6 pour bordure et padding, 2 pour une barre de
défilement (v0.8.9.52 ; à 1 par colonne, `⚠ suppr.` sortait tronqué).

### 14.11 Retour à l'accueil — `Ctrl+Home`

Traiter plusieurs fichiers d'affilée revenait à remonter les écrans un par un.
`Ctrl+Home` dépile jusqu'au browser, depuis les sept écrans non modaux :
dry-run, run, mux, assistant, config, pistes et recalage. Pistes, recalage
et run tant qu'un encodage tourne confirment d'abord (§ 14.7).

**L'accueil, c'est la liste des volumes** (v0.8.9.3) — la racine, pas le
dossier de travail. Après le dépilage, `retour_accueil()` appelle
`BrowserScreen.action_accueil()`, qui passe par
`FileNavigator.aller_aux_volumes()` et vide la sélection. Le browser porte
lui-même le binding : `Ctrl+Home` y ramène aussi aux volumes. Entrer dans un
volume depuis cette liste n'empile pas le dossier précédent — `⌫` à la racine
du volume retombe sur les volumes.

**Pourquoi pas `Home`** — elle appartient à la navigation dans les tables
(`TableNavMixin`), et le mixin l'intercepte en `on_key` avant que
les bindings soient consultés. Lui donner un second sens aurait cassé le premier.

**Libellés** (v0.9.1.32) — le pied de page annonce `Ctrl+Début  Volumes` en
français (`Ctrl+Home  Volumes` en anglais). Le nom de touche `Home` se traduit
avec le contexte `key name` (`common._TOUCHES_CONTEXTE`) : sans lui, il
partageait le `msgid` de l'écran d'accueil et se lisait « Accueil », à côté de
l'action « Accueil » de `Ctrl+Home`.

**Le pied de page n'annonce plus la navigation** (v0.9.1.32) — Début, Fin,
PgUp, PgDn (`TableNavMixin`) et Tab, ⇧Tab, <, > (`ColumnResizeMixin`, désormais
`show=False`) répondent toujours, mais ne s'affichent plus : huit entrées
répétées sur chaque écran, qui portaient le pied de l'accueil à trois lignes.
Le guide (`H`) les décrit ; la barre d'état nomme la colonne active.
`footer_line2()` ne prend plus que `back`, `accueil` et `extra`.

**Tous les bindings sont `priority=True`** : un `DataTable` étouffe la touche
avant le système de bindings. Sans cela, la touche ne fait rien sur les écrans
qui affichent une table — c'est-à-dire presque tous.

**Deux écrans confirment.** Le dépilage ne rend aucun résultat : les rappels des
écrans traversés ne sont pas appelés. C'est sans conséquence pour ceux qui n'ont
rien à rendre, mais les pistes et le recalage portent un travail non validé —
une sélection, une greffe, une mesure de plusieurs minutes. Ceux-là passent par
`ConfirmModal` avant de le perdre.

Sans accueil dans la pile, `retour_accueil()` ne touche à rien : mieux vaut ne
rien faire que de vider la pile jusqu'à l'écran par défaut.

### 14.10 Modales de confirmation

| Modale | Déclencheur | Focus initial |
|---|---|---|
| `QuitConfirmScreen` | `F10` / `Ctrl+C` | Annuler — le corps liste ce qui tourne, que quitter arrête (v0.8.9.9) |
| `DeleteConfirmModal` | `Ctrl+D` (browser) | Annuler |
| `RecursiveConfirmModal` | `R` (browser, dossier) | Confirmer |
| Suppression de profil | `D` (config) | Annuler |

Toutes dérivent de `ConfirmModal`. Le focus initial part sur *Annuler* dès que
l'opération est destructive.

---

## 15. Scanner — `core/scanner.py`

**Langues complétées** (v0.8.9.93, IE-119) — sur un `.m2ts` / `.mts` dont une
piste n'a pas de langue, `_completer_langues` appelle `muxer.identify`
(`mkvmerge -J`, qui lit les `.clpi` du disque) et reporte les langues par PID
(`IdentifiedTrack.number`) ; une langue lue par ffprobe n'est jamais remplacée,
mkvmerge absent ne change rien. Une piste complétée porte
`langue_completee = True` : `build_command` écrit pour elle
`-metadata:s:a:N language=…` (ou `s:s:N`), sans quoi la sortie n'en aurait
aucune. Les chemins par mkvmerge (retrait et réencodage Dolby Vision) relisent
les `.clpi` eux-mêmes.

**Extensions** — `SUPPORTED_EXTENSIONS` : `.mp4 .avi .mkv .mov .wmv .flv .webm
.m4v .3gp`, et depuis la v0.8.9.92 (IE-118) les flux MPEG `.ts .m2ts .mts .mpg
.mpeg .vob`. Seule liste des vidéos : le navigateur, le mode récursif, les
annexes et le choix du donneur la lisent (`DONOR_EXTS` l'étend des pistes
isolées). Le conteneur de sortie n'en dépend pas (§ 8.6).

**Flux MPEG abîmés** (v0.9.0.5) — `encoder.lecture_tolerante()` pose
`-fflags +discardcorrupt` devant le `-i` d'une source `.ts .m2ts .mts .mpg
.mpeg .vob` (`_FLUX_MPEG`, casse ignorée), dans `build_command` (entrée
principale et seconde lecture pour les sous-titres) et `build_audio_command`.
Un paquet audio tronqué, marqué corrompu par le démuxeur, faisait échouer
`aac_adtstoasc` à la recopie de l'AAC en MP4, et tout l'encodage avec lui ; il
est écarté. Les autres conteneurs et les chemins Dolby Vision ne changent pas.

**Fourcc nul** (v0.9.1.11) — un flux vidéo que ffprobe dit `rawvideo` avec
`codec_tag` `0x0000` (un AVI dont le fourcc est vide) est examiné par
`_codec_annexe_b()` : le premier paquet (`-show_packets -show_data`) commence
par un code de départ Annex B suivi d'un en-tête NAL HEVC (VPS, SPS, PPS, AUD,
SEI préfixe ; deuxième octet `0x01`) ou H.264 (SEI, SPS, AUD). Le codec
reconnu remplace `rawvideo` dans `VideoInfo.codec` et va dans
`VideoInfo.decodeur` ; `pix_fmt` devient inconnu (`bgr24` était celui de
l'image brute supposée). `build_command` pose `-c:v <decodeur>` devant le `-i`
de l'entrée principale ; `encoder.encodeur_de()` cherche donc le `-c:v` de
sortie **après** le premier `-i`. Sans décodeur imposé, ffmpeg ne sortait
aucune image et finissait sur « Conversion failed! » ; avec, l'encodage et la
recopie passent (mesuré, ffmpeg 8.1.2). ffprobe, lui, refuse `-codec:v hevc`
sur ce flux : les propriétés de couleur ne sont pas relues.

**Cadence déclarée fausse** (v0.9.3.33, IE-209) — un Matroska peut annoncer
une durée d'image sans rapport avec ses horodatages (200 i/s pour 25 réelles).
Au-delà de 60 i/s déclarées (`_CADENCE_DOUTEUSE`), `_cadence_mesuree()` lit les
horodatages de 150 paquets à 10, 50 et 90 % de la durée. Si les trois fenêtres
sont régulières (écarts à 20 % près) et donnent la même cadence usuelle (à
0,2 % près), elle remplace celle du fichier dans `VideoInfo.frame_rate`, donc
dans `frame_count` et le mux du Dolby Vision, et `cadence_corrigee` passe à
vrai. `encoder.cadence_imposee()` pose alors `-r` sur toute vidéo réencodée
(`build_command`, `build_dv_video_command`, extrait de comparaison), aux 4/5
après un `decimate`. Sans `-r`, l'encodeur répartit sa cible sur la cadence
déclarée (144k pour 1 000k, mesuré) et un flux brut sort avec huit fois trop
d'images. Une source à cadence variable, ou vraiment au-delà de 60 i/s, garde
sa déclaration ; un DVD et une vidéo recopiée ne sont pas concernés. La
correction s'écrit au journal.

### 15.1 `VideoInfo`

`bitrate` porte le débit du **flux vidéo**, jamais celui du conteneur.
`_video_bitrate()` le résout dans cet ordre :

1. `bit_rate` du flux vidéo — presque toujours absent en Matroska ;
2. le tag `BPS` posé par mkvmerge — exact quand mkvmerge a écrit le fichier
   en dernier ; ffmpeg le recopie sans le recalculer quand il réencode. Un
   tag qui dépasse le débit du conteneur est donc périmé, et écarté
   (v0.9.3.1, IE-199). Les sorties d'IRIS n'en portent plus sur une piste
   réencodée : `build_command` et `audio_args` vident `TAGS_STATISTIQUES`
   (`BPS`, `NUMBER_OF_BYTES`, `NUMBER_OF_FRAMES`, `_STATISTICS_*`) ; une
   piste recopiée garde les siens ;
3. le débit du conteneur **moins** celui de chaque piste non vidéo, ces
   dernières étant résolues de la même façon (`bit_rate`, `BPS`, puis
   `NUMBER_OF_BYTES ÷ DURATION`).

Le débit du conteneur que reçoit l'étape 3 est sa taille sur la durée de
l'**image et du son** (`duration`, § 14.7), quand celle-ci est plus courte
que celle du conteneur (v0.9.3.38, IE-216) : un sous-titre qui finit après
l'image allongeait le diviseur. Genius S01E10 : 8 733k annoncés, 9 448k
après, 9 446k à la somme des paquets vidéo. Pas pour un titre de DVD, dont le
débit est déjà celui des VOB sur la durée du titre.

Une piste dont le débit reste introuvable ne retire rien : le résultat penche
alors du côté prudent, celui du réencodage. Une soustraction qui donnerait un
résultat nul ou négatif est écartée au profit du total. Un second flux vidéo
— une pochette embarquée — n'est jamais soustrait.

```python
@dataclass
class VideoInfo:
    path:                 Path
    width:                int
    height:               int
    bitrate:              int          # bps — VIDÉO seule, voir ci-dessous
    codec:                str
    duration:             float        # secondes
    frame_count:          int
    dv_profile:           int | None
    audio_tracks:         list[AudioTrack]
    subtitle_tracks:      list[SubtitleTrack]
    # Dolby Vision et HDR10 statique, lus par ffprobe
    dv_subprofile:        str | None            # "5", "7.06", "8.1", "8.4"…
    hdr10_master_display: str | None
    hdr10_max_cll:        tuple[int, int] | None
```

> **Attention** — `AudioTrack.index` est un compteur **par type** (ffprobe), incompatible
> avec les TID globaux de mkvmerge. Voir § 9.5 piège 1.

### 15.2 Scan récursif

`scan_directory_recursive(root, progres=None)` — tous les fichiers vidéo sous `root`,
tous niveaux, triés par chemin. Filtres : extensions supportées, exclusion de ce
que l'application a elle-même encodé. Il n'entre pas dans les dossiers système
(`_dossier_systeme` : nom en `$` ou en `.`, `System Volume Information`,
attribut caché ou système de Windows) : `R` sur la racine d'un lecteur
analysait les vidéos de la corbeille (v0.9.2.19, CR-130). Depuis la v0.8.9.90
(IE-117), les ffprobe tournent à `scanner.SCAN_WORKERS` (4) à la fois, comme sur
l'accueil ; l'ordre des résultats reste celui du tri, un échec n'arrête pas le reste.
`progres(fait, total)` est appelé après chaque fichier (sur 38 fichiers locaux :
8,3 s en série, 3,0 s en parallèle). `tests/test_scan_recursif.py`.

**Cette exclusion tient à une seule marque.** `scanner.deja_produit()` écarte tout
nom qui finit par `-iris` (compteur de collision `(n)` admis) — donc toute
sortie d'encodage, quelle que soit sa caractéristique, et tout suffixe qu'une action
vidéo apprendrait à écrire. Jusqu'à la v0.8.8.10 elle était dérivée de la liste des
suffixes `_[…]` ; la paire en dur qui la précédait encore ne connaissait que les deux premiers, à quatre endroits distincts : une sortie
AV1 reparaissait au scan, `av1` n'est pas dans `CODECS_LISIBLES`, et la décision tombait
en CAS 3 pour proposer de la réencoder en HEVC — sur `basic_delete`, qui a
`delete_source = true`, en effaçant l'original au passage.

`.mux-iris` en est **volontairement excepté** (`ENTREES_IRIS`) : une greffe n'est pas un encodage mais
une greffe de pistes, et l'encoder ensuite est un geste légitime que l'écarter du scan
rendrait impossible — le fichier ne serait même pas visible.

`.join-iris` en est excepté pour la même raison, en plus forte : un fichier
collé n'existe **que** pour être encodé ensuite (§ 9bis). L'écarter du scan viderait la
fonction de son objet.

**L'exclusion ne vaut que pour le scan, plus pour la vue.** Depuis la v0.8.8.3,
`FileNavigator.list_videos()` liste aussi les sorties de l'application, grisées
(§ 14.1). Le scan récursif garde son filtre : c'est le seul lot que
l'utilisateur ne compose pas lui-même, et c'est là que le garde-fou porte
(`scan_directory`, qui le partageait, n'avait plus d'appelant : retiré en
v0.8.9.121, CR-13). Cocher soi-même une sortie pour la
réencoder demande deux gestes explicites ; `delete_source` reste actif sur ce
chemin.

### 15.4 Navigation virtuelle

`FileNavigator` (`tui/widgets/file_tree.py`) supporte `start_virtual=True` : la vue
initiale liste les volumes disponibles (icône 💾, chemin complet). Entrer dans un volume
bascule en mode normal.

---

### 15.5 Titres de Blu-ray — `core/bluray.py`

(v0.8.9.94, IE-120) Un dossier qui contient `BDMV\index.bdmv` — racine d'un
ISO monté, ou rip copié — présente ses **titres** : `FileNavigator.list_videos`
ajoute à ses fichiers les playlists `BDMV\PLAYLIST\*.mpls` de
`bluray.titres(racine, durée_min)` (`[app] min_title_minutes`, 2 par défaut,
celle de MakeMKV). Les playlists sont lues sans outil (`lire_mpls` : éléments
de lecture clip / entrée / sortie à 45 kHz, marques d'entrée = chapitres) ;
validé contre mkvmerge sur le disque d'essai (durées et nombres de chapitres
identiques). Une playlist qui cite un clip absent est ignorée ; les doublons
(mêmes clips, même durée) se réduisent à celle qui porte le plus de
chapitres ; la plus longue est `principal`. `BDMV\STREAM` liste toujours les
clips bruts (IE-118).

`scanner.scan(*.mpls)` analyse le premier clip, puis pose `path` = la
playlist (identité dans le navigateur, la file, les réglages par fichier),
`titre`, la durée de la playlist et un `frame_count` mis à l'échelle. Trois
propriétés de `VideoInfo` en découlent : `lecture` (le fichier que lisent
ffmpeg, mkvmerge et mpv — le premier clip), `dossier` (le dossier qui contient
`BDMV`, jamais dedans ; base de `dossier_sortie` et de `sorties_bloquees`),
`stem_sortie` (`nom_disque` : le nom de ce dossier, ou à la racine d'un lecteur
son étiquette, soulignés en espaces ; suivi de ` - 01000` hors du titre
principal). `taille` : la somme des clips. L'étiquette perd ce que Windows refuse
dans un nom (`<>:"/\|?*`, contrôles, points et espaces finaux), remplacé par des
espaces : « Film: Director's Cut » faisait échouer ffmpeg à l'ouverture de la
sortie (v0.8.9.109, CR-04).

**Titre partiel** (v0.8.9.109, CR-01) — plusieurs playlists peuvent pointer dans
un même clip avec des bornes différentes (une chanson par playlist d'un concert,
un épisode par playlist). `_scan_titre` compare la durée du clip (ffprobe) à celle
de la playlist : au-delà d'une seconde d'écart, `TitreDisque.partiel`, et le titre
est `a_extraire` comme un titre de plusieurs clips. Lu tel quel, le clip donnait
tout le concert pour une chanson de 20 s ; mkvmerge respecte les bornes (mesuré
par la revue, v82).

À l'encodage (`RunScreen`) : un titre de plusieurs clips est d'abord assemblé
par `mkvmerge --gui-mode -o <dossier_sortie>\<n>.iris_titre.mkv <playlist>`
(`_remux_titre`, code 1 = avertissements accepté), qui devient
`encode_source` et part après l'encodage comme l'intermédiaire d'un mux
préalable ; ses pistes suivent l'ordre de celles du premier clip, que la
décision a numérotées. L'assemblage est **relu** (ffprobe) et comparé par type à
l'analyse (`bluray.ecart_pistes`, v0.8.9.109, CR-03 ; un `pcm_bluray` réécrit en PCM
reste la même piste) : une AAC que ffprobe voit dans le `.m2ts` et mkvmerge non
décalait les index, et `-map 0:a:1` prenait une autre langue sous le nom de la
piste voulue. Un écart met le fichier en erreur avec les deux listes, et
l'assemblage est effacé. Dolby Vision sur un titre de plusieurs clips, ou partiel :
refusé avec un message. Un titre d'un seul clip lit son `.m2ts` ; ses chapitres
(deux au moins) sont écrits en FFMETADATA (`<n>.iris_chap.txt`, « Chapter
01 »…) et passés à `build_command(chapitres=…)` : `-f ffmetadata -i …` en
dernière entrée, `-map_chapters`. Un titre n'est jamais supprimé après
encodage (`delete_source`), ni par `Ctrl+D` ; mux (`F3`) et collage le
refusent.

**Disque chiffré** — `clip_chiffre` lit les premières unités de 6 144 octets
du premier clip du titre principal : AACS chiffre chaque unité au-delà de ses
16 premiers octets, la synchronisation `0x47` des paquets 2 à 32 disparaît.
Chiffré, le dossier ne liste aucun titre et le navigateur le dit.

**Mode récursif** — un disque n'y donne que son titre principal (non chiffré) ;
ses fichiers sous `BDMV` sont écartés. Un seul parcours (`os.walk`), qui note les
disques en passant et n'entre ni dans `BDMV` ni dans `VIDEO_TS` ; lancé depuis l'un
d'eux, le disque est le dossier parent (v0.8.9.111, CR-12 : trois `rglob`
parcouraient l'arborescence avant le premier ffprobe, et un disque hybride
comptait deux fois).

**Titres mémorisés** (v0.8.9.111, CR-02) — `bluray.titres` et `dvd.titres` passent
par `bluray.memoriser` : la liste d'un disque est gardée par (racine, dates des
dossiers `PLAYLIST` et `STREAM`, ou `VIDEO_TS`), et ne se relit que si l'un change.
Retrouver un titre (`titre`, `principal`, `disque_chiffre`) relisait toutes les
playlists, et l'analyse le fait pour chacun : 600 playlists obscurcies, ≈ 7 min de
lecture avant le moindre ffprobe. Les `TitreDisque` rendus sont partagés.


### 15.6 Titres de DVD — `core/dvd.py`

(v0.8.9.95, IE-121) Un dossier qui contient `VIDEO_TS\VIDEO_TS.IFO` présente
ses titres, sur le modèle du Blu-ray (§ 15.5) et avec le même `TitreDisque` :
`scanner.module_disque` rend `bluray` ou `dvd`, que `FileNavigator` et le mode
récursif interrogent pareil (`titres`, `principal`, `disque_chiffre`).

**IFO lus sans outil** — `VIDEO_TS.IFO` (secteur pointé en `0xC4`, TT_SRPT) :
pour chaque titre, son VTS, son rang dans le VTS, ses chapitres ;
`VTS_xx_0.IFO` (PTT_SRPT en `0xC8`, PGCI en `0xCC`) : les PGC du titre et leur
durée (BCD, cadence dans les deux bits de poids fort des images). Validé sur
le DVD d'essai : un titre, 26 chapitres, 6 573,0 s contre 6 572,5 s pour
ffprobe. Deux titres jouant les mêmes PGC d'un même VTS n'en font qu'un ; un
VTS sans VOB ne donne rien. Identité : un nom fictif
`VIDEO_TS\TITLE_nn.dvd` (`chemin`), le numéro dans `numero` ; `nom_disque(…,
defaut="DVD")`. Le nombre de chapitres de l'IFO va dans `nb_chapitres` ;
`chapitres` (des temps) reste vide — il portait n zéros (v0.8.9.110, CR-07).

**Cellules** (v0.8.9.110, CR-06) — un VTS porte souvent plusieurs titres (les
épisodes d'une série). Chaque PGC donne sa table C_PBKT (pointée en `0xE8` du
PGC, 24 octets par cellule : premier secteur en +8, dernier en +20, relatifs au
début de `VTS_xx_1.VOB`) ; `_lire_vts` en réunit les plages par titre. `octets`
= leurs secteurs × 2 048 (`TitreDisque.taille` le préfère à la somme des clips),
`clips` = les VOB que ces secteurs touchent (`lecture` : le premier, pour mpv).
Chaque épisode pesait le VTS entier, son débit estimé en était multiplié
d'autant. Sans table lisible, l'ancien comportement : tous les VOB du VTS. Validé
sur le DVD d'essai (lu dans l'ISO, sans montage) : 2 227 717 secteurs, la
somme exacte des cinq VOB du contenu.

**« Lire tout » n'est pas le principal** (v0.8.9.110, question de la revue
tranchée le 2026-10-09) — un titre qui enchaîne au moins deux autres titres de
son VTS (`_lire_tout` : leurs PGC parmi les siens, ou leurs cellules couvertes
par les siennes), chacun d'au moins un dixième de sa durée, n'est pas retenu
comme principal ; il reste listé et cochable. Le plus long devenait le principal
d'un DVD de série, et le mode récursif sortait le disque en un seul fichier. Le
dixième garde le film d'un disque dont chaque scène est aussi publiée en titre.

**Outil DVD** — le démultiplexeur `dvdvideo` (libdvdnav) n'est que dans un
build comme le BtbN GPL. `dvd.chercher_outils` : `bin/dvd/ffmpeg(.exe)` et
`ffprobe` s'ils existent, sinon le ffmpeg principal si `-demuxers` liste
`dvdvideo`, sinon rien ; câblé au lancement (`dvd.set_outils`). Il ne fait
qu'analyser (`ffprobe -v quiet -f dvdvideo -title N -i <VIDEO_TS>` — le
dossier `VIDEO_TS`, pas la racine du lecteur, que libdvdread prend pour un
périphérique ; `-v quiet` car il signale en erreur des « Zero check failed »
sans effet) et extraire ; l'encodage reste au ffmpeg principal. Sans outil :
aucun titre, un message ; `VIDEO_TS` liste toujours les VOB (IE-118). Débit :
`dvdvideo` n'en donne pas, il est estimé sur la taille des VOB et la durée.

**Extraction** — tout titre de DVD est `a_extraire` : `RunScreen._extraire_dvd`
lance `ffmpeg -y -loglevel error -stats -f dvdvideo -title N -i <VIDEO_TS>
-map 0 -c copy <dossier_sortie>\TITLE_nn.iris_titre.mkv` (progression par
`EncoderProcess`), qui devient `encode_source` et part après l'encodage.
Langues, chapitres et palette des sous-titres viennent de l'IFO. Mesuré :
4,4 Go en 34 s, 26 chapitres. Une piste **LPCM** (`pcm_dvd`) n'a pas d'étiquette
Matroska : recopiée, l'extraction échouait (« No wav codec tag found ») et tout
le titre avec elle. Elle devient un PCM de même profondeur (`-c:a:N pcm_s16le`,
ou `pcm_s24le` pour 20 et 24 bits ; `AudioTrack.bits`, lu dans
`bits_per_raw_sample`), sans perte ni calcul (v0.8.9.110, CR-05, arbitrage du
2026-10-09) ; la décision audio la traite ensuite comme une autre piste.

**CSS** — `vob_chiffre` lit les 512 premiers paquets de 2 048 octets du
premier VOB du titre principal : un PES vidéo (`0xE0`), audio (`0xBD`,
`0xC0`–`0xDF`) dont `PES_scrambling_control` n'est pas nul trahit un disque
brouillé, refusé comme un AACS.

**Garde-fous** — en plus de ceux du Blu-ray : pas de greffe de piste externe
sur un titre de DVD (`pick_external_tracks`) — la mesure lirait un VOB, dont
les pistes ne sont pas numérotées comme celles du titre. Depuis la v0.8.9.101
(IE-134, CR-86, CR-94), la règle vaut pour **tout titre `a_extraire`** : sur un
Blu-ray de plusieurs clips, mesure, ancrage, aperçu et extrait lisaient le seul
premier clip avec la durée du titre entier. Pour un titre d'un clip, la greffe
reste possible : le donneur reçoit le clip (`lecture`, pour l'empreinte
OpenSubtitles) et le nom du disque (`stem_sortie`), que `Client.chercher(…,
nom=…)` cherche à la place de « 00800 » (CR-96) ; la fiche `I` cherche aussi
le nom du disque (CR-100).

### 15.7 Fichier `.iso` — `core/iso.py`

(v0.9.3.46, IE-224) `FileNavigator.list_isos` liste les `.iso` du dossier, après les
sous-dossiers (`_ROW_TYPE_ISO`, 💿). `↵` les ouvre (`BrowserScreen._ouvrir_iso`, hors du
fil de l'interface) ; partir ailleurs pendant l'ouverture l'annule. Le mode récursif les
ignore, `Ctrl+D` aussi.

**DVD : lu dans l'image.** `lire_dossier(iso, "VIDEO_TS")` lit le répertoire ISO 9660
(descripteur au secteur 16) et rend des `FichierIso` (place, taille), qui répondent aux
appels de `Path` faits sur un clip : `stat`, `open`, `read_bytes`, `name`, `stem`,
`parent`. `str()` en donne l'adresse `subfile,,start,…,end,…,,:<iso>`, que ffmpeg et
ffprobe ouvrent ; mpv demande `lavf://` devant (`preview.adresse`). `dvd._fichiers` sert
l'un ou l'autre (dossier, image) à la même lecture des IFO ; `TitreDisque.racine` est
alors le `.iso`, que `dvdvideo` ouvre tel quel (`dvd.entree`). Un **dossier** nommé
« Film.iso » reste un dossier (`est_iso`).

**Blu-ray : monté.** `monter(iso)` lance `Mount-DiskImage -Access ReadOnly -NoDriveLetter`
(Windows PowerShell, 60 s au plus, sans droits d'administrateur) et rend la racine du
volume, `\\?\Volume{…}\`. Le chemin de l'image passe par la variable d'environnement
`IRIS_ISO`, jamais par le texte du script. Sans lettre : celle que Windows attribue
pourrait être celle d'un lecteur réseau. Une image déjà montée est reprise et laissée
montée ; les autres sont démontées à la sortie (`main.py`, `demonter_tout`). Sans
Blu-ray dedans, l'image est démontée aussitôt, avec un message ; un DVD sans répertoire
ISO 9660 est refusé, `dvdvideo` ne lisant pas un volume sans lettre. `est_reseau` et
`emplacements.serveur` ne prennent pas ce chemin pour un serveur. Ailleurs que sous
Windows : refus avec message.

**Nom et dossier de sortie** : ceux du `.iso` (`nom_disque`, `TitreDisque.dossier`), pour
les deux ; le fil d'Ariane montre l'image (`chemin_affiche`).

## 16. Logging

### 16.1 Logging Python standard (opérationnel)

Configuré dans `app.py` à chaque lancement :

```python
log_path = Path.home() / ".iris_encode" / "iris_encode.log"
logging.basicConfig(filename=…, encoding="utf-8", level=logging.WARNING, …)
```

En UTF-8 : dans l'encodage local (cp1252), une ligne citant un nom de fichier
hors de cette page était perdue (CR-72). Les messages sont en anglais, langue
stable du diagnostic (CR-53, `tests/test_file_encodage.py` le vérifie).

Les modules `core/` logguent via `logging.getLogger("iris_encode.*")`. Warnings et
erreurs persistés silencieusement.

### 16.2 Logger applicatif — retiré

`logger/logger.py`, une API sans backend importée nulle part, est retiré en
v0.9.2.19 (CR-144) : le journal du § 16.1 est le seul.

---

## 17. Portabilité et dépendances

### 17.1 Portabilité

- Tout `pathlib.Path`, aucune string de chemin en dur
- `./bin/` pour les binaires externes embarqués
- `config.toml` et `profiles.toml` dans le dossier application
- Aucune dépendance au registre Windows ni à `%APPDATA%`
- Fonctionne depuis une clé USB

**Future release :** Python embarqué (embeddable package) pour zéro prérequis système.

### 17.2 Dépendances Python

```
textual        ← TUI
rich           ← affichage console
tomli-w        ← écriture TOML (lecture native Python 3.11+)
requests       ← téléchargement des outils + API métadonnées
beautifulsoup4 ← scraping AlloCiné
numpy          ← corrélation FFT (core/sync.py)
```

Chaque ligne porte un plancher et un plafond (§ 3.1). `tests/test_deps.py`
vérifie que la liste de `main.py` couvre `requirements.txt`, et que
`launch.bat` et `bootstrap.ps1` passent par `dependances.py` plutôt que par une
liste à tenir à la main ; `tests/test_lanceurs.py`, que l'environnement des
tests est dans les bornes.

### 17.3 Binaires externes et licences

| Élément | Nature | Licence | Remarque |
|---|---|---|---|
| ffmpeg | essentiel | GPL-3.0 (build `--enable-gpl --enable-version3`, libx265) | Build *essentials*, ~30 Mo |
| dovi_tool | optionnel | MIT | Binaire Windows unique |
| mkvmerge | optionnel | **GPL-2.0** | ZIP officiel statique, sans DLL, 22 Mo |
| mpv | optionnel | GPL-2.0+ | Publié en `.7z`, extrait via le tar de Windows |
| seconv (Subtitle Edit) | optionnel | MIT | Exécutable autonome de 82 Mo et deux DLL (ZIP de 43 Mo) ; base nOCR et listes de correction du dépôt Subtitle Edit, épinglées à un commit |
| dictionnaire français | optionnel | MPL-2.0 | `fr.dic` / `fr.aff` de LibreOffice, épinglés à un commit, posés en `fr_FR.*` |

**Licence d'IRIS ENCODE.** GPL-3.0-or-later, texte dans `LICENSE` à la racine.
Choisie pour s'aligner sur l'outil central (ce build de ffmpeg est GPL-3.0) et pour
que les contributions, traductions comprises, restent libres. Les dépendances
Python (`textual`, `rich`, `tomli-w`, `beautifulsoup4` : MIT ; `requests` :
Apache-2.0 ; `numpy` : BSD-3-Clause) sont toutes compatibles.

**Binaires externes.** Ils ne sont pas redistribués : `bin/` n'est pas versionné,
le ZIP de release est le `git archive` du tag, et `core/preflight.py` télécharge
chaque outil depuis sa source. IRIS les lance en sous-processus, sans liaison :
leurs licences ne s'étendent pas à son code. Embarquer un jour mkvmerge, mpv ou
ffmpeg dans un ZIP entraînerait les obligations GPL de redistribution (texte de
licence, accès aux sources) — à décider sciemment.

---

## 18. Tests

| Fichier | Portée |
|---|---|
| `tests/smoke_tui.py` | Parcours TUI headless de bout en bout (14 scénarios), **en anglais puis en français**, un processus par langue — **à lancer après toute modification d'écran** |
| `tests/shots_tui.py` | Inventaire visuel : exporte chaque écran en SVG (rendu réel, pas maquette), dans la langue demandée ; sans `resources_files/tests/` (un clone), un jeu synthétique fabriqué par ffmpeg (noms longs, pistes multiples, HEVC HDR10, `.srt` voisin) remplace le matériel réel — 28 prises sur 28 |
| `tests/test_i18n.py` | Socle de la traduction ; règles structurelles : aucun texte en dur aux points d'affichage (`notify`, `Static`, `Binding`…) hors termes intraduisibles du glossaire, aucun texte accentué hors `_()` dans `core/` et `tui/`, aucune comparaison à un texte traduit |
| `tests/test_troncature.py` | Planchers de colonnes : chaque valeur possible tient, **dans chaque langue** |
| `tests/test_deps.py` | Cohérence des listes de dépendances |
| `tests/test_dovi.py` | Wrapper dovi_tool |
| `tests/test_muxer.py` | Génération des commandes mkvmerge, parsing `--gui-mode` |
| `tests/test_preview.py` | Construction des commandes mpv |
| `tests/test_sync.py` | Mesure de décalage sur paires connues |
| `tests/test_updates.py` | Vérification de fraîcheur des outils |
| `tests/test_veille.py` | Veille bloquée pendant un lot, action d'après lot (moteur Windows simulé) |

```bash
python tests/smoke_tui.py     # headless, encode réellement de petits clips, en + fr
python tests/smoke_tui.py fr  # une seule langue
python tests/shots_tui.py --langue en   # inventaire visuel -> _shots/en/*.svg
python -m pytest tests/
```

`pytest.ini` (v0.9.3.4, IE-196) : `testpaths = tests`, `--strict-markers
--strict-config` (un marqueur doit être déclaré), et **`filterwarnings =
error`** — un avertissement fait échouer le test. Il a fait sortir des tubes de
sous-processus jamais fermés (`ResourceWarning`) : `EncoderProcess.wait`,
`MuxProcess.wait`, `TuyauRpu.wait` et les lectures de `sync.py` et
`youtube.py` ferment désormais le leur.

---

## 19. Hors scope

Arbitré ligne par ligne par l'utilisateur le 2026-10-07 (IE-82). Ce qui reste
hors scope, et pourquoi :

| Hors scope | Raison |
|---|---|
| Pistes de commentaire repérées par leur titre | Confort : une piste de commentaire dans une langue gardée est conservée, ce qui ne coûte que de la place ; l'écran des pistes l'écarte d'un `Espace` |
| Badges de langues pour `audio_languages` | Le champ texte (`fre, eng`) suffit, et les deux jeux de codes ISO sont réconciliés |
| Pistes externes en traitement par lot | Chaque greffe demande sa mesure et son contrôle : un fichier à la fois, par construction |
| IPC mpv (réglage dans mpv repris par l'application) | La valeur se retape dans l'écran de recalage ; le gain ne justifie pas un canal nommé par plateforme |
| Collage de parties aux codecs ou définitions différents | Décision de conception : refusé et nommé, jamais rattrapé par un réencodage (§ 9bis.3) |
| `Ctrl+D` vers la corbeille | Windows ne met pas en corbeille un fichier d'un partage réseau, là où vit l'essentiel d'une bibliothèque : la promesse serait fausse. La suppression reste définitive et le dit |

Retirées le même jour, parce que faites : journal persistant
(`~/.iris_encode/iris_encode.log`, avertissements et erreurs), Python embarqué (`bootstrap.ps1`, § 3.1.1), mise à
jour des outils au lancement (`core/updates.py`, § 4.4), file multi-dossiers (la
file d'encodage, § 14.7), Dolby Vision au remux mkvmerge (vérifié le
2026-09-24). Entrée en v0.9.0 : l'analyse en parallèle du mode récursif (IE-117, livrée en v0.8.9.90).

---


## 20. Historique des versions

| Version | Date | Modifications |
|---|---|---|
| 0.1 | 2026-05-12 | Document initial |
| 0.2 | 2026-05-12 | Dolby Vision (strip/preserve/sdr), bitrates par résolution, dovi_tool au preflight |
| 0.3 | 2026-05-12 | Politique audio complète : sélection pistes, transcodage, profils audio, écran Tracks |
| 0.4 | 2026-05-12 | Colonnes redimensionnables · `←` remonter · zone commande ffmpeg · CRUD profils |
| 0.5 | 2026-05-13 | Correction scroll DataTable · PgUp/PgDn/Home/End · refonte builtins · barre de statut |
| 0.6 | 2026-05-14 | **core/dovi.py** · **core/meta.py** (IMDB + AlloCiné) · enrichissement DV au scan, scan récursif, eac3 copy-compat · 9 profils builtin, `strip`→`hdr10`, `preserve`→`dv` · ENCODE_AV1, seuil sur résolution cible, force SKIP→encode · mode HDR10 quality, suspend/resume · TwoLineFooter, barre profil 2 lignes, F3/F7/F8 · refonte TracksScreen · logging · QuitConfirmScreen |
| 0.6.5 | 2026-06-09 | Seuils `near_1080p` paramétrables (`[decision]`, 1600×850) : les sources rognées restent en 1080p HEVC au lieu d'être rabattues en 720p H264 · `_resolve_limits` dissocie cap de résolution et bucket de débit · `F6`/`F7` au dry-run (picker codec et débit par fichier, avec recalcul de l'estimation) · `bitrate_4k_kbps` réduit sur `film_basic`, `film_hd`, `basic_delete` · constantes vidéo mutualisées dans `core/decision.py` |
| 0.7.0 | 2026-06-10 | Normalisation UIX, footer ancré · optimisations Textual · édition codec/débit au dry-run · seuils `near_1080p` paramétrables · profil `cinema_4k_quality` · corrections (affichage version, ancrage footer, seuils de débit) |
| 0.7.1 | 2026-08-06 | Colonne Durée au dry-run · sélecteur de profils en table · correction crash `NoMatches` sur backspace pendant encodage · gestion des événements clavier dans les modales de saisie |
| 0.8.0 | 2026-08-26 | **Greffe de pistes externes** : `core/muxer.py` (mkvmerge), `core/sync.py` (mesure par corrélation), `core/preview.py` (mpv) · écrans DonorPicker, Sync, MuxRun · `F9` piste externe, `m` mesurer, `v` visualiser, `k` extrait, `c` copier décalage, `F3` muxer · **Outils** : mkvmerge et mpv en optionnels, vérification des mises à jour au démarrage (`core/updates.py`) · **Estimation** : colonnes Estim. (Δ%) et Temps estim. adossées à une moyenne mobile de vitesse · **Corrections** : conteneur de sortie suivant les pistes conservées, listes de dépendances vérifiées par test, preflight sans terminal interactif |
| 0.8.0.1 | 2026-08-26 | **`Ctrl+D`** — suppression du fichier sous le curseur depuis le browser, avec confirmation (`DeleteConfirmModal`), sans re-scan du dossier · **Documentation** : consolidation des trois specs en un document unique suivant la version |
| 0.8.0.2 | 2026-08-26 | `stdout`/`stderr` forcés en UTF-8 avant le premier `print` : le démarrage mourait sur un `UnicodeEncodeError` hors console Windows (pipe, fichier, Git Bash, tâche planifiée) |
| 0.8.1.0 | 2026-08-27 | **Greffe d'une piste venue d'un autre montage** : détection des plages par fenêtres de 2 min (`s`), recalage exact des sous-titres et par insertion sur silence pour l'audio (`p`), sous-titres embarqués mesurables · mux préalable par mkvmerge quand une piste est étirée · décalage négatif traduit en `-ss` (fichiers illisibles sur TV) |
| 0.8.1.1 | 2026-08-27 | `GUIDE.md` — guide d'utilisation par écran et par cas, raccourcis relevés depuis les `BINDINGS` |
| 0.8.1.2 | 2026-08-27 | Footer réancré en bas (le `1fr` de la table ne s'appliquait pas : sélecteur de type contre style par défaut du widget), hauteur posée explicitement · raccourcis rangés par rôle, `F1`–`F10` en dernière ligne |
| 0.8.1.3 | 2026-08-27 | Colonne « Temps estim. » renommée « ETA », largeur 14 → 9 |
| 0.8.1.4 | 2026-08-27 | Largeurs de colonnes du browser revues au profit du nom de fichier et des pistes audio · l'accueil repart des largeurs par défaut à chaque lancement |
| 0.8.1.5 | 2026-08-27 | **Crash au lancement sur toute installation neuve** : `_deep_merge` assignait les sous-dictionnaires par référence, la réinitialisation des colonnes vidait `_DEFAULTS` |
| 0.8.1.6 | 2026-08-27 | **Retrait du Dolby Vision sans réencodage** (`VideoAction.STRIP_DV`, § 7.3) : une source 8.1 ou 7 que le profil n'a aucune raison de réencoder sort en `_[hdr10].mkv` par `dovi_tool remove` + mkvmerge — image bit à bit identique, HDR10+ conservé, 2 min 16 s pour un film 4K de 5,7 Go · détection du sous-profil par `dv_bl_signal_compatibility_id` · **sortie HDR10 en 10 bits** : le mode standard encodait en `yuv420p` quelle que soit la source |
| 0.8.1.7 | 2026-08-27 | **`audio_hd_codec`** : transcodage des pistes TrueHD et DTS en AC3/E-AC3 **au débit présent dans la piste** (§ 8.5), plafonds d'encodeur mesurés, repli 7.1 → 5.1 annoncé · débit réel lu via les tags `BPS`/`NUMBER_OF_BYTES` quand le flux n'en déclare pas · **DTS-HD MA enfin reconnu sans perte** (lecture de `AudioTrack.profile`) |
| 0.8.1.8 | 2026-08-27 | **Le débit comparé au seuil est celui de la vidéo seule** (§ 8.1, § 15.1) : le débit du conteneur, audio compris, envoyait au réencodage des fichiers dont la vidéo tenait sous le seuil — 44 % d'écart sur un film porteur d'un TrueHD |
| 0.8.1.9 | 2026-08-27 | Introduction du README : la chaîne de diffusion, les contraintes de chaque maillon, et les choix de conception qui en découlent |
| 0.9.0.8 | 2026-10-25 | **Filtre par codec** (§ 14) : `L` propose aussi les codecs vidéo présents (`codec:hevc`…) ; un critère à la fois · `tests/test_filtre_accueil.py` |
| 0.9.2.0 | 2026-11-08 | **Options sans rescan inutile** (§ 14) : au retour de `Ctrl+O`, un dossier n'est relu que si la durée minimale des titres a changé (CR-98) ; en mode assistant, `F4`, `F5` et `Ctrl+O` répondent sans être annoncés (précisé) ; guides et spec donnent `Ctrl+O` pour les options · `tests/test_revue_interface.py` |
| 0.9.2.4 | 2026-11-09 | **Chargements croisés de l'accueil** (§ 14.1, IE-182) : un `_Releve` ne remplace que celui d'une époque plus ancienne (`_verrou_releve`) ; la liste ne reste plus « en attente » ; `test_accueil_progressif` n'échoue plus par intermittence · `tests/test_accueil_chargements_croises.py` |
| 0.9.2.5 | 2026-11-10 | **Vidéos d'une chaîne YouTube publique** (§ 9.9.1, IE-181) : `url_chaine`, `lister_chaine` (liste à plat par pages de 100, date approchée), `ChaineYouTubeScreen` (définition lue en arrière-plan, cochées d'abord ; réglage commun : définition maximale `Video.hauteur_sous`, sous-titres `sous_titres_communs` ; téléchargement l'un après l'autre) · `YouTubeScreen` rend une liste de fichiers · `tests/test_youtube_chaine.py`, `tests/test_youtube_chaine_ecran.py` |
| 0.9.2.13 | 2026-11-13 | **Fil d'interface et workers** (§ 12.1, § 12.4, § 14.1, § 14.5, IE-191) : relecture du fichier muxé et analyse d'entrelacement dans le worker du mux, chaîne prévue calculée hors du fil d'interface (CR-124) ; filet par fichier dans la boucle d'encodage et dans les workers OpenSubtitles (CR-125) ; un seul scan récursif, aperçu ouvert seulement sur l'accueil, gardé sinon pour `R` (CR-128) · `tests/test_fil_workers.py` |
| 0.9.2.14 | 2026-11-13 | **Écran des pistes et assistant** (§ 14.0, § 14.1, § 14.2, IE-192) : `F4` refait la décision entière, sous-titres compris, et les cases (CR-132) ; un débit choisi sur un SKIP survit au forçage (CR-133) ; bandeau d'aide et seconde ligne de la barre de profil dessinés (CR-135) ; lignes reconstruites à chaque bascule, ligne vidéo sur deux lignes, `—` sans réencodage (CR-136) ; l'assistant garde la piste audio d'origine (CR-138) · `tests/test_ecran_pistes_suivi.py` |
| 0.9.2.15 | 2026-11-13 | **Aperçu et estimation** (§ 12.3, § 14.6, IE-193) : vitesse mesurée rangée par encodeur effectif, rien pour une copie (`encodeur_prevu`, CR-126) ; l'aperçu compte les lignes retenues, estime et teinte comme l'accueil (`texte_estimation`), Estim. 14 et Résolution 18 avec ellipse, lots dans l'ordre des lignes, préréglage de la décision, tailles lues une fois (CR-137) · `tests/test_apercu_estimation.py` |
| 0.9.2.16 | 2026-11-13 | **Interface : touches et libellés** (§ 14, § 14.1, § 14.8, IE-194) : `+/-` du formulaire de profil (`event.character`, CR-134) ; palette de commandes Textual désactivée (CR-139) ; touches sans effet annoncées — piste d'origine, champ DV, `P` pendant mkvmerge —, écart arrondi avant son signe (`ecart_pct`), `und` affiché « ? », `Ctrl+` gardé dans les notations composées, chemin de la barre d'état coupé au milieu (CR-141) · `tests/test_touches_et_libelles.py`, `tests/test_profile_form.py` |
| 0.9.2.17 | 2026-11-13 | **Documentation** (§ 14, IE-195) : le guide `H` couvre treize fenêtres de plus, `NON_DOCUMENTES` motive les autres ; filtre, `↵` de l'écran des pistes et nom du recalage corrigés (CR-142) ; taille de fenêtre minimale dans les README et guides ; commentaires périmés et saut de page d'un docstring (CR-143) · `tests/test_aide.py` |
| 0.9.2.18 | 2026-11-13 | **Tests** (IE-196, sans changement de l'application) : `conftest.globales_isolees` restaure huit variables de module de plus, copie les dictionnaires et ensembles (CR-146) ; outils réels cherchés dans `bin/` puis le `PATH` (`tests/outils_reels.py`, CR-147) ; smoke et captures dans un bac à sable (profils, `config.toml`, analyses), OpenSubtitles dans le dossier du test, chaînes brutes (CR-148) |
| 0.9.2.19 | 2026-11-13 | **Hygiène** (§ 8.1, § 15.2, § 16.2, IE-197) : le scan récursif saute corbeille et dossiers système (CR-130) ; `logger/` retiré, imports inutiles, codecs que ffprobe ne rend pas, largeurs de l'accueil gardées en mémoire, ligne de `sync.py` (CR-144) ; `analyses.json` réécrit une fois par jour, verrous rendus, octets écrits lus pour un MP4 seulement, pistes du donneur lues dans un worker, liste des fichiers du donneur par `scandir` (CR-145) · `tests/test_hygiene.py` |
| **0.9.3.0** | 2026-11-13 | **Release.** Rassemble 0.9.2.10 à 0.9.2.19 : la revue de code du 2026-11-13 traitée de IE-188 à IE-197 — formats et seuils, réglages mal typés, fil d'interface et workers, écran des pistes et assistant, aperçu et estimation, touches et libellés, guide `H` complet, tests isolés, hygiène |
| 0.9.3.1 | 2026-11-14 | Un tag `BPS` qui dépasse le débit du conteneur — recopié par ffmpeg depuis la source — est écarté du débit vidéo : un HEVC sous la cible n'est plus réencodé en HEVC · les statistiques des pistes réencodées sont vidées des sorties (IE-199) |
| 0.9.3.2 | 2026-11-14 | **`F10 Quitter` dans l'en-tête**, à côté de `F11 Plein écran`, plus au pied de page de chaque écran · **`A` bascule tout / aucun** sur l'accueil, `N` retirée (IE-200) · `tests/test_entete_quitter.py`, `tests/test_bascule_selection.py` |
| 0.9.3.3 | 2026-11-14 | **La sortie ne reprend plus le titre de la source** (§ 8.8, IE-198) : titre global vidé par les quatre commandes qui écrivent une sortie finale (`build_command`, `build_strip_mp4`, `build_dv_mp4_remux`, `build_strip_command`) ; titres de piste gardés · `tests/test_titre_sortie.py` |
| 0.9.3.4 | 2026-11-14 | **`pytest.ini`** (§ 18, IE-196) : avertissements en erreurs, marqueurs stricts ; les tubes des sous-processus sont fermés à la fin de chacun (`EncoderProcess`, `MuxProcess`, `TuyauRpu`, `sync`, `youtube`) · **`shots_tui.py` sur un clone** : jeu synthétique quand `resources_files/tests/` manque, 28 prises sur 28 au lieu de 7 |
| 0.9.3.36 | 2026-12-14 | **Anime fondu dans Series** (§ 6, § 6.1, § 8.6, IE-214) : preset `anime` retiré du fichier livré ; `serie` et `serie_4k` gardent `jpn` et `ass_keep_original` ; `profiles.fusionner_anime` migre une fois tout `profiles.toml` existant (copie `.avant-fusion-anime`, `[app] migrations_profils`), annoncé au montage ; `PRESETS_AJOUTES` vide · `tests/test_fusion_anime.py` (remplace `test_preset_anime.py`) |
| 0.9.3.37 | 2026-12-15 | **Durée de l'image et du son mesurée sans étiquette `DURATION`** (§ 14.7, IE-215) : `scanner._fin_image_et_son` lit la fin des derniers paquets vidéo et audio quand aucune durée de piste n'est lisible ; un Matroska sans ces étiquettes gardait la durée du conteneur, allongée par un sous-titre, et sa sortie MP4 complète était effacée (Genius S01E10) · `tests/test_duree_utile.py` |
| 0.9.3.38 | 2026-12-15 | **Débit vidéo sur la durée de l'image et du son** (§ 15.1, IE-216) : le débit du conteneur, avant soustraction des autres pistes, se reprend sur `duration` quand un sous-titre allonge le conteneur ; Genius S01E10 passe de 8 733k à 9 448k (9 446k mesurés) · `tests/test_duree_utile.py` |
| 0.9.3.39 | 2026-12-16 | **Un ffmpeg mort sans message dit son code** (§ 14, IE-217) : `encoder.arret_muet` nomme un plantage Windows (NTSTATUS en hexadécimal) ou un arrêt sur une ligne de progression, à l'écran et au journal ; la cause n'était que la dernière progression (Berlin Station sur le portable) · `tests/test_capacites.py` |
| 0.9.3.40 | 2026-12-19 | **Un passage d'une vidéo YouTube** (§ 9.9.0, IE-218) : champ Fin de `YouTubeScreen`, `youtube.lire_passage`, `--download-sections` sans réencodage, sous-titres recalés par `core/passage.py` · `Échap` arrête aussi les enfants de yt-dlp · `tests/test_youtube_passage.py`, `tests/test_passage_sous_titres.py`, `tests/test_youtube_passage_ecran.py` |
| 0.9.3.54 | 2026-12-31 | **Une sortie ne prend son nom qu'une fois finie** (§ 12.4, IE-232) : `.iris_encours` pendant l'écriture (file, mux `F3`, jonction), `decision.publier` après les contrôles et avant la suppression de la source ; `decision.nom_libre`, `build_command(sortie=…)` · arbre de décision relevé · `tests/test_sortie_encours.py` |
| 0.9.3.53 | 2026-12-29 | **Les pistes de la sortie portent un nom** (§ 8.5, IE-230) : nom d'une piste MP4 lu sous `name` et réécrit ; piste sans nom nommée d'après sa langue, son codec et ses canaux (`core/noms_pistes.py`) · `tests/test_noms_pistes.py` |
| 0.9.3.52 | 2026-12-22 | **Arbre de décision relevé sur la 0.9.3.51** (outil de documentation, aucun code de l'application) : pièces 3.1 (`.iso`), 5.2 (Video Basic en AAC), 6.3, 7.2 et 10 (source trouée gardée), vue A3 ; numéros de ligne recalés |
| 0.9.3.51 | 2026-12-22 | **Video Basic sort tout son audio en AAC** (§ 6.1, § 8.5, § 8.6, IE-229) : `copier_pistes` ne recopie plus que l'AAC, `decision._aac_spec` convertit le reste au forfait sans dépasser la source, canaux gardés · `tests/test_copier_pistes.py` |
| 0.9.3.50 | 2026-12-22 | **Une source abîmée est nommée, et gardée** (§ 14, IE-228) : `EncoderProcess.trous`, `encoder.source_abimee`, `run._abimee` · `tests/test_source_abimee.py` |
| 0.9.3.49 | 2026-12-22 | **Un dossier temporaire par IRIS** (IE-227) : `core/temporaire.py`, effacé à la sortie ; extrait, comparaison, image de proportion, piste extraite · `tests/test_dossier_temporaire.py` |
| 0.9.3.48 | 2026-12-22 | **Tests isolés aussi à l'échelle du fichier** (IE-226) : `globales_isolees_du_module` · `tests/conftest.py` · aucun changement de l'application |
| 0.9.3.47 | 2026-12-22 | **`R` n'est plus refusé quand la file est longue** (§ 12.1, IE-225) : la prévision des chaînes tient dans un seul worker par lot (`_prevoir_chaines`, `_prochaine_prevision`) · `tests/test_fil_workers.py` |
| 0.9.3.46 | 2026-12-22 | **Ouvrir directement un `.iso`** (§ 15.7, IE-224) : DVD lu dans l'image (`core/iso.py`, `FichierIso`), Blu-ray monté sans lettre de lecteur et démonté à la sortie · sortie à côté du `.iso`, à son nom |
| 0.9.3.45 | 2026-12-20 | **Arbre de décision relevé sur la v0.9.3.44** : pièce 10 (contrôle de la sortie, IE-223 ; ffmpeg muet, IE-217), renvois de ligne · `outils/arbre_decision.py` · aucun changement de l'application |
| 0.9.3.44 | 2026-12-20 | **La durée de la sortie ne compte plus les sous-titres** (§ 14.7, IE-223) : `encoder.defaut_sortie` la mesure par `scanner._duree_image_et_son`, comme celle de la source ; un MKV complet à long sous-titre était effacé, un MKV écourté pouvait passer · `tests/test_duree_utile.py` |
| 0.9.3.43 | 2026-12-20 | **Un passage YouTube commence avec son son** (§ 9.9.0, IE-222) : `passage.caler_sur_l_image`, une sonde d'une seconde situe l'image clé · `tests/test_youtube_passage_ecran.py`, `tests/test_passage_sous_titres.py` |
| 0.9.3.42 | 2026-12-19 | **Un lecteur réseau muet ne retient plus la liste des volumes** (§ 14, IE-221) : `file_tree.est_reseau`, `BrowserScreen._mesurer_reseau` · `tests/test_lecteurs_muets.py` |
| 0.9.3.41 | 2026-12-19 | **Fin de l'image et du son mesurée jusqu'au bout** (§ 14.7, IE-219) : `scanner._fin_image_et_son` lit des fenêtres à fin absolue ; une longueur relative se comptait depuis l'image clé précédente, et une sortie complète était jugée « incomplète » · `tests/test_duree_utile.py` |
| 0.9.3.35 | 2026-12-13 | **Temps restant d'un réencodage DV** (§ 14.7, IE-206) : la passe vidéo de `_encode_dv` pose `_last_progress` et la ligne d'avancement ; effacé à l'étape suivante · `tests/test_avancement_dv.py` |
| 0.9.3.34 | 2026-12-12 | **Écran Pistes : la source suit la session** (§ 14.2, IE-213) : « (session) » au lieu de « (profil) » ; règle H.264 sous 3 000k précisée dans `docs/determination-debit` (réencodé au palier au-delà de + 10 %) · `tests/test_ecran_pistes_suivi.py` |
| 0.9.3.33 | 2026-12-12 | **Cadence déclarée fausse** (§ 15, IE-209) : au-delà de 60 i/s déclarées, `scanner._cadence_mesuree` vérifie sur les horodatages ; la cadence réelle va dans `frame_rate` (`cadence_corrigee`) et `encoder.cadence_imposee` pose `-r` ; le débit sortait à 1/8 de la cible, et la passe vidéo Dolby Vision avec huit fois trop d'images · `tests/test_cadence_declaree.py` |
| 0.9.3.32 | 2026-12-12 | **Le refus d'une mesure reste sur sa piste** (§ 14.4) : `ExternalTrack.mesure`, `donneur`, `refus_en_attente` ; `SyncResult.cause`, `candidat_utile`, `anchor_mismatch` ; `F`/`G`/`P` par piste, plages du même donneur seulement (F6) ; recours du bandeau selon la cause ; message rattaché à sa piste · `tests/test_refus_par_piste.py` |
| 0.9.3.31 | 2026-12-11 | **Une piste greffée non recalée se confirme avant de sortir** (§ 14.4) : `muxer.pistes_non_recalees` (origine `NONE` : jamais mesurée ou mesure refusée), `common.confirmer_greffes` avant `F2` (recalage, assistant, aperçu, accueil), `F3` et le mux de l'assistant ; l'étape 4 de l'assistant le signale · `tests/test_greffes_non_recalees.py` |
| 0.9.3.30 | 2026-12-09 | **La durée attendue ne compte plus les sous-titres** (§ 14.7, IE-211) : `scanner._duree_image_et_son` prend la plus longue des pistes vidéo et audio (ffprobe ou étiquette `DURATION`), bornée par celle du conteneur ; un sous-titre finissant une à sept minutes après l'image faisait juger écourtée, puis effacer, une sortie MP4 complète · `tests/test_duree_utile.py` |
| 0.9.3.29 | 2026-12-05 | **Vue d'ensemble A3 de l'arbre de décision** (outil de documentation, aucun code de l'application) : `outils/arbre_decision.py --a3` produit `IRIS_Encode_arbre_de_decision_A3_v<RELEVE>.pdf`, les 22 pièces condensées en onze blocs sur une page A3 paysage ; chaque bloc est dessiné dans les deux sens et la page retient l'orientation et les coupures de rangées qui donnent la plus grande échelle commune (5,4 pt au relevé 0.9.3.27, alerte sous 5 pt) |
| 0.9.3.28 | 2026-12-05 | **Schéma de la chaîne de diffusion** (documentation seule, aucun code) : `docs/img/chaine_diffusion_fr.svg` / `_en.svg`, affiché dans les README et dans la synthèse `chaine-de-diffusion` du wiki ; le wiki suit le serveur Jellyfin, qui transcode désormais sur le GPU |
| 0.9.3.27 | 2026-12-04 | **Preset Anime** (§ 6, § 6.1, § 8.6, § 12.0, IE-210) : preset `anime` livré après `serie_4k`, débits de Série (banc du 2026-12-04), audio `fre` / `jpn` / `eng` ; `ass_keep_original` : chaque ASS de dialogue converti sort en SRT, avec les drapeaux de la piste, suivi de l'ASS d'origine sans « défaut », polices gardées, « → SRT + ASS » à l'écran, case du formulaire ; un preset livré nouveau (`PRESETS_AJOUTES`) est ajouté **une fois** à un `profiles.toml` existant, à sa place, et annoncé — la liste des presets proposés vit dans `config.toml` (`[app] presets_proposes`), un preset supprimé ne revient pas · `tests/test_preset_anime.py`, `test_ass_srt.py` |
| 0.9.3.26 | 2026-12-04 | **Débits du futur profil Anime mesurés** (documentation seule, aucun code) : `docs/determination-debit.md` / `.fr.md` § 5, `docs/conception-debits.md` § 12, courbes `docs/img/paliers_anime_*.svg` · paliers retenus = ceux du profil Série (1080p 2 000 / 2 500 / 3 500k, 720p 1 500 / 2 000 / 2 500k) |
| 0.9.3.25 | 2026-12-04 | **Accueil : dossiers `.trickplay` masqués** (§ 14.1, « Dossiers masqués ») : `FileNavigator.list_subdirs` écarte les vignettes de Jellyfin, `scan_directory_recursive` n'y entre plus · `tests/test_accueil.py`, `tests/test_scan_recursif.py` |
| 0.9.3.24 | 2026-12-04 | **Dossier `.trickplay` supprimé avec la source** (§ 14.7) : `<nom>.trickplay\` de Jellyfin rejoint les annexes, après encodage ou remux (`X`, `F8`) et avec `Ctrl+D` · `core/annexes.py`, `tests/test_annexes.py` |
| 0.9.3.23 | 2026-12-03 | **Une sortie SDR ne garde plus les métadonnées HDR10 statiques** (§ 8, IE-208) : `sidedata=mode=delete` (écran de mastering, MaxCLL) après tout tone mapping, profil 5 compris. |
| 0.9.3.22 | 2026-12-03 | **Nom des profils à l'écran** (§ 6) : le nom affiché remplace l'identifiant partout dans l'interface ; preset « Movie 4K HDR10 » renommé « Movie 4K » (« Film 4K »), ancien nom reconnu. |
| 0.9.3.21 | 2026-12-03 | **Suites de la revue des presets** (§ 6, IE-208) : noms des presets livrés en anglais, traduits à l'affichage (anciens noms français reconnus) ; Video Basic livré ; outil `libplacebo` sondé au lancement sur les encodeurs du principal, refus de pilote → tone mapping au processeur, profil 5 et agrandissement refusés dès la décision. |
| 0.9.3.20 | 2026-11-29 | **Corrections de la revue des presets** (§ 6, § 8.4, IE-208) : migration reconnue à tout preset livré ou table `niveaux` ; surcharges réservées au preset actif et retirées par un formulaire sans écart ; scan récursif gardé vidé à tout choix de session ; tone mapping GPU après essai Vulkan (`dovi.vulkan_ok`) ; SD = petit côté ≤ 576 et grand côté ≤ 1 024. Arbre de décision relevé en 0.9.3.20 ; `docs/conception-debits.md`. |
| 0.9.3.19 | 2026-11-29 | **Tone mapping SDR sur la carte graphique** (§ 8.4, § 4, IE-208) : `encoder.filtre_tonemap_sdr` — tout SDR tiré d'un HDR10 ou d'un DV passe par `libplacebo` (Vulkan, BT.2390, RPU appliqué pour un DV) quand `dovi.ffmpeg_dv()` existe, repli sur Hable au processeur sinon ; l'outil Dolby Vision devient l'outil libplacebo (preflight, raisons) ; planches comparatives validées par l'utilisateur |
| 0.9.3.18 | 2026-11-29 | **Pistes recopiées telles quelles** (§ 6.1, § 8.5, § 8.6, IE-208) : `copier_pistes` (Video Basic) garde toutes les langues, recopie tout l'audio sans secours AAC, ne convertit aucun sous-titre, garde les PGS doublés ; une greffe sans perte recopiée impose le MKV ; case du formulaire · `tests/test_copier_pistes.py` |
| 0.9.3.17 | 2026-11-29 | **Presets à niveaux** (§ 6, § 6.1, § 6.3, § 14.1, IE-208) : quatre presets (`serie`, `serie_4k`, `film_1080p`, `film_4k_hdr10`) à niveaux basic / standard / high, et `video_basic` ; `nom` affiché ; profil effectif (`profil_effectif`) lu par tout écran qui décide ; migration du `profiles.toml` (copie `.avant-presets`, anciens profils retirés, message au démarrage) ; repli de l'actif sur `film_1080p` ; choix de session `N` / `Ctrl+U` / `X` (confirmé), jamais écrits ; `B` en mode manuel : options du preset pour la session, « Enregistrer comme profil » ; formulaire `F5` au niveau de la session (`vue_niveau`, `reporter_saisie`), sans suppression ni agrandissement · `tests/test_profil_effectif.py`, `test_migration_presets.py`, `test_choix_session.py`, `test_reporter_saisie.py`, `test_options_session.py` |
| 0.9.3.16 | 2026-11-29 | **Débits mesurés** (§ 6.1, § 8.1, IE-207) : CAS 1 ter testé avant le CAS 1, `min(cible ; max(0,70 s ; min(0,85 s ; 4 250k)))` dès 3 000k (`h264_to_hevc_ratio` abandonné) ; CAS 2 d'une 4K ramenée en 1080p à `min(cible ; max(2 000k ; 0,85 × source) ; source)` ; agrandissement réservé aux SD (≤ 576 lignes), 1080p à `bitrate_upscale_sd_kbps` (2 500) · `tests/test_debits_mesures.py` |
| 0.9.3.15 | 2026-11-24 | **Arbre de décision relevé sur 0.9.3.15** : pièces 3.2 (en-tête HEVC sans paramètres), 8.4 (retrait DV vers MP4 sans en-tête vide), 9 (`hevc_mp4toannexb` sur une copie), 10 (sortie refusée par ffprobe) et synthèse ; numéros de ligne de `core/encoder.py` recalés ; `IRIS_Encode_arbre_de_decision_v0.9.3.15.pdf` remplace celui de 0.9.3.13 · test de garde du retrait DV vers MP4 (`tests/test_hvcc_sans_parametres.py`) |
| 0.9.3.14 | 2026-11-24 | **HEVC à paramètres hors en-tête recopié en MP4** (§ 8.6, § 14.7, IE-205) : la recopie en MP4 `hvc1` d'une source dont la `hvcC` n'a aucun VPS/SPS/PPS écrivait une `hvcC` vide, fichier illisible ; `scanner` le repère (`parametres_hors_entete`), `build_command` passe alors `-bsf:v hevc_mp4toannexb` · `defaut_sortie` met en ERREUR une sortie que ffprobe refuse, la source reste · `outils/reparer_hvcc.py` répare les sorties déjà écrites · `tests/test_hvcc_sans_parametres.py`, `tests/test_sorties_protegees.py` |
| 0.9.3.13 | 2026-11-23 | **Arbre de décision relevé sur 0.9.3.13** : pièce 5.3 (secours AAC), motif de remux et passes audio DV complétés, numéros de ligne recalés ; `IRIS_Encode_arbre_de_decision_v0.9.3.13.pdf` (22 pièces) remplace celui de 0.9.3.11 |
| 0.9.3.12 | 2026-11-23 | **Piste AAC stéréo de secours** (§ 8.5) : `audio_aac_fallback`, avant chaque piste gardée qui n'est pas en AAC, seule par défaut ; motif de remux ; case du formulaire de profil · `tests/test_aac_secours.py` |
| 0.9.3.11 | 2026-11-22 | **Document de l'arbre de décision** : `outils/arbre_decision.py` produit `IRIS_Encode_arbre_de_decision_v<version>.pdf` (21 schémas, de l'entrée à la sortie, prêt à diffuser) ; contenu relevé à la main sur le code (`RELEVE`), avertit quand il diffère de `version.py` |
| 0.9.3.10 | 2026-11-21 | **Repère d'épisode gardé à la coupe d'un nom ; colonne État à 38** (§ 14.7) : `tronquer_nom` (accueil, écran Encodage), « Une.Serie…S01E02…ROUPE.mkv » ; `LARGEUR_ETAT = 38`, vitesse masquée en pause · `tests/test_run_colonne_fichier.py` |
| 0.9.3.9 | 2026-11-21 | **Écran Encodage : colonne Fichier ajustée à la fenêtre** (§ 14.7) : la place que laissent les autres colonnes, nom coupé au milieu comme à l'accueil, suit le redimensionnement (`RunScreen._largeur_fichier`) · `tests/test_run_colonne_fichier.py` |
| 0.9.3.8 | 2026-11-21 | **ASS/SSA convertis en SRT** (§ 6.1, § 8.6, IE-204) : `ass_to_srt`, activé dans les profils livrés `series_*` et `anime` ; conversion propre à IRIS (`core/ass.py`) — italique, gras, haut gardés, couleurs, positions et dessins retirés ; pistes de panneaux et de chansons laissées en ASS ; polices jointes retirées quand plus aucun ASS ne sort ; un ASS converti fait remuxer · `tests/test_ass_srt.py` |
| 0.9.3.7 | 2026-11-17 | **Une sortie SDR en main10 garde son `10bits`** (§ 8.7) : depuis IE-201, le HEVC de NVENC ressort en 10 bits même en SDR, et le nom retirait encore la profondeur ; elle ne part plus que d'une sortie en 8 bits (`encoder.hevc_sdr_en_10_bits`, `decision.set_hevc_sdr_10_bits`) · `tests/test_hdr_audio_nom.py` |
| 0.9.3.6 | 2026-11-16 | **HEVC NVENC en main10, SDR compris** (§ 12, IE-201) : `yuv420p10le` + `main10` (`scale_cuda=format=p010le` sur la carte) quand `hevc_nvenc` s'ouvre en 10 bits au sondage ; +0,1 à +0,4 VMAF au même débit, mesuré sur RTX A4500 ; QSV, AMF, libx265 inchangés · `tests/test_nvenc_main10.py` |
| 0.9.3.5 | 2026-11-16 | **Conversion H.264 → HEVC à débit dérivé de la source** (§ 6.1, § 8.1 CAS 1 ter, IE-202) : opt-in `convert_h264`, 70 % du débit source (`h264_to_hevc_ratio`), rien sous 2 500k (`h264_min_kbps`), pas sous 1080p ; trois champs dans l'éditeur de profils · `tests/test_conversion_h264.py` |
| 0.9.2.12 | 2026-11-13 | **Fichiers de réglages** (§ 5, § 6.2, § 14.8, IE-190) : `config.toml` mal typé ramené aux défauts clé par clé (CR-121) ; valeurs invalides de `profiles.toml` écartées et nommées, langue écrite seule lue comme une liste (CR-120) ; premier lancement et journal sans écriture possible (CR-122) ; le formulaire garde un `preset_encoder` hors liste (CR-131) · `tests/test_reglages_types.py` |
| 0.9.2.11 | 2026-11-13 | **HDR sous la tranche 1080p** (§ 8.1, § 14.0, IE-189) : la décision automatique garde en HEVC toute source dont la sortie reste HDR, comme le forçage ; H264 seulement pour une sortie SDR (CR-118) · `tests/test_hdr_tranche.py` |
| 0.9.2.10 | 2026-11-13 | **Sous-titres et conteneur** (§ 8.6, IE-188) : `mov_text` converti en SubRip vers Matroska (`-c:s:N srt`, CR-117) ; en `container = "mp4"`, seuls les sous-titres doublés par un texte de même langue et de même nature sont écartés, sinon le conteneur cède ; pistes écartées nommées dans l'Aperçu (CR-119) · `tests/test_mov_text_mkv.py`, `tests/test_conteneur.py` |
| 0.9.2.9 | 2026-11-13 | **Fichiers du recalage** (§ 9, § 12, IE-187) : nom de piste recalée numéroté tant qu'il est pris (`SyncScreen._fichier_recale`, CR-115) ; `K` ne lit plus un donneur conteneur pour sa première réplique (CR-116) ; `.srt` UTF-16 à BOM ni déclaré à ffmpeg ni lu en cp1252 (`encodage_texte`, `sync._read_text`, CR-123) · `tests/test_recalage_fichiers.py` |
| 0.9.2.8 | 2026-11-13 | **Géométrie** (§ 8, IE-186) : vidéo verticale jugée sur le grand et le petit côté, cadre posé dans son orientation (`is_4k`, `_resolve_limits`, CR-114) ; fichier sans flux vidéo illisible, « no video stream » (`scan`, CR-129) ; définition produite affichée dans l'Aperçu et les pistes (`encoder.definition_sortie`, CR-140) · `tests/test_geometrie.py` |
| 0.9.2.7 | 2026-11-13 | **Rien n'est écrasé ni supprimé sur un succès supposé** (§ 9.7, § 14.7, IE-185) : le mux d'un fichier numérote un nom déjà pris (`muxer.sortie_mux_libre`, CR-113) ; la sortie est contrôlée — présente, non vide, durée cohérente — avant de supprimer la source, sur la passe principale et les deux chemins Dolby Vision (`encoder.defaut_sortie`, CR-127) · `tests/test_sorties_protegees.py` |
| 0.9.2.6 | 2026-11-10 | **Touches en majuscule** (§ 14) : `IrisEncodeApp._check_bindings` rejoue la minuscule (`lettre_minuscule`) quand rien ne répond à la majuscule ; une saisie garde la lettre (`check_consume_key` de Textual) · `tests/test_touches_majuscules.py` |
| 0.9.2.3 | 2026-11-09 | **Piste audio sans décodeur exclue** (§ 8.5) : codec `unknown` (audio chiffré d'une release WEB) écarté avant toute règle, sélection manuelle comprise ; rôle de piste originale reporté sur la première piste lisible · `tests/test_audio_illisible.py` |
| 0.9.2.2 | 2026-11-09 | **Entrelacement hors du listage** (§ 8.1, § 14.1, IE-174) : `scan()` ne relit qu'une analyse gardée ; seconde passe de l'accueil avec jauge ; `_apres_entrelacement` pour `F1`, `F2`, `T`, l'assistant ; `core/analyses.py` (`data/analyses.json`, clé sans le chemin, expiration 180 jours) · `tests/test_entrelacement.py`, `tests/test_accueil_entrelacement.py` |
| 0.9.2.1 | 2026-11-09 | **Clés d'API dans les options** (§ 14.8) : section « Clés d'API » d'`OptionsScreen` (bouton qui ouvre `ClesScreen`), `K` retiré de la gestion des profils ; les messages d'OpenSubtitles renvoient à `Ctrl+O` · `tests/test_cles.py` |
| 0.9.1.36 | 2026-11-08 | **Réglages dès le lancement** (§ 14) : la liste des volumes annonce `F4` Profil, `F5` Gérer et `Ctrl+O` Options (nouvelle, `BrowserScreen.action_open_options`, aussi dans un dossier) ; sa barre d'état nomme le profil actif · `tests/test_revue_interface.py` |
| 0.9.1.35 | 2026-11-08 | **Filtrer par pistes** (§ 14) : `L` propose « Audio DTS » et « Sous-titres image : PGS, VobSub » quand le dossier en contient · `tests/test_filtre_accueil.py` |
| 0.9.1.34 | 2026-11-08 | **Colonne Audio compacte** (§ 14) : `audio_summary` regroupe les pistes d'un même format (`ac3 5.1 fre+eng`), la colonne Fichier retrouve sa place · `tests/test_revue_interface.py` |
| 0.9.1.33 | 2026-11-08 | **Revue d'interface, suite** (§ 14) : pied réduit au parcours en mode assistant · fil d'avancement de l'assistant · colonnes Décodage / Filtres / Encodage · volumes sans bande vide, partage des lecteurs réseau (`emplacements.lecteurs_reseau`) · sorties d'IRIS comptées dans la barre d'état · bouton actif marqué dans `ConfirmModal` · `tests/test_revue_interface.py` |
| 0.9.1.32 | 2026-11-08 | **Pied de page allégé, colonnes de l'accueil** (§ 14, § 14.11, revue d'interface) : navigation de table et redimensionnement des colonnes retirés du pied de page (`footer_line2` sans `nav` ni `resize`, `ColumnResizeMixin` en `show=False`) · `Ctrl+Début  Volumes`, touche `Home` traduite avec le contexte `key name` · Audio à la largeur de son contenu, nom de fichier coupé au milieu · le pied de la gestion des profils garde Retour et Volumes après le formulaire · `tests/test_pied_allege.py` |
| 0.9.1.31 | 2026-11-08 | **Télécharger une vidéo YouTube** (§ 9.9, IE-180) : `core/youtube.py` (`analyser`, `commande`, `Telechargement`), `YouTubeScreen` (`U` à l'accueil) · yt-dlp et Deno au preflight dans `bin/yt-dlp/`, suivis par la veille · `[app] youtube_dir`, réglable dans Options · `tests/test_youtube.py` |
| 0.9.1.30 | 2026-11-08 | **Télécinéma inverse** (§ 8.1, IE-174) : `core/entrelacement.py` — sources SD sondées (`idet`, `fieldmatch`, `mpdecimate`), `VideoInfo.entrelacement` ; télécinéma → `fieldmatch` + `bwdif` (+ `decimate` pour un 3:2 régulier), vraie vidéo non déclarée → `bwdif deint=all` ; `FileDecision.filtre_entrelacement`, `telecine_inverse` ; affiché dans l'assistant et l'aperçu · `tests/test_entrelacement.py` |
| 0.9.1.29 | 2026-11-08 | **Comparer les proportions** (§ 8.1, IE-173 3/3) : `V` dans la fenêtre `P`, `sar.apercu` / `build_apercu` (`thumbnail`, deux largeurs affichées côte à côte, `drawtext`, repli sans étiquettes), image ouverte dans la visionneuse du système · `tests/test_sar.py`, `tests/test_sar_ecran.py` |
| 0.9.1.28 | 2026-11-08 | **Choix de la proportion** (§ 8.1, IE-173 2/3) : `P` dans les pistes et l'assistant, `tui/screens/sar.py` · « ⚠ » à l'accueil (Résol.) · `decision.choisir_sar`, `Reglages.sar`, `VideoInfo.sar_confirme`, `sar.choix` · estimation gardée par (chemin, taille, date) · aide `P`, GUIDE § 4.9ter · `tests/test_sar.py`, `tests/test_sar_ecran.py` |
| 0.9.1.27 | 2026-11-08 | **Source SD sans SAR** (§ 8.1, IE-173 1/3) : `core/sar.py` (`sar_douteux`, `estimer`, `mesurer_cadre` par `cropdetect`, `format_connu` par Wikidata P2061) · `VideoInfo.sar_impose`, `sar_estimation`, `sar_effectif` · `setsar` avant les pixels carrés, `-aspect` sur une vidéo recopiée, motif de remux « SAR » · `tests/test_sar.py` |
| 0.9.1.26 | 2026-11-07 | **VobSub convertis en SRT par OCR** (§ 8.1, § 8.6, IE-179) : `ocr.CODECS`, `build_extraction` (`.sup` pour un PGS, `.mks` + `-f matroska` pour un VobSub) · `motifs_remux` nomme `VobSub` · messages de l'étape sans « PGS » · `tests/test_ocr_decision.py`, `test_ocr_execution.py` |
| 0.9.1.25 | 2026-11-07 | **PGS convertis en SRT par OCR** (§ 4.1, § 8.6, § 17.3, IE-176) : `core/ocr.py` (seconv, nOCR + `FixCommonOcrErrors`), installé dans `bin/seconv/` par `preflight.install_seconv` (empreintes épinglées dans `data/ffmpeg_releases.toml`) · `FileDecision.sous_titres_ocr` / `ocr_prevu` (français, anglais, forcés compris, PGS remplacé) · un PGS converti fait remuxer · `RunScreen._ocr_sous_titres`, repli sur le PGS avec avertissement · `build_command` rend langue, nom et drapeaux à un sous-titre refait · `tests/test_ocr_outil.py`, `test_ocr_decision.py`, `test_ocr_execution.py` |
| 0.9.1.24 | 2026-11-07 | **Nouveau jeu de profils livrés** (§ 6) : douze profils — `movie_4k_*`, `movie_1080p_*`, `series_*` en high / std / basic, `anime`, `upscale_1080p`, `video_basic_delete` —, tous en `dolby_vision = "hdr10"`, cascade de débits par niveau · la migration `serie_*` → `series_*` reste pour les anciens fichiers, ses cibles ne sont plus livrées · `tests/test_profils_livres.py` connaît les clés d'agrandissement |
| 0.9.1.23 | 2026-11-06 | **Forfait multicanal en E-AC3** (§ 8.5) : `audio_hd_codec = "eac3"` fait sortir aussi le forfait 5.1 / 7.1 en E-AC3 (FLAC, PCM, Opus, HD au débit illisible) · `tests/test_audio_hd.py` |
| 0.9.1.22 | 2026-11-06 | **Remux** (§ 8.1, § 8.3, IE-175) : `VideoAction.REMUX`, `motifs_remux`, `ajuster_remux` — une vidéo bonne dont une piste audio retenue est convertie ou un PGS doublé est retiré n'est plus laissée en SKIP · vidéo recopiée par `build_command` · entrée « Remux » du filtre `L` · `tests/test_remux.py` |
| 0.9.1.21 | 2026-11-04 | **Super-résolution, extrait de comparaison** (§ 14.6, IE-172, D17) : `K` dans l'Aperçu, une passe à gauche et deux passes à droite sur la même bande centrale, encodé comme le fichier final (`build_comparaison_command`, `fenetre_comparaison`), ouvert dans mpv avec une étiquette (`open_file(…, osd)`) · `tests/test_comparaison_sr.py`, étape [9a] du smoke test |
| 0.9.1.20 | 2026-11-04 | **Super-résolution, profil, Aperçu et nommage** (§ 6.1, § 8.7, § 14.6, IE-169) : clés `upscale`, `upscale_passes`, `bitrate_480p_kbps` dans le formulaire (un choix pour deux clés), colonne Agrandir des profils, `U` de l'Aperçu dans les deux sens, colonne Résolution `source→sortie`, ETA de la super-résolution, `stem_agrandi` (`Film.1080p.upscaled`) · `tests/test_upscale_interface.py`, étape [9a] du smoke test |
| 0.9.1.19 | 2026-11-04 | **Super-résolution, la chaîne** (§ 8.1, § 4, IE-168) : `filtre_super_resolution` (une et deux passes), `setparams` avec la colorimétrie lue (`VideoInfo.color_space`, `color_primaries`, `color_range`), ffmpeg à `libplacebo` sur Vulkan sans `-hwaccel`, shader ArtCNN C4F16 sans `//!WHEN` dans `bin/shaders/` (`install_shader`, empreintes de l'asset et de la copie), essai Vulkan au premier fichier à agrandir, refus « shader non installé » / « échec de l'essai Vulkan » · `tests/test_super_resolution.py` |
| 0.9.1.18 | 2026-11-04 | **Super-résolution, décision seule** (§ 8.1, IE-167) : `palier_cible` (plus haut palier à ×2,7 au plus, zone morte 1,2), `decide_video(…, agrandir, passes)`, débit du palier atteint, tranche 480p, refus HDR / sans libplacebo, libellé `↑1080p` ; l'encodeur n'agrandit pas encore · `tests/test_upscale_paliers.py` |
| 0.9.1.17 | 2026-11-02 | **Outils assurés par le ffmpeg principal** (§ 4.5) : `ffmpeg_dvd` et `ffmpeg_dv` affichés « ✓ assuré par le ffmpeg principal » au lieu de « ✗ (optionnel) » quand il lit les DVD / a `libplacebo` · `tests/test_outils_couverts.py` |
| 0.9.1.16 | 2026-11-02 | **Tester la connexion** (§ 14.1) : bouton et `Ctrl+T` du formulaire d'emplacement, essai avec le compte saisi sans rien enregistrer, connexion de l'essai refermée · hors Windows, le formulaire dit que le partage doit être monté · causes ponctuées une fois · `core.emplacements.essayer` · `tests/test_emplacements.py` |
| 0.9.1.15 | 2026-11-02 | **Gestion des emplacements** (§ 14.1, IE-162) : `E` sur la liste des volumes — ajouter, modifier, supprimer ; compte du serveur et mot de passe enregistrés dans le Gestionnaire d'identifiants Windows (`CredWriteW`), jamais dans `config.toml` ; un lecteur entier (`E:\`) garde sa barre · `tui/screens/emplacements.py` · `tests/test_emplacements.py` |
| 0.9.1.14 | 2026-11-02 | **Emplacements** (§ 5, § 14.1, IE-161) : partages réseau nommés listés sous les volumes, ouverts comme un lecteur ; connexion SMB par `WNetAddConnection2W` avec l'identité du Gestionnaire d'identifiants Windows, coupée à la sortie ; fil d'Ariane au libellé · `core/emplacements.py` · `tests/test_emplacements.py` |
| 0.9.1.13 | 2026-11-02 | **FLAC et PCM sans perte** (§ 8.5) : recopiés avec `preserve_hd_audio`, MKV imposé, greffes comprises ; avant, transcodés en AC3/AAC · `tests/test_audio_flac_pcm.py` |
| 0.9.1.12 | 2026-11-01 | **Dolby Vision profil 5 aux bonnes couleurs** (§ 4.1, § 4.2, § 8.4) : conversion HDR10/SDR par `libplacebo` (`apply_dolbyvision`), ffmpeg à part dans `bin/dv/` (`ffmpeg_dv`) ou principal s'il a le filtre ; sans lui, `SKIP` · `tests/test_dv_p5.py` |
| 0.9.1.11 | 2026-11-01 | **AVI au fourcc nul** (§ 15) : HEVC ou H.264 reconnu au premier paquet sous `rawvideo`, `VideoInfo.decodeur`, `-c:v` imposé devant le `-i` ; `encodeur_de()` lit le `-c:v` après le premier `-i` · `tests/test_fourcc_nul.py` |
| 0.9.1.10 | 2026-11-01 | **WebVTT brut** (§ 8.6) : piste `S_TEXT/WEBVTT` reconnue au scan, SRT reconstruit depuis les paquets ffprobe, porteur forcé en MP4, `sous_titres_refaits` en MKV · **cause complète d'un échec** : bilan de fin de lot et journal (`tui.common.JOURNAL`) · `tests/test_webvtt_brut.py`, `tests/test_cause_echec.py` |
| 0.9.1.9 | 2026-11-01 | **AMD AMF, expérimental** (§ 11, § 12.1) : sans NVIDIA, `avec_amf()` sonde `hevc_amf` avant Quick Sync ; `option_preset()` (`-quality`), `-rc vbr_peak`, `p010le` ; encodage seul sur la carte ; notification au lancement · `tests/test_amf.py` |
| 0.9.1.8 | 2026-11-01 | **Colonne « Durée »** à l'écran d'encodage (§ 12.1), entre le profil et la taille · `tests/test_colonne_duree.py` |
| 0.9.1.7 | 2026-11-01 | **Finalisation MP4 affichée** (§ 12.1) : octets réécrits, débit, temps restant pendant `+faststart` · `-stats` sur les remux MP4 de `core/dovi.py` · vitesse en notation scientifique lue · `tests/test_finalisation_mp4.py` |
| 0.9.1.6 | 2026-10-29 | Colonne « Read » de l'écran d'encodage gardée en anglais en français (était « Lect. ») ; glossaire |
| 0.9.1.5 | 2026-10-29 | **Reprise de la passe vidéo DV** (§ 12.1) : arrêtée au raccord d'un fichier collé sur NVIDIA, relancée une fois images au processeur · `build_dv_video_command(sur_carte_permis=)` · `tests/test_reprise_hors_puce.py` |
| 0.9.1.4 | 2026-10-29 | **Colonne « Filt. »** à l'écran d'encodage (§ 12.1) : filtres sur la carte ou au processeur ; une reprise hors puce s'y voit · `chaine_de` rend trois étapes |
| 0.9.1.3 | 2026-10-29 | **Colonnes « Lect. » et « Enc. »** à l'écran d'encodage (§ 12.1) : décodage et encodage, GPU ou CPU · `chaine_de`, `chaine_prevue` · `tests/test_colonnes_chaine.py` |
| 0.9.1.2 | 2026-10-29 | **Reprise hors puce** (§ 12.1) : un fichier collé dont les paramètres changent en cours de route arrêtait la chaîne tout-carte au raccord ; relancé une fois par le chemin processeur · `relancer_hors_puce`, `build_command(tout_puce_permis=)` · `tests/test_reprise_hors_puce.py` |
| 0.9.1.1 | 2026-10-29 | README « Accélération matérielle » : le gain dépend du preset (`slow` en 4K : aucun) |
| 0.9.1.0 | 2026-10-28 | **Encodage matériel tout sur la carte** — version mineure regroupant v0.9.0.11 à v0.9.0.14 (§ 7.4, § 12.1) ; README « Accélération matérielle » |
| 0.9.0.14 | 2026-10-28 | **Passe DV sur la puce Intel** (§ 7.4, § 12.1, IE-150) : `build_dv_video_command` garde les images sur la puce quand `hevc_qsv@10` est sondé, 38 s contre 51 · `tests/test_qsv.py` |
| 0.9.0.13 | 2026-10-28 | **Passe DV sur la carte NVIDIA** (§ 7.4, § 12.1, IE-149) : `build_dv_video_command` garde les images sur la carte (`-hwaccel_output_format cuda`, sans `-pix_fmt`), 13,5 s contre 21, flux identique ; `yuvj420p` dans `_DECODABLE_NVDEC` · `tests/test_nvdec.py` |
| 0.9.0.12 | 2026-10-28 | **Tout-carte NVIDIA** (§ 12.1, IE-148) : `filtre_tout_puce()` étendu à `GPU.NVIDIA` (`hevc_nvenc@10` sondé), `-hwaccel cuda -hwaccel_output_format cuda` + `scale_cuda`, 5,6 s contre 28 pour 60 s de 4K HDR10 → 1080p ; `_DECODABLE_NVDEC` · `tests/test_nvdec.py` |
| 0.9.0.11 | 2026-10-28 | **Tout-puce Intel** (§ 11, § 12.1, IE-147) : `filtre_tout_puce()`, `-hwaccel qsv -hwaccel_output_format qsv` + `vpp_qsv`, 18 s contre 60 pour 60 s de 4K HDR10 → 1080p ; `dimensions_reduites()`, `-aspect` ; `VideoInfo.pix_fmt` · `tests/test_qsv.py` |
| 0.9.0.10 | 2026-10-28 | **La pause se voit** (§ 12.2) : `⏸ en pause` sur la ligne, barre d'état et bandeau de l'en-tête ; `pause()`/`resume()` rendent l'état obtenu, une suspension refusée est signalée · `tests/test_arret_encodage.py` ; **refus AV1 QSV** (§ 14.0) : message propre à Quick Sync (Arc, Meteor Lake) au lieu de NVENC · `tests/test_qsv.py` |
| 0.9.0.9 | 2026-10-28 | **Intel Quick Sync** (§ 11, § 14) : sans NVIDIA, `avec_qsv()` sonde `hevc_qsv` au lancement et bascule sur `hevc_qsv`/`h264_qsv`/`av1_qsv` ; sonde 10 bits étendue à QSV ; `p010le` pour la passe DV · `tests/test_qsv.py` |
| 0.9.0.7 | 2026-10-25 | **Tri de l'accueil** (§ 14) : `O` trie par nom, taille, résolution, durée, débit, codec ou estimation ; rechoisir inverse le sens ; valeur inconnue en fin · `tests/test_tri_accueil.py` |
| 0.9.0.6 | 2026-10-21 | **L'assistant ouvre le recalage** (§ 14.0, IE-142) : `R` à l'étape 3 ouvre `SyncScreen` en mode assistant, pré-chargé de la dernière mesure ; refus et mesure non sûre renvoient vers `R` · `tests/test_assistant_recalage.py` |
| 0.9.0.5 | 2026-10-20 | **Flux MPEG abîmés** (§ 15, Extensions) : une source `.ts .m2ts .mts .mpg .mpeg .vob` est lue avec `-fflags +discardcorrupt` — un paquet AAC tronqué faisait échouer `aac_adtstoasc` et l'encodage entier · `tests/test_flux_mpeg_abimes.py` |
| 0.9.0.4 | 2026-10-20 | **« F11 Plein écran » dans l'en-tête** (§ 14.7, à côté de « H Aide ») : affiché seulement sous Windows Terminal (`WT_SESSION`), qui gère la bascule lui-même · `tests/test_entete_plein_ecran.py` |
| 0.9.0.3 | 2026-10-19 | **Ouverture immédiate d'un dossier** (§ 14.1, Scan progressif) : la table se vide à l'entrée, les fichiers apparaissent dès le listage en attente puis se remplissent au fil de l'analyse (relevé toutes les 0,25 s), jauge `#scan-bar` ; curseur gardé par la vue finale ; listage par `os.scandir` · `tests/test_accueil_progressif.py` |
| 0.9.0.2 | 2026-10-18 | **Colonnes de la file d'encodage** (§ 14.7) : le profil de chaque fichier et sa taille source → taille estimée (Δ %), même calcul et même teinte que l'accueil (`RunScreen._taille`) |
| 0.9.0.1 | 2026-10-09 | **Profils livrés** (§ 6) : `data/profiles.default.toml` reprend tel quel le `profiles.toml` de l'utilisateur, à la demande, pour la release — `movie_basic_delete` en plus (quinze profils), `series_basic` en preset `fast` avec `hdr10_quality = "compat"` explicite. Une installation existante garde son fichier |
| 0.9.0.0 | 2026-10-09 | **Release v0.9.0** (IE-96) : bump de MINOR, décidé par l'utilisateur à la fin de la revue IE-114 — localisation anglais/français (IE-86 à IE-95), sources disque (IE-118 à IE-122), revue de code complète et ses quinze entrées de corrections (IE-123 à IE-137). Vérifications sur le G3 et Weblate reportées après la release |
| 0.8.9.121 | 2026-10-09 | **Code mort** (§ 7, § 14.1, § 15, IE-137) : retirés `scan_directory`, `scanner.list_subdirs`, `set_dovi_path`, trois propriétés de `VideoInfo` (CR-13), `extract_hevc_stream`, `extract_rpu`, `get_temp_dir`, `cleanup_temp_files` et la doc de `probe_file`/`rpu_info` (CR-33), `summary_line`, `parse_languages` (CR-46), la branche « Volumes » du fil d'Ariane (CR-69) ; outil DVD sans repli sur un ffmpeg nu (CR-08) ; annotations `X \| None` dans `run.py` (CR-66) ; **un dossier passé en argument s'ouvre** (CR-73) · `same_language` et `validate_id` gardés (appelants depuis IE-136 et CR-99) · `tests/test_code_mort.py` |
| 0.8.9.120 | 2026-10-09 | **Libellés** (§ 14.1, § 14.2, IE-135 3/3 — IE-135 close) : en-têtes « ETA », « Dolby V. », « DV », « Release » au catalogue (CR-79, CR-97), « oui » d'OpenSubtitles traduit (CR-97) · pistes : « défaut » d'après le drapeau, conteneur réel (CR-83) · identifiant de profil validé par `profiles.validate_id` (CR-99) · `tests/test_libelles_revue.py` |
| 0.8.9.119 | 2026-10-09 | **L'accueil et la navigation** (§ 14.1, IE-135 2/3) : lettre du lecteur gardée, `abspath` au lieu de `resolve()` (CR-68) · fichiers illisibles listés avec leur cause (CR-75) · espace des volumes mesuré dans le worker (CR-78) · `on_key` sans `super()`, règle G4 remplacée (CR-80) · guide intégré : `D`, `R`, `A`, `Ctrl+Home` exacts, `R` sur un fichier le dit (CR-102) · `tests/test_accueil_revue.py` |
| 0.8.9.118 | 2026-10-09 | **La file d'encodage** (§ 12.4, § 14.7, § 16.1, IE-135 1/3) : `S` confirmé · cause d'échec à chaque étape ffmpeg (`EncoderProcess.journal`, `RunScreen._cause`, CR-62) · progression des passes audio (`-stats`, CR-21) · « 4200% » des étapes mkvmerge (CR-59) · journal en anglais et en UTF-8, motif `powercfg` en anglais (CR-53, CR-72) · `tests/test_file_encodage.py` |
| 0.8.9.117 | 2026-10-09 | **Fiches et services en ligne** (§ 9.8, § 13, IE-133) : OMDb en HTTPS (CR-47), sans `type=movie`, repli sur les suggestions IMDB quand OMDb ne trouve pas (CR-48) · année d'un titre : la dernière avant les marqueurs, jamais en tête (CR-49) · en-tête de la fiche en `Text` (CR-101) · mot de passe OpenSubtitles en clair, choix documenté · `tests/test_fiches.py` |
| 0.8.9.116 | 2026-10-09 | **Lanceurs, fin** (§ 2.1, § 3.1, § 3.1.2, IE-132 3/3 — IE-132 close) : `cmd /c .\launch.bat` dans le lanceur C# (`NoDefaultCurrentDirectoryInExePath`, mesuré) · origine de Python par `sys.prefix` (CR-105) · fichiers protégés de `updater.py` comparés sans la casse (CR-106) · `tests/test_banniere.py`, `tests/test_updater.py`, `tests/test_lanceurs.py` |
| 0.8.9.115 | 2026-10-09 | **Lanceurs** (§ 3.1, § 17.2, IE-132 2/3) : bornes hautes et basses des dépendances, contrôlées par `dependances.py` au lancement et au bootstrap (CR-109, CR-110) · `launch.bat` sans expansion retardée, dossier par `IRIS_DIR` (CR-108), sans purge des `__pycache__` (CR-107) · `;` échappé pour `wt.exe` (CR-111) · raccourci par `$env:ROOT` (CR-112) · essais réels sous Windows dans `Test!x`, `l'essai`, `A;B` · `tests/test_lanceurs.py` |
| 0.8.9.114 | 2026-10-09 | **Installation des outils** (§ 4.2 à 4.4, IE-132 1/3) : empreinte SHA256 exigée pour tout téléchargement, lue chez l'amont ou épinglée (CR-40) · tous ou aucun, par provisoires et `os.replace` (CR-38) · tar.gz/tar.xz extraits, exécutable nu reconnu à son en-tête (CR-39) · installation sur les seules sources statiques, le cache ne les masque plus (CR-41) · `tests/test_outils_installation.py` |
| 0.8.9.113 | 2026-10-09 | **Vidéo et encodeurs** (§ 8.1, § 11, § 12, § 14.0, IE-130) : pixels carrés pour une source anamorphique (`VideoInfo.sar`, CR-14) ; forçage par tranche, HDR gardé en HEVC (CR-16) ; `CODEC_PAR_ACTION` (CR-17) ; débit inconnu réencodé à la cible (CR-19) ; `regle_debit` selon l'encodeur effectif (CR-22) ; sonde 10 bits NVENC, `_refuser_encodeur` (CR-42) ; H264 sur une source HDR → SDR, averti (`h264_force_sdr`, arbitrage du 2026-10-09) · `tests/test_video_revue.py` |
| 0.8.9.112 | 2026-10-09 | **Audio : DTS:X IMAX, marques collées, pistes écartées** (§ 8.5, § 8.7, IE-128) : profil DTS sans perte par préfixe (CR-09) ; marque collée à sa disposition reconnue et réécrite (`colle_a_une_disposition`, CR-10) ; famille d'une piste écartée réécrite vers la piste gardée (CR-18) · `tests/test_audio_revue.py` |
| 0.8.9.111 | 2026-10-09 | **Titres de disque : coûts de lecture** (§ 15.5, IE-127 3/3) : `bluray.memoriser` / `signature` pour les titres des deux modules (CR-02) ; mode récursif en un seul `os.walk` (CR-12) · `tests/test_bluray.py`, `tests/test_scan_recursif.py` |
| 0.8.9.110 | 2026-10-09 | **Titres de DVD : cellules, « Lire tout », chapitres, LPCM** (§ 15.6, IE-127 2/3) : taille et VOB d'un titre par ses cellules (`_cellules`, `TitreDisque.octets`, CR-06) ; un « Lire tout » n'est plus le principal (`_lire_tout`) ; `nb_chapitres` (CR-07) ; `pcm_dvd` extrait en PCM de même profondeur (`AudioTrack.bits`, CR-05) · `tests/test_dvd.py` |
| 0.8.9.109 | 2026-10-09 | **Titres de Blu-ray : partiel, assemblage vérifié, étiquette** (§ 15.5, IE-127 1/3) : `TitreDisque.partiel` posé par `_scan_titre`, extrait par mkvmerge (CR-01) ; `bluray.ecart_pistes` après `_remux_titre` (CR-03) ; `nom_disque` assainit l'étiquette du volume (CR-04) · `tests/test_bluray.py` |
| 0.8.9.108 | 2026-10-09 | **Chemins Dolby Vision : dovi_tool arrêtable** (§ 7.1, § 7.4, § 12.4, IE-126 3/3) : `TuyauRpu`, `build_remove_command`, `build_inject_command`, `rpu_valide` remplacent les appels bloquants à délai fixe (CR-32) ; `RunScreen._executer` les publie ; `S` arrête aussi mkvmerge, un SKIPPED n'est plus réécrit en ERROR (CR-61) · `tests/test_dv_chemins.py` |
| 0.8.9.107 | 2026-10-09 | **Chemins Dolby Vision : greffes, chapitres, langues** (§ 7.3, § 8.6, § 12.0, IE-126 2/3) : retrait DV vers MP4 avec greffes recomposé par mkvmerge puis remuxé (CR-55) ; audio greffée à la règle du profil sur les deux chemins DV (`_transcoder_greffes`, reporté d'IE-125) ; chapitres d'un titre de Blu-ray par `--chapters <playlist>` ou FFMETADATA, langues du `.clpi` écrites par `build_audio_command` et `build_strip_mp4` (CR-63) ; CR-56 vérifié couvert depuis la v0.8.9.104 · `tests/test_dv_chemins.py` |
| 0.8.9.106 | 2026-10-09 | **Chemins Dolby Vision : source, pistes vides, RPU, mux** (§ 14.0, § 14.7, IE-126 1/3) : `RunScreen._supprimer_source`, une règle pour les trois chemins — titre de disque gardé, annexes supprimées, rien après `S` (CR-54) ; `_audio_vide` sur chaque sortie finale (CR-65) ; code de retour de ffmpeg exigé dans le tuyau du RPU (CR-31) ; `_muxable` limité au SKIP (CR-85) · `tests/test_dv_chemins.py` |
| 0.8.9.105 | 2026-10-09 | **Écran de recalage** (§ 10.2, § 10.5, IE-125 3/3) : `extract_subtitle` sans délai fixe, avec progression et `ExtractionImpossible` qui dit la cause (CR-35), hors du fil de l'écran (`SyncScreen._en_texte`) ; `_srt_stamp` arrondit avant de découper (CR-36) ; WebVTT sans heures, fractions courtes complétées, `.sub` hors des formats texte (CR-37) ; mpv reçoit la piste extraite (`preview.build_command(…, sub_file=)`, CR-52) ; recalage audio désigné par l'objet, `D` refusé pendant une opération (CR-92) · `tests/test_recalage_ecran.py`, `tests/test_sync.py` |
| 0.8.9.104 | 2026-10-09 | **Greffes : temps en MP4, langue, index** (§ 8.6, § 9.3, § 9.8, IE-125 2/3) : les sous-titres greffés passent par le porteur (`greffes_a_porter`, `build_extraction_greffe`, CR-34 ; réencodage DV : lus dans le Matroska recomposé, étirement compris) ; `guess_language` ne prend plus un mot du titre pour une langue (CR-26) ; un téléchargement OpenSubtitles porte son code ISO 639-2 (CR-51) ; `ffmpeg_stream_index` et `mkvmerge_tid` refusent au lieu de deviner (CR-27) · `tests/test_greffes_encodage.py` |
| 0.8.9.103 | 2026-10-09 | **Greffes : règle audio du profil, jeu de caractères, drapeaux, polices** (§ 9.5, § 12.0, IE-125 1/3) : `decision.audio_greffee`, `decide_codec_audio`, `scanner.pistes_audio` ; `sous_titres.encodage_texte` (CR-50) ; `muxer.types_par_defaut` (CR-23, CR-25) ; `-map 0:t?` en MKV (CR-20) · `tests/test_greffes_encodage.py` |
| 0.8.9.102 | 2026-10-08 | **Jonction** (§ 9bis, IE-136) : marqueur de numérotation retiré seulement comme mot entier, une fois (`Le Fantome 1` ne devient plus `Le Fan`) · langues inversées de même rang annoncées, fréquence différente bloquante (`AudioTrack.sample_rate`, lu au scan) · CR-29, 30 · `tests/test_collage.py` |
| 0.8.9.101 | 2026-10-08 | **Titres de disque dans les écrans annexes** (§ 15.6, IE-134) : pas de greffe sur un titre à assembler (Blu-ray de plusieurs clips comme DVD) · OpenSubtitles et fiche cherchent le nom du disque, empreinte sur le clip · CR-86, 94, 96, 100 · `tests/test_titres_ecrans.py` |
| 0.8.9.100 | 2026-10-08 | **Arrêts et sorties** (§ 12.4, IE-131) : `S` en pause, `Ctrl+Home` pendant un mux, quitter tous les modes, confirmation unique, en-tête du catalogue, compte à rebours recouvert, lecteur inhabituel, réponse OpenSubtitles non JSON · CR-60, 67, 70, 71, 91, 95, 103, 104 · `tests/test_arrets_sorties.py` |
| 0.8.9.99 | 2026-10-08 | **Restes sur le disque** (§ 12.4, IE-129) : sortie partielle effacée sur tous les chemins · forme unique des intermédiaires, reconnus comme des sorties · `_liberer` sur chaque sortie de la passe principale · mux préalable et piste recalée dans le dossier de sortie · `mkvmerge_reussi` (code 1 accepté) partout · annexes gardées pour une vidéo de même nom · CR-11, 24, 28, 57, 58, 89, 90, 93 · `tests/test_restes_disque.py` |
| 0.8.9.98 | 2026-10-08 | **Fichiers de réglages** (§ 5, § 6.2, IE-124) : `config.toml` et `profiles.toml` illisibles jamais réécrits (`illisible()`, `ConfigIllisible`, `ProfilsIllisibles`), alerte console et interface · écriture refusée sans fermer l'application (`enregistrer`, `sauver_config`, `signaler_config`) · vitesse mesurée enregistrée sur le fil de l'interface · CR-43, 44, 45, 64, 77 · `tests/test_fichiers_reglages.py` |
| 0.8.9.97 | 2026-10-08 | **La décision de l'accueil** (§ 8.6, § 14.1, IE-123) : copies de travail pour les pistes et l'aperçu, registre des réglages explicites réappliqué au rescan, rescan pendant un lot seulement sur nouvelle réussite, nom de sortie prévu sans être figé (`sortie_prevue`), mux nommé `.mux-iris.mkv`, SKIP + greffes muxé par la file, décoche après mise en file, options relues · CR-15, 74, 76, 81, 82, 84, 87, 88, 98 · `tests/test_decision_accueil.py` |
| 0.8.9.96 | 2026-10-08 | **Désentrelacement** (§ 8.1, IE-122) : `VideoInfo.field_order`, `entrelace` ; `FileDecision.desentrelace` ; bwdif `send_frame`, `deint=interlaced`, avant `scale` ; affiché dans l'assistant et l'aperçu · `tests/test_desentrelacement.py` |
| 0.8.9.95 | 2026-10-08 | **Titres de DVD** (§ 4.1, § 4.2, § 15.6, IE-121) : dossier `VIDEO_TS` présenté par les titres de ses IFO lus sans outil · outil DVD à part (`ffmpeg_dvd`, BtbN GPL dans `bin/dvd/`, ou le principal s'il a `dvdvideo`), proposé au preflight, mis à jour par branche · titre extrait sans perte en Matroska avant l'encodage par le ffmpeg principal · CSS refusé · pas de greffe sur un titre de DVD · `TitreDisque.chemin` (ex-`mpls`), `numero`, `a_extraire` · Options « Titres de disque » · `tests/test_dvd.py` |
| 0.8.9.94 | 2026-10-08 | **Titres de Blu-ray** (§ 5, § 14.8, § 15.5, IE-120) : dossier `BDMV` présenté par playlists `.mpls` lues sans outil, durée minimale `[app] min_title_minutes` (Options), doublons réduits, titre principal · `VideoInfo.titre`, `lecture`, `dossier`, `stem_sortie`, `taille` · sortie nommée d'après le disque, à côté de `BDMV` · titre de plusieurs clips assemblé par mkvmerge avant l'encodage, chapitres FFMETADATA pour un clip seul · AACS refusé · mode récursif : titre principal seul · `tests/test_bluray.py` |
| 0.8.9.93 | 2026-10-08 | **Langues des Blu-ray, cœur AC-3, DVB, télétexte** (§ 8.5, § 8.6, § 15, IE-119) : langues d'un `.m2ts` complétées par mkvmerge (PID), écrites dans la sortie · piste sans langue gardée (audio, sous-titres), jamais dite doublée · paire TrueHD + cœur AC-3 réduite à une piste selon `preserve_hd_audio`, verrou de piste originale suivant `AudioDecision.locked` · `dvb_subtitle` image, `dvb_teletext` toujours écarté · `tests/test_langues_disque.py` |
| 0.8.9.92 | 2026-10-08 | **Flux MPEG et sources en lecture seule** (§ 14.7, § 15, IE-118) : `.ts .m2ts .mts .mpg .mpeg .vob` reconnus, liste vidéo du donneur dérivée du scan · dossier de sortie demandé à la mise en file quand celui de la source refuse l'écriture (ISO monté), réglage `[app] output_dir` dans Options, sortie et intermédiaires dans `FileDecision.dossier_sortie` · mux et collage refusés en lecture seule · `tests/test_sources_lecture_seule.py` |
| 0.8.9.91 | 2026-10-07 | **Passe audio préalable : défaut plus reproduit** (§ 14.7, IE-80) : ffmpeg 8.1.2 et 8.1.3 écrivent la piste sans perte transcodée en entier, fichier du signalement compris ; passe gardée par choix de l'utilisateur ; docstring d'`audio_prepass_needed` · aucun changement de comportement |
| 0.8.9.90 | 2026-10-07 | **Analyse récursive en parallèle** (§ 15.2, IE-117) : `R` analyse quatre fichiers à la fois, comme l'accueil, et compte sa progression ; `SCAN_WORKERS` passe de `tui/screens/browser.py` à `core/scanner.py` · `tests/test_scan_recursif.py` |
| 0.8.9.89 | 2026-10-07 | **Hors scope arbitré** (§ 19, IE-82) : six lignes gardées avec leur raison, cinq retirées parce que faites, l'analyse récursive en parallèle entre en v0.9.0 (IE-117) ; aucun changement de code |
| 0.8.9.88 | 2026-10-07 | **Documentation de la localisation** (§ 2.1, IE-95) : `README.md` et `GUIDE.md` en anglais, versions françaises en `README.fr.md` et `GUIDE.fr.md` (`git mv`), lien croisé en tête ; § 2.1 « Localisation » : ce qui ne se traduit pas, documentation en deux langues · corrigés au passage dans les deux langues : touche de la fiche (`I`, plus `F7`/`F8`), colonne « Raison » disparue, champ audio sans perte et mode HDR10 renommés, profils cités qui n'existent plus, report automatique de la mesure · `install.txt` en anglais · `tests/test_aide.py` vérifie les deux guides et les deux README |
| 0.8.9.87 | 2026-10-07 | **Tests de la localisation** (§ 18, IE-94) : smoke dans les deux langues, captures avec `--langue`, guide et planchers de colonnes testés dans chaque langue, garde-fous structurels (textes en dur aux points d'affichage, accents dans `core/`, comparaisons à un texte traduit) · corrigés : « Jonction », « Choisir », « Annuler » affichés en dur ; colonne « Sync » à 15 |
| 0.8.9.86 | 2026-10-07 | **Annexes Jellyfin supprimées avec la source** (§ 14.7, IE-116) : `<nom>.nfo` et `<nom>-*.jpg|png…` partent avec la source après encodage (`delete_source`) et avec `Ctrl+D`, que la confirmation liste ; sous-titres externes, fichiers du dossier et sortie conservés · `core/annexes.py`, `tests/test_annexes.py` |
| 0.8.9.85 | 2026-10-07 | **Relecture de l'anglais source** (IE-93) : termes du glossaire partout (*segment*, *anchor point*, *added track*, *check sample*), orthographe US (*movie*, *canceled*, *Analyzing*), noms d'écrans capitalisés (« the Tracks screen ») ; traductions françaises reportées · colonne « Sync » du recalage à largeur plancher, libellés du formulaire de profil élargis d'un caractère |
| 0.8.9.84 | 2026-10-07 | **Choix de la langue** (§ 2.1, IE-92) : section de l'écran Options, une langue par catalogue livré, nommée dans sa langue ; détection de la langue de Windows au premier lancement (`[app] language` vide par défaut), anglais si elle n'est pas traduite ; effet au redémarrage, annoncé · panneau Options défilant · `tests/test_choix_langue.py` |
| 0.8.9.83 | 2026-10-07 | **Lanceurs et console** (§ 2.1, IE-91) : textes affichés de `launch.bat`, `bootstrap.ps1`, `build.bat`, du lanceur C# et d'`updater.py` en anglais (`[Y/n]`, `o`/`oui` acceptés) ; langue chargée avant la bannière ; cadre calculé en cellules · `tests/test_console_anglais.py`, `tests/test_banniere.py` |
| 0.8.9.82 | 2026-10-07 | **Formats localisés** (§ 2.1, IE-90) : unités d'octets traduites (TB/GB/MB/KB ↔ To/Go/Mo/Ko), point décimal fixe, « 12% » sans espace partout (raisons de décision, barre d'état, volumes, aide du preset) · `tests/test_formats.py` |
| 0.8.9.81 | 2026-10-06 | **Guide des touches traduit** (§ 2.1, IE-89) : 113 messages, rendu français identique à l'octet ; libellés et touches cités en paramètres, touches lues dans les `BINDINGS` ; repli en cellules · `tests/test_aide.py` (traduction exigée, paramètres fournis), exception d'IE-88 retirée de `tests/test_i18n.py` |
| 0.8.9.80 | 2026-10-06 | **Pas d'agrandissement** (§ 8.1) : `scale` n'est posé que si la source dépasse la cible — un 1918×802 réencodé sortait étiré en 1920×802. Une dimension impaire perd un pixel (`trunc(iw/2)*2`) · `tests/test_resolution_nom.py` |
| 0.8.9.79 | 2026-10-06 | **Pixels carrés après redimensionnement** (§ 8.1) : `scale` rattrapait l'arrondi de la hauteur par un SAR — 3832×1600 → 1920×802 en 192079:192000, 1918×802 → 1920×802 en 959:960 — et Jellyfin transcodait la vidéo, prise pour anamorphique. Le filtre vidéo pose `setsar=1` après `scale` · `tests/test_resolution_nom.py` |
| 0.8.9.78 | 2026-10-06 | **Une marque dite une seule fois** (§ 8.7) : `Film 4K DV HDR10 2160p` ramené en 1080p sortait `1080p … 1080p` — seules les marques voisines étaient fondues. `stem_marques_remplacees` remplace la première marque et retire les suivantes (résolution, HDR, audio) · `tests/test_resolution_nom.py` |
| 0.8.9.77 | 2026-10-06 | **4K recadrée prise pour un 1080p** (§ 8.1) : une source 3832×1600 n'atteignait ni 3840 ni 2160, gardait sa définition sous `keep_4k = false` et sortait nommée `2160p.4Klight` · seuils 4K à 3200 px de large ou 1700 de haut (`VideoInfo.is_4k`), partagés par `_resolve_limits` et `resolution_label` · `tests/test_resolution_nom.py` |
| 0.8.9.76 | 2026-10-05 | **Version de ffmpeg mal lue** (§ 3, IE-115) : un build BtbN (`n8.1.3-…`) se lisait « 1.3 », et toute 8.x paraissait plus récente · `tests/test_updates.py` |
| 0.8.9.75 | 2026-10-05 | **Textes de `tui/` extraits** (§ 2.1, IE-88) : environ 575 messages, français repris à l'identique (phrases autrefois coupées à la main repliées d'elles-mêmes) ; descriptions de touches marquées `N_()` et traduites au rendu ; largeurs d'en-têtes sur le texte affiché, en cellules ; capitales décoratives au rendu ; `core/texte.py` retiré · `tests/test_i18n.py` (garde-fou du français en dur dans `tui/`) |
| 0.8.9.74 | 2026-10-04 | **Textes de `core/` extraits** (§ 2.1, IE-87) : messages en anglais source, français au catalogue à l'identique (181 messages) ; erreurs affichées en `ErreurAffichable`, montrées par `texte_erreur` ; pluriels par `ngettext` ; niveaux de confiance, oui/non des profils et actions d'après lot traduits à l'affichage ; lettre du « oui » de la console au catalogue · `tests/test_i18n.py` |
| 0.8.9.73 | 2026-10-04 | **Glossaire anglais → français** (§ 2.1, IE-85) : `locales/glossaire.fr.csv`, un terme = une traduction, termes à ne pas traduire ; arbitrages de l'utilisateur (SKIP invariant, Dry run, Guided, « lossless » gardé) au wiki, page `localisation` · `tests/test_i18n.py` |
| 0.8.9.72 | 2026-10-04 | **Socle de la traduction** (§ 2.1, IE-86) : `core/i18n.py` (gettext, anglais source, repli), `locales/` avec le catalogue français et son `.mo` versionné, `outils/i18n.py` sans dépendance (extraction, mise à jour, compilation), `ErreurAffichable`, `liste`, `texte_style` ; `main.py` charge la langue après `config.toml` ; aucun texte encore extrait, rien ne change à l'écran · `tests/test_i18n.py` |
| 0.8.9.71 | 2026-10-04 | Retrait DV en MKV : le compteur de l'étape audio (« ▶ 3/4 ») se calcule comme ses voisines ; aucun changement visible (clôture d'IE-83) |
| 0.8.9.70 | 2026-10-04 | **Noms de piste proposés selon la langue de la piste** (IE-113, L-77, § 9.3) : le champ Nom du recalage proposait la même liste française à toute piste ; `muxer.noms_proposes` la tire de la langue de la piste (`fre`, `eng`, sinon Forced/SDH). Données écrites dans le fichier, hors traduction de l'interface · `tests/test_muxer.py` |
| 0.8.9.69 | 2026-10-04 | **Exemple décimal et nom de touche alignés sur le reste** (IE-113, L-56, L-70) : le point de repère montre « 13:22.5 » (la virgule reste acceptée), la fin de jonction écrit « ⌫ » et non « BACKSPACE » · `tests/test_revue_code.py` |
| 0.8.9.68 | 2026-10-04 | **Libellé mort retiré de `_resolve_limits`** (IE-113, L-14) : la fonction rendait aussi « Original WxH » / « 1080p », jamais lu · `tests/test_revue_code.py` |
| 0.8.9.67 | 2026-10-04 | **Un libellé, une source** (IE-113, L-13, L-15, L-66, L-79, L-81) : sort du Dolby Vision (`decision.DV_SORTIE`), « → copie », « exclu manuellement », type de piste (`libelle_type_piste`) et en-têtes de colonnes fixes (`colonne_fixe`) écrits une seule fois · l'aperçu n'affiche plus « (→ → copie) » dans la colonne audio · `tests/test_revue_code.py` |
| 0.8.9.66 | 2026-10-04 | **L'aperçu ne montre plus de nom interne** (IE-113, L-68) : un codec changé dans l'aperçu donnait la raison « Modifié manuellement (dry-run) : ENCODE_H264 » ; elle devient « Choisi dans l'aperçu », comme l'assistant, et le guide dit « Aperçu » au lieu de « Dry-run » · `tests/test_revue_code.py` |
| 0.8.9.65 | 2026-10-04 | **Nature de la fiche : une valeur, pas un libellé** (IE-113, L-22) : `MovieMeta.kind` porte une `Nature` (film, série, mini-série, téléfilm, épisode) ; les codes d'OMDb, d'IMDB et d'AlloCiné y sont ramenés par trois tables, l'écran de la fiche met le mot · `tests/test_revue_code.py` |
| 0.8.9.64 | 2026-10-04 | **Correspondance de la fiche : une valeur, pas un libellé** (IE-113, L-23) : `choisir_allocine` rend un `Correspondance` (titre et année, titre, incertaine) ; l'écran de la fiche en tire libellé et couleur au lieu de tester le début du texte · `tests/test_revue_code.py` |
| 0.8.9.63 | 2026-10-04 | **Couleur « HD audio » lue sur le profil** (IE-113, L-43) : la colonne s'allumait en comparant le libellé à « oui », récidive d'UX-29 qu'une traduction aurait éteinte ; elle lit `preserve_hd_audio` · `tests/test_config.py` |
| 0.8.9.62 | 2026-10-04 | **Sous-titre texte en MP4 : plus de temps écrasés après un long silence** (§ 8.6) : ffmpeg perd les temps d'un `mov_text` après plus de 2³¹ µs de silence ; `core/sous_titres.py` intercale des répliques invisibles dans un Matroska porteur, lu par l'encodage, le retrait et le réencodage DV · `tests/test_sous_titres_mp4.py` |
| 0.8.9.61 | 2026-10-04 | **Réencodage DV forcé depuis l'assistant** (§ 14.0) : `F2` sur un SKIP le force au lieu de le laisser « ignoré » ; `decision.choisir_codec`, règle unique du codec choisi à la main (assistant, aperçu, pistes, coche), connaît `ENCODE_DV` et reprend le débit de la source · `tests/test_dv_reencodage.py` |
| 0.8.9.60 | 2026-10-04 | **Une vidéo recopiée n'échoue plus sur « copy indisponible ici »** (§ 14.7) : le contrôle des encodeurs sondés lisait `-c:v copy` comme un encodeur ; `encoder.encodeur_a_controler` l'en exclut · `tests/test_capacites.py` |
| 0.8.9.59 | 2026-10-04 | **Une ligne DV forcée se réencode en DV** (§ 14) : `force_skip_to_encode` passait en `ENCODE_HEVC`, donc en copie du flux nommée `.hevc-iris` ; il retient désormais `ENCODE_DV` quand la source s'y prête · `tests/test_dv_reencodage.py` |
| 0.8.9.58 | 2026-10-04 | **Le lot suit l'ordre alphabétique** (§ 14.7) : l'aperçu, `F2` et le collage parcouraient la sélection — un ensemble — dans l'ordre des hachages ; `BrowserScreen._cochees` la rend triée comme le tableau · `tests/test_ordre_lot.py` |
| 0.8.9.57 | 2026-10-03 | **Réencodage DV en MP4** (§ 7.4, IE-108) : `ENCODE_DV` ne force plus le Matroska ; MP4 `hvc1` dès que le contenu le permet — mkvmerge recompose un MKV, que ffmpeg remuxe avec `-strict unofficial` pour garder la boîte `dvcC` (`dovi.build_dv_mp4_remux`, étape 7 de `_encode_dv`) ; profil 7 inclus, converti en 8.1 · mesuré sur un extrait DV 8.1 : `dvcC` P8 compat. 1, RPU de 2 270 images intact · `tests/test_dv_reencodage.py` |
| 0.8.9.56 | 2026-10-03 | **Profils livrés `serie_*` renommés `series_*`** (§ 6, IE-112) : noms neutres, non traduits ; migration du `profiles.toml` existant au chargement (seulement si le nouveau nom est libre, ordre et réglages conservés, profils de l'utilisateur intouchés) et du profil actif mémorisé · `tests/test_migration_profils.py` |
| 0.8.9.55 | 2026-10-03 | **Tolérance de ±10 % sur le débit cible** (§ 8.1) : le CAS 1 ne se déclenche qu'au-delà de la cible + 10 % (`TOLERANCE_DEBIT_PCT`) ; une sortie VBR qui dépasse légèrement sa cible n'est plus reproposée au réencodage · `tests/test_tolerance_debit.py` |
| 0.8.9.54 | 2026-10-03 | **Nouveaux profils livrés** (§ 6) : `data/profiles.default.toml` reprend tel quel le `profiles.toml` de l'auteur — quatorze profils, `serie_anime` en tête, `film_*` devenus `movie_*`, variantes `_delete` ; semé à la première installation, jamais écrasé par une mise à jour ; aucun changement de code |
| 0.8.9.53 | 2026-10-03 | **« Ne rien faire » après le lot, par défaut** (§ 14.7, § 14.8) : `ACTIONS_FIN` gagne `rien`, en tête et par défaut (`ACTION_FIN_DEFAUT`, `[energie] action_fin`) ; `E` refuse d'armer quand c'est le choix ; choisi pendant un lot coché, il désarme · `tests/test_veille.py` |
| 0.8.9.52 | 2026-10-03 | **Copier un profil** (§ 14, `F5`) : `C` ouvre le formulaire de création sur les réglages du profil sous le curseur, nom proposé par `nom_de_copie()` ; une création refuse un nom déjà pris (elle écrasait le profil existant) · **`F4` élargi** (§ 14.9) : la marge de cellule comptée des deux côtés, `⚠ suppr.` n'est plus tronqué · `tests/test_copie_profil.py` |
| 0.8.9.51 | 2026-10-03 | **Licence GPL-3.0-or-later** (§ 17.3) : fichier `LICENSE`, section Licence du README ; préalable à la traduction participative (IE-111) ; aucun changement de code |
| 0.8.9.50 | 2026-10-03 | **README : arbre de décision illustré** : six schémas Mermaid (vue d'ensemble, définition et palier, vidéo et Dolby Vision, audio, sous-titres, conteneur) et le tableau des noms de sortie, établis sur `core/decision.py` et `core/encoder.py` ; aucun changement de code |
| 0.8.9.49 | 2026-10-03 | **Copie Dolby Vision en MP4 : `dvcC` écrit** (§ 6, IE-109) : `build_command` ajoute `-strict unofficial` quand la vidéo DV est copiée vers un MP4 ; sans lui ffmpeg 8.1.2 omettait l'enregistrement de configuration DV et la sortie `.dv-iris.mp4` n'était que du HDR10 pour le téléviseur · `tests/test_conteneur.py` |
| 0.8.9.48 | 2026-10-03 | **`HDR10Plus` et `HDR10P` reconnus comme `HDR10+`** (§ 8.7, IE-81) : ajoutés à `JETONS_HDR_PLUS` ; une sortie SDR ne garde plus la marque, et un nom qui la porte ne reçoit plus `.hdr10` en redite · `tests/test_hdr_audio_nom.py` |
| 0.8.9.47 | 2026-10-02 | **PGS complet doublé écarté** (§ 8.6) : la règle du PGS forcé (0.8.9.40) s'étend aux sous-titres complets ; sans sélection manuelle, un sous-titre image est décoché quand un sous-titre texte de même langue et de même nature (forcé / complet) est retenu (`decision._pgs_doubles`) · `tests/test_langues.py`, `tests/test_conteneur.py` |
| 0.8.9.46 | 2026-10-02 | **Filtre de l'accueil** (§ 14) : `L` filtre par type d'image (DV, un profil DV, HDR sans DV, SDR), `Z` masque les SKIP ; une ligne cochée reste visible · `tests/test_filtre_accueil.py` |
| 0.8.9.45 | 2026-10-01 | **La colonne Fichier suit la fenêtre** (§ 14, accueil) : `BrowserScreen.on_resize` recalcule la place laissée à Fichier quand la fenêtre change de taille, une fois la rafale d'événements finie · `tests/test_accueil.py` |
| 0.8.9.44 | 2026-10-01 | **Marque `-iris` et groupe retiré** (§ 8.7) : toute sortie finit par `-iris` au lieu de `.IRIS` (`scanner.MARQUE_IRIS`), l'ancienne marque n'est plus reconnue · le groupe de la release (`-GROUPE`, ` - GROUPE`) ne passe plus dans la sortie (`scanner.stem_sans_groupe`, `JETONS_RELEASE`), encodage, greffe et jonction · `tests/test_nom_iris.py` |
| 0.8.9.43 | 2026-10-01 | **La veille bloquée pendant les traitements** (§ 14.7) : `core/veille.py`, demande d'alimentation `PowerCreateRequest` au motif lisible dans `powercfg /requests`, relevée toutes les 5 s sur les mêmes travaux que `F10` · indicateur « ☾ » dans l'en-tête · **après le lot** (`E`) : veille, veille prolongée ou arrêt une fois tout fini, après 60 s annulables, interrupteur décoché à chaque lot · **options** (§ 14.8, `F5` → `U`) : `[energie] empecher_veille` (vrai) et `action_fin` (`veille`) · `tests/test_veille.py` |
| 0.8.9.42 | 2026-10-01 | **Fenêtre des clés : boutons et case OMDb visibles** (§ 14.8, IE-101) : boutons « Vérifier et enregistrer » et « Plus tard » ; la zone des services défile sous eux au lieu de les pousser hors du cadre, et se compacte pour que la case « Ne plus demander » d'OMDb se voie dès 40 lignes · `tests/test_cles.py` |
| 0.8.9.41 | 2026-10-01 | **Audio entrelacée quand elle vient d'une autre entrée** (§ 12.1) : les sous-titres de la source sont lus par une entrée dédiée dès que l'audio vient de la passe préalable ou d'une greffe ; sans cela, l'audio s'arrêtait à 32 s sur lecteur matériel · `tests/test_prepass_audio.py` |
| 0.8.9.40 | 2026-09-30 | **PGS forcé doublé écarté** (§ 8.6, IE-73) : sans sélection manuelle, un sous-titre image forcé doublé par un sous-titre texte forcé de même langue ne passe plus dans la sortie ; seul forcé de sa langue, il reste · `SubtitleTrack.forced` lu depuis `disposition` · `tests/test_langues.py` |
| 0.8.9.39 | 2026-09-30 | **Le HEVC en MP4 est étiqueté `hvc1`** (§ 8.6, IE-74) : `-tag:v hvc1` sur toute sortie MP4 dont la vidéo est du HEVC (`_sortie_hevc`) et sur le retrait DV en MP4 ; le G3 lit `hev1` et `hvc1` en lecture directe, les lecteurs Apple exigent `hvc1` · `tests/test_conteneur.py` |
| 0.8.9.38 | 2026-09-30 | **Une release publiée se voit dans l'heure** : cache de `updater.py` ramené de 24 h à 1 h, et invalidé quand la version installée a changé · `tests/test_updater.py` |
| 0.8.9.37 | 2026-09-30 | **Les clés d'API se saisissent dans l'application** (§ 14.8, IE-101) : fenêtre au lancement si une clé manque et depuis `F5` → `K`, lien vers la page du service, vérification avant enregistrement, « Ne plus demander » · `tests/test_cles.py` |
| 0.8.9.36 | 2026-09-30 | **La file se réordonne** (§ 14.7, IE-100) : `Ctrl+↑/↓` déplace, `Suppr` retire un fichier en attente · `tests/test_arret_encodage.py` |
| 0.8.9.35 | 2026-09-30 | **L'en-tête annonce la file** (§ 14.7, IE-100) : « F12 Encodages en cours · n/N · % », « F12 Lot terminé », « F12 Fichiers » · `tests/test_arret_encodage.py` |
| 0.8.9.34 | 2026-09-30 | **Une file d'encodage, la navigation reste libre** (§ 14.7, IE-100) : `F2` ajoute à la file, `F12` bascule, `⌫` ne stoppe plus, `X` arrête tout ; doublons refusés, réglages figés, `Ctrl+D` et `F10` gardés · `tests/test_arret_encodage.py` |
| 0.8.9.33 | 2026-09-30 | Écran des pistes : « Profil : serie_basic » sans crochets, comme ailleurs depuis UX-13 · captures `shots_tui.py` : le donneur se cherche sans son icône |
| 0.8.9.32 | 2026-09-30 | **La fiche AlloCiné désigne le bon film** (§ 14, UX-24) : appariement sur le titre français et original puis l'année (`choisir_allocine`), séries reconnues (`series`), confiance affichée · `tests/test_revue_code.py` |
| 0.8.9.31 | 2026-09-30 | **La commande du mux est repliée** (§ 14, UX-26) : noms de fichier au lieu des chemins, quatre lignes au plus · `tests/test_muxer.py` |
| 0.8.9.30 | 2026-09-30 | **L'explorateur du donneur ressemble à l'accueil** (§ 14, UX-22) : icônes, colonne Taille, `⌫` remonte, plus de ligne « .. » · `tests/test_modales.py` |
| 0.8.9.29 | 2026-09-30 | **Le formulaire de profil a une casse** (§ 14, UX-23) : titres en capitales, libellés en casse de phrase avec unité, « Édition » · `tests/test_profile_form.py` |
| 0.8.9.28 | 2026-09-30 | **Une donnée, une forme** (§ 14, UX-21) : noms de codec ramenés à ceux de ffprobe (`nom_codec`), langue inconnue « ? » (`langue_affichee`), résolution « 1920x1080 » partout · WebVTT muxé par mkvmerge illisible par ffprobe 8.1.2, à vérifier · `tests/test_barres.py` |
| 0.8.9.27 | 2026-09-30 | **Les profils ont une seule présentation** (§ 14, UX-13) : `F4` et `F5` partagent colonnes et cellules (`cellules_profil`), nom sans crochets ni capitales, écran « Gérer les profils » · `tests/test_config.py` |
| 0.8.9.26 | 2026-09-30 | **Les nombres s'accordent** (§ 14, UX-15) : `core/texte.py` (`accorde`, `pluriel`) remplace les « (s) » ; « (s) » refusé par test · `tests/test_barres.py` |
| 0.8.9.25 | 2026-09-30 | **Les décisions de piste parlent une seule langue** (§ 14, UX-09) : « → copie », « → copie MKV/MP4 », états « terminé » / « échec » ; « ← SKIP » conservé · `tests/test_audio_hd.py` |
| 0.8.9.24 | 2026-09-30 | **L'assistant ne dit ses touches qu'une fois** (§ 14, UX-11) : libellés du pied de page propres à chaque étape, ligne d'aide réservée aux notes de mesure · `tests/test_touches.py` |
| 0.8.9.23 | 2026-09-30 | **Une seule notation de touches** (§ 14, UX-10) : le guide `H` écrit les touches comme le pied de page (`touche()`), plus de crochets ni d'apostrophes dans les messages · `tests/test_touches.py` |
| 0.8.9.22 | 2026-09-30 | **Une seule forme de barre d'état** : « Titre — élément · élément » (`barre_etat`, § 14, UX-14) · `R` s'annonce « Encoder le dossier » · `tests/test_barres.py` |
| 0.8.9.21 | 2026-09-30 | **`T` Pistes figure dans le pied de page de l'accueil** (§ 14.1, UX-25) — seul accès aux pistes en mode assistant |
| 0.8.9.20 | 2026-09-30 | **Un nom par action** (§ 14, UX-08) : Encoder partout (Run, Lancer), Aperçu (Dry-run), Encoder le dossier (Run récursif), Joindre / Jonction (Coller / Collage) · `tests/test_collage.py`, `tests/test_volumes.py` |
| 0.8.9.19 | 2026-09-30 | **Une lettre, un sens entre écrans voisins** (§ 14, UX-12) : l'assistant muxe par `F3` et encode par `F2` (étaient `M`, `E`) ; le recalage montre les plages par `G` et force le candidat par `F` (étaient `S`, `A`) · `tests/test_touches.py` |
| 0.8.9.18 | 2026-09-30 | **Une touche de fonction, un seul sens** (§ 14.1, UX-07) : l'accueil passe Récursif sur `R`, le collage sur `J` (« Joindre »), AlloCiné et IMDB sur `I` — une fiche, `Tab` bascule · `tests/test_touches.py`, `tests/test_modales.py` |
| 0.8.9.17 | 2026-09-30 | **L'alerte « Suppr. » de la gestion des profils lit le booléen du profil**, plus le libellé « oui » (UX-29) · `tests/test_config.py` |
| 0.8.9.16 | 2026-09-30 | **Les colonnes à largeur fixe tiennent leur en-tête** (`largeur_entete`, § 14, UX-28) — donneur, OpenSubtitles, encodage, recalage, pistes, assistant ; largeur littérale refusée par test · `tests/test_troncature.py` |
| 0.8.9.15 | 2026-09-30 | **La colonne Taille tient « 999.9 Go »** : plancher de contenu à 8, accueil et dry-run, largeurs persistées comprises (§ 14, UX-20) · `tests/test_troncature.py` |
| 0.8.9.14 | 2026-09-30 | **L'accueil tient en 160 colonnes** (§ 14, UX-19) : Fichier prend la place restante, le plafond compte les marges des cellules et la barre de défilement, la colonne active se repère en vidéo inverse au lieu de « ◄► » · `tests/test_troncature.py` |
| 0.8.9.13 | 2026-09-30 | **Une colonne redimensionnable tient son en-tête**, marqueur « ◄► » compris (§ 14, UX-27) — accueil, dry-run, pistes · `tests/test_troncature.py` |
| 0.8.9.12 | 2026-09-29 | **Une ligne SKIP cochée montre la décision forcée** (§ 14.1, UX-18), en orange, retrait DV compris ; la coche le notifie · `tests/test_arret_encodage.py` |
| 0.8.9.11 | 2026-09-29 | **`F1`/`F2` sans sélection, `F2` du dry-run sans rien à encoder le disent** (§ 14.1, UX-17) · `tests/test_arret_encodage.py` |
| 0.8.9.10 | 2026-09-29 | **Fin d'encodage** (§ 14.7, UX-16) : pied réduit à la navigation, bilan et chemins des sorties ; plus de « ✓ » en double sur la ligne · `tests/test_arret_encodage.py` |
| 0.8.9.9 | 2026-09-29 | **Quitter dit ce qui tourne** (§ 14.10, UX-06) : message tiré des workers en cours, « Aucun traitement en cours » sinon ; encodage, mux et collage arrêtés, sortie partielle effacée · `tests/test_arret_encodage.py` |
| 0.8.9.8 | 2026-09-29 | **L'accueil suit un encodage** (§ 14.1, UX-04) : vue relue, sources réussies décochées · `tests/test_arret_encodage.py` |
| 0.8.9.7 | 2026-09-29 | **Formulaire de profil : valeur hors liste conservée** (§ 14.8, UX-03) : « Select.NULLk » et `Select.NULL` enregistré en mémoire · `tests/test_profile_form.py` |
| 0.8.9.6 | 2026-09-29 | **`↵` ne lance plus l'encodage depuis le dry-run** (§ 14.6, UX-05) : seule `F2` lance · `tests/test_arret_encodage.py` |
| 0.8.9.5 | 2026-09-29 | **Quitter un encodage en cours se confirme** (§ 14.7, UX-01, UX-02) : `⌫`/`Esc` arrêtaient et effaçaient la sortie sans rien demander, `Ctrl+Home` dépilait en laissant ffmpeg tourner · drapeau `_abandon` et `_demarrer()` : rien ne démarre après l'arrêt, mkvmerge compris · l'intermédiaire d'un mux préalable échoué ou interrompu est effacé · `tests/test_arret_encodage.py` |
| 0.8.9.4 | 2026-09-28 | **Dégradé Estim. plus lisible** (§ 14.1) : gris dans ±5 %, puis vert clair → vert vif et orange clair → orange sombre, progression logarithmique ; remplace le vert profond et le départ jaune, trop sombres · `tests/test_sorties_visibles.py` |
| 0.8.9.3 | 2026-09-28 | **Redimensionner les colonnes de l'accueil ne relit plus le disque** : la taille des fichiers est relevée par le worker de scan (`BrowserScreen._tailles`), plusieurs secondes par frappe sur un partage réseau auparavant · **`Ctrl+Home` ramène aux volumes** (§ 14.11), y compris depuis l'accueil · `Tab` sur l'écran des volumes ne fait plus tomber l'application · `tests/test_accueil.py` |
| 0.8.9.2 | 2026-09-26 | **NVENC refusé par le pilote, dit au lancement** (§ 14) : la sonde garde la sortie d'erreur, `alerte_pilote_nvenc()` reconnaît « required nvenc API version » et nomme le pilote exigé ; notification au lancement, message au refus d'un fichier, cause ajoutée à `diagnostiquer()` avant « could not open encoder » |
| 0.8.9.1 | 2026-09-24 | **Mise à jour de l'application depuis la release GitHub « Latest »** (§ 3.1.2) : `updater.py` (bibliothèque standard seule), appelé par `launch.bat` avant `main.py` ; confirmation `[O/n]` par défaut, réglable par `[updates] app` (`ask`/`auto`/`off`) ; empreinte SHA256 exigée, fichiers personnels intouchables, sauvegarde et restauration, manifeste ; relance depuis un bloc `( )` unique, cmd relisant un `.bat` réécrit à l'ancienne position (mesuré) · `tests/test_updater.py` |
| 0.8.9.0 | 2026-09-24 | **Release** — rassemble 0.8.8.11 à 0.8.8.17 : sorties signées `.<caractéristique>.IRIS` en minuscules, OpenSubtitles.com depuis F9, dégradé Estim., **retrait du Dolby Vision en MP4 réparé** (§ 7.3), wiki du projet · le schéma du wiki passe dans `wiki/SCHEMA.md`, versionné |
| 0.8.8.17 | 2026-09-24 | **Wiki sur le modèle « LLM Wiki » de Karpathy** : couches `raw/` (immuable), `sources/`, `entites/`, `concepts/`, `syntheses/` ; `index.md` et `log.md` ; frontmatter YAML, liens `[[…]]` ; schéma et opérations ingest / query / lint dans `CLAUDE.md` · `tests/test_wiki.py` : liens, orphelins, index, frontmatter, journal · aucun changement de code applicatif |
| 0.8.8.16 | 2026-09-24 | **Wiki du projet** (`wiki/`) : base de connaissance rangée par sujet — chaîne de diffusion, codecs vidéo, HDR et Dolby Vision, audio, sous-titres, conteneurs, outils, synchronisation, noms de release, pièges et leçons, questions ouvertes — chaque fait avec son niveau de preuve · `CLAUDE.md` en fait la référence à consulter et à enrichir · aucun changement de code |
| 0.8.8.15 | 2026-09-24 | **Retrait du DV en MP4 : son sans image, puis plantage sur téléviseur** (§ 7.3) : le MP4 était recomposé à partir du flux brut de `dovi_tool remove`, sans horodatage, et ffmpeg y écrivait PTS = DTS sur chaque image. Il passe maintenant en une passe ffmpeg depuis la source avec `-bsf:v dovi_rpu=strip=1` (`build_strip_mp4`, remplace `build_strip_remux_mp4`), et les horodatages de la source sont conservés · le profil 7 reste en MKV · un ffmpeg sans filtre `dovi_rpu` échoue avec un message (`strip_bsf_disponible`) · le MKV, vérifié sain, est inchangé |
| 0.8.8.14 | 2026-09-23 | **Caractéristiques du suffixe en minuscules** (§ 8.7) : `.hevc.IRIS`, `.h264.IRIS`, `.av1.IRIS`, `.dv.IRIS`, `.hdr10.IRIS`, `.mux.IRIS`, `.join.IRIS` — seule la marque reste en capitales · `mux` / `join` reconnus sans casse, les greffes et collages écrits en capitales restent des entrées |
| 0.8.8.13 | 2026-09-23 | **Sous-titres OpenSubtitles.com depuis F9** (§ 9.8) : `O` dans le choix du donneur cherche par empreinte puis par nom dans les langues du profil, les sous-titres de la release exacte en tête (`≡`) ; `↵` télécharge dans le dossier temporaire et le `.srt` reprend le chemin ordinaire du donneur — pistes, langue déduite du nom, recalage · section `[opensubtitles]` de `config.toml` (`api_key`, `username`, `password`) · refus de l'API lus en français · `tests/test_opensubtitles.py`, smoke [21] et [21b] |
| 0.8.8.12 | 2026-09-23 | **Le dégradé de la colonne Estim. part du gris** (§ 14.1) : 0 % gris (écart arrondi nul), gain → vert profond atteint à −100 %, perte → du jaune à l'orange des alertes, atteint à +100 % et conservé au-delà. Remplace l'échelle vert → jaune → orange bornée à −50 % / +25 %, qui mettait le jaune — la teinte la plus voyante — sur les écarts nuls, et saturait le vert dès −50 % · plus de gras sur les pertes · `tests/test_sorties_visibles.py` |
| 0.8.8.11 | 2026-09-23 | **Nommage des sorties à la manière des releases** (§ 8.7, § 15.2) : les marques se séparent par des points et toute sortie finit par `.IRIS`, précédée de sa caractéristique — `.HEVC.IRIS`, `.H264.IRIS`, `.AV1.IRIS`, `.DV.IRIS`, `.HDR10.IRIS`, et `.MUX.IRIS` / `.JOIN.IRIS` pour la greffe et le collage · une caractéristique que le nom annonce déjà n'est pas répétée (`suffixe_sans_redite`) · le filtre ne regarde plus que la marque `.IRIS` finale, `MUX` et `JOIN` exceptés ; les noms `_[…]` ne sont plus reconnus · `scanner.suffixes_produits` disparaît · `tests/test_nom_iris.py` |
| 0.8.8.10 | 2026-09-02 | **La colonne Audio d'un retrait de RPU dit ce que le fichier contiendra** : `audio_summary` faisait une exception pour `STRIP_DV` et affichait toutes les pistes de la source — vrai jusqu'à la v0.8.8.0, où le retrait a appris à appliquer la décision audio (Matroska produit à part pour les transcodées, `--audio-tracks` pour les exclues). Depuis, c'est l'exception qui promettait des pistes que le fichier n'aurait pas, avec un commentaire affirmant l'inverse du code · `tests/test_strip_dv.py` verrouille le sens neuf |
| 0.8.8.9 | 2026-09-02 | **Une sortie SDR perd aussi sa profondeur** (§ 8.7) : les marques HDR partaient déjà, celle de la profondeur restait — or le tone mapping finit sur `format=yuv420p`, le fichier ressort en 8 bits et un `10bits` dans son nom promet une précision qu'il n'a plus. `10bit`, `10bits`, `10 bits`, `10-bit` partent avec le reste ; en sortie HDR10 la profondeur reste vraie (`yuv420p10le`) et n'est pas touchée · `Dolby Video` rejoint les marques Dolby Vision reconnues |
| 0.8.8.8 | 2026-09-02 | **`UHD` est une marque de définition comme les autres** (§ 8.7) : `Titre.Film.2017.2160p.UHD.BluRay` rabattu en 1080p ressortait `1080p.UHD.BluRay` — une moitié corrigée, l'autre toujours fausse. `UHD` rejoint `JETONS_RESOLUTION_4K`, et la fusion des marques voisines devenues identiques rend `1080p.BluRay` là où deux substitutions auraient écrit `1080p.1080p.BluRay` |
| 0.8.8.7 | 2026-09-02 | **Le nom de sortie dit le HDR et l'audio de sortie** (§ 8.7) : un `Film.2160p.DV` ramené en HDR10 n'est plus du Dolby Vision, un `Film.TrueHD.7.1` sorti en E-AC3 5.1 annonce un format absent du fichier · `dv_action` décide des marques HDR — `DV`, `DoVi`, `Dolby Vision`, `HDR`, `HDR10` deviennent `HDR10` en sortie HDR10, deux marques voisines devenues la même étant fondues, et partent toutes en sortie SDR, `HDR10+` compris ; `HDR10+` survit au passage en HDR10, que le retrait du RPU laisse intact · la marque audio de la famille transcodée devient l'étiquette du codec écrit (mêmes jetons que les titres de pistes), avec la disposition qui se replie et la mention `Atmos` que la conversion emporte ; une famille qu'une autre piste conserve n'est pas touchée · SKIP est écarté d'un bloc, sa seule sortie étant une greffe `_[mux]` que mkvmerge recopie sans rien convertir · les quatre réécritures se composent dans `_stem_a_jour()` et partagent une seule machinerie de marques (`stem_marques_retirees`, `stem_marques_remplacees`) — trois expressions régulières presque identiques dans un même fichier étaient le début d'une divergence · `tests/test_hdr_audio_nom.py` |
| 0.8.8.6 | 2026-09-02 | **Le nom de sortie dit le codec de sortie** (§ 8.7) : un `Film.1080p.x264` réencodé en HEVC ressortait `Film.1080p.x264_[hevc]` — deux codecs annoncés, dont un que le fichier n'a plus. `scanner.stem_sans_marque_codec()` retire `x264`, `x265`, `H264`, `H265` (avec ou sans point), `HEVC`, `AV1` et `VP9`, prises comme mot entier — `AV1ator` et `MVP9` intacts — avec leur paire de crochets ou de parenthèses, la ponctuation se recollant derrière (`Film.1080p.x265-GROUP` → `Film.1080p-GROUP_[hevc]`) · une marque juste part aussi : à côté de `_[hevc]`, un `x265` répète la même chose deux fois · le retrait ne joue que pour `ACTIONS_CODEC_NOMME` et hors vidéo recopiée — un remux HDR10 et un DV copié sortent dans le codec de la source, que `_[hdr10]` et `_[dv]` ne nomment pas · `tests/test_codec_nom.py` |
| 0.8.8.5 | 2026-09-02 | **Le nom de sortie dit la définition de sortie** (§ 8.7) : un `Film.2160p.BluRay` rabattu en 1080p ressortait `Film.2160p.BluRay_[hevc]` — le nom promettait une définition que le fichier n'a plus, et dans une médiathèque c'est le nom qu'on regarde pour choisir. `scanner.stem_resolution_ramenee()` remplace la marque de la source par celle de la sortie — `2160p`, `4K`, `4KLight` avec ou sans séparateur → `1080p` — prise comme mot entier, le `4K` de `H4K` et le `2160` de `3840x2160` restant intacts · la substitution ne touche que le nom du fichier produit, jamais la source, et ne joue que si la définition baisse vraiment : `keep_4k` et une vidéo recopiée (DV conservé, `-c:v copy`) gardent leur marque, y écrire `1080p` serait le mensonge que ce renommage supprime · `tests/test_resolution_nom.py` |
| 0.8.8.4 | 2026-09-01 | **Dix profils livrés au lieu d'un** (§ 6) : `data/profiles.default.toml`, versionné donc présent dans l'archive d'une release, sème `profiles.toml` au premier lancement. Une installation neuve ouvrait jusqu'ici sur un sélecteur d'un seul élément — le besoin d'origine, ne pas rester bloqué faute de fichier, était couvert au minimum vital · **trois niveaux** : fichier de l'utilisateur, profils livrés, plancher `_default_` codé en dur si l'installation a perdu son fichier livré · un TOML illisible tient désormais la session sur les dix profils livrés, en mémoire seulement — le fichier de l'utilisateur n'est toujours pas réécrit · `serie_basic` en tête (`delete_source = false`) est l'actif du premier lancement ; `video_basic_delete`, seul à effacer la source, est dernier · le fichier livré est une donnée que rien d'autre ne relit : `tests/test_profils_livres.py` en contrôle champs, types, domaines et la croissance des débits audio et vidéo · `smoke_tui._profils_isoles` n'a plus de second profil à fabriquer (IE-60) et exerce ce que reçoit vraiment un nouvel utilisateur |
| 0.8.8.3 | 2026-09-01 | **Les sorties de l'application restent visibles** (§ 14.1) : `deja_produit()` les écartait de la vue depuis IE-49, si bien qu'un film encodé la veille disparaissait de l'écran et que rien ne distinguait « déjà produit » de « jamais existé ». La ligne est là, grisée d'un bloc, décision réelle en clair, sélectionnable et encodable — seul `A` l'ignore. Le filtre reste entier dans le scanner, qui alimente le scan récursif et les lots automatiques (§ 15.2) · **le suffixe d'encodage se remplace au lieu de s'empiler** (§ 8.7) : `Film_[av1]` réencodé en HEVC donne `Film_[hevc]`, plus `Film_[av1]_[hevc]` ; les deux collisions que l'empilement masquait — cible égale à la source, cible existante — se numérotent en `(2)`, et le nom est figé une fois par `resoudre_sorties()` parce que l'écran d'encodage relit `output_path` après coup pour nettoyer une sortie partielle · **la colonne Estim. passe à un dégradé continu vert → orange**, borné à −50 % et +25 %, exception assumée à la table d'emphases ; une vidéo recopiée en reste dehors, son écart nul l'aurait placée en plein jaune · `tests/test_sorties_visibles.py`, smoke [20] à [20c] |
| 0.8.8.2 | 2026-08-30 | **Le profil plancher ramène le Dolby Vision en SDR** (`dolby_vision = "sdr"`, § 6) : `_default_` recopiait `serie_basic` jusque dans son `"hdr10"`, si bien qu'une installation neuve — et toute session retombée sur le plancher faute d'un TOML lisible — sortait du HDR10, délavé sur un téléviseur qui ne le gère pas. Le plancher s'aligne sur `film_basic`, seul réglage qui l'en écarte désormais avec les débits · **le repli d'un profil sans la clé passe lui aussi à `"sdr"`** — cinq sites lisaient `dolby_vision` avec `"hdr10"` en défaut (décision, résumé et colonnes de l'écran Config, pré-sélection et lecture du formulaire) ; les laisser désaccordés aurait affiché « hdr10 » sur un profil que la décision traite en SDR · trois tests du chemin HDR10 s'appuyaient sur ce défaut implicite : ils portent désormais `dolby_vision = "hdr10"` en clair · une valeur *inconnue* reste traitée en HDR10, cas distinct d'une clé absente |
| 0.8.8.1 | 2026-08-30 | **Le smoke test ne dépendait plus du poste de développement** : `tests/smoke_tui.py` échouait sur l'archive publiée à l'étape [5] — une installation neuve n'a pas de `profiles.toml` et l'app en génère un seul, or `ConfigScreen` refuse à raison d'effacer le dernier profil, si bien qu'aucune confirmation ne s'ouvrait. Le dépôt en portant dix, le scénario passait en local et le garde-fou était inopérant là où il sert · `_profils_isoles()` donne au smoke son propre fichier, semé de deux profils, et cesse au passage d'écrire dans la bibliothèque de l'utilisateur · assertion explicite sur le nombre de profils avant la touche `d` |
| 0.8.8.0 | 2026-08-30 | **Réencoder sans perdre le Dolby Vision** (`VideoAction.ENCODE_DV`, § 6 et § 7.4) : le RPU vit entre les tranches d'image du flux HEVC, tout réencodage le détruisait — conserver le DV imposait `-c:v copy`, et le débit cible d'un profil `dolby_vision = "dv"` restait lettre morte · `dovi_tool extract-rpu` en tuyau sur ffmpeg (aucun intermédiaire), encodage vidéo seul en Annex-B sans filtre, `inject-rpu`, remux mkvmerge · RPU du profil 7 converti en 8.1 au passage · garde-fous : couche de base HDR10 obligatoire (5 et 8.4 exclus), résolution inchangée, outils présents — à défaut la copie reprend, annoncée comme telle · Matroska forcé, un MP4 perdrait le RPU · métadonnées HDR10 statiques préservées par NVENC sans drapeau, mesuré · `tests/test_dv_reencodage.py` |
| 0.8.7.4 | 2026-08-30 | **La décision ne promet plus un encodage qu'elle ne fait pas** (§ 6) : conserver le Dolby Vision impose `-c:v copy`, mais l'écran annonçait « → HEVC → DV » et nommait la sortie `_[hevc]` — un fichier de 60 Mb/s ressortait à 60 Mb/s sous un nom qui promettait l'inverse · libellé « → DV (copie) », suffixe `_[dv]`, mention « DV conservé → vidéo copiée » accolée à la raison, emphase verte comme un remux · `scanner.suffixes_produits` connaît `_[dv]`, sans quoi la sortie serait reproposée au scan suivant et un profil `delete_source` effacerait l'original · `tests/test_dv_copie.py` |
| 0.8.7.3 | 2026-08-30 | **Le profil actif survit à la fermeture** (`[app] active_profile` dans `config.toml`, § 6) : il était repris sur le premier profil du fichier à chaque lancement, si bien qu'un profil `delete_source = true` posé en tête devenait actif au démarrage et effaçait les sources d'un lot lancé sans regarder · repli sur le premier du fichier si le profil mémorisé a disparu · la persistance tient dans une propriété de `IrisEncodeApp`, non dans les trois écrans qui changent le profil · champ **Nom** du formulaire reverrouillé en édition : la sauvegarde réenregistre sous l'ancien nom, une frappe y aurait été perdue sans le dire |
| 0.8.7.2 | 2026-08-30 | **`profiles.toml` fait foi** (§ 6) : les profils affichés, et leur ordre, sont ceux du fichier — `load_all` posait d'abord neuf profils codés en dur puis superposait le fichier, imposant l'ordre du code et ressuscitant à chaque lancement un profil livré que l'utilisateur avait retiré, sans pouvoir le supprimer · un seul profil reste en dur, `_default_` (recopie de l'ancien `serie_basic`), qui sème le fichier au premier lancement et tient lieu de secours si le TOML est illisible · la distinction builtin / user disparaît : tout profil s'édite, se renomme et s'efface, sauf le dernier · profil actif au démarrage et point de départ d'un nouveau profil pris sur le fichier, non plus sur un nom codé en dur (§ 14.8) |
| 0.8.7.1 | 2026-08-29 | **Collage de parties** (`core/joiner.py`, § 9bis) : `F6` sur les fichiers cochés recoud un film livré en `part1` / `part2` en un `_[join].mkv` unique, par `mkvmerge` en mode append — sans réencodage · ordre déduit des noms (`part10` après `part2`), montré et corrigeable par `Ctrl+↑/↓` avant lancement · appariement des pistes contrôlé **avant** la copie, blocages et réserves distingués (§ 9bis.3) · durée du fichier produit comparée à la somme des parties (§ 9bis.5) · les parties sont conservées |
| **0.8.7.0** | 2026-08-29 | **Release.** Le raccourci Bureau entre dans le parcours d'installation : README § 5, § 10 et § 11 y renvoient, et le guide s'ouvre désormais sur « comment ouvrir l'application ». Rassemble 0.8.6.1 (guide rattaché au code) et 0.8.6.2 (lanceur `IRIS_Encode.exe`) |
| 0.8.6.2 | 2026-08-29 | **Raccourci Bureau `IRIS_Encode.exe`** (dossier `launcher/`) : un lanceur d'une trentaine de lignes de C#, compilé sur place par `launcher/build.bat` avec le `csc.exe` livré avec Windows, qui ouvre `launch.bat` dans Windows Terminal (console classique à défaut) · icône versionnée en base64 (`iris.ico.b64`), décodée par `certutil` au build, générée de façon déterministe par `make_icon.py` · aucun binaire versionné · README § 5.1 |
| 0.8.6.1 | 2026-08-29 | **`GUIDE.md` remis à jour** après la revue de `core/` — il était resté en 0.8.1.23 · correction d'une inversion `<`/`>` · quatre tests rattachent le guide au code : toute touche annoncée doit répondre, et son en-tête suivre `version.py` |
| **0.8.6.0** | 2026-08-29 | **Release.** Rassemble 0.8.5.1 à 0.8.5.3 : les neuf dernières entrées de la revue de `core/` — profils perdus par une écriture tronquée, sorties de l'application reproposées au réencodage, réserve de mesure invisible, réglage mort, mise à jour qui ne rangeait pas comme l'installation, genre tronqué, et trois coûts de démarrage ou de remux. **La revue est close.** |
| 0.8.5.3 | 2026-08-29 | **IE-53** le genre AlloCiné n'est plus tronqué à cinq caractères (normalisation avant découpage) · **IE-55** `identify()` mémorisé par état de fichier (§ 9.3) : 26 processus mkvmerge pour un remux devenaient un seul · **IE-57** le prédicat du mode HDR10 « quality » n'est plus écrit deux fois. **La revue de `core/` est close.** |
| 0.8.5.2 | 2026-08-29 | **IE-51** `check_on_startup` lu sous `[updates]`, la section où il vit · **IE-54** mise à jour et installation rangent par le même `poser()`, garde-fou d'IE-40 compris · **IE-56** relevé des versions en parallèle au démarrage (§ 4.4) |
| 0.8.5.1 | 2026-08-29 | **IE-50** `profiles.toml` écrit atomiquement et sous verrou — la parade d'IE-39, jamais portée · **IE-49** le filtre du scan dérive de `SUFFIX_BY_ACTION` (§ 15.2) au lieu d'une paire recopiée à quatre endroits · **IE-52** une réserve sur une mesure acceptée a son propre champ, `reason` n'étant lu que sur les échecs |
| **0.8.5.0** | 2026-08-29 | **Release.** Rassemble 0.8.4.3 à 0.8.4.8 : revue de code de `core/` (IE-43 à IE-48), entrée standard des sous-processus (IE-58), touches d'édition visibles à l'écran de recalage (IE-36) |
| 0.8.4.8 | 2026-08-29 | **IE-36** — les touches qui modifient une valeur étaient les seules que l'écran de recalage ne montrait jamais : le bandeau leur donne une ligne propre au champ actif, qu'aucun message ne chasse (§ 14.4) · `Ctrl+↑/↓` et `R`, absents des tables de touches de la spec et du guide, y entrent |
| 0.8.4.7 | 2026-08-29 | **IE-48** — le forçage à 48 kHz de l'AAC employait un spécificateur de flux nu (`-ar:{i}`) : il visait la vidéo puis glissait d'un cran sur les pistes audio, sur les deux chemins qui mappent la vidéo en tête |
| 0.8.4.6 | 2026-08-29 | **IE-58** — treize sous-processus héritaient de l'entrée du terminal, que l'interface écoute : `stdin=DEVNULL` sur les seize lancements du projet (§ 10.6), et un test structurel qui refuse le prochain lancement sans |
| 0.8.4.5 | 2026-08-29 | **IE-47** — points d'insertion non croissants : un `atrim` à l'envers rendait un segment vide et dupliquait le donneur compris entre les deux positions (§ 10.6) · six tests, dont quatre échouent sur le code d'avant |
| 0.8.4.4 | 2026-08-29 | **IE-46** — `retime_audio` se bloquait quand ffmpeg remplissait le tube d'erreur : progression et diagnostics passent désormais par un seul tube (§ 10.6), quatre tests dont deux suspendent la suite sur le code d'avant |
| 0.8.4.3 | 2026-08-29 | **Revue de code, trois défauts silencieux** : après un mux préalable, les pistes greffées n'étaient plus mappées et disparaissaient du fichier produit (§ 12) · `_deep_merge` partageait encore les branches absentes du `config.toml`, et la réinitialisation des colonnes vidait `_DEFAULTS` · `libx265` absent du sondage de lancement rendait `cinema_4k_quality` inutilisable sur toute machine à carte graphique |
| 0.8.4.2 | 2026-08-29 | **`bootstrap.ps1` échouait sur une installation neuve de Windows 11** : Smart App Control bloque le trampoline posé par `uv venv` (erreur 4551) · le `.venv` est créé par le module `venv` de l'interpréteur, qui copie un redirecteur à réputation établie · reconstruction systématique de `.venv`, et blocage nommé au lieu d'un « installation impossible » muet |
| 0.8.4.1 | 2026-08-29 | Ménage du dépôt public : `CLAUDE.md` (aide-mémoire local) sorti du dépôt et de son historique, `audit.md` (rapport v0.7) retiré de l'arbre |
| **0.8.4.0** | 2026-08-29 | **Release.** Rassemble 0.8.3.7 à 0.8.3.12 : guide embarqué (`H`), pas fin de 10 ms, correction de l'arbitrage des ratios de recalage, revue de code IE-38 à IE-41 |
| 0.8.3.12 | 2026-08-29 | **Revue de code, IE-38 à IE-41** : la mesure porte la piste et non son rang · `config.toml` écrit atomiquement et sous verrou · le repli d'installation n'écrit plus un ZIP sous le nom d'un exe · un ffmpeg mort ne passe plus pour un film court |
| 0.8.3.11 | 2026-08-29 | Le guide nomme les touches **en toutes lettres et en capitales** (BACKSPACE, SHIFT+TAB) là où le pied de page garde ses glyphes |
| 0.8.3.10 | 2026-08-29 | **Le guide embarqué** : `H` sur tout écran ouvre la liste des touches, dérivée des `BINDINGS` · rappel « H Aide » dans l'en-tête |
| 0.8.3.9 | 2026-08-29 | **Pas fin de 10 ms** sur le décalage (`Ctrl+↑/↓`), pour finir d'approcher une valeur mesurée |
| 0.8.3.8 | 2026-08-29 | **Le ratio se choisit à la corrélation, plus à la saillance** : une saillance ne se compare pas d'un ratio à l'autre, `_rescale` changeant la longueur du signal donc l'échelle de normalisation — une paire alignée à 10 ms était refusée au profit d'un ratio PAL à 160 s |
| 0.8.3.7 | 2026-08-29 | **La bannière nomme l'interpréteur** : version complète et origine (`.venv` local ou système), le choix de `launch.bat` n'étant plus silencieux |
| 0.8.3.6 | 2026-08-29 | **Installation autonome de Python** : `bootstrap.ps1` récupère uv, un CPython et un `.venv`, sans droits administrateur et sans rien écrire hors du dossier · `launch.bat` choisit entre `.venv`, le Python du PATH et le bootstrap |
| 0.8.3.5 | 2026-08-29 | **Revue d'interface, IE-28 à IE-33** : troncatures rendues visibles (`cellule()` partout), planchers de colonnes tenant les libellés énumérables, plafond de redimensionnement, pied de page dérivé des `BINDINGS`, intitulés de section lisibles, colonnes Source/Titre séparées, « ← écartée » explicite · **avancement global** comptant le fichier en cours, ligne ffmpeg qui n'est plus chassée par la commande |
| 0.8.3.4 | 2026-08-28 | **`T` ouvrait l'assistant** au lieu de l'écran des pistes : la bascule de mode était branchée sur `action_open_tracks`, qui sert aux deux touches · seul `↵` dépend du mode désormais · trouvé par le harnais de captures |
| 0.8.3.3 | 2026-08-28 | **Guide remis à jour** : sept écarts entre ce qu'il annonçait et ce que le code lie · chapitre **Cas d'usage** (§ 3) · `subtitle_languages` devient éditable dans le formulaire de profil, elle ne l'était pas depuis sa création |
| 0.8.3.2 | 2026-08-28 | **Le point de repère propose la réplique** : l'application connaît déjà l'horodatage écrit, il ne reste qu'un nombre à trouver · six répliques réparties dans le film, `↓/↑` pour en changer |
| 0.8.3.1 | 2026-08-28 | **Point de repère** (`R` sur l'écran de recalage) : deux instants donnés à l'oreille bornent la recherche là où la corrélation ne peut pas conclure · un ancrage faux est reconnu comme tel plutôt que suivi · `decision.ambiguites()`, sans appelant depuis la refonte de l'assistant, est retirée |
| **0.8.3.0** | 2026-08-28 | **Version publiée.** Rassemble l'assistant refondu en écran autonome (§ 14.0), la perte silencieuse d'une piste audio transcodée (§ 12.1), la détection de plages par accord entre fenêtres (§ 10), et treize incréments de 0.8.2.5 à 0.8.2.17 |
| 0.8.2.17 | 2026-08-28 | **Détection de plages par accord entre fenêtres** : certains couples plafonnent sous le seuil de confiance même parfaitement alignés — leur décalage est pourtant stable, et c'est cette régularité qu'on lit · recherche bornée à ±30 s, cohérence globale des valeurs, jamais appliqué d'office |
| 0.8.2.16 | 2026-08-28 | **La confiance s'affiche en mots** — aucune / faible / moyenne / excellente — et relativement au seuil, qui varie avec le nombre de repères : un même chiffre n'avait pas le même sens d'une mesure à l'autre |
| 0.8.2.15 | 2026-08-28 | **Touches du footer illisibles en mode assistant** : le jaune se noyait dans l'accent orange · elles passent au blanc sur ce fond, et gardent le jaune sur le bleu du mode manuel |
| 0.8.2.14 | 2026-08-28 | **La mesure de l'assistant visait le mauvais flux** : le tid mkvmerge était passé tel quel au lieu de l'index ffmpeg · `sync.measure_external_track` devient le point d'entrée unique, la traduction n'existe plus qu'une fois · jauge d'avancement pendant la mesure |
| 0.8.2.13 | 2026-08-28 | **Le fichier traité est rappelé sur les cinq étapes** de l'assistant, dans le bandeau — nom seul, tronqué au milieu, jamais le chemin |
| 0.8.2.12 | 2026-08-28 | **Le mode se lit dans le footer et dans sa couleur** : touche `W` nommée par le mode actif, et fond du footer à l'accent du thème en mode assistant — le manuel garde le code couleur par défaut |
| 0.8.2.11 | 2026-08-28 | **Assistant refondu** : écran autonome de cinq étapes au lieu d'un enchaînement des écrans existants · bascule par `W` depuis l'accueil, mode affiché dans la barre de profil, `↵` sur un fichier ouvre le parcours · codec, débit et pistes sur un seul écran · une piste greffée est mesurée et appliquée aussitôt · mux et encodage toujours offerts, puis retour à l'accueil |
| 0.8.2.10 | 2026-08-28 | **`Ctrl+Home` — retour à l'accueil** depuis les sept écrans non modaux, pour enchaîner les fichiers sans remonter la pile un écran à la fois. `Home` reste la navigation dans les tables · les deux écrans qui portent un travail non validé confirment avant de le perdre |
| 0.8.2.9 | 2026-08-28 | **Le flux `bin_data` des sorties MP4 identifié** : c'est la piste de chapitres, seule forme sous laquelle le MP4 sait les porter. Pas une piste parasite, rien à corriger — noté pour ne pas le réenquêter (§ 8.6) |
| 0.8.2.8 | 2026-08-28 | **Passe audio restreinte aux sources sans perte** — l'AC3 du même fichier sort indemne, la passe ne se paie donc plus sur la plupart des encodages · **`pistes_audio_vides`** : un code de retour nul ne vaut plus succès, la sortie est relue et une piste écourtée fait échouer le fichier au lieu de passer |
| 0.8.2.7 | 2026-08-28 | **Le défaut d'IE-22 tient à la simultanéité, pas à la sortie** : séparer les fichiers de sortie ne sauve pas la piste, il suffit que le sous-titre soit *mappé* dans l'invocation. Seul un processus distinct protège — ce que fait la parade. Caractérisation corrigée dans la spec, le code et les tests |
| 0.8.2.6 | 2026-08-28 | **Une piste audio transcodée disparaissait en silence** quand la même commande recopiait un sous-titre au premier repère tardif — deux trames produites au lieu de 1 875. Cause d'IE-12 et IE-16, closes faute d'explication : le fichier « mal entrelacé » n'avait pas de piste anglaise. Passe audio préalable, payée seulement quand les deux conditions sont réunies |
| 0.8.2.5 | 2026-08-28 | **IE-17 clos par la mesure** : le mode « HDR10 quality » (libx265) garde `-maxrate` égal à la cible, et c'est le bon réglage — 99,9 % du débit visé, contre 93,6 % avec la marge appliquée à NVENC. Les deux encodeurs veulent des réglages opposés · `tests/test_x265_debit.py` fait échouer une harmonisation |
| 0.8.2.4 | 2026-08-28 | **`SubtitleTrack.title`** : le nom déclaré était lu par le scanner puis jeté — six pistes « Français (…) » ne se distinguent que par lui · colonnes élargies (sélecteur du donneur, `Nom` du recalage) et `tronquer_milieu`, qui coupe au milieu parce que le sens est à la fin |
| 0.8.2.3 | 2026-08-28 | **Le recalage mesuré se reporte seul sur les sous-titres du même donneur** : il fallait le recopier piste par piste avec `c`, une copie sans information dont l'oubli sortait une piste décalée en silence · trois garde-fous — même fichier, jamais une piste déjà décidée, depuis une audio seulement |
| 0.8.2.2 | 2026-08-28 | **La piste greffée n'était pas celle choisie** sur le chemin de réencodage : le donneur entrant en entier, `-map {n}:s:0` rendait toujours son premier flux — la piste « forced » d'un rip, 23 répliques par épisode. Langue et titre venaient de la bonne piste, d'où une piste nommée correctement et vide à l'écran. Le chemin mkvmerge n'était pas touché, il raisonne en tid |
| 0.8.2.1 | 2026-08-28 | **Trois défauts de l'assistant** : revenir sur l'étape des langues levait un `IndexError` · un choix révisé ne pouvait que retirer une piste, jamais la rendre · la table perdait le focus, les flèches ne déplaçaient plus le curseur · les cases partent cochées sur ce que la décision garde déjà |
| 0.8.2.0 | 2026-08-28 | **Assistant** (§ 14.0) : mode d'entrée de l'application, un fichier à la fois, quatre étapes dont deux conditionnelles · `F12` bascule vers le parcours libre pour la session · **codes ISO 639-2 réconciliés** — `audio_languages = ["fre"]` excluait silencieusement une piste étiquetée « fra » · clé `subtitle_languages` : les sous-titres n'étaient filtrés par rien, 43 pistes traversaient la chaîne |
| 0.8.1.27 | 2026-08-28 | **Recette de greffe complétée** (`GUIDE.md` § 3) : elle s'arrêtait après la mesure de l'audio et ne disait pas quoi faire des sous-titres — la réponse existait, éclatée entre § 2.4, § 4.3 et § 4.5 · table des quatre suites possibles selon le résultat de la mesure · rappel de vérifier ce que la cible contient déjà |
| 0.8.1.26 | 2026-08-28 | **Plafond de transcodage E-AC3 ramené à 1 024k** : suivre le débit de la source donnait un E-AC3 à 3 501k face à un TrueHD, soit 5,66 Go de piste sur un film de 3 h 35 — l'encodeur monte à 6 144k, mais aucun décodeur ne tire quoi que ce soit d'un DD+ 5.1 au-delà du palier haut usuel |
| 0.8.1.25 | 2026-08-28 | **La décision audio s'applique au retrait du Dolby Vision** (§ 7.3) : le chemin ne portait que la vidéo, un TrueHD annoncé « → E-AC3 » sortait en TrueHD sous son ancien titre · transcodage en étape 3 puis `--no-audio` sur la source ; exclusion de piste et de sous-titre par options mkvmerge, sans passe · le MP4 transcode dans sa passe ffmpeg existante |
| 0.8.1.24 | 2026-08-28 | **Le débit demandé redevient une cible** : `-rc cbr` avec `-maxrate` égal à `-b:v` en faisait un plafond que seules les pertes pouvaient déplacer · VBR avec 50 % de marge, tampon doublé — 92 % → 99 % du débit demandé sur un film en prises de vues réelles · le retrait sur contenu facile (animation, 10 bits) n'est pas un défaut : mesuré plus fidèle qu'un 8 bits consommant 62 % de bits en plus |
| 0.8.1.23 | 2026-08-28 | **Sortie des outils lue en UTF-8** : `text=True` laissait Python décoder ffprobe en cp1252 ; un tag contenant « ❤️ » tuait le thread de lecture, `stdout` valait `None` et le fichier disparaissait de la liste sans message · six appels corrigés (`scanner`, `encoder`, `muxer` ×2, `preflight`, `sync`) |
| 0.8.1.22 | 2026-08-28 | **L'AV1 était cassé sur toute machine** : `-profile:v` passé à `av1_nvenc`, qui n'a pas cette option · capacités d'encodage sondées au lancement, option conservée mais annotée, refus qui nomme la cause · diagnostic des échecs ffmpeg |
| 0.8.1.21 | 2026-08-28 | **Sources WebM / VP9 / AV1 / Opus** : le CAS 3 ne regarde plus la résolution — un VP9 ou AV1 en 1080p ou 4K restait en `← SKIP`, donc illisible chez le destinataire · `CODECS_LISIBLES` nomme le critère |
| 0.8.1.20 | 2026-08-28 | **Clé `container`** (`auto` / `mp4` / `mkv`, § 8.6) : le profil exprime une politique, jamais au prix d'une piste perdue en silence · le retrait de Dolby Vision sait sortir en MP4, remuxé par ffmpeg · deux images perdues au remux MP4 (DTS négatifs) |
| 0.8.1.19 | 2026-08-28 | **Le mode HDR10 quality n'injectait rien** : `rpu_info()` analysait du texte quand `dovi_tool` rend du JSON · métadonnées lues dans les SEI par ffprobe, pour toute source HDR, trois fois moins cher au scan · **ffprobe et ffmpeg appelés par leur nom nu** échouaient sur une installation où les binaires ne sont que dans `./bin/` |
| 0.8.1.18 | 2026-08-28 | **Densité** : la notice de survol ne répète plus le dossier de la barre d'état (IE-08) · le footer enchaîne ses trois bandes et ne passe à la ligne qu'au débordement, une à deux lignes rendues au contenu selon l'écran (IE-09) |
| 0.8.1.17 | 2026-08-28 | **L'écran des volumes promettait dix colonnes vides** : colonnes propres (Volume, Espace libre, Total, Occupé), barre d'état, bandeau de profil et footer adaptés au mode (IE-07) · `fmt_bytes` connaît le téraoctet |
| 0.8.1.16 | 2026-08-28 | **Les modales laissent voir l'écran** — la règle globale `Screen { background }` écrasait leur translucidité — et **un seul cadre**, le trait fin, à la place des deux familles graphiques (IE-06) |
| 0.8.1.15 | 2026-08-28 | **Le footer suivait l'écran, pas le focus** : il annonçait « N Nouveau » pendant l'édition d'un profil, où taper « n » écrivait un « n » · les raccourcis basculent avec le formulaire, `F10` reste (IE-05) · isolation des variables de module entre tests (`tests/conftest.py`) |
| 0.8.1.14 | 2026-08-27 | **Un seul rendu pour les noms de touches** : trois notations coexistaient, douze bandeaux les réécrivaient à la main · `TOUCHES` + `touche()`/`raccourcis()` dans `tui.common`, glyphes d'une colonne (IE-04) |
| 0.8.1.13 | 2026-08-27 | **Une seule table de couleurs**, exprimée en rôles (`Emphase`) : la même décision portait deux teintes selon l'écran, le magenta signalait le cas le plus banal et `dark_orange` servait de couleur ordinaire · une décision `STRIP_DV` s'affichait « ? » sur l'écran des pistes (IE-03) |
| 0.8.1.12 | 2026-08-27 | **Toute durée d'au moins une heure perdait son dernier chiffre** : défaut à 6 pour un contenu de 7 · planchers de colonne remontés dans `core.config`, appliqués aussi à la lecture des largeurs déjà persistées · ellipse sur les cellules numériques (IE-02) |
| 0.8.1.11 | 2026-08-27 | **Le markup Rich mangeait les noms** portant `_[mux]`, `_[hevc]`, `_[av1]`, `_[hdr10]`, et les identifiants de profil : 14 afficheurs passent en `markup=False` (IE-01) |
| 0.8.1.10 | 2026-08-27 | Écran des profils réorganisé en six sections, chacune énonçant la conséquence des valeurs choisies (§ 14.8) · `preserve_hd_audio` et `audio_hd_codec` fusionnés en un choix unique : réglés séparément, ils pouvaient se contredire sans que rien ne dise lequel l'emportait |

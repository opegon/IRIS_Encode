# IRIS ENCODE — Guide d'utilisation

**Version** : 0.9.3.54
**Date** : 2026-12-20

*[English version: GUIDE.md](GUIDE.md)*

Installation : voir [`README.fr.md`](README.fr.md). Fonctionnement interne : voir `iris_encode_spec.md`.

---

## 0. Ouvrir l'application

**Le raccourci « IRIS ENCODE » du Bureau**, s'il a été créé. C'est le seul
chemin qui garantit le bon terminal : un raccourci visant `launch.bat`
directement ouvre la console héritée de Windows, au rendu dégradé — bordures
approximatives, glyphes manquants.

Pour le créer, une fois l'installation faite : double-clic sur
**`launcher\build.bat`**, qui compile le lanceur et propose le raccourci.
Détail et alternative sans exécutable au **README.fr.md § 5.1**.

À défaut, `launch.bat` fonctionne — de préférence lancé *depuis* Windows
Terminal plutôt qu'au double-clic.

**Plein écran** : `F11` passe Windows Terminal en plein écran, et l'en fait
sortir. L'en-tête le rappelle en haut à droite (« F11 Plein écran », à côté
de « F10 Quitter »), seulement quand IRIS tourne dans Windows Terminal —
ailleurs la touche ne fait rien.
La table de l'accueil demande environ 145 colonnes : plus étroite, la fenêtre
la fait défiler en largeur (README, chapitre 10).

**Les touches lettres** marchent en majuscule comme en minuscule : `w` et `W`
(Maj ou Verr. Maj.) font la même chose. Dans un champ de saisie, la lettre
s'écrit telle que tapée.

**Quand une nouvelle version est publiée**, le lancement le dit avant d'ouvrir
l'application :

```
  Update available: v0.8.9.1 → v0.9.0.0
  Install now? [Y/n]
```

Le lanceur parle anglais, l'application n'étant pas encore chargée. `Entrée` (ou `o`, `y`) installe, puis l'application redémarre sur la version neuve ; `n`
remet à plus tard (la question revient au lancement suivant). Vos réglages,
vos profils et les outils de `bin/` ne sont jamais touchés. Hors ligne, rien ne
s'affiche. Pour installer sans question ou ne plus rien vérifier : `app =
"auto"` ou `app = "off"` sous `[updates]` dans `config.toml`. Détail au
**README.fr.md § 5.2**.

---

## 1. Le parcours en trois temps

```
Browser  ──F1──>  Aperçu  ──F2──>  Encodage
   │                                  
   └──T──>  Pistes  ──F9──>  Recalage  ──F3──>  Mux
```

**Toujours passer par l'aperçu.** Il montre ce qui *va* se produire — codec,
débit, conteneur, taille estimée, durée d'encodage — avant d'y consacrer des
heures. C'est là qu'on repère un conteneur inattendu ou un fichier qui n'aurait
pas dû être sélectionné.

Deux opérations distinctes, à ne pas confondre :

| | Ce que ça fait | Quand |
|---|---|---|
| **Encoder** (`F2`) | Réencode la vidéo, absorbe les pistes greffées dans la même passe | On veut réduire la taille |
| **Muxer** (`F3`) | Greffe les pistes sans toucher à la vidéo | On veut juste ajouter une VF |

Muxer n'est **pas** une étape préalable à l'encodage : `F2` fait les deux en
une passe. Voir § 4.6 pour la seule exception.

---

## 1bis. L'assistant

L'application s'ouvre en **mode assistant** : un fichier à la fois, cinq étapes,
`↵` pour avancer et `⌫` pour revenir.

Le mode se lit à trois endroits, parce qu'il change ce que fait `↵` sur un
fichier : la barre de profil (`[W] Assistant`), le libellé de la touche `W` dans
le pied de page, et **la couleur de ce pied de page** — le mode manuel garde le
bleu habituel, l'assistant prend l'accent du thème.

`W` bascule entre assistant et parcours libre. Le choix tient pour la session.

En mode assistant, le pied de page de l'accueil n'annonce que le parcours :
`↵ Préparer le fichier`, `␣ Cocher`, `⌫ Remonter`, `L Filtrer`, `U YouTube`,
`W Passer en manuel`, `H Toutes les touches`. Les autres touches répondent
toujours ; le mode manuel les annonce toutes.

En haut de l'assistant, un fil montre l'avancement :
`✓ Fichier ─ ● Décision ─ ○ Pistes externes ─ ○ Lancer ─ ○ Terminé`.

Dans la liste, `↵` sur un fichier ouvre le parcours :

| Étape | Ce qu'on y fait |
|---|---|
| 1 — Fichier | Vérifier le fichier et le profil actif |
| 2 — Décision | Codec (`F6`), débit (`F7`), pistes à garder (`Espace`) — tout sur le même écran, et le nom du fichier qui sortira |
| 3 — Pistes externes | `F9` présente un fichier portant une VF ou des sous-titres, `R` ouvre le recalage pour vérifier le décalage, `D` retire la dernière |
| 4 — Lancer | `↵` prend le choix recommandé ; `F3` force le mux, `F2` force l'encodage — même d'un fichier en `SKIP`, au débit de la source, en gardant le Dolby Vision si le profil le garde |
| 5 — Terminé | Le résultat, `↵` ramène à la liste |

**La mesure du décalage est automatique.** Dès qu'une piste est ajoutée, elle
est mesurée, et le décalage trouvé sur l'audio est reporté sur les sous-titres
venus du même fichier. Vous n'avez rien à lancer.

Si la mesure échoue — montage différent, piste trop courte — le décalage reste à
zéro et l'assistant le dit, suivi de « `R` pour vérifier ». La même mention suit
une mesure appliquée mais incertaine (§ 4.2). `R` ouvre le recalage sur les
pistes ajoutées, la mesure déjà chargée : le curseur est sur la piste concernée
et le compte rendu affiché, rien n'est à remesurer. On y trouve `F` pour forcer
le candidat, `G` et `P` pour les plages (§ 4.5), `R` pour le point de repère
(§ 4.5bis), `V` et `K` pour écouter, `+`/`-` pour régler à la main. `⌫` revient
à l'assistant, qui affiche le nouveau décalage. Ajouter une piste et lancer
restent à l'assistant : `F1`, `F2`, `F3` et `F9` n'y sont pas proposés.

**En mode manuel**, `↵` sur un fichier ouvre l'écran des pistes, et le parcours
reste celui décrit ci-dessous.

---

## 2. Écran par écran

### 2.1 Browser — navigation et sélection

Le point d'entrée. Une ligne par fichier, avec sa décision d'encodage calculée
d'après le profil actif.

Un dossier s'ouvre tout de suite, même chargé : ses fichiers apparaissent par
leur nom, grisés, avec `…` en décision, et se remplissent au fil de l'analyse ;
une jauge à côté du compteur (« Analyse en cours… 12 / 40 ») montre où elle en
est. On parcourt la liste pendant ce temps ; une ligne encore en attente ne se
coche pas.

Les sources SD passent ensuite par une seconde analyse, plus lente : la jauge
indique « Analyse de l'entrelacement… 2 / 6 ». Les lignes sont déjà
utilisables. Si `F1`, `F2`, `T` ou l'assistant visent un fichier dont l'analyse
n'est pas finie, un message le dit et l'écran s'ouvre de lui-même à la fin. Le
résultat est gardé (`data\analyses.json` dans le dossier d'installation) : la
visite suivante ne le refait pas, même après un renommage.

**Emplacements — les partages réseau.** Sous les lecteurs, l'accueil liste les
emplacements, par leur libellé (🌐). Ils s'ouvrent comme un lecteur ; le fil
d'Ariane montre « Films › Saison 1 ». Un lecteur réseau affiche, à côté de sa
lettre, le partage qu'il désigne : plusieurs lettres d'un même NAS montrent le
même espace libre, c'est le partage qui les distingue.

`E`, sur la liste des volumes, les gère : `Inser` ajoute, `↵` modifie,
`Ctrl+D` supprime. Le formulaire demande le libellé (« Films »), le chemin
(`\\10.0.0.10\Films`), le compte (`nas\utilisateur`) et son mot de passe.
**Tester la connexion** (`Ctrl+T`) essaie le chemin avec le compte saisi, sans
rien enregistrer, puis referme ce que l'essai a ouvert. Si Windows est déjà
connecté à ce partage, l'essai le dit : un autre compte ne s'essaie pas tant
que cette connexion est ouverte.

- **Le compte est celui du serveur.** Windows n'admet qu'un compte par
  serveur : deux partages du même NAS partagent le leur, et le formulaire dit
  lesquels. Le changer vaut pour tous.
- **Le mot de passe va au Gestionnaire d'identifiants Windows**, pas dans
  `config.toml`. Laissé vide en modification, l'identité enregistrée ne change
  pas. Vider le compte retire l'identité du serveur.
- **Supprimer un emplacement** le retire de l'accueil ; l'identité du serveur
  reste dans Windows (l'Explorateur peut s'en servir).

IRIS se connecte à l'ouverture et coupe à sa sortie les connexions qu'il a
ouvertes ; un lecteur réseau existant n'est pas touché. Un refus (mot de
passe, serveur éteint, autre compte déjà connecté) s'affiche avec sa cause, et
l'accueil revient.

**Hors Windows**, IRIS ne se connecte pas aux partages : il faut les monter
d'abord ; le compte et le mot de passe ne servent pas, et le formulaire le dit.

À la main, c'est la même chose : un bloc par emplacement dans `config.toml`
(chemin entre apostrophes simples, que TOML laisse tel quel), et l'identité par
`cmdkey /add:10.0.0.10 /user:nas\utilisateur /pass`.

```toml
[[emplacements]]
libelle = "Films"
chemin  = '\\10.0.0.10\Films'
```

| Touche | Action |
|---|---|
| `↵` | Sur un dossier : l'ouvrir. Sur un fichier : **ouvrir l'assistant**, ou l'écran des pistes en mode manuel |
| `W` | Basculer **assistant / manuel** — change ce que fait `↵` sur un fichier |
| `⌫` | Remonter |
| `Espace` | Cocher / décocher le fichier |
| `A` | Tout cocher ; une fois tout coché, tout décocher |
| `T` | Écran des pistes du fichier sous le curseur, quel que soit le mode |
| `V` | Ouvrir dans mpv |
| `Ctrl+D` | **Supprimer définitivement** le fichier, avec son `.nfo`, ses images et son dossier `.trickplay` Jellyfin (confirmation, pas de corbeille) |
| `F1` / `F2` | Aperçu / Encoder la sélection |
| `R` | Encoder récursivement le dossier sous le curseur |
| `F4` / `F5` | Choisir un profil / gérer les profils |
| `N` | **Niveau** du profil : basic → standard → high, pour la session (§ 2.7) |
| `Ctrl+U` | **Agrandir** les sources SD en 1080p, pour la session |
| `X` | **Supprimer les sources** après un encodage réussi, pour la session — demande confirmation |
| `B` | Mode manuel : **options du profil pour la session**, ou les enregistrer comme profil (§ 2.7) |
| `Ctrl+O` | Options (langue, dossiers, après le lot…) — aussi depuis la liste des volumes, dès le lancement, où la barre d'état nomme le profil actif. En mode assistant, le pied d'un dossier n'annonce que le parcours, mais `F4`, `F5` et `Ctrl+O` répondent toujours |
| `J` | **Joindre** les fichiers cochés bout à bout en un seul (§ 2.1bis) |
| `U` | **Télécharger une vidéo YouTube** (§ 3.8) |
| `I` | Fiche du film : AlloCiné, puis IMDB avec `Tab` |
| `L` | **Filtrer** par type d'image (Dolby Vision, tous profils ou un seul ; HDR sans DV ; SDR), par codec vidéo, ou les seuls remux |
| `O` | **Trier** par nom, taille, résolution, durée, débit, codec ou estimation |
| `Z` | Masquer / afficher les fichiers `SKIP` |
| `Tab` / `Maj+Tab` | Colonne suivante / précédente |
| `<` / `>` | Rétrécir / élargir la colonne choisie (largeurs mémorisées) |

La colonne **Décision** dit ce qui sera fait : `HEVC`, `H264`, `AV1` ou `SKIP`.
Un fichier `SKIP` est déjà assez compressé — le cocher quand même le force à
l'encodage au débit de la source. **La colonne le montre dès la coche** : la
décision forcée remplace `← SKIP`, en orange, et un message le rappelle. Même
chose pour une ligne `→ HDR10` (retrait du Dolby Vision) : cochée, elle est
réencodée. Une source Dolby Vision cochée sous un profil qui garde le DV est
réencodée en gardant le DV (`→ HEVC → DV`), au débit de la source.
`F1` et `F2` sans rien de coché le disent au lieu de ne rien faire.
Les fichiers cochés partent dans l'ordre alphabétique, quel que soit le tri. Un fichier
que l'analyse ne lit pas (tronqué, abîmé) reste dans la liste, grisé, avec sa
cause : `illisible : …` ; il ne se coche pas.

**Filtrer la liste.** `L` ne montre qu'un type d'image, ou qu'un codec vidéo
(`hevc`, `h264`…), ou que les remux (§ 4.9bis), ou que les fichiers qui ont
**une piste audio DTS** (pour les convertir), ou **des sous-titres image**
(PGS, VobSub : ceux qu'un MP4 ne porte pas, et qu'il faut passer en texte) ; le choix ne propose que les types, les codecs et les pistes présents
dans le dossier, avec leur nombre, et n'en retient qu'un à la fois. `Z` masque les
fichiers `SKIP`. Les deux se cumulent, tiennent d'un dossier à l'autre pendant
la session, et la barre d'état dit combien de fichiers sont masqués. Les
dossiers restent affichés. **Une ligne cochée ne se masque jamais** : ce qui
partira à l'encodage reste sous les yeux. `A` ne coche que ce qui est visible.

**Trier la liste.** La liste est triée par nom par défaut. `O` la trie par
taille, résolution, durée ou débit (du plus grand au plus petit), par codec
(de A à Z), ou par **Estim.** (de la plus forte réduction de taille à la plus
faible). Rechoisir le tri en place en inverse le sens. Un fichier dont la
valeur est inconnue — un fichier `SKIP` n'a pas d'estimation — reste en fin de
liste. Les dossiers restent en tête. Le tri tient d'un dossier à l'autre pendant
la session, et la barre d'état le nomme (`Tri : Taille ▼`).

**Au retour d'un encodage**, la liste est relue — les sorties apparaissent — et
les fichiers réussis sont décochés. Un fichier en échec ou interrompu reste
coché, prêt à relancer.

**Ce que l'application a encodé se reconnaît à son nom.** Toute sortie finit
par `-iris`, précédée de ce que le traitement a fait : `Film.2160p.hevc-iris.mkv`,
`Film.720p.h264-iris.mp4`, `Film.av1-iris.mkv`, `Film.dv-iris.mkv` (Dolby Vision
conservé), `Film.hdr10-iris.mkv` (RPU retiré). Une caractéristique que le nom
porte déjà n'est pas répétée — `Film.2160p.DV` sort `Film.2160p.DV-iris`. Ces
fichiers sont grisés dans la liste — la barre d'état les compte, « 2 sorties
d'IRIS (grisées) » — et écartés du scan récursif et de `A` : les
reproposer reviendrait à offrir de réencoder par-dessus un fichier déjà traité,
avec la perte de génération que cela implique.

Un `.mux-iris` fait exception et **reste proposé** : ce n'est pas un encodage
mais une greffe de pistes, et l'encoder ensuite est un enchaînement normal. Un
`.join-iris` aussi, et pour une raison plus forte encore : un fichier collé
n'existe que pour être encodé ensuite (§ 2.1bis).

**Le groupe de la release ne suit pas.** Le dernier terme d'un nom de release,
détaché par un tiret — `Film.1080p.x265-GROUPE`, `Film 1080p - GROUPE` —
signe la source ; la sortie le perd : `Film.1080p.hevc-iris.mkv`. Il ne part
que si le reste du nom porte une marque de release (`1080p`, `x265`, `HDR`,
`BluRay`, `MULTi`…) et s'il n'en est pas une lui-même : `Titre-Film.mkv`,
`Titre - Sous-titre.mkv`, `Film.1080p.DTS-HD.mkv` gardent leur fin.

> Depuis la v0.8.8.11, les anciens noms (`_[hevc]`, `_[av1]`…) ne sont plus
> reconnus : ils se traitent comme des sources ordinaires. Réencodé, un
> `Film_[hevc]` sort `Film.hevc-iris`.

> Depuis la v0.8.9.44, la marque est `-iris` (elle était `.IRIS`). Les
> sorties à l'ancienne marque ne sont plus reconnues : elles redeviennent des
> sources, et un réencodage garde leur `.IRIS` dans le nom —
> `Film.1080p.hevc.IRIS` sort `Film.1080p.IRIS.hevc-iris`.

> Avant la v0.8.5.1, seuls `_[hevc]` et `_[H264]` étaient reconnus. Une sortie
> AV1 reparaissait donc dans la liste, et comme l'AV1 n'est pas un codec que la
> chaîne sait relire, elle était classée « à réencoder en HEVC » — avec, sur un
> profil `⚠ suppr.`, l'effacement de l'AV1 d'origine.

### 2.1bis Jonction — recoudre un film livré en parties

Un film en `part1` / `part2` ne s'encode pas tel quel : chaque partie prise
seule sortirait de son côté, et vous auriez deux fichiers là où il en faut un.
`J`, sur l'accueil, recoud d'abord — ensuite le fichier se travaille comme
n'importe quel autre.

**Cocher les parties avec `Espace`** (deux au minimum), puis `J`.

| Touche | Action |
|---|---|
| `Ctrl+↑` / `Ctrl+↓` | Déplacer d'un rang la partie sous le curseur |
| `F2` | Joindre — lancer la jonction |
| `⌫` | Retour à l'accueil — une jonction en cours est interrompue et son fichier partiel effacé |

**L'ordre est la seule chose à vérifier.** Il est déduit des noms, et les
nombres y comptent comme des nombres : `part10` arrive bien après `part2`, là
où un tri alphabétique le glisserait entre `part1` et `part2`. Le tableau est
ce qui sera collé — s'il est faux, `Ctrl+↑/↓` le corrigent. Deux parties
inversées produisent un fichier de la **bonne durée**, donc faux sans que rien
ne vous le signale.

La colonne **Jonction** dit, ligne par ligne, si la partie s'apparie sur la
première :

| Ce qui s'affiche | Ce que ça veut dire |
|---|---|
| **référence** | La première partie. C'est elle qui donne au fichier produit ses codecs, sa définition et son jeu de pistes |
| **✓** | Elle s'y colle sans rien perdre |
| **✓ avec réserve** | Elle s'y colle, mais elle porte plus (ou moins) de pistes audio ou de sous-titres : seuls les rangs communs survivront. Le détail s'affiche sous le tableau |
| **✗ incompatible** | Codec vidéo, définition ou format audio différents — `F2` est refusé |

La colonne du nom de fichier est aussi large que celle de l'accueil : si vous
l'y avez élargie (`Tab` puis `>`), l'écran de jonction en profite.

La jonction **ne réencode rien** : mkvmerge recale les horodatages de chaque
partie sur la fin de la précédente. C'est une copie disque — comptez le temps
d'écrire la somme des parties, et prévoyez la place, les originaux restant en
place.

**Rien n'est effacé.** Les parties sont conservées ; `Ctrl+D` sur l'accueil
reste le seul geste qui supprime. Le fichier produit s'appelle
`<nom commun>.join-iris.mkv` — `Film part1.mkv` + `Film part2.mkv` donnent
`Film.join-iris.mkv` — et la jonction refuse d'écraser un fichier existant.

À la fin, l'écran compare la durée obtenue à la somme des parties. Un écart
est annoncé plutôt que passé sous silence : un mkvmerge interrompu laisse un
fichier lisible et **court**, qui passerait sinon pour une jonction réussie.

`⌫` ramène à l'accueil, où le fichier collé apparaît avec sa décision — à
partir de là, `F1`, `F2`, `T` et le reste valent pour lui comme pour les
autres.

### 2.2 Pistes — choisir ce qu'on garde

Depuis le browser par `T`. Une ligne par piste audio et sous-titre, plus une
ligne vidéo en tête.

| Touche | Action |
|---|---|
| `Espace` | Garder / écarter la piste |
| `↵` | Valider le choix de la ligne |
| `←/→` `+/-` | Sur la ligne vidéo : changer codec, débit, traitement Dolby Vision |
| `F6` / `F7` | Codec / débit cible |
| `F8` | Supprimer ou garder le fichier source après encodage (supprimé, il emporte son `.nfo`, ses images et son dossier `.trickplay` Jellyfin, pas ses `.srt`) |
| `F9` | **Greffer une piste externe** — mène au choix du donneur |
| `F4` | Changer de profil |
| `F1` / `F2` | Aperçu / Encoder ce seul fichier, sans repasser par la liste |

Écarter tous les sous-titres image (PGS, VobSub) libère le conteneur MP4 ;
en garder un impose le MKV.

**H264 ne porte pas le HDR.** Choisir H264 pour une source HDR (HDR10, HLG,
Dolby Vision) convertit le fichier en SDR — un message le dit au moment du
choix, et la colonne Dolby Vision affiche `SDR`. Choisissez HEVC pour garder le
HDR.

Un PGS qu'un SRT de même langue et de même nature double arrive **décoché** :
Jellyfin l'incrusterait, donc transcoderait, pour afficher ce que le SRT dit
déjà. Un SRT forcé ne double qu'un PGS forcé, un SRT complet qu'un PGS complet.
Seul de sa langue et de sa nature, le PGS reste coché. Le recocher à la main suffit à le garder.

### 2.3 Choix du donneur

Après `F9`. On choisit d'abord le fichier qui porte la piste à greffer, puis
ses pistes dans ce fichier. Le fichier de travail est exclu de la liste.

`↵` choisit le fichier, puis `Espace` coche les pistes à greffer et `↵` valide.
`Esc` annule. Une piste seule est présélectionnée. Plusieurs donneurs
s'enchaînent sans quitter l'écran suivant.

**Pas de sous-titre sur le disque ? `O` le cherche sur OpenSubtitles.com**,
dans les langues de sous-titres du profil. Les lignes marquées `≡` ont été
déposées pour cette release exacte : elles sont déjà synchronisées, prenez-les
en priorité. `SME` signale un sous-titre pour sourds et malentendants. `↵`
télécharge la ligne ; le fichier revient ici comme si vous l'aviez choisi, et
la suite est la même — piste présélectionnée, langue déduite, recalage.

Il faut une clé d'application et un compte (gratuits, 20 téléchargements par
jour). Au lancement, si la clé manque, une fenêtre la demande : **Obtenir une
clé** ouvre opensubtitles.com/consumers, on colle la clé, l'identifiant et le
mot de passe, **Vérifier et enregistrer** (ou `Ctrl+S`) les vérifie auprès d'OpenSubtitles et les enregistre.
Pour les saisir ou les changer plus tard : `Ctrl+O`, section « Clés d'API » (§ 2.7).

Sans eux, l'écran dit ce qui manque. Le `.srt` est écrit dans le dossier
temporaire, pas à côté du film : il n'existe que pour la greffe.

**Lisez la colonne Nom jusqu'au bout.** Un rip livre couramment six pistes
françaises : France et Canada, chacune en normal, `(forced)` et `(SDH)`. Elles
ont le même codec et la même langue — **le nom est la seule chose qui les
sépare**, et il est affiché en entier.

Une piste `(forced)` ne contient que les répliques en langue étrangère :
vingt-trois sur un épisode. Choisie par erreur, elle apparaît dans le lecteur
et n'affiche presque jamais rien. C'est en général la **première** de la liste.

### 2.4 Recalage — l'écran qui demande le plus d'attention

Une ligne par piste greffée. Les champs se parcourent avec `←/→`, les valeurs
se changent avec `+/-`.

**La première ligne du bandeau dit ce que fait le champ sous le curseur**, et
elle ne s'efface jamais — ni pour un avertissement, ni pour un compte rendu de
mesure, qui prennent les lignes suivantes. C'est là qu'on lit quelles touches
modifient la valeur affichée, et elles diffèrent d'un champ à l'autre : seul le
décalage a trois pas, les autres champs font défiler leurs valeurs.

| Touche | Action |
|---|---|
| `←/→` | Champ précédent / suivant |
| `Ctrl+↑/↓` | ±10 ms sur le décalage — pour finir d'approcher une valeur mesurée |
| `+/-` | ±100 ms sur le décalage, valeur suivante sur les autres champs |
| `Maj+↑/↓` | ±1 s sur le décalage |
| `↵` | Liste de valeurs du champ courant |
| `M` | **Mesurer** le décalage automatiquement |
| `F` | Forcer le candidat d'une mesure refusée |
| `G` | Détail des **plages** détectées |
| `P` | **Appliquer les plages** à la piste sous le curseur |
| `C` | Reprendre le décalage d'une autre piste |
| `R` | **Point de repère** — quand la mesure ne conclut pas (§ 4.5bis) |
| `V` | Contrôler dans mpv |
| `K` | Extrait de contrôle réellement muxé |
| `D` | Retirer la piste |
| `F9` | Ajouter une autre piste |
| `F1` `F2` `F3` | Aperçu / Encoder / Muxer |

**La langue est obligatoire.** Sans elle, la piste sortirait en « und » dans
tous les lecteurs, et le mux est refusé. L'écran ouvre directement sur ce champ
quand une piste en manque.

**Le report est automatique.** Une mesure réussie sur une piste audio
s'applique aussitôt aux sous-titres venus du **même fichier** : leur bon
décalage *est* celui de l'audio, puisqu'ils ont été écrits sur son timing. Le
bandeau annonce combien de pistes ont suivi, et leur colonne d'origine affiche
« repris de #N ».

Deux pistes ne suivent jamais : celles d'un **autre fichier**, et celles que
vous avez déjà mesurées ou réglées à la main — une décision prise ne s'écrase
pas. `C` sert pour ces cas-là.

**Une piste non recalée se confirme avant de sortir.** Une mesure refusée
laisse la piste à 0 ms, comme une piste ajoutée et jamais mesurée. `F2`, `F3`,
le lancement de l'assistant et `F2` sur l'accueil demandent alors confirmation,
en nommant les pistes concernées ; « Revenir » (le choix par défaut) laisse sur
l'écran où vous étiez. Une piste que vous savez juste à 0 ms : confirmez, ou
touchez son décalage (`+` puis `-`) pour la marquer réglée à la main.

**Un refus reste sur sa piste.** Tant qu'une piste refusée est à 0 ms, sa
colonne Origine indique « refusé » et, curseur dessus, le bandeau redonne la
cause et le geste qui y répond : `P` sur un montage différent, `C` pour un
sous-titre trop court, `R` pour un sous-titre sans alignement, `F` quand le
candidat mérite d'être essayé — jamais quand rien n'a pu être mesuré. Mesurer
une autre piste ne l'efface plus, et `F`, `G` et `P` agissent sur la piste sous
le curseur.

### 2.5 Aperçu — ce qui sera fait

| Touche | Action |
|---|---|
| `Espace` | Inclure / exclure la ligne |
| `F6` / `F7` | Changer codec / débit **de cette ligne seulement** |
| `U` | Agrandir cette ligne ou non, en une ou deux passes, quoi que dise le profil |
| `K` | Extrait de comparaison : une passe contre deux passes, sur ce fichier |
| `F2` | Lancer l'encodage — `↵` ne lance rien, par sécurité |

**Agrandissement** (super-résolution) : une SD (576 lignes au plus) monte au
plus haut cadre — 480p, 720p ou 1080p — qu'elle atteint à ×2,7 au plus ; un
DVD va en 1080p, à 2 500k. Une 720p n'est pas agrandie. En deux passes, la
cible est toujours le 1080p : plus net sur un DVD, 4 à 5 fois plus lent. La
colonne Action affiche `→ HEVC ↑1080p` (`×2` en deux passes), la colonne
Résolution `720x400→1920x1066`, et le nom de sortie l'annonce : `Film.576p`
devient `Film.1080p.upscaled`. Il faut un ffmpeg avec `libplacebo`, le shader
qu'IRIS propose d'installer au lancement, et une carte graphique que Vulkan
sait utiliser ; sinon, ou pour une source HDR, une notification en donne la
raison et la ligne garde sa définition.

**Avant de payer deux passes**, `K` fabrique un extrait de deux minutes du
fichier, pris au quart du film : la même bande centrale de l'image, une passe
à gauche, deux passes à droite, encodée comme le fichier final (même
encodeur, même débit). Il s'ouvre dans mpv une fois prêt — 2 à 3 minutes sur
une carte NVIDIA récente, 6 à 8 sur un iGPU Intel ; `K` à nouveau annule. La
ligne ne change pas : on choisit ensuite avec `U`.

Les colonnes **Estim. (Δ%)** et **ETA** — la durée d'encodage prévue —
reposent sur une moyenne
mobile de vitesse relevée à chaque encodage : elles s'affinent à l'usage et
sont approximatives aux premières passes.

### 2.6 Encodage — la file

**L'encodage ne bloque plus la navigation.** `F2` — depuis l'accueil, l'aperçu,
les pistes, le recalage ou l'assistant — met les fichiers dans **une file**, qui
démarre dès qu'elle a une entrée et les traite dans l'ordre. Pendant qu'elle
tourne, revenez aux fichiers (`⌫` ou `F12`), choisissez-en d'autres et `F2` :
ils s'ajoutent à la suite. `F12` bascule entre les fichiers et la file. Tant
qu'un lot existe, l'en-tête l'annonce au centre, sur tous les écrans :
« F12 Encodages en cours · 1/3 · 42 % », puis « F12 Lot terminé » ; depuis la
file, « F12 Fichiers ».

- Chaque ligne montre le fichier, le **profil** avec lequel il a été confié, la
  **durée** de la source, sa taille et la **taille de sortie estimée** (`4.2 Go → 2.1 Go (-50%)`, en vert
  si elle maigrit, en orange si elle grossit — la même estimation que
  l'accueil), l'action, puis **Décodage**, **Filtres** et **Encodage** — où la vidéo
  est décodée, où ses images sont traitées (mise à l'échelle, format), puis où
  elle est encodée : `GPU` (carte graphique) ou `CPU` (processeur), `—` quand
  elle est seulement recopiée —, et l'état. Prévues à la mise en file, elles
  donnent la chaîne réellement prise dès que le fichier démarre. Un fichier
  relancé hors de la carte (deux encodages collés) passe de `GPU GPU GPU` à
  `GPU CPU GPU`.
- À la fin d'un MP4, la ligne d'avancement affiche « Finalisation du MP4 » :
  ffmpeg réécrit le fichier pour en mettre l'index en tête. Elle dit ce qui
  est réécrit, le débit et le temps restant. Sur un partage réseau, cette
  étape peut durer plusieurs minutes ; le fichier n'est pas bloqué.
- Un fichier déjà dans la file est refusé, avec un message.
- Chaque fichier garde les réglages qu'il avait au moment de l'ajout : changer
  de profil ensuite ne le touche pas.
- Les fichiers confiés se décochent sur l'accueil.
- Un fichier en file ou en cours ne peut pas être supprimé (`Ctrl+D`).
- Quitter (`F10`) dit combien de fichiers attendent encore.

| Touche | Action |
|---|---|
| `P` | Pause / reprendre — en pause, le fichier affiche ⏸ « en pause » et la barre d'état « En pause — P pour reprendre » |
| `S` | Passer le fichier en cours, sans annuler le reste — après confirmation |
| `Ctrl+↑` / `Ctrl+↓` | Avancer / reculer d'un rang le fichier en attente sous le curseur |
| `Suppr` | Retirer de la file le fichier en attente sous le curseur |
| `X` | **Arrêter tout** — le fichier en cours et la file ; confirmation demandée |
| `E` | **Après le lot** — mettre en veille, en veille prolongée ou éteindre la machine une fois tout fini |
| `⌫` / `Esc` / `F12` | Revenir aux fichiers — **l'encodage continue** |

Une fois le lot fini, le pied de page ne garde que la navigation, et la zone du
bas fait le bilan : réussis, en échec, ignorés, puis le chemin de chaque
fichier produit. Si vous étiez dans les fichiers, une notification l'annonce ;
le bilan attend que vous l'ayez vu (`F12`), puis s'efface quand vous quittez la
vue. Un nouvel ajout démarre un nouveau lot.

**La machine ne se met plus en veille pendant un traitement** — encodage, mux,
jonction, mesure ou recalage. L'en-tête affiche alors « ☾ veille bloquée ».
L'écran peut toujours s'éteindre, et une veille demandée à la main (menu
Démarrer, capot fermé) passe quand même. Se désactive dans les options
(`Ctrl+O`).

**Après le lot** (`E`) : une fois **tous** les traitements finis, la machine
se met en veille, en veille prolongée ou s'éteint — au choix, dans les
options. Par défaut, les options disent **« Ne rien faire »** : `E` n'arme
alors rien et rappelle où choisir une action. L'en-tête l'annonce (« ☾ … · puis arrêt »). Un compte à rebours de
60 s le précède : `↵` sur « Annuler » (présélectionné) ou `Esc` l'arrête.
L'interrupteur repart décoché à chaque nouveau lot, et un lot arrêté par `X`
ne déclenche rien. Windows seulement.

### 2.7 Profils (`F5`)

`N` crée, `E` édite, `C` copie, `D` supprime, `↵` active. La copie ouvre le
formulaire avec les réglages du profil sous le curseur et un nom libre
(`<nom>_copie`) : on modifie ce qui change, `Ctrl+S` enregistre le nouveau profil. `U` ouvre les **options** (aussi `Ctrl+O` depuis l'accueil) :
bloquer la mise en veille pendant les traitements (activé par défaut), et ce
que fait la machine après un lot dont on a coché « Après le lot » (« Ne rien
faire » par défaut, mise en veille, veille prolongée ou arrêt), et la
**langue de l'interface** : chaque langue disponible y figure sous son propre
nom (« English », « Français »). Le changement prend effet au prochain
lancement. Au tout premier lancement, IRIS ENCODE prend la langue de Windows
si elle est traduite, sinon l'anglais. La section **Clés d'API** des options
(**Changer…**) ouvre les clés des services en ligne — OpenSubtitles et OMDb (fiche IMDB complète) : chaque
service a son bouton vers la page qui délivre la clé, et une clé est vérifiée
auprès du service avant d'être enregistrée. La même fenêtre s'ouvre au
lancement tant qu'une clé manque ; « Ne plus demander » l'écarte pour ce
service. La liste est exactement celle
de `profiles.toml`, dans l'ordre du fichier : vous pouvez l'éditer à la main,
l'application ne rajoute ni ne réordonne rien. Tous les profils s'effacent,
sauf le dernier de la liste. Renommer un profil se fait dans le fichier : le
champ **Identifiant** du formulaire ne se saisit qu'à la création.

**Presets et niveaux.** IRIS livre quatre presets — **Série**, **Série 4K**,
**Film 1080p**, **Film 4K** — et **Video Basic**, qui réencode la vidéo
et garde toutes les pistes audio et de sous-titres, toutes langues comprises
(case « garder toutes les pistes, audio en AAC » du formulaire). L'audio qui
n'est pas en AAC est converti en AAC, sans dépasser le débit de la source ; les
sous-titres sont recopiés tels quels. Chaque preset a trois
niveaux, basic, standard et high, qui changent les débits et la lenteur de
l'encodeur. Le niveau se choisit sur l'accueil avec `N`, pour la session :
chaque lancement repart sur **standard**. Deux autres choix valent aussi pour
la session seulement, et ne s'enregistrent jamais : `Ctrl+U` agrandit les
sources SD, `X` supprime les sources après un encodage réussi (une
confirmation le demande ; la barre du profil l'affiche alors en orange). Le
premier lancement de la v0.9.3.17 remplace les anciens profils par ces presets
et le dit : votre ancien fichier reste sous `profiles.toml.avant-presets`.

**Série** et **Série 4K** servent aussi à l'animation. Ils gardent l'audio
japonais (français, japonais, anglais), et chaque sous-titre ASS de
dialogue sort deux fois : d'abord en SRT, piste par défaut, puis en ASS
d'origine avec ses polices (case « garder l'ASS après son SRT » du formulaire).
L'écran Pistes affiche `→ SRT + ASS`. Le preset **Anime** des versions
v0.9.3.27 à v0.9.3.35, qui avait les mêmes débits, est retiré : le premier
lancement de la v0.9.3.36 l'efface de vos profils, ajoute ces deux réglages à
Série et Série 4K, et le dit ; votre ancien fichier reste sous
`profiles.toml.avant-fusion-anime`. Une version qui livre un nouveau preset
l'ajoute à vos profils **une fois**, et le dit. Si vous le supprimez, il ne
revient pas.

Éditer un preset (`E`) montre ses valeurs **au niveau de la session** et les
enregistre à ce niveau ; une valeur commune aux trois niveaux reste commune.
Une copie (`C`) part du niveau de la session et donne un profil sans niveaux.
La liste affiche ce que chaque profil appliquerait dans la session.

**Mode manuel : options de session** (`B` sur l'accueil). Le formulaire du
profil actif s'ouvre au niveau de la session : `Ctrl+S` applique les valeurs
changées pour la session seulement (un `✎` le signale dans la barre du profil,
et choisir un autre profil les abandonne), `Esc` ne change rien. Pour les
garder, saisissez un identifiant en bas du formulaire et faites `Ctrl+N` : un
nouveau profil est enregistré avec ces réglages, sans la suppression ni
l'agrandissement, et devient le profil actif.

Le formulaire règle le débit 480p, celui des sources montées en 480p.
L'agrandissement, lui, s'active avec `Ctrl+U` ; deux passes se règlent dans
`profiles.toml` (`upscale_passes = 2`). La colonne **Agrandir** de la liste
affiche `↑` (une passe) ou `↑ ×2`.

**Convertir le H.264 en HEVC** (section « Quand réencoder », désactivé par
défaut) : en 1080p et au-delà, un fichier H.264 n'est plus laissé tel quel,
mais converti en HEVC à une part de son propre débit — 85 % sous 5 Mb/s, 70 %
au-dessus, raccordés à 4 250k, jamais au-dessus de la cible du profil : un
H.264 à 4000k sort en HEVC à 3400k. Sous le **Plancher H.264** (3000k par
défaut), le fichier reste tel quel : une génération de perte de plus y laisse
des traces. Sous 1080p, le H.264 reste la sortie et rien ne change. L'aperçu
donne la raison : « H.264 4000k → HEVC 3400k (85% de la source) ». D'où
viennent ces valeurs : [Détermination du bon débit](docs/determination-debit.fr.md).

---

## 3. Cas d'usage

### 3.1 Ajouter une VF et ses sous-titres à une VO

**Avant tout, regardez ce que la cible contient déjà.** Un rip streaming
embarque souvent trente sous-titres, français compris : il n'y a alors qu'une
piste audio à greffer, et aucun recalage de sous-titre à faire. L'écran des
pistes (`T`) les liste toutes.

1. Browser : curseur sur le film, `T`.
2. `F9`, choisir le fichier qui porte la VF, puis ses pistes.
3. Sur l'écran de recalage, curseur sur la piste **audio**, `M`.
4. **Les sous-titres se recalent après l'audio, jamais avant** : c'est sa
   mesure qui leur sert de référence. Selon ce qu'elle a rendu —

   | Résultat de la mesure | Sur chaque sous-titre |
   |---|---|
   | `✓` ou `⚠` (§ 4.1, § 4.2) | **rien — le report est automatique** |
   | `✗ montage différent — N plages` (§ 4.5) | `P` — et `P` aussi sur l'audio |
   | `✗ trop peu de repères` (§ 4.3) | rien, sauf autre donneur → `C` |
   | `✗ sous-titre image` (§ 4.4) | rien, sauf autre donneur → `C` |
   | `✗ aucun alignement commun` (§ 4.5bis) | `R` — donner un point de repère |

   Une mesure réussie se **reporte d'elle-même** sur les sous-titres venus du
   même fichier : leur colonne d'origine passe à « repris de #N ». C'est
   voulu — des sous-titres livrés avec une VF sont écrits sur le timing de
   cette VF, donc leur bon décalage **est** le sien.

   Le report ne touche jamais une piste que vous avez déjà réglée, ni une
   piste venue d'un autre fichier. Pour celles-là, `C` reste là.
5. Renseigner la **langue** de chaque piste si elle manque.
6. `V` ou `K` pour contrôler.
7. `F3` pour muxer sans réencoder, ou `F2` pour réencoder aussi la vidéo.

### 3.2 Réencoder toute une arborescence selon le profil

Pour une saison entière, ou une bibliothèque rangée en sous-dossiers.

1. Placez le curseur **sur un dossier** — `R` ne fait rien sur un fichier.
2. `R`, puis confirmez. Tous les fichiers vidéo du dossier **et de ses
   sous-dossiers**, sans limite de profondeur, sont analysés avec le profil
   actif — quatre à la fois ; la barre d'état les compte (« Analyse en cours… 12 / 40 »).
3. L'aperçu s'ouvre sur le résultat. `Espace` retire une ligne, `F6` et `F7`
   changent le codec ou le débit **de cette ligne seulement**.
4. `F2` lance.

Deux choses à savoir avant de lancer :

- **Les fichiers déjà assez compressés sont écartés** de la liste. L'aperçu ne
  montre que ce qui sera réellement encodé — si un fichier manque, c'est qu'il
  n'avait rien à gagner.
- **Aucune sélection manuelle de pistes.** Les décisions viennent du profil, y
  compris le sort des langues. Vérifiez-les sur un fichier seul (`T`) avant de
  lancer un lot.

Quand la suppression des sources est activée (`X`, barre du profil en orange),
chaque source est effacée après un encodage réussi. Sur une arborescence
entière, relisez ce point deux fois.

### 3.3 Rendre lisible un 4K Dolby Vision qui bloque à la lecture

Certains lecteurs — dont les clients webOS — refusent la lecture directe d'un
Dolby Vision profil 8 et basculent en transcodage, avec des coupures de son.
Retirer le DV **améliore** la lecture, contrairement à ce qu'on croirait.

Avec un profil réglé sur `dolby_vision = hdr10` (`F5`, section **Dolby Vision**,
champ **Traitement**), une source
DV que le profil n'a aucune raison de réencoder sort en `.hdr10-iris.mkv` ou
`.hdr10-iris.mp4`, selon ce que ses pistes permettent :

- le RPU est retiré, **aucune image n'est recalculée** ;
- le HDR10+ éventuel survit, ce qu'aucun réencodage ne permet ;
- comptez deux à trois minutes pour un film de 15 Go, contre plusieurs heures.

La colonne **Décision** affiche `→ HDR10` sur ces fichiers. C'est le cas le plus
rentable de l'application : beaucoup gagné, presque rien dépensé.

### 3.4 Alléger un Dolby Vision sans le perdre

Un profil réglé sur `dolby_vision = dv` (`F5`, section **Dolby Vision**, champ
**Traitement**) garde le Dolby
Vision. Jusqu'à la v0.8.8.0 il gardait aussi le débit : la vidéo était recopiée
telle quelle, et un film de 60 Mb/s ressortait à 60 Mb/s. Désormais
l'application sort les métadonnées DV avant l'encodage et les remet après.

La colonne **Décision** distingue les deux cas :

| Ce qui s'affiche | Ce qui se passe |
|---|---|
| `→ HEVC → DV` | la vidéo est réencodée au débit du profil, le Dolby Vision est conservé |
| `→ DV (copie)` | la vidéo est recopiée — le débit du profil ne s'applique pas |

Quand vous voyez `→ DV (copie)`, l'étape 2 de l'assistant en donne la raison
sous la ligne vidéo. Trois causes possibles :

- **le profil demande un downscale** (`keep_4k` décoché sur une source 4K). Les
  métadonnées DV décrivent le cadrage image par image : redimensionner les rend
  fausses. Cochez `keep_4k` pour que le réencodage soit possible.
- **la source est en Dolby Vision profil 5 ou 8.4.** Leur couche de base n'est
  pas du HDR10 ; il n'y a rien à quoi rattacher les métadonnées. Rien à faire —
  sinon passer le profil en `hdr10` ou `sdr` si la taille prime. Un profil 5
  ainsi converti demande l'**outil libplacebo** (README, outils optionnels) :
  sans lui, le fichier est en `SKIP` plutôt que de sortir vert et violet.
  De même quand l'outil exige un pilote NVIDIA plus récent que celui
  installé : IRIS le dit au lancement (« Carte graphique », avec la version
  de pilote exigée) ; le tone mapping SDR passe alors sur le processeur et
  l'agrandissement est indisponible. Mettez le pilote à jour pour lever ce
  refus.
- **dovi_tool ou mkvmerge manquent.** Relancez le preflight.

À savoir avant de lancer un lot :

- **la sortie est toujours un `.mkv`**, même si le profil demande du MP4 — le
  MP4 ne porte pas ces métadonnées sans réécriture ;
- **comptez deux fois la taille de la vidéo encodée en espace disque
  temporaire**, à côté du fichier source. Les fichiers sont effacés à la fin,
  que l'encodage réussisse ou non ;
- **l'encodage est plus long** qu'un encodage ordinaire : trois passes sur le
  flux s'ajoutent à l'encodage lui-même.

> Le premier fichier produit mérite un contrôle sur votre téléviseur : la chaîne
> est vérifiée sur des extraits courts, pas encore sur un film entier.

### 3.5 Ne garder que certaines langues

Un rip streaming embarque couramment deux pistes audio et **quarante
sous-titres**. Le profil décide ce qui traverse.

`F5`, puis `E` sur le profil :

| Champ | Effet |
|---|---|
| **Langues** | Pistes audio conservées, par code ISO — `fre, eng` |
| **Langues sous-titres** | Idem pour les sous-titres. **Vide = toutes** |
| **Convertir l'ASS en SRT** | Les sous-titres ASS/SSA deviennent des SRT : Jellyfin ne les incruste plus. Styles et polices jointes partent ; italique, gras et position haute restent. Une piste « Signs » ou « Songs » reste en ASS. Activé dans les quatre presets livrés, désactivé ailleurs |

Les deux jeux de codes ISO sont réconciliés : écrire `fre` retient aussi les
pistes étiquetées `fra`, et de même pour `ger`/`deu`, `dut`/`nld`, `cze`/`ces`.

La première piste audio est toujours gardée, quelle que soit sa langue : c'est
la piste d'origine, et la perdre serait perdre le film.

Pour un contrôle piste par piste sur un seul fichier, `T` puis `Espace` — le
profil ne décide que du cas général.

### 3.6 Recaler un sous-titre trouvé sur internet

Un `.srt` téléchargé n'est presque jamais synchronisé sur votre fichier.

1. Sur le film, `T` puis `F9`, et choisissez le `.srt`.
2. Sur l'écran de recalage, `M` sur la ligne du sous-titre.
3. Selon ce que la mesure rend, voir § 4 — et si elle ne conclut pas du tout,
   `R` donne un point de repère (§ 4.5bis).
4. `V` pour contrôler à l'œil, `K` pour un extrait réellement muxé.
5. `F3` muxe sans réencoder — quelques minutes, image intacte.

Un sous-titre est corrigé **exactement** : il n'y a que des nombres à décaler,
rien à rééchantillonner. C'est ce qui rend ce cas beaucoup plus sûr qu'un
recalage audio.

### 3.7 Encoder une image disque (ISO)

1. Dans le navigateur, `↵` sur le `.iso` (💿) l'ouvre : un DVD se lit en place, un
   Blu-ray est monté sans lettre de lecteur (Windows seulement, quelques secondes),
   puis démonté quand on quitte IRIS ENCODE.
2. Le disque montre ses titres.
   - **Blu-ray** : le disque lui-même liste les **titres** du disque, une
     ligne par playlist (`01001.mpls`…), avec leur durée. Le plus long est le
     film ; les titres de moins de 2 minutes (menus, boucles) sont masqués —
     la limite est dans les Options (`Ctrl+O`, « Titres de Blu-ray » ;
     `0` les liste tous). Un titre fait de plusieurs clips est assemblé par
     mkvmerge avant l'encodage, dans le dossier de sortie : prévoir sa taille
     en espace libre. La sortie prend le nom du disque (le fichier `.iso`, le dossier qui
     contient `BDMV`, ou l'étiquette du lecteur), suivi du numéro de playlist
     hors du film, et garde les chapitres du disque. Un disque chiffré (AACS)
     est refusé : le déchiffrer d'abord. `BDMV\STREAM` montre toujours les
     clips bruts.
   - **DVD** : le disque lui-même liste les **titres** du disque
     (`TITLE_01.dvd`…), lus dans ses IFO, avec la même durée minimale ; le plus
     long est le film, coché d'office. Les lire demande l'**outil DVD**,
     proposé au lancement (voir README, chapitre 4). Un titre est d'abord
     extrait sans perte dans le dossier de sortie (4 à 8 Go, une minute
     environ), langues et chapitres compris, puis encodé comme un fichier ;
     l'extraction est supprimée ensuite. Même nommage qu'un Blu-ray. Un DVD
     chiffré (CSS) est refusé. Les pistes externes se greffent sur la sortie,
     pas sur le titre — de même pour un titre de Blu-ray de plusieurs clips. `VIDEO_TS` montre toujours les `.VOB` bruts.
3. Cocher le fichier, `F2`. La sortie s'écrit à côté du `.iso`. Si ce dossier est
   en lecture seule, IRIS demande un
   **dossier de sortie**. `↵` sur la première ligne retient celui proposé
   (réglé dans les Options, `Ctrl+O` ; le dossier Vidéos par défaut) ;
   les autres lignes naviguent vers un autre.

Une image montée soi-même (clic droit → **Monter**) s'ouvre depuis la liste des
volumes (`Ctrl+Home`), comme un disque. Son lecteur est en lecture seule : IRIS
demande le dossier de sortie, et c'est à vous de l'éjecter. C'est aussi la voie du
rare DVD gravé sans répertoire ISO 9660, qu'IRIS refuse d'ouvrir directement. Le mode
récursif ignore les `.iso`.

Un dossier de disque copié sur un disque dur (`Film (2020)\BDMV\…` ou
`Film (2020)\VIDEO_TS\…`) se traite pareil : ouvrir le dossier qui contient
`BDMV` ou `VIDEO_TS`. La sortie s'écrit à côté
de lui, jamais dedans. Le mode récursif ne retient que le film de chaque
disque.

Les langues des pistes d'un `.m2ts` sont lues sur le disque par mkvmerge (outil
optionnel : sans lui, elles restent inconnues — et une piste de langue inconnue
est gardée). Une TrueHD et son cœur AC-3 donnent une seule piste en sortie.

Un DVD, comme un enregistrement TNT en 1080i, est souvent **entrelacé** : quand
la source le déclare, l'encodage le désentrelace (bwdif), à la même cadence. La
décision le dit : en toutes lettres dans l'assistant, par « désentr. » (ou
« IVTC » pour un télécinéma) dans la colonne Résolution de l'aperçu `F1`. Une source HD qui se
dit progressive n'est pas touchée — certains enregistrements TNT se trompent
sur une partie de leurs images (pubs, bandes-annonces), qui gardent alors leurs
peignes.

Une source SD (DVD, AVI, jusqu'à 576 lignes) est examinée sur l'image même
pendant l'analyse, quoi qu'elle déclare : une seconde environ sans peignes,
une dizaine avec. Un **film télécinéma** — un film passé en vidéo NTSC en
répétant des demi-images — retrouve ses images entières (**télécinéma
inverse**) : plus net qu'un désentrelacement, qui devine une ligne sur deux.
La décision le dit : « télécinéma inverse ». La cadence reste celle de la
source ; seul un pulldown 3:2 régulier sur tout le fichier est ramené à
23,976 i/s. Un film muet transféré à sa vitesse de projection (The Kid : 20 à
22,5 images par seconde) garde ses 29,97 i/s, doublons compris.

### 3.8 Encoder une vidéo YouTube

Demande les outils YouTube, proposés au lancement (voir README, chapitre 4).

1. Sur l'accueil, `U`. La première fois, choisissez le dossier des
   téléchargements (`↵` sur la première ligne) ; les Options (`Ctrl+O`)
   le changent ensuite.
2. Collez l'adresse de la vidéo (`Ctrl+V`), puis `↵`. IRIS lit la page.
3. Choisissez la **résolution** parmi celles que propose la vidéo (2160p,
   1440p, 1080p ; une vidéo ancienne ne propose que sa meilleure), et les
   **sous-titres** : ceux déposés avec la vidéo, et celui que YouTube a
   généré depuis la parole, marqué « généré automatiquement » — souvent
   approximatif, donc jamais coché d'office. Puis **Télécharger**. `Échap`
   arrête un téléchargement et retire ses morceaux.
4. La vidéo s'ouvre dans son dossier, **cochée** : `F2` l'encode avec le
   profil actif, comme n'importe quel fichier. Le fichier est un `.mkv` au
   nom de la vidéo, avec l'audio AAC et les sous-titres choisis en SRT.

YouTube ne sert la 1440p et la 2160p qu'en VP9 ou AV1, que le téléviseur ne
lit pas forcément : l'encodage la passe dans le codec du profil. Une vidéo
privée, ou qui demande un compte (contrôle de l'âge), ne se télécharge pas.

**Un passage seulement.** Lancez la vidéo au début voulu et copiez l'adresse
avec son temps (« Partager », puis « Démarrer à ») : c'est l'adresse de
l'étape 2. Faites de même pour la fin, dans le champ **Fin**, ou tapez-y le
temps (`1:43`). IRIS affiche le passage, `1:33 → 1:43`, et ne télécharge que
lui. Sans temps dans la première adresse, le passage part du début ; sans fin,
la vidéo est prise entière. L'image n'est pas réencodée : elle peut commencer
quelques secondes plus tôt, avec son son, et les sous-titres sont recalés. Le
passage est dans le nom du fichier : `[1m33s-1m43s]`.

**Plusieurs vidéos d'une chaîne.** Collez à l'étape 2 l'adresse d'une chaîne
(`https://www.youtube.com/@nom`) : IRIS liste ses 100 vidéos les plus
récentes (`+` : les 100 suivantes), avec leur durée et leur date — « ≈ »
tant qu'elle n'est qu'approchée. La colonne **Résolution** se remplit
pendant que vous cochez (`␣`) : IRIS lit la page de chaque vidéo, celles
cochées d'abord. Choisissez ensuite la **résolution maximale** (chaque vidéo
prend la meilleure qui ne la dépasse pas) et les **sous-titres**, proposés
d'après les vidéos cochées, puis **Télécharger**. Les vidéos se téléchargent
l'une après l'autre ; celle qui échoue est signalée à la fin, sans arrêter
les autres. Toutes arrivent cochées dans leur dossier. Seules les vidéos
publiques sont listées.

---

## 4. Les cas rencontrés

### 4.0 « Source abîmée vers 00:01:14… »

Une partie du fichier source ne se lit pas : le plus souvent, un téléchargement
jamais terminé. Les temps sont approchés. Un lecteur comme mpv saute ces passages
sans s'arrêter, si bien que le fichier peut sembler sain : ouvrez-le quelques
secondes avant le temps indiqué et regardez le compteur sauter. Rien ne peut
recréer les données manquantes ; il faut récupérer le fichier à nouveau.

Si l'encodage aboutit quand même, il manque les mêmes passages à la sortie : le
bilan du lot le dit, et la source est gardée même si sa suppression était demandée.
Détecté sur les fichiers `.mkv` seulement.

### 4.1 « ✓ +2450 ms (confiance excellente) »

Le cas nominal. Le décalage est posé. Un contrôle `V` reste une bonne habitude
mais n'est pas indispensable.

La confiance se lit en mots — **aucune**, **faible**, **moyenne**,
**excellente** — et non en nombres : le seuil d'acceptation varie avec le
nombre de répliques mesurées, si bien qu'un même chiffre n'a pas le même sens
d'une mesure à l'autre. « Moyenne » ou « excellente » signifie que la mesure a
été retenue ; « faible » ou « aucune », qu'elle a été refusée.

Une mesure réussie sur l'audio se reporte sur les sous-titres du même fichier
(§ 2.4). Un sous-titre venu d'un autre fichier garde son propre décalage :
curseur dessus, `C`, puis choisir la piste audio (§ 3.1, étape 4).

### 4.2 « ⚠ … — à vérifier »

La corrélation est moyenne et les tiers n'ont pas tranché. La valeur est
appliquée mais **contrôlez avant de muxer** : `V` pour l'oreille, `K` pour un
extrait réellement muxé.

### 4.2bis « ⚠ … → durées écartées de N % »

La mesure a trouvé un décalage cohérent, mais les deux fichiers ne durent pas
la même chose à plus de **6 %** près. C'est beaucoup : deux copies d'un même
film ne diffèrent que par leurs génériques.

Le décalage trouvé peut être juste — un donneur amputé de son générique de fin
reste alignable sur toute sa longueur. Il peut aussi signaler que vous avez
pris **le mauvais fichier**, ou une autre version du film. `K` tranche en
quelques minutes : un extrait muxé en fin de film montre immédiatement si
l'alignement tient jusqu'au bout.

> Cet avertissement existait depuis longtemps mais **n'était affiché nulle
> part** avant la v0.8.5.1 : il était rangé avec les messages d'échec, que
> l'application ne lit que sur une mesure refusée. Un donneur d'un autre
> montage passait donc en silence.

### 4.3 « ✗ trop peu de repères »

Le sous-titre est trop court pour être mesuré — typiquement une piste de
**forcés**, qui ne contient que quelques répliques. Ce n'est pas une erreur.
Utilisez `C` pour reprendre le décalage de la piste audio.

### 4.4 « ✗ sous-titre image (PGS, VobSub) »

Ces sous-titres sont des images, sans texte à corréler. Aucune mesure n'est
possible ; réglez le décalage à la main ou par `C`.

Tout autre échec de lecture d'un sous-titre pris dans un conteneur s'affiche
« extraction du sous-titre impossible », suivi de la raison donnée par ffmpeg
(fichier illisible ou déconnecté, par exemple). L'extraction lit le donneur en
entier : sur un gros fichier en réseau, comptez quelques minutes — la barre de
progression montre où elle en est.

### 4.5 « ✗ montage différent — N plages »

Les deux fichiers portent le même contenu dans deux montages différents —
typiquement un rip broadcast, dont les coupures publicitaires décalent tout ce
qui suit, face à un rip streaming.

**Procédure :**

1. `G` pour voir les plages. Des paliers réguliers (par exemple cinq fois
   +2 000 ms) confirment le diagnostic ; des valeurs erratiques signifient
   plutôt que les fichiers n'ont rien à voir.
2. Curseur sur la piste **audio**, `P`. Le recalage prend quelques minutes —
   décodage puis réencodage, avec barre de progression.
3. Curseur sur chaque **sous-titre**, `P`. Instantané pour un fichier de
   sous-titres ; un sous-titre pris dans un conteneur est d'abord extrait, ce qui
   lit tout le donneur (barre de progression).
4. `V` ou `K` pour contrôler, puis `F2` ou `F3`.

Les plages restent rattachées à la piste mesurée : une seule détection, sur
l'audio, sert aux pistes **du même fichier donneur**, même après une mesure sur
un sous-titre. `P` refuse les plages d'un autre fichier — elles décrivent un
autre montage — et ne refait pas une piste déjà recalée sur ses plages. C'est le chemin le plus
sûr — le signal d'une piste audio est dense, celui d'un sous-titre est creux.
L'application sait tout de même retrouver des plages sur un sous-titre seul,
mais elle y arrive moins souvent ; si elle n'y parvient pas, `R` (§ 4.5bis).

Si le compte rendu signale « aucun silence trouvé » sur une frontière,
l'insertion a été posée sur la position estimée. Rien n'est perdu, mais cette
zone mérite une écoute.

Si le compte rendu signale « point d'insertion en retrait sur le précédent,
repoussé de N s », deux frontières étaient trop proches pour que le silence de
chacune tienne : la seconde a été décalée juste après la première. La durée
insérée est intacte, seul son emplacement bouge — écoutez cette jonction.

> **Sur une piste audio produite par `P` avant la v0.8.4.5** : deux points
> d'insertion pouvaient se croiser, et le passage compris entre eux se
> retrouvait alors **deux fois** dans la piste. Le fichier passait tous les
> contrôles. Si vous entendez une réplique répétée sur une greffe ancienne,
> c'est cela : relancez `P` avec cette version.

> **Le recalage se figeait parfois** avant la v0.8.4.4 — barre d'avancement
> bloquée, sans message, sans autre issue que de quitter l'application. C'était
> ffmpeg suspendu sur un tube d'erreur plein. Corrigé.

### 4.5bis Rien n'y fait — le point de repère (`R`)

Certains sous-titres ne se mesurent pas, quel que soit le réglage. Le cas
typique : un `.srt` communautaire dont **l'adaptation du texte diffère de celle
du doublage**. Les répliques sont découpées et condensées autrement, donc leur
rythme ne décalque pas celui de la parole — mesuré sur un cas réel, la
corrélation y plafonne à moins de la moitié du seuil *même parfaitement
alignée*.

La corrélation reste pourtant utilisable si on lui dit **où** chercher.

1. `R` **propose une réplique** et l'instant où elle est écrite. `↓` et `↑` en
   proposent une autre, si celle-ci ne se retrouve pas.
2. Écoutez le film à cet endroit, et donnez l'instant où vous l'entendez
   réellement. Formats acceptés : `13:22`, `1:13:22`, `13:22.5`, `802`.
3. La recherche se centre sur l'écart entre les deux. Elle retrouve alors le
   décalage, et les plages s'il y a plusieurs coupures.

Si l'analyse trouve un décalage **très différent** de celui que vous avez
donné, elle le dit et n'applique rien : c'est le signe que l'un des deux
instants est faux. Revérifiez-les plutôt que d'insister.

### 4.6 « demande un facteur d'étirement »

Une source PAL accélérée (25 vs 23,976 images/s) dérive au lieu d'être
simplement décalée. mkvmerge sait l'étirer, ffmpeg non : la greffe passe
automatiquement par un mux préalable juste avant l'encodage. Rien à faire, sauf
si mkvmerge est absent — dans ce cas, relancez le preflight pour l'installer.

Un étirement ne se prévisualise pas dans mpv (`audio-delay` ne fait qu'un
décalage constant) : utilisez `K`, qui produit deux fenêtres, début et fin, la
dérive s'accumulant.

> **Vérifiez les fichiers produits par ce chemin avant la v0.8.4.3.** La piste
> greffée était bien muxée dans l'intermédiaire, puis **perdue** au moment du
> réencodage : l'application annonçait un succès et rendait un fichier sans la
> VF qu'on venait de recaler. Rien ne le signalait. Si un fichier étiré vous
> semble amputé, il l'est — refaites la greffe.

### 4.7 Le fichier produit ne se lit pas sur le téléviseur

Corrigé en v0.8.1.0 : un décalage négatif déplaçait toute la vidéo hors de
zéro, ce que les décodeurs matériels refusent parfois alors que mpv et VLC le
normalisent en silence. Si le problème persiste sur un fichier plus ancien,
réencodez-le avec cette version.

### 4.8 La suppression échoue sous Windows

`Ctrl+D` sur un fichier encore ouvert dans mpv échoue : Windows le tient
verrouillé. Fermez le lecteur et recommencez.

### 4.9 « → HDR10 » sur un fichier qui n'a rien à réencoder

La décision **`→ HDR10`**, en vert, n'est pas un encodage : c'est un retrait du
Dolby Vision. Elle apparaît quand le fichier est en DV **profil 8.1** (ou 7),
que le profil actif demande `dolby_vision = "hdr10"`, et qu'il n'y a par
ailleurs rien à réencoder — débit sous le seuil, résolution dans les clous.

En 8.1, la couche de base *est* déjà du HDR10 : il suffit d'en retirer les
métadonnées Dolby Vision. L'image ressort **identique au bit près**, le HDR10+
éventuel est conservé, et un film 4K de 5,7 Go y passe en un peu plus de deux
minutes — contre plusieurs heures pour un réencodage, qui abîmerait l'image et
perdrait le HDR10+. La sortie est un `<nom>.hdr10-iris.mkv` ou `.mp4` portant
les pistes retenues de la source ; un profil 7 sort toujours en MKV.

> **MP4 produits avant la v0.8.8.15 : à refaire.** Leur vidéo avait perdu ses
> horodatages. Sur téléviseur, la lecture démarrait sur le son seul, sans
> image, puis plantait. Relancez le retrait depuis la source ; les `.mkv` ne
> sont pas concernés.

Pour réencoder quand même, `F6` sur la ligne force le codec : la décision
repart du débit source.

Rien ne s'affiche si `dovi_tool` ou mkvmerge manque — le fichier reste en
`← SKIP` plutôt que de promettre une opération impossible.

### 4.9bis « → remux » : la vidéo est bonne, une piste ne l'est pas

La décision **`→ remux`**, en vert, vise un fichier dont la vidéo n'a rien à
réencoder (débit, définition et codec dans les clous) mais qui ferait
transcoder la chaîne de lecture à cause d'une piste :

- une piste audio **retenue** que le profil convertit — DTS, DTS-HD, TrueHD,
  FLAC, PCM, Opus… (tout ce qui n'est ni AAC, ni AC3, ni E-AC3) ;
- un sous-titre **PGS doublé** par un SRT de même langue et de même nature ;
- un sous-titre **PGS** ou **de DVD (VobSub)** français ou anglais que l'OCR
  convertit en SRT (voir ci-dessous).

L'image est recopiée telle quelle, au bit près ; les pistes audio suivent la
règle du profil (débits, `audio_hd_codec`), les sous-titres ses règles de
langue. La sortie est un `<nom>.remux-iris.mkv` ou `.mp4`, dont le nom dit le
nouveau format audio (`DTS` devient `AC3`). Compter le temps d'une copie du
fichier, plus la conversion audio.

Ce qui **ne déclenche pas** de remux : une piste écartée par la langue (le
lecteur ne la choisit pas — elle part quand même si le remux a lieu), et un
PGS **seul** de sa langue que l'OCR ne convertit pas (autre langue, ou outil
d'OCR absent) : on ne le retire pas sans perdre le sous-titre.

**PGS et sous-titres de DVD convertis en texte (OCR).** Quand l'outil d'OCR
est installé (proposé au lancement, environ 45 Mo dans `bin\seconv\`),
chaque sous-titre PGS ou VobSub français ou anglais que la sortie garde, forcé ou complet, devient un SRT,
réencodé ou remuxé. Le SRT **remplace** le PGS et garde sa langue, son nom et
ses drapeaux. L'écran des pistes et l'assistant l'annoncent par « → SRT
(OCR) », l'aperçu par « OCR N » dans la colonne du conteneur. Comptez de 5 à
40 secondes par film. Le texte est juste à 99,6 % environ : quelques fautes
subsistent, surtout sur les panneaux écrits en capitales. Si l'OCR échoue sur
une piste, elle garde son PGS, le fichier sort quand même (en MKV), et le
bilan du lot le signale par « ⚠ ». Les sous-titres image d'autres langues,
ceux de la TNT (DVB) et les titres de disque restent tels quels.

`L` → « Remux : audio / sous-titres à convertir » ne montre que ces fichiers.
Coché, un remux part en remux ; pour réencoder la vidéo aussi, `F6` dans
l'aperçu force le codec. Écarter la piste fautive dans l'écran des pistes
ramène le fichier en `← SKIP`.

### 4.9ter « 720x480 ⚠ » : la proportion de l'image n'est pas déclarée

Un DVD converti en AVI (ou autre) **sans redimensionnement** garde sa
définition de DVD — 720×480 ou 720×576, parfois 704 de large — mais perd
l'information qui disait comment étirer l'image. Elle s'affiche alors
déformée : un film 4:3 apparaît trop large, un film 16:9 trop étroit.

À l'analyse, IRIS repère ces fichiers et estime la proportion la plus
probable :

- **format d'origine du film** : cherché sur Wikidata d'après le titre et
  l'année du nom de fichier, puis confronté à l'image utile (sans année dans
  le nom, pas de recherche) ;
- **bandes noires** : quand elles ne laissent qu'une proportion plausible
  (bandes sur les côtés d'un film 4:3 cadré en 16:9, ou film large en boîte
  aux lettres dans un cadre 4:3) ;
- sinon, **4:3 par défaut** : une image pleine, sans bandes, ne départage pas
  4:3 et 16:9.

L'analyse d'un tel fichier prend quelques secondes de plus ; sans réseau,
seules les bandes noires comptent. L'encodage applique la proportion estimée,
et un fichier qui serait resté tel quel est remuxé pour la recevoir.

Tant que la proportion n'est qu'estimée, l'accueil l'annonce par **« ⚠ »**
dans la colonne **Résol.** Pour la fixer : `T` (écran des pistes) ou `↵` en
mode assistant (étape **Décision**), puis **`P` Proportion**. La fenêtre dit
l'estimation et ce qui la fonde, puis le rendu de chaque choix — **4:3**,
**16:9**, ou **laisser tel quel** (pixels carrés) — avec sa définition de
sortie et la forme de l'image utile. **`V` Comparer** ouvre dans la visionneuse
de Windows la même image du film en 4:3 (à gauche) et en 16:9 (à droite) : un
rond, un visage ou une roue disent laquelle est juste ; la fenêtre reste
ouverte pour choisir. Le choix est gardé d'une analyse du
dossier à l'autre, et le « ⚠ » disparaît. Changer la proportion refait la
décision vidéo (le cadre de sortie en dépend) : un codec choisi avant est à
rechoisir.

### 4.10 La colonne « Débit » ne dit pas la même chose que mon explorateur

La colonne affiche le **débit vidéo seul**, tandis qu'un explorateur de
fichiers ou MediaInfo montre le débit du conteneur — audio et sous-titres
compris. Sur un film porteur d'une piste TrueHD, l'écart dépasse 40 %.

C'est voulu : le seuil que tu fixes dans un profil est un débit vidéo, et
c'est un débit vidéo que reçoit l'encodeur. Comparer un total à un seuil vidéo
enverrait au réencodage des fichiers dont l'image tient largement en dessous.

Pour retrouver le débit total, additionne les pistes : l'écran Pistes (`↵`)
donne le détail de chacune.

### 4.11 Une piste TrueHD ou DTS sort trop dégradée

Par défaut, une piste transcodée suit le forfait du profil : 448 kbps en AC3
pour du 5.1. C'est correct pour une source déjà compressée, généreux pour rien
sur un TrueHD à 3,5 Mbps.

Le champ **Traitement** de la section **Audio sans perte** du formulaire de
profil (`F5`, puis éditer) change la règle pour ces pistes :

- **`→ forfait 5.1 / 7.1 ci-dessous`** — le forfait s'applique, comportement
  d'origine.
- **`→ AC3 au débit de la source`** — plafonné à **640 kbps** : c'est le
  maximum de l'AC3, l'encodeur ramène tout le reste sans le dire.
- **`→ E-AC3 au débit de la source`** — plafonné à **1 024 kbps**. Un DTS à
  768 kbps garde ses 768 kbps ; un TrueHD à 3 501 kbps ou un DTS à 1 509 kbps
  ressort à 1 024 kbps. L'encodeur irait jusqu'à 6 144 kbps, mais au-delà de
  1 024 kbps un E-AC3 5.1 ne gagne rien à l'écoute et pèse trois fois plus.
- **`copier telles quelles`** — la piste reste sans perte
  (`preserve_hd_audio`), ce qui impose le MKV. Vaut aussi pour les pistes FLAC
  et PCM (un concert, par exemple) ; sans cela, elles suivent le forfait.

L'E-AC3 est le bon choix pour un téléviseur récent : il est décodé nativement
et transporté en eARC vers une barre de son. L'AC3 reste le repli universel.

Avec **`→ E-AC3 au débit de la source`**, le forfait 5.1 / 7.1 sort lui aussi
en E-AC3 : il sert aux pistes multicanal que la règle au débit de la source ne
prend pas — FLAC, PCM, Opus, ou TrueHD / DTS dont le débit est illisible. En
AC3, un forfait 7.1 au-dessus de 640 kbps était ramené à 640 sans le dire.

Une limite à connaître : les encodeurs AC3 et E-AC3 ne dépassent pas le 5.1,
une source 7.1 est donc repliée — la décision l'affiche (« → eac3 5.1 »).

Le titre de la piste est corrigé au passage : « ENG VO : TrueHD 5.1 » devient
« ENG VO : E-AC3 5.1 », et la mention Atmos disparaît puisqu'elle ne survit pas
à la conversion. Un titre qui ne parle pas du format (« English ») est laissé
tel quel.

**Un navigateur ne lit pas l'E-AC3.** Sous Chrome, le client web de Jellyfin
le transcode à chaque lecture. La case **ajouter une piste AAC stéréo, lue en
premier** du formulaire de profil (`audio_aac_fallback`, cochée dans les
profils livrés) double chaque piste gardée qui n'est pas en AAC d'une piste
AAC stéréo, écrite juste avant elle et marquée par défaut : AAC fre, E-AC3
fre, AAC eng, E-AC3 eng. Un téléviseur qui lit l'E-AC3 démarre lui aussi sur
l'AAC ; choisir la piste E-AC3 dans le menu audio du lecteur rend le 5.1 et
l'Atmos. Un fichier dont la vidéo convient mais sans piste AAC passe en
**remux** ; une langue qui a déjà une piste AAC n'en reçoit pas d'autre.


### 4.12 « libx265 indisponible ici » sur un profil 4K

Le mode HDR10 **quality** (`hdr10_quality = "quality"`, champ **Mode HDR10**
du formulaire de profil) encode sur **processeur**, avec libx265 : c'est ce qui
lui permet d'injecter les métadonnées HDR10 statiques qu'attendent certains
téléviseurs, et qu'aucun encodeur de carte graphique n'expose.

Avant la v0.8.4.3, l'application ne vérifiait au lancement que les trois
encodeurs de la carte, et tenait pour indisponible tout ce qu'elle n'avait pas
essayé. Sur une machine équipée d'une carte graphique — donc sur presque
toutes — le profil était refusé avant même de commencer, au nom d'une mesure
qui n'avait pas eu lieu. Il fonctionne désormais.

Si le message persiste, c'est que votre ffmpeg est réellement construit sans
libx265 : `ffmpeg -encoders | findstr x265` le confirme. Passez alors le
profil en mode **compat**, qui passe par la carte.

### 4.13 « NVENC refusé : ce ffmpeg exige le pilote NVIDIA … »

Au lancement, une alerte « Carte graphique » annonce que HEVC, H264 et AV1 par
la carte sont tous indisponibles. Chaque ffmpeg est compilé pour une version de
l'interface NVENC, qui exige un pilote minimal : un ffmpeg plus récent que le
pilote refuse toute la carte. Le numéro de ffmpeg ne suffit pas à le prévoir
(8.1.2 de gyan.dev exige le pilote 610, 8.1.3 de BtbN se contente du 597).

Deux sorties : mettre à jour le pilote NVIDIA à la version indiquée, ou
installer un ffmpeg plus ancien. L'application prend le ffmpeg du `PATH` avant
celui de `bin/`. Pour tester un ffmpeg :

```
ffmpeg -v error -f lavfi -i testsrc2=d=1 -c:v hevc_nvenc -f null -
```

Aucune sortie : il fonctionne.

### 4.14 Un outil optionnel manque

`dovi_tool`, `mkvmerge`, `mpv` et les outils YouTube sont optionnels : leur absence désactive une
fonction sans bloquer le lancement. Le preflight propose de les installer à
chaque démarrage ; répondez `o`, ou placez les binaires dans `bin/`.

### 4.15 Un fichier échoue : où lire la cause complète ?

La colonne « État » ne montre que le début de la cause (« sous-titres :
préparation échouée »). En fin de lot, le bilan en bas de l'écran d'encodage
donne la cause complète de chaque fichier en échec (les trois premiers), et
toutes sont écrites dans `%USERPROFILE%\.iris_encode\iris_encode.log`, qui
les garde après la fermeture de l'écran.

Un sous-titre WebVTT muxé par mkvmerge (code `S_TEXT/WEBVTT`) n'est pas lu
par ffmpeg : jusqu'à la 0.9.1.9, un tel fichier échouait sur « sous-titres :
préparation échouée ». IRIS reconstruit désormais la piste en SRT depuis ses
répliques, en MP4 comme en MKV.

---

## 5. Conventions communes à tous les écrans

- `⌫` ou `Esc` reviennent en arrière, partout.
- `Ctrl+Début` (`Ctrl+Home`), annoncé « Volumes » dans le pied de page,
  **ramène à la liste des volumes** — la racine — depuis
  n'importe quel écran : aperçu, encodage, mux, assistant, profils, pistes,
  recalage, et l'accueil lui-même. C'est ce qui permet d'enchaîner plusieurs
  fichiers sans remonter la pile un écran à la fois. La sélection est vidée. Depuis les **pistes** et le **recalage**, une confirmation est demandée :
  ces deux écrans portent un travail que le retour ne conserve pas — une
  sélection, une greffe, une mesure. Depuis l'**encodage** en cours aussi :
  confirmer arrête le lot entier et efface la sortie partielle. `Début` seule garde son rôle, aller à la
  première ligne de la table.
- `F10` quitte, depuis tous les écrans ; l'en-tête l'annonce en haut à
  droite. La confirmation dit ce qui tourne — encodage, mux, jonction,
  mesure — et ce que quitter lui fait, ou « Aucun traitement en cours ». Un encodage, un mux ou une jonction est
  arrêté et sa sortie partielle effacée.
- Pendant un encodage, un mux ou une jonction, la sortie s'appelle `<nom>.iris_encours.mp4` (ou
  `.mkv`). Elle prend son nom définitif une fois finie et contrôlée, et la
  source n'est supprimée qu'ensuite, si le profil le demande. Un fichier qui
  porte encore ce nom alors que rien ne tourne a été coupé — session fermée,
  panne de courant : relancez l'opération, il est remplacé, ou supprimez-le.
- `Début` `Fin` `Page ↑` `Page ↓` naviguent dans les tables, et `Tab` `⇧Tab`
  `<` `>` choisissent et redimensionnent les colonnes là où elles le sont
  (accueil, pistes, aperçu ; la barre d'état nomme la colonne active). Ces
  conventions ne sont plus répétées dans le pied de page : le guide des
  touches (`H`) les décrit.
- Le pied de page range les raccourcis par rôle, du haut vers le bas :
  **propres à l'écran**, puis **globaux** (retour, volumes), puis les
  **touches de fonction** (`F1`, `F2`…), toujours en dernier. Chaque
  bande s'enroule sur autant de lignes que la largeur l'impose ; aucun
  raccourci n'est masqué, même sur un écran étroit.
- Les largeurs de colonnes sont mémorisées dans `config.toml`, **sauf sur
  l'écran d'accueil** : celui-ci repart des valeurs par défaut à chaque
  lancement, pour offrir la même disposition d'une session à l'autre. Le
  redimensionnement y reste actif pendant la session.
- Les erreurs de scan sont journalisées dans
  `~/.iris_encode/iris_encode.log`.
- **Le lancement interroge le réseau une fois par jour** pour comparer vos
  outils aux dernières versions publiées. Pour le couper, mettez
  `check_on_startup = false` sous `[updates]` dans `config.toml` — et non sous
  `[ffmpeg]`, qui n'est pas la bonne section. Le réglage n'a d'effet que depuis
  la **v0.8.5.2** : il était jusque-là lu au mauvais endroit, donc sans jamais
  rien changer. Hors ligne, le lancement se poursuit sans attendre.

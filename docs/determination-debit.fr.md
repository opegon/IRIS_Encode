# Détermination du bon débit

*[English version](determination-debit.md)*

IRIS ne réencode pas un fichier pour le plaisir : il le réencode quand le débit
de sa vidéo dépasse ce que demande le profil, quand sa résolution ou son codec
ne conviennent pas. Il faut alors choisir un **débit cible**. Ce document
explique d'où viennent ces débits : les paliers des profils, et les règles qui
les adaptent quand la source est une 4K à ramener en 1080p, une SD à agrandir,
ou un H.264 à convertir en HEVC.

Toutes les valeurs ci-dessous ont été **mesurées** (novembre 2026 ; décembre
pour le profil Anime), puis
retenues par l'utilisateur. Les règles (4K ramenée en 1080p, agrandissement
des SD, conversion H.264) sont appliquées depuis la version 0.9.3.16 ; les
paliers entrent dans les profils livrés avec la version qui les applique —
jusque-là, les valeurs de `data/profiles.default.toml` font foi.

## Sommaire

1. [Méthode](#1-méthode)
2. [Paliers 1080p](#2-paliers-1080p)
3. [Paliers 4K](#3-paliers-4k)
4. [Paliers 720p](#4-paliers-720p)
5. [Paliers du profil Anime](#5-paliers-du-profil-anime)
6. [4K ramenée en 1080p](#6-4k-ramenée-en-1080p)
7. [Agrandissement d'une SD ou d'une 720p](#7-agrandissement-dune-sd-ou-dune-720p)
8. [Conversion H.264 → HEVC](#8-conversion-h264--hevc)
9. [Récapitulatif](#9-récapitulatif)
10. [Limites](#10-limites)

## 1. Méthode

**Encodage** : celui d'IRIS, `hevc_nvenc -preset medium -profile:v main10`,
débit variable plafonné (maxrate 1,5 × cible), sur une carte NVIDIA RTX. Pour
chaque source, des **extraits de 60 s** choisis d'après la carte de débit du
film : la scène la plus lourde, une scène médiane, une scène sombre, hors
génériques.

**Référence** : ce qu'on ne peut pas faire mieux que la source. Pour un palier,
la source elle-même ; pour une réduction, la 4K réduite en 1080p sans perte ;
pour un agrandissement, l'image agrandie sans perte ; pour une conversion
H.264, le H.264 décodé.

**Mesure** : VMAF (modèle `vmaf_v0.6.1`, `vmaf_4k_v0.6.1` en 4K), en moyenne
et sur le **1 % des pires images**. La moyenne dit si le film tient ; le
1er centile dit où la bouillie apparaît. Une courbe plus basse signale une
source plus difficile, pas un encodage moins bon : les sources se comparent
par la forme de leur courbe, pas en valeur absolue.

**Contrôle à l'œil** : le VMAF ne suffit pas. Il sous-estime la dégradation en
HDR (signal PQ) et ne voit pas toujours l'aquarelle. Chaque décision a donc été
**vérifiée sur planches** : la pire image de l'extrait, agrandie ×2, comparée à
la référence, avec une version « ombres relevées » pour voir ce que cache le
noir. Les planches ne sont pas publiées : ce sont des images de films.

**Lecture conservatrice** : en cas de doute, on garde le débit le plus haut. Le
but est un fichier plus petit **sans perte de qualité ressentie**, pas le plus
petit fichier possible.

Les sources sont désignées par leur type (WEB-DL, master, DVDRip…), jamais par
leur titre.

## 2. Paliers 1080p

![Paliers 1080p](img/paliers_1080_fr.svg)

Trois familles de sources : vidéo WEB HDR10 (issue d'un Dolby Vision profil 5,
4 extraits), vidéo WEB SDR en H.264 (6 extraits de 2 films), master SDR sans
compression (4 extraits de 2 films).

- **Coude vers 1 500–2 000k** pour les sources WEB, HDR et SDR : au-delà,
  doubler le débit rapporte moins de 2 points de VMAF moyen, et moins de 1
  point en HDR passé 3 000k.
- Le master sans compression ne passe sous 2 points qu'entre 3 500 et 5 000k :
  son détail fin, intact, réclame du débit. Une source WEB, déjà compressée et
  cas le plus courant, sature bien plus tôt.
- 1 500k est le plancher mesuré : défauts ponctuels en SDR sur les planches.
  Écarté.

| Profil | Palier 1080p | Pourquoi |
|---|---|---|
| basic | **2 000k** | à la sortie du coude, sans défaut visible sur les planches |
| standard | **3 500k** | marge sur les pires images des sources WEB |
| high | **5 000k** | sources détaillées (master, grain) |

## 3. Paliers 4K

![Paliers 4K](img/paliers_4k_fr.svg)

Vidéo WEB HDR10 (4 extraits) et master SDR sans compression (2 extraits).

- **Cassure nette sous 2 500–3 000k** : de 1 500 à 2 000k, les pires images
  HDR gagnent 9 points ; de 3 000 à 5 000k, plus que 2,4.
- Au-dessus de 3 000k, la courbe HDR n'a **pas de coude** : chaque doublement
  rapporte encore 1,2 à 2,2 points jusqu'à 20 000k. Le 8 000k standard est un
  choix de marge sur les pires images, pas un point d'inflexion.
- NVENC dépasse la cible en 4K, surtout aux bas débits (jusqu'à +15 % à
  4 000k).

| Profil | Palier 4K | Pourquoi |
|---|---|---|
| basic | **4 000k** | sans défaut visible sur les planches ; 3 000k, plancher mesuré, écarté |
| standard | **8 000k** | plus bas débit dont les pires images restent à moins de 6 points de celles à 20 000k (≈ l'écart visible en 1080p) |
| high | **12 000k** | sources difficiles : +5 points sur les pires images d'une scène sombre en master SDR |

## 4. Paliers 720p

![Paliers 720p](img/paliers_720_fr.svg)

Sous 1080p, IRIS sort une vidéo SDR en **H.264** (`h264_nvenc`, profil high),
pas en HEVC : ces paliers ne se déduisent donc pas des paliers 1080p. La
tranche 720p sert aux vraies 720p et aux SD gardées dans leur définition. Le
VMAF est calculé sur les images agrandies en 1080 lignes, comme sur un écran
1080p. Trois familles : 720p propres (6 extraits WEB réduits d'une 1080p),
vraies 720p (HDTV, BDrip noir et blanc), SD (DVDRip 720×400, 544×448).

- **Coude entre 2 000 et 3 000k** : au-delà, chaque palier ne rapporte plus
  que 0,6 point de VMAF moyen.
- À 1 500k, une herbe en mouvement tourne en plaques sur les planches ; à
  2 000k, elle est lissée sans blocs. Les vraies 720p tiennent mieux que les
  720p propres, plus détaillées.
- À 3 000k, les vraies 720p et les SD sont au plateau (≈ 97,4 de moyenne,
  ≈ 95 sur les pires images).
- Les SD coûtent plus qu'une vraie 720p au même débit (bruit des DVDRip), mais
  leur source dépasse rarement 1 500k : un fichier n'est jamais réencodé
  au-dessus de son débit, ce palier les concerne peu.

| Profil | Palier 720p (films) | Palier 720p (séries) |
|---|---|---|
| basic | **2 000k** | **1 500k** |
| standard | **3 000k** | **2 000k** |
| high | **4 000k** | **2 500k** |

## 5. Paliers du profil Anime

![Profil Anime, 1080p](img/paliers_anime_fr.svg)

Ces paliers sont ceux du preset Anime, livré en v0.9.3.27 et fondu dans
Série et Série 4K en v0.9.3.36 : ses débits étaient ceux de Série.

Mesuré en décembre 2026, avec la méthode des paliers 1080p, sur quinze
extraits de onze sources d'animation : séries et films en WEB, WEB-DL et
BluRay, dont trois 4K HDR10 ramenées en 1080p. Banc resserré pour tenir en
une heure : extraits de 30 s pris dans la minute la plus lourde de chaque
source, plus une scène sombre pour les quatre sources les plus riches ; VMAF
calculé sur une image sur deux. S'y ajoute **CAMBI**, le détecteur de banding
de libvmaf : les aplats et les dégradés de l'animation trahissent un débit
trop bas par des marches de couleur que le VMAF voit mal.

L'animation ne forme pas une seule famille :

- **2D numérique** (aplats, traits nets, coloriage numérique ; 8 extraits) :
  **coude à 2 000k**. De 1 500 à 2 000k, +1,3 point de VMAF moyen ; au-delà,
  +0,3 point par palier de 200 à 300k. 2 200k n'apporte presque rien de plus
  que 2 000k.
- **Grain ou 3D** (grain pellicule d'un BluRay, texture ajoutée, images de
  synthèse ; 7 extraits) : **pas de coude jusqu'à 3 500k**, et plus exigeant
  que les films du banc 1080p. À 2 000k, une scène de flammes en 3D est
  empâtée sur les planches ; à 3 500k, indiscernable de la référence.
- **Banding** : CAMBI reste faible et ne varie presque pas avec le débit (1,2
  à 1,6 en moyenne de 1 200 à 3 500k). L'encodage en 10 bits protège les
  dégradés : ce n'est pas le banding qui fixe le débit.
- Sur les planches de la 2D, une trame en points et un bruit façon VHS
  s'empâtent autant à 2 500k qu'à 2 000k ; traits et aplats restent intacts.

| Profil | Palier 1080p | Palier 720p | Pourquoi |
|---|---|---|---|
| basic | **2 000k** | **1 500k** | coude de la 2D numérique |
| standard | **2 500k** | **2 000k** | marge sur les pires images de la 2D (+2,3 points) |
| high | **3 500k** | **2 500k** | sources à grain et 3D |

Ce sont les paliers du profil Série : rien dans la mesure ne justifie des
paliers propres à l'animation. Un film en images de synthèse se traite mieux
avec le profil Film.

**720p** : quatre extraits seulement (deux 2D réduites d'une 1080p, une 720p
en volume animé, une SD). Une 2D en 720p plie entre 1 500 et 2 000k (VMAF
moyen 96,3 puis 97,7) ; la SD bruitée monte encore jusqu'à 3 000k. Les
paliers 720p des séries conviennent.

## 6. 4K ramenée en 1080p

Un profil qui ne garde pas la 4K la ramène en 1080p. Réencoder au débit de la
source donnerait un fichier aussi gros pour quatre fois moins de pixels ;
viser le palier 1080p ignorerait qu'une 4K peu dense n'a pas besoin de tout ce
débit une fois réduite.

**Règle retenue** : `cible = min(palier ; max(2 000k ; 0,85 × débit vidéo de la source))`.

![4K ramenée en 1080p](img/reduction_4k_fr.svg)

Six extraits de deux films 4K (HDR10 et SDR), réduits par le chemin d'IRIS
(mise à l'échelle sur la carte graphique), encodés de 1 600 à 3 300k.

- Les extraits peu denses (≈ 3,2–3,6 Mb/s en 4K) descendent en pente douce :
  de 3 300 à 1 600k, environ −1 point de moyenne.
- Les extraits denses (≈ 6 Mb/s) décrochent dès 2 000k : feuillage en
  aquarelle à l'œil, en HDR comme en SDR.
- À l'œil, sur la pire scène SDR (reflets sur l'eau, de nuit) : correct à
  0,83 × la source, premiers défauts à 0,63 (visibles ombres relevées
  seulement), blocs à 0,50. « Source ÷ 2 » est donc trop agressif.
- 0,85 est au-dessus de tout rapport jugé correct sur planche : c'est le choix
  conservateur. Le plancher 2 000k est le palier basic 1080p.

## 7. Agrandissement d'une SD ou d'une 720p

Un profil avec `upscale` agrandit une source sous 1080p par super-résolution
(ArtCNN sur `libplacebo`).

**Règles retenues** :
- **pas d'agrandissement pour une 720p** : `upscale` est réservé aux sources
  SD (≤ 576 lignes) ;
- une SD agrandie vise **≈ 2 500k**, pas le palier 1080p.

**720p** : sur des 720p fabriquées (réduites d'une 1080p, puis compressées
comme une WEB), la super-résolution sans perte gagne 0,7 à 1,4 point de VMAF
contre la 720p agrandie par le lecteur. L'encodage en mange l'essentiel :

| Extrait (720p à ≈ 2 000k) | Lecteur | SR sans perte | SR 3 500k | SR 2 500k | SR 2 000k |
|---|---|---|---|---|---|
| WEB-DL, extérieur clair | 92,83 | 94,21 | 93,31 | 92,67 | 91,97 |
| WEB-DL, scène moyenne | 93,17 | 93,95 | 93,61 | 93,39 | 93,18 |
| WEB, drone en mouvement | 94,08 | 94,76 | 94,42 | 94,15 | 93,82 |
| WEB, extérieur clair | 93,38 | 94,61 | 94,15 | 93,83 | 93,47 |

VMAF moyen contre la vraie 1080p. À débit égal (2 000k), l'agrandissement
encodé ne fait pas mieux que la 720p laissée au lecteur ; au palier 3 500k, il
gagne 0,3 à 0,8 point pour 75 % de débit en plus. Sur de vraies 720p, à l'œil,
le gain est faible.

**SD** : là, le gain se voit (détail fin, contours). Mais une SD agrandie
×2,4–2,7 est **bien plus chère à encoder** que la 720p : le shader invente du
détail haute fréquence.

![Agrandissement](img/agrandissement_fr.svg)

À 2 500k, une SD garde presque tout l'apport de la super-résolution ; à
1 500k, elle en perd une partie sans faire pire que le lecteur. Le palier
1080p (3 500k) ne rapporte presque plus rien de visible.

## 8. Conversion H.264 → HEVC

Le HEVC tient la même image en moins de place que le H.264. Un profil avec
`convert_h264` convertit donc un H.264 1080p ou plus, même quand son débit est
déjà sous le palier. Reste à savoir **combien de débit garder**.

**Règle retenue** (source H.264 de débit vidéo `s`) :

- `s` < **3 000k** : pas de conversion ; le fichier est gardé tel quel, sauf
  s'il dépasse le palier + 10 % : il est alors réencodé **au palier**, comme
  toute autre source (2 800k → 2 500k en Série standard) ;
- sinon : `cible = min(palier ; max(0,70 × s ; min(0,85 × s ; 4 250k)))`.

Autrement dit : 0,85 × la source jusqu'à 5 Mb/s, 0,70 × au-delà, avec un
palier de raccord à 4 250k pour que la cible ne baisse jamais quand la source
monte ; jamais au-dessus du palier du profil. La même formule s'applique que la
source soit au-dessus ou au-dessous du palier : l'ancienne règle prenait le
palier tel quel au-dessus de palier + 10 %, et créait un saut.

![Règle de conversion](img/h264_regle_fr.svg)

### Le rapport

Cinq sources réelles WEB 1080p SDR (de 2,9 à 10 Mb/s) et douze sources
fabriquées (x264 `slow` en deux passes, à 3, 4 et 5 Mb/s, tirées de deux
WEB-DL), converties à 0,85, 0,70 et 0,55 du débit de la source. Chaque point
est le **pire extrait** de la source à ce rapport. Les figures montrent les
trois sources réelles mesurées aux trois rapports ; les deux autres, mesurées à
deux débits fixes lors d'un banc précédent, vont dans le même sens.

![Pires images selon le rapport](img/h264_p1_fr.svg)

![VMAF moyen selon le rapport](img/h264_moyen_fr.svg)

À l'œil, sur la pire image de chaque série :

- **0,85** : aucun défaut visible, sur aucune planche ; au pire, le détail très
  fin s'adoucit.
- **0,70** : invisible sur les sources de 5 Mb/s et plus (un peu de grain en
  moins) ; **visible sur les sources de 4 Mb/s et moins** (feuillage empâté en
  mouvement, pavés sur un motif en pointillés).
- **0,55** : blocs dès que la source est serrée.

D'où 0,85 sous 5 Mb/s et 0,70 au-dessus. Le rapport ne joue d'ailleurs
qu'entre le plancher et palier ÷ rapport : une source riche retombe au palier.

### Le plancher

Convertir une source déjà serrée coûte une génération de perte pour un gain
modeste (15 % du débit : ≈ 375k pour une source à 2 500k, soit ≈ 340 Mo sur
2 h). Sources fabriquées de 2 000 à 5 000k, converties à 0,85 :

![Plancher de conversion](img/h264_plancher_fr.svg)

Sur la pire image (motif en pointillés d'écrans cathodiques) : à 3 000k, points
un peu moins nets, motif intact ; à 2 750k, des rangées de points se fondent en
traînées verticales ; à 2 500k, davantage ; à 2 000k, le motif part en
traînées sur la moitié de la zone. Une source réelle à 2,9 Mb/s passait sans
défaut : la frontière est entre 2,5 et 3 Mb/s. **Plancher retenu : 3 000k.**

## 9. Récapitulatif

| Situation | Débit cible |
|---|---|
| Source 1080p au-dessus du palier + 10 % (sauf H.264 converti) | palier 1080p : 2 000 / 3 500 / 5 000k |
| Source 4K gardée en 4K, au-dessus du palier + 10 % | palier 4K : 4 000 / 8 000 / 12 000k |
| 4K ramenée en 1080p | `min(palier ; max(2 000k ; 0,85 × source))` |
| SD (≤ 576 lignes) agrandie en 1080p | ≈ 2 500k |
| 720p (et SD gardée native), au-dessus du palier + 10 % | palier 720p, en H.264 : films 2 000 / 3 000 / 4 000k, séries 1 500 / 2 000 / 2 500k ; pas d'agrandissement |
| H.264 ≥ 1080p avec `convert_h264`, source ≥ 3 000k | `min(palier ; max(0,70 × s ; min(0,85 × s ; 4 250k)))` |
| H.264 sous 3 000k | gardé tel quel ; au palier s'il le dépasse de plus de 10 % (paliers 2 000 et 2 500k) |
| Profil Anime | paliers du profil Série : 1080p 2 000 / 2 500 / 3 500k, 720p 1 500 / 2 000 / 2 500k |

Hors conversion H.264, une source sous la cible + 10 % n'est jamais réencodée
pour son seul débit : la tolérance évite de réencoder un HEVC pour quelques
pourcents d'octets.

## 10. Limites

- Peu de sources par cas (deux à cinq films, deux à six extraits) : les
  courbes situent les choix, elles ne les prouvent pas pour tous les films.
- Sources fabriquées pour combler les trous (x264 `slow`, 720p réduites
  proprement) : elles sont plus faciles qu'un encodage de plateforme ou qu'une
  vraie 720p. Les sources réelles servent de contrôle.
- Profil Anime : banc resserré (extraits de 30 s, une image sur deux, une
  seule minute pour la plupart des sources) ; quatre sources déjà serrées (2 à
  2,7 Mb/s) servent de témoins.
- Planches jugées par un seul relecteur, sur un écran non calibré.
- Une seule carte (NVIDIA, NVENC) : un autre encodeur matériel ou logiciel
  n'aura pas exactement les mêmes courbes.
- SDR seulement pour la conversion H.264 (le H.264 HDR est rare ; IRIS n'en
  produit pas).

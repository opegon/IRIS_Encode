# Conception — débits et choix de compression d'IRIS Encode

**Date** : 2026-11-29 · **Version d'IRIS décrite** : 0.9.3.19 · **Statut** :
décisions prises et appliquées. Complété le 2026-12-04 : profil Anime (§ 12),
pas encore livré.

Ce document retrace toute la démarche suivie pour fixer les débits d'IRIS
Encode et ses choix de compression : la question posée à chaque étape, la
méthode, les mesures, ce que l'œil a vu, et la décision prise. Il se lit seul.
Une version courte, sans les données, existe pour les utilisateurs
(`determination-debit.fr.md`).

Les vidéos sont désignées **par leurs caractéristiques**, jamais par leur
titre (§ 2).

## Sommaire

1. [Le problème](#1-le-problème)
2. [Banc d'essai et sources](#2-banc-dessai-et-sources)
3. [Réglages de l'encodeur](#3-réglages-de-lencodeur)
4. [Paliers 1080p](#4-paliers-1080p)
5. [Paliers 4K](#5-paliers-4k)
6. [Paliers 720p](#6-paliers-720p)
7. [4K ramenée en 1080p](#7-4k-ramenée-en-1080p)
8. [Agrandissement d'une SD ou d'une 720p](#8-agrandissement-dune-sd-ou-dune-720p)
9. [Conversion H.264 → HEVC](#9-conversion-h264--hevc)
10. [Plage dynamique : Dolby Vision, HDR10, SDR](#10-plage-dynamique--dolby-vision-hdr10-sdr)
11. [Les presets qui en découlent](#11-les-presets-qui-en-découlent)
12. [Profil Anime](#12-profil-anime)
13. [Limites et questions ouvertes](#13-limites-et-questions-ouvertes)
14. [Reproduire les mesures](#14-reproduire-les-mesures)

---

## 1. Le problème

IRIS réencode une vidéo quand son débit dépasse ce que demande le profil, ou
quand sa définition ou son codec ne conviennent pas. Il faut alors un **débit
cible**. Avant ce travail, les débits des profils avaient été posés à
l'estime, et la liste des profils avait grossi (19 profils, dont 12 livrés),
chacun mêlant type de contenu, niveau de qualité, 4K gardée ou non, et
suppression de la source.

L'objectif fixé par l'utilisateur, le même pour tout ce qui suit : **un
fichier plus petit, optimisé par rapport à la quantité de données de la
source, sans perte de qualité ressentie**. Pas le plus petit fichier possible.

Six questions en sont sorties, traitées dans l'ordre chronologique :

| Date (2026) | Question | Section |
|---|---|---|
| 16 novembre | Quels réglages de l'encodeur valent leur coût ? | § 3 |
| 26-28 novembre | Quel débit en 1080p, en 4K, pour quel niveau ? | § 4, § 5 |
| 29 novembre | Une 4K ramenée en 1080p : quel débit ? | § 7 |
| 29 novembre | Agrandir une SD ou une 720p : est-ce utile, à quel débit ? | § 8 |
| 29 novembre | Convertir un H.264 en HEVC : combien de débit garder, à partir de quand ? | § 9 |
| 29 novembre | Les paliers 720p, jamais mesurés | § 6 |

## 2. Banc d'essai et sources

### 2.1 Matériel et encodage

- Carte NVIDIA RTX A4500 (Ampere), pilote 616.92, ffmpeg BtbN n8.1.3 (avec
  `libvmaf` et `libplacebo`).
- Encodage **tel que le fait IRIS** : `hevc_nvenc -preset medium -profile:v
  main10` (H.264 : `h264_nvenc`, profil high), débit variable plafonné :
  `-b:v C -maxrate 1,5 C -bufsize 3 C -rc vbr`.
- Vidéo seule, **extraits de 60 s** (≈ 1 440 images).

### 2.2 Mesure

- **VMAF** (modèle `vmaf_v0.6.1` ; en 4K, `vmaf_4k_v0.6.1`, téléviseur 4K vu à
  1,5 fois sa hauteur), en **moyenne** et sur le **1er centile** (le 1 % des
  pires images). La moyenne dit si l'extrait tient ; le 1er centile dit où la
  bouillie apparaît. PSNR-Y relevé en plus, sans servir aux décisions.
- Les deux images comparées sont en `yuv420p10le` et **appariées par rang
  d'image** (`settb=1/24,setpts=N`). Leçon d'un premier essai : apparier par
  horodatage décalait une image sur trois et faisait tomber le VMAF de 97 à 73.
- **Référence** : ce qu'on ne peut pas faire mieux. Pour un palier, la source
  elle-même ; pour une réduction, la 4K réduite en 1080p sans perte, par le
  chemin d'IRIS ; pour un agrandissement, l'image agrandie sans perte ; pour
  une conversion H.264, le H.264 décodé. Les références sont gardées en FFV1
  (sans perte).

### 2.3 Contrôle à l'œil

Le VMAF ne suffit pas. Il sous-estime nettement la dégradation en HDR (§ 4.3)
et ne voit pas toujours l'« aquarelle » (texture fine fondue en aplats).
**Chaque décision a été vérifiée sur planches** :

- l'image retenue est la pire de l'extrait au débit jugé, hors 3 premières
  secondes (mise en route du contrôle de débit) ;
- la zone est la case d'une grille 4 × 3 où l'écart à la référence est le plus
  fort ;
- 1080p agrandi × 2, 4K à 1:1 ; vue normale et vue « ombres relevées »
  (gamma 2,6, pour voir ce que cache le noir) ; HDR affiché après tone mapping
  BT.709.

Les planches ne sont pas publiées : ce sont des images de films.

### 2.4 Règle de lecture

Fixée avant les mesures : **en cas de doute, le débit le plus haut**. Un
critère chiffré a été posé une fois avant mesure (VMAF moyen ≥ 93, 1er
centile ≥ 85, ≥ 80 en scène sombre) ; il aurait retenu 1 000-1 200k en HDR,
que l'œil voit en bouillie (§ 4.3). Depuis, **l'œil tranche**, le VMAF situe.

### 2.5 Sources

Une source est désignée par une lettre ; ses extraits par leur contenu.

| Id | Description | Définition, codec | Débit vidéo | Sert à |
|---|---|---|---|---|
| A | WEB-DL, film en scope (2,39:1), grain pellicule marqué | 1080p, H.264 | 10,0 Mb/s | § 9 |
| B | WEB, film, débit quasi constant | 1080p, H.264 | 5,0 Mb/s | § 9 |
| C | WEB, film, débit serré | 1080p, H.264 | 2,9 Mb/s | § 9 |
| D | WEB d'une plateforme de télévision, film, débit constant | 1080p, H.264 | 5,0 Mb/s | § 4, § 6, § 8, § 9 |
| E | WEB-DL, film en scope (1920×800), débit très variable (2,8 à 10 Mb/s) | 1080p, H.264 | ≈ 7 Mb/s | § 4, § 6, § 8, § 9 |
| F3, F4, F5 | **fabriquées** : x264 `slow` 2 passes à 3 / 4 / 5 Mb/s, depuis 2 extraits de A et 2 de E | 1080p, H.264 | 3 / 4 / 5 Mb/s | § 9 |
| G | WEB, épisode de série, Dolby Vision profil 5 (converti en HDR10 par IRIS) | 2160p, HEVC Main 10 | 20,9 Mb/s, quasi constant | § 4, § 5 |
| H | court-métrage libre, prises de vue réelles et images de synthèse | 1080p H.264 (6,2 Mb/s) ; **master 4K non compressé** (4096×1714, 8 bits) | — | § 3, § 4, § 5 |
| I | court-métrage d'animation libre | 1080p, H.264 | ≈ 10 Mb/s | § 3, § 4 |
| J | BluRay 4K « light » réencodé en x265, film | 3840×1600, HEVC Main 10, HDR10 | 3,2 Mb/s | § 7 |
| K | WEBrip 4K réencodé en x265, film | 3840×1600, HEVC 8 bits, SDR | 2,8 Mb/s | § 7 |
| L | DVDRip XviD, film | SD 720×400 | 1,8 Mb/s (total) | § 6, § 8 |
| M | DVDRip, épisode de dessin animé | SD 544×448 | 1,0 Mb/s (total) | § 6, § 8 |
| N | HDTV 720p, film couleur des années 1960 | 1280×720, H.264 | ≈ 2,0 Mb/s | § 6, § 8 |
| O | BDrip 720p, film noir et blanc des années 1960 | 1280×768, x264 | ≈ 1,5 Mb/s | § 6, § 8 |

Extraits : choisis d'après une **carte** du film (débit et luminance moyenne
par fenêtre de 60 s, hors génériques) — la minute la plus lourde, une minute
médiane, une scène sombre, une claire.

Sources écartées en route : une 4K SDR trop compressée (3,0 Mb/s, inutilisable
comme référence), une 4K déjà réencodée par IRIS, des 720p WEB et des DVDRip
de moins de 1 800 px de large pour le banc H.264.

---

## 3. Réglages de l'encodeur

**Question** : quels réglages de NVENC rapportent assez pour leur coût ?
Mesuré en HEVC SDR à 3 500k sur quatre extraits de H et I (jour, sombre ;
clair, sombre).

| Réglage | Effet sur le VMAF moyen | Coût | Décision |
|---|---|---|---|
| `main10` (10 bits), même en SDR | +0,1 à +0,4, partout, régulier | aucun | **retenu** pour toute sortie HEVC NVENC |
| `fast` → `medium` | 0 sur trois extraits, +0,9 sur la scène sombre (≈ −12 % de débit à qualité égale) | ≈ nul (13-17 × le temps réel des deux côtés) | **`medium` partout** ; `fast` n'a plus de raison d'être (sauf Video Basic, qui privilégie la vitesse) |
| `medium` → `slow` | +0,07 à +0,25 (≈ −5 à −8 % de débit) | ≈ 3 × plus lent | **`slow` réservé au niveau high** |
| `-rc-lookahead 32` | ≈ +0,1 | ≈ 10 % de vitesse | non retenu |
| `-temporal-aq` | nul | — | écarté |
| `-spatial-aq` | −0,3 à −0,6 (le VMAF pénalise cette option par construction) | — | écarté |
| `-b_ref_mode`, `-multipass` en fast / medium | sorties identiques bit à bit | — | sans effet |

Correspondances relevées : `fast` = P1 (aucune image B), `medium` = P4,
`slow` = P7 + `-multipass fullres`.

---

## 4. Paliers 1080p

### 4.1 Question

Quel débit en 1080p pour trois niveaux (basic, standard, high) ? Une source
au-dessus du palier + 10 % est réencodée au palier.

### 4.2 Mesures

- G (HDR10, quatre scènes : sombre, sombre 2, moyenne, claire), de 1 000 à
  8 000k ;
- H et I (SDR, jour et sombre chacun), de 2 000 à 8 000k ;
- D et E (WEB SDR, trois scènes chacun), de 1 000 à 3 500k.

![Paliers 1080p](img/paliers_1080_fr.svg)

VMAF moyen (1er centile) — SDR, H et I :

| Extrait | 2 000k | 2 500k | 3 500k | 5 000k | 8 000k |
|---|---|---|---|---|---|
| H, jour | 95,81 (84,79) | 96,77 (88,04) | 97,77 (90,69) | 98,47 (93,12) | 99,00 (94,85) |
| H, sombre | 92,11 (68,81) | 93,61 (74,10) | 95,44 (80,84) | 97,09 (86,40) | 98,77 (91,84) |
| I, clair | 97,63 (89,69) | 98,44 (92,16) | 99,17 (94,62) | 99,55 (96,00) | 99,74 (97,05) |
| I, sombre | 94,08 (87,28) | 95,15 (88,87) | 96,45 (90,57) | 97,40 (91,97) | 98,27 (94,28) |

WEB SDR, D et E :

| Extrait | 3 500k | 2 000k | 1 500k | 1 200k | 1 000k |
|---|---|---|---|---|---|
| D, sombre | 96,64 (93,32) | 95,61 (92,40) | 94,95 (91,25) | 94,04 (89,38) | 93,12 (87,38) |
| D, vue de drone en mouvement | 96,58 (91,92) | 95,39 (88,32) | 94,61 (85,35) | 93,43 (76,89) | 92,50 (73,34) |
| D, clair | 96,24 (93,29) | 94,77 (90,80) | 93,82 (89,32) | 92,80 (87,79) | 91,89 (86,59) |
| E, sombre | 95,97 (93,71) | 95,01 (91,89) | 94,62 (91,03) | 94,20 (89,65) | 93,85 (88,78) |
| E, moyen | 95,81 (92,96) | 94,76 (91,23) | 94,24 (90,13) | 93,76 (89,30) | 93,19 (88,18) |
| E, broussailles en plein soleil | 96,50 (89,49) | 94,41 (84,45) | 92,83 (80,72) | 91,24 (76,81) | 89,28 (72,99) |

### 4.3 Le HDR et l'œil

![1080p HDR10 par extrait](img/conception_hdr_bas.svg)

En HDR, la courbe est bien plus plate qu'en SDR : de 2 500 à 3 500k, +0,5 de
moyenne seulement. Elle reste douce **jusqu'à 1 000k** — le VMAF n'y voit
rien. Les planches disent autre chose :

| Débit | Scène sombre (ouvrier) | Scène claire (rambarde) |
|---|---|---|
| 2 000k | ≈ 3 500k | ≈ 3 500k |
| 1 500k | lissé, visage cireux, lisible | légèrement mou |
| 1 000k | **bouillie** : empâté, marches, blocs | aplats, mou |

Deux explications possibles, non départagées : la source (WEB 4K propre
réduite) est facile, ou le VMAF, entraîné sur du SDR, voit mal les défauts
d'un signal PQ qui tasse les ombres dans peu de valeurs de code. D'où la règle
du § 2.4 : en HDR, l'œil seul tranche.

### 4.4 Le SDR et l'œil

En SDR, l'inverse : ce sont les scènes **claires et détaillées en
mouvement** qui cèdent, pas le noir.

| Extrait (planche) | 1 500k | 1 200k |
|---|---|---|
| E, sombre (visage) | tient : plus doux, grain perdu, aucun bloc | — |
| D, clair (tricot, colliers) | maille lissée, perles molles : acceptable | — |
| E, broussailles | **à la limite** : brindilles perdues, aquarelle | — |
| D, drone en mouvement | **dégradé** : voiture bavée, rayures en escalier, pelouse en blocs | **bouillie** |

1 500k est donc un plancher qui casse ponctuellement sur le mouvement ;
1 200k est exclu.

### 4.5 Décision

- **Coude vers 1 500-2 000k** pour les sources WEB, HDR et SDR : au-delà,
  doubler le débit rapporte moins de 2 points de moyenne.
- Le master non compressé (H) ne passe sous 2 points qu'entre 3 500 et
  5 000k : son détail intact réclame du débit. Une source WEB, déjà
  compressée et cas le plus courant, sature bien plus tôt.
- 2 200k écarté : +0,16 de moyenne sur 2 000k.
- **Un seul chiffre par définition, SDR et HDR confondus** : les deux courbes
  conduisent aux mêmes paliers, et IRIS choisit le débit sur la seule hauteur.

| Niveau | Films | Pourquoi |
|---|---|---|
| basic | **2 000k** | sortie du coude ; ≈ 3 500k sur les planches, HDR et SDR |
| standard | **3 500k** | marge sur les pires images des sources WEB (+6,7 au 1er centile de la scène sombre de H entre 2 500 et 3 500k) |
| high | **5 000k** | sources détaillées (+2,7 aux pires images du master) ; 8 000k n'apporte plus que 0,5-0,8 pour +60 % de taille |

Historique : le basic avait d'abord été retenu à 1 500k (le 28 novembre),
puis remonté à 2 000k après les planches SDR.

---

## 5. Paliers 4K

### 5.1 Mesures

- G en 2160p (HDR10, sans réduction), de 1 500 à 20 000k, modèle VMAF 4K ;
- le master 4K non compressé de H (SDR, jour et sombre), ramené à 3840 px,
  de 1 500 à 12 000k.

![Paliers 4K](img/paliers_4k_fr.svg)

G, VMAF 4K moyen des quatre scènes, pire 1er centile, débit obtenu :

| Cible | Moyen | Pire 1er centile | Obtenu |
|---|---|---|---|
| 1 500k | 91,45 | 70,68 | +10 à +32 % |
| 2 000k | 93,40 | 80,63 | +12 à +22 % |
| 3 000k | 94,78 | 85,78 | +4 à +12 % |
| 4 000k | 95,65 | 86,73 | +10 à +15 % |
| 5 000k | 96,15 | 87,32 | +7 à +11 % |
| 8 000k | 97,09 | 89,03 | +5 à +8 % |
| 12 000k | 97,86 | 91,72 | +4 à +8 % |
| 20 000k | 98,80 | 94,63 | +3 à +4 % |

Master SDR (H), VMAF 4K moyen (1er centile) :

| Extrait | 2 000k | 3 000k | 4 000k | 8 000k | 12 000k |
|---|---|---|---|---|---|
| jour (filaire holographique) | 89,86 (72,78) | 92,57 (77,18) | 93,49 (79,87) | 95,04 (81,90) | 95,68 (82,92) |
| sombre (bruit de synthèse) | 88,50 (62,23) | 91,45 (69,60) | 92,65 (71,78) | 95,45 (80,17) | 96,78 (85,24) |

### 5.2 Constats

- **Cassure sous 2 500-3 000k** : de 1 500 à 2 000k, +10 points au pire
  1er centile ; de 3 000 à 5 000k, +1,5 seulement.
- Au-dessus de 3 000k, **pas de coude** : chaque doublement rapporte encore
  1,2 à 2,2 points jusqu'à 20 000k. Le palier standard est un choix de marge,
  pas un point d'inflexion.
- NVENC **dépasse la cible en 4K** aux bas débits (jusqu'à +15 % à 4 000k,
  +32 % à 1 500k) : un profil 4K bas consomme plus qu'annoncé.

Planches :

| Extrait | 3 000k | 2 000k | 4 000k (contre 8 000k) |
|---|---|---|---|
| G, sombre | lissé, lisible, aucun bloc | début de bouillie, blocs | ≈ 8 000k, grain un peu lissé |
| G, clair | structure intacte, grain perdu | diagonales empâtées, taches | ≈ 8 000k |
| H master, jour | tient : traits continus, fond lissé | traits cassés, blocs | ≈ 8 000k |
| H master, sombre | blocs le long des arêtes | macroblocs | blocs moindres ; le bruit de synthèse est perdu **même à 8 000k** |

**Rapport 4K / 1080p ≈ 2** à chaque niveau de qualité vu à l'œil.

### 5.3 Décision

| Niveau | Films | Pourquoi |
|---|---|---|
| basic | **4 000k** | sans défaut visible hors bruit de synthèse extrême ; 3 000k, plancher mesuré, écarté comme 1 500k en 1080p |
| standard | **8 000k** | plus bas débit dont le pire 1er centile reste à moins de 6 points de 20 000k (≈ l'écart visible en 1080p) |
| high | **12 000k** | sources difficiles : +5 points au 1er centile de la scène sombre du master entre 8 000 et 12 000k |

---

## 6. Paliers 720p

### 6.1 Question

Les paliers 720p n'avaient jamais été mesurés. La tranche 720p sert aux vraies
720p et aux SD gardées dans leur définition. Sous 1080p, IRIS sort une vidéo
SDR en **H.264** (`h264_nvenc`), pas en HEVC : ces paliers ne se déduisent pas
des paliers 1080p.

### 6.2 Mesures

- 720p « propres » : les six extraits de D et E réduits en 1280 px (lanczos) ;
- vraies 720p : N et O ; SD : L et M ;
- `h264_nvenc` medium, profil high, de 750 à 4 000k ;
- VMAF calculé sur les deux images agrandies à 1 080 lignes, comme sur un
  écran 1080p.

![Paliers 720p](img/paliers_720_fr.svg)

VMAF moyen (1er centile moyen ; pire extrait) :

| Cible | 720p propres (6) | Vraies 720p (2) | SD (2) |
|---|---|---|---|
| 750k | 89,0 (75,7 ; 55,8) | 89,9 (78,3 ; 71,6) | 86,7 (61,6 ; 54,2) |
| 1 000k | 91,2 (80,0 ; 63,1) | 92,6 (83,6 ; 79,8) | 89,7 (69,2 ; 62,3) |
| 1 500k | 93,3 (85,3 ; 72,3) | 95,3 (89,5 ; 86,6) | 93,4 (81,3 ; 76,6) |
| 2 000k | 94,4 (88,3 ; 79,1) | 96,5 (92,6 ; 91,0) | 95,5 (86,9 ; 83,8) |
| 2 500k | 95,1 (90,0 ; 81,9) | 97,1 (93,9 ; 92,8) | 96,7 (91,5 ; 90,1) |
| 3 000k | 95,6 (91,2 ; 85,0) | 97,4 (94,9 ; 94,2) | 97,4 (94,5 ; 94,3) |
| 4 000k | 96,2 (92,4 ; 87,0) | 97,8 (95,7 ; 95,5) | 98,1 (95,7 ; 95,3) |

### 6.3 Constats

- **Coude entre 2 000 et 3 000k** : au-delà, +0,6 de moyenne par palier.
- À l'œil : à 1 500k, une herbe en mouvement (D, drone) tourne en plaques ; à
  2 000k, elle est lissée sans blocs. Les broussailles de E : 2 000k proche de
  la référence. La vraie 720p N et le DVDRip L : 1 500 et 2 000k ≈ référence.
- Les vraies 720p tiennent mieux que les 720p propres, plus détaillées ; à
  3 000k, vraies 720p et SD sont au plateau.
- Les SD coûtent plus que les vraies 720p à débit égal (bruit des DVDRip),
  mais leur source dépasse rarement 1 500k : IRIS ne réencode jamais un
  fichier au-dessus de son propre débit, ce palier les concerne peu.

### 6.4 Décision

| Niveau | Films | Séries |
|---|---|---|
| basic | **2 000k** | **1 500k** |
| standard | **3 000k** | **2 000k** |
| high | **4 000k** | **2 500k** |

Les paliers films sont confirmés : 3 000k touche le plateau des sources
natives. Pour les séries, un standard à 1 500k (égal au basic) était trop
juste sur les 720p propres (plaques visibles) : l'échelle est remontée d'un
cran.

---

## 7. 4K ramenée en 1080p

### 7.1 Question

Un profil qui ne garde pas la 4K la ramène en 1080p. La règle d'avant
réencodait **au débit de la source** : une 4K à 3 300k sortait en 1080p à
3 300k, un fichier aussi gros pour quatre fois moins de pixels. Viser le
palier 1080p ignorerait qu'une 4K peu dense n'a pas besoin de tout ce débit
une fois réduite. Hypothèse de départ : une 4K demande environ 2 × le débit
d'une 1080p (§ 5.2), donc cible = source ÷ 2.

### 7.2 Mesures

Six extraits de J (HDR10) et K (SDR) : pour chacun, une scène sombre et
lourde, la scène la plus lourde du film, une scène au débit médian. Référence :
l'extrait réduit en 1080p par le chemin d'IRIS (mise à l'échelle sur la carte
graphique), sans perte ; on mesure le réencodage, pas la réduction. Cibles :
1 600, 2 000, 2 500 et 3 300k.

![4K ramenée en 1080p](img/reduction_4k_fr.svg)

VMAF moyen (1er centile), débit 4K de l'extrait entre parenthèses :

| Extrait | 3 300k | 2 500k | 2 000k | 1 600k |
|---|---|---|---|---|
| J, sombre (3,6 Mb/s) | 97,52 (94,25) | 97,16 (93,43) | 96,77 (91,64) | 96,41 (90,77) |
| J, lourd (6,1 Mb/s) | 97,48 (90,84) | 96,26 (88,46) | 94,76 (85,72) | 93,02 (82,25) |
| J, médian (3,2 Mb/s) | 97,65 (90,81) | 97,33 (89,55) | 96,98 (88,34) | 96,64 (87,48) |
| K, sombre (4,0 Mb/s) | 95,59 (82,94) | 93,86 (74,12) | 91,94 (65,88) | 89,89 (54,98) |
| K, lourd (6,5 Mb/s) | 92,12 (72,15) | 88,29 (64,62) | 84,25 (58,11) | 80,36 (52,21) |
| K, médian (3,2 Mb/s) | 99,00 (93,43) | 98,50 (89,76) | 97,83 (83,98) | 97,12 (80,66) |

### 7.3 À l'œil

| Extrait (image) | Correct | Premiers défauts | Défaut net |
|---|---|---|---|
| J, sombre (pull en flou de bougé, nuit) | 0,55 × source (2 000k) : grain lissé, aucun bloc | — | — |
| J, lourd (jardinet fleuri devant une grille) | 0,54 (3 300k), un peu doux | — | 0,33 (2 000k) : feuillage et fleurs **en aquarelle** |
| K, sombre (fusée éclairante reflétée sur une eau agitée, de nuit) | 0,83 (3 300k) : reflets adoucis, vaguelettes intactes | 0,63 (2 500k) : premiers blocs, ombres relevées seulement | 0,50 (2 000k) : **blocs**, vaguelettes empâtées |

- « Source ÷ 2 » **tient en HDR peu dense, pas en SDR** : blocs visibles sur
  la scène d'eau.
- Le contenu dense (6 Mb/s en 4K) ne supporte pas 2 000k : le plancher ne
  suffit pas, le **rapport** compte autant.

### 7.4 Décision

Proposé d'abord : 0,75 × la source. L'utilisateur a voulu une règle
**conservatrice en qualité** : 0,75 n'avait pas été vu à l'œil (entre 0,63,
premiers défauts, et 0,83, correct). Retenu **0,85**, au-dessus de tout
rapport jugé correct sur planche.

```
cible = min(palier ; max(2 000k ; 0,85 × débit vidéo de la source))
```

Le plancher de 2 000k est le palier basic 1080p.

![Règle de réduction](img/conception_reduction.svg)

Le cas posé au départ (4K à 3 300k, niveau standard) sort à ≈ 2 800k au lieu
de 3 300k : −15 %. Une 4K riche retombe au palier ; une 4K très serrée
(sous 2,35 Mb/s) remonte au plancher.

---

## 8. Agrandissement d'une SD ou d'une 720p

### 8.1 Question

Un profil avec agrandissement passe une source sous 1080p en 1080p par
super-résolution (shader ArtCNN C4F16 sur `libplacebo`), puis l'encodait **au
palier 1080p** : une 720p à 1 500k ressortait à 3 500k. Deux questions : quel
débit faut-il à la 1080p agrandie, et vaut-elle mieux que la source laissée
telle quelle, agrandie par le lecteur ?

### 8.2 720p fabriquées

Aucune 720p native au départ : quatre extraits de D et E réduits en 1280 px,
puis compressés comme une 720p WEB (x264 `slow`, 2 000k). La vraie 1080p sert
de référence : on mesure ce que la chaîne restitue.

| Extrait | Lecteur (lanczos) | SR sans perte | SR 3 500k | SR 2 500k | SR 2 000k | SR 1 500k |
|---|---|---|---|---|---|---|
| E, extérieur clair | 92,83 | 94,21 | 93,31 | 92,67 | 91,97 | 90,77 |
| E, scène moyenne | 93,17 | 93,95 | 93,61 | 93,39 | 93,18 | 92,89 |
| D, drone en mouvement | 94,08 | 94,76 | 94,42 | 94,15 | 93,82 | 93,27 |
| D, extérieur clair | 93,38 | 94,61 | 94,15 | 93,83 | 93,47 | 92,88 |

![720p agrandie](img/conception_agrandi_720.svg)

- La super-résolution sans perte gagne 0,7 à 1,4 point sur le lecteur ;
  **l'encodage en mange l'essentiel** : la netteté inventée par le shader
  coûte cher à encoder.
- À débit égal (2 000k), la 1080p agrandie ne fait **pas mieux** que la 720p
  laissée au lecteur (−0,9 à +0,1).
- Au palier 3 500k, +0,3 à +0,8, pour 75 % de débit en plus.
- Sur les vraies 720p (N, O), à l'œil : visages et barreaux de chaises un peu
  plus nets, gain **faible**.

### 8.3 SD natives

L et M, et pour comparaison N et O. Sans référence HD, la mesure porte sur ce
que l'encodage retire à la super-résolution sans perte :

![Agrandissement](img/agrandissement_fr.svg)

| Extrait | 3 500k | 2 500k | 2 000k | 1 500k |
|---|---|---|---|---|
| L, SD DVDRip (× 2,7) | 95,07 (85,96) | 92,93 (76,34) | 91,03 (70,11) | 88,78 (64,35) |
| M, SD 544×448 (× 2,4) | 95,48 (90,50) | 93,48 (86,28) | 92,06 (83,98) | 89,85 (79,69) |
| N, 720p HDTV (× 1,5) | 97,19 (94,04) | 96,56 (92,39) | 95,90 (90,64) | 94,87 (88,32) |
| O, 720p BDrip N&B (× 1,4) | 97,28 (95,10) | 96,68 (93,94) | 96,12 (92,76) | 95,22 (91,25) |

À l'œil, sur une SD, le gain **se voit** :

| Extrait (image) | Lecteur | SR sans perte | SR 2 500k | SR 1 500k |
|---|---|---|---|---|
| L (filet, chaîne, visage) | mou, mailles floues, crénelage | net : mailles, maillons, rides | ≈ sans perte, filet un peu adouci | filet empâté, visage lissé ; ≈ lecteur |
| M (palmiers en ombre chinoise, dessin animé) | contours mous | contours nets | ≈ sans perte | un peu plus doux, sans bloc |

Un agrandissement plus fort coûte plus à encoder : à 3 500k, 95,1-95,5 pour
les SD (× 2,4-2,7) contre 97,2-97,3 pour les 720p (× 1,4-1,5).

### 8.4 Décision

- **Pas d'agrandissement pour une 720p** : réservé aux sources SD (petit côté
  ≤ 576 lignes ; une vidéo verticale se juge sur son petit côté).
- Une SD agrandie vise **2 500k** (`bitrate_upscale_sd_kbps`), pas le palier
  1080p : 2 500k garde presque tout l'apport de la super-résolution, 3 500k
  n'ajoute presque rien de visible.
- L'agrandissement devient un **choix de session** au lancement, désactivé par
  défaut.

---

## 9. Conversion H.264 → HEVC

### 9.1 Question

Le HEVC tient la même image en moins de place que le H.264. Un profil avec
`convert_h264` convertit un H.264 1080p ou plus, même sous le palier. Le
rapport appliqué (0,70 × la source) avait été **choisi**, pas mesuré, et la
règle avait un saut : un H.264 à 3 800k (sous palier + 10 %) sortait à
2 660k, un H.264 à 4 000k (au-dessus) au palier 3 500k — 5 % de source en
plus, 32 % de sortie en plus. L'utilisateur a demandé de **mesurer le rapport
d'abord, en restant conservateur**.

### 9.2 Méthode

- Référence : le H.264 décodé. Rapports 0,85 / 0,70 / 0,55.
- Cible fixée sur le **débit moyen du film** (ce que lit IRIS), pas sur celui
  de l'extrait : la scène la plus lourde ne reçoit que le budget moyen. Cas
  défavorable, donc lecture conservatrice.
- Critère fixé avant les planches : le rapport le plus bas **sans défaut
  visible sur aucune planche** ; sinon 0,85.

### 9.3 Mesures

Chaque point est le **pire extrait** de la source à ce rapport.

![Pires images selon le rapport](img/h264_p1_fr.svg)

![VMAF moyen selon le rapport](img/h264_moyen_fr.svg)

1er centile, pire extrait :

| Source | × 0,85 | × 0,70 | × 0,55 | Perte 0,85 → 0,70 |
|---|---|---|---|---|
| A, 10 Mb/s | 86,3 | 85,0 | 83,8 | −1,3 |
| B, 5 Mb/s | 94,0 | 93,5 | 92,6 | −0,5 |
| C, 2,9 Mb/s | 89,7 | 88,4 | 86,5 | −1,3 |
| F5 | 89,3 | 88,4 | 86,6 | −0,8 |
| F4 | 89,3 | 89,0 | 85,1 | −0,3 |
| F3 | 88,6 | 84,4 | 78,4 | **−4,2** |

Plus la source est serrée, plus le passage de 0,85 à 0,70 coûte. La moyenne
bouge peu (≤ 1 point) : c'est le 1er centile, et l'œil, qui tranchent.

### 9.4 À l'œil

| Planche | Contenu | × 0,85 | × 0,70 | × 0,55 |
|---|---|---|---|---|
| A | intérieur sombre, grain pellicule | grain un peu atténué | grain plus atténué, aucun bloc | grain presque parti, aucun bloc |
| B | cravate et écharpe à motifs fins | ≈ source | à peine adouci | — |
| C | tapis de feuilles, caméra en mouvement | ≈ source | **perte nette** : feuilles empâtées, début d'aquarelle | **bouillie** |
| C | branches nues devant une façade | ≈ source | un peu plus doux | branches en escalier, blocs |
| F3 | écran cathodique, motif en pointillés sur noir | pointillés un peu adoucis | **pavés dans le noir**, traînées | macroblocs |
| F4 | même scène | ≈ source | pointillés bavés, début de blocs | — |

- **0,85 : aucun défaut sur aucune planche.**
- **0,70 : défauts visibles sur les sources ≤ 4 Mb/s**, invisibles à 5 Mb/s
  et plus (un peu de grain en moins).
- 0,55 : blocs dès que la source est serrée.

### 9.5 Le plancher

Convertir une source déjà serrée coûte une génération de perte pour un gain
modeste (15 % : ≈ 375k pour une source à 2 500k, ≈ 340 Mo sur 2 h). Sources
fabriquées de 2 000 à 3 000k, converties à 0,85 :

![Plancher de conversion](img/h264_plancher_fr.svg)

| Source → cible | Pointillés (pire image) | Broussailles |
|---|---|---|
| 3 000k → 2 600k | points un peu moins nets, motif intact | ≈ source |
| 2 750k → 2 300k | traînées verticales déjà visibles | ≈ source |
| 2 500k → 2 100k | rangées de points fondues en traînées | un peu plus doux |
| 2 000k → 1 700k | motif en traînées sur la moitié de la zone | brindilles perdues |

Une source réelle à 2,9 Mb/s (C) passait sans défaut : la frontière est entre
2,5 et 3 Mb/s. Plancher retenu : **3 000k**, le choix conservateur.

### 9.6 Décision

0,85 sous 5 Mb/s, 0,70 au-dessus (la perte y est invisible). Un rapport qui
change brusquement à 5 Mb/s créait un nouveau saut (en high : 4 900k →
4 165k mais 5 100k → 3 570k) ; il est lissé par un raccord à 4 250k :

```
s < 3 000k : fichier gardé tel quel
sinon      : cible = min(palier ; max(0,70 × s ; min(0,85 × s ; 4 250k)))
```

La même formule vaut au-dessus et au-dessous de palier + 10 % : plus de saut.
La cible ne baisse jamais quand la source monte.

![Règle de conversion](img/h264_regle_fr.svg)

Le rapport ne joue qu'entre le plancher et palier ÷ rapport — la zone des
sources serrées, précisément celle où 0,70 se voit. Une source riche retombe
au palier. `convert_h264` est activé dans tous les presets.

---

## 10. Plage dynamique : Dolby Vision, HDR10, SDR

- **Dolby Vision → HDR10 dans tous les presets** : un téléviseur qui ne lit
  pas le Dolby Vision lit le HDR10. Un
  profil 5, dont l'image est stockée dans un espace de couleur propre à Dolby,
  passe par `libplacebo`, qui applique les métadonnées (RPU) : sans lui, il
  sortirait vert et violet.
- **Pas de H.264 en HDR** : NVENC n'encode pas le H.264 en 10 bits, et la
  courbe PQ sur 256 niveaux crée du banding. Un H.264 choisi sur une source
  HDR sort en SDR.
- **Tone mapping vers le SDR sur la carte graphique** (v0.9.3.19) :
  `libplacebo`, courbe BT.2390, RPU appliqué pour un Dolby Vision, à la place
  du filtre processeur (courbe Hable), gardé en repli. Comparé sur trois
  planches (une mire HDR10, une scène de nuit 4K en HDR10, une scène très
  sombre en Dolby Vision) : BT.2390 rend des tons moyens plus lumineux et plus
  saturés, là où Hable assombrit ; quasi identique dans le très sombre.
  Validé à l'œil par l'utilisateur.

---

## 11. Les presets qui en découlent

Le niveau (basic / standard / high) est choisi au lancement, comme
l'agrandissement et la suppression des sources ; les presets portent les
trois niveaux.

| Preset | 1080p | 4K | 4K source | 720p (H.264) |
|---|---|---|---|---|
| Série | 2 000 / 2 500 / 3 500k | — | → 1080p | 1 500 / 2 000 / 2 500k |
| Série 4K | 2 000 / 2 500 / 3 500k | 4 000 / 6 000 / 8 000k | gardée | 1 500 / 2 000 / 2 500k |
| Film 1080p | 2 000 / 3 500 / 5 000k | — | → 1080p | 2 000 / 3 000 / 4 000k |
| Film 4K | 2 000 / 3 500 / 5 000k | 4 000 / 8 000 / 12 000k | gardée | 2 000 / 3 000 / 4 000k |
| Video Basic | 2 000k, `fast`, un seul niveau | — | → 1080p | 1 500k |
| Anime (à venir, § 12) | 2 000 / 2 500 / 3 500k | — | → 1080p | 1 500 / 2 000 / 2 500k |

Communs : `medium` en basic et standard, `slow` en high ; Dolby Vision →
HDR10 ; `convert_h264`. Les séries se placent un cran sous les films, par
choix de l'utilisateur : en 1080p, le standard série (2 500k) est entre le
basic et le standard film ; les paliers 4K des séries n'ont **pas été
mesurés** à part, ils suivent la même logique.

Récapitulatif des règles :

| Situation | Débit cible |
|---|---|
| Source au-dessus de la cible + 10 % (hors H.264 converti) | le palier de sa définition |
| 4K ramenée en 1080p | `min(palier ; max(2 000k ; 0,85 × source))` |
| SD (≤ 576 lignes) agrandie, si choisi | 2 500k |
| 720p (jamais agrandie), et SD non agrandie | palier 720p, en H.264 |
| H.264 ≥ 1080p, `convert_h264`, source ≥ 3 000k | `min(palier ; max(0,70 s ; min(0,85 s ; 4 250k)))` |
| H.264 sous 3 000k | gardé tel quel |

Hors conversion H.264, une source sous la cible + 10 % n'est pas réencodée
pour son seul débit : la tolérance évite de réencoder un HEVC pour quelques
pourcents d'octets.

Ordre de grandeur, vidéo seule, film de 2 h : 2 000k ≈ 1,8 Go ; 3 500k
≈ 3,2 Go ; 5 000k ≈ 4,5 Go ; 8 000k ≈ 7,2 Go ; 12 000k ≈ 10,8 Go.

---

## 12. Profil Anime

### 12.1 Question

L'utilisateur encodait l'animation à 2 000 ou 2 200k, sans mesure. Un profil
Anime doit-il avoir ses propres paliers ? L'animation passe pour facile à
compresser (aplats, peu de détail fin), mais ses dégradés trahissent un débit
trop bas par du **banding** que le VMAF voit mal.

### 12.2 Méthode et sources

Méthode des paliers 1080p (§ 4) et 720p (§ 6), même encodage, références sans
perte tirées de la source (4K HDR10 réduites en 1080p sans perte, comme au
§ 7). En plus du VMAF : **CAMBI**, le détecteur de banding de libvmaf,
calculé en 8 bits sur l'encodage (une source 8 bits passée en 10 bits montre
ses marches de 8 bits comme du banding : 3,85 en 10 bits, 1,30 en 8 bits sur
la même référence).

Banc **resserré pour tenir en une heure** : extraits de 30 s pris au début de
la minute la plus lourde (carte de débit et de luminance par fenêtre de 60 s,
hors génériques), plus une scène sombre pour les quatre sources les plus
riches ; VMAF et CAMBI sur une image sur deux ; débits 1 200, 1 500, 2 000,
2 200, 2 500, 3 500k en 1080p, 1 000 à 3 000k en 720p.

| Id | Description | Définition, codec | Débit vidéo | Famille | Extraits |
|---|---|---|---|---|---|
| P1 | WEB, épisode de série d'animation japonaise | 1080p, H.264 | 2,7 Mb/s | 2D (témoin) | lourd |
| P2 | WEB, épisode de série d'animation américaine, bruit vidéo ajouté | 1080p, H.264 | 6,1 Mb/s | 2D | lourd, sombre |
| P3 | WEB-DL, épisode de série, scope | 1920×816, H.264 | 8,3 Mb/s | 2D | lourd, sombre |
| P4 | BluRay, long métrage des années 1980, grain pellicule | 1920×1040, H.264 | 5,8 Mb/s | grain | lourd, sombre |
| P5 | BluRay réencodé, long métrage des années 1980 | 1488×1080, HEVC 8 bits | 2,6 Mb/s | 2D (témoin) | lourd |
| P6 | WEB, épisode de série en images de synthèse | 1080p, HEVC Main 10 | 2,0 Mb/s | 3D (témoin) | lourd |
| P7 | HDLight réencodé, film en images de synthèse | 1920×816, H.264 | 2,5 Mb/s | 3D (témoin) | lourd |
| P8 | WEB, film en images de synthèse | 1080p, H.264 | 4,6 Mb/s | 3D | lourd, sombre |
| P9 | BluRay UHD remux, épisode de série, peinture numérique, HDR10 | 2160p, HEVC Main 10 | 92,8 Mb/s | 2D | lourd |
| P10 | WEBRip 4K réencodé, film 2D texturé, HDR10 | 3840×1606, HEVC Main 10 | 3,1 Mb/s | grain | lourd |
| P11 | UHD réencodé, film 2D, HDR10 | 3840×1920, AV1 | 5,6 Mb/s | 2D | lourd |
| P12 | WEB-DL 720p, film en volume animé | 1280×720, H.264 | 5,0 Mb/s | 720p | lourd |
| M | (§ 2.5) DVDRip, épisode de dessin animé | SD 544×448 | 1,0 Mb/s | SD | lourd |

Écartées : un BluRay déjà réencodé par IRIS, deux épisodes WEB HEVC à 1,5 et
2,2 Mb/s (trop serrés pour servir de référence), un DVDRip en images de
synthèse et les seconds épisodes de P1 et P2 (temps de banc).

### 12.3 Mesures 1080p

![Profil Anime, 1080p](img/paliers_anime_fr.svg)

Moyenne des extraits par famille : 2D numérique (P1, P2, P3, P5, P9, P11 ;
8 extraits), grain ou 3D (P4, P6, P7, P8, P10 ; 7 extraits).

| Cible | 2D : VMAF moyen | 2D : 1 % des pires | Grain/3D : VMAF moyen | Grain/3D : 1 % des pires |
|---|---|---|---|---|
| 1 200k | 93,29 | 78,07 | 79,65 | 60,04 |
| 1 500k | 94,59 | 81,20 | 82,75 | 63,56 |
| 2 000k | 95,90 | 85,29 | 86,95 | 70,33 |
| 2 200k | 96,21 | 86,60 | 88,05 | 72,21 |
| 2 500k | 96,57 | 87,63 | 89,51 | 74,90 |
| 3 500k | 97,32 | 90,21 | 92,79 | 80,76 |

- **2D numérique** : coude à 2 000k (+1,3 point de 1 500 à 2 000k, puis
  +0,3 par palier de 200 à 300k). 2 200k ne rapporte que 0,3 point de plus
  que 2 000k.
- **Grain ou 3D** : pas de coude jusqu'à 3 500k (+3,3 points de 2 500 à
  3 500k). Ces sources sont plus exigeantes que les films du § 4 : au
  1er centile, une scène d'action en 3D (P8) n'atteint que 64,5 à 3 500k.
- **CAMBI** reste faible et quasi insensible au débit : de 1,2 à 1,6 en
  moyenne de 1 200 à 3 500k ; au plus 4,0 à 1 200k et 3,5 à 3 500k (P3,
  scène lourde). L'encodage en 10 bits protège les dégradés.

### 12.4 À l'œil

- **P1, scène lourde** (trame en points sur un effet lumineux) : la trame
  s'empâte par plaques à 1 500k, à 2 000k comme à 2 500k ; pas d'écart net
  entre ces trois débits.
- **P2, scène sombre** (bruit façon VHS par-dessus le dessin) : le bruit
  disparaît à 2 000k comme à 2 500k ; traits et aplats intacts.
- **P8, scène lourde** (flammes en images de synthèse) : texture empâtée à
  2 000k ; à 3 500k, indiscernable de la référence.

### 12.5 Mesures 720p

Quatre extraits, sortie H.264 (VMAF des images vues en 1080p) :

| Extrait | 1 000k | 1 500k | 2 000k | 3 000k |
|---|---|---|---|---|
| P2 réduite en 720p | 91,79 | 96,30 | 97,74 | 98,74 |
| P4 réduite en 720p | 74,94 | 79,57 | 82,68 | 86,52 |
| P12 (720p natif) | 93,20 | 94,54 | 95,16 | 95,61 |
| M (SD natif) | 80,66 | 89,03 | 93,96 | 98,70 |

La 2D plie entre 1 500 et 2 000k ; le volume animé est au plateau dès
1 500k ; la SD bruitée et le grain pellicule montent encore à 3 000k.

### 12.6 Décision

| Niveau | 1080p | 720p (H.264) |
|---|---|---|
| basic | **2 000k** — coude de la 2D numérique | **1 500k** |
| standard | **2 500k** — marge sur les pires images de la 2D (+2,3 points) | **2 000k** |
| high | **3 500k** — sources à grain et 3D | **2 500k** |

Ce sont les paliers du profil Série (§ 11) : la mesure ne justifie pas de
paliers propres à l'animation. Le profil Anime se distinguera par d'autres
réglages, pas par ses débits. Un film en images de synthèse relève du profil
Film. Retenu par l'utilisateur le 2026-12-04.

---

## 13. Limites et questions ouvertes

- **Peu de sources par cas** (deux à cinq films, deux à six extraits) : les
  courbes situent les choix, elles ne les prouvent pas pour tous les films.
- **Sources fabriquées** pour combler les trous (x264 `slow`, 720p réduites
  proprement) : plus faciles qu'un encodage de plateforme ou qu'une vraie
  720p. Les sources réelles servent de contrôle.
- **Planches jugées par un seul relecteur**, sur un écran non calibré ; un
  défaut de mouvement ne dure que quelques images.
- **Une seule carte** (NVIDIA, NVENC) : QSV, AMF, VideoToolbox ou un encodeur
  logiciel n'auront pas exactement les mêmes courbes.
- **HDR et VMAF** : le modèle voit mal les défauts d'un signal PQ ; les
  décisions HDR reposent sur l'œil.
- **Conversion H.264 en SDR seulement** (le H.264 HDR est rare).
- **Profil Anime** (§ 12) : banc resserré (extraits de 30 s, une image sur
  deux, une seule minute pour la plupart des sources) ; quatre sources déjà
  serrées (2 à 2,7 Mb/s) servent de témoins ; CAMBI sans seuil de visibilité
  établi ici, lu en relatif.
- **Non mesurés** : paliers 4K des séries ; animation et grain pellicule fort
  en 4K gardée en 4K ; vitesse comparée `fast` / `medium` (mesure bruitée).
- **Ouvert** : abaisser le rapport de réduction 4K vers 0,75 demanderait une
  planche à 0,75 sur la scène d'eau de K.

---

## 14. Reproduire les mesures

Les scripts et les résultats bruts sont hors du dépôt public
(`resources_files/bancs/`, avec les sources).

| Étape | Script | Résultats |
|---|---|---|
| Réglages NVENC (§ 3) | `banc.py` | — (non conservés) |
| Paliers 1080p et 4K HDR (§ 4, § 5) | `banc.py`, `banc4k.py`, `carte.py` | `resultats.jsonl`, `resultats4k.jsonl` |
| Paliers SDR 1080p et 4K (§ 4, § 5) | `banc_sdr.py`, `banc4k_sdr.py`, `tos4k.sh` | `resultats_sdr.jsonl`, `resultats4k_sdr.jsonl` |
| Paliers 720p (§ 6) | `banc_720p.py` | `720p.jsonl` |
| Réduction 4K (§ 7) | `carte_reduc.py`, `banc_reduc.py` | `reduc.jsonl` |
| Agrandissement (§ 8) | `banc_agrandi.py`, `banc_sd.py` | `agrandi.jsonl`, `sd.jsonl` |
| Conversion H.264 (§ 9) | `banc_h264.py`, `banc_h264_fab.py` | `h264.jsonl`, `h264_fab.jsonl` |
| Profil Anime (§ 12) | `banc_anime.py` (étapes `carte`, `refs`, `1080`, `720`) | `anime_carte.json`, `anime_refs.json`, `anime_1080.jsonl`, `anime_720.jsonl` |
| Planches | `vignettes.py` | PNG, non publiés |
| Courbes | `courbes_doc.py`, `courbes_h264.py`, `courbes_conception.py` | `docs/img/*.svg` |

Les règles sont dans `core/decision.py` (`cible_reduction_4k`,
`cible_conversion_h264`, `RATIO_*`, `PLANCHER_*`, `DEBIT_UPSCALE_SD_KBPS_DEFAUT`) ;
les paliers dans `data/profiles.default.toml`.

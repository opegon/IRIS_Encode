# Rapport — Conversion H.264 → HEVC : quel rapport de débit ?

**Date** : 2026-11-29 · **Projet** : IRIS Encode v0.9.3.x · **Suivi** : IE-202 (livré), IE-207 (débits des profils)
**Statut** : mesures terminées, **décision à prendre** (§ 7). Rapport daté : il ne se réécrit pas.

Les sources sont désignées par leur type, jamais par leur titre.

---

## 1. La question

Cas type : une vidéo **H.264 1080p à 4 000k**. Avec les paliers 1080p retenus
le 2026-11-29 (basic 2 000k, standard 3 500k, high 5 000k), le code actuel
(`core/decision.py`, `cible_conversion_h264` et CAS 1) décide :

| Profil | Ce qui se passe | Sortie |
|---|---|---|
| basic (2 000k) | 4 000 > 2 200 (palier + 10 %) : réencodé au palier | HEVC 2 000k |
| standard (3 500k) | 4 000 > 3 850 : réencodé au palier | HEVC **3 500k** (−12 %) |
| high (5 000k) | sous le palier : conversion si `convert_h264`, à 0,70 × source | HEVC 2 800k (−30 %), sinon gardé |

**Discontinuité** : le CAS 1 ignore le codec. En standard, un H.264 à 3 800k
(sous la tolérance) sort à 2 660k ; un H.264 à 4 000k sort à 3 500k — 5 % de
source en plus, 32 % de sortie en plus.

![Règle actuelle et règle proposée](resources_files/bancs/resultats/h264_regle_fr.svg)

Correction envisagée : `cible = min(palier ; r × source)` pour tout H.264
quand `convert_h264` est actif, au-dessus comme au-dessous du palier. Le
rapport **r** (0,70 aujourd'hui) avait été **choisi** le 2026-11-16, pas
mesuré. L'utilisateur a demandé de le **mesurer d'abord, en restant
conservateur**.

## 2. Méthode

- **Référence** : la source H.264 elle-même, décodée sans perte (FFV1). On ne
  peut pas faire mieux que la source : la mesure dit ce que la conversion
  retire.
- **Encodage** : `hevc_nvenc -preset medium -profile:v main10`, règle de débit
  d'IRIS (VBR, `maxrate` 1,5 × cible, `bufsize` 3 × cible), RTX A4500, ffmpeg
  n8.1.3 — les réglages des bancs de paliers.
- **Rapports** : 0,85 / 0,70 / 0,55 du débit source.
- **Cible fixée sur le débit moyen du film** (ce qu'IRIS lit), pas sur celui de
  l'extrait : la scène la plus lourde ne reçoit que le budget moyen, comme
  dans un encodage du film entier. C'est le cas défavorable, donc la lecture
  conservatrice.
- **Extraits** : 60 s par extrait, choisis hors 5 premières et 5 dernières
  minutes. Pour chaque film : la minute au débit H.264 le plus haut (scène la
  plus complexe) et la minute médiane.
- **Mesure** : VMAF (`vmaf_v0.6.1`) moyen et **1er centile** (les 1 % pires
  images). Puis **planches à l'œil** sur la pire image de chaque série :
  zone agrandie × 2, vue normale et « ombres relevées » (diagnostic).
- **Critère, fixé avant les planches** : retenir le rapport le plus bas qui ne
  montre **aucun défaut visible sur aucune planche** ; sinon 0,85.

## 3. Sources

| Id | Type | Débit vidéo moyen | Extraits |
|---|---|---|---|
| A | WEB-DL 1080p (2,39:1) H.264, grain pellicule marqué | 10 022k | lourd (14 148k), médian (10 442k) |
| B | WEB 1080p H.264, débit quasi constant | 4 971k | lourd (5 055k), médian (4 979k) |
| C | WEB 1080p H.264, débit serré | 2 861k | lourd (5 060k), médian (2 608k) |
| D | WEB 1080p H.264, débit constant | ≈ 5 000k (extraits 4 975 à 5 057k) | 3 extraits (banc du 2026-11-28) |
| E | WEB-DL 1080p (2,39:1) H.264 | ≈ 7 Mb/s (extraits 5 997 à 10 144k) | 3 extraits (banc du 2026-11-28) |
| F3, F4, F5 | **fabriquées** : x264 `slow` 2 passes à 3 000 / 4 000 / 5 000k, depuis 2 extraits de A et 2 de E | 3 / 4 / 5 Mb/s | 4 par débit |

Aucune source réelle n'était disponible entre 3 et 5 Mb/s au départ : les F
reproduisent la fabrication d'une release. Elles diffèrent d'un H.264 de
plateforme (encodeur et réglages inconnus) ; C et B servent de contrôle réel.

## 4. Résultats VMAF

Chaque point est le **pire extrait** de la source à ce rapport (enveloppe
basse).

![VMAF 1er centile](resources_files/bancs/resultats/h264_p1_fr.svg)

![VMAF moyen](resources_files/bancs/resultats/h264_moyen_fr.svg)

1er centile (pire extrait) :

| Source | ×0,85 | ×0,70 | ×0,55 | Perte 0,85 → 0,70 |
|---|---|---|---|---|
| A, 10 Mb/s | 86,3 | 85,0 | 83,8 | −1,3 |
| B, 5 Mb/s | 94,0 | 93,5 | 92,6 | −0,5 |
| C, 2,9 Mb/s | 89,7 | 88,4 | 86,5 | −1,3 |
| F5 | 89,3 | 88,4 | 86,6 | −0,8 |
| F4 | 89,3 | 89,0 | 85,1 | −0,3 |
| F3 | 88,6 | **84,4** | **78,4** | **−4,2** |

Banc du 2026-11-28, même lecture (débit cible ÷ débit de l'extrait) : D à
×0,70 → 96,2–96,6 de moyenne, 91,9–93,3 au 1er centile ; E à ×0,35–0,58 →
95,8–96,5, 89,5–93,7.

- **Plus la source est serrée, plus 0,85 → 0,70 coûte** : quasi rien à
  4-5 Mb/s, plus de 4 points au 1er centile à 3 Mb/s, et une cassure nette à
  0,55 (−6 de plus).
- La moyenne bouge peu (≤ 1 point de 0,85 à 0,70 partout) : c'est le
  1er centile, et l'œil, qui tranchent.
- A est bas à tous les rapports : sa scène lourde est sombre et très
  granuleuse ; ce que VMAF y compte comme perte est le grain (§ 5).

## 5. Contrôle à l'œil

| Planche | Contenu | ×0,85 | ×0,70 | ×0,55 |
|---|---|---|---|---|
| A-1 | intérieur sombre, grain pellicule | grain un peu atténué | grain plus atténué, **aucun bloc** | grain presque parti (aplat), aucun bloc |
| B-1 | cravate et écharpe à motifs fins | ≈ source | motif à peine adouci | — |
| B-2 | texte sur un écran | ≈ source | — | lisible, un peu plus doux, aucun bloc |
| C-1 | tapis de feuilles, caméra en mouvement | ≈ source | **perte nette** : feuilles empâtées, trame de la toile perdue, début d'aquarelle | **bouillie** |
| C-2 | branches nues devant une façade, maille | ≈ source | branches continues, un peu plus douces | **défaut** : branches en escalier, blocs, maille lissée |
| F3-1 | écran cathodique, motif filaire pointillé sur noir | pointillés un peu adoucis, structure intacte | **défaut** : pavés dans le noir, pointillés en traînées | macroblocs, lignes cassées |
| F3-2 | broussailles en plein jour | ≈ source | brindilles adoucies, légère aquarelle | — |
| F4-1 | écran cathodique (même scène) | ≈ source | pointillés bavés, début de blocs | — |

- **0,85 : aucun défaut sur aucune planche.** Au pire un léger adoucissement
  des détails les plus fins (pointillés sur noir à 3 Mb/s, grain).
- **0,70 : défauts visibles sur les sources ≤ 4 Mb/s** (C-1, F3-1, F4-1),
  invisibles sur les sources ≥ 5 Mb/s.
- **0,55 : défauts nets** dès que la source est serrée.
- La menace est la **texture fine en mouvement** (feuillage, filaire), comme
  pour les paliers SDR ; sur les sources riches, seulement le grain.

## 6. Ce que le rapport change vraiment

Avec la règle `min(palier ; r × source)`, une source riche retombe de toute
façon au palier. Le rapport ne joue que **entre le plancher (2 500k) et
palier ÷ r** :

| Profil | Palier | Zone où r compte (r = 0,85) | (r = 0,70) |
|---|---|---|---|
| basic | 2 000k | aucune (0,85 × 2 500 > 2 000 : tout H.264 ≥ 2 500k va au palier) | aucune |
| standard | 3 500k | 2 500 → 4 118k | 2 500 → 5 000k |
| high | 5 000k | 2 500 → 5 882k | 2 500 → 7 143k |

C'est **précisément la zone des sources serrées**, celle où 0,70 se voit. Le
rapport conservateur ne coûte donc presque rien sur les sources riches.

Gain de place à 0,85 : 15 % de la vidéo, au prix d'une génération de perte
(adoucissement léger, § 5). Sur une source à 2,9 Mb/s, la sortie fait
≈ 2 400k.

## 7. Recommandation et décisions à prendre

**Recommandé** : `r = 0,85`, appliqué par la règle continue
`cible = min(palier ; 0,85 × source)` à tout H.264 ≥ 1080p quand
`convert_h264` est actif (supprime le saut du § 1).

Décisions de l'utilisateur :

1. **Le rapport** : 0,85 (recommandé) ; ou un rapport selon le débit source
   (0,70 au-dessus de ≈ 5 Mb/s, 0,85 en dessous) — gain marginal, puisque les
   sources riches vont au palier (§ 6), pour une règle plus compliquée.
2. **La règle continue** au-dessus du palier (correction du saut) : oui / non.
3. **Le plancher de 2 500k** : le garder ? À 0,85, un H.264 à 2 500k sort à
   2 125k (−15 %) ; le relever (3 000k ?) éviterait une génération de perte
   pour un gain faible. Non mesuré séparément ; les sources à 2,9-3 Mb/s
   tiennent à 0,85.
4. **`convert_h264` par défaut** dans les profils fournis (aujourd'hui
   seulement sur les plus récents ; à harmoniser avec IE-208).

## 8. Limites

- Trois sources réelles nouvelles (une seule sous 4 Mb/s) et deux du banc
  précédent ; deux extraits par source.
- Sources fabriquées : x264 `slow` 2 passes, pas un encodeur de plateforme.
- Planches sur la pire image de chaque série, à l'œil d'un seul relecteur
  (Claude), écran non calibré ; le défaut de C-1 ne dure que le mouvement.
- SDR seulement : aucune source H.264 HDR (le H.264 HDR est rare ; IRIS ne
  produit pas de H.264 HDR).
- Les planches de B montrent un logo de chaîne : à ne pas publier telles
  quelles.

## 9. Fichiers

- Relevé de travail (titres, correspondance des planches, reprise) :
  `wiki/raw/2026-11-29-conversion-h264-hevc.md`.
- Scripts : `resources_files/bancs/scripts/banc_h264.py`, `banc_h264_fab.py`,
  `vignettes.py` (mode `h264`), `courbes_h264.py` (SVG, `fr` / `en`).
- Données : `resources_files/bancs/resultats/h264.jsonl`, `h264_fab.jsonl`,
  `resultats_sdr.jsonl` ; courbes `h264_*_{fr,en}.svg` ; planches
  `resources_files/bancs/scripts/planches/h264_*.png`.

## 10. Complément du même jour : le plancher

Décidé entre-temps : rapport 0,85 sous 5 Mb/s et 0,70 au-dessus, lissé
(`min(palier ; max(0,70 × s ; min(0,85 × s ; 4 250k)))`), règle continue,
`convert_h264` activé dans les profils livrés. Restait le plancher (débit
source sous lequel un H.264 est gardé tel quel, 2 500k aujourd'hui).

Banc : sources fabriquées (même méthode qu'en § 3) à 2 000 et 2 500k, HEVC à
0,85. VMAF moyen (1er centile) :

| Source | F-lourd | F-médian | E-clair | E-moyen |
|---|---|---|---|---|
| 2 000k → 1 700k | 96,16 (90,15) | 95,58 (**80,68**) | 94,74 (85,90) | 95,72 (92,42) |
| 2 500k → 2 100k | 96,29 (90,07) | 96,44 (**84,90**) | 95,67 (88,04) | 96,04 (93,22) |
| 2 750k → 2 300k | 96,33 (89,40) | 96,71 (**86,35**) | 96,01 (88,68) | 96,14 (93,51) |
| 3 000k → 2 600k | 96,43 (89,26) | 97,10 (88,61) | 96,49 (89,78) | 96,35 (93,91) |

À l'œil, pire image (motif en pointillés d'écrans cathodiques, celle de
F3-1) : à 3 000k → 2 600k, points un peu moins nets, motif conservé ; à
2 750k → 2 300k (passe de vérification demandée), traînées verticales déjà
visibles sur une partie de la sphère droite, moins qu'à 2 500k ; à
2 500k → 2 100k, une partie des rangées de points se fond en traînées
verticales ; à 2 000k → 1 700k, le motif part en traînées sur une bonne
moitié de la zone. Branchages fins (E-clair) : ≈ source à 2 750k, un peu plus doux à 2 500k,
brindilles en partie perdues à 2 000k.

Gain à 0,85 : 15 % du débit, soit ≈ 375k pour une source à 2 500k
(≈ 340 Mo sur 2 h).

Lecture : sous 3 Mb/s, la perte devient visible sur le contenu le plus
difficile, pour un gain de quelques centaines de mégaoctets par film. La
source réelle C (2 861k en moyenne) passait pourtant sans défaut visible à
0,85 (C-1, C-2) : la frontière est entre 2,5 et 3 Mb/s, pas nette.
Recommandation conservatrice : **plancher à 3 000k**. Conséquence : une
source comme C n'est plus convertie (≈ 430k de gain abandonné).

**Décision de l'utilisateur : plancher à 3 000k.**

La passe à 2 750k le confirme : le défaut du motif en pointillés y est déjà
présent ; 2 750k n'est pas un compromis sans perte.

Planches : `h264_x{2k,2.5k,2.75k,3k}_pb_median_*_i847.png`,
`h264_x{2k,2.5k,2.75k}_redux_clair_*_i229.png`.

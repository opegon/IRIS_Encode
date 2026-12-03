# Suivi : palier « basic » et généralisation SDR/HDR — 2026-11-28

**Note de travail en cours**, tenue au fil de la session pour pouvoir reprendre
si elle se coupe. Elle se fige (et se renomme en relevé) quand la série est finie.

Question de l'utilisateur : après les paliers « standard », trouver le palier
bas (« basic ») qui minimise la taille sans « bouillie de pixels », en acceptant
une perte dans les zones sombres ; puis vérifier qu'un profil unique pour tout
fichier (IRIS choisit le débit sur la seule hauteur, `core/profiles.py:113`
`bitrate_for_height`) convient aussi au SDR.

Toujours `hevc_nvenc -preset medium -profile:v main10`, règle de débit IRIS
(`-b:v C -maxrate 1,5C -bufsize 3C -rc vbr`), extraits de 60 s, RTX A4500,
ffmpeg BtbN n8.1.3.

## Décisions retenues (non appliquées aux profils)

**1080p, échelle retenue le 2026-11-29 (SDR et HDR) : basic 2 000k,
standard 3 500k, high 5 000k.** Le basic est « économique sans défaut
visible » (2 000k ≈ 3 500k sur les planches, sortie du coude) plutôt qu'un
plancher ; 1 500k reste le plancher mesuré (défauts ponctuels sur mouvement
fin en SDR), écarté. 2 200k écarté : +0,16 VMAF moyen sur 2 000k. 5 000k sert
les sources détaillées (+2,7 pires images sur master SDR) ; 8 000k n'apporte
plus que 0,5-0,8 point pour +60 % de taille.

| | Basic | Standard | High |
|---|---|---|---|
| 1080p (SDR et HDR) | **2 000k** | **3 500k** | **5 000k** |
| 4K (SDR et HDR) | **4 000k** | **8 000k** | **12 000k** |

4K retenu le 2026-11-29 après planches 8 000k contre 4 000k (ci-dessous) ;
3 000k reste le plancher mesuré, écarté comme 1 500k en 1080p.

Un seul chiffre par définition, SDR et HDR confondus : pas de débits séparés
selon la plage dynamique. Courbes : `resources_files/bancs/resultats/courbes_debit.html`
(publiée en artifact).

4K, même exercice (2026-11-29, **vérifié et retenu**) :
basic 4 000k / standard 8 000k / high 12 000k (rapport 4K/1080p ≈ 2 vu sur
planches ; 3 000k redevient le plancher).

Master 4K SDR, VMAF 4K moyen (1er centile) : 4 000k jour 93,49 (79,87),
sombre 92,65 (71,78) ; 12 000k jour 95,68 (82,92), sombre 96,78 (85,24).
De 8 000 à 12 000k : +1,0 (jour) et +5,1 (sombre) sur le 1er centile.

Planches 8 000k contre 4 000k :

| Extrait (image) | 4 000k à l'œil |
|---|---|
| master SDR jour (913, filaire) | ≈ 8 000k : traits continus, fond un peu plus doux |
| master SDR sombre (115, bruit CG) | blocs le long des arêtes, moindres qu'à 3 000k ; le bruit est perdu aussi à 8 000k |
| WEB HDR sombre (292, rideau) | ≈ 8 000k, grain un peu lissé |
| WEB HDR clair (1240, brume) | ≈ 8 000k |

4 000k tient le critère « sans défaut visible » hors bruit CG extrême.

Historique : basic 1080p d'abord retenu à 1 500k (HDR puis SDR, 2026-11-28).

« On verra si on l'applique après » (utilisateur). À confirmer en SDR avant
toute modification. Le palier 1 500k n'existe pas dans la liste 1080p de
`profile_form` (2 000k minimum) : l'appliquer demande de l'y ajouter.

## HDR : mesures VMAF vers le bas

Extraits *Blade Runner 2099* S01E02 (DV P5 → HDR10 par `libplacebo`), mêmes que
[[2026-11-26-vmaf-debits]] et [[2026-11-28-vmaf-debits-4k]].

**1080p** (modèle `vmaf_v0.6.1`), VMAF moyen (1er centile) :

| Extrait | 1 800k | 1 500k | 1 200k | 1 000k |
|---|---|---|---|---|
| br_sombre | 94,87 (86,56) | 94,45 (86,37) | 94,02 (86,02) | 93,57 (85,13) |
| br_sombre2 | 95,78 (92,69) | 95,26 (91,58) | 94,81 (90,68) | 94,03 (88,51) |
| br_moyen | 96,14 (90,55) | 95,57 (89,25) | 94,80 (87,99) | 93,90 (85,51) |
| br_clair | 94,55 (89,38) | 94,10 (87,84) | 93,65 (87,19) | 93,04 (84,72) |

Pente douce jusqu'à 1 000k : **VMAF ne voit pas la bouillie en HDR 1080p**.
L'œil la voit (planches ci-dessous). Seuil VMAF fixé avant mesure (moyenne ≥ 93,
1er centile ≥ 85, sombre ≥ 80) : il aurait retenu 1 000-1 200k, trop bas.

**4K** (modèle `vmaf_4k_v0.6.1`), VMAF moyen (1er centile), débit obtenu :

| Extrait | 2 500k | 2 000k | 1 500k |
|---|---|---|---|
| br_sombre | 93,78 (85,40) +13 % | 92,95 (85,39) +12 % | 91,28 (**74,41**) +10 % |
| br_sombre2 | 94,95 (90,12) +20 % | 93,92 (88,37) +20 % | 91,70 (80,58) +32 % |
| br_moyen | 95,06 (88,50) +21 % | 93,82 (86,41) +22 % | 91,14 (80,00) +27 % |
| br_clair | 93,78 (84,01) +12 % | 92,90 (80,63) +15 % | 91,67 (**70,68**) +21 % |

Cassure à 1 500k (1er centile −10 points), et NVENC ne tient plus la cible
sous 2 500k (+10 à +32 %).

## HDR : contrôle à l'œil (planches)

Planche : référence / standard / basic, vue normale (tone mapping BT.709 par
`libplacebo`) et « ombres relevées » (gamma 2,6, diagnostic). Image retenue :
celle où le basic perd le plus de VMAF face au standard, hors quart le plus
sombre et hors 3 premières secondes (mise en route du contrôle de débit) ;
zone : case 4 × 3 où l'écart de luminance basic/référence est maximal.
1080p agrandi × 2, 4K à 1:1 (même portion d'image, même taille à l'écran).

| | Sombre (image 79, ouvrier) | Clair (image 409, rambarde) |
|---|---|---|
| 1080p 2 000k | ≈ 3 500k | ≈ 3 500k |
| 1080p **1 500k** | lissé, visage cireux, lisible | légèrement mou |
| 1080p 1 000k | **bouillie** : empâté, marches, blocs | aplats, mou |
| 4K **3 000k** | lissé, lisible, aucun bloc | structure intacte, grain perdu |
| 4K 2 000k | début de bouillie, blocs sur la lampe | diagonales empâtées, taches |
| 4K 1 500k | macroblocs | macroblocs, même en scène claire |

Rapport 4K/1080p ≈ 2 à chaque niveau.

Pièges du script de planche, corrigés : `blend` à deux entrées sans
`setpts=N` n'apparie pas les images (écart nul) ; `scale` vers 4 × 3 en
`gray16le` rend des zéros (somme par case faite en Python).

## SDR : en cours

**1080p** — *Everything Everywhere All at Once* (France.TV WEB, H.264, débit
**constant 5 Mb/s** : source déjà lissée, score du standard flatté) et
*Redux Redux* (WEB-DL H.264 1920×800, 2,8-10 Mb/s variable, plus fiable).
Extraits choisis sur luminance des images clés (`carte` par fenêtres de 60 s) :
eeaao sombre 2160 s / moyen 2400 s / clair 1140 s ; redux sombre 3060 s /
moyen 4500 s / clair 3480 s. Débits : 3 500, 2 500, 2 000, 1 500, 1 200, 1 000k. **Banc complet** (36
points, `resultats_sdr.jsonl`). VMAF moyen (1er centile) :

| Extrait | 3 500k | 2 000k | 1 500k | 1 200k | 1 000k |
|---|---|---|---|---|---|
| eeaao_sombre | 96,64 (93,32) | 95,61 (92,40) | 94,95 (91,25) | 94,04 (89,38) | 93,12 (87,38) |
| eeaao_moyen | 96,58 (91,92) | 95,39 (88,32) | 94,61 (85,35) | 93,43 (**76,89**) | 92,50 (73,34) |
| eeaao_clair | 96,24 (93,29) | 94,77 (90,80) | 93,82 (89,32) | 92,80 (87,79) | 91,89 (86,59) |
| redux_sombre | 95,97 (93,71) | 95,01 (91,89) | 94,62 (91,03) | 94,20 (89,65) | 93,85 (88,78) |
| redux_moyen | 95,81 (92,96) | 94,76 (91,23) | 94,24 (90,13) | 93,76 (89,30) | 93,19 (88,18) |
| redux_clair | 96,50 (89,49) | 94,41 (84,45) | **92,83 (80,72)** | 91,24 (76,81) | 89,28 (72,99) |

(2 500k : voir le .jsonl.) Débit obtenu : +2 à +14 % de la cible.
- En SDR, ce sont les scènes **claires et détaillées** qui cèdent ; les
  sombres tiennent jusqu'à 1 000k (inverse du HDR).
- À 1 500k, 1er centile au pire 80,7 (redux_clair), contre 86,4 au pire en
  HDR : le SDR est plus exigeant au bas de l'échelle, mais 1 500k reste au
  seuil de 80 fixé avant mesure.
- Cassure sous 1 500k : eeaao_moyen 85,4 → 76,9 de 1 500 à 1 200k.
- Verdict VMAF provisoire : 1 500k tient en SDR 1080p, sans marge.

Planches SDR 1080p à 1 500k (contre 3 500k) :

| Extrait (image) | À l'œil |
|---|---|
| redux_sombre (117, visage) | tient : un peu plus doux, grain perdu, aucun bloc |
| eeaao_sombre (961, mur uni) | peu parlant ; la source à 5 Mb/s porte déjà ses blocs, lissés aux deux débits |
| eeaao_clair (1109, tricot, colliers) | maille lissée, perles un peu molles : acceptable |
| redux_clair (211, broussailles) | **à la limite** : brindilles perdues, végétation en aquarelle |

| eeaao_moyen (697, vue de drone en mouvement) à 1 500k | **dégradé** : voiture bavée, rayures du parking en escalier, pelouse en blocs ; 3 500k ≈ référence |
| eeaao_moyen (697) à 1 200k | **bouillie** : macroblocs sur la pelouse et la voiture, contours déchirés |

En SDR, la menace est la texture fine et claire en **mouvement** (feuillage,
travelling aérien), pas le noir. Image 697 = pire image de l'extrait (VMAF
77,7 à 1 500k) : le défaut ne dure que les quelques images du mouvement rapide.
1 500k est le plancher en SDR 1080p, il casse ponctuellement sur le mouvement ;
2 000k pour de la marge. 1 200k exclu.
Restent (secondaires) : sombres à 1 000k (planches faites, non examinées).

**4K** — sources écartées : *Watchmen* 2160p (HDR10, 5,4 Mb/s), *Jurassic World
Rebirth* SDR 2160p (8 bits, **3,0 Mb/s** : trop compressé pour servir de
référence), *Master and Commander* 2160p (HDR10, réencodage IRIS `hevc_qsv`).
Retenue : *Tears of Steel* 4K, master Y4M non compressé de Xiph
(`https://media.xiph.org/tearsofsteel/tearsofsteel-4k.y4m.xz`, 71 093 657 840
octets, 4096×1714 24 i/s 4:2:0 8 bits). Extraits tos_jour 270 s et tos_sombre
600 s, réduits en 3840 px (lanczos), FFV1.
Le flux unique en tube était à 5 Mo/s ; en 8 morceaux parallèles (`curl -r`) :
73 Mo/s. Décompression ensuite bornée à ≈ 8 Mo/s par le tube MSYS de Git Bash
(aucune étape saturée), ≈ 2 h 15 pour 64 Go.

**4K SDR, banc complet** (12 points, `sdr/resultats4k_sdr.jsonl`, 2026-11-28
23 h 40 → 2026-11-29 0 h 41). Modèle 4K, VMAF moyen (1er centile) : voir le
.jsonl ; tos_jour 95,0 (81,9) à 8 000k, 92,6 (77,2) à 3 000k, 89,9 (72,8) à
2 000k. *Tears of Steel* est bien plus exigeant que *Blade Runner* (master
non compressé, détail CG fin) : les scores ne se comparent pas entre sources.

Modèle 4K, VMAF moyen (1er centile) :

| Extrait | 8 000k | 5 000k | 3 000k | 2 500k | 2 000k | 1 500k |
|---|---|---|---|---|---|---|
| tos_jour | 95,04 (81,90) | 94,10 (80,76) | 92,57 (77,18) | 91,61 (75,79) | 89,86 (72,78) | 85,70 (68,56) |
| tos_sombre | 95,45 (80,17) | 93,70 (75,64) | 91,45 (69,60) | 90,41 (66,45) | 88,50 (62,23) | 84,90 (54,29) |

Planches (8 000k contre basic) :

| | 3 000k | 2 000k |
|---|---|---|
| tos_jour (913, robot, filaire holographique) | **tient** : traits continus, un peu plus minces, fond lissé, aucun bloc | traits cassés et en escalier, blocs sur l'aplat rose |
| tos_sombre (115, robot blanc piqueté de bruit CG à fort contraste) | blocs le long des arêtes, bruit fondu en aplats | macroblocs, arêtes déchirées |

tos_sombre 115 est un cas extrême : le piqueté de bruit est perdu **même à
8 000k** (aplats blancs). Aucun débit raisonnable ne le garde ; 3 000k y
ajoute des blocs, 2 000k s'effondre.

Verdict 4K SDR : même seuil qu'en HDR, 2 000k casse, 3 000k tient sur du
contenu courant et ne cède que sur le bruit extrême. Le palier basic 4K de
3 000k vaut pour SDR et HDR.

## Où sont les choses

Copie durable (hors scratchpad) : `resources_files/bancs/` (non versionné) —
`scripts/` (banc.py, banc4k.py, carte.py, basic.py, vignettes.py, banc_sdr.py,
tos4k.sh), `resultats/` (resultats.jsonl 1080p HDR et SDR d'IE-201,
resultats4k.jsonl, resultats_sdr.jsonl, luma_*.txt), `planches/` (PNG).
Recopiée à chaque étape.

Données de travail (scratchpad, effaçable) :
`D:\_Claude\Scratchpad\claude\aaa390907b04cdca\562a1ad6-0946-49af-9c12-a493374d9111\scratchpad\debits\`
— `seg/` et `seg4k/` (références FFV1 HDR), `sdr/seg/` (SDR 1080p),
`seg4k_sdr/` (ToS 4K), `out/` et `out4k/` (encodages), `tos4k_xz/` (morceaux
téléchargés, supprimés après extraction réussie).

## Reprise si la session se coupe

1. Banc SDR 1080p : `py -3 -I scripts/banc_sdr.py <debits>` reprend où il en
   est (points déjà dans `resultats_sdr.jsonl` sautés).
2. Planches SDR : `py -3 -I scripts/vignettes.py <debits> sdr <extrait> 3500
   1500` (puis 1000) sur eeaao/redux sombre et clair.
3. Tears of Steel 4K : si `seg4k_sdr/tos_*.mkv` existent (sans `.tmp`),
   l'extraction est faite. Sinon, si `tos4k_xz/part0..7` sont complets
   (8 × 8 886 707 230 octets exactement), relancer
   seulement la fin de `tos4k.sh` (décompression) ; sinon `bash tos4k.sh
   <debits>`, qui reprend chaque morceau là où il s'est arrêté.
4. Banc SDR 4K : `py -3 -I scripts/banc4k_sdr.py <debits>` (débits 8 000 /
   5 000 / 3 000 / 2 500 / 2 000 / 1 500k, résultats dans
   `sdr/resultats4k_sdr.jsonl`, reprise automatique). Planches :
   `vignettes.py <debits> sdr4k tos_jour|tos_sombre 8000 3000` (puis 2000).
5. Verdict : le palier HDR convient-il au SDR ? Sinon, chiffre unique calé sur
   le SDR, ou débits séparés SDR/HDR dans les profils (évolution du code, à
   proposer).

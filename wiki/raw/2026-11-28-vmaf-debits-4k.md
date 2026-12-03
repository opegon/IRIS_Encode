# Mesure : VMAF de hevc_nvenc selon le débit cible, 2160p HDR10 — 2026-11-28

Question de l'utilisateur : quel débit optimum pour un profil 4K standard,
`medium`, HDR ? Suite de [[2026-11-26-vmaf-debits]] (même poste, même
source, mêmes extraits, sans réduction en 1080p). Banc lancé le 2026-11-26,
interrompu à 29 points sur 32, achevé le 2026-11-28.

Poste : RTX A4500, ffmpeg BtbN n8.1.3 (libvmaf, libplacebo).
Encodage : `hevc_nvenc -preset medium -profile:v main10`, règle de débit IRIS
(`-b:v C -maxrate 1,5C -bufsize 3C -rc vbr`), vidéo seule, 60 s par extrait.
Appariement par rang d'image (`settb=1/24,setpts=N`), les deux en
`yuv420p10le`, 1 438-1 439 images des deux côtés.

Deux modèles VMAF dans la même passe :
- `vmaf_4k_v0.6.1` (« 4K ») : téléviseur 4K vu à 1,5 H, le cas d'usage ;
- `vmaf_v0.6.1` (« HD ») : modèle du banc 1080p, plus sévère en 2160p.
  **Ni l'un ni l'autre ne se compare aux scores du banc 1080p** : références
  différentes (2160p contre 1080p).

## Extraits et références

*Blade Runner 2099* S01E02, WEB 2160p, HEVC Main 10, DV profil 5, mêmes
extraits que le banc 1080p (`br_sombre` 2190 s, `br_sombre2` 1290 s,
`br_moyen` 1710 s, `br_clair` 810 s). Référence sans perte par le filtre P5
d'IRIS sans réduction, en FFV1 (4,2-4,5 Go par extrait) :

    ffmpeg -init_hw_device vulkan -ss T -i <source> -t 60 -map 0:v:0
      -vf libplacebo=apply_dolbyvision=1:colorspace=bt2020nc:
          color_primaries=bt2020:color_trc=smpte2084:range=tv:
          format=yuv420p10le,setsar=1
      -c:v ffv1 -level 3 -slices 24 -slicecrc 0

## Résultats : VMAF 4K moyen (1er centile)

| Extrait | 3000k | 3500k | 4000k | 5000k | 8000k | 12000k | 16000k | 20000k |
|---|---|---|---|---|---|---|---|---|
| br_sombre | 94,06 (85,78) | 94,51 (86,10) | 94,87 (86,73) | 95,30 (87,32) | 96,32 (89,03) | 97,22 (91,72) | 97,87 (93,44) | 98,28 (94,63) |
| br_sombre2 | 95,48 (91,47) | 96,00 (92,45) | 96,38 (93,12) | 96,92 (94,01) | 97,78 (95,20) | 98,45 (96,03) | 98,95 (96,82) | 99,29 (97,44) |
| br_moyen | 95,39 (89,80) | 95,91 (90,85) | 96,32 (91,63) | 96,82 (92,68) | 97,78 (94,02) | 98,45 (95,14) | 98,95 (96,30) | 99,27 (96,85) |
| br_clair | 94,19 (87,34) | 94,62 (87,84) | 95,04 (88,92) | 95,57 (90,11) | 96,47 (92,01) | 97,31 (93,37) | 97,94 (94,47) | 98,37 (95,80) |

## Résultats : VMAF HD moyen (1er centile)

| Extrait | 3000k | 3500k | 4000k | 5000k | 8000k | 12000k | 16000k | 20000k |
|---|---|---|---|---|---|---|---|---|
| br_sombre | 90,51 (80,07) | 91,08 (80,47) | 91,54 (81,08) | 92,07 (81,92) | 93,34 (84,25) | 94,45 (87,32) | 95,25 (89,35) | 95,76 (90,77) |
| br_sombre2 | 92,16 (87,20) | 92,83 (88,40) | 93,31 (89,24) | 94,00 (90,13) | 95,08 (91,70) | 95,91 (92,42) | 96,53 (93,47) | 96,96 (94,23) |
| br_moyen | 92,45 (84,67) | 93,13 (86,13) | 93,67 (87,32) | 94,32 (88,52) | 95,55 (90,39) | 96,42 (91,73) | 97,05 (93,01) | 97,48 (93,89) |
| br_clair | 90,18 (81,14) | 90,72 (82,35) | 91,25 (83,66) | 91,93 (85,14) | 93,04 (87,24) | 94,07 (88,89) | 94,84 (90,23) | 95,37 (91,86) |

## Synthèse (modèle 4K)

| Cible | VMAF moyen, 4 extraits | Pire 1er centile (br_sombre) | Débit obtenu |
|---|---|---|---|
| 3 000k | 94,78 | 85,78 | +4 à +12 % |
| 3 500k | 95,26 | 86,10 | +8 à +13 % |
| 4 000k | 95,65 | 86,73 | +10 à +15 % |
| 5 000k | 96,15 | 87,32 | +7 à +11 % |
| 8 000k | 97,09 | 89,03 | +5 à +8 % |
| 12 000k | 97,86 | 91,72 | +4 à +8 % |
| 16 000k | 98,43 | 93,44 | +3 à +7 % |
| 20 000k | 98,80 | 94,63 | +3 à +4 % |

## Constats

- Courbe concave, sans coude net. Gain moyen par palier : 5→8 000k (+60 %)
  +0,9 ; 8→12 000k (+50 %) +0,8 ; 12→16 000k +0,6 ; 16→20 000k +0,4.
- Le 1er centile de la scène sombre progresse plus longtemps que la moyenne :
  +1,7 de 5 à 8 000k, **+2,7 de 8 à 12 000k**, +1,7 de 12 à 16 000k.
- Écart à 20 000k sur ce 1er centile : 7,3 à 5 000k, 5,6 à 8 000k, 2,9 à
  12 000k. Avec le seuil d'écart visible du banc 1080p (≈ 6 points), 8 000k
  est le plus bas débit qui reste dessous partout, 12 000k laisse une marge.
- NVENC dépasse la cible en 4K, surtout aux bas débits (jusqu'à +15 % à
  4 000k) : les profils 4K sous 5 000k consomment plus qu'annoncé.
- Mêmes réserves qu'en 1080p : une seule source (WEB propre), VMAF entraîné
  sur du SDR face à un signal PQ *(supposé)*.

Banc : `banc4k.py`, `resultats4k.jsonl` (32 lignes), encodages dans `out4k/`,
dans le scratchpad de la session du 2026-11-26 (`…\scratchpad\debits\`), non
conservés.

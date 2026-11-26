# Mesure : VMAF de hevc_nvenc selon le débit cible, 1080p SDR et HDR10 — 2026-11-26

Question de l'utilisateur : que perd-on en 1080p HEVC entre 2 500k et 3 500k ?
Contexte : choix du débit du profil `series_1080p_hdr` (3 000k, `medium`).

Poste : RTX A4500, pilote 616.92, ffmpeg BtbN n8.1.3 (libvmaf, libplacebo).
Encodage : `hevc_nvenc -preset medium -profile:v main10`, règle de débit IRIS
(`-b:v C -maxrate 1,5C -bufsize 3C -rc vbr`), vidéo seule, 60 s par extrait.
VMAF (modèle par défaut v0.6.1) et PSNR-Y contre la référence, les deux en
`yuv420p10le`, appariés par rang d'image (`settb=1/24,setpts=N`, leçon
d'IE-201). Même nombre d'images des deux côtés.

## Extraits

**SDR** : les quatre extraits d'IE-201 ([[2026-11-16-nvenc-options-vmaf]]),
*Tears of Steel* et *Sintel* 1080p H.264, chemin IRIS tout sur la carte
(`-hwaccel cuda -hwaccel_output_format cuda`, `scale_cuda=format=p010le`).

**HDR** : *Blade Runner 2099* S01E02, WEB 2160p, HEVC Main 10, **Dolby Vision
profil 5** (`dv_bl_signal_compatibility_id=0`), 20,9 Mb/s, quasi constant
(19,9 à 20,7 Mb/s par fenêtre de 30 s : le débit source ne distingue pas les
scènes). Extraits choisis sur la luminance moyenne des images clés
(`signalstats` YAVG, échelle 10 bits, médiane 216) :

| Extrait | Début | YAVG |
|---|---|---|
| br_sombre | 2190 s | 103 |
| br_sombre2 | 1290 s | 132 |
| br_moyen | 1710 s | 216 |
| br_clair | 810 s | 294 |

Références sans perte : le filtre P5 d'IRIS (`encoder.filtre_p5`), sortie en
FFV1 :

    ffmpeg -init_hw_device vulkan -ss T -i <source> -t 60 -map 0:v:0
      -vf libplacebo=apply_dolbyvision=1:w=1920:h=1080:
          force_original_aspect_ratio=decrease:force_divisible_by=2:
          colorspace=bt2020nc:color_primaries=bt2020:color_trc=smpte2084:
          range=tv:format=yuv420p10le,setsar=1
      -c:v ffv1 -level 3 -slices 16

Sortie 1920×1080, `bt2020nc`/`smpte2084`/`bt2020`, 1 438-1 439 images,
1,2-1,3 Go, ≈ 35 s par extrait. Contrôle visuel (vignettes tone mappées
BT.709 par libplacebo) : teintes justes, aucune dominante verte ou violette.
Image en 2,39:1, bandes noires dans le cadre 1080p. L'encodage part de la
référence (`-vf format=p010le`, téléversement CPU) : il reçoit les mêmes
images que NVENC derrière libplacebo dans IRIS.

## Résultats : VMAF moyen (1er centile)

| Extrait | 2000k | 2500k | 3000k | 3500k | 5000k |
|---|---|---|---|---|---|
| br_sombre | 95,04 (86,83) | 95,36 (87,09) | 95,66 (87,87) | 95,84 (87,98) | 96,33 (89,85) |
| br_sombre2 | 96,03 (93,12) | 96,38 (93,67) | 96,67 (94,23) | 96,84 (94,34) | 97,25 (94,96) |
| br_moyen | 96,41 (91,02) | 96,84 (91,98) | 97,18 (92,81) | 97,36 (93,26) | 97,78 (94,11) |
| br_clair | 94,74 (89,61) | 95,08 (90,60) | 95,42 (91,38) | 95,60 (91,52) | 96,09 (92,25) |
| tos_jour | 95,81 (84,79) | 96,77 (88,04) | 97,35 (89,53) | 97,77 (90,69) | 98,47 (93,12) |
| tos_sombre | 92,11 (68,81) | 93,61 (74,10) | 94,58 (76,87) | 95,44 (80,84) | 97,09 (86,40) |
| sintel_clair | 97,63 (89,69) | 98,44 (92,16) | 98,91 (93,76) | 99,17 (94,62) | 99,55 (96,00) |
| sintel_sombre | 94,08 (87,28) | 95,15 (88,87) | 95,93 (90,02) | 96,45 (90,57) | 97,40 (91,97) |

Débit obtenu : −4 à +6 % de la cible (HDR +1 à +7 % ; SDR *Tears of Steel*
−2 à −4 %, *Sintel* +1 à +6 %).

Reproductibilité : `tos_jour` et `tos_sombre` à 3500k en `medium` main10
redonnent exactement les valeurs d'IE-201 (97,77 et 95,44).

## Écart 2 500k → 3 500k

| | VMAF moyen | 1er centile |
|---|---|---|
| HDR, quatre extraits | +0,46 à +0,52 | +0,67 à +1,28 |
| SDR clairs (tos_jour, sintel_clair) | +0,73 à +1,00 | +2,46 à +2,65 |
| SDR sombres | +1,30 (sintel) ; +1,83 (tos) | +1,70 ; **+6,74** (tos) |

## Constats

- Courbe concave partout : de 3 500k à 5 000k (+43 %), +0,4 à +0,5 en HDR,
  +0,4 à +1,7 en SDR.
- La moyenne reste sous le seuil d'écart visible (≈ 6 points) entre 2 500k et
  3 500k. Le 1er centile d'une scène sombre SDR difficile (`tos_sombre`) l'atteint.
- Courbe HDR bien plus plate que SDR. Deux explications non départagées :
  source WEB 4K propre réduite en 1080p (facile à compresser), ou VMAF (modèle
  SDR) peu sensible aux défauts dans un signal PQ, qui tasse les ombres dans
  peu de valeurs de code. *(supposé)* À trancher à l'œil sur le téléviseur.
- Vitesse sans valeur ici : ≈ 3,4 × le temps réel en HDR, bornée par le
  décodage FFV1 sur le processeur, non par NVENC.

Banc : `banc.py`, `carte.py`, `resultats.jsonl` (40 lignes), encodages dans
`out/`, dans le scratchpad de la session (`…\scratchpad\debits\`), non conservés.

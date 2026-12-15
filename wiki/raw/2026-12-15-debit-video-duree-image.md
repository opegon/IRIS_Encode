# Débit vidéo de Genius S01E10 : conteneur contre durée de l'image

Relevé du 2026-12-15, ffprobe du `bin/` du dépôt (8.1.x), IRIS 0.9.3.37 puis
0.9.3.38 (dépôt).

Source : `Genius.S01E10.FiNAL.MULTi.1080p.WEB.H264-CiELOS.mkv`,
`format.size` 4 029 088 857, `format.duration` 3219.041, `format.bit_rate`
10 013 140 ; deux E-AC3 à 640 000 b/s ; image et son jusqu'à 3004.288 s.

| Mesure | Débit vidéo |
|---|---|
| IRIS 0.9.3.37 (conteneur − 2 × 640k) | 8 733 140 |
| IRIS 0.9.3.38 (taille × 8 ÷ 3004.288 − 2 × 640k) | 9 448 901 |
| Somme des paquets `v:0` (3 547 390 077 octets) ÷ 3004.288 s | 9 446k |

Décision Series, avant et après : `ENCODE_HEVC` à 2 500k (« 29% » puis « 26%
of the source »).

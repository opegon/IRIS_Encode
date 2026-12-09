---
type: source
maj: 2026-12-09
ingere: 2026-12-09
---

# Source : un sous-titre plus long que l'image faisait effacer la sortie MP4

**Où** : [[2026-12-09-sous-titre-plus-long-que-l-image]]
**Nature** : mesures de la session, ffmpeg / ffprobe 8.1.x, sur trois
épisodes réels rapportés en erreur par l'utilisateur

La durée d'un conteneur Matroska est celle de sa piste la plus longue : un
sous-titre qui finit une à sept minutes après l'image l'allonge d'autant. Le
muxeur MP4 de ffmpeg, lui, donne au fichier la durée de l'image et du son, la
piste `mov_text` gardant la sienne. IRIS comparait la durée de la sortie à
celle du conteneur source : la sortie MP4, complète, passait pour écourtée et
était effacée, sans rien au journal. Corrigé en v0.9.3.30 (IE-211).

## Pages alimentées

[[sous-titres]] · [[pieges-et-lecons]]

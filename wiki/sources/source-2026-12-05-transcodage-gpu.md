---
type: source
maj: 2026-12-05
ingere: 2026-12-05
---

# Source : le serveur Jellyfin transcode sur le GPU

**Où** : [[2026-12-05-transcodage-gpu-serveur]]
**Nature** : relevés et mesures du wiki d'exploitation de l'hyperviseur de
l'utilisateur, du 2026-11-21 au 2026-12-05 ; schéma de la stack Jellyfin et de
la chaîne vidéo, repris pour le dépôt (`docs/img/chaine_diffusion_fr.svg`,
`_en.svg`)

Le serveur Jellyfin n'est plus « sans transcodage matériel » : une RTX 3070
Mobile, donnée à sa VM, décode, convertit en SDR et encode sur le GPU
(×1,6 à ×8,9 mesurés). Ce qui reste hors de portée, c'est l'incrustation
d'un sous-titre image en 4K : l'image du sous-titre est mise à l'échelle sur
le processeur à chaque trame, et la lecture tombe entre ×0,06 et ×0,9.

## Pages alimentées

[[chaine-de-diffusion]] · [[jellyfin]] · [[sous-titres]]

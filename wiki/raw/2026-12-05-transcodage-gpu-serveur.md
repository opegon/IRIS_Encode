# 2026-12-05 — Serveur Jellyfin : transcodage sur le GPU

Relevé repris du wiki d'exploitation de l'hyperviseur de l'utilisateur
(hors dépôt), pour la page [[chaine-de-diffusion]]. Adresses, noms d'hôte et
de domaine retirés.

## Installation

- Jellyfin en Docker dans une VM Proxmox ; médias sur un NAS, montés en CIFS
  (SMB 3.0) dans la VM, Docker démarré après les montages.
- GPU : RTX 3070 Mobile donnée à la VM (`vfio-pci` sur l'hôte), pilote
  NVIDIA dans la VM, NVIDIA Container Toolkit (capacité `video`) dans le
  conteneur. NVENC activé dans Jellyfin.
- Chaîne de transcodage relevée dans les journaux ffmpeg de Jellyfin :
  décodage CUDA (AV1, HEVC, H.264), `tonemap_cuda` (HDR et DV vers SDR),
  `hevc_nvenc` ou `h264_nvenc`, segments HLS.
- Devant le serveur : Traefik (HTTP clair sur le LAN), un nginx public
  (HTTPS 443, Let's Encrypt), Cloudflare (proxy, TLS Full strict).
- Recherche : JellySearch, à qui Traefik envoie les requêtes portant
  `searchTerm` ; index Meilisearch tiré de `jellyfin.db`, refait toutes les
  2 h.
- Clients : téléviseur LG OLED et SHIELD en lecture directe ; iOS et Firefox
  transcodés en SDR.

## Mesures

- 2026-11-21, *Mars Express* (AV1 4K DV/HDR10), sous-titres coupés : décodage
  AV1 CUDA + `tonemap_cuda` + `hevc_nvenc` 4K à 8,7 Mb/s, ×1,64 → ×2,22 en
  30 s, encodeur ≈ 45 %.
- Même film, piste PGS incrustée : image de sous-titre mise à 3840×1920 sur
  le processeur (un fil à 71 %) à chaque image → ×0,06–0,09, GPU à 2 %.
- 2026-11-21, *Master and Commander* (HEVC 4K DV/HDR, 57 Mb/s), PGS
  1920×1080 incrusté : mise à 3840×2160 sur le processeur à chaque image →
  ×0,88–0,94, lecture qui s'arrête régulièrement. Sous-titres coupés :
  ×2,23 → ×2,35.
- Le meilleur cas relevé atteint ×8,87 (213 i/s), sous-titres SRT non
  incrustés.
- 2026-12-05, essai NVENC sous pilote 620 : `h264_nvenc` ×4,8, `hevc_nvenc`
  ×6,5, aucune erreur Xid.

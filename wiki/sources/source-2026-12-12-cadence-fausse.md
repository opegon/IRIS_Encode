---
type: source
maj: 2026-12-12
ingere: 2026-12-12
---

# Source : une cadence déclarée fausse divise le débit

**Où** : [[2026-11-29-cadence-declaree-fausse]] (découverte),
[[2026-12-12-cadence-fausse-correctif]] (essai dans IRIS, correctif)
**Nature** : mesures de la session, ffmpeg / ffprobe 8.1.x, RTX A4500

Un Matroska peut déclarer une durée d'image sans rapport avec ses horodatages
(5 ms pour 40 ms réels). L'encodeur répartit sa cible sur la cadence déclarée :
1/8 du débit ici. Un flux brut, sans horodatage, sort en plus avec huit fois
trop d'images. Corrigé en v0.9.3.33 (IE-209) : au-delà de 60 i/s déclarées, la
cadence se vérifie sur les horodatages et s'impose par `-r`.

## Pages alimentées

[[codecs-video]] · [[ffmpeg]] · [[pieges-et-lecons]]

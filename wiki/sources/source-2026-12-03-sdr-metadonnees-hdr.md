---
type: source
maj: 2026-12-03
ingere: 2026-12-03
---

# Source : une sortie SDR gardait l'écran de mastering et le MaxCLL

**Où** : [[2026-12-03-sdr-metadonnees-hdr]]
**Nature** : mesures de la session, ffmpeg 8.1.2 (gyan.dev), RTX A4500 ;
chemin processeur seul (pas d'outil `libplacebo` sur le poste)

Une source HDR10 ou Dolby Vision passée en SDR par la chaîne `zscale` +
`tonemap` d'IRIS sortait en BT.709 avec l'écran de mastering et le MaxCLL de
la source, dans le conteneur (MKV, MP4) et dans les SEI de chaque image :
ffmpeg fait suivre ces données d'image jusqu'à l'encodeur, et le tone mapping
ne les retire pas. Mesuré avec hevc_nvenc et h264_nvenc, sur une source
fabriquée et deux sources DV réelles (dont une HDR10+). Le RPU, le DOVI
configuration record et le HDR10+ ne passent pas.

Le filtre `sidedata=mode=delete` (types `MASTERING_DISPLAY_METADATA` et
`CONTENT_LIGHT_LEVEL`) en fin de chaîne les retire des deux endroits, avec
NVENC comme avec libx265. Appliqué par IRIS en v0.9.3.23.

## Pages alimentées

[[hdr-dolby-vision]]

# 2026-12-03 — Sortie SDR : écran de mastering et MaxCLL de la source gardés

Poste : RTX A4500, ffmpeg 8.1.2 essentials (gyan.dev), `bin\ffmpeg.exe` du
dépôt. Pas d'outil `libplacebo` sur ce poste : chemin processeur seul.

Lecture par ffprobe 8.1.2 :
- flux (conteneur) : `-show_entries stream_side_data=side_data_type`
- image (SEI) : `-read_intervals %+#1 -show_entries frame_side_data=side_data_type`

Chaîne de tone mapping d'IRIS (chemin processeur, `_SDR_TONEMAP_FILTER`) :

    zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,
    tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p

## Sources

1. Fabriquée : testsrc2 1080p, libx265 10 bits, BT.2020 / PQ,
   `master-display=…L(10000000,1)`, `max-cll=1000,400`. Image : Mastering
   display metadata, Content light level metadata.
2. Mire de test Jellyfin « 1080p DV P8.1 » (MP4). Flux : DOVI configuration
   record. Image : Mastering display, Content light level, Dolby Vision RPU
   Data, Dolby Vision Metadata.
3. Film 4K WEB, DV 8.1 + HDR10+ (MKV). Flux : DOVI configuration record.
   Image : Mastering display, Content light level, HDR Dynamic Metadata
   SMPTE2094-40 (HDR10+), Dolby Vision RPU Data, Dolby Vision Metadata.

## Commande d'IRIS (build_command, source 1, SDR forcé)

    ffmpeg -i hdr10.mkv -vf <chaîne ci-dessus> -c:v hevc_nvenc -pix_fmt yuv420p
      -b:v 300000 … -tag:v hvc1 … hdr10.hevc-iris.mp4

Sortie : bt709 / bt709 / bt709 ; flux : Mastering display metadata, Content
light level metadata ; image : idem. Même résultat en `h264_nvenc`.

## Sans retrait (chaîne d'IRIS seule)

| Source | Encodeur | Conteneur | Flux | Image |
|---|---|---|---|---|
| 1 | hevc_nvenc | MP4 | Mastering, CLL | Mastering, CLL |
| 1 | hevc_nvenc | MKV | CLL, Mastering | Mastering, CLL |
| 2 | hevc_nvenc | MKV | CLL, Mastering | Mastering, CLL |
| 3 | hevc_nvenc | MKV | CLL, Mastering | Mastering, CLL |

Aucune sortie ne porte de RPU, de DOVI configuration record ni de HDR10+.

## Avec retrait en fin de chaîne

    …,sidedata=mode=delete:type=MASTERING_DISPLAY_METADATA,
       sidedata=mode=delete:type=CONTENT_LIGHT_LEVEL

| Source | Encodeur | Conteneur | Flux | Image |
|---|---|---|---|---|
| 1 | hevc_nvenc | MP4 | — | — |
| 1 | hevc_nvenc | MKV | — | — |
| 3 | hevc_nvenc | MKV | — | — |
| 3 | libx265 | MKV | — | User Data Unregistered (info x265) |

Couleurs de sortie inchangées (bt709).

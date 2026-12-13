# Choosing the right bitrate

*[Version française](determination-debit.fr.md)*

IRIS does not re-encode a file for its own sake: it re-encodes when the video
bitrate exceeds what the profile asks for, or when the resolution or codec do
not fit. It then has to pick a **target bitrate**. This document explains where
those bitrates come from: the profile tiers, and the rules that adapt them when
the source is a 4K to bring down to 1080p, an SD to upscale, or an H.264 to
convert to HEVC.

Every value below was **measured** (November 2026; December for the Anime
profile), then chosen by the user.
The rules (4K brought down to 1080p, SD upscaling, H.264 conversion) apply
since version 0.9.3.16; the tiers reach the shipped profiles with the version
that applies them — until then, the values in `data/profiles.default.toml` are
authoritative.

## Contents

1. [Method](#1-method)
2. [1080p tiers](#2-1080p-tiers)
3. [4K tiers](#3-4k-tiers)
4. [720p tiers](#4-720p-tiers)
5. [Anime profile tiers](#5-anime-profile-tiers)
6. [4K brought down to 1080p](#6-4k-brought-down-to-1080p)
7. [Upscaling an SD or a 720p source](#7-upscaling-an-sd-or-a-720p-source)
8. [H.264 → HEVC conversion](#8-h264--hevc-conversion)
9. [Summary](#9-summary)
10. [Limits](#10-limits)

## 1. Method

**Encoding**: IRIS's own, `hevc_nvenc -preset medium -profile:v main10`,
capped variable bitrate (maxrate 1.5 × target), on an NVIDIA RTX card. For
each source, **60-second clips** picked from the film's bitrate map: the
heaviest scene, a median scene, a dark scene, credits excluded.

**Reference**: what cannot be beaten. For a tier, the source itself; for a
downscale, the 4K scaled to 1080p losslessly; for an upscale, the upscaled
picture, lossless; for an H.264 conversion, the decoded H.264.

**Measure**: VMAF (`vmaf_v0.6.1` model, `vmaf_4k_v0.6.1` in 4K), as a mean and
over the **worst 1 % of frames**. The mean says whether the film holds; the
1st percentile says where mush appears. A lower curve means a harder source,
not a worse encode: sources compare by the shape of their curve, not by
absolute value.

**Checked by eye**: VMAF is not enough. It underrates degradation in HDR (PQ
signal) and does not always see the watercolour effect. Every decision was
therefore **checked on comparison sheets**: the clip's worst frame, zoomed
×2, next to the reference, plus a "lifted shadows" version to show what the
black hides. The sheets are not published: they are frames from films.

**Conservative reading**: when in doubt, the higher bitrate wins. The goal is
a smaller file **with no perceived loss of quality**, not the smallest file
possible.

Sources are named by type (WEB-DL, master, DVDRip…), never by title.

## 2. 1080p tiers

![1080p tiers](img/paliers_1080_en.svg)

Three source families: WEB HDR10 video (from a Dolby Vision profile 5, 4
clips), WEB SDR video in H.264 (6 clips from 2 films), uncompressed SDR master
(4 clips from 2 films).

- **Knee around 1,500–2,000k** for WEB sources, HDR and SDR: beyond it,
  doubling the bitrate buys less than 2 points of mean VMAF, and less than 1
  point in HDR past 3,000k.
- The uncompressed master only drops below 2 points between 3,500 and 5,000k:
  its intact fine detail needs bitrate. A WEB source, already compressed and
  the common case, saturates much earlier.
- 1,500k is the measured floor: occasional defects in SDR on the sheets.
  Rejected.

| Profile | 1080p tier | Why |
|---|---|---|
| basic | **2,000k** | just past the knee, no visible defect on the sheets |
| standard | **3,500k** | margin on the worst frames of WEB sources |
| high | **5,000k** | detailed sources (masters, grain) |

## 3. 4K tiers

![4K tiers](img/paliers_4k_en.svg)

WEB HDR10 video (4 clips) and uncompressed SDR master (2 clips).

- **Sharp break below 2,500–3,000k**: from 1,500 to 2,000k, the worst HDR
  frames gain 9 points; from 3,000 to 5,000k, only 2.4.
- Above 3,000k the HDR curve has **no knee**: each doubling still buys 1.2 to
  2.2 points up to 20,000k. The 8,000k standard tier is a margin choice on the
  worst frames, not an inflection point.
- NVENC overshoots the target in 4K, mostly at low bitrates (up to +15 % at
  4,000k).

| Profile | 4K tier | Why |
|---|---|---|
| basic | **4,000k** | no visible defect on the sheets; 3,000k, the measured floor, rejected |
| standard | **8,000k** | lowest bitrate whose worst frames stay within 6 points of those at 20,000k (≈ the visible gap in 1080p) |
| high | **12,000k** | hard sources: +5 points on the worst frames of a dark scene from an SDR master |

## 4. 720p tiers

![720p tiers](img/paliers_720_en.svg)

Below 1080p, IRIS outputs SDR video as **H.264** (`h264_nvenc`, high profile),
not HEVC: these tiers cannot be derived from the 1080p ones. The 720p band
covers real 720p sources and SD sources kept at their own definition. VMAF is
computed on frames scaled to 1080 lines, as on a 1080p screen. Three families:
clean 720p (6 WEB clips scaled down from a 1080p), real 720p (HDTV,
black-and-white BDrip), SD (DVDRip 720×400, 544×448).

- **Knee between 2,000 and 3,000k**: beyond it, each tier adds only 0.6 points
  of mean VMAF.
- At 1,500k, moving grass turns into patches on the sheets; at 2,000k it is
  smoothed, without blocks. Real 720p sources hold up better than the more
  detailed clean ones.
- At 3,000k, real 720p and SD sources reach the plateau (≈ 97.4 mean, ≈ 95 on
  the worst frames).
- SD sources cost more than a real 720p at the same bitrate (DVDRip noise), but
  their source rarely exceeds 1,500k: a file is never re-encoded above its own
  bitrate, so this tier seldom applies to them.

| Profile | 720p tier (films) | 720p tier (series) |
|---|---|---|
| basic | **2,000k** | **1,500k** |
| standard | **3,000k** | **2,000k** |
| high | **4,000k** | **2,500k** |

## 5. Anime profile tiers

![Anime profile, 1080p](img/paliers_anime_en.svg)

These tiers are those of the Anime preset, shipped in v0.9.3.27 and merged
into Series and Series 4K in v0.9.3.36: its bitrates were those of Series.

Measured in December 2026, with the 1080p tier method, on fifteen clips from
eleven animated sources: series and films from WEB, WEB-DL and BluRay, three
of them 4K HDR10 brought down to 1080p. A trimmed bench, to fit in one hour:
30 s clips taken from the heaviest minute of each source, plus a dark scene
for the four richest sources; VMAF computed on every other frame. On top of
it, **CAMBI**, libvmaf's banding detector: the flat areas and gradients of
animation betray a starved bitrate through colour steps that VMAF barely
sees.

Animation is not one family:

- **Digital 2D** (flat colours, clean lines, digital colouring; 8 clips):
  **knee at 2,000k**. From 1,500 to 2,000k, +1.3 points of mean VMAF; beyond,
  +0.3 point per 200 to 300k step. 2,200k adds almost nothing over 2,000k.
- **Grain or 3D** (film grain from a BluRay, added texture, CGI; 7 clips):
  **no knee up to 3,500k**, and harder than the films of the 1080p bench. At
  2,000k, a CGI fire scene turns to mush on the sheets; at 3,500k it cannot be
  told from the reference.
- **Banding**: CAMBI stays low and hardly moves with bitrate (1.2 to 1.6 on
  average from 1,200 to 3,500k). 10-bit encoding protects the gradients:
  banding is not what sets the bitrate.
- On the 2D sheets, a halftone dot pattern and a VHS-style noise smear as much
  at 2,500k as at 2,000k; lines and flat colours stay intact.

| Profile | 1080p tier | 720p tier | Why |
|---|---|---|---|
| basic | **2,000k** | **1,500k** | the digital 2D knee |
| standard | **2,500k** | **2,000k** | margin on the worst 2D frames (+2.3 points) |
| high | **3,500k** | **2,500k** | grain and 3D sources |

These are the Series profile tiers: nothing in the measurements calls for
tiers of its own for animation. A CGI film is better served by the Movie
profile.

**720p**: four clips only (two 2D clips scaled down from a 1080p, one
stop-motion 720p, one SD). A 2D clip at 720p bends between 1,500 and 2,000k
(mean VMAF 96.3, then 97.7); the noisy SD keeps climbing up to 3,000k. The
series 720p tiers fit.

## 6. 4K brought down to 1080p

A profile that does not keep 4K brings it down to 1080p. Re-encoding at the
source bitrate would give a file just as large for a quarter of the pixels;
aiming at the 1080p tier would ignore that a sparse 4K does not need all that
bitrate once scaled down.

**Chosen rule**: `target = min(tier, max(2,000k, 0.85 × source video bitrate))`.

![4K brought down to 1080p](img/reduction_4k_en.svg)

Six clips from two 4K films (HDR10 and SDR), scaled down along IRIS's own path
(scaling on the graphics card), encoded from 1,600 to 3,300k.

- Sparse clips (≈ 3.2–3.6 Mb/s in 4K) slope gently: from 3,300 to 1,600k,
  about −1 point of mean VMAF.
- Dense clips (≈ 6 Mb/s) break from 2,000k: foliage turns to watercolour, in
  HDR as in SDR.
- By eye, on the worst SDR scene (reflections on water, at night): fine at
  0.83 × the source, first defects at 0.63 (visible with lifted shadows only),
  blocks at 0.50. "Source ÷ 2" is too aggressive.
- 0.85 sits above every ratio judged fine on a sheet: the conservative choice.
  The 2,000k floor is the basic 1080p tier.

## 7. Upscaling an SD or a 720p source

A profile with `upscale` enlarges a source below 1080p by super-resolution
(ArtCNN on `libplacebo`).

**Chosen rules**:
- **no upscaling for a 720p**: `upscale` is reserved to SD sources (≤ 576
  lines);
- an upscaled SD aims at **≈ 2,500k**, not the 1080p tier.

**720p**: on fabricated 720p sources (scaled down from a 1080p, then
compressed like a WEB release), lossless super-resolution gains 0.7 to 1.4
VMAF points over the 720p upscaled by the player. Encoding eats most of it:

| Clip (720p at ≈ 2,000k) | Player | SR lossless | SR 3,500k | SR 2,500k | SR 2,000k |
|---|---|---|---|---|---|
| WEB-DL, bright exterior | 92.83 | 94.21 | 93.31 | 92.67 | 91.97 |
| WEB-DL, average scene | 93.17 | 93.95 | 93.61 | 93.39 | 93.18 |
| WEB, moving drone shot | 94.08 | 94.76 | 94.42 | 94.15 | 93.82 |
| WEB, bright exterior | 93.38 | 94.61 | 94.15 | 93.83 | 93.47 |

Mean VMAF against the real 1080p. At equal bitrate (2,000k), the encoded
upscale does no better than the 720p left to the player; at the 3,500k tier it
gains 0.3 to 0.8 points for 75 % more bitrate. On real 720p sources, by eye,
the gain is small.

**SD**: here the gain shows (fine detail, edges). But an SD upscaled ×2.4–2.7
is **much more expensive to encode** than a 720p: the shader invents
high-frequency detail.

![Upscaling](img/agrandissement_en.svg)

At 2,500k an SD keeps nearly all of what super-resolution adds; at 1,500k it
loses part of it without doing worse than the player. The 1080p tier
(3,500k) buys almost nothing visible.

## 8. H.264 → HEVC conversion

HEVC holds the same picture in less space than H.264. A profile with
`convert_h264` therefore converts an H.264 at 1080p or above, even when its
bitrate is already below the tier. The question is **how much bitrate to
keep**.

**Chosen rule** (H.264 source with video bitrate `s`):

- `s` < **3,000k**: no conversion; the file is kept as is, unless it exceeds
  the tier + 10 %: it is then re-encoded **at the tier**, like any other
  source (2,800k → 2,500k in Series standard);
- otherwise: `target = min(tier, max(0.70 × s, min(0.85 × s, 4,250k)))`.

In words: 0.85 × the source up to 5 Mb/s, 0.70 × beyond, with a 4,250k bridge
so the target never drops as the source rises; never above the profile's tier.
The same formula applies whether the source is above or below the tier: the
former rule took the tier as is above tier + 10 %, which made a jump.

![Conversion rule](img/h264_regle_en.svg)

### The ratio

Five real WEB 1080p SDR sources (2.9 to 10 Mb/s) and twelve fabricated ones
(x264 `slow`, two passes, at 3, 4 and 5 Mb/s, made from two WEB-DLs),
converted at 0.85, 0.70 and 0.55 of the source bitrate. Each point is the
source's **worst clip** at that ratio. The figures show the three real
sources measured at all three ratios; the other two, measured at two fixed
bitrates in an earlier bench, agree.

![Worst frames by ratio](img/h264_p1_en.svg)

![Mean VMAF by ratio](img/h264_moyen_en.svg)

By eye, on the worst frame of each series:

- **0.85**: no visible defect on any sheet; at worst, very fine detail
  softens.
- **0.70**: invisible on sources of 5 Mb/s and above (a little less grain);
  **visible on sources of 4 Mb/s and below** (smeared foliage in motion,
  blocks on a dotted pattern).
- **0.55**: blocks as soon as the source is tight.

Hence 0.85 below 5 Mb/s and 0.70 above. The ratio only matters between the
floor and tier ÷ ratio anyway: a rich source falls back to the tier.

### The floor

Converting an already tight source costs one generation of loss for a modest
gain (15 % of the bitrate: ≈ 375k for a 2,500k source, ≈ 340 MB over 2 h).
Fabricated sources from 2,000 to 5,000k, converted at 0.85:

![Conversion floor](img/h264_plancher_en.svg)

On the worst frame (a dotted pattern on CRT screens): at 3,000k, dots slightly
less crisp, pattern intact; at 2,750k, some rows of dots merge into vertical
streaks; at 2,500k, more; at 2,000k, half the area turns to streaks. A real
source at 2.9 Mb/s converted with no visible defect: the boundary lies between
2.5 and 3 Mb/s. **Floor chosen: 3,000k.**

## 9. Summary

| Case | Target bitrate |
|---|---|
| 1080p source above tier + 10 % (except a converted H.264) | 1080p tier: 2,000 / 3,500 / 5,000k |
| 4K source kept in 4K, above tier + 10 % | 4K tier: 4,000 / 8,000 / 12,000k |
| 4K brought down to 1080p | `min(tier, max(2,000k, 0.85 × source))` |
| SD (≤ 576 lines) upscaled to 1080p | ≈ 2,500k |
| 720p (and SD kept native), above the tier + 10 % | 720p tier, as H.264: films 2,000 / 3,000 / 4,000k, series 1,500 / 2,000 / 2,500k; no upscaling |
| H.264 ≥ 1080p with `convert_h264`, source ≥ 3,000k | `min(tier, max(0.70 × s, min(0.85 × s, 4,250k)))` |
| H.264 below 3,000k | kept as is; at the tier if it exceeds it by more than 10 % (2,000 and 2,500k tiers) |
| Anime profile | the Series profile tiers: 1080p 2,000 / 2,500 / 3,500k, 720p 1,500 / 2,000 / 2,500k |

Apart from H.264 conversion, a source below target + 10 % is never re-encoded
for its bitrate alone: the tolerance avoids re-encoding an HEVC for a few
percent of bytes.

## 10. Limits

- Few sources per case (two to five films, two to six clips): the curves place
  the choices, they do not prove them for every film.
- Fabricated sources fill the gaps (x264 `slow`, cleanly scaled 720p): they are
  easier than a streaming-platform encode or a real 720p. Real sources serve as
  the check.
- Anime profile: a trimmed bench (30 s clips, every other frame, a single
  minute for most sources); four already tight sources (2 to 2.7 Mb/s) serve
  as controls.
- Sheets judged by a single reviewer on an uncalibrated screen.
- One card (NVIDIA, NVENC): another hardware or software encoder will not draw
  exactly the same curves.
- SDR only for the H.264 conversion (HDR H.264 is rare; IRIS does not produce
  it).

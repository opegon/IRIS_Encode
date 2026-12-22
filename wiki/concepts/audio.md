---
type: concept
maj: 2026-12-22
sources:
  - "[[2026-10-20-ts-aac-corrompu]]"
  - "[[source-2026-10-20-ts-aac-corrompu]]"
  - "[[2026-10-07-piste-vide-ffmpeg-81]]"
  - "[[source-2026-10-01-entrelacement]]"
  - "[[source-spec]]"
  - "[[source-changelog]]"
  - "[[source-guide]]"
  - "[[source-readme]]"
---

# Audio

## Ce que la chaîne accepte

| Format | Téléviseur LG G3 | Barre de son eARC | Remarque |
|---|---|---|---|
| **E-AC3** (DD+), Atmos compris | ✓ natif | ✓ | **cible par défaut** |
| AC3 | ✓ | ✓ | repli universel, plafonné à 640 kbps |
| AAC | ✓ | ✓ | stéréo |
| TrueHD, DTS-HD MA | ✗ | ✓ seulement si la TV ne mixe pas | provoquent un transcodage dans Jellyfin |
| DTS | gel au saut (modèles 2023) | ✓ | *observé (README)* |
| Opus (WebM, MKV) | — | — | transcodé en AAC ou AC3 |

*Niveau : observé (README), sauf mention.*

### Une vidéo bonne n'excuse plus une piste illisible

Jusqu'à la v0.9.1.21, la règle audio ne jouait que si la vidéo était
réencodée : un fichier au bon débit, en HEVC ou H264, gardait son DTS ou sa
TrueHD (SKIP), et Jellyfin transcodait à la lecture. Depuis la v0.9.1.22
(IE-175), la décision passe en **REMUX** quand une piste audio retenue est en
`TRANSCODE`, ou qu'un PGS est doublé par un SRT : vidéo recopiée, pistes selon
le profil, sortie `.remux-iris`. Une piste écartée par la langue ne déclenche
rien. Code : `core/decision.py` (`motifs_remux`, `ajuster_remux`).

Depuis la v0.9.1.23, un profil en `audio_hd_codec = "eac3"` sort aussi son
**forfait** 5.1 / 7.1 en E-AC3 (FLAC, PCM, Opus, HD au débit illisible).

### Piste AAC de secours pour les navigateurs

Le client web de [[jellyfin]] sous Chrome ne lit ni l'E-AC3 ni l'AC3 : une
sortie en E-AC3 Atmos, parfaite pour le [[lg-oled-g3|G3]], y est transcodée
à chaque lecture *(observé le 2026-11-23, Silo S01E01 : « le codec audio ne
passe pas », transcodage réussi)*. Jellyfin **ne choisit pas** une autre piste
lisible : il prend la piste par défaut de la langue voulue *(supposé d'après
le comportement observé, non vérifié dans son code)*.

Choix de l'utilisateur (2026-11-23) : une piste AAC stéréo **avant** chaque
piste qui n'est pas en AAC, et **par défaut** — AAC fre, E-AC3 fre, AAC eng,
E-AC3 eng. Le prix est accepté : le G3 démarre lui aussi sur l'AAC stéréo.
Clé `audio_aac_fallback` (v0.9.3.12) ; une langue qui a déjà une piste AAC
n'en reçoit pas d'autre, et une sortie sans AAC passe en REMUX. Vérifié sur
le fichier réel : quatre pistes, drapeau par défaut sur la seule première,
décodage sans erreur *(mesuré, ffmpeg 8.1)*.

## Les familles sans perte

TrueHD, MLP, DTS-HD MA, **FLAC et PCM** (ces deux depuis la v0.9.1.13 :
avant, un concert FLAC 5.1 ressortait en AC3 640 kb/s malgré
`preserve_hd_audio`). Le PCM a une douzaine de noms ffprobe (`pcm_s16le`,
`pcm_bluray`…) : reconnu au préfixe `pcm`. `audio_hd_codec` ne vise que
TrueHD et DTS. **ffprobe nomme `dts` toutes les variantes DTS** et
met la famille dans `profile` : « DTS », « DTS-ES », « DTS-HD HR »,
« DTS-HD MA », « DTS-HD MA + DTS:X ». Sans lire `profile`, un DTS-HD MA passe
pour un DTS ordinaire. *(mesuré)* ffmpeg (≥ 6.1) connaît aussi « DTS-HD MA +
DTS:X IMAX » (*documenté* : relevé par la revue de code du 2026-10-08 dans
`libavcodec`) : la famille se reconnaît au préfixe « DTS-HD MA ».

## Transcoder au débit de la source

Le forfait par canaux (448 kbps en AC3 5.1) convient à une source déjà
compressée. Sur un TrueHD à 3,5 Mbps, il jette bien plus que nécessaire. D'où
`audio_hd_codec` : transcoder TrueHD et DTS **au débit présent dans la piste**.

| Encodeur | Limite de l'encodeur | Au-delà | Plafond d'IRIS (`CODEC_MAX_BPS`) |
|---|---|---|---|
| `ac3` | **640 000 bps** | ramené **en silence** (768k demandés → 640 000, mesuré le 2026-11-06) | 640 000 |
| `eac3` | **6 144 000 bps** | commande **refusée** par ffmpeg | **1 024 000** (choix, v0.8.1.26) |

Un TrueHD à 3 501 kbps ressort donc en E-AC3 à **1 024 kbps**, pas à 3 501 :
à 3 501k la piste pesait 5,66 Go sur un film de 3 h 35, contre 1,65 Go, sans
gain audible pour un DD+ 5.1. Un DTS à 768k garde ses 768k. *(vérifié dans le
code le 2026-11-06 ; avant, cette page et le guide annonçaient 3 501k.)*

### Trouver le débit d'une piste

Un flux TrueHD ou DTS-HD MA **n'annonce jamais** de `bit_rate`. Ordre de
lecture :

1. `bit_rate` du flux ;
2. tag Matroska `BPS`, posé par mkvmerge, exact sauf si ffmpeg a réécrit le
   fichier ensuite : il recopie le tag sans le recalculer ([[ffprobe#Débit vidéo]]) ;
3. `NUMBER_OF_BYTES ÷ DURATION` (tags de statistiques mkvmerge).

Sans ces tags, la piste retombe sur le forfait plutôt que sur une valeur inventée.

## Canaux

- **Les encodeurs `ac3` et `eac3` s'arrêtent au 5.1.** ffmpeg replie une source
  7.1 de lui-même, avec une sortie identique à l'octet près avec ou sans `-ac`.
  *(mesuré)* IRIS pose quand même `-ac 6`, pour que la commande affichée dise
  ce qui sort.
- Mono : AAC 64k. Stéréo : AAC. 5.1 : AC3. 7.1 : AC3, replié en 5.1.

## Atmos

Les objets Atmos **ne survivent pas** à une conversion vers AC3 ou E-AC3. La
mention `Atmos` disparaît du titre de piste et du nom de fichier.

## Titres de pistes

Un titre survit au transcodage et annonce alors un codec absent du fichier.
« ENG VO : TrueHD 5.1 » devient « ENG VO : E-AC3 5.1 ». Un titre muet sur le
format (« English ») n'a jamais menti : il reste tel quel. Une piste copiée
n'est jamais retitrée.

## Langues

Voir [[sous-titres#Langues|Sous-titres]] : l'audio a le même piège
`fra`/`fre`. La piste d'index 0 (langue originale) est toujours conservée.

## Pièges ffmpeg côté audio

- **`-ar:1` n'est pas la deuxième piste audio.** Un spécificateur nu désigne
  le n-ième flux de sortie **tous types confondus**. Si la vidéo est mappée en
  premier, `-ar:0` tombe sur la vidéo (ignoré) et `-ar:1` sur la première
  piste audio. Écrire `-ar:a:1`. *(mesuré, IE-48)*
- **Une piste sans perte transcodée pouvait disparaître.** Quand un même appel
  ffmpeg décode une piste sans perte **et** mappe un sous-titre dont la
  première réplique arrive tard, la piste transcodée s'arrête après deux
  trames, sans erreur ni code de retour non nul. *(mesuré, reproductible)*

  | Disposition | Paquets audio sur 60 s |
  |---|---|
  | une seule sortie | 2 |
  | deux sorties, audio seule dans la sienne | 2 |
  | sous-titre présent mais non mappé | 1 875 |
  | **appel ffmpeg distinct** | 1 875 |

  Seul un processus séparé sauve la piste : IRIS fait alors une passe audio
  préalable, puis **recopie** la piste. Transcoder un AC3 du même fichier sort
  indemne. Facteurs écartés par mesure : codec de sortie, durée, encodage
  matériel, drapeaux, `max_muxing_queue_size`, `max_interleave_delta`,
  `avoid_negative_ts`, `copyts`, `muxdelay`, ordre des `-map`.

  **Plus reproduit en ffmpeg 8.1.2 et 8.1.3** *(mesuré, 2026-10-07)* : ni sur
  *Watchmen* (piste forcée à 380 s, très probablement le fichier d'origine),
  ni sur de vrais TrueHD et DTS-HD MA, ni sur MLP, FLAC, PCM synthétiques,
  même avec la commande complète d'IRIS sans passe. Version de ffmpeg d'août
  non notée : *supposé* corrigé entre-temps. La passe reste, par choix
  ([[2026-10-07-piste-vide-ffmpeg-81]]).
- **Une audio venue d'une autre entrée que la vidéo sortait mal entrelacée.**
  Avec la vidéo encodée depuis l'entrée 0, l'audio recopiée depuis une entrée 1
  (passe préalable ou greffe) et des sous-titres clairsemés mappés depuis
  l'entrée 0, le muxeur écrit des centaines de secondes de vidéo seule, puis
  l'audio en bloc. ffmpeg et mpv relisent le fichier sans erreur. Un lecteur de
  salon s'arrête quand l'audio manque (*observé* : arrêt à 32 s, son perdu
  après un saut). *(mesuré, ffmpeg 8.1, [[2026-10-01-entrelacement-audio]])*

  | Disposition | Retard max de l'audio dans le fichier |
  |---|---|
  | sous-titres lus avec la vidéo (film entier) | ~1 150 s |
  | idem, extrait de 300 s | 162 s |
  | sans sous-titres | 0,2 s |
  | `-max_interleave_delta 0` | 0,2 s, mais mémoire ∝ silence de la piste la plus creuse |
  | **sous-titres par une entrée dédiée** | 0,2 s |

  IRIS rouvre la source pour les sous-titres dans ce cas (v0.8.9.41).
  *Supposé* : c'est l'ordonnanceur de ffmpeg 7+ qui bride l'entrée audio, et
  le défaut des pistes sans perte vides ci-dessus pourrait avoir la même
  cause. Non vérifié.
- **Un paquet AAC corrompu dans un `.ts` fait échouer la recopie en MP4.**
  Un paquet TS audio perdu (réception IPTV ou TNT) laisse un PES trop court ;
  le démuxeur le marque corrompu (`flags=K_C`) mais le transmet, et
  `aac_adtstoasc` l'arrête : « Error parsing ADTS frame header! », la sortie
  entière échoue. `-fflags +discardcorrupt` en entrée écarte ces paquets, la
  durée de l'audio reste celle de la source. *(mesuré, ffmpeg n8.1.3, trois
  `.ts` réels et 136 cas synthétiques sur 143,
  [[2026-10-20-ts-aac-corrompu]])* IRIS le pose sur toute source MPEG depuis
  la v0.9.0.5.
- **L'AAC est forcé à 48 kHz** (`-ar:a:N 48000`).
- **Un AC3 ou un DTS 5.1 converti en AAC perd sa disposition déclarée.** La
  source est en `5.1(side)`, l'AAC sort alors en `channel_layout=unknown` ;
  `-ac 6` la ramène au 5.1 standard, `-ac 5` fait de même en 5.0. En 6.1 elle
  reste inconnue même avec `-ac 7` ; mono, stéréo et 7.1 sortent justes sans rien.
  *(mesuré, 2026-12-22)* L'effet sur le G3 n'a pas été essayé. IRIS pose `-ac`
  pour Video Basic (v0.9.3.51), qui sort tout son audio en AAC.

## Voir aussi

[[ffmpeg]] · [[ffprobe]] · [[mkvmerge]] · [[lg-oled-g3]] · [[jellyfin]] · [[conteneurs]] · [[noms-de-release]]

"""
core/decision.py — Logique métier encodage vidéo et audio.

Implémente les 4 cas de la spec (CAS 1/2/3/SKIP) et la politique
de sélection + transcodage des pistes audio.
"""
from __future__ import annotations

import re
import subprocess
import time
from dataclasses import dataclass, field, replace
from enum import Enum, auto
from pathlib import Path
from typing import Optional

from .annexes import supprimer_annexes
from .i18n import N_, ErreurAffichable, _, pgettext
from .muxer import MUX_SUFFIX, ExternalTrack, TrackKind
from .noms_pistes import nom_audio
from .profiles import Profile
from .scanner import (MARQUE_IRIS, AudioTrack, VideoInfo, channel_layout_label,
                      deja_produit, intermediaire, normalize_language, porte_marque,
                      stem_marques_remplacees,
                      stem_agrandi, stem_marques_retirees, stem_resolution_ramenee,
                      stem_sans_groupe, stem_sans_marque_codec,
                      stem_sans_suffixe_produit)


# ─── Décision vidéo ───────────────────────────────────────────────────────────

class VideoAction(Enum):
    ENCODE_HEVC = auto()   # CAS 1 ou CAS 2
    ENCODE_H264 = auto()   # CAS 3
    ENCODE_AV1  = auto()   # Manuel uniquement (très gourmand CPU)
    ENCODE_DV   = auto()   # Réencodage vidéo, Dolby Vision préservé (RPU réinjecté)
    STRIP_DV    = auto()   # Retrait du RPU seul — remux, aucun réencodage
    # Vidéo recopiée, audio ou sous-titres mis au goût de la chaîne de lecture
    # (IE-175) : la vidéo aurait été SKIP, mais une piste ferait transcoder.
    REMUX       = auto()
    SKIP        = auto()


class Emphase(Enum):
    """Rôle d'une valeur affichée, indépendant de la teinte retenue.

    Une même décision portait jusqu'ici deux couleurs selon l'écran, et le
    magenta — la teinte la plus criarde — signalait l'état le plus banal, celui
    qui occupe presque chaque ligne. Les couleurs se décident donc ici, une
    fois, en nommant ce qu'elles veulent dire.
    """
    INACTION   = auto()   # rien ne sera fait
    SANS_PERTE = auto()   # traité sans réencodage : l'image n'est pas touchée
    ORDINAIRE  = auto()   # le cas courant — il n'a pas à crier
    MODIFIEE   = auto()   # l'utilisateur a écarté la décision automatique
    ALERTE     = auto()   # coûteux, lent, ou destructeur


# Le cas ordinaire ne porte aucune couleur : sur un écran dense, ce qui se
# répète à chaque ligne ne doit pas attirer l'œil. Et `dark_orange` reste
# réservé aux alertes (convention du projet) — la réserve n'a de valeur que si
# rien d'autre ne l'emploie.
STYLE_PAR_EMPHASE: dict["Emphase", str] = {
    Emphase.INACTION:   "dim",
    Emphase.SANS_PERTE: "green",
    Emphase.ORDINAIRE:  "",
    Emphase.MODIFIEE:   "bold yellow",
    Emphase.ALERTE:     "bold dark_orange",
}


class DVAction(Enum):
    NONE   = auto()   # pas de DV détecté
    HDR10  = auto()   # DV → HDR10 (enlève RPU)
    DV     = auto()   # DV → DV (copy sans modification)
    SDR    = auto()   # DV → SDR (tone map P5, CPU, lent)


# Le sort du Dolby Vision tel qu'il s'affiche. Une seule source pour la
# décision, l'aperçu et l'écran des pistes, qui l'écrivaient chacun (L-13).
DV_SORTIE: dict["DVAction", str] = {
    DVAction.HDR10: "HDR10",
    DVAction.DV:    "DV",
    DVAction.SDR:   "SDR ⚠",
}

# Une piste écartée à la main : mêmes mots sur l'écran des pistes et dans la
# raison de la décision (L-15). Marqué ici, traduit à l'affichage.
EXCLU_MANUELLEMENT = N_("manually excluded")


def libelle_copie() -> str:
    """« → copie » : une piste recopiée telle quelle. Mêmes mots sur l'accueil,
    l'aperçu, l'écran des pistes et l'assistant (L-13)."""
    # TRANSLATORS: a track copied unchanged into the output ("→ copy").
    return f"→ {pgettext('track action', 'copy')}"


def libelle_ocr() -> str:
    """« → SRT (OCR) » : un sous-titre image que l'OCR remplace par du texte
    (IE-176). Mêmes mots sur l'écran des pistes et l'assistant."""
    # TRANSLATORS: an image subtitle converted to SRT text by character
    # recognition. "SRT" and "OCR" stay as they are.
    return "→ " + _("SRT (OCR)")


def libelle_srt(dec: "FileDecision") -> str:
    """« → SRT » : un sous-titre ASS/SSA converti en SRT, styles et polices
    abandonnés (IE-204) ; « → SRT + ASS » quand le profil garde l'ASS
    d'origine derrière son SRT (`ass_keep_original`, IE-210)."""
    return "→ SRT + ASS" if dec.profile.get("ass_keep_original", False) else "→ SRT"


def video_recopiee(action: "VideoAction", dv_action: "DVAction") -> bool:
    """Le flux vidéo sort-il tel quel, malgré une action d'encodage ?

    Conserver le Dolby Vision impose `-c:v copy` : le débit et la résolution
    demandés par le profil restent alors lettre morte. L'interface annonçait
    pourtant « → HEVC → DV » et nommait la sortie `.hevc-iris`, pour un fichier
    dont l'image n'avait pas bougé d'un bit — un débit de 60 Mb/s ressortait
    à 60 Mb/s sous un nom qui promettait l'inverse.
    """
    return dv_action == DVAction.DV and action in (
        VideoAction.ENCODE_HEVC, VideoAction.ENCODE_H264, VideoAction.ENCODE_AV1,
    )


def peut_reencoder_en_dv(info: "VideoInfo", target_w: int, target_h: int) -> bool:
    """Le Dolby Vision peut-il survivre à un réencodage de cette source ?

    Trois conditions, toutes nécessaires :

    - **Une couche de base HDR10** — `can_strip_dv` répond exactement à ça.
      Le profil 5 (base IPT-PQ) et le 8.4 (base HLG) en sont dépourvus :
      réinjecter leur RPU dans un flux HDR10 donnerait des couleurs fausses.
      Le profil 7 est éligible, son RPU étant converti en 8.1 au passage.
    - **Aucun changement de résolution** — le RPU est indexé image par image
      et décrit un cadrage ; redimensionner le rend faux.
    - **dovi_tool et mkvmerge présents**, comme pour le retrait du RPU.
    """
    return (_STRIP_DV_AVAILABLE
            and info.can_strip_dv
            and target_w == info.width
            and target_h == info.height)


def conversion_p5(info: "VideoInfo", dv_action: "DVAction") -> bool:
    """Un profil 5 converti en HDR10 ou en SDR ? Sa couche de base est en
    IPT-PQ : seul `libplacebo`, en appliquant le RPU, en tire des couleurs
    justes. Réencodée comme du YUV, l'image sortait verte et violette."""
    return info.dv_profile == 5 and dv_action in (DVAction.HDR10, DVAction.SDR)


@dataclass
class VideoDecision:
    action:          VideoAction
    reason:          str
    target_bitrate:  int    # bps — 0 si SKIP
    target_width:    int
    target_height:   int
    dv_action:       DVAction
    output_suffix:   str    # ".hevc-iris" | ".h264-iris" | … | "" (SKIP)
    upscale:         Optional["Agrandissement"] = None  # super-résolution décidée

    def label(self) -> str:
        if self.action == VideoAction.SKIP:
            return "← SKIP"
        if self.action == VideoAction.STRIP_DV:
            return f"→ {DV_SORTIE[DVAction.HDR10]}"
        if self.action == VideoAction.REMUX:
            return "→ remux"
        if video_recopiee(self.action, self.dv_action):
            return f"→ DV ({pgettext('track action', 'copy')})"
        # Un libellé par action : AV1 s'affichait « → H264 » (CR-17).
        codec = CODEC_PAR_ACTION[self.action]
        dv = (f" → {DV_SORTIE[self.dv_action]}"
              if self.dv_action in DV_SORTIE else "")
        sr = ""
        if self.upscale is not None:
            # D25 : `↑1080p`, et `×2` en deux passes.
            sr = f" ↑{self.upscale.palier}p" + (" ×2" if self.upscale.passes == 2 else "")
        return f"→ {codec}{dv}{sr}"

    def emphase(self) -> "Emphase":
        return emphase_video(self.action, self.dv_action)

    def style(self) -> str:
        """Style Rich de la décision — voir `Emphase`."""
        return STYLE_PAR_EMPHASE[self.emphase()]


def emphase_video(action: "VideoAction",
                  dv_action: "DVAction" = None) -> "Emphase":
    """Rôle d'une action vidéo, avec ou sans décision complète.

    L'écran des pistes classe une action seule pendant que l'utilisateur choisit
    un codec ; le browser classe une décision aboutie. Les deux passent par ici.
    """
    if action == VideoAction.SKIP:
        return Emphase.INACTION
    if action in (VideoAction.STRIP_DV, VideoAction.REMUX):
        return Emphase.SANS_PERTE
    # Vidéo recopiée : rien n'est recalculé, comme un remux.
    if dv_action is not None and video_recopiee(action, dv_action):
        return Emphase.SANS_PERTE
    # Le tone mapping détruit la plage dynamique, l'AV1 coûte des heures :
    # ce sont les deux seuls choix vidéo qui méritent d'alerter.
    if dv_action == DVAction.SDR or action == VideoAction.ENCODE_AV1:
        return Emphase.ALERTE
    return Emphase.ORDINAIRE


def emphase_dv(dv_action: "DVAction") -> "Emphase":
    """Rôle d'un traitement Dolby Vision, sur un écran comme dans un profil."""
    if dv_action == DVAction.SDR:
        return Emphase.ALERTE
    if dv_action == DVAction.DV:
        # Le flux vidéo est recopié tel quel : rien n'est recalculé.
        return Emphase.SANS_PERTE
    return Emphase.ORDINAIRE


def style_video(action: "VideoAction", dv_action: "DVAction" = None) -> str:
    return STYLE_PAR_EMPHASE[emphase_video(action, dv_action)]


def style_dv(dv_action: "DVAction") -> str:
    return STYLE_PAR_EMPHASE[emphase_dv(dv_action)]


# ─── Décision audio ───────────────────────────────────────────────────────────

class AudioAction(Enum):
    COPY      = auto()
    TRANSCODE = auto()
    EXCLUDE   = auto()


@dataclass
class AudioDecision:
    track:          AudioTrack
    action:         AudioAction
    reason:         str
    output_codec:   str   # "aac" | "ac3" | "eac3" | "copy" | ""
    output_bitrate: int   # bps, 0 si copy/exclude
    locked:         bool = False   # True = piste 0 (verrouillée par défaut)
    # Nombre de canaux en sortie quand il diffère de la source. 0 = inchangé.
    # Les encodeurs ac3 et eac3 s'arrêtent au 5.1 ; ffmpeg replie une source
    # 7.1 de lui-même. On le pose quand même explicitement : l'écran
    # d'encodage affiche la commande, et un downmix silencieux n'y serait
    # visible nulle part.
    output_channels: int = 0
    # Piste AAC stéréo écrite juste avant celle-ci (`audio_aac_fallback`) : un
    # client qui ne lit pas l'E-AC3 ou l'AC3 — Chrome — la joue sans que
    # Jellyfin transcode. Même piste source, deux sorties : voir `sorties_audio`.
    secours: Optional["AudioDecision"] = None

    def display(self) -> str:
        if self.action == AudioAction.EXCLUDE:
            return ""
        if self.secours is not None:
            return f"{self.secours._display_seule()} + {self._display_seule()}"
        return self._display_seule()

    def _display_seule(self) -> str:
        if self.action == AudioAction.COPY:
            return libelle_copie()
        canaux = ""
        if self.output_channels and self.output_channels != self.track.channels:
            canaux = f" {channel_layout_label(self.output_channels)}"
        return f"→ {self.output_codec}{canaux} {self.output_bitrate // 1000}k"

    @property
    def output_title(self) -> Optional[str]:
        """Titre corrigé quand le transcodage rend l'ancien faux, sinon None.

        Un « ENG VO : TrueHD 5.1 » devenu E-AC3 continuerait d'annoncer un
        codec absent du fichier — c'est ce que lisent les lecteurs, et la
        seule chose que voit l'utilisateur au moment de choisir sa piste.
        """
        if self.action != AudioAction.TRANSCODE:
            return None
        return retitle(self.track.title, self.output_codec,
                       self.track.channels, self.output_channels)

    @property
    def nom_sortie(self) -> str:
        """Le nom écrit sur la sortie : celui de la piste, corrigé s'il le
        faut, ou à défaut sa langue et son format de sortie (IE-230)."""
        if self.track.title:
            return self.output_title or self.track.title
        canaux = self.output_channels or self.track.channels
        if self.action == AudioAction.TRANSCODE:
            return nom_audio(self.track.language, self.output_codec, canaux)
        return nom_audio(self.track.language, self.track.codec, canaux,
                         self.track.profile)


# ─── Constantes partagées TUI (cycle codec / options bitrate / suffixes) ─────

ACTION_CYCLE: list["VideoAction"] = [
    VideoAction.ENCODE_HEVC,
    VideoAction.ENCODE_H264,
    VideoAction.ENCODE_AV1,
    VideoAction.SKIP,
]


def cycle_index(action: "VideoAction") -> int:
    """Position d'une action dans ACTION_CYCLE, pour un picker ou un cycle.

    Toute action n'y figure pas : STRIP_DV n'est pas un choix de codec, c'est
    ce que la décision propose d'elle-même quand le RPU peut partir sans
    réencodage. Il se range avec SKIP, les deux voulant dire « ne pas
    réencoder ». Sans ce repli, `.index()` levait un ValueError et l'écran
    Pistes plantait sur la touche codec.

    ENCODE_DV n'est pas non plus un choix — la décision le propose quand le
    RPU peut être réinjecté — mais c'est bien un réencodage HEVC : il se range
    avec HEVC, et surtout pas avec SKIP.
    """
    if action in ACTION_CYCLE:
        return ACTION_CYCLE.index(action)
    if action == VideoAction.ENCODE_DV:
        return ACTION_CYCLE.index(VideoAction.ENCODE_HEVC)
    return ACTION_CYCLE.index(VideoAction.SKIP)


def same_intent(choisie: "VideoAction", decidee: "VideoAction") -> bool:
    """Le choix du picker revient-il à ce que la décision proposait déjà ?

    Choisir « SKIP » sur un fichier dont la décision est STRIP_DV, c'est
    demander de ne pas réencoder — ce que le retrait du RPU fait déjà, en
    mieux. On lève alors la surcharge au lieu d'imposer un SKIP sec, qui
    laisserait le Dolby Vision en place sans que rien ne l'explique.

    De même, choisir « HEVC » sur une décision ENCODE_DV demande le réencodage
    que celle-ci fait déjà — en préservant le Dolby Vision par-dessus le
    marché. Imposer la surcharge le ferait perdre sans raison.
    """
    if choisie == decidee:
        return True
    if choisie == VideoAction.SKIP and decidee in (VideoAction.STRIP_DV,
                                                    VideoAction.REMUX):
        return True
    return choisie == VideoAction.ENCODE_HEVC and decidee == VideoAction.ENCODE_DV


BITRATE_OPTS_KBPS:     list[int] = [500, 800, 1000, 1500, 2000, 2200, 2500, 3000, 3500, 5000, 8000, 12000]
AV1_BITRATE_OPTS_KBPS: list[int] = [300, 500, 800, 1000, 1500, 2000, 2500, 3000, 4000, 6000]

# Codecs que le MP4 ne porte pas (ou pas utilement). Les noms varient selon
# la source — ffprobe dit "ass", mkvmerge "AdvancedSubStationAlpha" — d'où la
# comparaison par fragment plutôt que par égalité.
_MKV_ONLY_CODECS: tuple[str, ...] = (
    "ass", "ssa", "substation",              # sous-titres stylés
    "pgs", "vobsub", "dvdsub", "dvd_sub",    # sous-titres image
    "truehd", "mlp", "dts-hd", "dtshd",      # audio sans perte
    "flac", "pcm",
)


def _needs_mkv_codec(codec: str) -> bool:
    low = (codec or "").lower()
    return any(frag in low for frag in _MKV_ONLY_CODECS)


# Les deux sorties qui conservent le Dolby Vision — le réencodage avec RPU
# réinjecté, et la copie de repli quand ce réencodage n'est pas possible —
# portent le même suffixe : du point de vue de l'utilisateur, l'une comme
# l'autre rendent un fichier Dolby Vision. Ce qui les sépare est le débit, que
# la raison affichée explicite.
#
# Chaque suffixe est une caractéristique suivie de la marque `-iris` (§ 8.7).
SUFFIX_DV_COPIE = f".dv{MARQUE_IRIS}"

# Le codec qu'écrit chaque action qui encode, tel que l'écran le nomme.
CODEC_PAR_ACTION: dict["VideoAction", str] = {
    VideoAction.ENCODE_HEVC: "HEVC",
    VideoAction.ENCODE_DV:   "HEVC",
    VideoAction.ENCODE_H264: "H264",
    VideoAction.ENCODE_AV1:  "AV1",
}

SUFFIX_BY_ACTION: dict["VideoAction", str] = {
    VideoAction.ENCODE_HEVC: f".hevc{MARQUE_IRIS}",
    VideoAction.ENCODE_H264: f".h264{MARQUE_IRIS}",
    VideoAction.ENCODE_AV1:  f".av1{MARQUE_IRIS}",
    VideoAction.ENCODE_DV:   SUFFIX_DV_COPIE,
    VideoAction.STRIP_DV:    f".hdr10{MARQUE_IRIS}",
    VideoAction.REMUX:       f".remux{MARQUE_IRIS}",
    VideoAction.SKIP:        "",
}

# Les actions qui ne recalculent aucune image : rien, retrait du RPU, remux.
SANS_REENCODAGE = (VideoAction.SKIP, VideoAction.STRIP_DV, VideoAction.REMUX)

# Les langues dont un sous-titre image passe à l'OCR (IE-176), sous leur forme normalisée.
OCR_LANGUES = frozenset({"fre", "eng"})

# Les actions dont le suffixe nomme le codec du fichier produit — les seules
# qui autorisent le nom à perdre les marques de codec de la source (§ 8.7).
# `DV` et `HDR10` disent le traitement du Dolby Vision, pas le codec, et
# STRIP_DV ne réencode rien : le flux sort dans le codec que le nom annonce.
ACTIONS_CODEC_NOMME = frozenset({
    VideoAction.ENCODE_HEVC, VideoAction.ENCODE_H264, VideoAction.ENCODE_AV1,
})

# Les marques de Dolby Vision et de HDR qu'un nom de release porte (§ 8.7).
# `HDR10+` n'est pas dans le jeu du passage en HDR10 : le retrait du RPU le
# laisse intact, et l'écraser en `HDR10` effacerait une métadonnée présente.
# Il n'est faux qu'en sortie SDR, où il part avec le reste. Les releases
# l'écrivent aussi `HDR10Plus` ou `HDR10P` (IE-81).
JETONS_DV       = ("dolby vision", "dolby video", "dovi", "dv")
JETONS_HDR      = ("hdr10", "hdr")
JETONS_HDR_PLUS = ("hdr10+", "hdr10plus", "hdr10p")

# La profondeur, fausse en sortie SDR quand celle-ci ressort en 8 bits : le
# tone mapping finit sur `format=yuv420p` (`_SDR_TONEMAP_FILTER`), et seul le
# HEVC de NVENC repasse en 10 bits derrière (IE-201, `_HEVC_SDR_10_BITS`). En
# sortie HDR10 elle reste vraie — `yuv420p10le`, sans quoi la courbe PQ
# étalerait ses dégradés sur 256 niveaux.
JETONS_10_BITS = ("10 bits", "10 bit")

# Les marques qui disent déjà la caractéristique d'un suffixe, quand elle en a
# d'autres que son propre nom. Un `HDR10+` vaut annonce du HDR10 : la couche de
# base y est.
_JETONS_CARACTERISTIQUE: dict[str, tuple[str, ...]] = {
    "dv":    JETONS_DV,
    "hdr10": JETONS_HDR_PLUS + ("hdr10",),
}


def suffixe_sans_redite(stem: str, suffix: str) -> str:
    """Le suffixe privé de sa caractéristique si le stem l'annonce déjà.

    `Film.2160p.DV` dont le Dolby Vision est conservé sort `Film.2160p.dv-iris`,
    pas `Film.2160p.DV.dv-iris` ; ramené en HDR10, son `DV` devient `HDR10`
    (`_stem_a_jour`) et le suffixe n'a plus à le redire. Un nom qui ne
    l'annonçait pas la reçoit : `Film.2160p` → `Film.2160p.hdr10-iris`.

    La caractéristique reste quand la retirer changerait la nature du nom :
    un `Film.DV.join` dont le DV est conservé sortirait `Film.DV.join-iris`,
    que le filtre prendrait pour un collage à encoder (`ENTREES_IRIS`).
    """
    if not suffix.endswith(MARQUE_IRIS):
        return suffix
    caracteristique = suffix[1: -len(MARQUE_IRIS)]
    jetons = _JETONS_CARACTERISTIQUE.get(caracteristique, (caracteristique,))
    if (porte_marque(stem, jetons)
            and deja_produit(stem + MARQUE_IRIS) == deja_produit(stem + suffix)):
        return MARQUE_IRIS
    return suffix

# Les marques audio qu'un nom porte, par famille de codec source. Le nom d'un
# fichier ne cite qu'un format — celui qui a motivé la release — et c'est la
# famille qu'il écrit, pas la variante exacte que déclare ffprobe.
JETONS_AUDIO: dict[str, tuple[str, ...]] = {
    "truehd": ("truehd", "true-hd", "mlp"),
    "dts":    ("dts-hd ma", "dts-hd hr", "dts-hd", "dtshd", "dts:x", "dts-x",
               "dts-es", "dts"),
    "eac3":   ("e-ac3", "eac3", "ddp", "dd+"),
    "ac3":    ("ac3", "dd"),
    "flac":   ("flac",),
    "pcm":    ("lpcm", "pcm"),
    "aac":    ("aac",),
}


def famille_audio(codec: str) -> str:
    """La famille de marques d'un codec lu par ffprobe.

    Les variantes DTS sortent toutes de ffprobe sous « dts », mais le PCM
    porte une douzaine de noms (`pcm_s16le`, `pcm_bluray`…) qu'aucun nom de
    fichier n'écrit tels quels.
    """
    c = codec.lower()
    return "pcm" if c.startswith("pcm") else c


# ─── Décision globale ─────────────────────────────────────────────────────────

@dataclass
class VideoOverride:
    """Surcharge manuelle des paramètres vidéo depuis le TUI (par fichier)."""
    action:        Optional["VideoAction"]  = None
    bitrate:       Optional[int]            = None  # bps, None = conserver
    dv_action:     Optional["DVAction"]     = None
    delete_source: Optional[bool]           = None  # None = suivre profil


@dataclass
class TracksSelection:
    """Sélection manuelle audio + sous-titres + override vidéo depuis le TUI.
    launch_mode : None = pas de lancement, "dryrun" = dry run, "run" = run immédiat.
    """
    audio:             list[int]                 = field(default_factory=list)
    subtitles:         list[int]                 = field(default_factory=list)
    launch_mode:       str | None                = None  # None | "dryrun" | "run"
    video_override:    Optional["VideoOverride"] = None
    subtitle_indices:  Optional[list[int]]       = None  # None = toutes les pistes



@dataclass
class FileDecision:
    info:              VideoInfo
    profile:           Profile
    video:             VideoDecision
    audio:             list[AudioDecision]  = field(default_factory=list)
    subtitle_indices:       list[int] | None = None  # None = tout garder
    delete_source_override: bool | None      = None  # None = suivre la session
    external_tracks:   list["ExternalTrack"] = field(default_factory=list)
    # Fichier réellement donné à ffmpeg, quand il diffère de la source : c'est
    # le cas après un mux préalable, qu'une piste étirée impose. `info.path`
    # reste la source, dont dépend le nom de sortie — l'intermédiaire vit dans
    # le dossier temporaire et ne doit pas déterminer où le résultat atterrit.
    encode_source:     Path | None = None
    # Les pistes greffées par ce mux préalable. Elles quittent
    # `external_tracks` — ffmpeg ne doit plus les rouvrir comme entrées — mais
    # elles sont dans l'intermédiaire, et tout ce qui en dépend (mapping,
    # conteneur) doit continuer à les voir.
    premuxed_tracks:   list["ExternalTrack"] = field(default_factory=list)
    # Nom de sortie figé par `resoudre_sorties()`. Tant qu'il est None,
    # `output_path` recalcule un nom déterministe ; une fois posé, il ne bouge
    # plus — y compris après que le fichier a été écrit. Voir `resoudre_sorties`.
    output_override:   Path | None = None
    # Dossier où écrire quand celui de la source est en lecture seule — un ISO
    # monté (IE-118). None = à côté de la source. La sortie et les
    # intermédiaires y vont ensemble : voir `dossier_sortie`.
    output_dir:        Path | None = None

    @property
    def filtre_entrelacement(self) -> str | None:
        """Le filtre qui rend l'image progressive, quand l'image est recalculée
        : `bwdif` pour une vraie vidéo entrelacée (IE-122), télécinéma inverse
        pour un film (IE-174). Ni une copie, ni le retrait du RPU, ni le
        réencodage Dolby Vision — un flux DV n'est jamais entrelacé."""
        from .entrelacement import filtre
        if (self.video.action not in (VideoAction.ENCODE_HEVC,
                                      VideoAction.ENCODE_H264,
                                      VideoAction.ENCODE_AV1)
                or video_recopiee(self.video.action, self.video.dv_action)):
            return None
        return filtre(self.info)

    @property
    def desentrelace(self) -> bool:
        """L'encodage désentrelace-t-il (ou réapparie-t-il les demi-images) ?"""
        return self.filtre_entrelacement is not None

    @property
    def telecine_inverse(self) -> bool:
        """Le désentrelacement est-il un télécinéma inverse ?"""
        return (self.filtre_entrelacement or "").startswith("fieldmatch")

    @property
    def kept_subtitles(self) -> list:
        """Pistes de sous-titres retenues par la sélection (None = toutes).

        Le conteneur peut en écarter d'autres ensuite — voir
        `sous_titres_ecartes` et `subtitles_finales`.
        """
        # Une piste non portable (télétexte) ne passe pas, même cochée à la main.
        if self.subtitle_indices is None:
            return [st for st in self.info.subtitle_tracks if st.portable]
        return [st for st in self.info.subtitle_tracks
                if st.index in self.subtitle_indices and st.portable]

    @property
    def subtitles_finales(self) -> list:
        """Ce qui atterrira vraiment dans le fichier de sortie."""
        ecartes = self.sous_titres_ecartes
        return [st for st in self.kept_subtitles if st not in ecartes]

    @property
    def sous_titres_ocr(self) -> list:
        """Les PGS et VobSub de la sortie que l'OCR remplace par un SRT
        (IE-176, IE-179).

        Français et anglais seulement : seconv n'a de liste de correction que
        pour eux ici, et sans elle le texte sort cinq fois plus fautif. Les
        forcés aussi. Pas sur un titre de disque, dont la lecture passe par
        un intermédiaire, ni sur les deux chemins Dolby Vision qui écrivent
        la sortie sans `encoder.build_command`. Sans seconv, rien : le PGS
        reste.
        """
        return [st for st in self.subtitles_finales if ocr_prevu(self, st)]

    @property
    def sous_titres_ass(self) -> list:
        """Les ASS/SSA de la sortie convertis en SRT (`ass_to_srt`, IE-204).
        Mêmes chemins que l'OCR ; une piste de panneaux ou de chansons reste."""
        return [st for st in self.subtitles_finales if ass_converti(self, st)]

    def _mkv_impose_par_l_audio(self) -> bool:
        """Une piste sans perte recopiée telle quelle ne tient pas en MP4.

        On ne la sacrifie jamais : c'est une piste que l'utilisateur a demandé
        de conserver, et la perdre serait une perte de contenu, pas de
        confort.
        """
        if any(ad.action == AudioAction.COPY and ad.track.is_lossless
               for ad in self.audio):
            return True
        # Une piste audio greffée suit la règle du profil (IE-125) : sans perte,
        # elle n'est recopiée — donc n'impose le MKV — qu'avec preserve_hd_audio.
        # `copier_pistes` la convertit en AAC (IE-229).
        copie_hd = (self.profile.get("preserve_hd_audio", False)
                    and not self.profile.get("copier_pistes", False))
        return any(_needs_mkv_codec(ext.codec)
                   and (ext.kind != TrackKind.AUDIO or copie_hd)
                   for ext in self.external_tracks + self.premuxed_tracks)

    @property
    def sous_titres_ecartes(self) -> list:
        """Sous-titres que le conteneur MP4 oblige à laisser de côté.

        Vide hors du mode `container = "mp4"`. Ne sont écartés que les
        sous-titres que le MP4 ne porte pas (image, stylés) **doublés** par un
        texte qu'il porte, de même langue et de même nature (forcé ou complet),
        la règle de `_pgs_doubles` : les écarter ne coûte rien. Dès qu'un seul
        n'est pas doublé, c'est le conteneur qui cède — rien n'est écarté, la
        sortie est un MKV. Un ASS français disparaissait derrière un SRT
        anglais (CR-119).
        """
        if self.profile.get("container", "auto") != "mp4":
            return []
        # Si l'audio impose déjà le Matroska, la sortie y reste : rien à
        # écarter, et pas de circularité avec `needs_mkv`.
        if self._mkv_impose_par_l_audio():
            return []
        kept     = self.kept_subtitles
        hors_mp4 = [st for st in kept
                    if st.is_image_based or _needs_mkv_codec(st.codec)]
        textes   = {(normalize_language(st.language), st.is_forced) for st in kept
                    if st not in hors_mp4}
        if not hors_mp4 or not all(
                _langue_dite(st.language)
                and (normalize_language(st.language), st.is_forced) in textes
                for st in hors_mp4):
            return []
        return hors_mp4

    @property
    def needs_mkv(self) -> bool:
        """
        Le conteneur de sortie doit-il être du Matroska ?

        Le critère porte sur ce que le fichier de sortie va contenir : pas son
        histoire, et pas non plus les pistes écartées. Seuls les sous-titres
        image, les sous-titres stylés (ASS/SSA) et l'audio sans perte
        obligent au MKV — un SubRip n'a aucun style à perdre en mov_text.

        Le profil peut forcer la main dans un sens comme dans l'autre, mais
        jamais au prix d'une piste perdue en silence : en `container = "mp4"`,
        un contenu qui ne rentre pas fait revenir au MKV plutôt que
        disparaître.
        """
        voulu = self.profile.get("container", "auto")
        if voulu == "mkv":
            return True

        # Un réencodage qui préserve le Dolby Vision suit la règle commune
        # depuis IE-108 : mkvmerge recompose un Matroska, que ffmpeg remuxe en
        # MP4 `hvc1` avec sa boîte `dvcC` quand le contenu le permet. Sur le
        # G3, ce MP4 passe en lecture directe avec le Dolby Vision ; le MKV
        # plante l'appli Jellyfin. Un profil 7 y est converti en 8.1.

        # Le retrait du RPU passe par mkvmerge en MKV, par le filtre
        # `dovi_rpu` de ffmpeg en MP4. Ce filtre ne retire que le RPU : la
        # couche d'amélioration d'un profil 7 resterait dans le flux, et seul
        # `dovi_tool remove`, donc le chemin MKV, l'enlève.
        if (self.video.action == VideoAction.STRIP_DV
                and self.info.dv_profile == 7):
            return True

        if self._mkv_impose_par_l_audio():
            return True

        return any(st.is_image_based or _needs_mkv_codec(st.codec)
                   for st in self.subtitles_finales)

    @property
    def output_container(self) -> str:
        return ".mkv" if self.needs_mkv else ".mp4"

    @property
    def output_path(self) -> Path:
        """Où le résultat sera écrit.

        Déterministe et sans accès disque tant que `resoudre_sorties()` n'a
        pas figé de nom : deux lectures rendent la même chose, avant comme
        après l'encodage. C'est ce que supposent le nettoyage d'une sortie
        partielle et le contrôle d'existence de l'écran d'encodage.
        """
        if self.output_override is not None:
            return self.output_override
        stem   = self.info.stem_sortie
        suffix = self.video.output_suffix
        ext    = self.output_container
        if not suffix and self.external_tracks:
            # SKIP + pistes externes : pas de suffixe de codec, donc rien ne
            # distinguerait la sortie de la source. On mux sous `.mux-iris`,
            # en Matroska — mkvmerge n'écrit rien d'autre, et c'est ce nom que
            # `muxer.mux_output_path` lui donne (CR-15).
            suffix = MUX_SUFFIX
            ext    = ".mkv"
        if suffix:
            # La marque se remplace, elle ne s'empile pas : réencoder un
            # `Film.av1-iris` en HEVC donne `Film.hevc-iris`, pas
            # `Film.av1-iris.hevc-iris`. Le nom dit ce que le fichier est.
            # Le groupe de la release part ensuite : il signait la source.
            stem = stem_sans_groupe(stem_sans_suffixe_produit(stem))
        stem = self._stem_a_jour(stem)
        return self.dossier_sortie / f"{stem}{suffixe_sans_redite(stem, suffix)}{ext}"

    @property
    def dossier_sortie(self) -> Path:
        """Où vont la sortie et les intermédiaires du traitement."""
        return self.output_dir or self.info.dossier

    def _stem_a_jour(self, stem: str) -> str:
        """Le stem dont les marques disent le fichier produit, pas la source.

        Quatre réécritures indépendantes, chacune ne jouant que si la
        propriété qu'elle décrit change vraiment (§ 8.7). Aucune ne touche la
        source : c'est le nom du fichier écrit qui se corrige.

        SKIP est écarté d'un bloc : la seule sortie qu'il produit est une
        greffe de pistes (`.mux-iris`), que mkvmerge recopie sans rien convertir.
        Le fichier y garde jusqu'à son RPU Dolby Vision — quand `dovi_tool`
        manque, la décision retombe sur SKIP en gardant `dv_action`.
        """
        if self.video.action == VideoAction.SKIP:
            return stem
        if self.video.action == VideoAction.REMUX:
            # L'image sort telle quelle : seule la marque audio peut mentir.
            return self._stem_audio_a_jour(stem)
        if self._codec_dit_par_le_suffixe:
            # Le suffixe dit le codec de sortie : les marques que le nom
            # portait pour la source n'ont plus rien à annoncer.
            stem = stem_sans_marque_codec(stem)
        if self.video.dv_action == DVAction.HDR10:
            # Le RPU part, la couche de base reste : le fichier est un HDR10,
            # et son nom l'annonce à la place du Dolby Vision.
            stem = stem_marques_remplacees(stem, JETONS_DV + JETONS_HDR,
                                           "HDR10")
        elif self.video.dv_action == DVAction.SDR:
            # Une sortie SDR ne s'annonce pas : les marques partent, aucune ne
            # la remplace. La profondeur va avec quand le fichier ressort en
            # 8 bits ; un HEVC de NVENC ressort en 10 bits (IE-201), et son
            # `10bits` reste vrai.
            jetons = JETONS_DV + JETONS_HDR + JETONS_HDR_PLUS
            if not (self.video.action == VideoAction.ENCODE_HEVC
                    and _HEVC_SDR_10_BITS):
                jetons += JETONS_10_BITS
            stem = stem_marques_retirees(stem, jetons)
        stem = self._stem_audio_a_jour(stem)
        if self.video.upscale is not None:
            # Agrandi : le palier atteint, et la mention `upscaled` (D21).
            stem = stem_agrandi(stem, self.video.upscale.palier)
        elif self._definition_abaissee:
            # Le nom dit ce que le fichier est : un `Film.2160p` sorti en
            # 1080p ne garde pas la marque de sa source.
            stem = stem_resolution_ramenee(stem, f"{self.video.target_height}p")
        return stem

    def _stem_audio_a_jour(self, stem: str) -> str:
        """Le stem dont la marque audio annonce le format écrit.

        Un `Film.TrueHD.7.1` dont la piste sort en E-AC3 5.1 annonçait un
        format absent du fichier — le même mensonge que `retitle()` corrige
        dans le titre des pistes, à ceci près que le nom du fichier est ce
        qu'on lit en premier.

        Une famille qu'une piste conserve n'est pas touchée : sur un fichier
        dont le DTS est recopié et le TrueHD transcodé, `DTS` reste vrai. Et
        la disposition comme la mention Atmos ne bougent qu'avec le codec —
        les objets sonores ne survivent pas à une conversion vers AC3 ou
        E-AC3, mais un nom qui ne dit rien du format n'a jamais menti.

        Une piste **écartée** dont plus aucune piste gardée ne porte la
        famille ment autant : une TrueHD Atmos écartée au profit de son cœur
        AC-3 laissait `TrueHD.7.1.Atmos` sur un fichier en AC-3 5.1 (CR-18).
        Sa marque prend le format de la première piste gardée.
        """
        gardees = {famille_audio(ad.track.codec) for ad in self.audio
                   if ad.action == AudioAction.COPY}
        sortie = next((ad for ad in self.audio if ad.action != AudioAction.EXCLUDE),
                      None)
        for ad in self.audio:
            if ad.action == AudioAction.TRANSCODE:
                codec, canaux = ad.output_codec, ad.output_channels or ad.track.channels
            elif ad.action == AudioAction.EXCLUDE and sortie is not None:
                if sortie.action == AudioAction.TRANSCODE:
                    codec = sortie.output_codec
                    canaux = sortie.output_channels or sortie.track.channels
                else:
                    codec, canaux = sortie.track.codec, sortie.track.channels
                if famille_audio(codec) == famille_audio(ad.track.codec):
                    continue
            else:
                continue
            jetons = JETONS_AUDIO.get(famille_audio(ad.track.codec))
            if not jetons or famille_audio(ad.track.codec) in gardees:
                continue
            label  = _CODEC_LABELS.get(codec, codec.upper())
            ecrit  = stem_marques_remplacees(stem, jetons, label)
            if ecrit == stem:
                continue
            stem = stem_marques_retirees(ecrit, ("atmos",))
            if canaux != ad.track.channels:
                stem = stem_marques_remplacees(
                    stem, (channel_layout_label(ad.track.channels),),
                    channel_layout_label(canaux))
        return stem

    @property
    def _codec_dit_par_le_suffixe(self) -> bool:
        """Le suffixe produit annonce-t-il le codec du fichier écrit ?

        Seul un vrai réencodage vers un codec nommé le fait. Une vidéo
        recopiée (DV conservé, `-c:v copy`) sort dans le codec de la source :
        la marque du nom reste vraie, et l'effacer perdrait l'information au
        profit d'un `.dv-iris` qui ne la porte pas.
        """
        return (self.video.action in ACTIONS_CODEC_NOMME
                and not video_recopiee(self.video.action, self.video.dv_action))

    @property
    def _definition_abaissee(self) -> bool:
        """La sortie sera-t-elle moins définie que la source ?

        Une vidéo recopiée sort à la définition d'origine quoi qu'annoncent
        `target_width/height` — conserver le Dolby Vision impose `-c:v copy`,
        et la résolution du profil y reste lettre morte (voir
        `video_recopiee`). Renommer sur la seule cible mentirait.
        """
        return (self.video.target_height < self.info.height
                and not video_recopiee(self.video.action, self.video.dv_action))

    @property
    def audio_summary(self) -> str:
        """Résumé des pistes conservées pour la colonne Audio du browser.

        Le retrait du RPU faisait exception ici : il recopiait l'audio en bloc,
        et afficher la sélection du profil aurait menti. Il applique la
        décision depuis la v0.8.8.0 — les pistes transcodées passent par un
        Matroska audio produit à part, les exclues par `--audio-tracks` — et
        c'est l'exception qui mentait, en promettant des pistes que le fichier
        n'aurait pas.
        """
        # Les pistes d'un même format se regroupent : « ac3 5.1 fre+eng » au
        # lieu de « ac3 5.1 fre  ac3 5.1 eng ». La colonne Audio montre toutes
        # les pistes, et répéter le format prenait la place du nom de fichier
        # (revue du 2026-11-08). L'ordre est celui de la première piste de
        # chaque format.
        formats: dict[tuple[str, str], list[str]] = {}
        secours = {id(ad.secours) for ad in self.audio if ad.secours is not None}
        for ad in sorties_audio(self.audio):
            t = ad.track
            cle = ((ad.output_codec,
                    channel_layout_label(ad.output_channels or t.channels))
                   if id(ad) in secours else (t.codec, t.channel_layout))
            formats.setdefault(cle, []).append(t.language or "?")
        return ("  ".join(f"{codec} {canaux} {'+'.join(langues)}"
                          for (codec, canaux), langues in formats.items())
                or "—")


# ─── Logique vidéo ────────────────────────────────────────────────────────────

# Codecs vidéo qu'une chaîne de lecture grand public prend en charge sans
# transcodage — téléviseurs, clients mobiles, décodeurs matériels. Tout le
# reste (VP9, AV1, VC-1, MPEG-2, DivX…) est réencodé, **quelle que soit sa
# résolution** : un fichier illisible chez le destinataire ne devient pas
# lisible parce que son débit est raisonnable.
#
# L'AV1 y figure comme *source* à convertir et non comme cible : les décodeurs
# matériels ne le prennent que sur les modèles récents, et le tour de la
# question se pose au cas par cas.
CODECS_LISIBLES: frozenset[str] = frozenset({"h264", "hevc"})


# Tolérance autour du débit cible, en pourcents. La cible est une moyenne
# visée : en VBR avec 50 % de marge (`encoder.py`), une sortie réussie la
# dépasse de quelques pourcents. Sans tolérance, une sortie à 2 100k pour
# 2 000k visés repartait en CAS 1 au scan suivant — réencoder du HEVC en HEVC
# pour 5 % d'octets, au prix d'une génération de perte. Seul le côté haut
# compte : une source sous la cible n'est jamais réencodée pour son débit.
TOLERANCE_DEBIT_PCT = 10


def debit_au_dessus_de_la_cible(bitrate: int, target_bps: int) -> bool:
    """La source dépasse-t-elle la cible de plus que la tolérance ?"""
    return bitrate * 100 > target_bps * (100 + TOLERANCE_DEBIT_PCT)


# Conversion H.264 → HEVC à débit dérivé de la source (IE-202), opt-in par
# profil. Règle mesurée et tranchée avec l'utilisateur le 2026-11-29 (IE-207,
# `docs/determination-debit.fr.md` § 7) : 0,85 × source sous 5 Mb/s, 0,70
# au-dessus, raccordées à 4 250k pour que la cible ne saute jamais ; rien
# sous 3 000k (traînées visibles dès 2 750k) ; pas sous 1080p (H.264 y reste
# la sortie).
RATIO_H264_HAUT = 0.70
RATIO_H264_BAS = 0.85
RACCORD_H264_KBPS = 4250
PLANCHER_H264_KBPS_DEFAUT = 3000


def cible_h264(source_bps: int) -> int:
    """Débit HEVC d'un H.264 converti, avant le plafond du palier (bps, au k)."""
    cible = max(RATIO_H264_HAUT * source_bps,
                min(RATIO_H264_BAS * source_bps, RACCORD_H264_KBPS * 1000))
    # Au kilo-bit près : la cible s'affiche et se choisit en `k`.
    return int(cible) // 1000 * 1000


def cible_conversion_h264(info: VideoInfo, profile: Profile,
                          action: VideoAction, target_bps: int) -> Optional[int]:
    """Le débit visé d'un H.264 converti en HEVC, ou None s'il ne l'est pas.

    La décision comparait le débit de la source à la cible du profil sans
    regarder le codec : un H.264 à 5 000k avec une cible de 8 000k était
    laissé tel quel, alors que le HEVC tient la même image en moins de place.
    Le profil qui l'active (`convert_h264`) le convertit à `cible_h264`,
    jamais au-dessus de sa propre cible.

    Appelée avant le CAS 1 : au-dessus du palier, la règle donne le palier
    comme lui, mais une source sous le plancher et au-dessus du palier + 10 %
    reste au CAS 1 (réencodée au palier). Une sortie de la conversion est du
    HEVC : elle ne repart pas au scan suivant, rien ici ne regarde un HEVC.
    """
    if not profile.get("convert_h264", False):
        return None
    if action != VideoAction.ENCODE_HEVC or info.codec.lower() != "h264":
        return None
    plancher = profile.get("h264_min_kbps", PLANCHER_H264_KBPS_DEFAUT) * 1000
    if not info.bitrate or info.bitrate < plancher:
        return None
    return min(cible_h264(info.bitrate), target_bps)


# 4K ramenée en 1080p, débit sous le palier (CAS 2) : mesuré le 2026-11-28
# (IE-207, `docs/determination-debit.fr.md` § 5). Le débit de la 4K, recopié
# tel quel, gaspillait ; 0,85 × source garde la qualité, 2 000k est le
# plancher sous lequel la 1080p se dégrade. Jamais au-dessus de la source.
RATIO_REDUCTION_4K = 0.85
PLANCHER_REDUCTION_KBPS = 2000


def cible_reduction_4k(source_bps: int, target_bps: int) -> int:
    """Débit d'une 4K ramenée en 1080p sous son palier (bps, au k)."""
    cible = max(PLANCHER_REDUCTION_KBPS * 1000, int(source_bps * RATIO_REDUCTION_4K))
    return min(target_bps, cible // 1000 * 1000, source_bps)


# Le retrait du RPU demande dovi_tool *et* mkvmerge. Sans eux, proposer
# « → HDR10 » serait proposer une action qui échouera au lancement : la
# décision retombe sur SKIP. L'application le renseigne au démarrage.
_STRIP_DV_AVAILABLE = False


def set_strip_dv_available(ok: bool) -> None:
    """Déclare si dovi_tool et mkvmerge sont tous deux disponibles."""
    global _STRIP_DV_AVAILABLE
    _STRIP_DV_AVAILABLE = ok


# Le HEVC d'une sortie SDR part-il en 10 bits sur cette machine ? Le nom de
# sortie garde alors son `10bits`. L'application le renseigne après le sondage
# des encodeurs (`encoder.hevc_sdr_en_10_bits`) ; faux sans sondage, comme le
# format que choisit l'encodeur.
_HEVC_SDR_10_BITS = False


def set_hevc_sdr_10_bits(ok: bool) -> None:
    """Déclare si une sortie SDR en HEVC sort en 10 bits (IE-201)."""
    global _HEVC_SDR_10_BITS
    _HEVC_SDR_10_BITS = ok


_NEAR_1080P_CACHE: tuple[int, int] | None = None


def _near_1080p_thresholds() -> tuple[int, int]:
    """Seuils (largeur, hauteur) au-delà desquels une source est traitée 1080p.

    Lus depuis [decision] dans config.toml, mis en cache au premier appel.
    Permet de couvrir les sources rognées (ex. 1918x1040) sans rabattre en 720p.
    """
    global _NEAR_1080P_CACHE
    if _NEAR_1080P_CACHE is None:
        try:
            from . import config as _cfg
            d = _cfg.load().get("decision", {})
            _NEAR_1080P_CACHE = (
                int(d.get("near_1080p_min_width",  1600)),
                int(d.get("near_1080p_min_height",  850)),
            )
        except Exception:
            _NEAR_1080P_CACHE = (1600, 850)
    return _NEAR_1080P_CACHE


def _resolve_limits(info: VideoInfo, profile: Profile) -> tuple[int, int, int]:
    """Retourne (limit_w, limit_h, bucket_h).

    limit_w/limit_h : dimensions max de la sortie (downscale si source > limit).
    bucket_h        : hauteur de référence pour le calcul du bitrate (720/1080/2160).

    Les seuils se lisent sur le grand et le petit côté, et le cadre se pose
    dans l'orientation de la source : une vidéo verticale garde sa définition
    là où une horizontale la garderait (CR-114).
    """
    keep_4k      = profile.get("keep_4k", False)
    vertical     = info.height > info.width

    def cadre(largeur: int, hauteur: int, tranche: int) -> tuple[int, int, int]:
        return (hauteur, largeur, tranche) if vertical else (largeur, hauteur, tranche)

    if info.is_4k:
        if keep_4k:
            return info.width, info.height, 2160
        return cadre(1920, 1080, 1080)

    near_w, near_h = _near_1080p_thresholds()
    grand, petit   = max(info.width, info.height), min(info.width, info.height)
    if grand >= near_w or petit >= near_h:
        # Source ≈ 1080p (possiblement rognée) → conserve la résolution d'origine.
        return info.width, info.height, 1080

    return cadre(1280, 720, 720)


# ─── Agrandissement par super-résolution (IE-167) ─────────────────────────────
# Règle de la note `conception_upscaling_2026-11-03.md`, § 2 (décisions D3, D4,
# D5, D15, D22). Seule la décision est prise ici : l'encodeur n'agrandit pas
# encore (IE-168).

# (largeur, hauteur, palier) des cadres, du plus petit au plus grand.
PALIERS_AGRANDISSEMENT: tuple[tuple[int, int, int], ...] = (
    (854, 480, 480), (1280, 720, 720), (1920, 1080, 1080))

# Mesuré le 2026-11-29 (`docs/determination-debit.fr.md` § 6) : l'agrandissement
# paie sur une SD vers 2 500k, pas sur une 720p.
SEUIL_AGRANDISSEMENT_SD = 576
# Grand côté d'une SD : 1 024, la largeur affichée d'une PAL 16:9 anamorphique.
# Une 720p au format scope (1280×536) a moins de 576 lignes mais n'est pas une
# SD (revue IE-208, I5).
SEUIL_AGRANDISSEMENT_SD_LARGEUR = 1024
DEBIT_UPSCALE_SD_KBPS_DEFAUT = 2500

_FACTEURS_CACHE: tuple[float, float] | None = None


def _facteurs_agrandissement() -> tuple[float, float]:
    """(zone morte, plafond), lus dans [decision] de config.toml
    (`upscale_min_factor`, `upscale_max_factor`), mis en cache au premier appel."""
    global _FACTEURS_CACHE
    if _FACTEURS_CACHE is None:
        try:
            from . import config as _cfg
            d = _cfg.load().get("decision", {})
            _FACTEURS_CACHE = (float(d.get("upscale_min_factor", 1.2)),
                               float(d.get("upscale_max_factor", 2.7)))
        except Exception:
            _FACTEURS_CACHE = (1.2, 2.7)
    return _FACTEURS_CACHE


@dataclass(frozen=True)
class PalierCible:
    """Ce que la règle retient pour une source plus petite que le cadre 1080p."""
    largeur:  int     # cadre visé
    hauteur:  int
    palier:   int     # 480, 720 ou 1080 : tranche de débit
    facteur:  float   # pour tenir dans le cadre
    agrandir: bool    # False : zone morte, ou source trop petite


@dataclass(frozen=True)
class Agrandissement:
    """La super-résolution décidée pour un fichier."""
    palier:  int
    facteur: float
    passes:  int      # 1, ou 2 (deux passes ×2 puis réduction au cadre, D14)


def palier_cible(largeur: int, hauteur: int, zone_morte: float, plafond: float,
                 passes: int = 1) -> PalierCible | None:
    """Le cadre visé par une source de `largeur`×`hauteur` (pixels carrés).

    None : la source touche déjà un bord du cadre 1080p, la règle ne la
    concerne pas. Sinon, le **plus haut** cadre atteint sans dépasser le
    plafond (D22) : un DVD va en 1080p. Parcourus de haut en bas, la zone
    morte ne peut jouer qu'au cadre 1080p. Une source qui dépasse le plafond
    même vers 480p reste native, en tranche 480p (D20).

    En deux passes, la sortie vise toujours le cadre 1080p et le plafond ne
    s'applique pas (D15) ; la zone morte, si.
    """
    def facteur(cadre: tuple[int, int, int]) -> float:
        return min(cadre[0] / largeur, cadre[1] / hauteur)

    plus_grand = PALIERS_AGRANDISSEMENT[-1]
    if facteur(plus_grand) <= 1.0:
        return None
    candidats = (plus_grand,) if passes == 2 else reversed(PALIERS_AGRANDISSEMENT)
    for cadre in candidats:
        f = facteur(cadre)
        if passes == 2 or f <= plafond:
            return PalierCible(*cadre, facteur=f, agrandir=f >= zone_morte)
    w, h, palier = PALIERS_AGRANDISSEMENT[0]
    return PalierCible(w, h, palier, facteur(PALIERS_AGRANDISSEMENT[0]), agrandir=False)


def _refus_agrandissement(info: VideoInfo) -> str | None:
    """Pourquoi une source que la règle agrandirait ne le sera pas, ou None.

    Pas de repli sur une interpolation classique (D10) : la source garde sa
    définition, et la raison le dit.
    """
    if source_hdr(info):
        return _("HDR source")
    from . import dovi
    if dovi.ffmpeg_dv() is None:
        return _("needs ffmpeg with libplacebo")
    if dovi.refus_pilote():
        # Il encoderait au milieu du lot : refusé ici, raison dite au lancement.
        return _("the libplacebo tool cannot encode on the graphics card")
    from . import super_resolution
    return super_resolution.refus(dovi.ffmpeg_dv())


def _decide_dv(info: VideoInfo, profile: Profile) -> DVAction:
    if info.dv_profile is None:
        return DVAction.NONE
    # Profil sans la clé : "sdr", comme le profil plancher. C'est le seul
    # repli qui rend un fichier lisible partout — un HDR10 sort délavé sur
    # un téléviseur qui ne le gère pas, et un profil muet ne dit rien de ce
    # que sait faire l'écran de destination.
    opt = profile.get("dolby_vision", "sdr").lower()
    if opt == "dv":
        return DVAction.DV
    if opt == "sdr":
        return DVAction.SDR
    return DVAction.HDR10  # "hdr10" ou valeur inconnue


def decide_video(info: VideoInfo, profile: Profile,
                 agrandir: Optional[bool] = None,
                 passes: Optional[int] = None) -> VideoDecision:
    """La décision vidéo : super-résolution si elle s'applique, sinon les
    quatre cas de la spec.

    `agrandir` et `passes` : choix faits pour ce fichier dans le Dry run
    (D23, D24), dans les deux sens ; None suit le profil (`upscale`,
    `upscale_passes`). Profil sans `upscale` et aucun choix : comportement
    d'avant, à l'identique.
    """
    demande = profile.get("upscale", False) if agrandir is None else agrandir
    # SD seulement (IE-207) : une 720p agrandie ne fait pas mieux, encodée,
    # que la 720p laissée au lecteur. Au-delà de 576 lignes au petit côté ou
    # de 1 024 pixels au grand (une vidéo verticale s'y lit tournée), décision
    # classique, comme sans agrandissement.
    petit, grand = sorted((info.largeur_affichee, info.height))
    if (not demande or info.is_4k or petit > SEUIL_AGRANDISSEMENT_SD
            or grand > SEUIL_AGRANDISSEMENT_SD_LARGEUR):
        return _decide_video_classique(info, profile)
    nb_passes = passes if passes is not None else int(profile.get("upscale_passes", 1))
    zone_morte, plafond = _facteurs_agrandissement()
    cible = palier_cible(info.largeur_affichee, info.height, zone_morte, plafond,
                         nb_passes)
    if cible is None:
        return _decide_video_classique(info, profile)
    if not cible.agrandir:
        # Zone morte ou source trop petite : définition d'origine, tranche du
        # cadre retenu (§ 2.3 : remplace les seuils `near_1080p_*`).
        return _decide_video_classique(
            info, profile, (info.width, info.height, cible.palier))
    refus = _refus_agrandissement(info)
    if refus is not None:
        dec = _decide_video_classique(info, profile)
        return replace(dec, reason=_("{reason} · no upscaling: {why}").format(
            reason=dec.reason, why=refus))

    from .encoder import dimensions_reduites
    largeur, hauteur = dimensions_reduites(info.largeur_affichee, info.height,
                                           cible.largeur, cible.hauteur)
    # Débit du palier atteint (D9) ; en 1080p, celui mesuré pour une SD
    # agrandie (IE-207). H264 sous la tranche 1080p, comme les quatre cas.
    action = (VideoAction.ENCODE_H264 if cible.palier < 1080
              else VideoAction.ENCODE_HEVC)
    debit = (profile.get("bitrate_upscale_sd_kbps", DEBIT_UPSCALE_SD_KBPS_DEFAUT) * 1000
             if cible.palier == 1080 else profile.bitrate_for_height(cible.palier))
    raison = (_("Upscale {width}x{height} → {target_width}x{target_height} "
                "(super-resolution ×{factor:.2f}, two passes)")
              if nb_passes == 2 else
              _("Upscale {width}x{height} → {target_width}x{target_height} "
                "(super-resolution ×{factor:.2f})"))
    return VideoDecision(
        action=action,
        reason=raison.format(width=info.width, height=info.height,
                             target_width=largeur, target_height=hauteur,
                             factor=cible.facteur),
        target_bitrate=debit,
        target_width=largeur,
        target_height=hauteur,
        dv_action=DVAction.NONE,
        output_suffix=SUFFIX_BY_ACTION[action],
        upscale=Agrandissement(cible.palier, round(cible.facteur, 3), nb_passes),
    )


def _decide_video_classique(info: VideoInfo, profile: Profile,
                            limites: Optional[tuple[int, int, int]] = None
                            ) -> VideoDecision:
    """Applique les 4 cas de la spec et retourne la décision vidéo.

    `limites` : (largeur, hauteur, tranche) imposées par la règle
    d'agrandissement à une source qu'elle garde native ; None = `_resolve_limits`.
    """
    limit_w, limit_h, bucket_h    = limites or _resolve_limits(info, profile)
    dv_action                     = _decide_dv(info, profile)

    # Un profil 5 à convertir sans ffmpeg à `libplacebo` : rien plutôt qu'un
    # fichier aux couleurs fausses.
    from . import dovi
    if conversion_p5(info, dv_action) and dovi.ffmpeg_dv() is None:
        return VideoDecision(
            action=VideoAction.SKIP,
            reason=_("{dv} → {target}: needs the libplacebo tool "
                     "(ffmpeg with libplacebo, in ./bin/dv/)").format(
                dv=info.dv_label,
                target="HDR10" if dv_action == DVAction.HDR10 else "SDR"),
            target_bitrate=0,
            target_width=info.width,
            target_height=info.height,
            dv_action=dv_action,
            output_suffix="",
        )
    if conversion_p5(info, dv_action) and dovi.refus_pilote():
        return VideoDecision(
            action=VideoAction.SKIP,
            reason=_("{dv} → {target}: {why}").format(
                dv=info.dv_label,
                target="HDR10" if dv_action == DVAction.HDR10 else "SDR",
                why=dovi.refus_pilote()),
            target_bitrate=0,
            target_width=info.width,
            target_height=info.height,
            dv_action=dv_action,
            output_suffix="",
        )

    # bucket_h = hauteur de référence du bucket de bitrate (720/1080/2160),
    # indépendante de limit_h pour gérer les sources rognées (ex. 1918x1040
    # → limit_h=1040 mais bucket_h=1080).
    target_bps = profile.bitrate_for_height(bucket_h)

    # Pour les cibles < 1080p, H264 compresse mieux que HEVC — sauf pour une
    # sortie HDR : H264 ne la porte pas (8 bits, courbe PQ gardée, banding).
    # Une seule règle avec le forçage (`force_skip_to_encode`) : HEVC pour
    # toute source HDR qui le reste, quelle que soit la tranche. Le chemin
    # automatique encodait un 720p HDR10 en H264 8 bits, sans un mot (CR-118).
    sub_1080   = bucket_h < 1080
    sortie_hdr = source_hdr(info) and dv_action != DVAction.SDR
    action     = (VideoAction.ENCODE_H264 if sub_1080 and not sortie_hdr
                  else VideoAction.ENCODE_HEVC)
    suffix    = SUFFIX_BY_ACTION[action]

    # Conserver le Dolby Vision impose de recopier le flux — sauf si le RPU
    # peut être sorti avant l'encodage puis réinjecté après, ce que tranche
    # `peut_reencoder_en_dv`. Dans ce cas seulement, le débit cible s'applique
    # vraiment ; sinon ni lui ni la résolution limite n'auront d'effet, et la
    # raison affichée doit le dire — c'est la seule occasion qu'a l'utilisateur
    # de comprendre pourquoi son fichier de 60 Mb/s en fait toujours 60.
    if (dv_action == DVAction.DV
            and action == VideoAction.ENCODE_HEVC
            and peut_reencoder_en_dv(info, limit_w, limit_h)):
        action = VideoAction.ENCODE_DV
        suffix = SUFFIX_BY_ACTION[action]
    copiee = video_recopiee(action, dv_action)
    if copiee:
        suffix = SUFFIX_DV_COPIE
    reencode_dv = (action == VideoAction.ENCODE_DV)

    def _raison(base: str) -> str:
        if reencode_dv:
            return _("{reason} · DV preserved, RPU reinjected").format(reason=base)
        if copiee:
            return _("{reason} · DV kept → video copied").format(reason=base)
        return base

    # CAS 1 bis — Débit inconnu (fichier en cours d'écriture, flux sans
    # durée) : rien ne garantit qu'il tient sous la cible. Réencodé à la cible,
    # et la raison le dit (CR-19).
    if not info.bitrate:
        return VideoDecision(
            action=action,
            reason=_raison(_("Unknown bitrate → {target}k target").format(
                target=target_bps // 1000)),
            target_bitrate=target_bps,
            target_width=limit_w,
            target_height=limit_h,
            dv_action=dv_action,
            output_suffix=suffix,
        )

    # CAS 1 ter — H.264 converti en HEVC à un débit dérivé du sien (IE-202,
    # IE-207). Avant le CAS 1 : la règle est continue de part et d'autre du
    # palier (elle y rejoint le palier). Avant le CAS 2 : une source trop
    # grande garde sa réduction (`limit_w`, `limit_h`), au débit converti.
    converti = cible_conversion_h264(info, profile, action, target_bps)
    if converti is not None:
        return VideoDecision(
            action=action,
            reason=_raison(_("H.264 {bitrate}k → HEVC {target}k ({percent}% of the source)").format(
                bitrate=info.kbps, target=converti // 1000,
                percent=round(converti * 100 / info.bitrate))),
            target_bitrate=converti,
            target_width=limit_w,
            target_height=limit_h,
            dv_action=dv_action,
            output_suffix=suffix,
        )

    # CAS 1 — Bitrate source au-delà de la cible + tolérance
    if debit_au_dessus_de_la_cible(info.bitrate, target_bps):
        return VideoDecision(
            action=action,
            reason=_raison(_("Bitrate {bitrate}k > {target}k target +{tolerance}%").format(
                bitrate=info.kbps, target=target_bps // 1000,
                tolerance=TOLERANCE_DEBIT_PCT)),
            target_bitrate=target_bps,
            target_width=limit_w,
            target_height=limit_h,
            dv_action=dv_action,
            output_suffix=suffix,
        )

    # CAS 2 — Résolution trop grande (débit OK). Une 4K ramenée en 1080p vise
    # `cible_reduction_4k` ; les autres gardent le débit de la source.
    if info.width > limit_w or info.height > limit_h:
        reduite_4k = info.is_4k and bucket_h == 1080
        return VideoDecision(
            action=action,
            reason=_raison(_("Resolution {width}x{height} > {max_width}x{max_height}").format(
                width=info.width, height=info.height,
                max_width=limit_w, max_height=limit_h)),
            target_bitrate=(cible_reduction_4k(info.bitrate, target_bps) if reduite_4k
                            else info.bitrate),
            target_width=limit_w,
            target_height=limit_h,
            dv_action=dv_action,
            output_suffix=suffix,
        )

    # CAS 3 — Codec que la chaîne de lecture ne prend pas
    if info.codec.lower() not in CODECS_LISIBLES:
        return VideoDecision(
            action=action,
            reason=_raison(_("Codec {codec} not supported by the playback chain").format(
                codec=info.codec)),
            target_bitrate=info.bitrate,
            target_width=limit_w,
            target_height=limit_h,
            dv_action=dv_action,
            output_suffix=suffix,
        )

    # Rien à réencoder, mais un RPU Dolby Vision à retirer : le profil demande
    # du HDR10 et la couche de base en est déjà. Un remux suffit — l'image
    # ressort bit à bit identique, et le HDR10+ éventuel survit, ce qu'aucun
    # réencodage ne permet.
    if _STRIP_DV_AVAILABLE and dv_action == DVAction.HDR10 and info.can_strip_dv:
        return VideoDecision(
            action=VideoAction.STRIP_DV,
            reason=_("{dv} → HDR10 without re-encoding").format(dv=info.dv_label),
            target_bitrate=0,
            target_width=info.width,
            target_height=info.height,
            dv_action=dv_action,
            output_suffix=SUFFIX_BY_ACTION[VideoAction.STRIP_DV],
        )

    # SKIP
    return VideoDecision(
        action=VideoAction.SKIP,
        reason=(_("Bitrate within target ±{tolerance}%, resolution OK, codec {codec}")
                .format(tolerance=TOLERANCE_DEBIT_PCT, codec=info.codec)
                if info.bitrate >= target_bps else
                _("Bitrate OK, resolution OK, codec {codec}").format(codec=info.codec)),
        target_bitrate=0,
        target_width=info.width,
        target_height=info.height,
        dv_action=dv_action,
        output_suffix="",
    )


# ─── Logique audio ────────────────────────────────────────────────────────────

# ─── Réécriture du titre d'une piste transcodée ───────────────────────────────

# Jetons de codec rencontrés dans les titres de pistes, du plus long au plus
# court : « DTS-HD MA » doit l'emporter sur « DTS », et « DDP » sur « DD ».
_CODEC_TOKENS: tuple[str, ...] = (
    "dts-hd ma", "dts-hd hr", "dts-hd", "dtshd", "dts:x", "dts-es", "dts",
    "truehd", "true-hd", "mlp",
    "e-ac3", "eac3", "ddp", "dd+", "ac3", "dd",
    "aac", "flac", "lpcm", "pcm", "opus", "vorbis", "mp3",
)

# Étiquette lisible du codec de sortie, telle qu'elle s'écrit dans un titre.
_CODEC_LABELS: dict[str, str] = {"ac3": "AC3", "eac3": "E-AC3", "aac": "AAC"}

_LAYOUT_RE = re.compile(r"\b[1-7]\.[01]\b")
_ATMOS_RE  = re.compile(r"\s*\batmos\b", re.IGNORECASE)


def _codec_token_re(token: str) -> re.Pattern:
    """Motif d'un jeton de codec, insensible à la casse et borné par des
    non-alphanumériques — sans quoi « DD » se retrouverait dans « ADD »."""
    return re.compile(rf"(?<![0-9A-Za-z]){re.escape(token)}(?![0-9A-Za-z])",
                      re.IGNORECASE)


def retitle(title: str, out_codec: str,
            src_channels: int, out_channels: int) -> Optional[str]:
    """Titre corrigé d'une piste transcodée, ou None s'il n'y a rien à corriger.

    Un titre comme « ENG VO : TrueHD 5.1 » survit tel quel au transcodage et
    annonce alors un codec que le fichier ne contient plus. On ne réécrit que
    ce qui devient faux : le jeton de codec, la disposition si elle change, et
    la mention Atmos — les objets sonores ne survivent pas à une conversion
    vers AC3 ou E-AC3. Un titre qui ne dit rien du format (« English ») est
    laissé intact : il n'a jamais menti.
    """
    if not title:
        return None

    label   = _CODEC_LABELS.get(out_codec, out_codec.upper())
    nouveau = title
    touche  = False

    for token in _CODEC_TOKENS:
        motif = _codec_token_re(token)
        if motif.search(nouveau):
            nouveau = motif.sub(label, nouveau, count=1)
            touche  = True
            break

    if touche and _ATMOS_RE.search(nouveau):
        nouveau = _ATMOS_RE.sub("", nouveau)

    if out_channels and out_channels != src_channels:
        remplace = channel_layout_label(out_channels)
        if _LAYOUT_RE.search(nouveau):
            nouveau = _LAYOUT_RE.sub(remplace, nouveau, count=1)
            touche  = True

    if not touche:
        return None

    # Un jeton retiré laisse des espaces doubles et parfois un séparateur nu.
    nouveau = re.sub(r"\s{2,}", " ", nouveau).strip()
    nouveau = re.sub(r"[\s:\-–]+$", "", nouveau).strip()
    return nouveau or None


# Plafonds de transcodage des pistes sans perte. Celui de l'AC3 est celui de
# l'encodeur, mesuré et non déduit de la norme : il ramène silencieusement
# toute demande supérieure à 640 kbps.
#
# Celui de l'E-AC3 est un choix, pas une limite technique — l'encodeur honore
# jusqu'à 6144 kbps. Suivre le débit de la source y menait tout droit : un
# TrueHD à 3501k donnait un E-AC3 à 3501k, soit 5,66 Go pour un film de 3 h 35,
# quand aucun décodeur ne tire quoi que ce soit d'un DD+ 5.1 au-delà du palier
# haut usuel. La même piste y pèse 1,65 Go.
CODEC_MAX_BPS: dict[str, int] = {"ac3": 640_000, "eac3": 1_024_000}

# Les deux encodeurs s'arrêtent au 5.1 : « Specified channel layout 7.1 is not
# supported by the ac3 encoder ». ffmpeg négocie le repli tout seul — vérifié,
# la sortie est identique à l'octet près avec ou sans `-ac` — mais la décision
# doit connaître le nombre de canaux réel pour ne pas annoncer du 7.1.
MAX_TRANSCODE_CHANNELS = 6


def _hd_transcode_spec(track: AudioTrack, profile: Profile) -> tuple[str, int, int] | None:
    """Transcodage d'une piste HD au débit de la source, si le profil le demande.

    `audio_hd_codec` vaut `"ac3"` ou `"eac3"` : les pistes TrueHD et DTS sont
    alors converties **au débit présent dans la piste**, plafonné à ce que
    l'encodeur sait produire. Retourne None si l'option est absente, si la
    piste n'est pas concernée, ou si son débit reste inconnu — mieux vaut
    retomber sur le forfait du profil que d'inventer une valeur.
    """
    codec = str(profile.get("audio_hd_codec", "none") or "none").lower()
    if codec not in CODEC_MAX_BPS:
        return None
    if not track.is_hd_audio or track.bitrate <= 0:
        return None
    debit  = min(track.bitrate, CODEC_MAX_BPS[codec])
    canaux = min(track.channels, MAX_TRANSCODE_CHANNELS)
    # 0 = inchangé : ne poser -ac que lorsqu'il y a vraiment un downmix.
    return codec, debit, (canaux if canaux != track.channels else 0)


def _transcode_spec(track: AudioTrack, profile: Profile) -> tuple[str, int, int]:
    """Retourne (codec_sortie, bitrate_bps, canaux_sortie) pour un transcodage.

    canaux_sortie vaut 0 quand la piste garde ses canaux.
    """
    hd = _hd_transcode_spec(track, profile)
    if hd is not None:
        return hd

    ch = track.channels
    if ch == 1:
        return "aac", 64_000, 0
    if ch == 2:
        return "aac", profile.get("audio_stereo_kbps", 192) * 1000, 0
    # Un profil en `audio_hd_codec = "eac3"` sort son multicanal en E-AC3, même
    # quand la piste n'est pas du TrueHD ou du DTS (FLAC, PCM, Opus) ou que son
    # débit est inconnu : l'AC3 ramenait en silence un forfait 7.1 de 768k à
    # 640k, sous un libellé qui annonçait 768k.
    surround = ("eac3" if str(profile.get("audio_hd_codec", "none")
                              or "none").lower() == "eac3" else "ac3")
    if ch <= 6:
        return surround, profile.get("audio_surround_kbps", 448) * 1000, 0
    # Au-delà du 5.1, les encodeurs AC3 et E-AC3 ne connaissent pas la
    # disposition : la sortie sera du 5.1, autant que la décision le dise.
    return (surround, profile.get("audio_surround_7_1_kbps", 640) * 1000,
            MAX_TRANSCODE_CHANNELS)


def decide_audio(
    info: VideoInfo,
    profile: Profile,
    override_selected: Optional[list[int]] = None,
) -> list[AudioDecision]:
    """
    Calcule la décision pour chaque piste audio.
    override_selected : liste d'indices (override TUI) ; None = règle automatique.
    """
    languages    = profile.get("audio_languages", ["fre", "eng"])
    # « fra » et « fre » sont le même français : comparer les codes bruts
    # faisait disparaître la piste sans un mot. Voir scanner.normalize_language.
    langues_voulues = {normalize_language(l) for l in languages}
    preserve_hd  = profile.get("preserve_hd_audio", False)
    # Video Basic (IE-208, IE-229) : toutes les pistes gardées, en AAC, sans
    # secours. La sélection manuelle reste maîtresse.
    copier       = bool(profile.get("copier_pistes", False))
    decisions:  list[AudioDecision] = []
    # Une TrueHD et son cœur AC-3 ne font qu'une piste (IE-119) : la règle
    # automatique n'en garde qu'un. Une sélection manuelle reste maîtresse.
    paires = ({} if override_selected is not None or copier
              else _paires_coeur(info.audio_tracks))
    coeurs = {c: hd for hd, c in paires.items()}
    # Le rôle de piste originale passe au cœur quand il remplace la piste 0.
    originale = 0
    if 0 in paires and not preserve_hd:
        originale = paires[0]
    # Une piste dont ffprobe ignore le codec n'a pas de décodeur : ni
    # transcodable ni recopiable (audio resté chiffré d'une release WEB,
    # étiquette « enca »). La garder arrêtait ffmpeg avant la première image.
    illisibles = {i for i, t in enumerate(info.audio_tracks) if t.codec == "unknown"}
    if originale in illisibles:
        originale = next((i for i in range(len(info.audio_tracks))
                          if i not in illisibles), originale)

    for i, track in enumerate(info.audio_tracks):
        # ── Sélection ────────────────────────────────────────────────────────
        if i in illisibles:
            included = False
            reason   = _("unknown codec, no decoder (encrypted?) → excluded")
        elif override_selected is not None:
            included = i in override_selected
            reason   = _("manual selection") if included else _(EXCLU_MANUELLEMENT)
        elif i in paires and not preserve_hd:
            included = False
            reason   = _("replaced by its {codec} core (track {index})").format(
                codec=info.audio_tracks[paires[i]].codec.upper(), index=paires[i])
        elif i in coeurs and preserve_hd:
            included = False
            reason   = _("core of track {index}, which already carries it").format(
                index=coeurs[i])
        elif i == originale:
            included = True
            reason   = _("original track (index {index})").format(index=i)
        elif copier:
            included = True
            reason   = _("all tracks kept")
        elif not _langue_dite(track.language):
            # On n'écarte que ce qu'on sait étranger aux langues voulues : un
            # enregistrement TNT ou un VOB n'étiquettent pas leurs pistes.
            included = True
            reason   = _("language unknown → kept")
        elif normalize_language(track.language) in langues_voulues:
            included = True
            reason   = _("language {language}").format(language=track.language)
        else:
            included = False
            reason   = _("language {language} not kept").format(
                language=track.language or "?")

        if not included:
            decisions.append(AudioDecision(
                track=track, action=AudioAction.EXCLUDE, reason=reason,
                output_codec="", output_bitrate=0, locked=(i == originale),
            ))
            continue

        decisions.append(decide_codec_audio(track, profile, reason,
                                            locked=(i == originale)))

    _poser_secours_aac(decisions, profile)
    return decisions


def _aac_spec(track: AudioTrack, profile: Profile) -> tuple[str, int, int]:
    """Conversion en AAC, canaux gardés, au forfait du profil sans dépasser le
    débit de la source (`copier_pistes`, IE-229)."""
    ch = track.channels
    if ch == 1:
        debit = 64_000
    elif ch == 2:
        debit = profile.get("audio_stereo_kbps", 192) * 1000
    elif ch <= 6:
        debit = profile.get("audio_surround_kbps", 448) * 1000
    else:
        debit = profile.get("audio_surround_7_1_kbps", 640) * 1000
    if track.bitrate > 0:
        debit = min(debit, track.bitrate)
    # Au-delà de la stéréo, `-ac` se pose même à canaux égaux : le « 5.1(side) »
    # d'un AC3 ou d'un DTS devient le 5.1 que l'AAC sait déclarer.
    return "aac", debit, (ch if ch > 2 else 0)


def sorties_audio(audio: list) -> list[AudioDecision]:
    """Les pistes audio écrites, dans leur ordre de sortie : chaque piste
    gardée, précédée de sa piste AAC de secours quand elle en a une.

    Une piste de secours lit la même piste source que celle qu'elle double :
    tout ce qui mappe ou encode l'audio parcourt cette liste, pas
    `decision.audio`, qui garde une ligne par piste de la source.
    """
    sorties: list[AudioDecision] = []
    for ad in audio:
        if ad.action == AudioAction.EXCLUDE:
            continue
        if ad.secours is not None:
            sorties.append(ad.secours)
        sorties.append(ad)
    return sorties


def _codec_sortie(ad: AudioDecision) -> str:
    return ad.output_codec if ad.action == AudioAction.TRANSCODE else ad.track.codec.lower()


def _poser_secours_aac(decisions: list[AudioDecision], profile: Profile) -> None:
    """Double d'une piste AAC stéréo chaque piste gardée qui n'est pas en AAC
    (`audio_aac_fallback`).

    Le client web de Jellyfin sous Chrome ne lit ni l'E-AC3 ni l'AC3 :
    Jellyfin transcodait l'audio à chaque lecture, ce que la sortie d'IRIS
    doit éviter. Il ne bascule pas de lui-même vers une piste lisible — il
    prend la piste par défaut de la langue voulue —, d'où l'ordre choisi par
    l'utilisateur (2026-11-23) : l'AAC d'abord, par défaut, la piste d'origine
    ensuite.

    Une langue qui a déjà une piste AAC gardée n'en reçoit pas d'autre : une
    sortie d'IRIS repassée garderait sinon ses secours et en recevrait de
    nouveaux à chaque passage.
    """
    if not profile.get("audio_aac_fallback", False) or profile.get("copier_pistes", False):
        return
    gardees = [ad for ad in decisions if ad.action != AudioAction.EXCLUDE]
    deja_aac = {normalize_language(ad.track.language) for ad in gardees
                if _codec_sortie(ad) == "aac"}
    for ad in gardees:
        if (_codec_sortie(ad) == "aac"
                or normalize_language(ad.track.language) in deja_aac):
            continue
        mono = ad.track.channels == 1
        ad.secours = AudioDecision(
            track=ad.track, action=AudioAction.TRANSCODE,
            reason=_("stereo AAC fallback"),
            output_codec="aac",
            output_bitrate=(64_000 if mono
                            else profile.get("audio_stereo_kbps", 192) * 1000),
            output_channels=2 if ad.track.channels > 2 else 0,
        )


def decide_codec_audio(track: AudioTrack, profile: Profile, reason: str,
                       locked: bool = False) -> AudioDecision:
    """Recopie ou transcodage d'une piste **retenue**, selon le profil.

    Partagée par les pistes de la source et par celles qu'on greffe : une
    piste se traite pareil d'où qu'elle vienne. Un DTS greffé était recopié
    tel quel et faisait transcoder Jellyfin, quand le même DTS dans la source
    était converti (arbitrage de la revue IE-114, IE-125).
    """
    en_aac = profile.get("copier_pistes", False)
    preserve_hd = profile.get("preserve_hd_audio", False)
    copy_compat = profile.get("audio_copy_compatible", True)
    codec_lc = track.codec.lower()

    if track.is_lossless and not en_aac:
        if preserve_hd:
            return AudioDecision(
                track=track, action=AudioAction.COPY,
                # TRANSLATORS: "lossless", "copy" and the profile key
                # preserve_hd_audio stay in English (glossary).
                reason=_("{reason} · lossless + preserve_hd_audio → copy").format(
                    reason=reason),
                output_codec="copy", output_bitrate=0, locked=locked,
            )
        out_codec, out_br, out_ch = _transcode_spec(track, profile)
        return AudioDecision(
            track=track, action=AudioAction.TRANSCODE,
            reason=_("{reason} · lossless → {codec}").format(
                reason=reason, codec=out_codec),
            output_codec=out_codec, output_bitrate=out_br, locked=locked,
            output_channels=out_ch,
        )

    recopiable = codec_lc == "aac" if en_aac else copy_compat and track.is_copy_compat
    if recopiable:
        return AudioDecision(
            track=track, action=AudioAction.COPY,
            reason=_("{reason} · {codec} compatible → copy").format(
                reason=reason, codec=codec_lc),
            output_codec="copy", output_bitrate=0, locked=locked,
        )

    out_codec, out_br, out_ch = (_aac_spec if en_aac else _transcode_spec)(track, profile)
    return AudioDecision(
        track=track, action=AudioAction.TRANSCODE,
        reason=_("{reason} · → {codec}").format(reason=reason, codec=out_codec),
        output_codec=out_codec, output_bitrate=out_br, locked=locked,
        output_channels=out_ch,
    )


def audio_greffee(ext: ExternalTrack, profile: Profile) -> AudioDecision:
    """La décision audio d'une piste greffée : la règle du profil, comme une
    piste de la source (IE-125).

    Le donneur est relu par ffprobe : son codec, ses canaux et son débit sont
    ce que la règle compare. Un donneur illisible est refusé — recopier faute
    de savoir rendait justement la piste que Jellyfin transcode.
    """
    from . import scanner
    from .muxer import ffmpeg_stream_index
    idx = ffmpeg_stream_index(ext.source_path, ext.source_tid, TrackKind.AUDIO)
    try:
        pistes = scanner.pistes_audio(ext.source_path)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
        pistes = []
    if not 0 <= idx < len(pistes):
        raise ErreurAffichable(N_(
            "Cannot read the audio track of “{file}” added to this file: the "
            "profile's audio rule cannot be applied to it."),
            file=ext.source_path.name)
    piste = replace(pistes[idx], title=ext.track_name, language=ext.language)
    return decide_codec_audio(piste, profile, _("added track"))


def _langue_dite(code: str) -> bool:
    """Une langue déclarée, pas « und » ni rien."""
    return normalize_language(code) not in ("", "und")


def _paires_coeur(pistes: list) -> dict[int, int]:
    """Index d'une piste sans perte → index de son cœur, dans un même PID.

    Un Blu-ray porte la TrueHD et sa compatibilité AC-3 dans un seul flux, que
    ffprobe montre en deux pistes de même PID (mesuré le 2026-10-08). Les
    garder toutes deux donne deux fois le même son ; le cœur seul, recopié,
    vaut mieux qu'une TrueHD transcodée en AC-3 : même résultat sans perte de
    génération, et plus vite.
    """
    paires: dict[int, int] = {}
    for hd in pistes:
        if hd.pid is None or not hd.is_lossless:
            continue
        for c in pistes:
            if (c is not hd and c.pid == hd.pid and not c.is_lossless
                    and c.index not in paires.values()):
                paires[hd.index] = c.index
                break
    return paires


# ─── Point d'entrée ───────────────────────────────────────────────────────────

def resoudre_sorties(decisions: list[FileDecision]) -> None:
    """Fige le nom de sortie de chaque décision du lot, en évitant toute
    collision — avec la source, avec le disque, et entre décisions du lot.

    Remplacer le suffixe plutôt que l'empiler fait apparaître deux collisions
    que l'empilement masquait :

    - la cible **est** la source — `Film.hevc-iris.mkv` réencodé en HEVC. C'est le
      geste le plus courant, rebaisser le débit d'une sortie, et le garde-fou
      de l'encodeur le refuserait ;
    - la cible existe déjà — `Film.av1-iris.mkv` réencodé en HEVC alors qu'un
      `Film.hevc-iris.mkv` a été produit hier. Ce fichier-là n'est la source de
      personne : rien ne l'aurait protégé d'un écrasement silencieux.

    Dans les deux cas on numérote : `Film.hevc-iris(2).mkv`. Rien n'est jamais
    écrasé, et rien n'est refusé.

    **Le nom est posé une fois.** Une propriété qui interrogerait le disque à
    chaque lecture rendrait `(3)` une fois `(2)` écrit — et l'écran d'encodage,
    qui relit `output_path` *après* coup pour vérifier la sortie et pour
    effacer un fichier partiel après un abandon, effacerait un fichier qui
    n'est pas le sien. Une décision déjà résolue n'est donc jamais recalculée :
    l'appel est idempotent, et le lot peut traverser plusieurs écrans.

    Une décision qui n'écrit rien — SKIP sans piste externe — est laissée
    telle quelle : sa sortie nominale est sa propre source, la numéroter
    fabriquerait un nom qui ne servira jamais.
    """
    reserves = {d.output_override for d in decisions if d.output_override}
    for dec in decisions:
        if dec.output_override is not None:
            continue
        if dec.video.action == VideoAction.SKIP and not dec.external_tracks:
            continue
        candidat = _sans_collision(dec, reserves)
        dec.output_override = candidat
        reserves.add(candidat)


def _sans_collision(dec: FileDecision, reserves: set) -> Path:
    return nom_libre(dec.output_path, reserves | {dec.info.path})


def nom_libre(vise: Path, pris: set) -> Path:
    """`vise`, numéroté s'il est dans `pris`, sur le disque, ou en cours
    d'écriture par un autre IRIS ENCODE."""
    candidat = vise
    n        = 1
    while (candidat in pris
           or candidat.exists()
           or _en_ecriture(fichier_encours(candidat))):
        n += 1
        candidat = vise.with_name(f"{vise.stem}({n}){vise.suffix}")
    return candidat


def fichier_encours(sortie: Path) -> Path:
    """Le nom sous lequel `sortie` s'écrit : `<sortie>.iris_encours.<ext>`.

    Elle ne prend le sien qu'une fois finie et contrôlée (IE-232). Une session
    coupée laissait un fichier tronqué sous le nom d'une sortie réussie, et le
    réessai écrivait à côté un `(2)`. C'est un intermédiaire comme un autre
    (`est_intermediaire`) : grisé, hors de `A`, et le réessai le remplace.
    """
    return sortie.with_name(intermediaire(sortie.stem, "encours") + sortie.suffix)


def _en_ecriture(fichier: Path) -> bool:
    """Un processus tient-il ce fichier ? Windows refuse de renommer, fût-ce en
    lui-même, un fichier ouvert ; le reste d'une coupure, lui, est libre."""
    try:
        fichier.rename(fichier)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return False


# Un antivirus ou Jellyfin peut tenir quelques instants un fichier neuf.
_ESSAIS_NOM = 5


def publier(encours: Path, sortie: Path, pris: set) -> tuple[Path, str]:
    """Donne son nom à une sortie finie ; rend (nom donné, "") si c'est fait.

    Sinon le second terme est le message d'échec : le fichier, complet, garde
    son nom provisoire. Un fichier apparu entre-temps sous le nom visé n'est
    pas écrasé : la sortie est numérotée.
    """
    if sortie.exists():
        sortie = nom_libre(sortie, pris)
    detail = ""
    for essai in range(_ESSAIS_NOM):
        if essai:
            time.sleep(1)
        try:
            encours.rename(sortie)
        except OSError as err:
            detail = err.strerror or str(err)
        else:
            # Ce que Jellyfin a pu écrire pour le nom provisoire.
            supprimer_annexes(encours)
            return sortie, ""
    return sortie, _("The output is complete but could not be renamed: it stays "
                     "under “{name}” ({detail}).").format(
                         name=encours.name, detail=detail)


def sortie_prevue(dec: FileDecision) -> Path:
    """Le nom que `resoudre_sorties` donnerait aujourd'hui, sans le figer.

    Pour un écran qui annonce la sortie avant la mise en file : figer le nom
    là le séparait de la décision, qui peut encore changer de conteneur ou de
    codec — une greffe ASS faisait écrire du Matroska sous un nom `.mp4`, que
    ffmpeg refusait (CR-84). Le nom ne se fige qu'au lancement.
    """
    if dec.output_override is not None:
        return dec.output_override
    if dec.video.action == VideoAction.SKIP and not dec.external_tracks:
        return dec.output_path
    return _sans_collision(dec, set())


# ─── Réglages explicites d'un fichier ─────────────────────────────────────────

@dataclass
class Reglages:
    """Ce que l'utilisateur a réglé à la main sur un fichier de l'accueil.

    L'accueil refait ses décisions à chaque analyse du dossier — retour d'un
    écran pendant un lot, changement de profil. Sans ce registre, un codec,
    un débit, une suppression ou une greffe choisis sur un fichier
    disparaissaient au rescan, et `F2` encodait la décision automatique
    (CR-74). Les sélections de pistes ont leur propre registre (overrides).
    """
    profil:          Optional[str]             = None   # id du profil propre au fichier
    video:           Optional["VideoDecision"] = None
    delete_source:   Optional[bool]            = None
    external_tracks: list = field(default_factory=list)
    # SAR choisi pour une source qui n'en déclare pas (IE-173) ; « » = pixels
    # carrés, None = pas de choix (l'estimation s'applique).
    sar:             Optional[str]             = None

    @property
    def vide(self) -> bool:
        return (self.profil is None and self.video is None
                and self.delete_source is None and not self.external_tracks
                and self.sar is None)


def reglages_explicites(dec: FileDecision, profil_actif: Profile,
                        override_audio: Optional[list[int]] = None,
                        override_subtitles: Optional[list[int]] = None) -> Reglages:
    """Ce qui, dans `dec`, diffère de la décision automatique.

    La vidéo se compare à la décision que donnerait le profil **du fichier** :
    un profil propre au fichier n'est pas, à lui seul, un choix de codec.
    """
    from copy import deepcopy
    auto = decide(dec.info, dec.profile, override_audio, override_subtitles)
    return Reglages(
        profil=dec.profile.id if dec.profile.id != profil_actif.id else None,
        video=dec.video if dec.video != auto.video else None,
        delete_source=dec.delete_source_override,
        external_tracks=deepcopy(dec.external_tracks),
        sar=dec.info.sar_impose if dec.info.sar_confirme else None,
    )


def appliquer_reglages(info: VideoInfo, profil_actif: Profile, reglages: Reglages,
                       profils: dict,
                       override_audio: Optional[list[int]] = None,
                       override_subtitles: Optional[list[int]] = None) -> FileDecision:
    """La décision d'un fichier, ses réglages explicites réappliqués.

    Un profil propre au fichier qui n'existe plus (supprimé dans `F5`) laisse
    la place au profil actif.
    """
    from copy import deepcopy
    profil = profils.get(reglages.profil, profil_actif) if reglages.profil else profil_actif
    # Le SAR d'abord : il fait le cadre de sortie.
    if reglages.sar is not None and info.sar_estimation is not None:
        info.sar_impose, info.sar_confirme = reglages.sar, True
    dec = decide(info, profil, override_audio, override_subtitles)
    if reglages.video is not None:
        dec.video = reglages.video
    dec.delete_source_override = reglages.delete_source
    dec.external_tracks = deepcopy(reglages.external_tracks)
    return dec


def dossier_inscriptible(dossier: Path) -> bool:
    """Peut-on écrire dans ce dossier ? On essaie, plutôt que de demander.

    `os.access(…, W_OK)` ne lit sous Windows que l'attribut lecture seule : il
    répond oui sur un ISO monté (UDF, en lecture seule par nature) comme sur un
    partage où le compte n'a pas le droit d'écrire. Seul un fichier créé pour
    de bon tranche ; il disparaît aussitôt. Pas `tempfile` : sous Windows, un
    refus d'accès dans un dossier qu'`os.access` dit inscriptible le fait
    réessayer jusqu'à dix mille noms.
    """
    import uuid
    essai = dossier / f".iris-{uuid.uuid4().hex}.tmp"
    try:
        with essai.open("xb"):
            pass
    except OSError:
        return False
    try:
        essai.unlink()
    except OSError:
        pass
    return True


def sorties_bloquees(decisions: list[FileDecision]) -> list[FileDecision]:
    """Les décisions qui écriraient dans un dossier en lecture seule.

    Une décision qui n'écrit rien (SKIP sans piste externe) n'en est pas, ni
    celle dont le dossier de sortie est déjà choisi. Chaque dossier n'est
    essayé qu'une fois : sur un partage réseau, l'essai coûte un aller-retour.
    """
    essais: dict[Path, bool] = {}
    bloquees = []
    for dec in decisions:
        if dec.output_dir is not None or dec.output_override is not None:
            continue
        if dec.video.action == VideoAction.SKIP and not dec.external_tracks:
            continue
        dossier = dec.info.dossier
        if dossier not in essais:
            essais[dossier] = dossier_inscriptible(dossier)
        if not essais[dossier]:
            bloquees.append(dec)
    return bloquees


def choisir_codec(dec: FileDecision, action: VideoAction,
                  dv_action: Optional[DVAction] = None) -> VideoDecision:
    """La décision vidéo quand l'utilisateur choisit un codec à la main.

    Une seule règle pour la coche forcée, l'assistant, l'aperçu et l'écran des
    pistes. Chacun recopiait la sienne, et aucune ne connaissait `ENCODE_DV` :
    choisir HEVC sur une source Dolby Vision donnait une copie du flux nommée
    `.hevc-iris`, avec un débit cible nul hérité du SKIP.

    - H264 sur une source HDR sort en SDR (`h264_force_sdr`).
    - Depuis SKIP ou un retrait de DV, sans débit cible : celui de la source,
      ou la cible du profil s'il est inconnu (CR-19).
    - HEVC avec le DV conservé : `ENCODE_DV` si `peut_reencoder_en_dv`.
    - Vidéo recopiée malgré tout : suffixe de copie.
    `reason` est laissé à l'appelant.
    """
    from dataclasses import replace as dc_replace
    v  = dec.video
    dv = v.dv_action if dv_action is None else dv_action
    if action == VideoAction.ENCODE_DV:
        action = VideoAction.ENCODE_HEVC     # le choix porte sur le codec
    if h264_force_sdr(dec.info, action):
        dv = DVAction.SDR
    if action in (VideoAction.SKIP, VideoAction.STRIP_DV, VideoAction.REMUX):
        return dc_replace(v, action=action, target_bitrate=0, dv_action=dv,
                          output_suffix=SUFFIX_BY_ACTION[action])
    debit = v.target_bitrate
    if v.action in SANS_REENCODAGE or not debit:
        debit = debit_source_ou_cible(dec.info, dec.profile)
    if (dv == DVAction.DV and action == VideoAction.ENCODE_HEVC
            and peut_reencoder_en_dv(dec.info, v.target_width, v.target_height)):
        action = VideoAction.ENCODE_DV
    suffixe = (SUFFIX_DV_COPIE if video_recopiee(action, dv)
               else SUFFIX_BY_ACTION[action])
    return dc_replace(v, action=action, target_bitrate=debit, dv_action=dv,
                      output_suffix=suffixe)


def source_hdr(info: VideoInfo) -> bool:
    """La source porte-t-elle du HDR (PQ, HLG ou Dolby Vision) ?"""
    return info.is_hdr or info.dv_profile is not None


def h264_force_sdr(info: VideoInfo, action: VideoAction) -> bool:
    """H264 choisi sur une source HDR : la sortie passe en SDR.

    NVENC n'encode pas le H264 en 10 bits : la courbe PQ y étalait dix bits de
    source sur 256 niveaux, du banding dans chaque dégradé, sans un mot
    (question de la revue IE-114). Tranché le 2026-10-09 : pas de H264 en
    HDR — la sortie est convertie en SDR, et l'écran le dit au moment du
    choix (`AVERTISSEMENT_H264_SDR`).
    """
    return action == VideoAction.ENCODE_H264 and source_hdr(info)


AVERTISSEMENT_H264_SDR = N_(
    "H264 does not carry HDR: this file will be converted to SDR (tone "
    "mapping, slower). Choose HEVC to keep HDR.")


def debit_source_ou_cible(info: VideoInfo, profile: Profile) -> int:
    """Le débit de la source, ou la cible du profil quand il est inconnu (0) :
    un débit fabriqué de 9 999 999 b/s devenait sinon la cible (CR-19)."""
    if info.bitrate:
        return info.bitrate
    return profile.bitrate_for_height(_resolve_limits(info, profile)[2])


def force_skip_to_encode(dec: FileDecision) -> FileDecision:
    """Force un fichier SKIP en encodage : HEVC, ou H264 sous la tranche 1080p.

    La tranche, pas la hauteur : un film au format scope (1920×800) est un
    1080p, et la hauteur le faisait réencoder en H264 au même débit, donc en
    moins bonne qualité (CR-16). Une source HDR reste en HEVC quelle que soit
    sa tranche : H264 la ferait passer en SDR (`h264_force_sdr`), ce qu'un
    forçage n'a pas à décider.

    Conserve le débit source (pas de gonflement) ; dv_action suit
    `choisir_codec`. Un débit posé à la main sur le SKIP est gardé : sans
    réencodage, une décision n'en porte aucun, et celui-là vient de
    l'utilisateur (`F7` de l'assistant, CR-133).
    """
    from dataclasses import replace as dc_replace
    # Un remux n'est pas forcé : cochée, sa ligne part en remux (IE-175).
    if dec.video.action not in (VideoAction.SKIP, VideoAction.STRIP_DV):
        return dec
    sub_1080   = _resolve_limits(dec.info, dec.profile)[2] < 1080
    forced_act = (VideoAction.ENCODE_H264 if sub_1080 and not source_hdr(dec.info)
                  else VideoAction.ENCODE_HEVC)
    return dc_replace(dec, video=dc_replace(
        choisir_codec(dec, forced_act),
        target_bitrate= (dec.video.target_bitrate
                         or debit_source_ou_cible(dec.info, dec.profile)),
        reason        = (_("Forced manually (was SKIP)")
                         if dec.video.action == VideoAction.SKIP
                         else _("Forced manually (was DV removal)")),
    ))


def decide_subtitles(
    info: VideoInfo,
    profile: Profile,
    override: Optional[list[int]] = None,
) -> Optional[list[int]]:
    """Indices des sous-titres retenus. `None` = tous, sans filtre.

    Le profil filtrait l'audio par langue mais jamais les sous-titres : un rip
    streaming en embarque quarante, et les quarante traversaient la chaîne. La
    clé `subtitle_languages` pose la règle ; absente, rien ne change. Dans les
    deux cas, un PGS doublé par un SRT de même langue part (`_pgs_doubles`).
    """
    if override is not None:
        return override
    langues = profile.get("subtitle_languages", None)
    # Le télétexte n'a pas de place dans la sortie (IE-119) : jamais retenu.
    retenues = [st for st in info.subtitle_tracks if st.portable]
    if profile.get("copier_pistes", False):
        # Toutes langues, PGS doublés compris (Video Basic, IE-208).
        return (None if len(retenues) == len(info.subtitle_tracks)
                else [st.index for st in retenues])
    if langues:
        voulues = {normalize_language(l) for l in langues}
        # Une langue inconnue est gardée, comme en audio.
        retenues = [st for st in retenues
                    if not _langue_dite(st.language)
                    or normalize_language(st.language) in voulues]
    doublons = _pgs_doubles(retenues)
    if not langues and not doublons and len(retenues) == len(info.subtitle_tracks):
        return None
    return [st.index for st in retenues if st not in doublons]


def ocr_prevu(dec: FileDecision, st) -> bool:
    """Cette piste, si la sortie la garde, passerait-elle à l'OCR ?
    La règle de `FileDecision.sous_titres_ocr`, piste par piste : l'écran
    Pistes la demande pour une sélection pas encore appliquée."""
    from . import ocr
    return (not dec.profile.get("copier_pistes", False)
            and ocr.seconv() is not None and dec.info.titre is None
            and dec.video.action not in (VideoAction.STRIP_DV,
                                         VideoAction.ENCODE_DV)
            and st.codec.lower() in ocr.CODECS
            and normalize_language(st.language) in OCR_LANGUES)


def ass_converti(dec: FileDecision, st) -> bool:
    """Cette piste, si la sortie la garde, passerait-elle d'ASS à SRT ?
    La règle de `FileDecision.sous_titres_ass`, piste par piste. Pas sur les
    chemins que l'OCR évite non plus : titre de disque, Dolby Vision gardé ou
    retiré, qui écrivent la sortie sans `encoder.build_command`."""
    from . import ass
    return (bool(dec.profile.get("ass_to_srt", False))
            and not dec.profile.get("copier_pistes", False)
            and dec.info.titre is None
            and dec.video.action not in (VideoAction.STRIP_DV,
                                         VideoAction.ENCODE_DV)
            and ass.est_ass(st.codec) and not ass.piste_de_panneaux(st.title))


def _pgs_doubles(pistes: list) -> list:
    """Sous-titres image qu'un sous-titre texte de même langue et de même nature double.

    Jellyfin incruste un sous-titre image à la lecture, donc transcode la
    vidéo : un PGS ne doit pas lui être proposé quand un SRT dit la même chose.
    La nature compte : un SRT forcé ne double qu'un PGS forcé (IE-73), un SRT
    complet qu'un PGS complet. Seul de sa langue et de sa nature, le PGS reste.
    """
    textes = {(normalize_language(st.language), st.is_forced) for st in pistes
              if not st.is_image_based}
    # Sans langue, rien ne dit que le texte et l'image disent la même chose.
    return [st for st in pistes
            if st.is_image_based and _langue_dite(st.language)
            and (normalize_language(st.language), st.is_forced) in textes]


def decide(
    info:               VideoInfo,
    profile:            Profile,
    override_audio:     Optional[list[int]] = None,
    override_subtitles: Optional[list[int]] = None,
) -> FileDecision:
    """Calcule la décision complète pour un fichier."""
    video = decide_video(info, profile)
    audio = decide_audio(info, profile, override_audio)
    return ajuster_remux(FileDecision(
        info=info, profile=profile, video=video, audio=audio,
        subtitle_indices=decide_subtitles(info, profile, override_subtitles),
    ))


def choisir_sar(dec: FileDecision, sar: str) -> FileDecision:
    """Retient le SAR choisi par l'utilisateur pour une source qui n'en
    déclare pas (IE-173) — « » pour des pixels carrés. Le cadre de sortie en
    dépend : la décision vidéo est refaite (un codec choisi avant est à
    rechoisir), le nom de sortie recalculé."""
    dec.info.sar_impose, dec.info.sar_confirme = sar, True
    dec.video = decide_video(dec.info, dec.profile)
    dec.output_override = None
    return ajuster_remux(dec)


# ─── Remux : vidéo recopiée, pistes rendues lisibles (IE-175) ─────────────────

def motifs_remux(dec: FileDecision) -> list[str]:
    """Ce qui ferait transcoder la chaîne de lecture dans un fichier dont la
    vidéo convient : les pistes audio retenues que le profil convertit, les
    sous-titres image qu'un sous-titre texte de même langue double, et ceux
    que l'OCR convertit (`sous_titres_ocr`), les ASS passés en SRT
    (`sous_titres_ass`).

    Une piste écartée (langue non voulue) ne compte pas : le lecteur ne la
    choisit pas, elle part avec le remux s'il a lieu, sans le déclencher.
    """
    motifs = [ad.track.codec.upper() for ad in dec.audio
              if ad.action == AudioAction.TRANSCODE]
    # Une piste à doubler d'un AAC de secours : la sortie existante ne se lit
    # pas sans transcodage dans un client qui ignore l'E-AC3.
    if any(ad.secours is not None for ad in dec.audio):
        motifs.append("AAC")
    retenues = [st for st in dec.info.subtitle_tracks if st.portable]
    images = [st for st in _pgs_doubles(retenues)
              if st not in dec.subtitles_finales] + dec.sous_titres_ocr
    motifs += ["VobSub" if st.codec.lower() == "dvd_subtitle" else "PGS"
               for st in images]
    if dec.sous_titres_ass:
        motifs.append("ASS")
    # Une source sans SAR (IE-173) s'affiche déformée : le remux le déclare.
    if dec.info.sar_impose:
        motifs.append("SAR")
    return list(dict.fromkeys(motifs))


def ajuster_remux(dec: FileDecision) -> FileDecision:
    """SKIP devient REMUX quand une piste ferait transcoder, et l'inverse
    quand plus rien ne le demande. À rappeler après tout changement de pistes.

    Pas de remux sur un titre de disque Dolby Vision : son extraction ne
    garde le DV que d'un clip seul, et le SKIP n'y touchait pas.
    """
    from dataclasses import replace as dc_replace
    v = dec.video
    if v.action not in (VideoAction.SKIP, VideoAction.REMUX):
        return dec
    motifs = motifs_remux(dec)
    if dec.info.titre is not None and dec.info.dv_profile is not None:
        motifs = []
    if motifs and v.action == VideoAction.SKIP:
        dec.video = dc_replace(
            v, action=VideoAction.REMUX, target_bitrate=0,
            output_suffix=SUFFIX_BY_ACTION[VideoAction.REMUX],
            reason=_("{reason} · {tracks} for the playback chain → remux").format(
                reason=v.reason, tracks=", ".join(motifs)))
    elif not motifs and v.action == VideoAction.REMUX:
        dec.video = decide_video(dec.info, dec.profile)
    return dec

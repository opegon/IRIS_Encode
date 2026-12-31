"""
core/encoder.py — Construction de la commande ffmpeg et gestion du processus.

build_command() → liste d'arguments prête pour subprocess.
EncoderProcess  → wrapper autour du sous-processus ffmpeg.
"""
from __future__ import annotations

import functools
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Optional

from .decision import (AudioAction, DVAction, FileDecision, VideoAction,
                       conversion_p5, sorties_audio)
from .entrelacement import FILTRE_BWDIF
from .i18n import N_, ErreurAffichable, _
from .noms_pistes import nom_sous_titre
from .platform import GPU, PlatformProfile

# Chemin de ffmpeg, posé au démarrage. Même raison que pour ffprobe : le
# preflight installe les binaires dans ./bin/ sans toucher au PATH, et les
# appeler par leur nom nu ferait échouer tout encodage sur une installation
# neuve.
_ffmpeg_path: str = "ffmpeg"

# Le mode HDR10 « quality » encode sur processeur, quelle que soit la machine :
# les métadonnées statiques que réclame la compatibilité TV passent par
# `-x265-params`, que les encodeurs matériels n'exposent pas. Nommé ici parce
# que le sondage du lancement doit l'inclure — un encodeur jamais sondé est
# tenu pour absent, et le profil devient inutilisable sur toute machine à GPU.
ENCODEUR_HDR10_QUALITY = "libx265"


def set_ffmpeg_path(path: str) -> None:
    """Précise l'exécutable ffmpeg (défaut : celui du PATH)."""
    global _ffmpeg_path
    _ffmpeg_path = path


# ─── Suspend / Resume multiplateforme ────────────────────────────────────────

def _suspend_process(pid: int) -> bool:
    if sys.platform == "win32":
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1F0FFF, False, pid)
        if not h:
            return False
        ctypes.windll.ntdll.NtSuspendProcess(h)
        ctypes.windll.kernel32.CloseHandle(h)
        return True
    else:
        import signal
        try:
            import os; os.kill(pid, signal.SIGSTOP); return True
        except OSError:
            return False


def _resume_process(pid: int) -> bool:
    if sys.platform == "win32":
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1F0FFF, False, pid)
        if not h:
            return False
        ctypes.windll.ntdll.NtResumeProcess(h)
        ctypes.windll.kernel32.CloseHandle(h)
        return True
    else:
        import signal
        try:
            import os; os.kill(pid, signal.SIGCONT); return True
        except OSError:
            return False


@functools.lru_cache(maxsize=1)
def _compteurs_windows():
    """(kernel32, structure IO_COUNTERS), préparés une fois : recréés à chaque
    ligne de ffmpeg, ils coûtaient une classe et un `WinDLL` par ligne (CR-145)."""
    import ctypes
    from ctypes import wintypes

    class _Compteurs(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ulonglong) for n in (
            "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
            "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

    k32 = ctypes.WinDLL("kernel32")
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    return k32, _Compteurs


def octets_ecrits(pid: int) -> Optional[int]:
    """Les octets que le processus a écrits depuis son lancement, comptés par
    le système. None quand on ne sait pas les lire."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        k32, _Compteurs = _compteurs_windows()
        h = k32.OpenProcess(0x1000, False, pid)     # QUERY_LIMITED_INFORMATION
        if not h:
            return None
        try:
            c = _Compteurs()
            if not k32.GetProcessIoCounters(wintypes.HANDLE(h), ctypes.byref(c)):
                return None
            return c.WriteTransferCount
        finally:
            k32.CloseHandle(wintypes.HANDLE(h))
    try:
        with open(f"/proc/{pid}/io", encoding="ascii") as f:
            for ligne in f:
                if ligne.startswith("wchar:"):
                    return int(ligne.split()[1])
    except (OSError, ValueError):
        pass
    return None


# La finalisation d'un MP4 (`+faststart`) : ffmpeg a écrit le fichier, puis le
# réécrit en entier pour mettre l'index en tête — sans rien dire. Sur un partage
# à 5 Mo/s, un film de 5 Go reste ainsi un quart d'heure muet (mesuré le
# 2026-11-01). Ce silence, et des écritures au-delà de ce qui était fait à la
# dernière ligne, la reconnaissent ; les octets écrits depuis la mesurent.
SILENCE_FINALISATION = 2.0          # secondes sans ligne de ffmpeg
MARGE_FINALISATION   = 8 << 20      # octets écrits depuis : pas un simple en-tête
FENETRE_DEBIT        = 10.0         # secondes sur lesquelles le débit se lisse


# Pipeline tone mapping HDR → SDR (CPU, algorithme Hable). Pas pour un Dolby
# Vision profil 5, dont seul `libplacebo` lit la couche de base (`filtre_p5`).
# Le désentrelacement (IE-122) et le télécinéma inverse (IE-174) : voir
# `entrelacement.filtre`, que donne `FileDecision.filtre_entrelacement`.
FILTRE_DESENTRELACEMENT = FILTRE_BWDIF

_SDR_TONEMAP_FILTER = (
    "zscale=t=linear:npl=100,"
    "format=gbrpf32le,"
    "zscale=p=bt709,"
    "tonemap=tonemap=hable:desat=0,"
    "zscale=t=bt709:m=bt709:r=tv,"
    "format=yuv420p"
)

# Après le tone mapping : l'écran de mastering et le MaxCLL de la source
# suivaient les images jusqu'à l'encodeur, qui les écrivait dans le conteneur
# et les SEI d'une image BT.709 (mesuré, ffmpeg 8.1 : NVENC, libx265, MKV et
# MP4). Le RPU et le HDR10+ ne passent pas. Côté `libplacebo`, non mesuré
# (outil absent du poste) : posé de même, sans effet s'il n'y a rien.
RETRAIT_HDR_STATIQUE = (
    "sidedata=mode=delete:type=MASTERING_DISPLAY_METADATA,"
    "sidedata=mode=delete:type=CONTENT_LIGHT_LEVEL"
)


def filtre_tonemap_sdr(decision: FileDecision) -> str:
    """Le tone mapping d'un HDR10 ou d'un Dolby Vision vers le SDR (IE-208).

    Sur la carte graphique par `libplacebo` (Vulkan, courbe BT.2390, RPU
    appliqué pour un DV), comme le profil 5, quand le ffmpeg qui l'a est
    installé et que Vulkan répond ; sinon sur le processeur
    (`_SDR_TONEMAP_FILTER`, Hable).
    """
    from . import dovi
    # Pas l'outil libplacebo si le pilote lui refuse l'encodeur (`dovi.refus_pilote`).
    ffmpeg = dovi.ffmpeg_dv_pret()
    if ffmpeg is None or not dovi.vulkan_ok(ffmpeg):
        return _SDR_TONEMAP_FILTER
    opts = (["apply_dolbyvision=1"] if decision.info.dv_profile is not None else [])
    opts += ["tonemapping=bt.2390", "colorspace=bt709", "color_primaries=bt709",
             "color_trc=bt709", "range=tv", "format=yuv420p"]
    return "libplacebo=" + ":".join(opts)


def _tonemap_gpu(decision: FileDecision) -> bool:
    """Le tone mapping SDR passe-t-il par `libplacebo` ?"""
    return (decision.video.dv_action == DVAction.SDR
            and filtre_tonemap_sdr(decision) != _SDR_TONEMAP_FILTER)


def filtre_p5(decision: FileDecision) -> str:
    """`libplacebo` d'un profil 5 converti : applique le RPU, réduit au besoin
    et rend du HDR10 (BT.2020, PQ) ou du SDR (BT.709, tone mapping BT.2390).

    Les balises de couleur suivent l'image jusqu'au flux de sortie, NVENC
    compris (mesuré sur Smile 2, ffmpeg BtbN n8.1.3). Le format est le 10 bits
    planaire même pour AMF : son `-pix_fmt p010le` le convertit ensuite.
    """
    info, vid = decision.info, decision.video
    opts = ["apply_dolbyvision=1"]
    if info.width > vid.target_width or info.height > vid.target_height:
        opts += [f"w={vid.target_width}", f"h={vid.target_height}",
                 "force_original_aspect_ratio=decrease", "force_divisible_by=2"]
    if vid.dv_action == DVAction.SDR:
        opts += ["colorspace=bt709", "color_primaries=bt709",
                 "color_trc=bt709", "range=tv", "format=yuv420p"]
    else:
        dix_bits = vid.action in (VideoAction.ENCODE_HEVC, VideoAction.ENCODE_AV1)
        opts += ["colorspace=bt2020nc", "color_primaries=bt2020",
                 "color_trc=smpte2084", "range=tv",
                 "format=" + ("yuv420p10le" if dix_bits else "yuv420p")]
    sortie = "libplacebo=" + ":".join(opts) + ",setsar=1"
    return sortie + "," + RETRAIT_HDR_STATIQUE if vid.dv_action == DVAction.SDR else sortie


# Sortie d'un agrandissement : BT.709, plage limitée (le HDR est exclu en v1).
_SORTIE_BT709 = "colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv"


def filtre_super_resolution(decision: FileDecision) -> str:
    """Le filtre d'un agrandissement par super-résolution (IE-168).

    `setparams` déclare la colorimétrie de la source (`super_resolution.
    colorimetrie_source`). Une passe : le shader double la luminance, puis
    libplacebo ramène au cadre — `downscaler` sous ×2, `upscaler` au-delà ;
    `ewa_lanczos` dans les deux cas (note § 10.2, § 10.14). Deux passes
    (D14) : deux ×2 en 4:4:4 16 bits, puis réduction au cadre (§ 10.12).

    Les dimensions visées sont celles de la décision, en pixels carrés :
    `reset_sar=1` étire l'image au lieu d'en garder le SAR, et un seul
    rééchantillonnage absorbe les pixels non carrés (pas de `scale` en
    amont, contrairement au chemin processeur). Le désentrelacement, ou le
    télécinéma inverse, est celui du chemin sans agrandissement, avant lui.
    """
    filtres = _avant_agrandissement(decision)
    filtres += _etapes_agrandissement(decision, decision.video.upscale.passes)
    filtres.append("setsar=1")
    return ",".join(filtres)


def _avant_agrandissement(decision: FileDecision) -> list[str]:
    """Désentrelacement éventuel, puis la colorimétrie déclarée."""
    from . import super_resolution as sr
    entrelacement = decision.filtre_entrelacement
    filtres = [entrelacement] if entrelacement else []
    filtres.append(sr.colorimetrie_source(decision.info))
    return filtres


def _etapes_agrandissement(decision: FileDecision, passes: int) -> list[str]:
    """Les `libplacebo` d'un agrandissement en une ou deux passes."""
    from . import super_resolution as sr
    info, vid = decision.info, decision.video
    shader = "custom_shader_path=" + sr.chemin_filtre(sr.shader())
    if passes == 2:
        l2, h2 = info.largeur_affichee * 2, info.height * 2
        etapes = [f"libplacebo=w={l}:h={h}:reset_sar=1:{shader}"
                  f":{_SORTIE_BT709}:format=yuv444p16le"
                  for l, h in ((l2, h2), (l2 * 2, h2 * 2))]
        etapes.append(f"libplacebo=w={vid.target_width}:h={vid.target_height}"
                      f":downscaler=ewa_lanczos:{_SORTIE_BT709}:format=yuv420p")
        return etapes
    return [f"libplacebo=w={vid.target_width}:h={vid.target_height}"
            f":reset_sar=1:{shader}"
            ":upscaler=ewa_lanczos:downscaler=ewa_lanczos"
            f":{_SORTIE_BT709}:format=yuv420p"]


# Extrait de comparaison une passe / deux passes (D17) : deux minutes, prises
# au quart du film — le début est souvent un générique.
COMPARAISON_SECONDES = 120
COMPARAISON_DEBUT    = 0.25


def fenetre_comparaison(duree: float) -> tuple[float, float]:
    """(début, longueur) de l'extrait de comparaison, en secondes."""
    if duree <= COMPARAISON_SECONDES:
        return 0.0, max(duree, 0.0)
    debut = min(duree * COMPARAISON_DEBUT, duree - COMPARAISON_SECONDES)
    return debut, float(COMPARAISON_SECONDES)


def build_comparaison_command(decision: FileDecision, platform: PlatformProfile,
                              sortie: Path) -> list[str]:
    """L'extrait qui compare une passe et deux passes sur le titre lui-même
    (D17), avant de payer quatre à cinq fois le temps d'une passe.

    La même bande centrale de l'image — la moitié de la largeur du cadre —
    est prise dans chaque version et posée côte à côte : une passe à gauche,
    deux passes à droite, les mêmes pixels des deux côtés. L'image garde le
    cadre de sortie. L'encodeur et le débit sont ceux du fichier final : si la
    compression efface l'écart, les deux passes ne valent pas leur coût.

    `decision.video.upscale` doit être posé (le nombre de passes y est
    ignoré). La première piste audio est recopiée, pour regarder avec le son.
    """
    from . import dovi
    info, vid = decision.info, decision.video
    debut, longueur = fenetre_comparaison(info.duration)
    # La moitié du cadre, paire (4:2:0), centrée sur une abscisse paire.
    demi = vid.target_width // 4 * 2
    x = (vid.target_width - demi) // 4 * 2
    coupe = f"crop={demi}:{vid.target_height}:{x}:0"
    une  = ",".join(_etapes_agrandissement(decision, 1))
    deux = ",".join(_etapes_agrandissement(decision, 2))
    graphe = (f"[0:v]{','.join(_avant_agrandissement(decision))},split=2[a][b];"
              f"[a]{une},{coupe}[g];[b]{deux},{coupe}[d];"
              "[g][d]hstack=inputs=2,setsar=1[v]")

    entree = info.lecture
    decodeur = ["-c:v", info.decodeur] if info.decodeur else []
    encoder, pix_fmt, prof_str = _encodeur_et_format(info, vid, platform)
    preset = decision.profile.get("preset_encoder", "medium")
    cmd = [dovi.ffmpeg_dv(), "-hide_banner", "-y", "-init_hw_device", "vulkan",
           "-ss", f"{debut:.3f}", *lecture_tolerante(entree), *decodeur,
           "-i", str(entree), "-t", f"{longueur:.3f}",
           "-filter_complex", graphe, "-map", "[v]", "-map", "0:a:0?",
           "-c:v", encoder, "-pix_fmt", pix_fmt,
           *cadence_imposee(decision),
           *regle_debit(encoder, vid.target_bitrate),
           *option_preset(encoder, preset)]
    if vid.action != VideoAction.ENCODE_AV1:
        cmd += ["-profile:v", prof_str]
    return cmd + ["-c:a", "copy", "-sn", "-dn", str(sortie)]


def comparaison_output_path(source: Path) -> Path:
    """Extrait de comparaison, écrit hors du dossier du film."""
    from . import temporaire
    return temporaire.dossier() / f"{source.stem}_[comparaison].mkv"


# Regex pour parser la ligne de progression ffmpeg. `frame=` et `fps=` sont
# facultatifs : une sortie sans vidéo (passes audio) écrit `size= … time= …
# bitrate= … speed=`, et sa barre restait indéterminée (CR-21) ; `time=` suffit
# au pourcentage.
_PROGRESS_RE = re.compile(
    r"(?:frame=\s*(?P<frame>\d+).*?fps=\s*(?P<fps>[\d.]+).*?)?"
    r"time=(?P<time>\d{2}:\d{2}:\d{2}\.\d{2})"
    r".*?bitrate=\s*(?P<bitrate>[\d.]+)kbits/s"
    # Au-delà de 1000x, ffmpeg écrit `speed=1.06e+03x` : un remux en local.
    r".*?speed=\s*(?P<speed>[\d.]+(?:e[+-]?\d+)?)x"
)


def _time_to_seconds(t: str) -> float:
    """Convertit "HH:MM:SS.ss" en secondes."""
    try:
        h, m, s = t.split(":")
        return int(h) * 3600 + int(m) * 60 + float(s)
    except Exception:
        return 0.0


def _seconds_to_time(seconds: float) -> str:
    """Convertit des secondes en "HH:MM:SS"."""
    if seconds <= 0:
        return "0:00:00"
    s = int(seconds)
    h = s // 3600
    m = (s % 3600) // 60
    sec = s % 60
    return f"{h}:{m:02d}:{sec:02d}"


@dataclass
class ProgressInfo:
    frame:    int
    fps:      float
    elapsed:  float   # secondes encodées
    bitrate:  float   # kbits/s
    speed:    float   # x réel (ex: 3.71x)
    percent:  float   # 0.0–1.0, -1 si inconnu
    duration: float   # durée totale du fichier (secondes)

    @property
    def remaining(self) -> float:
        """Temps restant estimé en secondes (basé sur speed)."""
        if self.speed <= 0 or self.duration <= 0:
            return 0.0
        remaining_duration = self.duration - self.elapsed
        return max(0.0, remaining_duration / self.speed)

    def format_remaining(self) -> str:
        """Formate le temps restant comme 'HH:MM:SS'."""
        return _seconds_to_time(self.remaining)

    def format_elapsed(self) -> str:
        """Formate le temps écoulé comme 'HH:MM:SS'."""
        return _seconds_to_time(self.elapsed)


def parse_progress(line: str, total_duration: float) -> Optional[ProgressInfo]:
    """Parse une ligne de sortie ffmpeg et retourne ProgressInfo ou None."""
    m = _PROGRESS_RE.search(line)
    if not m:
        return None
    elapsed = _time_to_seconds(m.group("time"))
    # Si durée inconnue, montre au moins la progression temporelle
    percent = (elapsed / total_duration) if total_duration > 0 else elapsed
    return ProgressInfo(
        frame=int(m.group("frame") or 0),
        fps=float(m.group("fps") or 0),
        elapsed=elapsed,
        bitrate=float(m.group("bitrate")),
        speed=float(m.group("speed")),
        percent=min(percent, 1.0) if total_duration > 0 else -1.0,  # -1 = durée inconnue
        duration=total_duration,
    )


# ─── Diagnostic d'un échec ────────────────────────────────────────────────────
#
# ffmpeg annonce la cause puis constate l'échec : « No capable devices found »,
# puis « Error opening output files: Invalid argument ». L'écran ne gardait que
# la dernière ligne, c'est-à-dire la seule qui n'apprend rien. Chaque entrée
# ci-dessous a été reproduite avant d'être ajoutée.
#
# (signature dans la sortie ffmpeg, message rendu à l'utilisateur). La
# signature est le texte anglais de ffmpeg, une donnée ; le message est marqué
# N_() et traduit au retour de `diagnostiquer`.
_CAUSES: tuple[tuple[str, str], ...] = (
    ("no capable devices found",
     N_("This graphics card cannot encode this format. AV1 with NVENC needs an "
        "RTX 40 or newer; HEVC and H264 remain available.")),
    ("required nvenc api version",
     N_("NVENC refused: this ffmpeg needs a newer NVIDIA driver than the one "
        "installed. Update the driver, or use an ffmpeg built for an older "
        "NVENC API.")),
    ("could not open encoder",
     N_("The encoder could not be opened on this computer. If it is AV1: NVENC "
        "only encodes it from the RTX 40 series.")),
    ("cannot load nvcuda",
     N_("The NVIDIA driver cannot be found. Without it, no accelerated "
        "encoding is possible.")),
    ("invalid bit rate",
     N_("The requested bitrate is outside what the encoder accepts. Choose a "
        "value within the range it announces.")),
    ("is not supported by the",
     N_("The chosen encoder does not support this channel layout or this "
        "pixel format.")),
    ("no space left on device",
     N_("The destination disk is full.")),
    ("permission denied",
     N_("Writing to this location is not allowed.")),
)


def _sortie_hevc(cmd: list[str], codec_source: str) -> bool:
    """La vidéo de sortie est-elle du HEVC ? Une copie garde le codec source.

    En MP4, ffmpeg étiquette le HEVC `hev1` ; les lecteurs Apple exigent
    `hvc1`. Le G3 lit les deux en lecture directe (IE-74) : `hvc1` partout.
    """
    encodeur = encodeur_de(cmd) or ""
    if encodeur == "copy":
        return codec_source == "hevc"
    return "hevc" in encodeur or "265" in encodeur


def encodeur_de(cmd: list[str]) -> Optional[str]:
    """Encodeur vidéo d'une commande construite, ou None.

    Cherché après le premier `-i` : un `-c:v` qui le précède impose le
    décodeur de la source (`VideoInfo.decodeur`), pas l'encodeur.
    """
    try:
        debut = cmd.index("-i") if "-i" in cmd else 0
        return cmd[cmd.index("-c:v", debut) + 1]
    except (ValueError, IndexError):
        return None


def sortie_10_bits(cmd: list[str]) -> bool:
    """La commande encode-t-elle en 10 bits (sortie HDR, ou HEVC NVENC) ?

    La chaîne tout-puce (`filtre_tout_puce`) ne passe pas `-pix_fmt` : le
    format y est celui que rend `vpp_qsv` ou `scale_cuda`.
    """
    if "-pix_fmt" in cmd:
        i = cmd.index("-pix_fmt") + 1
        return i < len(cmd) and cmd[i] in ("p010le", "yuv420p10le")
    if "-vf" in cmd:
        i = cmd.index("-vf") + 1
        return (i < len(cmd) and cmd[i].startswith(("vpp_qsv", "scale_cuda"))
                and "format=p010le" in cmd[i])
    return False


def encodeur_a_controler(cmd: list[str]) -> Optional[str]:
    """Encodeur à confronter au sondage du démarrage, ou None.

    `copy` n'est pas un encodeur : une vidéo recopiée (Dolby Vision conservé)
    échouait sur « copy indisponible ici » avant même de lancer ffmpeg.
    """
    encodeur = encodeur_de(cmd)
    return None if encodeur == "copy" else encodeur


def diagnostiquer(lignes: list[str]) -> Optional[str]:
    """Cause lisible d'un échec, cherchée dans toute la sortie de ffmpeg.

    Retourne None si rien de connu n'y figure : l'appelant retombe alors sur
    la dernière ligne, faute de mieux.
    """
    texte = "\n".join(lignes).lower()
    for signature, message in _CAUSES:
        if signature in texte:
            return _(message)
    return None


# Des zéros ou des données brouillées dans un Matroska : le démultiplexeur le dit
# une fois par trou, puis reprend plus loin. L'entrée 0 seule : la source.
_RE_TROU = re.compile(r"in#0/.* at pos (\d+) \(0x[0-9a-f]+\) invalid as first byte")
_ENDROITS_DITS = 5


def source_abimee(proc: "EncoderProcess") -> Optional[str]:
    """Où la source d'un ffmpeg terminé est illisible, ou None si rien ne le dit.

    À demander aussi après un succès : ffmpeg saute les trous et peut rendre 0,
    avec une durée intacte et des passages en moins (IE-228). L'instant se déduit
    de la place dans le fichier ; sans durée, c'est cette place qui est dite.
    """
    trous = getattr(proc, "trous", None)
    if not trous:
        return None
    from .muxer import timecode
    try:
        taille = Path(proc.cmd[proc.cmd.index("-i") + 1]).stat().st_size
        parts = [min(1.0, pos / taille) for pos in trous]
    except (OSError, ValueError, IndexError, ZeroDivisionError):
        return _("Damaged source: unreadable data, file probably incomplete")
    endroits = [timecode(part * proc.duration) if proc.duration > 0
                else _("{percent}% of the file").format(percent=round(part * 100))
                for part in parts]
    dits = ", ".join(endroits[:_ENDROITS_DITS])
    if len(endroits) > _ENDROITS_DITS:
        dits += "… " + _("({count} places)").format(count=len(endroits))
    return _("Damaged source around {places}: unreadable data, file probably "
             "incomplete").format(places=dits)


def arret_muet(code: int, derniere_ligne: str) -> Optional[str]:
    """Résumé d'un ffmpeg sorti en erreur sans dire pourquoi, ou None.

    Un plantage sous Windows ne laisse aucune ligne : seul le code retour
    (NTSTATUS, `0xC0000005` pour une violation d'accès) le dit. L'écran ne
    gardait que la dernière progression, et le code était perdu. Hors
    plantage, un code ordinaire n'est rendu que si ffmpeg s'est tu sur une
    ligne de progression : sinon sa dernière ligne dit déjà l'erreur.
    """
    if code == 0:
        return None
    statut = code & 0xFFFFFFFF
    if statut >= 0xC0000000:
        return _("ffmpeg crashed (code {code})").format(code=f"0x{statut:08X}")
    if parse_progress(derniere_ligne, 0.0) is None:
        return None
    return _("ffmpeg stopped without an error message (code {code})").format(
        code=code)


_ENCODEURS_MATERIELS = ("nvenc", "qsv", "amf", "videotoolbox", "vaapi")


def chaine_de(cmd: list[str]
              ) -> tuple[Optional[str], Optional[str], Optional[str]]:
    """(lecture, filtres, encodage) de la vidéo d'une commande : "gpu" ou
    "cpu" chacun, ou None partout quand la vidéo n'est ni décodée ni encodée
    (recopie, remux, rien à faire).

    Lecture sur la carte si un `-hwaccel` précède l'entrée. Filtres sur la
    carte si les images y restent (`-hwaccel_output_format`) ; sinon elles
    passent par le processeur entre décodage et encodage — mise à l'échelle,
    conversion de format, ou reprise hors puce (`relancer_hors_puce`).
    """
    encodeur = encodeur_de(cmd)
    if not encodeur or encodeur == "copy":
        return None, None, None
    entree = cmd[:cmd.index("-i")]
    lecture = "gpu" if "-hwaccel" in entree else "cpu"
    filtres = "gpu" if "-hwaccel_output_format" in entree else "cpu"
    materiel = any(m in encodeur for m in _ENCODEURS_MATERIELS)
    return lecture, filtres, "gpu" if materiel else "cpu"


def chaine_prevue(decision, platform: PlatformProfile
                  ) -> tuple[Optional[str], Optional[str], Optional[str]]:
    """La chaîne qu'empruntera un fichier, d'après la commande qu'on lui
    construirait — la passe vidéo pour un réencodage Dolby Vision."""
    try:
        if decision.video.action == VideoAction.ENCODE_DV:
            return chaine_de(build_dv_video_command(decision, platform,
                                                    Path("dv.hevc")))
        return chaine_de(build_command(decision, platform))
    except ValueError:
        return None, None, None


def relancer_hors_puce(cmd: list[str], lignes: list[str]) -> bool:
    """L'échec vient-il de la chaîne tout-puce, que le chemin processeur évite ?

    Un fichier fait de deux encodages collés change de paramètres en cours de
    route (espace couleur non précisé, puis `bt709`). Le décodeur se
    réinitialise, ffmpeg reconstruit ses filtres, et la reconstruction ne sait
    plus relier des images restées sur la carte à l'encodeur : « Error
    reinitializing filters! », l'encodage s'arrête au raccord. Mesuré sous
    ffmpeg 8.1.2 avec `scale_cuda` ; `-reinit_filter 0` et un `setparams` en
    tête n'y changent rien. Les filtres au processeur passent.
    """
    return ("-hwaccel_output_format" in cmd
            and any("error reinitializing filters" in l.lower() for l in lignes))


# ─── Construction commande ────────────────────────────────────────────────────

# Un flux MPEG enregistré (TNT, IPTV) a souvent un trou : un paquet audio
# tronqué, que le démuxeur marque corrompu. Recopiée en MP4, l'AAC bute dessus
# dans `aac_adtstoasc` et tout l'encodage échoue pour un seul paquet (« Error
# parsing ADTS frame header! », mesuré sur trois `.ts` IPTV). `discardcorrupt`
# écarte ces paquets marqués, déjà illisibles ; un paquet sain n'y perd rien.
_FLUX_MPEG = frozenset({".ts", ".m2ts", ".mts", ".mpg", ".mpeg", ".vob"})


def lecture_tolerante(source: Path) -> list[str]:
    """Les options d'entrée à poser avant le `-i` d'une source MPEG."""
    if Path(source).suffix.lower() in _FLUX_MPEG:
        return ["-fflags", "+discardcorrupt"]
    return []


def build_audio_command(source: Path, output: Path, audio: list,
                        ffmpeg_path: str = "ffmpeg") -> list[str]:
    """Reconstruit les pistes audio d'un fichier, sans toucher à la vidéo.

    Le retrait du Dolby Vision remuxe un flux HEVC intact : mkvmerge y recopie
    les pistes de la source telles quelles, et ne sait ni transcoder ni
    retitrer. Les pistes finales sont donc produites à part, dans un Matroska
    audio que le remux prend comme seconde entrée.

    Les pistes déjà au bon format sont recopiées, pas réencodées — l'étape ne
    coûte que ce que la décision demande vraiment.

    Ce Matroska remplace l'audio de la source : une langue lue dans le `.clpi`
    d'un Blu-ray (IE-119), que ffmpeg ne voit pas, y est écrite — sans elle,
    les pistes sortaient en `und` (CR-63).
    """
    gardees = sorties_audio(audio)
    # `-stats` : sous `-loglevel error`, ffmpeg n'écrit plus sa ligne de
    # progression, et la barre restait indéterminée (CR-21, mesuré).
    cmd = [ffmpeg_path, "-y", "-loglevel", "error", "-stats",
           *lecture_tolerante(source), "-i", str(source),
           "-vn", "-sn", "-dn"]
    for ad in gardees:
        cmd += ["-map", f"0:a:{ad.track.index}"]
    cmd += audio_args(gardees)
    cmd += drapeaux_secours(audio)
    for n, ad in enumerate(gardees):
        if ad.track.langue_completee:
            cmd += [f"-metadata:s:a:{n}", f"language={ad.track.language}"]
    cmd += [str(output)]
    return cmd


def pistes_audio_vides(sortie: Path, duree_attendue: float) -> list[str]:
    """Pistes audio du fichier produit qui ne contiennent manifestement rien.

    Le défaut décrit dans `audio_prepass_needed` ne lève aucune erreur et rend
    un code de retour nul : sans cette vérification, un fichier amputé d'une
    piste passe pour un succès. La parade couvre le cas connu ; ce filet couvre
    ceux qu'on ne connaît pas encore.

    Le seuil est volontairement grossier — un dixième de la durée attendue.
    Il ne s'agit pas de mesurer une piste, mais de distinguer « 54 millisecondes
    au lieu de trois heures et demie » de tout ce qui est légitime, y compris
    une piste de commentaires écourtée.
    """
    from .scanner import _ffprobe_json

    if duree_attendue <= 0:
        return []
    try:
        data = _ffprobe_json(["-show_streams", "-select_streams", "a", str(sortie)])
    except Exception:
        return []                      # ne jamais faire échouer sur le filet

    vides: list[str] = []
    for flux in data.get("streams", []):
        tags  = flux.get("tags", {}) or {}
        duree = _duree_secondes(flux.get("duration") or tags.get("DURATION"))
        if duree is not None and duree < duree_attendue / 10:
            nom = tags.get("title") or tags.get("language") or f"a:{flux.get('index')}"
            vides.append(f"{nom} ({flux.get('codec_name', '?')}, {duree:.2f} s)")
    return vides


def defaut_sortie(sortie: Path, duree_attendue: float) -> str:
    """Pourquoi `sortie` ne peut pas passer pour réussie, sinon "".

    Le code de retour ne suffit pas : ffmpeg peut rendre 0 sans avoir rien
    écrit, ou s'arrêter en route. La source n'est supprimée qu'une fois ce
    contrôle passé (CR-127) — absente, vide ou écourtée, la sortie ne la
    remplace pas. La tolérance de durée est celle du collage, et la durée celle
    de l'image et du son, comme pour la source : un sous-titre plus long
    allonge un MKV (IE-223). Une durée
    illisible ne fait pas échouer : ce contrôle-là est un filet. Un fichier
    que ffprobe refuse, si : il ne se lira nulle part (IE-205).
    """
    from .joiner import derive_duree
    from .scanner import _duree_image_et_son, _ffprobe_json

    try:
        taille = sortie.stat().st_size
    except OSError:
        return _("the output file was not written")
    if taille == 0:
        return _("the output file is empty")
    try:
        data = _ffprobe_json(["-show_streams", "-show_format", str(sortie)])
    except RuntimeError as e:
        # ffprobe a répondu, et refuse le fichier : une sortie que rien ne
        # lit passait pour réussie, et la source était supprimée (IE-205).
        return _("the output file cannot be read: {detail}").format(
            detail=str(e).splitlines()[-1][:120])
    except Exception:
        return ""                     # ffprobe absent, bloqué : pas de verdict
    if duree_attendue <= 0:
        return ""
    obtenue = _duree_secondes((data.get("format") or {}).get("duration"))
    if obtenue is None:
        return ""
    obtenue = _duree_image_et_son(data.get("streams") or [], obtenue, sortie)
    if derive_duree(duree_attendue, obtenue) is None:
        return ""
    return _("the output lasts {got:.0f} s, {expected:.0f} s expected: it is "
             "incomplete").format(got=obtenue, expected=duree_attendue)


def _duree_secondes(valeur) -> Optional[float]:
    """Lit « 3600.5 » ou « 03:35:23.244000000 ». None si illisible."""
    if not valeur:
        return None
    texte = str(valeur)
    try:
        if ":" in texte:
            h, m, sec = texte.split(":")
            return int(h) * 3600 + int(m) * 60 + float(sec)
        return float(texte)
    except (ValueError, TypeError):
        return None


def audio_prepass_needed(decision) -> bool:
    """Vrai si l'audio doit être produite **avant** la passe d'encodage.

    Défaut ffmpeg mesuré le 2026-08-28, reproductible : quand une même
    invocation décode une piste audio sans perte **et** mappe un flux de
    sous-titres dont le premier repère arrive tardivement, la piste transcodée
    n'est pas écrite. Deux trames sortent, puis plus rien, sans un mot d'erreur
    et avec un code de retour nul.

    Mesuré sur un film dont les sous-titres « forced » n'ouvrent qu'à 6 min 20 :
    1 875 paquets attendus sur 60 s, **2** produits.

    **C'est la simultanéité, pas la sortie.** Écrire l'audio dans son propre
    fichier ne la sauve pas ; isoler le sous-titre dans le sien non plus. Il
    suffit que le sous-titre soit *mappé* quelque part dans l'invocation. En
    revanche, un sous-titre présent dans l'entrée mais non mappé est sans
    effet, et un **appel ffmpeg distinct** produit la piste entière.

    Autres facteurs éliminés par mesure : le codec de sortie (l'AC3 meurt comme
    l'E-AC3), les drapeaux de piste, la recopie contre le réencodage du
    sous-titre, la durée, l'encodage matériel, et six réglages de muxeur —
    `max_muxing_queue_size`, `max_interleave_delta`, `avoid_negative_ts`,
    `copyts`, `muxdelay`, l'ordre des `-map`. Transcoder l'AC3 de la même
    source, au lieu du TrueHD, sort indemne.

    La parade est donc nécessairement un **processus séparé** : aucune
    disposition des sorties n'y suffit. C'est ce que fait déjà le retrait du
    Dolby Vision, pour une autre raison.

    **La source décodée doit être sans perte.** Transcoder l'AC3 du même fichier,
    au lieu du TrueHD, sort indemne — c'est mesuré. La passe n'est donc payée
    que sur les pistes TrueHD, MLP et DTS-HD MA, et non sur tout transcodage.

    Cette restriction repose sur deux mesures : un codec sans perte qui échoue,
    un codec avec perte qui passe. Elle n'est pas une loi. `pistes_audio_vides`
    est le filet : si le cas se présente hors de ce périmètre, l'encodage
    échoue bruyamment au lieu de rendre un fichier amputé.

    **Plus reproduit en ffmpeg 8.1.2 et 8.1.3** (IE-80, 2026-10-07) : ni sur
    le fichier qui le déclenchait, ni sur de vrais TrueHD et DTS-HD MA, ni sur
    MLP, FLAC ou PCM, même avec la commande complète et la passe ôtée. La
    version de ffmpeg d'août n'a pas été notée. La passe est **gardée**, par
    choix de l'utilisateur : elle coûte un transcodage audio, et le ffmpeg du
    `PATH` passe avant celui de `bin/` — il peut être plus ancien.
    """
    if not decision.subtitles_finales:
        return False
    # Une piste AAC de secours décode elle aussi sa source sans perte.
    return any(ad.action == AudioAction.TRANSCODE and ad.track.is_lossless
               for ad in sorties_audio(decision.audio))


def audio_pass_needed(audio: list) -> bool:
    """Vrai si la décision audio demande autre chose qu'une recopie à l'identique.

    Une exclusion seule ne justifie pas cette passe : mkvmerge sait ne pas
    prendre une piste. Un transcodage, si — et il entraîne avec lui le
    retitrage, qui n'a de sens que sur la piste transcodée. Une piste AAC de
    secours est un transcodage : mkvmerge ne la fabrique pas.
    """
    return any(ad.action == AudioAction.TRANSCODE for ad in sorties_audio(audio))


def drapeaux_secours(audio: list) -> list[str]:
    """Drapeaux « par défaut » des pistes audio quand l'une a un AAC de secours.

    Recopiés de la source, ils se dédoublaient : une piste et son secours
    lisent le même flux, donc deux pistes par défaut. La première piste écrite
    — l'AAC de la première langue — porte seule le drapeau : Jellyfin la
    choisit, et un client qui lit l'E-AC3 garde l'autre au menu. Sans
    secours, rien ne change : les drapeaux de la source restent.
    """
    if not any(ad.secours is not None for ad in audio
               if ad.action != AudioAction.EXCLUDE):
        return []
    return [x for n in range(len(sorties_audio(audio)))
            for x in (f"-disposition:a:{n}", "default" if n == 0 else "0")]


# Les tags de statistiques que mkvmerge pose sur chaque piste. ffmpeg les
# recopie tels quels quand il réencode (mesuré en 8.1.2) : une sortie HEVC à
# 2 042k annonçait encore les 4 691k de sa source H264, et repartait en
# réencodage au scan suivant (IE-199). `DURATION` n'y est pas : ffmpeg le
# réécrit lui-même. Une piste recopiée garde les siens, qui restent justes.
TAGS_STATISTIQUES = ("BPS", "NUMBER_OF_BYTES", "NUMBER_OF_FRAMES",
                     "_STATISTICS_TAGS", "_STATISTICS_WRITING_APP",
                     "_STATISTICS_WRITING_DATE_UTC")


def effacer_statistiques(flux: str) -> list[str]:
    """Arguments ffmpeg qui vident les statistiques du flux de sortie `flux`
    (« v:0 », « a:2 ») : une valeur vide retire le tag."""
    return [x for tag in TAGS_STATISTIQUES
            for x in (f"-metadata:s:{flux}", f"{tag}=")]


def audio_args(included_audio: list, debut: int = 0) -> list[str]:
    """Arguments ffmpeg des pistes audio retenues, dans leur ordre de sortie.

    Partagé par l'encodage et par le chemin de retrait du Dolby Vision, qui
    doit produire exactement les mêmes pistes sans toucher à la vidéo.
    `debut` : index de sortie de la première — les greffées suivent celles
    de la source.
    """
    args: list[str] = []
    for out_i, ad in enumerate(included_audio, start=debut):
        # Toujours écrit : ffmpeg ne recopie pas le nom d'une piste MP4, et
        # une piste sans nom en reçoit un (IE-230). Transcodée, un « TrueHD
        # 5.1 » resterait sinon affiché sur une piste E-AC3.
        args += [f"-metadata:s:a:{out_i}", f"title={ad.nom_sortie}"]
        if ad.action == AudioAction.COPY:
            args += [f"-c:a:{out_i}", "copy"]
            continue
        args += [
            f"-c:a:{out_i}", ad.output_codec,
            f"-b:a:{out_i}", str(ad.output_bitrate),
        ]
        # ffmpeg replierait le 7.1 de lui-même, l'encodeur ac3/eac3 ne
        # connaissant que jusqu'au 5.1 ; l'écrire rend la commande
        # affichée conforme à ce qui sort.
        if ad.output_channels:
            args += [f"-ac:a:{out_i}", str(ad.output_channels)]
        if ad.output_codec == "aac":
            # `-ar:a:{i}`, pas `-ar:{i}` : un spécificateur nu désigne le flux
            # de sortie n° i **tous types confondus**. Comme `build_command` et
            # `build_strip_mp4` mappent la vidéo en premier, `-ar:0`
            # visait la vidéo — ignoré — et `-ar:1` la première piste audio,
            # alors qu'il était écrit pour la seconde. Le forçage à 48 kHz
            # tombait donc systématiquement d'un cran, sans rien signaler.
            # Toutes les options voisines emploient déjà la forme par type.
            args += [f"-ar:a:{out_i}", "48000"]
        args += effacer_statistiques(f"a:{out_i}")
    return args


# Ce que le décodeur Quick Sync lit à coup sûr, de Tiger Lake à aujourd'hui :
# codec → formats de pixels. Le H264 10 bits (Hi10P, fréquent en animation)
# et le 4:2:2 n'y sont pas ; une source hors de cette table reste décodée par
# le processeur, sans quoi ffmpeg échouerait au lieu de se replier.
_DECODABLE_QSV: dict[str, frozenset[str]] = {
    "h264": frozenset({"yuv420p", "yuvj420p"}),
    "hevc": frozenset({"yuv420p", "yuv420p10le"}),
    "vp9":  frozenset({"yuv420p", "yuv420p10le"}),
    "av1":  frozenset({"yuv420p", "yuv420p10le"}),
}

# Ce que NVDEC lit à coup sûr à partir de Pascal (GTX 10) — génération que
# garantit un `hevc_nvenc` ouvert en 10 bits, condition de `filtre_tout_puce`.
# Le H264 10 bits n'arrive qu'avec Blackwell. L'AV1 arrive avec Ampere : il
# n'y passe que si `av1_nvenc` s'ouvre (Ada). La plage pleine (`yuvj420p`)
# ressort comme du chemin processeur : valeurs 0-255 gardées, étiquetée `pc`
# dans le flux HEVC (mesuré, IE-149).
_DECODABLE_NVDEC: dict[str, frozenset[str]] = {
    "h264": frozenset({"yuv420p", "yuvj420p"}),
    "hevc": frozenset({"yuv420p", "yuv420p10le"}),
    "vp9":  frozenset({"yuv420p", "yuv420p10le"}),
}
_DECODABLE_NVDEC_AV1 = frozenset({"yuv420p", "yuv420p10le"})


def dimensions_reduites(largeur: int, hauteur: int,
                        cible_l: int, cible_h: int) -> tuple[int, int]:
    """Les dimensions de `scale=…:force_original_aspect_ratio=decrease:
    force_divisible_by=2` : proportions gardées, tenant dans la cible, paires.

    Même arrondi que ffmpeg — la valeur exacte au pair le plus proche,
    sans dépasser la cible : 3832×1600 donne 1920×802, comme `scale`. Une
    dimension différente du chemin processeur changerait l'image produite.
    """
    from fractions import Fraction

    def pair(v: Fraction, plafond: int) -> int:
        n = int(v / 2 + Fraction(1, 2)) * 2   # au pair le plus proche, mi-chemin vers le haut
        return n - 2 if n > plafond else n

    if largeur * cible_h > hauteur * cible_l:
        return cible_l, pair(Fraction(cible_l * hauteur, largeur), cible_h)
    return pair(Fraction(cible_h * largeur, hauteur), cible_l), cible_h


def _est_mov_text(codec: str) -> bool:
    """Sous-titre texte du MP4 : `mov_text` pour ffprobe, « Timed Text » pour
    mkvmerge (donneur greffé)."""
    low = (codec or "").lower()
    return low in ("mov_text", "tx3g") or "timed text" in low


def definition_sortie(info, vid) -> tuple[int, int]:
    """La définition que l'encodage produira, pour l'affichage.

    `target_width` × `target_height` est le cadre maximal, pas la sortie : un
    720×480 dans un cadre 1280×720 n'est pas agrandi, l'écran annonçait
    pourtant « 1280x720 » (CR-140). Même règle que `build_command` : pixels
    rendus carrés en largeur, réduction seulement au-delà du cadre ;
    l'agrandissement, lui, vise sa cible exacte.
    """
    if vid.upscale is not None:
        return vid.target_width, vid.target_height
    largeur = info.largeur_affichee
    if largeur > vid.target_width or info.height > vid.target_height:
        return dimensions_reduites(largeur, info.height,
                                   vid.target_width, vid.target_height)
    # Le 4:2:0 veut des dimensions paires : un pixel impair se perd.
    return largeur // 2 * 2, info.height // 2 * 2


def hevc_sdr_en_10_bits(platform: PlatformProfile) -> bool:
    """Le HEVC d'une sortie SDR part-il en main10 sur cette machine (IE-201) ?

    Oui pour `hevc_nvenc` ouvert en 10 bits au sondage du lancement ; tout
    autre encodeur, ou un lancement sans sondage, reste en 8 bits.
    `_encodeur_et_format` en tire le format, `decision` le nom de sortie.
    """
    encodeur = platform.encoder_hevc
    return "nvenc" in encodeur and bool(platform.peut_encoder_10_bits(encodeur))


def _encodeur_et_format(info, vid, platform: PlatformProfile) -> tuple[str, str, str]:
    """(encodeur, format de pixels, profil) d'un encodage standard.

    Une sortie HDR10 en 8 bits, c'est du banding garanti dans les dégradés :
    la courbe PQ étale 10 bits de source sur 256 niveaux. HEVC et AV1 savent
    encoder en 10 bits, H264 non (pas de main10 chez NVENC). Une source HDR
    n'arrive donc jamais ici en H264 avec une sortie HDR : la décision
    automatique la garde en HEVC (CR-118), le choix manuel de H264 la passe
    en SDR (`decision.h264_force_sdr`).

    Le HEVC de NVENC passe aussi en main10 pour une sortie SDR (IE-201) :
    mesuré en VMAF sur une RTX A4500, au même débit, +0,1 à +0,4 point sur
    les quatre extraits et les trois presets, sans perte de vitesse
    (`wiki/raw/2026-11-16-nvenc-options-vmaf.md`). Seulement si le sondage du
    lancement a ouvert l'encodeur en 10 bits : une carte Maxwell reste en
    8 bits. QSV, AMF et libx265 restent en 8 bits en SDR : rien n'a été
    mesuré ici pour eux.
    """
    is_av1 = (vid.action == VideoAction.ENCODE_AV1)
    if vid.action == VideoAction.ENCODE_HEVC:
        encoder, prof_str = platform.encoder_hevc, "main"
    elif is_av1:
        encoder, prof_str = platform.encoder_av1, "main"
    else:
        encoder, prof_str = platform.encoder_h264, "high"
    hdr10_out = (
        vid.dv_action == DVAction.HDR10
        or (info.is_hdr and vid.dv_action != DVAction.SDR)
    )
    pix_fmt = "yuv420p"
    if hdr10_out and vid.action in (VideoAction.ENCODE_HEVC,
                                    VideoAction.ENCODE_AV1):
        # AMF ne prend pas `yuv420p10le` : son format 10 bits est `p010le`.
        pix_fmt = "p010le" if "amf" in encoder else "yuv420p10le"
        if not is_av1:
            prof_str = "main10"
    elif vid.action == VideoAction.ENCODE_HEVC and hevc_sdr_en_10_bits(platform):
        pix_fmt, prof_str = "yuv420p10le", "main10"
    return encoder, pix_fmt, prof_str


def _hdr10_quality(vid, profile) -> bool:
    """Le mode HDR10 « quality » : libx265 au processeur, sans hwaccel.
    `build_command` et `encodeur_prevu` lisent ce seul prédicat."""
    return (vid.dv_action == DVAction.HDR10
            and vid.action == VideoAction.ENCODE_HEVC
            and profile.get("hdr10_quality") == "quality")


def encodeur_prevu(decision: FileDecision,
                   platform: PlatformProfile) -> Optional[str]:
    """L'encodeur vidéo qu'emploiera un encodage standard, sans construire la
    commande — la clé des vitesses mesurées (CR-126) : NVENC et libx265 n'ont
    pas la même vitesse, et un même codec les recouvrait tous deux.

    None quand la vidéo n'est pas réencodée par la commande principale :
    copie (SKIP, retrait du DV, remux, Dolby Vision conservé) ou réencodage
    Dolby Vision, dont la vidéo passe par sa propre commande.
    """
    from .decision import video_recopiee
    vid = decision.video
    if (vid.action not in (VideoAction.ENCODE_HEVC, VideoAction.ENCODE_H264,
                           VideoAction.ENCODE_AV1)
            or video_recopiee(vid.action, vid.dv_action)):
        return None
    if _hdr10_quality(vid, decision.profile):
        return ENCODEUR_HDR10_QUALITY
    return _encodeur_et_format(decision.info, vid, platform)[0]


def filtre_tout_puce(decision: FileDecision,
                     platform: PlatformProfile) -> Optional[str]:
    """Le filtre d'un encodage tenu entièrement sur la carte — `vpp_qsv` chez
    Intel, `scale_cuda` chez NVIDIA —, ou None quand il ne s'applique pas.

    Décoder sur la carte puis filtrer au processeur fait aller et venir chaque
    image : mesuré sur un i5-1135G7 (4K HDR10 → 1080p, 60 s de film), 76 s
    avec `d3d11va` contre 60 s tout au processeur. Décoder, réduire
    (`vpp_qsv`) et encoder sans quitter la puce : 18 s, HDR10 et écran de
    mastering conservés (IE-147). Sur une RTX A4500, même essai : 28 s avec
    `-hwaccel cuda` et `scale` au processeur — pas mieux que sans décodage
    matériel —, 5,6 s avec `scale_cuda` (IE-148).

    Seul le cas courant y passe — changer la taille, ou rien. Le reste garde
    ses filtres au processeur : conversion en SDR, désentrelacement, pixels
    non carrés, dimension impaire, Dolby Vision (RPU, couches), et toute
    source que le décodeur ne lit pas à coup sûr (`_DECODABLE_QSV`,
    `_DECODABLE_NVDEC`). Le mode HDR10 « quality » (libx265) est écarté par
    `build_command`, seul à décider de ce mode.
    """
    info, vid = decision.info, decision.video
    # La super-résolution passe par libplacebo, sur Vulkan.
    if vid.upscale is not None:
        return None
    if platform.gpu == GPU.INTEL:
        filtre, decodables = "vpp_qsv", _DECODABLE_QSV
    elif (platform.gpu == GPU.NVIDIA
          and platform.peut_encoder_10_bits(platform.encoder_hevc)):
        filtre, decodables = "scale_cuda", _DECODABLE_NVDEC
        if platform.peut_encoder(platform.encoder_av1):
            decodables = {**decodables, "av1": _DECODABLE_NVDEC_AV1}
    else:
        return None
    if vid.action not in (VideoAction.ENCODE_HEVC, VideoAction.ENCODE_H264,
                          VideoAction.ENCODE_AV1):
        return None
    if (vid.dv_action in (DVAction.SDR, DVAction.DV)
            or info.dv_profile is not None
            or decision.desentrelace
            or info.pixels_non_carres
            or info.width % 2 or info.height % 2
            or info.pix_fmt not in decodables.get(info.codec, ())):
        return None
    encoder, pix_fmt, _profil = _encodeur_et_format(info, vid, platform)
    if "qsv" not in encoder and "nvenc" not in encoder:
        return None
    fmt = "p010le" if pix_fmt == "yuv420p10le" else "nv12"
    if info.width > vid.target_width or info.height > vid.target_height:
        l, h = dimensions_reduites(info.width, info.height,
                                   vid.target_width, vid.target_height)
        return f"{filtre}=w={l}:h={h}:format={fmt}"
    return f"{filtre}=format={fmt}"


# AMF n'a que trois vitesses, et refuse les noms de x264/x265 que portent les
# profils (`Unable to parse "preset" option value "medium"`).
_QUALITE_AMF = {"ultrafast": "speed", "superfast": "speed", "veryfast": "speed",
                "faster": "speed", "fast": "speed", "medium": "balanced"}


def option_preset(encodeur: str, preset: str) -> list[str]:
    """L'option de vitesse d'un encodeur : `-preset` du profil, ou sa
    traduction en `-quality` pour AMF (lent et au-delà → `quality`)."""
    if "amf" in encodeur:
        return ["-quality", _QUALITE_AMF.get(preset, "quality")]
    return ["-preset", preset]


def cadence_imposee(decision: FileDecision) -> list[str]:
    """`-r`, pour une source dont la cadence déclarée est fausse (IE-209).

    L'encodeur répartit son débit sur la cadence que ffmpeg lui annonce : 200
    i/s déclarées pour 25 réelles rendaient 1/8 du débit, et un flux brut
    huit fois trop d'images. Une cadence juste n'est jamais imposée.
    """
    from fractions import Fraction
    if not decision.info.cadence_corrigee:
        return []
    cadence = decision.info.frame_rate
    # `decimate` retire une image sur cinq (télécinéma inverse, IE-174).
    if (decision.filtre_entrelacement or "").endswith("decimate"):
        cadence = str(Fraction(cadence) * 4 / 5)
    return ["-r", cadence]


def regle_debit(encodeur: str, cible: int) -> list[str]:
    """Les options de débit d'un encodage, d'après l'encodeur **effectif**.

    NVENC : un `-maxrate` égal à la cible fait du débit demandé un plafond que
    rien ne compense — chaque scène facile tire la moyenne vers le bas. Mesuré
    sur un film en prises de vues réelles, la cible n'était honorée qu'à 92 % ;
    avec 50 % de marge en VBR, 99 %. La marge ne gonfle pas les fichiers
    faciles : NVENC ne dépense que ce que le contenu exige.

    libx265 : le réglage inverse (wiki `codecs-video`, mesuré) — c'est un VBV
    serré qui l'oblige à dépenser son budget ; à 1,5 × la cible, 93,6 % au lieu
    de 99,9 %. Sur un poste sans NVIDIA, la branche standard et le réencodage
    DV lui appliquaient la règle de NVENC (CR-22). `-rc` n'existe que chez
    NVENC : ailleurs, ffmpeg l'ignorait en avertissant.

    QSV : même marge que NVENC — un `-maxrate` au-dessus de `-b:v` y
    sélectionne le VBR. Non mesuré sur puce Intel : à vérifier comme pour
    libx265.

    AMF : même marge, en `-rc vbr_peak` (VBR plafonné par `-maxrate`).
    Expérimental, non mesuré : aucune carte AMD sous la main.
    """
    if encodeur == "libx265":
        maxrate, bufsize_k = cible, max(cible * 2 // 1000, 1)
    else:
        maxrate = cible * 3 // 2
        bufsize_k = max(maxrate * 2 // 1000, 1)
    args = ["-b:v", str(cible), "-maxrate", str(maxrate), "-bufsize", f"{bufsize_k}k"]
    if "nvenc" in encodeur and "av1" not in encodeur:
        args += ["-rc", "vbr"]
    elif "amf" in encodeur:
        args += ["-rc", "vbr_peak"]
    return args


def build_dv_video_command(decision, platform, sortie_hevc: Path,
                           ffmpeg_path: str | None = None,
                           sur_carte_permis: bool = True) -> list[str]:
    """Encode la seule vidéo, en Annex-B brut, pour un réencodage DV.

    Le RPU sera réinjecté ensuite entre les tranches d'image : cette passe doit
    donc rendre **exactement autant d'images que la source en compte**. D'où
    l'absence de tout `-vf` — pas même un `scale` aux dimensions d'origine, qui
    serait un no-op mais ouvrirait la porte à un filtre ajouté plus tard sans
    voir la contrainte. `decision.peut_reencoder_en_dv` a déjà garanti que la
    résolution ne change pas.

    Les métadonnées HDR10 statiques — primaires BT.2020, courbe PQ, master
    display, MaxCLL — n'ont pas à être reposées : ffmpeg les recopie de la
    source vers la sortie en SEI, y compris à travers NVENC. Mesuré, pas
    supposé (voir CHANGELOG v0.8.7.5).

    NVIDIA : les images restent sur la carte, du décodage à l'encodage. Avec
    `-hwaccel cuda` seul, chacune redescendait au processeur pour la seule
    conversion `-pix_fmt p010le` : 21 s pour 60 s de 4K DV 8.1 sur une RTX
    A4500, plus que tout au processeur (18 s) ; 13,5 s sur la carte, flux
    identique bit à bit (IE-149). La carte rend déjà du `p010le`.

    Intel : de même sur la puce, au lieu d'un décodage au processeur. Mesuré
    sur un i5-1135G7, 60 s de 4K DV 8.1 : 51 s → 38 s, même nombre d'images,
    HDR10 conservé ; pas identique bit à bit, PSNR 62,5 dB (IE-150).

    `sur_carte_permis=False` redescend les images au processeur : la reprise
    d'une passe arrêtée au raccord d'un fichier collé (`relancer_hors_puce`)
    — même échec que la chaîne tout-puce, sans aucun filtre (IE-154).
    """
    info    = decision.info
    vid     = decision.video
    profile = decision.profile

    acces = None
    if (info.codec == "hevc" and info.pix_fmt == "yuv420p10le"
            and platform.peut_encoder_10_bits(platform.encoder_hevc)):
        if platform.gpu == GPU.NVIDIA and "nvenc" in platform.encoder_hevc:
            acces = "cuda"
        elif platform.gpu == GPU.INTEL and "qsv" in platform.encoder_hevc:
            acces = "qsv"
    sur_carte = acces is not None and sur_carte_permis
    cmd = [ffmpeg_path or _ffmpeg_path, "-y"]
    if sur_carte:
        cmd += ["-hwaccel", acces, "-hwaccel_output_format", acces]
    elif platform.hwaccel:
        cmd += ["-hwaccel", platform.hwaccel]
    cmd += ["-i", str(decision.encode_source or info.lecture)]

    # Le Dolby Vision est du 10 bits par construction : la couche de base d'un
    # profil 8.1 est du HDR10, et un encodage 8 bits la trahirait.
    pix_fmt = ("p010le" if ("nvenc" in platform.encoder_hevc
                            or "qsv" in platform.encoder_hevc
                            or "amf" in platform.encoder_hevc)
               else "yuv420p10le")
    cmd += [
        "-map",       "0:v:0",
        "-c:v",       platform.encoder_hevc,
        *([] if sur_carte else ["-pix_fmt", pix_fmt]),
        *cadence_imposee(decision),
        *regle_debit(platform.encoder_hevc, vid.target_bitrate),
        *option_preset(platform.encoder_hevc,
                       profile.get("preset_encoder", "medium")),
        "-profile:v", "main10",
        "-f",         "hevc",
        str(sortie_hevc),
    ]
    return cmd


def build_command(
    decision: FileDecision,
    platform: PlatformProfile,
    audio_source: Path | None = None,
    sous_titres_porteur: Path | None = None,
    chapitres: Path | None = None,
    tout_puce_permis: bool = True,
    sous_titres_refaits: dict[int, Path] | None = None,
    sortie: Path | None = None,
) -> list[str]:
    """
    Retourne la liste d'arguments ffmpeg pour un FileDecision.
    Retourne [] si l'action est SKIP.

    `sortie` : où écrire, à la place de `output_path` — le nom provisoire
    d'un encodage en cours (`decision.fichier_encours`).

    `tout_puce_permis=False` écarte la chaîne tout-puce : c'est la reprise
    d'un encodage qu'elle a fait échouer (`relancer_hors_puce`).

    `sous_titres_porteur` : le Matroska de `core/sous_titres.py`, d'où les
    sous-titres texte de la source sont pris à la place de la source.
    `sous_titres_refaits` : index de piste de la source → `.srt` qui la
    remplace — une piste WebVTT brute, que ffmpeg ne lit pas (sortie MKV ;
    en MP4, le porteur s'en charge).
    `chapitres` : un fichier FFMETADATA, ceux d'un titre de Blu-ray lus dans
    sa playlist (IE-120) — le `.m2ts` n'en porte aucun.
    """
    vid     = decision.video
    info    = decision.info
    profile = decision.profile

    # Ni l'un ni l'autre ne passe par ffmpeg : SKIP ne fait rien, et le retrait
    # du RPU est un remux (dovi_tool + mkvmerge), pas un encodage.
    if vid.action in (VideoAction.SKIP, VideoAction.STRIP_DV):
        return []

    # Garde-fou : ne JAMAIS écraser le fichier source
    if decision.output_path.resolve() == info.path.resolve():
        raise ErreurAffichable(N_(
            "Output path identical to the source ({path}). Empty suffix and "
            "same container — encoding refused to avoid corrupting the source "
            "file."), path=info.path)

    # Un profil 5 converti passe par le ffmpeg à `libplacebo` (`core/dovi.py`),
    # qui applique le RPU sur Vulkan. Sans lui, la décision a déjà refusé ;
    # ce garde-fou vaut pour une action forcée à la main.
    # Un remux recopie la vidéo : aucune conversion, même d'un profil 5.
    remux = vid.action == VideoAction.REMUX
    p5 = conversion_p5(info, vid.dv_action) and not remux
    # La super-résolution aussi : la décision n'agrandit que si ce ffmpeg
    # existe et que l'essai de Vulkan a réussi (`super_resolution.refus`).
    agrandit = vid.upscale is not None
    if agrandit:
        from . import dovi
        cmd: list[str] = [dovi.ffmpeg_dv(), "-init_hw_device", "vulkan"]
    elif p5:
        from . import dovi
        if dovi.ffmpeg_dv() is None:
            raise ErreurAffichable(N_(
                "{dv} → HDR10/SDR needs the libplacebo tool (ffmpeg with "
                "libplacebo, in ./bin/dv/): without it, the colors come out "
                "wrong."), dv=info.dv_label)
        cmd = [dovi.ffmpeg_dv(), "-init_hw_device", "vulkan"]
    elif _tonemap_gpu(decision) and vid.dv_action != DVAction.DV and not remux:
        # Le tone mapping SDR sur la carte (IE-208) : même ffmpeg, même Vulkan.
        from . import dovi
        cmd = [dovi.ffmpeg_dv(), "-init_hw_device", "vulkan"]
    else:
        cmd = [_ffmpeg_path]

    # hwaccel — absent pour :
    #   - SDR tone map (CPU obligatoire pour zscale)
    #   - profil 5 converti, super-résolution (libplacebo prend les images
    #     en mémoire)
    #   - DV preserve (copy)
    #   - HDR10 quality (libx265 CPU pour metadata propres)
    preserve_video = (vid.dv_action == DVAction.DV) or remux
    # Le mode HDR10 « quality » décide deux choses à la fois : l'encodeur
    # (libx265, plus bas) et l'absence de hwaccel. Un seul nom pour un seul
    # prédicat — l'expression était écrite deux fois, mot pour mot, et en
    # modifier une seule aurait passé `-hwaccel` à un encodage processeur, ou
    # l'aurait retiré à un NVENC.
    hdr10_quality = _hdr10_quality(vid, profile)
    use_hwaccel = (
        platform.hwaccel
        and vid.dv_action != DVAction.SDR
        and not p5
        and not agrandit
        and not preserve_video
        and not hdr10_quality
    )
    # Intel et NVIDIA : décodage, mise à l'échelle et encodage sur la carte,
    # quand le fichier s'y prête (`filtre_tout_puce`). Les images restent dans
    # sa mémoire : aucun filtre processeur ne peut alors s'intercaler.
    tout_puce = (None if hdr10_quality or not tout_puce_permis
                 else filtre_tout_puce(decision, platform))
    if tout_puce is not None:
        acces = "qsv" if platform.gpu == GPU.INTEL else "cuda"
        cmd += ["-hwaccel", acces, "-hwaccel_output_format", acces]
    elif use_hwaccel:
        cmd += ["-hwaccel", platform.hwaccel]

    # Après un mux préalable, l'entrée est l'intermédiaire, pas la source.
    # `info.path` reste la source : c'est d'elle que dépend le nom de sortie.
    entree = decision.encode_source or info.lecture
    # Un conteneur qui ne nomme pas le codec : ffmpeg prendrait le flux pour
    # de l'image brute (`scanner._codec_annexe_b`).
    decodeur = ["-c:v", info.decodeur] if info.decodeur else []
    cmd += [*lecture_tolerante(entree), *decodeur, "-i", str(entree)]

    # ── Entrées supplémentaires : pistes externes greffées ────────────────────
    # ffmpeg les absorbe dans la même passe que l'encodage : inutile de muxer
    # séparément quand le fichier est de toute façon réencodé.
    from .muxer import (TrackKind, ffmpeg_stream_index, premux_track_order,
                        types_par_defaut)
    from .sous_titres import encodage_texte

    ext_tracks = decision.external_tracks
    # Après un mux préalable, les pistes greffées ne sont plus des entrées à
    # part : elles sont déjà dans l'intermédiaire, à la suite de celles de la
    # source. Elles restent entièrement à mapper — les oublier rend un fichier
    # amputé de la piste que le mux venait d'y poser, sans un mot d'erreur et
    # avec un code de retour nul.
    premux_tracks = premux_track_order(decision.premuxed_tracks)
    stretched     = [t for t in ext_tracks if t.stretch]
    if stretched:
        # Le mux préalable est censé avoir absorbé ces pistes en amont : y
        # arriver ici signifie qu'il n'a pas eu lieu, faute de mkvmerge.
        # TRANSLATORS: -itsoffset is an ffmpeg option, keep it as is.
        raise ErreurAffichable(N_(
            "The track “{track}” needs a stretch factor, which ffmpeg cannot "
            "apply in one pass (-itsoffset only shifts by a constant offset). "
            "mkvmerge can: install it so that the track is added through it."),
            track=stretched[0].source_path.name)
    for ext in ext_tracks:
        if ext.delay_ms > 0:
            cmd += ["-itsoffset", f"{ext.delay_ms / 1000:.3f}"]
        elif ext.delay_ms < 0:
            # Un -itsoffset négatif rend négatifs les horodatages du donneur.
            # ffmpeg refuse de les écrire tels quels et décale TOUT le fichier
            # vers l'avant : la vidéo ne commence alors plus à zéro (mesuré :
            # start_time = 2.5 s pour un décalage de -2500 ms). Les lecteurs
            # de bureau normalisent, les décodeurs matériels de téléviseur pas
            # toujours — d'où des fichiers illisibles sur TV.
            # Sauter le début du donneur donne le même résultat sans jamais
            # produire d'horodatage négatif.
            cmd += ["-ss", f"{-ext.delay_ms / 1000:.3f}"]
        # ffmpeg lit un sous-titre texte en UTF-8 : un `.srt` en cp1252 perdait
        # toutes ses répliques accentuées, code de retour nul (CR-50).
        if ext.kind == TrackKind.SUBTITLE:
            jeu = encodage_texte(ext.source_path)
            if jeu and jeu != "UTF-8":
                cmd += ["-sub_charenc", jeu]
        cmd += ["-i", str(ext.source_path)]

    # Les pistes audio produites à part (voir `audio_prepass_needed`). Posée
    # en dernier : les index des donneurs ne bougent pas.
    if audio_source is not None:
        cmd += ["-i", str(audio_source)]

    # Un profil en `container = "mp4"` écarte les sous-titres image, que le
    # MP4 ne porte pas — jamais en silence : la décision les liste, et si ce
    # sont les seuls du fichier, c'est le conteneur qui cède, pas eux.
    ecartes = {st.index for st in decision.sous_titres_ecartes}
    sub_indices = decision.subtitle_indices
    premux_subs = [t for t in premux_tracks if t.kind != TrackKind.AUDIO]
    tout_garder = sub_indices is None and not ecartes
    sous_titres_source = bool(
        (info.subtitle_tracks if tout_garder else decision.subtitles_finales)
        or premux_subs)

    # Les sous-titres de la source passent par une entrée à eux dès que l'audio
    # vient d'une autre entrée que la vidéo. Lus avec la vidéo, ils rendent un
    # fichier dont l'audio s'interrompt : le muxeur écrit des centaines de
    # secondes de vidéo seule, puis l'audio en bloc (mesuré, ffmpeg 8.1 : audio
    # absente de 31,9 s à 122,6 s, et un retard jusqu'à 1 150 s). ffmpeg le
    # relit sans broncher, un lecteur de salon s'arrête quand l'audio manque.
    # `-max_interleave_delta 0` répare aussi, mais retient en mémoire tout ce
    # qui précède la réplique suivante — 2 168 s de film sur une piste
    # « forced ». Le prix ici est une seconde lecture de la source.
    audio_a_part = (audio_source is not None
                    or any(t.kind == TrackKind.AUDIO for t in ext_tracks))
    sub_input = 0
    if audio_a_part and sous_titres_source:
        sub_input = len(ext_tracks) + 1 + (audio_source is not None)
        cmd += [*lecture_tolerante(entree), "-i", str(entree)]

    porteur_input = None
    if sous_titres_porteur is not None:
        porteur_input = cmd.count("-i")
        cmd += ["-i", str(sous_titres_porteur)]

    refaits_input: dict[int, int] = {}
    for idx, chemin in (sous_titres_refaits or {}).items():
        refaits_input[idx] = cmd.count("-i")
        cmd += ["-i", str(chemin)]

    chapitres_input = None
    if chapitres is not None:
        chapitres_input = cmd.count("-i")
        cmd += ["-f", "ffmetadata", "-i", str(chapitres)]

    # ── Filtre vidéo ──────────────────────────────────────────────────────────
    if tout_puce is not None:
        cmd += ["-vf", tout_puce]
    elif agrandit:
        cmd += ["-vf", filtre_super_resolution(decision)]
    elif p5:
        cmd += ["-vf", filtre_p5(decision)]
    elif not preserve_video:
        # `scale` rattrape l'arrondi de la hauteur par un SAR : 3832x1600 donne
        # 1920x802 en 192079:192000. Jellyfin y voit une vidéo anamorphique et
        # la transcode. `setsar=1` rend des pixels carrés (écart < 0,05 %).
        # Une source qui tient dans la cible n'est pas agrandie (1918x802 sortait
        # en 1920x802) ; une dimension impaire, que le 4:2:0 refuse, perd un pixel.
        filtres = []
        # Avant la mise à l'échelle : réduire des trames mêlées les mélange.
        if decision.desentrelace:
            filtres.append(decision.filtre_entrelacement)
        # Une source anamorphique (DVD 720×480 en 32:27, TNT SD, HDV) tenait
        # dans la cible et gardait son SAR : Jellyfin la transcodait. Elle
        # passe d'abord en pixels carrés, en largeur — rien n'est perdu en
        # hauteur (CR-14).
        largeur = info.largeur_affichee
        # Un SAR que le flux ne déclare pas (IE-173) : posé d'abord, sans quoi
        # `iw*sar` vaut 0.
        if info.sar_impose:
            filtres.append("setsar=" + info.sar_impose.replace(":", "/"))
        if info.pixels_non_carres:
            filtres.append("scale=trunc(iw*sar/2)*2:trunc(ih/2)*2,setsar=1")
        if largeur > vid.target_width or info.height > vid.target_height:
            filtres.append(
                f"scale={vid.target_width}:{vid.target_height}"
                ":force_original_aspect_ratio=decrease"
                ":force_divisible_by=2"
                ",setsar=1"
            )
        elif not info.pixels_non_carres and (info.width % 2 or info.height % 2):
            filtres.append("scale=trunc(iw/2)*2:trunc(ih/2)*2,setsar=1")
        if vid.dv_action == DVAction.SDR:
            filtres.append(filtre_tonemap_sdr(decision))
            filtres.append(RETRAIT_HDR_STATIQUE)
        if filtres:
            cmd += ["-vf", ",".join(filtres)]

    # ── Encodeur vidéo ────────────────────────────────────────────────────────
    # DV : copy flux vidéo DV intégralement (preserve_video)
    # HDR10 compat : re-encode NVENC standard (supprime RPU, pas de metadata HDR10 fines)
    # HDR10 quality : libx265 CPU + master-display + max-cll → compatibilité TV LG
    # SDR : re-encode + tone-mapping vers SDR (CPU intensif)
    if preserve_video:
        cmd += ["-c:v", "copy"]
        # Un flux recopié garde ses pixels : le SAR imposé (IE-173) va dans
        # le conteneur (MKV et MP4, mesuré : 720×480 → SAR 8:9, DAR 4:3).
        if info.sar_impose:
            num, den = (int(x) for x in info.sar_impose.split(":"))
            cmd += ["-aspect", f"{info.width * num}:{info.height * den}"]
    elif hdr10_quality:
        # Mode CPU/libx265 avec métadonnées HDR10 statiques injectées
        bufsize_k = max(vid.target_bitrate * 2 // 1000, 1)
        preset    = profile.get("preset_encoder", "medium")
        from . import dovi
        x265_params = dovi.make_x265_hdr_params(
            master_display=info.hdr10_master_display,
            max_cll=info.hdr10_max_cll,
        )
        cmd += [
            "-c:v",         ENCODEUR_HDR10_QUALITY,
            "-pix_fmt",     "yuv420p10le",
            "-b:v",         str(vid.target_bitrate),
            "-maxrate",     str(vid.target_bitrate),
            "-bufsize",     f"{bufsize_k}k",
            "-preset",      preset,
            "-profile:v",   "main10",
            "-x265-params", dovi.x265_params_string(x265_params),
        ]
    else:
        is_av1 = (vid.action == VideoAction.ENCODE_AV1)
        encoder, pix_fmt, prof_str = _encodeur_et_format(info, vid, platform)

        # La règle de débit dépend de l'encodeur effectif (`regle_debit`).
        # Tout sur la carte : le format est celui que rend son filtre ; un
        # `-pix_fmt` forcerait une conversion processeur impossible.
        preset = profile.get("preset_encoder", "medium")
        cmd += ["-c:v", encoder,
                *(["-pix_fmt", pix_fmt] if tout_puce is None else []),
                *regle_debit(encoder, vid.target_bitrate),
                *option_preset(encoder, preset)]
        # Pixels carrés : le `setsar=1` du chemin processeur, en sortie.
        if tout_puce is not None and "w=" in tout_puce:
            l, h = dimensions_reduites(info.width, info.height,
                                       vid.target_width, vid.target_height)
            cmd += ["-aspect", f"{l}:{h}"]
        # `av1_nvenc` n'expose aucune option `profile` : lui en passer une fait
        # échouer la commande avant même que la carte soit interrogée —
        # « Unable to parse "profile" option value ». L'AV1 était donc cassé
        # sur toute machine, capable ou non.
        if not is_av1:
            cmd += ["-profile:v", prof_str]

    # ── Mapping ───────────────────────────────────────────────────────────────
    cmd += ["-map", "0:v:0"]
    if encodeur_de(cmd) != "copy":
        cmd += cadence_imposee(decision)
        cmd += effacer_statistiques("v:0")

    included_audio = sorties_audio(decision.audio)
    audio_input =len(ext_tracks) + 1 if audio_source is not None else 0
    for n, ad in enumerate(included_audio):
        # L'entrée dédiée ne contient QUE les pistes retenues, dans l'ordre :
        # on la parcourt par rang, pas par index de source.
        cmd += ["-map", f"{audio_input}:a:{n if audio_source is not None else ad.track.index}"]

    # L'intermédiaire porte la source entière — mkvmerge n'en écarte aucune
    # piste — puis les greffées : leur index part donc du nombre de pistes
    # audio de la source, quelles que soient celles que la décision garde.
    premux_audio = [t for t in premux_tracks if t.kind == TrackKind.AUDIO]
    for j in range(len(premux_audio)):
        cmd += ["-map", f"0:a:{len(info.audio_tracks) + j}"]

    # Les ASS que le profil garde après leur SRT (IE-210 ; Series et Series 4K, IE-214) : le
    # SRT prend la place de la piste, l'ASS d'origine le suit.
    from .ass import est_ass
    ass_doubles = ({st.index for st in info.subtitle_tracks
                    if st.index in refaits_input and est_ass(st.codec)}
                   if decision.profile.get("ass_keep_original", False)
                   and porteur_input is None else set())
    if porteur_input is not None:
        # Le porteur tient toutes les pistes de la source que la sortie garde,
        # puis les greffées — directes ou passées par un mux préalable — dans
        # l'ordre de `sous_titres.greffes_a_porter` (CR-34).
        from .sous_titres import pistes_a_porter
        n_src_subs = len(pistes_a_porter(decision))
        n_greffes  = len(premux_subs) + sum(
            t.kind != TrackKind.AUDIO for t in ext_tracks)
        for j in range(n_src_subs + n_greffes):
            cmd += ["-map", f"{porteur_input}:s:{j}"]
        subs_sortie = pistes_a_porter(decision)
    elif tout_garder and not refaits_input:
        # `0:s?` prend tout l'intermédiaire, greffées comprises : les mapper
        # une seconde fois les livrerait en double.
        cmd += ["-map", f"{sub_input}:s?"]
        n_src_subs = len(info.subtitle_tracks)
        subs_sortie = list(info.subtitle_tracks)
    else:
        subs_sortie = (list(info.subtitle_tracks) if tout_garder
                       else decision.subtitles_finales)
        gardes = [st.index for st in subs_sortie]
        for si in gardes:
            cmd += ["-map", (f"{refaits_input[si]}:s:0" if si in refaits_input
                             else f"{sub_input}:s:{si}")]
            if si in ass_doubles:
                cmd += ["-map", f"{sub_input}:s:{si}"]
        n_src_subs = len(gardes) + len(ass_doubles)
        for j in range(len(premux_subs)):
            cmd += ["-map", f"{sub_input}:s:{len(info.subtitle_tracks) + j}"]

    # Pistes externes. Le donneur entre en entier : mapper son flux `:0`
    # supposait qu'il n'en porte qu'un — vrai d'un .srt nu, faux d'un
    # conteneur. Un donneur à six pistes de sous-titres rendait toujours la
    # première, quelle que soit celle choisie, pendant que la langue et le
    # titre venaient de la bonne. La piste apparaissait donc au lecteur,
    # correctement nommée, et n'affichait rien — la première d'un rip est en
    # général la piste « forced », vingt-trois répliques sur un épisode.
    for n, ext in enumerate(ext_tracks, start=1):
        if ext.kind != TrackKind.AUDIO and porteur_input is not None:
            continue                      # déjà mappé depuis le porteur
        stream = "a" if ext.kind == TrackKind.AUDIO else "s"
        idx    = ffmpeg_stream_index(ext.source_path, ext.source_tid, ext.kind)
        cmd += ["-map", f"{n}:{stream}:{idx}"]

    # ── Encodage audio ────────────────────────────────────────────────────────
    if audio_source is not None:
        # Tout a été fait dans la passe précédente — et une piste recopiée
        # traverse ce que le transcodage ne traversait pas.
        for n in range(len(included_audio)):
            cmd += [f"-c:a:{n}", "copy"]
    else:
        cmd += audio_args(included_audio)

    # ── Langues lues hors du flux ─────────────────────────────────────────────
    # Celles d'un Blu-ray viennent du `.clpi` (IE-119) : ffmpeg ne les voit pas
    # dans le `.m2ts`, la sortie n'en aurait aucune sans ces lignes.
    for n, ad in enumerate(included_audio):
        if ad.track.langue_completee:
            cmd += [f"-metadata:s:a:{n}", f"language={ad.track.language}"]
    # Les pistes de sous-titres de la source en sortie, dans l'ordre : (piste,
    # sortie d'un `.srt` refait ?, ASS gardé derrière son SRT ?).
    pistes_out = []
    for st in subs_sortie:
        pistes_out.append((st, st.index in refaits_input, False))
        if st.index in ass_doubles:
            pistes_out.append((st, False, True))
    for n, (st, _refait, _double) in enumerate(pistes_out):
        if st.langue_completee:
            cmd += [f"-metadata:s:s:{n}", f"language={st.language}"]
        if st.nom_sortie:
            cmd += [f"-metadata:s:s:{n}", f"title={st.nom_sortie}"]
    # Une piste remplacée par un `.srt` refait (WebVTT brut, PGS passé à
    # l'OCR) vient d'une entrée nue : sans ces lignes, elle perdait la langue
    # et les drapeaux de la piste de la source. Un ASS gardé derrière
    # son SRT cède à celui-ci le drapeau « défaut ».
    for n, (st, refait, double) in enumerate(pistes_out):
        if double:
            cmd += [f"-disposition:s:{n}", "forced" if st.forced else "0"]
            continue
        if not refait or porteur_input is not None:
            continue
        if st.language and not st.langue_completee:
            cmd += [f"-metadata:s:s:{n}", f"language={st.language}"]
        drapeaux = [d for d, oui in (("default", st.default),
                                     ("forced", st.forced)) if oui]
        cmd += [f"-disposition:s:{n}", "+".join(drapeaux) or "0"]
    if chapitres_input is not None:
        cmd += ["-map_chapters", str(chapitres_input)]

    # ── Pistes externes : copie, langue, nom, drapeaux ────────────────────────
    # Qu'elles soient entrées par mkvmerge ou par ffmpeg, les pistes greffées
    # se recopient, se nomment et se marquent pareil — et les deux listes
    # s'excluent : le mux préalable vide `external_tracks`.
    ext_audio = [t for t in ext_tracks if t.kind == TrackKind.AUDIO] + premux_audio
    ext_subs  = [t for t in ext_tracks if t.kind != TrackKind.AUDIO] + premux_subs

    # Une piste externe marquée « défaut » retire le drapeau des pistes source
    # de son type — sous-titres compris (CR-23) : deux pistes par défaut, et le
    # lecteur prend la première. Même règle que le mux (`types_par_defaut`).
    defaut = types_par_defaut(ext_audio + ext_subs)
    if TrackKind.AUDIO in defaut:
        for out_i in range(len(included_audio)):
            cmd += [f"-disposition:a:{out_i}", "0"]
    else:
        cmd += drapeaux_secours(decision.audio)
    if TrackKind.SUBTITLE in defaut:
        for out_i in range(n_src_subs):
            cmd += [f"-disposition:s:{out_i}", "0"]

    # Une piste greffée suit la règle audio du profil, comme celles de la
    # source : un DTS ou un Opus recopié faisait transcoder Jellyfin (IE-125).
    from .decision import audio_greffee
    for j, ext in enumerate(ext_audio):
        out_i = len(included_audio) + j
        ad = audio_greffee(ext, profile)
        cmd += audio_args([ad], debut=out_i)
        cmd += [f"-metadata:s:a:{out_i}", f"language={ext.language}"]
        flags = [f for f, on in (("default", ext.is_default),
                                 ("forced", ext.is_forced)) if on]
        cmd += [f"-disposition:a:{out_i}", "+".join(flags) if flags else "0"]

    for j, ext in enumerate(ext_subs):
        out_i = n_src_subs + j
        cmd += [f"-metadata:s:s:{out_i}", f"language={ext.language}"]
        nom = ext.track_name or nom_sous_titre(ext.language, ext.is_forced)
        if nom:
            cmd += [f"-metadata:s:s:{out_i}", f"title={nom}"]
        flags = [f for f, on in (("default", ext.is_default),
                                 ("forced", ext.is_forced)) if on]
        cmd += [f"-disposition:s:{out_i}", "+".join(flags) if flags else "0"]

    # ── Sous-titres ───────────────────────────────────────────────────────────
    container = decision.output_container
    has_subs  = (sub_indices is None or len(sub_indices) > 0) or bool(ext_subs)
    if has_subs:
        # Le conteneur découle déjà des pistes conservées : s'il sort en MP4,
        # c'est qu'aucun sous-titre image n'est gardé, donc mov_text convient.
        cmd += ["-c:s", "copy" if container == ".mkv" else "mov_text"]
        if container == ".mkv":
            # Le Matroska ne porte pas le `mov_text` d'un MP4 : recopié, ffmpeg
            # refusait d'écrire la sortie (« Subtitle codec mov_text is not
            # supported », mesuré en 6.1.1 et 8.1.2). Ces pistes-là passent en
            # SubRip, une par une (CR-117). mkvmerge, lui, convertit seul.
            for n in ([n for n, (st, refait, _d) in enumerate(pistes_out)
                       if not refait and _est_mov_text(st.codec)]
                      + [n_src_subs + j for j, ext in enumerate(ext_subs)
                         if _est_mov_text(ext.codec)]):
                cmd += [f"-c:s:{n}", "srt"]

    # Les polices jointes d'un ASS : sans elles, panneaux et karaokés
    # s'affichent dans une police de repli (CR-20). Le MP4 n'en porte pas.
    # Quand plus aucun ASS ne sort — tous passés en SRT (IE-204) — elles
    # partent ; les autres pièces jointes restent.
    if container == ".mkv":
        from .ass import MIME_POLICES
        cmd += ["-map", "0:t?"]
        convertis = [est_ass(st.codec) for st, refait, _d in pistes_out if refait]
        restants = ([est_ass(st.codec) for st, refait, _d in pistes_out if not refait]
                    + [est_ass(ext.codec) for ext in ext_subs])
        if any(convertis) and not any(restants):
            for mime in MIME_POLICES:
                cmd += ["-map", f"-0:t:m:mimetype:{mime}"]
        cmd += ["-c:t", "copy"]

    # faststart est un réglage MP4 ; ffmpeg l'ignore en avertissant sur MKV
    if container == ".mp4":
        cmd += ["-movflags", "+faststart"]
        if _sortie_hevc(cmd, info.codec):
            cmd += ["-tag:v", "hvc1"]
            # Un flux recopié dont les VPS/SPS/PPS ne sont que dans le flux :
            # ffmpeg écrivait une `hvcC` vide sous `hvc1`, code de retour nul,
            # fichier illisible partout (IE-205). Passé en Annex B, le flux
            # lui fait reconstruire une `hvcC` complète depuis ces paramètres.
            if encodeur_de(cmd) == "copy" and info.parametres_hors_entete:
                cmd += ["-bsf:v", "hevc_mp4toannexb"]
        # Sans `-strict unofficial`, ffmpeg n'écrit pas la boîte `dvcC` en MP4 :
        # le RPU reste dans le flux, mais le G3 ne voit plus de Dolby Vision
        # (IE-109, mesuré sur ffmpeg 8.1.2).
        if (preserve_video and info.dv_profile is not None
                and encodeur_de(cmd) == "copy"):
            cmd += ["-strict", "unofficial"]
    # Le titre global de la source décrit la source (« … 2160p DOLBY VISION
    # … x265-QTZ ») : recopié, il mentait sur la sortie. Vide, le lecteur
    # affiche le nom du fichier (IE-198). Les titres de piste restent.
    cmd += ["-metadata", "title="]
    cmd += ["-y", str(sortie or decision.output_path)]

    return cmd


# ─── Processus d'encodage ─────────────────────────────────────────────────────

class EncoderProcess:
    """Wraps un processus ffmpeg actif."""

    def __init__(self, cmd: list[str], duration: float = 0.0):
        self.cmd      = cmd
        self.duration = duration
        self._proc:   Optional[subprocess.Popen] = None
        self._paused  = False
        # Les dernières lignes de stderr : la cause d'un échec précède le
        # constat de quelques lignes (`diagnostiquer`, CR-62).
        self.journal: list[str] = []
        # Les positions illisibles de la source : hors du journal, qui ne garde
        # que la fin (`source_abimee`).
        self.trous: list[int] = []
        # Ce qu'il faut pour suivre la finalisation d'un MP4 (`finalisation`).
        self._t_ligne = time.monotonic()
        self._base: Optional[int] = None
        self._echantillons: list[tuple[float, int]] = []

    def start(self) -> None:
        self._proc = subprocess.Popen(
            self.cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        # Voir scanner._ffprobe_json : lire dans l'encodage local
        # tue le thread de lecture dès qu'un nom de fichier en sort.
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )

    def iter_lines(self) -> Iterator[str]:
        """Itère sur les lignes stderr ffmpeg (bloquant)."""
        if self._proc is None or self._proc.stderr is None:
            return
        for line in self._proc.stderr:
            yield line.rstrip()

    def iter_progress(self) -> Iterator[tuple[str, Optional[ProgressInfo]]]:
        """Itère en retournant (ligne_brute, ProgressInfo|None)."""
        for line in self.iter_lines():
            if line:
                self.journal.append(line)
                del self.journal[:-40]
                trou = _RE_TROU.search(line)
                if trou:
                    self.trous.append(int(trou[1]))
            progress = parse_progress(line, self.duration)
            self._t_ligne = time.monotonic()
            # Seule la finalisation d'un MP4 s'en sert : ailleurs, un appel
            # système par ligne pour rien (CR-145).
            if "+faststart" in self.cmd:
                self._base = self.octets_ecrits()
            self._echantillons = []
            yield line, progress

    def octets_ecrits(self) -> Optional[int]:
        if self._proc is None or self._proc.poll() is not None:
            return None
        return octets_ecrits(self._proc.pid)

    def finalisation(self) -> Optional[tuple[int, int, float]]:
        """(réécrits, à réécrire, octets/s) pendant la finalisation d'un MP4,
        None hors d'elle. À appeler régulièrement : le débit se calcule entre
        deux appels.

        Le fichier pèse ce que ffmpeg avait écrit à sa dernière ligne ; la
        finalisation en réécrit autant."""
        if "+faststart" not in self.cmd or not self._base:
            return None
        maintenant = time.monotonic()
        if maintenant - self._t_ligne < SILENCE_FINALISATION:
            return None
        ecrits = self.octets_ecrits()
        if ecrits is None or ecrits - self._base < MARGE_FINALISATION:
            return None
        fait = ecrits - self._base
        self._echantillons.append((maintenant, fait))
        while maintenant - self._echantillons[0][0] > FENETRE_DEBIT:
            del self._echantillons[0]
        t0, f0 = self._echantillons[0]
        debit = (fait - f0) / (maintenant - t0) if maintenant > t0 else 0.0
        return min(fait, self._base), self._base, debit

    def pause(self) -> bool:
        """Suspend ffmpeg. Rend l'état obtenu : True s'il est en pause."""
        if self._proc and not self._paused:
            if _suspend_process(self._proc.pid):
                self._paused = True
        return self._paused

    def resume(self) -> bool:
        """Relance ffmpeg. Rend l'état obtenu : True s'il est encore en pause."""
        if self._proc and self._paused:
            if _resume_process(self._proc.pid):
                self._paused = False
        return self._paused

    def terminate(self) -> None:
        if self._proc:
            self._proc.terminate()

    @property
    def returncode(self) -> Optional[int]:
        return self._proc.poll() if self._proc else None

    def wait(self) -> int:
        if self._proc is None:
            return -1
        code = self._proc.wait()
        # Lu jusqu'au bout, le tube restait ouvert jusqu'au ramasse-miettes :
        # un descripteur par fichier encodé (IE-196).
        if self._proc.stderr is not None:
            self._proc.stderr.close()
        return code

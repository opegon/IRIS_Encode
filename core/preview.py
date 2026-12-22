"""
core/preview.py — Contrôle d'un recalage à l'œil, dans mpv.

La corrélation donne un chiffre ; elle ne dit pas si le résultat *sonne*
juste. mpv ouvre le film avec la piste externe déjà greffée et le décalage
courant appliqué, positionné sur un passage dialogué.

L'utilisateur ajuste ensuite avec les touches de mpv, qui affiche la valeur
en OSD, puis la reporte dans l'écran de recalage :

    audio        Ctrl++  /  Ctrl+-     pas de 100 ms
    sous-titres  z  /  Z               pas de 100 ms
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Optional

from .i18n import N_, ErreurAffichable, _
from .iso import FichierIso
from .muxer import ExternalTrack, TrackKind

# Position d'ouverture quand rien de mieux n'est connu : le début d'un film
# est souvent un générique muet, inutilisable pour juger d'un décalage.
DEFAULT_START_RATIO = 0.25

_mpv_path: Optional[str] = None


def set_mpv_path(path: Optional[str]) -> None:
    """Précise l'exécutable mpv, ou None s'il est absent."""
    global _mpv_path
    _mpv_path = path


def available() -> bool:
    return _mpv_path is not None


def _start_seconds(track: ExternalTrack, duration: float,
                   first_cue: Optional[float]) -> float:
    """Position d'ouverture : de préférence une réplique, sinon un quart."""
    if first_cue is not None and first_cue > 0:
        # Quelques secondes avant, pour entendre venir la réplique
        return max(0.0, first_cue - 3.0)
    return max(0.0, duration * DEFAULT_START_RATIO)


def build_command(
    video:      Path,
    track:      ExternalTrack,
    duration:   float = 0.0,
    n_internal_audio: int = 0,
    donor_audio_index: int = 0,
    first_cue:  Optional[float] = None,
    sub_file:   Optional[Path] = None,
) -> list[str]:
    """
    Commande mpv ouvrant `video` avec `track` greffée et son décalage appliqué.

    `sub_file` : la piste de sous-titres choisie, extraite de son donneur. Un
    conteneur passé à `--sub-file` charge toutes ses pistes et mpv affiche la
    première, pas celle qu'on recale (CR-52).

    Lève ErreurAffichable si mpv n'est pas disponible.
    """
    if _mpv_path is None:
        raise ErreurAffichable(N_("mpv is not installed."))

    delay_s = track.delay_ms / 1000.0
    cmd = [
        _mpv_path,
        "--osd-level=1",
        f"--start={_start_seconds(track, duration, first_cue):.0f}",
    ]

    if track.kind == TrackKind.SUBTITLE:
        cmd += [
            f"--sub-file={sub_file or track.source_path}",
            f"--sub-delay={delay_s:.3f}",
            "--sub-visibility=yes",
        ]
    else:
        # Les pistes d'un --audio-file se numérotent après les pistes internes
        cmd += [
            f"--audio-file={track.source_path}",
            f"--aid={n_internal_audio + donor_audio_index + 1}",
            f"--audio-delay={delay_s:.3f}",
        ]

    cmd.append(str(video))
    return cmd


def launch(cmd: list[str]) -> subprocess.Popen:
    """
    Ouvre mpv sans bloquer la TUI.

    mpv vit sa vie dans sa propre fenêtre : on ne l'attend pas, et on ne lit
    pas ses flux — la TUI garde la main pendant le visionnage.
    """
    return subprocess.Popen(
        cmd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def adresse(source: "Path | FichierIso") -> str:
    """La source telle que mpv l'ouvre : un fichier dans une image ISO est une
    adresse ffmpeg, que mpv prendrait sinon pour un nom de fichier (IE-224)."""
    return f"lavf://{source}" if isinstance(source, FichierIso) else str(source)


def open_file(path: Path, osd: Optional[str] = None) -> subprocess.Popen:
    """Ouvre un fichier déjà prêt (extrait de contrôle) dans mpv.

    `osd` : un texte affiché en permanence en haut de l'image (`--osd-msg1`),
    pour étiqueter les deux côtés d'un extrait de comparaison."""
    if _mpv_path is None:
        raise ErreurAffichable(N_("mpv is not installed."))
    cmd = [_mpv_path, "--osd-level=1"]
    if osd:
        cmd.append(f"--osd-msg1={osd}")
    return launch(cmd + [adresse(path)])


def keys_hint(track: ExternalTrack) -> str:
    """Touches mpv à utiliser pour ajuster ce type de piste."""
    if track.kind == TrackKind.SUBTITLE:
        # TRANSLATORS: z / Z are mpv's own keys, keep them.
        return _("in mpv: z / Z shift the subtitles by 100 ms steps")
    # TRANSLATORS: Ctrl++ / Ctrl+- are mpv's own keys, keep them.
    return _("in mpv: Ctrl++ / Ctrl+- shift the audio by 100 ms steps")

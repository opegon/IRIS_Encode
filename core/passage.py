"""
core/passage.py — Les sous-titres d'un passage de vidéo YouTube (IE-218).

yt-dlp coupe l'image et le son d'un passage, pas ses sous-titres : intégrés par
lui, ils gardent les temps de la vidéo entière, et le fichier en annonce la
durée (mesuré le 2026-12-19, yt-dlp 2026.10.26). Il les pose donc à côté du
MKV, en SRT ; ils sont coupés, recalés, puis ajoutés ici sans réencodage.

Le recalage se lit dans le fichier : l'image part de l'image clé qui précède le
début demandé, le son du début lui-même. L'avance de l'image est l'écart entre
leurs premiers paquets.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .i18n import N_, ErreurAffichable
from .muxer import guess_language
from .sous_titres import couper_srt
from .youtube import Passage, SousTitre

_DELAI_S = 300


def _lancer(cmd: list[str]) -> str:
    """La sortie de ffmpeg ou ffprobe. Lève `ErreurAffichable`."""
    try:
        res = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True,
                             encoding="utf-8", errors="replace", timeout=_DELAI_S)
    except (OSError, subprocess.TimeoutExpired) as err:
        raise ErreurAffichable(N_("Subtitles not added: {error}"), error=err)
    if res.returncode != 0:
        lignes = res.stderr.strip().splitlines() or [str(res.returncode)]
        raise ErreurAffichable(N_("Subtitles not added: {error}"), error=lignes[-1])
    return res.stdout


def ecart_image_son(fichier: Path, ffprobe: str) -> float:
    """Le temps d'image avant le premier son, en secondes."""
    def premier(flux: str) -> float:
        sortie = _lancer([ffprobe, "-v", "error", "-select_streams", flux,
                          "-show_entries", "packet=pts_time", "-of", "csv=p=0",
                          "-read_intervals", "%+#1", str(fichier)])
        try:
            return float(sortie.split()[0].strip(","))
        except (IndexError, ValueError):
            return 0.0
    return max(0.0, premier("a:0") - premier("v:0"))


def integrer_sous_titres(fichier: Path, choisis: list[SousTitre],
                         passage: Passage, ffmpeg: str, ffprobe: str) -> None:
    """Ajoute à `fichier` les sous-titres que yt-dlp a posés à côté de lui.

    Une piste muette sur le passage n'est pas ajoutée. Lève `ErreurAffichable`
    sur un échec : `fichier` reste alors tel quel. Les SRT sont retirés dans
    tous les cas.
    """
    if not choisis:
        return
    # Une clé, un SRT : déposé et automatique de même clé ne font qu'une piste,
    # la première (la déposée).
    choisis = list({st.cle: st for st in reversed(choisis)}.values())[::-1]
    poses = [fichier.with_name(f"{fichier.stem}.{st.cle}.srt") for st in choisis]
    tmp = fichier.with_name(f"{fichier.stem}.tmp.mkv")
    try:
        ecart = ecart_image_son(fichier, ffprobe)
        cmd = [ffmpeg, "-v", "error", "-nostdin", "-y", "-i", str(fichier)]
        etiquettes: list[str] = []
        nb = 0
        for st, srt in zip(choisis, poses):
            texte = couper_srt(srt.read_text(encoding="utf-8", errors="replace"),
                               passage.debut, passage.fin, ecart)
            if not texte:
                continue
            srt.write_text(texte, encoding="utf-8")
            cmd += ["-i", str(srt)]
            langue = guess_language(Path(f"x.{st.langue}.srt")) or st.langue
            etiquettes += [f"-metadata:s:s:{nb}", f"language={langue}",
                           f"-metadata:s:s:{nb}", f"title={st.nom}"]
            nb += 1
        if nb == 0:
            return
        for rang in range(nb + 1):
            cmd += ["-map", str(rang)]
        _lancer(cmd + ["-c", "copy", *etiquettes, str(tmp)])
        os.replace(tmp, fichier)
    except OSError as err:
        raise ErreurAffichable(N_("Subtitles not added: {error}"), error=err)
    finally:
        for chemin in (*poses, tmp):
            try:
                chemin.unlink(missing_ok=True)
            except OSError:
                pass

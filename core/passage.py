"""
core/passage.py — Le début et les sous-titres d'un passage de vidéo YouTube
(IE-218, IE-222).

Sans réencodage, l'image part de l'image clé qui précède le début demandé, et le
son du début lui-même : jusqu'à 5 s d'image muette (mesuré le 2026-12-20). Une
seconde téléchargée d'abord situe cette image clé ; demandé à partir d'elle, le
passage a son et image ensemble.

yt-dlp coupe l'image et le son d'un passage, pas ses sous-titres : intégrés par
lui, ils gardent les temps de la vidéo entière, et le fichier en annonce la
durée (mesuré le 2026-12-19, yt-dlp 2026.10.26). Il les pose donc à côté du
MKV, en SRT ; ils sont coupés, recalés, puis ajoutés ici sans réencodage.

Le recalage se lit dans le fichier : l'avance de l'image est l'écart entre le
premier paquet du son et celui de l'image.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .i18n import N_, ErreurAffichable, texte_erreur
from .muxer import guess_language
from .sous_titres import couper_srt
from .youtube import Passage, SousTitre

_DELAI_S = 300

# Ce qu'on télécharge pour situer l'image clé.
SONDE_S = 1.0
# L'écart se mesure à un paquet audio près (23 ms en AAC à 44,1 kHz). Demandée un
# rien trop tôt, la coupe reculerait à l'image clé d'avant.
_MARGE_S = 0.05


def _lancer(cmd: list[str]) -> str:
    """La sortie de ffmpeg ou ffprobe. Lève `ErreurAffichable`."""
    try:
        res = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True,
                             encoding="utf-8", errors="replace", timeout=_DELAI_S)
    except (OSError, subprocess.TimeoutExpired) as err:
        raise ErreurAffichable.brute(str(err))
    if res.returncode != 0:
        lignes = res.stderr.strip().splitlines() or [str(res.returncode)]
        raise ErreurAffichable.brute(lignes[-1])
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


def caler_sur_l_image(passage: Passage, sonde: Path, ffprobe: str) -> Passage:
    """Le passage, à partir de l'image clé qui précède son début. `sonde` en est
    le début, téléchargé tel quel. Lève `ErreurAffichable`."""
    debut = passage.debut - ecart_image_son(sonde, ffprobe) + _MARGE_S
    return Passage(round(min(passage.debut, debut), 3), passage.fin)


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
    except (OSError, ErreurAffichable) as err:
        raise ErreurAffichable(N_("Subtitles not added: {error}"),
                               error=texte_erreur(err))
    finally:
        for chemin in (*poses, tmp):
            try:
                chemin.unlink(missing_ok=True)
            except OSError:
                pass

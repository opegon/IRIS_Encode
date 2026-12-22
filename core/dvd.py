"""
core/dvd.py — Les titres d'un dossier DVD (`VIDEO_TS`), lus dans ses IFO.

Un DVD ne se travaille pas VOB par VOB : `VTS_xx_1.VOB`, `VTS_xx_2.VOB`… ne
sont que des tranches de 1 Go d'un même jeu de titres, et recoller les VOB
échoue sur le multi-angle comme sur un VTS à plusieurs titres. Ce sont les
IFO qui disent les titres (IE-121, pratique de HandBrake et MakeMKV) :

- `VIDEO_TS.IFO`, table TT_SRPT : chaque titre, son jeu (VTS), son rang dans
  ce jeu, son nombre de chapitres ;
- `VTS_xx_0.IFO` : le PGC de chaque titre, et sa durée.

Ils sont lus ici, sans outil, comme les playlists d'un Blu-ray
(`core/bluray.py`), dont ce module reprend le modèle de titre et les règles :
durée minimale, doublons réduits, le plus long principal.

**Lecture et extraction** : par le démultiplexeur `dvdvideo` de ffmpeg (7+),
qui ne se trouve que dans un build avec libdvdnav — le BtbN GPL, pas le gyan
« essentials » qui encode. L'outil DVD est donc à part (`outils()`) : celui de
`bin\\dvd\\` s'il est installé, sinon le ffmpeg principal s'il sait lire un DVD.
Il ne fait qu'analyser un titre et l'extraire, sans perte, en Matroska ;
l'encodage reste au ffmpeg principal.

**Un DVD dans un `.iso`** (IE-224) se lit pareil, sans montage : `_fichiers`
rend ses IFO et ses VOB dans l'image (`core/iso.py`), et `dvdvideo` ouvre
l'image elle-même.

**Chiffrement** : un DVD protégé par CSS ne se lit pas sans libdvdcss, que ces
builds n'ont pas. Il se reconnaît aux paquets brouillés de ses VOB et est
refusé, pas lu.
"""
from __future__ import annotations

import logging
import re
import struct
import subprocess
from pathlib import Path
from typing import Optional

from .bluray import TitreDisque, memoriser, nom_disque
from .iso import FichierIso, est_iso, lire_dossier

_log = logging.getLogger("iris_encode.dvd")

_SECTEUR = 2048
SUFFIXE = ".dvd"


# ─── L'outil ──────────────────────────────────────────────────────────────────

_ffmpeg:  Optional[str] = None
_ffprobe: Optional[str] = None


def lit_les_dvd(ffmpeg: str) -> bool:
    """Ce ffmpeg a-t-il le démultiplexeur `dvdvideo` ?"""
    try:
        r = subprocess.run([ffmpeg, "-hide_banner", "-demuxers"],
                           stdin=subprocess.DEVNULL, capture_output=True,
                           timeout=10, encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return False
    return re.search(r"^\s*D\S*\s+dvdvideo\b", r.stdout, re.M) is not None


def chercher_outils(bin_dir: Path, ffmpeg_principal: Optional[str],
                    ffprobe_principal: Optional[str]) -> tuple[Optional[str], Optional[str]]:
    """(ffmpeg, ffprobe) qui lisent les DVD, ou (None, None).

    `bin\\dvd\\` d'abord : c'est là que le preflight pose le BtbN. À défaut, le
    ffmpeg principal, s'il sait lire un DVD — un BtbN dans le PATH, par exemple.
    """
    dossier = bin_dir / "dvd"
    for nom in ("ffmpeg.exe", "ffmpeg"):
        ffmpeg, ffprobe = dossier / nom, dossier / nom.replace("ffmpeg", "ffprobe")
        if ffmpeg.is_file() and ffprobe.is_file():
            return str(ffmpeg), str(ffprobe)
    if ffmpeg_principal and ffprobe_principal and lit_les_dvd(ffmpeg_principal):
        return ffmpeg_principal, ffprobe_principal
    return None, None


def set_outils(ffmpeg: Optional[str], ffprobe: Optional[str]) -> None:
    global _ffmpeg, _ffprobe
    _ffmpeg, _ffprobe = ffmpeg, ffprobe


def outils() -> tuple[Optional[str], Optional[str]]:
    return _ffmpeg, _ffprobe


# ─── Lecture des IFO ──────────────────────────────────────────────────────────

def _bcd(octet: int) -> int:
    return (octet >> 4) * 10 + (octet & 0x0F)


def _duree_pgc(data: bytes, pos: int) -> float:
    """Durée d'un PGC : heures, minutes, secondes en BCD, puis images (les deux
    bits de poids fort disent la cadence : 01 = 25, 11 = 29,97)."""
    h, m, s, f = data[pos:pos + 4]
    cadence = 25.0 if (f >> 6) == 1 else 30000 / 1001
    return _bcd(h) * 3600 + _bcd(m) * 60 + _bcd(s) + _bcd(f & 0x3F) / cadence


def _cellules(data: bytes, pgc: int) -> Optional[list[tuple[int, int]]]:
    """Les secteurs (premier, dernier) de chaque cellule d'un PGC, relatifs au
    début du contenu du VTS (`VTS_xx_1.VOB`). None si l'IFO ne les donne pas.

    Table C_PBKT, pointée en `0xE8` du PGC : 24 octets par cellule, premier
    secteur du premier VOBU en +8, dernier secteur du dernier VOBU en +20.
    """
    try:
        nb = data[pgc + 3]
        table = struct.unpack_from(">H", data, pgc + 0xE8)[0]
        if not nb or not table:
            return None
        cellules = []
        for i in range(nb):
            base = pgc + table + 24 * i
            premier, dernier = struct.unpack_from(">I", data, base + 8)[0], \
                struct.unpack_from(">I", data, base + 20)[0]
            if dernier < premier:
                return None
            cellules.append((premier, dernier))
        return cellules
    except (IndexError, struct.error):
        return None


def _reunir(plages: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Plages de secteurs triées, celles qui se touchent fondues."""
    reunies: list[tuple[int, int]] = []
    for a, b in sorted(plages):
        if reunies and a <= reunies[-1][1] + 1:
            reunies[-1] = (reunies[-1][0], max(reunies[-1][1], b))
        else:
            reunies.append((a, b))
    return reunies


def _lire_vts(ifo: Path | FichierIso) -> dict[int, tuple[tuple[int, ...], float,
                                            Optional[list[tuple[int, int]]]]]:
    """Pour chaque titre d'un VTS (rang dans le jeu) : ses PGC, sa durée, ses
    secteurs (plages réunies, None si l'IFO ne les donne pas)."""
    data = ifo.read_bytes()
    if data[:12] != b"DVDVIDEO-VTS":
        raise ValueError(f"not a VTS IFO: {ifo.name}")
    ptt, pgci = (s * _SECTEUR for s in struct.unpack_from(">II", data, 0xC8))

    nb_pgc = struct.unpack_from(">H", data, pgci)[0]
    durees, cellules = {}, {}
    for i in range(nb_pgc):
        decalage = struct.unpack_from(">I", data, pgci + 8 + 8 * i + 4)[0]
        durees[i + 1] = _duree_pgc(data, pgci + decalage + 4)
        cellules[i + 1] = _cellules(data, pgci + decalage)

    nb_titres, _r, fin = struct.unpack_from(">HHI", data, ptt)
    debuts = [struct.unpack_from(">I", data, ptt + 8 + 4 * i)[0] for i in range(nb_titres)]
    titres = {}
    for i, debut in enumerate(debuts):
        borne = debuts[i + 1] if i + 1 < nb_titres else fin + 1
        pgcs: list[int] = []
        for pos in range(ptt + debut, ptt + borne - 3, 4):
            pgc = struct.unpack_from(">H", data, pos)[0]
            if pgc not in pgcs:
                pgcs.append(pgc)
        plages = [cellules.get(p) for p in pgcs]
        secteurs = (None if any(c is None for c in plages)
                    else _reunir([c for cs in plages for c in cs]))
        titres[i + 1] = (tuple(pgcs), sum(durees.get(p, 0.0) for p in pgcs), secteurs)
    return titres


def _vobs_couverts(vobs: list[Path], secteurs: list[tuple[int, int]]) -> list[Path]:
    """Les VOB que ces secteurs touchent : le contenu d'un VTS est une suite
    de secteurs découpée en VOB de 1 Go au plus, dans l'ordre."""
    couverts, debut = [], 0
    for vob in vobs:
        try:
            fin = debut + vob.stat().st_size // _SECTEUR
        except OSError:
            return vobs
        if any(a < fin and b >= debut for a, b in secteurs):
            couverts.append(vob)
        debut = fin
    return couverts or vobs


def _couvre(grand: list[tuple[int, int]], petit: list[tuple[int, int]]) -> bool:
    """Chaque plage de `petit` tient-elle dans une plage de `grand` ?"""
    return all(any(a <= c and d <= b for a, b in grand) for c, d in petit)


def _vobs(fichiers: dict[str, Path], vts: int) -> list[Path]:
    """Les VOB du contenu d'un VTS (pas le `_0`, qui est son menu)."""
    vobs = []
    for n in range(1, 10):
        p = fichiers.get(f"VTS_{vts:02d}_{n}.VOB")
        if p is None or not p.is_file():
            break
        vobs.append(p)
    return vobs


def _video_ts(racine: Path) -> Path:
    return racine / "VIDEO_TS"


def _fichiers(racine: Path) -> dict[str, Path | FichierIso]:
    """Les fichiers de `VIDEO_TS`, par nom en majuscules : ceux du dossier, ou
    ceux de l'image ISO."""
    if est_iso(racine):
        return lire_dossier(racine, "VIDEO_TS")
    try:
        return {p.name.upper(): p for p in _video_ts(racine).iterdir()}
    except OSError:
        return {}


def est_disque(dossier: Path) -> bool:
    """Ce dossier, ou ce `.iso`, contient-il un DVD (`VIDEO_TS\\VIDEO_TS.IFO`) ?"""
    if est_iso(dossier):
        return "VIDEO_TS.IFO" in _fichiers(dossier)
    try:
        return (_video_ts(dossier) / "VIDEO_TS.IFO").is_file()
    except OSError:
        return False


def titres(racine: Path, duree_min: float = 0) -> list[TitreDisque]:
    """Les titres d'un DVD d'au moins `duree_min` s, relus seulement si
    `VIDEO_TS` ou l'image ISO a changé (`bluray.memoriser`, CR-02)."""
    date = racine if est_iso(racine) else _video_ts(racine)
    return [t for t in _titres(racine, date) if t.duree >= duree_min]


def _lire_titres(racine: Path) -> list[TitreDisque]:
    """Les titres d'un DVD, par numéro.

    Deux titres qui jouent les mêmes PGC d'un même VTS n'en font qu'un (le
    premier). Le principal — le plus long — est marqué avant le filtre.
    """
    video_ts, fichiers = _video_ts(racine), _fichiers(racine)
    try:
        vmg = fichiers["VIDEO_TS.IFO"].read_bytes()
        if vmg[:12] != b"DVDVIDEO-VMG":
            return []
        srpt = struct.unpack_from(">I", vmg, 0xC4)[0] * _SECTEUR
        nb = struct.unpack_from(">H", vmg, srpt)[0]
    except (OSError, KeyError, struct.error):
        return []

    jeux: dict[int, dict] = {}
    vus: set[tuple] = set()
    liste: list[TitreDisque] = []
    lus: dict[int, tuple] = {}         # numéro → (vts, PGC, secteurs)
    for i in range(nb):
        base = srpt + 8 + 12 * i
        try:
            chapitres = struct.unpack_from(">H", vmg, base + 2)[0]
            vts, rang = vmg[base + 6], vmg[base + 7]
            if vts not in jeux:
                jeux[vts] = _lire_vts(fichiers[f"VTS_{vts:02d}_0.IFO"])
            pgcs, duree, secteurs = jeux[vts][rang]
        except (OSError, ValueError, KeyError, IndexError, struct.error) as e:
            _log.debug("DVD title %d ignored: %s", i + 1, e)
            continue
        vobs = _vobs(fichiers, vts)
        if not vobs or (vts, pgcs) in vus:
            continue
        vus.add((vts, pgcs))
        lus[i + 1] = (vts, pgcs, secteurs)
        # Un VTS porte souvent plusieurs titres (les épisodes d'une série) :
        # ses cellules disent lesquels de ses VOB sont les siens, et combien
        # d'octets il pèse. Sans elles, tout le VTS, comme avant (CR-06).
        liste.append(TitreDisque(
            chemin=video_ts / f"TITLE_{i + 1:02d}{SUFFIXE}", racine=racine,
            clips=_vobs_couverts(vobs, secteurs) if secteurs else vobs,
            duree=duree, numero=i + 1, nb_chapitres=chapitres,
            octets=sum(b - a + 1 for a, b in secteurs) * _SECTEUR if secteurs else 0))
    if not liste:
        return []

    nom = nom_disque(racine, defaut="DVD")
    principal = max([t for t in liste if not _lire_tout(t, liste, lus)] or liste,
                    key=lambda t: t.duree)
    for t in liste:
        t.nom = nom
        t.principal = t is principal
    return liste


_titres = memoriser(_lire_titres)


def _lire_tout(t: TitreDisque, liste: list[TitreDisque], lus: dict) -> bool:
    """Ce titre enchaîne-t-il au moins deux autres titres de son VTS ?

    C'est le « Lire tout » d'un DVD de série : le plus long, il devenait le
    principal, et le mode récursif sortait le disque en un seul fichier au
    lieu de ses épisodes (question de la revue IE-114, tranchée le
    2026-10-09). Il reste listé et cochable. Deux formes : un titre aux PGC
    de plusieurs autres, ou un PGC dont les cellules couvrent les leurs.

    Seuls comptent les titres d'au moins un dixième de sa durée : un film
    dont chaque scène est aussi publiée en titre (« accès aux scènes ») les
    couvre tous, et reste le film. Un épisode fait le quart ou la moitié
    d'un « Lire tout », une scène quelques pour cent.
    """
    vts, pgcs, secteurs = lus[t.numero]
    couverts = 0
    for autre in liste:
        if autre is t or autre.duree < t.duree / 10:
            continue
        vts_a, pgcs_a, secteurs_a = lus[autre.numero]
        if vts_a != vts:
            continue
        if set(pgcs_a) < set(pgcs) or (
                secteurs and secteurs_a and secteurs_a != secteurs
                and _couvre(secteurs, secteurs_a)):
            couverts += 1
    return couverts >= 2


def titre(chemin: Path) -> TitreDisque:
    """Le titre que désigne un `TITLE_nn.dvd`. ValueError s'il n'existe pas."""
    for t in titres(chemin.parent.parent):
        if t.chemin == chemin:
            return t
    raise ValueError(f"unknown DVD title: {chemin}")


def principal(racine: Path) -> Optional[TitreDisque]:
    return next((t for t in titres(racine) if t.principal), None)


# ─── Chiffrement ──────────────────────────────────────────────────────────────

def vob_chiffre(vob: Path, paquets: int = 512) -> bool:
    """Le VOB est-il brouillé (CSS) ? Lu sur ses premiers paquets de 2 048
    octets : un paquet PES vidéo ou audio dont les bits de brouillage
    (`PES_scrambling_control`) ne sont pas nuls. Faux s'il ne se lit pas."""
    try:
        with vob.open("rb") as f:
            data = f.read(_SECTEUR * paquets)
    except OSError:
        return False
    for base in range(0, len(data) - _SECTEUR + 1, _SECTEUR):
        if data[base:base + 4] != b"\x00\x00\x01\xba":
            continue
        # En-tête de paquet MPEG-2 : 14 octets plus son bourrage.
        pes = base + 14 + (data[base + 13] & 0x07)
        if data[pes:pes + 3] != b"\x00\x00\x01":
            continue
        flux = data[pes + 3]
        if flux == 0xE0 or flux == 0xBD or 0xC0 <= flux <= 0xDF:
            if (data[pes + 6] >> 4) & 0x03:
                return True
    return False


def disque_chiffre(racine: Path) -> bool:
    """Le DVD est-il chiffré ? Lu sur le premier VOB du titre principal."""
    t = principal(racine)
    return t is not None and vob_chiffre(t.clips[0])


# ─── Pour l'analyse et l'extraction ───────────────────────────────────────────

def entree(t: TitreDisque) -> list[str]:
    """Les arguments ffmpeg / ffprobe qui ouvrent ce titre. Le dossier
    `VIDEO_TS`, pas la racine : à la racine d'un lecteur, libdvdread croit
    ouvrir un périphérique et échoue (mesuré). Une image ISO s'ouvre telle
    quelle."""
    source = t.racine if est_iso(t.racine) else _video_ts(t.racine)
    return ["-f", "dvdvideo", "-title", str(t.numero), "-i", str(source)]


def build_extraction_command(t: TitreDisque, sortie: Path,
                             audio: list = ()) -> list[str]:
    """Le titre recopié sans perte en Matroska : vidéo, audio, sous-titres
    (palette comprise), langues et chapitres lus dans l'IFO.

    Le LPCM d'un DVD (`pcm_dvd`) n'a pas d'étiquette Matroska : recopié, il
    faisait échouer l'extraction (« No wav codec tag found », CR-05), et tout
    le disque avec elle. `audio`, les pistes vues à l'analyse : chaque
    `pcm_dvd` devient un PCM ordinaire de même profondeur — 16 bits, ou 24
    pour 20 et 24 (arbitrage du 2026-10-09). Sans perte, sans calcul ; la
    décision audio le traite ensuite comme une autre piste.
    """
    # L'outil DVD, jamais un `ffmpeg` du PATH (sans `dvdvideo`, CR-08) :
    # `_extraire_dvd` refuse avant d'arriver ici quand il manque.
    if _ffmpeg is None:
        raise ValueError("the DVD tool (an ffmpeg with libdvdnav) is missing")
    cmd = [_ffmpeg, "-y", "-loglevel", "error", "-stats", *entree(t),
           "-map", "0", "-c", "copy"]
    for piste in audio:
        if piste.codec == "pcm_dvd":
            pcm = "pcm_s16le" if 0 < piste.bits <= 16 else "pcm_s24le"
            cmd += [f"-c:a:{piste.index}", pcm]
    return cmd + [str(sortie)]

"""
tests/test_noms_pistes.py — Les pistes de la sortie portent un nom (IE-230).

Un MP4 range le nom d'une piste dans une boîte que ffprobe rend sous `name`, et
que ffmpeg ne recopie pas : de MP4 à MP4, tous les noms se perdaient. Et une
piste sans nom restait sans nom : deux pistes françaises ne se distinguaient
pas dans le lecteur.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from core import dovi, encoder, muxer, scanner, sous_titres
from core.decision import AudioAction, decide, force_skip_to_encode
from core.encoder import build_audio_command, build_command
from core.muxer import ExternalTrack, TrackKind
from core.scanner import AudioTrack, SubtitleTrack, VideoInfo

from tests.outils_reels import outil
from tests.test_titre_sortie import _plat, _profil, _run

_FFMPEG, _FFPROBE, _MKVMERGE = outil("ffmpeg"), outil("ffprobe"), outil("mkvmerge")
outils = pytest.mark.skipif(
    not (_FFMPEG.exists() and _FFPROBE.exists() and _MKVMERGE.exists()),
    reason="outils du projet absents")

SRT = "1\n00:00:00,200 --> 00:00:01,000\nBonjour\n"


@pytest.fixture
def chemins():
    encoder.set_ffmpeg_path(str(_FFMPEG))
    scanner.set_ffprobe_path(str(_FFPROBE))
    muxer.set_mkvmerge_path(str(_MKVMERGE))


def _fichier(tmp_path: Path, nom: str, audio: list[tuple[str, str, int]],
             st: list[tuple[str, str, bool]], codec_v: str = "libx264") -> Path:
    """Une vidéo de 2 s ; audio = (langue, nom, canaux), st = (langue, nom, forcé)."""
    srt = tmp_path / "texte.srt"
    srt.write_text(SRT, encoding="utf-8")
    sortie = tmp_path / nom
    cmd = [str(_FFMPEG), "-y", "-loglevel", "error", "-f", "lavfi", "-i",
           "testsrc=size=1280x720:rate=25:duration=2", "-f", "lavfi", "-i",
           "sine=frequency=440:duration=2", "-i", str(srt), "-map", "0:v"]
    cmd += ["-map", "1:a"] * len(audio) + ["-map", "2:s"] * len(st)
    cmd += ["-c:v", codec_v, "-preset", "ultrafast", "-c:a", "ac3",
            "-c:s", "mov_text" if nom.endswith(".mp4") else "srt"]
    if codec_v == "libx265":
        cmd += ["-x265-params", "log-level=none"]
    for num, (langue, titre, canaux) in enumerate(audio):
        cmd += [f"-ac:a:{num}", str(canaux), f"-metadata:s:a:{num}", f"language={langue}"]
        if titre:
            cmd += [f"-metadata:s:a:{num}", f"title={titre}"]
    for num, (langue, titre, force) in enumerate(st):
        cmd += [f"-metadata:s:s:{num}", f"language={langue}",
                f"-disposition:s:{num}", "forced" if force else "0"]
        if titre:
            cmd += [f"-metadata:s:s:{num}", f"title={titre}"]
    _run(cmd + [str(sortie)])
    return sortie


def _noms(chemin: Path, genre: str) -> list[str | None]:
    res = subprocess.run([str(_FFPROBE), "-v", "error", "-show_entries",
                          "stream=codec_type:stream_tags", "-of", "json", str(chemin)],
                         capture_output=True, encoding="utf-8", check=True)
    tags = [flux.get("tags", {}) for flux in json.loads(res.stdout)["streams"]
            if flux["codec_type"] == genre]
    return [tt.get("title") or tt.get("name") for tt in tags]


# ─── Un nom existant survit ───────────────────────────────────────────────────

NOMMEES = ([("fre", "FR VFI : AC3 5.1", 6), ("eng", "ENG VO : AC3 2.0", 2)],
           [("fre", "FR Forced : SRT", True), ("fre", "FR Full : SRT", False)])


@outils
@pytest.mark.parametrize("entree", ["source.mp4", "source.mkv"])
@pytest.mark.parametrize("conteneur", ["mp4", "mkv"])
def test_l_encodage_garde_les_noms(tmp_path, chemins, entree, conteneur):
    info = scanner.scan(_fichier(tmp_path, entree, *NOMMEES))
    dec = force_skip_to_encode(decide(info, _profil(container=conteneur)))
    _run(build_command(dec, _plat()))
    assert _noms(dec.output_path, "audio") == ["FR VFI : AC3 5.1", "ENG VO : AC3 2.0"]
    assert _noms(dec.output_path, "subtitle") == ["FR Forced : SRT", "FR Full : SRT"]


@outils
def test_le_retrait_dv_vers_mp4_garde_les_noms_d_un_mp4(tmp_path, chemins):
    if not dovi.strip_bsf_disponible(str(_FFMPEG)):
        pytest.skip("ffmpeg sans le filtre dovi_rpu")
    source = _fichier(tmp_path, "source.mp4", *NOMMEES, codec_v="libx265")
    info = scanner.scan(source)
    dec = decide(info, _profil())
    sortie = tmp_path / "sortie.mp4"
    _run(dovi.build_strip_mp4(source, sortie, [0, 1], ffmpeg_path=str(_FFMPEG),
                              audio=dec.audio, pistes_st=info.subtitle_tracks))
    assert _noms(sortie, "audio") == ["FR VFI : AC3 5.1", "ENG VO : AC3 2.0"]
    assert _noms(sortie, "subtitle") == ["FR Forced : SRT", "FR Full : SRT"]


@outils
def test_un_nom_lu_dans_un_matroska_tire_d_un_mp4(tmp_path, chemins):
    """ffmpeg y range l'ancien `name` en étiquette `NAME`."""
    source = _fichier(tmp_path, "source.mp4", *NOMMEES)
    mkv = tmp_path / "copie.mkv"
    _run([str(_FFMPEG), "-y", "-loglevel", "error", "-i", str(source),
          "-map", "0:v", "-map", "0:a", "-c", "copy", str(mkv)])
    assert [pp.title for pp in scanner.scan(mkv).audio_tracks] == [
        "FR VFI : AC3 5.1", "ENG VO : AC3 2.0"]


# ─── Une piste sans nom en reçoit un ──────────────────────────────────────────

SANS_NOM = ([("fre", "", 6), ("eng", "", 2)],
            [("fre", "", True), ("fre", "", False), ("eng", "", True)])
AUDIO_NOMME = ["Français – AC3 5.1", "English – AC3 2.0"]
ST_NOMMES = ["Français – Forcés", "Français", "English – Forced"]


@outils
@pytest.mark.parametrize("conteneur", ["mp4", "mkv"])
def test_l_encodage_nomme_les_pistes_sans_nom(tmp_path, chemins, conteneur):
    info = scanner.scan(_fichier(tmp_path, "source.mkv", *SANS_NOM))
    dec = force_skip_to_encode(decide(info, _profil(container=conteneur)))
    _run(build_command(dec, _plat()))
    assert _noms(dec.output_path, "audio") == AUDIO_NOMME
    assert _noms(dec.output_path, "subtitle") == ST_NOMMES


@outils
def test_le_remux_mkvmerge_nomme_les_pistes_sans_nom(tmp_path, chemins):
    """`build_strip_command` : retrait et réencodage Dolby Vision."""
    source = _fichier(tmp_path, "source.mkv", *SANS_NOM, codec_v="libx265")
    brut = tmp_path / "video.hevc"
    _run([str(_FFMPEG), "-y", "-loglevel", "error", "-i", str(source), "-map", "0:v",
          "-c", "copy", "-bsf:v", "hevc_mp4toannexb", str(brut)])
    sortie = tmp_path / "sortie.mkv"
    _run(muxer.build_strip_command(brut, source, sortie, fps="25/1"), codes=(0, 1))
    assert _noms(sortie, "audio") == AUDIO_NOMME
    assert _noms(sortie, "subtitle") == ST_NOMMES


@outils
def test_l_ajout_de_pistes_nomme_la_source_et_les_greffes(tmp_path, chemins):
    """`build_mux_command` : une piste ajoutée garde le nom choisi, ou en reçoit un."""
    source = _fichier(tmp_path, "source.mkv", *SANS_NOM)
    donneur = _fichier(tmp_path, "donneur.mkv", [("fre", "", 2)], [("fre", "", False)])
    pistes = [ExternalTrack(donneur, tt.tid, tt.kind, tt.codec, "fre", is_forced=True)
              for tt in muxer.identify(donneur)]
    pistes.append(ExternalTrack(tmp_path / "texte.srt", 0, TrackKind.SUBTITLE,
                                language="fre", track_name="VFQ"))
    sortie = tmp_path / "sortie.mkv"
    _run(muxer.build_mux_command(source, pistes, sortie), codes=(0, 1))
    assert _noms(sortie, "audio") == AUDIO_NOMME + ["Français – AC3 2.0"]
    assert _noms(sortie, "subtitle") == ST_NOMMES + ["Français – Forcés", "VFQ"]


@outils
def test_l_encodage_nomme_les_greffes_sans_nom(tmp_path, chemins):
    info = scanner.scan(_fichier(tmp_path, "source.mkv", *SANS_NOM))
    donneur = _fichier(tmp_path, "donneur.mkv", [("fre", "", 2)], [("fre", "", False)])
    dec = force_skip_to_encode(decide(info, _profil(container="mp4")))
    dec.external_tracks = [ExternalTrack(donneur, tt.tid, tt.kind, tt.codec, "fre")
                           for tt in muxer.identify(donneur)]
    _run(build_command(dec, _plat()))
    assert _noms(dec.output_path, "audio") == AUDIO_NOMME + ["Français – AC3 2.0"]
    assert _noms(dec.output_path, "subtitle") == ST_NOMMES + ["Français"]


# ─── Ce que dit le nom ────────────────────────────────────────────────────────

def _noms_ecrits(cmd: list[str], genre: str) -> list[str]:
    return [cmd[num + 1][len("title="):] for num, arg in enumerate(cmd)
            if arg.startswith(f"-metadata:s:{genre}:")
            and cmd[num + 1].startswith("title=")]


def _nom_audio(tmp_path, **piste) -> list[str]:
    """Le nom écrit pour une piste que le profil recopie ou convertit."""
    valeurs = dict(index=0, codec="ac3", channels=6, language="fre", title="",
                   bitrate=640_000)
    valeurs.update(piste)
    source = tmp_path / "Film.mkv"
    source.write_bytes(b"")
    info = VideoInfo(path=source, width=1920, height=1080, bitrate=40_000_000,
                     codec="h264", duration=7200.0, frame_count=0, dv_profile=None,
                     audio_tracks=[AudioTrack(**valeurs)])
    dec = decide(info, _profil(**({"preserve_hd_audio": True}
                                  if valeurs["codec"] != "opus" else {})))
    return _noms_ecrits(build_audio_command(source, tmp_path / "x.mka", dec.audio), "a")


@pytest.mark.parametrize("piste,nom", [
    ({"language": "fra"}, "Français – AC3 5.1"),
    ({"language": "jpn", "codec": "aac", "channels": 2}, "日本語 – AAC 2.0"),
    ({"language": "und"}, "AC3 5.1"),
    ({"language": ""}, "AC3 5.1"),
    ({"language": "tlh"}, "TLH – AC3 5.1"),
    ({"codec": "truehd", "channels": 8}, "Français – TrueHD 7.1"),
    ({"codec": "dts", "profile": "DTS-HD MA"}, "Français – DTS-HD MA 5.1"),
    ({"codec": "pcm_s24le", "channels": 2}, "Français – PCM 2.0"),
])
def test_le_nom_dit_la_langue_le_codec_et_les_canaux(tmp_path, piste, nom):
    assert _nom_audio(tmp_path, **piste) == [nom]


def test_le_nom_dit_le_codec_de_sortie(tmp_path):
    """Un Opus 7.1 converti ne s'annonce pas Opus 7.1."""
    noms = _nom_audio(tmp_path, codec="opus", channels=8)
    assert len(noms) == 1 and "Opus" not in noms[0] and noms[0].endswith("5.1")


def test_la_piste_de_secours_se_distingue_de_celle_qu_elle_double(tmp_path):
    source = tmp_path / "Film.mkv"
    source.write_bytes(b"")
    info = VideoInfo(path=source, width=1920, height=1080, bitrate=40_000_000,
                     codec="h264", duration=7200.0, frame_count=0, dv_profile=None,
                     audio_tracks=[AudioTrack(0, "eac3", 6, "fre", "", 640_000)])
    dec = decide(info, _profil(audio_aac_fallback=True))
    assert dec.audio[0].secours is not None, "prémisse"
    assert dec.audio[0].action == AudioAction.COPY
    assert _noms_ecrits(build_audio_command(source, tmp_path / "x.mka", dec.audio),
                        "a") == ["Français – AAC 2.0", "Français – E-AC3 5.1"]


def test_le_porteur_nomme_les_sous_titres(tmp_path):
    cmd = sous_titres.build_porteur(
        [SubtitleTrack(0, "subrip", "fre", forced=True),
         SubtitleTrack(1, "subrip", "eng", title="SDH")],
        [tmp_path / "a.srt", tmp_path / "b.srt"], tmp_path / "p.mkv")
    assert _noms_ecrits(cmd, "s") == ["Français – Forcés", "SDH"]

"""
tests/test_passage_sous_titres.py — Les sous-titres d'un passage YouTube
(IE-218) : coupés, recalés sur le fichier produit, intégrés par le vrai ffmpeg.
"""
from __future__ import annotations

import json
import re
import subprocess

import pytest

from core import passage
from core.i18n import ErreurAffichable
from core.sous_titres import couper_srt
from core.youtube import Passage, SousTitre
from tests.outils_reels import outil

FFMPEG, FFPROBE = outil("ffmpeg"), outil("ffprobe")
FR = SousTitre("fr", "fr", "French", auto=False)

TEXTE = """1
00:01:20,000 --> 00:01:30,000
avant

2
00:01:32,000 --> 00:01:35,000
à cheval

3
00:01:40,000 --> 00:01:50,000
à cheval
sur la fin

4
00:02:00,000 --> 01:00:00,000
après
"""


def _temps(srt: str) -> list[tuple[str, str]]:
    return re.findall(r"(\S+) --> (\S+)", srt)


def test_couper_recale_et_rogne():
    srt = couper_srt(TEXTE, 93, 103, 1.663)
    assert _temps(srt) == [("00:00:01,663", "00:00:03,663"),
                           ("00:00:08,663", "00:00:11,663")]
    assert srt.startswith("1\n") and "\n\n2\n" in srt
    assert "à cheval\nsur la fin" in srt


def test_sous_titres_automatiques_de_youtube():
    """Relevé sur une vraie page (2026-12-19) : une ligne vide sépare
    l'horodatage du texte, une autre peut couper le texte."""
    srt = couper_srt(
        "1\n00:03:15,192 --> 00:03:59,722\n\n[music]\n\n"
        "2\n00:03:59,722 --> 00:03:59,732\n\n \n\n"
        "3\n00:03:59,732 --> 00:04:14,949\n\n[music]\n\n2001\n\n"
        "4\n00:04:14,959 --> 00:04:18,229\n\nHeat. [music]\n", 195, 241, 1.0)
    assert srt == ("1\n00:00:01,192 --> 00:00:45,722\n[music]\n\n"
                   "2\n00:00:45,732 --> 00:00:47,000\n[music]\n2001\n")


def test_replique_vide_ou_hors_passage_ecartee():
    # YouTube intercale des répliques d'une espace, pendant 10 ms.
    vides = ("1\n00:01:34,000 --> 00:01:34,010\n \n\n"
             "2\n00:02:00,000 --> 00:02:10,000\naprès\n")
    assert couper_srt(vides, 93, 103, 0) == ""


# ─── Vrai ffmpeg ──────────────────────────────────────────────────────────────

@pytest.fixture
def mkv(tmp_path):
    """Un passage tel que yt-dlp le rend : 11,7 s d'image, le son à 1,663 s."""
    if not (FFMPEG.exists() and FFPROBE.exists()):
        pytest.skip("ffmpeg / ffprobe introuvables")
    sortie = tmp_path / "Un film [abc123] [1m33s-1m43s].mkv"
    subprocess.run(
        [str(FFMPEG), "-v", "error", "-nostdin", "-y",
         "-f", "lavfi", "-i", "testsrc2=s=320x180:r=25:d=11.7",
         "-itsoffset", "1.663", "-f", "lavfi", "-i", "sine=d=10",
         "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "ultrafast",
         "-c:a", "aac", str(sortie)], check=True, stdin=subprocess.DEVNULL)
    return sortie


def _lire(chemin) -> dict:
    rr = subprocess.run([str(FFPROBE), "-v", "error", "-show_streams",
                         "-show_format", "-of", "json", str(chemin)],
                        capture_output=True, check=True, stdin=subprocess.DEVNULL)
    return json.loads(rr.stdout)


def _integrer(mkv, choisis) -> None:
    passage.integrer_sous_titres(mkv, choisis, Passage(93, 103),
                                 str(FFMPEG), str(FFPROBE))


def test_ecart_mesure_sur_le_fichier(mkv):
    assert passage.ecart_image_son(mkv, str(FFPROBE)) == pytest.approx(1.663, abs=.03)


def test_le_passage_part_de_l_image_cle(mkv):
    """L'image clé est à 91,337 s. Demandé un peu après elle : un peu avant, la
    coupe reculerait à l'image clé d'avant, et le son manquerait encore."""
    cale = passage.caler_sur_l_image(Passage(93, 103), mkv, str(FFPROBE))
    assert 91.337 < cale.debut < 91.437 and cale.fin == 103


def test_le_debut_n_est_jamais_retarde(mkv, monkeypatch):
    monkeypatch.setattr(passage, "ecart_image_son", lambda fichier, ffprobe: 0.01)
    assert passage.caler_sur_l_image(Passage(93, 103), mkv, "") == Passage(93, 103)


def test_integration_reelle(mkv, tmp_path):
    mkv.with_name(mkv.stem + ".fr.srt").write_text(TEXTE, encoding="utf-8")
    _integrer(mkv, [FR])
    infos = _lire(mkv)
    assert [s["codec_name"] for s in infos["streams"]] == ["h264", "aac", "subrip"]
    assert infos["streams"][2]["tags"]["language"] == "fre"
    assert infos["streams"][2]["tags"]["title"] == "French"
    assert float(infos["format"]["duration"]) < 12.5
    assert passage.ecart_image_son(mkv, str(FFPROBE)) == pytest.approx(1.663, abs=.03)
    assert [f.name for f in tmp_path.iterdir()] == [mkv.name]


def test_piste_sans_replique_dans_le_passage_non_ajoutee(mkv, tmp_path):
    mkv.with_name(mkv.stem + ".fr.srt").write_text(
        "1\n00:20:00,000 --> 00:20:05,000\nloin\n", encoding="utf-8")
    _integrer(mkv, [FR])
    assert [s["codec_name"] for s in _lire(mkv)["streams"]] == ["h264", "aac"]
    assert [f.name for f in tmp_path.iterdir()] == [mkv.name]


def test_une_meme_cle_deposee_et_automatique_ne_fait_qu_une_piste(mkv):
    """Les deux désignent le même SRT : coupé deux fois, ses temps seraient
    faux."""
    mkv.with_name(mkv.stem + ".fr.srt").write_text(
        TEXTE.replace("00:01:32", "00:00:12").replace("00:01:35", "00:00:15"),
        encoding="utf-8")
    auto = SousTitre("fr", "fr", "French auto", auto=True)
    passage.integrer_sous_titres(mkv, [FR, auto], Passage(5, 60),
                                 str(FFMPEG), str(FFPROBE))
    pistes = [st for st in _lire(mkv)["streams"] if st["codec_type"] == "subtitle"]
    assert [st["tags"]["title"] for st in pistes] == ["French"]


def test_srt_absent_la_video_reste(mkv, tmp_path):
    avant = mkv.read_bytes()
    with pytest.raises(ErreurAffichable):
        _integrer(mkv, [FR])
    assert mkv.read_bytes() == avant
    assert [f.name for f in tmp_path.iterdir()] == [mkv.name]


def test_ffmpeg_en_echec_la_video_reste(mkv, tmp_path):
    mkv.with_name(mkv.stem + ".fr.srt").write_text(TEXTE, encoding="utf-8")
    avant = mkv.read_bytes()
    with pytest.raises(ErreurAffichable):
        passage.integrer_sous_titres(mkv, [FR], Passage(93, 103),
                                     str(tmp_path / "absent.exe"), str(FFPROBE))
    assert mkv.read_bytes() == avant
    assert [f.name for f in tmp_path.iterdir()] == [mkv.name]

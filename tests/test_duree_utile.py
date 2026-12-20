"""
tests/test_duree_utile.py — La durée attendue ne compte pas les sous-titres
(IE-211).

Constaté le 2026-12-09 sur trois épisodes : un sous-titre finissait une à sept
minutes après l'image. La durée du conteneur, celle de sa piste la plus
longue, venait de lui. En sortie MP4, dont la durée ne compte que l'image et
le son, le contrôle de sortie jugeait le fichier écourté et l'effaçait.
"""
from __future__ import annotations

import subprocess

import pytest

from core import scanner
from core.encoder import defaut_sortie
from tests.outils_reels import outil

_FFMPEG, _FFPROBE, _MKVMERGE = outil("ffmpeg"), outil("ffprobe"), outil("mkvmerge")
outils = pytest.mark.skipif(
    not (_FFMPEG.exists() and _FFPROBE.exists() and _MKVMERGE.exists()),
    reason="outils du projet absents")


def _ffprobe(flux_av: list[dict], format_s: str = "2513.162") -> dict:
    """Image et son selon `flux_av`, plus un sous-titre qui finit à 2513 s."""
    return {
        "streams": [*flux_av,
                    {"index": len(flux_av), "codec_type": "subtitle",
                     "codec_name": "subrip", "duration": "2513.162000",
                     "tags": {"DURATION": "00:41:52.118000000"}}],
        "format": {"duration": format_s, "bit_rate": "2000000"},
    }


def _video(**en_plus) -> dict:
    return {"index": 0, "codec_type": "video", "codec_name": "h264",
            "width": 1920, "height": 1080, "r_frame_rate": "24000/1001",
            "pix_fmt": "yuv420p", **en_plus}


def _audio(index: int, **en_plus) -> dict:
    return {"index": index, "codec_type": "audio", "codec_name": "eac3",
            "channels": 6, **en_plus}


def _scan(tmp_path, monkeypatch, donnees: dict):
    p = tmp_path / "Episode.mkv"
    p.write_bytes(b"")
    monkeypatch.setattr(scanner, "_ffprobe_json",
                        lambda args, outil=None: donnees)
    return scanner.scan(p)


def test_un_sous_titre_plus_long_que_l_image_ne_fixe_pas_la_durée(
        tmp_path, monkeypatch):
    # Matroska : les durées des pistes sont dans les étiquettes DURATION.
    info = _scan(tmp_path, monkeypatch, _ffprobe([
        _video(tags={"DURATION": "00:40:50.115000000"}),
        _audio(1, tags={"DURATION": "00:40:50.176000000"}),
    ]))
    assert info.duration == pytest.approx(2450.176)


def test_la_durée_d_une_piste_se_lit_aussi_hors_étiquette(tmp_path, monkeypatch):
    # MP4 : ffprobe donne la durée de la piste elle-même.
    info = _scan(tmp_path, monkeypatch, _ffprobe([
        _video(duration="2450.113000"), _audio(1, duration="2450.176000")]))
    assert info.duration == pytest.approx(2450.176)


def test_sans_durée_de_piste_la_durée_du_conteneur_reste(tmp_path, monkeypatch):
    info = _scan(tmp_path, monkeypatch, _ffprobe([_video(), _audio(1)]))
    assert info.duration == pytest.approx(2513.162)


def test_une_piste_plus_longue_que_le_conteneur_ne_l_allonge_pas(
        tmp_path, monkeypatch):
    info = _scan(tmp_path, monkeypatch, _ffprobe(
        [_video(duration="2600.0"), _audio(1, duration="2600.0")]))
    assert info.duration == pytest.approx(2513.162)


def test_le_débit_vidéo_se_calcule_sur_la_durée_de_l_image(tmp_path, monkeypatch):
    """IE-216 : le débit du conteneur, taille ÷ durée du conteneur, était
    abaissé par le sous-titre qui l'allonge. Genius S01E10 : 8 733k annoncés
    pour environ 9 450k."""
    donnees = _ffprobe([_video(tags={"DURATION": "00:40:50.176000000"}),
                        _audio(1, bit_rate="640000")])
    taille = 2_000_000 * 2513.162 / 8
    donnees["format"]["size"] = str(int(taille))
    info = _scan(tmp_path, monkeypatch, donnees)
    assert info.bitrate == pytest.approx(taille * 8 / 2450.176 - 640_000, abs=2)


@outils
def test_sans_étiquette_durée_la_fin_de_l_image_se_mesure(tmp_path, monkeypatch):
    """Genius S01E10 (release CiELOS, 2026-12-15) : aucune étiquette DURATION,
    image et son finis à 3 004 s, sous-titre à 3 216 s. La durée attendue
    était celle du conteneur, et la sortie MP4 complète était effacée."""
    monkeypatch.setattr(scanner, "_ffprobe_path", str(_FFPROBE))
    # MP4 intermédiaire : un MKV de ffmpeg porterait des DURATION, que
    # mkvmerge reprendrait.
    av = tmp_path / "av.mp4"
    subprocess.run([str(_FFMPEG), "-v", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=320x240:rate=24000/1001:duration=6",
                    "-f", "lavfi", "-i", "sine=duration=6",
                    "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac",
                    str(av)], check=True, stdin=subprocess.DEVNULL)
    srt = tmp_path / "fr.srt"
    srt.write_text("1\n00:00:01,000 --> 00:00:02,000\nDébut\n\n"
                   "2\n00:01:40,000 --> 00:01:42,000\nFin\n\n", encoding="utf-8")
    source = tmp_path / "Episode.mkv"
    subprocess.run([str(_MKVMERGE), "-q", "--disable-track-statistics-tags",
                    "-o", str(source), str(av), str(srt)],
                   check=True, stdin=subprocess.DEVNULL)

    info = scanner.scan(source)
    assert info.duration == pytest.approx(6.0, abs=0.2), info.duration


@outils
def test_la_fin_se_mesure_malgré_des_images_clés_espacées(tmp_path, monkeypatch):
    """IE-219 : Ed, Edd n Eddy S01E25 (image clé toutes les 8,3 s) dure 677 s,
    mesurés 669. ffprobe recule à l'image clé, et une longueur relative (`%+60`)
    se comptait de là : la fin du fichier n'était pas lue."""
    monkeypatch.setattr(scanner, "_ffprobe_path", str(_FFPROBE))
    av = tmp_path / "av.mp4"
    subprocess.run([str(_FFMPEG), "-v", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=160x120:rate=30:duration=100",
                    "-f", "lavfi", "-i", "sine=duration=100",
                    "-c:v", "libx264", "-preset", "ultrafast", "-g", "250",
                    "-sc_threshold", "0", "-c:a", "aac", str(av)],
                   check=True, stdin=subprocess.DEVNULL)
    srt = tmp_path / "fr.srt"
    srt.write_text("1\n00:00:01,000 --> 00:00:02,000\nDébut\n", encoding="utf-8")
    source = tmp_path / "Episode.mkv"
    subprocess.run([str(_MKVMERGE), "-q", "--disable-track-statistics-tags",
                    "-o", str(source), str(av), str(srt)],
                   check=True, stdin=subprocess.DEVNULL)

    info = scanner.scan(source)
    assert info.duration == pytest.approx(100.0, abs=0.2), info.duration


def _sortie_mkv(tmp_path, *options: str):
    """Un MKV : image et son de 6 s, sous-titre jusqu'à 102 s."""
    av = tmp_path / "av.mp4"
    subprocess.run([str(_FFMPEG), "-v", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=160x120:rate=25:duration=6",
                    "-f", "lavfi", "-i", "sine=duration=6",
                    "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac",
                    str(av)], check=True, stdin=subprocess.DEVNULL)
    srt = tmp_path / "fr.srt"
    srt.write_text("1\n00:00:01,000 --> 00:00:02,000\nDébut\n\n"
                   "2\n00:01:40,000 --> 00:01:42,000\nFin\n\n", encoding="utf-8")
    sortie = tmp_path / "Episode_x26x.mkv"
    subprocess.run([str(_MKVMERGE), "-q", *options, "-o", str(sortie),
                    str(av), str(srt)], check=True, stdin=subprocess.DEVNULL)
    return sortie


@outils
@pytest.mark.parametrize("options", [(), ("--disable-track-statistics-tags",)])
def test_une_sortie_mkv_à_long_sous_titre_est_complète(
        tmp_path, monkeypatch, options):
    """IE-223 : Steven Universe S01E04, image et son de 663 s, sous-titre à
    677 s. La durée attendue ne comptait plus le sous-titre, celle de la
    sortie si : « la sortie dure 677 s au lieu de 663 s », et elle était
    effacée."""
    monkeypatch.setattr(scanner, "_ffprobe_path", str(_FFPROBE))
    assert defaut_sortie(_sortie_mkv(tmp_path, *options), 6.0) == ""


@outils
def test_un_long_sous_titre_ne_cache_pas_une_sortie_écourtée(
        tmp_path, monkeypatch):
    """IE-223 : image et son arrêtés à 6 s sur 100, sous-titre entier."""
    monkeypatch.setattr(scanner, "_ffprobe_path", str(_FFPROBE))
    assert defaut_sortie(_sortie_mkv(tmp_path), 100.0) != ""

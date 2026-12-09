"""
tests/test_duree_utile.py — La durée attendue ne compte pas les sous-titres
(IE-211).

Constaté le 2026-12-09 sur trois épisodes : un sous-titre finissait une à sept
minutes après l'image. La durée du conteneur, celle de sa piste la plus
longue, venait de lui. En sortie MP4, dont la durée ne compte que l'image et
le son, le contrôle de sortie jugeait le fichier écourté et l'effaçait.
"""
from __future__ import annotations

import pytest

from core import scanner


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

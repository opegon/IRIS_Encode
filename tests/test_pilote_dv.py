"""
tests/test_pilote_dv.py — L'outil libplacebo face au pilote de la carte.

Décision de l'utilisateur (2026-11-29, revue IE-208) : l'outil libplacebo
(`bin/dv/`, un BtbN) peut demander un pilote NVIDIA plus récent que le
ffmpeg principal. Il est sondé au lancement sur les encodeurs que le
principal ouvre ; s'il en refuse, rien ne doit échouer au milieu d'un lot :
tone mapping SDR au processeur, profil 5 et agrandissement refusés dès la
décision, avec la raison.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from core import decision, dovi, platform, super_resolution
from core.decision import DVAction, VideoAction, decide, decide_video
from core.encoder import _SDR_TONEMAP_FILTER, filtre_tonemap_sdr
from core.profiles import Profile
from core.scanner import AudioTrack, VideoInfo

FF_DV = "C:/iris/bin/dv/ffmpeg.exe"
FF = "C:/iris/bin/ffmpeg.exe"
PILOTE = ("Driver does not support the required nvenc API version. Required: 13.1 "
          "Found: 13.0\nThe minimum required Nvidia driver for nvenc is 610.00 or newer")


@pytest.fixture(autouse=True)
def outil(monkeypatch):
    monkeypatch.setattr(dovi, "_ffmpeg_dv", FF_DV)
    monkeypatch.setattr(dovi, "_essais_vulkan", {FF_DV: None})
    monkeypatch.setattr(dovi, "_refus_pilote", None)


def _sonde(refuses: dict[str, str]):
    def sonder(encodeurs, ffmpeg, refus=None):
        assert ffmpeg == FF_DV
        if refus is not None:
            refus.update({e: err for e, err in refuses.items() if e in encodeurs})
        return frozenset(e for e in encodeurs if e not in refuses)
    return sonder


# ─── Le sondage du lancement ─────────────────────────────────────────────────

def test_pilote_trop_ancien_pour_l_outil(monkeypatch):
    monkeypatch.setattr(platform, "sonder_encodeurs",
                        _sonde({"hevc_nvenc": PILOTE, "h264_nvenc": PILOTE}))
    refus = dovi.verifier_encodeurs_dv(FF_DV, FF, frozenset({"hevc_nvenc", "h264_nvenc"}))
    assert refus is not None and "610" in refus


def test_encodeur_refuse_sans_message_de_pilote(monkeypatch):
    monkeypatch.setattr(platform, "sonder_encodeurs", _sonde({"av1_nvenc": "No capable devices"}))
    refus = dovi.verifier_encodeurs_dv(FF_DV, FF, frozenset({"hevc_nvenc", "av1_nvenc"}))
    assert refus is not None and "av1_nvenc" in refus


def test_tous_les_encodeurs_ouverts(monkeypatch):
    monkeypatch.setattr(platform, "sonder_encodeurs", _sonde({}))
    assert dovi.verifier_encodeurs_dv(FF_DV, FF, frozenset({"hevc_nvenc"})) is None


@pytest.mark.parametrize("ff_dv, ok", [(None, {"hevc_nvenc"}), (FF, {"hevc_nvenc"}),
                                       (FF_DV, set())])
def test_rien_a_sonder(monkeypatch, ff_dv, ok):
    """Pas d'outil, l'outil est le ffmpeg principal (déjà sondé), ou aucun
    encodeur matériel : aucun ffmpeg n'est lancé."""
    def interdit(*_a, **_k):
        raise AssertionError("sondage inutile")
    monkeypatch.setattr(platform, "sonder_encodeurs", interdit)
    assert dovi.verifier_encodeurs_dv(ff_dv, FF, frozenset(ok)) is None


# ─── Ce que la décision et la commande en font ───────────────────────────────

def _info(tmp_path: Path, w=3840, h=2160, dv_profile=8, **kw) -> VideoInfo:
    p = tmp_path / "Film.mkv"
    p.write_bytes(b"")
    couleurs = {"color_transfer": "smpte2084", "color_primaries": "bt2020",
                "color_space": "bt2020nc", **kw}
    return VideoInfo(
        path=p, width=w, height=h, bitrate=30_000_000, codec="hevc",
        duration=600.0, frame_count=14_400, dv_profile=dv_profile,
        dv_bl_compat=1 if dv_profile == 8 else (0 if dv_profile == 5 else None),
        frame_rate="24/1", pix_fmt="yuv420p10le",
        audio_tracks=[AudioTrack(index=0, codec="eac3", channels=6,
                                 language="fre", title="", bitrate=640_000)], **couleurs)


def _profil(**kw) -> Profile:
    return Profile(id="p", data={
        "bitrate_4k_kbps": 12000, "bitrate_1080p_kbps": 5000, "bitrate_720p_kbps": 2000,
        "keep_4k": False, "dolby_vision": "sdr", "preset_encoder": "medium",
        "audio_languages": ["fre"], **kw})


def test_tone_mapping_au_processeur(tmp_path, monkeypatch):
    dec = decide(_info(tmp_path), _profil())
    assert dec.video.dv_action == DVAction.SDR
    assert filtre_tonemap_sdr(dec) != _SDR_TONEMAP_FILTER
    monkeypatch.setattr(dovi, "_refus_pilote", "pilote")
    assert filtre_tonemap_sdr(dec) == _SDR_TONEMAP_FILTER


def test_profil_5_refuse_des_la_decision(tmp_path, monkeypatch):
    monkeypatch.setattr(dovi, "_refus_pilote", "pilote 610")
    v = decide_video(_info(tmp_path, dv_profile=5), _profil(dolby_vision="hdr10"))
    assert v.action == VideoAction.SKIP
    assert "610" in v.reason


def test_agrandissement_refuse(tmp_path, monkeypatch):
    monkeypatch.setattr(super_resolution, "_shader", Path("C:/iris/shaders/a.glsl"))
    monkeypatch.setattr(super_resolution, "_essais",
                        {(FF_DV, str(Path("C:/iris/shaders/a.glsl"))): None})
    sd = _info(tmp_path, w=720, h=400, dv_profile=None, color_transfer="bt709",
               color_primaries="bt709", color_space="bt709")
    sd.bitrate = 1_200_000
    assert decide_video(sd, _profil(upscale=True)).upscale is not None
    monkeypatch.setattr(dovi, "_refus_pilote", "pilote")
    assert decide_video(sd, _profil(upscale=True)).upscale is None

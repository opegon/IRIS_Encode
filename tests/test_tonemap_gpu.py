"""
tests/test_tonemap_gpu.py — Tone mapping SDR sur la carte graphique (IE-208,
`conception_presets_2026-11-29.md` § 8).

Tout SDR tiré d'un HDR10 ou d'un Dolby Vision passe par `libplacebo` (Vulkan,
BT.2390, RPU appliqué pour un DV), comme le profil 5 ; sans ffmpeg à
`libplacebo`, repli sur le filtre processeur (Hable).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from core import dovi
from core.decision import DVAction, decide
from core.encoder import _SDR_TONEMAP_FILTER, build_command, filtre_tonemap_sdr
from core.platform import GPU, OS, PlatformProfile
from core.profiles import Profile
from core.scanner import AudioTrack, VideoInfo

FF_DV = "C:/iris/bin/dv/ffmpeg.exe"

_PLAT = PlatformProfile(
    os=OS.WINDOWS, gpu=GPU.NVIDIA, hwaccel="cuda",
    encoder_hevc="hevc_nvenc", encoder_h264="h264_nvenc", encoder_av1="av1_nvenc",
)


@pytest.fixture(autouse=True)
def sans_outil(monkeypatch):
    monkeypatch.setattr(dovi, "_ffmpeg_dv", None)
    # Vulkan réputé marcher pour FF_DV : aucun ffmpeg n'est lancé.
    monkeypatch.setattr(dovi, "_essais_vulkan", {FF_DV: None})


def _info(tmp_path: Path, dv_profile=None) -> VideoInfo:
    p = tmp_path / "Film.2160p.mkv"
    p.write_bytes(b"")
    return VideoInfo(
        path=p, width=3840, height=2160, bitrate=30_000_000, codec="hevc",
        duration=600.0, frame_count=14_400, dv_profile=dv_profile,
        dv_bl_compat=1 if dv_profile == 8 else None,
        color_transfer="smpte2084", color_primaries="bt2020", color_space="bt2020nc",
        frame_rate="24/1", pix_fmt="yuv420p10le",
        audio_tracks=[AudioTrack(index=0, codec="eac3", channels=6,
                                 language="fre", title="", bitrate=640_000)])


def _profil() -> Profile:
    return Profile(id="sdr", data={
        "bitrate_4k_kbps": 12000, "bitrate_1080p_kbps": 5000,
        "bitrate_720p_kbps": 2000, "keep_4k": False, "dolby_vision": "sdr",
        "preset_encoder": "medium", "audio_languages": ["fre"],
    })


def _vf(cmd: list[str]) -> str:
    return cmd[cmd.index("-vf") + 1]


def _hdr10_en_h264(tmp_path) -> "FileDecision":
    """Le seul SDR tiré d'un HDR10 sans DV : le H.264 choisi à la main
    (`h264_force_sdr`). `dolby_vision = "sdr"` ne vise que les sources DV."""
    from core.decision import VideoAction, choisir_codec
    dec = decide(_info(tmp_path), _profil())
    dec.video = choisir_codec(dec, VideoAction.ENCODE_H264)
    return dec


def test_sdr_depuis_hdr10_passe_par_libplacebo(tmp_path, monkeypatch):
    monkeypatch.setattr(dovi, "_ffmpeg_dv", FF_DV)
    dec = _hdr10_en_h264(tmp_path)
    assert dec.video.dv_action == DVAction.SDR
    vf = _vf(build_command(dec, _PLAT))
    assert "libplacebo=" in vf and "tonemapping=bt.2390" in vf
    assert "colorspace=bt709" in vf and "format=yuv420p" in vf
    assert "apply_dolbyvision" not in vf
    assert "tonemap=hable" not in vf


def test_sdr_depuis_dv_applique_le_rpu(tmp_path, monkeypatch):
    monkeypatch.setattr(dovi, "_ffmpeg_dv", FF_DV)
    dec = decide(_info(tmp_path, dv_profile=8), _profil())
    assert "apply_dolbyvision=1" in filtre_tonemap_sdr(dec)


def test_sdr_depuis_dv_passe_par_libplacebo(tmp_path, monkeypatch):
    monkeypatch.setattr(dovi, "_ffmpeg_dv", FF_DV)
    dec = decide(_info(tmp_path, dv_profile=8), _profil())
    assert dec.video.dv_action == DVAction.SDR
    vf = _vf(build_command(dec, _PLAT))
    assert "libplacebo=" in vf and "apply_dolbyvision=1" in vf


@pytest.mark.parametrize("dv_profile", [None, 8])
def test_repli_processeur_sans_libplacebo(tmp_path, dv_profile):
    dec = (_hdr10_en_h264(tmp_path) if dv_profile is None
           else decide(_info(tmp_path, dv_profile=dv_profile), _profil()))
    cmd = build_command(dec, _PLAT)
    assert _SDR_TONEMAP_FILTER in _vf(cmd)
    assert "-init_hw_device" not in cmd


@pytest.mark.parametrize("dv_profile", [None, 8])
def test_repli_processeur_si_vulkan_echoue(tmp_path, monkeypatch, dv_profile):
    """Revue IE-208 I4 : libplacebo présent ne dit pas que Vulkan marche
    (bureau distant, machine virtuelle). L'essai échoue : le processeur."""
    monkeypatch.setattr(dovi, "_ffmpeg_dv", FF_DV)
    monkeypatch.setattr(dovi, "_essais_vulkan", {FF_DV: "vkCreateInstance failed"})
    dec = (_hdr10_en_h264(tmp_path) if dv_profile is None
           else decide(_info(tmp_path, dv_profile=dv_profile), _profil()))
    cmd = build_command(dec, _PLAT)
    assert _SDR_TONEMAP_FILTER in _vf(cmd)
    assert "-init_hw_device" not in cmd


def test_essai_vulkan_une_fois_par_ffmpeg(monkeypatch):
    appels = []

    def essayer(ffmpeg):
        appels.append(ffmpeg)
        return None
    monkeypatch.setattr(dovi, "_essais_vulkan", {})
    monkeypatch.setattr(dovi, "_essayer_vulkan", essayer)
    assert dovi.vulkan_ok(FF_DV) and dovi.vulkan_ok(FF_DV)
    assert appels == [FF_DV]


def test_commande_initialise_vulkan(tmp_path, monkeypatch):
    monkeypatch.setattr(dovi, "_ffmpeg_dv", FF_DV)
    cmd = build_command(decide(_info(tmp_path, dv_profile=8), _profil()), _PLAT)
    assert cmd[:3] == [FF_DV, "-init_hw_device", "vulkan"]
    assert "-hwaccel" not in cmd, "libplacebo prend les images en mémoire"


def test_la_reduction_reste_avant_le_tone_mapping(tmp_path, monkeypatch):
    monkeypatch.setattr(dovi, "_ffmpeg_dv", FF_DV)
    vf = _vf(build_command(decide(_info(tmp_path, dv_profile=8), _profil()), _PLAT))
    assert vf.index("scale=1920:1080") < vf.index("libplacebo=")

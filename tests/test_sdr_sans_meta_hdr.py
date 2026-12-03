"""
tests/test_sdr_sans_meta_hdr.py — Une sortie SDR ne garde pas les métadonnées
HDR10 statiques de la source (constat d'IE-208, mesuré le 2026-12-03).

ffmpeg 8 fait suivre l'écran de mastering et le MaxCLL attachés aux images à
travers le tone mapping (`zscale` + `tonemap`) : l'encodeur les recopiait dans
le conteneur (MKV, MP4) et dans les SEI de chaque image, sur une image BT.709.
Mesuré avec hevc_nvenc, h264_nvenc et libx265, sur une source fabriquée et sur
deux sources Dolby Vision réelles (dont une HDR10+). Le RPU et le HDR10+ ne
passaient déjà pas.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from core import dovi
from core.decision import DVAction, VideoAction, choisir_codec, decide
from core.encoder import build_command
from core.platform import GPU, OS, PlatformProfile
from core.profiles import Profile
from core.scanner import AudioTrack, VideoInfo
from tests.outils_reels import outil

FF_DV = "C:/iris/bin/dv/ffmpeg.exe"
RETRAIT = ("sidedata=mode=delete:type=MASTERING_DISPLAY_METADATA,"
           "sidedata=mode=delete:type=CONTENT_LIGHT_LEVEL")

_PLAT = PlatformProfile(
    os=OS.WINDOWS, gpu=GPU.NVIDIA, hwaccel="cuda",
    encoder_hevc="hevc_nvenc", encoder_h264="h264_nvenc", encoder_av1="av1_nvenc",
)


@pytest.fixture(autouse=True)
def sans_outil(monkeypatch):
    monkeypatch.setattr(dovi, "_ffmpeg_dv", None)
    monkeypatch.setattr(dovi, "_essais_vulkan", {FF_DV: None})
    monkeypatch.setattr(dovi, "_refus_pilote", None)


def _info(tmp_path: Path, dv_profile=None, w=3840, h=2160) -> VideoInfo:
    p = tmp_path / "Film.mkv"
    p.write_bytes(b"")
    return VideoInfo(
        path=p, width=w, height=h, bitrate=30_000_000, codec="hevc",
        duration=600.0, frame_count=14_400, dv_profile=dv_profile,
        dv_bl_compat={8: 1, 5: 0}.get(dv_profile),
        color_transfer="smpte2084", color_primaries="bt2020", color_space="bt2020nc",
        frame_rate="24/1", pix_fmt="yuv420p10le",
        audio_tracks=[AudioTrack(index=0, codec="eac3", channels=6,
                                 language="fre", title="", bitrate=640_000)])


def _profil(dv="sdr") -> Profile:
    return Profile(id="p", data={
        "bitrate_4k_kbps": 12000, "bitrate_1080p_kbps": 5000,
        "bitrate_720p_kbps": 2000, "keep_4k": False, "dolby_vision": dv,
        "preset_encoder": "medium", "audio_languages": ["fre"],
    })


def _vf(cmd: list[str]) -> str:
    return cmd[cmd.index("-vf") + 1]


# ─── La commande ─────────────────────────────────────────────────────────────

def test_dv_vers_sdr_au_processeur(tmp_path):
    vf = _vf(build_command(decide(_info(tmp_path, 8), _profil()), _PLAT))
    assert vf.endswith(RETRAIT), vf


def test_hdr10_en_h264(tmp_path):
    dec = decide(_info(tmp_path), _profil())
    dec.video = choisir_codec(dec, VideoAction.ENCODE_H264)
    assert dec.video.dv_action == DVAction.SDR
    assert _vf(build_command(dec, _PLAT)).endswith(RETRAIT)


def test_dv_vers_sdr_sur_la_carte(tmp_path, monkeypatch):
    monkeypatch.setattr(dovi, "_ffmpeg_dv", FF_DV)
    vf = _vf(build_command(decide(_info(tmp_path, 8), _profil()), _PLAT))
    assert "libplacebo=" in vf and vf.endswith(RETRAIT), vf


def test_profil_5_vers_sdr(tmp_path, monkeypatch):
    monkeypatch.setattr(dovi, "_ffmpeg_dv", FF_DV)
    vf = _vf(build_command(decide(_info(tmp_path, 5), _profil()), _PLAT))
    assert "apply_dolbyvision=1" in vf and vf.endswith(RETRAIT), vf


@pytest.mark.parametrize("dv_profile", [8, 5])
def test_une_sortie_hdr10_garde_ses_metadonnees(tmp_path, monkeypatch, dv_profile):
    monkeypatch.setattr(dovi, "_ffmpeg_dv", FF_DV)
    cmd = build_command(decide(_info(tmp_path, dv_profile), _profil("hdr10")), _PLAT)
    assert "sidedata=" not in " ".join(cmd)


# ─── Le fichier produit ──────────────────────────────────────────────────────

FFMPEG, FFPROBE = outil("ffmpeg"), outil("ffprobe")


def _types(fichier: Path, entree: str, *extra: str) -> list[str]:
    sortie = subprocess.run(
        [str(FFPROBE), "-v", "error", "-select_streams", "v:0", *extra,
         "-show_entries", entree, "-of", "json", str(fichier)],
        capture_output=True, text=True, check=True).stdout
    racine = json.loads(sortie)
    blocs = racine.get("streams") or racine.get("frames") or [{}]
    return [d.get("side_data_type", "") for d in blocs[0].get("side_data_list", [])]


@pytest.mark.skipif(not (FFMPEG.exists() and FFPROBE.exists()), reason="ffmpeg introuvable")
def test_le_fichier_sdr_ne_porte_plus_ni_mastering_ni_maxcll(tmp_path):
    src = tmp_path / "hdr10.mkv"
    subprocess.run([
        str(FFMPEG), "-y", "-loglevel", "error", "-f", "lavfi",
        "-i", "testsrc2=duration=1:size=640x360:rate=24",
        "-vf", "setparams=color_primaries=bt2020:color_trc=smpte2084:colorspace=bt2020nc",
        "-pix_fmt", "yuv420p10le", "-c:v", "libx265", "-x265-params",
        "log-level=error:hdr10=1:repeat-headers=1:colorprim=bt2020:transfer=smpte2084:"
        "colormatrix=bt2020nc:master-display=G(13250,34500)B(7500,3000)R(34000,16000)"
        "WP(15635,16450)L(10000000,1):max-cll=1000,400", str(src)], check=True)
    assert "Mastering display metadata" in _types(
        src, "frame_side_data=side_data_type", "-read_intervals", "%+#1")

    dec = decide(_info(tmp_path, 8, 640, 360), _profil())
    vf = _vf(build_command(dec, _PLAT))
    for nom, conteneur in (("sdr.mkv", "matroska"), ("sdr.mp4", "mp4")):
        sortie = tmp_path / nom
        subprocess.run([str(FFMPEG), "-y", "-loglevel", "error", "-i", str(src),
                        "-vf", vf, "-c:v", "libx264", "-f", conteneur, str(sortie)],
                       check=True)
        flux = _types(sortie, "stream_side_data=side_data_type")
        image = _types(sortie, "frame_side_data=side_data_type", "-read_intervals", "%+#1")
        for meta in ("Mastering display metadata", "Content light level metadata"):
            assert meta not in flux, (nom, flux)
            assert meta not in image, (nom, image)

"""
tests/test_cadence_declaree.py — Une cadence déclarée fausse ne règle plus le débit (IE-209).

Un Matroska peut annoncer une durée d'image de 5 ms (200 i/s) pour des images
espacées de 40 ms (25 i/s). L'encodeur répartit sa cible sur la cadence
annoncée : 144 kb/s obtenus pour 1 000 demandés (mesuré, `h264_nvenc`), et un
flux brut — la passe vidéo du Dolby Vision — sort avec huit fois trop d'images.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from core import encoder, scanner
from core.decision import decide
from core.encoder import build_command, build_dv_video_command
from core.entrelacement import Analyse, Nature
from core.platform import GPU, OS, PlatformProfile
from core.profiles import Profile
from tests.outils_reels import outil

FFMPEG, FFPROBE = outil("ffmpeg"), outil("ffprobe")
PLAT = PlatformProfile(os=OS.WINDOWS, gpu=GPU.NONE, hwaccel=None, encoder_hevc="libx265",
                       encoder_h264="libx264", encoder_av1="libsvtav1")
PROFIL = Profile(id="test", data={
    "bitrate_720p_kbps": 1000, "bitrate_1080p_kbps": 1000, "bitrate_4k_kbps": 12000,
    "keep_4k": False, "audio_languages": ["fre"], "audio_copy_compatible": True})


def _source(monkeypatch, declaree: str, ecarts_ms: list[float]) -> list[str]:
    """Une source 720p H.264 de 1 000 s dont les images s'espacent de
    `ecarts_ms` (répétés). Rend la liste des fenêtres lues."""
    lues: list[str] = []

    def faux(args, outil=None):
        if "-read_intervals" in args:
            fenetre = args[args.index("-read_intervals") + 1]
            lues.append(fenetre)
            instant, paquets = float(fenetre.split("%")[0]) * 1000, []
            for rang in range(int(fenetre.split("#")[1])):
                paquets.append({"pts_time": f"{round(instant) / 1000:.6f}"})
                instant += ecarts_ms[rang % len(ecarts_ms)]
            # L'ordre du fichier est celui du décodage, pas de l'affichage.
            for rang in range(1, len(paquets) - 1, 2):
                paquets[rang], paquets[rang + 1] = paquets[rang + 1], paquets[rang]
            return {"packets": paquets}
        return {"streams": [{"codec_type": "video", "codec_name": "h264", "width": 1280,
                             "height": 720, "pix_fmt": "yuv420p", "bit_rate": "8000000",
                             "r_frame_rate": declaree}],
                "format": {"duration": "1000.0", "bit_rate": "8000000"}}
    monkeypatch.setattr(scanner, "_ffprobe_json", faux)
    monkeypatch.setattr(scanner, "_detect_dv", lambda p: (None, None))
    return lues


@pytest.mark.parametrize("ecart, reelle, images", [
    (40.0, "25/1", 25_000),
    (1001 / 24, "24000/1001", 23_976),
    (1000 / 24, "24/1", 24_000),
])
def test_la_cadence_reelle_remplace_une_cadence_fausse(monkeypatch, ecart, reelle, images):
    _source(monkeypatch, "200/1", [ecart])
    info = scanner.scan(Path("film.mkv"))
    assert (info.frame_rate, info.frame_count) == (reelle, images)
    cmd = build_command(decide(info, PROFIL), PLAT)
    assert cmd[cmd.index("-r") + 1] == reelle
    assert cmd.index("-r") > cmd.index("-i")


@pytest.mark.parametrize("ecarts", [
    [1000 / 120],          # vraiment 120 i/s
    [40.0] * 5 + [20.0],   # cadence variable : `-r` y perdrait des images
])
def test_une_cadence_elevee_non_contredite_est_gardee(monkeypatch, ecarts):
    _source(monkeypatch, "120/1", ecarts)
    info = scanner.scan(Path("film.mkv"))
    assert info.frame_rate == "120/1"
    assert "-r" not in build_command(decide(info, PROFIL), PLAT)


def test_une_cadence_ordinaire_ne_coute_aucune_mesure(monkeypatch):
    lues = _source(monkeypatch, "60/1", [1000 / 60])
    info = scanner.scan(Path("film.mkv"))
    assert (info.frame_rate, lues) == ("60/1", [])
    assert "-r" not in build_command(decide(info, PROFIL), PLAT)


@pytest.mark.skipif(not (FFMPEG.exists() and FFPROBE.exists()), reason="ffmpeg absent")
def test_le_flux_brut_garde_son_nombre_d_images(monkeypatch, tmp_path):
    """De bout en bout : 25 i/s annoncées 200, par la passe vidéo du DV."""
    monkeypatch.setattr(scanner, "_ffprobe_path", str(FFPROBE))
    monkeypatch.setattr(encoder, "_ffmpeg_path", str(FFMPEG))
    source, sortie = tmp_path / "film.mkv", tmp_path / "video.hevc"
    subprocess.run([str(FFMPEG), "-v", "error", "-f", "lavfi", "-i",
                    "testsrc=r=200:s=320x180:d=8,select='not(mod(n,8))'",
                    "-fps_mode", "passthrough", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    str(source)], check=True, capture_output=True, stdin=subprocess.DEVNULL)

    def images(chemin: Path) -> tuple[str, int]:
        flux = json.loads(subprocess.run(
            [str(FFPROBE), "-v", "error", "-count_packets", "-of", "json", "-show_entries",
             "stream=r_frame_rate,nb_read_packets", str(chemin)],
            check=True, capture_output=True, stdin=subprocess.DEVNULL).stdout)["streams"][0]
        return flux["r_frame_rate"], int(flux["nb_read_packets"])

    assert images(source) == ("200/1", 200)      # la source a bien le défaut
    cmd = build_dv_video_command(decide(scanner.scan(source), PROFIL), PLAT, sortie)
    subprocess.run(cmd, check=True, capture_output=True, stdin=subprocess.DEVNULL)
    assert images(sortie) == ("25/1", 200)


def test_le_telecinema_inverse_retire_une_image_sur_cinq(monkeypatch):
    """`decimate` ramène 29,97 à 23,976 : c'est cette cadence-là qu'il faut
    imposer, pas celle de la source, qui redoublerait une image sur quatre."""
    _source(monkeypatch, "200/1", [1001 / 30])
    info = scanner.scan(Path("film.mkv"))
    info.entrelacement = Analyse(Nature.TELECINE, "tff", decime=True,
                                 peigne=0.4, peigne_apparie=0.0)
    cmd = build_command(decide(info, PROFIL), PLAT)
    assert "decimate" in cmd[cmd.index("-vf") + 1]
    assert cmd[cmd.index("-r") + 1] == "24000/1001"

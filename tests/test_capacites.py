"""
tests/test_capacites.py — Ce que la machine sait faire est mesuré, pas supposé.

`platform.detect()` annonçait `av1_nvenc` dès qu'une carte NVIDIA était
détectée. Or NVENC n'encode l'AV1 qu'à partir d'Ada (RTX 40) : une carte
antérieure répond « No capable devices found » — mais seulement au moment
d'échouer, et l'écran n'affichait alors que « Error opening output files:
Invalid argument », c'est-à-dire la seule ligne qui n'apprend rien.

Deux corrections distinctes, et une découverte en chemin :

1. La commande AV1 passait `-profile:v main`, option que `av1_nvenc` **n'a
   pas** : l'AV1 échouait donc sur *toute* machine, capable ou non.
2. Les encodeurs sont sondés au lancement, en parallèle.
3. Le choix AV1 n'est **pas retiré** — une carte se remplace, un pilote se met
   à jour — mais le picker dit qu'il est indisponible, et le lancement refuse
   en nommant la cause au lieu de laisser ffmpeg échouer.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from core.decision import VideoAction
from core.encoder import (arret_muet, diagnostiquer, encodeur_a_controler,
                          encodeur_de)
from core.platform import GPU, OS, PlatformProfile

_PLAT = PlatformProfile(os=OS.WINDOWS, gpu=GPU.NVIDIA, hwaccel="cuda",
                        encoder_hevc="hevc_nvenc", encoder_h264="h264_nvenc",
                        encoder_av1="av1_nvenc")


# ─── L'option -profile:v ──────────────────────────────────────────────────────

def _cmd(action, tmp_path):
    from core.decision import decide, force_skip_to_encode
    from core.encoder import build_command
    from core.profiles import Profile
    from core.scanner import AudioTrack, VideoInfo

    p = tmp_path / "film.mkv"
    p.write_bytes(b"")
    info = VideoInfo(path=p, width=1920, height=1080, bitrate=8_000_000,
                     codec="hevc", duration=60.0, frame_count=0,
                     dv_profile=None,
                     audio_tracks=[AudioTrack(index=0, codec="aac", channels=2,
                                              language="fre", title="",
                                              bitrate=128_000)])
    prof = Profile(id="t", data={"bitrate_1080p_kbps": 2000,
                                 "bitrate_720p_kbps": 2000,
                                 "bitrate_4k_kbps": 8000,
                                 "audio_languages": ["fre"],
                                 "audio_copy_compatible": True})
    dec = force_skip_to_encode(decide(info, prof))
    dec = replace(dec, video=replace(dec.video, action=action,
                                     target_bitrate=2_000_000))
    return build_command(dec, _PLAT)


def test_l_av1_ne_recoit_pas_d_option_profile(tmp_path):
    """`av1_nvenc` n'expose aucune option `profile` : lui en passer une faisait
    échouer la commande avant même que la carte soit interrogée."""
    cmd = _cmd(VideoAction.ENCODE_AV1, tmp_path)
    assert "-profile:v" not in cmd
    assert cmd[cmd.index("-c:v") + 1] == "av1_nvenc"


@pytest.mark.parametrize("action", [VideoAction.ENCODE_HEVC,
                                    VideoAction.ENCODE_H264])
def test_les_autres_encodeurs_gardent_leur_profil(tmp_path, action):
    cmd = _cmd(action, tmp_path)
    assert "-profile:v" in cmd


def test_encodeur_de_lit_la_commande(tmp_path):
    assert encodeur_de(_cmd(VideoAction.ENCODE_HEVC, tmp_path)) == "hevc_nvenc"
    assert encodeur_de(["ffmpeg", "-i", "x"]) is None


# ─── Le sondage ───────────────────────────────────────────────────────────────

def test_sans_sondage_on_ne_prejuge_de_rien():
    """`None` n'est pas `False` : ne rien savoir n'autorise pas à refuser."""
    assert _PLAT.encodeurs_ok is None
    assert _PLAT.peut_encoder("av1_nvenc") is None


def test_apres_sondage_la_reponse_est_ferme():
    plat = replace(_PLAT, encodeurs_ok=frozenset({"hevc_nvenc", "h264_nvenc"}))
    assert plat.peut_encoder("hevc_nvenc") is True
    assert plat.peut_encoder("av1_nvenc") is False


def test_le_sondage_reel_repond_pour_les_trois():
    """Sur la machine de développement : HEVC et H264 passent, l'AV1 non."""
    from pathlib import Path

    from core.platform import sonder_encodeurs

    ffmpeg = Path(__file__).resolve().parent.parent / "bin" / "ffmpeg.exe"
    if not ffmpeg.exists():
        pytest.skip("ffmpeg absent de bin/")
    ok = sonder_encodeurs(["hevc_nvenc", "h264_nvenc", "encodeur_inexistant"],
                          str(ffmpeg))
    assert "encodeur_inexistant" not in ok
    assert isinstance(ok, frozenset)


# ─── Le picker garde le choix, mais le qualifie ───────────────────────────────

def test_le_picker_ne_retire_jamais_l_option():
    from tui.common import CODEC_PICKER_OPTS, codec_picker_opts

    plat = replace(_PLAT, encodeurs_ok=frozenset({"hevc_nvenc"}))
    opts = codec_picker_opts(plat)
    assert len(opts) == len(CODEC_PICKER_OPTS)
    assert opts[2].startswith("AV1"), opts[2]
    assert "indisponible" in opts[2]
    assert "indisponible" in opts[1], "H264 non sondé positif : à signaler aussi"
    assert "indisponible" not in opts[0]


def test_sans_sondage_le_picker_n_annote_rien():
    from tui.common import CODEC_PICKER_OPTS, codec_picker_opts

    from core.i18n import _
    sans_note = [_(o) for o in CODEC_PICKER_OPTS]
    assert codec_picker_opts(_PLAT) == sans_note
    assert codec_picker_opts(None) == sans_note


# ─── Le diagnostic d'un échec ─────────────────────────────────────────────────

@pytest.mark.parametrize("ligne, attendu", [
    ("[av1_nvenc @ 0x1] No capable devices found", "carte graphique"),
    ("[enc:av1_nvenc] Could not open encoder before EOF", "n'a pas pu s'ouvrir"),
    ("[eac3 @ 0x1] invalid bit rate. must be 3008 to 6144000", "débit demandé"),
    ("No space left on device", "disque"),
])
def test_diagnostic_des_causes_connues(ligne, attendu):
    message = diagnostiquer(["frame= 1 fps=0", ligne, "Conversion failed!"])
    assert message and attendu in message


def test_diagnostic_muet_sur_l_inconnu():
    """Sans cause reconnue, l'appelant retombe sur la dernière ligne : mieux
    vaut une ligne brute qu'un message inventé."""
    assert diagnostiquer(["Conversion failed!"]) is None


# Un ffmpeg qui plante sous Windows n'écrit rien : la dernière ligne était une
# progression, et le code retour, seul indice, était jeté (Berlin Station,
# 2026-12-16, sur le portable).
_PROGRESSION = ("frame=73957 fps=531 q=16.0 size=  422912KiB time=00:49:18.80 "
                "bitrate=1170.9kbits/s speed=21.2x elapsed=0:02:19.35")


@pytest.mark.parametrize("code", [3221225477, -1073741819])
def test_plantage_nomme_avec_son_code(code):
    """0xC0000005 rendu non signé (Popen) ou signé : même NTSTATUS."""
    message = arret_muet(code, _PROGRESSION)
    assert message and "0xC0000005" in message


def test_plantage_nomme_meme_apres_un_avertissement():
    message = arret_muet(3221225477, "[mpeg4 @ 0x1] Discarding excessive "
                                     "bitstream in packed xvid")
    assert message and "0xC0000005" in message


def test_arret_sur_une_progression_donne_le_code():
    message = arret_muet(1, _PROGRESSION)
    assert message and "(code 1)" in message


@pytest.mark.parametrize("code, ligne", [
    (0, _PROGRESSION),              # succès : rien à dire
    (1, "Conversion failed!"),      # ffmpeg a parlé : sa ligne suffit
])
def test_arret_muet_se_tait_sinon(code, ligne):
    assert arret_muet(code, ligne) is None


# ─── Le sondage doit couvrir tout ce que build_command peut choisir ──────────
#
# `peut_encoder` ne distingue pas « sondé et refusé » de « jamais sondé » : les
# deux valent False, et le lancement refuse l'encodage en nommant la carte. Le
# mode HDR10 « quality » impose libx265, absent de la liste sondée : le profil
# `cinema_4k_quality` était donc refusé sur toute machine à carte graphique,
# alors que ffmpeg livre libx265 partout.

def test_le_mode_hdr10_quality_choisit_un_encodeur_sonde(tmp_path):
    """Le lien qui manquait : ce que la commande demande, le sondage le couvre."""
    from core.decision import decide
    from core.encoder import build_command
    from core.platform import encodeurs_a_sonder
    from core.profiles import Profile
    from core.scanner import AudioTrack, VideoInfo

    p = tmp_path / "film.mkv"
    p.write_bytes(b"")
    info = VideoInfo(
        path=p, width=3840, height=2160, bitrate=12_000_000, codec="hevc",
        duration=8000.0, frame_count=0, dv_profile=8, dv_bl_compat=1,
        color_transfer="smpte2084", frame_rate="24/1",
        audio_tracks=[AudioTrack(index=0, codec="eac3", channels=6,
                                 language="fre", title="", bitrate=640_000)],
        subtitle_tracks=[])
    profil = Profile(id="test", data={
        "bitrate_720p_kbps": 2000, "bitrate_1080p_kbps": 5000,
        "bitrate_4k_kbps": 8000, "audio_languages": ["fre"], "keep_4k": True,
        "audio_copy_compatible": True, "preserve_hd_audio": False,
        # Explicite : le repli d'un profil sans la cle est "sdr" (v0.8.8.2),
        # et c'est bien le chemin HDR10 que ce test exerce.
        "dolby_vision": "hdr10", "hdr10_quality": "quality"})
    cmd = build_command(decide(info, profil), _PLAT)
    assert encodeur_de(cmd) == "libx265", "ce n'est pas le mode quality"
    assert encodeur_de(cmd) in encodeurs_a_sonder(_PLAT)


def test_une_machine_ou_libx265_repond_ne_refuse_plus_le_profil():
    """Sondé et présent : `peut_encoder` doit dire oui, pas « jamais essayé »."""
    from core.platform import encodeurs_a_sonder

    plat = replace(_PLAT, encodeurs_ok=frozenset(encodeurs_a_sonder(_PLAT)))
    assert plat.peut_encoder("libx265") is True


# ─── Un ffmpeg plus récent que le pilote perd tout NVENC ──────────────────────
#
# Chaque build est compilé contre une version de l'API NVENC, qui fixe un
# pilote minimal. Sous le pilote 597.16 (API 13.0), gyan.dev 8.1.2 et le
# ffmpeg git du 2026-09-25 (API 13.1) refusaient HEVC, H264 et AV1 ; la sonde
# ne gardait que libx265, sans rien dire. Sorties relevées le 2026-09-26.

_SORTIE_PILOTE = (
    "[hevc_nvenc @ 0000026ee9ff2f40] Driver does not support the required "
    "nvenc API version. Required: 13.1 Found: 13.0\n"
    "[hevc_nvenc @ 0000026ee9ff2f40] The minimum required Nvidia driver for "
    "nvenc is 610.00 or newer\n"
    "[vost#0:0/hevc_nvenc] Could not open encoder before EOF\n")


def test_l_alerte_nomme_le_pilote_exige_et_les_deux_api():
    from core.platform import alerte_pilote_nvenc

    alerte = alerte_pilote_nvenc(_SORTIE_PILOTE)
    assert alerte and "610.00" in alerte
    assert "13.1" in alerte and "13.0" in alerte


def test_pas_d_alerte_pilote_pour_une_autre_cause():
    """L'AV1 sur Ampere est refusé aussi, mais le pilote n'y est pour rien."""
    from core.platform import alerte_pilote_nvenc

    assert alerte_pilote_nvenc("[av1_nvenc @ 0x1] No capable devices found") is None
    assert alerte_pilote_nvenc("") is None


def test_le_diagnostic_d_encodage_prefere_la_cause_pilote():
    """« Could not open encoder » figure aussi dans la sortie : la cause
    pilote, plus précise, doit passer avant."""
    message = diagnostiquer(_SORTIE_PILOTE.splitlines())
    assert message and "pilote NVIDIA" in message


def test_la_sonde_rend_la_sortie_des_refus():
    from pathlib import Path

    from core.platform import sonder_encodeurs

    ffmpeg = Path(__file__).resolve().parent.parent / "bin" / "ffmpeg.exe"
    if not ffmpeg.exists():
        pytest.skip("ffmpeg absent de bin/")
    refus: dict[str, str] = {}
    ok = sonder_encodeurs(["encodeur_inexistant"], str(ffmpeg), refus)
    assert "encodeur_inexistant" not in ok
    assert refus.get("encodeur_inexistant"), "la sortie d'erreur doit être gardée"


def test_une_video_recopiee_n_est_pas_confrontee_au_sondage():
    """Un DV conservé recopie la vidéo : « copy indisponible ici » arrêtait le
    fichier avant ffmpeg, alors qu'il n'y a rien à encoder."""
    cmd = ["ffmpeg", "-i", "film.mkv", "-c:v", "copy", "sortie.mkv"]
    assert encodeur_de(cmd) == "copy"
    assert encodeur_a_controler(cmd) is None


def test_un_vrai_encodeur_reste_controle(tmp_path):
    assert encodeur_a_controler(_cmd(VideoAction.ENCODE_HEVC, tmp_path)) == "hevc_nvenc"

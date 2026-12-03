"""
tests/test_debits_mesures.py — Règles de débit mesurées (IE-207, conception
`conception_presets_2026-11-29.md` § 4 ; mesures : `docs/determination-debit.fr.md`).

- 4K ramenée en 1080p : min(palier ; max(2 000k ; 0,85 × source)), jamais
  au-dessus de la source.
- H.264 ≥ 1080p avec `convert_h264` : min(palier ; max(0,70 s ; min(0,85 s ;
  4 250k))), dès 3 000k, et avant le CAS 1.
- Agrandissement réservé aux SD (petit côté ≤ 576) ; une SD agrandie en 1080p
  vise `bitrate_upscale_sd_kbps` (2 500k par défaut).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from core import decision, dovi, super_resolution
from core.decision import VideoAction, decide_video
from core.profiles import Profile
from core.scanner import VideoInfo

FF_DV = "C:/iris/bin/dv/ffmpeg.exe"
SHADER = Path("C:/iris/bin/shaders/ArtCNN_C4F16.glsl")


@pytest.fixture(autouse=True)
def agrandissement_disponible():
    decision._FACTEURS_CACHE = (1.2, 2.7)
    dovi.set_ffmpeg_dv(FF_DV)
    super_resolution.set_shader(SHADER)
    super_resolution._essais[(FF_DV, str(SHADER))] = None


def _profil(**over) -> Profile:
    data = {"bitrate_4k_kbps": 8000, "bitrate_1080p_kbps": 3500,
            "bitrate_720p_kbps": 2000, "bitrate_480p_kbps": 900,
            "keep_4k": False, "dolby_vision": "hdr10", "audio_languages": ["fre"]}
    data.update(over)
    return Profile(id="essai", data=data)


def _info(w: int, h: int, kbps: int, codec: str = "hevc", **over) -> VideoInfo:
    return VideoInfo(path=Path(f"C:/films/source_{w}x{h}.mkv"), width=w, height=h,
                     bitrate=kbps * 1000, codec=codec, duration=600.0, frame_count=15000,
                     dv_profile=None, **over)


def _cible(info, profil, **kw) -> int:
    return decide_video(info, profil, **kw).target_bitrate


# ─── 4K ramenée en 1080p ──────────────────────────────────────────────────────

def test_reduction_4k_085_de_la_source():
    assert _cible(_info(3840, 2160, 3000), _profil()) == 2_550_000


def test_reduction_4k_plancher_2000k():
    assert _cible(_info(3840, 2160, 2200), _profil()) == 2_000_000


def test_reduction_4k_jamais_au_dessus_du_palier():
    assert _cible(_info(3840, 2160, 3800), _profil()) == 3_230_000   # sous palier + 10 %
    assert _cible(_info(3840, 2160, 20000), _profil()) == 3_500_000


def test_reduction_4k_source_sous_plancher_garde_son_debit():
    assert _cible(_info(3840, 2160, 1500), _profil()) == 1_500_000


def test_4k_gardee_en_4k_inchangee():
    # keep_4k : pas de réduction, le CAS 2 ne s'applique pas — rien à faire.
    v = decide_video(_info(3840, 2160, 5000), _profil(keep_4k=True))
    assert v.action == VideoAction.SKIP


# ─── Conversion H.264 → HEVC ──────────────────────────────────────────────────

def _h264(kbps: int) -> VideoInfo:
    return _info(1920, 1080, kbps, codec="h264")


@pytest.mark.parametrize("src,attendu", [
    (2999, None),
    (3000, 2_550_000),
    (4000, 3_400_000),
    (5000, 3_500_000),
    (6071, 3_500_000),
    (12000, 3_500_000),
])
def test_regle_h264(src, attendu):
    v = decide_video(_h264(src), _profil(convert_h264=True))
    if attendu is None:
        assert v.action == VideoAction.SKIP
    else:
        assert (v.action, v.target_bitrate) == (VideoAction.ENCODE_HEVC, attendu)


def test_regle_h264_haute_au_dessus_du_raccord():
    # Palier 8 000k : 6 000k → max(4 200k ; min(5 100k ; 4 250k)) = 4 250k ;
    # 7 000k → 4 900k (0,70).
    p = _profil(convert_h264=True, bitrate_1080p_kbps=8000)
    assert _cible(_h264(6000), p) == 4_250_000
    assert _cible(_h264(7000), p) == 4_900_000


def test_regle_h264_continue():
    p = _profil(convert_h264=True, bitrate_1080p_kbps=5000)
    cibles = [_cible(_h264(s), p) for s in range(3000, 9001, 25)]
    assert all(b >= a for a, b in zip(cibles, cibles[1:]))


def test_h264_sous_plancher_au_dessus_du_palier_reencode_au_palier():
    v = decide_video(_h264(2800), _profil(convert_h264=True, bitrate_1080p_kbps=2000))
    assert (v.action, v.target_bitrate) == (VideoAction.ENCODE_HEVC, 2_000_000)


def test_h264_raison_dit_le_pourcentage():
    v = decide_video(_h264(4000), _profil(convert_h264=True))
    assert "4000k" in v.reason and "3400k" in v.reason and "85" in v.reason


# ─── Agrandissement ───────────────────────────────────────────────────────────

def test_agrandissement_refuse_une_720p():
    v = decide_video(_info(1280, 720, 1200, codec="h264"), _profil(upscale=True))
    assert v.upscale is None
    assert v.action == VideoAction.SKIP           # 1 200k sous le palier 720p


def test_agrandissement_sd_a_2500k():
    v = decide_video(_info(720, 400, 1200, codec="mpeg4"), _profil(upscale=True))
    assert v.upscale is not None and v.upscale.palier == 1080
    assert v.target_bitrate == 2_500_000


def test_agrandissement_sd_debit_du_profil():
    p = _profil(upscale=True, bitrate_upscale_sd_kbps=3000)
    assert _cible(_info(720, 400, 1200, codec="mpeg4"), p) == 3_000_000


@pytest.mark.parametrize("largeur, hauteur", [(1280, 536), (1280, 544), (544, 1280)])
def test_agrandissement_refuse_une_720p_recadree(largeur, hauteur):
    """Revue IE-208 I5 : une 720p au format scope a moins de 576 lignes, mais
    reste une 720p — native, tranche 720p."""
    v = decide_video(_info(largeur, hauteur, 1200, codec="h264"), _profil(upscale=True))
    assert v.upscale is None


def test_agrandissement_sd_pal_16_9_anamorphique():
    """720×576 en 64:45 s'affiche en 1024×576 : c'est une SD."""
    info = _info(720, 576, 1200, codec="mpeg2video")
    info.sar = "64:45"
    assert info.largeur_affichee == 1024
    assert decide_video(info, _profil(upscale=True)).upscale is not None


def test_agrandissement_sd_verticale():
    p = _profil(upscale=True)
    assert decide_video(_info(480, 854, 1200, codec="h264"), p).upscale is not None
    assert decide_video(_info(720, 1280, 1200, codec="h264"), p).upscale is None

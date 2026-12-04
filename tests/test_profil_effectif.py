"""
tests/test_profil_effectif.py — Preset, niveaux, réglages de session (IE-208,
`conception_presets_2026-11-29.md` § 3).

Le profil effectif = preset à plat ← niveau choisi ← choix de session
(agrandir, supprimer) ← surcharges du mode manuel. Le reste du code lit un
`Profile` ordinaire.
"""
from __future__ import annotations

import copy

import pytest

from core import profiles as prof_mod
from core.profiles import Profile, ReglagesSession, profil_effectif


def _preset() -> Profile:
    return Profile(id="film_1080p", data={
        "nom": "Film 1080p", "keep_4k": False, "convert_h264": True,
        "audio_languages": ["fre", "eng"],
        "niveaux": {
            "basic":    {"bitrate_1080p_kbps": 2000, "preset_encoder": "medium"},
            "standard": {"bitrate_1080p_kbps": 3500, "preset_encoder": "medium"},
            "high":     {"bitrate_1080p_kbps": 5000, "preset_encoder": "slow"},
        },
    })


def _a_plat() -> Profile:
    return Profile(id="video_basic", data={
        "nom": "Video Basic", "bitrate_1080p_kbps": 2000, "preset_encoder": "fast"})


def test_niveau_choisi_ecrase_les_cles_a_plat():
    p = profil_effectif(_preset(), ReglagesSession(niveau="high"))
    assert (p.get("bitrate_1080p_kbps"), p.get("preset_encoder")) == (5000, "slow")


def test_niveau_par_defaut_standard():
    assert profil_effectif(_preset(), ReglagesSession()).get("bitrate_1080p_kbps") == 3500


def test_cle_absente_du_niveau_vient_du_preset():
    p = profil_effectif(_preset(), ReglagesSession(niveau="basic"))
    assert (p.get("keep_4k"), p.get("convert_h264")) == (False, True)


def test_profil_sans_niveaux_ignore_le_niveau():
    p = profil_effectif(_a_plat(), ReglagesSession(niveau="high"))
    assert (p.get("bitrate_1080p_kbps"), p.get("preset_encoder")) == (2000, "fast")


def test_session_pose_upscale_et_delete_source():
    p = profil_effectif(_preset(), ReglagesSession(agrandir=True, supprimer=True))
    assert (p.get("upscale"), p.get("delete_source")) == (True, True)
    p = profil_effectif(_preset(), ReglagesSession())
    assert (p.get("upscale"), p.get("delete_source")) == (False, False)


def test_session_l_emporte_sur_une_ancienne_cle_du_profil():
    ancien = Profile(id="x", data={"delete_source": True, "upscale": True})
    p = profil_effectif(ancien, ReglagesSession())
    assert (p.get("upscale"), p.get("delete_source")) == (False, False)


def test_surcharges_l_emportent_sur_tout():
    r = ReglagesSession(niveau="high", surcharges={"bitrate_1080p_kbps": 2800})
    assert profil_effectif(_preset(), r).get("bitrate_1080p_kbps") == 2800


def test_preset_non_modifie():
    preset = _preset()
    avant = copy.deepcopy(preset.data)
    p = profil_effectif(preset, ReglagesSession(niveau="high", agrandir=True,
                                                surcharges={"keep_4k": True}))
    p.data["audio_languages"].append("jpn")
    assert preset.data == avant


def test_niveaux_absents_du_profil_effectif():
    p = profil_effectif(_preset(), ReglagesSession())
    assert "niveaux" not in p.data
    assert p.id == "film_1080p"


def test_a_niveaux():
    assert _preset().a_niveaux and not _a_plat().a_niveaux


def test_nom_affiche():
    assert _preset().nom == "Film 1080p"
    assert Profile(id="perso", data={}).nom == "perso"


# Décision de l'utilisateur (2026-11-29) : les noms des presets livrés se
# traduisent ; un nom donné par l'utilisateur s'affiche tel quel.
_NOMS = {"en": ["Series", "Series 4K", "Anime", "Movie 1080p", "Movie 4K", "Video Basic"],
         "fr": ["Série", "Série 4K", "Anime", "Film 1080p", "Film 4K", "Video Basic"]}


def test_noms_des_presets_livres_traduits(langue):
    livres = prof_mod._profils_livres()
    assert [p.nom for p in livres.values()] == _NOMS[langue]


# Les noms qu'un fichier déjà migré porte encore : français de v0.9.3.17 à
# v0.9.3.20, « Movie 4K HDR10 » en v0.9.3.21 (renommé « Movie 4K » ensuite,
# décision de l'utilisateur du 2026-12-03).
_NOMS_ECRITS_AVANT = [("Série", 0), ("Série 4K", 1), ("Film 1080p", 3),
                      ("Film 4K HDR10", 4), ("Movie 4K HDR10", 4)]


@pytest.mark.parametrize("ecrit, i", _NOMS_ECRITS_AVANT)
def test_nom_d_un_fichier_migre_avant_traduit(langue, ecrit, i):
    assert Profile(id="x", data={"nom": ecrit}).nom == _NOMS[langue][i]


def test_nom_personnel_jamais_traduit(langue):
    assert Profile(id="x", data={"nom": "Mon profil"}).nom == "Mon profil"


# ─── Contrôle au chargement ───────────────────────────────────────────────────

@pytest.fixture
def profils(tmp_path, monkeypatch):
    chemin = tmp_path / "profiles.toml"
    monkeypatch.setattr(prof_mod, "PROFILES_PATH", chemin)
    monkeypatch.setattr(prof_mod, "_illisible", None)
    return chemin


def test_niveau_invalide_ecarte_au_chargement(profils):
    profils.write_text('[p]\nnom = "P"\n[p.niveaux.high]\nbitrate_1080p_kbps = "5000"\n'
                       'preset_encoder = "slow"\n', encoding="utf-8")
    p = prof_mod.load_all()["p"]
    assert p.data["niveaux"]["high"] == {"preset_encoder": "slow"}
    assert prof_mod.corrigees() == ["p.niveaux.high.bitrate_1080p_kbps"]


def test_niveau_inconnu_ecarte_au_chargement(profils):
    profils.write_text('[p.niveaux.ultra]\nbitrate_1080p_kbps = 9000\n', encoding="utf-8")
    p = prof_mod.load_all()["p"]
    assert "ultra" not in p.data.get("niveaux", {})
    assert prof_mod.corrigees() == ["p.niveaux.ultra"]


def test_nom_vide_ecarte(profils):
    profils.write_text('[p]\nnom = ""\n', encoding="utf-8")
    assert "nom" not in prof_mod.load_all()["p"].data

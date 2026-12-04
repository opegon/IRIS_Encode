"""
tests/test_migration_presets.py — Presets livrés et migration du fichier
personnel (IE-208, `conception_presets_2026-11-29.md` § 2 et § 7).

Décisions de l'utilisateur (2026-11-29) : les anciens profils sont retirés —
ils restent dans la copie `profiles.toml.avant-presets` — et le message de
démarrage les nomme.
"""
from __future__ import annotations

import shutil
import tomllib

import pytest

from core import config as cfg_mod
from core import profiles as prof_mod

IDS = ["serie", "serie_4k", "anime", "film_1080p", "film_4k_hdr10", "video_basic"]

ANCIEN = """[movie_1080p_std]
bitrate_1080p_kbps = 5000
delete_source = false

[video_basic_delete]
bitrate_1080p_kbps = 2000
delete_source = true

[perso]
bitrate_1080p_kbps = 2800
h264_to_hevc_ratio = 0.7
"""


@pytest.fixture
def profils(tmp_path, monkeypatch):
    chemin = tmp_path / "profiles.toml"
    monkeypatch.setattr(prof_mod, "PROFILES_PATH", chemin)
    monkeypatch.setattr(prof_mod, "_illisible", None)
    monkeypatch.setattr(prof_mod, "MIGRER_PRESETS", True)
    return chemin


def _copie(chemin):
    return chemin.with_name("profiles.toml.avant-presets")


def test_profils_livres_valides():
    livres = prof_mod._profils_livres()
    assert list(livres) == IDS
    prof_mod._corrigees.clear()
    for pid, p in livres.items():
        prof_mod._controler(pid, p.data)
        assert p.data.get("nom")
    assert prof_mod.corrigees() == []
    assert all(livres[i].a_niveaux for i in IDS[:5]) and not livres["video_basic"].a_niveaux


def test_presets_sans_choix_de_session():
    for p in prof_mod._profils_livres().values():
        assert "delete_source" not in p.data and "upscale" not in p.data


def test_valeurs_des_presets():
    livres = prof_mod._profils_livres()
    niv = livres["serie"].data["niveaux"]
    assert [niv[n]["bitrate_720p_kbps"] for n in prof_mod.NIVEAUX] == [1500, 2000, 2500]
    assert [niv[n]["bitrate_1080p_kbps"] for n in prof_mod.NIVEAUX] == [2000, 2500, 3500]
    niv = livres["film_4k_hdr10"].data["niveaux"]
    assert [niv[n]["bitrate_4k_kbps"] for n in prof_mod.NIVEAUX] == [4000, 8000, 12000]
    assert [niv[n]["preset_encoder"] for n in prof_mod.NIVEAUX] == ["medium", "medium", "slow"]
    assert livres["video_basic"].data["copier_pistes"] is True


def test_migration_copie_puis_reecrit(profils):
    profils.write_text(ANCIEN, encoding="utf-8")
    charges = prof_mod.load_all()
    assert list(charges) == IDS
    assert _copie(profils).read_text(encoding="utf-8") == ANCIEN
    with profils.open("rb") as fh:
        assert list(tomllib.load(fh)) == IDS


def test_migration_nomme_les_retires(profils):
    profils.write_text(ANCIEN, encoding="utf-8")
    prof_mod.load_all()
    copie, retires = prof_mod.migration()
    assert copie == _copie(profils)
    assert retires == ["movie_1080p_std", "video_basic_delete", "perso"]


def test_migration_refusee_si_copie_impossible(profils, monkeypatch):
    profils.write_text(ANCIEN, encoding="utf-8")

    def refus(*_a, **_k):
        raise OSError("disque plein")
    monkeypatch.setattr(shutil, "copy2", refus)
    charges = prof_mod.load_all()
    assert "perso" in charges
    assert profils.read_text(encoding="utf-8") == ANCIEN
    assert prof_mod.migration() is None


def test_migration_ne_recommence_pas(profils):
    profils.write_text(ANCIEN, encoding="utf-8")
    prof_mod.load_all()
    apres = profils.read_bytes()
    copie = _copie(profils).read_bytes()
    prof_mod.load_all()
    assert profils.read_bytes() == apres and _copie(profils).read_bytes() == copie
    assert prof_mod.migration() is None


@pytest.mark.parametrize("retires", [["film_1080p"], IDS[:5], ["film_1080p", "video_basic"]])
def test_preset_supprime_ne_relance_pas_la_migration(profils, retires):
    """Revue IE-208 C1 : un fichier passé aux presets le reste, même privé du
    preset témoin — sinon les profils personnels partaient à la relance."""
    prof_mod.load_all()                                   # premier lancement
    profs = prof_mod.load_all()
    profs["mon_perso"] = prof_mod.Profile(id="mon_perso",
                                          data={"bitrate_1080p_kbps": 2800})
    for pid in retires:
        del profs[pid]
    prof_mod.save_all(profs)
    charges = prof_mod.load_all()
    assert "mon_perso" in charges
    assert prof_mod.migration() is None
    assert not _copie(profils).exists()


def test_copie_existante_jamais_ecrasee(profils):
    _copie(profils).write_text("ancienne copie", encoding="utf-8")
    profils.write_text(ANCIEN, encoding="utf-8")
    prof_mod.load_all()
    assert _copie(profils).read_text(encoding="utf-8") == "ancienne copie"
    copie, _ = prof_mod.migration()
    assert copie.name == "profiles.toml.avant-presets.1"
    assert copie.read_text(encoding="utf-8") == ANCIEN


def test_fichier_illisible_pas_de_migration(profils):
    profils.write_text("[cassé\n", encoding="utf-8")
    prof_mod.load_all()
    assert profils.read_text(encoding="utf-8") == "[cassé\n"
    assert not _copie(profils).exists()


def test_premier_lancement_pas_de_migration(profils):
    assert list(prof_mod.load_all()) == IDS
    assert prof_mod.migration() is None


def test_active_profile_disparu_repli_film_1080p():
    cfg = {"app": {"active_profile": "movie_1080p_std"}}
    assert cfg_mod.get_active_profile(cfg, IDS) == "film_1080p"


def test_active_profile_present_garde():
    cfg = {"app": {"active_profile": "serie"}}
    assert cfg_mod.get_active_profile(cfg, IDS) == "serie"

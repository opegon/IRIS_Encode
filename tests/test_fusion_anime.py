"""
tests/test_fusion_anime.py — Anime fondu dans Series et Series 4K, et
arrivée d'un preset livré nouveau (IE-210, IE-214).

Décisions de l'utilisateur :
- 2026-12-04 (IE-210) : un preset livré après le passage aux presets est
  ajouté **une fois** à un profiles.toml existant : supprimé ensuite, il ne
  revient pas ;
- 2026-12-13 (IE-214) : Anime, qui ne différait de Series que par la VO
  japonaise et l'ASS gardé après son SRT, est retiré ; Series et Series 4K
  reçoivent ces deux réglages. Tout profiles.toml existant est migré une fois,
  après copie : Anime retiré, Series et Series 4K enrichis.
"""
from __future__ import annotations

import tomllib

import pytest

from core import config as cfg_mod
from core import profiles as prof_mod


@pytest.fixture
def profils(tmp_path, monkeypatch):
    chemin = tmp_path / "profiles.toml"
    monkeypatch.setattr(prof_mod, "PROFILES_PATH", chemin)
    monkeypatch.setattr(prof_mod, "_illisible", None)
    monkeypatch.setattr(prof_mod, "_non_cree", None)
    monkeypatch.setattr(prof_mod, "MIGRER_PRESETS", True)
    return chemin


# Un profiles.toml de la v0.9.3.35 : Series sans japonais ni ASS gardé, Anime
# à côté, et un profil personnel.
_AVANT = '''[serie]
nom = "Series"
ass_to_srt = true
audio_languages = ["fre", "eng"]

[serie.niveaux.standard]
bitrate_1080p_kbps = 2500

[serie_4k]
nom = "Series 4K"
keep_4k = true
ass_to_srt = true
audio_languages = ["fre", "eng"]

[anime]
nom = "Anime"
ass_to_srt = true
ass_keep_original = true
audio_languages = ["fre", "jpn", "eng"]

[mon_profil]
audio_languages = ["fre"]
'''


def _relu(chemin):
    with chemin.open("rb") as fh:
        return tomllib.load(fh)


# ─── Les presets livrés ──────────────────────────────────────────────────────

def test_anime_n_est_plus_livre():
    assert "anime" not in prof_mod._profils_livres()
    assert "Anime" not in prof_mod.NOMS_LIVRES


@pytest.mark.parametrize("pid", ["serie", "serie_4k"])
def test_series_gardent_le_japonais_et_l_ass(pid):
    data = prof_mod._profils_livres()[pid].data
    assert data["audio_languages"] == ["fre", "jpn", "eng"]
    assert data["ass_to_srt"] is True and data["ass_keep_original"] is True


def test_series_et_series_4k_ne_different_que_par_la_4k():
    livres = prof_mod._profils_livres()
    serie, s4k = livres["serie"].data, livres["serie_4k"].data
    differences = {cle for cle in set(serie) | set(s4k) if serie.get(cle) != s4k.get(cle)}
    assert differences == {"nom", "keep_4k", "niveaux"}
    for niveau in prof_mod.NIVEAUX:
        sans_4k = {cle: val for cle, val in s4k["niveaux"][niveau].items()
                   if cle != "bitrate_4k_kbps"}
        assert sans_4k == serie["niveaux"][niveau]


def test_cle_ass_keep_original_controlee():
    prof_mod._corrigees.clear()
    propre = prof_mod._controler("p", {"ass_keep_original": "oui"})
    assert "ass_keep_original" not in propre
    assert prof_mod.corrigees() == ["p.ass_keep_original"]


# ─── Fusion d'Anime dans Series (IE-214) ─────────────────────────────────────

def test_fusion_retire_anime_et_enrichit_les_series(profils):
    profils.write_text(_AVANT, encoding="utf-8")
    profiles = prof_mod.load_all()
    copie, faite = prof_mod.fusionner_anime(profiles, [])
    assert faite is True
    assert copie == profils.with_name("profiles.toml.avant-fusion-anime")
    assert copie.read_text(encoding="utf-8") == _AVANT
    assert list(profiles) == ["serie", "serie_4k", "mon_profil"]
    for pid in ("serie", "serie_4k"):
        assert profiles[pid].data["audio_languages"] == ["fre", "jpn", "eng"]
        assert profiles[pid].data["ass_keep_original"] is True
    relu = _relu(profils)
    assert list(relu) == ["serie", "serie_4k", "mon_profil"]
    assert relu["serie"]["audio_languages"] == ["fre", "jpn", "eng"]
    assert relu["serie"]["niveaux"]["standard"]["bitrate_1080p_kbps"] == 2500
    assert relu["mon_profil"] == {"audio_languages": ["fre"]}


def test_langues_personnelles_gardees(profils):
    profils.write_text('[serie]\naudio_languages = ["ita", "fre"]\n', encoding="utf-8")
    profiles = prof_mod.load_all()
    prof_mod.fusionner_anime(profiles, [])
    assert profiles["serie"].data["audio_languages"] == ["ita", "fre", "jpn"]   # après fre


def test_japonais_deja_la_pas_double(profils):
    profils.write_text('[serie]\naudio_languages = ["jpn", "fre"]\n', encoding="utf-8")
    profiles = prof_mod.load_all()
    prof_mod.fusionner_anime(profiles, [])
    assert profiles["serie"].data["audio_languages"] == ["jpn", "fre"]


def test_sans_langues_le_defaut_plus_le_japonais(profils):
    """Clé absente = français et anglais (`decide_audio`)."""
    profils.write_text('[serie]\nass_to_srt = true\n', encoding="utf-8")
    profiles = prof_mod.load_all()
    prof_mod.fusionner_anime(profiles, [])
    assert profiles["serie"].data["audio_languages"] == ["fre", "jpn", "eng"]


def test_sans_francais_japonais_en_dernier(profils):
    profils.write_text('[serie]\naudio_languages = ["eng"]\n', encoding="utf-8")
    profiles = prof_mod.load_all()
    prof_mod.fusionner_anime(profiles, [])
    assert profiles["serie"].data["audio_languages"] == ["eng", "jpn"]


def test_series_supprimees_anime_seul_retire(profils):
    # Les niveaux d'Anime marquent un fichier déjà passé aux presets (IE-208).
    profils.write_text('[anime]\nass_to_srt = true\n\n[anime.niveaux.basic]\n'
                       'bitrate_1080p_kbps = 2000\n\n[mon_profil]\nkeep_4k = false\n',
                       encoding="utf-8")
    profiles = prof_mod.load_all()
    copie, faite = prof_mod.fusionner_anime(profiles, [])
    assert faite and copie is not None
    assert list(_relu(profils)) == ["mon_profil"]


def test_deja_faite_rien_n_est_touche(profils):
    profils.write_text(_AVANT, encoding="utf-8")
    profiles = prof_mod.load_all()
    assert prof_mod.fusionner_anime(profiles, [prof_mod.FUSION_ANIME]) == (None, False)
    assert "anime" in profiles and profils.read_text(encoding="utf-8") == _AVANT


def test_rien_a_changer_seulement_memorise(profils):
    """Installation neuve : le fichier livré porte déjà la fusion."""
    prof_mod.save_all(prof_mod._profils_livres())
    profiles = prof_mod.load_all()
    avant = profils.read_bytes()
    assert prof_mod.fusionner_anime(profiles, []) == (None, True)
    assert profils.read_bytes() == avant
    assert not profils.with_name("profiles.toml.avant-fusion-anime").exists()


def test_copie_jamais_ecrasee(profils):
    profils.write_text(_AVANT, encoding="utf-8")
    deja = profils.with_name("profiles.toml.avant-fusion-anime")
    deja.write_text("ancienne copie", encoding="utf-8")
    profiles = prof_mod.load_all()
    copie, faite = prof_mod.fusionner_anime(profiles, [])
    assert faite and copie.name == "profiles.toml.avant-fusion-anime.1"
    assert deja.read_text(encoding="utf-8") == "ancienne copie"


def test_copie_impossible_rien_n_est_fait(profils, monkeypatch):
    profils.write_text(_AVANT, encoding="utf-8")
    profiles = prof_mod.load_all()

    def refus(*_args, **_kwargs):
        raise PermissionError("verrouillé")
    monkeypatch.setattr(prof_mod.shutil, "copy2", refus)
    assert prof_mod.fusionner_anime(profiles, []) == (None, False)
    assert "anime" in profiles and profils.read_text(encoding="utf-8") == _AVANT


def test_ecriture_impossible_rien_n_est_memorise(profils, monkeypatch):
    profils.write_text(_AVANT, encoding="utf-8")
    profiles = prof_mod.load_all()

    def refus(_raw):
        raise PermissionError("verrouillé")
    monkeypatch.setattr(prof_mod, "_ecrire", refus)
    assert prof_mod.fusionner_anime(profiles, []) == (None, False)
    assert "anime" in profiles
    assert "jpn" not in profiles["serie"].data["audio_languages"]


def test_fichier_illisible_rien_n_est_fait(profils):
    profils.write_text("[serie\n", encoding="utf-8")
    profiles = prof_mod.load_all()
    assert prof_mod.illisible()
    assert prof_mod.fusionner_anime(profiles, []) == (None, False)


def test_fichiers_d_essai_jamais_touches(profils, monkeypatch):
    """Les tests coupent la migration : la fusion suit le même interrupteur."""
    profils.write_text(_AVANT, encoding="utf-8")
    profiles = prof_mod.load_all()
    monkeypatch.setattr(prof_mod, "MIGRER_PRESETS", False)
    assert prof_mod.fusionner_anime(profiles, []) == (None, False)


def test_config_memorise_les_migrations():
    assert cfg_mod._DEFAULTS["app"]["migrations_profils"] == []


# ─── Arrivée une fois d'un preset livré (IE-210) ─────────────────────────────
# Plus aucun preset n'attend d'être ajouté : le mécanisme est éprouvé avec un
# preset livré quelconque, absent du fichier.

def test_aucun_preset_en_attente():
    assert prof_mod.PRESETS_AJOUTES == ()


@pytest.fixture
def serie_4k_nouveau(monkeypatch):
    monkeypatch.setattr(prof_mod, "PRESETS_AJOUTES", ("serie_4k",))


def _fichier_sans_serie_4k():
    livres = prof_mod._profils_livres()
    prof_mod.save_all({pid: p for pid, p in livres.items() if pid != "serie_4k"})


def test_ajoute_une_fois_a_sa_place(profils, serie_4k_nouveau):
    _fichier_sans_serie_4k()
    profiles = prof_mod.load_all()
    ajoutes, proposes = prof_mod.ajouter_presets_nouveaux(profiles, [])
    assert ajoutes == ["serie_4k"] and proposes == ["serie_4k"]
    ordre = list(profiles)
    assert ordre.index("serie_4k") == ordre.index("serie") + 1
    assert list(_relu(profils)) == ordre


def test_deja_propose_ne_revient_pas(profils, serie_4k_nouveau):
    _fichier_sans_serie_4k()
    profiles = prof_mod.load_all()
    avant = profils.read_bytes()
    assert prof_mod.ajouter_presets_nouveaux(profiles, ["serie_4k"]) == ([], [])
    assert "serie_4k" not in profiles and profils.read_bytes() == avant


def test_deja_dans_le_fichier_seulement_memorise(profils, serie_4k_nouveau):
    prof_mod.save_all(prof_mod._profils_livres())
    profiles = prof_mod.load_all()
    avant = profils.read_bytes()
    assert prof_mod.ajouter_presets_nouveaux(profiles, []) == ([], ["serie_4k"])
    assert profils.read_bytes() == avant


def test_ajout_fichier_illisible_rien_n_est_fait(profils, serie_4k_nouveau):
    profils.write_text("[serie\n", encoding="utf-8")
    profiles = prof_mod.load_all()
    assert prof_mod.ajouter_presets_nouveaux(profiles, []) == ([], [])


def test_ajout_ecriture_impossible_rien_n_est_memorise(profils, monkeypatch, serie_4k_nouveau):
    _fichier_sans_serie_4k()
    profiles = prof_mod.load_all()

    def refus(_raw):
        raise PermissionError("verrouillé")
    monkeypatch.setattr(prof_mod, "_ecrire", refus)
    assert prof_mod.ajouter_presets_nouveaux(profiles, []) == ([], [])
    assert "serie_4k" not in profiles


def test_ajout_coupe_dans_les_tests(profils, monkeypatch, serie_4k_nouveau):
    _fichier_sans_serie_4k()
    profiles = prof_mod.load_all()
    monkeypatch.setattr(prof_mod, "MIGRER_PRESETS", False)
    assert prof_mod.ajouter_presets_nouveaux(profiles, []) == ([], [])


def test_config_memorise_les_presets_proposes():
    assert cfg_mod._DEFAULTS["app"]["presets_proposes"] == []

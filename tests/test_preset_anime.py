"""
tests/test_preset_anime.py — Preset Anime et arrivée d'un preset livré nouveau
(IE-210).

Décisions de l'utilisateur (2026-12-04) :
- débits du preset Série (banc `docs/determination-debit.fr.md` § 5) ;
- langues audio français, japonais, anglais ;
- un ASS de dialogue sort en SRT, par défaut, suivi de l'ASS d'origine ;
- un preset livré après le passage aux presets est ajouté **une fois** à un
  profiles.toml existant : supprimé ensuite, il ne revient pas.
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


def _fichier_sans_anime(chemin):
    """Un profiles.toml passé aux presets avant l'existence d'Anime."""
    livres = prof_mod._profils_livres()
    prof_mod.save_all({pid: p for pid, p in livres.items() if pid != "anime"})


# ─── Le preset livré ─────────────────────────────────────────────────────────

def test_anime_livre_apres_serie_4k():
    ids = list(prof_mod._profils_livres())
    assert ids.index("anime") == ids.index("serie_4k") + 1


def test_anime_reprend_serie_sauf_langues_et_ass():
    livres = prof_mod._profils_livres()
    serie, anime = livres["serie"].data, livres["anime"].data
    differences = {cle for cle in set(serie) | set(anime) if serie.get(cle) != anime.get(cle)}
    assert differences == {"nom", "audio_languages", "ass_keep_original"}
    assert anime["nom"] == "Anime"
    assert anime["audio_languages"] == ["fre", "jpn", "eng"]
    assert anime["ass_to_srt"] is True and anime["ass_keep_original"] is True


def test_anime_debits_du_banc():
    niv = prof_mod._profils_livres()["anime"].data["niveaux"]
    assert [niv[n]["bitrate_1080p_kbps"] for n in prof_mod.NIVEAUX] == [2000, 2500, 3500]
    assert [niv[n]["bitrate_720p_kbps"] for n in prof_mod.NIVEAUX] == [1500, 2000, 2500]


def test_nom_anime_traduit():
    assert "Anime" in prof_mod.NOMS_LIVRES


def test_cle_ass_keep_original_controlee():
    prof_mod._corrigees.clear()
    propre = prof_mod._controler("p", {"ass_keep_original": "oui"})
    assert "ass_keep_original" not in propre
    assert prof_mod.corrigees() == ["p.ass_keep_original"]


# ─── Arrivée une fois ────────────────────────────────────────────────────────

def test_ajoute_une_fois_a_sa_place(profils):
    _fichier_sans_anime(profils)
    profiles = prof_mod.load_all()
    ajoutes, proposes = prof_mod.ajouter_presets_nouveaux(profiles, [])
    assert ajoutes == ["anime"] and proposes == ["anime"]
    ordre = list(profiles)
    assert ordre.index("anime") == ordre.index("serie_4k") + 1
    with profils.open("rb") as fh:
        ecrit = list(tomllib.load(fh))
    assert ecrit == ordre


def test_deja_propose_ne_revient_pas(profils):
    _fichier_sans_anime(profils)
    profiles = prof_mod.load_all()
    avant = profils.read_bytes()
    assert prof_mod.ajouter_presets_nouveaux(profiles, ["anime"]) == ([], [])
    assert "anime" not in profiles and profils.read_bytes() == avant


def test_deja_dans_le_fichier_seulement_memorise(profils):
    prof_mod.save_all(prof_mod._profils_livres())
    profiles = prof_mod.load_all()
    avant = profils.read_bytes()
    assert prof_mod.ajouter_presets_nouveaux(profiles, []) == ([], ["anime"])
    assert profils.read_bytes() == avant


def test_fichier_illisible_rien_n_est_fait(profils):
    profils.write_text("[serie\n", encoding="utf-8")
    profiles = prof_mod.load_all()
    assert prof_mod.illisible()
    assert prof_mod.ajouter_presets_nouveaux(profiles, []) == ([], [])


def test_ecriture_impossible_rien_n_est_memorise(profils, monkeypatch):
    _fichier_sans_anime(profils)
    profiles = prof_mod.load_all()

    def refus(_raw):
        raise PermissionError("verrouillé")
    monkeypatch.setattr(prof_mod, "_ecrire", refus)
    assert prof_mod.ajouter_presets_nouveaux(profiles, []) == ([], [])
    assert "anime" not in profiles


def test_fichiers_d_essai_jamais_touches(profils, monkeypatch):
    """Les tests coupent la migration : l'ajout suit le même interrupteur."""
    _fichier_sans_anime(profils)
    profiles = prof_mod.load_all()
    monkeypatch.setattr(prof_mod, "MIGRER_PRESETS", False)
    assert prof_mod.ajouter_presets_nouveaux(profiles, []) == ([], [])


def test_config_memorise_les_presets_proposes():
    assert cfg_mod._DEFAULTS["app"]["presets_proposes"] == []

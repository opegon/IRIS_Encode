"""
tests/test_choix_session.py — Choix au lancement dans l'interface (IE-208,
`conception_presets_2026-11-29.md` § 6).

Niveau (`N`), agrandissement (`G`), suppression (`X`, confirmée) : réglages
de session, jamais écrits. Tout écran qui décide reçoit le profil effectif.
"""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from core import config as cfg_mod
from core import profiles as prof_mod

RACINE = Path(__file__).resolve().parent.parent


@pytest.fixture
def bac(tmp_path, monkeypatch):
    """Les presets livrés comme fichier de l'utilisateur, à part."""
    monkeypatch.setattr(cfg_mod, "CONFIG_PATH", tmp_path / "config.toml")
    monkeypatch.setattr(prof_mod, "PROFILES_PATH", tmp_path / "profiles.toml")
    (tmp_path / "profiles.toml").write_bytes(prof_mod.PROFILS_LIVRES_PATH.read_bytes())
    (tmp_path / "films").mkdir()
    return tmp_path


def _app():
    from tui.app import IrisEncodeApp
    return IrisEncodeApp(Path.cwd())


# ─── L'application ────────────────────────────────────────────────────────────

def test_demarrage_sur_film_1080p_niveau_standard(bac):
    app = _app()
    assert app.active_profile_id == "film_1080p"
    assert app.reglages.niveau == "standard"
    assert app.profil_actif().get("bitrate_1080p_kbps") == 3500


def test_profil_actif_suit_la_session(bac):
    app = _app()
    app.reglages.niveau = "high"
    app.reglages.supprimer = True
    p = app.profil_actif()
    assert (p.get("bitrate_1080p_kbps"), p.get("delete_source")) == (5000, True)
    assert app.profils_effectifs()["serie"].get("delete_source") is True


def test_changer_de_preset_vide_les_surcharges(bac):
    app = _app()
    app.reglages.surcharges = {"bitrate_1080p_kbps": 2800}
    app.reglages.niveau = "high"
    app.active_profile_id = "serie"
    assert app.reglages.surcharges == {}
    assert app.reglages.niveau == "high", "le niveau, lui, reste"


def test_surcharges_reservees_au_preset_actif(bac):
    """Revue IE-208 I2 : des options réglées pour un preset n'ont pas de sens
    sur un autre — ni au F4, ni au choix d'un profil par fichier."""
    app = _app()
    app.reglages.surcharges = {"bitrate_1080p_kbps": 2200}
    assert app.profil_actif().get("bitrate_1080p_kbps") == 2200
    assert app.profil_effectif_de("serie").get("bitrate_1080p_kbps") == 2500
    assert app.profils_effectifs()["serie"].get("bitrate_1080p_kbps") == 2500


def test_rien_de_la_session_n_est_ecrit(bac):
    app = _app()
    app.reglages.supprimer = True
    app.active_profile_id = "serie"
    texte = cfg_mod.CONFIG_PATH.read_text(encoding="utf-8")
    assert "supprimer" not in texte and "niveau" not in texte


def test_profil_par_fichier_recoit_la_session():
    """L'écran des pistes passe par le profil effectif, pas le preset brut."""
    texte = (RACINE / "tui" / "screens" / "tracks.py").read_text(encoding="utf-8")
    assert "profil_effectif_de(pid)" in texte
    assert "profiles[pid]" not in texte


# ─── L'accueil ────────────────────────────────────────────────────────────────

async def _accueil(dossier: Path, scenario, pid: str = "film_1080p"):
    from tui.app import IrisEncodeApp
    from tui.screens.browser import BrowserScreen
    app = IrisEncodeApp(start_path=dossier)
    app._active_profile_id = pid
    async with app.run_test(size=(180, 40)) as pilot:
        await pilot.pause(0.5)
        ecran = BrowserScreen(dossier, start_virtual=False)
        app.push_screen(ecran)
        await pilot.pause(1.0)
        return await scenario(app, ecran, pilot)


def _barre(ecran) -> str:
    from textual.widgets import Static
    return str(ecran.query_one("#profile-bar", Static).render())


def test_touche_niveau_fait_tourner(bac):
    async def scenario(app, ecran, pilot):
        vus = []
        for _i in range(3):
            await pilot.press("n")
            await pilot.pause(0.2)
            vus.append((app.reglages.niveau, "high" in _barre(ecran) or
                        app.reglages.niveau not in ("high",)))
        return [n for n, _ in vus], _barre(ecran)

    niveaux, barre = asyncio.run(_accueil(bac / "films", scenario))
    assert niveaux == ["high", "basic", "standard"]
    assert "standard" in barre and "3500k" in barre


def test_niveau_sur_profil_sans_niveaux_sans_effet(bac):
    async def scenario(app, ecran, pilot):
        await pilot.press("n")
        await pilot.pause(0.2)
        return app.reglages.niveau, _barre(ecran)

    niveau, barre = asyncio.run(_accueil(bac / "films", scenario, pid="video_basic"))
    assert niveau == "standard"
    assert "Video Basic" in barre and "—" in barre


def test_suppression_demande_confirmation(bac):
    from tui.screens.confirm import ConfirmModal

    async def scenario(app, ecran, pilot):
        await pilot.press("x")
        await pilot.pause(0.3)
        modale = isinstance(app.screen, ConfirmModal)
        await pilot.press("escape")
        await pilot.pause(0.3)
        return modale, app.reglages.supprimer

    modale, supprimer = asyncio.run(_accueil(bac / "films", scenario))
    assert modale and supprimer is False


def test_choix_de_session_invalide_le_scan_recursif_garde(bac):
    """Revue IE-208 I1 : un scan récursif gardé portait les choix d'avant —
    la suppression coupée entre-temps supprimait quand même."""
    async def scenario(app, ecran, pilot):
        ecran._recursif_pret = (bac / "films", app.active_profile_id, ["decisions"])
        await pilot.press("ctrl+u")
        await pilot.pause(0.2)
        apres_agrandir = ecran._recursif_pret
        ecran._recursif_pret = (bac / "films", app.active_profile_id, ["decisions"])
        await pilot.press("n")
        await pilot.pause(0.2)
        return apres_agrandir, ecran._recursif_pret

    agrandir, niveau = asyncio.run(_accueil(bac / "films", scenario))
    assert agrandir is None and niveau is None


def test_options_remises_au_preset_retirent_la_surcharge(bac, monkeypatch):
    """Revue IE-208 I3 : le formulaire rendu sans écart doit vider les
    surcharges, pas les laisser en place."""
    async def scenario(app, ecran, pilot):
        app.wizard_mode = False
        app.reglages.surcharges = {"bitrate_1080p_kbps": 2200}

        def pousser(_ecran, rappel=None):
            rappel({})                       # Ctrl+S, aucune différence
        monkeypatch.setattr(app, "push_screen", pousser)
        ecran.action_options_session()
        return dict(app.reglages.surcharges)

    assert asyncio.run(_accueil(bac / "films", scenario)) == {}


def test_barre_signale_la_suppression_et_l_agrandissement(bac):
    async def scenario(app, ecran, pilot):
        app.reglages.supprimer = True
        await pilot.press("ctrl+u")
        await pilot.pause(0.2)
        return app.reglages.agrandir, _barre(ecran)

    agrandir, barre = asyncio.run(_accueil(bac / "films", scenario))
    assert agrandir is True
    assert "⚠" in barre
    assert "Film 1080p" in barre

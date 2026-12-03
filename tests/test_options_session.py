"""
tests/test_options_session.py — Options du preset pour la session, en mode
manuel (IE-208, `conception_presets_2026-11-29.md` § 6, « Mode manuel »).

`B` ouvre le formulaire du preset au niveau de la session ; valider pose les
différences comme surcharges de la session, sans rien écrire ; « Enregistrer
comme profil » (`ctrl+n`) en fait un profil, sans les choix de session.
"""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from core import config as cfg_mod
from core import profiles as prof_mod


@pytest.fixture
def bac(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg_mod, "CONFIG_PATH", tmp_path / "config.toml")
    monkeypatch.setattr(prof_mod, "PROFILES_PATH", tmp_path / "profiles.toml")
    (tmp_path / "profiles.toml").write_bytes(prof_mod.PROFILS_LIVRES_PATH.read_bytes())
    (tmp_path / "films").mkdir()
    return tmp_path


def test_differences_ne_garde_que_le_modifie():
    from tui.screens.options_session import differences
    assert differences({"a": 1, "b": [1, 2], "c": 3},
                       {"a": 1, "b": [1, 3], "c": 3, "d": 4}) == {"b": [1, 3], "d": 4}


async def _accueil(dossier: Path, scenario, manuel: bool = True):
    from tui.app import IrisEncodeApp
    from tui.screens.browser import BrowserScreen
    app = IrisEncodeApp(start_path=dossier)
    app.wizard_mode = not manuel
    async with app.run_test(size=(180, 50)) as pilot:
        await pilot.pause(0.5)
        app.push_screen(BrowserScreen(dossier, start_virtual=False))
        await pilot.pause(1.0)
        return await scenario(app, app.screen, pilot)


async def _ouvrir_et_regler(app, pilot, valeur: int = 2200):
    from textual.widgets import Select
    await pilot.press("b")
    await pilot.pause(0.4)
    modale = app.screen
    champ = modale.query_one("#field-1080p", Select)
    champ.value = valeur
    champ.focus()
    await pilot.pause(0.1)
    return modale


def test_touche_absente_en_assistant(bac):
    from tui.screens.options_session import OptionsSessionScreen

    async def scenario(app, ecran, pilot):
        await pilot.press("b")
        await pilot.pause(0.3)
        return isinstance(app.screen, OptionsSessionScreen)

    assert asyncio.run(_accueil(bac / "films", scenario, manuel=False)) is False


def test_valider_pose_les_surcharges(bac):
    async def scenario(app, ecran, pilot):
        await _ouvrir_et_regler(app, pilot)
        await pilot.press("ctrl+s")
        await pilot.pause(0.4)
        return (dict(app.reglages.surcharges),
                app.profil_actif().get("bitrate_1080p_kbps"), str(
                    ecran.query_one("#profile-bar").render()))

    surcharges, debit, barre = asyncio.run(_accueil(bac / "films", scenario))
    assert surcharges == {"bitrate_1080p_kbps": 2200}
    assert debit == 2200
    assert "✎" in barre
    assert "2200" not in (bac / "profiles.toml").read_text(encoding="utf-8")


def test_annuler_ne_change_rien(bac):
    async def scenario(app, ecran, pilot):
        await _ouvrir_et_regler(app, pilot)
        await pilot.press("escape")
        await pilot.pause(0.4)
        return dict(app.reglages.surcharges)

    assert asyncio.run(_accueil(bac / "films", scenario)) == {}


def test_enregistrer_comme_profil_ecrit_sans_suppression(bac):
    from textual.widgets import Input

    async def scenario(app, ecran, pilot):
        app.reglages.supprimer = True
        app.reglages.agrandir = True
        modale = await _ouvrir_et_regler(app, pilot)
        modale.query_one("#nouveau-id", Input).value = "mon_film"
        await pilot.press("ctrl+n")
        await pilot.pause(0.4)
        return app.active_profile_id

    actif = asyncio.run(_accueil(bac / "films", scenario))
    p = prof_mod.load_all()["mon_film"].data
    assert p["bitrate_1080p_kbps"] == 2200
    assert "delete_source" not in p and "upscale" not in p and "niveaux" not in p
    assert actif == "mon_film"


def test_enregistrer_refuse_un_id_pris(bac):
    from textual.widgets import Input

    async def scenario(app, ecran, pilot):
        modale = await _ouvrir_et_regler(app, pilot)
        modale.query_one("#nouveau-id", Input).value = "serie"
        await pilot.press("ctrl+n")
        await pilot.pause(0.4)
        return app.screen is modale

    assert asyncio.run(_accueil(bac / "films", scenario)) is True
    assert prof_mod.load_all()["serie"].a_niveaux

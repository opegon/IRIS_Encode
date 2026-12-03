"""
tests/test_reporter_saisie.py — Éditer un preset à niveaux (IE-208, arbitrage
du plan, tâche 4).

Le formulaire de gestion montre le preset au niveau de la session ; à
l'enregistrement, chaque valeur retourne à sa place : dans la table du niveau
si elle y figure, à plat sinon. `niveaux` et `nom` sont gardés. Sans cela, un
débit saisi à plat serait aussitôt recouvert par celui du niveau.
"""
from __future__ import annotations

from core import profiles as prof_mod
from core.profiles import Profile


def _preset() -> Profile:
    return Profile(id="serie", data={
        "nom": "Série", "audio_codec": "ac3", "keep_4k": False,
        "niveaux": {
            "basic":    {"bitrate_1080p_kbps": 2000},
            "standard": {"bitrate_1080p_kbps": 2500},
            "high":     {"bitrate_1080p_kbps": 3500},
        },
    })


def test_vue_niveau_a_plat_sans_choix_de_session():
    vue = prof_mod.vue_niveau(_preset(), "high")
    assert vue["bitrate_1080p_kbps"] == 3500 and vue["audio_codec"] == "ac3"
    assert "niveaux" not in vue
    assert "delete_source" not in vue and "upscale" not in vue


def test_valeur_de_niveau_retourne_dans_son_niveau():
    p = prof_mod.reporter_saisie(_preset(), "high",
                                 {"bitrate_1080p_kbps": 4000, "audio_codec": "ac3"})
    niv = p.data["niveaux"]
    assert niv["high"]["bitrate_1080p_kbps"] == 4000
    assert niv["standard"]["bitrate_1080p_kbps"] == 2500, "les autres niveaux restent"
    assert "bitrate_1080p_kbps" not in p.data


def test_valeur_commune_reste_a_plat():
    p = prof_mod.reporter_saisie(_preset(), "standard",
                                 {"bitrate_1080p_kbps": 2500, "audio_codec": "eac3"})
    assert p.data["audio_codec"] == "eac3"
    assert p.data["nom"] == "Série"


def test_choix_de_session_jamais_enregistres():
    p = prof_mod.reporter_saisie(_preset(), "standard",
                                 {"delete_source": True, "upscale": True})
    assert "delete_source" not in p.data and "upscale" not in p.data


def test_preset_d_origine_intact():
    preset = _preset()
    prof_mod.reporter_saisie(preset, "high", {"bitrate_1080p_kbps": 9000})
    assert preset.data["niveaux"]["high"]["bitrate_1080p_kbps"] == 3500


def _gestion(tmp_path, monkeypatch, touche: str, saisie: str, niveau: str = "high"):
    """F5 sur `film_1080p` au niveau donné : édite (`e`) ou copie (`c`),
    choisit 2200k en 1080p, enregistre. Rend les profils relus, la valeur
    affichée au chargement et la présence des champs de session."""
    import asyncio

    from textual.widgets import DataTable, Select

    from core import config as cfg_mod
    from tui.app import IrisEncodeApp
    from tui.screens.config import ConfigScreen

    monkeypatch.setattr(cfg_mod, "CONFIG_PATH", tmp_path / "config.toml")
    monkeypatch.setattr(prof_mod, "PROFILES_PATH", tmp_path / "profiles.toml")
    (tmp_path / "profiles.toml").write_bytes(prof_mod.PROFILS_LIVRES_PATH.read_bytes())

    async def _run():
        app = IrisEncodeApp(start_path=tmp_path)
        app.reglages.niveau = niveau
        async with app.run_test(size=(160, 50)) as pilot:
            await pilot.pause(0.5)
            app.push_screen(ConfigScreen())
            await pilot.pause(0.3)
            ecran = app.screen
            ecran.query_one(DataTable).move_cursor(row=list(app.profiles).index("film_1080p"))
            await pilot.press(touche)
            await pilot.pause(0.3)
            champ = ecran.query_one("#field-1080p", Select)
            affiche = champ.value
            session = [bool(ecran.query(w)) for w in ("#field-delsrc", "#field-upscale")]
            champ.value = 2200
            champ.focus()
            await pilot.pause(0.1)
            await pilot.press(saisie)
            await pilot.pause(0.3)
            from textual.widgets import Static
            assert not str(ecran.query_one("#form-error", Static).render()).strip()
            return affiche, session

    affiche, session = asyncio.run(_run())
    return prof_mod.load_all(), affiche, session


def test_gestion_edite_le_niveau_de_la_session(tmp_path, monkeypatch):
    profils, affiche, session = _gestion(tmp_path, monkeypatch, "e", "ctrl+s")
    assert affiche == 5000, "le formulaire montre le niveau high"
    niv = profils["film_1080p"].data["niveaux"]
    assert niv["high"]["bitrate_1080p_kbps"] == 2200
    assert niv["standard"]["bitrate_1080p_kbps"] == 3500
    assert profils["film_1080p"].data["nom"] == "Movie 1080p"
    assert session == [False, False], "suppression et agrandissement : choix de session"
    assert "delete_source" not in profils["film_1080p"].data


def test_copie_d_un_preset_part_du_niveau(tmp_path, monkeypatch):
    profils, affiche, _ = _gestion(tmp_path, monkeypatch, "c", "ctrl+s", niveau="basic")
    assert affiche == 2000, "le niveau basic"
    copie = profils["film_1080p_copie"].data
    assert copie["bitrate_1080p_kbps"] == 2200 and "niveaux" not in copie
    assert copie["audio_languages"] == profils["film_1080p"].data["audio_languages"]


def test_profil_sans_niveaux_tout_a_plat():
    p = prof_mod.reporter_saisie(Profile(id="perso", data={"nom": "Perso"}),
                                 "standard", {"bitrate_1080p_kbps": 2800})
    assert p.data == {"nom": "Perso", "bitrate_1080p_kbps": 2800}

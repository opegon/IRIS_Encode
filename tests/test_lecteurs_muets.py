"""Un lecteur réseau qui ne répond pas ne retient ni la liste ni les autres (IE-221).

VPN coupé, chaque lettre attendait son délai l'une après l'autre : l'accueil
restait vide plus d'une minute.
"""
from __future__ import annotations

import asyncio
import threading
import time
from pathlib import Path

from rich.text import Text
from textual.widgets import DataTable


def test_un_lecteur_reseau_est_liste_sans_etre_interroge(monkeypatch):
    from tui.widgets import file_tree

    def racine(lettre: str) -> str:
        return lettre + chr(58) + "\\"
    interroges = []

    def isdir(chemin) -> bool:
        interroges.append(str(chemin))
        return str(chemin) == racine("C")
    monkeypatch.setattr(file_tree.sys, "platform", "win32")
    monkeypatch.setattr(file_tree.os.path, "isdir", isdir)
    monkeypatch.setattr(file_tree, "est_reseau",
                        lambda chemin: str(chemin) == racine("K"), raising=False)
    volumes = [str(vol) for vol in file_tree.list_volumes()]
    assert racine("K") not in interroges
    assert volumes == [racine("C"), racine("K")]


def test_un_lecteur_muet_ne_retient_ni_la_liste_ni_les_autres(tmp_path, monkeypatch):
    from core import config as cfg_mod
    from tui.app import IrisEncodeApp
    from tui.screens import browser
    from tui.widgets import file_tree

    local, muet, vivant = (tmp_path / nom for nom in ("local", "muet", "vivant"))
    reponse = threading.Event()

    def mesurer(volume: Path):
        if volume == muet:
            reponse.wait(30)
        return tuple(Text(f"{volume.name}{rang}") for rang in range(3))
    monkeypatch.setattr(file_tree, "list_volumes", lambda: [local, muet, vivant])
    monkeypatch.setattr(browser, "_cellules_volume", mesurer)
    monkeypatch.setattr(browser, "est_reseau",
                        lambda chemin: chemin in (muet, vivant), raising=False)
    monkeypatch.setattr(cfg_mod, "save", lambda *args, **kwargs: None)

    async def releve():
        app = IrisEncodeApp()
        async with app.run_test(size=(160, 40)) as pilot:
            def libres() -> list[str]:
                table = app.screen.query_one(DataTable)
                return [str(table.get_row_at(rang)[1])
                        for rang in range(table.row_count)][:3]

            async def attendre(voulu: list[str]) -> list[str]:
                fin = time.monotonic() + 6
                while libres() != voulu and time.monotonic() < fin:
                    await pilot.pause(0.05)
                return libres()
            avant = await attendre(["local0", "…", "vivant0"])
            reponse.set()
            apres = await attendre(["local0", "muet0", "vivant0"])
        return avant, apres

    try:
        avant, apres = asyncio.run(releve())
    finally:
        reponse.set()
    assert avant == ["local0", "…", "vivant0"]
    assert apres == ["local0", "muet0", "vivant0"]


def test_quitter_n_attend_pas_un_lecteur_muet(tmp_path, monkeypatch):
    from core import config as cfg_mod
    from tui.app import IrisEncodeApp
    from tui.screens import browser
    from tui.widgets import file_tree

    interroge, reponse = threading.Event(), threading.Event()

    def mesurer(volume: Path):
        interroge.set()
        reponse.wait(12)
        return (Text("x"),) * 3
    monkeypatch.setattr(file_tree, "list_volumes", lambda: [tmp_path])
    monkeypatch.setattr(browser, "_cellules_volume", mesurer)
    monkeypatch.setattr(browser, "est_reseau", lambda chemin: True, raising=False)
    monkeypatch.setattr(cfg_mod, "save", lambda *args, **kwargs: None)

    async def ouvrir_puis_quitter():
        app = IrisEncodeApp()
        async with app.run_test(size=(160, 40)) as pilot:
            while not interroge.is_set():
                await pilot.pause(0.05)
            return time.monotonic()

    try:
        depart = asyncio.run(ouvrir_puis_quitter())
        duree = time.monotonic() - depart
    finally:
        reponse.set()
    assert duree < 6

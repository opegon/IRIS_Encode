"""
tests/test_sortie_encours.py — IE-232 : une sortie ne prend son nom qu'une fois
finie et contrôlée.

Une session coupée pendant un encodage laissait un MP4 sans index sous le nom
d'une sortie réussie ; Jellyfin l'indexait, et le réessai écrivait un `(2)`.
"""
from __future__ import annotations

import asyncio
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from core import decision
from core.decision import fichier_encours, resoudre_sorties
from core.scanner import deja_produit
from tests.test_arret_encodage import _App, _dec, _FauxFfmpeg, faux  # noqa: F401
from tui.screens import run as run_mod
from tui.screens.run import FileState, RunScreen


@pytest.fixture(autouse=True)
def _audio_present(monkeypatch):
    monkeypatch.setattr(run_mod, "pistes_audio_vides", lambda *_: [])


def _derouler(tmp_path: Path, pendant=lambda sortie: None):
    """Encode `Film.mkv`, source à supprimer. `pendant` agit en cours de route.
    Rend (statut, sortie visée au départ, ce qu'il y avait pendant)."""
    dec = _dec(tmp_path / "Film.mkv")
    dec.delete_source_override = True

    async def _run():
        app = _App([dec])
        async with app.run_test() as pilot:
            await pilot.pause(0.5)
            statut = app.lot.statuts[0]
            visee = statut.decision.output_path
            avant = {p.name for p in tmp_path.iterdir()}
            pendant(visee)
            _FauxFfmpeg.lances[0].finir()
            for _i in range(30):
                await pilot.pause(0.1)
                if app.lot.termine:
                    break
            return statut, visee, avant
    return asyncio.run(_run())


def test_pendant_l_encodage_seul_le_nom_provisoire_existe(faux, tmp_path):
    statut, sortie, avant = _derouler(tmp_path)
    assert avant == {"Film.mkv", "Film.hevc-iris.iris_encours.mp4"}
    assert statut.state == FileState.SUCCESS
    assert {p.name for p in tmp_path.iterdir()} == {sortie.name}


def test_le_reste_d_une_coupure_n_est_ni_une_source_ni_un_nom_pris(tmp_path):
    dec = _dec(tmp_path / "Film.mkv")
    reste = fichier_encours(dec.output_path)
    reste.write_bytes(b"tronque")
    assert deja_produit(reste.stem)
    resoudre_sorties([dec])
    assert dec.output_path.name == "Film.hevc-iris.mp4", "le réessai prend un (2)"


@pytest.mark.skipif(sys.platform != "win32", reason="verrou propre à Windows")
def test_un_provisoire_en_cours_d_ecriture_ailleurs_est_laisse(tmp_path):
    """Un second IRIS sur la même source n'écrit pas dans le fichier du premier."""
    dec = _dec(tmp_path / "Film.mkv")
    with fichier_encours(dec.output_path).open("wb"):
        resoudre_sorties([dec])
    assert dec.output_path.name == "Film.hevc-iris(2).mp4"


def test_renommage_impossible_tout_est_garde(faux, tmp_path, monkeypatch):
    """La sortie, complète, n'est pas jetée, et la source ne part pas."""
    monkeypatch.setattr(decision, "_ESSAIS_NOM", 1)
    vrai = Path.rename

    def _refus(fichier, cible):
        if Path(cible).name == "Film.hevc-iris.mp4":
            raise PermissionError(13, "occupé")
        return vrai(fichier, cible)
    monkeypatch.setattr(Path, "rename", _refus)

    statut, sortie, _avant = _derouler(tmp_path)
    assert statut.state == FileState.ERROR
    assert fichier_encours(sortie).name in statut.last_line
    assert fichier_encours(sortie).exists() and (tmp_path / "Film.mkv").exists()


def test_un_fichier_apparu_entre_temps_n_est_pas_ecrase(faux, tmp_path):
    statut, sortie, _avant = _derouler(
        tmp_path, lambda visee: visee.write_bytes(b"un autre"))
    assert statut.state == FileState.SUCCESS
    assert sortie.read_bytes() == b"un autre"
    assert statut.decision.output_path.name == "Film.hevc-iris(2).mp4"
    assert statut.decision.output_path.read_bytes() == b"partiel"


def test_les_annexes_du_nom_provisoire_partent(faux, tmp_path):
    """Jellyfin a pu indexer le fichier pendant l'encodage."""
    def _jellyfin(visee):
        fichier_encours(visee).with_suffix(".nfo").write_bytes(b"<movie/>")
    statut, sortie, _avant = _derouler(tmp_path, _jellyfin)
    assert statut.state == FileState.SUCCESS
    assert {p.name for p in tmp_path.iterdir()} == {sortie.name}


# ─── Mux seul (`F3`) et jonction ──────────────────────────────────────────────

class _FauxMkvmerge:
    """Écrit sa sortie, puis laisse la main au test avant de finir."""
    code, pendant, errors = 0, staticmethod(lambda sortie: None), []

    def __init__(self, cmd):
        self.sortie = Path(cmd[cmd.index("-o") + 1])

    def start(self):
        self.sortie.write_bytes(b"mkv")

    def iter_progress(self):
        self.pendant(self.sortie)
        yield "", 50

    def wait(self): return self.code
    def terminate(self): pass


def _ecran(genre, tmp_path, monkeypatch):
    from core import scanner
    from tests.test_sorties_protegees import _dec_mux
    from tui.screens import join, mux_run

    module = {"mux": mux_run, "jonction": join}[genre]
    monkeypatch.setattr(module, "MuxProcess", _FauxMkvmerge)
    infos = [_dec(tmp_path / f"Film part{nn}.mkv").info for nn in (1, 2)]
    # Construit ailleurs : `_dec` écrit un fichier vide à l'endroit donné.
    relu = _dec(tmp_path / "relu.mkv").info
    monkeypatch.setattr(scanner, "scan", lambda chemin: replace(relu, path=chemin))
    monkeypatch.setattr(scanner, "analyser_entrelacement", lambda info: None)
    if genre == "jonction":
        return join.JoinScreen(infos)
    monkeypatch.setattr(mux_run, "build_mux_command",
                        lambda source, pistes, sortie: ["mkvmerge", "-o", str(sortie)])
    return mux_run.MuxScreen(_dec_mux(tmp_path / "Film.mkv"))


def _jouer(genre, ecran):
    """Déroule le mux ou la jonction ; rend le texte d'état affiché."""
    from textual.app import App
    from textual.widgets import Static

    async def _run():
        app = App()
        async with app.run_test() as pilot:
            app.push_screen(ecran)
            await pilot.pause(0.2)
            if genre == "jonction":
                ecran.action_coller()
            for _i in range(50):
                await pilot.pause(0.1)
                if ecran._done:
                    break
            await pilot.pause(0.2)
            etat = "#mux-state" if genre == "mux" else "#join-state"
            return str(ecran.query_one(etat, Static).render())
    return asyncio.run(_run())


_NOMS = {"mux": "Film.mux-iris", "jonction": "Film.join-iris"}
deux_ecrans = pytest.mark.parametrize("genre", ["mux", "jonction"])


@deux_ecrans
def test_mkvmerge_ecrit_sous_le_nom_provisoire(genre, tmp_path, monkeypatch):
    nom, vus = _NOMS[genre], []
    monkeypatch.setattr(_FauxMkvmerge, "pendant", staticmethod(
        lambda sortie: vus.append({p.name for p in tmp_path.glob("*iris*")})))
    ecran = _ecran(genre, tmp_path, monkeypatch)
    _jouer(genre, ecran)
    assert vus == [{f"{nom}.iris_encours.mkv"}]
    assert ecran._ok
    assert {p.name for p in tmp_path.glob("*iris*")} == {f"{nom}.mkv"}


@deux_ecrans
def test_mkvmerge_en_echec_ne_laisse_rien(genre, tmp_path, monkeypatch):
    monkeypatch.setattr(_FauxMkvmerge, "code", 2)
    ecran = _ecran(genre, tmp_path, monkeypatch)
    _jouer(genre, ecran)
    assert not ecran._ok
    assert not list(tmp_path.glob("*iris*"))


@deux_ecrans
def test_mkvmerge_arrete_efface_le_provisoire(genre, tmp_path, monkeypatch):
    ecran = _ecran(genre, tmp_path, monkeypatch)
    ecran._process = _FauxMkvmerge(["-o", str(fichier_encours(ecran._output))])
    ecran._process.start()
    ecran._interrompre()
    assert not list(tmp_path.glob("*iris*"))


@deux_ecrans
def test_mkvmerge_n_ecrase_pas_un_fichier_apparu(genre, tmp_path, monkeypatch):
    nom = _NOMS[genre]
    monkeypatch.setattr(_FauxMkvmerge, "pendant", staticmethod(
        lambda sortie: (tmp_path / f"{nom}.mkv").write_bytes(b"un autre")))
    ecran = _ecran(genre, tmp_path, monkeypatch)
    etat = _jouer(genre, ecran)
    assert ecran._ok and f"{nom}(2).mkv" in etat
    assert (tmp_path / f"{nom}.mkv").read_bytes() == b"un autre"
    assert (tmp_path / f"{nom}(2).mkv").read_bytes() == b"mkv"


@deux_ecrans
def test_mkvmerge_renommage_impossible_sortie_gardee(genre, tmp_path, monkeypatch):
    nom, vrai = _NOMS[genre], Path.rename
    monkeypatch.setattr(decision, "_ESSAIS_NOM", 1)

    def _refus(fichier, cible):
        if Path(cible).name == f"{nom}.mkv":
            raise PermissionError(13, "occupé")
        return vrai(fichier, cible)
    monkeypatch.setattr(Path, "rename", _refus)
    ecran = _ecran(genre, tmp_path, monkeypatch)
    etat = _jouer(genre, ecran)
    assert not ecran._ok and f"{nom}.iris_encours.mkv" in etat.replace("\n", "")
    assert (tmp_path / f"{nom}.iris_encours.mkv").read_bytes() == b"mkv"


@pytest.mark.skipif(sys.platform != "win32", reason="verrou propre à Windows")
@deux_ecrans
def test_mkvmerge_laisse_le_provisoire_d_un_autre(genre, tmp_path, monkeypatch):
    """Le mux prend un autre nom ; la jonction, qui n'en a qu'un, refuse."""
    nom = _NOMS[genre]
    autre = tmp_path / f"{nom}.iris_encours.mkv"
    with autre.open("wb") as flux:
        flux.write(b"en cours ailleurs")
        flux.flush()
        ecran = _ecran(genre, tmp_path, monkeypatch)
        if genre == "mux":
            assert ecran._output.name == f"{nom}(2).mkv"
        else:
            from textual.app import App

            async def _run():
                app = App()
                async with app.run_test() as pilot:
                    app.push_screen(ecran)
                    await pilot.pause(0.2)
                    ecran.action_coller()
                    await pilot.pause(0.3)
            asyncio.run(_run())
            assert not ecran._lance
    assert autre.read_bytes() == b"en cours ailleurs"

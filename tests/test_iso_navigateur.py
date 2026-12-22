"""
tests/test_iso_navigateur.py — Un `.iso` dans le navigateur (IE-224).

`↵` ouvre l'image : un DVD sur place, un Blu-ray une fois monté. Rien n'est
monté ici ; `iso.monter` rend un dossier fabriqué.
"""
from __future__ import annotations

import asyncio
import threading
from pathlib import Path

import pytest

from core import dvd, iso as iso_mod
from core.i18n import N_, ErreurAffichable
from core.scanner import VideoInfo
from tests.test_bluray import _clip_clair, _disque, _mpls
from tests.test_dvd import _dvd, _temps, _vmg, _vts
from tests.test_iso import iso_de
from tui.widgets.file_tree import FileNavigator


@pytest.fixture
def films(tmp_path) -> Path:
    """Un dossier : un DVD en `.iso`, un Blu-ray en `.ISO`, une vidéo."""
    source = _dvd(tmp_path / "source", _vmg([(1, 1, 26), (1, 2, 3)]),
                  {1: _vts([[1], [2]], [_temps(6572), _temps(600)])})
    dossier = tmp_path / "Films"
    dossier.mkdir()
    iso_de(source, dossier / "Concert.iso")
    (dossier / "Autre.ISO").write_bytes(b"\0" * 70_000)
    (dossier / "video.mkv").write_bytes(b"")
    (dossier / "rip.iso").mkdir()
    return dossier


@pytest.fixture
def monte(tmp_path, monkeypatch, films) -> Path:
    """« Autre.ISO » déjà monté, sur un dossier de Blu-ray."""
    racine = _disque(tmp_path / "volume", {
        "00001": _mpls([("00001", 0, 4000)]), "00002": _mpls([("00002", 0, 900)]),
    }, {nn: _clip_clair() for nn in ("00001", "00002")})
    monkeypatch.setattr(iso_mod, "_montes",
                        {films / "Autre.ISO": iso_mod._Montage(racine, a_nous=False)})
    return racine


# ─── Le modèle de navigation ──────────────────────────────────────────────────

def test_les_iso_du_dossier(films):
    nav = FileNavigator(films)
    assert [pp.name for pp in nav.list_isos()] == ["Autre.ISO", "Concert.iso"]
    assert [pp.name for pp in nav.list_videos()] == ["video.mkv"]
    assert [pp.name for pp in nav.list_subdirs()] == ["rip.iso"]
    assert FileNavigator(films, start_virtual=True).list_isos() == []


def test_un_iso_de_dvd_liste_ses_titres(films, monkeypatch):
    monkeypatch.setattr(dvd, "_ffprobe", "ffprobe")
    nav = FileNavigator(films)
    nav.enter(films / "Concert.iso")
    assert [pp.name for pp in nav.list_videos()] == ["TITLE_01.dvd", "TITLE_02.dvd"]
    assert nav.list_subdirs() == [] and nav.list_isos() == []
    assert nav.go_up() and nav.current == films


def test_un_iso_de_dvd_sans_outil_ou_chiffre(tmp_path, films, monkeypatch):
    monkeypatch.setattr(dvd, "_ffprobe", None)
    nav = FileNavigator(films / "Concert.iso")
    assert nav.list_videos() == [] and nav.dvd_sans_outil
    monkeypatch.setattr(dvd, "_ffprobe", "ffprobe")
    source = _dvd(tmp_path / "css", _vmg([(1, 1, 1)]),
                  {1: _vts([[1]], [_temps(3600)])}, brouille=True)
    nav = FileNavigator(iso_de(source, films / "css.iso"))
    assert nav.list_videos() == [] and nav.disque_chiffre


def test_le_fil_d_ariane_montre_l_iso(films, monte):
    nav = FileNavigator(films)
    nav.enter(monte)
    assert nav.breadcrumb() == str(films / "Autre.ISO")
    nav.enter(monte / "BDMV")
    assert nav.breadcrumb() == str(films / "Autre.ISO" / "BDMV")
    assert nav.go_up() and nav.go_up() and nav.current == films


# ─── À l'écran ────────────────────────────────────────────────────────────────

def _scan(chemin: Path) -> VideoInfo:
    from core import bluray
    titre = (dvd if chemin.suffix == ".dvd" else bluray).titre(chemin)
    return VideoInfo(path=chemin, width=720, height=480, bitrate=5_000_000,
                     codec="mpeg2video", duration=titre.duree, frame_count=0,
                     dv_profile=None, audio_tracks=[], subtitle_tracks=[], titre=titre)


async def _jusqu_a(pilot, condition, tours: int = 100) -> bool:
    for _tour in range(tours):
        if condition():
            return True
        await pilot.pause(0.05)
    return False


def _parcours(films: Path, monkeypatch, geste) -> None:
    from core import config as cfg_mod
    from tui.screens import browser
    monkeypatch.setattr(cfg_mod, "save", lambda *aa, **kk: None)
    monkeypatch.setattr(browser, "scan", _scan)

    async def _jouer():
        from textual.widgets import DataTable
        from tui.app import IrisEncodeApp
        app = IrisEncodeApp(start_path=films)
        monkeypatch.setattr(dvd, "_ffprobe", "ffprobe")
        async with app.run_test(size=(160, 40)) as pilot:
            await pilot.pause(0.3)
            ecran = app.screen
            ecran._nav.enter(films)
            ecran._refresh_view()
            assert await _jusqu_a(pilot, lambda: any(
                pp is not None and pp.name == "Concert.iso" for _t, pp in ecran._rows))

            def viser(nom: str) -> None:
                rang = next(ii for ii, (_t, pp) in enumerate(ecran._rows)
                            if pp is not None and pp.name == nom)
                ecran.query_one(DataTable).move_cursor(row=rang)
            await geste(pilot, ecran, viser)
    asyncio.run(_jouer())


def _noms(ecran) -> list[str]:
    return [pp.name for _t, pp in ecran._rows if pp is not None]


def _coches(ecran) -> list[str]:
    return [pp.name for pp in ecran._selected]


def test_entree_sur_un_dvd(films, monkeypatch):
    async def geste(pilot, ecran, viser):
        viser("Concert.iso")
        await pilot.press("enter")
        assert await _jusqu_a(pilot, lambda: _coches(ecran) == ["TITLE_01.dvd"])
        assert _noms(ecran) == ["TITLE_01.dvd", "TITLE_02.dvd"]
        await pilot.press("backspace")
        assert await _jusqu_a(pilot, lambda: "Concert.iso" in _noms(ecran))
    _parcours(films, monkeypatch, geste)


def test_entree_sur_un_blu_ray(films, monte, monkeypatch):
    monkeypatch.setattr(iso_mod, "monter", lambda image: monte)

    async def geste(pilot, ecran, viser):
        viser("Autre.ISO")
        await pilot.press("enter")
        assert await _jusqu_a(pilot, lambda: _coches(ecran) == ["00001.mpls"])
        await pilot.press("backspace")
        assert await _jusqu_a(pilot, lambda: "Autre.ISO" in _noms(ecran))
    _parcours(films, monkeypatch, geste)


@pytest.mark.parametrize("contenu", ["rien", "dvd"])
def test_un_iso_sans_blu_ray_est_demonte(films, tmp_path, monkeypatch, contenu):
    """Un système d'exploitation, ou un DVD sans répertoire ISO 9660 : ce
    dernier ne se lit pas sur un volume sans lettre."""
    vide = tmp_path / "volume_vide"
    vide.mkdir()
    if contenu == "dvd":
        _dvd(vide, _vmg([(1, 1, 1)]), {1: _vts([[1]], [_temps(3600)])})
    demontes, messages = [], []
    monkeypatch.setattr(iso_mod, "monter", lambda image: vide)
    monkeypatch.setattr(iso_mod, "demonter", demontes.append)

    async def geste(pilot, ecran, viser):
        monkeypatch.setattr(ecran, "notify", lambda texte, **kk: messages.append(texte))
        viser("Autre.ISO")
        await pilot.press("enter")
        assert await _jusqu_a(pilot, lambda: messages)
        assert demontes == [films / "Autre.ISO"] and ecran._nav.current == films
        assert "Autre.ISO" in messages[0]
    _parcours(films, monkeypatch, geste)


def test_un_montage_refuse_dit_pourquoi(films, monkeypatch):
    messages = []

    def refus(image):
        raise ErreurAffichable(N_("Cannot open {file}: {error}"), file=image.name,
                               error="image abîmée")
    monkeypatch.setattr(iso_mod, "monter", refus)

    async def geste(pilot, ecran, viser):
        monkeypatch.setattr(ecran, "notify", lambda texte, **kk: messages.append(texte))
        viser("Autre.ISO")
        await pilot.press("enter")
        assert await _jusqu_a(pilot, lambda: messages)
        assert "image abîmée" in messages[0] and ecran._nav.current == films
    _parcours(films, monkeypatch, geste)


def test_partir_pendant_le_montage(films, monte, monkeypatch):
    porte, entre, sorti = threading.Event(), threading.Event(), threading.Event()

    def lent(image):
        entre.set()
        porte.wait(10)
        sorti.set()
        return monte
    monkeypatch.setattr(iso_mod, "monter", lent)

    async def geste(pilot, ecran, viser):
        try:
            viser("Autre.ISO")
            await pilot.press("enter")
            assert await _jusqu_a(pilot, entre.is_set), "l'interface doit rester vivante"
            viser("rip.iso")
            await pilot.press("enter")
            assert ecran._nav.current == films / "rip.iso"
        finally:
            porte.set()
        assert await _jusqu_a(pilot, sorti.is_set)
        await pilot.pause(0.5)
        assert ecran._nav.current == films / "rip.iso"
    _parcours(films, monkeypatch, geste)


def test_suppr_et_recursif_ne_touchent_pas_un_iso(films, monkeypatch):
    from tui.screens import browser
    messages = []

    async def geste(pilot, ecran, viser):
        monkeypatch.setattr(ecran, "notify", lambda texte, **kk: messages.append(texte))
        viser("Concert.iso")
        assert ecran._current_row_info()[0] == browser._ROW_TYPE_ISO
        ecran.action_delete_file()
        ecran.action_recursive_run()
        await pilot.pause(0.2)
        assert pilot.app.screen is ecran and messages
        assert (films / "Concert.iso").is_file()
    _parcours(films, monkeypatch, geste)

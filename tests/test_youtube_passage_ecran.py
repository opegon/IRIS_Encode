"""
tests/test_youtube_passage_ecran.py — Le champ Fin de l'écran YouTube (IE-218).

yt-dlp n'est pas lancé : la lecture de la page, le téléchargement et
l'intégration des sous-titres sont remplacés.
"""
from __future__ import annotations

import asyncio
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from textual.widgets import Input, ProgressBar, SelectionList, Static

from core import passage, youtube
from core.i18n import ErreurAffichable

URL = "https://www.youtube.com/watch?v=abc123"
_VIDEO = youtube.Video(
    url=URL, ident="abc123", titre="Un film", duree=5400.0,
    formats={1080: "248"}, audio="140",
    sous_titres=[youtube.SousTitre("fr", "fr", "French", auto=False)])


def _section(cmd: list[str]) -> str:
    return cmd[cmd.index("--download-sections") + 1]


def _jouer(td: Path, monkeypatch, scenario, integrer=None,
           arrete=0) -> SimpleNamespace:
    """Ouvre l'écran YouTube seul, y joue `scenario(pilot, ecran, etat)`.

    L'image précède le son de 1,663 s ; `arrete` est le rang du téléchargement
    pendant lequel l'utilisateur arrête tout."""
    from tui.app import IrisEncodeApp
    from tui.screens.youtube import YouTubeScreen
    from tui.widgets import file_tree

    etat = SimpleNamespace(commandes=[], integres=[], rendu="rien", lectures=[],
                           produit=td / "Un film [abc123] [x].mkv", totaux=[])

    def _lancer(self, cmd, video, dossier, progres):
        etat.commandes.append(cmd)
        etat.totaux.append(etat.ecran.query_one(ProgressBar).total)
        if arrete == len(etat.commandes):
            (dossier / "Un film [abc123].mkv.part").write_bytes(b"x")
            self._annule = True
            return None
        recu = dossier / etat.produit.name
        recu.write_bytes(b"neuf")
        return recu

    def _integrer(fichier, choisis, pa, ffmpeg, ffprobe):
        etat.integres.append((fichier.name, [st.cle for st in choisis], pa))
        if integrer is not None:
            integrer(etat)

    def _analyser(url, _ytdlp, _deno):
        etat.lectures.append(url)
        return _VIDEO

    def _rendre(produits):
        etat.rendu = produits

    # L'accueil liste les lecteurs du poste : un partage réseau muet bloquerait.
    monkeypatch.setattr(file_tree, "list_volumes", lambda: [td])
    monkeypatch.setattr(youtube, "outils",
                        lambda bin_dir: (Path("y.exe"), Path("d.exe")))
    monkeypatch.setattr(youtube, "analyser", _analyser)
    monkeypatch.setattr(youtube.Telechargement, "lancer", _lancer)
    monkeypatch.setattr(passage, "integrer_sous_titres", _integrer)
    monkeypatch.setattr(passage, "ecart_image_son", lambda fichier, ffprobe: 1.663)

    async def _parcours() -> None:
        app = IrisEncodeApp(start_path=td)
        async with app.run_test(size=(160, 50)) as pilot:
            await pilot.pause(0.3)
            etat.app = app
            etat.ecran = YouTubeScreen(td)
            app.push_screen(etat.ecran, _rendre)
            await pilot.pause(0.3)
            await scenario(pilot, etat.ecran, etat)

    asyncio.run(_parcours())
    return etat


async def _lire(pilot, ecran, url: str, fin: str) -> None:
    ecran.query_one("#yt-url", Input).value = url
    ecran.query_one("#yt-fin", Input).value = fin
    await pilot.press("enter")
    await pilot.pause(0.4)


def _texte(ecran, wid: str) -> str:
    return str(ecran.query_one(wid, Static).render())


def test_les_deux_adresses_donnent_le_passage(tmp_path, monkeypatch):
    async def scenario(pilot, ecran, etat):
        await _lire(pilot, ecran, URL + "&t=93", "https://youtu.be/abc123?t=103")
        etat.ligne = _texte(ecran, "#yt-passage")
        ecran.query_one(SelectionList).select(0)
        ecran.query_one("#yt-go").press()
        await pilot.pause(0.6)

    etat = _jouer(tmp_path, monkeypatch, scenario)
    assert "1:33" in etat.ligne and "1:43" in etat.ligne and "0:10" in etat.ligne
    # Une seconde pour situer l'image clé, puis le passage à partir d'elle : le
    # son commence avec l'image (IE-222).
    sonde, cmd = etat.commandes
    assert _section(sonde) == "*93.0-94.0" and "--sub-langs" not in sonde
    assert _section(cmd) == "*91.387-103.0" and "--sub-langs" in cmd
    assert "[1m33s-1m43s]" in cmd[cmd.index("-o") + 1]      # le passage demandé
    assert etat.totaux == [None, None]          # barre indéterminée
    assert etat.integres == [(etat.produit.name, ["fr"], youtube.Passage(91.387, 103.0))]
    assert etat.rendu == [etat.produit]


def test_fin_changee_apres_la_lecture(tmp_path, monkeypatch):
    async def scenario(pilot, ecran, etat):
        await _lire(pilot, ecran, URL + "&t=93", "1:43")
        ecran.query_one("#yt-fin", Input).value = "1:50"
        await pilot.pause(0.2)
        etat.ligne = _texte(ecran, "#yt-passage")
        ecran.query_one("#yt-go").press()
        await pilot.pause(0.6)

    etat = _jouer(tmp_path, monkeypatch, scenario)
    assert "1:50" in etat.ligne
    assert _section(etat.commandes[-1]) == "*91.387-110.0"


def test_debut_change_apres_la_lecture(tmp_path, monkeypatch):
    async def scenario(pilot, ecran, etat):
        await _lire(pilot, ecran, URL + "&t=93", "1:43")
        ecran.query_one("#yt-url", Input).value = URL + "&t=95"
        await pilot.pause(0.2)
        etat.ligne = _texte(ecran, "#yt-passage")
        ecran.query_one("#yt-go").press()
        await pilot.pause(0.6)

    etat = _jouer(tmp_path, monkeypatch, scenario)
    assert "1:35" in etat.ligne
    assert _section(etat.commandes[-1]) == "*93.387-103.0"


def test_depuis_le_debut_de_la_video_pas_de_sonde(tmp_path, monkeypatch):
    async def scenario(pilot, ecran, etat):
        await _lire(pilot, ecran, URL, "1:43")
        ecran.query_one("#yt-go").press()
        await pilot.pause(0.6)

    etat = _jouer(tmp_path, monkeypatch, scenario)
    assert [_section(cmd) for cmd in etat.commandes] == ["*0.0-103.0"]
    assert etat.rendu == [etat.produit]


def test_fin_refusee_rien_ne_part(tmp_path, monkeypatch):
    async def scenario(pilot, ecran, etat):
        await _lire(pilot, ecran, URL + "&t=93", "1:20")
        etat.ligne = _texte(ecran, "#yt-passage")
        ecran.query_one("#yt-go").press()
        await pilot.pause(0.5)
        etat.ouvert = etat.app.screen is ecran

    etat = _jouer(tmp_path, monkeypatch, scenario)
    assert etat.commandes == [] and etat.ouvert
    assert "1:33" in etat.ligne and "→" not in etat.ligne


def test_fin_vide_video_entiere(tmp_path, monkeypatch):
    async def scenario(pilot, ecran, etat):
        await _lire(pilot, ecran, URL + "&t=93", "")
        etat.visible = ecran.query_one("#yt-passage").display
        ecran.query_one("#yt-go").press()
        await pilot.pause(0.6)

    etat = _jouer(tmp_path, monkeypatch, scenario)
    (cmd,) = etat.commandes
    assert "--download-sections" not in cmd and etat.integres == []
    assert etat.totaux == [100] and not etat.visible


def test_entree_dans_fin_lit_la_page_une_seule_fois(tmp_path, monkeypatch):
    async def scenario(pilot, ecran, etat):
        ecran.query_one("#yt-url", Input).value = URL
        ecran.query_one("#yt-fin", Input).value = "1:43"
        ecran.query_one("#yt-fin").focus()
        await pilot.press("enter")
        await pilot.pause(0.4)
        etat.premiere = list(etat.lectures)
        ecran.query_one("#yt-fin").focus()
        await pilot.press("enter")
        await pilot.pause(0.4)
        etat.focus = ecran.focused.id

    etat = _jouer(tmp_path, monkeypatch, scenario)
    # L'adresse part telle quelle, pas le temps de fin.
    assert etat.premiere == [URL] and etat.lectures == [URL]
    assert etat.focus == "yt-res"


def test_echap_pendant_l_integration(tmp_path, monkeypatch):
    entree, sortie = threading.Event(), threading.Event()

    def integrer(_etat):
        entree.set()
        sortie.wait(5)

    async def scenario(pilot, ecran, etat):
        await _lire(pilot, ecran, URL + "&t=93", "1:43")
        ecran.query_one("#yt-go").press()
        for _essai in range(30):
            if entree.is_set():
                break
            await pilot.pause(0.1)
        await pilot.press("escape")
        sortie.set()
        await pilot.pause(0.5)

    etat = _jouer(tmp_path, monkeypatch, scenario, integrer)
    assert entree.is_set()
    assert etat.rendu is None and list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("arrete", [1, 2])       # la sonde, le passage
def test_un_passage_refait_puis_arrete_garde_l_ancien(tmp_path, monkeypatch, arrete):
    async def scenario(pilot, ecran, etat):
        etat.produit.write_bytes(b"ancien")
        await _lire(pilot, ecran, URL + "&t=93", "1:43")
        ecran.query_one("#yt-go").press()
        await pilot.pause(0.6)

    etat = _jouer(tmp_path, monkeypatch, scenario, arrete=arrete)
    assert len(etat.commandes) == arrete
    # yt-dlp n'écrit pas là où est l'ancien, et rien d'autre ne reste.
    for cmd in etat.commandes:
        dossier = Path(cmd[cmd.index("-P") + 1])
        assert dossier != tmp_path and tmp_path in dossier.parents
    assert [fi.name for fi in tmp_path.iterdir()] == [etat.produit.name]
    assert etat.produit.read_bytes() == b"ancien"


def test_un_passage_refait_remplace_l_ancien(tmp_path, monkeypatch):
    async def scenario(pilot, ecran, etat):
        etat.produit.write_bytes(b"ancien")
        await _lire(pilot, ecran, URL + "&t=93", "1:43")
        ecran.query_one("#yt-go").press()
        await pilot.pause(0.6)

    etat = _jouer(tmp_path, monkeypatch, scenario)
    assert etat.rendu == [etat.produit]
    assert etat.produit.read_bytes() == b"neuf"
    assert [fi.name for fi in tmp_path.iterdir()] == [etat.produit.name]


def test_sous_titres_en_echec_la_video_est_rendue(tmp_path, monkeypatch):
    def integrer(_etat):
        raise ErreurAffichable.brute("panne")

    async def scenario(pilot, ecran, etat):
        await _lire(pilot, ecran, URL + "&t=93", "1:43")
        ecran.query_one("#yt-go").press()
        await pilot.pause(0.6)
        etat.avis = [avis.message for avis in etat.app._notifications]

    etat = _jouer(tmp_path, monkeypatch, scenario, integrer)
    assert etat.rendu == [etat.produit]
    assert any("panne" in avis for avis in etat.avis)

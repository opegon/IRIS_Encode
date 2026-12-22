"""
tests/test_source_abimee.py — Une source trouée est dite abîmée (IE-228).

Un MKV incomplet (26 trous de zéros, 38 % du fichier) finissait sur
« Conversion failed! ». Pire, une conversion qui ne recopie pas l'audio va au
bout, code 0, durée intacte : la source pouvait être supprimée.
"""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from core import encoder
from tests.test_arret_encodage import _App, _dec
from tui.screens import run as run_mod


def _ligne(pos: int) -> str:
    return (f"[in#0/matroska,webm @ 0000020b53891f00] 0x00 at pos {pos} "
            f"({hex(pos)}) invalid as first byte of an EBML number")


def _proc(source: Path, lignes: list[str], duree: float = 2880.0):
    proc = encoder.EncoderProcess(["ffmpeg", "-i", str(source), "sortie.mp4"], duree)
    proc.iter_lines = lambda: iter(lignes)
    list(proc.iter_progress())
    return proc


@pytest.fixture
def source(tmp_path) -> Path:
    chemin = tmp_path / "film.mkv"
    chemin.write_bytes(b"\0" * 1000)
    return chemin


def test_l_endroit_est_donné_en_temps(source):
    # La position dans le fichier, rapportée à la durée : 25 % de 48 min.
    message = encoder.source_abimee(_proc(source, [_ligne(250), "Conversion failed!"]))
    assert message.startswith("Source abîmée vers 00:12:00")


def test_beaucoup_d_endroits_sont_résumés_et_comptés(source):
    # Loin au-delà des quarante lignes que garde le journal.
    lignes = [autre for num in range(1, 41)
              for autre in (_ligne(20 * num), "frame= 1", "frame= 2")]
    message = encoder.source_abimee(_proc(source, lignes))
    assert "00:00:57" in message and "40 endroits" in message
    assert message.count("00:") < 20, message


def test_sans_durée_l_endroit_reste_dit(source):
    assert "25%" in encoder.source_abimee(_proc(source, [_ligne(250)], duree=0.0))


def test_une_source_saine_ou_une_autre_entrée_abîmée_ne_dit_rien(source):
    assert encoder.source_abimee(_proc(source, ["Conversion failed!"])) is None
    donneur = _ligne(250).replace("in#0", "in#1")
    assert encoder.source_abimee(_proc(source, [donneur])) is None


# ─── Dans la file ─────────────────────────────────────────────────────────────

def _encoder(tmp_path, monkeypatch, code: int):
    """Un fichier à supprimer après encodage, dont ffmpeg signale un trou."""
    class _Ffmpeg(encoder.EncoderProcess):
        def start(self):
            Path(self.cmd[-1]).write_bytes(b"sortie")

        def iter_lines(self):
            return iter([_ligne(250), "Conversion failed!"])

        def wait(self):
            return code

        def terminate(self):
            pass

    film = tmp_path / "film.mkv"
    dec = _dec(film)
    film.write_bytes(b"\0" * 1000)
    dec.delete_source_override = True
    monkeypatch.setattr(run_mod, "EncoderProcess", _Ffmpeg)
    monkeypatch.setattr(run_mod, "build_command", lambda decision, plat, **kw: [
        "ffmpeg", "-i", str(decision.info.path), str(decision.output_path)])
    monkeypatch.setattr(run_mod, "chaine_prevue",
                        lambda decision, plat: (None, None, None))
    monkeypatch.setattr(run_mod, "defaut_sortie", lambda sortie, duree: "")
    monkeypatch.setattr(run_mod, "pistes_audio_vides", lambda sortie, duree: [])

    async def _run():
        app = _App([dec])
        async with app.run_test() as pilot:
            for _i in range(50):
                await pilot.pause(0.1)
                if app.lot is not None and app.lot.termine:
                    break
            return app.lot.statuts[0], app.lot._resume()

    statut, bilan = asyncio.run(_run())
    return film, statut, bilan


def test_l_échec_nomme_la_source_et_l_endroit(tmp_path, monkeypatch):
    film, statut, bilan = _encoder(tmp_path, monkeypatch, 1)
    assert statut.state == run_mod.FileState.ERROR
    assert statut.error_msg.startswith("Source abîmée vers 00:00:15")
    assert "Source abîmée vers 00:00:15" in bilan
    assert film.exists()


def test_un_succès_sur_une_source_abîmée_la_garde_et_le_dit(tmp_path, monkeypatch):
    film, statut, bilan = _encoder(tmp_path, monkeypatch, 0)
    assert statut.state == run_mod.FileState.SUCCESS
    assert film.exists(), "source supprimée alors que la sortie est trouée"
    assert "Source abîmée vers 00:00:15" in bilan

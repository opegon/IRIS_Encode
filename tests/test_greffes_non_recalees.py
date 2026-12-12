"""
tests/test_greffes_non_recalees.py — Sortir une piste non recalée se confirme (F9).

Une mesure refusée laisse la piste à 0 ms, origine NONE, comme une piste
jamais mesurée. F2, F3 et le lancement de l'assistant la sortaient décalée
sans un mot (cinématique de l'injection de pistes, 2026-12-11).
"""
from __future__ import annotations

from types import SimpleNamespace

from core.muxer import ExternalTrack, SyncOrigin, TrackKind, pistes_non_recalees
from tui import common
from tui.screens.confirm import ConfirmModal


def _piste(tmp_path, origine=SyncOrigin.NONE, nom="vf.mka"):
    return ExternalTrack(source_path=tmp_path / nom, source_tid=1,
                         kind=TrackKind.AUDIO, language="fre",
                         sync_origin=origine)


class _FauxApp:
    def __init__(self):
        self.ecrans: list = []
        self.encodees: list = []
        self.screen_stack: list = []

    def push_screen(self, ecran, rappel=None):
        self.ecrans.append((ecran, rappel))

    def encoder(self, decisions, apres=None):
        self.encodees.extend(decisions)


def _decision(*pistes):
    return SimpleNamespace(external_tracks=list(pistes))


# ─── Le critère ──────────────────────────────────────────────────────────────

def test_seules_les_pistes_jamais_recalees_sont_retenues(tmp_path):
    nulle = _piste(tmp_path)
    autres = [_piste(tmp_path, o) for o in
              (SyncOrigin.MEASURED, SyncOrigin.MANUAL, SyncOrigin.COPIED)]
    assert pistes_non_recalees([nulle, *autres]) == [nulle]


# ─── La confirmation ─────────────────────────────────────────────────────────

def test_rien_a_confirmer_quand_tout_est_recale(tmp_path):
    app, fait = _FauxApp(), []
    common.confirmer_greffes(
        app, [_decision(_piste(tmp_path, SyncOrigin.MEASURED))],
        lambda: fait.append(1))
    assert fait == [1] and app.ecrans == []


def test_une_piste_non_recalee_fait_confirmer_avant_de_sortir(tmp_path):
    app, fait = _FauxApp(), []
    common.confirmer_greffes(app, [_decision(_piste(tmp_path))],
                             lambda: fait.append(1))
    assert fait == []                            # rien n'est parti
    ecran, rappel = app.ecrans[0]
    assert isinstance(ecran, ConfirmModal)
    assert "vf.mka" in str(ecran._body)
    rappel(False)                                # « Revenir »
    assert fait == []
    rappel(True)                                 # « Lancer quand même »
    assert fait == [1]


def test_la_file_attend_la_confirmation_sans_quitter_l_ecran(tmp_path):
    app = _FauxApp()
    dec = _decision(_piste(tmp_path))
    common.confier_a_la_file(app, [dec])
    assert app.encodees == []
    _ecran, rappel = app.ecrans[0]
    rappel(True)
    assert app.encodees == [dec]


def test_le_mux_du_recalage_attend_la_confirmation(tmp_path, monkeypatch):
    from tui.screens import mux_run
    from tui.screens.sync import SyncScreen

    class _FauxMux:
        def __init__(self, decision):
            self.decision = decision

    monkeypatch.setattr(mux_run, "MuxScreen", _FauxMux)

    dec = _decision(_piste(tmp_path))
    app = _FauxApp()

    class _Faux(SyncScreen):
        def __init__(self):
            self._decision = dec
            self._tracks = dec.external_tracks

        def _ready(self):
            return True

    _Faux.app = app
    _Faux().action_run_mux()
    ecran, rappel = app.ecrans[0]
    assert isinstance(ecran, ConfirmModal)
    rappel(True)
    assert isinstance(app.ecrans[1][0], _FauxMux)

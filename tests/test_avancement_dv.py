"""
tests/test_avancement_dv.py — L'avancement d'un réencodage qui garde le Dolby
Vision (IE-206) : sa passe vidéo, la plus longue du chemin, n'affichait qu'un
pourcentage.
"""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import core.encoder as encoder
import tui.screens.run as run
from core import dovi
from tui.screens.run import FileRunStatus, FileState, RunScreen

_LIGNE = ("frame=21600 fps= 48 q=24.0 size=  900000KiB time=00:15:00.00 "
          "bitrate=8192.0kbits/s speed=2.00x")


class _Etape:
    """Un outil qui réussit : il écrit sa sortie et rend `lignes`."""
    lignes: list = []

    def __init__(self, cmd, duree=0.0):
        self.cmd, self.duree, self.journal, self.errors = cmd, duree, [], []

    def start(self):
        Path(self.cmd[-1]).write_bytes(b"x")

    def iter_progress(self):
        return iter(self.lignes)

    def wait(self):
        return 0


class _Ffmpeg(_Etape):
    def iter_progress(self):
        if self.cmd[0] != "video":
            return iter(())
        return iter([(_LIGNE, encoder.parse_progress(_LIGNE, self.duree))])


class _Mux(_Etape):
    lignes = [("", 40)]


class _Ecran:
    """Ce que `_encode_dv` demande à RunScreen, avec la vraie mise en forme de
    la cellule État ; `etats` et `avancement` gardent ce qui s'est affiché."""
    _encode_dv  = RunScreen._encode_dv
    _executer   = RunScreen._executer
    _demarrer   = RunScreen._demarrer
    _update_row = RunScreen._update_row
    _ligne_avancement = staticmethod(RunScreen._ligne_avancement)
    en_pause    = False

    def __init__(self, dec):
        self.app = SimpleNamespace(
            call_from_thread=lambda fonction, *args: fonction(*args),
            dovi_path=Path("dovi_tool"), mkvmerge_available=True)
        self._statuses = [FileRunStatus(decision=dec, state=FileState.RUNNING)]
        self._process = self._mux = self._platform = None
        self._abandon = self._paused = False
        self._current_idx = 0
        self.etats: list[str] = []
        self.avancement: list[str] = []

    def query_one(self, _type):
        return SimpleNamespace(update_cell=self._noter)

    def _noter(self, _ligne, colonne, texte, **_):
        if colonne == "state":
            self.etats.append(str(texte))

    def _update_ffmpeg_line(self, texte):
        self.avancement.append(texte)

    def _icon(self, _s): return ""
    def _update_header(self): pass
    def _update_cmd_lines(self, _texte): pass
    def _refuser_encodeur(self, *_): return False
    def _transcoder_greffes(self, *_): return []
    def _playlist_chapitres(self, _dec): return None
    def _audio_vide(self, *_): return ""
    def _publier(self, *_): return ""
    def _supprimer_source(self, *_): pass
    def _encode_next(self): pass


def test_la_passe_video_dit_le_temps_restant_et_lui_seul(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "EncoderProcess", _Ffmpeg)
    monkeypatch.setattr(run, "MuxProcess", _Mux)
    monkeypatch.setattr(run, "build_strip_command",
                        lambda _flux, _source, sortie, **_: ["mux", str(sortie)])
    monkeypatch.setattr(run, "defaut_sortie", lambda *_: "")
    monkeypatch.setattr(encoder, "build_dv_video_command",
                        lambda _dec, _pf, sortie, *_, **__: ["video", str(sortie)])
    monkeypatch.setattr(dovi, "TuyauRpu", lambda _source, rpu, *_: SimpleNamespace(
        cmd=[], cmd_dt=[], start=lambda: None,
        iter_progress=lambda: iter(()), wait=lambda: 0))
    monkeypatch.setattr(dovi, "rpu_valide", lambda _rpu: True)
    monkeypatch.setattr(dovi, "build_inject_command",
                        lambda _enc, _rpu, sortie, _outil: ["inject", str(sortie)])
    dec = SimpleNamespace(
        info=SimpleNamespace(lecture=tmp_path / "film.mkv", duration=3600.0,
                             dv_profile=8, frame_rate="24/1"),
        output_path=tmp_path / "sortie.mkv", dossier_sortie=tmp_path,
        audio=[], subtitles_finales=[])
    ecran = _Ecran(dec)
    ecran._encode_dv(0, dec)

    statut = ecran._statuses[0]
    assert statut.state == FileState.SUCCESS, statut.last_line
    # 15 min encodées sur 60, à 2× : il en reste 22 min 30.
    assert "25% (0:15:00 / 0:22:30 · 2.00x)" in ecran.etats
    ligne = next(li for li in ecran.avancement if "speed=2.00x" in li)
    assert ligne.startswith("▶ 2/4 ") and "remaining≈0:22:30" in ligne
    # Le remux a son pourcentage, pas le temps restant de l'encodage fini.
    assert "40%" in ecran.etats

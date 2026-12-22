"""
tests/test_iso.py — Ouvrir un `.iso` sans le monter à la main (IE-224).

Un DVD se lit dans l'image, par son répertoire ISO 9660 ; un Blu-ray est monté
sans lettre de lecteur. Les images sont fabriquées ici, octet par octet ;
l'appel à PowerShell est remplacé.
"""
from __future__ import annotations

import json
import os
import struct
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from core import bluray, dvd, emplacements, iso as iso_mod, preview
from core.i18n import ErreurAffichable
from core.iso import demonter, demonter_tout, lire_dossier, monter, origine
from core.scanner import VideoInfo
from tests.test_dvd import _dvd, _temps, _vmg, _vts

S = 2048


# ─── Fabrication d'un ISO 9660 ────────────────────────────────────────────────

def _entree(nom: bytes, secteur: int, taille: int, dossier: bool) -> bytes:
    corps = (b"\0" + struct.pack("<I", secteur) + struct.pack(">I", secteur)
             + struct.pack("<I", taille) + struct.pack(">I", taille) + b"\0" * 7
             + bytes([2 if dossier else 0]) + b"\0\0" + struct.pack("<H", 1)
             + struct.pack(">H", 1) + bytes([len(nom)]) + nom)
    corps += b"\0" * (1 - len(corps) % 2)
    return bytes([len(corps) + 1]) + corps


def _table(entrees: list[bytes]) -> bytes:
    """Une entrée ne chevauche pas deux secteurs : le reste est à zéro."""
    donnees = b""
    for ee in entrees:
        libre = S - len(donnees) % S
        if len(ee) > libre:
            donnees += b"\0" * libre
        donnees += ee
    return donnees.ljust(-(-len(donnees) // S) * S, b"\0")


def fabriquer_iso(chemin: Path, dossiers: dict[str, dict[str, bytes]]) -> Path:
    """Une image ISO 9660 : des dossiers à la racine, leurs fichiers dedans."""
    suivant, blocs, racine = 30, {}, []
    for dossier, fichiers in dossiers.items():
        entrees = [_entree(b"\0", 0, S, True), _entree(b"\1", 0, S, True)]
        for nom, data in fichiers.items():
            blocs[suivant] = data
            entrees.append(_entree(nom.encode() + b";1", suivant, len(data), False))
            suivant += max(1, -(-len(data) // S))
        table = _table(entrees)
        blocs[suivant] = table
        racine.append(_entree(dossier.encode(), suivant, len(table), True))
        suivant += len(table) // S
    table = _table(racine)
    pvd = bytearray(S)
    pvd[:7] = b"\x01CD001\x01"
    ee = _entree(b"\0", 20, len(table), True)
    pvd[156:156 + len(ee)] = ee
    with chemin.open("wb") as flux:
        for secteur, data in {16: bytes(pvd), 20: table, **blocs}.items():
            flux.seek(secteur * S)
            flux.write(data)
        flux.truncate(suivant * S)
    return chemin


def iso_de(racine: Path, chemin: Path) -> Path:
    """L'image d'un dossier de DVD."""
    return fabriquer_iso(chemin, {"VIDEO_TS": {
        pp.name: pp.read_bytes() for pp in sorted((racine / "VIDEO_TS").iterdir())}})


# ─── Lire un fichier dans l'image ─────────────────────────────────────────────

def test_lit_un_fichier(tmp_path):
    iso = fabriquer_iso(tmp_path / "Été, l'œuvre.iso",
                        {"VIDEO_TS": {"VIDEO_TS.IFO": b"abc" * 1000, "B.VOB": b"z"}})
    ff = lire_dossier(iso, "VIDEO_TS")["VIDEO_TS.IFO"]
    assert ff.read_bytes() == b"abc" * 1000
    assert ff.stat().st_size == 3000 and ff.stem == "VIDEO_TS"
    assert ff.name == "VIDEO_TS.IFO" and ff.suffix == ".IFO"
    assert ff.stat().st_mtime_ns == iso.stat().st_mtime_ns
    with ff.open("rb") as flux:
        assert flux.read(2000) + flux.read(10_000) == b"abc" * 1000
        assert flux.read(1) == b""
    assert str(ff) == f"subfile,,start,{ff.debut},end,{ff.debut + 3000},,:{iso}"


def test_dossier_sur_plusieurs_secteurs(tmp_path):
    noms = {f"VTS_{nn:02d}_0.IFO": bytes([nn]) for nn in range(1, 80)}
    iso = fabriquer_iso(tmp_path / "x.iso", {"AUDIO_TS": {}, "VIDEO_TS": noms})
    lus = lire_dossier(iso, "VIDEO_TS")
    assert {nom: ff.read_bytes() for nom, ff in lus.items()} == noms


@pytest.mark.parametrize("contenu", [b"", b"x" * 100, b"\0" * 40_000,
                                     b"\0" * (16 * S) + b"\x01CD001" + b"\xff" * S],
                         ids=["vide", "court", "zéros", "abîmé"])
def test_pas_un_iso_9660(tmp_path, contenu):
    (tmp_path / "x.iso").write_bytes(contenu)
    assert lire_dossier(tmp_path / "x.iso", "VIDEO_TS") == {}


def test_un_iso_sans_ce_dossier_ou_absent(tmp_path):
    iso = fabriquer_iso(tmp_path / "x.iso", {"BOOT": {"A.TXT": b"a"}})
    assert lire_dossier(iso, "VIDEO_TS") == {}
    assert lire_dossier(tmp_path / "absent.iso", "VIDEO_TS") == {}


# ─── Les titres d'un DVD ──────────────────────────────────────────────────────

@pytest.fixture
def dossier_dvd(tmp_path) -> Path:
    return _dvd(tmp_path / "Film", _vmg([(1, 1, 26), (1, 2, 3), (1, 1, 26), (2, 1, 1)]),
                {1: _vts([[1, 1, 1], [2]], [_temps(6572, 13), _temps(600)]),
                 2: _vts([[1]], [_temps(45)])}, vobs={1: 3, 2: 1})


@pytest.fixture
def iso_dvd(dossier_dvd, tmp_path) -> Path:
    return iso_de(dossier_dvd, tmp_path / "Film.iso")


def _champs(tt):
    return (tt.numero, tt.duree, tt.nb_chapitres, tt.taille, tt.principal,
            tt.nom_sortie, [cc.name for cc in tt.clips])


def test_memes_titres_que_le_dossier(dossier_dvd, iso_dvd):
    attendus = [_champs(tt) for tt in dvd.titres(dossier_dvd)]
    assert len(attendus) == 3
    assert [_champs(tt) for tt in dvd.titres(iso_dvd)] == attendus


def test_titre_retrouve_par_son_chemin(iso_dvd):
    tt = dvd.titres(iso_dvd)[0]
    assert tt.chemin == iso_dvd / "VIDEO_TS" / "TITLE_01.dvd"
    assert dvd.titre(tt.chemin) == tt


def test_entree_ouvre_l_iso(iso_dvd):
    assert dvd.entree(dvd.titres(iso_dvd)[0])[-2:] == ["-i", str(iso_dvd)]


def test_iso_chiffre_refuse(tmp_path, iso_dvd):
    racine = _dvd(tmp_path / "D", _vmg([(1, 1, 1)]),
                  {1: _vts([[1]], [_temps(3600)])}, brouille=True)
    assert dvd.disque_chiffre(iso_de(racine, tmp_path / "c.iso"))
    assert not dvd.disque_chiffre(iso_dvd)


def test_iso_remplace_relu(tmp_path, iso_dvd):
    assert dvd.titres(iso_dvd)[0].duree > 6000
    racine = _dvd(tmp_path / "D", _vmg([(1, 1, 1)]), {1: _vts([[1]], [_temps(100)])})
    iso_de(racine, iso_dvd)
    os.utime(iso_dvd, ns=(1, 1))
    assert [tt.duree for tt in dvd.titres(iso_dvd)] == [100]


def test_un_dossier_nomme_iso_reste_un_dossier(tmp_path):
    racine = _dvd(tmp_path / "Film.iso", _vmg([(1, 1, 1)]),
                  {1: _vts([[1]], [_temps(3600)])})
    assert dvd.est_disque(racine) and len(dvd.titres(racine)) == 1


def _info(titre) -> VideoInfo:
    info = VideoInfo.__new__(VideoInfo)
    info.path, info.titre = titre.chemin, titre
    return info


def test_sortie_a_cote_de_l_iso(iso_dvd):
    info = _info(dvd.titres(iso_dvd)[0])
    assert info.dossier == iso_dvd.parent
    assert info.stem_sortie == "Film"


def test_adresse_mpv(iso_dvd, tmp_path):
    clip = dvd.titres(iso_dvd)[0].clips[0]
    assert preview.adresse(clip) == "lavf://" + str(clip)
    assert preview.adresse(tmp_path / "a.mkv") == str(tmp_path / "a.mkv")


def test_mpv_recoit_l_adresse(iso_dvd, monkeypatch):
    lances = []
    monkeypatch.setattr(preview, "_mpv_path", "mpv")
    monkeypatch.setattr(preview, "launch", lances.append)
    clip = dvd.titres(iso_dvd)[0].clips[0]
    preview.open_file(clip)
    assert lances[0][-1] == "lavf://" + str(clip)


# ─── Monter un Blu-ray ────────────────────────────────────────────────────────

def _volume(nn: int) -> Path:
    return Path(f"\\\\?\\Volume{{00000000-0000-0000-0000-{nn:012d}}}\\")


VOL = _volume(1)


class FauxPowerShell:
    """Monte sans rien monter : un volume par image, dans l'ordre."""

    def __init__(self, deja: bool = False, erreur=None) -> None:
        self.deja, self.erreur = deja, erreur
        self.scripts: list[str] = []
        self.montages: list[Path] = []
        self.demontages: list[Path] = []

    def __call__(self, script: str, image: Path):
        self.scripts.append(script)
        if isinstance(self.erreur, Exception):
            raise self.erreur
        if script == iso_mod._DEMONTER:
            self.demontages.append(image)
            return subprocess.CompletedProcess([], 0, "", "")
        if self.erreur:
            return subprocess.CompletedProcess([], 1, "", self.erreur)
        self.montages.append(image)
        return subprocess.CompletedProcess([], 0, json.dumps(
            {"racine": str(_volume(len(self.montages))), "deja": self.deja}), "")


@pytest.fixture
def poser_ps(monkeypatch):
    monkeypatch.setattr(iso_mod.sys, "platform", "win32")
    monkeypatch.setattr(iso_mod, "_montes", {})
    monkeypatch.setattr(iso_mod, "_vivant", lambda racine: True)

    def _poser(**kw) -> FauxPowerShell:
        faux = FauxPowerShell(**kw)
        monkeypatch.setattr(iso_mod, "_powershell", faux)
        return faux
    return _poser


def test_origine_et_nom(poser_ps, tmp_path):
    poser_ps()
    un, deux = tmp_path / "Film (2020).iso", tmp_path / "Autre.iso"
    assert monter(un) == VOL and monter(deux) == _volume(2)
    assert origine(VOL) == un and origine(Path("E:\\")) is None
    assert bluray.nom_disque(VOL) == "Film (2020)"
    assert bluray.nom_disque(_volume(2)) == "Autre"


def test_la_sortie_d_un_blu_ray_monte_va_a_cote_de_l_iso(poser_ps, tmp_path):
    poser_ps()
    monter(tmp_path / "Film.iso")
    titre = bluray.TitreDisque(VOL / "BDMV" / "PLAYLIST" / "1.mpls", VOL,
                               [VOL / "BDMV" / "STREAM" / "1.m2ts"], 10.0)
    assert _info(titre).dossier == tmp_path


def test_deja_monte_par_l_utilisateur_reste_monte(poser_ps, tmp_path):
    faux = poser_ps(deja=True)
    monter(tmp_path / "a.iso")
    demonter_tout()
    assert faux.montages and faux.demontages == []


def test_demonte_une_seule_fois(poser_ps, tmp_path):
    faux = poser_ps()
    assert monter(tmp_path / "a.iso") == monter(tmp_path / "a.iso")
    assert len(faux.montages) == 1
    demonter_tout()
    demonter_tout()
    assert faux.demontages == [tmp_path / "a.iso"]
    assert origine(VOL) is None


def test_ejecte_entre_temps_est_remonte(poser_ps, tmp_path, monkeypatch):
    faux = poser_ps()
    monter(tmp_path / "a.iso")
    monkeypatch.setattr(iso_mod, "_vivant", lambda racine: False)
    assert monter(tmp_path / "a.iso") == _volume(2)
    assert len(faux.montages) == 2


@pytest.mark.parametrize("erreur", ["The disc image file is corrupted.",
                                    subprocess.TimeoutExpired("powershell", 60),
                                    OSError("introuvable")])
def test_refus_et_delai(poser_ps, tmp_path, erreur):
    poser_ps(erreur=erreur)
    with pytest.raises(ErreurAffichable):
        monter(tmp_path / "a.iso")
    assert origine(VOL) is None


def test_demonter_ne_leve_jamais(poser_ps, tmp_path):
    faux = poser_ps()
    monter(tmp_path / "a.iso")
    faux.erreur = OSError("introuvable")
    demonter(tmp_path / "a.iso")
    assert origine(VOL) is None


def test_ailleurs_que_windows(poser_ps, tmp_path, monkeypatch):
    faux = poser_ps()
    monkeypatch.setattr(iso_mod.sys, "platform", "linux")
    with pytest.raises(ErreurAffichable):
        monter(tmp_path / "a.iso")
    assert faux.scripts == []


def test_chemin_hors_du_script(monkeypatch, tmp_path):
    """Le nom passe par l'environnement : une apostrophe ou un `$(…)` ne
    s'exécute pas."""
    appels = []

    def faux(cmd, **kw):
        appels.append((cmd, kw))
        return SimpleNamespace(returncode=0, stdout="", stderr="")
    monkeypatch.setattr(iso_mod.subprocess, "run", faux)
    iso_mod._powershell(iso_mod._MONTER, tmp_path / "L'Été $(x).iso")
    cmd, kw = appels[0]
    assert all("Été" not in mot for mot in cmd)
    assert kw["env"]["IRIS_ISO"] == str(tmp_path / "L'Été $(x).iso")
    assert kw["timeout"] == 60


def test_un_volume_monte_n_est_pas_un_serveur():
    from tui.widgets import file_tree
    assert not file_tree.est_reseau(VOL)
    assert emplacements.serveur(VOL) is None
    assert emplacements.serveur("\\\\nas\\films") == "nas"

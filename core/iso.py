r"""
core/iso.py — Ouvrir un `.iso` sans le monter à la main (IE-224).

**Un DVD se lit dans l'image.** Son répertoire ISO 9660 donne la place de
chaque fichier, d'un seul tenant : un `FichierIso` répond aux appels de `Path`
qu'IRIS fait sur un clip, et son texte est l'adresse `subfile` que ffmpeg,
ffprobe et mpv ouvrent (mpv derrière `lavf://`, voir `preview.adresse`). Le
démultiplexeur `dvdvideo`, lui, prend l'image telle quelle.

**Un Blu-ray est monté**, en lecture seule et sans lettre de lecteur : son
système de fichiers est UDF, et mkvmerge n'ouvre pas une image. Une lettre
attribuée par Windows pourrait être celle d'un lecteur réseau. `monter` rend un
dossier racine (`\\?\Volume{…}\`) et rien ne suppose de lettre : ailleurs que
sous Windows, ce serait le point de montage.

IRIS démonte à sa sortie ce qu'elle a monté, et seulement cela.
"""
from __future__ import annotations

import io
import json
import logging
import os
import struct
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from core.i18n import N_, ErreurAffichable

_log = logging.getLogger("iris_encode.iso")

SUFFIXE = ".iso"
_SECTEUR = 2048


def est_iso(chemin: Path) -> bool:
    """Un fichier `.iso` ? Un dossier de ce nom — un rip rangé sous
    « Film.iso » — reste un dossier."""
    return chemin.suffix.lower() == SUFFIXE and chemin.is_file()


# ─── Lire dans l'image ────────────────────────────────────────────────────────

class _Plage(io.RawIOBase):
    """Les octets d'un fichier de l'image, et rien au-delà."""

    def __init__(self, fichier: "FichierIso") -> None:
        self._flux = fichier.iso.open("rb")
        self._flux.seek(fichier.debut)
        self._reste = fichier.taille

    def readable(self) -> bool:
        return True

    def readinto(self, tampon) -> int:
        lus = self._flux.read(min(len(tampon), self._reste))
        tampon[:len(lus)] = lus
        self._reste -= len(lus)
        return len(lus)

    def close(self) -> None:
        self._flux.close()
        super().close()


@dataclass(frozen=True)
class FichierIso:
    """Un fichier d'une image, avec ce qu'IRIS demande à un `Path` de clip."""
    iso:     Path
    dossier: str
    nom:     str
    debut:   int     # octets, dans l'image
    taille:  int     # octets

    @property
    def name(self) -> str:
        return self.nom

    @property
    def stem(self) -> str:
        return Path(self.nom).stem

    @property
    def suffix(self) -> str:
        return Path(self.nom).suffix

    @property
    def parent(self) -> Path:
        return self.iso / self.dossier

    def is_file(self) -> bool:
        return True

    def stat(self) -> SimpleNamespace:
        return SimpleNamespace(st_size=self.taille,
                               st_mtime_ns=self.iso.stat().st_mtime_ns)

    def open(self, mode: str = "rb") -> io.BufferedReader:
        return io.BufferedReader(_Plage(self))

    def read_bytes(self) -> bytes:
        with self.open() as flux:
            return flux.read()

    def __str__(self) -> str:
        return (f"subfile,,start,{self.debut},end,{self.debut + self.taille},,:"
                f"{self.iso}")


def _entrees(table: bytes):
    """(nom, secteur, taille) de chaque entrée d'un dossier ISO 9660. Une
    entrée ne chevauche pas deux secteurs : une longueur nulle dit de passer
    au suivant."""
    pos = 0
    while pos < len(table):
        longueur = table[pos]
        if not longueur:
            pos = (pos // _SECTEUR + 1) * _SECTEUR
            continue
        secteur = struct.unpack_from("<I", table, pos + 2)[0]
        taille = struct.unpack_from("<I", table, pos + 10)[0]
        nom = table[pos + 33:pos + 33 + table[pos + 32]].decode("ascii", "replace")
        yield nom.partition(";")[0].upper(), secteur, taille
        pos += longueur


# Un dossier de disque tient en quelques secteurs : au-delà, l'image est abîmée.
_TABLE_MAX = 1024 * 1024


def lire_dossier(iso: Path, dossier: str) -> dict[str, FichierIso]:
    """Les fichiers d'un dossier de la racine, par nom en majuscules. Vide si
    l'image ne se lit pas, n'est pas de l'ISO 9660 ou n'a pas ce dossier."""
    try:
        with iso.open("rb") as flux:
            def table(secteur: int, taille: int) -> bytes:
                flux.seek(secteur * _SECTEUR)
                return flux.read(min(taille, _TABLE_MAX))

            descripteur = table(16, _SECTEUR)
            if descripteur[1:6] != b"CD001":
                return {}
            racine = (struct.unpack_from("<I", descripteur, 158)[0],
                      struct.unpack_from("<I", descripteur, 166)[0])
            for nom, secteur, taille in _entrees(table(*racine)):
                if nom == dossier:
                    return {nn: FichierIso(iso, dossier, nn, ss * _SECTEUR, tt)
                            for nn, ss, tt in _entrees(table(secteur, taille))
                            if nn not in ("\0", "\1")}
    except (OSError, IndexError, struct.error) as e:
        _log.debug("cannot read %s (%s)", iso, e)
    return {}


# ─── Monter ───────────────────────────────────────────────────────────────────

_DELAI = 60     # secondes : un NAS en veille met longtemps à répondre

_MONTER = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$aNous = $false
try {
    $deja = (Get-DiskImage -ImagePath $env:IRIS_ISO).Attached
    if (-not $deja) {
        $null = Mount-DiskImage -ImagePath $env:IRIS_ISO -Access ReadOnly -NoDriveLetter
        $aNous = $true
    }
    $volume = Get-DiskImage -ImagePath $env:IRIS_ISO | Get-Volume
    if (-not $volume.UniqueId) { throw 'no readable volume' }
    @{ racine = $volume.UniqueId; deja = $deja } | ConvertTo-Json -Compress
} catch {
    if ($aNous) { $null = Dismount-DiskImage -ImagePath $env:IRIS_ISO -ErrorAction SilentlyContinue }
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
}
"""
_DEMONTER = "$null = Dismount-DiskImage -ImagePath $env:IRIS_ISO -ErrorAction Stop"


@dataclass(frozen=True)
class _Montage:
    racine: Path
    a_nous: bool     # monté par IRIS, donc à démonter


_montes: dict[Path, _Montage] = {}
_verrou = threading.Lock()


def _powershell(script: str, iso: Path) -> subprocess.CompletedProcess:
    """Le chemin passe par l'environnement, jamais dans le texte du script :
    une apostrophe ou un `$(…)` dans un nom de fichier ne s'exécute pas."""
    env = {cle: valeur for cle, valeur in os.environ.items()
           if cle.upper() != "PSMODULEPATH"}      # celui de PowerShell 7 égare la 5.1
    env["IRIS_ISO"] = str(iso)
    return subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
        env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=_DELAI,
        encoding="utf-8", errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def _vivant(racine: Path) -> bool:
    """Le volume répond-il encore ? L'utilisateur a pu l'éjecter."""
    return os.path.isdir(racine)


def monter(iso: Path) -> Path:
    """Monte l'image et rend son dossier racine. Une image déjà montée est
    reprise telle quelle. Lève `ErreurAffichable`."""
    if sys.platform != "win32":
        raise ErreurAffichable(N_("Opening a Blu-ray image needs Windows: mount it "
                                  "yourself, then open its folder."))
    with _verrou:
        connu = _montes.get(iso)
        if connu is not None and _vivant(connu.racine):
            return connu.racine
        try:
            rendu = _powershell(_MONTER, iso)
            if rendu.returncode != 0:
                raise OSError(rendu.stderr.strip() or f"code {rendu.returncode}")
            etat = json.loads(rendu.stdout)
            montage = _Montage(Path(etat["racine"]), a_nous=not etat["deja"])
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as e:
            _log.warning("cannot mount %s (%s)", iso, e)
            raise ErreurAffichable(N_("Cannot open {file}: {error}"),
                                   file=iso.name, error=e) from e
        _montes[iso] = montage
        return montage.racine


def demonter(iso: Path) -> None:
    """Démonte l'image si IRIS l'a montée ; ne lève jamais."""
    with _verrou:
        montage = _montes.pop(iso, None)
        if montage is None or not montage.a_nous:
            return
        try:
            rendu = _powershell(_DEMONTER, iso)
            if rendu.returncode != 0:
                _log.warning("cannot dismount %s (%s)", iso, rendu.stderr.strip())
        except (OSError, subprocess.SubprocessError) as e:
            _log.warning("cannot dismount %s (%s)", iso, e)


def demonter_tout() -> None:
    with _verrou:                 # un montage en cours se termine, et se défait
        montes = list(_montes)
    for iso in montes:
        demonter(iso)


def origine(racine: Path) -> Optional[Path]:
    """L'image montée à cette racine, ou None."""
    return next((iso for iso, montage in list(_montes.items())
                 if montage.racine == racine), None)


def chemin_affiche(chemin: Path) -> Path:
    r"""Le chemin tel qu'on le montre : `D:\Films\Film.iso\BDMV`, pas
    `\\?\Volume{…}\BDMV`."""
    for iso, montage in list(_montes.items()):
        if chemin == montage.racine or montage.racine in chemin.parents:
            return iso / chemin.relative_to(montage.racine)
    return chemin

"""
tests/test_dossier_temporaire.py — Deux IRIS ouverts ne se gênent pas (IE-227).

L'extrait de contrôle, la comparaison des passes, l'image de proportion et la
piste extraite pour le recalage portaient le seul nom de la source dans le
dossier temporaire du système : deux IRIS sur des sources de même nom écrivaient
le même fichier, et l'un effaçait celui de l'autre.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent

# Un IRIS : il rend les quatre chemins, en ayant écrit dans l'un d'eux.
_IRIS = """
import json
from pathlib import Path
from types import SimpleNamespace
from core import encoder, muxer, sar, sync

source = Path("Film.mkv")
vus = []

def _popen(cmd, **kw):
    vus.append(cmd[-1])
    raise OSError("rien a lancer")

sync.subprocess = SimpleNamespace(Popen=_popen, DEVNULL=None, PIPE=None)
try:
    sync.extract_subtitle(source, 0)
except sync.ExtractionImpossible:
    pass
chemins = [muxer.sample_output_path(source), encoder.comparaison_output_path(source),
           sar.chemin_apercu(SimpleNamespace(path=source)), Path(vus[0])]
chemins[0].write_bytes(b"extrait")
print(json.dumps([str(chemin) for chemin in chemins]))
"""


def _lancer(temporaire: Path) -> list[Path]:
    env = {**os.environ, "TEMP": str(temporaire), "TMP": str(temporaire),
           "TMPDIR": str(temporaire), "PYTHONPATH": str(RACINE)}
    rendu = subprocess.run([sys.executable, "-c", _IRIS], cwd=RACINE, env=env,
                           capture_output=True, text=True, timeout=60)
    assert rendu.returncode == 0, rendu.stderr
    return [Path(chemin) for chemin in json.loads(rendu.stdout)]


def test_deux_iris_n_écrivent_pas_les_mêmes_fichiers(tmp_path):
    un, deux = _lancer(tmp_path), _lancer(tmp_path)
    communs = {chemin.name for chemin in un if chemin in deux}
    assert not communs, f"même fichier pour deux IRIS : {communs}"
    assert all(tmp_path in chemin.parents for chemin in un + deux)


def test_rien_ne_reste_après_la_sortie(tmp_path):
    _lancer(tmp_path)
    assert list(tmp_path.iterdir()) == []

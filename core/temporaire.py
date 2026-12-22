"""
core/temporaire.py — Le dossier temporaire de cet IRIS (IE-227).

Les fichiers qui ne servent qu'à regarder ou à mesurer (extrait de contrôle,
comparaison, piste extraite) portent le nom de la source : dans le dossier du
système, deux IRIS ouverts sur des sources de même nom écrivaient le même.
"""
from __future__ import annotations

import atexit
import shutil
import tempfile
import threading
from pathlib import Path

_dossier: Path | None = None
_verrou = threading.Lock()


def dossier() -> Path:
    """Créé au premier besoin, effacé à la sortie. Recréé si un nettoyage du
    système l'a emporté."""
    global _dossier
    with _verrou:
        if _dossier is None or not _dossier.is_dir():
            _dossier = Path(tempfile.mkdtemp(prefix="iris_encode_"))
            # Un fichier encore ouvert dans mpv ne doit pas gêner la sortie.
            atexit.register(shutil.rmtree, _dossier, ignore_errors=True)
        return _dossier

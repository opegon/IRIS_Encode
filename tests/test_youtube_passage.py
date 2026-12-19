"""
tests/test_youtube_passage.py — Un passage d'une vidéo YouTube (IE-218) : les
temps lus dans les adresses, la commande, et l'arrêt de tout l'arbre de
processus.

Aucun appel réseau : yt-dlp est joué par un script Python.
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import pytest

from core import youtube
from core.i18n import ErreurAffichable

URL = "https://www.youtube.com/watch?v=abc123"
FR = youtube.SousTitre("fr", "fr", "French", auto=False)
VIDEO = youtube.Video(url=URL, ident="abc123", titre="Un film", duree=5400.0,
                      formats={2160: "401", 1080: "248"}, audio="140",
                      sous_titres=[FR])


# ─── Temps ────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("texte, attendu", [
    (URL + "&t=93s", ("abc123", 93.0)),
    ("https://youtu.be/abc123?si=xx&t=93", ("abc123", 93.0)),
    ("https://www.youtube.com/watch?t=1m33s&v=abc123", ("abc123", 93.0)),
    ("https://youtu.be/abc123?t=1h2m3s", ("abc123", 3723.0)),
    ("https://www.youtube.com/embed/abc123?start=93", ("abc123", 93.0)),
    ("https://www.youtube.com/shorts/abc123", ("abc123", None)),
    ("https://youtu.be/abc123#t=93", ("abc123", 93.0)),
    ("youtu.be/abc123?t=93", ("abc123", 93.0)),
    ("1:43", None),
    ("https://example.com/watch?v=abc123&t=3", None),
])
def test_lire_adresse(texte, attendu):
    assert youtube.lire_adresse(texte) == attendu


@pytest.mark.parametrize("url, fin, attendu", [
    (URL + "&t=93", "https://youtu.be/abc123?t=103", (93, 103)),
    (URL + "&t=93", "1:43", (93, 103)),
    (URL, "1:43", (0, 103)),
])
def test_passage(url, fin, attendu):
    pa = youtube.lire_passage(url, fin, VIDEO)
    assert (pa.debut, pa.fin) == attendu


def test_fin_vide_la_video_entiere():
    assert youtube.lire_passage(URL + "&t=93", "  ", VIDEO) is None


@pytest.mark.parametrize("fin, message", [
    ("abc", "not understood"), ("nan", "not understood"),
    ("inf", "not understood"), ("-5", "not understood"),
    ("https://example.com/x?t=103", "not understood"),
    ("1:33", "after the start"), ("0:10", "after the start"),
    ("2:00:00", "past the end"),
    ("https://youtu.be/abc123", "no time"),
    ("https://youtu.be/autre?t=103", "another video"),
])
def test_fin_refusee(fin, message):
    with pytest.raises(ErreurAffichable, match=message):
        youtube.lire_passage(URL + "&t=93", fin, VIDEO)


# ─── Commande ─────────────────────────────────────────────────────────────────

def _commande(tmp_path, passage=None) -> list[str]:
    return youtube.commande(Path("y"), Path("d"), "ff", VIDEO, 1080, [FR],
                            tmp_path, passage)


def test_commande_d_un_passage(tmp_path):
    cmd = _commande(tmp_path, youtube.Passage(93.0, 103.0))
    assert cmd[cmd.index("--download-sections") + 1] == "*93.0-103.0"
    assert cmd[cmd.index("-o") + 1] == "%(title)s [%(id)s] [1m33s-1m43s].%(ext)s"
    assert "--write-subs" in cmd
    # La coupe exacte réencoderait ; les sous-titres entiers se recalent après.
    assert "--embed-subs" not in cmd and "--force-keyframes-at-cuts" not in cmd


def test_sans_passage_la_commande_ne_change_pas(tmp_path):
    cmd = _commande(tmp_path)
    assert "--embed-subs" in cmd
    assert cmd[cmd.index("-o") + 1] == "%(title)s [%(id)s].%(ext)s"
    assert "--download-sections" not in cmd


def test_nom_d_un_passage_au_dela_d_une_heure():
    assert youtube.nom_passage(youtube.Passage(0, 3723.5)) == "0m00s-1h02m03.5s"


# ─── Arrêt ────────────────────────────────────────────────────────────────────

def test_annuler_arrete_aussi_les_enfants(tmp_path):
    """yt-dlp.exe relance un second processus, qui lance ffmpeg : tuer le seul
    premier laissait les autres télécharger, et le tube ouvert."""
    temoin = tmp_path / "battement"
    enfant = (f"import time\nfor _n in range(150):\n"
              f"    open({str(temoin)!r}, 'a').write('x')\n    time.sleep(0.1)\n")
    script = tmp_path / "faux.py"
    script.write_text(
        f"import subprocess, sys, time\n"
        f"subprocess.Popen([sys.executable, '-c', {enfant!r}])\n"
        f"time.sleep(1)\nprint('IRIS-PROGRES 10.0%', flush=True)\ntime.sleep(15)\n",
        encoding="utf-8")
    dl = youtube.Telechargement()
    t0 = time.monotonic()
    produit = dl.lancer([sys.executable, str(script)], VIDEO, tmp_path,
                        lambda p: dl.annuler())
    assert produit is None
    assert time.monotonic() - t0 < 10
    taille = temoin.stat().st_size
    assert taille > 0
    time.sleep(0.6)
    assert temoin.stat().st_size == taille


def test_nettoyer_attend_un_fichier_encore_verrouille(tmp_path):
    morceau = tmp_path / "Un film [abc123].mkv.part"
    if sys.platform != "win32":
        pytest.skip("verrou de fichier propre à Windows")
    pris = subprocess.Popen(
        [sys.executable, "-c",
         f"import time\nff = open({str(morceau)!r}, 'w')\n"
         f"print('pris', flush=True)\ntime.sleep(0.7)"],
        stdout=subprocess.PIPE)
    try:
        pris.stdout.readline()
        youtube._nettoyer(tmp_path, "abc123", time.time() - 5)
        assert not morceau.exists()
    finally:
        pris.wait()
        pris.stdout.close()


# ─── Serveur muet ─────────────────────────────────────────────────────────────

def _faux(tmp_path, corps: str) -> tuple[list[str], Path]:
    """Un faux yt-dlp qui note chaque lancement dans `essais`."""
    essais, script = tmp_path / "essais", tmp_path / "faux.py"
    script.write_text(
        f"import sys, time\nfrom pathlib import Path\n"
        f"essais = Path({str(essais)!r})\n"
        f"with essais.open('a') as fi:\n    fi.write('x')\n"
        f"rang = essais.stat().st_size\n"
        f"sortie = Path({str(tmp_path / 'Un film [abc123].mkv')!r})\n" + corps,
        encoding="utf-8")
    return [sys.executable, str(script)], essais


_REUSSITE = ("sortie.write_bytes(b'mkv')\n"
             "print('IRIS-FICHIER ' + str(sortie), flush=True)\n")


@pytest.mark.parametrize("premier", [
    "time.sleep(20)",                         # serveur muet
    "print('ERROR: ffmpeg exited with code 3436169992'); sys.exit(1)",   # HTTP 403
])
def test_un_serveur_qui_ne_repond_pas_est_relance(tmp_path, monkeypatch, premier):
    monkeypatch.setattr(youtube, "_DELAI_REPONSE_S", 2)
    cmd, essais = _faux(tmp_path, f"if rang == 1:\n    {premier}\n" + _REUSSITE)
    produit = youtube.Telechargement().lancer_passage(cmd, VIDEO, tmp_path,
                                                      lambda part: None)
    assert produit is not None and produit.is_file()
    assert essais.stat().st_size == 2


def test_un_serveur_toujours_muet_finit_par_un_message(tmp_path, monkeypatch):
    monkeypatch.setattr(youtube, "_DELAI_REPONSE_S", 1)
    cmd, essais = _faux(tmp_path, "time.sleep(20)\n")
    with pytest.raises(ErreurAffichable, match="does not answer"):
        youtube.Telechargement().lancer_passage(cmd, VIDEO, tmp_path,
                                                lambda part: None)
    assert essais.stat().st_size == youtube._ESSAIS_PASSAGE


def test_un_telechargement_commence_n_est_pas_interrompu(tmp_path, monkeypatch):
    monkeypatch.setattr(youtube, "_DELAI_REPONSE_S", 1)
    cmd, essais = _faux(
        tmp_path, "sortie.with_suffix('.mkv.part').write_bytes(b'x')\n"
                  "time.sleep(2.5)\n" + _REUSSITE)
    assert youtube.Telechargement().lancer_passage(cmd, VIDEO, tmp_path,
                                                   lambda part: None)
    assert essais.stat().st_size == 1


def test_une_autre_erreur_n_est_pas_retentee(tmp_path):
    cmd, essais = _faux(tmp_path,
                        "print('ERROR: Video unavailable')\nsys.exit(1)\n")
    with pytest.raises(ErreurAffichable, match="Video unavailable"):
        youtube.Telechargement().lancer_passage(cmd, VIDEO, tmp_path,
                                                lambda part: None)
    assert essais.stat().st_size == 1

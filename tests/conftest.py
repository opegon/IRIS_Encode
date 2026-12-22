"""
tests/conftest.py — Aucun test ne laisse de trace dans les modules.

Les chemins d'outils et le drapeau de disponibilité vivent en variables de
module, posés une fois au démarrage par `IrisEncodeApp.__init__`. Un test qui
construit l'application les modifie donc **pour tous les tests suivants** :
`test_muxer` attendait `"mkvmerge"` et recevait le chemin absolu du binaire,
selon l'ordre d'exécution. Le symptôme se déplaçait avec l'ordre, ce qui est la
pire forme d'échec.

Cette sauvegarde-restauration rend l'isolation automatique : un test peut
construire l'application sans y penser.
"""
from __future__ import annotations

import pytest

from core import i18n

# L'interface se teste en français, la langue de l'utilisateur : depuis que les
# textes sont en anglais dans le code (IE-87), un test qui vérifie un message
# français vérifie aussi que sa traduction n'a pas bougé.
i18n.init("fr")

@pytest.fixture(params=["en", "fr"])
def langue(request):
    """IE-94 : un test qui la demande tourne dans chaque langue livrée ; le
    français ci-dessus est rétabli après."""
    i18n.init(request.param)
    yield request.param
    i18n.init("fr")


# (module, nom de la variable) — l'état global que l'application pose.
_GLOBALES = [
    ("core.muxer",    "_mkvmerge_path"),
    ("core.scanner",  "_ffprobe_path"),
    ("core.encoder",  "_ffmpeg_path"),
    ("core.sync",     "_ffmpeg_path"),
    ("core.preview",  "_mpv_path"),
    ("core.decision", "_STRIP_DV_AVAILABLE"),
    # L'app pose le main10 en SDR d'après le vrai sondage (IE-201) : sur une
    # machine NVIDIA, un nom de sortie SDR d'un test suivant gardait `10bit`.
    ("core.decision", "_HEVC_SDR_10_BITS"),
    ("core.decision", "_FACTEURS_CACHE"),
    ("core.dovi",     "_ffmpeg_dv"),
    ("core.dovi",     "_refus_pilote"),
    # L'app pose le vrai seconv de `bin/` : sans restauration, un PGS d'un
    # test suivant passait à l'OCR (test_remux après test_profil_actif).
    ("core.ocr",      "_seconv"),
    # CR-146 : outils DVD, shader de super-résolution, caches et drapeaux
    # d'illisibilité, que l'application ou un test posent aussi.
    ("core.dvd",              "_ffmpeg"),
    ("core.dvd",              "_ffprobe"),
    ("core.super_resolution", "_shader"),
    ("core.decision",         "_NEAR_1080P_CACHE"),
    ("core.scanner",          "_ESTIMATIONS_SAR"),
    ("core.scanner",          "_ECHECS_ENTRELACEMENT"),
    ("core.config",           "_illisible"),
    ("core.profiles",         "_illisible"),
]


def _garder_les_globales():
    """Restaure les variables de module à la reprise. Un dictionnaire ou
    un ensemble est copié : modifié sur place, sa référence ne garderait rien."""
    import copy
    import importlib

    avant = []
    for nom_module, nom_var in _GLOBALES:
        module = importlib.import_module(nom_module)
        valeur = getattr(module, nom_var)
        if isinstance(valeur, (dict, set, list)):
            valeur = copy.copy(valeur)
        avant.append((module, nom_var, valeur))

    yield

    for module, nom_var, valeur in avant:
        setattr(module, nom_var, valeur)


@pytest.fixture(autouse=True)
def globales_isolees():
    """Après chaque test."""
    yield from _garder_les_globales()


@pytest.fixture(autouse=True, scope="module")
def globales_isolees_du_module():
    """Après chaque fichier. Une fixture de module qui construit l'application
    passe avant celle de fonction, qui gardait alors l'état déjà modifié : le
    fichier suivant en héritait (IE-226)."""
    yield from _garder_les_globales()


@pytest.fixture(autouse=True)
def donneurs_factices(monkeypatch):
    """Un donneur fabriqué vide, ou seulement nommé, par un test ne se lit pas
    par ffprobe : sa
    piste audio est décrite comme un E-AC3 5.1, recopié par tout profil. Un
    vrai fichier reste lu (IE-125 : une greffe suit la règle audio du profil)."""
    from core import scanner
    from core.scanner import AudioTrack

    reelle = scanner.pistes_audio

    def pistes_audio(path):
        try:
            vide = path.stat().st_size == 0
        except OSError:
            vide = True
        if not vide:
            return reelle(path)
        return [AudioTrack(index=i, codec="eac3", channels=6, language="",
                           title="", bitrate=640_000) for i in range(8)]

    monkeypatch.setattr(scanner, "pistes_audio", pistes_audio)


def pytest_configure(config):
    """La migration et l'ajout des presets livrés (IE-208, IE-210) coupés
    pour toute la session, avant toute fixture : une fixture de module qui
    construit l'application (`test_accueil.parcours`) passe avant celles de
    fonction, et réécrivait le `profiles.toml` et le `config.toml` du dépôt."""
    from core import profiles
    profiles.MIGRER_PRESETS = False


@pytest.fixture(autouse=True)
def sans_migration_presets(monkeypatch):
    """Un `profiles.toml` d'essai (`[p]`…) n'est pas passé aux presets livrés
    (IE-208) : seuls les tests de la migration la rallument."""
    from core import profiles
    monkeypatch.setattr(profiles, "MIGRER_PRESETS", False)


@pytest.fixture(autouse=True)
def analyses_isolees(tmp_path, monkeypatch):
    """Les analyses d'entrelacement d'un test s'écrivent dans son dossier
    temporaire, jamais dans `data/analyses.json` de l'installation, et ne
    passent pas au test suivant."""
    from core import analyses, scanner
    monkeypatch.setattr(analyses, "CHEMIN", tmp_path / "analyses.json")
    monkeypatch.setattr(analyses, "_en_cours", {})
    monkeypatch.setattr(analyses, "_ecrit_le", None)
    monkeypatch.setattr(analyses, "_a_ecrire", False)
    monkeypatch.setattr(scanner, "_ECHECS_ENTRELACEMENT", set())

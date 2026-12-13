"""
core/config.py — Lecture/écriture config.toml.

Fournit les valeurs par défaut et des helpers pour accéder aux sections
fréquemment utilisées (bin_dir, largeurs de colonnes).
"""
from __future__ import annotations

import os
import logging
import threading
import tomllib
from pathlib import Path
from typing import Any

import tomli_w

from core.profiles import RENOMMAGES_LIVRES

APP_DIR     = Path(__file__).resolve().parent.parent
CONFIG_PATH = APP_DIR / "config.toml"

_log = logging.getLogger("iris_encode.config")

_DEFAULTS: dict[str, Any] = {
    "app": {
        # Langue de l'interface (« en », « fr »…). Vide = jamais choisie :
        # main.py prend celle de Windows au premier lancement et l'écrit ici
        # (IE-92) ; ensuite, c'est l'écran Options qui la change.
        "language": "",
        # Profil sélectionné au dernier lancement. Vide = jamais choisi, on
        # prend alors le premier de profiles.toml.
        "active_profile": "",
        # Dossier proposé quand celui d'une source est en lecture seule — un
        # ISO monté (IE-118). Vide = le dossier Vidéos de l'utilisateur.
        "output_dir": "",
        # Dossier des vidéos téléchargées depuis YouTube (IE-180). Vide = jamais
        # choisi : le premier téléchargement le demande.
        "youtube_dir": "",
        # Durée minimale, en minutes, d'un titre de Blu-ray listé (IE-120) :
        # écarte menus et boucles. Celle de MakeMKV.
        "min_title_minutes": 2,
        # Presets livrés déjà proposés à profiles.toml (IE-210) : un preset
        # ajouté par une version, puis supprimé, ne revient pas.
        "presets_proposes": [],
        # Migrations de profiles.toml faites une fois (IE-214, fusion
        # d'Anime dans Series) : une migration notée ne se refait pas.
        "migrations_profils": [],
    },
    "ffmpeg": {
        "fetch_url":    "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip",
        "auto_install": True,
        "bin_dir":      "./bin",
    },
    "updates": {
        "check_on_startup": True,
        # Mise à jour d'IRIS ENCODE elle-même, par updater.py avant le
        # lancement : "ask" (demander, « O » présélectionné), "auto", "off".
        "app": "ask",
    },
    "meta": {
        "omdb_api_key": "",
    },
    # Sous-titres téléchargés depuis l'écran F9 (core/opensubtitles.py). La
    # clé se crée sur opensubtitles.com/consumers ; le compte sert au
    # téléchargement. config.toml n'est pas suivi par git.
    "opensubtitles": {
        "api_key":  "",
        "username": "",
        "password": "",
    },
    # Services dont la clé manque et qu'on ne veut plus se voir demander au
    # lancement (IE-101) : identifiants de core/cles.py.
    "cles": {
        "ne_plus_demander": [],
    },
    # La veille pendant les traitements (`core/veille.py`). `action_fin` est
    # ce que fait la machine après un lot dont on a coché « Après le lot » ;
    # l'interrupteur, lui, repart à « non » à chaque lot.
    "energie": {
        "empecher_veille": True,
        "action_fin":      "rien",
    },
    "decision": {
        "near_1080p_min_width":  1600,
        "near_1080p_min_height":  850,
    },
    "stats": {
        "encode_speed": {},
    },
    "tui": {
        "browser": {
            # Largeurs réglées à l'usage : les colonnes numériques n'ont besoin
            # que de leur contenu, et la place gagnée va au nom de fichier et
            # aux pistes audio — les deux seules qui débordent vraiment.
            "columns": {
                "fichier":      50,
                "taille":        8,
                "resolution":   10,
                "duree":         7,   # « 3:17:24 » — sept caractères dès une heure
                "debit":         6,
                "codec":         6,
                "dolby_vision":  8,
                "decision":      8,
                "estim":        14,
                "temps_estim":   9,
                "audio":        20,
            }
        }
    },
}


def _deep_merge(base: dict, override: dict) -> dict:
    """
    Fusionne `override` dans `base`, sans jamais partager de sous-dictionnaire.

    La récursion porte sur **toute** valeur de type dict, des deux côtés. Celles
    de `base` comptent autant que celles d'`override` : `dict(base)` seul ne
    recopiait que le premier niveau, et toute branche qu'`override` ne mentionne
    pas restait *celle de base*. Sur `_deep_merge(_DEFAULTS, user)` — un
    config.toml sans section `[tui]`, par exemple — cfg['tui'] était le `[tui]`
    du module : `reset_browser_columns` y supprimait alors les colonnes par
    défaut, et l'écran suivant s'ouvrait sur un KeyError.
    """
    result = {k: _deep_merge(v, {}) if isinstance(v, dict) else v
              for k, v in base.items()}
    for k, v in override.items():
        if isinstance(v, dict):
            existant = result.get(k)
            result[k] = _deep_merge(existant if isinstance(existant, dict) else {}, v)
        else:
            result[k] = v
    return result


class ConfigIllisible(OSError):
    """config.toml n'a pas pu être lu : la session ne le réécrit pas."""


# L'erreur de lecture de config.toml, ou None s'il a été lu (ou n'existe pas).
# Tant qu'elle est posée, `save` refuse d'écrire : le fichier garde les clés
# d'API et le mot de passe que l'utilisateur y a mis, et reste réparable à la
# main, comme profiles.toml (CR-43).
_illisible: str | None = None


def illisible() -> str | None:
    """Pourquoi config.toml n'a pas pu être lu, ou None."""
    return _illisible


# Les clés de config.toml lues avec un type faux et ramenées au défaut
# (`[app] language = 1`, `tui = 1`…), sous la forme « app.language ».
_corrigees: list[str] = []


def corrigees() -> list[str]:
    """Les clés de config.toml ramenées au défaut au dernier chargement."""
    return list(_corrigees)


def _nombre(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _conforme(v: Any, defaut: Any) -> bool:
    """`v` a-t-il le type de `defaut` ? Un booléen n'est pas un nombre, un
    entier vaut pour un décimal et inversement, une liste n'a que des textes."""
    if isinstance(defaut, bool):
        return isinstance(v, bool)
    if _nombre(defaut):
        return _nombre(v)
    if isinstance(defaut, list):
        return isinstance(v, list) and all(isinstance(e, str) for e in v)
    return isinstance(v, type(defaut))


def _conformer(cfg: dict, defauts: dict, chemin: str, fautes: list[str]) -> None:
    """Ramène au défaut, dans `cfg`, toute valeur dont le type diffère de celui
    de `defauts` (CR-121). Un fichier syntaxiquement valide mais mal typé
    passait le contrôle de CR-43 et fermait l'application au lancement :
    `tui = 1` dans `get_column_widths`, `app = "x"` dans `assurer_langue`.
    """
    for cle, defaut in defauts.items():
        if cle not in cfg:
            continue
        v, nom = cfg[cle], f"{chemin}.{cle}" if chemin else cle
        if isinstance(defaut, dict):
            if isinstance(v, dict):
                _conformer(v, defaut, nom, fautes)
            else:
                cfg[cle] = _deep_merge({}, defaut)
                fautes.append(nom)
        elif isinstance(defaut, str) and _nombre(v):
            # `password = 1234` sans guillemets : c'est le texte voulu.
            cfg[cle] = str(v)
        elif not _conforme(v, defaut):
            cfg[cle] = list(defaut) if isinstance(defaut, list) else defaut
            fautes.append(nom)


def _conformer_libres(cfg: dict, fautes: list[str]) -> None:
    """Les branches dont `_DEFAULTS` ne fixe pas les clés : les vitesses
    mesurées (des nombres) et les largeurs de colonnes de chaque écran (des
    entiers positifs). Une entrée d'un autre type est retirée."""
    vitesses = cfg["stats"]["encode_speed"]
    for codec in [c for c, v in vitesses.items() if not _nombre(v)]:
        del vitesses[codec]
        fautes.append(f"stats.encode_speed.{codec}")
    for ecran in list(cfg["tui"]):
        branche = cfg["tui"][ecran]
        if not isinstance(branche, dict):
            del cfg["tui"][ecran]
            fautes.append(f"tui.{ecran}")
            continue
        colonnes = branche.get("columns")
        if colonnes is None:
            continue
        if not isinstance(colonnes, dict):
            del branche["columns"]
            fautes.append(f"tui.{ecran}.columns")
            continue
        for col in [c for c, v in colonnes.items()
                    if not (isinstance(v, int) and not isinstance(v, bool) and v > 0)]:
            del colonnes[col]
            fautes.append(f"tui.{ecran}.columns.{col}")


def load() -> dict[str, Any]:
    """Charge config.toml en appliquant les valeurs par défaut.

    Un fichier illisible — une faute de frappe à la main — fait tourner la
    session sur les valeurs par défaut **sans le réécrire** : la moindre
    écriture (la langue au démarrage, une largeur de colonne) l'aurait
    remplacé, identifiants compris (CR-43). Voir `illisible()`.

    Une valeur d'un type faux est ramenée au défaut de sa clé, et nommée par
    `corrigees()` (CR-121).
    """
    global _illisible
    _illisible = None
    _corrigees.clear()
    if not CONFIG_PATH.exists():
        return _deep_merge({}, _DEFAULTS)
    try:
        with CONFIG_PATH.open("rb") as f:
            user = tomllib.load(f)
    except Exception as e:
        _illisible = str(e) or type(e).__name__
        return _deep_merge({}, _DEFAULTS)
    cfg = _deep_merge(_DEFAULTS, user)
    _conformer(cfg, _DEFAULTS, "", _corrigees)
    _conformer_libres(cfg, _corrigees)
    return cfg


# Deux threads écrivent la configuration : le thread d'interface quand une
# largeur de colonne change, et le worker d'encodage quand il enregistre une
# vitesse mesurée (`tui/common.record_measured_speed`, appelé sous
# `@work(thread=True)`). Un encodage dure des heures ; la fenêtre est étroite
# mais le coût est la configuration entière.
_VERROU_ECRITURE = threading.Lock()


def save(cfg: dict[str, Any]) -> None:
    """Écrit config.toml — entièrement, ou pas du tout.

    L'écriture directe ouvrait le fichier en `"wb"`, ce qui **tronque avant
    d'écrire** : une coupure à mi-course laissait un TOML invalide, et
    l'application ne redémarrait plus. On écrit donc à côté, puis on remplace
    d'un seul geste — `os.replace` est atomique sur NTFS comme sur POSIX.

    C'est la famille de la v0.8.1.4 par un autre chemin : un fichier de
    configuration cassé se paie au lancement suivant, loin de sa cause.
    """
    if _illisible is not None:
        raise ConfigIllisible(f"config.toml unreadable, not rewritten: {_illisible}")
    with _VERROU_ECRITURE:
        provisoire = CONFIG_PATH.with_name(CONFIG_PATH.name + ".tmp")
        try:
            with provisoire.open("wb") as f:
                tomli_w.dump(cfg, f)
                f.flush()
                # Sans fsync, `os.replace` peut publier un fichier dont le
                # contenu n'a pas encore atteint le disque : sur coupure
                # secteur, on remplace un bon fichier par un vide.
                os.fsync(f.fileno())
            os.replace(provisoire, CONFIG_PATH)
        except BaseException:
            provisoire.unlink(missing_ok=True)
            raise


def enregistrer(cfg: dict[str, Any]) -> str | None:
    """`save`, sans jamais lever : rend la cause d'un échec, ou None.

    Un antivirus ou un client de synchronisation qui tient config.toml au
    moment du `os.replace`, et c'est `OSError` : levée dans un gestionnaire
    Textual ou un worker, elle fermait l'application, au milieu d'un lot
    (CR-64, CR-77). Un réglage non enregistré se dit ; il ne coûte pas la
    session.
    """
    try:
        save(cfg)
    except OSError as e:
        _log.warning("config.toml not saved: %s", e)
        return str(e)
    return None


def assurer_langue(cfg: dict[str, Any]) -> str:
    """La langue de l'interface. Au premier lancement (réglage vide), celle du
    système, écrite aussitôt dans config.toml (IE-92) : la détection n'a lieu
    qu'une fois, ensuite le réglage de l'utilisateur prime. Un config.toml
    impossible à écrire n'empêche pas de démarrer — on redétectera au suivant.
    """
    from core import i18n
    app = cfg.setdefault("app", {})
    if not app.get("language"):
        app["language"] = i18n.langue_initiale(i18n.langue_systeme(),
                                               i18n.langues_disponibles())
        try:
            save(cfg)
        except OSError:
            pass
    return app["language"]


def get_active_profile(cfg: dict[str, Any], profile_ids) -> str:
    """Le profil actif à retenir au démarrage, garanti présent dans la liste.

    Le choix du profil est un état de session, pas une propriété du fichier de
    profils : l'application rouvre sur celui qu'on utilisait la dernière fois.
    À défaut — premier lancement, ou profil disparu depuis, renommé ou effacé à
    la main dans profiles.toml — on retombe sur le premier du fichier.

    Sans cette mémoire, l'actif était le premier du fichier à chaque lancement.
    Un profil `delete_source = true` posé en tête devenait donc actif au
    démarrage, et effaçait les sources d'un lot lancé sans regarder.
    """
    ids = list(profile_ids)
    if not ids:
        raise ValueError("no profile to activate")
    retenu = cfg.get("app", {}).get("active_profile", "")
    if retenu not in ids:
        # Profil livré renommé depuis (IE-112) : `profiles.load_all` a migré
        # le fichier, la mémoire du profil actif suit.
        retenu = RENOMMAGES_LIVRES.get(retenu, retenu)
    if retenu in ids:
        return retenu
    # Profil retiré par le passage aux presets (IE-208) : le preset film plutôt
    # que le premier du fichier, une série.
    return "film_1080p" if "film_1080p" in ids else ids[0]


def set_active_profile(cfg: dict[str, Any], profile_id: str) -> str | None:
    """Mémorise le profil actif et écrit config.toml ; rend la cause d'un
    échec d'écriture, ou None (voir `enregistrer`)."""
    cfg.setdefault("app", {})["active_profile"] = profile_id
    return enregistrer(cfg)


def get_bin_dir(cfg: dict[str, Any]) -> Path:
    raw = cfg.get("ffmpeg", {}).get("bin_dir", "./bin")
    p = Path(raw)
    return p if p.is_absolute() else APP_DIR / p


# Largeurs minimales imposées par le contenu, non par le goût. `fmt_duration`
# rend sept caractères dès qu'il y a des heures : en dessous, « 3:17:24 »
# s'affiche « 3:17:2 » — une durée valide et fausse. Ces planchers valent à la
# lecture comme au redimensionnement, parce qu'une largeur trop courte a pu
# être persistée avant qu'ils existent.
COLUMN_MIN_WIDTHS: dict[str, int] = {
    # « 999.9 Go » — huit caractères. Le dry-run en persistait six : « 34.6 … »
    # (UX-20).
    "taille":       8,
    "duree":        7,   # « 3:17:24 »
    "temps_estim":  7,
    # « → HEVC → HDR10 » et « → HEVC → SDR ⚠ » font quatorze caractères. À huit,
    # la colonne rendait « → HEVC → » : le sort du Dolby Vision — conservé,
    # converti en HDR10, aplati en SDR — disparaissait, et les trois sorties
    # s'affichaient à l'identique. `decision` sur l'accueil, `action` sur le
    # dry-run, même libellé des deux côtés.
    "decision":    14,
    "action":      14,
    # « DV:P8.1 » — sept caractères. Les deux écrans nomment cette colonne
    # différemment, le plancher vaut pour les deux noms.
    "dolby_vision": 7,
    "dv":           7,
}

# Ces planchers ne se maintiennent pas à la main : `tests/test_troncature.py`
# énumère les libellés que chaque colonne peut produire et échoue si l'un
# dépasse.


def _plancher(widths: dict[str, int]) -> dict[str, int]:
    """Relève les colonnes tombées sous ce que leur contenu exige."""
    return {k: max(v, COLUMN_MIN_WIDTHS[k]) if k in COLUMN_MIN_WIDTHS else v
            for k, v in widths.items()}


def get_column_widths(cfg: dict[str, Any]) -> dict[str, int]:
    return _plancher(
        _DEFAULTS["tui"]["browser"]["columns"]
        | cfg.get("tui", {}).get("browser", {}).get("columns", {})
    )


def reset_browser_columns(cfg: dict[str, Any]) -> None:
    """
    Oublie les largeurs mémorisées du browser, en mémoire seulement.

    L'écran d'accueil repart des valeurs par défaut à chaque lancement : une
    disposition stable, qu'on retrouve identique d'une session à l'autre, vaut
    mieux qu'un réglage qui dérive au fil des redimensionnements ponctuels.
    Le redimensionnement reste disponible pendant la session.

    Le fichier n'est pas réécrit ici : rien ne justifie une écriture disque à
    chaque démarrage.
    """
    cfg.get("tui", {}).get("browser", {}).pop("columns", None)


def set_column_width(cfg: dict[str, Any], col: str, width: int) -> None:
    (cfg
     .setdefault("tui", {})
     .setdefault("browser", {})
     .setdefault("columns", {}))[col] = width


def get_encode_speed(cfg: dict[str, Any], codec: str) -> float | None:
    """Vitesse d'encodage mesurée (x temps réel) pour un codec, ou None si pas encore de donnée."""
    v = cfg.get("stats", {}).get("encode_speed", {}).get(codec)
    return float(v) if v else None


def update_encode_speed(cfg: dict[str, Any], codec: str, measured: float, alpha: float = 0.25) -> None:
    """Met à jour la moyenne mobile de vitesse d'encodage mesurée pour un codec."""
    if measured <= 0:
        return
    speeds = cfg.setdefault("stats", {}).setdefault("encode_speed", {})
    prev = speeds.get(codec)
    speeds[codec] = measured if not prev else prev + (measured - prev) * alpha


# Estim. et Résolution comme leur contenu (CR-137) : « 435 Ko (+28% » coupé
# sans ellipse à 12, comme l'accueil qui en donne 14 ; « 720x480→1920x1080 » et
# « 1920x1080 désentr. » en 18. La place vient de colonnes plus larges que tout
# ce qu'elles affichent : Durée (7, « 3:17:24 »), Action (14), DV (« → HDR10 »).
_DRYRUN_COL_DEFAULTS: dict[str, int] = {
    "fichier":     30,
    "taille":       8,
    "duree":        7,
    "estim":       14,
    "temps_estim": 9,
    "action":      14,
    "conteneur":    7,
    "dv":           8,
    "bitrate":     12,
    "res":         18,
    "audio":       16,
}


def get_dryrun_column_widths(cfg: dict[str, Any]) -> dict[str, int]:
    return _plancher(
        _DRYRUN_COL_DEFAULTS
        | cfg.get("tui", {}).get("dryrun", {}).get("columns", {})
    )


def set_dryrun_column_width(cfg: dict[str, Any], col: str, width: int) -> None:
    (cfg
     .setdefault("tui", {})
     .setdefault("dryrun", {})
     .setdefault("columns", {}))[col] = width


# « Source » portait deux sens — le motif de sélection pour l'audio, le titre
# déclaré pour les sous-titres. Séparées, les deux colonnes tiennent dans la
# largeur qu'occupait l'ancienne à elle seule, à quatre colonnes près.
_TRACKS_COL_DEFAULTS: dict[str, int] = {
    "codec": 12,
    "fmt":   16,
    "src":   18,   # « exclu manuellement »
    "titre": 24,
}


def get_tracks_column_widths(cfg: dict[str, Any]) -> dict[str, int]:
    return dict(
        _TRACKS_COL_DEFAULTS
        | cfg.get("tui", {}).get("tracks", {}).get("columns", {})
    )


def set_tracks_column_width(cfg: dict[str, Any], col: str, width: int) -> None:
    (cfg
     .setdefault("tui", {})
     .setdefault("tracks", {})
     .setdefault("columns", {}))[col] = width


# ─── Énergie ──────────────────────────────────────────────────────────────────

def get_empecher_veille(cfg: dict[str, Any]) -> bool:
    return bool(cfg.get("energie", {}).get("empecher_veille", True))


def get_action_fin(cfg: dict[str, Any]) -> str:
    """L'action d'après lot ; une valeur inconnue (fichier édité) vaut le défaut."""
    from core.veille import ACTION_FIN_DEFAUT, ACTIONS_FIN
    action = cfg.get("energie", {}).get("action_fin", ACTION_FIN_DEFAUT)
    return action if action in ACTIONS_FIN else ACTION_FIN_DEFAUT


def set_energie(cfg: dict[str, Any], empecher_veille: bool,
                action_fin: str) -> str | None:
    """Enregistre les réglages d'énergie ; rend la cause d'un échec, ou None."""
    cfg.setdefault("energie", {}).update(empecher_veille=bool(empecher_veille),
                                         action_fin=action_fin)
    return enregistrer(cfg)


def get_output_dir(cfg: dict[str, Any]) -> Path:
    """Le dossier de sortie proposé pour une source en lecture seule.

    Le réglage s'il désigne un dossier existant ; à défaut le dossier Vidéos de
    l'utilisateur, puis son dossier personnel. Un dossier disparu (disque
    débranché) ne doit pas empêcher de proposer quelque chose.
    """
    regle = cfg.get("app", {}).get("output_dir", "")
    if regle and Path(regle).is_dir():
        return Path(regle)
    videos = Path.home() / "Videos"
    return videos if videos.is_dir() else Path.home()


def get_youtube_dir(cfg: dict[str, Any]) -> Path | None:
    """Le dossier des téléchargements YouTube, ou None s'il n'a jamais été
    choisi ou n'existe plus (disque débranché) : il se redemande alors."""
    regle = cfg.get("app", {}).get("youtube_dir", "")
    return Path(regle) if regle and Path(regle).is_dir() else None


def get_min_title_minutes(cfg: dict[str, Any]) -> int:
    """Durée minimale d'un titre de Blu-ray listé, en minutes (0 = tous)."""
    try:
        return max(int(cfg.get("app", {}).get("min_title_minutes", 2)), 0)
    except (TypeError, ValueError):
        return 2


def set_output_dir(cfg: dict[str, Any], dossier: Path | None) -> None:
    """Enregistre le dossier de sortie ; None revient au défaut."""
    cfg.setdefault("app", {})["output_dir"] = str(dossier) if dossier else ""
    save(cfg)

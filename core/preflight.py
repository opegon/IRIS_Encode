"""
core/preflight.py — Vérification et auto-installation des outils.

Ordre de recherche : PATH système → dossier local ./bin/
Installation via téléchargement ZIP avec vérification SHA256.
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import io
import os
import platform
import shutil
import subprocess
import tarfile
import tempfile
import tomllib
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .i18n import _, pgettext

APP_DIR     = Path(__file__).resolve().parent.parent
DATA_DIR    = APP_DIR / "data"
CACHE_FILE  = DATA_DIR / "ffmpeg_releases_cache.toml"
STATIC_FILE = DATA_DIR / "ffmpeg_releases.toml"

ESSENTIAL_TOOLS = ("ffmpeg", "ffprobe")
# `ffmpeg_dvd` : l'outil DVD (IE-121), un ffmpeg BtbN GPL avec libdvdnav posé
# dans `bin/dvd/`, à part du ffmpeg qui encode. Il n'est cherché que là — le
# PATH contient le ffmpeg principal, pas lui.
# `ffmpeg_dv` : le même build BtbN, posé dans `bin/dv/` pour son filtre
# `libplacebo` — la conversion d'un Dolby Vision profil 5 (`core/dovi.py`).
# `yt-dlp` et `deno` : le téléchargement depuis YouTube (IE-180), dans
# `bin/yt-dlp/` — Deno résout les défis JavaScript que YouTube impose à yt-dlp.
OPTIONAL_TOOLS  = ("dovi_tool", "mkvmerge", "mpv", "ffmpeg_dvd", "ffmpeg_dv",
                   "yt-dlp", "deno")
# Outils rangés dans un sous-dossier de ./bin/, et cherchés là seulement.
_SOUS_DOSSIER = {"ffmpeg_dvd": "dvd", "ffmpeg_dv": "dv",
                 "yt-dlp": "yt-dlp", "deno": "yt-dlp"}
# Ceux qui ne comprennent que `--version` : `-version` s'y lit comme une suite
# d'options courtes.
_VERSION_LONGUE = frozenset({"yt-dlp", "deno"})
ALL_TOOLS       = ESSENTIAL_TOOLS + OPTIONAL_TOOLS


@dataclass
class ToolStatus:
    name:    str
    found:   bool
    path:    Optional[Path] = None
    version: str = ""


def _is_windows() -> bool:
    return platform.system() == "Windows"


def _exe(name: str) -> str:
    return name + ".exe" if _is_windows() else name


def _dire(texte: str, marque: str = "") -> None:
    """Une ligne de la console. L'indentation et la marque (✓ ✗ ↑) restent
    hors du message traduit (L-30)."""
    print(f"  {marque} {texte}" if marque else f"  {texte}")


def _oui_non(question: str) -> bool:
    """Une question oui/non ; non par défaut. La lettre du oui vient du
    catalogue, avec l'invite (L-29) ; « y » est toujours accepté, pour qui
    tape l'anglais sur une console traduite."""
    # TRANSLATORS: the key that answers "yes" to a console question, one
    # lowercase letter ("o" in French).
    oui = pgettext("yes key", "y")
    # TRANSLATORS: console question, then the keys: yes (lowercase) / No
    # (default, uppercase).
    invite = pgettext("console prompt", "{question} ({yes}/N): ").format(
        question=question, yes=oui)
    return _ask(f"  {invite}") in {oui, "y"}


def _ask(prompt: str) -> str:
    """
    Question oui/non tolérante à l'absence d'entrée.

    Sans terminal — tâche planifiée, sortie redirigée — input() lève EOFError
    et emportait tout le démarrage. Pas de réponse vaut refus.
    """
    try:
        return input(prompt).strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return "n"


def _get_version(path: str) -> str:
    """
    Tente -version (ffmpeg/ffprobe) puis --version (dovi_tool, mkvmerge, GNU).
    Retourne la version extraite ou une chaîne vide.
    """
    drapeaux = (("--version",) if Path(path).stem.lower() in _VERSION_LONGUE
                else ("-version", "--version"))
    for flag in drapeaux:
        try:
            r = subprocess.run(
                [path, flag],
                stdin=subprocess.DEVNULL, capture_output=True, timeout=5,
                encoding="utf-8", errors="replace",
            )
            output = (r.stdout or r.stderr or "").strip()
            if not output or r.returncode not in (0, 1):
                continue
            # Cherche un numéro de version semver (X.Y ou X.Y.Z) en priorité.
            # Le '[vn]?' couvre les versions collées à leur préfixe (mkvmerge
            # v99.0, ffmpeg BtbN n8.1.3), où \b ne s'applique pas entre la
            # lettre et le premier chiffre : sans lui, « n8.1.3 » se lisait
            # « 1.3 » (IE-115).
            m = __import__('re').search(r'\b[vn]?(\d+\.\d+(?:\.\d+)*)\b', output)
            if m:
                return m.group(1)
            # Fallback : dernier token de la première ligne (hash, build id…)
            first_line = output.splitlines()[0]
            tokens = first_line.split()
            return tokens[-1][:20] if tokens else first_line[:30]
        except Exception:
            continue
    return ""


def chemin_local(name: str, bin_dir: Path) -> Path:
    """Où l'outil est posé dans ./bin/ : `bin/dvd/ffmpeg.exe` pour l'outil DVD,
    `bin/dv/ffmpeg.exe` pour l'outil Dolby Vision, `bin/yt-dlp/deno.exe`."""
    if name in _SOUS_DOSSIER:
        exe = "ffmpeg" if name.startswith("ffmpeg") else name
        return bin_dir / _SOUS_DOSSIER[name] / _exe(exe)
    return bin_dir / _exe(name)


def _localiser(name: str, bin_dir: Path) -> Optional[Path]:
    """Chemin de l'outil : PATH système d'abord, puis ./bin/. None si absent."""
    if name in _SOUS_DOSSIER:
        local = chemin_local(name, bin_dir)
        return local if local.exists() else None
    exe = _exe(name)
    p = shutil.which(exe) or shutil.which(name)
    if p:
        return Path(p)
    local = bin_dir / exe
    return local if local.exists() else None


def check_tools(bin_dir: Path) -> list[ToolStatus]:
    """État des cinq outils : présence, chemin, version.

    Les versions sont relevées **en parallèle**. `_get_version` essaie deux
    drapeaux à 5 s de délai chacun, et mkvmerge comme dovi_tool échouent sur
    le premier : en série, un démarrage payait jusqu'à dix lancements de
    sous-processus l'un après l'autre — et `check_tools` repasse une seconde
    fois après une installation de ffmpeg. C'est la position que
    `platform.sonder_encodeurs` énonce déjà pour les encodeurs, appliquée ici.

    La localisation, elle, reste séquentielle : elle ne coûte qu'un parcours
    du PATH et un `exists()`.
    """
    chemins = {name: _localiser(name, bin_dir) for name in ALL_TOOLS}
    trouves = [name for name, chemin in chemins.items() if chemin is not None]

    versions: dict[str, str] = {}
    if trouves:
        with concurrent.futures.ThreadPoolExecutor(
                max_workers=len(trouves)) as pool:
            versions = dict(zip(trouves, pool.map(
                lambda n: _get_version(str(chemins[n])), trouves)))

    return [ToolStatus(name=name, found=chemins[name] is not None,
                       path=chemins[name], version=versions.get(name, ""))
            for name in ALL_TOOLS]


def _load_releases() -> dict:
    """Les sources statiques, et elles seules.

    Le cache des mises à jour (`CACHE_FILE`) était lu en priorité, alors
    qu'`updates.save_cache` l'écrit sous une autre forme (`tools.<outil>`, pas
    `<outil>.windows`) : dès le second lancement, installer dovi_tool,
    mkvmerge ou mpv échouait sur « URL not found » (CR-41).
    """
    try:
        with STATIC_FILE.open("rb") as f:
            return tomllib.load(f)
    except Exception:
        return {}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().lower()


def _download(url: str, expected_sha256: str) -> Optional[bytes]:
    """
    Télécharge, et refuse ce dont l'empreinte ne correspond pas.

    Sans empreinte, rien n'est téléchargé (CR-40) : chaque source en publie
    une — fichier `.sha256` de gyan.dev, `digest` des assets GitHub,
    `sha256sums.txt` de MKVToolNix — ou l'épingle dans les sources statiques.
    """
    if not expected_sha256:
        _dire(_("No SHA256 checksum published for {url} — download refused.")
              .format(url=url), "✗")
        return None
    try:
        import requests
        r = requests.get(url, stream=True, timeout=120)
        r.raise_for_status()
        data = r.content
    except Exception as e:
        _dire(_("Download failed: {error}").format(error=e), "✗")
        return None

    got = _sha256(data)
    if got != expected_sha256.lower():
        _dire(_("Wrong SHA256 checksum — download rejected."), "✗")
        # TRANSLATORS: "expected" and "got" lines are aligned on their colon.
        print("    " + _("expected: {value}").format(value=expected_sha256.lower()))
        print("    " + _("got:      {value}").format(value=got))
        return None
    return data


def _poser_tous(fichiers: dict[Path, bytes]) -> bool:
    """Pose les exécutables tous ou aucun, chacun par remplacement atomique.

    L'écriture en place laissait, sur un disque plein ou un antivirus, un
    `ffmpeg.exe` neuf ou tronqué à côté de l'ancien `ffprobe.exe`, sous le
    message « previous version kept » (CR-38). Chaque contenu est d'abord
    écrit dans un provisoire du même dossier ; les remplacements n'ont lieu
    qu'une fois tous les provisoires écrits.
    """
    provisoires: list[Path] = []
    try:
        for cible, contenu in fichiers.items():
            cible.parent.mkdir(parents=True, exist_ok=True)
            provisoire = cible.with_name(cible.name + ".iris_tmp")
            provisoires.append(provisoire)
            provisoire.write_bytes(contenu)
            if not _is_windows():
                provisoire.chmod(0o755)
        for cible, provisoire in zip(fichiers, provisoires):
            os.replace(provisoire, cible)
    except OSError as e:
        _dire(_("Cannot write the tool: {error}").format(error=e), "✗")
        return False
    finally:
        for provisoire in provisoires:
            provisoire.unlink(missing_ok=True)
    for cible in fichiers:
        _dire(_("Installed: {path}").format(path=cible), "✓")
    return True


def _install_from_archive(data: bytes, bin_dir: Path, targets: set[str]) -> bool:
    """Extrait les exécutables ciblés d'un ZIP ou d'un tar (gz, xz) vers bin_dir.

    Le tar est celui des builds Linux (dovi_tool, ffmpeg statique) : il était
    écrit tel quel comme exécutable (CR-39). Tous les exécutables ciblés
    doivent s'y trouver, sinon rien n'est posé.
    """
    trouves: dict[str, bytes] = {}
    try:
        if zipfile.is_zipfile(io.BytesIO(data)):
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                for member in zf.namelist():
                    if Path(member).name in targets:
                        trouves[Path(member).name] = zf.read(member)
        else:
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as tf:
                for member in tf.getmembers():
                    if member.isfile() and Path(member.name).name in targets:
                        trouves[Path(member.name).name] = (
                            tf.extractfile(member).read())
    except (zipfile.BadZipFile, tarfile.TarError, EOFError, OSError):
        _dire(_("Invalid archive (neither ZIP nor tar)."), "✗")
        return False
    manquants = sorted(targets - trouves.keys())
    if manquants:
        _dire(_("The archive does not contain {names}.").format(
            names=", ".join(manquants)), "✗")
        return False
    return _poser_tous({bin_dir / nom: contenu
                        for nom, contenu in sorted(trouves.items())})


def _est_executable(data: bytes) -> bool:
    """Un exécutable Windows (MZ) ou Linux (ELF), et non une archive."""
    return data[:2] == b"MZ" or data[:4] == b"\x7fELF"


def poser(nom: str, data: bytes, bin_dir: Path) -> bool:
    """Range le contenu téléchargé, sous la forme que publie cet outil.

    Point de passage **unique** : l'installation initiale et la mise à jour
    doivent ranger un même téléchargement de la même façon. Elles ne le
    faisaient pas — `_installer_for` appelait `_install_from_zip` en direct et
    sautait donc le garde-fou d'IE-40, si bien qu'une release publiée en
    binaire nu échouait à chaque mise à jour pendant qu'une installation neuve
    de la même release réussissait.
    """
    if nom == "dovi_tool":
        cible = _exe("dovi_tool")
        # Certaines releases publient un ZIP, d'autres l'exécutable nu. On
        # demande au contenu ce qu'il est, plutôt que de le déduire de l'échec
        # d'une extraction.
        #
        # La version d'avant IE-40 tentait l'extraction sous
        # `except Exception: pass` et repliait sur l'écriture directe : une
        # erreur pendant l'extraction — disque plein, antivirus, archive
        # tronquée — faisait écrire **les octets du ZIP** dans `dovi_tool.exe`,
        # en annonçant « ✓ Installé ». Le défaut ne se serait vu qu'au premier
        # fichier Dolby Vision, très loin de sa cause.
        #
        # Seul un contenu qui a l'en-tête d'un exécutable s'écrit tel quel :
        # le `.tar.gz` Linux, qui n'est pas un ZIP, devenait sinon
        # `bin/dovi_tool` (CR-39).
        if _est_executable(data):
            return _poser_tous({bin_dir / cible: data})
        return _install_from_archive(data, bin_dir, {cible})
    if nom == "mpv":
        return _install_from_7z(data, bin_dir, {_exe("mpv")})
    if nom == "ffmpeg":
        return _install_from_archive(data, bin_dir,
                                     {_exe("ffmpeg"), _exe("ffprobe")})
    if nom == "ffmpeg_dvd":
        return _install_from_archive(data, bin_dir / "dvd",
                                     {_exe("ffmpeg"), _exe("ffprobe")})
    if nom == "ffmpeg_dv":
        return _install_from_archive(data, bin_dir / "dv", {_exe("ffmpeg")})
    if nom == "yt-dlp":
        # Publié en exécutable nu ; rien d'autre ne s'écrit tel quel.
        if not _est_executable(data):
            _dire(_("The download is not an executable."), "✗")
            return False
        return _poser_tous({chemin_local(nom, bin_dir): data})
    if nom == "deno":
        return _install_from_archive(data, chemin_local(nom, bin_dir).parent,
                                     {_exe("deno")})
    return _install_from_archive(data, bin_dir, {_exe(nom)})


def install_ffmpeg(bin_dir: Path, fetch_url: str) -> bool:
    """ffmpeg depuis `[ffmpeg] fetch_url`, vérifié par le `.sha256` publié à
    côté de l'archive (gyan.dev le fait pour chaque build)."""
    from . import updates
    _dire(_("Downloading from {url}").format(url=fetch_url))
    data = _download(fetch_url, updates.sha256_publie(fetch_url))
    if data is None:
        return False
    return poser("ffmpeg", data, bin_dir)


def install_dovi_tool(bin_dir: Path, releases: dict) -> bool:
    """Télécharge et installe dovi_tool depuis GitHub."""
    os_key = "windows" if _is_windows() else "linux"
    info   = releases.get("dovi_tool", {}).get(os_key, {})
    url    = info.get("url", "")
    if not url:
        _dire(_("{tool} URL not found in the sources.").format(tool="dovi_tool"), "✗")
        return False
    _dire(_("Downloading from {url}").format(url=url))
    data = _download(url, info.get("sha256", ""))
    if data is None:
        return False
    return poser("dovi_tool", data, bin_dir)


def _install_from_7z(data: bytes, bin_dir: Path, targets: set[str]) -> bool:
    """
    Extrait les exécutables ciblés depuis une archive 7z.

    Passe par le tar de Windows, qui embarque libarchive et lit le 7z : cela
    évite une dépendance Python supplémentaire pour la seule archive du lot
    qui n'est pas publiée en ZIP.
    """
    trouves: dict[str, bytes] = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        archive = tmp_dir / "download.7z"
        archive.write_bytes(data)
        extract_dir = tmp_dir / "x"
        extract_dir.mkdir()
        try:
            r = subprocess.run(
                ["tar", "-xf", str(archive), "-C", str(extract_dir)],
                stdin=subprocess.DEVNULL, capture_output=True, timeout=300,
            )
        except (OSError, subprocess.SubprocessError) as e:
            _dire(_("Extraction failed ({error}) — tar not found?").format(error=e), "✗")
            return False
        if r.returncode != 0:
            _dire(_("tar cannot read this 7z archive."), "✗")
            return False

        for found in extract_dir.rglob("*"):
            if found.is_file() and found.name in targets:
                trouves[found.name] = found.read_bytes()
    manquants = sorted(targets - trouves.keys())
    if manquants:
        _dire(_("The archive does not contain {names}.").format(
            names=", ".join(manquants)), "✗")
        return False
    return _poser_tous({bin_dir / nom: contenu
                        for nom, contenu in sorted(trouves.items())})


def install_mpv(bin_dir: Path, releases: dict) -> bool:
    """
    Télécharge le build portable mpv et en extrait l'exécutable.

    mpv.exe est autonome ; les DLL de l'archive ne servent qu'aux anciennes
    versions de Windows. Sous Linux, mpv passe par le gestionnaire de paquets.
    """
    if not _is_windows():
        _dire(_("On Linux, install {tool} with your package manager.").format(tool="mpv"))
        return False
    info = releases.get("mpv", {}).get("windows", {})
    url  = info.get("url", "")
    if not url:
        _dire(_("{tool} URL not found in the sources.").format(tool="mpv"), "✗")
        return False
    _dire(_("Downloading from {url}").format(url=url))
    data = _download(url, info.get("sha256", ""))
    if data is None:
        return False
    return poser("mpv", data, bin_dir)


def install_mkvtoolnix(bin_dir: Path, releases: dict) -> bool:
    """
    Télécharge l'archive portable MKVToolNix et en extrait mkvmerge.

    Les exécutables CLI sont liés statiquement : mkvmerge.exe fonctionne seul,
    sorti de l'arborescence de l'archive. Windows uniquement — sous Linux,
    mkvtoolnix s'installe par le gestionnaire de paquets.
    """
    if not _is_windows():
        _dire(_("On Linux, install {tool} with your package manager.").format(tool="mkvtoolnix"))
        return False
    info = releases.get("mkvtoolnix", {}).get("windows", {})
    url  = info.get("url", "")
    if not url:
        _dire(_("{tool} URL not found in the sources.").format(tool="mkvtoolnix"), "✗")
        return False
    _dire(_("Downloading from {url}").format(url=url))
    data = _download(url, info.get("sha256", ""))
    if data is None:
        return False
    return poser("mkvmerge", data, bin_dir)


def print_status(statuses: list[ToolStatus],
                 couverts: frozenset[str] = frozenset()) -> None:
    """La liste des outils. `couverts` : les outils absents de `bin/` dont le
    ffmpeg principal fait déjà le travail — l'outil DVD quand il lit les DVD,
    l'outil Dolby Vision quand il a `libplacebo`. Les marquer « ✗ optionnel »
    laissait croire qu'il manquait quelque chose."""
    for s in statuses:
        if s.name in couverts:
            print(f"  [✓] {s.name:<12} — " + _("provided by the main ffmpeg"))
            continue
        icon = "✓" if s.found else "✗"
        ver  = f" — {s.version}" if s.version else ""
        opt  = (" (" + _("optional") + ")"
                if s.name in OPTIONAL_TOOLS and not s.found else "")
        print(f"  [{icon}] {s.name:<12}{ver}{opt}")


def run_preflight(cfg: dict) -> bool:
    """
    Vérifie les outils et installe ffmpeg si nécessaire.
    Retourne True si ffmpeg et ffprobe sont disponibles.
    """
    from . import config as cfg_mod
    bin_dir  = cfg_mod.get_bin_dir(cfg)
    statuses = check_tools(bin_dir)
    missing_dvd = _dvd_manquant(statuses)
    missing_dv  = _dv_manquant(statuses)
    couverts = frozenset(
        nom for nom, manque in (("ffmpeg_dvd", missing_dvd), ("ffmpeg_dv", missing_dv))
        if not manque and not any(t.name == nom and t.found for t in statuses))

    print()
    print_status(statuses, couverts)
    print()

    missing_essential = [
        s for s in statuses
        if s.name in ESSENTIAL_TOOLS and not s.found
    ]

    missing_dovi     = next((s for s in statuses if s.name == "dovi_tool" and not s.found), None)
    missing_mkvmerge = next((s for s in statuses if s.name == "mkvmerge"  and not s.found), None)
    missing_mpv      = next((s for s in statuses if s.name == "mpv"       and not s.found), None)

    if not missing_essential:
        # ffmpeg OK — proposer les outils optionnels absents
        if missing_dovi:
            _dire(_("dovi_tool missing (optional — needed for Dolby Vision)."))
            _offer_dovi_install(bin_dir)
            print()
        if missing_mkvmerge:
            _dire(_("mkvmerge missing (optional — needed to add external tracks)."))
            _offer_mkvmerge_install(bin_dir)
            print()
        if missing_mpv:
            _dire(_("mpv missing (optional — used to check a resync by eye)."))
            _offer_mpv_install(bin_dir)
            print()
        if missing_dvd:
            _dire(_("DVD tool missing (optional — needed to read DVD titles)."))
            _offer_dvd_install(bin_dir)
            print()
        if missing_dv:
            _dire(_("libplacebo tool missing (optional — SDR tone mapping on "
                    "the graphics card, upscaling, Dolby Vision profile 5)."))
            _offer_dv_install(bin_dir)
            print()
        # Le shader ne sert qu'avec un ffmpeg à libplacebo : sans lui, inutile
        # de le proposer.
        if not _dv_manquant(check_tools(bin_dir) if missing_dv else statuses):
            from .super_resolution import chercher_shader
            if chercher_shader(bin_dir) is None:
                _dire(_("Super-resolution shader missing (optional — needed "
                        "to upscale small sources)."))
                _offer_shader_install(bin_dir)
                print()
        from . import ocr
        if _is_windows() and ocr.chercher_seconv(bin_dir) is None:
            _dire(_("OCR tool missing (optional — converts image subtitles "
                    "(PGS) into text the TV reads without transcoding)."))
            _offer_seconv_install(bin_dir)
            print()
        if _is_windows() and any(s.name in ("yt-dlp", "deno") and not s.found
                                 for s in statuses):
            _dire(_("YouTube tools missing (optional — needed to download a "
                    "video from YouTube)."))
            _offer_youtube_install(bin_dir)
            print()
        check_for_updates(cfg, statuses, bin_dir)
        return True

    fetch_url    = cfg.get("ffmpeg", {}).get("fetch_url", "")
    auto_install = cfg.get("ffmpeg", {}).get("auto_install", True)

    if not fetch_url:
        _dire(_("No download URL configured."), "✗")
        # TRANSLATORS: config.toml > [ffmpeg] > fetch_url is a settings key,
        # keep it as is.
        print("    " + _("Fill in config.toml > [ffmpeg] > fetch_url"))
        return False

    if auto_install:
        if _oui_non(_("Download and install ffmpeg into ./bin/?")):
            ok = install_ffmpeg(bin_dir, fetch_url)
            if ok:
                # Recheck
                statuses = check_tools(bin_dir)
                missing  = [s for s in statuses if s.name in ESSENTIAL_TOOLS and not s.found]
                return len(missing) == 0
        return False

    _dire(_("Install ffmpeg manually into ./bin/ or add it to the PATH."))
    return False


def _offer_dovi_install(bin_dir: Path) -> None:
    """Propose l'installation de dovi_tool si absent (optionnel)."""
    releases = _load_releases()
    if _oui_non(_("Download and install dovi_tool (Dolby Vision) into ./bin/?")):
        ok = install_dovi_tool(bin_dir, releases)
        if not ok:
            _dire(_("dovi_tool installation failed — Dolby Vision features unavailable."), "✗")
    else:
        _dire(_("dovi_tool skipped — Dolby Vision files will not be handled optimally."))


def _offer_mkvmerge_install(bin_dir: Path) -> None:
    """Propose l'installation de mkvmerge si absent (optionnel)."""
    releases = _load_releases()
    if _oui_non(_("Download and install mkvmerge (external tracks) into ./bin/?")):
        ok = install_mkvtoolnix(bin_dir, releases)
        if not ok:
            _dire(_("mkvmerge installation failed — adding external tracks unavailable."), "✗")
    else:
        _dire(_("mkvmerge skipped — adding external audio/subtitle tracks will be unavailable."))


def _offer_mpv_install(bin_dir: Path) -> None:
    """Propose l'installation de mpv si absent (optionnel)."""
    releases = _load_releases()
    if _oui_non(_("Download and install mpv (resync check) into ./bin/?")):
        ok = install_mpv(bin_dir, releases)
        if not ok:
            _dire(_("mpv installation failed — the resync can only be set blind."), "✗")
    else:
        _dire(_("mpv skipped — you will not be able to check a resync by eye."))


def _dvd_manquant(statuses: list[ToolStatus]) -> bool:
    """L'outil DVD manque-t-il vraiment ? Pas si le ffmpeg principal sait lire
    un DVD lui-même — un BtbN dans le PATH : il sert alors d'outil DVD."""
    if any(s.name == "ffmpeg_dvd" and s.found for s in statuses):
        return False
    principal = next((s for s in statuses if s.name == "ffmpeg" and s.found), None)
    if principal is not None:
        from .dvd import lit_les_dvd
        if lit_les_dvd(str(principal.path)):
            return False
    return True


def _dv_manquant(statuses: list[ToolStatus]) -> bool:
    """L'outil Dolby Vision manque-t-il ? Pas si le ffmpeg principal a
    `libplacebo` — un BtbN dans le PATH : il convertit alors le profil 5."""
    if any(s.name == "ffmpeg_dv" and s.found for s in statuses):
        return False
    principal = next((s for s in statuses if s.name == "ffmpeg" and s.found), None)
    if principal is not None:
        from .dovi import a_libplacebo
        if a_libplacebo(str(principal.path)):
            return False
    return True


def install_ffmpeg_dvd(bin_dir: Path, nom: str = "ffmpeg_dvd") -> bool:
    """Le dernier ffmpeg BtbN GPL d'une branche publiée, dans `bin/dvd/` —
    ou dans `bin/dv/` pour `nom="ffmpeg_dv"`."""
    from . import updates
    try:
        rel = updates.latest_ffmpeg_dvd()
    except Exception:
        rel = None
    if rel is None:
        _dire(_("{tool} URL not found in the sources.").format(tool="ffmpeg (BtbN)"), "✗")
        return False
    _dire(_("Downloading from {url}").format(url=rel.url))
    data = _download(rel.url, rel.sha256)
    if data is None:
        return False
    return poser(nom, data, bin_dir)


def _offer_dvd_install(bin_dir: Path) -> None:
    """Propose l'outil DVD si aucun ffmpeg ne sait lire un DVD (optionnel)."""
    if _oui_non(_("Download and install the DVD tool (ffmpeg BtbN, about 190 MB) "
                  "into ./bin/dvd/?")):
        if not install_ffmpeg_dvd(bin_dir):
            _dire(_("DVD tool installation failed — DVD titles unavailable."), "✗")
    else:
        _dire(_("DVD tool skipped — DVD folders will only show their VOB files."))


def _offer_dv_install(bin_dir: Path) -> None:
    """Propose l'outil `libplacebo` si aucun ffmpeg ne l'a (IE-208 : tone
    mapping SDR, agrandissement, profil 5)."""
    if _oui_non(_("Download and install the libplacebo tool (ffmpeg BtbN, "
                  "about 190 MB) into ./bin/dv/?")):
        if not install_ffmpeg_dvd(bin_dir, "ffmpeg_dv"):
            _dire(_("libplacebo tool installation failed — SDR tone mapping "
                    "will run on the processor, and profile 5 files will be "
                    "skipped."), "✗")
    else:
        _dire(_("libplacebo tool skipped — SDR tone mapping will run on the "
                "processor, and profile 5 files will be skipped instead of "
                "converted."))


def install_shader(bin_dir: Path, releases: dict) -> bool:
    """Le shader de super-résolution, dans `bin/shaders/`, sans ses lignes
    `//!WHEN` (`super_resolution.sans_when`). L'asset téléchargé est vérifié
    par son empreinte publiée, la copie par la sienne : une copie différente
    n'agrandirait plus de la même façon, ou plus du tout sous ×1,3."""
    from . import super_resolution as sr
    info = releases.get(sr.CLE_SHADER, {})
    url  = info.get("url", "")
    if not url:
        _dire(_("{tool} URL not found in the sources.").format(tool=sr.SHADER), "✗")
        return False
    _dire(_("Downloading from {url}").format(url=url))
    data = _download(url, info.get("sha256", ""))
    if data is None:
        return False
    copie = sr.sans_when(data)
    if _sha256(copie) != info.get("sha256_copie", "").lower():
        _dire(_("Wrong SHA256 checksum — download rejected."), "✗")
        return False
    return _poser_tous({sr.chemin_shader(bin_dir): copie})


def _offer_shader_install(bin_dir: Path) -> None:
    """Propose le shader de super-résolution (optionnel)."""
    if _oui_non(_("Download and install the super-resolution shader "
                  "(ArtCNN, about 210 KB) into ./bin/shaders/?")):
        if not install_shader(bin_dir, _load_releases()):
            _dire(_("Shader installation failed — small sources will keep "
                    "their resolution."), "✗")
    else:
        _dire(_("Shader skipped — small sources will keep their resolution."))


def install_seconv(bin_dir: Path, releases: dict) -> bool:
    """seconv et ses données dans `bin/seconv/` (IE-176), tout ou rien.

    L'archive donne l'exécutable et ses deux DLL ; chaque donnée — base nOCR,
    listes de correction et dictionnaire français — vient de son URL épinglée
    à un commit, vérifiée par son empreinte. Windows seulement : l'archive
    Linux n'a pas été essayée.
    """
    from . import ocr
    if not _is_windows():
        _dire(_("The OCR tool is only installed automatically on Windows."))
        return False
    info = releases.get("seconv", {})
    url  = info.get("windows", {}).get("url", "")
    donnees = info.get("donnees", [])
    if not url or not donnees:
        _dire(_("{tool} URL not found in the sources.").format(tool="seconv"), "✗")
        return False
    _dire(_("Downloading from {url}").format(url=url))
    archive = _download(url, info["windows"].get("sha256", ""))
    if archive is None:
        return False
    fichiers: dict[Path, bytes] = {}
    for d in donnees:
        _dire(_("Downloading from {url}").format(url=d["url"]))
        contenu = _download(d["url"], d.get("sha256", ""))
        if contenu is None:
            return False
        fichiers[ocr.dossier(bin_dir) / d["nom"]] = contenu
    return (_install_from_archive(archive, ocr.dossier(bin_dir),
                                  {_exe("seconv"), *ocr.DLL})
            and _poser_tous(fichiers))


def install_youtube(bin_dir: Path, releases: dict) -> bool:
    """yt-dlp et Deno dans `bin/yt-dlp/` (IE-180). Les deux téléchargements
    sont vérifiés avant que rien ne soit posé. Windows seulement, comme seconv :
    les sources épinglées sont les exécutables Windows."""
    if not _is_windows():
        _dire(_("The YouTube download tools are only installed automatically "
                "on Windows."))
        return False
    contenus: dict[str, bytes] = {}
    for nom in ("deno", "yt-dlp"):
        info = releases.get(nom, {}).get("windows", {})
        url = info.get("url", "")
        if not url:
            _dire(_("{tool} URL not found in the sources.").format(tool=nom), "✗")
            return False
        _dire(_("Downloading from {url}").format(url=url))
        data = _download(url, info.get("sha256", ""))
        if data is None:
            return False
        contenus[nom] = data
    return all(poser(nom, data, bin_dir) for nom, data in contenus.items())


def _offer_youtube_install(bin_dir: Path) -> None:
    """Propose yt-dlp et Deno (optionnels)."""
    if _oui_non(_("Download and install yt-dlp and Deno (about 65 MB) into "
                  "./bin/yt-dlp/?")):
        if not install_youtube(bin_dir, _load_releases()):
            _dire(_("YouTube tools installation failed — downloading from "
                    "YouTube stays unavailable."), "✗")
    else:
        _dire(_("YouTube tools skipped — downloading from YouTube stays "
                "unavailable."))


def _offer_seconv_install(bin_dir: Path) -> None:
    """Propose l'outil d'OCR des sous-titres image (optionnel)."""
    if _oui_non(_("Download and install the OCR tool for image subtitles "
                  "(Subtitle Edit seconv, about 45 MB) into ./bin/seconv/?")):
        if not install_seconv(bin_dir, _load_releases()):
            _dire(_("OCR tool installation failed — image subtitles (PGS) "
                    "will be kept as they are."), "✗")
    else:
        _dire(_("OCR tool skipped — image subtitles (PGS) will be kept as "
                "they are."))


OUTILS_INSTALLABLES = frozenset({"ffmpeg", "mkvmerge", "dovi_tool", "mpv",
                                 "ffmpeg_dvd", "ffmpeg_dv", "yt-dlp", "deno"})


def _installer_for(name: str):
    """Fonction de mise à jour associée à un outil, ou None.

    Elle télécharge puis passe par `poser`, exactement comme l'installation
    initiale. Les lambdas d'avant appelaient `_install_from_zip` en direct :
    dovi_tool y perdait son garde-fou `is_zipfile`, et un `_download` échoué
    devenait `b""` — remis à un extracteur qui n'avait plus qu'à échouer sur
    une archive vide, en nommant la mauvaise cause.

    L'empreinte est celle que l'amont publie avec la release (`Update.sha256`) :
    sans elle, `_download` refuse.
    """
    if name not in OUTILS_INSTALLABLES:
        return None

    def _installer(bin_dir: Path, url: str, sha256: str = "") -> bool:
        _dire(_("Downloading from {url}").format(url=url))
        data = _download(url, sha256)
        if data is None:
            return False
        return poser(name, data, bin_dir)

    return _installer


def check_for_updates(cfg: dict, statuses: list[ToolStatus],
                      bin_dir: Path) -> None:
    """
    Signale les outils dépassés et propose de les remettre à jour.

    Interrogé au plus une fois par jour : ces outils sortent au mieux
    mensuellement, et un démarrage ne doit pas attendre le réseau. Une source
    injoignable est ignorée — hors ligne, le lancement se poursuit.
    """
    # `[updates]`, pas `[ffmpeg]` : c'est là que `config._DEFAULTS` la pose et
    # que `config.toml` l'écrit. Lue au mauvais endroit, elle retombait
    # toujours sur le défaut `True` — le réglage était mort, et l'utilisateur
    # qui coupait la vérification pour éviter l'aller-retour réseau au
    # lancement continuait de le payer.
    if not cfg.get("updates", {}).get("check_on_startup", True):
        return

    from . import updates

    releases = updates.load_cache(CACHE_FILE)
    if releases is None:
        _dire(_("Checking for updates…"))
        releases = updates.fetch_latest()
        if releases:
            updates.save_cache(CACHE_FILE, releases)

    # Ne proposer que ce qu'on gère réellement : un outil trouvé dans le PATH
    # y reste prioritaire sur ./bin/, le mettre à jour ici ne changerait rien.
    installed = {
        s.name: s.version
        for s in statuses
        if s.found and s.path is not None
        and s.path.parent == chemin_local(s.name, bin_dir).parent
    }
    # ffprobe suit ffmpeg : même archive, inutile de le traiter à part
    installed.pop("ffprobe", None)

    en_retard = updates.pending(installed, releases or {})
    if not en_retard:
        return

    print()
    for u in en_retard:
        _dire(u.label(), "↑")
    if not _oui_non(_("Update these tools?")):
        _dire(_("Update skipped — the installed versions stay in place."))
        return

    for u in en_retard:
        installer = _installer_for(u.tool)
        if installer is None:
            continue
        _dire(_("{tool}: downloading {version}…").format(tool=u.tool, version=u.latest))
        try:
            ok = installer(bin_dir, u.url, u.sha256)
        except Exception as e:
            ok = False
            _dire(str(e), "✗")
        if not ok:
            _dire(_("{tool} update failed — previous version kept.").format(tool=u.tool), "✗")


def get_tool_path(name: str, bin_dir: Path) -> Optional[str]:
    """Retourne le chemin vers l'outil (PATH ou ./bin/), ou None."""
    p = shutil.which(_exe(name)) or shutil.which(name)
    if p:
        return p
    local = bin_dir / _exe(name)
    if local.exists():
        return str(local)
    return None

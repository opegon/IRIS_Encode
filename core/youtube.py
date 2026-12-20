"""
core/youtube.py — Une vidéo YouTube, téléchargée pour entrer dans la file (IE-180).

yt-dlp lit la page et télécharge ; Deno résout les défis JavaScript de YouTube,
sans lesquels yt-dlp ne voit plus les formats (wiki yt-dlp « EJS »). Les deux
sont posés par le preflight dans `bin/yt-dlp/` et cherchés là seulement : le
chemin de Deno est passé à yt-dlp, rien ne dépend du PATH.

Ce qui est téléchargé : la vidéo à la définition choisie — YouTube ne sert la
1440p et la 2160p qu'en VP9 ou AV1, elle sera réencodée de toute façon —,
l'audio AAC de la piste d'origine, et les sous-titres cochés, convertis en SRT
et intégrés. Le tout dans un MKV, que l'accueil analyse ensuite comme
n'importe quel fichier.

Les formats sont choisis ici, par leur identifiant, et non par un filtre
yt-dlp sur la hauteur : un film en 2,39:1 publié en « 2160p » fait 3840 × 1608,
et `height=2160` ne le trouverait pas. Le palier se lit dans la note du
format (« 2160p60 HDR »).

Une chaîne publique (IE-181) se liste sans compte : son onglet « Vidéos », lu
à plat (`--flat-playlist`), par pages de `PAGE_CHAINE` vidéos, les plus
récentes d'abord. La liste à plat ne donne ni la définition ni la date exacte
(seulement « il y a 3 semaines ») : chaque vidéo se lit ensuite par `analyser`.

Un passage (IE-218) se télécharge sans réencodage (`--download-sections`) :
l'image part de l'image clé qui précède le début demandé, le son du début
lui-même. `core/passage.py` trouve cette image clé, d'où l'on fait partir les
deux (IE-222), et coupe les sous-titres, que yt-dlp laisse entiers.
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional
from urllib.parse import parse_qs, urlsplit

from .i18n import N_, ErreurAffichable

# Les définitions proposées, quand la vidéo les a.
PALIERS = (2160, 1440, 1080)

# Marques des lignes que l'on fait écrire à yt-dlp, pour les reconnaître dans
# le reste de sa sortie.
_PROGRES = "IRIS-PROGRES "
_FICHIER = "IRIS-FICHIER "

_DELAI_ANALYSE_S = 120


@dataclass(frozen=True)
class SousTitre:
    cle:   str            # clé yt-dlp : « fr », « en-orig »
    langue: str           # code de langue : « fr », « en »
    nom:   str            # nom donné par YouTube : « French »
    auto:  bool           # généré automatiquement (reconnaissance vocale)


@dataclass
class Video:
    url:       str
    ident:     str
    titre:     str
    duree:     Optional[float]
    # Palier → identifiant du meilleur format vidéo seul de ce palier, de la
    # plus haute définition à la plus basse.
    formats:   dict[int, str] = field(default_factory=dict)
    audio:     str = ""        # identifiant du format audio retenu
    audio_aac: bool = True     # faux : pas d'AAC, repli sur le meilleur audio
    sous_titres: list[SousTitre] = field(default_factory=list)
    date:      str = ""        # date de mise en ligne, AAAAMMJJ

    @property
    def hauteurs(self) -> list[int]:
        return list(self.formats)

    def hauteur_sous(self, plafond: int) -> int:
        """La meilleure définition au plus égale à `plafond` ; si la vidéo
        n'en a aucune, sa plus basse."""
        sous = [h for h in self.formats if h <= plafond]
        return max(sous) if sous else min(self.formats)


# ─── Outils ───────────────────────────────────────────────────────────────────

def outils(bin_dir: Path) -> Optional[tuple[Path, Path]]:
    """yt-dlp et Deno s'ils sont posés tous les deux, sinon None."""
    from .preflight import chemin_local
    ytdlp, deno = chemin_local("yt-dlp", bin_dir), chemin_local("deno", bin_dir)
    return (ytdlp, deno) if ytdlp.is_file() and deno.is_file() else None


# ─── Lecture de la page ───────────────────────────────────────────────────────

def _palier(f: dict) -> Optional[int]:
    """Le palier annoncé par YouTube (« 1080p60 » → 1080), à défaut la hauteur."""
    m = re.match(r"(\d{3,4})p", str(f.get("format_note") or ""))
    if m:
        return int(m.group(1))
    h = f.get("height")
    return h if isinstance(h, int) else None


def _video_seule(f: dict) -> bool:
    return (f.get("vcodec") not in (None, "none")
            and f.get("acodec") in (None, "none") and not f.get("has_drm"))


def _audio_seul(f: dict) -> bool:
    return (f.get("vcodec") in (None, "none")
            and f.get("acodec") not in (None, "none") and not f.get("has_drm"))


def _choisir_formats(formats: list[dict]) -> dict[int, str]:
    """Palier → meilleur format vidéo seul. yt-dlp liste les formats du moins
    bon au meilleur : le dernier d'un palier l'emporte."""
    par_palier: dict[int, str] = {}
    for f in formats:
        p = _palier(f) if _video_seule(f) else None
        if p is not None:
            par_palier[p] = str(f["format_id"])
    retenus = [p for p in PALIERS if p in par_palier]
    if not retenus and par_palier:
        # Une vidéo ancienne ou verticale : sa meilleure définition seule.
        retenus = [max(par_palier)]
    return {p: par_palier[p] for p in retenus}


def _choisir_audio(formats: list[dict]) -> tuple[str, bool]:
    """L'audio de la piste d'origine, en AAC si elle en a un.

    Une vidéo doublée publie une piste par langue ; yt-dlp donne à celle
    d'origine la plus forte `language_preference`. À préférence égale, le
    dernier listé — le meilleur.
    """
    audios = [(i, f) for i, f in enumerate(formats) if _audio_seul(f)]
    if not audios:
        return "", False
    aac = [(i, f) for i, f in audios
           if str(f.get("acodec", "")).startswith("mp4a")]
    candidats = aac or audios
    _i, meilleur = max(candidats,
                       key=lambda c: (c[1].get("language_preference") or 0, c[0]))
    return str(meilleur["format_id"]), bool(aac)


def _nom_piste(pistes: list[dict], cle: str) -> str:
    nom = next((p.get("name") for p in pistes if p.get("name")), "")
    return str(nom or cle)


def _choisir_sous_titres(donnees: dict) -> list[SousTitre]:
    """Les sous-titres déposés, puis ceux générés dans la langue d'origine.

    YouTube propose les seconds traduits automatiquement dans une centaine de
    langues : seule la transcription d'origine (`<langue>-orig`) est gardée.
    """
    out: list[SousTitre] = []
    for cle, pistes in sorted((donnees.get("subtitles") or {}).items()):
        if cle == "live_chat":
            continue
        out.append(SousTitre(cle, cle, _nom_piste(pistes, cle), auto=False))
    auto = donnees.get("automatic_captions") or {}
    originaux = sorted(c for c in auto if c.endswith("-orig"))
    if not originaux and donnees.get("language") in auto:
        originaux = [donnees["language"]]
    for cle in originaux:
        out.append(SousTitre(cle, cle.removesuffix("-orig"),
                             _nom_piste(auto[cle], cle), auto=True))
    return out


def lire_infos(donnees: dict, url: str) -> Video:
    """La vidéo telle que la décrit `yt-dlp -J`."""
    formats = donnees.get("formats") or []
    audio, aac = _choisir_audio(formats)
    duree = donnees.get("duration")
    return Video(
        url=donnees.get("webpage_url") or url,
        ident=str(donnees.get("id") or ""),
        titre=str(donnees.get("title") or ""),
        duree=float(duree) if isinstance(duree, (int, float)) else None,
        formats=_choisir_formats(formats),
        audio=audio, audio_aac=aac,
        sous_titres=_choisir_sous_titres(donnees),
        date=str(donnees.get("upload_date") or ""),
    )


def _base(ytdlp: Path, deno: Path) -> list[str]:
    # `--no-config` : la configuration personnelle de yt-dlp, s'il y en a une,
    # changerait les noms, les formats, le dossier.
    return [str(ytdlp), "--no-config", "--no-playlist", "--encoding", "utf-8",
            "--js-runtimes", f"deno:{deno}"]


def _derniere_erreur(sortie: str) -> str:
    """La ligne `ERROR:` de yt-dlp, sans son préfixe ; à défaut la dernière."""
    lignes = [l.strip() for l in sortie.splitlines() if l.strip()]
    erreurs = [l for l in lignes if l.startswith("ERROR:")]
    texte = (erreurs or lignes or [""])[-1]
    return texte.removeprefix("ERROR:").strip()


def _lire_json(cmd: list[str]) -> dict:
    """Lance yt-dlp et lit le JSON qu'il écrit. Lève `ErreurAffichable`."""
    try:
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True,
                           encoding="utf-8", errors="replace",
                           timeout=_DELAI_ANALYSE_S)
    except subprocess.TimeoutExpired:
        raise ErreurAffichable(N_("YouTube did not answer within {seconds} s."),
                               seconds=_DELAI_ANALYSE_S)
    except OSError as e:
        raise ErreurAffichable(N_("Cannot start yt-dlp: {error}"), error=e)
    if r.returncode != 0:
        raise ErreurAffichable.brute(_derniere_erreur(r.stderr or r.stdout))
    try:
        return json.loads(r.stdout)
    except ValueError:
        raise ErreurAffichable(N_("yt-dlp returned an unreadable answer."))


def analyser(url: str, ytdlp: Path, deno: Path) -> Video:
    """Lit la page de la vidéo. Lève `ErreurAffichable` si yt-dlp échoue."""
    video = lire_infos(_lire_json(_base(ytdlp, deno) + ["-J", url]), url)
    if not video.formats or not video.audio:
        raise ErreurAffichable(N_("This video has no downloadable format."))
    return video


# ─── Chaîne (IE-181) ──────────────────────────────────────────────────────────

# Vidéos lues par page de la liste d'une chaîne.
PAGE_CHAINE = 100

# youtube.com/@nom, /channel/UC…, /c/nom, /user/nom ; un onglet éventuel
# (« /featured », « /shorts ») est remplacé par « /videos ».
_CHAINE = re.compile(
    r"^(?:https?://)?(?:(?:www|m)\.)?youtube\.com/"
    r"(@[^/?#]+|(?:channel|c|user)/[^/?#]+)(?:/[^?#]*)?(?:[?#].*)?$",
    re.IGNORECASE)

# Ce qui ne se télécharge pas sans compte, ou pas encore.
_HORS_PUBLIC = {"subscriber_only", "premium_only", "needs_auth"}
_PAS_ENCORE = {"is_upcoming", "is_live"}


def url_chaine(url: str) -> Optional[str]:
    """L'onglet « Vidéos » de la chaîne, si `url` désigne une chaîne."""
    m = _CHAINE.match(url.strip())
    return f"https://www.youtube.com/{m.group(1)}/videos" if m else None


@dataclass(frozen=True)
class EntreeChaine:
    ident: str
    titre: str
    duree: Optional[float]
    date:  str            # AAAAMMJJ, approximative (« il y a 3 semaines »)

    @property
    def url(self) -> str:
        return f"https://www.youtube.com/watch?v={self.ident}"


@dataclass
class Chaine:
    nom:     str
    entrees: list[EntreeChaine]
    suite:   bool         # une page pleine : il peut en rester


def _date_entree(e: dict) -> str:
    if e.get("upload_date"):
        return str(e["upload_date"])
    ts = e.get("timestamp")
    if isinstance(ts, (int, float)):
        from datetime import datetime, timezone
        return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y%m%d")
    return ""


def lire_chaine(donnees: dict, taille: int = PAGE_CHAINE) -> Chaine:
    """Une page de la liste, telle que la décrit `yt-dlp --flat-playlist -J`.

    Écartées : les vidéos réservées aux membres ou qui demandent un compte,
    les directs en cours ou à venir."""
    brutes = donnees.get("entries") or []
    entrees = []
    for e in brutes:
        if not isinstance(e, dict) or not e.get("id") or e.get("ie_key") == "YoutubeTab":
            continue
        if e.get("availability") in _HORS_PUBLIC or e.get("live_status") in _PAS_ENCORE:
            continue
        duree = e.get("duration")
        entrees.append(EntreeChaine(
            ident=str(e["id"]), titre=str(e.get("title") or e["id"]),
            duree=float(duree) if isinstance(duree, (int, float)) else None,
            date=_date_entree(e)))
    nom = donnees.get("channel") or donnees.get("uploader") or donnees.get("title")
    return Chaine(nom=str(nom or ""), entrees=entrees, suite=len(brutes) >= taille)


def lister_chaine(url: str, ytdlp: Path, deno: Path, debut: int = 1) -> Chaine:
    """La page de la liste qui commence à la `debut`-ième vidéo (1 = la plus
    récente). Lève `ErreurAffichable` si yt-dlp échoue."""
    fin = debut + PAGE_CHAINE - 1
    return lire_chaine(_lire_json(_base(ytdlp, deno) + [
        "--flat-playlist", "-J", "--playlist-items", f"{debut}:{fin}",
        # Sans elle, la liste à plat n'a aucune date.
        "--extractor-args", "youtubetab:approximate_date", url]))


def sous_titres_communs(videos: list[Video]) -> list[SousTitre]:
    """Les sous-titres d'au moins une des vidéos, une fois chacun (même clé,
    même origine), dans l'ordre de première apparition."""
    vus: dict[tuple[str, bool], SousTitre] = {}
    for v in videos:
        for s in v.sous_titres:
            vus.setdefault((s.cle, s.auto), s)
    return list(vus.values())


def sous_titres_retenus(video: Video, choisis: list[SousTitre]) -> list[SousTitre]:
    """Ceux de `choisis` que la vidéo propose."""
    cles = {(s.cle, s.auto) for s in choisis}
    return [s for s in video.sous_titres if (s.cle, s.auto) in cles]


# ─── Passage (IE-218) ─────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Passage:
    """La partie gardée d'une vidéo, en secondes."""
    debut: float
    fin:   float


# « 93 », « 93s », « 1m33s », « 1h2m3s » : ce que YouTube écrit après `t=`.
_TEMPS_URL = re.compile(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s?)?$", re.IGNORECASE)
_HOTE = re.compile(r"(?:(?:www|m|music)\.)?(?:youtube\.com|youtu\.be)$", re.IGNORECASE)


def lire_adresse(texte: str) -> Optional[tuple[str, Optional[float]]]:
    """(identifiant, temps en secondes) d'une adresse de vidéo YouTube ; le
    temps vaut None si elle n'en porte pas. None : ce n'en est pas une."""
    texte = texte.strip()
    try:
        url = urlsplit(texte if "://" in texte else f"https://{texte}")
        hote = url.hostname or ""
    except ValueError:
        return None
    if not _HOTE.match(hote):
        return None
    params = parse_qs(url.query)
    morceaux = [part for part in url.path.split("/") if part]
    if hote.lower() == "youtu.be":
        ident = morceaux[0] if morceaux else ""
    elif len(morceaux) == 2 and morceaux[0] in ("shorts", "embed", "live", "v"):
        ident = morceaux[1]
    else:
        ident = params.get("v", [""])[0]
    if not ident:
        return None
    ancre = parse_qs(url.fragment)
    brut = next((groupe[cle][0] for groupe in (params, ancre)
                 for cle in ("t", "start") if cle in groupe), "")
    trouve = _TEMPS_URL.match(brut)
    if not brut or not trouve:
        return ident, None
    heures, minutes, secondes = (int(val or 0) for val in trouve.groups())
    return ident, float(heures * 3600 + minutes * 60 + secondes)


def horloge(instant: float) -> str:
    """Un instant de la vidéo : « 0:00 », « 1:33 », « 1:02:03.5 »."""
    heures, reste = divmod(instant, 3600)
    minutes, secondes = divmod(reste, 60)
    sec = (f"{secondes:06.3f}".rstrip("0").rstrip(".") if secondes % 1
           else f"{int(secondes):02d}")
    return (f"{int(heures)}:{int(minutes):02d}:{sec}" if heures
            else f"{int(minutes)}:{sec}")


def lire_passage(url: str, fin: str, video: Video) -> Optional[Passage]:
    """Le passage demandé : du temps que porte `url` (0 sans lui) à `fin`, une
    adresse de la même vidéo ou un temps saisi. None si `fin` est vide : la
    vidéo entière. Lève `ErreurAffichable` sur une fin inutilisable."""
    from .sync import lire_timecode
    fin = fin.strip()
    if not fin:
        return None
    adresse = lire_adresse(fin)
    if adresse is not None:
        ident, t_fin = adresse
        if ident != video.ident:
            raise ErreurAffichable(N_("The end address is for another video."))
        if t_fin is None:
            raise ErreurAffichable(N_("The end address has no time in it."))
    else:
        t_fin = lire_timecode(fin)
        # `float` lit aussi « nan » et « inf ».
        if t_fin is None or not math.isfinite(t_fin):
            raise ErreurAffichable(N_("End time not understood: {text}"), text=fin)
    depart = lire_adresse(url)
    debut = (depart[1] if depart else None) or 0.0
    if t_fin <= debut:
        raise ErreurAffichable(N_("The end must come after the start ({start})."),
                               start=horloge(debut))
    if video.duree and t_fin > video.duree:
        raise ErreurAffichable(
            N_("The end is past the end of the video ({duration})."),
            duration=horloge(int(video.duree)))
    return Passage(debut, t_fin)


def nom_passage(passage: Passage) -> str:
    """Le passage dans le nom du fichier, sans « : » : « 1m33s-1m43s »."""
    def _nom(instant: float) -> str:
        *heures, minutes, secondes = horloge(instant).split(":")
        return f"{heures[0] + 'h' if heures else ''}{minutes}m{secondes}s"
    return f"{_nom(passage.debut)}-{_nom(passage.fin)}"


# ─── Téléchargement ───────────────────────────────────────────────────────────

def commande(ytdlp: Path, deno: Path, ffmpeg: str, video: Video, hauteur: int,
             sous_titres: list[SousTitre], dossier: Path,
             passage: Optional[Passage] = None,
             telecharge: Optional[Passage] = None) -> list[str]:
    """La ligne de commande du téléchargement, de la vidéo entière ou d'un
    passage. `telecharge` : ce qui est pris en réalité, s'il diffère de
    `passage`, qui donne son nom au fichier."""
    nom = "%(title)s [%(id)s]"
    if passage is not None:
        nom += f" [{nom_passage(passage)}]"
    cmd = _base(ytdlp, deno) + [
        "--ffmpeg-location", ffmpeg,
        "-f", f"{video.formats[hauteur]}+{video.audio}",
        "--merge-output-format", "mkv",
        # `--print` rend yt-dlp silencieux : `--progress` garde la progression.
        "--newline", "--progress",
        "--progress-template", "download:" + _PROGRES + "%(progress._percent_str)s",
        "--print", "after_move:" + _FICHIER + "%(filepath)s",
        "-P", str(dossier), "-o", nom + ".%(ext)s",
    ]
    if passage is not None:
        pris = telecharge or passage
        cmd += ["--download-sections", f"*{pris.debut}-{pris.fin}"]
    if sous_titres:
        cmd += ["--sub-langs", ",".join(re.escape(s.cle) for s in sous_titres),
                "--convert-subs", "srt"]
        if passage is None:
            cmd.append("--embed-subs")
        if any(not s.auto for s in sous_titres):
            cmd.append("--write-subs")
        if any(s.auto for s in sous_titres):
            cmd.append("--write-auto-subs")
    cmd.append(video.url)
    return cmd


def lire_progres(ligne: str) -> Optional[float]:
    """La part faite (0 à 1) d'une ligne de progression, ou None."""
    if not ligne.startswith(_PROGRES):
        return None
    m = re.search(r"(\d+(?:\.\d+)?)%", ligne)
    return min(float(m.group(1)) / 100, 1.0) if m else None


def lire_fichier(ligne: str) -> Optional[Path]:
    return Path(ligne[len(_FICHIER):].strip()) if ligne.startswith(_FICHIER) else None


# Un passage est téléchargé par ffmpeg, qui attend sans fin un serveur muet. La
# page en désigne un au hasard : sur 22 essais réels du 2026-12-19, 8 sont tombés
# sur un serveur qui ne répondait pas ; d'autres ont reçu un refus HTTP 403.
# Relancer yt-dlp relit la page, et peut en désigner un autre.
_DELAI_REPONSE_S = 25
_ESSAIS_PASSAGE = 4


class Telechargement:
    """Un téléchargement, arrêtable depuis un autre fil."""

    def __init__(self) -> None:
        self._proc: Optional[subprocess.Popen] = None
        self._annule = False

    def annuler(self) -> None:
        self._annule = True
        if self._proc is not None and self._proc.poll() is None:
            self._tuer()

    def _tuer(self) -> None:
        """yt-dlp et ses enfants : `yt-dlp.exe` relance un second processus, qui
        lance ffmpeg. Tuer le premier seul laissait les autres télécharger, et
        le tube ouvert (mesuré le 2026-12-19)."""
        # Retenu : `lancer_passage` peut en avoir lancé un autre entre-temps.
        proc = self._proc
        if sys.platform == "win32":
            try:
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                               stdin=subprocess.DEVNULL, capture_output=True,
                               timeout=10)
            except (OSError, subprocess.TimeoutExpired):
                pass
        proc.kill()

    @property
    def annule(self) -> bool:
        return self._annule

    def lancer(self, cmd: list[str], video: Video, dossier: Path,
               progres: Callable[[float], None]) -> Optional[Path]:
        """Télécharge ; rend le fichier produit, ou None si annulé.

        Lève `ErreurAffichable` sur un échec. Un arrêt ou un échec retire les
        fichiers partiels de cette vidéo écrits pendant ce téléchargement.
        """
        debut = time.time()
        produit: Optional[Path] = None
        sortie: list[str] = []
        try:
            self._proc = subprocess.Popen(
                cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
        except OSError as e:
            raise ErreurAffichable(N_("Cannot start yt-dlp: {error}"), error=e)
        try:
            if self._annule:          # annulé avant que le processus n'existe
                self._tuer()
            for ligne in self._proc.stdout or ():
                ligne = ligne.rstrip("\r\n")
                part = lire_progres(ligne)
                if part is not None:
                    progres(part)
                    continue
                chemin = lire_fichier(ligne)
                if chemin is not None:
                    produit = chemin
                    continue
                sortie.append(ligne)
            code = self._proc.wait()
        except BaseException:
            self._tuer()
            _nettoyer(dossier, video.ident, debut)
            raise
        finally:
            if self._proc.stdout is not None:   # IE-196
                self._proc.stdout.close()
        if self._annule:
            _nettoyer(dossier, video.ident, debut)
            return None
        if code != 0 or produit is None or not produit.is_file():
            _nettoyer(dossier, video.ident, debut)
            raise ErreurAffichable.brute(_derniere_erreur("\n".join(sortie))
                                         or f"yt-dlp: {code}")
        return produit

    def lancer_passage(self, cmd: list[str], video: Video, dossier: Path,
                       progres: Callable[[float], None]) -> Optional[Path]:
        """Comme `lancer`, en relançant tant que le serveur ne répond pas.
        `dossier` ne sert qu'à ce téléchargement."""
        muet = False

        def guetter() -> None:
            nonlocal muet
            if (self._proc is not None and self._proc.poll() is None
                    and not any(dossier.glob("*.part"))):
                muet = True
                self._tuer()

        for _essai in range(_ESSAIS_PASSAGE):
            muet = False
            guet = threading.Timer(_DELAI_REPONSE_S, guetter)
            guet.daemon = True
            guet.start()
            try:
                return self.lancer(cmd, video, dossier, progres)
            except ErreurAffichable as err:
                if not muet and "ffmpeg exited" not in str(err):
                    raise
            finally:
                guet.cancel()
            if self._annule:
                return None
        raise ErreurAffichable(
            N_("YouTube's server does not answer. Try again in a moment."))


def _nettoyer(dossier: Path, ident: str, depuis: float) -> None:
    """Les fichiers de cette vidéo écrits depuis `depuis` : morceaux `.part`,
    flux avant assemblage, sous-titres. Un téléchargement plus ancien de la
    même vidéo n'est pas touché. Un fichier encore tenu par un processus qui
    s'achève est retenté pendant 2 s."""
    if not ident:
        return
    marque = f"[{ident}]"
    limite = time.monotonic() + 2
    while True:
        try:
            fichiers = list(dossier.iterdir())
        except OSError:
            return
        restants = False
        for f in fichiers:
            try:
                if marque in f.name and f.is_file() and f.stat().st_mtime >= depuis - 1:
                    f.unlink()
            except OSError:
                restants = True
        if not restants or time.monotonic() > limite:
            return
        time.sleep(0.1)

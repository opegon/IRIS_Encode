"""
core/muxer.py — Greffe de pistes audio / sous-titres externes via mkvmerge.

Permet d'ajouter à un fichier une piste venue d'un autre fichier (VF, sous-titres)
sans réencoder la vidéo, avec un décalage propre à chaque piste.

⚠ Numérotation des pistes : mkvmerge utilise un ID **global** (vidéo, audio et
sous-titres dans la même suite), là où core/scanner.py numérote **par type** via
ffprobe. Les deux ne doivent jamais se croiser : tout fichier donneur passe par
identify(), jamais par les index de AudioTrack / SubtitleTrack.
"""
from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import TYPE_CHECKING, Optional

from .i18n import N_, ErreurAffichable, _
from .noms_pistes import nom_audio, nom_sous_titre
from .scanner import (MARQUE_IRIS, normalize_language, stem_sans_groupe,
                      stem_sans_suffixe_produit)

if TYPE_CHECKING:                      # annotation seule : core.sync importe ce module
    from .sync import SyncResult


# Suffixe appliqué quand on mux sans réencoder : le nom de sortie doit différer
# de la source, qu'on ne réécrit jamais en place. `mux` est dans
# `scanner.ENTREES_IRIS` : la greffe reste visible dans le navigateur.
MUX_SUFFIX = f".mux{MARQUE_IRIS}"

# ── Chemin mkvmerge (singleton, settable par l'app au démarrage) ─────────────
_mkvmerge_path: str = "mkvmerge"


def set_mkvmerge_path(path: str) -> None:
    """Précise l'exécutable mkvmerge à utiliser (défaut: 'mkvmerge' du PATH)."""
    global _mkvmerge_path
    _mkvmerge_path = path
    # Ce que le cache contient a été lu par l'exécutable précédent.
    _CACHE_IDENTIFY.clear()


# Résultat d'`identify`, par fichier et par état de ce fichier.
#
# `build_strip_command` traduit un index par piste retenue, et chaque
# traduction relançait un `mkvmerge -J` : six pistes audio et vingt
# sous-titres coûtaient **26 processus** — timeout de 30 s chacun — sur le
# même fichier, pour une seule commande. `encoder.build_command` en relance un
# par piste externe.
#
# La clé porte la taille et la date de modification plutôt que le seul chemin :
# un donneur remplacé entre deux passages est relu, au lieu d'être servi
# depuis un cache qui ne le décrit plus. Un `stat()` contre un sous-processus,
# le compte est vite fait.
_CACHE_IDENTIFY: dict[tuple[str, int, int], list["IdentifiedTrack"]] = {}


def _signature(path: Path) -> Optional[tuple[str, int, int]]:
    """Chemin, taille, date de modification. None si le fichier est illisible."""
    try:
        st = path.stat()
    except OSError:
        return None
    return (str(path), st.st_size, st.st_mtime_ns)


# ─── Modèles ──────────────────────────────────────────────────────────────────

class TrackKind(Enum):
    AUDIO    = auto()
    SUBTITLE = auto()


class SyncOrigin(Enum):
    NONE     = auto()   # pas encore recalé
    MEASURED = auto()   # corrélation automatique
    MANUAL   = auto()   # ajusté à la main
    COPIED   = auto()   # repris d'une autre piste externe


@dataclass
class IdentifiedTrack:
    """Piste telle que mkvmerge -J la voit dans un fichier donneur."""
    tid:        int          # ID global mkvmerge, à utiliser tel quel dans --sync
    kind:       TrackKind
    codec:      str
    language:   str
    track_name: str = ""
    # PID dans un flux de transport (`properties.number`), None ailleurs :
    # c'est par lui que `scanner` retrouve la piste vue par ffprobe.
    number:     int | None = None
    channels:   int = 0          # audio, 0 si inconnu
    forced:     bool = False

    def display(self) -> str:
        lang = self.language or "?"
        if not self.track_name:
            return f"{self.codec} {lang}"
        # TRANSLATORS: a track: codec, language code, then the track's name.
        return _("{codec} {language} “{name}”").format(
            codec=self.codec, language=lang, name=self.track_name)


@dataclass
class ExternalTrack:
    """Piste à greffer, avec son recalage propre."""
    source_path: Path
    source_tid:  int              # ID mkvmerge DANS source_path
    kind:        TrackKind
    codec:       str  = ""        # affichage seulement
    language:    str  = ""        # obligatoire au mux — sinon « und »
    track_name:  str  = ""
    delay_ms:    int  = 0
    stretch:     Optional[tuple[int, int]] = None   # (24000, 25025)
    is_default:  bool = False
    is_forced:   bool = False
    sync_origin: SyncOrigin  = SyncOrigin.NONE
    copied_from: Optional[int] = None   # index dans FileDecision.external_tracks
    # Dernière mesure de cette piste, acceptée ou refusée. Elle vivait dans
    # l'écran de recalage, en un seul exemplaire : mesurer une deuxième piste
    # effaçait le refus de la première, son candidat et ses plages.
    mesure:      Optional["SyncResult"] = field(default=None, compare=False,
                                                repr=False)
    # Fichier donneur d'origine, posé quand un recalage par plages remplace
    # `source_path` par la piste fabriquée : les plages valent pour les
    # pistes de ce donneur-là, et de lui seul.
    donneur:     Optional[Path] = field(default=None, compare=False)

    @property
    def fichier_donneur(self) -> Path:
        return self.donneur or self.source_path

    @property
    def refus_en_attente(self) -> bool:
        """Mesure refusée que rien n'est venu remplacer : la piste est à 0."""
        return (self.sync_origin == SyncOrigin.NONE
                and self.mesure is not None and not self.mesure.ok)

    @property
    def has_sync(self) -> bool:
        return self.delay_ms != 0 or self.stretch is not None

    def sync_label(self) -> str:
        """Résumé du recalage pour la TUI."""
        if not self.has_sync:
            return "—"
        out = f"{self.delay_ms:+d} ms"
        if self.stretch:
            out += f" ×{self.stretch[0]}/{self.stretch[1]}"
        return out


# ─── Noms de piste proposés ───────────────────────────────────────────────────

# Ce que le recalage propose pour nommer une piste greffée, selon la langue de
# **la piste** (L-77). Le nom est écrit dans le fichier : c'est une donnée, pas
# un texte de l'interface — la liste ne suit jamais la langue de l'application,
# sans quoi un même fichier sortirait différemment selon le réglage.
_NOMS_PAR_LANGUE: dict[str, tuple[str, ...]] = {
    "fre": ("VF", "VFF", "VFQ", "VOSTFR", "Forcés", "Commentaires", "SDH"),
    "eng": ("English", "Forced", "Commentary", "SDH"),
}
# Une langue sans liste propre : les seules mentions d'usage international.
_NOMS_NEUTRES: tuple[str, ...] = ("Forced", "SDH")


def noms_proposes(langue: str) -> tuple[str, ...]:
    """Les noms à proposer pour une piste de cette langue (code ISO 639-2)."""
    return _NOMS_PAR_LANGUE.get(normalize_language(langue), _NOMS_NEUTRES)


# ─── Langue déduite du nom de fichier ─────────────────────────────────────────

# Un .srt nu ne porte aucune métadonnée : mkvmerge le rapporte sans langue.
# Le nom du fichier est en pratique la seule source disponible.
_LANG_TOKENS: dict[str, str] = {
    "fr": "fre", "fre": "fre", "fra": "fre", "french": "fre",
    "vf": "fre", "vff": "fre", "vfq": "fre", "truefrench": "fre",
    "vostfr": "fre", "francais": "fre",
    "en": "eng", "eng": "eng", "english": "eng",
    "de": "ger", "ger": "ger", "deu": "ger", "german": "ger",
    "es": "spa", "spa": "spa", "esp": "spa", "spanish": "spa",
    "it": "ita", "ita": "ita", "italian": "ita",
    "ja": "jpn", "jp": "jpn", "jpn": "jpn", "japanese": "jpn",
    "pt": "por", "por": "por", "portuguese": "por",
    "ru": "rus", "rus": "rus", "russian": "rus",
}
# Ceux-là sont aussi des mots de titre — « La Cité de la peur », « It »,
# « Paris en fête » : reconnus seulement en dernière position, là où un nom de
# sous-titre range sa langue (CR-26). « VO » ne dit pas quelle langue : retiré.
_TOKENS_AMBIGUS = frozenset({"fr", "en", "de", "es", "it", "ja", "jp", "pt",
                             "ru", "esp"})

_TOKEN_SPLIT = re.compile(r"[.\-_ \[\]()]+")


def guess_language(path: Path) -> str:
    """
    Déduit une langue ISO 639-2 du nom de fichier ("film.fr.srt" → "fre").

    Le dernier fragment peut être n'importe quel marqueur connu, ou un code
    ISO 639-2 que la recherche OpenSubtitles sait rendre (`Film.123.dut.srt`,
    CR-51). Plus à gauche, seuls les marqueurs qui ne sont pas des mots de
    titre comptent (`Film.2020.FRENCH.1080p`). "" si aucun : l'écran demande.
    """
    from .opensubtitles import CODES_ISO
    fragments = [f for f in _TOKEN_SPLIT.split(path.stem.lower()) if f]
    if not fragments:
        return ""
    dernier = fragments[-1]
    if dernier in _LANG_TOKENS:
        return _LANG_TOKENS[dernier]
    if dernier in CODES_ISO:
        return dernier
    for token in reversed(fragments[:-1]):
        if token in _LANG_TOKENS and token not in _TOKENS_AMBIGUS:
            return _LANG_TOKENS[token]
    return ""


# ─── Identification d'un fichier donneur ──────────────────────────────────────

_KIND_BY_TYPE = {
    "audio":     TrackKind.AUDIO,
    "subtitles": TrackKind.SUBTITLE,
}


def identify(path: Path) -> list[IdentifiedTrack]:
    """
    Liste les pistes audio et sous-titres d'un fichier via `mkvmerge -J`.

    Les pistes vidéo sont ignorées (on ne greffe jamais de vidéo) mais elles
    comptent dans la numérotation : les tid retournés restent ceux de mkvmerge.
    Retourne [] si mkvmerge échoue ou ne reconnaît pas le fichier.
    """
    signature = _signature(path)
    if signature is not None and signature in _CACHE_IDENTIFY:
        return list(_CACHE_IDENTIFY[signature])

    try:
        r = subprocess.run(
            [_mkvmerge_path, "-J", str(path)],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
            # Voir scanner._ffprobe_json : lire dans l'encodage local tue le
            # thread de lecture dès qu'un nom de fichier en sort.
            encoding="utf-8", errors="replace",
        )
        # 0 = OK, 1 = avertissements non bloquants
        if r.returncode not in (0, 1) or not r.stdout:
            return []
        data = json.loads(r.stdout)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return []

    tracks: list[IdentifiedTrack] = []
    for t in data.get("tracks", []):
        kind = _KIND_BY_TYPE.get(t.get("type", ""))
        if kind is None:
            continue
        props = t.get("properties", {})
        tracks.append(IdentifiedTrack(
            tid=int(t.get("id", 0)),
            kind=kind,
            codec=t.get("codec", "?"),
            language=props.get("language", ""),
            track_name=props.get("track_name", ""),
            number=props.get("number") if isinstance(props.get("number"), int) else None,
            channels=props.get("audio_channels") or 0,
            forced=bool(props.get("forced_track")),
        ))
    # Un résultat vide n'est pas mémorisé : c'est aussi ce que rend un
    # mkvmerge absent, et l'installer en cours de session doit suffire.
    if signature is not None and tracks:
        _CACHE_IDENTIFY[signature] = tracks
    return list(tracks)


def ffmpeg_stream_index(path: Path, tid: int, kind: TrackKind) -> int:
    """
    Traduit un tid mkvmerge en index ffmpeg (`0:a:N`) pour le même fichier.

    C'est le seul endroit où les deux numérotations se croisent : mkvmerge
    numérote globalement, ffmpeg par type. Partout ailleurs, on ne manipule
    que des tid.
    """
    same_kind = [t for t in identify(path) if t.kind == kind]
    for i, t in enumerate(same_kind):
        if t.tid == tid:
            return i
    # Deviner 0 mappait la première piste du donneur sous le nom et la langue
    # de celle choisie : un refus vaut mieux qu'un chiffre faux (CR-27).
    raise _piste_introuvable(path, tid)


def mkvmerge_tid(path: Path, index: int, kind: TrackKind) -> int:
    """Traduit un index ffmpeg par type (`0:s:N`) en tid mkvmerge.

    Réciproque de `ffmpeg_stream_index`. Les décisions manipulent des index
    par type, hérités de ffprobe ; mkvmerge numérote globalement. Voir
    l'avertissement en tête de module.
    """
    same_kind = [t for t in identify(path) if t.kind == kind]
    if 0 <= index < len(same_kind):
        return same_kind[index].tid
    # L'index ffprobe rendu comme tid désignait une autre piste — 0 est la
    # vidéo : `--audio-tracks 0` ne gardait aucune audio (CR-27).
    raise _piste_introuvable(path, index)


def _piste_introuvable(path: Path, numero: int) -> ErreurAffichable:
    """mkvmerge ne retrouve pas la piste : absent, en délai sur un partage
    lent, ou fichier changé depuis le choix."""
    return ErreurAffichable(N_(
        "Track {track} of “{file}” cannot be found by mkvmerge (missing, "
        "unreadable or changed file): it will not be guessed."),
        track=numero, file=path.name)


def propager_recalage(tracks: list[ExternalTrack], source: int) -> list[int]:
    """Reporte le décalage d'une piste audio sur les sous-titres du même donneur.

    Retourne les index modifiés. Des sous-titres livrés avec une VF sont écrits
    sur le timing de cette VF : leur bon décalage *est* celui de la piste audio.

    Trois garde-fous, parce qu'un report automatique doit rester un service et
    jamais une surprise : même fichier donneur ; ni piste mesurée pour
    elle-même ni piste réglée à la main ; et seulement depuis une piste audio.
    """
    if not (0 <= source < len(tracks)) or tracks[source].kind != TrackKind.AUDIO:
        return []
    src = tracks[source]
    touches: list[int] = []
    for j, t in enumerate(tracks):
        if j == source or t.kind == TrackKind.AUDIO:
            continue
        if t.source_path != src.source_path:
            continue
        if t.sync_origin not in (SyncOrigin.NONE, SyncOrigin.COPIED):
            continue
        if t.sync_origin == SyncOrigin.COPIED and t.copied_from != source:
            continue
        t.delay_ms    = src.delay_ms
        t.stretch     = src.stretch
        t.sync_origin = SyncOrigin.COPIED
        t.copied_from = source
        touches.append(j)
    return touches


def pistes_non_recalees(tracks: list[ExternalTrack]) -> list[ExternalTrack]:
    """Les pistes greffées que rien n'a recalées : ni mesure acceptée, ni
    report, ni réglage à la main.

    Une mesure refusée laisse la piste dans cet état, à 0 ms, comme une piste
    ajoutée sans jamais avoir été mesurée. Muxée ou encodée telle quelle, elle
    sortirait décalée sans que rien ne le signale (F9, cinématique du
    2026-12-11) : la sortie demande donc confirmation.
    """
    return [t for t in tracks if t.sync_origin == SyncOrigin.NONE]


# ─── Construction de la commande ──────────────────────────────────────────────

def _sync_arg(t: ExternalTrack) -> str:
    """Valeur de --sync : décalage en ms, plus facteur d'étirement si besoin."""
    if t.stretch:
        num, den = t.stretch
        return f"{t.source_tid}:{t.delay_ms},{num}/{den}"
    return f"{t.source_tid}:{t.delay_ms}"


def _nom_greffe(ext: ExternalTrack) -> str:
    """Le nom d'une piste greffée à qui l'on n'en a pas donné (IE-230)."""
    if ext.kind == TrackKind.SUBTITLE:
        return nom_sous_titre(ext.language, ext.is_forced)
    for lue in identify(ext.source_path):
        if lue.tid == ext.source_tid:
            return nom_audio(ext.language, lue.codec, lue.channels)
    return ""


def _nommer_sans_nom(fichier: Path) -> list[str]:
    """Options mkvmerge qui nomment les pistes sans nom de `fichier` (à poser
    avant le fichier) ; mkvmerge garde de lui-même les noms présents (IE-230)."""
    args: list[str] = []
    for piste in identify(fichier):
        if piste.track_name:
            continue
        nom = (nom_audio(piste.language, piste.codec, piste.channels)
               if piste.kind == TrackKind.AUDIO
               else nom_sous_titre(piste.language, piste.forced))
        if nom:
            args += ["--track-name", f"{piste.tid}:{nom}"]
    return args


def _track_options(t: ExternalTrack) -> list[str]:
    """Options propres à une piste (précèdent le nom du fichier donneur)."""
    args: list[str] = []
    if t.has_sync:
        args += ["--sync", _sync_arg(t)]
    args += ["--language", f"{t.source_tid}:{t.language}"]
    nom = t.track_name or _nom_greffe(t)
    if nom:
        args += ["--track-name", f"{t.source_tid}:{nom}"]
    # Toujours explicite : mkvmerge met le premier sous-titre en « default »
    # de lui-même si on ne dit rien.
    args += ["--default-track-flag", f"{t.source_tid}:{1 if t.is_default else 0}"]
    if t.is_forced:
        args += ["--forced-display-flag", f"{t.source_tid}:1"]
    # Sans BOM, mkvmerge suit le jeu de caractères du système : juste sous un
    # Windows français (mesuré), un cp1252 tronqué à la première lettre
    # accentuée sous Linux (CR-50). Le dire ne dépend plus du poste.
    if t.kind == TrackKind.SUBTITLE:
        from .sous_titres import encodage_texte
        jeu = encodage_texte(t.source_path)
        if jeu:
            args += ["--sub-charset", f"{t.source_tid}:{jeu}"]
    return args


def types_par_defaut(tracks: list[ExternalTrack]) -> set[TrackKind]:
    """Les types dont une piste greffée est marquée « par défaut ».

    Les pistes de ce type venues de la source perdent alors leur drapeau :
    deux pistes par défaut, et le lecteur prend la première — le choix de
    l'utilisateur restait sans effet (CR-23, CR-25). Une seule règle pour
    ffmpeg (`encoder.build_command`) et pour mkvmerge.
    """
    return {t.kind for t in tracks if t.is_default}


def _sans_defaut(fichier: Path, types: set[TrackKind]) -> list[str]:
    """Options mkvmerge qui ôtent le drapeau « par défaut » des pistes de
    `fichier` dont le type est dans `types` (à poser avant le fichier)."""
    if not types:
        return []
    args: list[str] = []
    for t in identify(fichier):
        if t.kind in types:
            args += ["--default-track-flag", f"{t.tid}:0"]
    return args


def build_mux_command(
    source:  Path,
    tracks:  list[ExternalTrack],
    output:  Path,
) -> list[str]:
    """
    Retourne la commande mkvmerge greffant `tracks` sur `source` vers `output`.

    Les pistes venant d'un même fichier donneur sont regroupées : mkvmerge lit
    chaque fichier une seule fois, avec les options de chacune de ses pistes.
    Lève ValueError si la sortie écrase la source ou si une langue manque.
    """
    if not tracks:
        raise ErreurAffichable(N_("No external track to add."))

    if output.resolve() == source.resolve():
        raise ErreurAffichable(N_(
            "Output path identical to the source ({path}). Mux refused to "
            "avoid corrupting the source file."), path=source
        )

    for t in tracks:
        if not t.language:
            # TRANSLATORS: "und" is the code players show for an unknown
            # language; keep it as is.
            raise ErreurAffichable(N_(
                "Missing language for track {track} of {file}. Without a "
                "language, the track shows as “und” in every player."),
                track=t.source_tid, file=t.source_path.name
            )

    cmd = [_mkvmerge_path, "--gui-mode", "-o", str(output)]
    cmd += _sans_defaut(source, types_par_defaut(tracks))
    cmd += _nommer_sans_nom(source) + [str(source)]
    cmd += _donor_args(tracks)
    return cmd


def _group_by_donor(tracks: list[ExternalTrack]) -> dict[Path, list[ExternalTrack]]:
    """Pistes regroupées par fichier donneur, dans l'ordre de première apparition."""
    groups: dict[Path, list[ExternalTrack]] = {}
    for t in tracks:
        groups.setdefault(t.source_path, []).append(t)
    return groups


def premux_track_order(tracks: list[ExternalTrack]) -> list[ExternalTrack]:
    """L'ordre dans lequel mkvmerge écrit ces pistes dans l'intermédiaire.

    Il ne suit pas l'ordre où on les a choisies : mkvmerge écrit fichier par
    fichier, dans l'ordre où ils lui sont donnés, et à l'intérieur d'un fichier
    dans l'ordre de ses propres pistes. C'est cet ordre-là, et lui seul, qui
    donne l'index des pistes greffées quand ffmpeg reprend l'intermédiaire.
    """
    ordonnees: list[ExternalTrack] = []
    for donor_tracks in _group_by_donor(tracks).values():
        ordonnees += sorted(donor_tracks, key=lambda t: t.source_tid)
    return ordonnees


def _donor_args(tracks: list[ExternalTrack]) -> list[str]:
    """Arguments mkvmerge des fichiers donneurs, groupés par fichier.

    Les pistes venant d'un même donneur sont regroupées : mkvmerge lit chaque
    fichier une seule fois, avec les options de chacune de ses pistes.
    """
    args: list[str] = []

    for donor, donor_tracks in _group_by_donor(tracks).items():
        audio_tids = [str(t.source_tid) for t in donor_tracks if t.kind == TrackKind.AUDIO]
        sub_tids   = [str(t.source_tid) for t in donor_tracks if t.kind == TrackKind.SUBTITLE]

        # Ne prendre du donneur QUE les pistes demandées : sans ça mkvmerge
        # embarque tout le fichier (vidéo et chapitres compris).
        args += ["--no-video", "--no-chapters", "--no-global-tags"]
        args += ["--audio-tracks", ",".join(audio_tids)] if audio_tids else ["--no-audio"]
        args += ["--subtitle-tracks", ",".join(sub_tids)] if sub_tids else ["--no-subtitles"]

        for t in donor_tracks:
            args += _track_options(t)

        args.append(str(donor))

    return args


def build_strip_command(
    video:   Path,
    source:  Path,
    output:  Path,
    fps:     str = "",
    tracks:  list[ExternalTrack] | None = None,
    audio_source:    Path | None      = None,
    audio_indices:   list[int] | None = None,
    sous_titres:     list[int] | None = None,
    chapitres:       Path | None      = None,
) -> list[str]:
    """
    Remuxe le flux HEVC `video` (RPU retiré) avec les pistes de `source`.

    Un flux HEVC brut ne porte aucun horodatage : sans `fps`, mkvmerge se
    rabat sur ce qu'annonce le VUI du flux, qui peut manquer. On lui donne la
    cadence lue sur la source — sinon la vidéo dérive de l'audio.

    La décision ne portait ici que sur la vidéo : l'audio et les sous-titres
    de la source étaient recopiés en bloc, quoi qu'ait annoncé l'écran.

    - `audio_source` : Matroska audio produit à part (voir
      `encoder.build_audio_command`). Présent, il remplace entièrement l'audio
      de la source — c'est le cas dès qu'une piste est transcodée.
    - `audio_indices` : index ffmpeg des pistes de la source à garder, quand
      il n'y a rien à transcoder mais des pistes à écarter.
    - `sous_titres` : index ffmpeg des sous-titres à garder. `None` = tous.
    - `chapitres` : la playlist `.mpls` d'un titre de Blu-ray (IE-120) —
      mkvmerge y lit les chapitres (mesuré), que le `.m2ts` ne porte pas (CR-63).
    """
    if output.resolve() == source.resolve():
        raise ErreurAffichable(N_(
            "Output path identical to the source ({path}). Remux refused to "
            "avoid corrupting the source file."), path=source
        )

    # mkvmerge reprend le titre de la source, qui annonce encore le Dolby
    # Vision retiré ou réencodé ici : titre vide (IE-198).
    cmd = [_mkvmerge_path, "--gui-mode", "-o", str(output), "--title", ""]
    if chapitres is not None:
        cmd += ["--chapters", str(chapitres)]
    if fps:
        # ffprobe donne "24/1" ou "24000/1001" ; mkvmerge accepte la fraction,
        # mais "24/1p" se lit plus mal que "24p" dans le journal.
        num, _sep, den = fps.partition("/")
        cmd += ["--default-duration",
                f"0:{num}p" if den in ("", "1") else f"0:{fps}p"]
    cmd += [str(video), "--no-video"]

    if audio_source is not None:
        cmd += ["--no-audio"]
    elif audio_indices is not None:
        tids = [str(mkvmerge_tid(source, i, TrackKind.AUDIO)) for i in audio_indices]
        cmd += ["--audio-tracks", ",".join(tids)] if tids else ["--no-audio"]

    if sous_titres is not None:
        tids = [str(mkvmerge_tid(source, i, TrackKind.SUBTITLE)) for i in sous_titres]
        cmd += ["--subtitle-tracks", ",".join(tids)] if tids else ["--no-subtitles"]

    defaut = types_par_defaut(tracks or [])
    # L'audio vient de `audio_source` quand il est fourni : c'est sur lui que
    # le drapeau de la source se retire.
    types_source = defaut - {TrackKind.AUDIO} if audio_source is not None else defaut
    cmd += _sans_defaut(source, types_source)
    cmd += _nommer_sans_nom(source) + [str(source)]

    if audio_source is not None:
        cmd += ["--no-video", "--no-chapters", "--no-global-tags", "--no-subtitles"]
        cmd += _sans_defaut(audio_source, defaut & {TrackKind.AUDIO})
        cmd += [str(audio_source)]

    cmd += _donor_args(tracks or [])
    return cmd


# ─── Extrait de contrôle ──────────────────────────────────────────────────────

SAMPLE_SECONDS = 60


def timecode(seconds: float) -> str:
    """Secondes → HH:MM:SS, format attendu par --split."""
    s = max(0, int(seconds))
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def sample_windows(duration: float, has_stretch: bool,
                   first_cue: Optional[float] = None) -> list[float]:
    """
    Positions de départ des extraits de contrôle.

    Sans étirement, un seul extrait suffit : le décalage est constant, le
    vérifier une fois le vérifie partout. Avec étirement, la dérive
    s'accumule — il faut regarder tôt *et* tard, sinon on valide un début
    correct au-dessus d'une fin qui part.
    """
    if duration <= 0:
        return [0.0]
    if has_stretch:
        return [duration * 0.10, duration * 0.85]
    if first_cue is not None and first_cue > 3:
        return [first_cue - 3.0]
    return [duration * 0.25]


def build_sample_command(
    source:  Path,
    tracks:  list[ExternalTrack],
    output:  Path,
    starts:  list[float],
    length:  int = SAMPLE_SECONDS,
) -> list[str]:
    """
    Commande produisant un court extrait du résultat muxé.

    Le découpage est confié à mkvmerge, qui l'applique au flux **de sortie**,
    une fois le décalage et l'étirement posés. Découper les fichiers d'entrée
    séparément serait faux : chacun se calerait sur son propre keyframe et
    leur décalage relatif changerait, ce qui invaliderait justement ce qu'on
    cherche à vérifier.

    Plusieurs fenêtres sont concaténées dans un seul fichier (« + »), pour
    juger début et fin d'affilée.
    """
    cmd = build_mux_command(source, tracks, output)
    parts = ",+".join(
        f"{timecode(s)}-{timecode(s + length)}" for s in sorted(starts)
    )
    # Option globale : elle doit précéder le premier fichier d'entrée
    insert_at = cmd.index("-o")
    return cmd[:insert_at] + ["--split", f"parts:{parts}"] + cmd[insert_at:]


def sample_output_path(source: Path) -> Path:
    """Extrait de contrôle, écrit hors du dossier du film."""
    from . import temporaire
    return temporaire.dossier() / f"{source.stem}_[extrait].mkv"


def mux_output_path(source: Path) -> Path:
    """Chemin de sortie d'un mux sans réencodage (toujours MKV, jamais la source)."""
    stem = stem_sans_groupe(stem_sans_suffixe_produit(source.stem))
    return source.parent / f"{stem}{MUX_SUFFIX}.mkv"


def sortie_mux_libre(source: Path) -> Path:
    """Le nom que le mux d'un fichier (`F3`) écrira : `mux_output_path`,
    numéroté s'il est pris — même règle que la file (`resoudre_sorties`).

    Le mux d'un fichier déjà muxé visait le `.mux-iris.mkv` d'avant :
    mkvmerge le remplaçait, et un arrêt l'effaçait (CR-113). Un nom libre au
    départ est le seul fichier que ce mux peut effacer.
    """
    vise = candidat = mux_output_path(source)
    n = 1
    while candidat.exists():
        n += 1
        candidat = vise.with_name(f"{vise.stem}({n}){vise.suffix}")
    return candidat


# ─── Mux préalable à un encodage ──────────────────────────────────────────────

def needs_premux(tracks: list[ExternalTrack]) -> bool:
    """
    Ces pistes exigent-elles un mux avant l'encodage ?

    ffmpeg absorbe une piste greffée en une passe, décalage compris — mais pas
    un facteur d'étirement : `-itsoffset` ne fait qu'un décalage constant.
    mkvmerge, lui, sait étirer. On lui confie donc la greffe, puis ffmpeg
    encode le résultat.
    """
    return any(t.stretch for t in tracks)


def premux_output_path(source: Path, dossier: Path) -> Path:
    """
    Intermédiaire d'un mux préalable, dans le dossier de sortie de la décision.

    Il pèse le film entier : le dossier temporaire du système, sur le disque
    système, n'a pas 30 Go à prêter, et une coupure les y oubliait sans que
    rien ne les retrouve (CR-28). À côté de la sortie, sous un nom
    d'intermédiaire, il est sur le bon volume et reconnu comme tel (CR-11).
    """
    from .scanner import intermediaire
    return dossier / f"{intermediaire(source.stem, 'premux')}.mkv"


def mkvmerge_reussi(code: int, sortie: Path) -> bool:
    """mkvmerge a-t-il produit une sortie utilisable ?

    Il rend 0 sans remarque, **1 avec des avertissements** — une réplique
    hors d'ordre dans un `.srt` suffit — et une sortie complète, 2 sur une
    erreur. Traiter 1 comme un échec jetait un mux réussi, et après un
    réencodage Dolby Vision, des heures de travail (CR-89).
    """
    return code in (0, 1) and sortie.exists()


# ─── Progression (--gui-mode) ─────────────────────────────────────────────────

_PROGRESS_RE = re.compile(r"^#GUI#progress\s+(\d+)%")
_ERROR_RE    = re.compile(r"^#GUI#error\s+(.*)")


def parse_progress(line: str) -> Optional[int]:
    """Pourcentage d'une ligne `#GUI#progress 42%`, ou None."""
    m = _PROGRESS_RE.match(line.strip())
    return int(m.group(1)) if m else None


def parse_error(line: str) -> Optional[str]:
    """Message d'une ligne `#GUI#error ...`, ou None."""
    m = _ERROR_RE.match(line.strip())
    return m.group(1).strip() if m else None


# ─── Processus de mux ─────────────────────────────────────────────────────────

class MuxProcess:
    """
    Wraps un processus mkvmerge actif.

    mkvmerge écrit sa progression sur stdout (--gui-mode), là où ffmpeg
    utilise stderr : les deux runners ne sont donc pas interchangeables.
    """

    def __init__(self, cmd: list[str]):
        self.cmd = cmd
        self._proc: Optional[subprocess.Popen] = None
        self._errors: list[str] = []

    def start(self) -> None:
        self._proc = subprocess.Popen(
            self.cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        # Voir scanner._ffprobe_json : lire dans l'encodage local
        # tue le thread de lecture dès qu'un nom de fichier en sort.
            encoding="utf-8", errors="replace",
            bufsize=1,
        )

    def iter_progress(self):
        """Itère en retournant (ligne_brute, pourcentage|None)."""
        if self._proc is None or self._proc.stdout is None:
            return
        for raw in self._proc.stdout:
            line = raw.rstrip()
            err = parse_error(line)
            if err:
                self._errors.append(err)
            yield line, parse_progress(line)

    @property
    def errors(self) -> list[str]:
        """Messages #GUI#error rencontrés pendant le mux."""
        return self._errors

    def terminate(self) -> None:
        if self._proc:
            self._proc.terminate()

    @property
    def returncode(self) -> Optional[int]:
        return self._proc.poll() if self._proc else None

    def wait(self) -> int:
        if self._proc is None:
            return -1
        code = self._proc.wait()
        if self._proc.stdout is not None:       # comme EncoderProcess (IE-196)
            self._proc.stdout.close()
        return code

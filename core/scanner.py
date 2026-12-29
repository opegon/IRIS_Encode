"""
core/scanner.py — Analyse des fichiers vidéo via ffprobe.

Retourne des objets VideoInfo complets incluant pistes audio,
sous-titres et profil Dolby Vision.
"""
from __future__ import annotations

import functools
import json
import os
import logging
import re
import stat
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Optional

if TYPE_CHECKING:
    from .bluray import TitreDisque

_log = logging.getLogger("iris_encode.scanner")

# Analyses ffprobe simultanées : le travail est fait par des processus
# externes, l'attente est d'entrée-sortie (un partage réseau surtout). Partagé
# par l'accueil et le mode récursif.
SCAN_WORKERS = 4


# Les flux MPEG (IE-118) : `.ts` des enregistrements TNT et IPTV, `.m2ts` /
# `.mts` des Blu-ray et de l'AVCHD, `.mpg` / `.mpeg` / `.vob` du DVD. Le
# conteneur de sortie n'en dépend pas : il suit la règle commune (§ 8.6).
SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({
    ".mp4", ".avi", ".mkv", ".mov", ".wmv",
    ".flv", ".webm", ".m4v", ".3gp",
    ".ts", ".m2ts", ".mts", ".mpg", ".mpeg", ".vob",
})

# Suffixe du dossier de vignettes que Jellyfin range à côté d'une vidéo
# (`core/annexes.py`) : rien à encoder dedans.
TRICKPLAY = ".trickplay"

# La marque que toute sortie de l'application porte en dernier, précédée de la
# caractéristique qui dit ce que le traitement a fait (`.hevc-iris`,
# `.hdr10-iris`…). Le tiret la détache comme le groupe d'une release, en
# minuscules : plus sobre que l'ancien `.IRIS`, qui n'est plus reconnu (§ 8.7).
#
# La casse compte, à dessein : un titre qui finirait par `-Iris` n'est pas une
# sortie, et le filtre le masquerait sans un mot.
MARQUE_IRIS = "-iris"

# Les sorties qui restent des **entrées** : un collage ou une greffe de pistes
# ne sont pas des encodages, et on les encode ensuite. Le filtre ne doit pas
# les masquer, sans quoi le navigateur les rendrait inutiles.
ENTREES_IRIS = ("mux", "join")

# `(n)` : la numérotation de collision, posée après la marque (`resoudre_sorties`).
_RE_MARQUE_IRIS = re.compile(rf"{re.escape(MARQUE_IRIS)}(?:\(\d+\))?$")
# La caractéristique, elle, se lit sans casse : un `.MUX-iris` écrit avant
# le passage aux minuscules reste une entrée.
_RE_ENTREE_IRIS = re.compile(
    rf"\.(?i:{'|'.join(ENTREES_IRIS)}){re.escape(MARQUE_IRIS)}(?:\(\d+\))?$")


# Les fichiers intermédiaires d'un traitement : `<nom>.iris_<étape>.<ext>`
# (`.iris_titre.mkv`, `.iris_audio.mka`, `.iris_st0.srt`, `.iris_premux.mkv`…).
# Une seule forme, reconnue ici et produite partout : laissé par une coupure,
# un intermédiaire n'est pas une source (CR-11).
_RE_INTERMEDIAIRE = re.compile(r"\.iris_[a-z]+\d*$")


def intermediaire(nom: str, etape: str) -> str:
    """Le nom (sans dossier) d'un intermédiaire de `nom` pour une étape."""
    return f"{nom}.iris_{etape}"


def est_intermediaire(stem: str) -> bool:
    """Ce stem est-il celui d'un fichier intermédiaire de l'application ?"""
    return bool(_RE_INTERMEDIAIRE.search(stem))


def deja_produit(stem: str) -> bool:
    """Ce nom de fichier est-il celui d'une sortie de l'application ?

    La marque est cherchée en **fin** de stem : `Film.hevc-iris (copie)` n'est
    pas une sortie que nous venons d'écrire. Les noms de l'ancien schéma
    (`_[hevc]`, `_[av1]`…) ne sont plus reconnus — ils redeviennent des sources.
    Un intermédiaire laissé par une coupure en est une aussi : grisé, hors de
    `A` (tout cocher) et du mode récursif, il reste visible pour être supprimé
    (CR-11).
    """
    if est_intermediaire(stem):
        return True
    return bool(_RE_MARQUE_IRIS.search(stem)) and not _RE_ENTREE_IRIS.search(stem)


def stem_sans_suffixe_produit(stem: str) -> str:
    """Le stem débarrassé de la marque `-iris` qu'il porte, s'il en porte une.

    Réencoder une sortie ne doit pas empiler les marques : `Film.av1-iris`
    réencodé en HEVC donne `Film.hevc-iris`, pas `Film.av1-iris.hevc-iris`.
    Seule la marque part ici ; la caractéristique qui la précède est une marque
    comme une autre, que `FileDecision._stem_a_jour` réécrit si elle a changé
    (le `AV1` part avec les marques de codec) ou laisse si elle reste vraie.

    La numérotation de collision part avec elle — sans cela un
    `Film.hevc-iris(2)` réencodé redonnerait `Film.hevc-iris(2).hevc-iris`.
    `Film (2)`, la copie que fait Windows, n'est pas touché : le compteur ne
    compte que s'il suit immédiatement la marque.

    Un `.mux-iris` ou un `.join-iris` perd aussi sa marque mais garde `mux` ou
    `join` : ils disent d'où vient le fichier, et l'encodage ne l'efface pas.
    """
    return _RE_MARQUE_IRIS.sub("", stem)


# ─── Ce que le nom du fichier produit annonce ────────────────────────────────
#
# Un nom de release décrit la source : sa définition, son codec, son HDR, son
# audio. Le fichier produit n'a plus forcément ces propriétés, et c'est le nom
# — pas le conteneur — que l'utilisateur lit pour choisir. Les fonctions qui
# suivent réécrivent ces marques une à une (§ 8.7).


def _motif_marque(jeton: str) -> str:
    """Le motif d'une marque telle qu'un nom de fichier l'écrit.

    Un nom de release remplace les espaces d'un format par le séparateur qu'il
    s'est choisi : « DTS-HD MA » s'y écrit `DTS-HD.MA`, `DTS-HD-MA` ou
    `DTS HD MA`. Les espaces et tirets du jeton acceptent donc n'importe quel
    séparateur, ou aucun.
    """
    return r"[ ._-]?".join(re.escape(p) for p in re.split(r"[ -]", jeton))


# Une disposition de canaux collée à la marque qui la précède : `DTS5.1`.
_DISPOSITION = r"[1-9]\.[0-9](?![0-9])"


def colle_a_une_disposition(m: re.Match) -> bool:
    """La marque trouvée est-elle suivie, sans séparateur, d'une disposition ?"""
    return not m.group("apres") and re.match(_DISPOSITION, m.string[m.end():]) is not None


@functools.cache
def _re_marques(jetons: tuple[str, ...]) -> re.Pattern:
    """Le motif qui reconnaît l'une de ces marques dans un stem.

    Trois précautions, chacune payée par un nom cassé :

    - **le plus long d'abord** — sans quoi `DTS` l'emporterait sur `DTS-HD MA`
      et laisserait un `.MA` orphelin ;
    - **mot entier** — le `AV1` de `AV1ator`, le `DD` de `ADD` n'annoncent
      rien. Un `+` compte comme la fin d'une marque, sinon `HDR10+` perdrait
      son `HDR10` et garderait son `+` ;
    - **la paire de crochets ou de parenthèses part avec la marque**, sans
      quoi retirer le `hevc` de `Film [hevc]` laisserait un `[]` vide.

    Une marque collée à une disposition de canaux (`DTS5.1`, `TrueHD7.1`,
    `DDP5.1`) en reste une : le nom gardait sinon la famille de la source
    (CR-10). `colle_a_une_disposition` le dit à ceux qui la remplacent.

    La ponctuation qui entoure la marque est capturée avec elle : elle doit se
    recoller quand la marque disparaît.
    """
    alt = "|".join(_motif_marque(j) for j in sorted(jetons, key=len, reverse=True))
    return re.compile(
        rf"(?P<avant>[ ._-]*)"
        rf"(?:(?P<ouvre>[\[(])(?:{alt})[\])]"
        rf"|(?<![0-9A-Za-z])(?:{alt})(?:(?![0-9A-Za-z+])|(?={_DISPOSITION})))"
        rf"(?P<apres>[ ._-]*)",
        re.IGNORECASE,
    )


def porte_marque(stem: str, jetons: tuple[str, ...]) -> bool:
    """Le stem porte-t-il l'une de ces marques, prise comme mot entier ?"""
    return bool(_re_marques(jetons).search(stem))


def stem_marques_retirees(stem: str, jetons: tuple[str, ...]) -> str:
    """Le stem privé de ces marques, ponctuation recollée.

    `Film.1080p.x265-GROUP` doit donner `Film.1080p-GROUP`, pas
    `Film.1080p.-GROUP`, et une marque en tête ne doit pas laisser un
    séparateur devant le titre.

    Un nom qui ne serait fait que de marques est rendu tel quel : mieux vaut
    un nom redondant qu'un fichier nommé par son seul suffixe.
    """
    # Une marque collée à sa disposition (`.DTS5.1`) laisse son séparateur
    # devant elle : `.5.1`, pas `5.1` soudé au mot précédent.
    sans = _re_marques(jetons).sub(
        lambda m: m.group("avant") if colle_a_une_disposition(m)
        else (m.group("apres") if m.group("avant") else ""), stem)
    if sans == stem:
        return stem
    # Deux marques en fin de nom laissent le séparateur de la première, qui
    # attendait le texte que la seconde vient d'emporter : `Film.DV.HDR10`
    # rendait `Film.` — un nom que rien ne finit.
    sans = sans.strip(" ._-")
    return sans or stem


def stem_marques_remplacees(stem: str, jetons: tuple[str, ...],
                            remplacement: str) -> str:
    """Le stem dont ces marques annoncent la sortie, non la source.

    La ponctuation et les crochets éventuels sont conservés — la marque
    change, pas la structure du nom. Seule la première marque est remplacée,
    les suivantes partent : `DV.HDR10` ramené en HDR10 donne `HDR10`, pas
    `HDR10.HDR10`, et `Film 4K DV 2160p` ramené en 1080p donne `Film 1080p DV`,
    pas `Film 1080p DV 1080p` — le nom ne dit la définition qu'une fois.
    """
    vues = 0

    def _sub(m: re.Match) -> str:
        nonlocal vues
        vues += 1
        if vues > 1:
            return m.group("apres") if m.group("avant") else ""
        if m.group("ouvre"):
            ferme = "]" if m.group("ouvre") == "[" else ")"
            return f"{m['avant']}{m['ouvre']}{remplacement}{ferme}{m['apres']}"
        # `TrueHD7.1` → `E-AC3.7.1` : collé, `E-AC37.1` ne se lirait plus, et
        # la disposition ne se remplacerait pas ensuite (CR-10).
        if colle_a_une_disposition(m):
            return f"{m['avant']}{remplacement}."
        return f"{m['avant']}{remplacement}{m['apres']}"

    ecrit = _re_marques(jetons).sub(_sub, stem)
    if vues > 1:
        # Une marque retirée en fin de nom laisse le séparateur qui l'attendait,
        # comme dans `stem_marques_retirees`.
        ecrit = ecrit.rstrip(" ._-")
    double = re.escape(remplacement)
    return re.sub(rf"{double}(?:[ ._-]+{double})+", remplacement, ecrit,
                  flags=re.IGNORECASE)


# Les marques d'une source 4K. `Light` suit le `4K` avec ou sans séparateur
# selon les releases — c'est la marque entière qui part. `UHD` en est une
# aussi : `2160p.UHD.BluRay` disait deux fois la définition, et n'en corriger
# qu'une laissait le nom à moitié faux.
JETONS_RESOLUTION_4K = ("2160p", "4k light", "4k", "uhd")

# Les marques de codec vidéo. `H.264` s'écrit avec ou sans point selon les
# conventions ; `HEVC` est celle que nous écrivons nous-mêmes.
JETONS_CODEC_VIDEO = ("x264", "x265", "h.264", "h264", "h.265", "h265",
                      "hevc", "av1", "vp9")


def stem_resolution_ramenee(stem: str, cible: str) -> str:
    """Le stem dont la marque de résolution annonce la sortie, non la source.

    Un `Film.2160p.BluRay` réencodé en 1080p gardait `2160p` dans son nom : le
    fichier promettait une définition qu'il n'a plus, et deux fichiers de
    définitions différentes se lisaient pareil dans une médiathèque.

    Ne sont reconnues que les marques d'une source 4K — `2160p`, `4K`,
    `4KLight`, `UHD` — et seulement prises comme mot entier : le `4K` de `H4K`
    ou le `2160` de `3840x2160` ne disent pas une résolution de release.

    Un nom qui en porte deux à la suite n'en garde qu'une : `2160p.UHD.BluRay`
    donne `1080p.BluRay`, la fusion des marques voisines devenues identiques
    étant faite par `stem_marques_remplacees()`.
    """
    return stem_marques_remplacees(stem, JETONS_RESOLUTION_4K, cible)


# Les marques d'une définition inférieure au 1080p, que la super-résolution
# remplace (IE-169).
JETONS_DEFINITION_SD = ("720p", "576p", "576i", "540p", "480p", "480i",
                        "360p", "240p")
MARQUE_AGRANDI = "upscaled"


def stem_agrandi(stem: str, palier: int) -> str:
    """Le stem d'un fichier agrandi par super-résolution (D21 de la note).

    La marque de définition de la source devient celle du palier atteint,
    suivie de `upscaled` : `Film.720p.BluRay` donne `Film.1080p.upscaled.BluRay`.
    Radarr et Sonarr ne prennent pas ainsi un agrandissement pour un vrai
    1080p. Un nom sans marque de définition la reçoit à la fin :
    `Cactus.Jack` donne `Cactus.Jack.1080p.upscaled`. Un nom écrit avec des
    espaces et sans point garde son style : `Cactus Jack 1080p upscaled`. Une
    source déjà marquée `upscaled` ne la reçoit pas deux fois.
    """
    stem = stem_marques_retirees(stem, (MARQUE_AGRANDI,))
    sep = " " if " " in stem and "." not in stem else "."
    cible = f"{palier}p{sep}{MARQUE_AGRANDI}"
    ecrit = stem_marques_remplacees(stem, JETONS_DEFINITION_SD, cible)
    return ecrit if ecrit != stem else f"{stem}{sep}{cible}"


def stem_sans_marque_codec(stem: str) -> str:
    """Le stem débarrassé des marques de codec vidéo qu'il porte.

    Un `Film.1080p.x264` réencodé en HEVC ressortait `Film.1080p.x264.hevc-iris` :
    le nom annonçait deux codecs, dont un que le fichier n'a plus. C'est le
    suffixe produit qui dit le codec de sortie ; les marques de la source n'ont
    plus rien à annoncer, y compris quand elles tombent juste — un `x265` gardé
    à côté de `.hevc-iris` répète la même chose deux fois.

    Sont reconnues `x264`, `x265`, `H264`, `H265` (avec ou sans point), `HEVC`,
    `AV1` et `VP9`.
    """
    return stem_marques_retirees(stem, JETONS_CODEC_VIDEO)


# Les marques qui font d'un nom un nom de release. Elles ne servent qu'à
# reconnaître un tel nom avant d'en retirer le groupe (`stem_sans_groupe`) :
# hors de ce contexte, « - Sous-titre » est une partie du titre.
JETONS_RELEASE = JETONS_RESOLUTION_4K + JETONS_CODEC_VIDEO + (
    "1080p", "720p", "576p", "480p",
    "dolby vision", "dovi", "dv", "hdr10+", "hdr10", "hdr", "10 bits", "10 bit",
    "truehd", "true-hd", "dts-hd ma", "dts-hd", "dts-x", "dts", "dd+", "ddp",
    "e-ac3", "ac3", "atmos", "flac", "aac",
    "multi", "vff", "vf2", "vfq", "vof", "vostfr", "french", "truefrench",
    "bluray", "web-dl", "webrip", "remux", "hdlight", "bdrip", "hdtv",
)

# Le dernier terme d'un nom, détaché par un tiret : `x265-GROUPE`,
# `1080p - GROUPE`. Un mot seul — sans espace, point ni crochet.
_RE_GROUPE = re.compile(r"\s*-\s*(?P<groupe>[^\s.\-\[\](){}]+)$")


def stem_sans_groupe(stem: str) -> str:
    """Le stem privé du groupe de release qui le termine.

    `Film.1080p.x265-GROUPE` et `Film 1080p - GROUPE` donnent `Film.1080p.x265`
    et `Film 1080p` : le groupe signait la source, pas le fichier produit.

    Trois gardes, car un tiret final n'annonce pas toujours un groupe :

    - le reste du nom porte une **marque de release** — sans elle, `Spider-Man`
      ou `Titre - Sous-titre` sont des titres ;
    - le dernier terme n'est pas **lui-même une marque**, ni un morceau de
      marque : `Film.1080p-x265`, `Film.DTS-HD`, `Film.WEB-DL` le gardent ;
    - un nom qui ne serait plus rien est rendu tel quel.
    """
    m = _RE_GROUPE.search(stem)
    if not m:
        return stem
    debut = m.start("groupe")
    for marque in _re_marques(JETONS_RELEASE).finditer(stem):
        if marque.end("avant") <= debut < marque.start("apres"):
            return stem
    reste = stem[: m.start()].rstrip(" ._-")
    if not reste or not porte_marque(reste, JETONS_RELEASE):
        return stem
    return reste


# Des noms de codec ffprobe (`codec_name`) : « dts-hd ma » et « dtshd », qu'il
# ne rend jamais, n'y sont plus (CR-144) — le DTS sans perte se lit au profil.
_LOSSLESS_CODECS = frozenset({"truehd", "mlp", "flac"})
# Le PCM porte une douzaine de noms ffprobe (`pcm_s16le`, `pcm_bluray`…) :
# un préfixe. Sans lui, un concert en FLAC ou en PCM était transcodé même
# avec `preserve_hd_audio`.
_PREFIXE_PCM = "pcm"
# ffprobe nomme toutes les variantes DTS « dts » et met la famille dans
# `profile` : « DTS », « DTS-ES », « DTS-HD HR », « DTS-HD MA ». Sans lire le
# profil, un DTS-HD MA passe pour un DTS ordinaire.
# Les profils DTS sans perte : « DTS-HD MA » et ses variantes objet, que
# ffmpeg écrit « DTS-HD MA + DTS:X » et « DTS-HD MA + DTS:X IMAX ». Comparé à
# l'égalité, le troisième passait pour avec perte : `preserve_hd_audio` le
# transcodait et la sortie partait en MP4 (CR-09). Un préfixe, ici seulement.
_PREFIXE_DTS_SANS_PERTE = "dts-hd ma"
# Familles qu'aucun lecteur de fichier grand public ne prend en charge : c'est
# sur elles que porte le transcodage au débit de la source.
_HD_AUDIO_CODECS = frozenset({"truehd", "mlp", "dts"})


def channel_layout_label(channels: int) -> str:
    """Nombre de canaux → « 5.1 », « 7.1 »… Utilisé aussi par la décision,
    qui doit nommer la disposition de sortie après un repli."""
    if channels == 1:  return "1.0"
    if channels == 2:  return "2.0"
    if channels == 6:  return "5.1"
    if channels == 8:  return "7.1"
    return f"{channels}ch"
# `dvb_subtitle` : les sous-titres en images de la TNT (IE-119), traités comme
# un PGS — Matroska obligatoire, écartés s'ils sont doublés par un texte.
_IMAGE_SUB_CODECS = frozenset({"hdmv_pgs_subtitle", "dvd_subtitle", "dvdsub", "pgssub",
                               "dvb_subtitle"})

# Ce qu'aucun conteneur de sortie ne porte : le télétexte de la TNT. Il se
# décoderait en texte avec libzvbi, absent du ffmpeg de `bin/` ; il est écarté,
# toujours, et le dire suffit (IE-119).
_SOUS_TITRES_NON_PORTABLES = frozenset({"dvb_teletext"})

# Les conteneurs où mkvmerge sait des langues que ffprobe ignore : celles d'un
# Blu-ray sont dans le `.clpi` voisin du `.m2ts` (IE-119, wiki disques-optiques).
_EXTENSIONS_CLPI = frozenset({".m2ts", ".mts"})

# ISO 639-2 a deux jeux de codes pour vingt langues : un bibliographique (fre,
# ger, dut…) et un terminologique (fra, deu, nld…). Les deux désignent la même
# langue, et les conteneurs emploient l'un ou l'autre sans règle — un même
# fichier peut mêler les deux. Comparer les chaînes brutes fait donc échouer
# `audio_languages = ["fre"]` sur une piste étiquetée « fra », qui disparaît du
# fichier produit sans un mot.
_LANG_TERMINOLOGIQUES: dict[str, str] = {
    "sqi": "alb", "hye": "arm", "eus": "baq", "mya": "bur", "zho": "chi",
    "ces": "cze", "nld": "dut", "fra": "fre", "kat": "geo", "deu": "ger",
    "ell": "gre", "isl": "ice", "mkd": "mac", "mri": "mao", "msa": "may",
    "fas": "per", "ron": "rum", "slk": "slo", "bod": "tib", "cym": "wel",
}


def normalize_language(code: str) -> str:
    """Ramène un code ISO 639-2 à sa forme bibliographique, pour comparaison.

    Ne sert qu'à comparer : l'affichage garde ce que le fichier déclare.
    """
    c = (code or "").strip().lower()
    return _LANG_TERMINOLOGIQUES.get(c, c)


def same_language(a: str, b: str) -> bool:
    """Deux codes désignent-ils la même langue ? « fra » et « fre », oui."""
    return bool(a) and normalize_language(a) == normalize_language(b)
_COPY_COMPAT_CODECS = frozenset({"aac", "ac3", "eac3"})

# Chemin de ffprobe. Le preflight installe les binaires dans ./bin/ sans
# toucher au PATH : les appeler par leur nom nu fait echouer tout scan sur une
# installation neuve, et chaque fichier est alors ecarte comme illisible.
_ffprobe_path: str = "ffprobe"


def set_ffprobe_path(path: str) -> None:
    """Précise l'exécutable ffprobe à utiliser (défaut : `ffprobe` du PATH)."""
    global _ffprobe_path
    _ffprobe_path = path


# ─── Modèles ──────────────────────────────────────────────────────────────────

@dataclass
class AudioTrack:
    index:    int
    codec:    str
    channels: int
    language: str   # ISO 639-2 ou ""
    title:    str
    bitrate:  int   # bps, 0 si inconnu
    profile:  str = ""   # « DTS-HD MA », « Dolby Digital Plus + Atmos »…
    # Identifiant du flux dans un flux de transport (PID), None ailleurs. Deux
    # pistes de même PID sont une TrueHD et son cœur AC-3 (IE-119).
    pid:      int | None = None
    # Langue venue d'ailleurs que du flux (mkvmerge, `.clpi`) : ffmpeg ne la
    # recopiera pas, l'encodeur doit l'écrire (IE-119).
    langue_completee: bool = False
    sample_rate: int = 0     # Hz, 0 si inconnu — la jonction le compare (CR-30)
    bits:     int = 0        # profondeur d'un PCM, 0 si inconnue (CR-05)

    @property
    def channel_layout(self) -> str:
        return channel_layout_label(self.channels)

    @property
    def is_lossless(self) -> bool:
        codec = self.codec.lower()
        if codec in _LOSSLESS_CODECS or codec.startswith(_PREFIXE_PCM):
            return True
        return self.profile.lower().startswith(_PREFIXE_DTS_SANS_PERTE)

    @property
    def is_hd_audio(self) -> bool:
        """TrueHD ou DTS, toutes variantes — les formats que le transcodage
        au débit de la source vise (voir `audio_hd_codec` dans un profil)."""
        return self.codec.lower() in _HD_AUDIO_CODECS

    @property
    def is_copy_compat(self) -> bool:
        return self.codec.lower() in _COPY_COMPAT_CODECS

    def display(self) -> str:
        lang = self.language or "?"
        return f"{self.codec} {self.channel_layout} {lang}"


@dataclass
class SubtitleTrack:
    index:    int
    codec:    str
    language: str
    # Le nom déclaré dans le conteneur. Il était lu puis jeté : six pistes
    # « Français (France) », « (forced) », « (SDH) », « (Canada) »… ne se
    # distinguent que par lui, et l'application ne savait pas le dire.
    title:    str = ""
    # Drapeau « forced » du conteneur. Beaucoup de rips ne le posent pas et
    # l'écrivent dans le titre (« FR Forced ») : les deux valent.
    forced:   bool = False
    # Drapeau « par défaut ». Lu pour qu'une piste réécrite à part le garde
    # (`core/sous_titres.py`) : recopiée depuis la source, elle l'emporte seule.
    default:  bool = False
    pid:      int | None = None   # voir AudioTrack.pid
    langue_completee: bool = False  # voir AudioTrack.langue_completee
    # WebVTT rangé par mkvmerge sous `S_TEXT/WEBVTT`, que ffmpeg ne lit pas
    # (`codec_name=unknown`) : son SRT se reconstruit depuis les paquets
    # (`sous_titres.ecrire_srt_webvtt_brut`), aucune commande ffmpeg ne doit
    # la lire directement.
    brut:     bool = False

    @property
    def is_image_based(self) -> bool:
        return self.codec.lower() in _IMAGE_SUB_CODECS

    @property
    def portable(self) -> bool:
        """Un conteneur de sortie sait-il porter cette piste ?"""
        return self.codec.lower() not in _SOUS_TITRES_NON_PORTABLES

    @property
    def is_forced(self) -> bool:
        titre = self.title.lower()
        return self.forced or "forced" in titre or "forcé" in titre

    @property
    def nom_sortie(self) -> str:
        """Le nom écrit sur la sortie : celui de la piste, ou à défaut sa
        langue (IE-230)."""
        from .noms_pistes import nom_sous_titre
        return self.title or nom_sous_titre(self.language, self.forced)


@dataclass
class VideoInfo:
    path:            Path
    width:           int
    height:          int
    bitrate:         int          # bps
    codec:           str
    duration:        float        # secondes
    frame_count:     int          # 0 si inconnu
    dv_profile:      Optional[int]
    audio_tracks:    list[AudioTrack]    = field(default_factory=list)
    subtitle_tracks: list[SubtitleTrack] = field(default_factory=list)
    # Compatibilité de la couche de base d'un profil 8 : 1 = HDR10, 2 = SDR,
    # 4 = HLG. C'est elle qui distingue un 8.1 d'un 8.4, et elle seule dit si
    # retirer le RPU laisse une image juste.
    dv_bl_compat:    Optional[int]       = None
    color_transfer:  str                 = ""
    # Matrice, primaires et plage déclarées (`color_space`, `color_primaries`,
    # `color_range`), « » si le flux ne dit rien. La super-résolution les
    # déclare à libplacebo, qui sinon les devine d'après la définition (IE-168).
    color_space:     str                 = ""
    color_primaries: str                 = ""
    color_range:     str                 = ""
    frame_rate:      str                 = ""    # "24/1", "24000/1001"…
    # `frame_rate` est mesurée : celle que déclare le fichier est fausse
    # (IE-209). L'encodage doit alors l'imposer, ffmpeg lirait la fausse.
    cadence_corrigee: bool               = False
    # Ordre des trames déclaré par le flux : « progressive », « tt », « bb »,
    # « tb », « bt », ou « » s'il ne dit rien (IE-122).
    field_order:     str                 = ""
    # Forme des pixels (`sample_aspect_ratio`) : « 32:27 » pour un DVD 16:9
    # NTSC, « 1:1 » ou « » pour des pixels carrés (CR-14).
    sar:             str                 = ""
    # SAR retenu pour une source SD qui n'en déclare pas (IE-173) : celui de
    # l'hypothèse estimée à l'analyse, puis celui que l'utilisateur choisit.
    # « » sinon. Il prime sur `sar` partout où l'image est recalculée.
    sar_impose:      str                 = ""
    # L'estimation qui l'a proposé (`sar.Estimation`), None hors doute.
    sar_estimation:  Optional[Any]       = None
    # Le SAR imposé a été choisi par l'utilisateur, pas seulement estimé.
    sar_confirme:    bool                = False
    # Nature de l'entrelacement mesurée sur l'image (`entrelacement.Analyse`,
    # IE-174) : sources SD seulement, None sinon ou si la mesure a échoué.
    entrelacement:   Optional[Any]       = None
    # La mesure a été tentée (ou n'avait pas lieu d'être) : None ci-dessus
    # vaut alors « rien de mesuré », pas « pas encore mesuré ».
    entrelacement_lu: bool               = False
    # Format de pixels du flux (`pix_fmt`) : « yuv420p10le »… « » si inconnu.
    # Il dit si le décodeur Quick Sync sait lire la source (IE-147).
    pix_fmt:         str                 = ""
    # Décodeur à imposer à ffmpeg (`-c:v` avant `-i`) quand le conteneur ne
    # nomme pas le codec : « hevc » pour un AVI au fourcc nul. « » sinon.
    decodeur:        str                 = ""
    # HEVC dont l'en-tête du conteneur (`hvcC`, CodecPrivate) ne porte aucun
    # VPS/SPS/PPS : ils ne sont que dans le flux (IE-205). Recopié en MP4
    # `hvc1`, un tel flux sortait avec une `hvcC` vide, illisible partout.
    parametres_hors_entete: bool         = False
    # ── Métadonnées Dolby Vision enrichies (dovi_tool, optionnel) ────────────
    dv_subprofile:   Optional[str]              = None   # "5", "7.06", "8.1"…
    hdr10_master_display: Optional[str]         = None   # G(...)B(...)R(...)WP(...)L(...)
    hdr10_max_cll:        Optional[tuple[int, int]] = None  # (MaxCLL, MaxFALL)
    # Titre d'un Blu-ray (IE-120) : `path` est alors sa playlist `.mpls`, qui
    # l'identifie dans le navigateur, et `lecture` le fichier que lisent les
    # outils.
    titre: Optional["TitreDisque"] = None

    # ── Propriétés dérivées ──────────────────────────────────────────────────

    @property
    def pixels_non_carres(self) -> bool:
        """Source anamorphique (DVD, TNT SD, HDV) : Jellyfin transcode toute
        vidéo dont les pixels ne sont pas carrés."""
        num, _sep, den = self.sar_effectif.partition(":")
        return (num.isdigit() and den.isdigit() and int(num) > 0 and int(den) > 0
                and num != den)

    @property
    def largeur_affichee(self) -> int:
        """La largeur à l'écran, en pixels carrés."""
        if not self.pixels_non_carres:
            return self.width
        num, _sep, den = self.sar_effectif.partition(":")
        return self.width * int(num) // int(den)

    @property
    def sar_effectif(self) -> str:
        """Le SAR imposé (IE-173) s'il y en a un, sinon celui du flux."""
        return self.sar_impose or self.sar

    @property
    def lecture(self) -> Path:
        """Le fichier que lisent ffmpeg, mkvmerge et mpv : la source, ou le
        premier clip d'un titre de disque — le seul, le plus souvent. Un titre
        de plusieurs clips est assemblé avant l'encodage (`encode_source`)."""
        return self.titre.clips[0] if self.titre else self.path

    @property
    def dossier(self) -> Path:
        """Où la sortie s'écrit par défaut : à côté de la source, ou à côté
        du dossier `BDMV` d'un disque ou de son `.iso`, jamais dedans."""
        return self.titre.dossier if self.titre else self.path.parent

    @property
    def taille(self) -> int:
        """Octets de la source — les clips d'un titre de disque. OSError si
        elle ne se lit pas."""
        return self.titre.taille if self.titre else self.path.stat().st_size

    @property
    def stem_sortie(self) -> str:
        """Le nom dont part celui de la sortie."""
        return self.titre.nom_sortie if self.titre else self.path.stem

    @property
    def kbps(self) -> int:
        return self.bitrate // 1000

    @property
    def entrelace(self) -> bool:
        """Le flux se déclare-t-il entrelacé ? Les marqueurs seulement : une
        source qui se dit progressive l'est pour l'application (IE-122)."""
        return self.field_order in ("tt", "bb", "tb", "bt")

    @property
    def is_4k(self) -> bool:
        """Vrai pour une source 4K, recadrée comprise.

        Un film scope recadré sort en 3832x1600 : ni ses 3840 de large ni ses
        2160 de haut. Exiger l'une des deux le faisait passer pour un 1080p,
        gardé tel quel et nommé `2160p`. Les seuils sont ceux du « presque
        1080p » (`near_1080p_min_*`) ramenés à l'échelle : 5/6 de la largeur,
        ~4/5 de la hauteur — hors de portée de toute source HD, 2K DCI compris.

        Jugé sur le grand et le petit côté, pas sur la largeur et la hauteur :
        une vidéo verticale 1080×1920 (téléphone, Short) n'est pas de la 4K
        (CR-114). Pour une image plus large que haute, rien ne change.
        """
        grand, petit = max(self.width, self.height), min(self.width, self.height)
        return grand >= 3200 or petit >= 1700

    @property
    def is_hdr(self) -> bool:
        """Vrai si la courbe de transfert est PQ ou HLG."""
        return self.color_transfer in ("smpte2084", "arib-std-b67")

    @property
    def can_strip_dv(self) -> bool:
        """Vrai si retirer le RPU laisse un HDR10 valide, sans réencodage.

        Profil 8.1 : la couche de base *est* du HDR10, le RPU n'est qu'un jeu
        de NAL en plus. Profil 7 : couche de base HDR10 également, et
        dovi_tool retire en même temps la couche d'amélioration.
        Profil 5 (couche de base IPT-PQ) et 8.4 (couche de base HLG) sont
        exclus : leur retirer le RPU ne donne pas du HDR10.
        """
        if self.dv_profile == 7:
            return True
        return self.dv_profile == 8 and self.dv_bl_compat == 1

    @property
    def dv_label(self) -> str:
        if self.dv_profile is None:
            return "—"
        if self.dv_profile == 8 and self.dv_bl_compat in (1, 2, 4):
            return f"DV:P8.{self.dv_bl_compat}"
        return f"DV:P{self.dv_profile}"


# ─── Helpers ffprobe ──────────────────────────────────────────────────────────

def _ffprobe_json(args: list[str], outil: str | None = None) -> dict:
    # `-v quiet` pour l'outil DVD : libdvdread signale en erreur ce qui n'en
    # est pas (« Zero check failed », mesuré), et le code de retour suffit.
    niveau = "quiet" if outil else "error"
    cmd = [outil or _ffprobe_path, "-v", niveau, "-print_format", "json"] + args
    # ffprobe, ffmpeg et mkvmerge écrivent en UTF-8. Les lire avec l'encodage
    # local — cp1252 sur un Windows français — fait mourir le thread de lecture
    # de subprocess dès qu'un titre ou un nom de fichier sort de cette table :
    # l'exception n'y remonte pas, `stdout` vaut None, et le fichier est écarté
    # comme illisible. Vu sur un WebM dont un tag portait « ❤️ ».
    r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe: {r.stderr.strip()}")
    return json.loads(r.stdout)


def _pid(stream: dict) -> int | None:
    """Le PID d'un flux de transport : ffprobe le donne en `id` (« 0x1101 »)."""
    try:
        return int(stream["id"], 16)
    except (KeyError, TypeError, ValueError):
        return None


def _langue_connue(code: str) -> bool:
    """Une langue dite, pas « und » ni rien."""
    return normalize_language(code) not in ("", "und")


def _completer_langues(path: Path, pistes: list) -> None:
    """Complète par mkvmerge les langues que ffprobe n'a pas lues.

    Sur un `.m2ts` de Blu-ray, ffprobe n'en donne aucune ; mkvmerge les lit
    dans le `.clpi` du disque (mesuré le 2026-10-08, 0,7 s sur 18 Go). Les
    pistes se retrouvent par **PID**, pas par rang : une TrueHD et son cœur
    AC-3 partagent le leur, et en reçoivent la même langue. Sans mkvmerge, ou
    s'il échoue, rien ne change. Une langue déjà lue n'est jamais remplacée.
    """
    if all(_langue_connue(p.language) for p in pistes):
        return
    from .muxer import identify
    par_pid = {t.number: t.language for t in identify(path)
               if t.number is not None and _langue_connue(t.language)}
    for piste in pistes:
        if not _langue_connue(piste.language) and piste.pid in par_pid:
            piste.language = par_pid[piste.pid]
            piste.langue_completee = True


def _safe_int(val: Any, default: int = 0) -> int:
    try:
        return int(val)
    except (TypeError, ValueError):
        return default


def _safe_float(val: Any, default: float = 0.0) -> float:
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


# ─── Détection Dolby Vision ───────────────────────────────────────────────────

def _video_bitrate(vid: dict, streams: list, fmt: dict) -> int:
    """Débit du flux vidéo seul, en bps. 0 si vraiment introuvable.

    Un flux vidéo de Matroska n'annonce presque jamais de `bit_rate` : ffprobe
    rend `N/A` et la seule valeur restante est celle du conteneur — vidéo,
    audio et sous-titres confondus. La comparer à un débit vidéo cible fausse
    la décision dans le sens du réencodage, d'autant plus que les pistes sont
    grosses : sur un film porteur d'un TrueHD, l'écart dépasse 40 %.

    Trois sources, dans l'ordre : le `bit_rate` du flux, le tag `BPS` que pose
    mkvmerge, puis le débit du conteneur **moins celui des autres pistes**.

    Le tag `BPS` n'est exact que si mkvmerge a écrit le fichier en dernier :
    ffmpeg le recopie tel quel quand il réencode. Un HEVC tiré d'une source
    H264 à 4 691k portait encore ses 4 691k dans un fichier qui n'en faisait
    que 2 554k en tout — et repartait en réencodage. Un tag qui dépasse le
    débit du fichier entier est donc écarté.
    """
    direct = _safe_int(vid.get("bit_rate"))
    if direct > 0:
        return direct

    total = _safe_int(fmt.get("bit_rate"))
    tags  = {k.lower(): v for k, v in vid.get("tags", {}).items()}
    bps   = _safe_int(tags.get("bps"))
    if bps > 0 and not 0 < total < bps:
        return bps

    if total <= 0:
        return 0

    # Soustraction : chaque piste non vidéo retire sa part. Une piste dont le
    # débit reste inconnu ne retire rien — le résultat penche alors du côté
    # prudent, celui du réencodage.
    autres = 0
    for s in streams:
        if s is vid or s.get("codec_type") == "video":
            continue
        autres += _audio_bitrate(s, s.get("tags", {}))
    reste = total - autres
    return reste if reste > 0 else total


def _audio_bitrate(stream: dict, tags: dict) -> int:
    """Débit réel d'une piste audio, en bps, 0 si vraiment introuvable.

    Un flux TrueHD ou DTS-HD MA n'annonce pas de `bit_rate` : ffprobe rend
    `N/A`. mkvmerge, lui, écrit des tags de statistiques à chaque piste — le
    débit y est exact, mesuré sur le fichier entier. Sans eux, il reste le
    quotient octets/durée, qui vaut mieux qu'un zéro.
    """
    direct = _safe_int(stream.get("bit_rate"))
    if direct > 0:
        return direct

    # Les tags Matroska sont sensibles à la casse selon le mux : BPS, bps…
    lower = {k.lower(): v for k, v in tags.items()}
    bps   = _safe_int(lower.get("bps"))
    if bps > 0:
        return bps

    octets = _safe_int(lower.get("number_of_bytes"))
    duree  = _duration_tag(str(lower.get("duration", "")))
    if octets > 0 and duree > 0:
        return int(octets * 8 / duree)
    return 0


def _duration_tag(raw: str) -> float:
    """« 03:35:23.203000000 » → secondes. 0.0 si illisible."""
    parts = raw.split(":")
    if len(parts) != 3:
        return 0.0
    try:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    except ValueError:
        return 0.0


def _duree_image_et_son(streams: list[dict], conteneur: float,
                        path: Optional[Path] = None) -> float:
    """La durée de l'image et du son, sans les sous-titres (IE-211).

    Celle du conteneur est celle de sa piste la plus longue : un sous-titre
    qui finit après l'image l'allonge. Une sortie MP4, dont la durée ne compte
    que l'image et le son, était alors jugée écourtée et effacée. La durée
    d'une piste se lit dans ffprobe (MP4) ou dans l'étiquette `DURATION`
    (Matroska) ; aucune lisible, et c'est la fin des paquets d'image et de son
    qui se mesure (`_fin_image_et_son`, IE-215), s'il y a d'autres pistes pour
    allonger le conteneur. Rien de lisible, ou plus long que le conteneur, et
    c'est celle du conteneur qui reste.
    """
    durees = []
    for s in streams:
        if s.get("codec_type") not in ("video", "audio"):
            continue
        tags = {k.lower(): v for k, v in (s.get("tags") or {}).items()}
        d = (_safe_float(s.get("duration"))
             or _duration_tag(str(tags.get("duration", ""))))
        if d > 0:
            durees.append(d)
    if (not durees and path is not None and conteneur > 0
            and any(s.get("codec_type") not in ("video", "audio") for s in streams)):
        mesure = _fin_image_et_son(path, streams, conteneur)
        if mesure > 0:
            durees.append(mesure)
    if durees and max(durees) < conteneur:
        return max(durees)
    return conteneur


# Fenêtre lue à rebours depuis la fin, et recul maximal : les sous-titres
# relevés finissaient d'une à sept minutes après l'image (IE-211, IE-215).
_FENETRE_FIN_S = 60
_RECUL_MAX_S = 1200


def _fin_image_et_son(path: Path, streams: list[dict], conteneur: float) -> float:
    """La fin du dernier paquet d'image ou de son, 0.0 si introuvable (IE-215).

    Genius S01E10 (release CiELOS) ne porte aucune étiquette `DURATION` :
    image et son finissent à 3 004 s, un sous-titre à 3 216 s. Des fenêtres
    d'une minute, lues à rebours depuis la fin du conteneur, s'arrêtent à la
    première qui contient un paquet d'image ou de son : aucune plus tardive
    n'en a.
    """
    av = {_safe_int(s.get("index"), -1) for s in streams
          if s.get("codec_type") in ("video", "audio")}
    debut = conteneur
    try:
        while debut > 0 and conteneur - debut < _RECUL_MAX_S:
            debut = max(0.0, debut - _FENETRE_FIN_S)
            data = _ffprobe_json([
                "-show_entries", "packet=stream_index,pts_time,duration_time",
                # Fin absolue : ffprobe recule à l'image clé qui précède `debut`,
                # et compterait de là une longueur relative (`%+60`). La fin du
                # fichier n'était alors pas lue (IE-219).
                "-read_intervals", f"{debut:.3f}%{debut + _FENETRE_FIN_S:.3f}",
                str(path)])
            fins = [_safe_float(p.get("pts_time")) + _safe_float(p.get("duration_time"))
                    for p in data.get("packets", [])
                    if _safe_int(p.get("stream_index"), -1) in av
                    and "pts_time" in p]
            if fins:
                return max(fins)
    except Exception as err:
        _log.debug("end of picture and sound not measured for %s (%s)", path, err)
    return 0.0


# Au-delà, une cadence déclarée se vérifie (IE-209) : sur 135 sources réelles,
# aucune juste ne dépasse 60 i/s, la seule fausse en annonce 200.
_CADENCE_DOUTEUSE = 60.5
_CADENCES_USUELLES = ("24000/1001", "24/1", "25/1", "30000/1001", "30/1",
                      "48/1", "50/1", "60000/1001", "60/1")


def _cadence_mesuree(path: Path, declaree: str, duree: float) -> str:
    """La cadence réelle d'une source qui en déclare une douteuse, ou « ».

    Un Matroska peut annoncer 5 ms par image pour des images espacées de
    40 ms : l'encodeur répartit alors son débit sur huit fois trop d'images.
    Les horodatages de trois fenêtres de paquets disent la vraie cadence.
    Vide si la déclaration n'est pas douteuse, ou si les fenêtres ne
    s'accordent pas sur une cadence usuelle et régulière : imposer une cadence
    fixe à une source qui varie lui ferait perdre des images.
    """
    try:
        if Fraction(declaree) <= _CADENCE_DOUTEUSE or duree <= 0:
            return ""
        mesures = set()
        for part in (0.1, 0.5, 0.9):
            data = _ffprobe_json([
                "-select_streams", "v:0", "-show_entries", "packet=pts_time",
                "-read_intervals", f"{duree * part:.3f}%+#150", str(path)])
            # Les paquets viennent dans l'ordre du décodage : aux bords de la
            # fenêtre, des images B manquent.
            instants = sorted(float(paquet["pts_time"])
                              for paquet in data.get("packets", [])
                              if "pts_time" in paquet)[8:-8]
            if len(instants) < 25:
                return ""
            moyen = (instants[-1] - instants[0]) / (len(instants) - 1)
            # 20 % : un horodatage Matroska est arrondi à la milliseconde.
            if moyen <= 0 or any(abs(apres - avant - moyen) > moyen * 0.2
                                 for avant, apres in zip(instants, instants[1:])):
                return ""
            ecarts = {usuelle: abs(Fraction(usuelle) * moyen - 1)
                      for usuelle in _CADENCES_USUELLES}
            proche = min(ecarts, key=ecarts.get)
            if ecarts[proche] > 0.002:
                return ""
            mesures.add(proche)
    except Exception as err:
        _log.debug("frame rate check failed for %s (%s)", path, err)
        return ""
    return mesures.pop() if len(mesures) == 1 else ""


def _fraction(valeur: str, unite: int) -> Optional[int]:
    """« 35400/50000 » → la valeur exprimee dans l'unite voulue.

    ffprobe rend des fractions ; x265 attend des entiers dans une unite fixe :
    1/50000 pour les coordonnees de chromaticite, 1/10000 cd/m2 pour les
    luminances. On reechelonne plutot que de supposer le denominateur.
    """
    try:
        num, _, den = str(valeur).partition("/")
        return round(int(num) / int(den or 1) * unite)
    except (ValueError, ZeroDivisionError):
        return None


def _hdr10_metadata(path: Path) -> tuple[Optional[str], Optional[tuple[int, int]]]:
    """Master display et MaxCLL/MaxFALL d'une source HDR, lus par ffprobe.

    Ces valeurs decrivent le HDR10 du flux : elles vivent dans ses SEI, la ou
    un lecteur les cherche. Les extraire du RPU Dolby Vision reviendrait a
    demander a une autre couche ce que celle-ci dit deja — et n'en dirait rien
    pour une source HDR sans Dolby Vision.

    Rend (None, None) en cas d'echec : le mode quality retombe alors sur un
    encodage sans metadonnees fines plutot que d'echouer.
    """
    try:
        data = _ffprobe_json([
            "-select_streams", "v:0",
            "-read_intervals", "%+#1",
            "-show_frames",
            str(path),
        ])
    except Exception as e:
        _log.debug("hdr10 probe failed for %s: %s", path, e)
        return None, None

    frames = data.get("frames") or [{}]
    master, cll = None, None
    for sd in frames[0].get("side_data_list", []):
        type_sd = sd.get("side_data_type", "")

        if "Mastering display" in type_sd:
            coords = {}
            for nom, unite in (("green_x", 50000), ("green_y", 50000),
                               ("blue_x", 50000),  ("blue_y", 50000),
                               ("red_x", 50000),   ("red_y", 50000),
                               ("white_point_x", 50000), ("white_point_y", 50000),
                               ("max_luminance", 10000), ("min_luminance", 10000)):
                if nom not in sd:
                    break
                v = _fraction(sd[nom], unite)
                if v is None:
                    break
                coords[nom] = v
            else:
                master = (
                    f"G({coords['green_x']},{coords['green_y']})"
                    f"B({coords['blue_x']},{coords['blue_y']})"
                    f"R({coords['red_x']},{coords['red_y']})"
                    f"WP({coords['white_point_x']},{coords['white_point_y']})"
                    f"L({coords['max_luminance']},{coords['min_luminance']})"
                )

        elif "light level" in type_sd.lower():
            contenu = _safe_int(sd.get("max_content"))
            moyen   = _safe_int(sd.get("max_average"))
            # 0,0 signifie « non mesure » : ne rien injecter vaut mieux que
            # d'affirmer que le pic lumineux est nul.
            if contenu or moyen:
                cll = (contenu, moyen)

    return master, cll


def _detect_dv(path: Path) -> tuple[Optional[int], Optional[int]]:
    """
    Détecte le Dolby Vision via les side_data ffprobe.

    Retourne (profil, compatibilité de la couche de base) — (5, None),
    (8, 1) pour un 8.1, (8, 4) pour un 8.4… (None, None) si pas de DV.
    """
    try:
        data = _ffprobe_json([
            "-select_streams", "v:0",
            "-show_entries",
            "stream_side_data=dv_profile,dv_bl_signal_compatibility_id"
            ":stream_tags=:stream=color_transfer",
            str(path),
        ])
        for stream in data.get("streams", []):
            for sd in stream.get("side_data_list", []):
                if "dv_profile" in sd:
                    compat = sd.get("dv_bl_signal_compatibility_id")
                    return (int(sd["dv_profile"]),
                            int(compat) if compat is not None else None)
    except Exception as e:
        _log.debug("dv_profile probe failed for %s: %s", path, e)
    return (None, None)


def _codec_annexe_b(path: Path) -> str:
    """Le codec d'un flux vidéo que ffprobe dit `rawvideo` faute d'étiquette.

    Un AVI dont le fourcc est nul porte parfois du HEVC en
    Annex B : ffprobe le prend pour de l'image brute, ffmpeg n'en décode
    aucune image et finit sur « Conversion failed! ». Le premier paquet le
    dit : un code de départ, puis l'en-tête d'une unité NAL. Rend "hevc",
    "h264", ou "" si rien n'est reconnu.
    """
    try:
        data = _ffprobe_json(["-select_streams", "v:0", "-show_packets",
                              "-show_data", "-read_intervals", "%+#1", str(path)])
        dump = (data.get("packets") or [{}])[0].get("data", "")
    except Exception as e:
        _log.debug("annex B probe failed for %s: %s", path, e)
        return ""
    octets = bytes.fromhex("".join(
        m.replace(" ", "") for m in re.findall(r"^[0-9a-f]{8}: ((?:[0-9a-f]{2,4} )+)",
                                               dump, re.M)))
    i = octets.find(b"\x00\x00\x01")
    if i < 0 or i + 4 >= len(octets):
        return ""
    nal, suivant = octets[i + 3], octets[i + 4]
    # HEVC : VPS, SPS, PPS, AUD ou SEI préfixe, couche 0, temporal_id 0.
    if not nal & 0x80 and (nal >> 1) & 0x3F in (32, 33, 34, 35, 39) and suivant == 0x01:
        return "hevc"
    # H.264 : SEI, SPS ou délimiteur d'unité d'accès.
    if not nal & 0x80 and nal & 0x1F in (6, 7, 9):
        return "h264"
    return ""


def _reconnaitre_webvtt_brut(path: Path, pistes: list[SubtitleTrack]) -> None:
    """Une piste de sous-titres que ffprobe dit `unknown` est-elle du WebVTT ?

    Son en-tête (`extradata`) commence alors par `WEBVTT`. Un appel de plus à
    ffprobe, pour ces pistes seulement : c'est rare.
    """
    from .sous_titres import ENTETE_WEBVTT, octets_hexdump
    for st in pistes:
        if st.codec != "unknown":
            continue
        try:
            data = _ffprobe_json(["-select_streams", f"s:{st.index}",
                                  "-show_entries", "stream=extradata",
                                  "-show_data", str(path)])
        except (RuntimeError, ValueError, subprocess.TimeoutExpired):
            continue
        flux = data.get("streams") or [{}]
        if octets_hexdump(flux[0].get("extradata", "")).startswith(ENTETE_WEBVTT):
            st.codec, st.brut = "webvtt", True


# ─── Scan principal ───────────────────────────────────────────────────────────

def _nom_piste(tags: dict) -> str:
    """Le nom d'une piste : `title`, ou `name` dans un MP4.

    ffmpeg écrit le `title` d'une piste MP4 dans une boîte qu'il relit sous
    `name`, et ne recopie pas : ne lire que `title` perdait tous les noms d'un
    MP4 à l'autre (IE-230). Passé de MP4 à Matroska, il devient `NAME`.
    """
    return tags.get("title") or tags.get("name") or tags.get("NAME") or ""


def _pistes_audio(streams: list) -> list[AudioTrack]:
    """Les pistes audio d'une sortie de ffprobe, numérotées par type."""
    pistes: list[AudioTrack] = []
    for i, s in enumerate(s for s in streams if s.get("codec_type") == "audio"):
        tags = s.get("tags", {})
        pistes.append(AudioTrack(
            index=i,
            codec=s.get("codec_name", "unknown"),
            channels=_safe_int(s.get("channels"), 2),
            language=tags.get("language", ""),
            title=_nom_piste(tags),
            bitrate=_audio_bitrate(s, tags),
            profile=s.get("profile", "") if isinstance(s.get("profile"), str) else "",
            pid=_pid(s),
            sample_rate=_safe_int(s.get("sample_rate")),
            bits=_safe_int(s.get("bits_per_raw_sample")),
        ))
    return pistes


def pistes_audio(path: Path) -> list[AudioTrack]:
    """Les pistes audio d'un fichier, lues comme celles d'une source.

    Pour un donneur : sa piste greffée reçoit la règle audio du profil (IE-125).
    Lève RuntimeError si ffprobe ne lit pas le fichier.
    """
    data = _ffprobe_json(["-show_streams", "-select_streams", "a", str(path)])
    return _pistes_audio(data.get("streams", []))


def scan(path: Path) -> VideoInfo:
    """Analyse complète d'un fichier vidéo, ou d'un titre de Blu-ray désigné
    par sa playlist `.mpls` (IE-120)."""
    if path.suffix.lower() == ".mpls":
        return _scan_titre(path)
    # Un titre de DVD (IE-121) : ffprobe de l'outil DVD, par `dvdvideo`.
    titre_dvd = None
    if path.suffix.lower() == ".dvd":
        from . import dvd
        titre_dvd = dvd.titre(path)
        ffprobe_dvd = dvd.outils()[1]
        if ffprobe_dvd is None:
            raise RuntimeError("no DVD-capable ffprobe")
        data = _ffprobe_json(["-show_streams", "-show_format", *dvd.entree(titre_dvd)],
                             outil=ffprobe_dvd)
    else:
        data = _ffprobe_json(["-show_streams", "-show_format", str(path)])
    streams = data.get("streams", [])
    fmt     = data.get("format", {})
    if titre_dvd is not None and not _safe_int(fmt.get("bit_rate")):
        # `dvdvideo` ne donne pas de débit : celui des VOB sur la durée, que
        # `_video_bitrate` répartit ensuite entre les pistes.
        duree = _safe_float(fmt.get("duration")) or titre_dvd.duree
        if duree > 0:
            fmt["bit_rate"] = str(int(titre_dvd.taille * 8 / duree))

    # ── Flux vidéo ────────────────────────────────────────────────────────────
    vid = next((s for s in streams if s.get("codec_type") == "video"), {})
    if not vid:
        # Audio seul : une décision d'encodage s'y bâtissait (0×0, codec
        # inconnu) et ffmpeg échouait sur `-map 0:v:0`. L'accueil la liste
        # illisible, avec cette cause (CR-129).
        from .i18n import N_, ErreurAffichable
        raise ErreurAffichable(N_("no video stream"))

    width  = _safe_int(vid.get("width"))
    height = _safe_int(vid.get("height"))
    codec  = vid.get("codec_name", "unknown")
    pix_fmt = vid.get("pix_fmt", "") or ""
    # Fourcc nul : le flux est peut-être compressé (`_codec_annexe_b`). Son
    # format de pixels, déduit de l'image brute supposée, est alors faux.
    decodeur = ""
    if codec == "rawvideo" and vid.get("codec_tag") == "0x0000":
        decodeur = _codec_annexe_b(path)
        if decodeur:
            codec, pix_fmt = decodeur, ""
    # Une `hvcC` tient en 23 octets d'en-tête fixe, plus ses tableaux de
    # paramètres : 23 octets, c'est qu'elle n'en a aucun. 0 (pas d'en-tête du
    # tout) n'est pas ce cas : ffmpeg y lit alors un flux Annex B.
    parametres_hors_entete = (
        codec == "hevc" and 0 < _safe_int(vid.get("extradata_size")) <= 23)

    # Débit **vidéo**, jamais celui du conteneur : c'est à un débit vidéo
    # cible qu'il sera comparé, et c'est un débit vidéo que l'encodeur reçoit.
    # 0 = inconnu, porté tel quel : la décision le réencode à la cible
    # (CR-19). Un 9 999 999 « supposé élevé » restait sous une cible 4K et
    # devenait la cible d'un codec à convertir.
    conteneur = _safe_float(fmt.get("duration"))
    duration  = _duree_image_et_son(streams, conteneur,
                                    None if titre_dvd else path)
    # Le débit du conteneur est sa taille sur sa durée, qu'un sous-titre
    # finissant après l'image allonge : il se reprend sur celle de l'image et
    # du son (IE-216 ; Genius S01E10, 8 733k annoncés pour environ 9 450k).
    taille = _safe_int(fmt.get("size"))
    if not titre_dvd and taille > 0 and 0 < duration < conteneur:
        fmt = {**fmt, "bit_rate": str(int(taille * 8 / duration))}
    bitrate = _video_bitrate(vid, streams, fmt)

    frame_count = _safe_int(vid.get("nb_frames"))

    declaree = vid.get("r_frame_rate", "")
    reelle   = "" if titre_dvd else _cadence_mesuree(path, declaree, duration)
    if reelle:
        _log.warning("%s declares %s fps but its timestamps say %s, which is used",
                     path, declaree, reelle)

    # Estimation frame_count si absent (duration × fps)
    if frame_count == 0 and duration > 0:
        fps_str = reelle or declaree
        try:
            num, den = fps_str.split("/")
            fps = float(num) / float(den)
            frame_count = int(duration * fps)
        except Exception:
            pass

    # ── Flux audio ────────────────────────────────────────────────────────────
    audio_tracks = _pistes_audio(streams)

    # ── Flux sous-titres ──────────────────────────────────────────────────────
    subtitle_tracks: list[SubtitleTrack] = []
    for i, s in enumerate(s for s in streams if s.get("codec_type") == "subtitle"):
        tags = s.get("tags", {})
        subtitle_tracks.append(SubtitleTrack(
            index=i,
            codec=s.get("codec_name", "unknown"),
            language=tags.get("language", ""),
            title=_nom_piste(tags),
            forced=bool((s.get("disposition") or {}).get("forced")),
            default=bool((s.get("disposition") or {}).get("default")),
            pid=_pid(s),
        ))

    _reconnaitre_webvtt_brut(path, subtitle_tracks)

    if path.suffix.lower() in _EXTENSIONS_CLPI:
        _completer_langues(path, audio_tracks + subtitle_tracks)

    # ── Dolby Vision ──────────────────────────────────────────────────────────
    dv_profile, dv_bl_compat = (None, None) if titre_dvd else _detect_dv(path)

    # Sous-profil DV : deduit de la compatibilite annoncee par le flux, sans
    # extraire ni analyser le RPU.
    dv_subprofile = None
    if dv_profile == 8 and dv_bl_compat in (1, 2, 4):
        dv_subprofile = f"8.{dv_bl_compat}"
    elif dv_profile is not None:
        dv_subprofile = str(dv_profile)

    # Master display et MaxCLL : lus dans les SEI du flux, pour toute source
    # HDR — avec ou sans Dolby Vision. Une source SDR n'en a pas, on ne paie
    # donc pas l'appel.
    hdr10_master_display, hdr10_max_cll = (None, None)
    if vid.get("color_transfer", "") in ("smpte2084", "arib-std-b67"):
        hdr10_master_display, hdr10_max_cll = _hdr10_metadata(path)

    info = VideoInfo(
        path=path,
        width=width,
        height=height,
        bitrate=bitrate,
        codec=codec,
        duration=duration,
        frame_count=frame_count,
        dv_profile=dv_profile,
        audio_tracks=audio_tracks,
        subtitle_tracks=subtitle_tracks,
        dv_subprofile=dv_subprofile,
        hdr10_master_display=hdr10_master_display,
        hdr10_max_cll=hdr10_max_cll,
        dv_bl_compat=dv_bl_compat,
        color_transfer=vid.get("color_transfer", ""),
        color_space=vid.get("color_space", "") or "",
        color_primaries=vid.get("color_primaries", "") or "",
        color_range=vid.get("color_range", "") or "",
        frame_rate=reelle or declaree,
        cadence_corrigee=bool(reelle),
        field_order=vid.get("field_order", "") or "",
        sar=vid.get("sample_aspect_ratio", "") or "",
        pix_fmt=pix_fmt,
        decodeur=decodeur,
        parametres_hors_entete=parametres_hors_entete,
        titre=titre_dvd,
    )
    _estimer_sar(info)
    # L'analyse d'entrelacement (plusieurs passages de ffmpeg) ne se fait pas
    # ici : la liste n'en a pas besoin. Seule une analyse déjà gardée se relit.
    analyser_entrelacement(info, mesurer=False)
    return info


def _estimer_sar(info: VideoInfo) -> None:
    """Une géométrie de DVD sans SAR (IE-173) : mesure, cherche, et impose
    l'hypothèse la plus probable — 4:3 quand rien ne tranche. Coût : ~2 s
    de ffmpeg et trois requêtes Wikidata, pour ces seuls fichiers."""
    from . import encoder, sar
    if not sar.sar_douteux(info):
        return
    # L'accueil réanalyse le dossier à chaque retour d'écran : la mesure ne
    # se refait que si le fichier a changé.
    try:
        st = info.path.stat()
        cle = (str(info.path), st.st_size, st.st_mtime_ns)
    except OSError:
        cle = None
    estimation = _ESTIMATIONS_SAR.get(cle) if cle else None
    if estimation is None:
        try:
            estimation = sar.estimer_source(info, encoder._ffmpeg_path)
        except Exception as e:
            _log.warning("SAR estimation failed for %s: %s", info.path, e)
            estimation = sar.estimer(info.width, info.height, None)
        if cle:
            _ESTIMATIONS_SAR[cle] = estimation
    info.sar_estimation = estimation
    info.sar_impose = estimation.sar


# Estimations du SAR par (chemin, taille, date) : voir `_estimer_sar`.
_ESTIMATIONS_SAR: dict[tuple, Any] = {}


def entrelacement_en_attente(info: VideoInfo) -> bool:
    """L'image de cette source reste à sonder avant d'en régler le
    désentrelacement (IE-174)."""
    from . import entrelacement
    return (info.entrelacement is None and not info.entrelacement_lu
            and entrelacement.a_analyser(info))


def analyser_entrelacement(info: VideoInfo, mesurer: bool = True) -> None:
    """Télécinéma, vraie vidéo entrelacée ou image progressive, d'après
    l'image (IE-174). Coût : 4 à 30 s de ffmpeg selon la source et le
    réseau ; le résultat se garde sur disque (`core.analyses`).

    `mesurer=False` : relire une analyse gardée, sans lancer ffmpeg.
    """
    from . import analyses, encoder, entrelacement
    if not entrelacement_en_attente(info):
        return
    try:
        st = info.lecture.stat()
    except OSError:
        info.entrelacement_lu = True
        return
    cle = analyses.cle(info, st)
    with analyses.verrou_de(cle):
        analyse = analyses.lire(cle)
        if analyse is None and cle in _ECHECS_ENTRELACEMENT:
            info.entrelacement_lu = True
            return
        if analyse is None:
            if not mesurer:
                return
            try:
                analyse = entrelacement.analyser(info, encoder._ffmpeg_path)
            except Exception as e:
                _log.warning("Interlacing analysis failed for %s (%s)", info.path, e)
                analyse = None
            if analyse is None:
                _ECHECS_ENTRELACEMENT.add(cle)
            else:
                analyses.ecrire(cle, analyse)
    info.entrelacement = analyse
    info.entrelacement_lu = True


# Mesures sans résultat, pour cette session seulement (pas sur disque) : ne
# pas relancer ffmpeg à chaque retour à la liste.
_ECHECS_ENTRELACEMENT: set[str] = set()


def _scan_titre(mpls: Path) -> VideoInfo:
    """Un titre de Blu-ray : les pistes de son premier clip, la durée et le
    nom de la playlist. Les clips suivants d'un titre assemblé portent les
    mêmes pistes — c'est ce qui permet à mkvmerge de les enchaîner."""
    from .bluray import titre as lire_titre
    t = lire_titre(mpls)
    info = scan(t.clips[0])
    info.path, info.titre = mpls, t
    # Une playlist qui ne joue qu'une partie de son clip unique (CR-01) : la
    # durée du clip le dit, sans lire son `.clpi`.
    if len(t.clips) == 1 and info.duration > 0 and abs(info.duration - t.duree) > 1:
        t.partiel = True
    if t.duree > 0 and info.duration > 0:
        info.frame_count = round(info.frame_count * t.duree / info.duration)
        info.duration = t.duree
    return info


def module_disque(dossier: Path):
    """`core.bluray` ou `core.dvd` si `dossier` contient un disque, sinon None.
    Les deux exposent `titres`, `principal` et `disque_chiffre`."""
    from . import bluray, dvd
    if bluray.est_disque(dossier):
        return bluray
    if dvd.est_disque(dossier):
        return dvd
    return None


def _dossier_systeme(chemin: Path) -> bool:
    """Un dossier que le scan récursif n'ouvre pas : nom en `$` (`$RECYCLE.BIN`)
    ou en `.`, `System Volume Information`, ou marqué caché ou système par
    Windows."""
    nom = chemin.name
    if nom.startswith(("$", ".")) or nom.lower() == "system volume information":
        return True
    try:
        attributs = getattr(os.stat(chemin), "st_file_attributes", 0)
    except OSError:
        return False
    return bool(attributs & (stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_SYSTEM))


def scan_directory_recursive(
    root: Path,
    progres: Callable[[int, int], None] | None = None,
) -> list[VideoInfo]:
    """
    Scanne récursivement tous les fichiers vidéo sous root (tous niveaux).
    Filtres : extensions supportées, pas ce que l'application a produit.
    Tri par chemin complet pour un ordre prévisible (saison → épisode).

    Les analyses tournent à `SCAN_WORKERS` à la fois, comme sur l'accueil
    (IE-117) : une à une, une saison sur un partage réseau se comptait en
    minutes. L'ordre des résultats reste celui du tri. `progres(fait, total)`
    est appelé après chaque fichier, depuis le fil qui l'a analysé.
    """
    # Un disque donne son titre principal, pas ses fichiers (IE-120, IE-121) ;
    # chiffré, ou DVD sans outil pour le lire, rien. Un seul parcours, qui
    # note les disques en passant et n'entre pas dans `BDMV` ni `VIDEO_TS` :
    # il y en avait trois, sur un partage réseau autant de fois le coût de la
    # liste (CR-12).
    from . import dvd
    disques = []
    chemins = []
    # Lancé depuis `BDMV` ou `VIDEO_TS` même : le disque est le dossier parent.
    module = (module_disque(root.parent)
              if root.name.upper() in ("BDMV", "VIDEO_TS") else None)
    if module is not None:
        disques.append((root.parent, module))
    for dossier, sous, fichiers in (os.walk(root) if module is None else ()):
        ici = Path(dossier)
        # La corbeille et les dossiers système ne sont pas des films : `R` sur
        # la racine d'un lecteur analysait les vidéos supprimées (CR-130).
        # Les vignettes `<nom>.trickplay` de Jellyfin non plus : des milliers
        # d'images à lister, sur un partage réseau, pour rien.
        sous[:] = [s for s in sous
                   if not s.casefold().endswith(TRICKPLAY)
                   and not _dossier_systeme(ici / s)]
        noms = {s.upper(): s for s in sous}
        if {"BDMV", "VIDEO_TS"} & noms.keys():
            module = module_disque(ici)
            if module is not None:
                disques.append((ici, module))
                for marque in {"BDMV", "VIDEO_TS"} & noms.keys():
                    sous.remove(noms[marque])
        chemins += [ici / f for f in fichiers
                    if Path(f).suffix.lower() in SUPPORTED_EXTENSIONS
                    and not deja_produit(Path(f).stem)]
    for racine, module in disques:
        if module is dvd and dvd.outils()[1] is None:
            continue
        t = None if module.disque_chiffre(racine) else module.principal(racine)
        if t is not None:
            chemins.append(t.chemin)
    chemins.sort()
    total, fait = len(chemins), 0
    verrou = threading.Lock()

    def _un(path: Path) -> VideoInfo | None:
        nonlocal fait
        try:
            info = scan(path)
        except Exception as e:
            _log.warning("scan failed for %s: %s", path, e)
            info = None
        if progres is not None:
            with verrou:
                fait += 1
                progres(fait, total)
        return info

    if not chemins:
        return []
    with ThreadPoolExecutor(max_workers=min(SCAN_WORKERS, total),
                            thread_name_prefix="scan-rec") as pool:
        return [i for i in pool.map(_un, chemins) if i is not None]

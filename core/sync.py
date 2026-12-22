"""
core/sync.py — Mesure automatique du décalage d'une piste externe.

Deux problèmes distincts, un même noyau :

  audio ↔ audio    on corrèle les deux enveloppes d'énergie. Signal dense,
                   même contenu : la corrélation est directe.
  sous-titre ↔ vidéo
                   il n'y a rien à corréler entre du texte et une forme
                   d'onde. On ramène les deux à un signal binaire « quelqu'un
                   parle » : les cues d'un côté, un VAD par énergie de l'autre.

Dans les deux cas, la corrélation croisée se fait par FFT sur des bins de
10 ms, et le facteur d'étirement est cherché sur une grille de ratios : une
dérive PAL étale complètement le pic, il faut compenser avant de mesurer.
"""
from __future__ import annotations

import re
import subprocess
from collections import deque
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Callable, Optional

import numpy as np

from .i18n import N_, ErreurAffichable, _, ngettext, pgettext, texte_erreur

# Rapporte l'avancement entre 0 et 1
Progress = Callable[[float], None]

# Ce que `ffmpeg -progress` écrit : une suite de `clé=valeur`, une par ligne.
# Sert à distinguer l'avancement des diagnostics, les deux arrivant par le même
# tube — voir `retime_audio`.
_LIGNE_PROGRES    = re.compile(r"^[a-z_0-9]+=")
_ERREURS_GARDEES  = 20

# Part de la barre consacrée au décodage : c'est la phase longue, la
# corrélation ne prend qu'une poignée de FFT.
DECODE_SHARE = 0.85

# Résolution temporelle de l'analyse
BIN_MS       = 10
_SAMPLE_RATE = 16_000
_BIN_SAMPLES = _SAMPLE_RATE * BIN_MS // 1000     # 160 échantillons
_MASK_BLOCK  = 3_000                             # 30 s : fenêtre du seuil local

# Ratios d'étirement plausibles (source PAL accélérée, conversions cinéma).
# 1/1 en premier : à confiance égale, on ne complique pas.
RATIO_GRID: list[tuple[int, int]] = [
    (1, 1),
    (24000, 25025),   # PAL → film
    (25025, 24000),   # film → PAL
    (24, 25),
    (25, 24),
]

# Seuils calés sur mesures, pas devinés. Sur du matériel réaliste (plusieurs
# centaines de répliques), un vrai alignement donne ~0.9 et un fichier sans
# rapport tombe à 0.06–0.10 : le plancher de bruit décroît en 1/√N répliques.
# La bande intermédiaire existe parce qu'un film réel — musique, bruitages,
# VAD imparfait — corrèle moins bien que du signal de test.
MIN_CONFIDENCE  = 0.25    # en dessous : on refuse plutôt que de mentir

# Une confiance brute ne dit rien à personne : « 0,09 » ne se lit qu'en le
# comparant au seuil, qui varie avec le nombre de repères (voir
# `confidence_floor`). Le libellé est donc **relatif au seuil** — c'est la
# seule façon qu'il soit vrai d'une mesure à l'autre.


def niveau_confiance(confidence: float, seuil: float = MIN_CONFIDENCE) -> int:
    """0 aucune, 1 faible, 2 moyenne, 3 excellente. Sous le seuil (0 et 1),
    la mesure est refusée."""
    seuil = seuil or MIN_CONFIDENCE
    if confidence < seuil / 2:
        return 0
    if confidence < seuil:
        return 1
    if confidence < seuil * 1.5:
        return 2
    return 3


def libelle_confiance(confidence: float, seuil: float = MIN_CONFIDENCE) -> str:
    """Le niveau en mots. Un niveau, pas un adjectif accordé à « confiance » :
    le mot s'affiche aussi seul, en colonne (L-33)."""
    # TRANSLATORS: confidence levels of a measurement, shown alone in a
    # column or after the word "confidence".
    return (pgettext("confidence level", "none"),
            pgettext("confidence level", "low"),
            pgettext("confidence level", "medium"),
            pgettext("confidence level", "excellent"))[
                niveau_confiance(confidence, seuil)]
SURE_CONFIDENCE = 0.40    # en dessous : on propose, mais on dit de vérifier
# Garde-fou contre une courbe plate dont l'argmax ne veut rien dire. Bas
# volontairement : la saillance est bruitée, elle ne sert qu'aux cas dégénérés.
MIN_SALIENCE    = 8.0

# Recoupement par tiers : critère principal quand le film est assez long.
# Un vrai alignement tient sur chaque tiers ; du bruit se disperse.
CROSS_TOLERANCE_MS = 500
_MIN_SEGMENT_BINS  = 6_000    # 60 s : en dessous, un tiers ne prouve rien
# Écart de durée au-delà duquel les fichiers ne sont pas le même montage
MAX_DURATION_DRIFT = 0.06

# Découpage en plages, quand le recoupement constate que le décalage ne tient
# pas sur tout le film. Une fenêtre de 2 min est assez longue pour que la
# corrélation ait de quoi mordre, assez courte pour isoler une coupure
# publicitaire. Les bornes évitent 200 fenêtres sur une intégrale et 3 sur un
# épisode court.
_SEGMENT_WINDOW_S    = 120
_SEGMENT_MIN_WINDOWS = 8
_SEGMENT_MAX_WINDOWS = 32
# Pas du balayage qui affine une frontière entre deux plages
_BOUNDARY_STEP_S     = 1.0

# Sous-titres lisibles directement : tout le reste est une piste embarquée,
# qu'il faut extraire du conteneur avant d'en tirer des répliques.
# `.sub` n'en est pas : un VobSub est binaire, et un MicroDVD n'est reconnu ni
# par mkvmerge ni par ffmpeg (mesuré). Lu comme du texte, il rendait « aucune
# réplique lisible » au lieu de passer par l'extraction, qui le dit (CR-37).
_TEXT_SUB_EXT = {".srt", ".ass", ".ssa", ".vtt"}

# Bande de la parole. Sur un film, la bande-son occupe surtout les graves et
# les aigus : sans ce filtre, une musique continue remplit le masque de VAD et
# la corrélation s'effondre (mesuré : 1.00 sans musique, 0.24 avec).
_SPEECH_BAND = "highpass=f=300,lowpass=f=3400"

_ffmpeg_path: str = "ffmpeg"


def set_ffmpeg_path(path: str) -> None:
    """Précise l'exécutable ffmpeg utilisé pour décoder l'audio."""
    global _ffmpeg_path
    _ffmpeg_path = path


def mmss(seconds: float) -> str:
    """Secondes → m:ss, pour situer une plage dans le film."""
    s = max(0, int(seconds))
    return f"{s // 60}:{s % 60:02d}"


def lire_timecode(texte: str) -> Optional[float]:
    """Lit « 13:16 », « 1:13:16 », « 13:16,5 » ou « 796 » en secondes.

    Tolérante à dessein : personne ne doit avoir à deviner le format attendu
    d'un instant relevé à l'oreille. Retourne None sur ce qui n'est pas lisible,
    plutôt qu'un zéro qui passerait pour une réponse.
    """
    t = (texte or "").strip().replace(",", ".")
    if not t:
        return None
    parts = t.split(":")
    if len(parts) > 3:
        return None
    try:
        valeurs = [float(x) for x in parts]
    except ValueError:
        return None
    if any(v < 0 for v in valeurs):
        return None
    if len(valeurs) == 1:
        return valeurs[0]
    if len(valeurs) == 2:
        return valeurs[0] * 60 + valeurs[1]
    return valeurs[0] * 3600 + valeurs[1] * 60 + valeurs[2]


@dataclass
class Segment:
    """
    Plage du film sur laquelle un même décalage tient.

    Existe parce qu'un décalage unique ne décrit pas tous les cas réels : deux
    montages du même épisode diffèrent par des insertions ponctuelles — noirs
    de coupure publicitaire, bumpers — qui décalent tout ce qui suit sans rien
    changer au contenu. Chaque plage est alors juste, et c'est seulement leur
    réunion qui ne l'est pas.
    """
    start_s:    float
    end_s:      float
    delay_ms:   int
    confidence: float

    def label(self) -> str:
        return (f"{mmss(self.start_s)}–{mmss(self.end_s)}"
                f"  {self.delay_ms:+d} ms")


class Cause(Enum):
    """Pourquoi une mesure a été refusée — et donc quel recours proposer.

    Le compte rendu d'un refus disait la raison en toutes lettres, mais le
    bandeau ne proposait qu'un seul geste (forcer le candidat), y compris
    quand ce candidat ne valait rien ou que le guide en conseillait un autre.
    """
    MONTAGE         = "cut"          # plages relevées : deux montages
    PEU_DE_REPLIQUES = "few_lines"   # sous-titre trop court (forcés)
    SATURATION      = "saturated"    # musique continue : candidat souvent juste
    PEU_DE_PAROLE   = "no_speech"    # mauvaise piste audio ?
    SANS_ALIGNEMENT = "no_alignment" # rien de commun
    RIEN_A_MESURER  = "nothing"      # échec avant toute corrélation
    DESACCORD_REPERE = "anchor"      # le point de repère contredit l'analyse


@dataclass
class SyncResult:
    delay_ms:   int
    stretch:    Optional[tuple[int, int]]
    confidence: float
    ok:         bool
    reason:     str = ""
    # Réserve sur un résultat **accepté**. `reason` ne convient pas : il n'est
    # lu que sur les échecs — `label()` ne le regarde que dans sa branche
    # `if not self.ok`, `report()` n'y touche pas, l'assistant non plus. Un
    # avertissement écrit dedans alors que `ok` est vrai n'atteignait donc
    # personne, et un donneur d'un autre montage était accepté en silence.
    warning:    str = ""
    # Diagnostic : renseigné même en cas de refus, pour qu'un échec soit
    # analysable au lieu d'être un simple « non ».
    best_delay_ms: int   = 0      # candidat trouvé, appliqué ou non
    floor:         float = 0.0    # confiance qu'il aurait fallu atteindre
    n_events:      int   = 0      # répliques, ou blocs de parole
    speech_ratio:  float = 0.0    # part du film détectée comme parlée
    cross_checked: bool  = False  # les trois tiers donnent le même décalage
    dispersion_ms: int   = 0      # écart entre tiers
    # Plages détectées quand le décalage ne tient pas sur tout le film. Jamais
    # appliquées : elles expliquent un refus, elles ne le contournent pas.
    segments:      list["Segment"] = field(default_factory=list)
    # Refus d'un point de repère contredit par l'analyse : rien d'autre ne
    # le distingue d'un refus de corrélation ordinaire.
    anchor_mismatch: bool = False

    @property
    def cause(self) -> Optional[Cause]:
        """Classe un refus ; None pour une mesure acceptée.

        `floor` reste à 0 tant qu'aucune corrélation n'a eu lieu : tous les
        refus en amont (extraction, sous-titre illisible, vidéo muette…)
        laissent la valeur par défaut, et leur candidat de 0 ms ne vaut rien.
        """
        if self.ok:
            return None
        if self.segments:
            return Cause.MONTAGE
        if self.anchor_mismatch:
            return Cause.DESACCORD_REPERE
        if self.floor == 0.0:
            return Cause.RIEN_A_MESURER
        if self.n_events < 20:
            return Cause.PEU_DE_REPLIQUES
        if self.speech_ratio > 0.60:
            return Cause.SATURATION
        if self.speech_ratio < 0.05:
            return Cause.PEU_DE_PAROLE
        return Cause.SANS_ALIGNEMENT

    @property
    def candidat_utile(self) -> bool:
        """Le candidat d'un refus mérite-t-il d'être proposé ?

        Non quand rien n'a été corrélé, ni quand le point de repère est
        contredit : la valeur est alors 0 par défaut, pas un résultat.
        """
        return self.cause not in (None, Cause.RIEN_A_MESURER,
                                  Cause.DESACCORD_REPERE)

    @property
    def sure(self) -> bool:
        """
        Résultat exploitable sans vérification supplémentaire.

        Le recoupement par tiers prime sur le niveau de corrélation : une
        corrélation médiocre dont les trois tiers concordent au dixième de
        seconde est bien plus fiable qu'un score élevé isolé.
        """
        return self.ok and (self.cross_checked
                            or self.confidence >= SURE_CONFIDENCE)

    def label(self) -> str:
        if not self.ok:
            return _("failure — {reason}").format(reason=self.reason)
        decalage = f"{self.delay_ms:+d} ms"
        if self.stretch:
            decalage += f" ×{self.stretch[0]}/{self.stretch[1]}"
        out = _("{offset} (confidence {level})").format(
            offset=decalage, level=libelle_confiance(self.confidence, self.floor))
        return out if self.sure else _("{label} — to check").format(label=out)

    def report(self) -> str:
        """Compte rendu détaillé, lisible dans la TUI."""
        recoupe = (_("thirds agree within {spread} ms").format(spread=self.dispersion_ms)
                   if self.cross_checked
                   else _("thirds disagree ({spread} ms apart)").format(
                       spread=self.dispersion_ms))
        # Le mot d'abord, les nombres ensuite : ce panneau existe pour qu'un
        # refus soit analysable, mais personne ne devrait avoir à traduire
        # « 0,09 » de tête.
        # TRANSLATORS: measurement summary; {cross_check} is "thirds agree…",
        # {count} the number of cues found, {speech} a percentage.
        mesures = ngettext(
            "confidence {level} ({value} for {required} required) · "
            "{cross_check} · {count} line · speech {speech}",
            "confidence {level} ({value} for {required} required) · "
            "{cross_check} · {count} lines · speech {speech}",
            self.n_events).format(
                level=libelle_confiance(self.confidence, self.floor),
                value=f"{self.confidence:.2f}", required=f"{self.floor:.2f}",
                cross_check=recoupe, count=self.n_events,
                speech=f"{self.speech_ratio:.0%}")
        if self.ok:
            head = f"{'✓' if self.sure else '⚠'} {self.label()}"
            if not self.sure:
                head += "  → " + _("check before muxing")
            if self.warning:
                head = f"⚠ {self.label()}  → {self.warning}"
            return f"{head}\n{mesures}"

        candidat = _("best candidate {offset} ms").format(
            offset=f"{self.best_delay_ms:+d}")
        refus = "✗ " + _("Measurement refused — {reason}").format(reason=self.reason)
        if self.cause == Cause.RIEN_A_MESURER:
            # Rien n'a été corrélé : confiance, répliques et candidat ne sont
            # que des valeurs par défaut, que le compte rendu affichait comme
            # des mesures (« meilleur candidat +0 ms »).
            return refus
        if self.segments:
            # Une ligne, quel que soit le nombre de plages : le détail tient
            # dans son propre écran, le bandeau n'a que trois lignes.
            paliers = " · ".join(f"{s.delay_ms:+d}" for s in self.segments)
            # TRANSLATORS: {key} is the key that opens the segments screen.
            return (f"{refus}\n{mesures}\n"
                    + _("segments (ms): {offsets}   —   {key} for details")
                    .format(offsets=paliers, key="G"))
        return f"{refus}\n{mesures} · {candidat}"

    def diagnosis(self) -> str:
        """Piste la plus probable derrière un refus."""
        if self.ok:
            return ""
        if self.segments:
            # Constat, pas hypothèse : chaque plage a été vérifiée isolément.
            return ngettext(
                "different cut — {count} segment, aligned at its own offset",
                "different cut — {count} segments, each aligned but at its own "
                "offset", len(self.segments)).format(count=len(self.segments))
        if self.n_events < 20:
            return _("too few subtitle lines: very short subtitle, or misread format")
        # Dans un film, la parole occupe 30 à 50 % du temps. Nettement au-delà,
        # c'est le VAD qui déborde sur la musique, pas le film qui bavarde.
        if self.speech_ratio > 0.60:
            return _("the soundtrack saturates speech detection — continuous "
                     "music or ambience; the candidate below may be right anyway")
        if self.speech_ratio < 0.05:
            return _("almost no speech detected — wrong audio track?")
        return _("no common alignment: different cut, or subtitle from another "
                 "version")


# ─── Décodage et enveloppe d'énergie ──────────────────────────────────────────

def _decode_envelope(path: Path, track: int = 0,
                     progress: Optional[Progress] = None,
                     expected_bins: int = 0) -> np.ndarray:
    """
    Enveloppe d'énergie en dB, un point par bin de 10 ms.

    L'audio est réduit au fil du flux : on ne garde jamais le PCM complet
    (2 h à 16 kHz feraient 230 Mo pour 3 Mo d'enveloppe utile). C'est aussi
    ce qui permet d'avancer la jauge : le décodage est la phase longue.
    """
    cmd = [
        _ffmpeg_path, "-loglevel", "error",
        "-i", str(path),
        "-map", f"0:a:{track}",
        "-af", _SPEECH_BAND,
        "-ac", "1", "-ar", str(_SAMPLE_RATE),
        "-f", "s16le", "-",
    ]
    # `stdin` fermé, comme sur tout processus lancé d'ici. ffmpeg lit l'entrée
    # standard pour son clavier interactif — `q` l'arrête, `+`/`-` changent le
    # verbose — et il hérite sinon de celle du terminal, que l'interface est en
    # train d'écouter. Les deux se disputent alors les frappes : celles que
    # ffmpeg attrape ne parviennent jamais à l'écran, et un `q` de passage tue
    # le décodage. Un décodage dure plusieurs minutes ; la fenêtre est large.
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    # `assert` disparaîtrait sous `python -O`, et le déréférencement suivrait.
    if proc.stdout is None:
        return np.zeros(0, dtype=np.float32)

    chunks: list[np.ndarray] = []
    leftover = b""
    # Multiple de la taille d'un bin pour ne jamais couper au milieu
    read_size = _BIN_SAMPLES * 2 * 1024
    try:
        while True:
            raw = proc.stdout.read(read_size)
            if not raw:
                break
            raw = leftover + raw
            usable = len(raw) - (len(raw) % (_BIN_SAMPLES * 2))
            leftover, block = raw[usable:], raw[:usable]
            if not block:
                continue
            samples = np.frombuffer(block, dtype="<i2").astype(np.float32)
            frames  = samples.reshape(-1, _BIN_SAMPLES)
            chunks.append(np.sqrt(np.mean(frames * frames, axis=1)))
            if progress and expected_bins > 0:
                done = sum(c.size for c in chunks)
                progress(DECODE_SHARE * min(1.0, done / expected_bins))
    except BaseException:
        # Sans ça, une exception dans la boucle laissait ffmpeg tourner sur un
        # film entier, orphelin, jusqu'à la fin du processus parent.
        proc.kill()
        proc.wait()
        raise
    finally:
        proc.stdout.close()                     # IE-196
    code = proc.wait()

    # Un ffmpeg mort en route s'arrête sans un mot : l'enveloppe s'arrête là où
    # il s'est arrêté, et la corrélation prendrait ce fragment pour le film
    # entier. Le recoupement par tiers rattraperait une amputation grossière,
    # pas quelques minutes manquantes — et il ne dirait pas pourquoi.
    if code != 0:
        return np.zeros(0, dtype=np.float32)
    if not chunks:
        return np.zeros(0, dtype=np.float32)
    rms = np.concatenate(chunks)
    # dB relatif au plein échelle ; +1 évite log(0) sur le silence numérique
    return 20.0 * np.log10(rms + 1.0)


def _count_speech_blocks(mask: np.ndarray) -> int:
    """Nombre de plages de parole — l'équivalent des répliques, côté audio."""
    if mask.size == 0:
        return 0
    return int(np.count_nonzero(np.diff(mask, prepend=0.0) > 0))


def _speech_mask(envelope: np.ndarray) -> np.ndarray:
    """
    Masque binaire « il y a de la parole », par seuil adaptatif local.

    Le seuil est recalculé par blocs de 30 s puis interpolé : la bande-son
    d'un film monte et descend au fil du récit, et un seuil global calé sur
    les passages calmes sature dès que la musique entre. Mesuré sur bande-son
    variable, le seuil local double la corrélation obtenue (0.41 → 0.78).

    On ne cherche pas à détecter la parole avec précision : il suffit que les
    motifs s'alignent. Les erreurs se moyennent sur des milliers de répliques.
    """
    if envelope.size == 0:
        return envelope

    n_blocks = max(1, envelope.size // _MASK_BLOCK)
    usable   = n_blocks * _MASK_BLOCK
    if usable > envelope.size:          # signal plus court qu'un bloc
        blocks  = envelope[None, :]
        centers = np.array([envelope.size / 2.0])
    else:
        blocks  = envelope[:usable].reshape(n_blocks, _MASK_BLOCK)
        centers = (np.arange(n_blocks) + 0.5) * _MASK_BLOCK

    idx  = np.arange(envelope.size)
    lo   = np.interp(idx, centers, np.percentile(blocks, 10, axis=1))
    hi   = np.interp(idx, centers, np.percentile(blocks, 90, axis=1))
    span = hi - lo
    # span nul = piste muette ou constante sur ce bloc : rien à détecter
    return np.where(span > 1e-6, envelope > lo + 0.4 * span, 0.0).astype(np.float32)


# ─── Lecture des sous-titres ──────────────────────────────────────────────────

# L'heure est facultative en WebVTT (`00:01.000 --> 00:02.500`) : sans elle,
# un `.vtt` ne rendait aucune réplique (CR-37).
_SRT_TIME = re.compile(
    r"(?:(\d+):)?(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*"
    r"(?:(\d+):)?(\d{2}):(\d{2})[,.](\d{1,3})"
)


def _secondes(h: str | None, m: str, s: str, frac: str) -> float:
    """Une fraction de moins de trois chiffres se complète à droite : `,5` vaut
    500 ms, pas 5 (CR-37)."""
    return int(h or 0) * 3600 + int(m) * 60 + int(s) + int(frac.ljust(3, "0")) / 1000.0


def _bornes(m: re.Match) -> tuple[float, float]:
    """(début, fin) en secondes d'une ligne de temps SRT ou WebVTT."""
    g = m.groups()
    return _secondes(*g[:4]), _secondes(*g[4:])
_ASS_LINE = re.compile(
    r"^Dialogue:[^,]*,\s*(\d+):(\d{2}):(\d{2})[.,](\d{1,2}),\s*(\d+):(\d{2}):(\d{2})[.,](\d{1,2}),"
)


def _read_text(path: Path) -> str:
    """
    Lit un fichier de sous-titres quelle que soit son encodage.

    C'est la première cause d'échec sur des fichiers réels : beaucoup de .srt
    circulent en cp1252 ou latin-1, pas en UTF-8.
    """
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        # UTF-16 à BOM (« Unicode » d'un éditeur Windows) : cp1252 l'acceptait
        # octet par octet, et aucune réplique n'était lue (CR-123).
        return raw.decode("utf-16", errors="replace")
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="replace")


def read_cues(path: Path) -> list[tuple[float, float]]:
    """Intervalles (début, fin) en secondes d'un .srt ou .ass/.ssa."""
    text  = _read_text(path)
    cues: list[tuple[float, float]] = []

    if path.suffix.lower() in (".ass", ".ssa"):
        for line in text.splitlines():
            m = _ASS_LINE.match(line.strip())
            if m:
                h1, m1, s1, c1, h2, m2, s2, c2 = (int(g) for g in m.groups())
                start = h1 * 3600 + m1 * 60 + s1 + c1 / 100.0
                end   = h2 * 3600 + m2 * 60 + s2 + c2 / 100.0
                cues.append((start, end))
        return cues

    for m in _SRT_TIME.finditer(text):
        cues.append(_bornes(m))
    return cues


# Nombre de répliques proposées comme point de repère, et longueur minimale du
# texte : « Oui. » ne se retrouve pas à l'oreille, une phrase entière si.
_REPERES_PROPOSES  = 6
_REPERE_MIN_LETTRES = 18


def reperes_proposables(path: Path,
                        n: int = _REPERES_PROPOSES) -> list[tuple[float, str]]:
    """Répliques utilisables comme point de repère, réparties dans le film.

    L'utilisateur n'a pas à chercher lui-même une réplique ni à relever son
    horodatage : on la lui propose, et il ne reste qu'un nombre à trouver —
    l'instant où il l'entend.

    Sont écartées les répliques trop courtes, qui ne se repèrent pas à
    l'oreille, et celles des trente premières secondes ou des trente dernières,
    souvent des cartons de générique communs à toutes les versions.
    """
    blocs = _blocs_texte(path)
    if not blocs:
        return []
    fin = blocs[-1][0]
    utiles = [b for b in blocs
              if len(b[1]) >= _REPERE_MIN_LETTRES
              and 30.0 <= b[0] <= max(30.0, fin - 30.0)]
    if not utiles:
        utiles = blocs
    if len(utiles) <= n:
        return utiles
    pas = len(utiles) / n
    return [utiles[min(len(utiles) - 1, int(i * pas + pas / 2))]
            for i in range(n)]


def _blocs_texte(path: Path) -> list[tuple[float, str]]:
    """(instant, texte) de chaque réplique. Vide sur un format non textuel."""
    texte = _read_text(path)
    out: list[tuple[float, str]] = []

    if path.suffix.lower() in (".ass", ".ssa"):
        for ligne in texte.splitlines():
            m = _ASS_LINE.match(ligne.strip())
            if m:
                h, mi, sec, cs = (int(g) for g in m.groups()[:4])
                # Le texte d'un Dialogue ASS suit le neuvième champ.
                champs = ligne.split(",", 9)
                if len(champs) == 10:
                    out.append((h * 3600 + mi * 60 + sec + cs / 100.0,
                                _nettoie(champs[9])))
        return out

    for bloc in re.split(r"\n\s*\n", texte):
        m = _SRT_TIME.search(bloc)
        if not m:
            continue
        lignes = [l for l in bloc.splitlines()
                  if "-->" not in l and not l.strip().isdigit()]
        contenu = _nettoie(" ".join(lignes))
        if contenu:
            out.append((_bornes(m)[0], contenu))
    return out


def _nettoie(texte: str) -> str:
    """Retire le balisage d'affichage : il gêne la lecture, pas le repérage."""
    t = re.sub(r"\{\\[^}]*\}", "", texte)        # overrides ASS
    t = re.sub(r"</?[a-zA-Z][^>]*>", "", t)      # balises HTML du SubRip
    t = t.replace("\\N", " ").replace("﻿", "")
    return re.sub(r"\s+", " ", t).strip()


class ExtractionImpossible(ErreurAffichable):
    """Une piste de sous-titres qu'on ne sait pas sortir en texte, avec sa cause."""


# Ce que ffmpeg répond quand on lui demande du texte depuis une image.
_ENCODAGE_IMAGE = "only possible from text to text or bitmap to bitmap"


def extract_subtitle(video: Path, ffmpeg_index: int,
                     progress: Callable[[float], None] | None = None,
                     duration: float = 0.0) -> Path:
    """
    Sort une piste de sous-titres embarquée du conteneur, vers un .srt temporaire.

    read_cues() ne sait lire qu'un fichier texte. Une piste greffée depuis un
    mkv ou un mp4 — le cas courant quand le donneur est un autre montage du
    même épisode — n'a donc aucune réplique lisible tant qu'elle n'en est pas
    extraite.

    Le conteneur se lit **en entier** : les paquets d'un sous-titre sont
    entrelacés jusqu'à la fin. Aucun délai fixe — 120 s tuaient ffmpeg sur
    tout gros donneur hors SSD, et le refus accusait un « sous-titre image »
    (CR-35) — mais une progression, si `progress` et `duration` sont donnés.

    Lève `ExtractionImpossible` : sous-titre image (PGS, VobSub), qui ne
    contient pas de texte, ou autre échec, dit tel quel.
    """
    from . import temporaire
    out = temporaire.dossier() / f"{video.stem}_{ffmpeg_index}_[sync].srt"
    cmd = [_ffmpeg_path, "-y", "-v", "error", "-nostats", "-progress", "pipe:1",
           "-i", str(video), "-map", f"0:s:{ffmpeg_index}",
           "-c:s", "srt", str(out)]
    try:
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                encoding="utf-8", errors="replace")
    except OSError as e:
        raise ExtractionImpossible(N_("cannot extract the subtitle track: {detail}"),
                                   detail=e) from e
    assert proc.stdout is not None and proc.stderr is not None
    try:
        for ligne in proc.stdout:
            if progress and duration > 0 and ligne.startswith("out_time_us="):
                try:
                    progress(min(1.0, int(ligne.split("=", 1)[1]) / 1e6 / duration))
                except ValueError:
                    pass
        erreurs = proc.stderr.read()
        code = proc.wait()
    finally:
        proc.stdout.close()                     # IE-196
        proc.stderr.close()
    if code == 0 and out.exists() and out.stat().st_size > 0:
        return out
    out.unlink(missing_ok=True)
    if _ENCODAGE_IMAGE in erreurs:
        raise ExtractionImpossible(N_("image subtitle (PGS, VobSub) — no text to "
                                      "correlate"))
    detail = (erreurs.strip().splitlines() or [f"code {code}"])[-1]
    raise ExtractionImpossible(N_("cannot extract the subtitle track: {detail}"),
                               detail=detail)


def delay_at(segments: list[Segment], t: float) -> int:
    """
    Décalage applicable à l'instant `t`, en millisecondes.

    Hors des plages connues, on prolonge celle du bord le plus proche plutôt
    que de retomber à zéro : un générique de fin au-delà de la dernière plage
    suit le même montage que ce qui le précède.
    """
    if not segments:
        return 0
    for seg in segments:
        if t < seg.end_s:
            return seg.delay_ms
    return segments[-1].delay_ms


def _srt_stamp(seconds: float) -> str:
    # Arrondir aux millisecondes **d'abord** : `8.450 - 2.450` vaut
    # 5,999999999999999, et arrondir la seule fraction écrivait `05,1000`, que
    # mkvmerge lit 5,100 s — 900 ms trop tôt (CR-36).
    ms = round(max(0.0, seconds) * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    sec, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"


def shift_srt(src: Path, segments: list[Segment], out: Path) -> Path:
    """
    Réécrit un `.srt` en appliquant un décalage propre à chaque plage.

    Seuls les horodatages sont touchés : le texte, la numérotation et tout ce
    que le fichier porte par ailleurs passent tels quels. C'est ce qui rend la
    correction exacte pour un sous-titre — contrairement à l'audio, il n'y a
    rien à rééchantillonner, juste des nombres à décaler.

    La plage est choisie sur l'instant de départ de la réplique : une réplique
    ne chevauche pas une coupure, qui tombe sur un noir sans dialogue.
    """
    text = _read_text(src)

    def _rewrite(m: re.Match) -> str:
        start, end = _bornes(m)
        d = delay_at(segments, start) / 1000.0
        return f"{_srt_stamp(start + d)} --> {_srt_stamp(end + d)}"

    out.write_text(_SRT_TIME.sub(_rewrite, text), encoding="utf-8")
    return out


# ─── Correction d'une piste audio ─────────────────────────────────────────────

# Une coupure est cherchée dans cette fenêtre autour de la frontière estimée.
# Mesuré : la corrélation place la bascule à moins de 2 s du silence réel ;
# 15 s laissent de la marge sans risquer d'attraper une autre pause.
CUT_SEARCH_S    = 15.0
# Un insert n'est pas toujours parfaitement muet — bruit de fond, fondu.
CUT_MIN_RATIO   = 0.75
# Centile d'énergie sous lequel on considère qu'il ne se passe rien
_SILENCE_PCTL   = 20


def find_silence(envelope: np.ndarray, center: int, need: int,
                 search: int) -> Optional[int]:
    """
    Début du silence le plus proche de `center`, long d'au moins `need` bins.

    Couper sur la frontière rendue par la corrélation serait imprudent : elle
    est juste à une seconde ou deux près, et deux secondes de décalage font la
    différence entre retirer un noir et amputer une réplique. Le silence, lui,
    est une borne physique — on s'y accroche.
    """
    if envelope.size == 0 or need <= 0:
        return None
    seuil = float(np.percentile(envelope, _SILENCE_PCTL))
    lo    = max(0, center - search)
    hi    = min(envelope.size, center + search)
    if hi - lo < need:
        return None

    bas     = envelope[lo:hi] < seuil
    minimum = int(need * CUT_MIN_RATIO)
    plages, debut = [], None
    for k, muet in enumerate(bas):
        if muet:
            if debut is None:
                debut = k
        else:
            if debut is not None and k - debut >= minimum:
                plages.append((debut, k))
            debut = None
    if debut is not None and bas.size - debut >= minimum:
        plages.append((debut, bas.size))
    if not plages:
        return None

    # Le silence dont le milieu est le plus proche de la frontière estimée
    a, b = min(plages, key=lambda p: abs((p[0] + p[1]) // 2 - (center - lo)))
    # La coupe est centrée sur le silence : si celui-ci est un peu plus court
    # que l'insert, l'erreur se répartit des deux côtés au lieu de tomber
    # entièrement sur une réplique.
    milieu = lo + (a + b) // 2
    return max(0, milieu - need // 2)


def plan_inserts(envelope: np.ndarray,
                 segments: list[Segment]) -> tuple[list[tuple[float, float]], list[str]]:
    """
    Points où allonger le donneur pour le ramener au montage de la cible.

    Retourne (insertions `(position, durée)` en secondes du donneur, frontières
    posées sans ancrage). Un décalage qui **croît** signifie que la cible porte
    du contenu que le donneur n'a pas : il faut donc pousser la suite plus
    tard, c'est-à-dire intercaler du silence — jamais en retirer.

    Les coordonnées des plages sont celles de la cible ; le donneur s'en déduit
    par `donneur = cible − décalage`.

    Les positions rendues **croissent strictement** — c'est ce qu'attend
    `build_retime_command`, et rien d'autre ne l'assure : une position en
    retrait est repoussée d'un bin sur la précédente, et signalée.
    """
    inserts: list[tuple[float, float]] = []
    approx:  list[str] = []
    # Dernière position retenue, en bins. Zéro est le début du donneur : une
    # insertion posée là rendrait déjà un premier segment vide.
    precedent = 0
    for gauche, droite in zip(segments, segments[1:]):
        saut = droite.delay_ms - gauche.delay_ms
        if saut <= 0:
            # Le donneur est plus long ici : il faudrait le recouper, ce qui
            # supprimerait du contenu. On préfère s'abstenir.
            approx.append(_("{time}: negative jump ({jump} ms), ignored").format(
                time=mmss(gauche.end_s), jump=saut))
            continue
        centre = int((gauche.end_s - gauche.delay_ms / 1000.0) * 1000 / BIN_MS)
        besoin = int(saut / BIN_MS)
        debut  = find_silence(envelope, centre, besoin,
                              int(CUT_SEARCH_S * 1000 / BIN_MS))
        if debut is None:
            # Sans silence où se loger, on pose quand même : allonger une
            # pause au mauvais endroit s'entend, mais n'efface rien.
            debut = centre
            approx.append(_("{time}: no silence found, insertion on the "
                            "estimated boundary").format(time=mmss(gauche.end_s)))

        # Les positions doivent croître, et rien ici ne l'assurait. Chaque
        # frontière cherche son silence pour elle dans ±15 s, et `find_silence`
        # recule encore de la moitié de l'insert pour le centrer : deux
        # bascules proches, ou un insert un peu long, suffisent à faire passer
        # une position avant la précédente.
        #
        # `build_retime_command` découpe alors le donneur en
        # `atrim=start=précédente:end=celle-ci` : l'étage rend un segment vide,
        # et le morceau compris entre les deux — déjà sorti dans le segment
        # d'avant — repart dans le suivant. Il se retrouve **deux fois** dans
        # la piste produite, qui passe pourtant le code retour et le contrôle
        # de taille.
        if debut <= precedent:
            recul = (precedent + 1 - debut) * BIN_MS / 1000.0
            approx.append(_("{time}: insertion point before the previous one, "
                            "moved by {shift} s").format(
                                time=mmss(gauche.end_s), shift=f"{recul:.2f}"))
            debut = precedent + 1
        precedent = debut
        inserts.append((debut * BIN_MS / 1000.0, saut / 1000.0))
    return inserts, approx


def build_retime_command(donor: Path, audio_index: int,
                         inserts: list[tuple[float, float]], out: Path,
                         bitrate_kbps: int = 192) -> list[str]:
    """
    Commande ffmpeg produisant la piste allongée aux points demandés.

    `atrim` découpe à l'échantillon près, là où une copie de flux se calerait
    sur la trame la plus proche : sur cinq jointures, ces arrondis
    s'accumuleraient en une dérive audible. Le prix est une génération de
    réencodage, négligeable sur une piste déjà compressée.

    Le silence intercalé est un extrait du donneur lui-même passé à `volume=0`,
    et non un `anullsrc` : il porte ainsi d'office la fréquence
    d'échantillonnage et la disposition de canaux de la piste, que `concat`
    exige identiques sur tous ses segments.

    Les positions doivent croître strictement — `plan_inserts` s'en charge.
    Lève ValueError sinon : un `atrim` à l'envers ne se voit nulle part en aval.
    """
    if not inserts:
        raise ErreurAffichable(N_("No insertion to apply."))

    src = f"[0:a:{audio_index}]"
    filtres, etiquettes = [], []
    precedent = 0.0
    for k, (position, duree) in enumerate(inserts):
        # `plan_inserts` l'assure ; le vérifier ici rend l'invariant explicite
        # et bruyant. Une position en retrait produit un `atrim` dont la fin
        # précède le début : segment vide, et le donneur compris entre les deux
        # positions sorti deux fois. Rien en aval ne le détecte — mieux vaut ne
        # pas fabriquer la commande que rendre une piste fausse.
        if position <= precedent:
            raise ErreurAffichable(N_(
                "Insertion points not increasing: {position} s after "
                "{previous} s."), position=f"{position:.3f}",
                previous=f"{precedent:.3f}")
        filtres.append(f"{src}atrim=start={precedent:.3f}:end={position:.3f},"
                       f"asetpts=PTS-STARTPTS[k{k}]")
        filtres.append(f"{src}atrim=start=0:end={duree:.3f},"
                       f"asetpts=PTS-STARTPTS,volume=0[g{k}]")
        etiquettes += [f"[k{k}]", f"[g{k}]"]
        precedent = position
    n = len(inserts)
    filtres.append(f"{src}atrim=start={precedent:.3f},asetpts=PTS-STARTPTS[k{n}]")
    etiquettes.append(f"[k{n}]")

    filtres.append(f"{''.join(etiquettes)}concat=n={len(etiquettes)}:v=0:a=1[out]")

    return [_ffmpeg_path, "-y", "-v", "error",
            # Progression sur stdout : le réencodage est la phase longue,
            # une barre figée pendant plusieurs minutes passe pour un blocage.
            "-progress", "pipe:1", "-nostats",
            "-i", str(donor),
            "-filter_complex", ";".join(filtres),
            "-map", "[out]",
            "-c:a", "aac", "-b:a", f"{bitrate_kbps}k",
            str(out)]


def _cue_mask(cues: list[tuple[float, float]], n_bins: int,
              ratio: tuple[int, int] = (1, 1)) -> np.ndarray:
    """Masque binaire des répliques, éventuellement rééchelonné."""
    mask  = np.zeros(n_bins, dtype=np.float32)
    scale = ratio[0] / ratio[1]
    for start, end in cues:
        a = int(start * scale * 1000 / BIN_MS)
        b = int(end   * scale * 1000 / BIN_MS)
        if b <= 0 or a >= n_bins:
            continue
        mask[max(0, a):min(n_bins, b)] = 1.0
    return mask


# ─── Corrélation ──────────────────────────────────────────────────────────────

def _rescale(sig: np.ndarray, ratio: tuple[int, int]) -> np.ndarray:
    """Rééchantillonne un signal sur un axe temporel étiré."""
    if ratio == (1, 1) or sig.size == 0:
        return sig
    scale = ratio[0] / ratio[1]
    n_out = max(1, int(sig.size * scale))
    src   = np.linspace(0, sig.size - 1, n_out)
    return np.interp(src, np.arange(sig.size), sig).astype(np.float32)


def _best_lag(ref: np.ndarray, sig: np.ndarray) -> tuple[int, float, float]:
    """
    Décalage de `sig` par rapport à `ref`, corrélation de Pearson, saillance.

    Les deux signaux sont centrés avant la FFT : sans ça, la composante
    continue domine et l'argmax ne veut plus rien dire. C'est l'erreur
    classique sur ce calcul.

    La saillance mesure de combien le pic dépasse le reste de la courbe.
    C'est elle qui distingue un vrai alignement d'une coïncidence : deux
    signaux de parole sans rapport corrèlent toujours un peu, mais leur
    courbe reste plate — aucun décalage ne se détache.
    """
    if ref.size == 0 or sig.size == 0:
        return 0, 0.0, 0.0

    n = 1 << int(np.ceil(np.log2(ref.size + sig.size)))
    a = ref - ref.mean()
    b = sig - sig.mean()
    corr = np.fft.irfft(np.fft.rfft(a, n) * np.conj(np.fft.rfft(b, n)), n)

    # Les décalages négatifs se lisent en fin de tableau (repliement circulaire)
    idx = int(np.argmax(corr))
    lag = idx if idx <= n // 2 else idx - n

    # Écart-type robuste : la médiane des écarts absolus ignore le pic
    med = float(np.median(corr))
    mad = float(np.median(np.abs(corr - med)))
    salience = (float(corr[idx]) - med) / (1.4826 * mad) if mad > 0 else 0.0

    return lag, _pearson_at(a, b, lag), salience


def _pearson_at(a: np.ndarray, b: np.ndarray, lag: int) -> float:
    """Corrélation de Pearson sur la partie commune aux deux signaux."""
    if lag >= 0:
        x, y = a[lag:], b[:a.size - lag]
    else:
        x, y = a[:b.size + lag], b[-lag:]
    n = min(x.size, y.size)
    if n < 100:                      # trop peu de recouvrement pour conclure
        return 0.0
    x, y = x[:n] - x[:n].mean(), y[:n] - y[:n].mean()
    denom = float(np.sqrt(np.dot(x, x) * np.dot(y, y)))
    return float(np.dot(x, y) / denom) if denom > 0 else 0.0


def _cross_validate(ref: np.ndarray, sig: np.ndarray,
                    lag: int) -> tuple[Optional[bool], int]:
    """
    Le décalage tient-il sur chaque tiers du film pris isolément ?

    C'est la preuve la plus solide dont on dispose, et elle ne dépend pas du
    niveau de corrélation. Mesuré sur un vrai film : un sous-titre juste donne
    trois tiers à 60 ms d'écart, un sous-titre mélangé les disperse sur
    192 secondes. Une corrélation de 0.20 peut donc être parfaitement bonne.

    Retourne (None, 0) si les segments sont trop courts pour conclure.
    """
    n = min(ref.size, sig.size)
    if n // 3 < _MIN_SEGMENT_BINS:
        return None, 0

    lags = []
    for k in range(3):
        a, b = k * n // 3, (k + 1) * n // 3
        seg_lag, _conf, _sal = _best_lag(ref[a:b], sig[a:b])
        lags.append(seg_lag)

    dispersion = (max(lags) - min(lags)) * BIN_MS
    worst_gap  = max(abs(l - lag) for l in lags) * BIN_MS
    return worst_gap <= CROSS_TOLERANCE_MS, dispersion


def _refine_boundary(ref: np.ndarray, sig: np.ndarray, approx: int,
                     lag_left: int, lag_right: int, span: int) -> int:
    """
    Situe précisément la bascule entre deux plages voisines.

    La passe grossière ne sait que désigner la fenêtre où le décalage change ;
    la fenêtre qui chevauche la bascule reçoit celui de ses deux décalages qui
    y domine. On balaie donc l'intervalle en cherchant le point qui maximise la
    corrélation des deux côtés, chacun à *son* décalage.
    """
    n  = min(ref.size, sig.size)
    lo = max(0, approx - span)
    hi = min(n, approx + span)
    step = max(1, int(_BOUNDARY_STEP_S * 1000 / BIN_MS))
    if hi - lo < 4 * step:
        return approx

    best, best_score = approx, -2.0
    for split in range(lo + step, hi - step, step):
        score = (_pearson_at(ref[lo:split],  sig[lo:split],  lag_left)
                 + _pearson_at(ref[split:hi], sig[split:hi], lag_right))
        if score > best_score:
            best_score, best = score, split
    return best


# Bornes de la voie « accord entre fenêtres ». Un décalage de montage est
# petit — quelques secondes de coupure, pas des minutes. Chercher loin n'ajoute
# que des candidats fantômes : mesuré sur un cas réel, une recherche à ±90 s
# rendait douze réponses incohérentes là où ±12 s faisait apparaître l'escalier
# du premier coup.
_ACCORD_MAX_LAG_S   = 30.0
_ACCORD_WINDOW_S    = 150.0
_ACCORD_PAS_MS      = 100
# Part des fenêtres qui doivent avoir un pic exploitable. En deçà, il n'y a pas
# de structure à lire, seulement du bruit qui s'accorde par hasard.
_ACCORD_MIN_RETENUES = 0.55
# Part des fenêtres dont le décalage est partagé par au moins une autre, sur
# **tout** le film. Mesuré : 70 % sur un cas vrai, 25 % sur deux signaux sans
# rapport. C'est ce critère, et non l'accord entre voisines immédiates, qui
# sépare une structure d'une coïncidence — une seule fenêtre bruitée suffisait
# à casser une suite de voisines, alors qu'elle ne change rien à un décompte
# global.
_ACCORD_MIN_COHERENCE = 0.60


def _lag_borne(x: np.ndarray, y: np.ndarray, max_lag_s: float,
               pas_ms: int, centre_ms: int = 0) -> tuple[Optional[int], float]:
    """Meilleur décalage dans une fenêtre de recherche bornée, et sa saillance.

    Retourne `None` quand le pic tombe **sur la borne** : c'est le signe qu'il
    n'y a pas de pic du tout et que la corrélation s'échappe. Ces fenêtres-là
    doivent être écartées, pas moyennées — c'est ce qui distingue un palier
    d'un artefact.
    """
    a = x.astype(float) - x.mean()
    b = y.astype(float) - y.mean()
    if a.std() == 0 or b.std() == 0:
        return None, 0.0
    m      = int(max_lag_s * 1000 / BIN_MS)
    pas    = max(1, pas_ms // BIN_MS)
    # Surtout pas `c` : la boucle s'en sert pour la corrélation, et l'écrasait
    # silencieusement. Le contrôle de borne comparait alors un décalage à un
    # coefficient — il ne se déclenchait plus jamais avec un centre proche de
    # zéro, et toujours avec un centre lointain.
    centre = int(round(centre_ms / BIN_MS))
    scores: list[tuple[float, int]] = []
    for d in range(centre - m, centre + m + 1, pas):
        u, v = ((a[d:], b[:len(b) - d]) if d > 0 else
                (a, b) if d == 0 else (a[:len(a) + d], b[-d:]))
        k = min(len(u), len(v))
        if k < 400:
            continue
        c = float(np.dot(u[:k], v[:k])
                  / (np.linalg.norm(u[:k]) * np.linalg.norm(v[:k]) + 1e-9))
        scores.append((c, d))
    if not scores:
        return None, 0.0
    scores.sort(reverse=True)
    meilleur, d = scores[0]
    if abs(d - centre) >= m - pas:
        return None, 0.0                 # collé à la borne : pas de pic
    saillance = meilleur - float(np.median([c for c, _lag in scores]))
    return int(round(d * BIN_MS)), saillance


def _segments_par_accord(ref: np.ndarray, sig: np.ndarray, *,
                         centre_ms: int = 0,
                         max_lag_s: float = _ACCORD_MAX_LAG_S) -> list[Segment]:
    """Paliers déduits de l'**accord entre fenêtres voisines**, non de l'amplitude.

    La voie ordinaire juge une corrélation sur sa force. Certains couples n'y
    arrivent jamais : un sous-titre dont l'adaptation diffère de celle du
    doublage ne décalque pas la parole, et plafonne — mesuré — à 0,117 pour un
    seuil de 0,25, *même parfaitement aligné*. Aucun seuil d'amplitude ne le
    sauvera.

    Mais son décalage, lui, est stable : des fenêtres voisines tombent sur la
    même valeur à quelques dizaines de millisecondes près, et cette régularité
    ne s'obtient pas par hasard. C'est elle qu'on lit ici.

    Rien n'est appliqué d'office : la fonction rend des plages, que
    l'utilisateur consulte puis applique. Le garde-fou contre un décalage faux
    reste entier.
    """
    n = min(ref.size, sig.size)
    if n < 2 * _MIN_SEGMENT_BINS:
        return []
    fen = int(_ACCORD_WINDOW_S * 1000 / BIN_MS)
    if n < 4 * fen:
        return []                        # moins de quatre fenêtres : rien à croiser

    mesures: list[tuple[int, int, Optional[int], float]] = []
    for k in range(n // fen):
        a, b = k * fen, min((k + 1) * fen, n)
        lag, sal = _lag_borne(ref[a:b], sig[a:b], max_lag_s, _ACCORD_PAS_MS,
                              centre_ms)
        mesures.append((a, b, lag, sal))

    trouves = [m[2] for m in mesures if m[2] is not None]
    if len(trouves) < _ACCORD_MIN_RETENUES * len(mesures):
        return []

    # Un décalage n'est crédible que s'il revient. On compte, sur tout le film,
    # combien de fenêtres partagent leur valeur avec au moins une autre : c'est
    # la cohérence. Elle ne dépend pas de l'ordre des fenêtres, donc une
    # fenêtre bruitée ne casse rien — là où une suite de voisines s'interrompt
    # au premier accroc.
    def _partage(lag: int) -> bool:
        return sum(1 for autre in trouves
                   if abs(autre - lag) <= CROSS_TOLERANCE_MS) >= 2

    coherents = [lag for lag in trouves if _partage(lag)]
    if len(coherents) < _ACCORD_MIN_COHERENCE * len(mesures):
        return []

    # Regroupement des fenêtres voisines. Une fenêtre sans pic, ou dont le
    # décalage n'est partagé par aucune autre, n'interrompt pas un palier :
    # elle le traverse sans rien dire.
    runs: list[list] = []
    for a, b, lag, sal in mesures:
        if lag is None or not _partage(lag):
            if runs:
                runs[-1][1] = b          # le palier court toujours
            continue
        if runs and abs(lag - runs[-1][2]) <= CROSS_TOLERANCE_MS:
            runs[-1][1] = b
            runs[-1][3] = max(runs[-1][3], sal)
            runs[-1][4] += 1
        else:
            runs.append([a, b, lag, sal, 1])

    # Un palier d'une seule fenêtre ne prouve rien : c'est le point de départ
    # de tout ce raisonnement, il ne peut pas en être la conclusion.
    runs = [r for r in runs if r[4] >= 2]
    if not runs:
        return []

    # Écarter un palier isolé peut couper en deux un palier qui n'en formait
    # qu'un. On recolle ce qui s'accorde : deux plages voisines de même
    # décalage ne décrivent pas deux montages.
    fusionnes: list[list] = []
    for r in runs:
        if fusionnes and abs(r[2] - fusionnes[-1][2]) <= CROSS_TOLERANCE_MS:
            fusionnes[-1][1] = r[1]
            fusionnes[-1][3] = max(fusionnes[-1][3], r[3])
            fusionnes[-1][4] += r[4]
        else:
            fusionnes.append(r)
    runs = fusionnes

    # Écarter les paliers isolés laisse des trous. Or `delay_at` lit la
    # première plage qui couvre l'instant : un trou lui ferait rendre le
    # décalage du palier *suivant* sur une zone qui appartient au précédent.
    # On recoud donc bout à bout, et la dernière plage court jusqu'à la fin.
    runs[0][0] = 0
    for i in range(len(runs) - 1):
        runs[i][1] = runs[i + 1][0]
    runs[-1][1] = n

    # Le décalage de la passe grossière a été mesuré sur une fenêtre étroite.
    # Remesuré sur l'étendue définitive, il gagne en précision — mesuré sur un
    # cas réel : +100 ms devient +300, +1000 devient +1500.
    for run in runs:
        a, b = run[0], run[1]
        if b - a >= _MIN_SEGMENT_BINS:
            lag, sal = _lag_borne(ref[a:b], sig[a:b], max_lag_s,
                                  _ACCORD_PAS_MS, centre_ms)
            if lag is not None:
                run[2], run[3] = lag, sal

    return [Segment(start_s=a * BIN_MS / 1000, end_s=b * BIN_MS / 1000,
                    delay_ms=lag, confidence=sal)
            for a, b, lag, sal, _x in runs]


def _segment_lags(ref: np.ndarray, sig: np.ndarray) -> list[Segment]:
    """
    Découpe le film en plages de décalage constant.

    N'est appelée qu'après l'échec du recoupement : si le décalage tient sur
    tout le film, il n'y a rien à découper. Retourne [] dès qu'on ne peut pas
    conclure — une plage unique n'apprend rien, et un film trop court ne donne
    pas de fenêtres exploitables.
    """
    n = min(ref.size, sig.size)
    if n < 2 * _MIN_SEGMENT_BINS:
        return []

    total_s = n * BIN_MS / 1000
    windows = int(round(total_s / _SEGMENT_WINDOW_S))
    windows = max(_SEGMENT_MIN_WINDOWS, min(_SEGMENT_MAX_WINDOWS, windows))
    win_len = n // windows
    if win_len < 100:                # moins d'une seconde : rien à corréler
        return []

    # 1. Décalage fenêtre par fenêtre
    coarse: list[tuple[int, int, int, float]] = []
    for k in range(windows):
        a, b = k * n // windows, (k + 1) * n // windows
        lag, conf, _sal = _best_lag(ref[a:b], sig[a:b])
        coarse.append((a, b, lag, conf))

    # 2. Fusion des fenêtres voisines qui s'accordent. Même tolérance que le
    #    recoupement : en deçà, c'est du bruit de mesure, pas une bascule.
    runs: list[list] = []
    for a, b, lag, conf in coarse:
        if runs and abs(lag - runs[-1][2]) * BIN_MS <= CROSS_TOLERANCE_MS:
            runs[-1][1] = b
            runs[-1][3] = max(runs[-1][3], conf)
        else:
            runs.append([a, b, lag, conf])
    if len(runs) < 2:
        return []

    # 2 bis. Un découpage n'a de sens que s'il montre une structure. Quand
    #        presque chaque fenêtre tombe sur son propre décalage, il n'y a pas
    #        de paliers à lire : c'est du bruit de corrélation, et en exhiber
    #        vingt serait pire que de ne rien dire.
    if len(runs) > windows // 2:
        return []
    if float(np.median([r[3] for r in runs])) < MIN_CONFIDENCE:
        return []

    # 3. Affinage des frontières. La borne trouvée est bridée à l'intérieur des
    #    deux plages : sur des plages courtes, les intervalles de recherche se
    #    chevauchent et un point de bascule pourrait remonter avant le début de
    #    la plage de gauche.
    for i in range(len(runs) - 1):
        split = _refine_boundary(ref, sig, runs[i][1],
                                 runs[i][2], runs[i + 1][2], win_len)
        split = max(runs[i][0] + 1, min(split, runs[i + 1][1] - 1))
        runs[i][1]     = split
        runs[i + 1][0] = split

    # 4. Décalage repris sur l'étendue définitive de chaque plage. Celui de la
    #    passe grossière a été mesuré sur des fenêtres qui chevauchaient une
    #    bascule : il en portait la moyenne, à quelques dizaines de ms près.
    #    Seules les plages assez longues sont remesurées : sous une minute, le
    #    même raisonnement que pour le recoupement s'applique — un extrait
    #    court ne prouve rien, et la fenêtre large de la passe grossière reste
    #    le meilleur estimateur disponible.
    for run in runs:
        a, b = run[0], run[1]
        if b - a >= _MIN_SEGMENT_BINS:
            lag, conf, _sal = _best_lag(ref[a:b], sig[a:b])
            run[2], run[3] = lag, conf

    return [Segment(start_s=a * BIN_MS / 1000, end_s=b * BIN_MS / 1000,
                    delay_ms=int(round(lag * BIN_MS)), confidence=conf)
            for a, b, lag, conf in runs]


def _segments(ref: np.ndarray, sig: np.ndarray) -> list[Segment]:
    """Paliers, par la voie ordinaire puis par l'accord entre fenêtres."""
    trouves = _segment_lags(ref, sig)
    return trouves if trouves else _segments_par_accord(ref, sig)


# Écart de corrélation au-delà duquel un ratio ne décrit plus le même contenu
# qu'un autre. Mesuré sur les deux situations que la grille doit distinguer :
# sur une paire étirée, le vrai ratio sort à 0.9955 et son plus proche voisin
# — 24/25 contre 24000/25025, deux valeurs à 0.1 % l'une de l'autre — à 0.7993.
_RATIO_CONF_MARGIN = 0.10


def _search(ref: np.ndarray, build,
            progress: Optional[Progress] = None,
            ) -> tuple[int, tuple[int, int], float, float]:
    """
    Cherche (décalage, ratio) sur la grille et retient le meilleur candidat.

    `build(ratio)` produit le signal candidat pour un ratio donné.

    Une dérive d'étirement étale le pic au point de le rendre illisible : on ne
    peut pas mesurer le décalage puis le ratio, il faut essayer chaque ratio et
    regarder lequel tient. À l'intérieur d'un ratio, c'est bien la saillance qui
    dit si le pic vaut quelque chose — un mauvais alignement garde une
    corrélation moyenne honorable tout en n'ayant plus aucun pic.

    **Mais la saillance ne se compare pas d'un ratio à l'autre.** `_rescale`
    change la longueur du signal ; la médiane et le MAD qui normalisent la
    saillance sont calculés sur une courbe de corrélation d'une autre taille,
    donc sur une autre échelle. Comparer ces nombres entre eux revient à
    comparer des températures en degrés et en kelvins.

    Mesuré sur *The Fall* S02E06, VO 1080p contre VF 720p :

    | ratio | décalage | Pearson | saillance |
    |---|---|---|---|
    | (1, 1) | −10 ms | **0.83** | 546 |
    | (24000, 25025) | +160 280 ms | 0.26 | **1008** |

    Les deux pistes sont alignées à dix millisecondes près. Le classement par
    saillance seule élisait pourtant le ratio PAL, sur une corrélation de 0.26
    — du bruit — et la mesure était refusée sans que rien n'explique pourquoi.

    La corrélation choisit donc le ratio, la saillance départage à corrélation
    comparable.
    """
    candidats: list[tuple[int, tuple[int, int], float, float]] = []
    for k, ratio in enumerate(RATIO_GRID, start=1):
        lag, conf, salience = _best_lag(ref, build(ratio))
        candidats.append((lag, ratio, conf, salience))
        if progress:
            progress(DECODE_SHARE + (1 - DECODE_SHARE) * k / len(RATIO_GRID))

    meilleure = max(c[2] for c in candidats)
    retenus   = [c for c in candidats if c[2] >= meilleure - _RATIO_CONF_MARGIN]
    return max(retenus, key=lambda c: c[3])


# ─── Mesures ──────────────────────────────────────────────────────────────────

def confidence_floor(n_events: int) -> float:
    """
    Confiance minimale exigible pour `n_events` répliques.

    Le plancher de bruit d'une corrélation décroît en 1/√N : mesuré, un
    fichier sans rapport atteint 0.35 avec 30 répliques mais retombe à 0.10
    avec 340. Un seuil fixe serait donc soit trop laxiste sur les fichiers
    courts, soit trop sévère sur les longs.
    """
    if n_events <= 0:
        return 1.0
    return max(MIN_CONFIDENCE, 2.46 / np.sqrt(n_events))


def _finish(lag: int, ratio: tuple[int, int], conf: float, salience: float,
            floor: float = MIN_CONFIDENCE, n_events: int = 0,
            speech_ratio: float = 0.0, agreed: Optional[bool] = None,
            dispersion_ms: int = 0,
            segments: Optional[list[Segment]] = None) -> SyncResult:
    candidate = int(round(lag * BIN_MS))
    common = dict(best_delay_ms=candidate, floor=floor,
                  n_events=n_events, speech_ratio=speech_ratio,
                  cross_checked=bool(agreed), dispersion_ms=dispersion_ms,
                  segments=segments or [])

    # Le recoupement par tiers tranche quand il est disponible : il constate
    # que le décalage tient sur tout le film, ce qu'aucun seuil de corrélation
    # ne sait faire. Mesuré sur un vrai film, un alignement juste sortait à
    # 0.20 — sous le seuil — avec trois tiers concordants à 60 ms.
    if agreed is not None:
        rejected = not agreed
    else:
        rejected = salience < MIN_SALIENCE or conf < floor

    if rejected:
        res = SyncResult(
            delay_ms=0, stretch=None, confidence=conf, ok=False, **common,
        )
        res.reason = res.diagnosis()
        return res

    res = SyncResult(
        delay_ms=candidate,
        stretch=None if ratio == (1, 1) else ratio,
        confidence=conf, ok=True, **common,
    )
    if not res.sure:
        res.reason = _("medium correlation ({value}) — check the result "
                       "before muxing").format(value=f"{conf:.2f}")
    return res


def measure_audio(target: Path, donor: Path, donor_track: int = 0,
                  progress: Optional[Progress] = None,
                  duration: float = 0.0) -> SyncResult:
    """Décalage d'une piste audio donneuse par rapport à l'audio de la cible."""
    expected = int(duration * 1000 / BIN_MS)
    # Deux décodages : chacun occupe la moitié de la phase de décodage
    ref = _decode_envelope(
        target, 0, (lambda f: progress(f / 2)) if progress else None, expected)
    sig = _decode_envelope(
        donor, donor_track,
        (lambda f: progress(DECODE_SHARE / 2 + f / 2)) if progress else None,
        expected)
    if ref.size == 0 or sig.size == 0:
        return SyncResult(0, None, 0.0, False, _("no usable audio"))

    mask   = _speech_mask(ref)
    speech = float(mask.mean())
    drift  = abs(ref.size - sig.size) / max(ref.size, sig.size)
    lag, ratio, conf, salience = _search(
        ref, lambda r: _rescale(sig, r), progress)
    scaled = _rescale(sig, ratio)
    agreed, dispersion = _cross_validate(ref, scaled, lag)
    # Le découpage ne sert qu'à expliquer un refus : quand le décalage tient
    # sur tout le film, il n'y a rien à découper et le cas nominal ne paie rien.
    segments = _segments(ref, scaled) if agreed is False else []
    res = _finish(lag, ratio, conf, salience, speech_ratio=speech,
                  n_events=_count_speech_blocks(mask),
                  agreed=agreed, dispersion_ms=dispersion, segments=segments)
    if res.ok and ratio == (1, 1) and drift > MAX_DURATION_DRIFT:
        res.warning = _("durations {gap} apart — check that it is the same "
                        "cut").format(gap=f"{drift:.0%}")
    return res


def retime_audio(donor: Path, audio_index: int, segments: list[Segment],
                 out: Path, bitrate_kbps: int = 192,
                 progress: Optional[Progress] = None
                 ) -> tuple[Optional[Path], list[str]]:
    """
    Fabrique une piste audio recalée sur le montage de la cible.

    Retourne (fichier produit, frontières non résolues). Le fichier est None
    si aucune coupure n'a pu être placée : mieux vaut ne rien produire qu'une
    piste amputée au mauvais endroit.

    Une piste corrigée se greffe ensuite avec un décalage nul, comme n'importe
    quel donneur — c'est ce qui permet de ne rien changer à l'aval.
    """
    envelope = _decode_envelope(
        donor, audio_index,
        (lambda f: progress(f * DECODE_SHARE)) if progress else None)
    if envelope.size == 0:
        return None, [_("no usable audio in the donor")]

    inserts, approx = plan_inserts(envelope, segments)
    if not inserts:
        return None, approx or [_("no usable insertion")]

    # Durée attendue en sortie : l'enveloppe du donneur, allongée des insertions
    duree = envelope.size * BIN_MS / 1000.0 + sum(d for _pos, d in inserts)

    cmd = build_retime_command(donor, audio_index, inserts, out, bitrate_kbps)
    try:
        # Un seul tube, comme `muxer.MuxProcess`. Deux tubes dont un seul est
        # lu au fil de l'eau se bloquent dès que le second est plein : ffmpeg
        # reste suspendu sur son écriture, ne sort jamais, et la boucle de
        # lecture n'atteint jamais la fin de l'autre. Le graphe monté ici
        # aligne `2N+1` étages devant un `concat` — un diagnostic par étage
        # suffit à remplir les 64 Ko du tampon, et la barre d'avancement se
        # fige alors sans qu'aucune erreur ne remonte.
        #
        # Voir scanner._ffprobe_json : lire dans l'encodage local
        # tue le thread de lecture dès qu'un nom de fichier en sort.
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, bufsize=1,
                                encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError) as e:
        return None, [_("ffmpeg failed: {error}").format(error=e)]

    # Ce que `-progress` écrit tient en `clé=valeur` ; tout le reste vient de
    # `-v error`. On ne garde que la fin : le message utile est le dernier, et
    # un graphe en défaut peut en produire des centaines.
    erreurs: deque[str] = deque(maxlen=_ERREURS_GARDEES)
    if proc.stdout is not None:
        for brute in proc.stdout:
            ligne = brute.rstrip()
            if not _LIGNE_PROGRES.match(ligne):
                if ligne:
                    erreurs.append(ligne)
                continue
            if progress and duree > 0 and ligne.startswith("out_time_ms="):
                try:
                    fait = int(ligne.split("=", 1)[1]) / 1_000_000.0
                except ValueError:
                    continue
                part = min(1.0, max(0.0, fait / duree))
                progress(DECODE_SHARE + (1 - DECODE_SHARE) * part)
        proc.stdout.close()                     # IE-196
    code = proc.wait()

    if code != 0 or not out.exists() or out.stat().st_size == 0:
        detail = erreurs[-1] if erreurs else _("code {code}").format(code=code)
        return None, [_("ffmpeg failed: {error}").format(error=detail)]

    if progress:
        progress(1.0)
    return out, approx


# Autour d'un point d'ancrage, la recherche n'a plus besoin d'être large : le
# décalage est connu à quelques secondes près. Cette marge couvre les paliers
# d'un montage différent sans rouvrir la porte aux candidats fantômes.
ANCRE_MARGE_S = 12.0


# Écart toléré entre le point donné par l'utilisateur et ce que l'analyse
# retrouve. Au-delà, l'un des deux se trompe : le dire vaut mieux que choisir.
ANCRE_ACCORD_MS = 2_000


def accord_avec_ancre(segments: list[Segment], centre_ms: int,
                      tolerance_ms: int = ANCRE_ACCORD_MS) -> bool:
    """Au moins une plage confirme-t-elle le point donné par l'utilisateur ?

    Un point d'ancrage faux ne rend pas la recherche muette : elle trouve un
    pic secondaire, et sa régularité suffit à composer des plages d'allure
    honnête — mesuré, +1600 ms là où l'utilisateur annonçait −8000. Le
    désaccord entre les deux est justement ce qui trahit l'erreur.
    """
    return any(abs(seg.delay_ms - centre_ms) <= tolerance_ms
               for seg in segments)


def measure_with_anchor(video: Path, subtitle: Path, *,
                        sous_titre_s: float, entendu_s: float,
                        progress: Optional[Progress] = None,
                        duration: float = 0.0,
                        donor_track: Optional[int] = None) -> "SyncResult":
    """Recale un sous-titre à partir d'un point donné par l'utilisateur.

    Certains couples ne se mesurent pas : un sous-titre dont l'adaptation
    diffère de celle du doublage plafonne sous le seuil de confiance **même
    parfaitement aligné** — mesuré, 0,117 pour un seuil de 0,25. La corrélation
    n'y est pas fiable, mais elle reste utilisable si on lui dit où chercher.

    L'utilisateur fournit ce point : « la réplique écrite à `sous_titre_s` est
    entendue à `entendu_s` ». La recherche est alors centrée sur cet écart et
    resserrée à ±12 s, ce qui suffit à retrouver les paliers d'un montage
    différent sans rouvrir la porte aux candidats fantômes.

    Retourne un `SyncResult` porteur de plages, jamais appliquées d'office.
    """
    path = subtitle
    if subtitle.suffix.lower() not in _TEXT_SUB_EXT:
        if donor_track is None:
            return SyncResult(0, None, 0.0, False,
                              _("embedded track without a track index"))
        try:
            path = extract_subtitle(subtitle, donor_track, progress, duration)
        except ExtractionImpossible as e:
            return SyncResult(0, None, 0.0, False, texte_erreur(e))

    cues = read_cues(path)
    if not cues:
        return SyncResult(0, None, 0.0, False, _("no readable subtitle line"))

    envelope = _decode_envelope(video, 0, progress,
                                int(duration * 1000 / BIN_MS))
    if envelope.size == 0:
        return SyncResult(0, None, 0.0, False, _("no audio in the video"))

    ref    = _speech_mask(envelope)
    sig    = _cue_mask(cues, ref.size, (1, 1))
    centre = int(round((entendu_s - sous_titre_s) * 1000))

    segments = _segments_par_accord(ref, sig, centre_ms=centre,
                                    max_lag_s=ANCRE_MARGE_S)
    if not segments:
        # Rien de structuré : le point donné reste la meilleure réponse, et
        # c'est l'utilisateur qui l'a mesuré. On le rend tel quel.
        return SyncResult(centre, None, MIN_CONFIDENCE, True,
                          _("offset taken from the anchor point — no step "
                            "detected beyond"), floor=MIN_CONFIDENCE)

    if not accord_avec_ancre(segments, centre):
        trouves = ", ".join(f"{s.delay_ms:+d} ms" for s in segments[:3])
        return SyncResult(0, None, 0.0, False,
                          _("the given point says {given} ms, the analysis "
                            "finds {found} — check both moments").format(
                                given=f"{centre:+d}", found=trouves),
                          floor=MIN_CONFIDENCE, anchor_mismatch=True)

    if len(segments) == 1:
        return SyncResult(segments[0].delay_ms, None, segments[0].confidence,
                          True, _("constant offset confirmed around the "
                                  "anchor point"),
                          floor=MIN_CONFIDENCE, segments=[])

    return SyncResult(centre, None, MIN_CONFIDENCE, False,
                      ngettext("{count} segment detected around the anchor "
                               "point — different cut",
                               "{count} segments detected around the anchor "
                               "point — different cut",
                               len(segments)).format(count=len(segments)),
                      floor=MIN_CONFIDENCE, segments=segments)


def measure_external_track(target: Path, track, progress=None,
                           duration: float = 0.0) -> "SyncResult":
    """Mesure une piste externe, quel que soit son type.

    **Traduit le tid mkvmerge en index ffmpeg**, ce qu'aucun appelant ne doit
    plus avoir à penser : les deux numérotations se ressemblent assez pour
    qu'on les confonde, et une piste mesurée sur le mauvais flux échoue sans
    dire pourquoi. Voir l'avertissement en tête de `core/muxer.py`.

    C'est le seul point d'entrée pour mesurer une `ExternalTrack` : l'écran de
    recalage et l'assistant s'en servent tous deux.
    """
    from .muxer import TrackKind, ffmpeg_stream_index

    idx = ffmpeg_stream_index(track.source_path, track.source_tid, track.kind)
    if track.kind == TrackKind.SUBTITLE:
        return measure_subtitle(target, track.source_path, progress=progress,
                                duration=duration, donor_track=idx)
    return measure_audio(target, track.source_path, idx, progress=progress,
                         duration=duration)


def measure_subtitle(video: Path, subtitle: Path,
                     progress: Optional[Progress] = None,
                     duration: float = 0.0,
                     donor_track: Optional[int] = None) -> SyncResult:
    """
    Décalage d'un sous-titre par rapport à la parole de la vidéo.

    `subtitle` est soit un fichier texte, soit un conteneur dont il faut
    extraire la piste `donor_track` (index ffmpeg parmi les sous-titres).
    """
    path = subtitle
    if subtitle.suffix.lower() not in _TEXT_SUB_EXT:
        if donor_track is None:
            return SyncResult(0, None, 0.0, False,
                              _("embedded track without a track index — "
                                "cannot extract it"))
        try:
            path = extract_subtitle(subtitle, donor_track, progress, duration)
        except ExtractionImpossible as e:
            return SyncResult(0, None, 0.0, False, texte_erreur(e))

    cues = read_cues(path)
    if not cues:
        return SyncResult(0, None, 0.0, False,
                          _("no readable subtitle line — unknown format or "
                            "empty file"))

    envelope = _decode_envelope(
        video, 0, progress, int(duration * 1000 / BIN_MS))
    if envelope.size == 0:
        return SyncResult(0, None, 0.0, False,
                          _("no audio in the video to serve as reference"))

    ref    = _speech_mask(envelope)
    n_bins = ref.size

    # Le signal d'un sous-titre est creux : on corrèle le fichier entier,
    # jamais des fenêtres de quelques secondes.
    lag, ratio, conf, salience = _search(
        ref, lambda r: _cue_mask(cues, n_bins, r), progress)
    scaled = _cue_mask(cues, n_bins, ratio)
    agreed, dispersion = _cross_validate(ref, scaled, lag)
    segments = _segments(ref, scaled) if agreed is False else []
    return _finish(lag, ratio, conf, salience,
                   floor=confidence_floor(len(cues)),
                   n_events=len(cues), speech_ratio=float(ref.mean()),
                   agreed=agreed, dispersion_ms=dispersion, segments=segments)

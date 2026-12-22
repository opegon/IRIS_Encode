"""
tui/screens/browser.py — Écran Browser IRIS ENCODE.

Navigation fichiers avec DataTable, sélection par case, colonnes redimensionnables.
"""
from __future__ import annotations

import logging
from copy import deepcopy
import math
import threading
from concurrent.futures import ThreadPoolExecutor
import shutil
from pathlib import Path
from typing import TYPE_CHECKING

from rich.cells import cell_len
from rich.text import Text
from textual import events, on, work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.screen import Screen
from textual.widgets import DataTable, ProgressBar, Static

from core.i18n import ErreurAffichable, N_, _, ngettext, pgettext, texte_erreur
from core import config as cfg_mod
from core import emplacements as emp_mod
from core import bluray, dvd, iso, preview
from core.annexes import supprimer_annexes
from core.decision import (
    Emphase,
    STYLE_PAR_EMPHASE,
    AudioAction, FileDecision, Reglages, VideoAction, appliquer_reglages, decide,
    ajuster_remux, force_skip_to_encode, reglages_explicites, sorties_audio,
    video_recopiee,
)
from core.scanner import (SCAN_WORKERS, analyser_entrelacement, deja_produit,
                          entrelacement_en_attente, scan, scan_directory_recursive)
from ..common import confirmer_greffes, sauver_config
from ..common import (barre_etat, colonne_fixe, SEP_ETAT,
    touche,
    cellule,
    tronquer_milieu,
    tronquer_nom,
    DV_VALUE_STYLES,
    estimate_encoding_duration,
    fmt_bytes,
    ecart_pct,
    fmt_duration,
    footer_line2,
    get_measured_speed,
)
from ..mixins import ColumnResizeMixin, TableNavMixin
from ..widgets.file_tree import FileNavigator, est_reseau
from ..widgets.entete import Entete
from ..widgets.footer import KeyFooter

if TYPE_CHECKING:
    from ..app import IrisEncodeApp

_LOG = logging.getLogger(__name__)

# ─── Constantes ───────────────────────────────────────────────────────────────

_DIR_ICON  = "📁"
_DISK_ICON = "💾"   # icône volume/disque
_ISO_ICON  = "💿"
_SHARE_ICON = "🌐"  # emplacement réseau (IE-161)
_FILE_ICON = "🎬"


# ─── Estimation de taille ─────────────────────────────────────────────────────

# Les cellules d'un lecteur réseau qui n'a pas encore répondu.
_MESURE_ATTENDUE = (Text("…", style="dim", no_wrap=True),) * 3


def _cellules_volume(volume: Path) -> tuple[Text, Text, Text]:
    """Espace libre, total et taux d'occupation d'un volume.

    Un lecteur vide ou un partage réseau injoignable fait lever `disk_usage` :
    on rend alors des tirets plutôt que de faire disparaître la ligne — le
    volume existe, c'est sa mesure qui manque.
    """
    try:
        usage = shutil.disk_usage(volume)
    except OSError:
        tiret = Text("—", style="dim", no_wrap=True)
        return tiret, Text("—", style="dim", no_wrap=True), Text("—", style="dim", no_wrap=True)

    part = (usage.used / usage.total * 100) if usage.total else 0
    # Un volume presque plein mérite d'être signalé : c'est là qu'un encodage
    # échouera faute de place.
    style_occupe = STYLE_PAR_EMPHASE[
        Emphase.ALERTE if part >= 90 else Emphase.ORDINAIRE]
    return (
        Text(fmt_bytes(usage.free), no_wrap=True),
        Text(fmt_bytes(usage.total), style="dim", no_wrap=True),
        Text(f"{part:.0f}%", style=style_occupe, no_wrap=True),
    )


def sources_reussies(lots: list) -> set[Path]:
    """Les sources encodées avec succès, tous lots confondus (UX-04)."""
    from .run import FileState
    return {s.decision.info.path for lot in lots for s in lot
            if s.state == FileState.SUCCESS}


def _sortie_recopiee(dec: FileDecision) -> bool:
    """La sortie pèsera-t-elle exactement ce que pèse la source ?

    Un remux ne recalcule aucune image : la sortie pèse ce que pèse la source,
    au RPU près — quelques mégaoctets sur un film. Une source Dolby Vision dont
    le RPU ne peut pas être réinjecté est dans le même cas : sa vidéo est
    recopiée, et l'estimer au débit cible annoncerait une réduction qui n'aura
    pas lieu.

    L'estimation et le dégradé lisent le même prédicat : une ligne dont la
    taille ne bouge pas ne doit pas non plus prendre de couleur.
    """
    return (dec.video.action in (VideoAction.STRIP_DV, VideoAction.REMUX)
            or video_recopiee(dec.video.action, dec.video.dv_action))


# Bornes du dégradé de la colonne Estim, en pourcentage d'écart à la source :
# gris tant que l'écart affiché reste dans ±5 %, teinte pleine à ±100 %, et
# au-delà la teinte ne bouge plus. Un gain ne dépasse jamais 100 % ; une perte
# peut, et reste orange.
_SEUIL_NEUTRE  =    5.0
_DEGRADE_GAIN  = -100.0
_DEGRADE_PERTE =  100.0
# Courbe logarithmique : la teinte avance vite sur les petits écarts, puis se
# tasse. Plus `_COURBURE` est grand, plus le début est raide.
_COURBURE      =   20.0
_TEINTE_NEUTRE = (138, 138, 138)   # gris
# Ni le gain ni la perte ne partent du gris : dès la sortie de la zone neutre,
# la teinte doit se lire. L'orange final est celui des alertes (#ff8700).
_TEINTE_GAIN_MIN  = (120, 200, 120)   # vert clair
_TEINTE_GAIN      = (  0, 230,  60)   # vert vif
_TEINTE_PERTE_MIN = (255, 190,  90)   # orange clair
_TEINTE_PERTE     = (255, 135,   0)   # orange sombre


def _teinte_estimation(delta_pct: float) -> str:
    """Style Rich d'un écart de taille : vert si la sortie maigrit, orange si
    elle grossit, gris quand l'écart affiché reste dans ±5 %.

    **Exception assumée à la table d'emphases** (`core.decision.Emphase`). Le
    vert y dit « traité sans réencodage » et cette colonne lui fait dire « la
    sortie est plus petite » ; sur une même ligne, le vert de la colonne
    Décision et celui d'Estim ne parlent donc pas de la même chose. C'est le
    prix d'une échelle continue, et il se paie ici seul : la table reste la
    seule autorité partout ailleurs, et aucune autre couleur n'est écrite en
    dur dans cet écran.
    """
    def _melange(a, b, k: float) -> str:
        k = max(0.0, min(1.0, k))
        r, v, bl = (round(x + (y - x) * k) for x, y in zip(a, b))
        return f"rgb({r},{v},{bl})"

    # Seuil lu sur la valeur arrondie : la cellule qui affiche « 5% » est grise.
    if abs(round(delta_pct)) <= _SEUIL_NEUTRE:
        return _melange(_TEINTE_NEUTRE, _TEINTE_NEUTRE, 0)

    def _progression(borne: float) -> float:
        x = (abs(delta_pct) - _SEUIL_NEUTRE) / (abs(borne) - _SEUIL_NEUTRE)
        x = max(0.0, min(1.0, x))
        return math.log1p(_COURBURE * x) / math.log1p(_COURBURE)

    if delta_pct < 0:
        return _melange(_TEINTE_GAIN_MIN, _TEINTE_GAIN, _progression(_DEGRADE_GAIN))
    return _melange(_TEINTE_PERTE_MIN, _TEINTE_PERTE, _progression(_DEGRADE_PERTE))


def _estimate_output_bytes(dec: FileDecision,
                           taille_source: int | None = None) -> int:
    """Taille estimée de sortie (vidéo + audio conservé).
    Retourne 0 si action=SKIP ou durée inconnue.

    `taille_source`, si l'appelant la connaît déjà, évite de relire le disque.
    """
    if dec.video.action == VideoAction.SKIP:
        return 0
    if _sortie_recopiee(dec):
        if taille_source is not None:
            return taille_source
        try:
            return dec.info.taille
        except OSError:
            return 0
    duration = dec.info.duration
    if duration <= 0:
        return 0
    video_bps = dec.video.target_bitrate
    audio_bps = 0
    for ad in sorties_audio(dec.audio):
        if ad.action == AudioAction.COPY:
            audio_bps += ad.track.bitrate or 192_000
        else:
            audio_bps += ad.output_bitrate
    total_bits = (video_bps + audio_bps) * duration
    return int(total_bits / 8)


def texte_estimation(dec: FileDecision, src_bytes: int) -> tuple[int, str, str]:
    """(octets estimés, texte, style) de la colonne « Estim. (Δ%) ».

    Une seule règle pour l'accueil et l'aperçu : l'aperçu en avait une copie,
    teinte d'alerte au lieu du dégradé et « (+0%) » pour une sortie recopiée
    (CR-137). 0 octet : rien à estimer, un tiret.
    """
    est = _estimate_output_bytes(dec, src_bytes)
    if est == 0:
        return 0, "—", "dim"
    if _sortie_recopiee(dec):
        # La sortie pèsera la taille de la source : l'écart vaut zéro, et
        # le poser sur le dégradé placerait la ligne en plein jaune — la
        # teinte la plus voyante — pour un cas où rien n'est recalculé.
        return est, fmt_bytes(est), "dim"
    if src_bytes > 0:
        delta = (est - src_bytes) * 100 / src_bytes
        return est, f"{fmt_bytes(est)} ({ecart_pct(delta)})", _teinte_estimation(delta)
    return est, fmt_bytes(est), ""

# ─── Filtre de l'accueil (L, Z)───────────────────────────────────────────────

FILTRE_TOUS = "tous"
FILTRE_DV   = "dv"      # Dolby Vision, tous profils
FILTRE_CODEC = "codec:"  # préfixe : `codec:hevc`, codec vidéo de la source
FILTRE_REMUX = "remux"   # vidéo bonne, pistes à rendre lisibles (IE-175)
# Par pistes de la source (2026-11-08) : retrouver les fichiers à convertir.
FILTRE_DTS   = "dts"                 # au moins une piste audio DTS, toutes variantes
FILTRE_SOUS_TITRES_IMAGE = "sous-titres-image"   # au moins un PGS, VobSub, DVB


def a_du_dts(info) -> bool:
    return any(p.codec.lower().startswith("dts") for p in info.audio_tracks)


def a_des_sous_titres_image(info) -> bool:
    return any(p.is_image_based for p in info.subtitle_tracks)


def type_image(info) -> str:
    """Le type d'image d'une source : son profil DV (`DV:P8.1`), `HDR` ou `SDR`."""
    if info.dv_profile is not None:
        return info.dv_label
    return "HDR" if info.is_hdr else "SDR"


def ligne_visible(dec: FileDecision, filtre: str, masquer_skip: bool,
                  cochee: bool) -> bool:
    """La ligne passe-t-elle le filtre ?

    Une ligne cochée reste visible quoi qu'il arrive : ce qui partira à
    l'encodage ne doit pas pouvoir disparaître de la vue.
    """
    if cochee:
        return True
    if masquer_skip and dec.video.action == VideoAction.SKIP:
        return False
    if filtre == FILTRE_TOUS:
        return True
    if filtre == FILTRE_REMUX:
        return dec.video.action == VideoAction.REMUX
    if filtre == FILTRE_DTS:
        return a_du_dts(dec.info)
    if filtre == FILTRE_SOUS_TITRES_IMAGE:
        return a_des_sous_titres_image(dec.info)
    if filtre.startswith(FILTRE_CODEC):
        return dec.info.codec.lower() == filtre[len(FILTRE_CODEC):]
    genre = type_image(dec.info)
    if filtre == FILTRE_DV:
        return genre.startswith("DV:")
    return genre == filtre


def options_filtre(decisions: list[FileDecision]) -> list[tuple[str, str]]:
    """Les choix du filtre, limités aux types et aux codecs présents, avec
    leur nombre. Un seul choix à la fois : type d'image ou codec."""
    genres  = [type_image(d.info) for d in decisions]
    dv      = sorted({g for g in genres if g.startswith("DV:")})
    options = [(FILTRE_TOUS, _("All files ({count})").format(count=len(genres)))]
    if dv:
        options.append((FILTRE_DV, _("Dolby Vision, all profiles ({count})").format(
            count=sum(g.startswith('DV:') for g in genres))))
        options += [(g, f"  {g} ({genres.count(g)})") for g in dv]
    if "HDR" in genres:
        options.append(("HDR", _("HDR10 / HLG, without DV ({count})").format(
            count=genres.count('HDR'))))
    if "SDR" in genres:
        options.append(("SDR", f"SDR ({genres.count('SDR')})"))
    remux = sum(d.video.action == VideoAction.REMUX for d in decisions)
    if remux:
        options.append((FILTRE_REMUX, _("Remux: audio / subtitles to convert "
                                        "({count})").format(count=remux)))
    dts = sum(a_du_dts(d.info) for d in decisions)
    if dts:
        # TRANSLATORS: home screen filter — files with at least one DTS audio track.
        options.append((FILTRE_DTS, _("DTS audio ({count})").format(count=dts)))
    images = sum(a_des_sous_titres_image(d.info) for d in decisions)
    if images:
        # TRANSLATORS: home screen filter — files with at least one picture-based
        # subtitle track (PGS, VobSub, DVB), as opposed to text (SRT, ASS).
        options.append((FILTRE_SOUS_TITRES_IMAGE,
                        _("Image subtitles: PGS, VobSub ({count})").format(count=images)))
    codecs =[d.info.codec.lower() for d in decisions if d.info.codec]
    options += [(FILTRE_CODEC + c,
                 _("Codec: {codec} ({count})").format(codec=c, count=codecs.count(c)))
                for c in sorted(set(codecs))]
    return options


def libelle_filtre(filtre: str) -> str:
    if filtre.startswith(FILTRE_CODEC):
        return filtre[len(FILTRE_CODEC):]
    return {FILTRE_TOUS: "", FILTRE_DV: "Dolby Vision",
            FILTRE_REMUX: "remux", FILTRE_DTS: "DTS",
            # TRANSLATORS: status bar, active filter: picture-based subtitles.
            FILTRE_SOUS_TITRES_IMAGE: _("image subtitles")}.get(filtre, filtre)


# ─── Tri de l'accueil (O) ─────────────────────────────────────────────────────

# Les critères, dans l'ordre du choix ; chacun porte le nom de sa colonne.
# Sens par défaut : le nom et le codec de A à Z, les grandeurs de la plus
# grande à la plus petite, l'estimation du plus fort gain à la plus forte perte.
TRI_NOM = "fichier"
TRIS: dict[str, bool] = {      # critère → décroissant par défaut
    "fichier": False, "taille": True, "resolution": True, "duree": True,
    "debit": True, "codec": False, "estim": False,
}


def cle_tri(dec: FileDecision, critere: str,
            taille: int | None) -> float | str | None:
    """La valeur d'une ligne pour le critère ; `None` si elle est inconnue."""
    info = dec.info
    if critere == "taille":
        return taille
    if critere == "resolution":
        return info.width * info.height or None
    if critere == "duree":
        return info.duration if info.duration > 0 else None
    if critere == "debit":
        return info.kbps or None
    if critere == "codec":
        return info.codec.lower() or None
    if critere == "estim":
        # L'écart affiché par la colonne Estim : un SKIP n'en a pas.
        est = _estimate_output_bytes(dec, taille)
        if not est or not taille:
            return None
        return 0.0 if _sortie_recopiee(dec) else (est - taille) * 100 / taille
    return None


def trier(decisions: list[FileDecision], critere: str, decroissant: bool,
          tailles: dict[Path, int | None],
          cochees: set[Path] = frozenset()) -> list[FileDecision]:
    """Les lignes dans l'ordre du critère.

    Le nom garde l'ordre du dossier (alphabétique). Une valeur inconnue va en
    fin de liste dans les deux sens ; à égalité, l'ordre du dossier tient.
    Une ligne SKIP cochée est triée sur l'estimation qu'elle affiche, celle
    du réencodage forcé.
    """
    if critere == TRI_NOM:
        return list(reversed(decisions)) if decroissant else list(decisions)
    valeurs = []
    for d in decisions:
        vue = (force_skip_to_encode(d)
               if d.info.path in cochees
               and d.video.action in (VideoAction.SKIP, VideoAction.STRIP_DV)
               else d)
        valeurs.append((d, cle_tri(vue, critere, tailles.get(d.info.path))))
    connues   = [(d, v) for d, v in valeurs if v is not None]
    inconnues = [d for d, v in valeurs if v is None]
    connues.sort(key=lambda dv: dv[1], reverse=decroissant)
    return [d for d, _v in connues] + inconnues


# Marqueurs de ligne dans la table
_ROW_TYPE_DIR   = "dir"
_ROW_TYPE_ISO   = "iso"     # une image de disque : `↵` l'ouvre (IE-224)
_ROW_TYPE_FILE  = "file"
_ROW_TYPE_EMPTY = "empty"  # placeholder dossier vide
# Un fichier que l'analyse n'a pas lu : montré grisé avec sa cause, jamais
# cochable — il disparaissait sans un mot (CR-75).
_ROW_TYPE_ILLISIBLE = "unreadable"
# Un fichier listé que l'analyse n'a pas encore atteint : son nom seul, aucune
# action ne le prend tant que sa décision n'est pas connue.
_ROW_TYPE_ATTENTE = "pending"

# Intervalle auquel l'interface relève les lignes analysées : un appel par
# fichier depuis les analyses aurait chargé la table sur un dossier de
# plusieurs centaines, et un relevé déclenché par l'arrivée d'un résultat
# retenait les lignes prêtes derrière un fichier lent.
_INTERVALLE_LIGNES = 0.25


class _Releve:
    """Ce que les analyses d'un dossier ont rendu, en attendant que
    l'interface le relève (`BrowserScreen._relever_analyse`)."""

    def __init__(self, epoch: int, total: int) -> None:
        self.epoch  = epoch
        self.total  = total
        self.fait   = 0
        self.lignes: list[tuple[Path, "FileDecision | None", str]] = []
        self.verrou = threading.Lock()

    def ajouter(self, chemin: Path, dec: "FileDecision | None", cause: str) -> None:
        with self.verrou:
            self.fait += 1
            self.lignes.append((chemin, dec, cause))

    def relever(self) -> tuple[int, list]:
        with self.verrou:
            lignes, self.lignes = self.lignes, []
            return self.fait, lignes


class BrowserScreen(TableNavMixin, ColumnResizeMixin, Screen):
    """Écran principal — navigation + sélection fichiers."""

    BINDINGS = [
        Binding("space",     "toggle_select",      N_("Toggle"),   show=True),
        Binding("a",         "select_toggle_all",  N_("All / None"), show=True),
        Binding("enter",     "enter_dir",          N_("Open"),     show=True, priority=True),
        Binding("backspace", "go_up",              N_("Up"),       show=True),
        Binding("ctrl+home", "accueil",            N_("Home"),     show=True,
                priority=True),
        # Visible : en mode assistant, c'est le seul accès aux pistes (UX-25).
        Binding("t",         "open_tracks",        N_("Tracks"),   show=True),
        Binding("w",         "toggle_wizard",      N_("Mode"),     show=True),
        Binding("v",         "play",               N_("Play"), show=True),
        # Les touches de fonction ont un seul sens dans toute l'application
        # (UX-07) ; ce qui n'existe qu'ici passe sur des lettres.
        Binding("r",         "recursive_run",      N_("Encode the folder"), show=True),
        Binding("j",         "join_parts",         N_("Join parts"),  show=True),
        Binding("i",         "open_fiche",         N_("Info"),     show=True),
        Binding("ctrl+d",    "delete_file",        N_("Delete"),   show=True),
        Binding("l",         "filtre_type",        N_("Filter"),   show=True),
        Binding("o",         "trier",              N_("Sort"),     show=True),
        Binding("z",         "masquer_skip",       N_("Hide SKIP"), show=True),
        Binding("f1",       "open_dryrun",        N_("Dry run"),  show=True),
        Binding("f2",        "open_run",           N_("Encode"),   show=True),
        Binding("f4",        "open_profile_picker",N_("Profile"),  show=True),
        # Choix du lancement, pour la session (IE-208). `U` est YouTube, `G`
        # les segments du recalage (une lettre, un sens : UX-12).
        Binding("n",         "niveau",             N_("Level"),    show=True),
        Binding("ctrl+u",    "agrandir",           N_("Upscale"),  show=True),
        Binding("x",         "supprimer",          N_("Delete sources"), show=True),
        # Options du preset pour la session : mode manuel seulement.
        Binding("b",         "options_session",    N_("Session options"), show=True),
        Binding("f5",        "open_config",        N_("Manage"),   show=True),
        # Les options sans passer par la gestion des profils (2026-11-08).
        Binding("ctrl+o",    "open_options",       N_("Options"),  show=True),
        # La liste des volumes l'annonce seule (_RACCOURCIS_VOLUMES) : la touche
        # n'a de sens que là (IE-162).
        Binding("e",         "emplacements",       N_("Locations"), show=False),
        # Volumes comme fichiers : la vidéo arrive dans son propre dossier.
        Binding("u",         "youtube",            N_("YouTube"),  show=True),
    ]

    # Colonnes redimensionnables (ColumnResizeMixin) — fichier en premier pour accès au focus
    RESIZE_COLS   = ["fichier", "taille", "resolution", "duree", "debit", "codec",
                     "dolby_vision", "decision", "estim", "temps_estim", "audio"]
    RESIZE_LABELS = {"fichier": N_("File"), "taille": N_("Size"),
                     # TRANSLATORS: column header, short for "Resolution".
                     "resolution": N_("Res."),
                     "duree": N_("Duration"), "debit": N_("Bitrate"), "codec": N_("Codec"),
                     # TRANSLATORS: "Dolby V." is short for Dolby Vision; keep it short.
                     "dolby_vision": N_("Dolby V."), "decision": N_("Decision"),
                     "estim": N_("Est. (Δ%)"),
                     # TRANSLATORS: column header, estimated encoding time
                     # (0:38:12); 9 characters at most (French keeps "ETA").
                     "temps_estim": N_("ETA"), "audio": N_("Audio")}
    # Les planchers imposés par le contenu viennent de core.config, seule
    # source de vérité : ils valent aussi à la lecture d'une largeur persistée.
    # Fichier à 20 : à 160 colonnes, les autres ne lui en laissent que 29.
    RESIZE_MIN    = {"fichier": 20, "audio": 10, **cfg_mod.COLUMN_MIN_WIDTHS}
    RESIZE_FIXE   = 3 + 2 + 2   # case à cocher, sa marge, barre de défilement

    DEFAULT_CSS = """
    BrowserScreen {
        layout: vertical;
    }
    #spacer-1 {
        height: 1;
    }
    #profile-bar {
        height: 3;   /* deux lignes et la bordure (CR-135) */
        background: $primary-darken-1;
        color: $text;
        padding: 0 1;
        border-bottom: solid $primary;
    }
    #scan-row {
        height: 1;
    }
    #scan-notice {
        width: 1fr;
        height: 1;
        color: $text-muted;
        padding: 0 2;
    }
    #scan-count {
        width: auto;
        height: 1;
        color: $text-muted;
        padding: 0 1;
    }
    #scan-bar {
        width: auto;
        height: 1;
        padding: 0 2 0 0;
    }
    #file-table { height: 1fr; }
    """

    def __init__(self, path: Path, start_virtual: bool = False) -> None:
        super().__init__()
        self._nav        = FileNavigator(path, start_virtual=start_virtual)
        self._isos: set[Path] = set()    # les images de disque listées (IE-224)
        # Jeu de colonnes actuellement en place — volumes ou fichiers.
        self._colonnes_volumes = start_virtual
        self._decisions:  dict[Path, FileDecision] = {}
        self._selected:   set[Path] = set()
        self._rows:       list[tuple[str, Path | None]] = []
        # Les lignes qui sont des sorties de l'application : grisées, hors de
        # `A` (tout cocher), mais sélectionnables et encodables comme les autres.
        self._produits:   set[Path] = set()
        # Override audio par fichier (TUI tracks)
        self._audio_overrides:    dict[Path, list[int]] = {}
        self._subtitle_overrides: dict[Path, list[int]] = {}
        # Codec, débit, profil, suppression et greffes réglés à la main sur un
        # fichier : réappliqués à chaque analyse du dossier (CR-74).
        self._reglages:   dict[Path, "Reglages"] = {}
        # Les réussites de lot déjà reflétées par la vue : un retour à l'accueil
        # pendant un lot ne rescanne que si le disque a changé depuis (CR-74).
        self._reussites_vues: set[Path] = set()
        # Taille de chaque fichier, relevée par le worker de scan. Chaque touche
        # `<`/`>` reconstruit la table : sur un partage réseau, relire la taille
        # de chaque ligne à chaque frappe coûtait plusieurs secondes.
        self._tailles:    dict[Path, int | None] = {}
        self._scan_epoch: int = 0
        # Le relevé différé d'un changement de taille de la fenêtre (`on_resize`).
        self._minuterie_largeur = None
        # Largeur de la colonne Fichier construite : le nom s'y coupe au milieu.
        self._largeur_nom: int = 0
        # Filtre de la vue (L, Z) : tient pour la session, d'un dossier à l'autre.
        # `_dossier` garde tous les fichiers du dossier, masqués compris.
        self._filtre       = FILTRE_TOUS
        self._masquer_skip = False
        # Tri de la vue (O) : tient pour la session, comme le filtre.
        self._tri          = TRI_NOM
        self._tri_decroissant = TRIS[TRI_NOM]
        self._dossier:    list[Path] = []
        # Fichiers que l'analyse n'a pas lus, et leur cause (CR-75).
        self._illisibles: dict[Path, str] = {}
        # Espace des volumes, mesuré dans le worker : `disk_usage` d'un NAS en
        # veille figeait l'accueil sur le fil de l'interface (CR-78).
        self._cellules_volumes: dict[Path, tuple] = {}
        # Lettre de lecteur → partage réseau, relevé avec l'espace des volumes.
        self._cibles_lecteurs: dict[str, str] = {}
        # Le dossier de disque dont le titre principal a été coché d'office
        # (IE-120) : une fois par visite, pour qu'un rescan ne recoche pas ce
        # que l'utilisateur a décoché ni ce qui vient d'être encodé.
        self._precoche:   Path | None = None
        # Les fichiers listés que l'analyse n'a pas encore rendus, dans l'ordre
        # du dossier : la table les montre dès le listage (lignes en attente).
        self._en_attente: list[Path] = []
        # L'analyse dont la table montre les lignes : la vue finale garde le
        # curseur là où l'utilisateur l'a posé pendant l'analyse.
        self._epoch_affichee: int = -1
        self._releve: _Releve | None = None
        # Deux chargements peuvent se chevaucher : le plus ancien ne doit pas
        # publier son relevé après le plus récent (IE-182).
        self._verrou_releve = threading.Lock()
        # F1, F2 ou l'assistant attendent la fin de l'analyse d'entrelacement
        # de leurs fichiers : une seconde touche ne relance pas l'attente.
        self._attente_entrelacement = False
        # `R` : un seul scan récursif à la fois, et son résultat gardé quand
        # il finit pendant qu'on est ailleurs — (dossier, profil, décisions)
        # (CR-128).
        self._recursif_en_cours = False
        self._recursif_pret: tuple[Path, str, list] | None = None

    # ─── Accesseurs app ───────────────────────────────────────────────────────

    @property
    def _app(self) -> "IrisEncodeApp":
        return self.app  # type: ignore[return-value]

    def _active_profile(self):
        # Le profil effectif : preset, niveau et choix de la session (IE-208).
        return self._app.profil_actif()

    # ─── Composition ──────────────────────────────────────────────────────────

    def compose(self) -> ComposeResult:
        yield Entete()
        yield Static("", id="status-bar", classes="status-bar", markup=False)
        yield Static("", id="spacer-1")
        yield Static("", id="profile-bar")
        with Horizontal(id="scan-row"):
            yield Static("", id="scan-notice", markup=False)
            yield Static("⏳ " + _("Analyzing…"), id="scan-count", markup=False)
            yield ProgressBar(id="scan-bar", show_eta=False)
        yield DataTable(id="file-table", cursor_type="row", zebra_stripes=True)
        yield KeyFooter(
            actions=self._RACCOURCIS_FICHIERS,
            nav=footer_line2(
                accueil=True,
                extra=(
                    ("f1", N_("Dry run")),
                    ("f2", N_("Encode")),
                    ("f4", N_("Profile")),
                    ("f5", N_("Manage")),
                    ("ctrl+o", N_("Options")),
                ),
            ),
        )

    def on_screen_resume(self) -> None:
        """Retour d'un encodage : la vue et la sélection suivent le disque.

        Sans cela les sorties produites n'apparaissaient pas, et `F2`
        relançait le même lot (UX-04). Seuls les fichiers réussis se
        décochent : un fichier en échec ou interrompu reste prêt à relancer.
        """
        lots = self._app.lots_encodes
        if not lots:
            return
        reussies = sources_reussies(lots)
        self._selected -= reussies
        # Un lot encore en cours produira d'autres réussites : on ne le lâche
        # qu'une fois fini (IE-100).
        lot = self._app.lot
        lots[:] = [l for l in lots
                   if lot is not None and l is lot.statuts and not lot.termine]
        # Rescanner à chaque retour d'écran pendant tout un lot coûtait un
        # ffprobe par fichier et par fermeture de fenêtre. Seule une nouvelle
        # réussite change ce que montre le disque (CR-74).
        nouvelles = reussies - self._reussites_vues
        self._reussites_vues |= reussies
        if nouvelles and not self._nav.is_virtual:
            self._refresh_view()

    def on_mount(self) -> None:
        # L'accueil repart des largeurs par défaut : on veut retrouver la même
        # disposition à chaque lancement, pas celle héritée d'un réglage de la
        # veille. Le redimensionnement reste actif pendant la session.
        cfg_mod.reset_browser_columns(self._app.cfg)
        self._nav.emplacements = emp_mod.lire(self._app.cfg)
        self._resize_col_idx = 0  # Initialise le focus sur "fichier" (première colonne redimensionnable)
        self._build_columns()
        self._footer_suit_le_mode()
        self._bandeaux_suivent_la_vue()
        self._update_profile_bar()
        self._refresh_view()
        self.query_one(DataTable).focus()
        self.set_interval(_INTERVALLE_LIGNES, self._relever_analyse)

    # ─── Table ────────────────────────────────────────────────────────────────

    # Colonnes de l'écran d'accueil : un volume n'a ni durée, ni codec, ni
    # décision d'encodage. Promettre dix colonnes qu'aucune ligne ne peut
    # remplir revient à faire lire un tableau vide.
    _COLS_VOLUMES: list[tuple[str, str, int]] = [
        ("volume", N_("Volume"),       44),
        ("libre",  N_("Free space"),   14),
        ("total",  N_("Total"),        12),
        ("occupe", N_("Used"),         10),
    ]

    def _build_columns(self) -> None:
        table  = self.query_one(DataTable)

        if self._nav.is_virtual:
            for cle, libelle, largeur in self._COLS_VOLUMES:
                colonne_fixe(table, _(libelle), largeur, key=cle)
            return

        widths = self._largeurs()
        table.add_column("",                                width=3,    key="check")
        # Fichier prend la place que les autres laissent, sauf largeur réglée
        # dans la session. À 50 fixes, l'accueil faisait 188 caractères : en
        # 160 colonnes, Audio sortait de l'écran (UX-19).
        fichier_width = widths["fichier"]
        self._largeur_nom = fichier_width
        table.add_column(self.resize_header("fichier"), width=fichier_width, key="fichier")

        for col in self.RESIZE_COLS[1:]:  # Skip fichier, déjà ajoutée
            table.add_column(self.resize_header(col), width=self.resize_largeur(col, widths[col]), key=col)

    # Ce qu'on peut faire d'un volume : l'ouvrir. Sélectionner, encoder,
    # interroger AlloCiné ou redimensionner des colonnes n'a pas de sens tant
    # qu'aucun fichier n'est en vue.
    _RACCOURCIS_VOLUMES: list[tuple[str, str]] = [("enter", N_("Open the volume")),
                                                  ("e", N_("Locations")),
                                                  ("u", N_("YouTube"))]

    _RACCOURCIS_FICHIERS: list[tuple[str, str]] = [
        ("space",     N_("Toggle")),
        ("a",         N_("All / None")),
        ("enter",     N_("Open")),
        ("w",         N_("Mode")),
        ("t",         N_("Tracks")),
        ("v",         N_("Play")),
        ("r",         N_("Encode the folder")),
        ("j",         N_("Join parts")),
        ("i",         N_("Info")),
        ("ctrl+d",    N_("Delete")),
        ("l",         N_("Filter")),
        ("o",         N_("Sort")),
        ("z",         N_("Hide SKIP")),
        ("n",         N_("Level")),
        ("ctrl+u",    N_("Upscale")),
        ("x",         N_("Delete sources")),
        ("b",         N_("Session options")),
        ("u",         N_("YouTube")),
        ("backspace", N_("Up")),
    ]

    # Le mode assistant n'annonce que son parcours : un fichier, ↵, l'assistant.
    # Les autres touches répondent toujours ; « H » renvoie au guide complet
    # (revue du 2026-11-08). Le manuel garde la liste entière.
    _RACCOURCIS_ASSISTANT: list[tuple[str, str]] = [
        ("enter",     N_("Prepare the file")),
        ("space",     N_("Toggle")),
        ("backspace", N_("Up")),
        ("l",         N_("Filter")),
        ("u",         N_("YouTube")),
        ("w",         N_("Switch to manual")),
        ("h",         N_("All keys")),
    ]

    def _raccourcis_fichiers(self) -> list[tuple[str, str]]:
        """La liste des fichiers, avec le mode courant nommé sur la touche W.

        « Mode » seul n'apprend rien : ce qui compte est celui qui est actif,
        parce qu'il commande ce que fait ↵ sur un fichier.
        """
        assistant = getattr(self._app, "wizard_mode", True)
        variables = {
            "w": N_("Guided") if assistant else N_("Manual"),
            "z": N_("Show SKIP") if self._masquer_skip else N_("Hide SKIP"),
        }
        return [(k, variables.get(k, lib)) for k, lib in self._RACCOURCIS_FICHIERS]

    def _footer_suit_le_mode(self) -> None:
        """Le footer n'annonce que ce que le mode courant sait faire."""
        try:
            pied = self.query_one(KeyFooter)
        except Exception:
            return
        # La couleur double le libellé : le manuel garde le code par défaut,
        # l'assistant prend l'accent du thème.
        pied.set_class(bool(getattr(self._app, "wizard_mode", True)),
                       "assistant")
        if self._nav.is_virtual:
            # Le premier écran qu'on voit : profil, profils et options y sont
            # accessibles d'emblée (2026-11-08).
            pied.update_line(1, self._RACCOURCIS_VOLUMES)
            pied.update_line(2, footer_line2(extra=self._FONCTIONS_REGLAGES))
        elif getattr(self._app, "wizard_mode", True):
            pied.update_line(1, self._RACCOURCIS_ASSISTANT)
            pied.update_line(2, footer_line2())
        else:
            pied.update_line(1, self._raccourcis_fichiers())
            pied.update_line(2, footer_line2(
                accueil=True,
                extra=(("f1", N_("Dry run")), ("f2", N_("Encode")),
                       *self._FONCTIONS_REGLAGES)))

    # Choisir le profil, gérer les profils, régler les options.
    _FONCTIONS_REGLAGES: tuple[tuple[str, str], ...] = (
        ("f4", N_("Profile")), ("f5", N_("Manage")), ("ctrl+o", N_("Options")))

    def _bandeaux_suivent_la_vue(self) -> None:
        """Sur la liste des volumes, ni profil ni ligne d'analyse : la bande
        grise vide et le chemin survolé n'y disaient rien (revue du 2026-11-08)."""
        fichiers = not self._nav.is_virtual
        self.query_one("#profile-bar").display = fichiers
        self.query_one("#scan-row").display = fichiers

    def _refresh_view(self) -> None:
        """Reconstruit la vue complète (dirs + fichiers)."""
        self._scan_epoch += 1   # invalide tout worker en cours
        # Entrer dans un volume ou en ressortir change le jeu de colonnes.
        if self._nav.is_virtual != self._colonnes_volumes:
            self._colonnes_volumes = self._nav.is_virtual
            table = self.query_one(DataTable)
            table.clear(columns=True)
            self._build_columns()
            self._footer_suit_le_mode()
            self._bandeaux_suivent_la_vue()
        # Le dossier quitté disparaît tout de suite : il restait affiché, et
        # actionnable, pendant toute l'analyse du nouveau.
        self.query_one(DataTable).clear()
        self._rows = []
        self._en_attente = []
        self._afficher_progression(None, None)
        self._update_profile_bar()
        self._update_status()
        self._load_directory()

    def _update_status(self) -> None:
        if self._nav.is_virtual:
            # Aucun volume n'est sélectionnable, et les colonnes ne se
            # redimensionnent pas : annoncer l'un ou l'autre serait faux.
            m = len(self._nav.emplacements)
            n = sum(1 for t, _p in self._rows if t == _ROW_TYPE_DIR) - m
            self.query_one("#status-bar", Static).update(
                barre_etat(_("Choose a volume"),
                           ngettext("{count} volume", "{count} volumes", n).format(count=n),
                           ngettext("{count} location", "{count} locations",
                                    m).format(count=m) if m else "",
                           # F4 le change d'ici : on le nomme.
                           _("Profile: {profile}").format(
                               profile=self._active_profile().nom))
            )
            return
        sel_count   = len(self._selected)
        total_files = sum(1 for t, _p in self._rows if t == _ROW_TYPE_FILE)
        masques     = len(self._dossier) - total_files
        filtre      = " + ".join(f for f in (
            libelle_filtre(self._filtre),
            _("without SKIP") if self._masquer_skip else "") if f)
        masques_txt = ngettext("{count} hidden", "{count} hidden",
                               masques).format(count=masques)
        n_illisibles = len(self._illisibles)
        # Les lignes grisées n'avaient pas de légende : on les prenait pour
        # désactivées (revue du 2026-11-08).
        n_produits = len(self._produits)
        autres = (
            ngettext("{selected}/{total} selected", "{selected}/{total} selected",
                     sel_count).format(selected=sel_count, total=total_files),
            # TRANSLATORS: files this application produced, shown dimmed in the list.
            ngettext("{count} IRIS output (dimmed)", "{count} IRIS outputs (dimmed)",
                     n_produits).format(count=n_produits) if n_produits else "",
            ngettext("{count} unreadable", "{count} unreadable",
                     n_illisibles).format(count=n_illisibles) if n_illisibles else "",
            _("Filter: {filter} ({hidden})").format(filter=filtre, hidden=masques_txt)
            if filtre else "",
            self._libelle_tri(),
            _("Col: {column}").format(column=self.resize_col_label) + "  </>",
        )
        # Le chemin cède la place aux compteurs, coupé au milieu : un chemin
        # long les poussait hors de l'écran, et à 80 colonnes il restait seul
        # (CR-141). Hors écran monté (largeur nulle), rien n'est coupé.
        chemin = self._nav.breadcrumb()
        largeur = self.size.width
        if largeur:
            # Marges de la barre (2 + 2) et séparateur avant les compteurs.
            place = largeur - 4 - cell_len(barre_etat("", *autres)) - cell_len(SEP_ETAT)
            if cell_len(chemin) > place:
                chemin = tronquer_milieu(chemin, max(place, 12))
        self.query_one("#status-bar", Static).update(barre_etat("", chemin, *autres))

    def _update_profile_bar(self) -> None:
        if self._nav.is_virtual:
            # Le profil décide de ce qu'on fera des fichiers ; il n'a rien à
            # dire tant qu'aucun n'est en vue.
            self.query_one("#profile-bar", Static).update("")
            return
        pid    = self._app.active_profile_id
        preset = self._app.profiles.get(pid)
        if preset is None:
            return
        # Ce qui s'appliquera : le preset au niveau et avec les choix de la
        # session (IE-208).
        prof = self._app.profil_actif()
        r    = self._app.reglages
        f = prof.summary_fields()

        keep_4k  = prof.data.get("keep_4k", False)
        k4_str   = _("4K: {value}").format(value=f['4k']) if keep_4k else "4K → 1080p"
        k4_style = "green"              if keep_4k else "dim"
        dv_color = DV_VALUE_STYLES.get(f["dv"], "")

        # Ligne 1 : mode, raccourci, nom du profil, infos techniques
        line1 = Text()
        # Le mode change ce que fait ↵ sur un fichier : il doit se lire sans
        # avoir à l'essayer.
        assistant = getattr(self._app, "wizard_mode", True)
        line1.append(f"{touche('w')} ", style="dim")
        line1.append(_("Guided") if assistant else _("Manual"),
                     style="bold cyan" if assistant else "bold")
        line1.append("  │  ", style="dim")
        line1.append(f"{touche('f4')} ", style="dim")
        if r.supprimer:
            line1.append("⚠ ", style="bold dark_orange")
        line1.append(f"🎬 {preset.nom} 🎬 ", style="bold yellow")
        if r.surcharges:
            # Options changées pour la session (`B`, mode manuel).
            line1.append("✎ ", style="bold")
        line1.append(" • ", style="dim")
        line1.append(f"{touche('n')} ", style="dim")
        line1.append(r.niveau if preset.a_niveaux else "—", style="bold")
        line1.append(" • ", style="dim")
        line1.append("1080p ", style="dim"); line1.append(f["1080p"], style="bold")
        line1.append("  ·  ")
        line1.append(k4_str, style=k4_style)
        line1.append("  ·  ")
        line1.append("DV ", style="dim"); line1.append(f["dv"], style=dv_color or "bold")
        line1.append("  ·  ")
        line1.append("preset ", style="dim"); line1.append(f["preset"], style="bold")

        # Ligne 2 : autres infos
        line2 = Text()
        line2.append(_("HD audio") + " ", style="dim"); line2.append(f["hd_audio"], style="bold")
        line2.append("  ·  ")
        line2.append(f"{touche('ctrl+u')} " + _("SD upscale") + " ", style="dim")
        line2.append(pgettext("profile value", "yes") if r.agrandir
                     else pgettext("profile value", "no"),
                     style="bold" if r.agrandir else "dim")
        line2.append("  ·  ")
        line2.append(f"{touche('x')} ", style="dim")
        if r.supprimer:
            # TRANSLATORS: the source files are deleted; shown in capitals.
            line2.append("⚠ " + _("Deletion").upper(), style="bold dark_orange")
        else:
            line2.append(_("sources kept"), style="dim")

        txt = Text()
        txt.append(line1)
        txt.append("\n")
        txt.append(line2)
        self.query_one("#profile-bar", Static).update(txt)

    def _populate_table(
        self,
        subdirs:    list[Path],
        decisions:  list[FileDecision],
        epoch:      int = -1,
        illisibles: dict[Path, str] | None = None,
        volumes:    dict[Path, tuple] | None = None,
        en_attente: list[Path] | None = None,
    ) -> None:
        """Appelé depuis le worker (thread-safe via call_from_thread).
        epoch : -1 = appel direct (rebuild colonnes) ; >= 0 = validé contre _scan_epoch.
        illisibles, volumes, en_attente : ce que le worker a constaté ; absents,
        ceux du dernier passage (reconstruction des colonnes).
        """
        if epoch >= 0 and epoch != self._scan_epoch:
            return                                  # callback stale — navigation entre-temps
        if illisibles is not None:
            self._illisibles = illisibles
        if volumes is not None:
            self._cellules_volumes = volumes
        if en_attente is not None:
            self._en_attente = list(en_attente)
        table = self.query_one(DataTable)
        suivie = None
        if epoch >= 0:
            if epoch == self._epoch_affichee:
                suivie = self._current_row_info()[1]
            self._epoch_affichee = epoch
        table.clear()
        self._rows = []
        self._produits = set()

        # ── Volumes, ou sous-répertoires ──────────────────────────────────────
        is_virtual = self._nav.is_virtual
        libelles = {e.chemin: e.libelle for e in self._nav.emplacements}
        for d in subdirs:
            row_key = str(d)
            if is_virtual:
                tiret = Text("—", style="dim", no_wrap=True)
                if d in libelles:
                    nom = Text(f"{_SHARE_ICON} {libelles[d]}", style="bold cyan",
                               no_wrap=True)
                    nom.append(f"  {emp_mod.texte(d)}", style="dim")
                else:
                    nom = Text(f"{_DISK_ICON} {d}", style="bold cyan")
                    # Un lecteur réseau nomme son partage, comme un emplacement.
                    cible = self._cibles_lecteurs.get(str(d)[:2].upper())
                    if cible:
                        nom.append(f"  {cible}", style="dim")
                table.add_row(
                    nom,
                    *self._cellules_volumes.get(d, (tiret, tiret, tiret)),
                    key=row_key,
                )
            else:
                table.add_row(
                    "",
                    Text(f"{_ISO_ICON if d in self._isos else _DIR_ICON} {d.name}",
                         style="bold blue"),
                    "", "", "", "", "", "", "", "",
                    key=row_key,
                )
            self._rows.append((_ROW_TYPE_ISO if d in self._isos else _ROW_TYPE_DIR, d))

        # ── Fichiers ──────────────────────────────────────────────────────────
        self._dossier = [dec.info.path for dec in decisions]
        tous      = decisions
        decisions = [d for d in decisions
                     if ligne_visible(d, self._filtre, self._masquer_skip,
                                      d.info.path in self._selected)]
        decisions = trier(decisions, self._tri, self._tri_decroissant,
                          self._tailles, self._selected)
        for dec in tous:
            self._decisions[dec.info.path] = dec
        if epoch >= 0 and self._nav.current != self._precoche:
            principal = [d.info.path for d in tous
                         if d.info.titre is not None and d.info.titre.principal]
            if principal:
                self._selected.update(principal)
                self._precoche = self._nav.current
        for dec in decisions:
            row_key = str(dec.info.path)
            check   = self._check_str(dec.info.path)
            produit = deja_produit(dec.info.path.stem)
            if produit:
                self._produits.add(dec.info.path)
            self._rows.append((_ROW_TYPE_FILE, dec.info.path))
            table.add_row(
                *self._row_cells(dec, check, produit),
                key=row_key,
            )

        # ── Fichiers pas encore analysés ─────────────────────────────────────
        for chemin in self._en_attente:
            table.add_row(*self._cellules_attente(chemin), key=str(chemin))
            self._rows.append((_ROW_TYPE_ATTENTE, chemin))

        # ── Fichiers illisibles ──────────────────────────────────────────────
        for chemin, cause in sorted(self._illisibles.items()):
            table.add_row("", self._cellule_illisible(chemin, cause),
                          "", "", "", "", "", "", "", "",
                          key=f"__illisible__{chemin}")
            self._rows.append((_ROW_TYPE_ILLISIBLE, chemin))

        # ── Dossier vide ──────────────────────────────────────────────────────
        if (not subdirs and not decisions and not self._illisibles
                and not self._en_attente):
            texte = ("⚠  " + _("All files are hidden") + "  —  "
                     + _("{filter_key} filter, {skip_key} SKIP").format(
                         filter_key=touche("l"), skip_key=touche("z"))
                     if tous else
                     "⚠  " + _("No video file in this folder") + "  —  "
                     + _("{key} to go up").format(key=touche("backspace")))
            table.add_row(
                "",
                Text(texte, style="dim italic"),
                "", "", "", "", "", "", "", "",
                key="__empty__",
            )
            self._rows.append((_ROW_TYPE_EMPTY, None))

        if suivie is not None:
            idx = next((i for i, (_t, p) in enumerate(self._rows) if p == suivie),
                       None)
            if idx is not None:
                table.move_cursor(row=idx)
        if epoch >= 0:
            if self._en_attente:
                self._afficher_progression(0, len(self._en_attente))
            else:
                self.query_one("#scan-notice", Static).update("")
                self._afficher_progression(0, 0)
            # Un autre dossier : Audio suit ses pistes (la reconstruction
            # repasse ici avec epoch -1, sans y revenir).
            self._ajuster_colonnes()
        self._update_status()

    def _cellules_attente(self, chemin: Path) -> tuple:
        """La ligne d'un fichier listé, avant son analyse : le nom seul."""
        return (Text("", no_wrap=True),
                cellule(f"{_FILE_ICON} {self._nom_coupe(chemin.name)}", style="dim"),
                "", "", "", "", "", "", Text("…", style="dim"), "", "", "")

    def _cellule_illisible(self, chemin: Path, cause: str) -> Text:
        ligne = Text(f"{_FILE_ICON} {chemin.name}", style="dim")
        ligne.append("  —  " + _("unreadable: {cause}").format(cause=cause),
                     style="dim italic")
        return ligne

    def _afficher_progression(self, fait: int | None, total: int | None,
                              entrelacement: bool = False) -> None:
        """La jauge de l'analyse. `None` : le dossier est encore en cours de
        listage (jauge indéterminée) ; `total` à 0 : analyse finie, jauge masquée.
        `entrelacement` : la seconde passe, qui sonde l'image des sources SD."""
        compte = self.query_one("#scan-count", Static)
        jauge  = self.query_one("#scan-bar", ProgressBar)
        visible = total is None or total > 0
        compte.display = jauge.display = visible
        if total is None:
            compte.update("⏳ " + _("Analyzing…"))
            jauge.update(total=None, progress=0)
        elif total > 0:
            modele = (_("Interlacing analysis… {done} / {total}") if entrelacement
                      else _("Analyzing… {done} / {total}"))
            compte.update("⏳ " + modele.format(done=fait, total=total))
            jauge.update(total=total, progress=fait)

    def _progression_entrelacement(self, epoch: int, fait: int, total: int) -> None:
        """La jauge de la seconde passe, tant que le dossier n'a pas changé."""
        if epoch == self._scan_epoch:
            self._afficher_progression(fait, total if fait < total else 0,
                                       entrelacement=True)

    def _relever_analyse(self) -> None:
        """Minuterie : reporte dans la table ce que l'analyse a rendu depuis
        le dernier relevé, et avance la jauge."""
        releve = self._releve
        if (releve is None or releve.epoch != self._scan_epoch
                or not self._en_attente):
            return
        fait, lignes = releve.relever()
        if lignes:
            self._lignes_analysees(lignes, releve.epoch)
        self._afficher_progression(fait, releve.total)

    def _lignes_analysees(self, resultats: list[tuple[Path, FileDecision | None, str]],
                          epoch: int) -> None:
        """Remplit, sur place, les lignes en attente que l'analyse vient de rendre.

        Ni reconstruction ni déplacement : l'utilisateur parcourt la table
        pendant qu'elle se remplit. L'ordre définitif (illisibles en fin de
        liste) vient avec la vue finale.
        """
        if epoch != self._scan_epoch:
            return
        table = self.query_one(DataTable)
        for chemin, dec, cause in resultats:
            if chemin not in self._en_attente:
                continue
            self._en_attente.remove(chemin)
            idx = next((i for i, (t, p) in enumerate(self._rows)
                        if t == _ROW_TYPE_ATTENTE and p == chemin), None)
            if idx is None:
                continue
            cle = str(chemin)
            if dec is None:
                self._illisibles[chemin] = cause
                self._rows[idx] = (_ROW_TYPE_ILLISIBLE, chemin)
                table.update_cell(cle, "fichier", self._cellule_illisible(chemin, cause),
                                  update_width=False)
                table.update_cell(cle, "decision", "", update_width=False)
                continue
            self._decisions[chemin] = dec
            self._dossier.append(chemin)
            if not ligne_visible(dec, self._filtre, self._masquer_skip,
                                 chemin in self._selected):
                table.remove_row(cle)
                del self._rows[idx]
                continue
            produit = deja_produit(chemin.stem)
            if produit:
                self._produits.add(chemin)
            self._rows[idx] = (_ROW_TYPE_FILE, chemin)
            cells = self._row_cells(dec, self._check_str(chemin), produit)
            for col, cell in zip(["check", *self.RESIZE_COLS], cells):
                table.update_cell(cle, col, cell, update_width=False)
        self._update_status()
        # Une piste plus longue que les précédentes élargit Audio.
        self._ajuster_colonnes()

    # Une ligne cochée que F1/F2 réencoderont malgré la décision automatique.
    _FORCABLES = (VideoAction.SKIP, VideoAction.STRIP_DV)

    def _est_forcee(self, dec: FileDecision) -> bool:
        return dec.info.path in self._selected and dec.video.action in self._FORCABLES

    def _row_cells(self, dec: FileDecision, check: Text,
                   produit: bool = False) -> tuple:
        # Cochée, une ligne SKIP ou « retrait DV » part en réencodage
        # (`force_skip_to_encode`). La colonne le montre dès la coche, en
        # alerte : ce n'est plus la décision automatique (UX-18).
        forcee = self._est_forcee(dec)
        if forcee:
            dec = force_skip_to_encode(dec)
        info = dec.info
        vid  = dec.video

        # Toute cellule passe par `cellule()` : ce qui déborde se voit déborder.
        # `→ HEVC → HDR10` rendu `→ HEVC →` se lisait comme une décision
        # complète — voir tests/test_troncature.py.
        taille    = self._tailles.get(info.path)
        name_txt  = cellule(f"{_FILE_ICON} {self._nom_coupe(info.path.name)}")
        size_txt  = cellule("—" if taille is None else fmt_bytes(taille),
                            style="dim")
        res_txt   = cellule(f"{info.width}x{info.height}")
        # Proportion estimée, pas encore choisie (IE-173) : `P` dans les
        # pistes ou l'assistant.
        if info.sar_estimation is not None and not info.sar_confirme:
            res_txt.append(" ⚠", style="bold dark_orange")
        dur_txt   = cellule(fmt_duration(info.duration), style="dim")
        kbps_txt  = cellule(f"{info.kbps}k")
        codec_txt = cellule(info.codec)
        dv_txt    = cellule(info.dv_label)
        dec_txt   = cellule(vid.label(),
                            style="bold dark_orange" if forcee else vid.style())

        # Estimation taille de sortie
        _est, texte, style = texte_estimation(dec, taille or 0)
        estim_txt = cellule(texte, style=style)

        # Estimation temps d'encodage
        prof = self._active_profile()
        preset = prof.data.get("preset_encoder", "medium")
        measured_speed = get_measured_speed(self._app.cfg, dec,
                                            getattr(self._app, "platform", None))
        est_duration = estimate_encoding_duration(
            info.duration, info.kbps * 1000, vid.target_bitrate,
            vid.action, preset, measured_speed
        )
        temps_txt = cellule(fmt_duration(est_duration),
                            style="dim" if vid.action == VideoAction.SKIP else "")

        audio_txt = cellule(dec.audio_summary)

        cells = (name_txt, size_txt, res_txt, dur_txt, kbps_txt, codec_txt,
                 dv_txt, dec_txt, estim_txt, temps_txt, audio_txt)
        if produit:
            # Une sortie de l'application : la ligne s'efface d'un bloc, ce qui
            # dit « ceci vient d'ici » sans rien retirer de ce qu'elle porte.
            # Elle reste sélectionnable et encodable — seul `A` l'ignore.
            # La case à cocher garde sa teinte : grisée, on ne verrait plus si
            # la ligne est prise dans le lot.
            cells = tuple(Text(c.plain, style="dim", no_wrap=True,
                               overflow="ellipsis") for c in cells)
        return (check, *cells)

    def _check_str(self, path: Path) -> Text:
        # Text() évite l'interprétation des crochets comme balises Rich markup
        return Text("[x]", no_wrap=True) if path in self._selected else Text("[ ]", no_wrap=True)

    def _update_row_check(self, path: Path) -> None:
        """Met à jour la case à cocher — et la ligne entière si la coche
        change la décision appliquée (ligne SKIP ou retrait DV forcée)."""
        table   = self.query_one(DataTable)
        row_key = str(path)
        dec     = self._decisions.get(path)
        try:
            if dec is None or dec.video.action not in self._FORCABLES:
                table.update_cell(row_key, "check", self._check_str(path),
                                  update_width=False)
                return
            cells = self._row_cells(dec, self._check_str(path),
                                    path in self._produits)
            for col, cell in zip(["check", *self.RESIZE_COLS], cells):
                table.update_cell(row_key, col, cell, update_width=False)
        except Exception:
            pass

    def _annoncer_forcees(self, paths: list[Path]) -> None:
        """Dire, à la coche, qu'une décision automatique est outrepassée."""
        forcees = [p for p in paths
                   if p in self._decisions and self._est_forcee(self._decisions[p])]
        if not forcees:
            return
        if len(forcees) == 1:
            dec = force_skip_to_encode(self._decisions[forcees[0]])
            texte = _("{file} did not need re-encoding: checked, it will be "
                      "encoded ({video}, source bitrate).").format(
                file=forcees[0].name, video=dec.video.label())
        else:
            texte = _("Checked lines not re-encoded by default: {count}. They "
                      "will be encoded at their source bitrate.").format(
                count=len(forcees))
        self.notify(texte, severity="warning", timeout=5)

    # ─── Emplacements réseau (IE-161) ─────────────────────────────────────────

    def _connecter(self, epoch: int) -> bool:
        """Ouvre la connexion au partage du dossier courant, s'il en est un.

        Sur un refus, la cause s'affiche et l'accueil revient : un dossier
        illisible resterait vide sans dire pourquoi.
        """
        e = emp_mod.contenant(self._nav.emplacements, self._nav.current)
        if e is None:
            return True
        try:
            emp_mod.connecter(e)
            return True
        except emp_mod.ConnexionRefusee as err:
            if self._scan_epoch == epoch:
                self.app.call_from_thread(self.notify, str(err),
                                          severity="error", timeout=12)
                self.app.call_from_thread(self.action_accueil)
            return False

    def _mesurer_volumes(self, subdirs: list[Path]) -> dict[Path, tuple]:
        """L'espace de chaque ligne de l'accueil. Un partage auquel la session
        n'est pas encore connectée garde ses tirets : le mesurer tenterait une
        connexion, et attendrait un serveur éteint. Un lecteur réseau attend sa
        mesure (`_mesurer_reseau`) : muet, il retiendrait toute la liste."""
        reseau = {e.chemin for e in self._nav.emplacements if e.reseau}
        connectes = emp_mod.connectes() if reseau else set()
        # Le partage derrière chaque lettre, lu ici plutôt que sur le fil de
        # l'interface : c'est une table locale, mais c'est un appel système.
        self._cibles_lecteurs = emp_mod.lecteurs_reseau()
        tiret = Text("—", style="dim", no_wrap=True)
        return {d: ((tiret, tiret, tiret)
                    if d in reseau and emp_mod.cle(d) not in connectes
                    else _MESURE_ATTENDUE if est_reseau(d)
                    else _cellules_volume(d))
                for d in subdirs}

    def _mesurer_reseau(self, volumes: dict[Path, tuple], epoch: int) -> None:
        """Remplit chaque lecteur réseau dès qu'il répond.

        Un fil par lecteur, que rien n'attend : ni les autres lecteurs, ni la
        navigation, ni la sortie d'IRIS (`daemon`)."""
        app = self.app

        def mesurer(volume: Path) -> None:
            cellules = _cellules_volume(volume)
            if self._scan_epoch != epoch or not app.is_running:
                return
            try:
                app.call_from_thread(self._afficher_mesure, volume, cellules, epoch)
            except RuntimeError:
                pass                        # IRIS s'est fermé entre-temps

        for volume, cellules in volumes.items():
            if cellules is _MESURE_ATTENDUE:
                threading.Thread(target=mesurer, args=(volume,), daemon=True,
                                 name="volume").start()

    def _afficher_mesure(self, volume: Path, cellules: tuple, epoch: int) -> None:
        if self._scan_epoch != epoch:
            return
        self._cellules_volumes[volume] = cellules
        table = self.query_one(DataTable)
        for (cle, _libelle, _largeur), cellule_ in zip(self._COLS_VOLUMES[1:], cellules):
            table.update_cell(str(volume), cle, cellule_)

    # ─── Worker de scan ───────────────────────────────────────────────────────

    @work(thread=True, exclusive=True, name="scanner")
    def _load_directory(self) -> None:
        epoch   = self._scan_epoch          # capture l'epoch au lancement du thread
        self._nav.duree_min_titre = 60 * cfg_mod.get_min_title_minutes(self._app.cfg)
        if not self._nav.is_virtual and not self._connecter(epoch):
            return
        # Les images de disque suivent les dossiers : `↵` les ouvre de même.
        isos    = self._nav.list_isos()
        self._isos |= set(isos)
        subdirs = self._nav.list_subdirs() + isos
        videos  = self._nav.list_videos()
        volumes = (self._mesurer_volumes(subdirs)
                   if self._nav.is_virtual else None)
        illisibles: dict[Path, str] = {}
        if self._nav.disque_chiffre:
            self.app.call_from_thread(
                self.notify,
                _("This disc is encrypted (AACS or CSS): IRIS ENCODE cannot read "
                  "it. Decrypt it first, then open the decrypted copy."),
                severity="warning", timeout=8)
        elif self._nav.dvd_sans_outil:
            self.app.call_from_thread(
                self.notify,
                _("Reading a DVD's titles needs the DVD tool (an ffmpeg with "
                  "libdvdnav). Restart IRIS ENCODE and accept its installation. "
                  "VIDEO_TS still shows the VOB files."),
                severity="warning", timeout=10)
        total   = len(videos)
        profile = self._active_profile()

        # Le dossier s'affiche dès son listage : sous-dossiers, et fichiers en
        # attente de leur analyse, remplis au fil de l'eau (_relever_analyse).
        releve = _Releve(epoch, total)
        # Un chargement périmé, plus lent que le suivant, écrasait son relevé :
        # la minuterie ne relève que l'époque courante, et la liste restait
        # « en attente » jusqu'à la fin de l'analyse (IE-182).
        with self._verrou_releve:
            if self._releve is None or self._releve.epoch < epoch:
                self._releve = releve
        if videos:
            if self._scan_epoch != epoch:
                return
            self.app.call_from_thread(self._populate_table, subdirs, [], epoch,
                                      {}, volumes, videos)

        # Scans ffprobe parallélisés (ordre des résultats préservé par map)
        lock = threading.Lock()

        def _scan_one(vpath: Path) -> FileDecision | None:
            if self._scan_epoch != epoch:
                return None                 # navigation entre-temps : abandon anticipé
            dec: FileDecision | None = None
            cause = ""
            try:
                self._tailles[vpath] = vpath.stat().st_size
            except OSError:
                self._tailles[vpath] = None
            try:
                info = scan(vpath)
                if info.titre is not None:
                    self._tailles[vpath] = info.titre.taille
                reglages = self._reglages.get(vpath)
                if reglages is not None:
                    dec = appliquer_reglages(
                        info, profile, reglages, self._app.profils_effectifs(),
                        self._audio_overrides.get(vpath),
                        self._subtitle_overrides.get(vpath))
                else:
                    dec = decide(
                        info, profile,
                        self._audio_overrides.get(vpath),
                        self._subtitle_overrides.get(vpath),
                    )
            except Exception as e:
                _LOG.warning("scan failed: %s", vpath, exc_info=True)
                lignes = [l for l in texte_erreur(e).splitlines() if l.strip()]
                cause = (lignes[-1].strip() if lignes else type(e).__name__)[:80]
                with lock:
                    illisibles[vpath] = cause
            releve.ajouter(vpath, dec, cause)
            return dec

        decisions: list[FileDecision] = []
        if videos:
            with ThreadPoolExecutor(
                max_workers=min(SCAN_WORKERS, total), thread_name_prefix="scan"
            ) as pool:
                decisions = [d for d in pool.map(_scan_one, videos) if d is not None]

        if self._scan_epoch != epoch:
            return                          # navigation entre-temps : ne pas peupler
        self.app.call_from_thread(self._populate_table, subdirs, decisions, epoch,
                                  illisibles, volumes, [])
        if volumes is not None:
            self._mesurer_reseau(volumes, epoch)

        # Seconde passe : l'entrelacement des sources SD (IE-174), plusieurs
        # passages de ffmpeg par fichier. Les lignes sont déjà utilisables ;
        # F1, F2 et l'assistant attendent ceux de leurs fichiers qui restent.
        attente = [d.info for d in decisions if entrelacement_en_attente(d.info)]
        if not attente:
            return
        fait = 0

        def _sonder(info) -> None:
            nonlocal fait
            if self._scan_epoch != epoch:
                return                      # navigation entre-temps : abandon
            analyser_entrelacement(info)
            with lock:
                fait += 1
                n = fait
            self.app.call_from_thread(self._progression_entrelacement,
                                      epoch, n, len(attente))

        self.app.call_from_thread(self._progression_entrelacement,
                                  epoch, 0, len(attente))
        with ThreadPoolExecutor(
            max_workers=min(SCAN_WORKERS, len(attente)), thread_name_prefix="idet"
        ) as pool:
            list(pool.map(_sonder, attente))

    # ─── Sélection de profil (F4) ──────────────────────────────────────────────

    def action_open_profile_picker(self) -> None:
        from .profile_picker import ProfilePickerScreen

        def _on_pick(pid: str | None) -> None:
            if pid is None:
                return
            self._app.active_profile_id = pid
            self._update_profile_bar()
            self._refresh_view()
        self.app.push_screen(
            ProfilePickerScreen(self._app.profils_effectifs(), self._app.active_profile_id),
            _on_pick,
        )

    # ─── Choix du lancement : niveau, agrandissement, suppression (IE-208) ────

    def _choix_session_change(self) -> None:
        # Un scan récursif gardé a décidé avec les choix d'avant : l'ouvrir
        # supprimerait des sources après que la suppression a été coupée
        # (revue IE-208, I1). `R` réanalysera.
        self._recursif_pret = None
        self._update_profile_bar()
        self._refresh_view()

    def action_niveau(self) -> None:
        """basic → standard → high → basic. Sans effet sur un profil sans
        niveaux, qui n'en a qu'un."""
        from core.profiles import NIVEAUX
        if not self._app.profiles[self._app.active_profile_id].a_niveaux:
            self.notify(_("This profile has a single level."), timeout=4)
            return
        r = self._app.reglages
        r.niveau = NIVEAUX[(NIVEAUX.index(r.niveau) + 1) % len(NIVEAUX)]
        self._choix_session_change()

    def action_options_session(self) -> None:
        """Le formulaire du preset, pour la session (mode manuel)."""
        if getattr(self._app, "wizard_mode", True):
            return
        from .options_session import OptionsSessionScreen

        def _apres(surcharges: dict | None) -> None:
            if surcharges is None:
                return
            # Vide : tout est revenu au preset, les surcharges partent (I3).
            self._app.reglages.surcharges = surcharges
            self._choix_session_change()
        self.app.push_screen(OptionsSessionScreen(), _apres)

    def action_agrandir(self) -> None:
        self._app.reglages.agrandir = not self._app.reglages.agrandir
        self._choix_session_change()

    def action_supprimer(self) -> None:
        """La suppression des sources : l'activer se confirme, la couper non."""
        r = self._app.reglages
        if r.supprimer:
            r.supprimer = False
            self._choix_session_change()
            return

        from .confirm import ConfirmModal

        def _apres(oui: bool | None) -> None:
            if oui:
                r.supprimer = True
                self._choix_session_change()
        self.app.push_screen(ConfirmModal(
            title=_("Delete the sources?"),
            body=_("For this session, each source file is deleted after a "
                   "successful encode. Nothing is written: the next launch "
                   "keeps the sources again."),
            confirm_label=_("Delete sources"),
            danger=True), _apres)

    # ─── Resize colonnes (ColumnResizeMixin) ──────────────────────────────────

    def _largeur_reglee(self, cle: str) -> int | None:
        """La largeur que `<` / `>` ont donnée à la colonne dans la session."""
        return (self._app.cfg.get("tui", {}).get("browser", {})
                .get("columns", {}).get(cle))

    def _largeur_fichier(self, widths: dict[str, int]) -> int:
        reglee = self._largeur_reglee("fichier")
        if reglee:
            return self.resize_largeur("fichier", reglee)
        return self.resize_remplissage("fichier", widths, widths["fichier"])

    def _largeur_audio(self, widths: dict[str, int]) -> int:
        """Audio à la largeur de son plus long résumé dans le dossier.

        À 20 fixes, une deuxième piste était déjà coupée (« ac3 5.1 fre  ac3
        5.… ») : on voyait qu'il en restait une, pas laquelle. Le nom de
        fichier cède la place, coupé au milieu ; jamais sous son plancher, sans
        quoi les colonnes sortiraient de l'écran (revue du 2026-11-08).
        """
        reglee = self._largeur_reglee("audio")
        if reglee:
            return self.resize_largeur("audio", reglee)
        besoin = max((cell_len(self._decisions[p].audio_summary)
                      for p in self._dossier if p in self._decisions),
                     default=widths["audio"])
        place = self._place_disponible()
        if place:
            autres = {col: self.resize_largeur(col, widths[col])
                      for col in self.RESIZE_COLS if col not in ("fichier", "audio")}
            autres["fichier"] = self.resize_plancher("fichier")
            besoin = min(besoin, place - self._total_largeurs({**autres, "audio": 0}))
        return self.resize_largeur("audio", besoin)

    def _largeurs(self) -> dict[str, int]:
        """Les largeurs à construire : Audio à son contenu, Fichier au reste."""
        widths = cfg_mod.get_column_widths(self._app.cfg)
        widths = {**widths, "audio": self._largeur_audio(widths)}
        return {**widths, "fichier": self._largeur_fichier(widths)}

    def _nom_coupe(self, nom: str) -> str:
        """Le nom coupé pour tenir dans la colonne, icône comprise : début et
        fin du nom (`-A`), repère d'épisode (`S01E02`) gardé en entier."""
        if not self._largeur_nom:
            return nom
        return tronquer_nom(nom, self._largeur_nom - cell_len(_FILE_ICON) - 1)

    def _ajuster_colonnes(self) -> None:
        """Reconstruit la table si Fichier ou Audio n'a plus la bonne largeur :
        la fenêtre a changé, ou l'analyse a rendu une piste de plus."""
        if self._nav.is_virtual:
            return
        colonnes = self.query_one(DataTable).columns
        voulues  = self._largeurs()
        for cle in ("fichier", "audio"):
            colonne = colonnes.get(cle)  # type: ignore[call-overload]
            if colonne is not None and colonne.width != voulues[cle]:
                self._resize_rebuild()
                return

    def _resize_widths(self) -> dict[str, int]:
        # Les largeurs qu'on voit, pas les défauts de config : c'est d'elles
        # que partent `<` et `>`.
        return self._largeurs()

    def on_resize(self, event: events.Resize) -> None:
        """La fenêtre change de taille : Fichier reprend la place laissée.

        Sans cela, la largeur calculée à l'entrée dans le dossier restait
        figée : agrandir la fenêtre laissait un vide à droite, la réduire
        poussait Audio hors de l'écran. Un bord tiré à la souris envoie une
        rafale d'événements : on ne reconstruit qu'une fois, quand elle cesse.
        """
        if self._minuterie_largeur is not None:
            self._minuterie_largeur.stop()
        self._minuterie_largeur = self.set_timer(0.15, self._suivre_la_fenetre)

    def _suivre_la_fenetre(self) -> None:
        self._minuterie_largeur = None
        self._ajuster_colonnes()

    def _resize_persist(self, key: str, width: int) -> None:
        if self._nav.is_virtual:
            return
        # En mémoire seulement : l'accueil repart des largeurs par défaut à
        # chaque lancement (`reset_browser_columns`), et chaque `<` / `>`
        # réécrivait config.toml, `fsync` compris (CR-144).
        cfg_mod.set_column_width(self._app.cfg, key, width)

    def _resize_rebuild(self) -> None:
        """Reconstruit colonnes + données après resize. Conserve curseur + sélection."""
        # Les colonnes des volumes ne se redimensionnent pas. Reconstruire ici,
        # avant que la liste soit chargée, posait la ligne « dossier vide » des
        # fichiers dans une table de quatre colonnes : l'application tombait.
        if self._nav.is_virtual:
            return
        table      = self.query_one(DataTable)
        cursor_row = table.cursor_row
        subdirs    = [p for t, p in self._rows
                      if t in (_ROW_TYPE_DIR, _ROW_TYPE_ISO) and p is not None]
        # Tout le dossier, pas les seules lignes affichées : le filtre a pu
        # changer depuis la dernière construction.
        decisions  = [self._decisions[p] for p in self._dossier
                      if p in self._decisions]
        table.clear(columns=True)
        self._build_columns()
        self._populate_table(subdirs, decisions)
        if table.row_count > 0:
            table.move_cursor(row=min(cursor_row, table.row_count - 1))

    # ─── Navigation ───────────────────────────────────────────────────────────

    def _current_row_info(self) -> tuple[str, Path | None]:
        table = self.query_one(DataTable)
        idx   = table.cursor_row
        if 0 <= idx < len(self._rows):
            return self._rows[idx]
        return ("", None)

    def action_play(self) -> None:
        """
        Ouvre le fichier sous le curseur dans mpv.

        Juger une source avant de décider quoi en faire évite d'ouvrir un
        lecteur à côté : c'est souvent la première chose qu'on veut faire
        devant une liste de fichiers.
        """
        row_type, path = self._current_row_info()
        if row_type != _ROW_TYPE_FILE or path is None:
            return
        if not preview.available():
            self.app.bell()
            self._flash_status(_("mpv missing — run the preflight again to install it."))
            return
        dec = self._decisions.get(path)
        try:
            preview.open_file(dec.info.lecture if dec else path)
        except Exception as e:
            self.app.bell()
            self._flash_status(_("Cannot play: {error}").format(error=texte_erreur(e)))

    def action_delete_file(self) -> None:
        """
        Supprime définitivement le fichier sous le curseur, après confirmation.

        Pendant du Visualiser : juger une source amène parfois à constater
        qu'elle ne vaut rien. Autant s'en débarrasser sans quitter l'écran.
        """
        row_type, path = self._current_row_info()
        if row_type != _ROW_TYPE_FILE or path is None:
            return
        # Un titre de disque n'est pas un fichier à soi : ses fichiers sont
        # ceux du disque, partagés avec d'autres titres (IE-120, IE-121).
        dec = self._decisions.get(path)
        if ((dec is not None and dec.info.titre is not None)
                or path.suffix.lower() in (".mpls", ".dvd")):
            self.app.bell()
            self._flash_status(_("A disc title cannot be deleted from here: "
                                 "its files belong to the disc."))
            return
        # Un fichier en file ou en cours d'encodage se lit encore (IE-100).
        if path in self._app.sources_en_file():
            self.notify(_("{file} is in the encoding queue: it cannot be "
                          "deleted now.").format(file=path.name), severity="warning",
                        timeout=5)
            return

        def _on_confirm(ok: bool | None) -> None:
            if ok:
                self._delete_now(path)

        from .delete_confirm import DeleteConfirmModal
        self.app.push_screen(DeleteConfirmModal(path), _on_confirm)

    def _delete_now(self, path: Path) -> None:
        """Supprime le fichier et retire sa ligne, sans re-scanner le dossier."""
        try:
            path.unlink()
        except Exception as e:
            # Cas courant sous Windows : mpv tient encore le fichier ouvert.
            self.app.bell()
            self._flash_status(_("Cannot delete: {error}").format(error=texte_erreur(e)))
            return
        # Annoncés par la confirmation : le .nfo et les images Jellyfin (IE-116).
        supprimer_annexes(path)

        self._decisions.pop(path, None)
        self._selected.discard(path)
        self._audio_overrides.pop(path, None)
        self._subtitle_overrides.pop(path, None)
        if path in self._dossier:
            self._dossier.remove(path)

        idx = next(
            (i for i, (t, p) in enumerate(self._rows)
             if t == _ROW_TYPE_FILE and p == path),
            None,
        )
        if idx is None:
            return
        del self._rows[idx]
        try:
            self.query_one(DataTable).remove_row(str(path))
        except Exception:
            pass

        if not self._rows:
            self._refresh_view()   # dossier vidé : faire apparaître le placeholder
        else:
            self._update_status()

    def _flash_status(self, message: str) -> None:
        """Message ponctuel dans la barre d'état, effacé au prochain rafraîchissement."""
        try:
            self.query_one("#status-bar", Static).update(f" {message}")
        except Exception:
            pass

    def action_enter_dir(self) -> None:
        row_type, path = self._current_row_info()
        if row_type == _ROW_TYPE_DIR and path is not None:
            self._nav.enter(path)
            self._selected.clear()
            self._precoche = None
            self._refresh_view()
        elif row_type == _ROW_TYPE_ISO and path is not None:
            self._flash_status(_("Opening {file}…").format(file=path.name))
            self._ouvrir_iso(path)
        elif row_type == _ROW_TYPE_FILE:
            # C'est ↵ que le mode commande, et lui seul : `T` garde son sens
            # d'origine — l'écran des pistes — quel que soit le mode. Router la
            # bascule sur `action_open_tracks` détournait les deux touches à la
            # fois, et rendait l'écran des pistes inatteignable en assistant.
            if getattr(self.app, "wizard_mode", False):
                self.action_open_wizard()
            else:
                self.action_open_tracks()

    @work(thread=True, group="iso")
    def _ouvrir_iso(self, image: Path) -> None:
        """Ouvre une image de disque (IE-224) : un DVD se lit en place, le reste
        est monté — hors du fil de l'interface, un NAS en veille se fait attendre."""
        depart = self._nav.current
        racine = image
        cause = ""
        try:
            if not dvd.est_disque(image):
                racine = iso.monter(image)
                if not bluray.est_disque(racine):
                    # Un DVD sans répertoire ISO 9660 : `dvdvideo` ne lit pas un
                    # volume sans lettre (mesuré).
                    cause = (_("{file}: this DVD image can only be read once mounted "
                               "in Windows. Mount it yourself, then open its drive.")
                             if dvd.est_disque(racine) else
                             _("{file} holds neither a Blu-ray nor a DVD.")
                             ).format(file=image.name)
                    iso.demonter(image)
        except ErreurAffichable as e:
            cause = texte_erreur(e)
        try:
            self.app.call_from_thread(self._entrer_iso, depart, racine, cause)
        except RuntimeError:
            pass                            # IRIS s'est fermé entre-temps

    def _entrer_iso(self, depart: Path, racine: Path, cause: str) -> None:
        if cause:
            self.notify(cause, severity="warning", timeout=8)
        # L'utilisateur est parti ailleurs pendant le montage : il y reste.
        if self._nav.is_virtual or self._nav.current != depart:
            return
        if cause:
            self._update_status()
            return
        self._nav.enter(racine)
        self._selected.clear()
        self._precoche = None
        self._refresh_view()

    def action_accueil(self) -> None:
        """La racine : les volumes du système, pas le dossier de travail."""
        if self._nav.is_virtual:
            return
        self._nav.aller_aux_volumes()
        self._selected.clear()
        self._precoche = None
        self._refresh_view()

    def action_emplacements(self) -> None:
        """Gérer les emplacements (IE-162) — depuis la liste des volumes."""
        if not self._nav.is_virtual:
            return
        from .emplacements import EmplacementsScreen

        def _retour(change: bool | None) -> None:
            if change:
                self._nav.emplacements = emp_mod.lire(self._app.cfg)
                self._refresh_view()

        self.app.push_screen(EmplacementsScreen(), _retour)

    def action_youtube(self) -> None:
        """Télécharger une vidéo YouTube (IE-180). Le dossier de destination
        se choisit au premier usage ; Options le change ensuite."""
        from core import youtube
        cfg = self._app.cfg
        if youtube.outils(cfg_mod.get_bin_dir(cfg)) is None:
            self.notify(_("Downloading from YouTube needs yt-dlp and Deno. "
                          "Restart IRIS ENCODE and accept their installation."),
                        severity="warning", timeout=8)
            return
        dossier = cfg_mod.get_youtube_dir(cfg)
        if dossier is not None:
            self._ouvrir_youtube(dossier)
            return
        from .output_dir import OutputDirScreen

        def _choisi(d: Path | None) -> None:
            if d is None:
                return
            cfg.setdefault("app", {})["youtube_dir"] = str(d)
            sauver_config(self.app)
            self._ouvrir_youtube(d)

        self.app.push_screen(OutputDirScreen(
            cfg_mod.get_output_dir(cfg),
            note=_("Where should downloaded videos go? Options can change it "
                   "later."),
            titre=_("YouTube downloads")), _choisi)

    def _ouvrir_youtube(self, dossier: Path) -> None:
        from .youtube import YouTubeScreen

        def _telecharge(chemins: list[Path] | None) -> None:
            if not chemins:
                return
            # Le dossier des vidéos, les vidéos cochées : `F2` les encode.
            dossier = chemins[0].parent
            if self._nav.is_virtual or self._nav.current != dossier:
                self._nav.enter(dossier)
                self._selected.clear()
                self._precoche = None
            self._selected.update(chemins)
            self._refresh_view()
            if len(chemins) == 1:
                self.notify(_("Downloaded: {file}. It is checked, ready to "
                              "encode.").format(file=chemins[0].name), timeout=8)
            else:
                self.notify(ngettext(
                    "{count} video downloaded. It is checked, ready to encode.",
                    "{count} videos downloaded. They are checked, ready to encode.",
                    len(chemins)).format(count=len(chemins)), timeout=8)

        self.app.push_screen(YouTubeScreen(dossier), _telecharge)

    def action_go_up(self) -> None:
        changed = self._nav.go_up()
        if changed:
            self._selected.clear()
            self._precoche = None
            self._refresh_view()

    # ─── Sélection ────────────────────────────────────────────────────────────

    def action_toggle_select(self) -> None:
        row_type, path = self._current_row_info()
        if row_type != _ROW_TYPE_FILE or path is None:
            return
        if path in self._selected:
            self._selected.discard(path)
        else:
            self._selected.add(path)
            self._annoncer_forcees([path])
        self._update_row_check(path)
        self._update_status()

    def action_select_toggle_all(self) -> None:
        """`A` : coche tout ce qu'il y a à faire ici, ou décoche tout si c'est
        déjà fait — une touche au lieu de `A` et `N` (v0.9.3.2).

        « Tout » exclut nos propres sorties. Elles restent atteignables à
        l'`espace` : réencoder une sortie est un geste légitime, mais c'en est
        un qui se demande, pas un que « tout sélectionner » emporte sans qu'on
        le voie.
        """
        cochables = [path for row_type, path in self._rows
                     if row_type == _ROW_TYPE_FILE and path is not None
                     and path not in self._produits]
        if cochables and all(p in self._selected for p in cochables):
            paths = list(self._selected)
            self._selected.clear()
            for path in paths:
                self._update_row_check(path)
            self._update_status()
            return
        for path in cochables:
            self._selected.add(path)
            self._update_row_check(path)
        self._annoncer_forcees(list(self._selected))
        self._update_status()

    # ─── Filtre (L, Z) ────────────────────────────────────────────────────────

    def _refiltrer(self) -> None:
        """Reconstruit la vue sous le nouveau filtre, curseur sur la même ligne
        si elle reste visible."""
        _type, path = self._current_row_info()
        self._resize_rebuild()
        table = self.query_one(DataTable)
        idx = next((i for i, (_t, p) in enumerate(self._rows) if p == path), 0)
        if table.row_count > 0:
            table.move_cursor(row=idx)

    def action_filtre_type(self) -> None:
        if self._nav.is_virtual:
            return
        from .value_picker import ValuePickerScreen
        options = options_filtre([self._decisions[p] for p in self._dossier
                                  if p in self._decisions])
        cles    = [c for c, _l in options]
        courant = cles.index(self._filtre) if self._filtre in cles else 0

        def _on_pick(idx: int | None) -> None:
            if idx is None:
                return
            self._filtre = cles[idx]
            self._refiltrer()
        self.app.push_screen(
            ValuePickerScreen(_("Filter"), [l for _c, l in options], courant),
            _on_pick)

    def _libelle_tri(self) -> str:
        """Le tri en place, pour la barre d'état ; rien pour l'ordre par défaut."""
        if self._tri == TRI_NOM and not self._tri_decroissant:
            return ""
        sens = "▼" if self._tri_decroissant else "▲"
        return _("Sort: {column}").format(
            column=f"{_(self.RESIZE_LABELS[self._tri])} {sens}")

    def action_trier(self) -> None:
        """Choisit le critère de tri ; rechoisir le critère en place inverse le sens."""
        if self._nav.is_virtual:
            return
        from .value_picker import ValuePickerScreen
        cles = list(TRIS)
        libelles = [_(self.RESIZE_LABELS[c])
                    + (("  ▼" if self._tri_decroissant else "  ▲")
                       if c == self._tri else "")
                    for c in cles]

        def _on_pick(idx: int | None) -> None:
            if idx is None:
                return
            critere = cles[idx]
            if critere == self._tri:
                self._tri_decroissant = not self._tri_decroissant
            else:
                self._tri, self._tri_decroissant = critere, TRIS[critere]
            self._refiltrer()
        self.app.push_screen(
            ValuePickerScreen(_("Sort by"), libelles, cles.index(self._tri)),
            _on_pick)

    def action_masquer_skip(self) -> None:
        if self._nav.is_virtual:
            return
        self._masquer_skip = not self._masquer_skip
        self._footer_suit_le_mode()
        self._refiltrer()

    # ─── Ouverture des autres écrans ──────────────────────────────────────────

    def action_toggle_wizard(self) -> None:
        """Bascule assistant / parcours libre. Le choix tient pour la session."""
        app = self.app
        app.wizard_mode = not getattr(app, "wizard_mode", True)   # type: ignore[attr-defined]
        self._update_profile_bar()
        self._footer_suit_le_mode()
        self._flash_status(
            _("Guided mode — {key} opens the guided path, one file at a "
              "time.").format(key=touche("enter"))
            if app.wizard_mode else                               # type: ignore[attr-defined]
            _("Manual mode — {key} opens the Tracks screen.").format(key=touche("enter")))

    def action_open_wizard(self) -> None:
        """Ouvre le parcours guidé sur le fichier sous le curseur."""
        row_type, path = self._current_row_info()
        if row_type != _ROW_TYPE_FILE or path is None:
            return
        dec = self._decisions.get(path)
        if dec is None:
            return
        from .wizard import WizardScreen

        def _retour(_res) -> None:
            # L'assistant travaille sur la décision elle-même : ses choix
            # tiennent, la ligne doit les montrer (CR-87).
            if dec.info.path != path:
                # Un mux a été adopté : la décision porte sur le fichier produit.
                self._oublier(path)
                self._decisions[dec.info.path] = dec
                self._refresh_view()
            else:
                self._retenir(path, dec)
                self._redessiner(path)
            self._update_status()
        self._apres_entrelacement(
            [dec], lambda: self.app.push_screen(WizardScreen(dec), _retour))

    def action_open_tracks(self) -> None:
        row_type, path = self._current_row_info()
        if row_type != _ROW_TYPE_FILE or path is None:
            return
        if path not in self._decisions:
            return
        # L'écran travaille sur une copie : `⌫` n'en garde rien, pas même un
        # profil changé par `F4` (CR-81). Elle remplace la décision de
        # l'accueil seulement quand l'écran rend une sélection.
        dec = deepcopy(self._decisions[path])
        from .tracks import TracksScreen
        from core.decision import TracksSelection, decide_audio
        def _on_tracks_return(result: TracksSelection | None) -> None:
            if result is None:
                return
            # Un mux a pu adopter un nouveau fichier : la décision ne porte
            # plus sur `path`. On la ré-indexe, et les sélections de pistes
            # faites sur l'ancien fichier ne s'appliquent plus.
            adopted = dec.info.path != path
            if adopted:
                self._oublier(path)
                self._decisions[dec.info.path] = dec
            else:
                self._decisions[path] = dec
                # Stocker les overrides pistes
                self._audio_overrides[path]    = result.audio
                self._subtitle_overrides[path] = result.subtitle_indices
                # Recalculer la décision audio
                dec.audio            = decide_audio(dec.info, dec.profile, result.audio)
                dec.subtitle_indices = result.subtitle_indices
                # Les pistes gardées décident du remux (IE-175).
                ajuster_remux(dec)
            # Appliquer les overrides vidéo
            if result.video_override:
                from dataclasses import replace as dc_replace
                from core.decision import choisir_codec
                ov = result.video_override
                # Codec et sort du DV se tranchent ensemble : HEVC ne garde le
                # DV par réencodage que si le DV est bien conservé.
                if ov.action is not None or ov.dv_action is not None:
                    dec.video = choisir_codec(
                        dec, ov.action or dec.video.action, ov.dv_action)
                if ov.bitrate       is not None: dec.video = dc_replace(dec.video, target_bitrate=ov.bitrate)
                if ov.delete_source is not None: dec.delete_source_override = ov.delete_source
            if adopted:
                self._refresh_view()   # le fichier muxé remplace l'ancien
            else:
                self._retenir(path, dec)
                self._redessiner(path)
            # Lancement direct demandé depuis TracksScreen
            if result.launch_mode == "dryrun":
                self._apres_entrelacement([dec], lambda: self._ouvrir_dryrun([dec]))
            elif result.launch_mode == "run":
                self._apres_entrelacement([dec], lambda: self._confier([dec]))
        # Les pistes mènent à l'aperçu, au mux, à la synchro : l'analyse est
        # faite avant, comme pour l'assistant.
        self._apres_entrelacement(
            [dec], lambda: self.app.push_screen(TracksScreen(dec), _on_tracks_return))

    def _refus_sans_selection(self, action: str) -> None:
        """F1/F2 sans rien de coché : le dire, plutôt que ne rien faire (UX-17).

        Une touche sans effet et sans message se lit comme une touche cassée.
        """
        if self._nav.is_virtual:
            texte = _("{action}: first enter a volume, then check files "
                      "({key}).").format(action=action, key=touche("space"))
        else:
            texte = _("{action}: no file checked — {key} checks the line, "
                      "{all_key} checks everything.").format(
                action=action, key=touche("space"), all_key=touche("a"))
        self.notify(texte, severity="warning", timeout=4)

    def _cochees(self) -> list[FileDecision]:
        """Les décisions cochées, dans l'ordre alphabétique, quel que soit le
        tri de la vue (O).

        `_selected` est un ensemble : le parcourir tel quel donnait l'ordre des
        hachages, et un lot partait — et s'affichait — dans un ordre que rien
        ne permettait de suivre. Même tri que `list_videos`.
        """
        return [self._decisions[p] for p in sorted(self._selected)
                if p in self._decisions]

    def _apres_entrelacement(self, decisions: list[FileDecision], suite) -> None:
        """`suite()` une fois l'entrelacement de `decisions` analysé.

        L'aperçu et l'assistant le montrent, l'encodage en tire son filtre :
        l'analyse, sortie du listage, doit être faite avant. Elle se termine
        hors du fil de l'interface, qui ne gèle pas pendant ses 4 à 30 s.
        """
        attente = [d.info for d in decisions if entrelacement_en_attente(d.info)]
        if not attente:
            suite()
            return
        if self._attente_entrelacement:
            self.notify(_("Interlacing analysis still running — the screen "
                          "will open by itself."), timeout=4)
            return
        self._attente_entrelacement = True
        self.notify(ngettext(
            "Interlacing analysis of {count} file first: the screen opens when "
            "it is done.",
            "Interlacing analysis of {count} files first: the screen opens when "
            "it is done.", len(attente)).format(count=len(attente)), timeout=6)
        self._attendre_entrelacement(attente, suite)

    @work(thread=True, name="interlacing-wait")
    def _attendre_entrelacement(self, infos: list, suite) -> None:
        try:
            with ThreadPoolExecutor(max_workers=min(SCAN_WORKERS, len(infos)),
                                    thread_name_prefix="idet") as pool:
                list(pool.map(analyser_entrelacement, infos))
        finally:
            self.app.call_from_thread(setattr, self, "_attente_entrelacement", False)
        self.app.call_from_thread(suite)

    def action_open_dryrun(self) -> None:
        decisions = [force_skip_to_encode(d) for d in self._cochees()]
        if not decisions:
            self._refus_sans_selection(_("Dry run"))
            return
        self._apres_entrelacement(decisions, lambda: self._ouvrir_dryrun(decisions))

    def _ouvrir_dryrun(self, decisions: list[FileDecision]) -> None:
        from .dryrun import DryrunScreen
        self.app.push_screen(DryrunScreen(decisions))

    def action_open_run(self) -> None:
        decisions = [force_skip_to_encode(d) for d in self._cochees()]
        if not decisions:
            self._refus_sans_selection(_("Encode"))
            return
        self._apres_entrelacement(decisions, lambda: self._confier(decisions))

    def _confier(self, decisions: list[FileDecision]) -> None:
        """À la file d'encodage ; les fichiers confiés se décochent (IE-100).

        Rester cochés, ils partiraient une seconde fois au prochain `F2` — que
        la file refuserait, mais avec un message pour rien.
        """
        confies = {d.info.path for d in decisions}

        def _decocher() -> None:
            # Seulement une fois en file : renoncer au choix du dossier de
            # sortie ne met rien en file, et ne doit rien décocher (CR-76).
            for path in confies & self._selected:
                self._selected.discard(path)
                self._update_row_check(path)
            self._update_status()
        confirmer_greffes(self.app, decisions,
                          lambda: self._app.encoder(decisions, apres=_decocher))

    # ─── Registre des réglages explicites ─────────────────────────────────────

    def _retenir(self, path: Path, dec: FileDecision) -> None:
        """Note ce que `dec` règle à la main, pour le réappliquer au rescan."""
        reglages = reglages_explicites(dec, self._active_profile(),
                                       self._audio_overrides.get(path),
                                       self._subtitle_overrides.get(path))
        if reglages.vide:
            self._reglages.pop(path, None)
        else:
            self._reglages[path] = reglages

    def _oublier(self, path: Path) -> None:
        """Ce fichier n'est plus celui qu'on règle (un mux l'a remplacé)."""
        self._decisions.pop(path, None)
        self._audio_overrides.pop(path, None)
        self._subtitle_overrides.pop(path, None)
        self._reglages.pop(path, None)

    def _redessiner(self, path: Path) -> None:
        """La ligne entière d'un fichier, d'après sa décision actuelle."""
        dec = self._decisions.get(path)
        if dec is None:
            return
        try:
            table = self.query_one(DataTable)
            cells = self._row_cells(dec, self._check_str(path), path in self._produits)
            for col, cell in zip(["check", *self.RESIZE_COLS], cells):
                table.update_cell(str(path), col, cell, update_width=False)
        except Exception:
            pass

    # ─── Collage de parties (J) ───────────────────────────────────────────────

    def action_join_parts(self) -> None:
        """Recoud les fichiers cochés en un seul, à encoder ensuite normalement.

        Les décisions sont déjà en mémoire : l'écran de collage n'a pas à
        rescanner, il lui faut seulement les `VideoInfo` des parties.
        """
        from core.joiner import MIN_PARTIES

        infos = [d.info for d in self._cochees()]
        if len(infos) < MIN_PARTIES:
            self.app.bell()
            self._flash_status(
                _("Join: check at least {count} parts ({key}).").format(
                    count=MIN_PARTIES, key=touche("space")))
            return

        from .join import JoinScreen

        def _apres_collage(ok: bool | None) -> None:
            if ok:
                # Le fichier produit n'est pas dans la table : le dossier est
                # relu pour qu'il s'y travaille comme les autres.
                self._selected.clear()
                self._refresh_view()

        self.app.push_screen(JoinScreen(infos), _apres_collage)

    def action_open_options(self) -> None:
        from .options import OptionsScreen

        avant = cfg_mod.get_min_title_minutes(self._app.cfg)

        def _enregistre(ok) -> None:
            # Seule la durée minimale des titres change la liste (CR-98) : le
            # reste ne vaut pas de rescanner un partage réseau.
            if (ok and not self._nav.is_virtual
                    and cfg_mod.get_min_title_minutes(self._app.cfg) != avant):
                self._refresh_view()
        self.app.push_screen(OptionsScreen(), _enregistre)

    def action_open_config(self) -> None:
        from .config import ConfigScreen
        def _on_config_return(changed: bool) -> None:
            if changed:
                # Recalcul des décisions avec le nouveau profil
                self._decisions.clear()
                self._update_profile_bar()
                self._refresh_view()
        self.app.push_screen(ConfigScreen(), _on_config_return)

    # ─── Run récursif (R) ─────────────────────────────────────────────────────

    def action_recursive_run(self) -> None:
        row_type, path = self._current_row_info()
        if row_type != _ROW_TYPE_DIR or path is None:
            # Une touche sans effet ni message se lit comme une touche cassée
            # (UX-17, CR-102).
            self.notify(_("{key}: place the cursor on a folder — its whole tree "
                          "is analyzed.").format(key=touche("r")),
                        severity="warning", timeout=4)
            return
        if self._recursif_en_cours:
            self.notify(_("A recursive scan is already running."), timeout=4)
            return
        pret = self._recursif_pret
        if (pret is not None and pret[0] == path
                and pret[1] == self._app.active_profile_id):
            self._recursif_pret = None
            self._ouvrir_dryrun(pret[2])
            return
        from .recursive_confirm import RecursiveConfirmModal
        def _on_confirm(ok: bool) -> None:
            if ok and not self._recursif_en_cours:
                self._recursif_en_cours = True
                self._recursif_pret = None
                self._launch_recursive_scan(path)
        self.app.push_screen(RecursiveConfirmModal(path, self._active_profile().nom),
                             _on_confirm)

    @work(thread=True, name="recursive-scan")
    def _launch_recursive_scan(self, directory: Path) -> None:
        try:
            decisions, profil = self._scan_recursif(directory)
        except Exception as e:
            _LOG.error("Recursive scan of %s failed", directory, exc_info=e)
            self.app.call_from_thread(self._fin_recursif, directory, "", [], e)
            return
        self.app.call_from_thread(self._fin_recursif, directory, profil,
                                  decisions, None)

    def _fin_recursif(self, directory: Path, profil: str,
                      decisions: list[FileDecision], erreur: Exception | None) -> None:
        """Le scan récursif fini. L'aperçu ne s'ouvre que si l'accueil est au
        premier plan : il s'empilait sur l'écran courant quel qu'il soit —
        les pistes, une modale, la vue des encodages (CR-128). Sinon il est
        gardé, et `R` sur le dossier l'ouvre sans tout réanalyser."""
        self._recursif_en_cours = False
        notice = self.query_one("#scan-notice", Static)
        notice.update("")
        if erreur is not None:
            notice.update("⚠ " + _("Recursive scan failed: {error}").format(
                error=texte_erreur(erreur)))
            return
        if not decisions:
            notice.update("⚠ " + _("No file to encode in this folder."))
            return
        if self.app.screen is self:
            self._ouvrir_dryrun(decisions)
            return
        self._recursif_pret = (directory, profil, decisions)
        self.app.notify(ngettext(
            "Recursive scan of {folder} done: {count} file to encode. {key} on "
            "the folder opens its dry run.",
            "Recursive scan of {folder} done: {count} files to encode. {key} on "
            "the folder opens their dry run.", len(decisions)).format(
                folder=directory.name, count=len(decisions), key=touche("r")),
            timeout=10)

    def _scan_recursif(self, directory: Path) -> tuple[list[FileDecision], str]:
        self.app.call_from_thread(
            self.query_one("#scan-notice", Static).update,
            "⏳ " + _("Recursive scan of {folder}…").format(folder=directory.name),
        )
        def _progres(fait: int, total: int) -> None:
            self.app.call_from_thread(
                self.query_one("#scan-notice", Static).update,
                "⏳ " + _("Analyzing… {done} / {total}").format(
                    done=fait, total=total))

        infos     = scan_directory_recursive(directory, _progres)
        profile   = self._active_profile()
        decisions = [decide(info, profile) for info in infos]
        decisions = [d for d in decisions if d.video.action != VideoAction.SKIP]
        # L'aperçu montre le désentrelacement : l'analyse, que le scan ne
        # fait plus, se fait ici, hors du fil de l'interface.
        attente = [d.info for d in decisions if entrelacement_en_attente(d.info)]
        if attente:
            fait = 0
            verrou = threading.Lock()

            def _sonder(info) -> None:
                nonlocal fait
                analyser_entrelacement(info)
                with verrou:
                    fait += 1
                    n = fait
                self.app.call_from_thread(
                    self.query_one("#scan-notice", Static).update,
                    "⏳ " + _("Interlacing analysis… {done} / {total}").format(
                        done=n, total=len(attente)))

            with ThreadPoolExecutor(max_workers=min(SCAN_WORKERS, len(attente)),
                                    thread_name_prefix="idet") as pool:
                list(pool.map(_sonder, attente))
        return decisions, profile.id

    # ─── Métadonnées IMDB / AlloCiné ─────────────────────────────────────────

    def _open_meta(self, source: str) -> None:
        row_type, path = self._current_row_info()
        if row_type != _ROW_TYPE_FILE or path is None:
            return
        from .meta_popup import MetaPopup
        # Un titre de disque se cherche par le nom du disque, pas par
        # « 00800 » ou « TITLE 01 » (CR-100) : un chemin qui le porte.
        dec = self._decisions.get(path)
        if dec is not None and dec.info.titre is not None:
            path = dec.info.dossier / f"{dec.info.stem_sortie}.mkv"
        self.app.push_screen(MetaPopup(path, source))

    def action_open_fiche(self) -> None:
        """AlloCiné d'abord ; `Tab` dans la fiche passe à IMDB."""
        self._open_meta("allocine")

    # ─── Survol : chemin complet dans la zone notice ──────────────────────────

    def _libelle_survol(self, chemin: Path) -> str:
        """Ce que la barre d'état ne dit pas déjà.

        Elle affiche le dossier courant ; répéter ce préfixe quatre lignes plus
        bas coûtait une quarantaine de colonnes, et sur un chemin réseau il ne
        restait plus la place d'afficher le nom du fichier. Un scan récursif
        remonte en revanche des fichiers de sous-dossiers : là, le chemin
        relatif dit quelque chose que la barre d'état ignore.
        """
        try:
            relatif = chemin.relative_to(self._nav.current)
        except ValueError:
            return str(chemin)      # hors de l'arborescence courante
        return str(relatif)

    @on(DataTable.RowHighlighted)
    def _on_row_highlight(self, event: DataTable.RowHighlighted) -> None:
        """Affiche le fichier survolé, sans répéter le dossier courant."""
        row_type, path = self._current_row_info()
        if path:
            notice = self.query_one("#scan-notice", Static)
            notice.update(self._libelle_survol(path))

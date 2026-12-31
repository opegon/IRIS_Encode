"""
tui/screens/mux_run.py — Exécution du mux mkvmerge avec progression.

Opération immédiate sur un seul fichier : mkvmerge réécrit le conteneur
entier (copie disque), d'où la barre de progression plutôt qu'un flash.
Chemin d'exécution distinct de la file d'encodage.
"""
from __future__ import annotations

from pathlib import Path

from textual import work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import Label, ProgressBar, Static

from core.i18n import N_, _, ngettext, texte_erreur
from core.decision import (FileDecision, dossier_inscriptible, fichier_encours,
                           force_skip_to_encode, publier)
from core.muxer import MuxProcess, build_mux_command, mkvmerge_reussi, sortie_mux_libre

from ..common import confier_a_la_file, barre_etat, actions_ecran, footer_line2, retour_accueil, touche
from ..widgets.entete import Entete
from ..widgets.footer import KeyFooter



def commande_courte(cmd: list[str]) -> str:
    """La commande, chemins réduits à leur nom de fichier.

    Les chemins complets faisaient l'essentiel de sa longueur ; le dossier
    est celui de la source, déjà connu (UX-26).
    """
    # Un nom de piste peut contenir « / » (« VF / AC3 ») : seuls les chemins
    # absolus sont réduits.
    return " ".join(Path(a).name if Path(a).is_absolute() else a for a in cmd)


class MuxScreen(Screen[bool]):
    """Lance mkvmerge et suit sa progression."""

    BINDINGS = [
        Binding("f1",        "dryrun",  N_("Dry run"),  show=True),
        Binding("f2",        "encode",  N_("Encode"), show=True),
        Binding("backspace", "go_back", N_("Back"),  show=True),
        Binding("escape",    "go_back", N_("Back"),  show=False, priority=True),
        # `priority` : un DataTable etouffe la touche avant les bindings —
        # meme avertissement qu'en tete de tui/mixins.py.
        Binding("ctrl+home", "accueil",   N_("Home"),       show=True,
                priority=True),
    ]

    DEFAULT_CSS = """
    MuxScreen { layout: vertical; }
    #mux-body {
        height: 1fr;
        padding: 1 2;
        layout: vertical;
    }
    #mux-out    { color: $text; height: 2; }
    #mux-bar-row {
        height: 2;
        layout: horizontal;
    }
    #mux-label  { width: 12; }
    #mux-bar    { width: 1fr; }
    #mux-state  { height: 2; }
    /* Repliée : la commande brute occupait l'écran (UX-26). */
    #mux-cmd {
        height: auto;
        max-height: 4;
        color: $text-muted;
        border-top: solid $primary;
        padding-top: 1;
    }
    """

    def __init__(self, decision: FileDecision) -> None:
        super().__init__()
        self._decision = decision
        self._source   = decision.info.path
        self._tracks   = list(decision.external_tracks)
        # Libre au départ : un mux ne remplace ni n'efface jamais un fichier
        # qu'il n'a pas écrit (CR-113).
        self._output   = sortie_mux_libre(self._source)
        self._encours  = fichier_encours(self._output)      # IE-232
        self._process: MuxProcess | None = None
        self._done     = False
        self._ok       = False

    def compose(self) -> ComposeResult:
        yield Entete()
        yield Static("", id="status-bar", classes="status-bar", markup=False)
        with Static(id="mux-body"):
            yield Static("", id="mux-out", markup=False)
            with Static(id="mux-bar-row"):
                yield Label("Mux", id="mux-label")
                yield ProgressBar(total=100, show_eta=False, id="mux-bar")
            yield Static("", id="mux-state", markup=False)
            yield Static("", id="mux-cmd")
        yield KeyFooter(
            actions=actions_ecran(self),
            nav=footer_line2(back=True, accueil=True),
        )

    def on_mount(self) -> None:
        self.query_one("#status-bar", Static).update(barre_etat(
            "Mux", self._source.name,
            ngettext("{count} added track", "{count} added tracks",
                     len(self._tracks)).format(count=len(self._tracks))
        ))
        self.query_one("#mux-out", Static).update(
            _("Output: {file}").format(file=self._output.name))
        self._run()

    # ── Exécution ─────────────────────────────────────────────────────────────

    def _set(self, widget_id: str, text: str) -> None:
        try:
            self.query_one(widget_id, Static).update(text)
        except Exception:
            pass

    def _set_progress(self, pct: int) -> None:
        try:
            self.query_one("#mux-bar", ProgressBar).progress = pct
        except Exception:
            pass

    @work(thread=True, name="muxer")
    def _run(self) -> None:
        if self._decision.info.titre is not None:
            # Un titre de Blu-ray (IE-120) : sa sortie s'écrirait dans le disque.
            self._done = True
            self.app.call_from_thread(
                self._set, "#mux-state",
                "✗ " + _("A disc title is not muxed in place: encode it, or add "
                         "the tracks when it is encoded."))
            return
        if not dossier_inscriptible(self._output.parent):
            # Un ISO monté (IE-118) : le mux s'écrit à côté de la source.
            self._done = True
            self.app.call_from_thread(
                self._set, "#mux-state",
                "✗ " + _("This folder is read-only: the muxed file cannot be "
                         "written next to the source."))
            return
        try:
            cmd = build_mux_command(self._source, self._tracks, self._encours)
        except ValueError as e:
            self._done = True
            self.app.call_from_thread(
                self._set, "#mux-state", f"✗ {texte_erreur(e)}")
            return

        self.app.call_from_thread(self._set, "#mux-cmd", commande_courte(cmd))
        self.app.call_from_thread(
            self._set, "#mux-state", "▶ " + _("Mux started — copying the container…"))

        proc = MuxProcess(cmd)
        self._process = proc
        proc.start()

        for line, pct in proc.iter_progress():
            if pct is not None:
                self.app.call_from_thread(self._set_progress, pct)
                self.app.call_from_thread(self._set, "#mux-state", f"▶ Mux — {pct}%")

        rc         = proc.wait()
        # Code 1 : des avertissements, la sortie vaut (CR-89).
        reussi     = mkvmerge_reussi(rc, self._encours)
        self._process = None
        defaut = ""
        if reussi:
            self._output, defaut = publier(self._encours, self._output, set())
        self._ok   = reussi and not defaut
        # Réussi, il n'est fini qu'une fois relu : `F1` / `F2` viseraient
        # encore la source d'origine.
        self._done = not self._ok

        if self._ok:
            self.app.call_from_thread(self._set_progress, 100)
            self.app.call_from_thread(
                self._set, "#mux-state", "▶ " + _("Reading the muxed file back…"))
            # Ici, pas sur le fil d'interface (CR-124) : ffprobe, l'estimation
            # du SAR d'une source SD (cropdetect, Wikidata), puis l'analyse
            # d'entrelacement que l'aperçu ou l'encodage lanceraient — 4 à
            # 30 s d'interface figée.
            try:
                from core import scanner
                info = scanner.scan(self._output)
                scanner.analyser_entrelacement(info)
            except Exception as e:
                self._done = True
                self.app.call_from_thread(self._relecture_impossible, e)
                return
            self.app.call_from_thread(self._adopt_output, info)
            self._done = True
        elif defaut:
            self.app.call_from_thread(self._set, "#mux-state", f"✗ {defaut}")
        else:
            self._encours.unlink(missing_ok=True)       # partielle (CR-90)
            detail = proc.errors[0] if proc.errors else _("code {code}").format(code=rc)
            self.app.call_from_thread(
                self._set, "#mux-state", "✗ " + _("Mux failed: {detail}").format(detail=detail))

    def _relecture_impossible(self, e: Exception) -> None:
        self._set("#mux-state",
                  "✓ " + _("Mux succeeded ({file}) but cannot be read back: "
                           "{error}. Encoding would target the original "
                           "file.").format(file=self._output.name,
                                           error=texte_erreur(e)))

    def _adopt_output(self, new_info) -> None:
        """
        Bascule la décision sur le fichier muxé, relu par le worker.

        Sans ça, tout ce qui suit (dry-run, encodage) continuerait à viser le
        fichier d'origine : on aurait greffé des pistes pour rien.
        Les pistes externes sont vidées — elles font désormais partie du fichier.
        """
        from core.decision import decide

        fresh = decide(new_info, self._decision.profile)
        self._decision.info             = new_info
        self._decision.video            = fresh.video
        self._decision.audio            = fresh.audio
        self._decision.subtitle_indices = None
        self._decision.external_tracks.clear()
        # Pas de contrainte de conteneur héritée : le fichier muxé vient
        # d'être relu, output_container décidera d'après son contenu réel.

        # Annonce ce que F2 fera : l'action dépend du profil et du fichier
        # produit, autant l'afficher plutôt que de la faire découvrir.
        planned = force_skip_to_encode(self._decision).video.label()
        self._set("#mux-state",
                  "✓ " + _("Done — {file}").format(file=self._output.name))
        self._set("#mux-out",
                  _("Working file: {file}").format(file=self._output.name) + "\n"
                  + _("{key} will encode this file  {decision}").format(
                      key=touche("f2"), decision=planned))

    # ── Enchaînement direct sur l'encodage ────────────────────────────────────

    def _ready(self) -> bool:
        """Le mux doit être terminé et réussi avant d'enchaîner."""
        if self._done and self._ok:
            return True
        self.app.bell()
        self._set("#mux-state",
                  _("Mux in progress…") if not self._done
                  else "✗ " + _("Mux failed — nothing to encode."))
        return False

    def action_encode(self) -> None:
        if not self._ready():
            return
        confier_a_la_file(self.app, [force_skip_to_encode(self._decision)])

    def action_dryrun(self) -> None:
        if not self._ready():
            return
        from .dryrun import DryrunScreen
        self.app.push_screen(
            DryrunScreen([force_skip_to_encode(self._decision)])
        )

    # ── Sortie ────────────────────────────────────────────────────────────────

    def _interrompre(self) -> None:
        """Arrête le processus en cours et efface la sortie partielle.

        Appelée au retour et en quittant l'application (UX-06).
        """
        # Mux interrompu : le fichier partiel n'est pas exploitable
        if self._process and not self._done:
            self._process.terminate()
            self._process.wait()
            try:
                self._encours.unlink(missing_ok=True)
            except OSError:
                pass

    def action_go_back(self) -> None:
        self._interrompre()
        self.dismiss(self._ok)

    def action_accueil(self) -> None:
        """Retour au choix du fichier, sans repasser par les écrans intermédiaires.
        Comme `⌫`, le mux en cours s'arrête : mkvmerge ne survit pas à l'écran
        (CR-91)."""
        self._interrompre()
        retour_accueil(self.app)

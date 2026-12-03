"""
tui/screens/options_session.py — Les options du preset, pour la session
(IE-208, `conception_presets_2026-11-29.md` § 6, « Mode manuel »).

Ouvert par `B` sur l'accueil, en mode manuel. Le formulaire des profils montre
le preset actif au niveau de la session, surcharges comprises :

- `Ctrl+S` rend les valeurs changées, que l'accueil pose comme surcharges de la
  session — rien n'est écrit, et changer de preset les efface ;
- `Ctrl+N` enregistre le tout comme nouveau profil, sous l'identifiant saisi,
  sans les choix de session (suppression, agrandissement) ;
- `Esc` ne change rien.

Rend le dictionnaire des surcharges, ou None.
"""
from __future__ import annotations

from typing import Any

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Label, Static

from core import profiles as prof_mod
from core.i18n import _, N_

from ..common import raccourcis
from ..widgets.profile_form import ProfileForm


def differences(reference: dict[str, Any], saisi: dict[str, Any]) -> dict[str, Any]:
    """Les clés de `saisi` dont la valeur diffère de `reference`."""
    return {cle: val for cle, val in saisi.items() if reference.get(cle) != val}


# Ni choix de session, ni ce qui fait un preset : un profil enregistré d'ici
# est à plat, et porte son identifiant pour nom.
_HORS_PROFIL = ("upscale", "delete_source", "niveaux", "nom")


class OptionsSessionScreen(ModalScreen["dict | None"]):

    DEFAULT_CSS = """
    OptionsSessionScreen { align: center middle; }
    #session-panel {
        width: 110;
        max-width: 98%;
        height: 100%;
        background: $surface;
        border: solid $primary;
        padding: 0 1;
    }
    #session-titre { text-style: bold; }
    #session-form { height: 1fr; overflow-y: auto; }
    #session-id-ligne { height: auto; }
    #nouveau-id { width: 1fr; }
    #session-erreur { color: darkorange; text-style: bold; height: auto; }
    #session-hint { color: $text-muted; }
    """

    BINDINGS = [
        Binding("ctrl+s", "appliquer",   N_("Apply"),           show=False, priority=True),
        Binding("ctrl+n", "enregistrer", N_("Save as profile"), show=False, priority=True),
        Binding("escape", "annuler",     N_("Cancel"),          show=False, priority=True),
    ]

    def __init__(self) -> None:
        super().__init__()
        self._reference: dict[str, Any] = {}

    def compose(self) -> ComposeResult:
        app = self.app
        preset = app.profiles[app.active_profile_id]  # type: ignore[attr-defined]
        with Vertical(id="session-panel"):
            yield Label(_("Options for this session — {profile}, level {level}").format(
                profile=preset.nom,
                level=app.reglages.niveau if preset.a_niveaux else "—"),  # type: ignore[attr-defined]
                id="session-titre")
            yield ProfileForm(id="session-form")
            yield Input(placeholder=_("identifier, to save as a new profile"),
                        id="nouveau-id")
            yield Static("", id="session-erreur", markup=False)
            yield Static(raccourcis([("ctrl+s", N_("Apply")),
                                     ("ctrl+n", N_("Save as profile")),
                                     ("escape", N_("Cancel"))]), id="session-hint")

    def on_mount(self) -> None:
        app = self.app
        preset = app.profiles[app.active_profile_id]  # type: ignore[attr-defined]
        vue = prof_mod.vue_niveau(preset, app.reglages.niveau)  # type: ignore[attr-defined]
        form = self.query_one(ProfileForm)
        # La référence est ce que le formulaire montre du preset seul : ses
        # valeurs par défaut comprises, elles ne comptent pas pour un changement.
        form.load(preset.id, vue, is_new=False)
        self._reference = form.dump()
        form.load(preset.id, {**vue, **app.reglages.surcharges}, is_new=False)  # type: ignore[attr-defined]
        # L'identifiant ne sert ici qu'à « Enregistrer comme profil ».
        form.query_one("#field-id").display = False

    def _saisi(self) -> dict[str, Any]:
        return self.query_one(ProfileForm).dump()

    def action_appliquer(self) -> None:
        self.dismiss(differences(self._reference, self._saisi()))

    def action_annuler(self) -> None:
        self.dismiss(None)

    def _erreur(self, texte: str) -> None:
        self.query_one("#session-erreur", Static).update(texte)

    def action_enregistrer(self) -> None:
        app = self.app
        pid = self.query_one("#nouveau-id", Input).value.strip()
        if not prof_mod.validate_id(pid):
            self._erreur(_("Identifier: allowed characters a-z, A-Z, 0-9, - _"))
            return
        if pid in app.profiles:  # type: ignore[attr-defined]
            self._erreur(_("The profile “{profile}” already exists.").format(profile=pid))
            return
        preset = app.profiles[app.active_profile_id]  # type: ignore[attr-defined]
        data = {**prof_mod.vue_niveau(preset, app.reglages.niveau),  # type: ignore[attr-defined]
                **self._saisi()}
        for cle in _HORS_PROFIL:
            data.pop(cle, None)
        app.profiles[pid] = prof_mod.Profile(id=pid, data=data)  # type: ignore[attr-defined]
        try:
            prof_mod.save_all(app.profiles)  # type: ignore[attr-defined]
        except OSError as e:
            self.notify(_("Profiles not saved, kept for this session only: "
                          "{error}").format(error=e), severity="warning", timeout=8)
        # Le nouveau profil porte les réglages : il devient l'actif, sans
        # surcharge (le setter les vide).
        app.active_profile_id = pid  # type: ignore[attr-defined]
        self.dismiss({})

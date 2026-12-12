"""
tui/screens/wizard.py — L'assistant : un fichier, cinq étapes, `↵` pour avancer.

Écran **autonome**, et non un enchaînement des écrans existants. Le parcours
libre laisse le choix de l'ordre, ce qui suppose de le connaître ; l'assistant
l'impose et ne pose qu'une question à la fois. Ce qu'on retire, c'est la
navigation — **jamais l'information** : chaque étape affiche ce qu'elle a
décidé, et l'étape 2 nomme le fichier qui sortira.

| Étape | Ce qu'on y fait |
|---|---|
| 1 — Fichier | Le nom du fichier et le profil actif. Rien à décider |
| 2 — Décision | Codec, débit et pistes conservées, sur un seul écran |
| 3 — Pistes externes | Présenter un donneur. La mesure est lancée et appliquée aussitôt ; `R` ouvre le recalage pour la vérifier |
| 4 — Lancer | Muxer ou encoder — les deux sont toujours offerts |
| 5 — Terminé | Le résultat, puis retour à l'accueil |

Il ne calcule rien de neuf : `decide()` a déjà arbitré le codec, le débit, le
conteneur, le sort du Dolby Vision et chaque piste. L'assistant parcourt cette
décision, la rend modifiable au même endroit, et n'appelle les écrans
d'exécution qu'à la fin.

Aucun fichier donneur n'est cherché automatiquement : les conventions de nommage
des releases sont sans limite, et un mauvais appariement est *silencieux*.
"""
from __future__ import annotations

from dataclasses import replace as dc_replace
from enum import Enum, auto
from pathlib import Path
from typing import Optional

from rich.cells import cell_len
from rich.text import Text
from textual import work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import DataTable, Label, ProgressBar, Static

from core.i18n import N_, _, ngettext, texte_erreur
from core import sar as sar_mod
from core.decision import (ACTION_CYCLE, AudioAction, choisir_sar,
                           FileDecision, VideoAction, cycle_index,
                           ajuster_remux, choisir_codec, decide_audio,
                           force_skip_to_encode,
                           sortie_prevue, libelle_copie, libelle_ocr,
                           libelle_srt)
from core.muxer import (SyncOrigin, TrackKind, pistes_non_recalees,
                        propager_recalage)
from core.sync import SyncResult, measure_external_track

from ..common import avertir_h264_sdr
from ..common import (confier_a_la_file, confirmer_greffes, langue_affichee, nom_codec, bitrate_picker_config, codec_picker_opts, fmt_duration,
                      footer_line2, retour_accueil, tronquer_milieu,
                      libelle_ecartee, actions_ecran, cellule, colonne_fixe,
                      libelle_type_piste, texte_style, touche)
from ..mixins import TableNavMixin
from ..widgets.entete import Entete
from ..widgets.footer import KeyFooter
from .value_picker import ValuePickerScreen


class Etape(Enum):
    FICHIER  = auto()
    DECISION = auto()
    PISTES   = auto()
    LANCER   = auto()
    TERMINE  = auto()


_ORDRE = [Etape.FICHIER, Etape.DECISION, Etape.PISTES, Etape.LANCER,
          Etape.TERMINE]

# Les touches utiles changent d'une étape à l'autre : proposer « Encoder » au
# moment de choisir le fichier n'aide personne. Le pied de page ne liste donc
# que celles qui agissent ici — mais leurs libellés viennent des `BINDINGS`,
# jamais d'une seconde liste écrite à côté (voir `actions_ecran`).
_TOUCHES_ETAPE: dict["Etape", tuple[str, ...]] = {}

_TITRES = {
    Etape.FICHIER:  N_("File"),
    Etape.DECISION: N_("Decision"),
    Etape.PISTES:   N_("External tracks"),
    Etape.LANCER:   N_("Launch"),
    Etape.TERMINE:  N_("Done"),
}

_TOUCHES_ETAPE.update({
    Etape.FICHIER:  ("enter",),
    Etape.DECISION: ("space", "f6", "f7", "p", "enter"),
    Etape.PISTES:   ("f9", "r", "d", "enter"),
    Etape.LANCER:   ("enter", "f3", "f2"),
    Etape.TERMINE:  ("enter",),
})

# Ce qu'une touche fait à cette étape, quand le libellé général ne le dit pas.
# La ligne d'aide redisait le pied de page avec d'autres mots — « Espace garde
# ou écarte » face à « ␣ Garder » (UX-11) : le pied porte seul les touches.
_LIBELLES_ETAPE: dict[Etape, dict[str, str]] = {
    Etape.DECISION: {"space": N_("Keep / discard")},
    Etape.PISTES:   {"f9": N_("Present a file"), "d": N_("Remove the last one")},
    Etape.LANCER:   {"enter": N_("Run the recommended one")},
    Etape.TERMINE:  {"enter": N_("Return to the list")},
}


def _actions_etape(ecran, etape: Etape) -> list[tuple[str, str]]:
    propres = _LIBELLES_ETAPE.get(etape, {})
    # `P` seulement sur une source sans SAR déclaré (IE-173).
    dec = getattr(ecran, "_dec", None)
    sans_sar = dec is None or dec.info.sar_estimation is None
    return [(k, propres.get(k, lib))
            for k, lib in actions_ecran(ecran, _TOUCHES_ETAPE[etape])
            if not (k == "p" and sans_sar)]


# Genres de lignes de la table de l'étape 2
_L_AUDIO, _L_SUB, _L_EXT = "a", "s", "e"


class WizardScreen(TableNavMixin, Screen):
    """Assistant pas à pas sur un seul fichier."""

    CSS = """
    #wiz-titre {
        background: $primary-darken-2;
        color: $text;
        padding: 0 1;
        height: 1;
    }
    #wiz-corps { height: auto; padding: 1 2; }
    #wiz-jauge-ligne {
        height: 1;
        layout: horizontal;
        padding: 0 2;
        display: none;
    }
    #wiz-jauge-ligne.active { display: block; }
    #wiz-jauge-label { width: 34; color: $warning; }
    #wiz-jauge { width: 1fr; }
    #wiz-table { height: 1fr; margin: 0 2; }
    #wiz-hint  { color: $text-muted; padding: 0 2; height: auto; }
    """

    # `priority` partout : un DataTable étouffe les touches avant que le
    # système de bindings soit consulté — voir l'avertissement en tête de
    # tui/mixins.py. Sans cela, ↵ ne fait rien sur les étapes à table.
    BINDINGS = [
        Binding("enter",     "suivant",  N_("Continue"), show=True,  priority=True),
        Binding("space",     "basculer", N_("Keep"),  show=True,  priority=True),
        Binding("f6",        "codec",    N_("Codec"),   show=True,  priority=True),
        Binding("f7",        "debit",    N_("Bitrate"),   show=True,  priority=True),
        Binding("p",         "proportion", N_("Aspect ratio"), show=True, priority=True),
        Binding("f9",        "donneur",  N_("Add"), show=True,  priority=True),
        # `R` : l'écran de recalage, seul endroit où une mesure se vérifie et
        # se corrige (IE-142).
        Binding("r",         "recaler",  N_("Sync"),   show=True,  priority=True),
        Binding("d",         "retirer",  N_("Remove"), show=True,  priority=True),
        # F2/F3 comme sur le recalage : `M` y veut dire Mesurer (UX-12).
        Binding("f2",        "encoder",  N_("Encode"), show=True,  priority=True),
        Binding("f3",        "muxer",    N_("Mux"),   show=True,  priority=True),
        Binding("backspace", "retour",   N_("Back"),  show=True,  priority=True),
        Binding("escape",    "retour",   N_("Back"),  show=False, priority=True),
        Binding("ctrl+home", "accueil",  N_("Home"), show=True,  priority=True),
    ]

    def __init__(self, decision: FileDecision) -> None:
        super().__init__()
        self._dec    = decision
        self._i      = 0
        self._lignes: list[tuple[str, int]] = []
        self._mesure = False
        # Dernier résultat de chaque piste mesurée, repris par le recalage
        self._resultats: list[tuple] = []
        self._bilan  = ""            # ce que l'étape 5 annonce
        self._produit: Optional[Path] = None   # le fichier qu'un mux a écrit

    @property
    def _etape(self) -> Etape:
        return _ORDRE[self._i]

    # ── Composition ───────────────────────────────────────────────────────────

    def compose(self) -> ComposeResult:
        yield Entete()
        yield Static("", id="wiz-titre", markup=False)
        yield Static("", id="wiz-corps", markup=False)
        yield DataTable(id="wiz-table", cursor_type="row", show_header=True)
        with Static(id="wiz-jauge-ligne"):
            yield Label(_("Measuring the offset"), id="wiz-jauge-label")
            yield ProgressBar(total=100, show_eta=False, id="wiz-jauge")
        yield Static("", id="wiz-hint", markup=False)
        # Même accent que la barre de l'accueil en mode assistant : on sait
        # d'un coup d'œil dans quel parcours on se trouve.
        yield KeyFooter(actions=_actions_etape(self, self._etape),
                        classes="assistant",
                        nav=footer_line2(back=True, accueil=True))

    def on_mount(self) -> None:
        self._afficher()

    # ── Rendu ─────────────────────────────────────────────────────────────────

    def _jauge(self, visible: bool, libelle: str = "") -> None:
        """Une mesure dure des minutes : un écran figé passe pour un blocage."""
        try:
            self.query_one("#wiz-jauge-ligne").set_class(visible, "active")
            if visible:
                self.query_one("#wiz-jauge-label", Label).update(
                    libelle or _("Measuring the offset"))
        except Exception:
            pass

    def _avancement(self, fraction: float, libelle: str) -> None:
        try:
            self.query_one("#wiz-jauge", ProgressBar).progress = fraction * 100
            self.query_one("#wiz-jauge-label", Label).update(libelle)
        except Exception:
            pass

    def _fil(self) -> Text:
        """« ✓ Fichier ─ ● Décision ─ ○ Pistes externes ─ … » : faites,
        en cours, à venir."""
        fil = Text()
        for n, etape in enumerate(_ORDRE):
            if n:
                fil.append(" ─ ", style="dim")
            if n < self._i:
                fil.append("✓ " + _(_TITRES[etape]), style="dim")
            elif n == self._i:
                fil.append("● " + _(_TITRES[etape]), style="bold")
            else:
                fil.append("○ " + _(_TITRES[etape]), style="dim")
        return fil

    def _afficher(self) -> None:
        # L'assistant annonce le nom de sortie à trois étapes, numérotation
        # comprise (`sortie_prevue`), sans le figer : la décision peut encore
        # changer de conteneur — une greffe ASS impose le Matroska — et un nom
        # figé `.mp4` faisait refuser ffmpeg (CR-84). La file le fige au
        # lancement.
        titre = self.query_one("#wiz-titre", Static)
        corps = self.query_one("#wiz-corps", Static)
        table = self.query_one(DataTable)
        hint  = self.query_one("#wiz-hint", Static)

        # Le fichier traité est rappelé à chaque étape : sans lui, les quatre
        # écrans suivants parlent d'un travail dont on a perdu le sujet. Le
        # chemin n'apporte rien — c'est le nom qui identifie.
        # Le fil d'avancement remplace « étape 2 sur 5 » : on voit d'où l'on
        # vient et ce qui reste (revue du 2026-11-08).
        entete = Text(" " + _("Guided mode") + "   ·   ")
        entete.append_text(self._fil())
        entete.append("   ·   ")
        place  = max(24, (self.size.width or 120) - entete.cell_len - 2)
        entete.append(tronquer_milieu(self._dec.info.path.name, place))
        titre.update(entete)
        table.display = False
        table.clear(columns=True)
        self._lignes = []

        rendu = {
            Etape.FICHIER:  self._etape_fichier,
            Etape.DECISION: self._etape_decision,
            Etape.PISTES:   self._etape_pistes,
            Etape.LANCER:   self._etape_lancer,
            Etape.TERMINE:  self._etape_termine,
        }[self._etape]
        texte, aide, avec_table = rendu()
        corps.update(texte)
        hint.update(aide)
        table.display = avec_table
        if avec_table:
            table.focus()
        try:
            self.query_one(KeyFooter).update_line(
                1, _actions_etape(self, self._etape))
        except Exception:
            pass                      # pas encore monté : compose a déjà servi

    # ── Étape 1 — le fichier ──────────────────────────────────────────────────

    def _etape_fichier(self):
        d = self._dec
        t = Text()
        t.append(_("File to process") + "\n\n", style="bold")
        t.append(f"  {d.info.path.name}\n\n")
        t.append(f"  {d.info.width}x{d.info.height} · {nom_codec(d.info.codec)} · "
                 f"{d.info.kbps}k · {fmt_duration(d.info.duration)}\n")
        n_audio, n_st = len(d.info.audio_tracks), len(d.info.subtitle_tracks)
        t.append("  " + ngettext("{count} audio track", "{count} audio tracks",
                                 n_audio).format(count=n_audio)
                 + " · " + ngettext("{count} subtitle", "{count} subtitles",
                                    n_st).format(count=n_st) + "\n\n")
        t.append(f"  {_('Active profile')}   {d.profile.nom}\n", style="bold")
        return t, "", False

    # ── Étape 2 — codec, débit, pistes ────────────────────────────────────────

    def _etape_decision(self):
        d, v = self._dec, self._dec.video
        t = Text()
        t.append(_("What will be produced") + "\n\n", style="bold")
        # Libellés alignés sur le plus long, dans la langue affichée (L-83).
        sortie, video = _("Output"), _("Video")
        large = max(cell_len(sortie), cell_len(video)) + 3
        t.append(f"  {sortie}{' ' * (large - cell_len(sortie))}{sortie_prevue(d).name}\n",
                 style="bold")
        t.append(f"  {video}{' ' * (large - cell_len(video))}{v.label()}")
        if v.target_bitrate:
            t.append(" · " + _("{bitrate}k targeted").format(
                bitrate=v.target_bitrate // 1000))
        t.append(f"\n  {' ' * large}{v.reason}\n")
        if d.info.sar_estimation is not None:
            from .sar import libelle_estimation
            nom = next((h for h, s in sar_mod.choix(d.info) if s == d.info.sar_impose),
                       d.info.sar_impose)
            if nom == "1:1":
                nom = _("square pixels")
            if d.info.sar_confirme:
                t.append(f"  {' ' * large}" + _("Aspect ratio: {name}, chosen")
                         .format(name=nom) + "\n", style="green")
            else:
                t.append(f"  {' ' * large}" + "⚠ " + _("Aspect ratio not declared: {estimate} "
                         "— {key} to choose").format(estimate=libelle_estimation(d.info),
                                                    key=touche("p")) + "\n",
                         style="bold dark_orange")
        if d.telecine_inverse:
            cadence = (_("frame rate brought back to 23.976 fps")
                       if d.info.entrelacement.decime else _("frame rate kept"))
            t.append(f"  {' ' * large}"
                     + _("Telecined film: fields matched back into whole "
                         "frames (inverse telecine), {rate}.").format(rate=cadence)
                     + "\n")
        elif d.desentrelace:
            t.append(f"  {' ' * large}"
                     + _("Interlaced source: deinterlaced (bwdif), frame rate "
                         "kept.") + "\n")
        self._remplir_decision()
        return t, "", True

    def _remplir_decision(self) -> None:
        table = self.query_one(DataTable)
        table.add_column("", width=3)
        colonne_fixe(table, _("Track"),    14)
        colonne_fixe(table, _("Codec"),    12)
        colonne_fixe(table, _("Language"),   8)
        colonne_fixe(table, _("Name"),      30)
        table.add_column(_("Decision"), width=None)

        d = self._dec
        for ad in d.audio:
            self._ligne(_L_AUDIO, ad.track.index,
                        ad.action != AudioAction.EXCLUDE,
                        f"0:a:{ad.track.index}", ad.track.codec,
                        ad.track.language, ad.track.title,
                        ad.display() or libelle_ecartee())
        gardes = {st.index for st in d.subtitles_finales}
        ocr = {st.index for st in d.sous_titres_ocr}
        ass = {st.index for st in d.sous_titres_ass}
        for st in d.info.subtitle_tracks:
            self._ligne(_L_SUB, st.index, st.index in gardes,
                        f"0:s:{st.index}", st.codec, st.language, st.title,
                        libelle_ocr() if st.index in ocr
                        else libelle_srt(d) if st.index in ass
                        else libelle_copie() if st.index in gardes
                        else libelle_ecartee())
        for n, ext in enumerate(d.external_tracks):
            kind = libelle_type_piste(ext.kind)
            # TRANSLATORS: {kind} is "audio" or "subtitle".
            self._ligne(_L_EXT, n, True, _("added {kind}").format(kind=kind), ext.codec,
                        ext.language, ext.track_name or ext.source_path.name,
                        ext.sync_label())

    def _ligne(self, genre, idx, garde, piste, codec, langue, nom, decision):
        table = self.query_one(DataTable)
        style = "" if garde else "dim"
        table.add_row(
            Text("✓" if garde else " ", style="bold green" if garde else "dim"),
            cellule(piste,        style=style),
            cellule(nom_codec(codec), style=style),
            cellule(langue_affichee(langue), style=style),
            cellule(nom or "—",   style=style, largeur=30),
            cellule(decision,     style="green" if garde else "dim"),
        )
        self._lignes.append((genre, idx))

    # ── Étape 3 — les pistes externes ─────────────────────────────────────────

    def _etape_pistes(self):
        d = self._dec
        t = Text()
        t.append(_("Tracks from another file") + "\n\n", style="bold")
        if self._mesure:
            t.append("  ⏳ " + _("Measuring the offset…") + "\n", style="yellow")
        elif not d.external_tracks:
            t.append("  " + _("None so far.") + "\n\n", style="dim")
            t.append("  " + _("A dubbed track, subtitles: present the file that "
                              "carries them. Guided mode never looks for one on "
                              "its own — a wrong match is only heard afterwards.")
                     + "\n", style="dim")
        else:
            for ext in d.external_tracks:
                kind = libelle_type_piste(ext.kind)
                t.append(f"  {kind:11} {langue_affichee(ext.language):4} "
                         f"{ext.track_name or ext.source_path.name}\n")
                t.append(f"              {ext.sync_label()}   "
                         f"{self._origine(ext)}\n", style="dim")
        return t, "", False

    @staticmethod
    def _origine(ext) -> str:
        return {
            SyncOrigin.NONE:     _("not measured"),
            SyncOrigin.MEASURED: _("measured"),
            SyncOrigin.MANUAL:   _("set by hand"),
            SyncOrigin.COPIED:   _("taken from the audio track"),
        }.get(ext.sync_origin, "")

    # ── Étape 4 — lancer ──────────────────────────────────────────────────────

    def _muxable(self) -> bool:
        """Un mux suffit quand rien n'est à réencoder mais qu'il y a à greffer.

        Pas sur un retrait du Dolby Vision : le mux recopie la vidéo telle
        quelle, RPU compris, et rendait un MKV Dolby Vision — la forme qui
        plante l'appli Jellyfin du G3 (CR-85). Le retrait greffe lui-même.
        """
        return (self._dec.video.action == VideoAction.SKIP
                and bool(self._dec.external_tracks))

    def _a_encoder(self) -> FileDecision:
        """Ce que F2 confie à la file.

        Un SKIP est forcé, comme une ligne cochée au navigateur : la file
        l'aurait marqué « ignoré » sans rien produire. Le retrait du DV, lui,
        est déjà un traitement, et part tel quel. Le nom de sortie change avec
        la décision : il sera reposé.
        """
        d = self._dec
        if d.video.action != VideoAction.SKIP:
            return d
        return dc_replace(force_skip_to_encode(d), output_override=None)

    def _etape_lancer(self):
        d = self._dec if self._muxable() else self._a_encoder()
        t = Text()
        t.append(_("Ready") + "\n\n", style="bold")
        t.append(f"  {_('Output')}   {sortie_prevue(d).name}\n\n", style="bold")
        # Une mesure refusée laisse la piste à 0 ms : l'étape 3 l'a dit une
        # fois, en passant ; le lancement le redit (F9).
        n = len(pistes_non_recalees(self._dec.external_tracks))
        if n:
            t.append("  ⚠ " + ngettext(
                "{count} added track not resynced: it would go out with a zero "
                "offset — {key} to go back to it.",
                "{count} added tracks not resynced: they would go out with a "
                "zero offset — {key} to go back to them.", n).format(
                    count=n, key=touche("backspace")) + "\n\n",
                style="bold dark_orange")
        if self._muxable():
            t.append("  " + _("Recommended: mux. Nothing needs re-encoding, the "
                              "tracks are added by mkvmerge and the picture "
                              "copied as it is — a few minutes instead of a few "
                              "hours.") + "\n")
        elif self._dec.video.action == VideoAction.REMUX:
            t.append("  " + _("Recommended: remux. The picture is copied as it "
                              "is; only the tracks the playback chain cannot "
                              "read are converted.") + "\n")
        elif self._dec.video.action == VideoAction.SKIP and self._dec.video.target_bitrate:
            # Le débit choisi par F7 à l'étape 2 (CR-133).
            t.append("  " + _("Nothing needs re-encoding by default. {key} forces "
                              "the encode: {video}, at {bitrate} kbps.").format(
                         key=touche("f2"), video=d.video.label(),
                         bitrate=d.video.target_bitrate // 1000) + "\n")
        elif self._dec.video.action == VideoAction.SKIP:
            t.append("  " + _("Nothing needs re-encoding by default. {key} forces "
                              "the encode: {video}, at the source bitrate.").format(
                         key=touche("f2"), video=d.video.label()) + "\n")
        else:
            t.append("  " + _("Recommended: encode. {video}.").format(
                video=d.video.label()) + "\n")
            if not d.external_tracks:
                t.append("  " + _("With no track to add, the mux would have "
                                  "nothing to do.") + "\n", style="dim")
        t.append("\n  ")
        t.append(texte_style(_("Both remain available: {mux_key} mux, "
                               "{encode_key} encode."),
                             mux_key=(touche("f3"), "bold"),
                             encode_key=(touche("f2"), "bold")))
        t.append("\n")
        return t, "", False

    # ── Étape 5 — terminé ─────────────────────────────────────────────────────

    def _etape_termine(self):
        t = Text()
        t.append((self._bilan or _("Operation complete.")) + "\n", style="bold")
        t.append(f"\n  {(self._produit or sortie_prevue(self._dec)).name}\n")
        return t, "", False

    # ── Navigation ────────────────────────────────────────────────────────────

    def action_suivant(self) -> None:
        if self._mesure:
            return
        if self._etape == Etape.LANCER:
            self._lancer(mux=self._muxable())
            return
        if self._etape == Etape.TERMINE:
            retour_accueil(self.app)
            return
        self._i = min(self._i + 1, len(_ORDRE) - 1)
        self._afficher()

    def action_retour(self) -> None:
        if self._mesure:
            return                       # une mesure court : on ne quitte pas
        if self._i == 0:
            self.dismiss(None)
            return
        self._i -= 1
        self._afficher()

    def action_accueil(self) -> None:
        if not self._mesure:
            retour_accueil(self.app)

    # ── Étape 2 : modifier la décision ────────────────────────────────────────

    def _ligne_courante(self) -> Optional[tuple[str, int]]:
        if self._etape != Etape.DECISION:
            return None
        r = self.query_one(DataTable).cursor_row
        return self._lignes[r] if 0 <= r < len(self._lignes) else None

    def action_basculer(self) -> None:
        courant = self._ligne_courante()
        if courant is None:
            return
        genre, idx = courant
        d = self._dec
        if genre == _L_AUDIO:
            # La piste d'origine reste, comme à l'écran des pistes : sans
            # elle, on pouvait tout écarter et sortir un fichier muet (CR-138).
            if any(a.locked and a.track.index == idx for a in d.audio):
                self.app.bell()
                self.notify(_("The original audio track is always kept."),
                            severity="warning", timeout=3)
                return
            gardes = [a.track.index for a in d.audio
                      if a.action != AudioAction.EXCLUDE]
            gardes = ([g for g in gardes if g != idx] if idx in gardes
                      else sorted(gardes + [idx]))
            d.audio = decide_audio(d.info, d.profile, gardes)
        elif genre == _L_SUB:
            gardes = [st.index for st in d.subtitles_finales]
            d.subtitle_indices = ([g for g in gardes if g != idx]
                                  if idx in gardes else sorted(gardes + [idx]))
        else:
            return                       # une greffe se retire avec D, étape 3
        ajuster_remux(d)                 # les pistes gardées décident du remux
        self._afficher()

    def action_codec(self) -> None:
        if self._etape != Etape.DECISION:
            return
        v = self._dec.video

        def _appliquer(choix: Optional[int]) -> None:
            if choix is None:
                return
            self._dec.video = dc_replace(
                choisir_codec(self._dec, ACTION_CYCLE[choix]),
                reason=_("Chosen in guided mode"))
            avertir_h264_sdr(self, self._dec.info, ACTION_CYCLE[choix])
            # Le suffixe vient de changer : le nom de sortie déjà résolu ne
            # vaut plus. Il sera reposé à l'affichage.
            self._dec.output_override = None
            self._afficher()

        self.app.push_screen(
            ValuePickerScreen(
                _("Codec"),
                codec_picker_opts(getattr(self.app, "platform", None)),
                cycle_index(v.action)),
            _appliquer)

    def action_debit(self) -> None:
        if self._etape != Etape.DECISION:
            return
        v = self._dec.video
        titre, opts, courant, echelle = bitrate_picker_config(v.action,
                                                              v.target_bitrate)

        def _appliquer(choix: Optional[int]) -> None:
            if choix is None:
                return
            self._dec.video = dc_replace(
                v, target_bitrate=echelle[choix] * 1000,
                reason=_("Bitrate chosen in guided mode"))
            self._afficher()

        self.app.push_screen(ValuePickerScreen(titre, opts, courant), _appliquer)

    def action_proportion(self) -> None:
        """La proportion d'une source sans SAR déclaré (IE-173)."""
        if self._etape != Etape.DECISION or self._dec.info.sar_estimation is None:
            return
        from .sar import SarScreen

        def _choisi(sar: Optional[str]) -> None:
            if sar is None:
                return
            choisir_sar(self._dec, sar)
            self._afficher()
        self.app.push_screen(SarScreen(self._dec.info), _choisi)

    # ── Étape 3 : greffer, puis mesurer aussitôt ──────────────────────────────

    def action_donneur(self) -> None:
        if self._etape != Etape.PISTES or self._mesure:
            return
        from .donor_picker import pick_external_tracks

        avant = len(self._dec.external_tracks)

        def _ajoutees() -> None:
            self._afficher()
            self._mesurer(avant)

        pick_external_tracks(self, self._dec, _ajoutees)

    def action_recaler(self) -> None:
        """Ouvre le recalage sur les pistes ajoutées, avec la dernière mesure.

        L'assistant ne sait qu'appliquer une mesure acceptée. Un refus, ou un
        résultat à vérifier, demande les outils de l'écran de recalage :
        candidat forcé, plages, point de repère, écoute, réglage à la main.
        """
        if self._etape != Etape.PISTES or self._mesure:
            return
        if not self._dec.external_tracks:
            self.query_one("#wiz-hint", Static).update(
                _("No track added yet — {key} to present a file.").format(
                    key=touche("f9")))
            return
        from .sync import SyncScreen

        def _retour(_pistes) -> None:
            # Un résultat ne reste à reprendre que si la piste en est encore
            # là : décalage changé à la main, candidat appliqué, piste retirée
            # — il ne décrit plus rien.
            pistes = self._dec.external_tracks
            self._resultats = [
                (t, r) for t, r in self._resultats
                if any(t is p for p in pistes)
                and t.sync_origin == (SyncOrigin.MEASURED if r.ok
                                      else SyncOrigin.NONE)]
            self._afficher()

        self.app.push_screen(
            SyncScreen(self._dec, assistant=True, mesures=self._resultats),
            _retour)

    def action_retirer(self) -> None:
        if self._etape != Etape.PISTES or self._mesure:
            return
        if self._dec.external_tracks:
            self._dec.external_tracks.pop()
            self._afficher()

    def _mesurer(self, depuis: int) -> None:
        """Mesure les pistes ajoutées, sans le demander.

        Une piste greffée sans recalage est une piste décalée : il n'y a rien à
        arbitrer. L'audio est mesurée, et son décalage reporté sur les
        sous-titres du même donneur — leur bon décalage *est* le sien.
        """
        nouvelles = list(range(depuis, len(self._dec.external_tracks)))
        if not nouvelles:
            return
        self._mesure = True
        self._afficher()
        self._jauge(True)
        self._travail_mesure(nouvelles)

    @work(thread=True, name="wizard-mesure")
    def _travail_mesure(self, indices: list[int]) -> None:
        pistes = self._dec.external_tracks
        cible  = self._dec.info.lecture
        duree  = self._dec.info.duration
        notes: list[str] = []
        resultats: list[tuple[object, SyncResult]] = []

        # L'audio d'abord : c'est elle qui sert de référence aux sous-titres.
        ordre = sorted(indices,
                       key=lambda i: pistes[i].kind != TrackKind.AUDIO)
        for rang, i in enumerate(ordre):
            t = pistes[i]
            if t.sync_origin != SyncOrigin.NONE:
                continue                 # déjà reprise d'une piste mesurée
            libelle = _("Measurement {current}/{total} — {language}").format(
                current=rang + 1, total=len(ordre),
                language=langue_affichee(t.language))

            def rapport(f: float, _l=libelle, _r=rang) -> None:
                # Chaque piste occupe sa part de la jauge : sinon elle
                # repartirait de zéro à chaque piste, ce qui se lit comme un
                # recommencement.
                self.app.call_from_thread(
                    self._avancement, (_r + f) / len(ordre), _l)

            try:
                res = measure_external_track(cible, t, progress=rapport,
                                             duration=duree)
            except Exception as e:                       # noqa: BLE001
                notes.append(_("{file}: cannot measure ({error})").format(
                    file=t.source_path.name, error=texte_erreur(e)))
                continue
            resultats.append((t, res))
            # Une mesure à vérifier le dit, et dit où : l'assistant ne montre
            # pas le compte rendu, le recalage si (IE-142).
            a_verifier = (" — " + _("{key} to check").format(key=touche("r"))
                          if not res.sure or res.warning else "")
            if res.ok:
                t.delay_ms    = res.delay_ms
                t.stretch     = res.stretch
                t.sync_origin = SyncOrigin.MEASURED
                n = len(propager_recalage(pistes, i))
                notes.append(f"{langue_affichee(t.language)} {res.delay_ms:+d} ms"
                             + (", " + ngettext("copied to {count} subtitle",
                                                "copied to {count} subtitles",
                                                n).format(count=n) if n else "")
                             # Une mesure acceptée peut porter une réserve —
                             # des durées trop écartées pour être le même
                             # montage. La taire ici la perdrait : l'assistant
                             # ne montre pas le compte rendu détaillé.
                             + (f" — ⚠ {res.warning}" if res.warning else "")
                             + a_verifier)
            else:
                notes.append(_("{language}: {reason} — offset left at 0, check "
                               "it before starting").format(
                    language=langue_affichee(t.language), reason=res.reason)
                    + a_verifier)
        self.app.call_from_thread(self._mesure_finie, notes, resultats)

    def _mesure_finie(self, notes: list[str],
                      resultats: list[tuple[object, SyncResult]] = ()) -> None:
        nouvelles = [t for t, _r in resultats]
        for piste, res in resultats:
            piste.mesure = res   # le recalage et la sortie y retrouvent le refus
        self._resultats = [(t, r) for t, r in self._resultats
                           if not any(t is n for n in nouvelles)] + list(resultats)
        self._mesure = False
        self._jauge(False)
        self._afficher()
        if notes:
            self.query_one("#wiz-hint", Static).update(" · ".join(notes))

    # ── Étape 4 : exécution ───────────────────────────────────────────────────

    def action_muxer(self) -> None:
        if self._etape == Etape.LANCER:
            self._lancer(mux=True)

    def action_encoder(self) -> None:
        if self._etape == Etape.LANCER:
            self._lancer(mux=False)

    def _lancer(self, *, mux: bool) -> None:
        if mux and not self._dec.external_tracks:
            self.query_one("#wiz-hint", Static).update(
                _("Nothing to mux: no external track to add. {key} to "
                  "encode.").format(key=touche("f2")))
            return

        if mux:
            from .mux_run import MuxScreen
            # Le fichier que l'écran du mux écrit. Après le mux, la décision
            # porte sur lui (adoption) : la relire chercherait la sortie de
            # son encodage à venir, et annonçait « aucun fichier » (CR-15).
            # Demandé à l'écran : il numérote un nom déjà pris (CR-113).
            ecran  = MuxScreen(self._dec)
            sortie = ecran._output

            def _apres(ok=None) -> None:
                if ok and sortie.exists():
                    self._produit = sortie
                    self._bilan = _("Done — the tracks have been added.")
                else:
                    self._bilan = _("The operation produced no file. Go back to "
                                    "the previous step.")
                self._i = _ORDRE.index(Etape.TERMINE)
                self._afficher()

            confirmer_greffes(self.app, [self._dec],
                              lambda: self.app.push_screen(ecran, _apres))
        else:
            # La file d'encodage prend le relais (IE-100) : l'assistant
            # rend la liste des fichiers, où l'on choisit le suivant.
            confier_a_la_file(self.app, [self._a_encoder()])

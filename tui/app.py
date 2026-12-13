"""
tui/app.py — Application Textual principale IRIS ENCODE.

Point d'entrée TUI. Maintient l'état global (profils, config, platform).
"""
from __future__ import annotations

import dataclasses
import logging
import os
from pathlib import Path

from textual.app import App
from textual.binding import Binding

import core.config as cfg_mod
import core.profiles as prof_mod
from core.i18n import _, N_, ngettext
from core.platform import GPU, PlatformProfile, detect as detect_platform
from core.veille import GardeVeille
from version import __version__


def _setup_logging() -> str | None:
    """Logge dans iris_encode.log à côté du dossier de l'app (warnings et +).

    Rend la cause d'un journal impossible à ouvrir (dossier protégé, disque
    plein), ou None : l'`OSError` sortait d'`IrisEncodeApp` en trace Python
    (CR-122). Sans journal, rien ne doit non plus aller sur la console, que
    l'interface occupe.
    """
    from tui.common import JOURNAL as log_path
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        # En UTF-8 : dans l'encodage local (cp1252), une ligne citant un nom
        # de fichier japonais ou cyrillique était perdue (CR-72).
        logging.basicConfig(
            filename=str(log_path),
            encoding="utf-8",
            level=logging.WARNING,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )
    except OSError as e:
        logging.getLogger().addHandler(logging.NullHandler())
        return str(e) or type(e).__name__
    return None


def lettre_minuscule(cle: str) -> str | None:
    """« W » ou « shift+w » → « w » ; None pour toute autre touche."""
    if len(cle) == 1 and cle.isalpha() and cle.isupper():
        return cle.lower()
    reste = cle.removeprefix("shift+")
    if reste != cle and len(reste) == 1 and reste.isalpha():
        return reste.lower()
    return None


class IrisEncodeApp(App):
    """Application principale IRIS ENCODE."""

    TITLE     = "IRIS ENCODE"
    SUB_TITLE = f"v{__version__}"
    # La palette de Textual (`Ctrl+P`, clic sur l'icône de l'en-tête) offrait
    # « Keys », « Theme », « Quit »… en anglais dans les deux langues, hors du
    # catalogue et du guide ; « Theme » changeait les couleurs (CR-139).
    ENABLE_COMMAND_PALETTE = False

    # CSS global — styles communs à tous les écrans (évite la duplication
    # des barres de statut dans chaque DEFAULT_CSS d'écran).
    CSS = """
    Screen { background: $surface; }
    /* Sans cette ligne, la règle ci-dessus s'applique aussi aux modales — elles
       héritent de Screen — et écrase la translucidité que Textual leur donne
       par défaut. L'écran d'origine disparaissait alors entièrement : il ne
       restait qu'une boîte au milieu du vide, au moment précis où l'on veut
       voir sur quoi le choix porte. */
    ModalScreen { background: $background 40%; }
    Header { background: $primary; }
    Footer { background: $primary-darken-2; }
    .status-bar {
        height: 1;
        background: $accent;
        color: $text;
        padding: 0 2;
    }
    """

    BINDINGS = [
        # La touche n'est pas dans la description : le pied de page la
        # compose (L-40).
        Binding("f10",    "request_quit", N_("Quit"),    show=True,  priority=True),
        Binding("ctrl+c", "request_quit", N_("Quit"),    show=False, priority=True),
        # `H` sans `priority` : une liaison prioritaire au niveau de
        # l'application passe **avant** le widget focalisé, et taper « h » dans
        # un nom de profil ouvrirait le guide au lieu d'écrire la lettre.
        # Sans priorité, la touche descend d'abord au champ de saisie, qui la
        # consomme ; ailleurs elle remonte jusqu'ici. `action_aide` refuse en
        # plus d'agir quand une saisie a le focus — ceinture et bretelles, le
        # coût d'une erreur étant un texte corrompu sans message.
        Binding("h",      "aide",         N_("Help"),    show=False),
        # La file d'encodage tourne pendant qu'on navigue ; F12 passe de l'une
        # à l'autre (IE-100). F11 est prise par Windows Terminal (plein écran).
        Binding("f12",    "encodages",    N_("Encodes"), show=False, priority=True),
    ]

    # Deux modes Textual, chacun sa pile d'écrans : la navigation et le lot
    # d'encodage. Basculer de mode suspend l'écran sans le démonter — le worker
    # et ffmpeg continuent. La navigation a son nom : Textual ne permet pas de
    # revenir au mode `_default`, qu'il ne déclare pas.
    MODE_FICHIERS  = "fichiers"
    MODE_ENCODAGES = "encodages"

    def __init__(self, start_path: Path | None = None,
                 ouvrir_dossier: bool = False) -> None:
        super().__init__()
        # Vrai quand l'utilisateur a nommé un dossier (`launch.bat D:\Films`) :
        # l'accueil s'y ouvre au lieu de la liste des volumes (CR-73).
        self.ouvrir_dossier    = ouvrir_dossier
        self._journal_refuse = _setup_logging()
        self.start_path       = Path(os.path.abspath(start_path or Path.cwd()))   # pas resolve() : CR-68
        self.cfg               = cfg_mod.load()
        self.profiles          = prof_mod.load_all()
        # Un preset livré nouveau (IE-210) n'arrive qu'une fois : la liste de
        # ceux déjà proposés est gardée dans config.toml.
        proposes = self.cfg["app"]["presets_proposes"]
        self._presets_ajoutes, nouveaux = prof_mod.ajouter_presets_nouveaux(
            self.profiles, proposes)
        self._erreur_presets = None
        a_noter = False
        if nouveaux:
            self.cfg["app"]["presets_proposes"] = proposes + nouveaux
            a_noter = True
        # Anime fondu dans Series et Series 4K (IE-214) : une fois par
        # installation, notée dans config.toml.
        faites = self.cfg["app"]["migrations_profils"]
        self._fusion_anime, fusion_notee = prof_mod.fusionner_anime(
            self.profiles, faites)
        if fusion_notee:
            self.cfg["app"]["migrations_profils"] = faites + [prof_mod.FUSION_ANIME]
            a_noter = True
        if a_noter:
            self._erreur_presets = cfg_mod.enregistrer(self.cfg)
        # Le profil retenu au dernier lancement, ou le premier du fichier.
        # On écrit l'attribut privé : passer par la propriété réécrirait
        # config.toml à chaque démarrage pour y remettre la même valeur.
        self._active_profile_id = cfg_mod.get_active_profile(
            self.cfg, self.profiles
        )
        # Choix du lancement (IE-208) : niveau, agrandissement, suppression,
        # options du mode manuel. Pour la session seulement, jamais écrits —
        # le niveau repart à `standard` à chaque lancement (décision de
        # l'utilisateur, 2026-11-29).
        self.reglages = prof_mod.ReglagesSession()
        self.platform:         PlatformProfile = detect_platform()
        # Les lots passés par l'écran d'encodage, que l'accueil n'a pas encore
        # pris en compte : il les relit à son retour au premier plan (UX-04).
        self.lots_encodes:     list[list] = []
        # Le lot d'encodage courant (un `RunScreen`), ou None. Il vit dans le
        # mode « encodages » jusqu'à ce que son bilan ait été vu.
        self._lot = None
        # La machine reste éveillée tant qu'un traitement tourne (`[energie]`).
        # `_fin_armee` : un lot fini a demandé l'action d'après lot, qui part
        # quand plus rien ne tourne.
        self.veille      = GardeVeille()
        self._fin_armee  = False
        self._decompte   = False
        # dovi_tool sert aux chemins Dolby Vision de la file, pas au scan : le
        # sous-profil et le HDR10 viennent de ffprobe (CR-33).
        from core import dovi, scanner
        bin_dir   = cfg_mod.get_bin_dir(self.cfg)
        dovi_path = dovi.get_path(bin_dir)
        # Précise le chemin ffmpeg utilisé pour le probing DV
        from core.preflight import get_tool_path
        # ffprobe est appelé à chaque scan : sans ce câblage, une installation
        # où le preflight a posé les binaires dans ./bin/ écarte tous les
        # fichiers comme illisibles.
        ffprobe_p = get_tool_path("ffprobe", bin_dir)
        if ffprobe_p:
            scanner.set_ffprobe_path(ffprobe_p)
        ffmpeg_p = get_tool_path("ffmpeg", bin_dir)
        if ffmpeg_p:
            from core import encoder as encoder_mod
            encoder_mod.set_ffmpeg_path(ffmpeg_p)
            # Quels encodeurs cette machine sait réellement ouvrir. La
            # détection par le modèle de carte ment : NVENC n'encode l'AV1
            # qu'à partir d'Ada, et une carte antérieure ne le dit qu'au
            # moment d'échouer. ~0,7 s, en parallèle.
            from dataclasses import replace as _dc
            from core.platform import (alerte_pilote_nvenc, avec_amf, avec_qsv,
                                       encodeurs_a_sonder, sonder_encodeurs)
            # Windows sans NVIDIA : AMD AMF, sinon Intel Quick Sync, s'il s'ouvre.
            self.platform = avec_qsv(avec_amf(self.platform, ffmpeg_p), ffmpeg_p)
            refus: dict[str, str] = {}
            ok = sonder_encodeurs(encodeurs_a_sonder(self.platform), ffmpeg_p,
                                  refus)
            # Un ffmpeg plus récent que le pilote perd tout NVENC sans le dire
            # ailleurs que dans sa sortie d'erreur : on la lit ici.
            alerte = next(filter(None, (alerte_pilote_nvenc(err)
                                        for err in refus.values())), None)
            self.platform = _dc(self.platform, encodeurs_ok=ok,
                                alerte_nvenc=alerte)
            from core import sync as sync_mod
            sync_mod.set_ffmpeg_path(ffmpeg_p)
        # L'outil DVD (IE-121) : un ffmpeg avec `dvdvideo`, à part de celui
        # qui encode — `bin\dvd\`, ou le principal s'il sait lire un DVD.
        from core import dvd
        dvd.set_outils(*dvd.chercher_outils(bin_dir, ffmpeg_p, ffprobe_p))
        # La conversion d'un Dolby Vision profil 5 : un ffmpeg à `libplacebo`,
        # `bin\dv\` ou le principal s'il l'a.
        from core import dovi as dovi_mod
        dovi_mod.set_ffmpeg_dv(dovi_mod.chercher_ffmpeg_dv(bin_dir, ffmpeg_p))
        # Son pilote : un outil qui refuse un encodeur que le principal ouvre
        # échouerait au milieu d'un lot. ~0,3 s, seulement s'il est distinct.
        dovi_mod.set_refus_pilote(dovi_mod.verifier_encodeurs_dv(
            dovi_mod.ffmpeg_dv(), ffmpeg_p,
            getattr(self.platform, "encodeurs_ok", frozenset())))
        # La super-résolution : le shader de `bin\shaders\`. Vulkan n'est
        # essayé qu'au premier fichier à agrandir (`super_resolution.refus`).
        from core import super_resolution
        super_resolution.set_shader(super_resolution.chercher_shader(bin_dir))
        # L'OCR des sous-titres image (IE-176) : seconv complet dans bin\seconv\.
        from core import ocr
        ocr.set_seconv(ocr.chercher_seconv(bin_dir))
        # Câble mkvmerge pour la greffe de pistes externes (optionnel)
        from core import muxer
        mkvmerge_p = get_tool_path("mkvmerge", bin_dir)
        self.mkvmerge_available = mkvmerge_p is not None
        if mkvmerge_p:
            muxer.set_mkvmerge_path(mkvmerge_p)
        # Retrait du RPU Dolby Vision sans réencodage : il faut les deux outils.
        from core import decision as decision_mod
        self.dovi_path   = dovi_path
        self.ffmpeg_path = ffmpeg_p or "ffmpeg"
        decision_mod.set_strip_dv_available(
            dovi_path is not None and mkvmerge_p is not None)
        # Une sortie SDR en HEVC garde son `10bits` quand NVENC l'encode en
        # main10 (IE-201) : la décision le sait par le sondage fait plus haut.
        from core.encoder import hevc_sdr_en_10_bits
        decision_mod.set_hevc_sdr_10_bits(hevc_sdr_en_10_bits(self.platform))
        # L'assistant est le mode d'entrée : un fichier, une suite d'étapes.
        # Le parcours libre reste à une touche (W), et le choix tient pour
        # la session — on ne le repose pas à chaque fichier.
        self.wizard_mode = True
        # Câble mpv pour le contrôle du recalage à l'œil (optionnel)
        from core import preview as preview_mod
        preview_mod.set_mpv_path(get_tool_path("mpv", bin_dir))

    # ── Touches : majuscule ou minuscule ──────────────────────────────────────

    async def _check_bindings(self, key: str, priority: bool = False) -> bool:
        """Une lettre tapée en majuscule (Verr. Maj., Maj) agit comme en
        minuscule : Textual nomme la touche « W », et une liaison sur « w »
        ne la voyait pas.

        La minuscule n'est essayée que si rien ne répond à la majuscule. Une
        saisie focalisée garde la lettre telle que tapée : Textual retire de
        la chaîne des liaisons les touches qu'elle consomme
        (`check_consume_key`), prioritaires comprises.
        """
        if await super()._check_bindings(key, priority):
            return True
        bas = lettre_minuscule(key)
        return bas is not None and await super()._check_bindings(bas, priority)

    # ── Profil actif ──────────────────────────────────────────────────────────
    #
    # Trois écrans le changent : le sélecteur (`F4`), l'activation depuis la
    # liste des profils, et l'enregistrement d'un profil. Une propriété tient
    # la persistance en un seul endroit — sinon chacun devrait penser à écrire
    # config.toml, et celui qu'on oublie est celui qui perd le réglage.

    @property
    def active_profile_id(self) -> str:
        return self._active_profile_id

    # Le profil que lit tout écran qui décide : le preset, au niveau et avec
    # les choix de la session (IE-208). Le preset brut ne sert qu'à l'éditer.

    def profil_effectif_de(self, profile_id: str) -> "prof_mod.Profile":
        # Les surcharges sont celles du preset actif : un autre ne les reçoit
        # pas (revue IE-208, I2).
        reglages = (self.reglages if profile_id == self._active_profile_id
                    else dataclasses.replace(self.reglages, surcharges={}))
        return prof_mod.profil_effectif(self.profiles[profile_id], reglages)

    def profil_actif(self) -> "prof_mod.Profile":
        return self.profil_effectif_de(self._active_profile_id)

    def profils_effectifs(self) -> dict[str, "prof_mod.Profile"]:
        return {pid: self.profil_effectif_de(pid) for pid in self.profiles}

    @active_profile_id.setter
    def active_profile_id(self, profile_id: str) -> None:
        if profile_id == self._active_profile_id:
            return                      # rien à écrire
        self._active_profile_id = profile_id
        # Des options réglées pour un preset n'ont pas de sens sur un autre :
        # les garder en silence tromperait (IE-208). Niveau, agrandissement
        # et suppression, eux, valent pour la session.
        self.reglages.surcharges = {}
        from tui.common import signaler_config
        signaler_config(self, cfg_mod.set_active_profile(self.cfg, profile_id))

    def on_mount(self) -> None:
        from tui.screens.browser import BrowserScreen
        self.add_mode(self.MODE_FICHIERS,
                      lambda: BrowserScreen(self.start_path,
                                            start_virtual=not self.ouvrir_dossier))
        self.switch_mode(self.MODE_FICHIERS)
        # Les clés d'API manquantes, une fois l'accueil affiché. Pas en test :
        # une application sans terminal n'a personne pour répondre.
        if not self.is_headless:
            self.call_after_refresh(self.demander_cles)
        if self.platform.alerte_nvenc:
            self.notify(self.platform.alerte_nvenc, title=_("Graphics card"),
                        severity="warning", timeout=30)
        from core import dovi
        if dovi.refus_pilote():
            self.notify(dovi.refus_pilote(), title=_("Graphics card"),
                        severity="warning", timeout=30)
        if self.platform.gpu == GPU.AMD:
            self.notify(_("AMD graphics card (AMF): experimental support, not "
                          "yet verified on AMD hardware. Check the first "
                          "encodes, HDR ones especially."),
                        title=_("Graphics card"), severity="warning", timeout=30)
        # Dit dans la console avant l'interface, qui la recouvre : à redire ici.
        self.alerter_fichiers_illisibles()
        # Cinq secondes : la veille sur inactivité se compte en minutes, et un
        # traitement qui finit relâche la machine presque aussitôt.
        self.set_interval(5, self.surveiller_veille, name="veille")

    def alerter_fichiers_illisibles(self) -> None:
        """config.toml ou profiles.toml illisible au lancement : la session
        tourne sur les défauts et ne réécrit pas le fichier (CR-43, CR-45).
        Aussi : des valeurs écartées (CR-120, CR-121), profiles.toml ou le
        journal impossibles à créer (CR-122)."""
        from core import profiles as prof_mod
        for nom, erreur in (("config.toml", cfg_mod.illisible()),
                            ("profiles.toml", prof_mod.illisible())):
            if erreur:
                self.notify(_("{file} unreadable ({error}): this session runs on "
                              "the defaults and will not rewrite it. Fix it by "
                              "hand, then restart.").format(file=nom, error=erreur),
                            severity="warning", timeout=30)
        for nom, cles in (("config.toml", cfg_mod.corrigees()),
                          ("profiles.toml", prof_mod.corrigees())):
            if cles:
                liste = ", ".join(cles[:6]) + (", …" if len(cles) > 6 else "")
                self.notify(ngettext(
                    "{file}: invalid value ignored, the default applies — "
                    "{keys}. Fix it by hand: the next save will write the "
                    "default.",
                    "{file}: invalid values ignored, the defaults apply — "
                    "{keys}. Fix them by hand: the next save will write the "
                    "defaults.", len(cles)).format(file=nom, keys=liste),
                    severity="warning", timeout=30)
        if prof_mod.migration():
            # IE-208 : passage aux presets, anciens profils retirés (décision
            # de l'utilisateur) — dit une fois, avec où les retrouver.
            copie, retires = prof_mod.migration()
            self.notify(_("Profiles replaced by the built-in presets (Series, "
                          "Series 4K, Movie 1080p, Movie 4K, Video Basic). "
                          "Removed: {removed}. Your previous file is kept as "
                          "{copy}.").format(removed=", ".join(retires) or "—",
                                            copy=copie),
                        severity="information", timeout=60)
        if self._presets_ajoutes:
            noms = ", ".join(self.profiles[pid].nom for pid in self._presets_ajoutes)
            self.notify(_("New built-in preset added to your profiles: {names}. "
                          "Delete it if you do not want it: it will not come "
                          "back.").format(names=noms),
                        severity="information", timeout=30)
        if self._fusion_anime:
            # IE-214 : Anime retiré, Series et Series 4K enrichis — dit une
            # fois, avec où retrouver le fichier d'avant.
            self.notify(_("Anime preset merged into Series and Series 4K: they "
                          "now keep Japanese audio, and the ASS after its SRT. "
                          "Your previous file is kept as {copy}.").format(
                              copy=self._fusion_anime),
                        severity="information", timeout=60)
        from tui.common import signaler_config
        signaler_config(self, self._erreur_presets)
        if prof_mod.non_cree():
            self.notify(_("profiles.toml could not be created ({error}): this "
                          "session runs on the built-in profiles, and changes "
                          "to them will not be kept.").format(
                              error=prof_mod.non_cree()),
                        severity="warning", timeout=30)
        if self._journal_refuse:
            self.notify(_("Log file unavailable ({error}): nothing will be "
                          "logged this session.").format(
                              error=self._journal_refuse),
                        severity="warning", timeout=30)

    def on_unmount(self) -> None:
        self.veille.relacher()

    # ── File d'encodage (IE-100) ──────────────────────────────────────────────

    @property
    def lot(self):
        """Le lot d'encodage courant, terminé ou non, ou None."""
        return self._lot

    def sources_en_file(self) -> set[Path]:
        """Les sources en attente ou en cours d'encodage."""
        return self._lot.sources_en_file() if self._lot is not None else set()

    def encoder(self, decisions: list, apres=None) -> None:
        """Confie des décisions à la file d'encodage — seule porte d'entrée.

        Chaque décision est **copiée** : les réglages sont figés au moment de
        l'ajout, un changement de profil ou de piste ensuite ne la touche pas.
        Une source déjà en file est refusée. S'il n'y a pas de lot en cours,
        un nouveau démarre et s'affiche ; sinon les fichiers s'ajoutent à la
        suite et la navigation reste où elle est.

        Une source dans un dossier en lecture seule — un ISO monté — fait
        d'abord choisir un dossier de sortie (IE-118), commun à toutes celles
        du lot qui sont dans ce cas. Y renoncer, c'est ne rien mettre en file.

        `apres()` est appelé une fois la mise en file faite — jamais si l'on
        renonce au dossier de sortie (CR-76).
        """
        from core.decision import sorties_bloquees

        bloquees = sorties_bloquees(decisions)
        if bloquees:
            from tui.screens.output_dir import OutputDirScreen

            def _choisi(dossier) -> None:
                if dossier is None:
                    return
                for dec in bloquees:
                    dec.output_dir = dossier
                self._mettre_en_file(decisions)
                if apres is not None:
                    apres()

            note = ngettext(
                "The folder of {count} source is read-only (mounted disc image?): "
                "its output cannot be written next to it.",
                "The folders of {count} sources are read-only (mounted disc "
                "image?): their outputs cannot be written next to them.",
                len(bloquees)).format(count=len(bloquees))
            self.push_screen(OutputDirScreen(cfg_mod.get_output_dir(self.cfg), note),
                             _choisi)
            return
        self._mettre_en_file(decisions)
        if apres is not None:
            apres()

    def _mettre_en_file(self, decisions: list) -> None:
        from copy import deepcopy
        from tui.common import touche

        vues      = self.sources_en_file()
        refusees  = []
        nouvelles = []
        for dec in decisions:
            if dec.info.path in vues:
                refusees.append(dec.info.path.name)
                continue
            vues.add(dec.info.path)
            nouvelles.append(deepcopy(dec))
        if refusees:
            self.notify(_("Already in the queue: {files}").format(
                            files=", ".join(refusees)),
                        severity="warning", timeout=5)
        if not nouvelles:
            return
        if self._lot is not None and self._lot.ajouter(nouvelles):
            self.notify(ngettext(
                "{count} file added to the queue — {key} to follow it.",
                "{count} files added to the queue — {key} to follow it.",
                len(nouvelles)).format(count=len(nouvelles), key=touche("f12")),
                timeout=4)
            return
        self._nouveau_lot(nouvelles)

    def _nouveau_lot(self, decisions: list) -> None:
        from tui.screens.run import RunScreen
        if self._lot is not None:
            self._liberer_lot(force=True)
        lot = RunScreen(decisions, self.platform)
        self._lot = lot
        # Une action d'après lot en attente appartenait au lot d'avant.
        self._fin_armee = False
        self.add_mode(self.MODE_ENCODAGES, lambda: lot)
        self.switch_mode(self.MODE_ENCODAGES)

    def _liberer_lot(self, force: bool = False) -> None:
        """Oublie un lot terminé : son bilan a été vu, ou un autre commence."""
        lot = self._lot
        if lot is None or not (lot.termine or force):
            return
        if self.current_mode == self.MODE_ENCODAGES:
            return                        # on ne retire pas le mode affiché
        self._lot = None
        try:
            self.remove_mode(self.MODE_ENCODAGES)
        except Exception:
            pass

    def etat_file(self) -> str:
        """Le bandeau central de l'en-tête : où en est la file, et F12.

        Vide sans lot. Depuis la vue des encodages, il dit le chemin inverse.
        """
        from tui.common import touche
        lot = self._lot
        if lot is None:
            return ""
        f12 = touche("f12")
        if self.current_mode == self.MODE_ENCODAGES:
            return f"{f12} " + _("Files")
        if lot.termine:
            return f"{f12} " + _("Batch done")
        done, total, pct = lot.avancement()
        if lot.en_pause:
            return f"{f12} " + _("Encoding paused · {done}/{total} · {percent}%").format(
                done=done, total=total, percent=pct)
        return f"{f12} " + _("Encoding in progress · {done}/{total} · {percent}%").format(
            done=done, total=total, percent=pct)

    # ── Veille (`core/veille.py`) ─────────────────────────────────────────────

    # Worker → ce qu'il fait, pour le motif lu dans `powercfg /requests`. Les
    # mêmes que `_TRAVAUX` : ce que quitter interromprait est ce qui doit
    # tenir la machine éveillée.
    # En anglais, comme les journaux : ils forment le motif de la demande
    # d'alimentation, lu par `powercfg /requests`, pas par l'interface
    # (arbitrage du 2026-10-09, avec CR-53).
    _NATURES = {
        "encoder":       "encoding",
        "muxer":         "mux",
        "joiner":        "join",
        "sync-measure":  "measurement",
        "sync-ancrage":  "measurement",
        "wizard-mesure": "measurement",
        "sync-retime":   "resync",
    }

    def natures_en_cours(self) -> list[str]:
        """Ce qui tourne, sans doublon : « encoding », « measurement »…"""
        natures: list[str] = []
        # Le lot se compte en entier : entre deux fichiers, aucun worker ne
        # tourne pendant un instant, et la file n'est pas finie pour autant.
        if self._lot is not None and not self._lot.termine:
            natures.append("encoding")
        for w in self.workers:
            nature = self._NATURES.get(w.name or "")
            if w.is_running and nature and nature not in natures:
                natures.append(nature)
        return natures

    def fin_prevue(self) -> bool:
        """Vrai si une action d'après lot est demandée et pas encore partie."""
        # « Ne rien faire » choisi entre-temps dans les options : rien à annoncer.
        if cfg_mod.get_action_fin(self.cfg) == "rien":
            return False
        lot = self._lot
        return self._fin_armee or bool(
            lot is not None and not lot.termine and lot.apres_lot)

    def etat_veille(self) -> str:
        """L'indicateur de l'en-tête. Vide quand la veille suit son cours."""
        from core.veille import libelle_action
        morceaux = []
        if self.veille.active:
            morceaux.append(_("sleep blocked"))
        if self.fin_prevue():
            morceaux.append(_("then {action}").format(
                action=libelle_action(cfg_mod.get_action_fin(self.cfg))))
        return f"☾ {' · '.join(morceaux)}" if morceaux else ""

    def surveiller_veille(self) -> None:
        """Tient la demande d'éveil à jour ; lance l'action d'après lot."""
        natures = self.natures_en_cours()
        motif   = None
        if natures and cfg_mod.get_empecher_veille(self.cfg):
            motif = f"IRIS ENCODE: {', '.join(natures)} in progress"
        self.veille.maintenir(motif)
        if self._fin_armee and not natures and not self._decompte:
            self._fin_armee = False
            # Pas de compte à rebours pour ne rien faire.
            if cfg_mod.get_action_fin(self.cfg) != "rien":
                self._lancer_decompte()

    def armer_fin_de_lot(self) -> None:
        """Appelé par un lot fini normalement dont « Après le lot » est coché.

        L'action attend que tout le reste soit fini — une mesure, un mux.
        """
        self._fin_armee = True
        self.surveiller_veille()

    def _lancer_decompte(self) -> None:
        from tui.screens.fin_lot import FinDeLotModal
        action = cfg_mod.get_action_fin(self.cfg)
        self._decompte = True

        def _reponse(ok) -> None:
            self._decompte = False
            if not ok:
                self.notify(_("After-batch action canceled."), timeout=4)
                return
            # `F12` reste actif sous la modale : un traitement a pu repartir.
            if self.natures_en_cours():
                self.notify(_("A task has resumed: after-batch action "
                              "canceled."), severity="warning", timeout=8)
                return
            erreur = self.veille.executer_fin(action)
            if erreur:
                from core.veille import libelle_action
                self.notify(_("Cannot {action}: {error}").format(
                    action=libelle_action(action).capitalize(), error=erreur),
                    severity="error", timeout=15)

        self.push_screen(FinDeLotModal(action), _reponse)

    def action_encodages(self) -> None:
        """F12 : de la navigation au lot d'encodage, et retour."""
        if self.current_mode == self.MODE_ENCODAGES:
            self.switch_mode(self.MODE_FICHIERS)
        elif self._lot is not None:
            self.switch_mode(self.MODE_ENCODAGES)
        else:
            self.notify(_("No encoding in progress."), timeout=3)

    def demander_cles(self, tous: bool = False) -> None:
        """La fenêtre des clés d'API (IE-101).

        Au lancement : seulement les services dont la clé manque et qu'on n'a
        pas écartés. Depuis les options (`tous`) : tous, pour les changer.
        """
        from core import cles
        from tui.screens.cles import ClesScreen
        services = list(cles.SERVICES) if tous else cles.a_demander(self.cfg)
        if services:
            self.push_screen(ClesScreen(services, au_lancement=not tous))

    def action_aide(self) -> None:
        """Ouvre le guide des touches, sauf si on est en train d'écrire."""
        from textual.widgets import Input, TextArea
        from tui.screens.aide import AideScreen

        if isinstance(self.focused, (Input, TextArea)):
            return
        if isinstance(self.screen, AideScreen):
            return                       # déjà ouvert : `h` le referme
        self.push_screen(AideScreen())

    # Worker en cours → ce que quitter lui fait. Les autres (scan, recherches)
    # ne produisent rien qu'on perdrait.
    _TRAVAUX = {
        "encoder":       N_("The running encode will be stopped, its partial output deleted."),
        "muxer":         N_("The running mux will be stopped, its partial output deleted."),
        "joiner":        N_("The running join will be stopped, its partial output deleted."),
        "sync-measure":  N_("The running measurement will be lost."),
        "sync-ancrage":  N_("The running measurement will be lost."),
        "wizard-mesure": N_("The running measurement will be lost."),
        "sync-retime":   N_("The running resync will be lost."),
    }

    def travaux_en_cours(self) -> list[str]:
        """Les phrases de `_TRAVAUX` des workers qui tournent, sans doublon."""
        phrases: list[str] = []
        for w in self.workers:
            # `_("")` rend l'en-tête du catalogue : un worker absent de la
            # table ne se traduit pas du tout (CR-70).
            phrase = self._TRAVAUX.get(w.name or "")
            if phrase is None or not w.is_running:
                continue
            texte = _(phrase)
            if texte not in phrases:
                phrases.append(texte)
        # Ce qui attend dans la file n'a pas de worker à soi : il faut le dire.
        if self._lot is not None and not self._lot.termine:
            attente = self._lot.en_attente()
            if attente:
                phrases.append(ngettext(
                    "{count} waiting file will not be encoded.",
                    "{count} waiting files will not be encoded.",
                    attente).format(count=attente))
        return phrases

    def action_request_quit(self) -> None:
        """Affiche la modal de confirmation avant de quitter."""
        from tui.screens.quit import QuitConfirmScreen
        if isinstance(self.screen, QuitConfirmScreen):
            return                       # déjà posée : une seule (CR-103)
        self.push_screen(QuitConfirmScreen(self.travaux_en_cours()),
                         self._on_quit_answer)

    def _on_quit_answer(self, confirmed: bool) -> None:
        if confirmed:
            # Tenir la promesse du message : un processus lancé par l'écran
            # survivrait à l'application et continuerait d'écrire.
            # Les écrans de **tous** les modes : un mux lancé côté navigation
            # tourne encore quand on quitte depuis la vue des encodages, et
            # `screen_stack` n'est que la pile affichée (CR-71).
            piles = getattr(self, "_screen_stacks", None) or {None: self.screen_stack}
            vus = set()
            for pile in piles.values():
                for ecran in pile:
                    arreter = getattr(ecran, "_interrompre", None)
                    if arreter is not None and id(ecran) not in vus:
                        vus.add(id(ecran))
                        arreter()
            # Le lot vit dans son mode, mais `add_mode` le pose par une fabrique :
            # il peut n'y être dans aucune pile.
            if self._lot is not None and id(self._lot) not in vus:
                self._lot._interrompre()
            self.exit()

    # Surcharge de l'action native Textual (Ctrl+C système)
    def action_quit(self) -> None:
        self.action_request_quit()

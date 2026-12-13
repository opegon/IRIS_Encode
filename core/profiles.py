"""
core/profiles.py — Lecture/écriture profiles.toml.

`profiles.toml` fait foi : les profils, et leur ordre, viennent de lui seul.
Tous sont modifiables et supprimables, à ceci près qu'on refuse de vider la
liste entièrement.

Trois niveaux, du plus légitime au plus dégradé :

1. `profiles.toml` — le fichier de l'utilisateur ;
2. `data/profiles.default.toml` — les profils **livrés** avec l'application,
   sème le fichier au premier lancement et tient la session si le TOML de
   l'utilisateur devient illisible ;
3. `_default_` — le seul profil codé en dur, plancher de dernier recours, pour
   le cas où l'installation aurait perdu son fichier livré.

Le niveau 2 est arrivé en v0.8.8.4. Jusque-là le plancher semait seul : une
installation neuve ouvrait sur un sélecteur d'un seul élément, sans rien qui
montre ce qu'un profil règle ni ce que change le fait d'en changer.
"""
from __future__ import annotations

import copy
import os
import re
import shutil
import threading
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .i18n import N_, _, ngettext, pgettext

import tomli_w

APP_DIR       = Path(__file__).resolve().parent.parent
PROFILES_PATH = APP_DIR / "profiles.toml"
# Les profils livrés. Versionné, donc présent dans l'archive d'une release —
# `profiles.toml`, lui, est ignoré par git : c'est le fichier de travail de
# chaque poste, il n'a rien à faire dans le dépôt.
PROFILS_LIVRES_PATH = APP_DIR / "data" / "profiles.default.toml"

# Le profil plancher. Ses réglages recopient l'ancien `serie_basic`, qui était
# déjà le point de départ d'un nouveau profil et le profil actif au démarrage —
# à une exception près, `dolby_vision`, qui vaut "sdr" et non "hdr10".
PROFIL_DEFAUT_ID = "_default_"

ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,32}$")

# v0.8.9.56 (IE-112) : le préfixe français `serie_` des profils livrés devient
# `series_`, les noms de profils restant les mêmes dans toutes les langues.
# Ancien nom → nouveau, pour les seuls profils livrés : un `serie_*` créé par
# l'utilisateur garde son nom.
RENOMMAGES_LIVRES: dict[str, str] = {
    f"serie_{s}": f"series_{s}"
    for s in ("anime", "anime_delete", "basic", "basic_delete", "hdr", "4k_hdr")
}

# ─── Profil par défaut embarqué ────────────────────────────────────────────

_BASE_AUDIO = {
    "audio_languages":         ["fre", "eng"],
    # Les sous-titres n'étaient filtrés par rien : un rip streaming en embarque
    # quarante, et les quarante traversaient la chaîne. Clé absente d'un profil
    # personnel = comportement historique, tout est gardé.
    "subtitle_languages":      ["fre", "eng"],
    "audio_stereo_kbps":       192,
    "audio_surround_kbps":     448,
    "audio_surround_7_1_kbps": 640,
    "audio_copy_compatible":   True,
    # Double chaque piste gardée qui n'est pas en AAC d'une piste AAC stéréo,
    # écrite avant elle et par défaut : le client web de Jellyfin sous Chrome
    # ne lit pas l'E-AC3. Clé absente = comportement historique, pas de secours.
    "audio_aac_fallback":      True,
    # "none" | "ac3" | "eac3" — transcode les pistes TrueHD et DTS au débit
    # présent dans la piste, plafonné à ce que l'encodeur sait produire.
    "audio_hd_codec":          "none",
    # "auto" | "mp4" | "mkv" — conteneur de sortie. "auto" laisse le contenu
    # décider ; "mp4" écarte les sous-titres image, sauf s'ils sont les seuls.
    "container":               "auto",
}

_PROFIL_DEFAUT: dict[str, Any] = {
    "bitrate_720p_kbps":  1500,
    "bitrate_1080p_kbps": 2200,
    "bitrate_4k_kbps":    5000,
    "keep_4k":            False,
    "delete_source":      False,
    "preset_encoder":     "medium",
    # "sdr" : le Dolby Vision est ramené en SDR, comme sur `film_basic`. Le
    # plancher est ce que reçoit une installation neuve, et ce sur quoi retombe
    # une session dont le TOML est illisible — il doit produire un fichier qui
    # se lit partout, pas un HDR10 que le téléviseur rendra délavé s'il ne le
    # gère pas.
    "dolby_vision":       "sdr",
    "preserve_hd_audio":  False,
    **_BASE_AUDIO,
}


# ─── Modèle ───────────────────────────────────────────────────────────────────

@dataclass
class Profile:
    id:   str
    data: dict[str, Any]

    # --- Accesseurs pratiques -----------------------------------------------

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def bitrate_for_height(self, height: int) -> int:
        """Bitrate cible (bps) selon la hauteur de la source."""
        if height >= 2160:
            return self.data.get("bitrate_4k_kbps", 5000) * 1000
        if height >= 1080:
            return self.data.get("bitrate_1080p_kbps", 2500) * 1000
        if height >= 720:
            return self.data.get("bitrate_720p_kbps", 1500) * 1000
        # Tranche 480p (D20 de la note super-résolution) : seul l'agrandissement
        # la demande, la décision classique ne passe que 720, 1080 et 2160.
        return self.data.get("bitrate_480p_kbps", 1500) * 1000

    def summary_fields(self) -> dict[str, str]:
        """Valeurs individuelles pour affichage en colonnes séparées."""
        k4   = self.data.get("keep_4k", False)
        del_ = self.data.get("delete_source", False)
        return {
            "dv":       self.data.get("dolby_vision", "sdr"),
            "1080p":    f'{self.data.get("bitrate_1080p_kbps", "?")}k',
            "4k":       f'{self.data.get("bitrate_4k_kbps", "?")}k' + (" ✓" if k4 else ""),
            "preset":   self.data.get("preset_encoder", "?"),
            "hd_audio": (pgettext("profile value", "yes")
                         if self.data.get("preserve_hd_audio")
                         else pgettext("profile value", "no")),
            "del_src":  ("⚠ " + pgettext("profile value", "yes") if del_
                         else pgettext("profile value", "no")),
        }

    def as_toml_dict(self) -> dict[str, Any]:
        return dict(self.data)


    @property
    def a_niveaux(self) -> bool:
        """Le preset porte-t-il des niveaux (basic / standard / high) ?"""
        niveaux = self.data.get("niveaux")
        return isinstance(niveaux, dict) and bool(niveaux)

    @property
    def nom(self) -> str:
        """Le nom affiché : `nom`, sinon l'identifiant. Le nom d'un preset
        livré passe par le catalogue ; celui que l'utilisateur a donné
        s'affiche tel quel."""
        nom = self.data.get("nom")
        if not nom:
            return self.id
        nom = _NOMS_LIVRES_AVANT.get(nom, nom)
        return _(nom) if nom in NOMS_LIVRES else nom


# Les noms des presets livrés (`data/profiles.default.toml`), traduits à
# l'affichage — décision de l'utilisateur, 2026-11-29.
NOMS_LIVRES = (N_("Series"), N_("Series 4K"), N_("Movie 1080p"),
               N_("Movie 4K"), N_("Video Basic"))
# Les noms qu'écrivait le fichier livré avant, qu'un fichier déjà migré
# garde : français de v0.9.3.17 à .20, « Movie 4K HDR10 » en v0.9.3.21
# (renommé « Movie 4K », décision de l'utilisateur du 2026-12-03).
_NOMS_LIVRES_AVANT = {"Série": "Series", "Série 4K": "Series 4K",
                      "Film 1080p": "Movie 1080p", "Film 4K HDR10": "Movie 4K",
                      "Movie 4K HDR10": "Movie 4K"}


# ─── Preset, niveaux, session (IE-208) ────────────────────────────────────────
# `conception_presets_2026-11-29.md` § 3. Un preset porte ses réglages à plat
# et, dans `niveaux.<niveau>`, ceux qui changent avec le niveau. Les choix de
# session ne s'écrivent jamais : `profil_effectif` les pose sur une copie.

NIVEAUX: tuple[str, ...] = ("basic", "standard", "high")


@dataclass
class ReglagesSession:
    """Les choix faits au lancement, pour la session seulement."""
    niveau: str = "standard"
    agrandir: bool = False
    supprimer: bool = False
    surcharges: dict[str, Any] = field(default_factory=dict)  # mode manuel


def profil_effectif(preset: Profile, reglages: ReglagesSession) -> Profile:
    """preset à plat ← niveau choisi ← choix de session ← surcharges du mode
    manuel. Le preset n'est pas modifié."""
    data = copy.deepcopy({cle: val for cle, val in preset.data.items()
                          if cle != "niveaux"})
    if preset.a_niveaux:
        data.update(copy.deepcopy(preset.data["niveaux"].get(reglages.niveau, {})))
    data["upscale"] = reglages.agrandir
    data["delete_source"] = reglages.supprimer
    data.update(copy.deepcopy(reglages.surcharges))
    return Profile(id=preset.id, data=data)


# Choix de session : jamais enregistrés dans un preset (IE-208).
_CLES_SESSION = ("upscale", "delete_source")


def vue_niveau(preset: Profile, niveau: str) -> dict[str, Any]:
    """Le preset à plat au niveau donné, sans choix de session : ce que le
    formulaire de gestion édite."""
    data = profil_effectif(preset, ReglagesSession(niveau=niveau)).data
    for cle in _CLES_SESSION:
        data.pop(cle, None)
    return data


def reporter_saisie(preset: Profile, niveau: str, saisi: dict[str, Any]) -> Profile:
    """Le preset après édition au niveau donné : une clé de la table du
    niveau y retourne, les autres vont à plat ; `niveaux` et `nom` restent.
    Le preset passé n'est pas modifié."""
    data = copy.deepcopy(preset.data)
    table = data["niveaux"].setdefault(niveau, {}) if preset.a_niveaux else None
    for cle, val in saisi.items():
        if cle in _CLES_SESSION or cle in ("niveaux", "nom"):
            continue
        if table is not None and cle in table:
            table[cle] = copy.deepcopy(val)
        else:
            data[cle] = copy.deepcopy(val)
    return Profile(id=preset.id, data=data)


# ─── Chargement ───────────────────────────────────────────────────────────────

def _plancher() -> dict[str, "Profile"]:
    """Le profil codé en dur, seul — dernier recours quand tout le reste manque.

    Il ne sème plus le premier lancement depuis la v0.8.8.4 : ce rôle revient
    aux profils livrés. Il ne sert que si `data/profiles.default.toml` est
    absent ou illisible — une installation abîmée, pas une installation neuve.
    """
    return {PROFIL_DEFAUT_ID: Profile(id=PROFIL_DEFAUT_ID, data=dict(_PROFIL_DEFAUT))}


def _profils_livres() -> dict[str, "Profile"] | None:
    """Les profils livrés avec l'application, ou None si le fichier manque.

    Lu, jamais présumé : une archive amputée, un fichier corrompu au transfert,
    et l'application doit encore démarrer. On rend None plutôt que de lever —
    l'appelant retombe alors sur le plancher.
    """
    try:
        with PROFILS_LIVRES_PATH.open("rb") as f:
            raw: dict[str, Any] = tomllib.load(f)
    except Exception:
        return None
    livres = {
        nom: Profile(id=nom, data=dict(data))
        for nom, data in raw.items()
        if isinstance(data, dict)
    }
    return livres or None


class ProfilsIllisibles(OSError):
    """profiles.toml n'a pas pu être lu : la session ne le réécrit pas."""


# L'erreur de lecture de profiles.toml, ou None. Tant qu'elle est posée,
# `save_all` refuse : la session tient sur les profils livrés, et les écrire
# remplacerait la bibliothèque de l'utilisateur (CR-45).
_illisible: str | None = None


def illisible() -> str | None:
    """Pourquoi profiles.toml n'a pas pu être lu, ou None."""
    return _illisible


# Pourquoi profiles.toml n'a pas pu être créé au premier lancement, ou None :
# la session tient alors sur les profils livrés, en mémoire (CR-122).
_non_cree: str | None = None


def non_cree() -> str | None:
    """Pourquoi profiles.toml n'a pas pu être créé, ou None."""
    return _non_cree


# ─── Contrôle des valeurs (CR-120) ────────────────────────────────────────────

def _entier_positif(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v > 0


def _langues(v: Any) -> bool:
    return isinstance(v, list) and all(isinstance(e, str) for e in v)


# Clé → ce qu'une valeur doit être. Une clé inconnue n'est pas contrôlée : un
# profil peut porter des réglages qu'une version suivante lira.
_CONTROLES: dict[str, Any] = {
    **{cle: _entier_positif for cle in (
        "bitrate_480p_kbps", "bitrate_720p_kbps", "bitrate_1080p_kbps",
        "bitrate_4k_kbps", "audio_stereo_kbps", "audio_surround_kbps",
        "audio_surround_7_1_kbps", "h264_min_kbps", "bitrate_upscale_sd_kbps")},
    **{cle: lambda v: isinstance(v, bool) for cle in (
        "keep_4k", "delete_source", "preserve_hd_audio",
        "audio_copy_compatible", "audio_aac_fallback", "upscale", "convert_h264", "ass_to_srt",
        "ass_keep_original", "copier_pistes")},
    "upscale_passes":     lambda v: v in (1, 2) and not isinstance(v, bool),
    # Libre : ffmpeg accepte `slower`, `p5`…, que le formulaire ne propose pas.
    "preset_encoder":     lambda v: isinstance(v, str) and bool(v.strip()),
    "dolby_vision":       lambda v: v in ("hdr10", "dv", "sdr"),
    "hdr10_quality":      lambda v: v in ("compat", "quality"),
    "audio_hd_codec":     lambda v: v in ("none", "ac3", "eac3"),
    "container":          lambda v: v in ("auto", "mp4", "mkv"),
    "audio_languages":    _langues,
    "subtitle_languages": _langues,
    "nom":                lambda v: isinstance(v, str) and bool(v.strip()),
}

# Les valeurs écartées au dernier chargement, « profil.clé ».
_corrigees: list[str] = []


def corrigees() -> list[str]:
    """Les réglages de profiles.toml écartés au dernier chargement."""
    return list(_corrigees)


def _controler(nom: str, data: dict[str, Any]) -> dict[str, Any]:
    """Les réglages de `nom`, sans ceux dont la valeur est invalide.

    Une clé retirée vaut comme absente : le moteur prend son défaut. Sans ce
    contrôle, `audio_languages = "fre"` était parcouru lettre à lettre et la
    piste française exclue sans un mot ; `bitrate_1080p_kbps = "5000"` levait
    dans `decide`, et chaque fichier de l'accueil s'affichait illisible.
    Une langue écrite seule (`"fre"`, `"fre, eng"`) se lit comme une liste :
    c'est ce qui était voulu.
    """
    propre = {}
    for cle, v in data.items():
        if cle == "niveaux":
            # Chaque niveau se contrôle comme un profil ; un niveau inconnu,
            # ou qui n'est pas une table, est écarté (IE-208).
            if not isinstance(v, dict):
                _corrigees.append(f"{nom}.niveaux")
                continue
            niveaux = {}
            for niveau, reglages in v.items():
                if niveau not in NIVEAUX or not isinstance(reglages, dict):
                    _corrigees.append(f"{nom}.niveaux.{niveau}")
                    continue
                niveaux[niveau] = _controler(
                    f"{nom}.niveaux.{niveau}",
                    {cle_n: val for cle_n, val in reglages.items()
                     if cle_n not in ("nom", "niveaux")})
            propre[cle] = niveaux
            continue
        if cle in ("audio_languages", "subtitle_languages") and isinstance(v, str):
            v = [l.strip() for l in v.replace(";", ",").split(",") if l.strip()]
        controle = _CONTROLES.get(cle)
        if controle is not None and not controle(v):
            _corrigees.append(f"{nom}.{cle}")
            continue
        propre[cle] = v
    return propre


def _profils(raw: dict[str, Any]) -> dict[str, "Profile"]:
    return {nom: Profile(id=nom, data=_controler(nom, data))
            for nom, data in raw.items() if isinstance(data, dict)}


def load_all() -> dict[str, "Profile"]:
    """Charge les profils dans l'ordre où profiles.toml les écrit.

    Le fichier fait foi : ce qu'il contient, dans son ordre, et rien d'autre.
    La version précédente posait d'abord neuf profils codés en dur puis
    superposait le fichier — l'ordre lu était donc celui du code, jamais celui
    du fichier, et un profil livré retiré du fichier réapparaissait à chaque
    lancement sans pouvoir être supprimé. Un utilisateur ayant renommé les
    profils livrés en voyait seize là où son fichier en décrivait dix.
    """
    global _illisible, _non_cree, _migration
    _illisible = None
    _non_cree = None
    _migration = None
    _corrigees.clear()
    if not PROFILES_PATH.exists():
        livres = _profils_livres()
        # Un dossier protégé ou un disque plein : la session tient sur les
        # profils livrés, en mémoire. L'`OSError` sortait d'`IrisEncodeApp`
        # en trace Python (CR-122).
        try:
            if livres is not None:
                save_all(livres)
            else:
                _write_defaults()
        except OSError as e:
            _non_cree = str(e) or type(e).__name__
        return livres if livres is not None else _plancher()

    try:
        with PROFILES_PATH.open("rb") as f:
            raw: dict[str, Any] = tomllib.load(f)
    except Exception as e:
        # Syntaxe invalide — on ne réécrit **rien** : le fichier de
        # l'utilisateur reste réparable à la main, c'est sa bibliothèque. La
        # session tient sur les profils livrés, chargés en mémoire seulement —
        # et `save_all` refuse jusqu'à la fin de la session (CR-45).
        _illisible = str(e) or type(e).__name__
        livres = _profils_livres()
        if livres is not None:
            print("⚠  " + ngettext(
                "profiles.toml unreadable ({error}). Session running on the "
                "{count} built-in profile — your file was not touched.",
                "profiles.toml unreadable ({error}). Session running on the "
                "{count} built-in profiles — your file was not touched.",
                len(livres)).format(error=e, count=len(livres)))
            return livres
        print("⚠  " + _("profiles.toml unreadable ({error}). Loading the "
                        "built-in profile [{profile}].").format(
                            error=e, profile=PROFIL_DEFAUT_ID))
        return _plancher()

    presets = _migrer_presets(raw)
    if presets is not None:
        raw = presets
    migre = _migrer_noms(raw)
    if migre is not None:
        raw = migre
        try:
            _ecrire(raw)
        except OSError:
            pass        # renommés en mémoire ; le lancement suivant réessaie

    profiles = _profils(raw)

    # Un fichier vide, ou qui ne décrit pas une seule table nommée, ne laisse
    # aucun profil sélectionnable : le plancher reprend la main.
    return profiles or _plancher()


# Coupé par les tests (tests/conftest.py), dont les fichiers d'essai ne sont
# pas des bibliothèques à migrer.
MIGRER_PRESETS = True

# (copie, profils retirés) de la migration faite au dernier chargement, ou None.
_migration: tuple[Path, list[str]] | None = None


def migration() -> tuple[Path, list[str]] | None:
    """La migration vers les presets faite au dernier chargement : la copie du
    fichier d'avant et les profils retirés — ou None."""
    return _migration


def _copie_avant_presets(suffixe: str = ".avant-presets") -> Path:
    """Un nom libre pour la copie : une copie déjà là n'est jamais écrasée."""
    base = PROFILES_PATH.with_name(PROFILES_PATH.name + suffixe)
    chemin, n = base, 0
    while chemin.exists():
        n += 1
        chemin = base.with_name(f"{base.name}.{n}")
    return chemin


def _migrer_presets(raw: dict[str, Any]) -> dict[str, Any] | None:
    """Le fichier passé aux presets livrés, ou None s'il l'est déjà ou si la
    migration n'a pas pu se faire (IE-208).

    Décision de l'utilisateur (2026-11-29) : les anciens profils sont
    retirés. Le fichier d'avant est d'abord copié ; si la copie échoue, rien
    n'est migré — on ne retire pas ce qu'on n'a pas mis à l'abri.
    """
    global _migration
    if not MIGRER_PRESETS:
        return None
    try:
        with PROFILS_LIVRES_PATH.open("rb") as fh:
            livres = tomllib.load(fh)
    except Exception:
        return None
    # Déjà passé aux presets : un preset livré y reste, ou une table à
    # niveaux, que seuls les presets portent. Un seul témoin (`film_1080p`)
    # relançait la migration quand l'utilisateur le supprimait, et ses
    # profils personnels partaient (revue IE-208, C1).
    if any(nom in livres for nom in raw) or any(
            isinstance(d, dict) and "niveaux" in d for d in raw.values()):
        return None
    copie = _copie_avant_presets()
    try:
        shutil.copy2(PROFILES_PATH, copie)
        _ecrire(livres)
    except OSError:
        return None
    _migration = (copie, [nom for nom in raw if nom not in livres])
    return livres


# Presets livrés après le passage aux presets (IE-210). Le fichier de
# l'utilisateur fait foi : il ne les reçoit qu'une fois, au premier lancement
# qui les connaît. Supprimé ensuite, un preset ne revient pas — la liste des
# presets déjà proposés vit dans config.toml (`app.presets_proposes`).
# Vide depuis le retrait d'Anime (IE-214), son seul preset.
PRESETS_AJOUTES: tuple[str, ...] = ()


def ajouter_presets_nouveaux(profiles: dict[str, "Profile"],
                             deja_proposes: list[str]) -> tuple[list[str], list[str]]:
    """Ajoute à `profiles`, et à profiles.toml, les presets de
    `PRESETS_AJOUTES` jamais proposés que le fichier n'a pas.

    Rend (ajoutés, proposés) : `proposés` est à mémoriser, présent ou non dans
    le fichier. Les deux sont vides quand rien n'a pu se faire — fichier
    illisible ou non créé, écriture refusée : le lancement suivant réessaie.
    Un preset ajouté prend sa place du fichier livré, après le preset qui l'y
    précède.
    """
    a_proposer = [p for p in PRESETS_AJOUTES if p not in deja_proposes]
    if not a_proposer or not MIGRER_PRESETS or _illisible or _non_cree:
        return [], []
    livres = _profils_livres()
    if livres is None:
        return [], []
    ajoutes = [p for p in a_proposer if p in livres and p not in profiles]
    if ajoutes:
        ordre = list(livres)
        nouveau = dict(profiles)
        for pid in ajoutes:
            avant = [q for q in ordre[:ordre.index(pid)] if q in nouveau]
            ids = list(nouveau)
            rang = ids.index(avant[-1]) + 1 if avant else len(ids)
            preset = Profile(id=pid, data=_controler(pid, dict(livres[pid].data)))
            nouveau = dict([*list(nouveau.items())[:rang], (pid, preset),
                            *list(nouveau.items())[rang:]])
        try:
            save_all(nouveau)
        except OSError:
            return [], []
        profiles.clear()
        profiles.update(nouveau)
    return ajoutes, a_proposer


# Anime fondu dans Series et Series 4K (IE-214, décision de l'utilisateur du
# 2026-12-13) : Anime ne différait de Series que par la VO japonaise et l'ASS
# gardé après son SRT. Faite une fois par installation, notée dans config.toml
# (`app.migrations_profils`) : un japonais retiré ensuite ne revient pas.
FUSION_ANIME = "anime_dans_series"
_SERIES_ENRICHIES = ("serie", "serie_4k")


def fusionner_anime(profiles: dict[str, "Profile"],
                    faites: list[str]) -> tuple[Path | None, bool]:
    """Retire `anime` de `profiles` et de profiles.toml ; `serie` et
    `serie_4k`, s'ils y sont, gardent le japonais (`jpn` ajouté à leurs
    langues audio) et l'ASS après son SRT (`ass_keep_original`).

    Rend (copie, à noter). `copie` : le fichier d'avant, copié sous
    `profiles.toml.avant-fusion-anime` (jamais écrasé) ; None si rien n'a
    changé. `à noter` faux quand rien n'a pu se faire — déjà faite, fichier
    illisible ou non créé, copie ou écriture refusée : le lancement suivant
    réessaie. On ne retire pas ce qu'on n'a pas mis à l'abri.
    """
    if FUSION_ANIME in faites or not MIGRER_PRESETS or _illisible or _non_cree:
        return None, False
    nouveau: dict[str, Profile] = {}
    for pid, profil in profiles.items():
        if pid == "anime":
            continue
        if pid in _SERIES_ENRICHIES:
            data = dict(profil.data)
            # Clé absente : français et anglais, le défaut de `decide_audio`.
            # Le japonais suit le français, comme dans le fichier livré.
            langues = list(data.get("audio_languages", ["fre", "eng"]))
            if "jpn" not in langues:
                rang = langues.index("fre") + 1 if "fre" in langues else len(langues)
                langues.insert(rang, "jpn")
            data["audio_languages"] = langues
            data["ass_keep_original"] = True
            profil = Profile(id=pid, data=data)
        nouveau[pid] = profil
    if {pid: p.data for pid, p in nouveau.items()} == \
            {pid: p.data for pid, p in profiles.items()}:
        return None, True
    copie = _copie_avant_presets(".avant-fusion-anime")
    try:
        shutil.copy2(PROFILES_PATH, copie)
        save_all(nouveau)
    except OSError:
        return None, False
    profiles.clear()
    profiles.update(nouveau)
    return copie, True


def _migrer_noms(raw: dict[str, Any]) -> dict[str, Any] | None:
    """Le contenu du fichier avec les profils livrés renommés, ou None si rien
    n'est à renommer.

    Un ancien nom n'est renommé que si le nouveau est libre : un fichier qui
    porte déjà `series_basic` garde aussi son `serie_basic`, plutôt que d'en
    perdre un. L'ordre du fichier est conservé — il fait foi.
    """
    a_renommer = {ancien: neuf for ancien, neuf in RENOMMAGES_LIVRES.items()
                  if ancien in raw and neuf not in raw}
    if not a_renommer:
        return None
    return {a_renommer.get(nom, nom): data for nom, data in raw.items()}


# Deux écrans peuvent enregistrer, et `load_all` réécrit les défauts au premier
# lancement : le verrou coûte le temps d'une écriture de quelques kilo-octets.
_VERROU_ECRITURE = threading.Lock()


def _ecrire(raw: dict[str, Any]) -> None:
    """Écrit profiles.toml — entièrement, ou pas du tout.

    L'écriture directe ouvrait le fichier en `"wb"`, ce qui **tronque avant
    d'écrire** : une coupure à mi-course laisse un TOML invalide. `load_all`
    avale alors l'erreur de syntaxe, avertit, et rend les seuls profils
    livrés — tout ce que l'utilisateur a créé ou modifié est perdu, sans
    recours. On écrit donc à côté, puis on remplace d'un seul geste.

    C'est exactement la parade de `config.save`, posée en v0.8.3.12 pour
    `config.toml` et jamais portée ici. Ce fichier-là pèse plus lourd : une
    configuration se refait en trois réglages, une bibliothèque de profils
    non.
    """
    with _VERROU_ECRITURE:
        provisoire = PROFILES_PATH.with_name(PROFILES_PATH.name + ".tmp")
        try:
            with provisoire.open("wb") as f:
                tomli_w.dump(raw, f)
                f.flush()
                # Sans fsync, `os.replace` peut publier un fichier dont le
                # contenu n'a pas encore atteint le disque : sur coupure
                # secteur, on remplace un bon fichier par un vide.
                os.fsync(f.fileno())
            os.replace(provisoire, PROFILES_PATH)
        except BaseException:
            provisoire.unlink(missing_ok=True)
            raise


def save_all(profiles: dict[str, "Profile"]) -> None:
    """Écrit tous les profils dans profiles.toml, dans l'ordre du dictionnaire.

    Refusé (`ProfilsIllisibles`) quand le fichier n'a pas pu être lu au
    lancement : le premier enregistrement de la session écrasait sinon la
    bibliothèque par les profils livrés (CR-45).
    """
    if _illisible is not None:
        raise ProfilsIllisibles(f"profiles.toml unreadable, not rewritten: {_illisible}")
    _ecrire({name: p.as_toml_dict() for name, p in profiles.items()})


def _write_defaults() -> None:
    _ecrire({PROFIL_DEFAUT_ID: dict(_PROFIL_DEFAUT)})


# ─── Validation ───────────────────────────────────────────────────────────────

def validate_id(name: str) -> bool:
    return bool(ID_PATTERN.match(name))

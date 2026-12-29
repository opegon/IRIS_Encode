"""
core/dovi.py — Wrapper autour de dovi_tool pour le traitement Dolby Vision.

Fonctions principales :
  - get_path()                   : chemin vers dovi_tool ou None
  - build_extract_hevc_command() : commande ffmpeg du flux HEVC brut
  - TuyauRpu                     : ffmpeg branché sur `dovi_tool extract-rpu`
  - convert_p7_to_p8()           : convertit un RPU profil 7 vers profil 8
  - make_x265_hdr_params()       : forge la chaîne -x265-params pour HDR10

Le sous-profil DV et les métadonnées HDR10 statiques viennent de ffprobe, au
scan (`core/scanner.py`), depuis la v0.8.1.19 : dovi_tool n'y intervient pas.

Retrait pur du DV (orchestré par tui/screens/run.py), sans réencodage :
  MKV : 1. ffmpeg     : extract HEVC brut     (input.mkv  → temp.hevc)
        2. dovi_tool  : remove                (temp.hevc  → temp.nodv.hevc)
        3. mkvmerge   : remux avec les pistes (→ sortie.hdr10-iris.mkv)
  MP4 : 1. ffmpeg -bsf:v dovi_rpu=strip=1     (input → sortie.hdr10-iris.mp4)

Pipeline DV→HDR10 par réencodage (orchestré par encoder.py) :
  1. ffmpeg     : extract HEVC brut          (input.mkv → temp.hevc)
  2. dovi_tool  : extract RPU                (temp.hevc  → temp.rpu)
  3. dovi_tool  : convert P7→P8 si requis    (temp.rpu   → temp.p8.rpu)
  4. dovi_tool  : info → master_display, max_cll
  5. ffmpeg     : encode HEVC HDR10 avec x265-params injectés
"""
from __future__ import annotations

import io
import logging
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path
from typing import Optional

_log = logging.getLogger("iris_encode.dovi")

_EXE_NAME = "dovi_tool.exe" if sys.platform == "win32" else "dovi_tool"


# ─── Détection ────────────────────────────────────────────────────────────────

def get_path(bin_dir: Optional[Path] = None) -> Optional[Path]:
    """Retourne le chemin vers dovi_tool (PATH puis ./bin/), None si absent."""
    p = shutil.which(_EXE_NAME) or shutil.which("dovi_tool")
    if p:
        return Path(p)
    if bin_dir is not None:
        local = bin_dir / _EXE_NAME
        if local.exists():
            return local
    return None


def is_available(bin_dir: Optional[Path] = None) -> bool:
    return get_path(bin_dir) is not None


# ─── ffmpeg qui applique le RPU (profil 5) ────────────────────────────────────
#
# La couche de base d'un profil 5 est en IPT-PQ, propre à Dolby : lue comme du
# YUV BT.2020, elle sort verte et violette. Seul le filtre `libplacebo`
# (Vulkan) applique le RPU et rend des couleurs justes. Le ffmpeg principal
# (gyan « essentials ») ne l'a pas : un BtbN GPL est posé à part dans
# `bin/dv/`, ou le principal sert s'il a le filtre — un BtbN dans le PATH.

_ffmpeg_dv: Optional[str] = None


def a_libplacebo(ffmpeg: str) -> bool:
    """Ce ffmpeg a-t-il le filtre `libplacebo` ? (~0,1 s ; Vulkan n'est pas
    sondé ici : son absence fera échouer l'encodage, avec l'erreur de ffmpeg.)"""
    try:
        r = subprocess.run([ffmpeg, "-hide_banner", "-filters"],
                           stdin=subprocess.DEVNULL, capture_output=True,
                           timeout=10, encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return False
    return re.search(r"^\s*\S+\s+libplacebo\b", r.stdout, re.M) is not None


def chercher_ffmpeg_dv(bin_dir: Path,
                       ffmpeg_principal: Optional[str]) -> Optional[str]:
    """Le ffmpeg qui convertit un profil 5 : `bin/dv/` d'abord, sinon le
    principal s'il a `libplacebo`, sinon None."""
    for nom in ("ffmpeg.exe", "ffmpeg"):
        local = bin_dir / "dv" / nom
        if local.is_file():
            return str(local)
    if ffmpeg_principal and a_libplacebo(ffmpeg_principal):
        return ffmpeg_principal
    return None


def set_ffmpeg_dv(path: Optional[str]) -> None:
    global _ffmpeg_dv
    _ffmpeg_dv = path


def ffmpeg_dv() -> Optional[str]:
    """Le ffmpeg à `libplacebo` retenu au lancement, ou None."""
    return _ffmpeg_dv


# Pourquoi l'outil libplacebo ne peut pas encoder sur la carte, ou None.
_refus_pilote: Optional[str] = None


def set_refus_pilote(refus: Optional[str]) -> None:
    global _refus_pilote
    _refus_pilote = refus


def refus_pilote() -> Optional[str]:
    """Le refus constaté au lancement (`verifier_encodeurs_dv`), ou None."""
    return _refus_pilote


def ffmpeg_dv_pret() -> Optional[str]:
    """L'outil libplacebo, s'il peut aussi encoder sur la carte, sinon None."""
    return None if _refus_pilote else _ffmpeg_dv


def verifier_encodeurs_dv(ffmpeg_dv: Optional[str], ffmpeg_principal: Optional[str],
                          encodeurs_ok: frozenset[str]) -> Optional[str]:
    """Pourquoi l'outil libplacebo refuse un encodeur que le ffmpeg principal
    ouvre, ou None.

    L'outil (un BtbN, `bin/dv/`) est compilé contre sa propre API NVENC : il
    peut demander un pilote plus récent que le principal. Sans ce sondage,
    l'échec n'arrivait qu'à l'encodage, fichier par fichier, au milieu d'un
    lot (décision de l'utilisateur, 2026-11-29). Aucun ffmpeg n'est lancé
    quand l'outil est le principal, déjà sondé, ou sans encodeur matériel.
    """
    if not ffmpeg_dv or ffmpeg_dv == ffmpeg_principal or not encodeurs_ok:
        return None
    from . import platform
    from .i18n import _
    refus: dict[str, str] = {}
    ouverts = platform.sonder_encodeurs(sorted(encodeurs_ok), ffmpeg_dv, refus)
    manquants = sorted(set(encodeurs_ok) - ouverts)
    if not manquants:
        return None
    _log.warning("libplacebo tool refuses %s", ", ".join(manquants))
    pilote = next(filter(None, (
        re.search(r"minimum required Nvidia driver for nvenc is (\S+)", err, re.I)
        for err in refus.values())), None)
    detail = (_("It needs NVIDIA driver {driver} or newer.").format(
                  driver=pilote.group(1).rstrip("."))
              if pilote else _("The graphics card refuses it."))
    return _("The libplacebo tool cannot encode with {encoders}. {detail} "
             "SDR tone mapping runs on the processor; Dolby Vision profile 5 "
             "and upscaling are unavailable.").format(
                 encoders=", ".join(manquants), detail=detail)


# Résultat de l'essai Vulkan par ffmpeg : None s'il a marché, sinon l'erreur.
_essais_vulkan: dict[str, Optional[str]] = {}
_verrou_vulkan = threading.Lock()


def _essayer_vulkan(ffmpeg: str) -> Optional[str]:
    """Un dixième de seconde d'image passé par `libplacebo` : None si Vulkan
    marche, sinon la fin de l'erreur de ffmpeg (~3 s, initialisation)."""
    try:
        r = subprocess.run(
            [ffmpeg, "-hide_banner", "-v", "error", "-init_hw_device", "vulkan",
             "-f", "lavfi", "-i", "color=c=gray:s=128x96:d=0.1",
             "-vf", "libplacebo=w=128:h=96:format=yuv420p", "-f", "null", "-"],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=60,
            encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError) as e:
        return str(e)
    if r.returncode == 0:
        return None
    return (r.stderr or "").strip()[-500:] or f"exit {r.returncode}"


def vulkan_ok(ffmpeg: str) -> bool:
    """Ce ffmpeg fait-il tourner `libplacebo` sur ce poste ? Un essai par
    session et par ffmpeg. `a_libplacebo` ne voit pas un poste sans Vulkan
    (bureau distant, machine virtuelle) : le tone mapping SDR, qui marchait
    au processeur, y échouait à chaque fichier (revue IE-208, I4)."""
    with _verrou_vulkan:
        if ffmpeg not in _essais_vulkan:
            _essais_vulkan[ffmpeg] = _essayer_vulkan(ffmpeg)
            if _essais_vulkan[ffmpeg] is not None:
                _log.warning("Vulkan test failed for %s (%s)", ffmpeg,
                             _essais_vulkan[ffmpeg])
        return _essais_vulkan[ffmpeg] is None


# ─── Probing d'un fichier source ──────────────────────────────────────────────

def build_extract_hevc_command(input_path: Path, output_hevc: Path,
                               ffmpeg_path: str = "ffmpeg",
                               duration_limit: Optional[int] = None,
                               quiet: bool = True) -> list[str]:
    """Commande ffmpeg d'extraction du flux HEVC brut (copie, pas d'encodage).

    quiet=False laisse ffmpeg écrire ses lignes de progression : l'écran
    d'encodage les affiche, une recopie de 30 Go n'étant pas instantanée.
    """
    cmd = [ffmpeg_path, "-y"]
    if quiet:
        cmd += ["-loglevel", "error"]
    cmd += ["-i", str(input_path)]
    if duration_limit is not None:
        cmd += ["-t", str(duration_limit)]
    cmd += [
        "-map", "0:v:0",
        "-c:v", "copy",
        "-bsf:v", "hevc_mp4toannexb",
        "-f", "hevc",
        str(output_hevc),
    ]
    return cmd


def build_strip_mp4(source: Path, output: Path, sous_titres: list[int],
                    ffmpeg_path: str = "ffmpeg",
                    audio: list | None = None,
                    porteur: Path | None = None,
                    chapitres: Path | None = None,
                    pistes_st: list | None = None) -> list[str]:
    """Retrait du RPU vers du MP4, en une passe ffmpeg depuis la source.

    mkvmerge ne sait écrire que du Matroska : quand le profil demande du MP4,
    c'est ffmpeg qui recompose, et le filtre `dovi_rpu=strip=1` (ffmpeg 7.1+)
    retire les NAL du RPU et l'enregistrement de configuration DV au passage.

    Ce chemin passait par le flux Annex-B que produit `dovi_tool remove`. Un
    flux brut ne porte aucun horodatage : ffmpeg écrivait PTS = DTS sur chaque
    image (« pts has no value »), un ordre d'affichage faux pour un flux à
    images B. Le téléviseur jouait le son sans jamais afficher l'image, puis
    plantait. Lire la source garde ses horodatages tels quels.

    Le profil 7 n'arrive pas ici (`needs_mkv`) : sa couche d'amélioration,
    que `dovi_tool remove` retire, n'est pas du ressort de ce filtre.

    Les sous-titres SubRip deviennent du `mov_text` ; les sous-titres image
    n'entrent pas dans un MP4 et sont exclus en amont par la décision — s'ils
    étaient les seuls, c'est le conteneur qui aurait cédé.

    `audio` porte la décision piste par piste. Absente, l'audio de la source
    est recopiée en bloc.

    `porteur` : les mêmes sous-titres, réécrits par `core/sous_titres.py`.

    Un titre de Blu-ray (IE-120) : `chapitres`, le fichier FFMETADATA de sa
    playlist — le `.m2ts` n'en porte aucun ; `pistes_st`, les sous-titres de
    `sous_titres`, dont les langues lues dans le `.clpi` (IE-119) sont écrites
    comme le fait `build_command`. Sans elles, pistes `und` (CR-63).
    """
    from .decision import sorties_audio
    from .encoder import audio_args, drapeaux_secours
    # `-stats` : sous `-loglevel error`, ffmpeg ne dit plus où il en est, et la
    # barre restait vide pendant tout le remux (CR-21, ici aussi).
    cmd = [ffmpeg_path, "-y", "-loglevel", "error", "-stats", "-i", str(source)]
    if porteur is not None:
        cmd += ["-i", str(porteur)]
    if chapitres is not None:
        n_chap = cmd.count("-i")
        cmd += ["-f", "ffmetadata", "-i", str(chapitres)]
    cmd += ["-map", "0:v:0"]
    gardees = sorties_audio(audio or [])
    if audio is None:
        cmd += ["-map", "0:a?"]
    else:
        for ad in gardees:
            cmd += ["-map", f"0:a:{ad.track.index}"]
    for n, index in enumerate(sous_titres):
        cmd += ["-map", f"1:s:{n}" if porteur is not None else f"0:s:{index}"]
    cmd += ["-c", "copy", "-bsf:v", "dovi_rpu=strip=1"]
    # `-c copy` vaut pour tout ; les options par piste, plus précises, gagnent.
    cmd += audio_args(gardees)
    cmd += drapeaux_secours(audio or [])
    for n, ad in enumerate(gardees):
        if ad.track.langue_completee:
            cmd += [f"-metadata:s:a:{n}", f"language={ad.track.language}"]
    for n, st in enumerate(pistes_st or []):
        if st.langue_completee:
            cmd += [f"-metadata:s:s:{n}", f"language={st.language}"]
        if st.nom_sortie:
            cmd += [f"-metadata:s:s:{n}", f"title={st.nom_sortie}"]
    if chapitres is not None:
        cmd += ["-map_chapters", str(n_chap)]
    if sous_titres:
        cmd += ["-c:s", "mov_text"]
    # Le titre de la source annonçait le Dolby Vision retiré ici (IE-198).
    cmd += ["-metadata", "title="]
    # Du HEVC par construction : `hvc1`, que les lecteurs Apple exigent.
    cmd += ["-movflags", "+faststart", "-tag:v", "hvc1", str(output)]
    return cmd


def build_dv_mp4_remux(mkv: Path, output: Path,
                       ffmpeg_path: str = "ffmpeg",
                       porteur: Path | None = None) -> list[str]:
    """Remux en MP4 du Matroska que mkvmerge a recomposé (réencodage DV).

    Le passage par le Matroska n'est pas un détour : depuis le flux Annex-B
    brut, ffmpeg écrit un MP4 sans boîte `dvcC`, même avec `-strict
    unofficial` (mesuré, IE-108) ; depuis un MKV qui porte l'enregistrement de
    configuration DV, il la recopie. Sans `-strict unofficial`, pas de `dvcC`
    non plus (IE-109). `hvc1` et jamais `dvh1` : le G3 ne lance pas `dvh1`
    (IE-75).

    Vidéo, audio et sous-titres seulement : une pièce jointe (police) ne
    tient pas en MP4. Les sous-titres arrivent ici en SubRip — la décision
    n'a retenu le MP4 que sans sous-titre image ni stylé — et deviennent du
    `mov_text`. L'option est posée sans condition : sans sous-titre, ffmpeg
    l'ignore (mesuré).

    `porteur` : les sous-titres réécrits par `core/sous_titres.py`, pris à la
    place de ceux du Matroska.

    Sert aussi au retrait DV vers MP4 qui porte des greffes (CR-55) : sans
    enregistrement de configuration DV, `-strict unofficial` n'écrit rien.
    """
    # `-stats` : sous `-loglevel error`, ffmpeg ne dit plus où il en est, et la
    # barre restait vide pendant tout le remux (CR-21, ici aussi).
    cmd = [ffmpeg_path, "-y", "-loglevel", "error", "-stats", "-i", str(mkv)]
    if porteur is not None:
        cmd += ["-i", str(porteur)]
    cmd += ["-map", "0:v:0", "-map", "0:a?",
            "-map", "1:s?" if porteur is not None else "0:s?",
            "-c", "copy", "-c:s", "mov_text",
           "-tag:v", "hvc1", "-strict", "unofficial",
            "-metadata", "title=",      # titre de la source (IE-198)
            "-movflags", "+faststart", str(output)]
    return cmd


def strip_bsf_disponible(ffmpeg_path: str = "ffmpeg") -> bool:
    """ffmpeg connaît-il le filtre `dovi_rpu` (7.1+) ? Un ffmpeg plus ancien
    échouerait sur « Unknown bitstream filter », que l'écran rendrait mal."""
    try:
        r = subprocess.run([ffmpeg_path, "-hide_banner", "-h", "bsf=dovi_rpu"],
                           stdin=subprocess.DEVNULL, capture_output=True,
                           encoding="utf-8", errors="replace", timeout=15)
        return "strip" in r.stdout
    except Exception as e:
        _log.warning("strip_bsf_disponible failed: %s", e)
        return False


class TuyauRpu:
    """ffmpeg branché sur `dovi_tool extract-rpu`, comme un processus du lot.

    `extract_rpu` veut un flux Annex-B déjà sur le disque : l'obtenir coûtait
    une recopie du poids du film — trente gigaoctets pour en tirer sept kilos
    de métadonnées. `dovi_tool extract-rpu` accepte `-` en entrée, et ffmpeg
    sait écrire sur sa sortie standard : les deux se branchent l'un sur
    l'autre et rien ne touche le disque.

    L'interface d'`encoder.EncoderProcess` : l'écran d'encodage le publie, le
    suspend, l'arrête (CR-61) et lit la progression de ffmpeg. Aucun délai
    fixe : une heure ne suffisait pas toujours à lire un film sur un partage,
    et tuer l'étape à la soixantième minute perdait tout (CR-32). Suspendre
    ou terminer ffmpeg suffit : dovi_tool attend son entrée, ou la voit finir.

    L'injection, elle, ne peut pas en faire autant : elle relit son entrée une
    première fois pour reconstituer l'ordre des images, et refuse un tuyau.
    """

    def __init__(self, source: Path, rpu_path: Path, dovi_path: Path,
                 ffmpeg_path: str = "ffmpeg", duration: float = 0.0):
        from .encoder import EncoderProcess
        self.cmd = build_extract_hevc_command(source, Path("-"), ffmpeg_path,
                                              quiet=False)
        self.cmd_dt = [str(dovi_path), "extract-rpu", "-", "-o", str(rpu_path)]
        # ffmpeg, avec sa progression ; `start` le lance à la main pour brancher
        # sa sortie standard.
        self._ff = EncoderProcess(self.cmd, duration)
        self._dt: Optional[subprocess.Popen] = None
        self._erreur_dt = ""
        self._lecteur: Optional[threading.Thread] = None

    def start(self) -> None:
        ff = subprocess.Popen(self.cmd, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self._dt = subprocess.Popen(self.cmd_dt, stdin=ff.stdout,
                                    stdout=subprocess.DEVNULL,
                                    stderr=subprocess.PIPE)
        # Sans ça, ffmpeg ne reçoit jamais le SIGPIPE si dovi_tool s'arrête.
        ff.stdout.close()
        # Les lignes de ffmpeg en texte, retours chariot compris (ses lignes
        # de progression) : ce que lit `EncoderProcess` en mode texte.
        ff.stderr = io.TextIOWrapper(ff.stderr, encoding="utf-8", errors="replace")
        self._ff._proc = ff

        def lire() -> None:
            self._erreur_dt = self._dt.stderr.read().decode("utf-8", "replace")
        # Lu à part : un tampon plein bloquerait dovi_tool, et ffmpeg avec lui.
        self._lecteur = threading.Thread(target=lire, daemon=True)
        self._lecteur.start()

    def iter_progress(self):
        return self._ff.iter_progress()

    @property
    def journal(self) -> list[str]:
        """Les dernières lignes de ffmpeg, pour nommer la cause d'un échec."""
        return self._ff.journal

    def pause(self) -> bool:
        return self._ff.pause()

    def resume(self) -> bool:
        return self._ff.resume()

    def terminate(self) -> None:
        self._ff.terminate()

    def wait(self) -> int:
        """0 si les deux ont réussi. Une lecture cassée en route (partage,
        fichier abîmé) arrête ffmpeg en erreur ; dovi_tool, lui, rend 0 sur le
        flux tronqué, et le RPU partiel passait pour complet (CR-31, la règle
        d'IE-41) : le code de ffmpeg compte autant que le sien."""
        code_ff = self._ff.wait()
        code_dt = self._dt.wait() if self._dt is not None else -1
        if self._lecteur is not None:
            self._lecteur.join()
        if self._dt is not None and self._dt.stderr is not None:
            self._dt.stderr.close()             # lu par `lire` (IE-196)
        if code_dt != 0:
            _log.warning("extract-rpu (pipe) failed: %s", self._erreur_dt[:200])
            return code_dt
        if code_ff != 0:
            _log.warning("extract-rpu (pipe): ffmpeg returned %s", code_ff)
        return code_ff


def rpu_valide(rpu_path: Path) -> bool:
    """Un fichier vide est un succès pour dovi_tool — la source n'avait
    simplement aucun RPU. Pour nous c'est un échec : il n'y a rien à
    réinjecter, et poursuivre produirait une sortie sans Dolby Vision."""
    return rpu_path.exists() and rpu_path.stat().st_size > 0


def build_inject_command(hevc_in: Path, rpu_in: Path, hevc_out: Path,
                         dovi_path: Path) -> list[str]:
    """Réinjecte le RPU entre les tranches d'un flux HEVC fraîchement encodé.

    Le RPU est indexé image par image : l'encodage doit avoir rendu exactement
    autant d'images que la source en comptait. Tout filtre, tout
    redimensionnement rompt cette correspondance — c'est la raison pour
    laquelle la décision refuse le réencodage DV dès qu'une limite de
    résolution s'applique.

    Lancée par l'écran d'encodage comme les autres étapes, sans délai fixe :
    deux heures pouvaient ne pas suffire sur un disque lent (CR-32).
    """
    return [str(dovi_path), "inject-rpu", "-i", str(hevc_in),
            "--rpu-in", str(rpu_in), "-o", str(hevc_out)]


def build_remove_command(hevc_in: Path, hevc_out: Path, dovi_path: Path) -> list[str]:
    """
    Retire le RPU — et la couche d'amélioration d'un profil 7 — d'un flux HEVC.

    Ne touche à rien d'autre : les SEI HDR10 statiques (master display,
    MaxCLL) et les SEI HDR10+ restent en place, et les tranches d'image ne
    sont pas retouchées. La sortie décode bit à bit comme l'entrée.
    N'a de sens que sur un flux dont la couche de base est déjà du HDR10
    (profils 7 et 8.1) — voir VideoInfo.can_strip_dv.

    Le flux brut d'un remux UHD pèse 60 à 80 Go : sur un disque USB, la
    demi-heure qu'on lui laissait ne suffisait pas (CR-32). Lancée par l'écran
    comme les autres étapes, arrêtable, sans délai fixe.
    """
    return [str(dovi_path), "remove", "-i", str(hevc_in), "-o", str(hevc_out)]


def convert_p7_to_p8(rpu_in: Path, rpu_out: Path, dovi_path: Path) -> bool:
    """Convertit un RPU profil 7 vers profil 8 (mode 2 = native to 8.1)."""
    cmd = [str(dovi_path), "convert", "-m", "2", "-i", str(rpu_in),
           "-o", str(rpu_out)]
    try:
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
        return r.returncode == 0 and rpu_out.exists()
    except Exception as e:
        _log.warning("convert_p7_to_p8 failed: %s", e)
        return False


def make_x265_hdr_params(
    master_display: Optional[str] = None,
    max_cll:        Optional[tuple[int, int]] = None,
) -> list[str]:
    """
    Retourne la liste de tokens à passer à -x265-params pour HDR10 propre.
    Convient pour libx265 CPU. À utiliser après extraction RPU.
    """
    params = [
        "hdr10-opt=1",
        "repeat-headers=1",
        "colorprim=bt2020",
        "transfer=smpte2084",
        "colormatrix=bt2020nc",
        "chromaloc=2",
    ]
    if master_display:
        params.append(f"master-display={master_display}")
    if max_cll:
        params.append(f"max-cll={max_cll[0]},{max_cll[1]}")
    return params


def x265_params_string(params: list[str]) -> str:
    """Concatène les tokens en chaîne `key=val:key=val` pour -x265-params."""
    return ":".join(params)

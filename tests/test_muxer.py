"""
tests/test_muxer.py — Tests unitaires de core/muxer.py

Tests sans mkvmerge réel : on mocke subprocess.run pour identify() et on
vérifie la construction des commandes + le parsing de la sortie --gui-mode.
"""
from __future__ import annotations

import json
from pathlib import Path
from unittest import mock

import pytest

from core import muxer
from core.muxer import ExternalTrack, TrackKind


# ─── Fixtures ─────────────────────────────────────────────────────────────────

def _identifier(monkeypatch, path: Path, piste: "muxer.IdentifiedTrack") -> None:
    """Le donneur fictif est vu par mkvmerge : depuis CR-27, une piste que
    mkvmerge ne retrouve pas est refusée au lieu d'être devinée."""
    reel = muxer.identify
    monkeypatch.setattr(muxer, "identify",
                        lambda p: [piste] if p == path else reel(p))


@pytest.fixture
def vf(tmp_path: Path, monkeypatch) -> ExternalTrack:
    """Piste audio VF venant d'un autre release, décalée et étirée (PAL)."""
    _identifier(monkeypatch, tmp_path / "Film.VF.mkv", muxer.IdentifiedTrack(
        tid=1, kind=TrackKind.AUDIO, codec="AC-3", language="fre"))
    return ExternalTrack(
        source_path=tmp_path / "Film.VF.mkv",
        source_tid=1,
        kind=TrackKind.AUDIO,
        language="fre",
        track_name="VF",
        delay_ms=-2450,
        stretch=(24000, 25025),
        is_default=True,
    )


@pytest.fixture
def subs(tmp_path: Path, monkeypatch) -> ExternalTrack:
    """Sous-titres externes, simple décalage."""
    _identifier(monkeypatch, tmp_path / "Film.fr.srt", muxer.IdentifiedTrack(
        tid=0, kind=TrackKind.SUBTITLE, codec="SubRip/SRT", language="fre"))
    return ExternalTrack(
        source_path=tmp_path / "Film.fr.srt",
        source_tid=0,
        kind=TrackKind.SUBTITLE,
        language="fre",
        delay_ms=850,
    )


# ─── Construction de la commande ──────────────────────────────────────────────

def test_command_starts_with_output_then_source(tmp_path: Path, vf: ExternalTrack):
    src = tmp_path / "Film.mkv"
    out = tmp_path / "Film.mux-iris.mkv"
    cmd = muxer.build_mux_command(src, [vf], out)

    assert cmd[0] == "mkvmerge"
    assert "--gui-mode" in cmd
    assert cmd[cmd.index("-o") + 1] == str(out)
    # La source vient avant le donneur
    assert cmd.index(str(src)) < cmd.index(str(vf.source_path))


def test_sync_carries_delay_and_stretch(tmp_path: Path, vf: ExternalTrack):
    cmd = muxer.build_mux_command(tmp_path / "Film.mkv", [vf], tmp_path / "out.mkv")
    assert cmd[cmd.index("--sync") + 1] == "1:-2450,24000/25025"


def test_sync_without_stretch_is_plain_delay(tmp_path: Path, subs: ExternalTrack):
    cmd = muxer.build_mux_command(tmp_path / "Film.mkv", [subs], tmp_path / "out.mkv")
    assert cmd[cmd.index("--sync") + 1] == "0:850"


def test_sync_omitted_when_no_offset(tmp_path: Path, subs: ExternalTrack):
    subs.delay_ms = 0
    cmd = muxer.build_mux_command(tmp_path / "Film.mkv", [subs], tmp_path / "out.mkv")
    assert "--sync" not in cmd


def test_default_flag_always_explicit(tmp_path: Path, subs: ExternalTrack):
    """mkvmerge met le 1er sous-titre en default tout seul : il faut le dire."""
    cmd = muxer.build_mux_command(tmp_path / "Film.mkv", [subs], tmp_path / "out.mkv")
    assert "--default-track-flag" in cmd
    assert cmd[cmd.index("--default-track-flag") + 1] == "0:0"


def test_default_flag_set_when_requested(tmp_path: Path, vf: ExternalTrack):
    cmd = muxer.build_mux_command(tmp_path / "Film.mkv", [vf], tmp_path / "out.mkv")
    assert cmd[cmd.index("--default-track-flag") + 1] == "1:1"


def test_forced_flag_only_when_true(tmp_path: Path, subs: ExternalTrack):
    cmd = muxer.build_mux_command(tmp_path / "Film.mkv", [subs], tmp_path / "out.mkv")
    assert "--forced-display-flag" not in cmd
    subs.is_forced = True
    cmd = muxer.build_mux_command(tmp_path / "Film.mkv", [subs], tmp_path / "out.mkv")
    assert cmd[cmd.index("--forced-display-flag") + 1] == "0:1"


def test_donor_is_limited_to_requested_tracks(tmp_path: Path, vf: ExternalTrack):
    """Sans ces options mkvmerge embarque tout le fichier donneur."""
    cmd = muxer.build_mux_command(tmp_path / "Film.mkv", [vf], tmp_path / "out.mkv")
    assert "--no-video" in cmd
    assert "--no-chapters" in cmd
    assert "--no-global-tags" in cmd
    assert cmd[cmd.index("--audio-tracks") + 1] == "1"
    assert "--no-subtitles" in cmd     # aucun sous-titre demandé chez ce donneur


def test_un_nom_vide_donne_la_langue(tmp_path: Path, subs: ExternalTrack):
    cmd = muxer.build_mux_command(tmp_path / "Film.mkv", [subs], tmp_path / "out.mkv")
    assert cmd[cmd.index("--track-name") + 1] == "0:Français"    # IE-230


# ─── Regroupement par fichier donneur ─────────────────────────────────────────

def test_two_tracks_same_donor_listed_once(tmp_path: Path):
    """Deux pistes du même fichier → un seul bloc, pas deux entrées."""
    donor = tmp_path / "Film.VF.mkv"
    a = ExternalTrack(source_path=donor, source_tid=1, kind=TrackKind.AUDIO,
                      language="fre", delay_ms=-2450)
    b = ExternalTrack(source_path=donor, source_tid=2, kind=TrackKind.SUBTITLE,
                      language="fre", delay_ms=-2450)
    cmd = muxer.build_mux_command(tmp_path / "Film.mkv", [a, b], tmp_path / "out.mkv")

    assert cmd.count(str(donor)) == 1
    assert cmd[cmd.index("--audio-tracks") + 1] == "1"
    assert cmd[cmd.index("--subtitle-tracks") + 1] == "2"
    # Chaque piste garde son propre --sync
    assert cmd.count("--sync") == 2


def test_two_donors_produce_two_blocks(tmp_path: Path, vf: ExternalTrack, subs: ExternalTrack):
    cmd = muxer.build_mux_command(tmp_path / "Film.mkv", [vf, subs], tmp_path / "out.mkv")
    assert cmd.count(str(vf.source_path)) == 1
    assert cmd.count(str(subs.source_path)) == 1
    assert cmd.index(str(vf.source_path)) < cmd.index(str(subs.source_path))
    assert cmd.count("--no-video") == 2


def test_independent_sync_per_track(tmp_path: Path, vf: ExternalTrack, subs: ExternalTrack):
    """Chaque piste porte son décalage, même greffées ensemble."""
    cmd = muxer.build_mux_command(tmp_path / "Film.mkv", [vf, subs], tmp_path / "out.mkv")
    syncs = [cmd[i + 1] for i, a in enumerate(cmd) if a == "--sync"]
    assert syncs == ["1:-2450,24000/25025", "0:850"]


# ─── Garde-fous ───────────────────────────────────────────────────────────────

def test_output_equal_to_source_is_refused(tmp_path: Path, vf: ExternalTrack):
    src = tmp_path / "Film.mkv"
    from core.i18n import texte_erreur
    with pytest.raises(ValueError) as refus:
        muxer.build_mux_command(src, [vf], src)
    assert "identique à la source" in texte_erreur(refus.value)


def test_missing_language_is_refused(tmp_path: Path, vf: ExternalTrack):
    vf.language = ""
    from core.i18n import texte_erreur
    with pytest.raises(ValueError) as refus:
        muxer.build_mux_command(tmp_path / "Film.mkv", [vf], tmp_path / "out.mkv")
    assert "Langue manquante" in texte_erreur(refus.value)


def test_empty_track_list_is_refused(tmp_path: Path):
    from core.i18n import texte_erreur
    with pytest.raises(ValueError) as refus:
        muxer.build_mux_command(tmp_path / "Film.mkv", [], tmp_path / "out.mkv")
    assert "Aucune piste" in texte_erreur(refus.value)


def test_mux_output_path_never_equals_source(tmp_path: Path):
    src = tmp_path / "Film.mkv"
    out = muxer.mux_output_path(src)
    assert out != src
    assert out.name == "Film.mux-iris.mkv"


# ─── identify() ───────────────────────────────────────────────────────────────

_IDENTIFY_JSON = json.dumps({
    "tracks": [
        {"id": 0, "type": "video", "codec": "AVC/H.264",
         "properties": {"language": "und"}},
        {"id": 1, "type": "audio", "codec": "AC-3",
         "properties": {"language": "eng", "track_name": "Original"}},
        {"id": 2, "type": "subtitles", "codec": "SubRip/SRT",
         "properties": {"language": "fre"}},
    ]
})


def _run_ok(stdout: str):
    return mock.Mock(returncode=0, stdout=stdout, stderr="")


def test_identify_skips_video_but_keeps_global_ids(tmp_path: Path):
    """Le tid de l'audio reste 1 : la vidéo compte dans la numérotation."""
    with mock.patch("subprocess.run", return_value=_run_ok(_IDENTIFY_JSON)):
        tracks = muxer.identify(tmp_path / "Film.mkv")

    assert [t.tid for t in tracks] == [1, 2]
    assert [t.kind for t in tracks] == [TrackKind.AUDIO, TrackKind.SUBTITLE]
    assert tracks[0].language == "eng"
    assert tracks[0].track_name == "Original"


def test_identify_returns_empty_on_failure(tmp_path: Path):
    with mock.patch("subprocess.run", return_value=mock.Mock(returncode=2, stdout="", stderr="err")):
        assert muxer.identify(tmp_path / "Film.mkv") == []


def test_identify_returns_empty_on_bad_json(tmp_path: Path):
    with mock.patch("subprocess.run", return_value=_run_ok("pas du json")):
        assert muxer.identify(tmp_path / "Film.mkv") == []


def test_identify_survives_missing_binary(tmp_path: Path):
    with mock.patch("subprocess.run", side_effect=OSError("introuvable")):
        assert muxer.identify(tmp_path / "Film.mkv") == []


# ─── Langue déduite du nom de fichier ─────────────────────────────────────────

@pytest.mark.parametrize("nom,attendu", [
    ("film.fr.srt",               "fre"),
    ("Film.VF.mka",               "fre"),
    ("Le.Film.2019.VOSTFR.srt",   "fre"),
    ("Film.TRUEFRENCH.1080p.mkv", "fre"),
    ("Movie.english.srt",         "eng"),
    ("Movie.eng.forced.srt",      "eng"),
    ("Movie [ITA].ass",           "ita"),
    ("Serie.S01E02.jpn.srt",      "jpn"),
    ("Film.German.srt",           "ger"),
    # Rien de reconnaissable : ne rien inventer
    ("sous-titres.srt",           ""),
    ("film.mkv",                  ""),
    ("Film.2019.1080p.x265.mkv",  ""),
    # Un mot du titre n'est pas une langue (CR-26)
    ("La.Cite.de.la.peur.1994.srt",            ""),
    ("Le.Pont.de.la.Riviere.Kwai.1957.srt",    ""),
    ("It.2017.srt",                            ""),
    ("Paris.en.fete.2019.srt",                 ""),
    ("Parasite.VO.srt",                        ""),    # « VO » ne dit pas laquelle
    ("La.Cite.de.la.peur.1994.fr.srt",         "fre"),
    ("It.2017.it.srt",                         "ita"),
    ("Film.2020.FRENCH.1080p.WEB.srt",         "fre"),
    # Le code ISO qu'écrit un téléchargement OpenSubtitles (CR-51)
    ("Film.123.dut.srt",                       "dut"),
    ("Film.123.chi.srt",                       "chi"),
    ("Film.123.und.srt",                       ""),
])
def test_guess_language(nom: str, attendu: str):
    assert muxer.guess_language(Path(nom)) == attendu


# ─── Extrait de contrôle ──────────────────────────────────────────────────────

def test_timecode_formats_for_split():
    assert muxer.timecode(0)     == "00:00:00"
    assert muxer.timecode(85)    == "00:01:25"
    assert muxer.timecode(7588)  == "02:06:28"
    assert muxer.timecode(-10)   == "00:00:00"


def test_one_window_without_stretch():
    """Un décalage constant vérifié une fois est vérifié partout."""
    assert muxer.sample_windows(7200.0, has_stretch=False) == [1800.0]


def test_window_prefers_a_dialogue_point():
    assert muxer.sample_windows(7200.0, False, first_cue=88.6) == [85.6]


def test_two_windows_with_stretch():
    """La dérive s'accumule : valider le début ne dit rien de la fin."""
    fen = muxer.sample_windows(7200.0, has_stretch=True, first_cue=88.6)
    assert len(fen) == 2
    assert fen[0] < 7200.0 * 0.2 and fen[1] > 7200.0 * 0.8


def test_sample_command_splits_the_output_not_the_inputs(tmp_path: Path,
                                                         vf: ExternalTrack):
    """
    Découper les entrées séparément fausserait le test : chacune se calerait
    sur son propre keyframe. --split agit sur le flux de sortie, après sync.
    """
    src = tmp_path / "Film.mkv"
    out = tmp_path / "extrait.mkv"
    cmd = muxer.build_sample_command(src, [vf], out, starts=[600.0], length=60)

    split = cmd[cmd.index("--split") + 1]
    assert split == "parts:00:10:00-00:11:00"
    # Option globale : elle doit précéder la source et le donneur
    assert cmd.index("--split") < cmd.index(str(src))
    assert cmd.index("--split") < cmd.index(str(vf.source_path))
    # Le sync de la piste reste posé
    assert "--sync" in cmd


def test_sample_command_concatenates_windows(tmp_path: Path, vf: ExternalTrack):
    cmd = muxer.build_sample_command(
        tmp_path / "Film.mkv", [vf], tmp_path / "e.mkv",
        starts=[6447.0, 758.0], length=60)
    # Fenêtres remises dans l'ordre, et jointes par « + » pour un seul fichier
    assert cmd[cmd.index("--split") + 1] == \
        "parts:00:12:38-00:13:38,+01:47:27-01:48:27"


def test_sample_lands_outside_the_film_directory(tmp_path: Path):
    """Ne pas semer des extraits dans la médiathèque de l'utilisateur."""
    out = muxer.sample_output_path(tmp_path / "films" / "Film.mkv")
    assert out.parent != (tmp_path / "films")
    assert out.name == "Film_[extrait].mkv"


# ─── Progression --gui-mode ───────────────────────────────────────────────────

@pytest.mark.parametrize("line,expected", [
    ("#GUI#progress 0%",    0),
    ("#GUI#progress 42%",   42),
    ("#GUI#progress 100%",  100),
    ("  #GUI#progress 7%",  7),
    ("Multiplexing took 0 seconds.", None),
    ("#GUI#error blabla",   None),
    ("", None),
])
def test_parse_progress(line: str, expected):
    assert muxer.parse_progress(line) == expected


def test_parse_error():
    assert muxer.parse_error("#GUI#error The type of file 'x' could not be recognized.") \
        == "The type of file 'x' could not be recognized."
    assert muxer.parse_error("#GUI#progress 50%") is None


# ─── Absorption des pistes externes par l'encodeur ────────────────────────────

def _encode_decision(ext: list[ExternalTrack], *, subs=None):
    """Décision d'encodage HEVC minimale, avec pistes externes greffées."""
    from core.decision import DVAction, FileDecision, VideoAction, VideoDecision

    info = mock.Mock()
    info.path            = Path("/films/film.mkv")
    info.titre           = None
    info.lecture         = info.path
    info.dossier         = info.path.parent
    info.stem_sortie     = info.path.stem
    info.width           = 1920
    info.height          = 1080
    info.largeur_affichee  = 1920
    info.pixels_non_carres = False
    info.sar_impose        = ""
    info.subtitle_tracks = subs if subs is not None else []
    info.duration        = 100.0
    info.hdr10_master_display = ""
    info.hdr10_max_cll        = ""
    info.decodeur             = ""

    video = VideoDecision(
        action=VideoAction.ENCODE_HEVC, reason="test", target_bitrate=2_000_000,
        target_width=1920, target_height=1080,
        dv_action=DVAction.NONE, output_suffix=".hevc-iris",
    )
    return FileDecision(info=info, profile={}, video=video, audio=[],
                        subtitle_indices=[], external_tracks=ext)


def _plat():
    from core.platform import GPU, OS, PlatformProfile
    return PlatformProfile(os=OS.WINDOWS, gpu=GPU.NONE, hwaccel=None,
                           encoder_hevc="libx265", encoder_h264="libx264",
                           encoder_av1="libaom-av1")


def test_encode_absorbs_external_track(vf: ExternalTrack):
    """Encoder un fichier avec pistes externes ne doit pas les perdre."""
    from core.encoder import build_command

    vf.stretch = None          # l'étirement a son propre test
    dec = _encode_decision([vf])
    cmd = build_command(dec, _plat())

    assert cmd.count("-i") == 2, cmd
    assert str(vf.source_path) in cmd
    assert "1:a:0" in cmd, "piste externe non mappée"
    assert "-metadata:s:a:0" in cmd
    assert f"language={vf.language}" in cmd


def test_encode_skips_the_donor_start_on_a_negative_delay(vf: ExternalTrack):
    """
    Un décalage négatif passe par -ss, jamais par un -itsoffset négatif.

    Mesuré : `-itsoffset -2.450` rend négatifs les horodatages du donneur,
    ffmpeg décale alors tout le fichier vers l'avant et la vidéo sort à
    start_time = 2.45 s. Les décodeurs matériels de téléviseur refusent de
    lire un tel fichier, là où mpv et VLC le normalisent en silence.
    """
    from core.encoder import build_command
    vf.stretch  = None
    vf.delay_ms = -2450
    cmd = build_command(_encode_decision([vf]), _plat())
    assert cmd[cmd.index("-ss") + 1] == "2.450"
    # L'option doit précéder le -i qu'elle concerne
    assert cmd.index("-ss") < cmd.index(str(vf.source_path))
    assert "-itsoffset" not in cmd


def test_encode_keeps_itsoffset_on_a_positive_delay(vf: ExternalTrack):
    """Un décalage positif ne crée aucun horodatage négatif : rien à contourner."""
    from core.encoder import build_command
    vf.stretch  = None
    vf.delay_ms = 1800
    cmd = build_command(_encode_decision([vf]), _plat())
    assert cmd[cmd.index("-itsoffset") + 1] == "1.800"
    assert cmd.index("-itsoffset") < cmd.index(str(vf.source_path))
    assert "-ss" not in cmd


def test_encode_leaves_a_zero_delay_alone(vf: ExternalTrack):
    from core.encoder import build_command
    vf.stretch  = None
    vf.delay_ms = 0
    cmd = build_command(_encode_decision([vf]), _plat())
    assert "-ss" not in cmd and "-itsoffset" not in cmd


def test_encode_refuses_stretch(vf: ExternalTrack):
    """-itsoffset ne fait qu'un décalage constant : il faut le dire, pas mentir."""
    from core.encoder import build_command
    vf.stretch = (24000, 25025)
    from core.i18n import texte_erreur
    with pytest.raises(ValueError) as refus:
        build_command(_encode_decision([vf]), _plat())
    assert "étirement" in texte_erreur(refus.value)      # ce que voit l'écran


def test_encode_never_uses_mov_text_in_mkv(subs: ExternalTrack):
    """mov_text n'existe pas en Matroska : ffmpeg refuserait de muxer."""
    from core.encoder import build_command
    subs.codec = "AdvancedSubStationAlpha"      # impose le MKV
    dec = _encode_decision([subs])
    assert dec.output_container == ".mkv"
    cmd = build_command(dec, _plat())
    assert "mov_text" not in cmd
    assert cmd[cmd.index("-c:s") + 1] == "copy"
    assert "+faststart" not in cmd, "faststart est un réglage MP4"


def test_encode_uses_mov_text_in_mp4(subs: ExternalTrack):
    """Un SubRip tient en MP4 : pas de raison de forcer le Matroska."""
    from core.encoder import build_command
    subs.codec = "SubRip/SRT"
    dec = _encode_decision([subs])
    assert dec.output_container == ".mp4"
    cmd = build_command(dec, _plat())
    assert cmd[cmd.index("-c:s") + 1] == "mov_text"
    assert "+faststart" in cmd


# ─── Choix du conteneur ───────────────────────────────────────────────────────

@pytest.mark.parametrize("codec,attendu", [
    # Ce que le MP4 ne sait pas porter
    ("AdvancedSubStationAlpha", True),
    ("ass",                     True),
    ("HDMV PGS",                True),
    ("VobSub",                  True),
    ("TrueHD Atmos",            True),
    ("DTS-HD Master Audio",     True),
    # Ce qu'il porte très bien
    ("SubRip/SRT",              False),
    ("subrip",                  False),
    ("E-AC-3",                  False),
    ("AAC",                     False),
    ("",                        False),
])
def test_external_codec_decides_the_container(codec: str, attendu: bool):
    ext = ExternalTrack(source_path=Path("/films/x.mka"), source_tid=0,
                        kind=TrackKind.SUBTITLE, codec=codec, language="fre")
    assert _encode_decision([ext]).needs_mkv is attendu


def test_lossless_audio_kept_forces_mkv():
    """Une piste sans perte recopiée telle quelle ne tient pas en MP4."""
    from core.decision import AudioAction, AudioDecision

    dec = _encode_decision([])
    piste = mock.Mock()
    piste.is_lossless = True
    dec.audio = [AudioDecision(track=piste, action=AudioAction.COPY,
                               reason="test", output_codec="copy",
                               output_bitrate=0)]
    assert dec.needs_mkv is True

    # Transcodée, elle ne contraint plus rien
    dec.audio[0].action = AudioAction.TRANSCODE
    assert dec.needs_mkv is False


def _sub(index: int, codec: str, image: bool):
    st = mock.Mock()
    st.index          = index
    st.codec          = codec
    st.is_image_based = image
    return st


def test_image_subs_force_mkv():
    dec = _encode_decision([], subs=[_sub(0, "dvd_subtitle", True)])
    dec.subtitle_indices = None            # on garde tout
    assert dec.output_container == ".mkv"


def test_deselecting_image_subs_frees_the_container():
    """
    Écarter la seule piste image doit libérer le MP4.

    Le critère porte sur les pistes conservées : consulter le drapeau global
    du fichier rendait la désélection sans effet.
    """
    subs = [_sub(0, "subrip", False), _sub(1, "dvd_subtitle", True)]
    dec = _encode_decision([], subs=subs)

    dec.subtitle_indices = None            # tout gardé → le DVD impose le MKV
    assert dec.output_container == ".mkv"

    dec.subtitle_indices = [0]             # seul le SubRip reste
    assert dec.output_container == ".mp4"

    dec.subtitle_indices = []              # plus aucun sous-titre
    assert dec.output_container == ".mp4"


def test_deselected_image_subs_do_not_force_copy():
    """Le codec de sous-titres suit le conteneur réel, pas le fichier source."""
    from core.encoder import build_command
    dec = _encode_decision([], subs=[_sub(0, "subrip", False),
                                     _sub(1, "dvd_subtitle", True)])
    dec.subtitle_indices = [0]
    cmd = build_command(dec, _plat())
    assert cmd[cmd.index("-c:s") + 1] == "mov_text"


# ─── Intégration avec FileDecision ────────────────────────────────────────────

def test_skip_with_external_track_gets_a_distinct_name():
    """SKIP n'a pas de suffixe de codec : sans .mux-iris, la sortie écraserait
    la source quand le conteneur ne change pas."""
    from core.decision import FileDecision, VideoAction, VideoDecision

    info = mock.Mock()
    info.path            = Path("/films/Film.mp4")
    info.titre           = None
    info.lecture         = info.path
    info.dossier         = info.path.parent
    info.stem_sortie     = info.path.stem
    info.width           = 1920
    info.height          = 1080
    info.subtitle_tracks = []

    video = VideoDecision(
        action=VideoAction.SKIP, reason="déjà encodé", target_bitrate=0,
        target_width=1920, target_height=1080,
        dv_action=mock.Mock(), output_suffix="",
    )
    dec = FileDecision(info=info, profile={}, video=video)
    dec.external_tracks = [ExternalTrack(
        source_path=Path("/films/Film.fr.srt"), source_tid=0,
        kind=TrackKind.SUBTITLE, codec="SubRip/SRT", language="fre",
    )]

    # Un SubRip ne force pas le MKV d'un encodage ; mais ce SKIP est un mux, et
    # mkvmerge n'écrit que du Matroska : le nom annoncé est celui qu'il écrit
    # (CR-15 — ce test verrouillait un `.mux-iris.mp4` qu'aucun chemin n'écrit).
    from core.muxer import mux_output_path
    assert dec.output_container == ".mp4"
    assert dec.output_path.name == "Film.mux-iris.mkv"
    assert dec.output_path == mux_output_path(info.path)
    assert dec.output_path != info.path


# ─── Mux préalable à un encodage ──────────────────────────────────────────────

def test_needs_premux_only_on_stretch(vf: ExternalTrack):
    vf.stretch = None
    vf.delay_ms = -2450
    assert not muxer.needs_premux([vf])
    vf.stretch = (24000, 25025)
    assert muxer.needs_premux([vf])


def test_needs_premux_on_empty_list():
    assert not muxer.needs_premux([])


def test_premux_output_is_an_intermediate_in_the_output_folder(tmp_path: Path):
    """CR-28 : à côté de la sortie, pas dans le temp du disque système ; sous
    un nom d'intermédiaire, que le scan reconnaît (CR-11)."""
    from core.scanner import deja_produit, est_intermediaire
    source = tmp_path / "films" / "Film.mkv"
    sortie = tmp_path / "sorties"
    out    = muxer.premux_output_path(source, sortie)
    assert out.parent == sortie
    assert out.suffix == ".mkv"
    assert est_intermediaire(out.stem) and deja_produit(out.stem)


def test_encode_reads_the_premuxed_file(vf: ExternalTrack):
    """
    Après un mux préalable, ffmpeg lit l'intermédiaire — mais la sortie
    continue de suivre la source, dont dépend son nom et son dossier.
    """
    from core.encoder import build_command
    dec = _encode_decision([])                  # pistes déjà absorbées
    intermediaire = Path("/tmp/Film_[premux].mkv")
    dec.encode_source = intermediaire
    cmd = build_command(dec, _plat())
    assert cmd[cmd.index("-i") + 1] == str(intermediaire)
    assert str(dec.output_path.parent) == str(dec.info.path.parent)
    assert "premux" not in dec.output_path.name


def test_encode_without_premux_reads_the_source():
    from core.encoder import build_command
    dec = _encode_decision([])
    assert dec.encode_source is None
    cmd = build_command(dec, _plat())
    assert cmd[cmd.index("-i") + 1] == str(dec.info.path)


def test_la_commande_affichee_est_repliee():
    """UX-26 : les chemins complets faisaient l'essentiel de la commande."""
    from pathlib import Path
    from tui.screens.mux_run import commande_courte
    src = str(Path("D:/Films/Heat/Heat.mkv").resolve())
    cmd = ["mkvmerge", "-o", src.replace("Heat.mkv", "Heat.mux-iris.mkv"),
           "--track-name", "0:VF / AC3", src]
    assert commande_courte(cmd) == ("mkvmerge -o Heat.mux-iris.mkv "
                                    "--track-name 0:VF / AC3 Heat.mkv")


# ─── Noms de piste proposés (L-77, IE-113) ───────────────────────────────────

def test_les_noms_proposes_suivent_la_langue_de_la_piste():
    """Écrits dans le fichier, ils dépendent de la piste, jamais de la langue
    de l'interface : une piste anglaise ne se voit pas proposer « VF »."""
    from core.muxer import noms_proposes
    fr = noms_proposes("fre")
    assert {"VF", "VOSTFR", "Forcés", "Commentaires"} <= set(fr)
    assert noms_proposes("fra") == fr                     # même français
    en = noms_proposes("eng")
    assert {"English", "Forced", "Commentary", "SDH"} <= set(en)
    assert not {"VF", "VOSTFR", "Forcés"} & set(en)
    assert set(noms_proposes("ger")) == {"Forced", "SDH"}  # sans liste propre
    assert set(noms_proposes("")) == {"Forced", "SDH"}


def test_le_recalage_tire_ses_noms_de_la_langue_de_la_piste():
    """Plus de liste figée dans l'écran (`_NAMES`)."""
    import inspect
    from tui.screens import sync
    assert not hasattr(sync, "_NAMES")
    assert "noms_proposes" in inspect.getsource(sync)

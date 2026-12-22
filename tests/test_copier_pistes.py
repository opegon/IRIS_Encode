"""
tests/test_copier_pistes.py — `copier_pistes` : toutes les pistes gardées,
l'audio en AAC (Video Basic, IE-208, IE-229).

Toutes les langues gardées, l'audio déjà en AAC recopié et le reste converti
en AAC, sans piste de secours ; aucun sous-titre converti (ni ASS → SRT, ni OCR), les PGS doublés
gardés ; le conteneur suit sa règle. Le choix par fichier reste prioritaire.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from core import decision, ocr
from core.decision import AudioAction, ass_converti, decide, ocr_prevu
from core.profiles import Profile
from core.scanner import AudioTrack, SubtitleTrack, VideoInfo


def _profil(copier: bool = True) -> Profile:
    return Profile(id="video_basic", data={
        "bitrate_720p_kbps": 1500, "bitrate_1080p_kbps": 2000, "keep_4k": False,
        "audio_languages": ["fre", "eng"], "subtitle_languages": ["fre", "eng"],
        "audio_aac_fallback": True, "ass_to_srt": True,
        "audio_copy_compatible": True, "copier_pistes": copier,
    })


def _info(tmp_path: Path) -> VideoInfo:
    audio = [
        AudioTrack(index=0, codec="dts", channels=6, language="jpn", title="",
                   bitrate=3_000_000, profile="DTS-HD MA"),
        AudioTrack(index=1, codec="truehd", channels=8, language="eng", title="",
                   bitrate=4_000_000),
        AudioTrack(index=2, codec="aac", channels=2, language="fre", title="",
                   bitrate=192_000),
    ]
    sous_titres = [
        SubtitleTrack(index=0, codec="ass", language="fre", title="Dialogues"),
        SubtitleTrack(index=1, codec="hdmv_pgs_subtitle", language="eng"),
        SubtitleTrack(index=2, codec="subrip", language="eng"),
        SubtitleTrack(index=3, codec="subrip", language="ita"),
    ]
    p = tmp_path / "Film.mkv"
    p.write_bytes(b"")
    return VideoInfo(path=p, width=1920, height=1080, bitrate=8_000_000,
                     codec="h264", duration=3600.0, frame_count=0, dv_profile=None,
                     audio_tracks=audio, subtitle_tracks=sous_titres)


def test_toutes_les_langues_gardees(tmp_path):
    dec = decide(_info(tmp_path), _profil())
    assert all(ad.action != AudioAction.EXCLUDE for ad in dec.audio)
    assert dec.subtitle_indices is None or sorted(dec.subtitle_indices) == [0, 1, 2, 3]


def _convertie(codec: str, canaux: int, debit: int, **reglages):
    profil = _profil()
    profil.data.update(reglages)
    piste = AudioTrack(index=0, codec=codec, channels=canaux, language="fre",
                       title="", bitrate=debit)
    return decision.decide_codec_audio(piste, profil, "test")


def test_seul_l_aac_est_recopié(tmp_path):
    dec = decide(_info(tmp_path), _profil())
    assert [(ad.action, ad.output_codec) for ad in dec.audio] == [
        (AudioAction.TRANSCODE, "aac"), (AudioAction.TRANSCODE, "aac"),
        (AudioAction.COPY, "copy")]


@pytest.mark.parametrize("codec, canaux, debit, attendu", [
    ("mp3",  2,   128_000, 128_000),    # la source, plus basse que le forfait
    ("ac3",  2,   256_000, 192_000),    # le forfait stéréo
    ("mp3",  1,    48_000,  48_000),
    ("mp3",  1,   128_000,  64_000),
    ("ac3",  6,   384_000, 384_000),
    ("dts",  6, 1_509_000, 448_000),
    ("eac3", 8, 1_024_000, 640_000),
    ("flac", 2,         0, 192_000),    # débit inconnu : le forfait
])
def test_débit_au_forfait_sans_dépasser_la_source(codec, canaux, debit, attendu):
    ad = _convertie(codec, canaux, debit)
    assert (ad.output_codec, ad.output_bitrate) == ("aac", attendu)


def test_le_forfait_suit_le_profil():
    assert _convertie("ac3", 2, 256_000, audio_stereo_kbps=128).output_bitrate == 128_000


def test_les_canaux_sont_gardés_et_déclarés():
    """Un AC3 ou un DTS est en « 5.1(side) » : sans `-ac 6`, l'AAC sort avec une
    disposition que ffprobe ne sait pas dire (mesuré, ffmpeg 8.1)."""
    from core.encoder import audio_args
    args = audio_args([_convertie("ac3", 6, 448_000)])
    assert args[args.index("-ac:a:0") + 1] == "6"
    assert "-ac:a:0" not in audio_args([_convertie("mp3", 2, 128_000)])


def test_une_vidéo_au_bon_débit_est_remuxée_pour_son_audio(tmp_path):
    info = _info(tmp_path)
    info.codec, info.bitrate, info.subtitle_tracks = "hevc", 1_500_000, []
    info.audio_tracks = [info.audio_tracks[2]]
    assert decide(info, _profil()).video.action == decision.VideoAction.SKIP
    info.audio_tracks[0].codec = "mp3"
    assert decide(info, _profil()).video.action == decision.VideoAction.REMUX


def test_aucun_secours_aac(tmp_path):
    dec = decide(_info(tmp_path), _profil())
    assert all(ad.secours is None for ad in dec.audio)


def test_aucune_conversion_de_sous_titres(tmp_path, monkeypatch):
    monkeypatch.setattr(ocr, "_seconv", Path("seconv.exe"))
    info = _info(tmp_path)
    dec = decide(info, _profil())
    assert not ass_converti(dec, info.subtitle_tracks[0])
    assert not ocr_prevu(dec, info.subtitle_tracks[1])
    # Contre-épreuve : sans la clé, les deux règles s'appliquent.
    sans = decide(info, _profil(copier=False))
    assert ass_converti(sans, info.subtitle_tracks[0])
    assert ocr_prevu(sans, info.subtitle_tracks[1])


def test_pgs_doubles_gardes(tmp_path):
    dec = decide(_info(tmp_path), _profil())
    assert dec.subtitle_indices is None or 1 in dec.subtitle_indices


def test_conteneur_mkv(tmp_path):
    assert decide(_info(tmp_path), _profil()).output_container == ".mkv"


def test_greffe_sans_perte_convertie_reste_en_mp4(tmp_path):
    """Une TrueHD greffée est convertie comme celles de la source : le MP4 la
    porte."""
    from core.muxer import ExternalTrack, TrackKind
    info = _info(tmp_path)
    info.audio_tracks = [info.audio_tracks[2]]          # AAC seule
    info.subtitle_tracks = [info.subtitle_tracks[2]]    # SRT seul
    dec = decide(info, _profil())
    ext = ExternalTrack(source_path=tmp_path / "vf.mka", source_tid=0,
                        kind=TrackKind.AUDIO, codec="TrueHD", language="fre")
    assert dec.output_container == ".mp4"
    dec.external_tracks = [ext]
    assert dec.output_container == ".mp4"


@pytest.mark.parametrize("valeur", [True, False])
def test_formulaire_aller_retour(valeur):
    import asyncio

    from textual.app import App
    from textual.widgets import Static

    from tui.widgets.profile_form import ProfileForm

    class _App(App):
        def compose(self):
            yield ProfileForm()

    async def _run():
        app = _App()
        async with app.run_test(size=(160, 60)) as pilot:
            form = app.query_one(ProfileForm)
            form.load("p", {"copier_pistes": valeur})
            await pilot.pause(0.2)
            return form.dump(), str(app.query_one("#cons-pistes", Static).render())

    from core.i18n import _
    attendu = _("All audio and subtitle tracks are kept, whatever their "
                "language. Audio that is not AAC is converted to AAC, same "
                "channels, at the bitrates above but never over the source's. "
                "Subtitles are not converted. Overrides the other track "
                "settings.")
    sortie, consequence = asyncio.run(_run())
    assert sortie["copier_pistes"] is valeur
    # Dans la langue chargée (un test précédent peut avoir mis le français).
    assert (attendu in consequence) is valeur


def test_choix_par_fichier_l_emporte(tmp_path):
    dec = decide(_info(tmp_path), _profil(), override_audio=[2],
                 override_subtitles=[3])
    assert [ad.action for ad in dec.audio][:2] == [AudioAction.EXCLUDE] * 2
    assert dec.subtitle_indices == [3]

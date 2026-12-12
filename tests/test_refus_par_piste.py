"""
tests/test_refus_par_piste.py — Le refus d'une mesure reste sur sa piste (lot 1+3).

L'écran de recalage ne gardait qu'un candidat et qu'une série de plages pour
tout l'écran : mesurer une deuxième piste effaçait le refus de la première, F
forçait le candidat de la dernière piste mesurée quel que soit le curseur, et
P recalait une piste sur les plages d'un autre fichier donneur (F6, constaté
par un test sur la 0.9.3.30). Le bandeau, lui, proposait toujours F, même
quand le candidat valait 0 par défaut (F3) ou que le guide conseillait C ou R
(F4, F5).
"""
from __future__ import annotations

from types import SimpleNamespace

from core import sync
from core.muxer import ExternalTrack, SyncOrigin, TrackKind
from core.sync import Cause, Segment, SyncResult
from tui.common import touche
from tui.screens.sync import SyncScreen, message_refus, recours


# ─── Résultats types ──────────────────────────────────────────────────────────

def _correle(candidat: int = 260, *, n: int = 500, parole: float = 0.4,
             plages: list[Segment] | None = None) -> SyncResult:
    """Refus après corrélation : `floor` est renseigné."""
    return SyncResult(0, None, 0.12, False, "x", best_delay_ms=candidat,
                      floor=0.25, n_events=n, speech_ratio=parole,
                      segments=plages or [])


def _rien() -> SyncResult:
    """Refus avant toute corrélation (sous-titre image, vidéo muette…)."""
    return SyncResult(0, None, 0.0, False, "no readable subtitle line")


_PLAGES = [Segment(0, 1800, 2000, 0.8), Segment(1800, 3600, 3000, 0.8)]


# ─── Cause d'un refus ─────────────────────────────────────────────────────────

def test_chaque_refus_a_sa_cause():
    assert _correle(plages=_PLAGES).cause == Cause.MONTAGE
    assert _correle(n=12).cause == Cause.PEU_DE_REPLIQUES
    assert _correle(parole=0.72).cause == Cause.SATURATION
    assert _correle(parole=0.02).cause == Cause.PEU_DE_PAROLE
    assert _correle().cause == Cause.SANS_ALIGNEMENT
    assert _rien().cause == Cause.RIEN_A_MESURER
    ancre = SyncResult(0, None, 0.0, False, "x", floor=0.1, anchor_mismatch=True)
    assert ancre.cause == Cause.DESACCORD_REPERE
    assert SyncResult(260, None, 0.9, True, floor=0.25).cause is None


def test_un_refus_sans_correlation_n_a_pas_de_candidat():
    assert _correle().candidat_utile
    assert not _rien().candidat_utile
    # Le compte rendu n'affiche plus « meilleur candidat +0 ms » comme une mesure
    assert "+0" not in _rien().report()
    assert len(_rien().report().splitlines()) == 1


def test_le_desaccord_avec_le_point_de_repere_est_marque():
    """Seul ce refus-là porte le drapeau : rien d'autre ne le distingue."""
    import inspect
    src = inspect.getsource(sync.measure_with_anchor)
    assert "anchor_mismatch=True" in src


# ─── Recours proposé selon la cause ───────────────────────────────────────────

def _piste(nom: str, kind=TrackKind.AUDIO, mesure=None, tmp=None) -> ExternalTrack:
    t = ExternalTrack(source_path=tmp / nom, source_tid=1, kind=kind,
                      language="fre")
    t.mesure = mesure
    return t


def test_le_recours_suit_la_cause(tmp_path):
    def rec(res, kind=TrackKind.AUDIO):
        return recours(_piste("d.mkv", kind, res, tmp_path))

    assert touche("p") in rec(_correle(plages=_PLAGES))
    assert touche("c") in rec(_correle(n=12), TrackKind.SUBTITLE)
    assert touche("v") in rec(_correle(parole=0.02))
    assert "+260" in rec(_correle(parole=0.72)) and touche("f") in rec(_correle(parole=0.72))
    # Rien de corrélé : F n'est pas proposé
    assert touche("f") not in rec(_rien()) and "+0" not in rec(_rien())
    # Sans alignement, un sous-titre se voit proposer le point de repère
    assert touche("r") in rec(_correle(), TrackKind.SUBTITLE)
    assert touche("r") not in rec(_correle())


def test_le_message_de_refus_tient_en_trois_lignes(tmp_path):
    """Le bandeau a trois lignes de message : le recours ne doit pas tomber."""
    for res in (_correle(), _correle(plages=_PLAGES), _correle(n=12), _rien()):
        t = _piste("d.mkv", mesure=res, tmp=tmp_path)
        lignes = message_refus(t).splitlines()
        assert len(lignes) <= 3 and lignes[-1] == recours(t)


# ─── L'état du refus appartient à la piste ────────────────────────────────────

def test_seule_une_piste_a_0_ms_est_en_refus_en_attente(tmp_path):
    t = _piste("d.mkv", mesure=_correle(), tmp=tmp_path)
    assert t.refus_en_attente
    t.sync_origin = SyncOrigin.MANUAL
    assert not t.refus_en_attente


class _Bandeau:
    def __init__(self):
        self.texte = ""

    def update(self, texte):
        self.texte = texte


def _ecran(pistes, curseur=0, tmp=None):
    class _Faux(SyncScreen):
        app = SimpleNamespace(bell=lambda: None)

        def __init__(self):
            self._tracks = pistes
            self._measuring = False
            self._field_idx = 0
            self._hint_override = ""
            self._message_piste = None
            self.curseur = curseur
            self.bandeau = _Bandeau()
            self._decision = SimpleNamespace(
                dossier_sortie=tmp, info=SimpleNamespace(path=tmp / "Film.mkv"))

        def _current(self):                    return self.curseur
        def query_one(self, *_a, **_k):        return self.bandeau
        def _show_bar(self, *a, **k):          pass
        def _refresh_row(self, i):             pass
        def _update_status(self):              pass
        def _set_origin_cell(self, *a):        pass

    return _Faux()


def test_mesurer_une_autre_piste_n_efface_pas_le_refus(tmp_path):
    vf = _piste("vf.mkv", tmp=tmp_path)
    vo = _piste("vo.mkv", tmp=tmp_path)
    e = _ecran([vf, vo], curseur=0, tmp=tmp_path)
    e._apply_measure(vf, _correle(260))
    e._apply_measure(vo, SyncResult(-40, None, 0.9, True, floor=0.25,
                                    cross_checked=True))
    assert vf.refus_en_attente and vf.mesure.best_delay_ms == 260
    # Le curseur sur la VF : le bandeau y montre son refus et son recours
    e._refresh_hint()
    assert "+260" in e.bandeau.texte


def test_f_force_le_candidat_de_la_piste_sous_le_curseur(tmp_path):
    vf = _piste("vf.mkv", mesure=_correle(260), tmp=tmp_path)
    vo = _piste("vo.mkv", mesure=_correle(900), tmp=tmp_path)
    e = _ecran([vf, vo], curseur=0, tmp=tmp_path)
    e.action_apply_candidate()
    assert vf.delay_ms == 260 and vf.sync_origin == SyncOrigin.MANUAL
    assert vo.delay_ms == 0 and vo.refus_en_attente


def test_f_ne_force_pas_un_candidat_par_defaut(tmp_path):
    st = _piste("st.sup", TrackKind.SUBTITLE, _rien(), tmp_path)
    e = _ecran([st], tmp=tmp_path)
    e.action_apply_candidate()
    assert st.delay_ms == 0 and st.refus_en_attente
    assert touche("c") in e._hint_override


def test_le_message_d_une_piste_ne_s_affiche_que_sur_elle(tmp_path):
    vf = _piste("vf.mkv", tmp=tmp_path)
    st = _piste("st.srt", TrackKind.SUBTITLE, _correle(n=12), tmp_path)
    e = _ecran([vf, st], curseur=0, tmp=tmp_path)
    e._set_hint("compte rendu de la VF", piste=vf)
    assert "compte rendu de la VF" in e.bandeau.texte
    e.curseur = 1
    e._refresh_hint()
    assert "compte rendu de la VF" not in e.bandeau.texte
    assert recours(st) in e.bandeau.texte


# ─── Plages : celles du même donneur, et de lui seul (F6, F7) ────────────────

def _srt(chemin):
    chemin.write_text("1\n00:00:10,000 --> 00:00:11,000\nBonjour\n",
                      encoding="utf-8")
    return chemin


def test_p_refuse_les_plages_d_un_autre_donneur(tmp_path):
    """F6 : sur la 0.9.3.30, ce .srt sortait décalé de +2000 ms."""
    srt = _srt(tmp_path / "autre_film.fr.srt")
    audio_a = _piste("donneur_A.mkv", mesure=_correle(plages=_PLAGES), tmp=tmp_path)
    st_b = ExternalTrack(source_path=srt, source_tid=0,
                         kind=TrackKind.SUBTITLE, language="fre")
    e = _ecran([audio_a, st_b], curseur=1, tmp=tmp_path)
    e.action_apply_segments()
    assert st_b.source_path == srt and st_b.donneur is None
    assert "donneur_A.mkv" in e._hint_override


def test_p_applique_au_sous_titre_les_plages_de_l_audio_du_meme_donneur(tmp_path):
    """Même après une mesure refusée du sous-titre (F7), et même une fois
    l'audio refaite sur ses plages, qui a changé de fichier."""
    donneur = tmp_path / "donneur_A.mkv"
    audio_a = _piste("donneur_A.mkv", mesure=_correle(plages=_PLAGES), tmp=tmp_path)
    audio_a.source_path, audio_a.donneur = tmp_path / "A.iris_recale.mka", donneur
    st_a = _piste("donneur_A.mkv", TrackKind.SUBTITLE, _correle(n=12), tmp_path)
    extrait = _srt(tmp_path / "extrait.srt")
    e = _ecran([audio_a, st_a], curseur=1, tmp=tmp_path)
    e._en_texte = lambda t, suite, direct=(".srt",): suite(extrait)
    e.action_apply_segments()
    assert st_a.donneur == donneur and st_a.source_path != donneur
    assert sync.read_cues(st_a.source_path) == [(12.0, 13.0)]
    assert st_a.sync_origin == SyncOrigin.MEASURED


def test_p_ne_refait_pas_une_piste_deja_recalee_sur_ses_plages(tmp_path):
    audio_a = _piste("A.iris_recale.mka", mesure=_correle(plages=_PLAGES),
                     tmp=tmp_path)
    audio_a.donneur = tmp_path / "donneur_A.mkv"
    e = _ecran([audio_a], tmp=tmp_path)
    e.action_apply_segments()
    assert audio_a.source_path.name == "A.iris_recale.mka" and not e._measuring


def test_g_montre_les_plages_du_meme_donneur(tmp_path):
    audio_a = _piste("donneur_A.mkv", mesure=_correle(plages=_PLAGES), tmp=tmp_path)
    st_a = _piste("donneur_A.mkv", TrackKind.SUBTITLE, None, tmp_path)
    st_b = _piste("autre.mkv", TrackKind.SUBTITLE, None, tmp_path)
    e = _ecran([audio_a, st_a, st_b], tmp=tmp_path)
    assert e._plages(st_a) == (audio_a, _PLAGES)
    assert e._plages(st_b) is None


# ─── La confirmation de sortie cite le refus ──────────────────────────────────

def test_la_confirmation_de_sortie_signale_la_mesure_refusee(tmp_path):
    from tui.common import confirmer_greffes
    vf = _piste("vf.mkv", mesure=_correle(), tmp=tmp_path)
    vu: list = []
    app = SimpleNamespace(push_screen=lambda ecran, rappel=None: vu.append(ecran))
    confirmer_greffes(app, [SimpleNamespace(external_tracks=[vf])], lambda: None)
    from core.i18n import _
    assert _("measurement refused") in str(vu[0]._body)

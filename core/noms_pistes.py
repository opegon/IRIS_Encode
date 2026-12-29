"""
core/noms_pistes.py — Le nom écrit sur une piste qui n'en a pas (IE-230).

Un nom présent est toujours gardé. À défaut, le nom ne dit que ce que le fichier
déclare : langue, codec, canaux, « forcé ». VFF, VFQ ou VFI n'y sont pas : rien
dans une piste ne le dit, ce serait deviner.

Le nom est une donnée du fichier, pas un texte de l'interface : écrit dans la
langue de la piste, il ne suit jamais la langue de l'application (même règle que
`muxer.noms_proposes`).
"""
from __future__ import annotations

from .scanner import channel_layout_label, normalize_language

# Code ISO 639-2 bibliographique → la langue, nommée dans cette langue.
_LANGUES: dict[str, str] = {
    "ara": "العربية", "bul": "Български", "cat": "Català", "chi": "中文",
    "cze": "Čeština", "dan": "Dansk", "dut": "Nederlands", "eng": "English",
    "est": "Eesti", "fin": "Suomi", "fre": "Français", "ger": "Deutsch",
    "gre": "Ελληνικά", "heb": "עברית", "hin": "हिन्दी", "hrv": "Hrvatski",
    "hun": "Magyar", "ice": "Íslenska", "ind": "Bahasa Indonesia",
    "ita": "Italiano", "jpn": "日本語", "kor": "한국어", "lav": "Latviešu",
    "lit": "Lietuvių", "may": "Bahasa Melayu", "nor": "Norsk",
    "nob": "Norsk bokmål", "per": "فارسی", "pol": "Polski", "por": "Português",
    "rum": "Română", "rus": "Русский", "slo": "Slovenčina",
    "slv": "Slovenščina", "spa": "Español", "srp": "Српски", "swe": "Svenska",
    "tam": "தமிழ்", "tel": "తెలుగు", "tha": "ไทย", "tur": "Türkçe",
    "ukr": "Українська", "vie": "Tiếng Việt",
}
_SANS_LANGUE = frozenset({"", "und", "mis", "zxx"})

# Début du nom de codec, tel que ffprobe (« eac3 ») ou mkvmerge (« E-AC-3 »)
# le rend → son étiquette. Le premier qui convient l'emporte.
_CODECS: tuple[tuple[str, str], ...] = (
    ("e-ac-3", "E-AC3"), ("eac3", "E-AC3"), ("ac-3", "AC3"), ("ac3", "AC3"),
    ("truehd", "TrueHD"), ("dts-hd ma", "DTS-HD MA"), ("dts-hd h", "DTS-HD HR"),
    ("dts", "DTS"), ("aac", "AAC"), ("flac", "FLAC"), ("pcm", "PCM"),
    ("opus", "Opus"), ("vorbis", "Vorbis"),
)


def _langue(code: str) -> str:
    code = normalize_language(code)
    return "" if code in _SANS_LANGUE else _LANGUES.get(code, code.upper())


def _codec(codec: str, profil: str) -> str:
    # ffprobe nomme `dts` toute la famille : la variante est dans le profil.
    lu = (profil if codec.lower() == "dts" and profil else codec).lower()
    return next((nom for debut, nom in _CODECS if lu.startswith(debut)),
                codec.upper())


def nom_audio(langue: str, codec: str, canaux: int, profil: str = "") -> str:
    """« Français – E-AC3 5.1 »."""
    format_ = _codec(codec, profil)
    if canaux:
        format_ += f" {channel_layout_label(canaux)}"
    return " – ".join(mot for mot in (_langue(langue), format_) if mot)


def nom_sous_titre(langue: str, force: bool) -> str:
    """« Français », « Français – Forcés » ; vide si le fichier n'en dit rien."""
    mention = ""
    if force:
        mention = "Forcés" if normalize_language(langue) == "fre" else "Forced"
    return " – ".join(mot for mot in (_langue(langue), mention) if mot)

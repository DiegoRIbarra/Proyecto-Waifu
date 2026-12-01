"""Entonación expresiva para la voz de las asistentes.

Edge TTS no permite estilos emocionales con SSML personalizado, pero sí ajustar
velocidad (rate), tono (pitch) y volumen de cada fragmento. Para que la voz no
suene plana, dividimos la respuesta en oraciones, detectamos la intención de
cada una (pregunta, entusiasmo, énfasis, empatía o dato) y le damos una
prosodia distinta. Cada fragmento lleva además un gesto para el avatar, de modo
que la cara acompaña al tono (inclina la cabeza al preguntar, asiente al
remarcar algo importante, etc.).
"""

import re
import unicodedata
from dataclasses import asdict, dataclass


MAX_SEGMENTS = 10

# (velocidad %, tono Hz, volumen %) que se suman a la voz base de cada asistente.
TONES: dict[str, tuple[int, int, int]] = {
    "neutral": (0, 0, 0),
    "pregunta": (-2, 8, 0),
    "entusiasmo": (6, 12, 5),
    "enfasis": (-6, -3, 8),
    "empatia": (-8, -6, -5),
    "dato": (-5, 0, 0),
}

# Gesto del avatar LivLiv y peso de la sonrisa para cada tono.
GESTURES: dict[str, tuple[str | None, float]] = {
    "neutral": (None, 0.5),
    "pregunta": ("tilt", 0.6),
    "entusiasmo": ("hop", 1.0),
    "enfasis": ("nod", 0.3),
    "empatia": (None, 0.15),
    "dato": ("nod", 0.4),
}

_ABBREVIATIONS = {
    "dr", "dra", "mtro", "mtra", "ing", "lic", "av", "km", "núm", "num", "tel",
    "ext", "col", "c.p", "p.ej", "etc", "sr", "sra", "a.m", "p.m", "m.c", "m.i",
}
_SENTENCE_END = re.compile(r"(?<=[.!?…])\s+")
_EMPATHY = re.compile(
    r"\b(?:lo siento|lamento|lamentablemente|desafortunadamente|no puedo|no encontre|"
    r"no tengo|no cuento|no esta disponible|no dispongo|disculpa|perdon)\b"
)
_EMPHASIS = re.compile(
    r"\b(?:importante|recuerda|no olvides|atencion|ojo|obligatorio|indispensable|"
    r"debes|asegurate|toma en cuenta|fecha limite|requisito)\b"
)
_ENTHUSIASM = re.compile(
    r"^(?:hola|claro|con gusto|excelente|genial|perfecto|que bien|bienvenid\w*|felicidades|buenas noticias)\b"
)
_DATA = re.compile(r"\$\s?\d|\d{1,3}(?:[.,]\d{3})+|\b\d+\s?(?:%|mxn|pesos|horas|dias|cuatrimestres)\b|\b20\d\d\b")


@dataclass(frozen=True)
class Segment:
    text: str
    tone: str
    rate: str
    pitch: str
    volume: str
    gesture: str | None
    smile: float


def _plain(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(character for character in decomposed if not unicodedata.combining(character))


def split_sentences(text: str) -> list[str]:
    """Divide en oraciones sin cortar abreviaturas como "Dr." o "Av."."""
    pieces = [piece.strip() for piece in _SENTENCE_END.split(text.strip()) if piece.strip()]
    sentences: list[str] = []
    for piece in pieces:
        if sentences:
            last_word = sentences[-1].rsplit(" ", 1)[-1].rstrip(".").lower()
            if last_word in _ABBREVIATIONS:
                sentences[-1] = f"{sentences[-1]} {piece}"
                continue
        sentences.append(piece)
    return sentences


def classify(sentence: str) -> str:
    plain = _plain(sentence).strip()
    if _EMPATHY.search(plain):
        return "empatia"
    if sentence.rstrip().endswith("?") or plain.startswith("¿"):
        return "pregunta"
    if sentence.rstrip().endswith("!") or plain.startswith("¡") or _ENTHUSIASM.search(plain.lstrip("¡¿ ")):
        return "entusiasmo"
    if _EMPHASIS.search(plain):
        return "enfasis"
    if _DATA.search(plain):
        return "dato"
    return "neutral"


def _parse(value: str, unit: str) -> int:
    match = re.fullmatch(rf"([+-]?\d+){re.escape(unit)}", value.strip())
    return int(match.group(1)) if match else 0


def _clamp(value: int, limit: int) -> int:
    return max(-limit, min(limit, value))


def prosody_for(tone: str, base_rate: str = "+0%", base_pitch: str = "+0Hz") -> tuple[str, str, str]:
    """Combina la voz base de la asistente con el ajuste del tono."""
    rate_delta, pitch_delta, volume_delta = TONES.get(tone, TONES["neutral"])
    rate = _clamp(_parse(base_rate, "%") + rate_delta, 30)
    pitch = _clamp(_parse(base_pitch, "Hz") + pitch_delta, 30)
    volume = _clamp(volume_delta, 20)
    return f"{rate:+d}%", f"{pitch:+d}Hz", f"{volume:+d}%"


def _segment(text: str, tone: str, base_rate: str, base_pitch: str) -> Segment:
    rate, pitch, volume = prosody_for(tone, base_rate, base_pitch)
    gesture, smile = GESTURES[tone]
    return Segment(text, tone, rate, pitch, volume, gesture, smile)


def plan_speech(
    text: str,
    expressive: bool = True,
    base_rate: str = "+0%",
    base_pitch: str = "+0Hz",
) -> list[Segment]:
    """Devuelve los fragmentos a sintetizar, en orden, con su prosodia y gesto."""
    text = text.strip()
    if not text:
        return []
    if not expressive:
        return [_segment(text, "neutral", base_rate, base_pitch)]

    grouped: list[tuple[str, str]] = []
    for sentence in split_sentences(text):
        tone = classify(sentence)
        # Oraciones seguidas con el mismo tono van juntas: menos cortes y menos solicitudes.
        if grouped and grouped[-1][1] == tone:
            grouped[-1] = (f"{grouped[-1][0]} {sentence}", tone)
        else:
            grouped.append((sentence, tone))

    # Si hay demasiados fragmentos, los últimos se unen en uno solo (con el tono del primero
    # de ellos) para no saturar Edge TTS con solicitudes.
    if len(grouped) > MAX_SEGMENTS:
        tail = grouped[MAX_SEGMENTS - 1:]
        merged = " ".join(sentence for sentence, _tone in tail)
        grouped = grouped[:MAX_SEGMENTS - 1] + [(merged, tail[0][1])]

    return [_segment(sentence, tone, base_rate, base_pitch) for sentence, tone in grouped]


def segment_dict(segment: Segment) -> dict:
    return asdict(segment)

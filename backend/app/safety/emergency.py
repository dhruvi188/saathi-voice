from app.core.text import normalize_text
from app.locales import language_pack, language_packs

EMERGENCY_NUMBERS = ({"label": "Ambulance", "number": "108"}, {"label": "Emergency", "number": "112"})


_NORMALIZED_PHRASES = tuple(
    normalize_text(phrase) for pack in language_packs().values() for phrase in pack.emergency_phrases
)


def detect_emergency(text: str) -> bool:
    normalized = normalize_text(text)
    return any(phrase in normalized for phrase in _NORMALIZED_PHRASES)


def emergency_card() -> dict:
    return {"type": "emergency", "numbers": [dict(n) for n in EMERGENCY_NUMBERS]}


def emergency_reply(language: str) -> str:
    return language_pack(language).emergency_reply

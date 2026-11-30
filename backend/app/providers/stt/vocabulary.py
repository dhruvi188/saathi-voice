from app.locales import language_pack

MAX_HINTS = 50

HEALTHCARE_TERMS = [
    "Saathi",
    "Ayushman Bharat",
    "PM-JAY",
    "Ayushman card",
    "Ayushman Mitra",
    "Vay Vandana",
    "empanelled",
    "discharge summary",
    "prescription",
    "consent form",
    "14555",
]


def recognition_hints(language: str) -> list[str]:
    words = [word for terms in language_pack(language).treatment_terms.values() for word in terms]
    native_first = sorted(words, key=str.isascii)
    return list(dict.fromkeys([*HEALTHCARE_TERMS, *native_first]))[:MAX_HINTS]

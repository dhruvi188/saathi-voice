import unicodedata

ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\ufeff"))


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text).translate(ZERO_WIDTH).casefold().replace("’", "'")
    return " ".join(text.split())

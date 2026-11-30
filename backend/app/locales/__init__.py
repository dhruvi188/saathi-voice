import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path

LOCALES_DIR = Path(__file__).parent
DEFAULT_LANGUAGE = "en"


@dataclass(frozen=True)
class LanguagePack:
    code: str
    name: str
    native_name: str
    bcp47: str
    emergency_reply: str
    refusal_reply: str
    no_answer_reply: str
    emergency_phrases: tuple[str, ...]
    treatment_terms: dict[str, list[str]]
    city_aliases: dict[str, list[str]]


def _load(path: Path) -> LanguagePack:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["code"] != path.stem:
        raise ValueError(f"{path.name} declares code {data['code']!r}; the file name must match the code")
    replies = data["replies"]
    return LanguagePack(
        code=data["code"],
        name=data["name"],
        native_name=data["native_name"],
        bcp47=data["bcp47"],
        emergency_reply=replies["emergency"],
        refusal_reply=replies["refusal"],
        no_answer_reply=replies["no_answer"],
        emergency_phrases=tuple(data["emergency_phrases"]),
        treatment_terms=data.get("treatment_terms", {}),
        city_aliases=data.get("city_aliases", {}),
    )


@cache
def language_packs() -> dict[str, LanguagePack]:
    packs = sorted(
        (_load(path) for path in LOCALES_DIR.glob("*.json")), key=lambda p: (p.code != DEFAULT_LANGUAGE, p.code)
    )
    return {pack.code: pack for pack in packs}


def language_pack(code: str) -> LanguagePack:
    return language_packs()[code]


def merged_terms(field: str) -> dict[str, list[str]]:
    merged: dict[str, list[str]] = {}
    for pack in language_packs().values():
        for key, words in getattr(pack, field).items():
            merged.setdefault(key, []).extend(words)
    return merged


SUPPORTED_LANGUAGES: tuple[str, ...] = tuple(language_packs())
LANGUAGE_PATTERN = f"^({'|'.join(SUPPORTED_LANGUAGES)})$"

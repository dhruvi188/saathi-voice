import json
import re
from pathlib import Path

import pytest

from app.locales import DEFAULT_LANGUAGE, LANGUAGE_PATTERN, SUPPORTED_LANGUAGES, language_packs
from app.providers.hospitals import DEMO_DATA
from app.core.text import normalize_text
from app.safety.emergency import detect_emergency

PACKS = list(language_packs().values())
DEMO = json.loads(DEMO_DATA.read_text(encoding="utf-8"))["hospitals"]
SPECIALTIES = {specialty for hospital in DEMO for specialty in hospital["specialties"]}
CITIES = {hospital["city"] for hospital in DEMO}
MIN_PHRASE_CHARS = 4


def test_english_is_first_and_the_pattern_accepts_every_code():
    assert SUPPORTED_LANGUAGES[0] == DEFAULT_LANGUAGE
    assert all(re.fullmatch(LANGUAGE_PATTERN, code) for code in SUPPORTED_LANGUAGES)
    assert not re.fullmatch(LANGUAGE_PATTERN, "xx")


@pytest.mark.parametrize("pack", PACKS, ids=lambda p: p.code)
def test_pack_identity(pack):
    assert re.fullmatch(r"[a-z]{2,3}", pack.code)
    assert re.fullmatch(r"[a-z]{2,3}-IN", pack.bcp47)
    assert pack.name.strip() and pack.native_name.strip()


@pytest.mark.parametrize("pack", PACKS, ids=lambda p: p.code)
def test_fixed_replies_carry_the_numbers_people_need(pack):
    assert "108" in pack.emergency_reply and "112" in pack.emergency_reply
    assert "14555" in pack.refusal_reply and "14555" in pack.no_answer_reply


@pytest.mark.parametrize("pack", PACKS, ids=lambda p: p.code)
def test_emergency_phrases_are_usable(pack):
    normalized = [normalize_text(phrase) for phrase in pack.emergency_phrases]
    assert len(normalized) >= 15
    assert len(set(normalized)) == len(normalized), "duplicate phrases"
    assert all(len(phrase) >= MIN_PHRASE_CHARS for phrase in normalized), "a short phrase would cause false alarms"
    assert all(detect_emergency(f"please help, {phrase} since morning") for phrase in pack.emergency_phrases)


@pytest.mark.parametrize("pack", PACKS, ids=lambda p: p.code)
def test_hospital_words_point_at_known_specialties_and_cities(pack):
    assert set(pack.treatment_terms) <= SPECIALTIES
    assert set(pack.city_aliases) <= CITIES


def test_languages_endpoint_lists_every_pack(client):
    body = client.get("/api/v1/languages").json()

    assert [item["code"] for item in body] == list(SUPPORTED_LANGUAGES)
    assert {"code", "name", "native_name", "bcp47"} <= set(body[0])


def test_frontend_language_list_matches_the_backend_packs():
    frontend = Path(__file__).resolve().parents[2] / "frontend" / "lib" / "languages.ts"
    if not frontend.exists():
        pytest.skip("frontend sources are not available in this checkout")
    codes = re.findall(r'code: "([a-z]{2,3})"', frontend.read_text(encoding="utf-8"))

    assert sorted(codes) == sorted(SUPPORTED_LANGUAGES)
    assert codes[0] == DEFAULT_LANGUAGE

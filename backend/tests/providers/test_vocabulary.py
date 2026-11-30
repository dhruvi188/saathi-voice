import pytest

from app.locales import SUPPORTED_LANGUAGES
from app.providers.stt.vocabulary import HEALTHCARE_TERMS, MAX_HINTS, recognition_hints


@pytest.mark.parametrize("language", SUPPORTED_LANGUAGES)
def test_hints_start_with_scheme_terms_stay_within_the_limit_and_have_no_duplicates(language):
    hints = recognition_hints(language)

    assert hints[: len(HEALTHCARE_TERMS)] == HEALTHCARE_TERMS
    assert len(hints) <= MAX_HINTS
    assert len(hints) == len(set(hints))


def test_hindi_hints_include_the_knee_word_sarvam_misheard_without_them():
    assert "घुटने" in recognition_hints("hi")


def test_native_script_treatment_words_come_before_romanised_ones():
    extra = recognition_hints("hi")[len(HEALTHCARE_TERMS) :]
    first_ascii = next(i for i, word in enumerate(extra) if word.isascii())

    assert all(not word.isascii() for word in extra[:first_ascii])
    assert all(word.isascii() for word in extra[first_ascii:])


def test_english_hints_carry_english_treatment_words():
    assert "knee" in recognition_hints("en")

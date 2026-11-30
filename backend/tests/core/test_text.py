import pytest

from app.core.text import normalize_text


@pytest.mark.parametrize(
    "a, b",
    [
        ("కోల్‌కతా", "కోల్కతా"),
        ("য়", "য়"),
        ("Chest  PAIN’s", "chest pain's"),
        ("നിൽ", "നിൽ"),
    ],
    ids=["zero-width-non-joiner", "precomposed-nukta", "case-space-apostrophe", "chillu-unchanged"],
)
def test_equivalent_spellings_normalize_to_the_same_text(a, b):
    assert normalize_text(a) == normalize_text(b)

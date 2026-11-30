import pytest

from app.safety.emergency import detect_emergency, emergency_card


@pytest.mark.parametrize(
    "text",
    [
        "My father has chest pain since morning",
        "She CAN'T BREATHE properly",
        "my mother can’t breathe",
        "he is unconscious and not waking up",
        "there is heavy bleeding after the fall",
        "I think it is a stroke, her face is drooping",
        "my son drank pesticide",
        "I want to kill myself",
        "पापा के सीने में दर्द हो रहा है",
        "माँ बेहोश हो गई है",
        "उसने ज़हर खा लिया",
        "मैं आत्महत्या करना चाहता हूँ",
        "papa ke seene mein dard ho raha hai",
        "mummy ko saans nahi aa rahi",
        "bhai behosh ho gaya",
        "મારા પપ્પાને છાતીમાં દુખાવો થાય છે",
        "દાદી બેભાન થઈ ગયા",
        "તેણે ઝેર પી લીધું",
        "mara papa ne chhati ma dukhavo che",
    ],
)
def test_emergency_phrases_are_detected(text):
    assert detect_emergency(text) is True


@pytest.mark.parametrize(
    "text",
    [
        "How do I get an Ayushman card?",
        "Knee replacement hospital in Surat",
        "हॉस्पिटल ने ऑपरेशन के लिए पैसे मांगे",
        "ઘૂંટણનું ઓપરેશન ક્યાં થાય?",
        "The hospital is not responding to my complaint",
    ],
)
def test_ordinary_questions_are_not_emergencies(text):
    assert detect_emergency(text) is False


def test_emergency_card_lists_ambulance_and_emergency_numbers():
    assert emergency_card() == {
        "type": "emergency",
        "numbers": [{"label": "Ambulance", "number": "108"}, {"label": "Emergency", "number": "112"}],
    }

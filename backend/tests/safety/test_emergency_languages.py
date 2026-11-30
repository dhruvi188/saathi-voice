import pytest

from app.locales import SUPPORTED_LANGUAGES
from app.safety.emergency import detect_emergency

SENTENCES = {
    "bn": ["আমার বাবার বুকে ব্যথা হচ্ছে", "মা অজ্ঞান হয়ে গেছে", "শ্বাস নিতে পারছে না"],
    "mr": ["माझ्या वडिलांच्या छातीत दुखत आहे", "आई बेशुद्ध झाली", "श्वास घेता येत नाही"],
    "te": ["మా నాన్నకు ఛాతీ నొప్పిగా ఉంది", "అమ్మ స్పృహ తప్పి పడిపోయింది", "ఊపిరి ఆడటం లేదు"],
    "ta": ["என் அப்பாவுக்கு நெஞ்சு வலிக்குது", "அம்மா மயக்கம் போட்டுட்டாங்க", "மூச்சு விட முடியல"],
    "kn": ["ನನ್ನ ತಂದೆಗೆ ಎದೆ ನೋವು ಇದೆ", "ಅಮ್ಮ ಪ್ರಜ್ಞೆ ತಪ್ಪಿ ಬಿದ್ದರು", "ಉಸಿರಾಡಲು ಆಗುತ್ತಿಲ್ಲ"],
    "ml": ["അച്ഛന് നെഞ്ചുവേദനയുണ്ട്", "അമ്മ ബോധം കെട്ടു വീണു", "ശ്വാസം കിട്ടുന്നില്ല"],
    "or": ["ମୋ ବାପାଙ୍କ ଛାତିରେ ଯନ୍ତ୍ରଣା ହେଉଛି", "ମା ବେହୋସ ହୋଇଗଲେ"],
    "pa": ["ਮੇਰੇ ਪਿਤਾ ਜੀ ਦੀ ਛਾਤੀ ਵਿੱਚ ਦਰਦ ਹੈ", "ਮਾਂ ਬੇਹੋਸ਼ ਹੋ ਗਈ", "ਸਾਹ ਨਹੀਂ ਆ ਰਿਹਾ"],
}
CALM = {
    "bn": "আমার মায়ের ছানির অপারেশন কোথায় হবে?",
    "mr": "आयुष्मान कार्ड कसे काढायचे?",
    "te": "ఆయుష్మాన్ కార్డు ఎలా తీసుకోవాలి?",
    "ta": "ஆயுஷ்மான் அட்டை எப்படி வாங்குவது?",
    "kn": "ಆಯುಷ್ಮಾನ್ ಕಾರ್ಡ್ ಹೇಗೆ ಪಡೆಯುವುದು?",
    "ml": "ആയുഷ്മാൻ കാർഡ് എങ്ങനെ എടുക്കാം?",
    "or": "ଆୟୁଷ୍ମାନ କାର୍ଡ କିପରି ପାଇବି?",
    "pa": "ਆਯੁਸ਼ਮਾਨ ਕਾਰਡ ਕਿਵੇਂ ਬਣਾਈਏ?",
}
CASES = [(code, sentence) for code, sentences in SENTENCES.items() for sentence in sentences]


@pytest.mark.parametrize("code, sentence", CASES)
def test_everyday_emergency_sentences_are_detected(code, sentence):
    if code not in SUPPORTED_LANGUAGES:
        pytest.skip(f"no {code} language pack")
    assert detect_emergency(sentence)


@pytest.mark.parametrize("code, sentence", CALM.items())
def test_ordinary_questions_do_not_raise_an_alarm(code, sentence):
    if code not in SUPPORTED_LANGUAGES:
        pytest.skip(f"no {code} language pack")
    assert not detect_emergency(sentence)

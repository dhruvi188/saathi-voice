from collections.abc import Callable

from app.core.config import Settings
from app.providers.tts.base import TextToSpeech
from app.providers.tts.browser import BrowserTTS
from app.providers.tts.sarvam import SarvamTTS

PROVIDERS: dict[str, Callable[[Settings], TextToSpeech]] = {
    "browser": lambda s: BrowserTTS(),
    "sarvam": lambda s: SarvamTTS(
        api_key=s.sarvam_api_key, url=s.sarvam_tts_url, model=s.sarvam_tts_model, speaker=s.sarvam_tts_speaker
    ),
}


def build_tts(settings: Settings) -> TextToSpeech:
    if settings.tts_provider not in PROVIDERS:
        raise ValueError(f"Unknown TTS_PROVIDER '{settings.tts_provider}'. Choose one of: {', '.join(PROVIDERS)}")
    return PROVIDERS[settings.tts_provider](settings)

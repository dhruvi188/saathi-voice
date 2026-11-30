from collections.abc import Callable

from app.core.config import Settings
from app.providers.stt.base import SpeechToText
from app.providers.stt.sarvam import SarvamSTT
from app.providers.stt.wispr import WisprFlowSTT

PROVIDERS: dict[str, Callable[[Settings], SpeechToText]] = {
    "sarvam": lambda s: SarvamSTT(
        api_key=s.sarvam_api_key, url=s.sarvam_stt_url, model=s.sarvam_stt_model, mode=s.sarvam_stt_mode
    ),
    "wispr": lambda s: WisprFlowSTT(api_key=s.wispr_api_key, url=s.wispr_api_url),
}


def build_stt(settings: Settings) -> SpeechToText:
    if settings.stt_provider not in PROVIDERS:
        raise ValueError(f"Unknown STT_PROVIDER '{settings.stt_provider}'. Choose one of: {', '.join(PROVIDERS)}")
    return PROVIDERS[settings.stt_provider](settings)

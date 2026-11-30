from functools import lru_cache

from fastapi import Depends, HTTPException, Request

from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import SlidingWindowLimiter
from app.core.security import session_id_of, session_was_presented
from app.providers.hospitals import build_hospitals
from app.providers.hospitals.base import HospitalDirectory
from app.providers.llm import build_llm
from app.providers.llm.base import LanguageModel
from app.providers.stt import build_stt
from app.providers.stt.base import SpeechToText
from app.providers.tts import build_tts
from app.providers.tts.base import TextToSpeech

__all__ = ["active_session", "get_db", "get_hospitals", "get_llm", "get_rate_limiter", "get_stt", "rate_limited"]

RATE_LIMITED = "Too many requests. Please wait a minute and try again."


def active_session(request: Request) -> str:
    return session_id_of(request)


@lru_cache
def get_rate_limiter() -> SlidingWindowLimiter:
    settings = get_settings()
    return SlidingWindowLimiter(settings.rate_limit_per_minute, window_seconds=60, enabled=settings.rate_limit_enabled)


def rate_limited(request: Request, limiter: SlidingWindowLimiter = Depends(get_rate_limiter)) -> None:
    client_host = request.client.host if request.client else "unknown"
    key = f"session:{session_id_of(request)}" if session_was_presented(request) else f"ip:{client_host}"
    retry_after = limiter.retry_after(key)
    if retry_after:
        raise HTTPException(status_code=429, detail=RATE_LIMITED, headers={"Retry-After": str(retry_after)})


@lru_cache
def get_stt() -> SpeechToText:
    return build_stt(get_settings())


@lru_cache
def get_llm() -> LanguageModel:
    return build_llm(get_settings())


@lru_cache
def get_tts() -> TextToSpeech:
    return build_tts(get_settings())


@lru_cache
def get_hospitals() -> HospitalDirectory:
    return build_hospitals(get_settings())

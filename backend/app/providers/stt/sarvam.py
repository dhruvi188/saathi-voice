import io
import json
import wave

import httpx

from app.core.errors import InvalidInputError, NotConfiguredError, ProviderUnavailableError
from app.domain import Transcript, Turn
from app.locales import language_pack
from app.providers.http_errors import raise_for_provider_error
from app.providers.stt.vocabulary import recognition_hints

MAX_SECONDS = 30
RETRY_HINT = "Please try again or type your question."


class SarvamSTT:
    name = "sarvam"

    def __init__(
        self,
        api_key: str,
        url: str,
        model: str,
        mode: str,
        timeout: float = 60.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self._api_key = api_key
        self._url = url
        self._model = model
        self._mode = mode
        self._timeout = timeout
        self._transport = transport

    @property
    def configured(self) -> bool:
        return bool(self._api_key)

    async def transcribe(
        self, wav: bytes, language: str, conversation_id: str | None, history: list[Turn]
    ) -> Transcript:
        if not self.configured:
            raise NotConfiguredError("Voice key not set. Add SARVAM_API_KEY to .env, or type your question.")
        if _duration_seconds(wav) > MAX_SECONDS:
            raise InvalidInputError(f"Please keep each voice message under {MAX_SECONDS} seconds.")
        form = {
            "model": self._model,
            "mode": self._mode,
            "language_code": language_pack(language).bcp47,
            "keyterms": json.dumps(recognition_hints(language), ensure_ascii=False),
        }
        try:
            async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as client:
                response = await client.post(
                    self._url,
                    headers={"api-subscription-key": self._api_key},
                    data=form,
                    files={"file": ("speech.wav", wav, "audio/wav")},
                )
        except httpx.HTTPError as exc:
            raise ProviderUnavailableError(f"Couldn't reach the voice service. {RETRY_HINT}") from exc
        raise_for_provider_error(
            response, "The voice service", f"Couldn't process that recording. {RETRY_HINT}", "SARVAM_API_KEY"
        )
        try:
            body = response.json()
        except ValueError as exc:
            raise ProviderUnavailableError(f"The voice service sent an unexpected reply. {RETRY_HINT}") from exc
        return Transcript(text=(body.get("transcript") or "").strip(), detected_language=body.get("language_code"))


def _duration_seconds(wav: bytes) -> float:
    try:
        with wave.open(io.BytesIO(wav)) as audio:
            return audio.getnframes() / audio.getframerate()
    except (wave.Error, EOFError, ZeroDivisionError):
        return 0.0

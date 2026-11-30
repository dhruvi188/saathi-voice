import base64
import binascii

import httpx

from app.core.errors import NotConfiguredError, ProviderUnavailableError
from app.locales import language_pack
from app.providers.http_errors import raise_for_provider_error

PACE = 0.95
TEXT_FALLBACK = "The reply is shown as text."


class SarvamTTS:
    name = "sarvam"

    def __init__(
        self,
        api_key: str,
        url: str,
        model: str,
        speaker: str = "",
        timeout: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self._api_key = api_key
        self._url = url
        self._model = model
        self._speaker = speaker
        self._timeout = timeout
        self._transport = transport

    @property
    def configured(self) -> bool:
        return bool(self._api_key)

    async def synthesize(self, text: str, language: str) -> bytes:
        if not self.configured:
            raise NotConfiguredError(
                "Server voice not set. Add SARVAM_API_KEY to .env; your browser reads replies meanwhile."
            )
        try:
            async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as client:
                response = await client.post(
                    self._url, headers={"api-subscription-key": self._api_key}, json=self._payload(text, language)
                )
        except httpx.HTTPError as exc:
            raise ProviderUnavailableError(f"Couldn't reach the voice service. {TEXT_FALLBACK}") from exc
        raise_for_provider_error(
            response, "The voice service", f"Couldn't read this reply aloud. {TEXT_FALLBACK}", "SARVAM_API_KEY"
        )
        return self._audio(response)

    def _payload(self, text: str, language: str) -> dict:
        payload = {
            "text": text,
            "language_code": language_pack(language).bcp47,
            "model": self._model,
            "pace": PACE,
            "enable_preprocessing": True,
        }
        if self._speaker:
            payload["speaker"] = self._speaker
        return payload

    @staticmethod
    def _audio(response: httpx.Response) -> bytes:
        try:
            return base64.b64decode(response.json()["audios"][0], validate=True)
        except (ValueError, KeyError, IndexError, TypeError, binascii.Error) as exc:
            raise ProviderUnavailableError(f"The voice service sent an unexpected reply. {TEXT_FALLBACK}") from exc

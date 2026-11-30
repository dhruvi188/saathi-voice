import base64

import httpx

from app.core.errors import (
    InvalidInputError,
    NotConfiguredError,
    ProviderAuthError,
    ProviderUnavailableError,
)
from app.domain import Transcript, Turn
from app.providers.stt.vocabulary import recognition_hints

CONTEXT_TURNS = 6


class WisprFlowSTT:
    name = "wispr"

    def __init__(
        self, api_key: str, url: str, timeout: float = 60.0, transport: httpx.AsyncBaseTransport | None = None
    ):
        self._api_key = api_key
        self._url = url
        self._timeout = timeout
        self._transport = transport

    @property
    def configured(self) -> bool:
        return bool(self._api_key)

    async def transcribe(
        self, wav: bytes, language: str, conversation_id: str | None, history: list[Turn]
    ) -> Transcript:
        if not self.configured:
            raise NotConfiguredError("Voice key not set. Add WISPR_API_KEY to .env, or type your question.")
        try:
            async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as client:
                response = await client.post(
                    self._url,
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    json=self._payload(wav, language, conversation_id, history),
                )
        except httpx.HTTPError as exc:
            raise ProviderUnavailableError(
                "Couldn't reach the voice service. Please try again or type your question."
            ) from exc
        if response.status_code == 401:
            raise ProviderAuthError("Voice key is invalid. Check WISPR_API_KEY in .env.")
        if response.status_code in (400, 413):
            raise InvalidInputError("Couldn't process that recording. Please try again or type your question.")
        if response.status_code >= 400:
            raise ProviderUnavailableError("The voice service had a problem. Please try again or type your question.")
        try:
            body = response.json()
        except ValueError as exc:
            raise ProviderUnavailableError(
                "The voice service sent an unexpected reply. Please try again or type your question."
            ) from exc
        return Transcript(text=(body.get("text") or "").strip(), detected_language=body.get("detected_language"))

    @staticmethod
    def _payload(wav: bytes, language: str, conversation_id: str | None, history: list[Turn]) -> dict:
        context: dict = {
            "app": {"name": "Ayushman Saathi", "type": "ai"},
            "dictionary_context": recognition_hints(language),
        }
        if conversation_id and history:
            context["conversation"] = {
                "id": conversation_id,
                "messages": [{"role": t.role, "content": t.content} for t in history[-CONTEXT_TURNS:]],
            }
        return {
            "audio": base64.b64encode(wav).decode(),
            "language": [language],
            "properties": {},
            "context": context,
        }

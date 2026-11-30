from typing import Protocol

from app.domain import Transcript, Turn


class SpeechToText(Protocol):
    name: str

    @property
    def configured(self) -> bool: ...

    async def transcribe(
        self, wav: bytes, language: str, conversation_id: str | None, history: list[Turn]
    ) -> Transcript: ...

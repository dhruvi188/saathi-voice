from typing import Protocol


class TextToSpeech(Protocol):
    name: str

    @property
    def configured(self) -> bool: ...

    async def synthesize(self, text: str, language: str) -> bytes: ...

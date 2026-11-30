from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from app.domain import Turn


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    input_schema: dict
    handler: Callable[[dict], dict]
    read_only: bool = False


class LanguageModel(Protocol):
    name: str

    @property
    def configured(self) -> bool: ...

    def reply(self, system: str, turns: list[Turn], tools: list[Tool]) -> str: ...

    def read_image(self, system: str, image: bytes, media_type: str) -> str: ...

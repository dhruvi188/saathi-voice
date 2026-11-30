import logging
from dataclasses import replace

from app.core.errors import (
    NotConfiguredError,
    ProviderAuthError,
    ProviderBusyError,
    ProviderUnavailableError,
    UnsupportedFeatureError,
)
from app.domain import Turn
from app.providers.llm.base import LanguageModel, Tool

logger = logging.getLogger("saathi.llm")

RETRYABLE = (NotConfiguredError, ProviderAuthError, ProviderBusyError, ProviderUnavailableError)


class FallbackLLM:
    def __init__(self, providers: list[LanguageModel], missing_key_message: str):
        self._providers = providers
        self._missing_key_message = missing_key_message

    @property
    def name(self) -> str:
        return next((p.name for p in self._providers if p.configured), self._providers[0].name)

    @property
    def configured(self) -> bool:
        return any(p.configured for p in self._providers)

    def reply(self, system: str, turns: list[Turn], tools: list[Tool]) -> str:
        last_error: Exception | None = None
        read_only = {tool.name for tool in tools if tool.read_only}
        for provider in self._candidates():
            ran: list[str] = []
            tracked = [replace(tool, handler=_tracked(tool, ran)) for tool in tools]
            try:
                return provider.reply(system, turns, tracked)
            except RETRYABLE as exc:
                if any(name not in read_only for name in ran):
                    raise
                logger.warning("llm provider %s failed with %s; trying the next one", provider.name, type(exc).__name__)
                last_error = exc
        raise last_error or NotConfiguredError(self._missing_key_message)

    def read_image(self, system: str, image: bytes, media_type: str) -> str:
        errors: list[Exception] = []
        for provider in self._candidates():
            try:
                return provider.read_image(system, image, media_type)
            except (*RETRYABLE, UnsupportedFeatureError) as exc:
                logger.warning("llm provider %s could not read the image (%s)", provider.name, type(exc).__name__)
                errors.append(exc)
        raise next((e for e in errors if isinstance(e, RETRYABLE)), errors[-1])

    def _candidates(self) -> list[LanguageModel]:
        configured = [p for p in self._providers if p.configured]
        if not configured:
            raise NotConfiguredError(self._missing_key_message)
        return configured


def _tracked(tool: Tool, ran: list[str]):
    def handler(arguments: dict) -> dict:
        ran.append(tool.name)
        return tool.handler(arguments)

    return handler

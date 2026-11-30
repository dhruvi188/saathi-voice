import base64
import json
from collections.abc import Callable

import anthropic
from anthropic.types.beta import BetaMessage, BetaToolUseBlock

from app.core.errors import (
    InvalidInputError,
    ModelRefusedError,
    NotConfiguredError,
    ProviderAuthError,
    ProviderBusyError,
    ProviderUnavailableError,
)
from app.domain import Turn
from app.providers.llm.base import Tool

MAX_TOKENS = 4000
MAX_MODEL_CALLS = 5


class ClaudeLLM:
    name = "anthropic"

    def __init__(
        self, api_key: str, model: str, effort: str, timeout: float = 30.0, client: anthropic.Anthropic | None = None
    ):
        self._model = model
        self._effort = effort
        self._client = client or (anthropic.Anthropic(api_key=api_key, timeout=timeout) if api_key else None)

    @property
    def configured(self) -> bool:
        return self._client is not None

    def reply(self, system: str, turns: list[Turn], tools: list[Tool]) -> str:
        messages: list[dict] = [{"role": t.role, "content": t.content} for t in turns]
        definitions = [
            {"name": t.name, "description": t.description, "input_schema": t.input_schema, "strict": True}
            for t in tools
        ]
        handlers = {t.name: t.handler for t in tools}
        best_text = ""
        for call_number in range(1, MAX_MODEL_CALLS + 1):
            response = self._create(system, messages, definitions)
            best_text = _text(response) or best_text
            calls = [block for block in response.content if block.type == "tool_use"]
            if response.stop_reason != "tool_use" or not calls or call_number == MAX_MODEL_CALLS:
                break
            results = [_tool_result(handlers[call.name], call) for call in calls]
            messages = [
                *messages,
                {"role": "assistant", "content": response.content},
                {"role": "user", "content": results},
            ]
        return best_text

    def read_image(self, system: str, image: bytes, media_type: str) -> str:
        source = {"type": "base64", "media_type": media_type, "data": base64.standard_b64encode(image).decode()}
        content = [{"type": "image", "source": source}, {"type": "text", "text": "Transcribe this document."}]
        return _text(self._create(system, [{"role": "user", "content": content}], []))

    def _create(self, system: str, messages: list[dict], tools: list[dict]) -> BetaMessage:
        if self._client is None:
            raise NotConfiguredError("AI key not set. Add ANTHROPIC_API_KEY to .env so Saathi can answer.")
        extra = {"tools": tools} if tools else {}
        try:
            response = self._client.beta.messages.create(
                model=self._model,
                max_tokens=MAX_TOKENS,
                system=system,
                messages=messages,
                output_config={"effort": self._effort},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                **extra,
            )
        except anthropic.AuthenticationError as exc:
            raise ProviderAuthError("AI key is invalid. Check ANTHROPIC_API_KEY in .env.") from exc
        except anthropic.BadRequestError as exc:
            raise InvalidInputError("Saathi couldn't process that. Try a shorter message or a smaller photo.") from exc
        except anthropic.RateLimitError as exc:
            raise ProviderBusyError("Saathi is busy right now. Please try again in a minute.") from exc
        except (anthropic.APIStatusError, anthropic.APIConnectionError) as exc:
            raise ProviderUnavailableError("Saathi couldn't reach the AI service. Please try again.") from exc
        if response.stop_reason == "refusal":
            raise ModelRefusedError("The model declined this request.")
        return response


def _text(response: BetaMessage) -> str:
    return "".join(block.text for block in response.content if block.type == "text").strip()


def _tool_result(handler: Callable[[dict], dict], call: BetaToolUseBlock) -> dict:
    result = {"type": "tool_result", "tool_use_id": call.id}
    try:
        return {**result, "content": json.dumps(handler(call.input), ensure_ascii=False)}
    except InvalidInputError as exc:
        return {**result, "content": exc.message, "is_error": True}

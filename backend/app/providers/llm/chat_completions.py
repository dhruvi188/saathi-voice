import base64
import json
from dataclasses import dataclass

import httpx

from app.core.errors import (
    InvalidInputError,
    ModelRefusedError,
    NotConfiguredError,
    ProviderUnavailableError,
    UnsupportedFeatureError,
)
from app.domain import Turn
from app.providers.http_errors import raise_for_provider_error
from app.providers.llm.base import Tool

MAX_STEPS = 5
MAX_TOKENS = 4000
RETRY_HINT = "Please try again."


@dataclass(frozen=True)
class ChatEndpoint:
    name: str
    key_name: str
    auth_header: str
    auth_prefix: str
    vision: bool
    schema_keywords_to_drop: tuple[str, ...] = ()


SARVAM = ChatEndpoint("sarvam", "SARVAM_API_KEY", "api-subscription-key", "", vision=False)
GROQ = ChatEndpoint("groq", "GROQ_API_KEY", "Authorization", "Bearer ", vision=False)
GEMINI = ChatEndpoint(
    "gemini",
    "GEMINI_API_KEY",
    "Authorization",
    "Bearer ",
    vision=True,
    schema_keywords_to_drop=("additionalProperties",),
)


class ChatCompletionsLLM:
    def __init__(
        self,
        endpoint: ChatEndpoint,
        api_key: str,
        url: str,
        model: str,
        reasoning_effort: str = "",
        timeout: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ):
        self._endpoint = endpoint
        self._api_key = api_key
        self._url = url
        self._model = model
        self._reasoning_effort = reasoning_effort
        self._timeout = timeout
        self._transport = transport

    @property
    def name(self) -> str:
        return self._endpoint.name

    @property
    def configured(self) -> bool:
        return bool(self._api_key)

    def reply(self, system: str, turns: list[Turn], tools: list[Tool]) -> str:
        handlers = {tool.name: tool.handler for tool in tools}
        messages: list[dict] = [{"role": "system", "content": system}]
        messages += [{"role": t.role, "content": t.content} for t in turns]
        message: dict = {}
        with httpx.Client(timeout=self._timeout, transport=self._transport) as client:
            for _ in range(MAX_STEPS):
                message = self._complete(client, messages, tools)
                calls = message.get("tool_calls") or []
                if not calls:
                    break
                messages.append({"role": "assistant", "content": message.get("content"), "tool_calls": calls})
                messages += [self._run_tool(call, handlers) for call in calls]
        return (message.get("content") or "").strip()

    def read_image(self, system: str, image: bytes, media_type: str) -> str:
        if not self._endpoint.vision:
            raise UnsupportedFeatureError(
                "Reading photos isn't available with this AI provider. Upload a PDF or type the details."
            )
        data_url = f"data:{media_type};base64,{base64.standard_b64encode(image).decode()}"
        content = [
            {"type": "text", "text": "Transcribe this document."},
            {"type": "image_url", "image_url": {"url": data_url}},
        ]
        messages = [{"role": "system", "content": system}, {"role": "user", "content": content}]
        with httpx.Client(timeout=self._timeout, transport=self._transport) as client:
            return (self._complete(client, messages, []).get("content") or "").strip()

    def _complete(self, client: httpx.Client, messages: list[dict], tools: list[Tool]) -> dict:
        if not self.configured:
            raise NotConfiguredError(f"AI key not set. Add {self._endpoint.key_name} to .env so Saathi can answer.")
        body: dict = {"model": self._model, "messages": messages, "max_tokens": MAX_TOKENS}
        if self._reasoning_effort:
            body["reasoning_effort"] = self._reasoning_effort
        if tools:
            body["tools"] = [self._tool_spec(t) for t in tools]
            body["tool_choice"] = "auto"
        headers = {self._endpoint.auth_header: f"{self._endpoint.auth_prefix}{self._api_key}"}
        try:
            response = client.post(self._url, headers=headers, json=body)
        except httpx.HTTPError as exc:
            raise ProviderUnavailableError(f"Saathi couldn't reach the AI service. {RETRY_HINT}") from exc
        raise_for_provider_error(
            response, "The AI service", f"Saathi couldn't process that. {RETRY_HINT}", self._endpoint.key_name
        )
        try:
            choice = response.json()["choices"][0]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ProviderUnavailableError(f"The AI service sent an unexpected reply. {RETRY_HINT}") from exc
        if choice.get("finish_reason") == "content_filter":
            raise ModelRefusedError("The model declined this request.")
        return choice.get("message") or {}

    def _tool_spec(self, tool: Tool) -> dict:
        parameters = _drop_keys(tool.input_schema, self._endpoint.schema_keywords_to_drop)
        return {
            "type": "function",
            "function": {"name": tool.name, "description": tool.description, "parameters": parameters},
        }

    @staticmethod
    def _run_tool(call: dict, handlers: dict) -> dict:
        function = call.get("function") or {}
        handler = handlers.get(function.get("name"))
        try:
            if handler is None:
                raise InvalidInputError(f"Unknown tool {function.get('name')!r}.")
            result = handler(json.loads(function.get("arguments") or "{}"))
        except json.JSONDecodeError:
            result = {"error": "Tool arguments were not valid JSON."}
        except InvalidInputError as exc:
            result = {"error": exc.message}
        return {"role": "tool", "tool_call_id": call.get("id"), "content": json.dumps(result, ensure_ascii=False)}


def _drop_keys(schema: object, keys: tuple[str, ...]) -> object:
    if not keys:
        return schema
    if isinstance(schema, dict):
        return {k: _drop_keys(v, keys) for k, v in schema.items() if k not in keys}
    if isinstance(schema, list):
        return [_drop_keys(item, keys) for item in schema]
    return schema

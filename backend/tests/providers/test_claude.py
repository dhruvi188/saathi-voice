import base64
import json
from types import SimpleNamespace

import anthropic
import httpx
import pytest

from app.core.errors import (
    InvalidInputError,
    ModelRefusedError,
    NotConfiguredError,
    ProviderAuthError,
    ProviderBusyError,
    ProviderUnavailableError,
)
from app.domain import Turn
from app.providers.llm.anthropic import MAX_MODEL_CALLS, ClaudeLLM
from app.providers.llm.base import Tool

REQUEST = httpx.Request("POST", "https://api.anthropic.com/v1/messages")


class FakeMessages:
    def __init__(self, *responses, error: Exception | None = None):
        self.responses = list(responses)
        self.error = error
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self.responses[min(len(self.calls), len(self.responses)) - 1]


def response(stop_reason="end_turn", blocks=None):
    blocks = blocks if blocks is not None else [SimpleNamespace(type="text", text="  Namaste  ")]
    return SimpleNamespace(stop_reason=stop_reason, content=blocks)


def make_llm(messages: FakeMessages) -> ClaudeLLM:
    client = SimpleNamespace(beta=SimpleNamespace(messages=messages))
    return ClaudeLLM(api_key="", model="claude-test", effort="medium", client=client)


def status_error(cls, status: int):
    return cls(message="x", response=httpx.Response(status, request=REQUEST), body=None)


def test_reply_sends_model_effort_system_and_turns():
    messages = FakeMessages(response())

    text = make_llm(messages).reply("system prompt", [Turn("user", "hi"), Turn("assistant", "hello")], [])

    call = messages.calls[0]
    assert text == "Namaste"
    assert call["model"] == "claude-test"
    assert call["output_config"] == {"effort": "medium"}
    assert call["system"] == "system prompt"
    assert call["messages"] == [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}]
    assert call["betas"] == ["server-side-fallback-2026-07-01"]
    assert call["fallbacks"] == "default"
    assert "tools" not in call


def test_reply_joins_only_text_blocks():
    blocks = [
        SimpleNamespace(type="thinking", text="hidden"),
        SimpleNamespace(type="text", text="Part one. "),
        SimpleNamespace(type="text", text="Part two."),
    ]

    text = make_llm(FakeMessages(response(blocks=blocks))).reply("s", [Turn("user", "hi")], [])

    assert text == "Part one. Part two."


def test_read_image_sends_base64_image_block():
    messages = FakeMessages(response())

    make_llm(messages).read_image("reader prompt", b"\x89PNGdata", "image/png")

    call = messages.calls[0]
    assert call["system"] == "reader prompt"
    [message] = call["messages"]
    assert message["role"] == "user"
    image, instruction = message["content"]
    assert image["type"] == "image"
    assert image["source"]["type"] == "base64"
    assert image["source"]["media_type"] == "image/png"
    assert base64.b64decode(image["source"]["data"]) == b"\x89PNGdata"
    assert instruction["type"] == "text"


def test_refusal_raises_model_refused():
    with pytest.raises(ModelRefusedError):
        make_llm(FakeMessages(response(stop_reason="refusal", blocks=[]))).reply("s", [Turn("user", "hi")], [])


def test_unconfigured_raises_not_configured():
    llm = ClaudeLLM(api_key="", model="claude-test", effort="low")

    assert llm.configured is False
    with pytest.raises(NotConfiguredError, match="AI key not set"):
        llm.reply("s", [Turn("user", "hi")], [])
    with pytest.raises(NotConfiguredError):
        llm.read_image("s", b"img", "image/png")


@pytest.mark.parametrize(
    "error, expected",
    [
        (status_error(anthropic.AuthenticationError, 401), ProviderAuthError),
        (status_error(anthropic.RateLimitError, 429), ProviderBusyError),
        (status_error(anthropic.BadRequestError, 400), InvalidInputError),
        (status_error(anthropic.InternalServerError, 500), ProviderUnavailableError),
        (anthropic.APIConnectionError(request=REQUEST), ProviderUnavailableError),
    ],
)
def test_sdk_errors_map_to_domain_errors(error, expected):
    with pytest.raises(expected):
        make_llm(FakeMessages(error=error)).reply("s", [Turn("user", "hi")], [])


SCHEMA = {
    "type": "object",
    "properties": {"city": {"type": "string"}},
    "required": ["city"],
    "additionalProperties": False,
}


def tool_use(block_id: str, name: str = "lookup", arguments: dict | None = None) -> SimpleNamespace:
    return SimpleNamespace(type="tool_use", id=block_id, name=name, input=arguments or {"city": "Surat"})


def text(value: str) -> SimpleNamespace:
    return SimpleNamespace(type="text", text=value)


def recording_tool(name: str = "lookup", result: dict | None = None, error: Exception | None = None):
    received: list[dict] = []

    def handler(arguments: dict) -> dict:
        received.append(arguments)
        if error:
            raise error
        return result or {"found": name}

    return Tool(name=name, description=f"{name} tool", input_schema=SCHEMA, handler=handler), received


def test_tools_are_sent_as_strict_definitions():
    messages = FakeMessages(response())
    tool, _ = recording_tool()

    make_llm(messages).reply("s", [Turn("user", "hi")], [tool])

    assert messages.calls[0]["tools"] == [
        {"name": "lookup", "description": "lookup tool", "input_schema": SCHEMA, "strict": True}
    ]
    assert "tool_choice" not in messages.calls[0]


def test_tool_use_round_trip_passes_content_back_unchanged():
    first = response("tool_use", [SimpleNamespace(type="thinking", thinking="plan"), text("Checking."), tool_use("t1")])
    messages = FakeMessages(first, response("end_turn", [text("Found two hospitals.")]))
    tool, received = recording_tool(result={"items": ["Tapi"]})

    reply = make_llm(messages).reply("s", [Turn("user", "hospitals in Surat")], [tool])

    assert reply == "Found two hospitals."
    assert received == [{"city": "Surat"}]
    second = messages.calls[1]["messages"]
    assert second[0] == {"role": "user", "content": "hospitals in Surat"}
    assert second[1]["role"] == "assistant"
    assert second[1]["content"] is first.content
    assert second[2] == {
        "role": "user",
        "content": [{"type": "tool_result", "tool_use_id": "t1", "content": json.dumps({"items": ["Tapi"]})}],
    }
    assert len(messages.calls[0]["messages"]) == 1


def test_parallel_tool_calls_return_all_results_in_one_user_message():
    first = response("tool_use", [tool_use("t1", "lookup"), tool_use("t2", "remember", {"city": "Rajkot"})])
    messages = FakeMessages(first, response())
    lookup, _ = recording_tool("lookup")
    remember, received = recording_tool("remember")

    make_llm(messages).reply("s", [Turn("user", "hi")], [lookup, remember])

    results = messages.calls[1]["messages"][-1]
    assert results["role"] == "user"
    assert [r["tool_use_id"] for r in results["content"]] == ["t1", "t2"]
    assert received == [{"city": "Rajkot"}]


def test_invalid_tool_input_becomes_an_error_result():
    messages = FakeMessages(response("tool_use", [tool_use("t1")]), response())
    tool, _ = recording_tool(error=InvalidInputError("city is required."))

    reply = make_llm(messages).reply("s", [Turn("user", "hi")], [tool])

    assert reply == "Namaste"
    [result] = messages.calls[1]["messages"][-1]["content"]
    assert result == {"type": "tool_result", "tool_use_id": "t1", "content": "city is required.", "is_error": True}


def test_loop_stops_at_the_model_call_cap_and_returns_the_latest_text():
    messages = FakeMessages(
        response("tool_use", [text("Looking it up."), tool_use("t1")]), response("tool_use", [tool_use("t2")])
    )
    tool, received = recording_tool()

    reply = make_llm(messages).reply("s", [Turn("user", "hi")], [tool])

    assert len(messages.calls) == MAX_MODEL_CALLS
    assert len(received) == MAX_MODEL_CALLS - 1
    assert reply == "Looking it up."


def test_truncated_tool_call_is_not_executed():
    messages = FakeMessages(response("max_tokens", [text("Partial"), tool_use("t1")]))
    tool, received = recording_tool()

    reply = make_llm(messages).reply("s", [Turn("user", "hi")], [tool])

    assert reply == "Partial"
    assert received == []
    assert len(messages.calls) == 1


def test_refusal_after_a_tool_call_raises_model_refused():
    messages = FakeMessages(response("tool_use", [tool_use("t1")]), response("refusal", []))
    tool, _ = recording_tool()

    with pytest.raises(ModelRefusedError):
        make_llm(messages).reply("s", [Turn("user", "hi")], [tool])

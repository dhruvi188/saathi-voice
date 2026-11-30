import json

import httpx
import pytest

from app.core.errors import (
    InvalidInputError,
    ModelRefusedError,
    NotConfiguredError,
    ProviderAuthError,
    ProviderBusyError,
    ProviderUnavailableError,
    UnsupportedFeatureError,
)
from app.domain import Turn
from app.providers.llm.base import Tool
from app.providers.llm.chat_completions import GEMINI, GROQ, MAX_STEPS, SARVAM, ChatCompletionsLLM

URL = "https://sarvam.test/v1/chat/completions"


def completion(content=None, tool_calls=None, finish_reason="stop") -> httpx.Response:
    message = {"role": "assistant", "content": content}
    if tool_calls:
        message["tool_calls"] = tool_calls
    return httpx.Response(200, json={"choices": [{"index": 0, "message": message, "finish_reason": finish_reason}]})


def tool_call(name: str, arguments: str, call_id: str = "call-1") -> dict:
    return {"id": call_id, "type": "function", "function": {"name": name, "arguments": arguments}}


class Script:
    def __init__(self, *responses: httpx.Response):
        self.responses = list(responses)
        self.bodies: list[dict] = []
        self.headers: list[httpx.Headers] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.bodies.append(json.loads(request.content))
        self.headers.append(request.headers)
        return self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]


def make_llm(script: Script, api_key="sarvam-key", endpoint=SARVAM, reasoning="low") -> ChatCompletionsLLM:
    return ChatCompletionsLLM(
        endpoint,
        api_key=api_key,
        url=URL,
        model="sarvam-105b",
        reasoning_effort=reasoning,
        transport=httpx.MockTransport(script),
    )


def search_tool(calls: list[dict]) -> Tool:
    def handler(arguments: dict) -> dict:
        calls.append(arguments)
        if arguments.get("city") == "Nowhere":
            raise InvalidInputError("No hospitals found in that city.")
        return {"items": [{"name": "Sabarmati Demo Hospital"}]}

    schema = {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}
    return Tool(name="search_hospitals", description="Find hospitals", input_schema=schema, handler=handler)


def test_plain_reply_sends_model_system_turns_and_reasoning():
    script = Script(completion(" Namaste! "))

    reply = make_llm(script).reply("rules", [Turn("user", "hi")], [])

    body = script.bodies[0]
    assert reply == "Namaste!"
    assert script.headers[0]["api-subscription-key"] == "sarvam-key"
    assert body["model"] == "sarvam-105b"
    assert body["reasoning_effort"] == "low"
    assert body["messages"] == [{"role": "system", "content": "rules"}, {"role": "user", "content": "hi"}]
    assert "tools" not in body


def test_tool_call_round_trip_sends_results_back():
    calls: list[dict] = []
    call = tool_call("search_hospitals", '{"city": "Rajkot"}')
    script = Script(completion(tool_calls=[call], finish_reason="tool_calls"), completion("Found one hospital."))

    reply = make_llm(script).reply("rules", [Turn("user", "hospitals in Rajkot")], [search_tool(calls)])

    assert reply == "Found one hospital."
    assert calls == [{"city": "Rajkot"}]
    first, second = script.bodies
    assert first["tool_choice"] == "auto"
    assert first["tools"][0] == {
        "type": "function",
        "function": {
            "name": "search_hospitals",
            "description": "Find hospitals",
            "parameters": search_tool([]).input_schema,
        },
    }
    assert second["messages"][-2] == {"role": "assistant", "content": None, "tool_calls": [call]}
    assert second["messages"][-1]["role"] == "tool"
    assert second["messages"][-1]["tool_call_id"] == "call-1"
    assert json.loads(second["messages"][-1]["content"]) == {"items": [{"name": "Sabarmati Demo Hospital"}]}


@pytest.mark.parametrize(
    "call, expected_error",
    [
        (tool_call("search_hospitals", '{"city": "Nowhere"}'), "No hospitals found in that city."),
        (tool_call("search_hospitals", "{not json"), "Tool arguments were not valid JSON."),
        (tool_call("delete_everything", "{}"), "Unknown tool 'delete_everything'."),
    ],
)
def test_tool_failures_go_back_to_the_model_as_errors(call, expected_error):
    script = Script(completion(tool_calls=[call], finish_reason="tool_calls"), completion("Sorry."))

    make_llm(script).reply("rules", [Turn("user", "x")], [search_tool([])])

    assert json.loads(script.bodies[1]["messages"][-1]["content"]) == {"error": expected_error}


def test_tool_loop_stops_after_max_steps():
    script = Script(completion(tool_calls=[tool_call("search_hospitals", '{"city": "Surat"}')]))

    reply = make_llm(script).reply("rules", [Turn("user", "x")], [search_tool([])])

    assert reply == ""
    assert len(script.bodies) == MAX_STEPS


def test_content_filter_raises_model_refused():
    with pytest.raises(ModelRefusedError):
        make_llm(Script(completion("", finish_reason="content_filter"))).reply("s", [Turn("user", "x")], [])


@pytest.mark.parametrize(
    "response, expected",
    [
        (httpx.Response(403, json={"error": {"code": "invalid_api_key_error"}}), ProviderAuthError),
        (httpx.Response(402, json={"error": {"code": "insufficient_quota_error"}}), ProviderBusyError),
        (httpx.Response(429, json={"error": {"code": "rate_limit_exceeded_error"}}), ProviderBusyError),
        (httpx.Response(422, json={"error": {"code": "unprocessable_entity_error"}}), InvalidInputError),
        (httpx.Response(503, json={"error": {"code": "model_overloaded"}}), ProviderUnavailableError),
        (httpx.Response(200, json={"choices": []}), ProviderUnavailableError),
        (httpx.Response(200, text="<html>"), ProviderUnavailableError),
    ],
)
def test_http_errors_map_to_domain_errors(response, expected):
    with pytest.raises(expected):
        make_llm(Script(response)).reply("s", [Turn("user", "x")], [])


def test_unconfigured_and_photo_reading_raise_user_safe_errors():
    with pytest.raises(NotConfiguredError, match="SARVAM_API_KEY"):
        make_llm(Script(completion("x")), api_key="").reply("s", [Turn("user", "x")], [])
    with pytest.raises(UnsupportedFeatureError, match="photos"):
        make_llm(Script(completion("x"))).read_image("s", b"img", "image/png")


@pytest.mark.parametrize(
    "endpoint, header, value",
    [
        (SARVAM, "api-subscription-key", "k1"),
        (GROQ, "authorization", "Bearer k1"),
        (GEMINI, "authorization", "Bearer k1"),
    ],
    ids=["sarvam", "groq", "gemini"],
)
def test_each_endpoint_sends_its_own_auth_header(endpoint, header, value):
    script = Script(completion("ok"))

    make_llm(script, api_key="k1", endpoint=endpoint).reply("s", [Turn("user", "x")], [])

    assert script.headers[0][header] == value


def test_reasoning_effort_is_omitted_when_empty():
    script = Script(completion("ok"))

    make_llm(script, endpoint=GROQ, reasoning="").reply("s", [Turn("user", "x")], [])

    assert "reasoning_effort" not in script.bodies[0]


def test_gemini_tool_schema_drops_unsupported_keywords():
    script = Script(completion("ok"))
    tool = search_tool([])
    nested = {**tool.input_schema, "additionalProperties": False}

    make_llm(script, endpoint=GEMINI).reply(
        "s", [Turn("user", "x")], [Tool(tool.name, tool.description, nested, tool.handler)]
    )

    assert "additionalProperties" not in json.dumps(script.bodies[0]["tools"])


def test_other_endpoints_keep_the_schema_unchanged():
    script = Script(completion("ok"))
    tool = search_tool([])
    strict = {**tool.input_schema, "additionalProperties": False}

    make_llm(script, endpoint=GROQ).reply(
        "s", [Turn("user", "x")], [Tool(tool.name, tool.description, strict, tool.handler)]
    )

    assert script.bodies[0]["tools"][0]["function"]["parameters"]["additionalProperties"] is False


def test_gemini_reads_photos_as_inline_image_urls():
    script = Script(completion(" Rx: Paracetamol "))

    text = make_llm(script, endpoint=GEMINI).read_image("transcribe", b"\x89PNG", "image/png")

    content = script.bodies[0]["messages"][1]["content"]
    assert text == "Rx: Paracetamol"
    assert content[1]["image_url"]["url"].startswith("data:image/png;base64,")


def test_api_key_message_in_a_400_is_an_auth_error():
    body = {
        "error": {
            "code": 400,
            "message": "API key not valid. Please pass a valid API key.",
            "status": "INVALID_ARGUMENT",
        }
    }
    with pytest.raises(ProviderAuthError, match="GEMINI_API_KEY"):
        make_llm(Script(httpx.Response(400, json=body)), endpoint=GEMINI).reply("s", [Turn("user", "x")], [])

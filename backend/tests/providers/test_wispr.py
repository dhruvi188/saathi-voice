import asyncio
import base64
import json

import httpx
import pytest

from app.core.errors import InvalidInputError, NotConfiguredError, ProviderAuthError, ProviderUnavailableError
from app.domain import Transcript, Turn
from app.providers.stt.vocabulary import recognition_hints
from app.providers.stt.wispr import WisprFlowSTT

URL = "https://wispr.test/api"
WAV = b"RIFF\x00\x01binary\xffaudio"


class Recorder:
    def __init__(self, status: int = 200, body: dict | None = None):
        self.status = status
        self.body = body if body is not None else {"text": "  hello saathi  ", "detected_language": "en"}
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return httpx.Response(self.status, json=self.body)

    def payload(self) -> dict:
        return json.loads(self.requests[0].content)


def run(stt: WisprFlowSTT, language="en", conversation_id=None, history=None):
    return asyncio.run(stt.transcribe(WAV, language, conversation_id, history or []))


def make_stt(handler, api_key="secret-key") -> WisprFlowSTT:
    return WisprFlowSTT(api_key=api_key, url=URL, transport=httpx.MockTransport(handler))


def test_request_carries_url_auth_and_payload():
    recorder = Recorder()

    result = run(make_stt(recorder), language="hi")

    request = recorder.requests[0]
    assert request.method == "POST"
    assert str(request.url) == URL
    assert request.headers["Authorization"] == "Bearer secret-key"
    payload = recorder.payload()
    assert base64.b64decode(payload["audio"]) == WAV
    assert payload["language"] == ["hi"]
    assert payload["properties"] == {}
    assert payload["context"]["dictionary_context"] == recognition_hints("hi")
    assert "conversation" not in payload["context"]
    assert result == Transcript(text="hello saathi", detected_language="en")


def test_conversation_context_is_capped_at_last_six_turns():
    recorder = Recorder()
    history = [Turn("user" if i % 2 == 0 else "assistant", f"turn {i}") for i in range(8)]

    run(make_stt(recorder), conversation_id="conv-1", history=history)

    conversation = recorder.payload()["context"]["conversation"]
    assert conversation["id"] == "conv-1"
    assert conversation["messages"] == [{"role": t.role, "content": t.content} for t in history[2:]]


@pytest.mark.parametrize(
    "conversation_id, history", [("conv-1", []), (None, [Turn("user", "hi"), Turn("assistant", "hello")])]
)
def test_conversation_context_needs_both_id_and_history(conversation_id, history):
    recorder = Recorder()

    run(make_stt(recorder), conversation_id=conversation_id, history=history)

    assert "conversation" not in recorder.payload()["context"]


def test_missing_text_becomes_empty_transcript():
    result = run(make_stt(Recorder(body={})))

    assert result == Transcript(text="", detected_language=None)


@pytest.mark.parametrize(
    "status, error",
    [
        (401, ProviderAuthError),
        (400, InvalidInputError),
        (413, InvalidInputError),
        (429, ProviderUnavailableError),
        (500, ProviderUnavailableError),
    ],
)
def test_error_status_maps_to_domain_error(status, error):
    with pytest.raises(error):
        run(make_stt(Recorder(status=status, body={"error": "x"})))


def test_connection_failure_is_provider_unavailable():
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(ProviderUnavailableError):
        run(make_stt(refuse))


def test_unconfigured_raises_without_calling_the_service():
    recorder = Recorder()
    stt = make_stt(recorder, api_key="")

    assert stt.configured is False
    with pytest.raises(NotConfiguredError, match="WISPR_API_KEY"):
        run(stt)
    assert recorder.requests == []


def test_non_json_success_body_raises_provider_unavailable():
    stt = make_stt(lambda request: httpx.Response(200, text="<html>gateway</html>"))
    with pytest.raises(ProviderUnavailableError):
        run(stt)

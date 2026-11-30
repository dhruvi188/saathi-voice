import asyncio
import base64
import json

import httpx
import pytest

from app.core.errors import NotConfiguredError, ProviderAuthError, ProviderUnavailableError
from app.providers.tts.browser import BrowserTTS
from app.providers.tts.sarvam import SarvamTTS

URL = "https://sarvam.test/text-to-speech"
AUDIO = b"RIFF\x24\x00\x00\x00WAVEfmt "


def make_tts(handler, api_key="sarvam-key", speaker="") -> SarvamTTS:
    return SarvamTTS(
        api_key=api_key, url=URL, model="bulbul:v3", speaker=speaker, transport=httpx.MockTransport(handler)
    )


def ok(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"request_id": "r1", "audios": [base64.b64encode(AUDIO).decode()]})


def test_request_payload_and_decoded_audio():
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return ok(request)

    audio = asyncio.run(make_tts(handler).synthesize("નમસ્તે", "gu"))

    assert audio == AUDIO
    assert seen[0].headers["api-subscription-key"] == "sarvam-key"
    assert json.loads(seen[0].content) == {
        "text": "નમસ્તે",
        "language_code": "gu-IN",
        "model": "bulbul:v3",
        "pace": 0.95,
        "enable_preprocessing": True,
    }


def test_speaker_is_sent_only_when_set():
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        return ok(request)

    asyncio.run(make_tts(handler, speaker="priya").synthesize("hello", "en"))

    assert seen[0]["speaker"] == "priya"


def test_unconfigured_and_browser_provider_raise_not_configured():
    with pytest.raises(NotConfiguredError, match="SARVAM_API_KEY"):
        asyncio.run(make_tts(ok, api_key="").synthesize("hi", "en"))
    assert BrowserTTS().configured is False
    with pytest.raises(NotConfiguredError):
        asyncio.run(BrowserTTS().synthesize("hi", "en"))


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, json={"audios": []}),
        httpx.Response(200, json={"audios": ["not base64!!"]}),
        httpx.Response(200, text="<html>"),
        httpx.Response(500, json={"error": {"code": "internal_server_error"}}),
    ],
)
def test_bad_replies_are_unavailable(response):
    with pytest.raises(ProviderUnavailableError):
        asyncio.run(make_tts(lambda request: response).synthesize("hi", "en"))


def test_forbidden_is_auth_error():
    with pytest.raises(ProviderAuthError):
        asyncio.run(make_tts(lambda request: httpx.Response(403, json={})).synthesize("hi", "en"))

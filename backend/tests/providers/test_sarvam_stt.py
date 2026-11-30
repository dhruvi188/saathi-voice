import asyncio
import io
import json
import wave

import httpx
import pytest

from app.core.errors import (
    InvalidInputError,
    NotConfiguredError,
    ProviderAuthError,
    ProviderBusyError,
    ProviderUnavailableError,
)
from app.domain import Transcript
from app.providers.stt.sarvam import SarvamSTT
from app.providers.stt.vocabulary import recognition_hints

URL = "https://sarvam.test/speech-to-text"


def wav_of(seconds: float) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(16000)
        audio.writeframes(b"\x00\x00" * int(16000 * seconds))
    return buffer.getvalue()


def make_stt(handler, api_key="sarvam-key") -> SarvamSTT:
    return SarvamSTT(
        api_key=api_key, url=URL, model="saaras:v4", mode="codemix", transport=httpx.MockTransport(handler)
    )


def run(stt: SarvamSTT, wav: bytes | None = None, language="gu"):
    return asyncio.run(stt.transcribe(wav or wav_of(1), language, None, []))


def test_request_is_multipart_with_model_mode_language_and_keyterms():
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"transcript": " ઘૂંટણનું operation ", "language_code": "gu-IN"})

    transcript = run(make_stt(handler), language="gu")

    request = seen[0]
    body = request.content.decode("utf-8", errors="replace")
    assert str(request.url) == URL
    assert request.headers["api-subscription-key"] == "sarvam-key"
    assert request.headers["content-type"].startswith("multipart/form-data")
    for field, value in {"model": "saaras:v4", "mode": "codemix", "language_code": "gu-IN"}.items():
        assert f'name="{field}"\r\n\r\n{value}' in body
    assert f'name="keyterms"\r\n\r\n{json.dumps(recognition_hints("gu"), ensure_ascii=False)}' in body
    assert 'name="file"; filename="speech.wav"' in body
    assert transcript == Transcript(text="ઘૂંટણનું operation", detected_language="gu-IN")


@pytest.mark.parametrize("language, code", [("en", "en-IN"), ("hi", "hi-IN"), ("gu", "gu-IN")])
def test_language_maps_to_bcp47(language, code):
    seen: list[bytes] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.content)
        return httpx.Response(200, json={"transcript": "ok"})

    run(make_stt(handler), language=language)

    assert f'name="language_code"\r\n\r\n{code}'.encode() in seen[0]


def test_recording_over_thirty_seconds_is_rejected_without_calling_sarvam():
    calls: list[httpx.Request] = []
    stt = make_stt(lambda request: calls.append(request) or httpx.Response(200, json={"transcript": "x"}))

    with pytest.raises(InvalidInputError, match="30 seconds"):
        run(stt, wav=wav_of(31))
    assert calls == []


def test_unconfigured_raises_without_http_call():
    calls: list[httpx.Request] = []
    stt = make_stt(lambda request: calls.append(request) or httpx.Response(200), api_key="")

    with pytest.raises(NotConfiguredError, match="SARVAM_API_KEY"):
        run(stt)
    assert calls == []


@pytest.mark.parametrize(
    "status, body, expected",
    [
        (403, {"error": {"code": "invalid_api_key_error", "message": "bad"}}, ProviderAuthError),
        (400, {"error": {"code": "authentication_error", "message": "bad"}}, ProviderAuthError),
        (429, {"error": {"code": "rate_limit_exceeded_error", "message": "slow"}}, ProviderBusyError),
        (402, {"error": {"code": "insufficient_quota_error", "message": "quota"}}, ProviderBusyError),
        (400, {"error": {"code": "invalid_request_error", "message": "bad audio"}}, InvalidInputError),
        (503, {"error": {"code": "internal_server_error", "message": "down"}}, ProviderUnavailableError),
    ],
)
def test_errors_map_to_domain_errors(status, body, expected):
    with pytest.raises(expected):
        run(make_stt(lambda request: httpx.Response(status, json=body)))


def test_connection_error_and_non_json_body_are_unavailable():
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=request)

    with pytest.raises(ProviderUnavailableError):
        run(make_stt(refuse))
    with pytest.raises(ProviderUnavailableError):
        run(make_stt(lambda request: httpx.Response(200, text="<html>")))

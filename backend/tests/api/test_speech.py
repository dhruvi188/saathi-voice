from dataclasses import dataclass, field

import pytest

from app.api.deps import get_tts
from app.core.errors import NotConfiguredError
from app.main import app


@dataclass
class FakeTTS:
    configured: bool = True
    name: str = "fake-tts"
    audio: bytes = b"RIFFfake-wav"
    error: Exception | None = None
    calls: list[tuple[str, str]] = field(default_factory=list)

    async def synthesize(self, text: str, language: str) -> bytes:
        self.calls.append((text, language))
        if self.error:
            raise self.error
        return self.audio


@pytest.fixture
def fake_tts(client) -> FakeTTS:
    tts = FakeTTS()
    app.dependency_overrides[get_tts] = lambda: tts
    return tts


def test_status_reports_tts(client, fake_tts, session_headers):
    body = client.get("/api/v1/voice/status", headers=session_headers).json()

    assert body["tts"] is True
    assert body["tts_provider"] == "fake-tts"


def test_speak_returns_wav_audio(client, fake_tts, session_headers):
    response = client.post("/api/v1/voice/speak", json={"text": "नमस्ते", "language": "hi"}, headers=session_headers)

    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/wav"
    assert response.content == b"RIFFfake-wav"
    assert fake_tts.calls == [("नमस्ते", "hi")]


@pytest.mark.parametrize(
    "payload", [{"text": "", "language": "en"}, {"text": "x" * 1501}, {"text": "hi", "language": "fr"}]
)
def test_speak_rejects_invalid_payload(client, fake_tts, session_headers, payload):
    assert client.post("/api/v1/voice/speak", json=payload, headers=session_headers).status_code == 422
    assert fake_tts.calls == []


def test_speak_without_provider_returns_503_with_detail(client, fake_tts, session_headers):
    fake_tts.error = NotConfiguredError("Server voice not set. Add SARVAM_API_KEY to .env.")

    response = client.post("/api/v1/voice/speak", json={"text": "hello"}, headers=session_headers)

    assert response.status_code == 503
    assert "SARVAM_API_KEY" in response.json()["detail"]

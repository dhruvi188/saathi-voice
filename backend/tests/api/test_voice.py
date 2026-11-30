import pytest

from app.core.errors import NotConfiguredError
from app.domain import Turn

WAV = b"RIFF\x00\x00\x00\x00WAVEfmt fake-audio"


def transcribe(client, headers, audio=WAV, **form):
    return client.post(
        "/api/v1/voice/transcribe", files={"audio": ("clip.wav", audio, "audio/wav")}, data=form, headers=headers
    )


@pytest.mark.parametrize("voice, ai", [(True, True), (False, True), (True, False), (False, False)])
def test_status_reports_provider_flags_and_names(client, fake_stt, fake_llm, voice, ai):
    fake_stt.configured = voice
    fake_llm.configured = ai

    response = client.get("/api/v1/voice/status")

    body = response.json()
    assert {k: body[k] for k in ("voice", "ai", "voice_provider", "ai_provider")} == {
        "voice": voice,
        "ai": ai,
        "voice_provider": "fake-stt",
        "ai_provider": "fake-llm",
    }


def test_transcribe_without_conversation_sends_audio_and_language(client, session_headers, fake_stt):
    response = transcribe(client, session_headers, language="hi")

    assert response.status_code == 200
    assert response.json() == {"text": fake_stt.text, "detected_language": fake_stt.detected_language}
    assert fake_stt.calls == [{"wav": WAV, "language": "hi", "conversation_id": None, "history": []}]


def test_transcribe_defaults_to_english(client, session_headers, fake_stt):
    transcribe(client, session_headers)

    assert fake_stt.calls[0]["language"] == "en"


def test_transcribe_passes_spoken_history_without_documents(client, session_headers, fake_stt, fake_llm):
    conversation_id = client.post("/api/v1/conversations", json={}, headers=session_headers).json()["id"]
    client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"message": "What is this?", "document_text": "Private discharge summary"},
        headers=session_headers,
    )

    transcribe(client, session_headers, language="gu", conversation_id=conversation_id)

    assert fake_stt.calls[0]["conversation_id"] == conversation_id
    assert fake_stt.calls[0]["history"] == [Turn("user", "What is this?"), Turn("assistant", fake_llm.reply_text)]


def test_transcribe_with_other_sessions_conversation_is_not_found(
    client, session_headers, make_session_headers, fake_stt
):
    conversation_id = client.post("/api/v1/conversations", json={}, headers=make_session_headers()).json()["id"]

    response = transcribe(client, session_headers, conversation_id=conversation_id)

    assert response.status_code == 404
    assert fake_stt.calls == []


def test_empty_recording_is_rejected(client, session_headers, fake_stt):
    response = transcribe(client, session_headers, audio=b"")

    assert response.status_code == 400
    assert fake_stt.calls == []


def test_unsupported_language_is_rejected(client, session_headers, fake_stt):
    response = transcribe(client, session_headers, language="fr")

    assert response.status_code == 422
    assert fake_stt.calls == []


def test_unconfigured_stt_returns_503(client, session_headers, fake_stt):
    fake_stt.error = NotConfiguredError("Voice key not set. Add WISPR_API_KEY to .env, or type your question.")

    response = transcribe(client, session_headers)

    assert response.status_code == 503
    assert "WISPR_API_KEY" in response.json()["detail"]

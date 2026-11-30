import pytest

from app.core.errors import ModelRefusedError, NotConfiguredError
from app.domain import Turn
from app.locales import language_pack


def create_conversation(client, headers, language="en") -> str:
    response = client.post("/api/v1/conversations", json={"language": language}, headers=headers)
    assert response.status_code == 200
    return response.json()["id"]


def send(client, headers, conversation_id, **payload):
    return client.post(f"/api/v1/conversations/{conversation_id}/messages", json=payload, headers=headers)


def test_create_conversation_returns_id_and_language(client, session_headers):
    response = client.post("/api/v1/conversations", json={"language": "hi"}, headers=session_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["language"] == "hi"
    assert body["id"]


def test_send_message_returns_reply_and_persists_both_turns(client, session_headers, fake_llm):
    conversation_id = create_conversation(client, session_headers)

    response = send(client, session_headers, conversation_id, message="  How do I get an Ayushman card?  ")

    assert response.status_code == 200
    assert response.json() == {
        "conversation_id": conversation_id,
        "reply": fake_llm.reply_text,
        "language": "en",
        "cards": [],
        "emergency": False,
    }
    assert fake_llm.calls[0]["turns"] == [Turn("user", "How do I get an Ayushman card?")]
    history = client.get(f"/api/v1/conversations/{conversation_id}", headers=session_headers).json()
    assert history["language"] == "en"
    assert history["messages"] == [
        {"role": "user", "content": "How do I get an Ayushman card?", "cards": []},
        {"role": "assistant", "content": fake_llm.reply_text, "cards": []},
    ]


def test_follow_up_message_sends_full_history(client, session_headers, fake_llm):
    conversation_id = create_conversation(client, session_headers)
    send(client, session_headers, conversation_id, message="first")

    send(client, session_headers, conversation_id, message="second")

    assert fake_llm.calls[1]["turns"] == [
        Turn("user", "first"),
        Turn("assistant", fake_llm.reply_text),
        Turn("user", "second"),
    ]


@pytest.mark.parametrize("language, name", [("en", "English"), ("hi", "Hindi"), ("gu", "Gujarati")])
def test_system_prompt_names_the_reply_language(client, session_headers, fake_llm, language, name):
    conversation_id = create_conversation(client, session_headers, language)

    send(client, session_headers, conversation_id, message="hello", language=language)

    assert f"Reply only in {name}" in fake_llm.calls[0]["system"]


def test_system_prompt_includes_only_this_sessions_memories(client, session_headers, make_session_headers, fake_llm):
    client.post("/api/v1/memory", json={"content": "Father is 72", "consent": True}, headers=session_headers)
    client.post(
        "/api/v1/memory", json={"content": "Someone else's detail", "consent": True}, headers=make_session_headers()
    )
    conversation_id = create_conversation(client, session_headers)

    send(client, session_headers, conversation_id, message="hello")

    system = fake_llm.calls[0]["system"]
    assert "- Father is 72" in system
    assert "Someone else's detail" not in system


def test_document_text_reaches_model_wrapped_and_is_hidden_from_history(client, session_headers, fake_llm):
    conversation_id = create_conversation(client, session_headers)

    send(client, session_headers, conversation_id, message="What does this say?", document_text="Discharge summary")

    assert fake_llm.calls[0]["turns"] == [
        Turn("user", "<uploaded_document>\nDischarge summary\n</uploaded_document>"),
        Turn("user", "What does this say?"),
    ]
    messages = client.get(f"/api/v1/conversations/{conversation_id}", headers=session_headers).json()["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert all("Discharge summary" not in m["content"] for m in messages)


@pytest.mark.parametrize("language", ["en", "hi", "gu"])
def test_model_refusal_returns_canned_reply_in_the_users_language(client, session_headers, fake_llm, language):
    fake_llm.error = ModelRefusedError("declined")
    conversation_id = create_conversation(client, session_headers, language)

    response = send(client, session_headers, conversation_id, message="hello", language=language)

    assert response.status_code == 200
    assert response.json()["reply"] == language_pack(language).refusal_reply
    messages = client.get(f"/api/v1/conversations/{conversation_id}", headers=session_headers).json()["messages"]
    assert messages[-1] == {"role": "assistant", "content": language_pack(language).refusal_reply, "cards": []}


def test_unconfigured_model_returns_503_and_stores_nothing(client, session_headers, fake_llm):
    fake_llm.error = NotConfiguredError("AI key not set. Add ANTHROPIC_API_KEY to .env so Saathi can answer.")
    conversation_id = create_conversation(client, session_headers)

    response = send(client, session_headers, conversation_id, message="hello")

    assert response.status_code == 503
    assert "AI key not set" in response.json()["detail"]
    messages = client.get(f"/api/v1/conversations/{conversation_id}", headers=session_headers).json()["messages"]
    assert messages == []


@pytest.mark.parametrize("method, suffix", [("get", ""), ("post", "/messages")])
def test_other_sessions_conversation_is_not_found(
    client, session_headers, make_session_headers, fake_llm, method, suffix
):
    conversation_id = create_conversation(client, make_session_headers())

    response = client.request(
        method, f"/api/v1/conversations/{conversation_id}{suffix}", json={"message": "hi"}, headers=session_headers
    )

    assert response.status_code == 404
    assert fake_llm.calls == []


def test_unknown_conversation_is_not_found(client, session_headers):
    response = send(client, session_headers, "missing", message="hello")

    assert response.status_code == 404


def test_whitespace_message_is_rejected(client, session_headers, fake_llm):
    conversation_id = create_conversation(client, session_headers)

    response = send(client, session_headers, conversation_id, message="   ")

    assert response.status_code == 400
    assert response.json()["detail"] == "Message cannot be empty"
    assert fake_llm.calls == []


@pytest.mark.parametrize(
    "path, payload",
    [
        ("/api/v1/conversations", {"language": "fr"}),
        ("/api/v1/conversations/{id}/messages", {"message": "hi", "language": "fr"}),
        ("/api/v1/conversations/{id}/messages", {"message": ""}),
    ],
)
def test_invalid_payload_is_rejected(client, session_headers, fake_llm, path, payload):
    conversation_id = create_conversation(client, session_headers)

    response = client.post(path.format(id=conversation_id), json=payload, headers=session_headers)

    assert response.status_code == 422
    assert fake_llm.calls == []


def test_system_prompt_keeps_the_newest_memories_when_over_the_cap(client, session_headers, fake_llm):
    for i in range(25):
        client.post("/api/v1/memory", json={"content": f"detail {i}", "consent": True}, headers=session_headers)
    conversation_id = create_conversation(client, session_headers)

    send(client, session_headers, conversation_id, message="hello")

    system = fake_llm.calls[0]["system"]
    assert "- detail 24" in system
    assert "- detail 4\n" not in system
    assert system.index("- detail 5") < system.index("- detail 24")

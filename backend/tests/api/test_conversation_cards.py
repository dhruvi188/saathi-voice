import pytest

from app.core.errors import NotConfiguredError, ProviderUnavailableError
from app.locales import language_pack
from app.safety.emergency import emergency_reply

GRIEVANCE = {
    "hospital_name": "Tapi Demo General Hospital",
    "issue_type": "asked_to_pay",
    "summary": "The hospital asked for 5000 rupees for a covered delivery.",
    "amount_charged": 5000,
    "evidence_to_attach": ["Bill", "Ayushman card"],
    "missing_details": ["Patient name"],
}


def create(client, headers, language="en") -> str:
    return client.post("/api/v1/conversations", json={"language": language}, headers=headers).json()["id"]


def send(client, headers, conversation_id, message, **payload):
    return client.post(
        f"/api/v1/conversations/{conversation_id}/messages", json={"message": message, **payload}, headers=headers
    )


def listed(client, headers) -> list[dict]:
    return client.get("/api/v1/conversations", headers=headers).json()


def test_saathi_is_offered_all_tools(client, session_headers, fake_llm):
    send(client, session_headers, create(client, session_headers), "hello")

    assert fake_llm.calls[0]["tools"] == ["search_hospitals", "add_journey_task", "prepare_grievance", "suggest_memory"]


def test_tool_cards_are_returned_and_stored_on_the_reply(client, session_headers, fake_llm):
    fake_llm.tool_calls = [
        ("search_hospitals", {"city": "Ahmedabad", "treatment": "knee replacement"}),
        ("add_journey_task", {"title": "Carry Aadhaar card"}),
        ("suggest_memory", {"content": "Father is 72"}),
    ]
    conversation_id = create(client, session_headers)

    body = send(client, session_headers, conversation_id, "Knee operation hospital in Ahmedabad").json()

    assert body["emergency"] is False
    assert [card["type"] for card in body["cards"]] == ["hospitals", "task_added", "memory_suggestion"]
    hospitals = body["cards"][0]
    assert hospitals["query"] == {"city": "Ahmedabad", "treatment": "knee replacement"}
    assert hospitals["items"][0]["name"] == "Sabarmati Demo Civil Hospital"
    assert "hospitals.pmjay.gov.in" in hospitals["data_label"]
    assert hospitals["data_source"] == "demo"
    assert body["cards"][1]["task"]["source"] == "saathi"
    messages = client.get(f"/api/v1/conversations/{conversation_id}", headers=session_headers).json()["messages"]
    assert messages[-1]["cards"] == body["cards"]
    assert client.get("/api/v1/journey/tasks", headers=session_headers).json()[0]["title"] == "Carry Aadhaar card"
    assert client.get("/api/v1/memory", headers=session_headers).json() == []


def test_grievance_tool_saves_a_draft_linked_to_the_conversation(client, session_headers, fake_llm):
    fake_llm.tool_calls = [("prepare_grievance", GRIEVANCE)]

    body = send(client, session_headers, create(client, session_headers), "Please prepare the complaint").json()

    [card] = body["cards"]
    assert card["type"] == "grievance_draft"
    assert card["draft"]["where_to_submit"] == [
        {"channel": "Helpline", "detail": "Call 14555"},
        {"channel": "Online", "detail": "cgrms.pmjay.gov.in"},
    ]
    assert client.get("/api/v1/grievances", headers=session_headers).json() == [card["draft"]]


def test_tool_rows_are_rolled_back_when_the_reply_fails(client, session_headers, fake_llm):
    fake_llm.tool_calls = [("add_journey_task", {"title": "Carry Aadhaar card"})]
    fake_llm.error = ProviderUnavailableError("Saathi couldn't reach the AI service. Please try again.")

    response = send(client, session_headers, create(client, session_headers), "What should I carry?")

    assert response.status_code == 502
    assert client.get("/api/v1/journey/tasks", headers=session_headers).json() == []


def test_emergency_card_is_prepended_and_the_model_still_answers(client, session_headers, fake_llm):
    fake_llm.tool_calls = [("add_journey_task", {"title": "Go to the emergency room"})]

    body = send(client, session_headers, create(client, session_headers), "My father has chest pain").json()

    assert body["emergency"] is True
    assert body["reply"] == fake_llm.reply_text
    assert [card["type"] for card in body["cards"]] == ["emergency", "task_added"]
    assert body["cards"][0]["numbers"] == [
        {"label": "Ambulance", "number": "108"},
        {"label": "Emergency", "number": "112"},
    ]


@pytest.mark.parametrize(
    "language, message",
    [("en", "She can't breathe"), ("hi", "माँ बेहोश हो गई है"), ("gu", "પપ્પાને છાતીમાં દુખાવો થાય છે")],
)
def test_emergency_survives_an_ai_outage(client, session_headers, fake_llm, language, message):
    fake_llm.error = NotConfiguredError("AI key not set. Add ANTHROPIC_API_KEY to .env so Saathi can answer.")
    conversation_id = create(client, session_headers, language)

    response = send(client, session_headers, conversation_id, message, language=language)

    assert response.status_code == 200
    body = response.json()
    assert body["emergency"] is True
    assert body["reply"] == emergency_reply(language)
    assert body["cards"][0]["type"] == "emergency"
    messages = client.get(f"/api/v1/conversations/{conversation_id}", headers=session_headers).json()["messages"]
    assert messages[-1] == {"role": "assistant", "content": emergency_reply(language), "cards": body["cards"]}


def test_empty_model_reply_is_replaced(client, session_headers, fake_llm):
    fake_llm.reply_text = ""

    body = send(client, session_headers, create(client, session_headers), "hello").json()

    assert body["reply"] == language_pack("en").no_answer_reply


def test_conversations_are_listed_newest_first_with_titles(client, session_headers, make_session_headers):
    older = create(client, session_headers, "hi")
    newer = create(client, session_headers)
    long_question = "How do I get the Ayushman card for my father who lives with us in Surat?"
    send(client, session_headers, older, long_question)

    rows = listed(client, session_headers)

    assert [row["id"] for row in rows] == [older, newer]
    assert rows[0]["title"] == long_question[:60]
    assert rows[0]["language"] == "hi"
    assert rows[0]["updated_at"] > rows[0]["created_at"]
    assert rows[1]["title"] == "New conversation"
    assert listed(client, make_session_headers()) == []


def test_delete_conversation_removes_it_and_keeps_the_grievance(client, session_headers, fake_llm):
    fake_llm.tool_calls = [("prepare_grievance", GRIEVANCE)]
    conversation_id = create(client, session_headers)
    send(client, session_headers, conversation_id, "complaint")

    response = client.delete(f"/api/v1/conversations/{conversation_id}", headers=session_headers)

    assert response.json() == {"deleted": True}
    assert client.get(f"/api/v1/conversations/{conversation_id}", headers=session_headers).status_code == 404
    assert listed(client, session_headers) == []
    assert len(client.get("/api/v1/grievances", headers=session_headers).json()) == 1


def test_other_session_cannot_delete_a_conversation(client, session_headers, make_session_headers):
    conversation_id = create(client, session_headers)

    response = client.delete(f"/api/v1/conversations/{conversation_id}", headers=make_session_headers())

    assert response.status_code == 404
    assert [row["id"] for row in listed(client, session_headers)] == [conversation_id]


def test_a_repeated_tool_call_shows_its_card_once(client, session_headers, fake_llm):
    search = ("search_hospitals", {"city": "Ahmedabad", "treatment": "knee"})
    fake_llm.tool_calls = [search, search]

    body = send(client, session_headers, create(client, session_headers), "hospitals for knee in Ahmedabad").json()

    assert [card["type"] for card in body["cards"]] == ["hospitals"]

import pytest

from app.core.database import SessionLocal
from app.core.errors import InvalidInputError
from app.locales import merged_terms
from app.models import Grievance, JourneyTask, SavedMemory
from app.providers.hospitals import DEMO_DATA
from app.providers.hospitals.demo import DemoHospitalDirectory
from app.services.agent_tools import build_tools

SESSION = "tool-session"


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture
def cards() -> list[dict]:
    return []


@pytest.fixture
def tools(db, cards) -> dict:
    built = build_tools(
        db,
        SESSION,
        "conversation-1",
        DemoHospitalDirectory(DEMO_DATA, merged_terms("treatment_terms"), merged_terms("city_aliases")),
        cards,
    )
    return {tool.name: tool for tool in built}


def test_every_schema_is_strict_ready(tools):
    for tool in tools.values():
        schema = tool.input_schema
        assert schema["additionalProperties"] is False
        assert set(schema["required"]) <= set(schema["properties"])
        assert tool.description


def test_search_hospitals_appends_a_card_only_when_something_matches(tools, cards):
    found = tools["search_hospitals"].handler({"city": "Vadodara", "treatment": "हृदय"})
    missing = tools["search_hospitals"].handler({"city": "Shillong"})

    assert [item["name"] for item in found["items"]] == ["Alkapuri Demo Heart Hospital"]
    assert missing["items"] == []
    assert [card["type"] for card in cards] == ["hospitals"]
    assert cards[0]["query"] == {"city": "Vadodara", "treatment": "हृदय"}


def test_add_journey_task_creates_a_saathi_task(tools, cards, db):
    result = tools["add_journey_task"].handler({"title": "  Carry Aadhaar card "})

    [task] = db.query(JourneyTask).filter_by(session_id=SESSION).all()
    assert (task.title, task.source, task.status) == ("Carry Aadhaar card", "saathi", "pending")
    assert cards == [{"type": "task_added", "task": result["task"]}]


def test_prepare_grievance_saves_a_draft_with_where_to_submit(tools, cards, db):
    result = tools["prepare_grievance"].handler(
        {
            "hospital_name": "Tapi Demo General Hospital",
            "issue_type": "asked_to_pay",
            "summary": "Asked for money for a covered delivery.",
            "amount_charged": 5000,
            "incident_date": "12 November",
            "evidence_to_attach": ["Bill", " "],
            "missing_details": ["Patient name"],
        }
    )

    [row] = db.query(Grievance).filter_by(session_id=SESSION).all()
    draft = result["draft"]
    assert row.conversation_id == "conversation-1"
    assert draft["amount_charged"] == 5000
    assert draft["patient_name"] is None
    assert draft["evidence_to_attach"] == ["Bill"]
    assert {"channel": "Helpline", "detail": "Call 14555"} in draft["where_to_submit"]
    assert cards == [{"type": "grievance_draft", "draft": draft}]


def test_suggest_memory_only_suggests(tools, cards, db):
    result = tools["suggest_memory"].handler({"content": "Father is 72"})

    assert result == {"shown_to_user": True, "saved": False}
    assert cards == [{"type": "memory_suggestion", "content": "Father is 72"}]
    assert db.query(SavedMemory).count() == 0


@pytest.mark.parametrize(
    "name, arguments",
    [
        ("search_hospitals", {"city": " "}),
        ("add_journey_task", {"title": ""}),
        ("add_journey_task", {"title": "x" * 201}),
        ("prepare_grievance", {"hospital_name": "A", "issue_type": "bribe", "summary": "s"}),
        ("prepare_grievance", {"hospital_name": "A", "issue_type": "other", "summary": "s", "amount_charged": -1}),
        ("prepare_grievance", {"hospital_name": "", "issue_type": "other", "summary": "s"}),
        ("suggest_memory", {"content": "  "}),
    ],
)
def test_invalid_arguments_raise_invalid_input_and_add_no_card(tools, cards, name, arguments):
    with pytest.raises(InvalidInputError):
        tools[name].handler(arguments)

    assert cards == []


def test_only_lookups_and_suggestions_are_read_only(tools):
    assert {name for name, tool in tools.items() if tool.read_only} == {"search_hospitals", "suggest_memory"}

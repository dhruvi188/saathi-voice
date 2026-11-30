from app.domain import Turn
from app.models import Message
from app.prompts import load_prompt
from app.services.conversation_service import DIGITS_RULE, DOCUMENT_ROLE, build_system_prompt, model_turns, spoken_turns

HISTORY = [
    Message(role=DOCUMENT_ROLE, content="Discharge summary"),
    Message(role="user", content="What does it say?"),
    Message(role="assistant", content="It says you were discharged."),
]


def test_model_turns_wrap_documents_as_user_turns():
    assert model_turns(HISTORY) == [
        Turn("user", "<uploaded_document>\nDischarge summary\n</uploaded_document>"),
        Turn("user", "What does it say?"),
        Turn("assistant", "It says you were discharged."),
    ]


def test_spoken_turns_drop_documents():
    assert spoken_turns(HISTORY) == [
        Turn("user", "What does it say?"),
        Turn("assistant", "It says you were discharged."),
    ]


def test_system_prompt_has_base_prompt_language_and_memories():
    prompt = build_system_prompt("gu", ["Father is 72", "Lives in Surat"])

    assert prompt.startswith(load_prompt("saathi_system"))
    assert "Reply only in Gujarati (ગુજરાતી)," in prompt
    assert "- Father is 72\n- Lives in Surat" in prompt
    assert prompt.index("Lives in Surat") < prompt.index("Reply only in")


def test_system_prompt_without_memories_has_no_memory_section():
    prompt = build_system_prompt("en", [])

    assert "Reply only in English, even if" in prompt
    assert prompt.endswith(DIGITS_RULE)
    assert "Details the user chose to save" not in prompt

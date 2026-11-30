from dataclasses import asdict

from sqlalchemy.orm import Session

from app.core.errors import InvalidInputError
from app.providers.hospitals.base import HospitalDirectory
from app.providers.llm.base import Tool
from app.services.grievance_service import ISSUE_TYPES, create_grievance, grievance_dict
from app.services.journey_service import add_task, task_dict

HOSPITAL_RESULTS = 5
MAX_FIELD_CHARS = 200
MAX_TEXT_CHARS = 1000

SEARCH_HOSPITALS_SCHEMA = {
    "type": "object",
    "properties": {
        "city": {"type": "string", "description": "City or district the user named, for example Ahmedabad."},
        "treatment": {
            "type": "string",
            "description": "Treatment or condition in the user's words, for example knee replacement. Omit if unknown.",
        },
    },
    "required": ["city"],
    "additionalProperties": False,
}

ADD_JOURNEY_TASK_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {
            "type": "string",
            "description": "One short next step in the user's language, for example: Take Aadhaar card to the Ayushman Mitra desk.",
        }
    },
    "required": ["title"],
    "additionalProperties": False,
}

PREPARE_GRIEVANCE_SCHEMA = {
    "type": "object",
    "properties": {
        "hospital_name": {"type": "string", "description": "Hospital name as the user confirmed it."},
        "issue_type": {"type": "string", "enum": list(ISSUE_TYPES)},
        "summary": {"type": "string", "description": "What happened, in 2 to 4 plain sentences."},
        "patient_name": {"type": "string", "description": "Patient's name, only if the user gave it."},
        "incident_date": {"type": "string", "description": "Date of the incident as the user said it."},
        "amount_charged": {"type": "integer", "description": "Rupees the hospital asked for or took, if any."},
        "evidence_to_attach": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Bills, receipts, Ayushman card, discharge papers and other proof the user should attach.",
        },
        "missing_details": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Details still needed for the complaint that the user has not given yet.",
        },
    },
    "required": ["hospital_name", "issue_type", "summary", "evidence_to_attach", "missing_details"],
    "additionalProperties": False,
}

SUGGEST_MEMORY_SCHEMA = {
    "type": "object",
    "properties": {
        "content": {
            "type": "string",
            "description": "One short sentence to remember, for example: Father is 72 and has diabetes.",
        }
    },
    "required": ["content"],
    "additionalProperties": False,
}


def _required_text(arguments: dict, key: str, max_chars: int = MAX_FIELD_CHARS) -> str:
    value = _optional_text(arguments, key, max_chars)
    if value is None:
        raise InvalidInputError(f"{key} is required.")
    return value


def _optional_text(arguments: dict, key: str, max_chars: int = MAX_FIELD_CHARS) -> str | None:
    value = str(arguments.get(key) or "").strip()
    if len(value) > max_chars:
        raise InvalidInputError(f"{key} must be at most {max_chars} characters.")
    return value or None


def _strings(arguments: dict, key: str) -> list[str]:
    return [str(item).strip() for item in arguments.get(key) or [] if str(item).strip()]


def build_tools(
    db: Session,
    session_id: str,
    conversation_id: str,
    hospitals: HospitalDirectory,
    cards: list[dict],
) -> list[Tool]:
    def search_hospitals(arguments: dict) -> dict:
        city = _required_text(arguments, "city")
        treatment = _optional_text(arguments, "treatment")
        items = [asdict(result) for result in hospitals.search(city, treatment, HOSPITAL_RESULTS)]
        if items:
            cards.append(
                {
                    "type": "hospitals",
                    "query": {"city": city, "treatment": treatment},
                    "items": items,
                    "data_label": hospitals.data_label,
                    "data_source": hospitals.name,
                }
            )
        return {"items": items, "data_label": hospitals.data_label}

    def add_journey_task(arguments: dict) -> dict:
        task = task_dict(add_task(db, session_id, _required_text(arguments, "title"), "saathi"))
        cards.append({"type": "task_added", "task": task})
        return {"task": task}

    def prepare_grievance(arguments: dict) -> dict:
        issue_type = arguments.get("issue_type")
        if issue_type not in ISSUE_TYPES:
            raise InvalidInputError(f"issue_type must be one of: {', '.join(ISSUE_TYPES)}.")
        amount = arguments.get("amount_charged")
        if amount is not None and (not isinstance(amount, int) or amount < 0):
            raise InvalidInputError("amount_charged must be a whole number of rupees.")
        grievance = create_grievance(
            db,
            session_id=session_id,
            conversation_id=conversation_id,
            hospital_name=_required_text(arguments, "hospital_name"),
            issue_type=issue_type,
            summary=_required_text(arguments, "summary", MAX_TEXT_CHARS),
            patient_name=_optional_text(arguments, "patient_name"),
            incident_date=_optional_text(arguments, "incident_date"),
            amount_charged=amount,
            evidence_to_attach=_strings(arguments, "evidence_to_attach"),
            missing_details=_strings(arguments, "missing_details"),
        )
        draft = grievance_dict(grievance)
        cards.append({"type": "grievance_draft", "draft": draft})
        return {"draft": draft}

    def suggest_memory(arguments: dict) -> dict:
        content = _required_text(arguments, "content", MAX_TEXT_CHARS)
        cards.append({"type": "memory_suggestion", "content": content})
        return {"shown_to_user": True, "saved": False}

    return [
        Tool(
            name="search_hospitals",
            description=(
                "Search the hospital directory by city and, optionally, treatment. Returns demo data that the user "
                "must confirm on hospitals.pmjay.gov.in or with the hospital's Ayushman Mitra. The results are shown "
                "to the user on screen."
            ),
            input_schema=SEARCH_HOSPITALS_SCHEMA,
            handler=search_hospitals,
            read_only=True,
        ),
        Tool(
            name="add_journey_task",
            description="Add one next step to the user's journey checklist. The new task is shown to the user.",
            input_schema=ADD_JOURNEY_TASK_SCHEMA,
            handler=add_journey_task,
        ),
        Tool(
            name="prepare_grievance",
            description=(
                "Save a complaint draft about a hospital problem under PM-JAY and show it to the user with where to "
                "submit it. It does not submit the complaint."
            ),
            input_schema=PREPARE_GRIEVANCE_SCHEMA,
            handler=prepare_grievance,
        ),
        Tool(
            name="suggest_memory",
            description=(
                "Suggest one detail for the user to save for later conversations. It is shown with a Save button; "
                "nothing is saved unless the user taps it."
            ),
            input_schema=SUGGEST_MEMORY_SCHEMA,
            handler=suggest_memory,
            read_only=True,
        ),
    ]

import json
from dataclasses import dataclass

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.clock import iso, utcnow
from app.core.errors import ModelRefusedError, SaathiError
from app.domain import Turn
from app.locales import language_pack
from app.models import Conversation, Grievance, Message, SavedMemory
from app.prompts import load_prompt
from app.providers.hospitals.base import HospitalDirectory
from app.providers.llm.base import LanguageModel
from app.safety.emergency import detect_emergency, emergency_card, emergency_reply
from app.services.agent_tools import build_tools

DOCUMENT_ROLE = "document"
MAX_MEMORIES = 20
DIGITS_RULE = (
    "Write numbers, doses, amounts, dates, phone numbers and website addresses exactly as written and in digits "
    "(500 mg, ₹20,000, 14555), never spelled out in words."
)
MAX_CONVERSATIONS = 100
TITLE_CHARS = 60
UNTITLED = "New conversation"


@dataclass(frozen=True)
class Answer:
    reply: str
    cards: list[dict]
    emergency: bool


def find_conversation(db: Session, conversation_id: str, session_id: str) -> Conversation | None:
    return db.query(Conversation).filter_by(id=conversation_id, session_id=session_id).first()


def load_history(db: Session, conversation_id: str) -> list[Message]:
    return db.query(Message).filter_by(conversation_id=conversation_id).order_by(Message.id).all()


def spoken_turns(history: list[Message]) -> list[Turn]:
    return [Turn(m.role, m.content) for m in history if m.role != DOCUMENT_ROLE]


def transcript(history: list[Message]) -> list[dict]:
    return [
        {"role": m.role, "content": m.content, "cards": json.loads(m.cards)} for m in history if m.role != DOCUMENT_ROLE
    ]


def model_turns(history: list[Message]) -> list[Turn]:
    return [
        (
            Turn("user", f"<uploaded_document>\n{m.content}\n</uploaded_document>")
            if m.role == DOCUMENT_ROLE
            else Turn(m.role, m.content)
        )
        for m in history
    ]


def conversation_titles(db: Session, conversation_ids: list[str]) -> dict[str, str]:
    first_user_message = (
        db.query(func.min(Message.id))
        .filter(Message.conversation_id.in_(conversation_ids), Message.role == "user")
        .group_by(Message.conversation_id)
    )
    rows = db.query(Message.conversation_id, Message.content).filter(Message.id.in_(first_user_message)).all()
    titles = {conversation_id: content[:TITLE_CHARS] for conversation_id, content in rows}
    return {conversation_id: titles.get(conversation_id, UNTITLED) for conversation_id in conversation_ids}


def list_conversations(db: Session, session_id: str) -> list[dict]:
    conversations = (
        db.query(Conversation)
        .filter_by(session_id=session_id)
        .order_by(Conversation.updated_at.desc(), Conversation.created_at.desc())
        .limit(MAX_CONVERSATIONS)
        .all()
    )
    titles = conversation_titles(db, [c.id for c in conversations])
    return [
        {
            "id": c.id,
            "language": c.language,
            "title": titles[c.id],
            "created_at": iso(c.created_at),
            "updated_at": iso(c.updated_at),
        }
        for c in conversations
    ]


def delete_conversation(db: Session, conversation: Conversation) -> None:
    db.query(Message).filter_by(conversation_id=conversation.id).delete()
    db.query(Grievance).filter_by(session_id=conversation.session_id, conversation_id=conversation.id).update(
        {Grievance.conversation_id: None}
    )
    db.delete(conversation)


def consented_memories(db: Session, session_id: str) -> list[str]:
    rows = (
        db.query(SavedMemory)
        .filter_by(session_id=session_id, consented=True)
        .order_by(SavedMemory.id.desc())
        .limit(MAX_MEMORIES)
    )
    return [row.content for row in reversed(rows.all())]


def build_system_prompt(language: str, memories: list[str]) -> str:
    pack = language_pack(language)
    label = pack.name if pack.native_name == pack.name else f"{pack.name} ({pack.native_name})"
    saved = "".join(f"- {m}\n" for m in memories)
    profile = f"Details the user chose to save earlier:\n{saved}\n" if memories else ""
    profile += (
        f"Reply only in {label}, even if earlier messages, saved details or a document use another language. "
        f"{DIGITS_RULE}"
    )
    return f"{load_prompt('saathi_system')}\n\n{profile}"


def answer(
    db: Session,
    llm: LanguageModel,
    hospitals: HospitalDirectory,
    conversation: Conversation,
    message: str,
    language: str,
    document_text: str | None,
) -> Answer:
    if document_text:
        db.add(Message(conversation_id=conversation.id, role=DOCUMENT_ROLE, content=document_text))
    db.add(Message(conversation_id=conversation.id, role="user", content=message))
    db.flush()
    emergency = detect_emergency(message)
    cards = [emergency_card()] if emergency else []
    tools = build_tools(db, conversation.session_id, conversation.id, hospitals, cards)
    system = build_system_prompt(language, consented_memories(db, conversation.session_id))
    try:
        reply = (
            llm.reply(system, model_turns(load_history(db, conversation.id)), tools)
            or language_pack(language).no_answer_reply
        )
    except ModelRefusedError:
        reply = language_pack(language).refusal_reply
    except SaathiError:
        if not emergency:
            raise
        reply = emergency_reply(language)
    cards = _unique(cards)
    db.add(
        Message(
            conversation_id=conversation.id,
            role="assistant",
            content=reply,
            cards=json.dumps(cards, ensure_ascii=False),
        )
    )
    conversation.updated_at = utcnow()
    db.commit()
    return Answer(reply=reply, cards=cards, emergency=emergency)


def _unique(cards: list[dict]) -> list[dict]:
    return list({json.dumps(card, sort_keys=True, ensure_ascii=False): card for card in cards}.values())

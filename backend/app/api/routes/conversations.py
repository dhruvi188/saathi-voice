from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import active_session, get_db, get_hospitals, get_llm, rate_limited
from app.core.clock import utcnow
from app.models import Conversation
from app.providers.hospitals.base import HospitalDirectory
from app.providers.llm.base import LanguageModel
from app.safety.pipeline import validate_user_input
from app.schemas import ConversationCreate, MessageCreate
from app.services import conversation_service

router = APIRouter()


def require_conversation(db: Session, conversation_id: str, session_id: str) -> Conversation:
    conversation = conversation_service.find_conversation(db, conversation_id, session_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.post("")
def create_conversation(
    payload: ConversationCreate, db: Session = Depends(get_db), session_id: str = Depends(active_session)
) -> dict:
    conversation_id = str(uuid4())
    now = utcnow()
    db.add(
        Conversation(
            id=conversation_id, session_id=session_id, language=payload.language, created_at=now, updated_at=now
        )
    )
    db.commit()
    return {"id": conversation_id, "language": payload.language}


@router.get("")
def list_conversations(db: Session = Depends(get_db), session_id: str = Depends(active_session)) -> list[dict]:
    return conversation_service.list_conversations(db, session_id)


@router.post("/{conversation_id}/messages", dependencies=[Depends(rate_limited)])
def send_message(
    conversation_id: str,
    payload: MessageCreate,
    db: Session = Depends(get_db),
    session_id: str = Depends(active_session),
    llm: LanguageModel = Depends(get_llm),
    hospitals: HospitalDirectory = Depends(get_hospitals),
) -> dict:
    conversation = require_conversation(db, conversation_id, session_id)
    message = validate_user_input(payload.message)
    answer = conversation_service.answer(
        db, llm, hospitals, conversation, message, payload.language, payload.document_text
    )
    return {
        "conversation_id": conversation_id,
        "reply": answer.reply,
        "language": payload.language,
        "cards": answer.cards,
        "emergency": answer.emergency,
    }


@router.get("/{conversation_id}")
def get_conversation(
    conversation_id: str, db: Session = Depends(get_db), session_id: str = Depends(active_session)
) -> dict:
    conversation = require_conversation(db, conversation_id, session_id)
    messages = conversation_service.transcript(conversation_service.load_history(db, conversation_id))
    return {"id": conversation_id, "language": conversation.language, "messages": messages}


@router.delete("/{conversation_id}")
def delete_conversation(
    conversation_id: str, db: Session = Depends(get_db), session_id: str = Depends(active_session)
) -> dict:
    conversation_service.delete_conversation(db, require_conversation(db, conversation_id, session_id))
    db.commit()
    return {"deleted": True}

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import iso
from app.models import Conversation, Document, Grievance, JourneyTask, Message, SavedMemory
from app.services.document_service import document_dict
from app.services.grievance_service import grievance_dict
from app.services.journey_service import task_dict


def export(db: Session, session_id: str) -> dict:
    conversations = db.query(Conversation).filter_by(session_id=session_id).order_by(Conversation.created_at).all()
    messages: dict[str, list[dict]] = {c.id: [] for c in conversations}
    for m in db.query(Message).filter(Message.conversation_id.in_(list(messages))).order_by(Message.id):
        messages[m.conversation_id].append(
            {"role": m.role, "content": m.content, "cards": json.loads(m.cards), "created_at": iso(m.created_at)}
        )
    return {
        "conversations": [
            {
                "id": c.id,
                "language": c.language,
                "created_at": iso(c.created_at),
                "updated_at": iso(c.updated_at),
                "messages": messages[c.id],
            }
            for c in conversations
        ],
        "memories": [
            {"id": m.id, "content": m.content, "created_at": iso(m.created_at)}
            for m in db.query(SavedMemory).filter_by(session_id=session_id).order_by(SavedMemory.id)
        ],
        "tasks": [
            task_dict(t) for t in db.query(JourneyTask).filter_by(session_id=session_id).order_by(JourneyTask.id)
        ],
        "documents": [
            document_dict(d) for d in db.query(Document).filter_by(session_id=session_id).order_by(Document.created_at)
        ],
        "grievances": [
            grievance_dict(g) for g in db.query(Grievance).filter_by(session_id=session_id).order_by(Grievance.id)
        ],
    }


def delete_everything(db: Session, session_id: str) -> list[str]:
    conversation_ids = select(Conversation.id).where(Conversation.session_id == session_id)
    stored_paths = [path for (path,) in db.query(Document.stored_path).filter_by(session_id=session_id)]
    db.query(Message).filter(Message.conversation_id.in_(conversation_ids)).delete(synchronize_session=False)
    for model in (Conversation, SavedMemory, JourneyTask, Document, Grievance):
        db.query(model).filter_by(session_id=session_id).delete(synchronize_session=False)
    return stored_paths

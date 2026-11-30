from datetime import datetime

from sqlalchemy.orm import InstrumentedAttribute, Session

from app.core.clock import as_utc, iso
from app.core.database import Base
from app.models import Conversation, Document, Grievance, JourneyTask
from app.services.conversation_service import conversation_titles

MAX_TIMELINE = 50


def timeline(db: Session, session_id: str) -> list[dict]:
    events: list[tuple[datetime, str, str]] = []
    conversations = (
        db.query(Conversation)
        .filter_by(session_id=session_id)
        .order_by(Conversation.created_at.desc())
        .limit(MAX_TIMELINE)
        .all()
    )
    titles = conversation_titles(db, [c.id for c in conversations])
    events += [(c.created_at, "conversation", titles[c.id]) for c in conversations]
    documents = _newest(db, Document, session_id, Document.created_at)
    events += [(d.created_at, "document", d.filename) for d in documents]
    tasks = _newest(db, JourneyTask, session_id, JourneyTask.created_at)
    events += [(t.created_at, "task_added", t.title) for t in tasks]
    done = (
        db.query(JourneyTask)
        .filter(JourneyTask.session_id == session_id, JourneyTask.completed_at.is_not(None))
        .order_by(JourneyTask.completed_at.desc())
        .limit(MAX_TIMELINE)
        .all()
    )
    events += [(t.completed_at, "task_done", t.title) for t in done]
    grievances = _newest(db, Grievance, session_id, Grievance.created_at)
    events += [(g.created_at, "grievance", g.hospital_name) for g in grievances]
    events.sort(key=lambda event: as_utc(event[0]), reverse=True)
    return [{"at": iso(at), "kind": kind, "title": title} for at, kind, title in events[:MAX_TIMELINE]]


def _newest(db: Session, model: type[Base], session_id: str, column: InstrumentedAttribute) -> list:
    return db.query(model).filter_by(session_id=session_id).order_by(column.desc()).limit(MAX_TIMELINE).all()

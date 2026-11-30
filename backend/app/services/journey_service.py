from sqlalchemy.orm import Session

from app.core.clock import iso, utcnow
from app.models import JourneyTask

MAX_TASKS = 200


def task_dict(task: JourneyTask) -> dict:
    return {
        "id": task.id,
        "title": task.title,
        "status": task.status,
        "source": task.source,
        "created_at": iso(task.created_at),
        "completed_at": iso(task.completed_at) if task.completed_at else None,
    }


def list_tasks(db: Session, session_id: str) -> list[JourneyTask]:
    return db.query(JourneyTask).filter_by(session_id=session_id).order_by(JourneyTask.id).limit(MAX_TASKS).all()


def find_task(db: Session, task_id: int, session_id: str) -> JourneyTask | None:
    return db.query(JourneyTask).filter_by(id=task_id, session_id=session_id).first()


def add_task(db: Session, session_id: str, title: str, source: str) -> JourneyTask:
    task = JourneyTask(session_id=session_id, title=title, source=source, created_at=utcnow())
    db.add(task)
    db.flush()
    return task


def update_task(task: JourneyTask, status: str | None, title: str | None) -> None:
    if title is not None:
        task.title = title
    if status is not None and status != task.status:
        task.status = status
        task.completed_at = utcnow() if status == "done" else None

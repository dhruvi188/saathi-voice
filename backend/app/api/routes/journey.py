from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import active_session, get_db
from app.models import JourneyTask
from app.schemas import TaskCreate, TaskUpdate
from app.services import journey_service, timeline_service

router = APIRouter()


def require_task(db: Session, task_id: int, session_id: str) -> JourneyTask:
    task = journey_service.find_task(db, task_id, session_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("/tasks")
def list_tasks(db: Session = Depends(get_db), session_id: str = Depends(active_session)) -> list[dict]:
    return [journey_service.task_dict(t) for t in journey_service.list_tasks(db, session_id)]


@router.post("/tasks")
def create_task(payload: TaskCreate, db: Session = Depends(get_db), session_id: str = Depends(active_session)) -> dict:
    task = journey_service.add_task(db, session_id, payload.title, "user")
    db.commit()
    return journey_service.task_dict(task)


@router.patch("/tasks/{task_id}")
def update_task(
    task_id: int, payload: TaskUpdate, db: Session = Depends(get_db), session_id: str = Depends(active_session)
) -> dict:
    task = require_task(db, task_id, session_id)
    journey_service.update_task(task, payload.status, payload.title)
    db.commit()
    return journey_service.task_dict(task)


@router.delete("/tasks/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db), session_id: str = Depends(active_session)) -> dict:
    db.delete(require_task(db, task_id, session_id))
    db.commit()
    return {"deleted": True}


@router.get("/timeline")
def timeline(db: Session = Depends(get_db), session_id: str = Depends(active_session)) -> list[dict]:
    return timeline_service.timeline(db, session_id)

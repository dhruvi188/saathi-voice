from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import active_session, get_db
from app.models import SavedMemory
from app.schemas import MemoryCreate

router = APIRouter()


@router.get("")
def list_memory(db: Session = Depends(get_db), session_id: str = Depends(active_session)) -> list[dict]:
    rows = db.query(SavedMemory).filter_by(session_id=session_id, consented=True).order_by(SavedMemory.id).all()
    return [{"id": r.id, "content": r.content} for r in rows]


@router.post("")
def save_memory(
    payload: MemoryCreate, db: Session = Depends(get_db), session_id: str = Depends(active_session)
) -> dict:
    if not payload.consent:
        raise HTTPException(status_code=400, detail="Explicit consent is required")
    row = SavedMemory(session_id=session_id, content=payload.content, consented=True)
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "saved": True}


@router.delete("/all")
def delete_all_memory(db: Session = Depends(get_db), session_id: str = Depends(active_session)) -> dict:
    db.query(SavedMemory).filter_by(session_id=session_id).delete()
    db.commit()
    return {"deleted": True}


@router.delete("/{memory_id}")
def delete_memory(memory_id: int, db: Session = Depends(get_db), session_id: str = Depends(active_session)) -> dict:
    row = db.query(SavedMemory).filter_by(id=memory_id, session_id=session_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Memory not found")
    db.delete(row)
    db.commit()
    return {"deleted": True}

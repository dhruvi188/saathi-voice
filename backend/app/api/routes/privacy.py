from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import active_session, get_db
from app.services import privacy_service
from app.services.document_service import remove_files

router = APIRouter()


@router.get("/export")
def export_my_data(db: Session = Depends(get_db), session_id: str = Depends(active_session)) -> dict:
    return privacy_service.export(db, session_id)


@router.delete("")
def delete_my_data(db: Session = Depends(get_db), session_id: str = Depends(active_session)) -> dict:
    stored_paths = privacy_service.delete_everything(db, session_id)
    db.commit()
    remove_files(stored_paths)
    return {"deleted": True}

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import active_session, get_db
from app.services.grievance_service import grievance_dict, list_grievances

router = APIRouter()


@router.get("")
def get_grievances(db: Session = Depends(get_db), session_id: str = Depends(active_session)) -> list[dict]:
    return [grievance_dict(g) for g in list_grievances(db, session_id)]

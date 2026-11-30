from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.api.deps import active_session, get_db, get_llm, rate_limited
from app.core.clock import utcnow
from app.core.config import get_settings
from app.models import Document
from app.providers.llm.base import LanguageModel
from app.safety.pipeline import validate_upload, validate_upload_content
from app.services.document_service import (
    document_dict,
    document_summary,
    extract_text,
    find_document,
    list_documents,
    remove_files,
)

router = APIRouter()
MAX_BYTES = 10 * 1024 * 1024
UNTRUSTED_NOTE = "Extracted content is untrusted input; verify important details with the hospital."


@router.post("", dependencies=[Depends(rate_limited)])
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    session_id: str = Depends(active_session),
    llm: LanguageModel = Depends(get_llm),
) -> dict:
    validate_upload(file)
    content = await file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 10 MB limit")
    await run_in_threadpool(validate_upload_content, content, file.content_type)
    extracted = await run_in_threadpool(extract_text, content, file.content_type, llm)
    document_id = str(uuid4())
    storage_dir = get_settings().storage_dir
    storage_dir.mkdir(parents=True, exist_ok=True)
    path = storage_dir / f"{document_id}{Path(file.filename or '').suffix.lower()}"
    path.write_bytes(content)
    document = Document(
        id=document_id,
        session_id=session_id,
        filename=file.filename or path.name,
        media_type=file.content_type,
        stored_path=str(path),
        extracted_text=extracted,
        created_at=utcnow(),
    )
    db.add(document)
    db.commit()
    return {**document_dict(document), "note": UNTRUSTED_NOTE}


@router.get("")
def get_documents(db: Session = Depends(get_db), session_id: str = Depends(active_session)) -> list[dict]:
    return [document_summary(d) for d in list_documents(db, session_id)]


@router.get("/{document_id}")
def get_document(document_id: str, db: Session = Depends(get_db), session_id: str = Depends(active_session)) -> dict:
    return document_dict(require_document(db, document_id, session_id))


@router.delete("/{document_id}")
def delete_document(document_id: str, db: Session = Depends(get_db), session_id: str = Depends(active_session)) -> dict:
    document = require_document(db, document_id, session_id)
    stored_path = document.stored_path
    db.delete(document)
    db.commit()
    remove_files([stored_path])
    return {"deleted": True}


def require_document(db: Session, document_id: str, session_id: str) -> Document:
    document = find_document(db, document_id, session_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return document

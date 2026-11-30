from pathlib import Path

import fitz
from sqlalchemy.orm import Session

from app.core.clock import iso
from app.models import Document
from app.prompts import load_prompt
from app.providers.llm.base import LanguageModel

MAX_TEXT_CHARS = 30000
MAX_DOCUMENTS = 100
PREVIEW_CHARS = 160
PHOTO_WITHOUT_KEY = "Photo uploaded. AI key not set: add ANTHROPIC_API_KEY to .env so Saathi can read text from photos."
NO_PDF_TEXT = "No readable text found in this PDF. Try uploading a photo of the page instead."
UNREADABLE_PDF = "Could not read this PDF. Try uploading a photo of the page instead."


def extract_text(content: bytes, media_type: str, llm: LanguageModel) -> str:
    if media_type == "application/pdf":
        return _pdf_text(content)
    if not llm.configured:
        return PHOTO_WITHOUT_KEY
    return llm.read_image(load_prompt("document_reader"), content, media_type)


def _pdf_text(content: bytes) -> str:
    try:
        with fitz.open(stream=content, filetype="pdf") as document:
            text = "\n".join(page.get_text() for page in document)
    except (fitz.FileDataError, RuntimeError):
        return UNREADABLE_PDF
    return text[:MAX_TEXT_CHARS].strip() or NO_PDF_TEXT


def find_document(db: Session, document_id: str, session_id: str) -> Document | None:
    return db.query(Document).filter_by(id=document_id, session_id=session_id).first()


def list_documents(db: Session, session_id: str) -> list[Document]:
    return (
        db.query(Document)
        .filter_by(session_id=session_id)
        .order_by(Document.created_at.desc())
        .limit(MAX_DOCUMENTS)
        .all()
    )


def document_dict(document: Document) -> dict:
    return {
        "id": document.id,
        "filename": document.filename,
        "media_type": document.media_type,
        "extracted_text": document.extracted_text,
        "created_at": iso(document.created_at),
    }


def document_summary(document: Document) -> dict:
    return {
        "id": document.id,
        "filename": document.filename,
        "media_type": document.media_type,
        "created_at": iso(document.created_at),
        "preview": document.extracted_text[:PREVIEW_CHARS],
    }


def remove_files(paths: list[str]) -> None:
    for path in paths:
        Path(path).unlink(missing_ok=True)

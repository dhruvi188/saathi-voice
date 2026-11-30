import fitz
import pytest

from app.core.config import get_settings
from app.core.errors import ProviderUnavailableError
from app.services.document_service import NO_PDF_TEXT, PHOTO_WITHOUT_KEY, UNREADABLE_PDF


def image_bytes(kind: str) -> bytes:
    return fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 4, 3), False).tobytes(kind)


PNG = image_bytes("png")
JPEG = image_bytes("jpg")


def pdf_bytes(text: str | None) -> bytes:
    document = fitz.open()
    page = document.new_page()
    if text:
        page.insert_text((72, 72), text)
    data = document.tobytes()
    document.close()
    return data


def upload(client, headers, filename, content, content_type):
    return client.post("/api/v1/documents", files={"file": (filename, content, content_type)}, headers=headers)


def test_pdf_upload_extracts_text_and_stores_file(client, session_headers, fake_llm):
    response = upload(client, session_headers, "summary.PDF", pdf_bytes("Discharge summary"), "application/pdf")

    assert response.status_code == 200
    body = response.json()
    assert body["extracted_text"] == "Discharge summary"
    assert body["filename"] == "summary.PDF"
    assert (get_settings().storage_dir / f"{body['id']}.pdf").exists()
    assert fake_llm.image_calls == []


@pytest.mark.parametrize("content, expected", [(pdf_bytes(None), NO_PDF_TEXT), (b"%PDF-broken", UNREADABLE_PDF)])
def test_pdf_without_text_returns_guidance(client, session_headers, content, expected):
    response = upload(client, session_headers, "scan.pdf", content, "application/pdf")

    assert response.status_code == 200
    assert response.json()["extracted_text"] == expected


def test_photo_without_ai_key_explains_the_missing_key(client, session_headers, fake_llm):
    fake_llm.configured = False

    response = upload(client, session_headers, "page.png", PNG, "image/png")

    assert response.status_code == 200
    assert response.json()["extracted_text"] == PHOTO_WITHOUT_KEY
    assert "AI key not set" in response.json()["extracted_text"]
    assert fake_llm.image_calls == []


@pytest.mark.parametrize(
    "filename, content_type, content", [("page.png", "image/png", PNG), ("page.JPEG", "image/jpeg", JPEG)]
)
def test_photo_with_ai_key_is_read_by_the_model(client, session_headers, fake_llm, filename, content_type, content):
    response = upload(client, session_headers, filename, content, content_type)

    assert response.status_code == 200
    assert response.json()["extracted_text"] == fake_llm.image_text
    assert fake_llm.image_calls[0]["image"] == content
    assert fake_llm.image_calls[0]["media_type"] == content_type
    assert fake_llm.image_calls[0]["system"]


@pytest.mark.parametrize(
    "filename, content_type",
    [("page.png", "application/pdf"), ("page.pdf", "image/png"), ("notes.txt", "text/plain"), ("noext", "image/png")],
)
def test_mismatched_or_unsupported_upload_is_rejected(client, session_headers, fake_llm, filename, content_type):
    response = upload(client, session_headers, filename, PNG, content_type)

    assert response.status_code == 415
    assert fake_llm.image_calls == []


def test_uploaded_document_is_listed_and_readable(client, session_headers):
    uploaded = upload(client, session_headers, "summary.pdf", pdf_bytes("Discharge summary " * 20), "application/pdf")
    document = uploaded.json()

    listing = client.get("/api/v1/documents", headers=session_headers).json()
    detail = client.get(f"/api/v1/documents/{document['id']}", headers=session_headers).json()

    assert document["media_type"] == "application/pdf"
    assert document["created_at"]
    assert document["note"]
    assert listing == [
        {
            "id": document["id"],
            "filename": "summary.pdf",
            "media_type": "application/pdf",
            "created_at": document["created_at"],
            "preview": document["extracted_text"][:160],
        }
    ]
    assert detail == {key: document[key] for key in ("id", "filename", "media_type", "extracted_text", "created_at")}


def test_delete_document_removes_row_and_file(client, session_headers):
    document_id = upload(client, session_headers, "bill.pdf", pdf_bytes("Bill"), "application/pdf").json()["id"]
    stored = get_settings().storage_dir / f"{document_id}.pdf"

    response = client.delete(f"/api/v1/documents/{document_id}", headers=session_headers)

    assert response.json() == {"deleted": True}
    assert not stored.exists()
    assert client.get(f"/api/v1/documents/{document_id}", headers=session_headers).status_code == 404


def test_other_sessions_document_is_not_found(client, session_headers, make_session_headers):
    document_id = upload(client, session_headers, "bill.pdf", pdf_bytes("Bill"), "application/pdf").json()["id"]
    stranger = make_session_headers()

    assert client.get(f"/api/v1/documents/{document_id}", headers=stranger).status_code == 404
    assert client.delete(f"/api/v1/documents/{document_id}", headers=stranger).status_code == 404
    assert client.get("/api/v1/documents", headers=stranger).json() == []
    assert (get_settings().storage_dir / f"{document_id}.pdf").exists()


def test_failed_photo_reading_stores_nothing(client, session_headers, fake_llm):
    fake_llm.error = ProviderUnavailableError("Saathi couldn't reach the AI service. Please try again.")
    get_settings().storage_dir.mkdir(parents=True, exist_ok=True)
    before = set(get_settings().storage_dir.iterdir())

    response = upload(client, session_headers, "page.png", PNG, "image/png")

    assert response.status_code == 502
    assert client.get("/api/v1/documents", headers=session_headers).json() == []
    assert set(get_settings().storage_dir.iterdir()) == before

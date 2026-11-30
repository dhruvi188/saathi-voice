import fitz
import pytest
from fastapi import HTTPException

from app.safety.pipeline import MAX_PDF_PAGES, validate_upload_content


def image_bytes(kind: str, width: int = 4, height: int = 3) -> bytes:
    return fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, width, height), False).tobytes(kind)


def pdf_bytes(pages: int = 1, **save_options) -> bytes:
    document = fitz.open()
    for _ in range(pages):
        document.new_page()
    data = document.tobytes(**save_options)
    document.close()
    return data


def png_claiming(width: int, height: int) -> bytes:
    png = image_bytes("png")
    return png[:16] + width.to_bytes(4, "big") + height.to_bytes(4, "big") + png[24:]


def jpeg_claiming(width: int, height: int) -> bytes:
    jpeg = image_bytes("jpg")
    frame = jpeg.index(b"\xff\xc2")
    return jpeg[: frame + 5] + height.to_bytes(2, "big") + width.to_bytes(2, "big") + jpeg[frame + 9 :]


def rejection(content: bytes, media_type: str) -> HTTPException:
    with pytest.raises(HTTPException) as caught:
        validate_upload_content(content, media_type)
    return caught.value


@pytest.mark.parametrize(
    "content, media_type",
    [
        (image_bytes("png"), "image/png"),
        (image_bytes("jpg"), "image/jpeg"),
        (pdf_bytes(MAX_PDF_PAGES), "application/pdf"),
        (b"%PDF-broken", "application/pdf"),
    ],
)
def test_genuine_files_pass(content, media_type):
    validate_upload_content(content, media_type)


@pytest.mark.parametrize(
    "content, media_type",
    [
        (image_bytes("png"), "application/pdf"),
        (image_bytes("png"), "image/jpeg"),
        (image_bytes("jpg"), "image/png"),
        (pdf_bytes(), "image/png"),
        (b"<html><script>alert(1)</script>", "image/png"),
        (image_bytes("png"), "text/plain"),
    ],
)
def test_content_that_does_not_match_its_declared_type_is_rejected(content, media_type):
    error = rejection(content, media_type)

    assert error.status_code == 415
    assert "PDF, PNG or JPG" in error.detail


def test_pdf_over_the_page_limit_is_rejected():
    error = rejection(pdf_bytes(MAX_PDF_PAGES + 1), "application/pdf")

    assert error.status_code == 413
    assert f"{MAX_PDF_PAGES} pages" in error.detail


def test_password_protected_pdf_is_rejected():
    encrypted = pdf_bytes(encryption=fitz.PDF_ENCRYPT_AES_256, user_pw="user", owner_pw="owner")

    error = rejection(encrypted, "application/pdf")

    assert error.status_code == 422
    assert "password-protected" in error.detail


@pytest.mark.parametrize(
    "content, media_type", [(png_claiming(8000, 6000), "image/png"), (jpeg_claiming(9000, 9000), "image/jpeg")]
)
def test_images_over_the_pixel_cap_are_rejected_without_decoding(content, media_type):
    assert rejection(content, media_type).status_code == 413


@pytest.mark.parametrize(
    "content, media_type",
    [(b"\x89PNG\r\n\x1a\nnot-an-image", "image/png"), (b"\xff\xd8\xff\xe0truncated", "image/jpeg")],
)
def test_images_without_a_readable_header_are_rejected(content, media_type):
    assert rejection(content, media_type).status_code == 422


def test_upload_route_rejects_disguised_content_before_storing_or_reading(client, session_headers, fake_llm):
    files = {"file": ("photo.jpg", image_bytes("png"), "image/jpeg")}

    response = client.post("/api/v1/documents", files=files, headers=session_headers)

    assert response.status_code == 415
    assert fake_llm.image_calls == []

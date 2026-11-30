from collections.abc import Callable
from pathlib import Path

import fitz
from fastapi import HTTPException, UploadFile

ALLOWED_TYPES = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
SIGNATURES = {"application/pdf": b"%PDF-", "image/png": b"\x89PNG\r\n\x1a\n", "image/jpeg": b"\xff\xd8\xff"}
MAX_PDF_PAGES = 30
MAX_IMAGE_PIXELS = 40_000_000
JPEG_FRAME_MARKERS = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
JPEG_STANDALONE_MARKERS = {0x01, 0xD0, 0xD1, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7, 0xD8}

NOT_A_REAL_FILE = "This file doesn't look like a real PDF, PNG or JPG. Please upload the original file."
UNREADABLE_IMAGE = "We couldn't read this image. Please upload a clear PNG or JPG photo."
PASSWORD_PROTECTED = "This PDF is password-protected. Please upload an unlocked copy or a photo of the page."
TOO_MANY_PAGES = f"This PDF has more than {MAX_PDF_PAGES} pages. Please upload only the pages you need."
TOO_MANY_PIXELS = "This photo is too large to read. Please upload a smaller photo or a screenshot."


def validate_user_input(message: str) -> str:
    text = message.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    return text


def validate_upload(file: UploadFile) -> None:
    suffix = Path(file.filename or "").suffix.lower()
    if ALLOWED_TYPES.get(suffix) != file.content_type:
        raise HTTPException(status_code=415, detail="Only PDF, PNG and JPG files are supported")


def validate_upload_content(content: bytes, media_type: str) -> None:
    if media_type not in SIGNATURES or not content.startswith(SIGNATURES[media_type]):
        raise HTTPException(status_code=415, detail=NOT_A_REAL_FILE)
    CONTENT_CHECKS[media_type](content)


def _check_pdf(content: bytes) -> None:
    try:
        document = fitz.open(stream=content, filetype="pdf")
    except RuntimeError:
        return
    with document:
        if document.needs_pass:
            raise HTTPException(status_code=422, detail=PASSWORD_PROTECTED)
        if document.page_count > MAX_PDF_PAGES:
            raise HTTPException(status_code=413, detail=TOO_MANY_PAGES)


def _check_pixels(size: tuple[int, int]) -> None:
    width, height = size
    if width < 1 or height < 1:
        raise HTTPException(status_code=422, detail=UNREADABLE_IMAGE)
    if width * height > MAX_IMAGE_PIXELS:
        raise HTTPException(status_code=413, detail=TOO_MANY_PIXELS)


def _png_size(content: bytes) -> tuple[int, int]:
    if len(content) < 24 or content[12:16] != b"IHDR":
        raise HTTPException(status_code=422, detail=UNREADABLE_IMAGE)
    return int.from_bytes(content[16:20], "big"), int.from_bytes(content[20:24], "big")


def _jpeg_size(content: bytes) -> tuple[int, int]:
    index = 2
    while index + 9 <= len(content) and content[index] == 0xFF:
        marker = content[index + 1]
        if marker == 0xFF:
            index += 1
            continue
        if marker in JPEG_STANDALONE_MARKERS:
            index += 2
            continue
        if marker in JPEG_FRAME_MARKERS:
            height = int.from_bytes(content[index + 5 : index + 7], "big")
            width = int.from_bytes(content[index + 7 : index + 9], "big")
            return width, height
        index += 2 + int.from_bytes(content[index + 2 : index + 4], "big")
    raise HTTPException(status_code=422, detail=UNREADABLE_IMAGE)


CONTENT_CHECKS: dict[str, Callable[[bytes], None]] = {
    "application/pdf": _check_pdf,
    "image/png": lambda content: _check_pixels(_png_size(content)),
    "image/jpeg": lambda content: _check_pixels(_jpeg_size(content)),
}

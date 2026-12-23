"""
Module: app.services.storage
Purpose: Store uploaded invoices under unguessable names and resolve them safely.
"""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from app.core.config import Settings
from app.core.errors import InputError, NotFoundError

UPLOADS_ROUTE = "/api/v1/uploads"

# Allowed invoice types: extension -> MIME type. Browsers can display all of them.
ALLOWED_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
}
_MIME_TO_EXT = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "application/pdf": ".pdf"}
_STORED_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,200}$")


@dataclass(frozen=True)
class StoredFile:
    stored_name: str
    mime_type: str


def resolve_type(file_name: str, content_type: str | None) -> tuple[str, str]:
    """Return (extension, mime) for an allowed upload, or raise InputError."""
    ext = PurePosixPath(file_name.lower()).suffix
    if ext in ALLOWED_TYPES:
        return (".jpg" if ext == ".jpeg" else ext), ALLOWED_TYPES[ext]
    # The browser's content type is trusted only when the name has no extension
    # (some camera apps send bare names); a wrong extension is always refused.
    if not ext and content_type in _MIME_TO_EXT:
        return _MIME_TO_EXT[content_type], content_type
    raise InputError("Upload a JPG, PNG, WEBP or PDF of the invoice.", code="file_type")


def save_upload(data: bytes, *, file_name: str, content_type: str | None, settings: Settings) -> StoredFile:
    ext, mime = resolve_type(file_name, content_type)
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    (settings.uploads_dir / stored_name).write_bytes(data)
    return StoredFile(stored_name=stored_name, mime_type=mime)


def stored_name_of(file_path: str) -> str:
    """Rows written before v1 hold '/api/uploads/<name>'; newer rows hold the name."""
    return PurePosixPath(file_path).name


def upload_url(file_path: str) -> str:
    return f"{UPLOADS_ROUTE}/{stored_name_of(file_path)}"


def resolve_upload(stored_name: str, *, settings: Settings) -> tuple[Path, str]:
    """Return (absolute path, mime type) for a stored invoice, or raise."""
    if not _STORED_NAME.fullmatch(stored_name):
        raise NotFoundError("File not found.")
    root = settings.uploads_dir.resolve()
    absolute = (root / stored_name).resolve()
    if absolute.parent != root or not absolute.is_file():
        raise NotFoundError("File not found.")
    mime = ALLOWED_TYPES.get(absolute.suffix.lower(), "application/octet-stream")
    return absolute, mime

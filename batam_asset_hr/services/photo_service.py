"""Safe, local-only employee photo file handling."""

from __future__ import annotations

import secrets
from pathlib import Path

from sqlalchemy.orm import Session

from config.settings import MAX_PHOTO_BYTES, PHOTO_DIRECTORY
from models.models import Employee


def _image_extension(payload: bytes) -> str | None:
    if payload.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if payload.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if payload.startswith(b"RIFF") and payload[8:12] == b"WEBP":
        return "webp"
    return None


def photo_file(employee: Employee) -> Path | None:
    if not employee.photo_path:
        return None
    candidate = (PHOTO_DIRECTORY.parent.parent / employee.photo_path).resolve()
    try:
        candidate.relative_to(PHOTO_DIRECTORY.resolve())
    except ValueError:
        return None
    return candidate if candidate.is_file() else None


def save_photo(session: Session, employee: Employee, payload: bytes) -> None:
    extension = _image_extension(payload)
    if not extension:
        raise ValueError("Only valid PNG, JPEG, and WEBP image files are allowed.")
    if len(payload) > MAX_PHOTO_BYTES:
        raise ValueError("Photo is too large. The maximum size is 5 MB.")
    PHOTO_DIRECTORY.mkdir(parents=True, exist_ok=True)
    previous_file = photo_file(employee)
    filename = f"employee-{employee.id}-{secrets.token_urlsafe(10)}.{extension}"
    target = PHOTO_DIRECTORY / filename
    temporary = target.with_suffix(f".{extension}.tmp")
    temporary.write_bytes(payload)
    temporary.replace(target)
    employee.photo_path = str(target.relative_to(PHOTO_DIRECTORY.parent.parent))
    session.commit()
    if previous_file and previous_file != target:
        previous_file.unlink(missing_ok=True)


def remove_photo(session: Session, employee: Employee) -> None:
    existing_file = photo_file(employee)
    employee.photo_path = None
    session.commit()
    if existing_file:
        existing_file.unlink(missing_ok=True)

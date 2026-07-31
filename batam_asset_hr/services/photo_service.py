"""Safe, local-only employee photo file handling."""

from __future__ import annotations

import secrets
from io import BytesIO
from pathlib import Path

from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session

from config.settings import MAX_PHOTO_BYTES, PHOTO_DIRECTORY
from models.models import Employee, User
from services.audit_service import record_event


def _image_extension(payload: bytes) -> str | None:
    if payload.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if payload.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if len(payload) >= 12 and payload.startswith(b"RIFF") and payload[8:12] == b"WEBP":
        return "webp"
    return None


def photo_file(employee: Employee) -> Path | None:
    if not employee.photo_path:
        return None
    filename = Path(employee.photo_path).name
    if filename != employee.photo_path:
        return None
    candidate = (PHOTO_DIRECTORY / filename).resolve()
    if candidate.parent != PHOTO_DIRECTORY.resolve():
        return None
    return candidate if candidate.is_file() else None


def save_photo(session: Session, employee: Employee, payload: bytes, actor: User) -> None:
    extension = _image_extension(payload)
    if not extension:
        raise ValueError("Only valid PNG, JPEG, and WEBP image files are allowed.")
    if len(payload) > MAX_PHOTO_BYTES:
        raise ValueError("Photo is too large. The maximum size is 5 MB.")
    try:
        with Image.open(BytesIO(payload)) as image:
            image.verify()
    except (UnidentifiedImageError, OSError) as error:
        raise ValueError("The selected file is not a readable image.") from error
    PHOTO_DIRECTORY.mkdir(parents=True, exist_ok=True)
    previous_file = photo_file(employee)
    filename = f"employee-{employee.id}-{secrets.token_urlsafe(10)}.{extension}"
    target = PHOTO_DIRECTORY / filename
    temporary = target.with_suffix(f".{extension}.tmp")
    temporary.write_bytes(payload)
    temporary.replace(target)
    employee.photo_path = filename
    record_event(session, "PHOTO_SAVED", actor=actor, target_type="Employee", target_reference=employee.employee_code)
    session.commit()
    if previous_file and previous_file != target:
        previous_file.unlink(missing_ok=True)


def remove_photo(session: Session, employee: Employee, actor: User) -> None:
    existing_file = photo_file(employee)
    employee.photo_path = None
    record_event(session, "PHOTO_REMOVED", actor=actor, target_type="Employee", target_reference=employee.employee_code)
    session.commit()
    if existing_file:
        existing_file.unlink(missing_ok=True)

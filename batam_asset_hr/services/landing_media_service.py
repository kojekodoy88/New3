"""Administrator-managed local imagery for the protected landing screen."""

import secrets
from io import BytesIO
from pathlib import Path

from PIL import Image, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.orm import Session

from config.settings import LANDING_MEDIA_DIRECTORY, MAX_LANDING_IMAGE_BYTES
from models.models import AppSetting, User
from services.audit_service import record_event


HERO_SETTING_KEY = "landing_hero_filename"
THEME_SETTING_KEY = "global_theme_mode"


def theme_mode(session: Session) -> str:
    setting = session.scalar(select(AppSetting).where(AppSetting.setting_key == THEME_SETTING_KEY))
    return setting.setting_value if setting and setting.setting_value in {"LIGHT", "DARK"} else "LIGHT"


def save_theme_mode(session: Session, mode: str, actor: User) -> None:
    if mode not in {"LIGHT", "DARK"}:
        raise ValueError("Mode tampilan tidak dikenal.")
    setting = session.scalar(select(AppSetting).where(AppSetting.setting_key == THEME_SETTING_KEY))
    if setting:
        setting.setting_value = mode
    else:
        session.add(AppSetting(setting_key=THEME_SETTING_KEY, setting_value=mode))
    record_event(session, "GLOBAL_THEME_CHANGED", actor=actor, target_type="Application Theme", details={"mode": mode})
    session.commit()


def hero_file(session: Session) -> Path | None:
    setting = session.scalar(select(AppSetting).where(AppSetting.setting_key == HERO_SETTING_KEY))
    if not setting or not setting.setting_value:
        return None
    filename = Path(setting.setting_value).name
    if filename != setting.setting_value:
        return None
    candidate = (LANDING_MEDIA_DIRECTORY / filename).resolve()
    if candidate.parent != LANDING_MEDIA_DIRECTORY.resolve() or not candidate.is_file():
        return None
    return candidate


def save_hero(session: Session, payload: bytes, actor: User) -> None:
    if len(payload) > MAX_LANDING_IMAGE_BYTES:
        raise ValueError("Foto landing terlalu besar. Batas maksimum adalah 10 MB.")
    try:
        with Image.open(BytesIO(payload)) as image:
            image.verify()
        with Image.open(BytesIO(payload)) as image:
            extension = image.format.lower().replace("jpeg", "jpg")
    except (UnidentifiedImageError, OSError, AttributeError) as error:
        raise ValueError("File harus berupa gambar PNG, JPEG, atau WEBP yang valid.") from error
    if extension not in {"png", "jpg", "webp"}:
        raise ValueError("Gunakan gambar PNG, JPEG, atau WEBP.")
    LANDING_MEDIA_DIRECTORY.mkdir(parents=True, exist_ok=True)
    previous = hero_file(session)
    filename = f"landing-{secrets.token_urlsafe(10)}.{extension}"
    target = LANDING_MEDIA_DIRECTORY / filename
    temporary = target.with_suffix(f".{extension}.tmp")
    temporary.write_bytes(payload)
    temporary.replace(target)
    setting = session.scalar(select(AppSetting).where(AppSetting.setting_key == HERO_SETTING_KEY))
    if setting:
        setting.setting_value = filename
    else:
        session.add(AppSetting(setting_key=HERO_SETTING_KEY, setting_value=filename))
    record_event(session, "LANDING_HERO_SAVED", actor=actor, target_type="Landing Image", details={"format": extension})
    session.commit()
    if previous and previous != target:
        previous.unlink(missing_ok=True)


def remove_hero(session: Session, actor: User) -> None:
    existing = hero_file(session)
    setting = session.scalar(select(AppSetting).where(AppSetting.setting_key == HERO_SETTING_KEY))
    if setting:
        setting.setting_value = None
    record_event(session, "LANDING_HERO_REMOVED", actor=actor, target_type="Landing Image")
    session.commit()
    if existing:
        existing.unlink(missing_ok=True)

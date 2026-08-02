"""Offline password verification and role authorization."""

from datetime import datetime, timedelta

from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.orm import Session

from config.settings import LOCKOUT_MINUTES, MAX_LOGIN_ATTEMPTS, ROLES
from models.models import User
from services.audit_service import record_event


password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return password_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_context.verify(password, password_hash)


def validate_password(password: str) -> str | None:
    if len(password) < 12:
        return "Password must be at least 12 characters."
    if not any(character.isupper() for character in password):
        return "Password must include an uppercase letter."
    if not any(character.islower() for character in password):
        return "Password must include a lowercase letter."
    if not any(character.isdigit() for character in password):
        return "Password must include a number."
    return None


def authenticate(session: Session, email: str, password: str) -> tuple[User | None, str | None]:
    normalized_email = email.strip().lower()
    user = session.scalar(select(User).where(User.email == normalized_email))
    now = datetime.utcnow()
    if not user or not user.is_active:
        record_event(session, "LOGIN_FAILED", actor_email=normalized_email, details={"reason": "invalid credentials"})
        session.commit()
        return None, "Invalid email or password."
    if user.locked_until and user.locked_until > now:
        record_event(session, "LOGIN_BLOCKED", actor=user, details={"reason": "account temporarily locked"})
        session.commit()
        return None, "This account is temporarily locked. Contact an administrator."
    if not verify_password(password, user.password_hash):
        user.failed_attempts += 1
        if user.failed_attempts >= MAX_LOGIN_ATTEMPTS:
            user.locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)
            user.failed_attempts = 0
            record_event(session, "ACCOUNT_LOCKED", actor=user, details={"reason": "maximum login attempts reached"})
        record_event(session, "LOGIN_FAILED", actor=user, details={"reason": "invalid credentials"})
        session.commit()
        return None, "Invalid email or password."
    user.failed_attempts = 0
    user.locked_until = None
    record_event(session, "LOGIN_SUCCESS", actor=user)
    session.commit()
    return user, None


def create_user(session: Session, full_name: str, email: str, password: str, role: str, actor: User) -> User:
    normalized_email = email.strip().lower()
    if role not in ROLES:
        raise ValueError("Unknown role.")
    if session.scalar(select(User).where(User.email == normalized_email)):
        raise ValueError("An account with this email already exists.")
    password_error = validate_password(password)
    if password_error:
        raise ValueError(password_error)
    user = User(
        full_name=full_name.strip(),
        email=normalized_email,
        password_hash=hash_password(password),
        role=role,
    )
    session.add(user)
    session.flush()
    record_event(
        session,
        "USER_CREATED",
        actor=actor,
        target_type="User",
        target_reference=user.email,
        details={"role": user.role},
    )
    session.commit()
    return user


def is_admin(user: User | None) -> bool:
    return bool(user and user.role == "ADMIN")


def can_edit_hr_data(user: User | None) -> bool:
    return bool(user and user.role in {"ADMIN", "HR_EDITOR"})

"""Offline password verification and role authorization."""

from datetime import datetime, timedelta

from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.orm import Session

from config.settings import LOCKOUT_MINUTES, MAX_LOGIN_ATTEMPTS, ROLES
from models.models import User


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
    user = session.scalar(select(User).where(User.email == email.strip().lower()))
    now = datetime.utcnow()
    if not user or not user.is_active:
        return None, "Invalid email or password."
    if user.locked_until and user.locked_until > now:
        return None, "This account is temporarily locked. Contact an administrator."
    if not verify_password(password, user.password_hash):
        user.failed_attempts += 1
        if user.failed_attempts >= MAX_LOGIN_ATTEMPTS:
            user.locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)
            user.failed_attempts = 0
        session.commit()
        return None, "Invalid email or password."
    user.failed_attempts = 0
    user.locked_until = None
    session.commit()
    return user, None


def create_user(session: Session, full_name: str, email: str, password: str, role: str) -> User:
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
    session.commit()
    return user


def is_admin(user: User | None) -> bool:
    return bool(user and user.role == "ADMIN")

"""Database initialization and optional first local administrator."""

from sqlalchemy import select

from config.settings import BOOTSTRAP_EMAIL, BOOTSTRAP_NAME, BOOTSTRAP_PASSWORD
from database.connection import Base, SessionLocal, engine
from database.migrations import apply_local_migrations
from models.models import User
from services.audit_service import record_event
from services.auth_service import hash_password, validate_password, verify_password


def initialize_database() -> None:
    Base.metadata.create_all(bind=engine)
    apply_local_migrations()
    if not BOOTSTRAP_EMAIL or not BOOTSTRAP_PASSWORD:
        return
    password_error = validate_password(BOOTSTRAP_PASSWORD)
    if password_error:
        raise RuntimeError(f"BATAM_BOOTSTRAP_PASSWORD is unsafe: {password_error}")
    session = SessionLocal()
    try:
        existing_user = session.scalar(select(User).where(User.email == BOOTSTRAP_EMAIL.lower()))
        if not existing_user:
            session.add(
                User(
                    email=BOOTSTRAP_EMAIL.lower(),
                    full_name=BOOTSTRAP_NAME,
                    password_hash=hash_password(BOOTSTRAP_PASSWORD),
                    role="ADMIN",
                )
            )
            record_event(
                session,
                "SYSTEM_BOOTSTRAP",
                target_type="User",
                target_reference=BOOTSTRAP_EMAIL.lower(),
                details={"action": "initial administrator created"},
            )
            session.commit()
        elif not verify_password(BOOTSTRAP_PASSWORD, existing_user.password_hash):
            existing_user.password_hash = hash_password(BOOTSTRAP_PASSWORD)
            existing_user.failed_attempts = 0
            existing_user.locked_until = None
            record_event(
                session,
                "SYSTEM_BOOTSTRAP",
                target_type="User",
                target_reference=BOOTSTRAP_EMAIL.lower(),
                details={"action": "bootstrap password rotated"},
            )
            session.commit()
    finally:
        session.close()

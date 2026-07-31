"""Database initialization and optional first local administrator."""

from sqlalchemy import select

from config.settings import BOOTSTRAP_EMAIL, BOOTSTRAP_NAME, BOOTSTRAP_PASSWORD
from database.connection import Base, SessionLocal, engine
from models.models import User
from services.auth_service import hash_password


def initialize_database() -> None:
    Base.metadata.create_all(bind=engine)
    if not BOOTSTRAP_EMAIL or not BOOTSTRAP_PASSWORD:
        return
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
            session.commit()
    finally:
        session.close()

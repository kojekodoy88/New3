"""Local SQLAlchemy entities for group-wide HR intelligence."""

from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.connection import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(30), nullable=False, default="TRUSTED_USER")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    failed_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
        default=lambda: datetime.now(timezone.utc),
    )
    actor_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    actor_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    actor_email: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    target_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    target_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    company: Mapped[str] = mapped_column(String(10), index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(180), nullable=False)
    birth_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    gender: Mapped[str | None] = mapped_column(String(20), nullable=True)
    employment_status: Mapped[str | None] = mapped_column(String(60), nullable=True)
    education: Mapped[str | None] = mapped_column(String(120), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    photo_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    current_position: Mapped[str | None] = mapped_column(String(160), nullable=True)
    current_grade: Mapped[str | None] = mapped_column(String(30), nullable=True)
    critical_position: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    potential_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    career_history: Mapped[list[CareerHistory]] = relationship(
        back_populates="employee",
        cascade="all, delete-orphan",
    )
    appraisals: Mapped[list[PerformanceAppraisal]] = relationship(
        back_populates="employee",
        cascade="all, delete-orphan",
    )
    competencies: Mapped[list[CompetencyRecord]] = relationship(
        back_populates="employee",
        cascade="all, delete-orphan",
    )


class CareerHistory(Base):
    __tablename__ = "career_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    position: Mapped[str] = mapped_column(String(160), nullable=False)
    grade: Mapped[str | None] = mapped_column(String(30), nullable=True)
    department: Mapped[str | None] = mapped_column(String(160), nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    employee: Mapped[Employee] = relationship(back_populates="career_history")


class PerformanceAppraisal(Base):
    __tablename__ = "performance_appraisals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    appraisal_year: Mapped[int] = mapped_column(Integer, nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    rating: Mapped[str | None] = mapped_column(String(50), nullable=True)
    employee: Mapped[Employee] = relationship(back_populates="appraisals")


class CompetencyRecord(Base):
    __tablename__ = "competency_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    competency_name: Mapped[str] = mapped_column(String(160), nullable=False)
    required_level: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    current_level: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    certification: Mapped[str | None] = mapped_column(String(160), nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    employee: Mapped[Employee] = relationship(back_populates="competencies")

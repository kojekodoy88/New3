"""Soft archive and recovery for employee records and related views."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.models import Employee, User
from services.audit_service import record_event


def active_employee_query():
    return select(Employee).where(Employee.is_archived.is_(False))


def archived_employees(session: Session) -> list[Employee]:
    return list(session.scalars(select(Employee).where(Employee.is_archived.is_(True)).order_by(Employee.archived_at.desc())))


def archive_employee(session: Session, employee: Employee, actor: User) -> None:
    employee.is_archived = True
    employee.archived_at = datetime.now(timezone.utc)
    record_event(session, "EMPLOYEE_ARCHIVED", actor=actor, target_type="Employee", target_reference=employee.employee_code)
    session.commit()


def restore_employee(session: Session, employee: Employee, actor: User) -> None:
    employee.is_archived = False
    employee.archived_at = None
    record_event(session, "EMPLOYEE_RESTORED", actor=actor, target_type="Employee", target_reference=employee.employee_code)
    session.commit()

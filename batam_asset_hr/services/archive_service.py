"""Soft archive and recovery for employee records and related views."""

from datetime import datetime, timezone

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from models.models import Employee, SuccessionPlan, User
from services.audit_service import record_event
from services.photo_service import photo_file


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


def permanently_delete_employee(session: Session, employee: Employee, actor: User) -> None:
    """Irreversibly remove an archived employee and all linked local HR records."""
    employee_code = employee.employee_code
    employee_name = employee.full_name
    employee_company = employee.company
    local_photo = photo_file(employee)
    session.execute(
        delete(SuccessionPlan).where(
            or_(
                SuccessionPlan.incumbent_employee_code == employee_code,
                SuccessionPlan.successor_employee_code == employee_code,
            )
        )
    )
    session.delete(employee)
    session.flush()
    record_event(
        session,
        "EMPLOYEE_PERMANENTLY_DELETED",
        actor=actor,
        target_type="Employee",
        target_reference=employee_code,
        details={"full_name": employee_name, "company": employee_company},
    )
    session.commit()
    if local_photo:
        local_photo.unlink(missing_ok=True)

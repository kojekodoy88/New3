"""Read-only calculations used by executive HR views."""

from datetime import date

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from config.settings import RETIREMENT_AGE
from models.models import CompetencyRecord, Employee, PerformanceAppraisal


def age_on(birth_date: date | None, today: date | None = None) -> int | None:
    if not birth_date:
        return None
    today = today or date.today()
    return today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))


def retirement_date(employee: Employee) -> date | None:
    if employee.retirement_date:
        return employee.retirement_date
    if not employee.birth_date:
        return None
    target_year = employee.birth_date.year + (employee.retirement_age or RETIREMENT_AGE)
    try:
        return employee.birth_date.replace(year=target_year)
    except ValueError:
        return date(target_year, 3, 1)


def days_to_retirement(employee: Employee) -> int | None:
    target = retirement_date(employee)
    return (target - date.today()).days if target else None


def dashboard_metrics(session: Session, company: str | None = None) -> dict:
    employee_query = select(Employee).where(Employee.is_archived.is_(False))
    if company:
        employee_query = employee_query.where(Employee.company == company)
    employees = list(session.scalars(employee_query))
    retiring = []
    for employee in employees:
        countdown = days_to_retirement(employee)
        if countdown is not None and 0 <= countdown <= 365:
            retiring.append(employee)
    return {
        "total_employees": len(employees),
        "critical_positions": sum(employee.critical_position for employee in employees),
        "retiring_soon": len(retiring),
    }


def pa_trend(session: Session, company: str | None = None) -> pd.DataFrame:
    query = select(PerformanceAppraisal.appraisal_year, func.avg(PerformanceAppraisal.score).label("average_score")).join(Employee).where(Employee.is_archived.is_(False))
    if company:
        query = query.where(Employee.company == company)
    query = query.group_by(PerformanceAppraisal.appraisal_year).order_by(PerformanceAppraisal.appraisal_year.desc()).limit(5)
    rows = list(session.execute(query).all())
    return pd.DataFrame(rows, columns=["Year", "Average score"]).sort_values("Year") if rows else pd.DataFrame(columns=["Year", "Average score"])


def competency_gaps(session: Session, company: str | None = None) -> pd.DataFrame:
    query = select(CompetencyRecord.competency_name, func.count(CompetencyRecord.id).label("gap_count")).join(Employee).where(Employee.is_archived.is_(False), CompetencyRecord.current_level < CompetencyRecord.required_level)
    if company:
        query = query.where(Employee.company == company)
    query = query.group_by(CompetencyRecord.competency_name).order_by(func.count(CompetencyRecord.id).desc())
    rows = list(session.execute(query).all())
    return pd.DataFrame(rows, columns=["Competency", "Gap count"])

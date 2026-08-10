"""Local same-department comparison across selected group companies."""

from datetime import date

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from models.models import Employee
from services.analytics_service import age_on


def available_departments(session: Session) -> list[str]:
    departments = session.scalars(
        select(Employee.department)
        .where(Employee.is_archived.is_(False), Employee.department.is_not(None), Employee.department != "")
        .distinct()
        .order_by(Employee.department)
    )
    return list(departments)


def company_department_comparison(session: Session, department: str, companies: list[str]) -> pd.DataFrame:
    rows = []
    for company in companies:
        employees = list(
            session.scalars(
                select(Employee).where(
                    Employee.is_archived.is_(False),
                    Employee.company == company,
                    Employee.department == department,
                )
            )
        )
        ages = [age_on(employee.birth_date) for employee in employees if age_on(employee.birth_date) is not None]
        tenures = [_tenure_years(employee.date_join) for employee in employees if employee.date_join]
        competency_gaps = sum(
            record.current_level < record.required_level
            for employee in employees
            for record in employee.competencies
        )
        rows.append(
            {
                "Company": company,
                "Department": department,
                "Headcount": len(employees),
                "Average age": round(sum(ages) / len(ages), 1) if ages else None,
                "Average tenure (years)": round(sum(tenures) / len(tenures), 1) if tenures else None,
                "Critical positions": sum(employee.critical_position for employee in employees),
                "Competency gaps": competency_gaps,
            }
        )
    return pd.DataFrame(rows)


def _tenure_years(join_date: date) -> float:
    return round((date.today() - join_date).days / 365.25, 1)

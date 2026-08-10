"""Talent map and talent-pool calculations from local assessment records."""

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from models.models import Employee


def talent_snapshot(session: Session, company: str | None = None) -> pd.DataFrame:
    query = select(Employee).where(Employee.is_archived.is_(False))
    if company:
        query = query.where(Employee.company == company)
    rows = []
    for employee in session.scalars(query.order_by(Employee.full_name)):
        assessment = max(employee.talent_assessments, key=lambda item: item.assessment_year, default=None)
        appraisal = max(employee.appraisals, key=lambda item: item.appraisal_year, default=None)
        leadership = employee.leadership_assessments
        leadership_score = sum(item.current_level for item in leadership) / len(leadership) if leadership else None
        skill_gaps = sum(item.current_level < item.required_level for item in employee.competencies)
        readiness = assessment.readiness_level if assessment else "NOT_ASSESSED"
        ready_now = readiness == "READY_NOW" or bool(
            appraisal and assessment and appraisal.score >= 4 and assessment.potential_score >= 4 and skill_gaps == 0 and (leadership_score is None or leadership_score >= 4)
        )
        rows.append({
            "Employee": employee.full_name,
            "Employee code": employee.employee_code,
            "Company": employee.company,
            "Department": employee.department or "—",
            "Position": employee.current_position or "—",
            "Performance": appraisal.score if appraisal else None,
            "Potential": assessment.potential_score if assessment else None,
            "Nine-box": assessment.nine_box_result if assessment else "Not assessed",
            "Readiness": readiness,
            "Talent pool": assessment.talent_pool_category if assessment else "—",
            "Leadership avg": round(leadership_score, 2) if leadership_score is not None else None,
            "Skill gaps": skill_gaps,
            "Ready now": "Yes" if ready_now else "No",
        })
    return pd.DataFrame(rows)

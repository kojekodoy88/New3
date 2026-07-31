"""Validated, transactional Excel import for approved offline workbooks."""

from __future__ import annotations

from datetime import date, datetime
from io import BytesIO

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from config.settings import COMPANIES
from models.models import CareerHistory, CompetencyRecord, Employee, PerformanceAppraisal, User
from services.audit_service import record_event


SHEET_ALIASES = {
    "basic_employee_data": "basic",
    "basic employees": "basic",
    "career_history": "career",
    "career history": "career",
    "performance_appraisals": "appraisals",
    "5_year_pa_scores": "appraisals",
    "competency_matrix": "competencies",
    "competency matrix": "competencies",
}
REQUIRED_COLUMNS = {
    "basic": {"employee_code", "company", "full_name"},
    "career": {"employee_code", "position"},
    "appraisals": {"employee_code", "appraisal_year", "score"},
    "competencies": {"employee_code", "competency_name", "required_level", "current_level"},
}


def template_workbook() -> bytes:
    sheets = {
        "basic_employee_data": pd.DataFrame(
            [{"employee_code": "MEB-001", "company": "MEB", "full_name": "Example Employee", "birth_date": "1985-05-16", "gender": "Female", "employment_status": "Permanent", "education": "Bachelor", "email": "employee@local", "current_position": "Operations Lead", "current_grade": "G8", "critical_position": "TRUE", "potential_score": 4.0}]
        ),
        "career_history": pd.DataFrame(
            [{"employee_code": "MEB-001", "position": "Operations Lead", "grade": "G8", "department": "Operations", "start_date": "2022-01-01", "end_date": ""}]
        ),
        "performance_appraisals": pd.DataFrame(
            [{"employee_code": "MEB-001", "appraisal_year": 2025, "score": 4.2, "rating": "Exceeds Expectations"}]
        ),
        "competency_matrix": pd.DataFrame(
            [{"employee_code": "MEB-001", "competency_name": "Strategic Planning", "required_level": 4, "current_level": 3, "certification": "", "expiry_date": "", "notes": "Development plan required"}]
        ),
    }
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for sheet_name, frame in sheets.items():
            frame.to_excel(writer, sheet_name=sheet_name, index=False)
    return output.getvalue()


def _clean(value):
    if pd.isna(value):
        return None
    cleaned = str(value).strip()
    return cleaned or None


def _date(value) -> date | None:
    if pd.isna(value) or value in (None, ""):
        return None
    return pd.to_datetime(value, errors="raise").date()


def _boolean(value) -> bool:
    return str(value).strip().lower() in {"true", "1", "yes", "y"}


def _sheet_kind(sheet_name: str) -> str | None:
    return SHEET_ALIASES.get(sheet_name.strip().lower())


def _validate_frame(kind: str, frame: pd.DataFrame) -> list[str]:
    frame.columns = [str(column).strip().lower() for column in frame.columns]
    missing = REQUIRED_COLUMNS[kind] - set(frame.columns)
    if missing:
        return [f"{kind}: missing columns {', '.join(sorted(missing))}."]
    if frame.empty:
        return [f"{kind}: sheet contains no records."]
    duplicates = frame["employee_code"].duplicated(keep=False)
    if kind == "basic" and duplicates.any():
        return [f"{kind}: duplicate employee_code values in the same sheet."]
    return []


def import_workbook(session: Session, workbook: bytes, actor: User) -> dict:
    totals = {"employees": 0, "career_records": 0, "appraisals": 0, "competencies": 0}
    try:
        excel = pd.ExcelFile(BytesIO(workbook), engine="openpyxl")
        recognized = [(name, _sheet_kind(name)) for name in excel.sheet_names]
        recognized = [(name, kind) for name, kind in recognized if kind]
        if not recognized:
            raise ValueError("No approved worksheet names were found in this workbook.")
        errors: list[str] = []
        parsed: list[tuple[str, pd.DataFrame]] = []
        for sheet_name, kind in recognized:
            frame = pd.read_excel(excel, sheet_name=sheet_name)
            errors.extend(_validate_frame(kind, frame))
            parsed.append((kind, frame))
        if errors:
            raise ValueError(" ".join(errors))
        for kind, frame in parsed:
            for _, row in frame.iterrows():
                if kind == "basic":
                    _upsert_employee(session, row)
                    totals["employees"] += 1
                elif kind == "career":
                    _upsert_career(session, row)
                    totals["career_records"] += 1
                elif kind == "appraisals":
                    _upsert_appraisal(session, row)
                    totals["appraisals"] += 1
                elif kind == "competencies":
                    _upsert_competency(session, row)
                    totals["competencies"] += 1
        record_event(session, "MASS_IMPORT_COMPLETED", actor=actor, target_type="Workbook", details=totals)
        session.commit()
    except Exception as error:
        session.rollback()
        record_event(session, "MASS_IMPORT_REJECTED", actor=actor, target_type="Workbook", details={"reason": str(error)[:500]})
        session.commit()
        raise ValueError(f"Import cancelled. No data was changed: {error}") from error
    return totals


def _employee(session: Session, code: str) -> Employee:
    employee = session.scalar(select(Employee).where(Employee.employee_code == _clean(code)))
    if not employee:
        raise ValueError(f"Employee code '{code}' does not exist. Import basic_employee_data first.")
    return employee


def _upsert_employee(session: Session, row) -> None:
    company = _clean(row["company"])
    if company not in COMPANIES:
        raise ValueError(f"Company '{company}' is invalid. Use MEB, ELB, or DEB.")
    code = _clean(row["employee_code"])
    employee = session.scalar(select(Employee).where(Employee.employee_code == code))
    values = {
        "company": company,
        "full_name": _clean(row["full_name"]),
        "birth_date": _date(row.get("birth_date")),
        "gender": _clean(row.get("gender")),
        "employment_status": _clean(row.get("employment_status")),
        "education": _clean(row.get("education")),
        "email": _clean(row.get("email")),
        "current_position": _clean(row.get("current_position")),
        "current_grade": _clean(row.get("current_grade")),
        "critical_position": _boolean(row.get("critical_position")),
        "potential_score": float(row["potential_score"]) if pd.notna(row.get("potential_score")) else None,
        "updated_at": datetime.utcnow(),
    }
    if employee:
        for key, value in values.items():
            setattr(employee, key, value)
    else:
        session.add(Employee(employee_code=code, **values))


def _upsert_career(session: Session, row) -> None:
    employee = _employee(session, row["employee_code"])
    position = _clean(row["position"])
    start_date = _date(row.get("start_date"))
    record = session.scalar(select(CareerHistory).where(CareerHistory.employee_id == employee.id, CareerHistory.position == position, CareerHistory.start_date == start_date))
    if not record:
        record = CareerHistory(employee_id=employee.id, position=position, start_date=start_date)
        session.add(record)
    record.grade = _clean(row.get("grade"))
    record.department = _clean(row.get("department"))
    record.end_date = _date(row.get("end_date"))


def _upsert_appraisal(session: Session, row) -> None:
    employee = _employee(session, row["employee_code"])
    year = int(row["appraisal_year"])
    record = session.scalar(select(PerformanceAppraisal).where(PerformanceAppraisal.employee_id == employee.id, PerformanceAppraisal.appraisal_year == year))
    if not record:
        record = PerformanceAppraisal(employee_id=employee.id, appraisal_year=year, score=float(row["score"]))
        session.add(record)
    record.score = float(row["score"])
    record.rating = _clean(row.get("rating"))


def _upsert_competency(session: Session, row) -> None:
    employee = _employee(session, row["employee_code"])
    name = _clean(row["competency_name"])
    record = session.scalar(select(CompetencyRecord).where(CompetencyRecord.employee_id == employee.id, CompetencyRecord.competency_name == name))
    if not record:
        record = CompetencyRecord(employee_id=employee.id, competency_name=name)
        session.add(record)
    record.required_level = int(row["required_level"])
    record.current_level = int(row["current_level"])
    record.certification = _clean(row.get("certification"))
    record.expiry_date = _date(row.get("expiry_date"))
    record.notes = _clean(row.get("notes"))

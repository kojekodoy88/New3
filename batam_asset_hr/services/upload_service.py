"""Validated, transactional Excel import for approved offline workbooks."""

from __future__ import annotations

from datetime import date, datetime
from io import BytesIO

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from config.settings import COMPANIES
from models.models import CareerHistory, CertificationRecord, CompetencyRecord, DisciplinaryAction, Employee, LeadershipBehaviorAssessment, PerformanceAppraisal, SuccessionPlan, TalentAssessment, TrainingRecord, User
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
    "talent_assessment": "talent",
    "medco_leadership_behavior": "leadership",
    "succession_plan": "succession",
    "disciplinary_actions": "discipline",
    "certifications": "certifications",
    "training_records": "training",
}
REQUIRED_COLUMNS = {
    "basic": {"employee_code", "company", "full_name"},
    "career": {"employee_code", "position"},
    "appraisals": {"employee_code", "appraisal_year", "score"},
    "competencies": {"employee_code", "competency_name", "required_level", "current_level"},
    "talent": {"employee_code", "assessment_year", "potential_score", "readiness_level"},
    "leadership": {"employee_code", "assessment_year", "behavior_code", "behavior_name", "current_level"},
    "succession": {"position_code", "company", "successor_employee_code"},
    "discipline": {"employee_code", "action_date", "action_category"},
    "certifications": {"employee_code", "certification_name"},
    "training": {"employee_code", "program_name"},
}


def template_workbook() -> bytes:
    sheets = {
        "basic_employee_data": pd.DataFrame(
            [{"employee_code": "MEB-001", "company": "MEB", "full_name": "Example Employee", "birth_date": "1985-05-16", "birth_place": "Batam", "date_join": "2010-06-01", "retirement_age": 58, "retirement_date": "2043-05-16", "last_promotion_date": "2022-01-01", "gender": "Female", "employment_status": "Permanent", "education": "Bachelor", "email": "employee@local", "business_unit": "Operations", "division": "Asset Management", "department": "Operations Excellence", "section": "Planning", "manager_employee_code": "MEB-010", "current_position": "Operations Lead", "current_grade": "G8", "critical_position": "TRUE", "potential_score": 4.0}]
        ),
        "career_history": pd.DataFrame(
            [{"employee_code": "MEB-001", "career_event_type": "PROMOTION", "position": "Operations Lead", "grade": "G8", "department": "Operations Excellence", "effective_date": "2022-01-01", "end_date": ""}]
        ),
        "performance_appraisals": pd.DataFrame(
            [{"employee_code": "MEB-001", "appraisal_year": 2025, "score": 4.2, "rating": "Exceeds Expectations"}]
        ),
        "competency_matrix": pd.DataFrame(
            [{"employee_code": "MEB-001", "competency_name": "Strategic Planning", "competency_category": "LEADERSHIP", "skill_type": "SOFT_SKILL", "required_level": 4, "current_level": 3, "assessment_date": "2025-12-01", "certification": "", "expiry_date": "", "notes": "Development plan required"}]
        ),
        "talent_assessment": pd.DataFrame(
            [{"employee_code": "MEB-001", "assessment_year": 2025, "potential_score": 4.0, "potential_category": "High Potential", "readiness_level": "READY_1_TO_2_YEARS", "talent_pool_category": "Future Leader", "career_aspiration": "Senior leadership role", "mobility_preference": "GROUP_WIDE", "retention_risk": "LOW", "nine_box_result": "High Performance / High Potential", "comments": "Leadership development plan"}]
        ),
        "medco_leadership_behavior": pd.DataFrame(
            [{"employee_code": "MEB-001", "assessment_year": 2025, "behavior_code": "MLB-01", "behavior_name": "Grow People Capabilities", "required_level": 4, "current_level": 3, "behavior_score": 3.5, "assessor": "HR Calibration", "assessment_date": "2025-12-01", "development_action": "Coaching and mentoring assignment"}, {"employee_code": "MEB-001", "assessment_year": 2025, "behavior_code": "MLB-02", "behavior_name": "Take Ownership", "required_level": 4, "current_level": 4, "behavior_score": 4.0, "assessor": "HR Calibration", "assessment_date": "2025-12-01", "development_action": ""}, {"employee_code": "MEB-001", "assessment_year": 2025, "behavior_code": "MLB-03", "behavior_name": "Foster Collaboration", "required_level": 4, "current_level": 4, "behavior_score": 4.0, "assessor": "HR Calibration", "assessment_date": "2025-12-01", "development_action": ""}, {"employee_code": "MEB-001", "assessment_year": 2025, "behavior_code": "MLB-04", "behavior_name": "Delivery Result", "required_level": 4, "current_level": 4, "behavior_score": 4.0, "assessor": "HR Calibration", "assessment_date": "2025-12-01", "development_action": ""}, {"employee_code": "MEB-001", "assessment_year": 2025, "behavior_code": "MLB-05", "behavior_name": "Sustain Grow", "required_level": 4, "current_level": 3, "behavior_score": 3.5, "assessor": "HR Calibration", "assessment_date": "2025-12-01", "development_action": "Development assignment"}]
        ),
        "succession_plan": pd.DataFrame(
            [{"position_code": "MEB-OPS-LEAD", "company": "MEB", "critical_position": "TRUE", "incumbent_employee_code": "MEB-010", "successor_employee_code": "MEB-001", "successor_rank": "PRIMARY", "successor_readiness": "READY_1_TO_2_YEARS", "successor_gap": "Grow People Capabilities", "development_action": "Mentoring", "target_ready_date": "2027-01-01", "succession_status": "ACTIVE"}]
        ),
        "disciplinary_actions": pd.DataFrame(
            [{"employee_code": "MEB-001", "action_date": "2024-02-01", "action_category": "Coaching", "status": "Closed", "notes": "Example only"}]
        ),
        "certifications": pd.DataFrame(
            [{"employee_code": "MEB-001", "certification_name": "Project Management", "issuer": "Internal Academy", "certificate_number": "CERT-001", "issue_date": "2024-01-01", "expiry_date": "2027-01-01", "status": "Active"}]
        ),
        "training_records": pd.DataFrame(
            [{"employee_code": "MEB-001", "program_name": "Leadership Essentials", "provider": "Internal Academy", "start_date": "2025-01-10", "end_date": "2025-01-12", "completion_status": "Completed", "linked_competency": "Grow People Capabilities"}]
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


def _integer(value, default: int) -> int:
    if pd.isna(value) or value in (None, ""):
        return default
    return int(value)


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
    totals = {"employees": 0, "career_records": 0, "appraisals": 0, "competencies": 0, "talent_assessments": 0, "leadership_assessments": 0, "succession_plans": 0, "disciplinary_actions": 0, "certifications": 0, "training_records": 0}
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
                elif kind == "talent":
                    _upsert_talent_assessment(session, row)
                    totals["talent_assessments"] += 1
                elif kind == "leadership":
                    _upsert_leadership_assessment(session, row)
                    totals["leadership_assessments"] += 1
                elif kind == "succession":
                    _upsert_succession_plan(session, row)
                    totals["succession_plans"] += 1
                elif kind == "discipline":
                    _upsert_disciplinary_action(session, row)
                    totals["disciplinary_actions"] += 1
                elif kind == "certifications":
                    _upsert_certification(session, row)
                    totals["certifications"] += 1
                elif kind == "training":
                    _upsert_training_record(session, row)
                    totals["training_records"] += 1
        record_event(session, "MASS_IMPORT_COMPLETED", actor=actor, target_type="Workbook", details=totals)
        session.commit()
    except Exception as error:
        session.rollback()
        record_event(session, "MASS_IMPORT_REJECTED", actor=actor, target_type="Workbook", details={"reason": str(error)[:500]})
        session.commit()
        raise ValueError(f"Import cancelled. No data was changed: {error}") from error
    return totals


def _employee(session: Session, code: str) -> Employee:
    employee = session.scalar(select(Employee).where(Employee.employee_code == _clean(code), Employee.is_archived.is_(False)))
    if not employee:
        raise ValueError(f"Employee code '{code}' does not exist. Import basic_employee_data first.")
    return employee


def _upsert_employee(session: Session, row) -> None:
    company = _clean(row["company"])
    if company not in COMPANIES:
        raise ValueError(f"Company '{company}' is invalid. Use MEB, ELB, or DEB.")
    code = _clean(row["employee_code"])
    potential_score = row.get("potential_score")
    employee = session.scalar(select(Employee).where(Employee.employee_code == code))
    values = {
        "company": company,
        "full_name": _clean(row["full_name"]),
        "birth_date": _date(row.get("birth_date")),
        "birth_place": _clean(row.get("birth_place")),
        "gender": _clean(row.get("gender")),
        "employment_status": _clean(row.get("employment_status")),
        "education": _clean(row.get("education")),
        "email": _clean(row.get("email")),
        "date_join": _date(row.get("date_join")),
        "retirement_age": _integer(row.get("retirement_age"), 58),
        "retirement_date": _date(row.get("retirement_date")),
        "last_promotion_date": _date(row.get("last_promotion_date")),
        "department": _clean(row.get("department")),
        "division": _clean(row.get("division")),
        "section": _clean(row.get("section")),
        "business_unit": _clean(row.get("business_unit")),
        "manager_employee_code": _clean(row.get("manager_employee_code")),
        "current_position": _clean(row.get("current_position")),
        "current_grade": _clean(row.get("current_grade")),
        "critical_position": _boolean(row.get("critical_position")),
        "potential_score": float(potential_score) if pd.notna(potential_score) else None,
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
    start_date = _date(row.get("effective_date")) or _date(row.get("start_date"))
    record = session.scalar(select(CareerHistory).where(CareerHistory.employee_id == employee.id, CareerHistory.position == position, CareerHistory.start_date == start_date))
    if not record:
        record = CareerHistory(employee_id=employee.id, position=position, start_date=start_date)
        session.add(record)
    record.grade = _clean(row.get("grade"))
    record.department = _clean(row.get("department"))
    record.career_event_type = _clean(row.get("career_event_type"))
    record.end_date = _date(row.get("end_date"))
    if record.career_event_type == "PROMOTION":
        if not employee.last_promotion_date or (start_date and start_date > employee.last_promotion_date):
            employee.last_promotion_date = start_date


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
    record.competency_category = _clean(row.get("competency_category"))
    record.skill_type = _clean(row.get("skill_type"))
    record.assessment_date = _date(row.get("assessment_date"))
    record.certification = _clean(row.get("certification"))
    record.expiry_date = _date(row.get("expiry_date"))
    record.notes = _clean(row.get("notes"))


def _upsert_talent_assessment(session: Session, row) -> None:
    employee = _employee(session, row["employee_code"])
    year = int(row["assessment_year"])
    record = session.scalar(select(TalentAssessment).where(TalentAssessment.employee_id == employee.id, TalentAssessment.assessment_year == year))
    if not record:
        record = TalentAssessment(employee_id=employee.id, assessment_year=year, potential_score=float(row["potential_score"]))
        session.add(record)
    record.potential_score = float(row["potential_score"])
    record.potential_category = _clean(row.get("potential_category"))
    record.readiness_level = _clean(row.get("readiness_level"))
    record.talent_pool_category = _clean(row.get("talent_pool_category"))
    record.career_aspiration = _clean(row.get("career_aspiration"))
    record.mobility_preference = _clean(row.get("mobility_preference"))
    record.retention_risk = _clean(row.get("retention_risk"))
    record.nine_box_result = _clean(row.get("nine_box_result"))
    record.comments = _clean(row.get("comments"))


def _upsert_leadership_assessment(session: Session, row) -> None:
    employee = _employee(session, row["employee_code"])
    year = int(row["assessment_year"])
    code = _clean(row["behavior_code"])
    record = session.scalar(select(LeadershipBehaviorAssessment).where(LeadershipBehaviorAssessment.employee_id == employee.id, LeadershipBehaviorAssessment.assessment_year == year, LeadershipBehaviorAssessment.behavior_code == code))
    if not record:
        record = LeadershipBehaviorAssessment(employee_id=employee.id, assessment_year=year, behavior_code=code, behavior_name=_clean(row["behavior_name"]))
        session.add(record)
    record.behavior_name = _clean(row["behavior_name"])
    record.required_level = _integer(row.get("required_level"), 1)
    record.current_level = int(row["current_level"])
    record.behavior_score = float(row["behavior_score"]) if pd.notna(row.get("behavior_score")) else None
    record.assessor = _clean(row.get("assessor"))
    record.assessment_date = _date(row.get("assessment_date"))
    record.development_action = _clean(row.get("development_action"))


def _upsert_succession_plan(session: Session, row) -> None:
    company = _clean(row["company"])
    if company not in COMPANIES:
        raise ValueError(f"Company '{company}' is invalid. Use MEB, ELB, or DEB.")
    position_code = _clean(row["position_code"])
    successor_code = _clean(row["successor_employee_code"])
    _employee(session, successor_code)
    record = session.scalar(select(SuccessionPlan).where(SuccessionPlan.position_code == position_code, SuccessionPlan.successor_employee_code == successor_code))
    if not record:
        record = SuccessionPlan(position_code=position_code, company=company, successor_employee_code=successor_code)
        session.add(record)
    record.company = company
    record.critical_position = _boolean(row.get("critical_position"))
    record.incumbent_employee_code = _clean(row.get("incumbent_employee_code"))
    record.successor_rank = _clean(row.get("successor_rank"))
    record.successor_readiness = _clean(row.get("successor_readiness"))
    record.successor_gap = _clean(row.get("successor_gap"))
    record.development_action = _clean(row.get("development_action"))
    record.target_ready_date = _date(row.get("target_ready_date"))
    record.succession_status = _clean(row.get("succession_status"))


def _upsert_disciplinary_action(session: Session, row) -> None:
    employee = _employee(session, row["employee_code"])
    action_date = _date(row["action_date"])
    category = _clean(row["action_category"])
    record = session.scalar(select(DisciplinaryAction).where(DisciplinaryAction.employee_id == employee.id, DisciplinaryAction.action_date == action_date, DisciplinaryAction.action_category == category))
    if not record:
        record = DisciplinaryAction(employee_id=employee.id, action_date=action_date, action_category=category)
        session.add(record)
    record.status = _clean(row.get("status"))
    record.notes = _clean(row.get("notes"))


def _upsert_certification(session: Session, row) -> None:
    employee = _employee(session, row["employee_code"])
    name = _clean(row["certification_name"])
    record = session.scalar(select(CertificationRecord).where(CertificationRecord.employee_id == employee.id, CertificationRecord.certification_name == name))
    if not record:
        record = CertificationRecord(employee_id=employee.id, certification_name=name)
        session.add(record)
    record.issuer = _clean(row.get("issuer"))
    record.certificate_number = _clean(row.get("certificate_number"))
    record.issue_date = _date(row.get("issue_date"))
    record.expiry_date = _date(row.get("expiry_date"))
    record.status = _clean(row.get("status"))


def _upsert_training_record(session: Session, row) -> None:
    employee = _employee(session, row["employee_code"])
    name = _clean(row["program_name"])
    record = session.scalar(select(TrainingRecord).where(TrainingRecord.employee_id == employee.id, TrainingRecord.program_name == name))
    if not record:
        record = TrainingRecord(employee_id=employee.id, program_name=name)
        session.add(record)
    record.provider = _clean(row.get("provider"))
    record.start_date = _date(row.get("start_date"))
    record.end_date = _date(row.get("end_date"))
    record.completion_status = _clean(row.get("completion_status"))
    record.linked_competency = _clean(row.get("linked_competency"))

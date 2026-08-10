"""Read-only individual employee profile and workforce search."""

import pandas as pd
import streamlit as st
from sqlalchemy import select

from models.models import Employee
from services.analytics_service import age_on, days_to_retirement
from services.photo_service import photo_file


def render(session, company: str | None) -> None:
    st.markdown('<div class="page-kicker">READ-ONLY EMPLOYEE PROFILE</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Employee 360</h1>', unsafe_allow_html=True)
    query = select(Employee).where(Employee.is_archived.is_(False))
    if company:
        query = query.where(Employee.company == company)
    employees = list(session.scalars(query.order_by(Employee.full_name)))
    if not employees:
        st.info("No employee records are available in this scope.")
        return
    selected = st.selectbox("Find an employee", employees, format_func=lambda person: f"{person.full_name} · {person.employee_code} · {person.company}")
    local_photo = photo_file(selected)
    if local_photo:
        photo, profile = st.columns((.32, .68), gap="large")
        with photo:
            st.image(str(local_photo), caption=f"{selected.full_name} · local photo", use_container_width=True)
        with profile:
            st.caption("Employee profile")
            st.write(selected.current_position or "Position not recorded")
    summary = [
        {"Employee ID": selected.employee_code, "Company": selected.company, "Department": selected.department or "—", "Position": selected.current_position or "—", "Grade": selected.current_grade or "—", "Date join": selected.date_join or "—", "Last promotion": selected.last_promotion_date or "—", "Retirement date": selected.retirement_date or "—", "Age": age_on(selected.birth_date) or "—", "Retirement countdown": f"{days_to_retirement(selected):,} days" if days_to_retirement(selected) is not None else "—"},
    ]
    st.dataframe(pd.DataFrame(summary), use_container_width=True, hide_index=True)
    career, competency = st.columns(2, gap="large")
    with career:
        st.subheader("Career history")
        records = [{"Event": item.career_event_type or "—", "Position": item.position, "Grade": item.grade, "Department": item.department, "Effective date": item.start_date, "End": item.end_date} for item in selected.career_history]
        st.dataframe(pd.DataFrame(records) if records else pd.DataFrame(columns=["Event", "Position", "Grade", "Department", "Effective date", "End"]), use_container_width=True, hide_index=True)
    with competency:
        st.subheader("Competency matrix")
        records = [{"Competency": item.competency_name, "Current": item.current_level, "Required": item.required_level, "Certification": item.certification or "—"} for item in selected.competencies]
        st.dataframe(pd.DataFrame(records) if records else pd.DataFrame(columns=["Competency", "Current", "Required", "Certification"]), use_container_width=True, hide_index=True)
    st.subheader("Performance appraisals")
    records = [{"Year": item.appraisal_year, "Score": item.score, "Rating": item.rating or "—"} for item in sorted(selected.appraisals, key=lambda record: record.appraisal_year, reverse=True)]
    st.dataframe(pd.DataFrame(records) if records else pd.DataFrame(columns=["Year", "Score", "Rating"]), use_container_width=True, hide_index=True)
    st.subheader("Medco Leadership Behavior")
    records = [{"Year": item.assessment_year, "Behavior": item.behavior_name, "Current": item.current_level, "Required": item.required_level, "Score": item.behavior_score or "—", "Development action": item.development_action or "—"} for item in sorted(selected.leadership_assessments, key=lambda item: (item.assessment_year, item.behavior_code), reverse=True)]
    st.dataframe(pd.DataFrame(records) if records else pd.DataFrame(columns=["Year", "Behavior", "Current", "Required", "Score", "Development action"]), use_container_width=True, hide_index=True)

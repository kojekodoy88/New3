"""Administrator-only archive recovery workspace."""

import pandas as pd
import streamlit as st

from services.archive_service import archived_employees, restore_employee


def render(session, actor) -> None:
    st.markdown('<div class="page-kicker">ARCHIVED EMPLOYEE RECORDS</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Employee archive</h1>', unsafe_allow_html=True)
    st.markdown('<p class="page-subtitle">Archived employees are excluded from all active dashboards, talent views, reports, and comparisons. Only Administrators can restore them.</p>', unsafe_allow_html=True)
    employees = archived_employees(session)
    if not employees:
        st.info("No employee records are currently archived.")
        return
    frame = pd.DataFrame([{"Employee No.": employee.employee_code, "Full name": employee.full_name, "Company": employee.company, "Archived at": employee.archived_at} for employee in employees])
    st.dataframe(frame, use_container_width=True, hide_index=True)
    employee = st.selectbox("Select an archived employee to restore", employees, format_func=lambda item: f"{item.employee_code} · {item.full_name}")
    if st.button("Restore employee to active data", type="primary", use_container_width=True):
        restore_employee(session, employee, actor)
        st.success("Employee record and related information were restored to active views.")
        st.rerun()
"""Controlled one-by-one employee record entry for HR editors."""

from datetime import date

import streamlit as st
from sqlalchemy import select

from config.settings import COMPANIES
from models.models import Employee
from services.archive_service import archive_employee
from services.audit_service import record_event


def render(session, actor) -> None:
    st.markdown('<div class="page-kicker">CONTROLLED HR DATA ENTRY</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Employee data management</h1>', unsafe_allow_html=True)
    st.markdown('<p class="page-subtitle">Create or update core employee data one record at a time. Career, competency, and talent history can be imported through the structured workbook.</p>', unsafe_allow_html=True)
    employees = list(session.scalars(select(Employee).where(Employee.is_archived.is_(False)).order_by(Employee.full_name)))
    options = [None] + employees
    selected = st.selectbox("Select an employee to update or create a new record", options, format_func=lambda item: "Create new employee" if item is None else f"{item.employee_code} · {item.full_name}")
    with st.form("employee_management_form"):
        left, right = st.columns(2)
        with left:
            employee_code = st.text_input("Employee number", value=selected.employee_code if selected else "")
            company = st.selectbox("Company", COMPANIES, index=COMPANIES.index(selected.company) if selected else 0)
            full_name = st.text_input("Full name", value=selected.full_name if selected else "")
            birth_place = st.text_input("Place of birth", value=selected.birth_place or "" if selected else "")
            birth_date = st.date_input("Date of birth", value=selected.birth_date if selected and selected.birth_date else date(1990, 1, 1))
            date_join = st.date_input("Join date", value=selected.date_join if selected and selected.date_join else date.today())
            retirement_age = st.number_input("Retirement age", min_value=50, max_value=70, value=selected.retirement_age if selected else 58)
        with right:
            business_unit = st.text_input("Business unit", value=selected.business_unit or "" if selected else "")
            division = st.text_input("Division", value=selected.division or "" if selected else "")
            department = st.text_input("Department", value=selected.department or "" if selected else "")
            section = st.text_input("Section", value=selected.section or "" if selected else "")
            position = st.text_input("Position", value=selected.current_position or "" if selected else "")
            grade = st.text_input("Grade", value=selected.current_grade or "" if selected else "")
            manager = st.text_input("Manager employee number", value=selected.manager_employee_code or "" if selected else "")
        saved = st.form_submit_button("Save employee record", type="primary", use_container_width=True)
    archive_clicked = False
    if selected:
        st.divider()
        st.warning("Archive removes this employee and all related records from active dashboards, reports, talent views, and comparisons. An Administrator can restore the record later.")
        archive_clicked = st.button("Archive employee", key="archive-employee", use_container_width=True)
    if archive_clicked:
        archive_employee(session, selected, actor)
        st.success("Employee was moved to the archive.")
        st.rerun()
    if not saved:
        return
    if not employee_code.strip() or not full_name.strip():
        st.error("Employee number and full name are required.")
        return
    employee = selected or session.scalar(select(Employee).where(Employee.employee_code == employee_code.strip()))
    if employee and selected is None and employee.employee_code != employee_code.strip():
        st.error("This employee number is already used by another employee.")
        return
    if not employee:
        employee = Employee(employee_code=employee_code.strip(), company=company, full_name=full_name.strip())
        session.add(employee)
    employee.company = company
    employee.full_name = full_name.strip()
    employee.birth_place = birth_place.strip() or None
    employee.birth_date = birth_date
    employee.date_join = date_join
    employee.retirement_age = int(retirement_age)
    employee.business_unit = business_unit.strip() or None
    employee.division = division.strip() or None
    employee.department = department.strip() or None
    employee.section = section.strip() or None
    employee.current_position = position.strip() or None
    employee.current_grade = grade.strip() or None
    employee.manager_employee_code = manager.strip() or None
    record_event(session, "EMPLOYEE_SAVED", actor=actor, target_type="Employee", target_reference=employee.employee_code)
    session.commit()
    st.success("Employee data was saved locally.")

"""Controlled one-by-one employee record entry for HR editors."""

from datetime import date

import streamlit as st
from sqlalchemy import select

from config.settings import COMPANIES
from models.models import Employee
from services.audit_service import record_event


def render(session, actor) -> None:
    st.markdown('<div class="page-kicker">CONTROLLED HR DATA ENTRY</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Employee data management</h1>', unsafe_allow_html=True)
    st.markdown('<p class="page-subtitle">Tambah atau perbarui data dasar pegawai secara satu per satu. Riwayat, kompetensi, dan talent tetap diimpor melalui workbook terstruktur.</p>', unsafe_allow_html=True)
    employees = list(session.scalars(select(Employee).order_by(Employee.full_name)))
    options = [None] + employees
    selected = st.selectbox("Pilih pegawai untuk diperbarui atau buat data baru", options, format_func=lambda item: "Buat pegawai baru" if item is None else f"{item.employee_code} · {item.full_name}")
    with st.form("employee_management_form"):
        left, right = st.columns(2)
        with left:
            employee_code = st.text_input("No Karyawan", value=selected.employee_code if selected else "")
            company = st.selectbox("Perusahaan", COMPANIES, index=COMPANIES.index(selected.company) if selected else 0)
            full_name = st.text_input("Nama lengkap", value=selected.full_name if selected else "")
            birth_place = st.text_input("Tempat lahir", value=selected.birth_place or "" if selected else "")
            birth_date = st.date_input("Tanggal lahir", value=selected.birth_date if selected and selected.birth_date else date(1990, 1, 1))
            date_join = st.date_input("Date join", value=selected.date_join if selected and selected.date_join else date.today())
            retirement_age = st.number_input("Usia pensiun", min_value=50, max_value=70, value=selected.retirement_age if selected else 58)
        with right:
            business_unit = st.text_input("Business unit", value=selected.business_unit or "" if selected else "")
            division = st.text_input("Divisi", value=selected.division or "" if selected else "")
            department = st.text_input("Departemen", value=selected.department or "" if selected else "")
            section = st.text_input("Section", value=selected.section or "" if selected else "")
            position = st.text_input("Posisi", value=selected.current_position or "" if selected else "")
            grade = st.text_input("Grading", value=selected.current_grade or "" if selected else "")
            manager = st.text_input("No Karyawan atasan", value=selected.manager_employee_code or "" if selected else "")
        saved = st.form_submit_button("Simpan data pegawai", type="primary", use_container_width=True)
    if not saved:
        return
    if not employee_code.strip() or not full_name.strip():
        st.error("No Karyawan dan Nama lengkap wajib diisi.")
        return
    employee = selected or session.scalar(select(Employee).where(Employee.employee_code == employee_code.strip()))
    if employee and selected is None and employee.employee_code != employee_code.strip():
        st.error("No Karyawan sudah digunakan oleh pegawai lain.")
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
    st.success("Data pegawai berhasil disimpan secara lokal.")

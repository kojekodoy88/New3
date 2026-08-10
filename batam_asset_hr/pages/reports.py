"""Read-only local report pack download workspace."""

import streamlit as st
from sqlalchemy import select

from config.settings import COMPANIES
from models.models import Employee
from services.audit_service import record_event
from services.report_service import employee_report, group_report


def _download_report(session, actor, label: str, report_html: str, filename: str, target_reference: str) -> None:
    downloaded = st.download_button(label, data=report_html.encode("utf-8"), file_name=filename, mime="text/html", use_container_width=True)
    if downloaded:
        record_event(session, "REPORT_CREATED", actor=actor, target_type="Leadership Report", target_reference=target_reference)
        session.commit()
    st.components.v1.html(report_html, height=540, scrolling=True)


def render(session, company: str | None, actor) -> None:
    st.markdown('<div class="page-kicker">CONFIDENTIAL LEADERSHIP DOCUMENTS</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Printable report packs</h1>', unsafe_allow_html=True)
    st.markdown('<p class="page-subtitle">Download a local HTML pack, open it on this machine, and use its print command for paper or PDF output.</p>', unsafe_allow_html=True)
    group_tab, employee_tab = st.tabs(["Workforce intelligence", "Employee 360"])
    with group_tab:
        scope = st.selectbox("Report scope", ("BATAM Group",) + COMPANIES, index=0 if company is None else COMPANIES.index(company) + 1)
        selected_company = None if scope == "BATAM Group" else scope
        report = group_report(session, selected_company)
        slug = "batam-group" if selected_company is None else selected_company.lower()
        _download_report(session, actor, "Download workforce intelligence pack", report, f"{slug}-workforce-intelligence-report.html", f"{scope} workforce pack")
    with employee_tab:
        query = select(Employee).where(Employee.is_archived.is_(False))
        if company:
            query = query.where(Employee.company == company)
        employees = list(session.scalars(query.order_by(Employee.full_name)))
        if not employees:
            st.info("No employee records are available in this scope.")
            return
        employee = st.selectbox("Employee for individual pack", employees, format_func=lambda person: f"{person.full_name} · {person.employee_code} · {person.company}")
        report = employee_report(employee)
        _download_report(session, actor, "Download Employee 360 pack", report, f"{employee.employee_code.lower()}-employee-360-report.html", f"{employee.employee_code} Employee 360 pack")

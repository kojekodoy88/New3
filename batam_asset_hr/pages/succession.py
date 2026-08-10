"""Succession readiness and retirement exposure view."""

import pandas as pd
import streamlit as st
from sqlalchemy import select

from models.models import Employee
from services.analytics_service import days_to_retirement


def _latest_score(employee) -> float | None:
    if not employee.appraisals:
        return None
    return max(employee.appraisals, key=lambda record: record.appraisal_year).score


def _nine_box(performance: float | None, potential: float | None) -> str:
    if performance is None or potential is None:
        return "Not assessed"
    performance_band = "High" if performance >= 4 else "Medium" if performance >= 3 else "Low"
    potential_band = "High" if potential >= 4 else "Medium" if potential >= 3 else "Low"
    return f"{performance_band} performance / {potential_band} potential"


def render(session, company: str | None) -> None:
    st.markdown('<div class="page-kicker">WORKFORCE CONTINUITY</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Succession & retirement</h1>', unsafe_allow_html=True)
    query = select(Employee).where(Employee.is_archived.is_(False))
    if company:
        query = query.where(Employee.company == company)
    employees = list(session.scalars(query.order_by(Employee.company, Employee.full_name)))
    retirement_rows = []
    talent_rows = []
    for employee in employees:
        countdown = days_to_retirement(employee)
        if countdown is not None and 0 <= countdown <= 1095:
            retirement_rows.append({"Employee": employee.full_name, "Company": employee.company, "Position": employee.current_position or "—", "Days remaining": countdown, "Critical role": "Yes" if employee.critical_position else "No"})
        performance = _latest_score(employee)
        talent_rows.append({"Employee": employee.full_name, "Company": employee.company, "Position": employee.current_position or "—", "Latest PA": performance or "—", "Potential": employee.potential_score or "—", "9-box placement": _nine_box(performance, employee.potential_score)})
    retiring, talent = st.columns((.9, 1.3), gap="large")
    with retiring:
        st.subheader("Retirement horizon · 3 years")
        st.dataframe(pd.DataFrame(retirement_rows) if retirement_rows else pd.DataFrame(columns=["Employee", "Company", "Position", "Days remaining", "Critical role"]), use_container_width=True, hide_index=True)
    with talent:
        st.subheader("Talent matrix")
        st.dataframe(pd.DataFrame(talent_rows), use_container_width=True, hide_index=True)

"""Read-only comparison of the same department across group companies."""

import plotly.express as px
import streamlit as st

from config.settings import COMPANIES
from services.department_compare_service import available_departments, company_department_comparison


def render(session) -> None:
    st.markdown('<div class="page-kicker">CROSS-COMPANY WORKFORCE COMPARISON</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Department & Company Compare</h1>', unsafe_allow_html=True)
    st.markdown('<p class="page-subtitle">Compare the same department across two or three selected companies.</p>', unsafe_allow_html=True)
    departments = available_departments(session)
    if not departments:
        st.info("Import employee records with Department values before creating a comparison.")
        return
    department = st.selectbox("Department", departments)
    companies = st.multiselect("Companies to compare", COMPANIES, default=list(COMPANIES[:2]), max_selections=3)
    if len(companies) < 2:
        st.info("Select at least two companies to compare the same department.")
        return
    comparison = company_department_comparison(session, department, companies)
    st.dataframe(comparison, use_container_width=True, hide_index=True)
    chart = px.bar(comparison, x="Company", y="Headcount", color="Company", text="Headcount", color_discrete_sequence=["#006FE6", "#F78B1F", "#0B8F67"])
    chart.update_layout(height=340, showlegend=False, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(chart, use_container_width=True)
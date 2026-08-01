"""Executive overview for the three-company group."""

import plotly.express as px
import streamlit as st

from services.analytics_service import competency_gaps, dashboard_metrics, pa_trend
from services.audit_service import backup_reminder_status
from services.auth_service import is_admin


def _metric(label: str, value: int, note: str, orange: bool = False) -> None:
    accent = "orange" if orange else ""
    st.markdown(
        f'<div class="metric-card {accent}"><div class="metric-label">{label}</div><div class="metric-value">{value:,}</div><div class="metric-note">{note}</div></div>',
        unsafe_allow_html=True,
    )


def _backup_indicator(session) -> None:
    status = backup_reminder_status(session)
    if status["state"] == "missing":
        st.warning("Encrypted backup needed — no local backup has been recorded yet. Open Backup & Restore to protect the database and employee photos.")
    elif status["state"] == "due":
        timestamp = status["last_backup"].strftime("%d %b %Y %H:%M UTC")
        st.warning(f"Encrypted backup due — the last recorded backup was {timestamp}, {status['days_since']} days ago.")
    else:
        timestamp = status["last_backup"].strftime("%d %b %Y %H:%M UTC")
        st.success(f"Backup status current — last encrypted backup: {timestamp}. Next reminder in {status['days_until_due']} day(s).")


def render(session, company: str | None, user) -> None:
    scope = company or "BATAM Group"
    st.markdown('<div class="page-kicker">BATAM ASSET PEOPLE INTELLIGENCE PLATFORM</div>', unsafe_allow_html=True)
    st.markdown(f'<h1 class="page-title">People intelligence for {scope}</h1>', unsafe_allow_html=True)
    st.markdown('<p class="page-subtitle">MEB · ELB · DEB | Secure Workforce, Talent & Succession Intelligence</p>', unsafe_allow_html=True)
    if is_admin(user):
        _backup_indicator(session)
    metrics = dashboard_metrics(session, company)
    first, second, third = st.columns(3)
    with first:
        _metric("Total employees", metrics["total_employees"], "Current workforce population")
    with second:
        _metric("Critical positions", metrics["critical_positions"], "Roles flagged for continuity", True)
    with third:
        _metric("Retirement within 1 year", metrics["retiring_soon"], "Succession planning priority", True)

    trend, gaps = st.columns((1.25, 1), gap="large")
    with trend:
        st.subheader("Five-year performance trend")
        trend_data = pa_trend(session, company)
        if trend_data.empty:
            st.info("Import performance appraisal records to view the trend.")
        else:
            chart = px.line(trend_data, x="Year", y="Average score", markers=True, color_discrete_sequence=["#006FE6"])
            chart.update_layout(height=320, margin=dict(l=8, r=8, t=20, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(chart, use_container_width=True)
    with gaps:
        st.subheader("Competency gaps")
        gap_data = competency_gaps(session, company).head(6)
        if gap_data.empty:
            st.info("Import competency records to identify capability gaps.")
        else:
            chart = px.bar(gap_data, x="Gap count", y="Competency", orientation="h", color_discrete_sequence=["#F78B1F"])
            chart.update_layout(height=320, margin=dict(l=8, r=8, t=20, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(chart, use_container_width=True)

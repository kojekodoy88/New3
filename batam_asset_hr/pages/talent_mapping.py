"""Read-only 9-box and ready-now talent pool workspace."""

import plotly.express as px
import streamlit as st

from services.talent_service import talent_snapshot


def render(session, company: str | None) -> None:
    st.markdown('<div class="page-kicker">TALENT & SUCCESSION INTELLIGENCE</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Talent mapping & talent pool</h1>', unsafe_allow_html=True)
    st.markdown('<p class="page-subtitle">9-box positioning combines latest performance, potential, readiness, leadership behavior, and competency gaps.</p>', unsafe_allow_html=True)
    talent = talent_snapshot(session, company)
    if talent.empty:
        st.info("Import Talent Assessment, Performance Appraisal, and Medco Leadership Behavior records to build the talent map.")
        return
    ready_now = talent[talent["Ready now"] == "Yes"]
    first, second, third = st.columns(3)
    with first:
        st.metric("Talent assessed", len(talent))
    with second:
        st.metric("Ready now", len(ready_now))
    with third:
        st.metric("Open skill gaps", int(talent["Skill gaps"].sum()))
    chart_data = talent.dropna(subset=["Performance", "Potential"])
    if not chart_data.empty:
        chart = px.scatter(chart_data, x="Performance", y="Potential", color="Ready now", hover_name="Employee", hover_data=["Company", "Department", "Position", "Readiness", "Skill gaps"], range_x=[1, 5], range_y=[1, 5], color_discrete_map={"Yes": "#F78B1F", "No": "#006FE6"})
        chart.update_layout(height=430, margin=dict(l=8, r=8, t=16, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(chart, use_container_width=True)
    st.subheader("Talent pool & readiness")
    st.dataframe(talent, use_container_width=True, hide_index=True)
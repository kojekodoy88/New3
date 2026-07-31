"""Administrator-only read-only local activity history."""

import streamlit as st
from sqlalchemy import select

from models.models import AuditLog
from services.audit_service import recent_activity


def render(session) -> None:
    st.markdown('<div class="page-kicker">LOCAL ACCOUNTABILITY HISTORY</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Audit activity</h1>', unsafe_allow_html=True)
    st.markdown('<p class="page-subtitle">Records are retained indefinitely in the local SQLite database. This page is read-only.</p>', unsafe_allow_html=True)
    event_types = list(session.scalars(select(AuditLog.event_type).distinct().order_by(AuditLog.event_type)))
    selected_label = st.selectbox("Activity type", ("All activity",) + tuple(event_types))
    selected_type = None if selected_label == "All activity" else selected_label
    activity = recent_activity(session, selected_type)
    if activity.empty:
        st.info("No audit records match this view yet.")
        return
    st.caption(f"{len(activity):,} local audit record(s) shown")
    st.dataframe(activity, use_container_width=True, hide_index=True)

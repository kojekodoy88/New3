"""Admin verification history summary for the encrypted backup workspace."""

from datetime import timezone

import streamlit as st

from services.verification_history_service import history_frame, summary


def render(session) -> None:
    st.markdown("#### Verification history")
    st.caption("Read-only local history of encrypted backup health checks. Records are retained indefinitely.")
    status = summary(session)
    latest = status["latest"]
    if not latest:
        st.info("No encrypted backup verification has been recorded yet.")
        return
    latest_timestamp = latest.occurred_at
    if latest_timestamp.tzinfo is None:
        latest_timestamp = latest_timestamp.replace(tzinfo=timezone.utc)
    latest_time = latest_timestamp.strftime("%d %b %Y %H:%M UTC")
    latest_result = "Passed" if latest.event_type == "BACKUP_VERIFIED" else "Failed"
    first, second, third = st.columns(3)
    with first:
        st.metric("Latest verification", latest_result)
    with second:
        st.metric("Last checked", latest_time)
    with third:
        st.metric("Passed / failed", f"{status['passed']} / {status['failed']}")
    selected_outcome = st.selectbox("Filter verification results", ("All", "Passed", "Failed"), key="verification-history-filter")
    frame = history_frame(session, None if selected_outcome == "All" else selected_outcome)
    st.caption(f"{len(frame):,} local verification record(s) shown")
    st.dataframe(frame, use_container_width=True, hide_index=True)

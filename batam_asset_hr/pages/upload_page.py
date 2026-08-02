"""Admin-only workbook import surface."""

import streamlit as st

from services.upload_service import import_workbook, template_workbook


def render(session, actor) -> None:
    st.markdown('<div class="page-kicker">CONTROLLED DATA OPERATIONS</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Mass data import</h1>', unsafe_allow_html=True)
    st.markdown('<p class="page-subtitle">Use the approved workbook. Every import validates before one local database transaction is committed.</p>', unsafe_allow_html=True)
    st.download_button(
        "Download approved Excel template",
        data=template_workbook(),
        file_name="batam_hr_import_template.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
    upload = st.file_uploader("Select an Excel workbook", type=["xlsx"], help="Approved sheets: basic_employee_data, career_history, performance_appraisals, competency_matrix, talent_assessment, medco_leadership_behavior, succession_plan, disciplinary_actions, certifications, training_records.")
    if not upload:
        return
    st.caption(f"Selected local file: {upload.name}")
    if st.button("Validate and import workbook", type="primary", use_container_width=True):
        try:
            with st.spinner("Validating records and applying local updates..."):
                totals = import_workbook(session, upload.getvalue(), actor)
            st.success("Import completed safely. " + " · ".join(f"{label.replace('_', ' ').title()}: {count}" for label, count in totals.items()))
        except ValueError as error:
            st.error(str(error))

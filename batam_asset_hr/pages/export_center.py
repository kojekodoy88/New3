"""Local multi-format workforce report downloads."""

import streamlit as st

from services.audit_service import record_event
from services.export_service import excel_export, pdf_export, powerpoint_export, word_export, workforce_frame


def render(session, company: str | None, actor) -> None:
    st.markdown('<div class="page-kicker">LOCAL LEADERSHIP REPORTING</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Report export center</h1>', unsafe_allow_html=True)
    frame = workforce_frame(session, company)
    if frame.empty:
        st.info("Impor atau masukkan data pegawai terlebih dahulu untuk membuat laporan.")
        return
    title = f"Workforce Report · {company or 'BATAM Group'}"
    st.dataframe(frame, use_container_width=True, hide_index=True)
    exports = [("Excel", "xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", excel_export(frame)), ("Word", "docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", word_export(frame, title)), ("PowerPoint", "pptx", "application/vnd.openxmlformats-officedocument.presentationml.presentation", powerpoint_export(frame, title)), ("PDF", "pdf", "application/pdf", pdf_export(frame, title))]
    for label, extension, mime, payload in exports:
        if st.download_button(f"Download {label}", data=payload, file_name=f"workforce-report.{extension}", mime=mime, use_container_width=True, key=f"download-{extension}"):
            record_event(session, "REPORT_EXPORTED", actor=actor, target_type="Workforce Report", details={"format": label})
            session.commit()
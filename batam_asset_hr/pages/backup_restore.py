"""Administrator-only local encrypted backup and restore workspace."""

from datetime import datetime

import streamlit as st

from pages.verification_history import render as render_verification_history
from services.audit_service import record_event
from services.backup_service import create_encrypted_backup, restore_encrypted_backup, verify_encrypted_backup
from services.verification_report_service import build_verification_report


def render(session, actor) -> None:
    st.markdown('<div class="page-kicker">OFFLINE DATA PROTECTION</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Backup & restore</h1>', unsafe_allow_html=True)
    st.markdown('<p class="page-subtitle">Every backup contains the local SQLite database and employee photos in one passphrase-encrypted file. The passphrase is never stored.</p>', unsafe_allow_html=True)
    backup_tab, verify_tab, history_tab, restore_tab = st.tabs(["Create encrypted backup", "Verify encrypted backup", "Verification history", "Restore encrypted backup"])
    with backup_tab:
        with st.form("create_backup_form"):
            passphrase = st.text_input("Backup passphrase", type="password")
            confirmation = st.text_input("Confirm backup passphrase", type="password")
            create = st.form_submit_button("Create encrypted backup", type="primary")
        if create:
            if passphrase != confirmation:
                st.error("The passphrases do not match.")
            else:
                try:
                    with st.spinner("Creating encrypted local backup..."):
                        backup, summary = create_encrypted_backup(passphrase)
                    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
                    st.session_state["encrypted_backup"] = backup
                    st.session_state["encrypted_backup_name"] = f"batam-hr-{timestamp}.batambak"
                    record_event(session, "BACKUP_CREATED", actor=actor, target_type="Encrypted Backup", details=summary)
                    session.commit()
                    st.success("Encrypted backup is ready. Save it in a secure location.")
                except (OSError, ValueError, RuntimeError) as error:
                    st.error(str(error))
        if st.session_state.get("encrypted_backup"):
            downloaded = st.download_button("Download encrypted backup", data=st.session_state["encrypted_backup"], file_name=st.session_state["encrypted_backup_name"], mime="application/octet-stream", use_container_width=True)
            if downloaded:
                st.session_state.pop("encrypted_backup", None)
                st.session_state.pop("encrypted_backup_name", None)
    with verify_tab:
        st.markdown("#### Verify without restoring")
        st.caption("Verification decrypts and checks the selected backup in a temporary local workspace. It does not alter the active database or employee photos.")
        with st.form("verify_backup_form"):
            upload = st.file_uploader("Encrypted backup to verify", type=["batambak"])
            passphrase = st.text_input("Backup passphrase for verification", type="password")
            verify = st.form_submit_button("Verify encrypted backup", type="primary")
        if verify:
            if not upload:
                st.error("Select an encrypted backup file first.")
            else:
                try:
                    with st.spinner("Decrypting and validating backup contents..."):
                        result = verify_encrypted_backup(upload.getvalue(), passphrase)
                    report = build_verification_report(result)
                    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
                    st.session_state["backup_verification_report"] = report
                    st.session_state["backup_verification_name"] = f"batam-backup-verification-{timestamp}.html"
                    record_event(
                        session,
                        "BACKUP_VERIFIED",
                        actor=actor,
                        target_type="Encrypted Backup",
                        details={"fingerprint": result["fingerprint"], "photo_files": result["photo_files"]},
                    )
                    session.commit()
                    st.success(f"Backup verification passed. {result['employees']:,} employee record(s) and {result['photo_files']:,} photo file(s) were verified.")
                except (OSError, ValueError, RuntimeError) as error:
                    record_event(
                        session,
                        "BACKUP_VERIFICATION_FAILED",
                        actor=actor,
                        target_type="Encrypted Backup",
                        details={"reason": str(error)[:500]},
                    )
                    session.commit()
                    st.error(str(error))
        if st.session_state.get("backup_verification_report"):
            downloaded = st.download_button(
                "Download verification report",
                data=st.session_state["backup_verification_report"],
                file_name=st.session_state["backup_verification_name"],
                mime="text/html",
                use_container_width=True,
            )
            if downloaded:
                st.session_state.pop("backup_verification_report", None)
                st.session_state.pop("backup_verification_name", None)
    with history_tab:
        render_verification_history(session)
    with restore_tab:
        st.warning("Restoring replaces the current local database and employee photo folder. You will be signed out when it completes.")
        with st.form("restore_backup_form"):
            upload = st.file_uploader("Encrypted backup file", type=["batambak"])
            passphrase = st.text_input("Backup passphrase for restore", type="password")
            confirmation = st.text_input("Type RESTORE to confirm", type="password")
            restore = st.form_submit_button("Restore encrypted backup", type="primary")
        if restore:
            if not upload:
                st.error("Select an encrypted backup file first.")
            elif confirmation != "RESTORE":
                st.error("Type RESTORE exactly to confirm this replacement.")
            else:
                try:
                    with st.spinner("Decrypting, validating, and restoring local data..."):
                        session.close()
                        restore_encrypted_backup(upload.getvalue(), passphrase, actor.email)
                    st.session_state.clear()
                    st.rerun()
                except (OSError, ValueError, RuntimeError) as error:
                    st.error(str(error))

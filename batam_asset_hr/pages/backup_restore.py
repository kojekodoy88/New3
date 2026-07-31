"""Administrator-only local encrypted backup and restore workspace."""

from datetime import datetime

import streamlit as st

from services.audit_service import record_event
from services.backup_service import create_encrypted_backup, restore_encrypted_backup


def render(session, actor) -> None:
    st.markdown('<div class="page-kicker">OFFLINE DATA PROTECTION</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Backup & restore</h1>', unsafe_allow_html=True)
    st.markdown('<p class="page-subtitle">Every backup contains the local SQLite database and employee photos in one passphrase-encrypted file. The passphrase is never stored.</p>', unsafe_allow_html=True)
    backup_tab, restore_tab = st.tabs(["Create encrypted backup", "Restore encrypted backup"])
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

"""Administrator-only local account provisioning."""

import pandas as pd
import streamlit as st
from sqlalchemy import select

from config.settings import ROLES
from models.models import User
from services.auth_service import create_user


def render(session, actor) -> None:
    st.markdown('<div class="page-kicker">LOCAL ACCESS GOVERNANCE</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">User management</h1>', unsafe_allow_html=True)
    st.markdown('<p class="page-subtitle">Grant read-only reporting access only to people you trust.</p>', unsafe_allow_html=True)
    with st.expander("Create local user", expanded=True):
        with st.form("create_user_form", clear_on_submit=True):
            full_name = st.text_input("Full name")
            email = st.text_input("Email address")
            password = st.text_input("Temporary password", type="password")
            role = st.selectbox(
                "Access role",
                ROLES,
                format_func=lambda value: {
                    "ADMIN": "Administrator",
                    "HR_EDITOR": "HR Editor",
                    "TRUSTED_USER": "Trusted User",
                }[value],
            )
            submitted = st.form_submit_button("Create user", type="primary")
        if submitted:
            try:
                create_user(session, full_name, email, password, role, actor)
                st.success("Local user account created.")
            except ValueError as error:
                st.error(str(error))
    users = list(session.scalars(select(User).order_by(User.full_name)))
    display = pd.DataFrame([{"Name": user.full_name, "Email": user.email, "Role": {"ADMIN": "Administrator", "HR_EDITOR": "HR Editor", "TRUSTED_USER": "Trusted User"}[user.role], "Status": "Active" if user.is_active else "Disabled", "Created": user.created_at.date()} for user in users])
    st.subheader("Local accounts")
    st.dataframe(display, use_container_width=True, hide_index=True)

"""BATAM ASSET HR Intelligence System — entirely local Streamlit entry point."""

import streamlit as st

from config.settings import COMPANIES
from config.styles import apply_theme
from database.connection import get_session
from database.seed import initialize_database
from pages import audit_log, backup_restore, dashboard, department_company_compare, employee_360, employee_archive, employee_management, export_center, landing_appearance, photo_management, reports, succession, talent_mapping, upload_page, user_management
from services.auth_service import authenticate, can_edit_hr_data, is_admin
from services.landing_media_service import hero_file, theme_mode


st.set_page_config(page_title="BATAM ASSET HR", page_icon="◈", layout="wide", initial_sidebar_state="expanded")
initialize_database()
_theme_session = get_session()
try:
    apply_theme(theme_mode(_theme_session))
finally:
    _theme_session.close()


def login_screen() -> None:
    session = get_session()
    try:
        landing_hero = hero_file(session)
    finally:
        session.close()
    if landing_hero:
        image_column, login_column = st.columns((1.2, 1), gap="large")
        with image_column:
            st.image(str(landing_hero), caption="BATAM ASSET PEOPLE INTELLIGENCE PLATFORM · MEB · ELB · DEB", use_container_width=True)
        with login_column:
            email, password, submitted = _login_form()
    else:
        email, password, submitted = _login_form()
    if submitted:
        session = get_session()
        try:
            user, error = authenticate(session, email, password)
            if error:
                st.error(error)
            else:
                st.session_state["authenticated_user_id"] = user.id
                st.rerun()
        finally:
            session.close()


def _login_form() -> tuple[str, str, bool]:
    st.markdown('<div class="login-shell"><span class="security-badge">LOCAL · OFFLINE · PROTECTED</span><h1 class="login-title">BATAM ASSET<br>PEOPLE INTELLIGENCE<br>PLATFORM</h1><p class="login-note">MEB · ELB · DEB | Secure Workforce, Talent & Succession Intelligence</p></div>', unsafe_allow_html=True)
    with st.form("login_form"):
        email = st.text_input("Email address", placeholder="name@batam.local")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
    return email, password, submitted


def application() -> None:
    session = get_session()
    try:
        from models.models import User

        user = session.get(User, st.session_state["authenticated_user_id"])
        if not user or not user.is_active:
            st.session_state.clear()
            st.rerun()
        with st.sidebar:
            st.markdown('<div class="brand-lockup"><h1>BATAM ASSET<br>PEOPLE INTELLIGENCE<br>PLATFORM</h1><p>MEB · ELB · DEB</p></div>', unsafe_allow_html=True)
            st.caption(f"Signed in as {user.full_name}")
            scope_label = st.selectbox("Data scope", ("BATAM Group",) + COMPANIES)
            page_options = ["Executive Dashboard", "Employee 360", "Talent Mapping", "Department & Company Compare", "Succession & Retirement", "Leadership Reports", "Report Export Center"]
            if can_edit_hr_data(user):
                page_options += ["Employee Data", "Mass Data Import"]
            if is_admin(user):
                page_options += ["Employee Archive", "Employee Photos", "Landing Appearance", "User Management", "Audit Activity", "Backup & Restore"]
            selected_page = st.radio("Workspace", page_options, label_visibility="collapsed")
            if st.button("Sign out", use_container_width=True):
                st.session_state.clear()
                st.rerun()
        company = None if scope_label == "BATAM Group" else scope_label
        if selected_page == "Executive Dashboard":
            dashboard.render(session, company, user)
        elif selected_page == "Employee 360":
            employee_360.render(session, company)
        elif selected_page == "Talent Mapping":
            talent_mapping.render(session, company)
        elif selected_page == "Department & Company Compare":
            department_company_compare.render(session)
        elif selected_page == "Succession & Retirement":
            succession.render(session, company)
        elif selected_page == "Leadership Reports":
            reports.render(session, company, user)
        elif selected_page == "Report Export Center":
            export_center.render(session, company, user)
        elif selected_page == "Employee Data":
            if can_edit_hr_data(user):
                employee_management.render(session, user)
            else:
                st.error("You do not have permission to access this workspace.")
        elif selected_page == "Employee Archive":
            if is_admin(user):
                employee_archive.render(session, user)
            else:
                st.error("You do not have permission to access this workspace.")
        elif selected_page == "Mass Data Import":
            if can_edit_hr_data(user):
                upload_page.render(session, user)
            else:
                st.error("You do not have permission to access this workspace.")
        elif selected_page == "Employee Photos":
            if is_admin(user):
                photo_management.render(session, user)
            else:
                st.error("You do not have permission to access this workspace.")
        elif selected_page == "Landing Appearance":
            if is_admin(user):
                landing_appearance.render(session, user)
            else:
                st.error("You do not have permission to access this workspace.")
        elif selected_page == "User Management":
            if is_admin(user):
                user_management.render(session, user)
            else:
                st.error("You do not have permission to access this workspace.")
        elif selected_page == "Audit Activity":
            if is_admin(user):
                audit_log.render(session)
            else:
                st.error("You do not have permission to access this workspace.")
        elif selected_page == "Backup & Restore":
            if is_admin(user):
                backup_restore.render(session, user)
            else:
                st.error("You do not have permission to access this workspace.")
    finally:
        session.close()


if "authenticated_user_id" not in st.session_state:
    login_screen()
else:
    application()

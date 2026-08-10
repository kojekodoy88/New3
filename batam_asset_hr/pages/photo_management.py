"""Administrator workspace for local employee photo files."""

import streamlit as st
from sqlalchemy import select

from models.models import Employee
from services.photo_service import photo_file, remove_photo, save_photo


def render(session, actor) -> None:
    st.markdown('<div class="page-kicker">LOCAL MEDIA MANAGEMENT</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Employee photos</h1>', unsafe_allow_html=True)
    st.markdown('<p class="page-subtitle">Upload photos directly to the protected local application folder. Photos are never sent outside this machine.</p>', unsafe_allow_html=True)
    employees = list(session.scalars(select(Employee).where(Employee.is_archived.is_(False)).order_by(Employee.company, Employee.full_name)))
    if not employees:
        st.info("Import basic employee data before managing photos.")
        return
    employee = st.selectbox("Select employee", employees, format_func=lambda person: f"{person.full_name} · {person.employee_code} · {person.company}")
    existing_photo = photo_file(employee)
    preview, controls = st.columns((.7, 1.3), gap="large")
    with preview:
        if existing_photo:
            st.image(str(existing_photo), caption=f"Current photo · {employee.full_name}", use_container_width=True)
        else:
            st.info("No local photo has been added.")
    with controls:
        upload = st.file_uploader("Choose photo", type=["png", "jpg", "jpeg", "webp"], help="PNG, JPEG, or WEBP only. Maximum 5 MB.")
        if upload and st.button("Save local photo", type="primary", use_container_width=True, key="save-local-photo"):
            try:
                save_photo(session, employee, upload.getvalue(), actor)
                st.success("The local employee photo was saved.")
                st.rerun()
            except ValueError as error:
                st.error(str(error))
        if existing_photo and st.button("Remove photo", use_container_width=True, key="remove-local-photo"):
            remove_photo(session, employee, actor)
            st.success("The local employee photo was removed.")
            st.rerun()

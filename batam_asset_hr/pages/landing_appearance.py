"""Administrator-only local landing image management."""

import streamlit as st

from services.landing_media_service import hero_file, remove_hero, save_hero, save_theme_mode, theme_mode


def render(session, actor) -> None:
    st.markdown('<div class="page-kicker">LOCAL BRAND PRESENTATION</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Landing appearance</h1>', unsafe_allow_html=True)
    st.markdown('<p class="page-subtitle">Manage the main image on the application sign-in screen. Images remain on this local machine and can only be changed by an Administrator.</p>', unsafe_allow_html=True)
    mode = st.selectbox("Global appearance mode", ("LIGHT", "DARK"), index=0 if theme_mode(session) == "LIGHT" else 1, format_func=lambda value: "White Mode" if value == "LIGHT" else "Dark Mode")
    if st.button("Save appearance mode", type="primary", key="save-global-theme"):
        save_theme_mode(session, mode, actor)
        st.rerun()
    current_hero = hero_file(session)
    preview, controls = st.columns((1, 1), gap="large")
    with preview:
        if current_hero:
            st.image(str(current_hero), caption="Active landing image", use_container_width=True)
        else:
            st.info("No landing image has been added. The application can still be used without one.")
    with controls:
        upload = st.file_uploader("Choose a landing image", type=["png", "jpg", "jpeg", "webp"], help="PNG, JPEG, or WEBP. Maximum 10 MB.")
        if upload and st.button("Save landing image", type="primary", use_container_width=True, key="save-landing-hero"):
            try:
                save_hero(session, upload.getvalue(), actor)
                st.success("The local landing image was saved.")
                st.rerun()
            except ValueError as error:
                st.error(str(error))
        if current_hero and st.button("Remove landing image", use_container_width=True, key="remove-landing-hero"):
            remove_hero(session, actor)
            st.success("The landing image was removed.")
            st.rerun()

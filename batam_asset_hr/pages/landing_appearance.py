"""Administrator-only local landing image management."""

import streamlit as st

from services.landing_media_service import hero_file, remove_hero, save_hero, save_theme_mode, theme_mode


def render(session, actor) -> None:
    st.markdown('<div class="page-kicker">LOCAL BRAND PRESENTATION</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="page-title">Landing appearance</h1>', unsafe_allow_html=True)
    st.markdown('<p class="page-subtitle">Kelola foto utama pada layar masuk aplikasi. Gambar tetap tersimpan secara lokal dan hanya Administrator yang dapat mengubahnya.</p>', unsafe_allow_html=True)
    mode = st.selectbox("Mode tampilan global", ("LIGHT", "DARK"), index=0 if theme_mode(session) == "LIGHT" else 1, format_func=lambda value: "White Mode" if value == "LIGHT" else "Dark Mode")
    if st.button("Simpan mode tampilan", type="primary", key="save-global-theme"):
        save_theme_mode(session, mode, actor)
        st.success("Mode tampilan global telah disimpan. Muat ulang aplikasi untuk menerapkannya pada seluruh halaman.")
    current_hero = hero_file(session)
    preview, controls = st.columns((1, 1), gap="large")
    with preview:
        if current_hero:
            st.image(str(current_hero), caption="Foto landing aktif", use_container_width=True)
        else:
            st.info("Belum ada foto landing. Aplikasi tetap dapat digunakan tanpa foto.")
    with controls:
        upload = st.file_uploader("Pilih foto landing", type=["png", "jpg", "jpeg", "webp"], help="PNG, JPEG, atau WEBP. Maksimum 10 MB.")
        if upload and st.button("Simpan foto landing", type="primary", use_container_width=True, key="save-landing-hero"):
            try:
                save_hero(session, upload.getvalue(), actor)
                st.success("Foto landing lokal telah disimpan.")
                st.rerun()
            except ValueError as error:
                st.error(str(error))
        if current_hero and st.button("Hapus foto landing", use_container_width=True, key="remove-landing-hero"):
            remove_hero(session, actor)
            st.success("Foto landing telah dihapus.")
            st.rerun()

"""Shared visual treatment for the local Streamlit interface."""

import streamlit as st


def apply_theme(mode: str = "LIGHT") -> None:
    dark = mode == "DARK"
    background = "#101A2B" if dark else "#F4F8FD"
    surface = "#17253A" if dark else "#FFFFFF"
    ink = "#EAF2FF" if dark else "#14213D"
    muted = "#B8C7DB" if dark else "#5C6B82"
    css = """
        <style>
        :root { --blue: #006FE6; --navy: #003F80; --orange: #F78B1F; --ink: #14213D; --mist: #F3F7FC; }
        html, body, [class*="css"] { font-family: 'Trebuchet MS', 'Segoe UI', sans-serif; color: THEME_INK; }
        .stApp { background: linear-gradient(135deg, THEME_BACKGROUND 0%, THEME_SURFACE 48%, #FFF8F0 100%); }
        [data-testid="stSidebar"] { background: #006FE6; }
        [data-testid="stSidebar"] * { color: #FFFFFF !important; }
        .brand-lockup { padding: 0.8rem 0 1.6rem; border-bottom: 1px solid rgba(255,255,255,.28); margin-bottom: 1rem; }
        .brand-lockup h1 { font-family: 'Arial Narrow', 'Trebuchet MS', sans-serif; font-size: 1.1rem; line-height: 1.1; margin: 0; color: #fff; }
        .brand-lockup p { margin: .5rem 0 0; font-size: .72rem; letter-spacing: .08em; font-weight: 700; color: #CFE7FF; }
        .page-kicker { color: var(--orange); font-size: .77rem; font-weight: 800; letter-spacing: .11em; margin-bottom: .25rem; }
        .page-title { font-family: 'Arial Narrow', 'Trebuchet MS', sans-serif; color: var(--navy); font-size: 2rem; font-weight: 700; margin: 0 0 .25rem; }
        .page-subtitle { color: THEME_MUTED; margin: 0 0 1.75rem; }
        .metric-card { background: THEME_SURFACE; border: 1px solid #DCE8F4; border-radius: 8px; padding: 1.2rem; min-height: 120px; box-shadow: 0 10px 24px rgba(12, 73, 137, .06); border-top: 4px solid var(--blue); }
        .metric-card.orange { border-top-color: var(--orange); }
        .metric-label { color: #64748B; font-size: .76rem; font-weight: 800; letter-spacing: .06em; text-transform: uppercase; }
        .metric-value { color: var(--navy); font-family: 'Arial Narrow', 'Trebuchet MS', sans-serif; font-size: 2.15rem; font-weight: 700; margin: .35rem 0; }
        .metric-note { color: #718096; font-size: .78rem; }
        .stButton > button { background: #F78B1F; color: #FFFFFF; border: 1px solid #F78B1F; border-radius: 6px; font-weight: 800; padding: .55rem 1rem; transition: transform .16s ease, background .16s ease; }
        .stButton > button:hover { background: #D76E08; border-color: #D76E08; transform: translateY(-1px); }
        .stDownloadButton > button { background: #006FE6; color: #FFFFFF; border: none; border-radius: 6px; font-weight: 800; }
        .stTextInput input, .stSelectbox div[data-baseweb="select"] > div { border-radius: 6px; border-color: #C7D9EA; }
        .stDataFrame { border: 1px solid #DCE8F4; border-radius: 8px; overflow: hidden; }
        [data-testid="stImage"] img { border: 1px solid #DCE8F4; border-radius: 8px; }
        .login-shell { max-width: 440px; margin: 9vh auto 0; background: THEME_SURFACE; border: 1px solid #DCE8F4; border-radius: 8px; padding: 2.5rem; box-shadow: 0 20px 50px rgba(0, 74, 150, .14); }
        .login-title { font-family: 'Arial Narrow', 'Trebuchet MS', sans-serif; color: var(--navy); font-size: 1.8rem; line-height: 1.05; margin: 0; }
        .login-note { color: #64748B; font-size: .9rem; margin: .6rem 0 1.8rem; }
        .security-badge { display: inline-block; background: #E6F2FF; color: #0061C8; padding: .32rem .55rem; border-radius: 4px; font-size: .7rem; font-weight: 800; letter-spacing: .06em; }
        </style>
        """
    css = css.replace("THEME_INK", ink)
    css = css.replace("THEME_BACKGROUND", background)
    css = css.replace("THEME_SURFACE", surface)
    css = css.replace("THEME_MUTED", muted)
    st.markdown(css, unsafe_allow_html=True)

# ui/theme.py
"""
역할: assets/style.css를 읽어 현재 페이지에 주입한다.
누가 부르나: app.py (모든 페이지 공통으로 한 번)
DB가 바뀌면 고칠 곳: 없음
"""
from pathlib import Path

import streamlit as st

CSS_PATH: Path = Path(__file__).resolve().parent.parent / "assets" / "style.css"


def apply_theme() -> None:
    """디자인 토큰 CSS를 페이지에 주입한다.

    Args:
        없음

    Returns:
        None
    """
    css = CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

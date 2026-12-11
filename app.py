# app.py
"""
역할: 메인 페이지. 5개의 페이지를 등록하고 왼쪽 탭을 통해 연결한다. 
누가 부르나: `streamlit run app.py`
DB가 바뀌면 고칠 곳: 없음
"""
from typing import TYPE_CHECKING

import streamlit as st

from config.navigation import NAV_ITEMS, NavItem
from settings import APP_TITLE
from ui.nav_rail import render_nav_rail
from ui.theme import apply_theme

if TYPE_CHECKING:
    from streamlit.navigation.page import StreamlitPage


def build_pages() -> list[tuple["StreamlitPage", NavItem]]:
    """config/navigation.py의 목록으로 st.Page 객체를 만든다.

    Args:
        없음

    Returns:
        (st.Page 객체, 탭 정보) 쌍의 목록. 첫 항목이 기본 페이지다.
    """
    entries: list[tuple["StreamlitPage", NavItem]] = []
    for index, item in enumerate(NAV_ITEMS):
        page = st.Page(
            item["file"],
            title=item["label"],
            icon=item["icon"],
            url_path=item["key"],
            default=(index == 0),
        )
        entries.append((page, item))
    return entries


def main() -> None:
    """페이지 설정 → 테마 → 내비게이션 → 왼쪽 탭 → 현재 페이지 순서로 실행한다.

    Args:
        없음

    Returns:
        None
    """
    st.set_page_config(page_title=APP_TITLE, layout="wide", initial_sidebar_state="expanded")
    apply_theme()
    entries = build_pages()
    # NOTE: position="hidden" → 기본 메뉴 대신 우리가 만든 아이콘 탭만 보인다.
    current = st.navigation([page for page, _ in entries], position="hidden")
    render_nav_rail(entries, current)
    current.run()


main()

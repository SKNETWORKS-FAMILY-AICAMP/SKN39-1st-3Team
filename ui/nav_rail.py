# ui/nav_rail.py
"""
역할: 왼쪽 아이콘 탭(레일)을 사이드바에 그리고, 현재 페이지 탭을 강조한다.
      레일은 접었다 펼 수 있다. 접기(«)·펼치기(» 메뉴) 버튼은 Streamlit 기본 사이드바 버튼이고,
      모양은 assets/style.css의 "1-1", "1-2" 구역에서 입힌다. (그래서 이 파일에는 버튼 코드가 없다)
누가 부르나: app.py
DB가 바뀌면 고칠 곳: 없음
"""
from typing import TYPE_CHECKING

import streamlit as st

from config.navigation import NavItem

if TYPE_CHECKING:
    from streamlit.navigation.page import StreamlitPage


def render_nav_rail(
    entries: list[tuple["StreamlitPage", NavItem]],
    current: "StreamlitPage",
) -> None:
    """왼쪽 탭을 그린다. 누르면 같은 세션을 유지한 채 해당 페이지로 이동한다.

    Args:
        entries: (st.Page 객체, 탭 정보) 쌍의 목록. 탭 순서대로.
        current: st.navigation()이 돌려준 현재 페이지.

    Returns:
        None
    """
    # ── 1. 왼쪽 탭 ──
    # NOTE: 탭 이름·아이콘·순서는 config/navigation.py의 NAV_ITEMS에서만 바꾼다.
    with st.sidebar, st.container(key="nav-rail"):
        for page, item in entries:
            is_active = page.url_path == current.url_path
            # DESIGN: 키가 CSS 클래스(.st-key-…)가 되어 강조 색을 입힌다.
            box_key = "nav-active" if is_active else f"nav-{item['key']}"
            with st.container(key=box_key):
                st.page_link(page, label=item["label"], icon=item["icon"], width="stretch")

# views/home.py
"""
역할: 메인 페이지(탭1). 히어로(로고 · 한 줄 소개 · 배경 사진)와 주요 기능 카드 3개를 보여준다.
      카드를 누르면 랭킹(tab2) · 차 정보(tab3) · 차량 비교(tab5) 탭으로 이동한다.
누가 부르나: app.py의 st.navigation (기본 페이지)
DB가 바뀌면 고칠 곳: 없음 (DB 데이터를 쓰지 않는다)
"""
import streamlit as st

from config.navigation import HOME_FEATURES
from settings import (
    HOME_FEATURE_TITLE,
    HOME_IMAGE_ALT,
    HOME_IMAGE_URL,
    HOME_LOGO_ALT,
    HOME_LOGO_URL,
    HOME_TAGLINE,
)
from ui.hero import render_hero
from ui.home_features import render_features


def render() -> None:
    """메인 페이지를 그린다. (영역 1 왼쪽 탭은 app.py가 공통으로 그린다)

    Args:
        없음

    Returns:
        None
    """
    # NOTE: 넓은 화면에서 히어로가 지나치게 커지지 않도록 폭을 묶는 상자. (style.css의 .st-key-home-page)
    with st.container(key="home-page"):
        # ── 2. 히어로 (2-1 로고 · 2-2 한 줄 소개 · 2-3 배경 사진) ──
        render_hero(HOME_LOGO_URL, HOME_LOGO_ALT, HOME_TAGLINE, HOME_IMAGE_URL, HOME_IMAGE_ALT)
        # ── 3~4. 주요 기능 제목 · 기능 카드 ──
        render_features(HOME_FEATURE_TITLE, HOME_FEATURES)


render()

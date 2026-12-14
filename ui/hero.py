# ui/hero.py
"""
역할: 메인 페이지 히어로(배경 사진 위에 로고 · 한 줄 소개)를 그린다.
누가 부르나: views/home.py
DB가 바뀌면 고칠 곳: 없음 (DB 데이터를 쓰지 않는다)
"""
from html import escape

import streamlit as st


def _tagline_html(tagline: str) -> str:
    """한 줄 소개를 줄바꿈(\\n) 위치대로 나눠 제목 태그로 만든다.

    Args:
        tagline: 소개 문구. \\n이 있으면 그 자리에서 줄을 바꾼다.

    Returns:
        h1 태그 HTML 문자열.
    """
    lines = "<br>".join(escape(line) for line in tagline.split("\n"))
    return f'<h1 class="hero__tagline">{lines}</h1>'


def render_hero(logo_url: str, logo_alt: str, tagline: str, image_url: str, image_alt: str) -> None:
    """메인 히어로 영역을 그린다.

    Args:
        logo_url: 로고 이미지 경로 (static/ 기준).
        logo_alt: 로고 대체 텍스트.
        tagline: 로고 아래 한 줄 소개.
        image_url: 히어로 배경 사진 경로 (남색 바탕 + 오른쪽 자동차 사진).
        image_alt: 배경 사진 설명 (화면 낭독기용).

    Returns:
        None
    """
    # NOTE: 배경 사진 경로는 설정값이라 style 속성으로 넘기고, 크기·위치는 style.css의 .hero가 정한다.
    bg_style = f"background-image: url('{escape(image_url, quote=True)}')"
    # NOTE: st.markdown은 들여쓴 HTML을 코드 블록으로 보므로 한 줄씩 이어 붙인다.
    parts = [
        f'<section class="hero" style="{bg_style}">',
        f'<span class="hero__sr-only">{escape(image_alt)}</span>',
        '<div class="hero__body">',
        # ── 2-1. 로고 ──
        f'<img class="hero__logo" src="{escape(logo_url, quote=True)}" alt="{escape(logo_alt, quote=True)}">',
        # ── 2-2. 한 줄 소개 ──
        _tagline_html(tagline),
        "</div>",
        "</section>",
    ]
    st.markdown("".join(parts), unsafe_allow_html=True)

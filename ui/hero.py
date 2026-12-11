# ui/hero.py
"""
역할: 메인 페이지 히어로(제목·부제목·자동차 이미지)를 그린다.
누가 부르나: views/home.py
DB가 바뀌면 고칠 곳: 없음 (DB 데이터를 쓰지 않는다)
"""
from html import escape

import streamlit as st


def _image_html(url: str, alt: str) -> str:
    """이미지 태그를 만든다. URL이 비어 있으면 자리 표시 상자를 만든다.

    Args:
        url: 이미지 주소.
        alt: 대체 텍스트.

    Returns:
        이미지 영역 HTML 문자열.
    """
    if not url.strip():
        return '<div class="hero__image hero__image--empty">settings.HOME_IMAGE_URL에 이미지 주소를 넣어 주세요</div>'
    return f'<img class="hero__image" src="{escape(url, quote=True)}" alt="{escape(alt, quote=True)}">'


def render_hero(title: str, subtitle: str, image_url: str, image_alt: str) -> None:
    """메인 히어로 영역을 그린다.

    Args:
        title: 큰 제목.
        subtitle: 제목 아래 부제목.
        image_url: 자동차 이미지 URL.
        image_alt: 이미지 대체 텍스트.

    Returns:
        None
    """
    # NOTE: st.markdown은 들여쓴 HTML을 코드 블록으로 보므로 한 줄씩 이어 붙인다.
    parts = [
        '<section class="hero">',
        # ── 2. 제목 ──
        f'<h1 class="hero__title">{escape(title)}</h1>',
        # ── 3. 부제목 ──
        f'<p class="hero__subtitle">{escape(subtitle)}</p>',
        # ── 4. 자동차 이미지 ──
        _image_html(image_url, image_alt),
        "</section>",
    ]
    st.markdown("".join(parts), unsafe_allow_html=True)

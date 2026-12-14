# ui/home_features.py
"""
역할: 메인 페이지 '주요 기능' 제목과 기능 카드 3개를 그린다. 카드를 누르면 해당 탭으로 이동한다.
누가 부르나: views/home.py
DB가 바뀌면 고칠 곳: 없음 (DB 데이터를 쓰지 않는다)
"""
from html import escape

import streamlit as st

from config.navigation import NAV_ITEMS, HomeFeature

# DESIGN: 아이콘 색은 currentColor → style.css에서 포인트색 토큰으로 칠한다.
_SVG_OPEN: str = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
)
FEATURE_ICONS: dict[str, str] = {
    "chart": f'{_SVG_OPEN}<path d="M6 20v-7M12 20V5M18 20v-10"/></svg>',
    "search": f'{_SVG_OPEN}<circle cx="10.5" cy="10.5" r="6"/><path d="M20 20l-5-5"/></svg>',
    "compare": f'{_SVG_OPEN}<path d="M3 9h11M10 5l4 4-4 4M21 15H10M14 11l-4 4 4 4"/></svg>',
}
ARROW_SVG: str = f'{_SVG_OPEN}<path d="M7 17L17 7M9 7h8v8"/></svg>'


def _page_file(page_key: str) -> str | None:
    """탭 키로 페이지 파일 경로를 찾는다.

    Args:
        page_key: NAV_ITEMS의 key (예: "tab2").

    Returns:
        페이지 파일 경로 (예: "views/tab2.py"). 없으면 None.
    """
    for item in NAV_ITEMS:
        if item["key"] == page_key:
            return item["file"]
    return None


# ── 3. 주요 기능 제목 ──
def _title_html(title: str) -> str:
    """섹션 제목 HTML을 만든다.

    Args:
        title: 제목 문구.

    Returns:
        제목 HTML 문자열.
    """
    return f'<div class="feature-section"><h2 class="feature-title">{escape(title)}</h2></div>'


# ── 4. 기능 카드 ──
def _card_html(feature: HomeFeature) -> str:
    """기능 카드 한 장(아이콘 · 이동 화살표 · 제목 · 설명) HTML을 만든다.

    Args:
        feature: 카드 정보.

    Returns:
        카드 HTML 문자열(한 줄).
    """
    icon = FEATURE_ICONS.get(feature["icon"], "")
    parts = [
        '<div class="feature-card">',
        '<div class="feature-card__top">',
        f'<span class="feature-card__icon">{icon}</span>',
        f'<span class="feature-card__go">{ARROW_SVG}</span>',
        "</div>",
        f'<p class="feature-card__title">{escape(feature["title"])}</p>',
        f'<p class="feature-card__desc">{escape(feature["desc"])}</p>',
        "</div>",
    ]
    return "".join(parts)


def _render_card(feature: HomeFeature) -> None:
    """카드를 그리고, 카드 전체를 덮는 투명 버튼을 얹는다. 누르면 해당 탭으로 이동한다.

    Args:
        feature: 카드 정보.

    Returns:
        None
    """
    key = feature["page_key"]
    # NOTE: "clickable-"·"hit-" 키는 2페이지와 같은 style.css 규칙(카드 전체 클릭)을 그대로 쓴다.
    with st.container(key=f"clickable-feature-{key}"):
        st.markdown(_card_html(feature), unsafe_allow_html=True)
        page = _page_file(key)
        if page is None:
            return
        # NOTE: st.switch_page는 콜백 안에서 쓰지 않고, 버튼 반환값으로 처리한다. (2페이지와 같은 방식)
        if st.button(f"{feature['title']} 화면으로 이동", key=f"hit-feature-{key}", width="stretch"):
            st.switch_page(page)


def render_features(title: str, features: list[HomeFeature]) -> None:
    """주요 기능 제목과 카드들을 한 줄에 나란히 그린다.

    Args:
        title: 섹션 제목.
        features: 카드 정보 목록 (config/navigation.py의 HOME_FEATURES).

    Returns:
        None
    """
    st.markdown(_title_html(title), unsafe_allow_html=True)
    columns = st.columns(len(features), gap="small")
    for column, feature in zip(columns, features):
        with column:
            _render_card(feature)

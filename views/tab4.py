# views/tab4.py
"""
역할: 4페이지(탭4) 브랜드 FAQ. 위쪽 검색창, 왼쪽 브랜드 목록(판매 순위 순),
      오른쪽 카테고리 칩과 FAQ 목록을 보여준다. 검색에서 고른 FAQ는 목록 맨 위에 펼쳐 보여준다.
누가 부르나: app.py의 st.navigation
DB가 바뀌면 고칠 곳: 없음 (data/repository.py의 get_…() 함수만 부른다)
"""
import zlib
from typing import Any

import streamlit as st

from data.repository import get_faq, get_faq_brands, get_faq_categories, get_faqs
from ui.faq_board import (
    BRAND_KEY,
    PAGE_KEY,
    PINNED_KEY,
    SYNC_KEY,
    apply_pinned,
    get_selected_category,
    init_faq_state,
    render_brand_list,
    render_category_chips,
    render_faq_list,
    render_pager,
    render_pinned,
    render_scope,
)
from ui.faq_search import render_faq_search

# NOTE: 브랜드 목록 폭(px). 처음 카드 폭(약 238px)의 2/3. 브랜드명(르노코리아)이 한 줄로 들어가는 폭이다.
BRAND_LIST_WIDTH: int = 160
EMPTY_MESSAGE: str = "FAQ 데이터가 없습니다."


def _result_key(brand: str, category: str | None, pinned: int | None) -> str:
    """브랜드·카테고리·고른 FAQ·페이지 조합마다 다른 결과 영역 키를 만든다.

    Args:
        brand: 브랜드명.
        category: 카테고리명. None이면 전체.
        pinned: 고른 FAQ 코드. 없으면 None.

    Returns:
        "faq-result-숫자" 형식 키.
    """
    # NOTE: 키가 바뀌면 영역이 새로 그려져 style.css의 페이드가 다시 재생된다. (2페이지와 같음)
    token = zlib.crc32(f"{brand}|{category}|{pinned}|{st.session_state[PAGE_KEY]}".encode("utf-8"))
    return f"faq-result-{token}"


def _sync_from_search() -> dict[str, Any] | None:
    """검색으로 고른 FAQ를 읽고, 막 골랐으면 그 FAQ의 브랜드·카테고리로 화면을 맞춘다.

    Args:
        없음

    Returns:
        고른 FAQ(dict). 없거나 지금 브랜드의 FAQ가 아니면 None.
    """
    code = st.session_state[PINNED_KEY]
    faq = get_faq(int(code)) if code is not None else None
    if faq is not None and st.session_state[SYNC_KEY]:
        apply_pinned(faq, get_faq_categories(faq["brand_name"]))
    st.session_state[SYNC_KEY] = False
    if faq is None or faq["brand_name"] != st.session_state[BRAND_KEY]:
        return None
    return faq


def _render_faq_area(brand: str, pinned: dict[str, Any] | None) -> None:
    """오른쪽 영역(카테고리 칩 → 안내 → 고른 FAQ → 목록 → 페이지 번호)을 그린다.

    Args:
        brand: 지금 고른 브랜드명.
        pinned: 검색으로 고른 FAQ. 없으면 None.

    Returns:
        None
    """
    categories = get_faq_categories(brand)
    # NOTE: 카테고리가 하나뿐인 브랜드는 카테고리 이름(칩·안내·태그)을 어디에도 쓰지 않는다.
    show_category = len(categories) > 1
    # ── 4. 카테고리 칩 ──
    render_category_chips(categories)
    category = get_selected_category(categories)
    faqs = get_faqs(brand, category)
    pinned_code = pinned["faq_code"] if pinned else None
    # ── 7. 결과 영역 (브랜드·카테고리가 바뀌면 제자리에서 흐려졌다 나타남) ──
    with st.container(key=_result_key(brand, category, pinned_code)):
        # ── 5. 안내 문구 ──
        render_scope(brand, category, len(faqs), show_category)
        # ── 6-0. 검색으로 고른 FAQ ──
        render_pinned(pinned, show_category)
        # ── 6. FAQ 목록 / 6-1. 페이지 번호 ──
        render_faq_list(faqs, pinned_code, show_category)
        render_pager(len(faqs))


def render() -> None:
    """4페이지를 그린다. (영역 1 왼쪽 탭은 app.py가 공통으로 그린다)

    Args:
        없음

    Returns:
        None
    """
    # NOTE: style.css가 4페이지에만 윗여백 등을 맞추도록 표시용 빈 태그를 둔다.
    st.markdown('<span class="faq-page"></span>', unsafe_allow_html=True)
    brands = get_faq_brands()
    if not brands:
        st.info(EMPTY_MESSAGE)
        return
    init_faq_state([brand["brand_name"] for brand in brands])
    # NOTE: 검색 콜백은 FAQ 코드만 저장한다. 브랜드·카테고리는 여기서 맞춘 뒤 아래를 그린다.
    pinned = _sync_from_search()

    # ── 2. FAQ 검색창 + 결과 목록 ──
    render_faq_search(get_faqs())

    # NOTE: 브랜드 목록은 고정 폭, FAQ 영역은 남은 폭 전체. 목록이 줄어든 만큼 FAQ 영역이 왼쪽으로 온다.
    with st.container(key="faq-body", horizontal=True, wrap=False, gap="large"):
        # ── 3. 브랜드 목록 ──
        with st.container(key="faq-brand-col", width=BRAND_LIST_WIDTH):
            render_brand_list(brands)
        with st.container(key="faq-main-col"):
            _render_faq_area(st.session_state[BRAND_KEY], pinned)


render()

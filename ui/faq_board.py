# ui/faq_board.py
"""
역할: 4페이지 아래쪽을 그린다. 브랜드 목록(영역 3), 카테고리 칩(영역 4), 안내 문구(영역 5),
      검색으로 고른 FAQ(영역 6-0), FAQ 목록(영역 6), 페이지 번호(영역 6-1).
      선택값(브랜드·카테고리·보이는 개수·고른 FAQ)은 st.session_state에 둔다.
누가 부르나: views/tab4.py, ui/faq_search.py(고른 FAQ 저장)
DB가 바뀌면 고칠 곳: 없음 (repository의 get_faq…() 함수가 주는 표준 이름만 쓴다)
  표준 이름: faq_code, brand_name, category, sub_category, title, answer
"""
import re
from html import escape
from typing import Any

import pandas as pd
import streamlit as st

# NOTE: session_state 키. views/tab4.py도 이 이름으로 선택값을 읽는다.
BRAND_KEY: str = "faq_brand"
CATEGORY_KEY: str = "faq_category"  # None = 전체
PAGE_KEY: str = "faq_page"  # 지금 보는 목록 페이지(1부터)
PINNED_KEY: str = "faq_pinned"  # 검색으로 고른 FAQ 코드
SYNC_KEY: str = "faq_sync"  # True면 고른 FAQ의 브랜드·카테고리로 맞춰야 한다

PAGE_SIZE: int = 10  # NOTE: 한 페이지에 FAQ 10개
PAGES_PER_BLOCK: int = 10  # NOTE: 페이지 번호는 한 번에 10개까지 보인다 (1~10, 11~20 …)
ALL_LABEL: str = "전체"
MD_SPECIAL: re.Pattern[str] = re.compile(r"([\\`*_{}\[\]()#+\-.!|<>~$:])")


# ── 0. 선택값 ──
def init_faq_state(brands: list[str]) -> None:
    """선택값의 기본값을 정한다. 브랜드는 판매 1위, 카테고리는 전체.

    Args:
        brands: FAQ가 있는 브랜드명 목록(판매 순위 순).

    Returns:
        None
    """
    if st.session_state.get(BRAND_KEY) not in brands:
        st.session_state[BRAND_KEY] = brands[0]
        st.session_state[CATEGORY_KEY] = None
    st.session_state.setdefault(CATEGORY_KEY, None)
    st.session_state.setdefault(PAGE_KEY, 1)
    st.session_state.setdefault(PINNED_KEY, None)
    st.session_state.setdefault(SYNC_KEY, False)


def pin_faq(faq_code: int) -> None:
    """검색으로 고른 FAQ를 저장한다. 브랜드·카테고리는 views/tab4.py가 다음 실행에서 맞춘다.

    Args:
        faq_code: 고른 FAQ 코드.

    Returns:
        None
    """
    st.session_state[PINNED_KEY] = faq_code
    st.session_state[SYNC_KEY] = True


def apply_pinned(faq: dict[str, Any], categories: list[str]) -> None:
    """고른 FAQ의 브랜드·카테고리로 화면을 맞춘다.

    Args:
        faq: repository.get_faq()의 결과.
        categories: 그 브랜드의 카테고리 목록.

    Returns:
        None
    """
    st.session_state[BRAND_KEY] = faq["brand_name"]
    # NOTE: 카테고리가 하나뿐인 브랜드는 칩이 하나라 '전체'(None)와 같다.
    st.session_state[CATEGORY_KEY] = faq["category"] if len(categories) > 1 else None
    st.session_state[PAGE_KEY] = 1
    st.session_state[SYNC_KEY] = False


def get_selected_category(categories: list[str]) -> str | None:
    """지금 고른 카테고리를 돌려준다. 목록에 없으면 전체(None)로 돌린다.

    Args:
        categories: 지금 브랜드의 카테고리 목록.

    Returns:
        카테고리명. 전체면 None.
    """
    current = st.session_state.get(CATEGORY_KEY)
    if current not in categories:
        st.session_state[CATEGORY_KEY] = None
        return None
    return current


# ── 3. 브랜드 목록 ──
def _select_brand(brand: str) -> None:
    """브랜드를 고른다. 카테고리·페이지·고른 FAQ는 처음으로 돌린다.

    Args:
        brand: 브랜드명.

    Returns:
        None
    """
    st.session_state[BRAND_KEY] = brand
    st.session_state[CATEGORY_KEY] = None
    st.session_state[PAGE_KEY] = 1
    st.session_state[PINNED_KEY] = None


def _brand_html(rank: int, brand: dict[str, Any], is_selected: bool) -> str:
    """브랜드 한 칸의 HTML을 만든다. (순위 · 이름)

    Args:
        rank: 판매 순위(1부터).
        brand: {"brand_name", "faq_count"}. faq_count는 화면에 쓰지 않는다.
        is_selected: 고른 브랜드인지.

    Returns:
        HTML 문자열.
    """
    state = " faq-brand--on" if is_selected else ""
    return (
        f'<div class="faq-brand{state}"><span class="faq-brand__rank">{rank}위</span>'
        f'<span class="faq-brand__name">{escape(brand["brand_name"])}</span></div>'
    )


def render_brand_list(brands: list[dict[str, Any]]) -> None:
    """브랜드 목록을 판매 순위 순서로 위에서 아래로 그린다. 칸 전체를 누를 수 있다.

    Args:
        brands: repository.get_faq_brands()의 결과.

    Returns:
        None
    """
    with st.container(key="faq-brand-list"):
        for rank, brand in enumerate(brands, start=1):
            name = brand["brand_name"]
            # NOTE: 2페이지와 같은 방식. 투명 버튼(hit-)을 카드(clickable-) 위에 덮는다. (style.css 5·6)
            with st.container(key=f"clickable-faqbrand-{rank}"):
                st.markdown(_brand_html(rank, brand, name == st.session_state[BRAND_KEY]), unsafe_allow_html=True)
                st.button(
                    f"{name} FAQ 보기", key=f"hit-faqbrand-{rank}",
                    on_click=_select_brand, args=(name,), width="stretch",
                )


# ── 4. 카테고리 칩 ──
def _select_category(category: str | None) -> None:
    """카테고리를 고른다. 페이지는 1로 돌린다.

    Args:
        category: 카테고리명. None이면 전체.

    Returns:
        None
    """
    st.session_state[CATEGORY_KEY] = category
    st.session_state[PAGE_KEY] = 1


def render_category_chips(categories: list[str]) -> None:
    """카테고리 칩 줄을 그린다. FAQ 코드 순, 맨 앞에 '전체'. 카테고리가 하나뿐이면 그리지 않는다.

    Args:
        categories: 지금 브랜드의 카테고리 목록(FAQ 코드 순).

    Returns:
        None
    """
    # NOTE: 카테고리가 하나뿐인 브랜드(예: 르노코리아)는 고를 것이 없으므로 칩 줄을 숨긴다.
    if len(categories) <= 1:
        return
    chips: list[str | None] = [None, *categories]
    current = st.session_state[CATEGORY_KEY]
    with st.container(key="faq-cats", horizontal=True, gap="small"):
        for index, chip in enumerate(chips):
            st.button(
                ALL_LABEL if chip is None else chip, key=f"faq-cat-{index}",
                type="primary" if chip == current else "secondary",
                on_click=_select_category, args=(chip,),
            )


# ── 5. 안내 문구 ──
def render_scope(brand: str, category: str | None, count: int, show_category: bool) -> None:
    """지금 보고 있는 범위를 한 줄로 쓴다. 예: "기아 FAQ · 전체 · 157개 · FAQ 코드 순"

    Args:
        brand: 브랜드명.
        category: 카테고리명. None이면 전체.
        count: 걸러진 FAQ 개수.
        show_category: 카테고리 이름을 쓸지. 카테고리가 하나뿐인 브랜드는 False.

    Returns:
        None
    """
    parts = [f"{brand} FAQ", category or ALL_LABEL, f"{count:,}개", "FAQ 코드 순"]
    text = " · ".join(parts if show_category else [parts[0], *parts[2:]])
    st.markdown(f'<p class="faq-scope">{escape(text)}</p>', unsafe_allow_html=True)


# ── 6-0. 검색으로 고른 FAQ ──
def _answer_html(answer: str) -> str:
    """답변 글자를 HTML로 바꾼다. 태그는 글자로 보이고, 줄바꿈은 살린다.

    Args:
        answer: 답변 원문.

    Returns:
        HTML 문자열.
    """
    # NOTE: 빈 줄이 있으면 st.markdown이 HTML 덩어리를 끊으므로 줄바꿈을 <br>로 바꾼다.
    return escape(answer).replace("\r\n", "\n").replace("\n", "<br>")


def _category_path(faq: dict[str, Any], show_category: bool) -> str:
    """"대분류 > 소분류" 글자를 만든다. 비어 있는 쪽은 뺀다.

    Args:
        faq: FAQ 한 개.
        show_category: 대분류를 쓸지. 카테고리가 하나뿐인 브랜드는 False(소분류만).

    Returns:
        카테고리 글자. 쓸 것이 없으면 빈 글자.
    """
    major = faq["category"] if show_category else ""
    return " > ".join(part for part in (major, faq["sub_category"]) if part)


def _unpin() -> None:
    """고른 FAQ 카드를 닫는다.

    Args:
        없음

    Returns:
        None
    """
    st.session_state[PINNED_KEY] = None


def render_pinned(faq: dict[str, Any] | None, show_category: bool) -> None:
    """검색으로 고른 FAQ를 목록 맨 위에 펼친 카드로 보여준다.

    Args:
        faq: repository.get_faq()의 결과. None이면 아무것도 그리지 않는다.
        show_category: 대분류를 쓸지. 카테고리가 하나뿐인 브랜드는 False.

    Returns:
        None
    """
    if faq is None:
        return
    meta = " · ".join(escape(part) for part in (faq["brand_name"], _category_path(faq, show_category)) if part)
    with st.container(key="faq-pinned"):
        st.markdown(
            f'<p class="faq-pinned__meta"><b>검색으로 고른 FAQ</b> · {meta}</p>'
            f'<p class="faq-pinned__title"><span class="faq-pinned__q">Q</span>{escape(faq["title"])}</p>'
            f'<p class="faq-answer">{_answer_html(faq["answer"])}</p>',
            unsafe_allow_html=True,
        )
        st.button("고른 FAQ 닫기", key="faq-unpin", icon=":material/close:", type="tertiary", on_click=_unpin)


# ── 6. FAQ 목록 ──
def _md_escape(text: str) -> str:
    """마크다운 특수문자 앞에 \\를 붙여 글자 그대로 보이게 한다. (st.expander 제목용)

    Args:
        text: 원래 글자.

    Returns:
        이스케이프한 글자.
    """
    return MD_SPECIAL.sub(r"\\\1", text)


def render_faq_list(faqs: pd.DataFrame, pinned_code: int | None, show_category: bool) -> None:
    """지금 페이지의 FAQ 10개를 FAQ 코드 순서로 펼침 상자로 그린다.

    Args:
        faqs: repository.get_faqs(브랜드, 카테고리)의 결과.
        pinned_code: 검색으로 고른 FAQ 코드. 목록에서 같은 FAQ를 펼쳐 둔다.
        show_category: 소분류가 없을 때 대분류를 태그로 쓸지.

    Returns:
        None
    """
    if faqs.empty:
        st.markdown('<p class="faq-scope">이 카테고리에는 FAQ가 없습니다.</p>', unsafe_allow_html=True)
        return
    start = (get_current_page(len(faqs)) - 1) * PAGE_SIZE
    with st.container(key="faq-list"):
        for row in faqs.iloc[start:start + PAGE_SIZE].itertuples(index=False):
            tag = row.sub_category or (row.category if show_category else "")
            badge = f" :gray-badge[{_md_escape(tag)}]" if tag else ""
            # DESIGN: 제목 오른쪽 소분류 태그는 마크다운 배지(:gray-badge[])로 쓰고 style.css(.stMarkdownBadge)에서 토큰 색을 입힌다.
            label = f"**Q**  {_md_escape(row.title)}{badge}"
            with st.expander(label, expanded=row.faq_code == pinned_code):
                st.markdown(f'<p class="faq-answer">{_answer_html(row.answer)}</p>', unsafe_allow_html=True)


# ── 6-1. 페이지 번호 ──
def _page_count(total: int) -> int:
    """FAQ 개수로 전체 페이지 수를 구한다.

    Args:
        total: 걸러진 FAQ 전체 개수.

    Returns:
        페이지 수. FAQ가 없어도 1.
    """
    return max(1, -(-total // PAGE_SIZE))


def get_current_page(total: int) -> int:
    """지금 페이지를 돌려준다. 범위를 벗어나 있으면 1~마지막 사이로 맞춘다.

    Args:
        total: 걸러진 FAQ 전체 개수.

    Returns:
        페이지 번호(1부터).
    """
    page = min(max(int(st.session_state[PAGE_KEY]), 1), _page_count(total))
    st.session_state[PAGE_KEY] = page
    return page


def _go_page(page: int) -> None:
    """페이지를 바꾼다.

    Args:
        page: 갈 페이지 번호.

    Returns:
        None
    """
    st.session_state[PAGE_KEY] = page


def render_pager(total: int) -> None:
    """페이지 번호 줄을 그린다. 번호는 10개씩(1~10, 11~20 …).
    앞 묶음이 있으면 왼쪽에 '이전'(앞 묶음의 마지막 페이지로), 뒤 묶음이 있으면 오른쪽에 '다음'(뒤 묶음의 첫 페이지로).

    Args:
        total: 걸러진 FAQ 전체 개수.

    Returns:
        None
    """
    count = _page_count(total)
    if count <= 1:
        return
    page = get_current_page(total)
    first = (page - 1) // PAGES_PER_BLOCK * PAGES_PER_BLOCK + 1
    last = min(first + PAGES_PER_BLOCK - 1, count)
    with st.container(key="faq-pager", horizontal=True, horizontal_alignment="center", gap="small"):
        # NOTE: '이전'·'다음'은 한 페이지가 아니라 묶음(10페이지)을 넘긴다. 넘길 묶음이 없으면 숨긴다.
        if first > 1:
            st.button("이전", key="faq-pager-prev", icon=":material/chevron_left:", type="tertiary",
                      on_click=_go_page, args=(first - 1,))
        for number in range(first, last + 1):
            st.button(str(number), key=f"faq-pager-{number}", type="primary" if number == page else "tertiary",
                      on_click=_go_page, args=(number,))
        if last < count:
            st.button("다음", key="faq-pager-next", icon=":material/chevron_right:", icon_position="right",
                      type="tertiary", on_click=_go_page, args=(last + 1,))

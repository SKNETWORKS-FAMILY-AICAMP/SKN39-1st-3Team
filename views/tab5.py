# views/tab5.py
"""
역할: 5페이지(탭5) 차량 비교. 왼쪽 위 제목·설명, 그 아래 검색창(3페이지와 같은 검색창),
      그 아래 왼쪽·가운데·오른쪽 3칸 비교판을 보여준다.
      검색에서 차를 고르면 맨 왼쪽 빈 칸부터 채우고, ✕로 빼면 그 칸만 빈다.
      빈 칸의 + 를 누르면 검색창에 커서가 가고 전체 차량이 판매 순위대로 펼쳐진다.
누가 부르나: app.py의 st.navigation
DB가 바뀌면 고칠 곳: 없음 (data/repository.py의 get_…() 함수만 부른다)
"""
from typing import Any

import streamlit as st

from data.repository import get_model_detail, get_search_models
from ui.compare_board import (
    OPEN_SEARCH_SELECTOR,
    add_to_slots,
    get_slot_codes,
    init_compare_state,
    render_compare_board,
    render_slot_count,
    show_notice,
)
from ui.model_search import ALIGN_LEFT, render_model_search

PAGE_TITLE: str = "차량 비교"
PAGE_DESCRIPTION: str = "최대 3개 차량의 가격과 제원을 한 표에서 비교하세요."
SEARCH_KEY: str = "compare-search"  # NOTE: 3페이지 검색창(model-search)과 상태가 섞이지 않게 다른 키를 쓴다.
SEARCH_BOX_KEY: str = "cmp-search-box"
SEARCH_ROW_WIDTHS: list[int] = [4, 1]  # NOTE: 검색창 : 선택 개수 = 4 : 1 (목업과 같음)


# ── 2. 제목 + 설명 ──
def _render_header() -> None:
    """왼쪽 위에 페이지 제목과 설명 문구를 그린다.

    Args:
        없음

    Returns:
        None
    """
    st.markdown(
        f'<div class="cmp-head"><h1 class="cmp-head__title">{PAGE_TITLE}</h1>'
        f'<p class="cmp-head__desc">{PAGE_DESCRIPTION}</p></div>',
        unsafe_allow_html=True,
    )


# ── 3·4·5. 검색창 + 결과 목록 + 선택 개수 ──
def _render_search_row(codes: list[int | None]) -> None:
    """검색창(왼쪽)과 선택 개수(오른쪽)를 한 줄에 그린다.

    Args:
        codes: 지금 칸에 든 모델 코드 [왼쪽, 가운데, 오른쪽]. 빈 칸은 None.

    Returns:
        None
    """
    in_use = [code for code in codes if code is not None]
    # NOTE: 이 줄 전체를 위로 띄워(style.css) 결과 목록이 아래 비교판 위에 겹쳐 뜨게 한다.
    with st.container(key="cmp-search-row"):
        search_col, count_col = st.columns(SEARCH_ROW_WIDTHS, gap="medium")
        with search_col:
            # NOTE: 고르면 add_to_slots가 칸을 채운다. 콜백은 다시 그리기 전에 돌므로 아래 비교판이 바로 바뀐다.
            render_model_search(
                get_search_models(),
                key=SEARCH_KEY,
                box_key=SEARCH_BOX_KEY,
                on_pick=add_to_slots,
                in_use=in_use,
                align=ALIGN_LEFT,
                open_on=OPEN_SEARCH_SELECTOR,  # NOTE: 빈 칸(+)을 누르면 순위 목록을 연다.
            )
        with count_col:
            render_slot_count(len(in_use))


# ── 6·7. 비교판 ──
def _load_details(codes: list[int | None]) -> list[dict[str, Any] | None]:
    """칸마다 차량 정보를 읽는다.

    Args:
        codes: 칸별 모델 코드. 빈 칸은 None.

    Returns:
        칸별 get_model_detail() 결과. 빈 칸이거나 정보를 못 찾으면 None(빈 칸으로 그린다).
    """
    return [get_model_detail(int(code)) if code is not None else None for code in codes]


def render() -> None:
    """5페이지를 그린다. (영역 1 왼쪽 탭은 app.py가 공통으로 그린다)

    Args:
        없음

    Returns:
        None
    """
    # NOTE: style.css가 5페이지에만 윗여백 등을 맞추도록 표시용 빈 태그를 둔다.
    st.markdown('<span class="cmp-page"></span>', unsafe_allow_html=True)
    init_compare_state()

    # ── 2. 제목 + 설명 ──
    _render_header()
    # ── 3·4·5. 검색창 + 결과 목록 + 선택 개수 ──
    _render_search_row(get_slot_codes())
    # NOTE: 칸 코드는 검색 콜백이 바꾼 뒤의 값이어야 하므로 검색창을 그린 다음에 다시 읽는다.
    #       (콜백은 이번 실행이 시작되기 전에 이미 끝나 있어 위·아래 값은 같지만, 순서를 분명히 해 둔다)
    # ── 6·7. 비교판 ──
    render_compare_board(_load_details(get_slot_codes()))
    # ── 8. 알림 ──
    show_notice()


render()

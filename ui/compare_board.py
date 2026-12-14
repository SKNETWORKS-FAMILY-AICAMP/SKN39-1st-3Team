# ui/compare_board.py
"""
역할: 5페이지(차량 비교) 아래쪽을 그리고, 비교 칸 3개의 상태를 관리한다.
      - 영역 5: 초기화 버튼 + 선택 개수("초기화 | 비교 중 2 / 3")
      - 영역 6: 비교판 (6-1 사진 + ✕ 빼기 / 6-2 브랜드·모델명 / 6-3 제원 표)
      - 영역 7: 빈 칸 안내 상자 — 누르면 검색창에 커서가 가고 전체 차량이 판매 순위대로 펼쳐진다
      - 영역 8: 알림(st.toast) — 3대가 꽉 찼거나, 이미 비교 중인 차를 골랐을 때
      칸 상태는 st.session_state[SLOTS_KEY] = [모델 코드 | None] × 3 (왼쪽·가운데·오른쪽)이다.
누가 부르나: views/tab5.py
DB가 바뀌면 고칠 곳: 없음 (repository.get_model_detail()이 주는 표준 이름만 쓴다)
  표준 이름: model_code, model_name, brand_name, image_url (+ 제원은 ui/model_detail.build_spec_rows)
"""
import zlib
from html import escape
from typing import Any

import streamlit as st

from ui.model_detail import build_photo_html, build_spec_rows

SLOTS_KEY: str = "compare_slots"  # 비교 칸 3개 (모델 코드 또는 None)
NOTICE_KEY: str = "compare_notice"  # 콜백이 남긴 알림 문구 (다음 그리기에서 st.toast로 보여준다)
MAX_SLOTS: int = 3
SLOT_NAMES: list[str] = ["왼쪽", "가운데", "오른쪽"]  # 화면 낭독기·도움말용 칸 이름
MISSING: str = "정보 없음"
FULL_NOTICE: str = "비교는 최대 3대까지예요. 한 대를 빼고 다시 골라 주세요."
DUPLICATE_NOTICE: str = "이미 비교 중인 차량이에요."
EMPTY_TITLE: str = "차량 추가"
EMPTY_TEXT: str = "눌러서 판매 순위대로 고르거나, 위 검색창에 입력하세요"
# NOTE: 빈 칸에 붙이는 표시 속성. 검색 컴포넌트(model_search.js)가 이 선택자로 클릭을 알아챈다.
OPEN_SEARCH_ATTR: str = "data-ms-open"
OPEN_SEARCH_SELECTOR: str = f"[{OPEN_SEARCH_ATTR}]"
RESET_LABEL: str = "초기화"
RESET_HELP: str = "비교 중인 차량을 모두 뺍니다"


# ── 0. 칸 상태 ──
def init_compare_state() -> None:
    """비교 칸 상태를 처음 한 번만 만든다. (빈 칸 3개)

    Args:
        없음

    Returns:
        None
    """
    if SLOTS_KEY not in st.session_state:
        st.session_state[SLOTS_KEY] = [None] * MAX_SLOTS


def get_slot_codes() -> list[int | None]:
    """지금 칸에 든 모델 코드 3개를 돌려준다.

    Args:
        없음

    Returns:
        [왼쪽, 가운데, 오른쪽] 모델 코드 목록. 빈 칸은 None.
    """
    return list(st.session_state[SLOTS_KEY])


def add_to_slots(model_code: int) -> None:
    """검색에서 고른 모델을 맨 왼쪽 빈 칸에 넣는다. (검색창 콜백)

    Args:
        model_code: 고른 모델 코드.

    Returns:
        None. 넣지 못하면 NOTICE_KEY에 알림 문구를 남긴다.
    """
    slots = st.session_state[SLOTS_KEY]
    if model_code in slots:
        st.session_state[NOTICE_KEY] = DUPLICATE_NOTICE
        return
    if None not in slots:
        st.session_state[NOTICE_KEY] = FULL_NOTICE
        return
    # NOTE: 새 리스트로 바꿔 넣는다. (같은 리스트를 고치면 변경이 늦게 보일 수 있다)
    updated = list(slots)
    updated[updated.index(None)] = model_code
    st.session_state[SLOTS_KEY] = updated


def _remove_from_slot(index: int) -> None:
    """index 칸을 비운다. 다른 칸의 차는 자리를 옮기지 않는다. (✕ 버튼 콜백)

    Args:
        index: 0(왼쪽) · 1(가운데) · 2(오른쪽)

    Returns:
        None
    """
    updated = list(st.session_state[SLOTS_KEY])
    updated[index] = None
    st.session_state[SLOTS_KEY] = updated


def _clear_slots() -> None:
    """세 칸을 모두 비운다. (초기화 버튼 콜백)

    Args:
        없음

    Returns:
        None
    """
    st.session_state[SLOTS_KEY] = [None] * MAX_SLOTS


# ── 5. 초기화 버튼 + 선택 개수 ──
def render_slot_count(count: int) -> None:
    """검색창 오른쪽에 [초기화] 버튼과 "비교 중 n / 3"을 한 줄로 그린다.

    Args:
        count: 차가 든 칸 수. 0이면 초기화 버튼을 누를 수 없게 한다.

    Returns:
        None
    """
    # NOTE: 가로 상자(horizontal=True, Streamlit 1.68)로 버튼과 글자를 오른쪽 끝에 나란히 붙인다.
    with st.container(
        key="cmp-count-row",
        horizontal=True,
        horizontal_alignment="right",
        vertical_alignment="center",
    ):
        # ── 5-1. 초기화 ── 누르면 세 칸이 모두 빈다. 비교 중인 차가 없으면 비활성.
        st.button(
            RESET_LABEL,
            key="cmp-reset",
            help=RESET_HELP,
            on_click=_clear_slots,
            disabled=count == 0,
        )
        # ── 5-2. 선택 개수 ──
        st.markdown(
            f'<p class="cmp-count">비교 중 <b>{count}</b> / {MAX_SLOTS}</p>',
            unsafe_allow_html=True,
        )


# ── 6. 비교판 (한 칸 HTML) ──
def _filled_slot_html(detail: dict[str, Any], index: int) -> str:
    """차가 든 칸 하나의 HTML. 위에서부터 사진 → 브랜드·모델명 → 제원 다섯 줄.

    Args:
        detail: repository.get_model_detail()의 결과.
        index: 칸 번호(0~2).

    Returns:
        HTML 문자열(한 줄). 바깥 비교판 격자의 7줄(사진·제목·제원 5)을 그대로 이어 쓴다.
    """
    name = detail["model_name"] or MISSING
    # ── 6-1. 차량 사진 (✕ 빼기 버튼은 render_compare_board가 Streamlit 버튼으로 위에 겹친다) ──
    photo = build_photo_html(detail["image_url"], name)
    # ── 6-2. 브랜드 · 모델명 ──
    title = (
        '<div class="cmp-slot__title">'
        f'<p class="cmp-slot__brand">{escape(detail["brand_name"] or MISSING)}</p>'
        f'<p class="cmp-slot__name">{escape(name)}</p></div>'
    )
    # ── 6-3. 제원 표 (3페이지와 같은 항목·표기: ui/model_detail.build_spec_rows) ──
    rows = "".join(
        f'<dl class="cmp-spec"><dt>{escape(label)}</dt><dd>{value_html}</dd></dl>'
        for label, value_html in build_spec_rows(detail)
    )
    label = escape(f"{SLOT_NAMES[index]} 칸: {name}", quote=True)
    return f'<section class="cmp-slot" aria-label="{label}">{photo}{title}{rows}</section>'


# ── 7. 빈 칸 ──
def _empty_slot_html(index: int) -> str:
    """빈 칸 안내 상자 HTML. (점선 상자 + "차량 추가". 누르면 순위 목록이 열린다)

    Args:
        index: 칸 번호(0~2).

    Returns:
        HTML 문자열(한 줄).
    """
    label = escape(f"{SLOT_NAMES[index]} 칸에 차량 추가", quote=True)
    # NOTE: 실제 동작(커서 이동·순위 목록)은 브라우저 안의 검색 컴포넌트가 한다. 파이썬은 다시 실행되지 않는다.
    #       role·tabindex를 붙여 키보드(Tab → Enter·스페이스)로도 누를 수 있게 한다.
    return (
        f'<section class="cmp-slot cmp-slot--empty" {OPEN_SEARCH_ATTR}="{index}" '
        f'role="button" tabindex="0" aria-label="{label}">'
        '<span class="cmp-slot__plus" aria-hidden="true">+</span>'
        f'<p class="cmp-slot__empty-title">{EMPTY_TITLE}</p>'
        f'<p class="cmp-slot__empty-text">{EMPTY_TEXT}</p></section>'
    )


def _board_html(details: list[dict[str, Any] | None]) -> str:
    """세 칸을 한 격자에 담은 비교판 HTML을 만든다.

    Args:
        details: 칸별 get_model_detail() 결과. 빈 칸은 None.

    Returns:
        HTML 문자열(한 줄).
    """
    slots = "".join(
        _empty_slot_html(i) if detail is None else _filled_slot_html(detail, i)
        for i, detail in enumerate(details)
    )
    # NOTE: 세 칸을 st.columns로 나누지 않고 HTML 격자 하나로 그린다. 그래야 style.css의 subgrid로
    #       세 칸의 제원 줄 높이가 같아져, 연료·연비가 두 줄인 차가 있어도 표 줄이 어긋나지 않는다.
    # NOTE: st.markdown은 들여쓴 HTML을 코드 블록으로 보므로 한 줄로 이어 붙인다.
    #       "~"는 마크다운 취소선으로 읽힐 수 있어 HTML 문자 참조로 바꿔 둔다. (화면에는 ~로 보인다)
    return f'<div class="cmp-board">{slots}</div>'.replace("~", "&#126;")


# ── 6-1. ✕ 빼기 버튼 줄 ──
def _render_remove_buttons(details: list[dict[str, Any] | None]) -> None:
    """칸마다 ✕ 버튼을 그린다. style.css가 이 줄을 비교판 사진 오른쪽 위에 겹쳐 올린다.

    Args:
        details: 칸별 get_model_detail() 결과. 빈 칸은 None(버튼 없음).

    Returns:
        None
    """
    # NOTE: 버튼 줄의 세 칸 폭·간격은 style.css가 비교판 격자와 똑같이 맞춘다. (확인 필요)
    with st.container(key="cmp-remove-row"):
        for index, column in enumerate(st.columns(MAX_SLOTS)):
            detail = details[index]
            if detail is None:
                continue
            with column:
                st.button(
                    "✕",
                    key=f"cmp-remove-{index}",
                    help=f"{detail['model_name'] or MISSING} 빼기",
                    on_click=_remove_from_slot,
                    args=(index,),
                )


def render_compare_board(details: list[dict[str, Any] | None]) -> None:
    """비교판(영역 6·7)을 그린다. 칸 구성이 바뀌면 제자리에서 흐려졌다 나타난다.

    Args:
        details: 칸별 get_model_detail() 결과 [왼쪽, 가운데, 오른쪽]. 빈 칸은 None.

    Returns:
        None
    """
    codes = [detail["model_code"] if detail else None for detail in details]
    # NOTE: 칸 구성마다 키가 달라야 style.css의 페이드가 다시 재생된다. (2·3페이지와 같은 방식)
    token = zlib.crc32(str(codes).encode("utf-8"))
    with st.container(key=f"cmp-board-{token}"):
        _render_remove_buttons(details)
        st.markdown(_board_html(details), unsafe_allow_html=True)


# ── 8. 알림 ──
def show_notice() -> None:
    """콜백이 남긴 알림 문구가 있으면 st.toast로 한 번 보여주고 지운다.

    Args:
        없음

    Returns:
        None
    """
    # NOTE: 콜백 안에서 바로 st.toast를 부르지 않고 문구만 남긴다. 화면을 그리는 순서가 분명해진다.
    notice = st.session_state.pop(NOTICE_KEY, None)
    if notice:
        st.toast(notice)

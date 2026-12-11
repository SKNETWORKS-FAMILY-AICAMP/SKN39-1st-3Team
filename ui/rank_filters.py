# ui/rank_filters.py
"""
역할: 2페이지 상단 필터를 그린다. 브랜드 버튼(영역 2), 더보기(영역 3), 기간 막대(영역 4).
      선택값은 st.session_state에 둔다.
누가 부르나: views/tab2.py
DB가 바뀌면 고칠 곳: 없음 (브랜드·기간 목록은 views/tab2.py가 repository에서 받아 넘긴다)
"""
import streamlit as st

# NOTE: session_state 키. views/tab2.py도 이 이름으로 선택값을 읽는다.
BRAND_KEY: str = "rank_brand"
MORE_KEY: str = "rank_brand_more"
PERIOD_KEY: str = "rank_period"

GRID_COLUMNS: int = 6  # 첫 칸(전체·더보기) + 브랜드 5칸
BRANDS_PER_ROW: int = 5
TOP_ROWS: int = 2  # 더보기 없이 보이는 줄 수 (1~10위)


def format_period(period: int) -> str:
    """연월 정수를 화면 글자로 바꾼다.

    Args:
        period: YYYYMM 정수. 예: 202401

    Returns:
        "2024.01" 형식 문자열.
    """
    return f"{period // 100}.{period % 100:02d}"


def init_filter_state(periods: list[int]) -> None:
    """필터 선택값의 기본값을 정한다. (전체 브랜드, 접힘, 전체 기간)

    Args:
        periods: 데이터에 있는 연월 목록(오래된 순).

    Returns:
        None
    """
    st.session_state.setdefault(BRAND_KEY, None)
    st.session_state.setdefault(MORE_KEY, False)
    # NOTE: 기간은 막대 위젯이 직접 관리한다. 본문에서 값을 넣으면 Streamlit이 경고하므로,
    #       데이터가 바뀌어 맞지 않는 값만 지워서 기본값(전체 기간)으로 돌아가게 한다.
    current = st.session_state.get(PERIOD_KEY)
    if current is not None and not (isinstance(current, tuple) and set(current) <= set(periods)):
        del st.session_state[PERIOD_KEY]


def get_selected_period(periods: list[int]) -> tuple[int, int]:
    """현재 고른 기간을 돌려준다. 아직 고르지 않았으면 전체 기간.

    Args:
        periods: 데이터에 있는 연월 목록(오래된 순).

    Returns:
        (시작 연월, 끝 연월) YYYYMM 정수 쌍.
    """
    start, end = st.session_state.get(PERIOD_KEY, (periods[0], periods[-1]))
    return int(start), int(end)


# ── 2. 브랜드 버튼 ──
def _select_brand(brand: str | None) -> None:
    """브랜드를 고른다. None이면 전체.

    Args:
        brand: 브랜드명 또는 None.

    Returns:
        None
    """
    st.session_state[BRAND_KEY] = brand


def _chip(brand: str, key: str) -> None:
    """브랜드 버튼 한 개를 그린다. 고른 브랜드는 primary로 칠한다.

    Args:
        brand: 브랜드명.
        key: 위젯 키. "brand-chip-" 로 시작해야 로고 빈자리 CSS가 붙는다.

    Returns:
        None
    """
    # DESIGN: 로고 빈자리는 style.css의 [class*="st-key-brand-chip-"] button::before가 그린다.
    # TODO(DB): 브랜드 로고 URL이 생기면 빈자리를 로고 이미지로 바꾼다.
    is_selected = st.session_state[BRAND_KEY] == brand
    st.button(
        brand, key=key, type="primary" if is_selected else "secondary",
        on_click=_select_brand, args=(brand,), width="stretch",
    )


def _all_button() -> None:
    """'전체' 버튼을 그린다.

    Args:
        없음

    Returns:
        None
    """
    is_selected = st.session_state[BRAND_KEY] is None
    st.button(
        "전체", key="brand-all", type="primary" if is_selected else "secondary",
        on_click=_select_brand, args=(None,), width="stretch",
    )


# ── 3. 더보기 ──
def _toggle_more() -> None:
    """더보기 펼침/접힘을 바꾼다.

    Args:
        없음

    Returns:
        None
    """
    st.session_state[MORE_KEY] = not st.session_state[MORE_KEY]


def _more_button() -> None:
    """'+ 더보기' / '− 접기' 버튼을 그린다.

    Args:
        없음

    Returns:
        None
    """
    is_open = st.session_state[MORE_KEY]
    st.button(
        "접기" if is_open else "더보기", key="brand-more",
        icon=":material/remove:" if is_open else ":material/add:",
        on_click=_toggle_more, width="stretch",
    )


def _chip_row(brands: list[str], offset: int, first_cell: str) -> None:
    """한 줄을 그린다. 첫 칸(전체/더보기/빈칸) + 브랜드 최대 5개.

    Args:
        brands: 이 줄의 브랜드명(최대 5개).
        offset: 이 줄 첫 브랜드의 순번(0부터). 위젯 키에 쓴다.
        first_cell: "all", "more", "" 중 하나.

    Returns:
        None
    """
    columns = st.columns(GRID_COLUMNS, gap="small")
    with columns[0]:
        if first_cell == "all":
            _all_button()
        elif first_cell == "more":
            _more_button()
    for index, brand in enumerate(brands):
        with columns[index + 1]:
            _chip(brand, f"brand-chip-{offset + index}")


def render_brand_filter(brands: list[str]) -> None:
    """브랜드 버튼 영역을 그린다. 1~5위, 6~10위 두 줄 + 펼치면 11위부터 끝까지.

    Args:
        brands: 판매량 순서의 브랜드명 목록. (repository.get_brand_ranking)

    Returns:
        None
    """
    rows = [brands[i:i + BRANDS_PER_ROW] for i in range(0, len(brands), BRANDS_PER_ROW)]
    _chip_row(rows[0] if rows else [], 0, "all")
    _chip_row(rows[1] if len(rows) > 1 else [], BRANDS_PER_ROW, "more")
    if not st.session_state[MORE_KEY] or len(rows) <= TOP_ROWS:
        return
    # DESIGN: 펼친 줄은 style.css의 .st-key-brand-more-rows 페이드로 나타난다.
    with st.container(key="brand-more-rows"):
        for row_index in range(TOP_ROWS, len(rows)):
            _chip_row(rows[row_index], row_index * BRANDS_PER_ROW, "")


# ── 4. 기간 막대 ──
def _reset_period(periods: list[int]) -> None:
    """기간을 전체(첫 달 ~ 마지막 달)로 되돌린다.

    Args:
        periods: 데이터에 있는 연월 목록.

    Returns:
        None
    """
    st.session_state[PERIOD_KEY] = (periods[0], periods[-1])


def render_period_filter(periods: list[int]) -> None:
    """날짜 버튼(팝오버)과 그 안의 월 단위 범위 막대를 그린다.

    Args:
        periods: 데이터에 있는 연월 목록(오래된 순). (repository.get_periods)

    Returns:
        None
    """
    start, end = get_selected_period(periods)
    label = f"{format_period(start)} ~ {format_period(end)}"
    # NOTE: key를 고정해야 막대를 움직여 라벨이 바뀌어도 팝오버가 같은 위젯으로 유지된다. (확인 필요: 열린 상태 유지)
    with st.popover(label, icon=":material/calendar_month:", key="rank-period-popover", width="stretch"):
        # NOTE: value에 (첫 달, 마지막 달)을 넘겨야 범위(막대 2개) 모드가 된다.
        st.select_slider(
            "기간 선택", options=periods, value=(periods[0], periods[-1]),
            format_func=format_period, key=PERIOD_KEY,
        )
        months = periods.index(end) - periods.index(start) + 1
        st.caption(f"{months}개월")
        st.button(
            "전체 기간으로 되돌리기", key="period-reset", type="tertiary",
            on_click=_reset_period, args=(periods,),
        )

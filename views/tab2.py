# views/tab2.py
"""
역할: 2페이지(탭2) 판매 랭킹. 기간·브랜드 필터에 따라 판매 실적 순위를 보여준다.
      시상대 1~3위 + 하단 4~10위. 차량을 누르면 3페이지(차량 정보)로 이동한다.
누가 부르나: app.py의 st.navigation
DB가 바뀌면 고칠 곳: 없음 (data/repository.py의 get_…() 함수만 부른다)
"""
import zlib
from html import escape

import streamlit as st

from data.repository import get_brand_ranking, get_model_ranking, get_periods
from ui.podium import render_podium, render_rank_list
from ui.rank_filters import (
    BRAND_KEY,
    format_period,
    get_selected_period,
    init_filter_state,
    render_brand_filter,
    render_period_filter,
)


def _result_key(brand: str | None, start: int, end: int) -> str:
    """필터 조합마다 다른 결과 영역 키를 만든다.

    Args:
        brand: 고른 브랜드명. None이면 전체.
        start: 시작 연월(YYYYMM).
        end: 끝 연월(YYYYMM).

    Returns:
        "rank-result-숫자" 형식 키.
    """
    # NOTE: 키가 바뀌면 영역이 새로 그려져 style.css의 페이드가 다시 재생된다. (확인 필요)
    token = zlib.crc32(f"{brand}|{start}|{end}".encode("utf-8"))
    return f"rank-result-{token}"


def _render_filters(periods: list[int], brands: list[str]) -> None:
    """상단 필터 줄을 그린다. 왼쪽 브랜드 버튼, 오른쪽 날짜 버튼.

    Args:
        periods: 데이터에 있는 연월 목록.
        brands: 판매량 순서의 브랜드명 목록.

    Returns:
        None
    """
    left, right = st.columns([6, 1.7], gap="medium")
    # ── 2~3. 브랜드 버튼 · 더보기 ──
    with left:
        render_brand_filter(brands)
    # ── 4. 기간 ──
    with right, st.container(key="rank-period-box"):
        render_period_filter(periods)


def render() -> None:
    """2페이지를 그린다. (영역 1 왼쪽 탭은 app.py가 공통으로 그린다)

    Args:
        없음

    Returns:
        None
    """
    periods = get_periods()
    if not periods:
        st.info("판매 실적 데이터가 없습니다.")
        return
    init_filter_state(periods)
    start, end = get_selected_period(periods)
    _render_filters(periods, get_brand_ranking(start, end))

    brand = st.session_state[BRAND_KEY]
    ranking = get_model_ranking(start, end, brand)
    show_brand = brand is None
    # ── 7. 결과 영역 (필터가 바뀌면 제자리에서 흐려졌다 나타남) ──
    with st.container(key=_result_key(brand, start, end)):
        scope = "전체 브랜드 판매 순위" if show_brand else f"{brand} 내 판매 순위"
        caption = f"{scope} · {format_period(start)} ~ {format_period(end)}"
        st.markdown(f'<p class="rank-scope">{escape(caption)}</p>', unsafe_allow_html=True)
        # ── 5. 시상대 1~3위 ──
        render_podium(ranking, show_brand)
        # ── 6. 하단 4~10위 ──
        render_rank_list(ranking, show_brand)


render()

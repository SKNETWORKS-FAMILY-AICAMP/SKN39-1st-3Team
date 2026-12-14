# ui/podium.py
"""
역할: 2페이지 결과 영역을 그린다. 시상대 1~3위(영역 5), 하단 4~10위 글자 순위(영역 6).
      차량을 누르면 모델 코드를 저장하고 3페이지(차량 정보)로 이동한다.
누가 부르나: views/tab2.py
DB가 바뀌면 고칠 곳: 없음 (표준 이름 rank, model_code, model_name, brand_name, image_url, sales만 쓴다)
"""
from html import escape

import pandas as pd
import streamlit as st

from config.navigation import MODEL_DETAIL_PAGE, SELECTED_MODEL_KEY

PODIUM_ORDER: tuple[int, ...] = (2, 1, 3)  # NOTE: 화면 왼쪽부터 2위·1위·3위
PODIUM_WIDTHS: list[float] = [1, 1.15, 1]
MEDALS: dict[int, str] = {1: "gold", 2: "silver", 3: "bronze"}  # DESIGN: style.css의 .podium--gold 등
LIST_RANKS: range = range(4, 11)
EMPTY_LABEL: str = "데이터 없음"

# DESIGN: 아이콘 색은 currentColor → style.css에서 금·은·동 토큰으로 칠한다.
LAUREL_SVG: str = (
    '<svg class="laurel" viewBox="0 0 22 44" aria-hidden="true">'
    '<path d="M16 43C6 34 4 20 11 3" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>'
    '<g fill="currentColor">'
    '<ellipse cx="7" cy="34" rx="2.6" ry="5.2" transform="rotate(-40 7 34)"/>'
    '<ellipse cx="5" cy="25" rx="2.6" ry="5.2" transform="rotate(-15 5 25)"/>'
    '<ellipse cx="6" cy="16" rx="2.4" ry="4.8" transform="rotate(10 6 16)"/>'
    '<ellipse cx="9" cy="8" rx="2.2" ry="4.4" transform="rotate(30 9 8)"/>'
    '<ellipse cx="13" cy="37" rx="2.4" ry="4.6" transform="rotate(50 13 37)"/>'
    '<ellipse cx="11" cy="28" rx="2.2" ry="4.4" transform="rotate(35 11 28)"/>'
    "</g></svg>"
)
CROWN_SVG: str = (
    '<svg class="podium__crown" viewBox="0 0 24 16" aria-hidden="true">'
    '<path d="M2 14L4 4l5 5 3-7 3 7 5-5 2 10z" fill="currentColor"/></svg>'
)


# ── 0. 공통: 한 순위 찾기, 3페이지로 이동 ──
def _row_at(ranking: pd.DataFrame, rank: int) -> pd.Series | None:
    """순위표에서 해당 순위의 행을 찾는다.

    Args:
        ranking: repository.get_model_ranking()의 결과.
        rank: 찾을 순위(1부터).

    Returns:
        그 순위의 행. 없으면 None.
    """
    match = ranking[ranking["rank"] == rank]
    return None if match.empty else match.iloc[0]


def _hit_area(key: str, label: str, row: pd.Series | None) -> None:
    """카드 전체를 덮는 투명 버튼을 그린다. 누르면 3페이지로 이동한다.

    Args:
        key: 위젯 키. "hit-"로 시작해야 style.css가 카드 위에 덮는다.
        label: 화면 낭독기용 버튼 이름.
        row: 순위 행. None이면(데이터 없음) 버튼을 만들지 않는다.

    Returns:
        None
    """
    if row is None:
        return
    # NOTE: st.switch_page는 콜백 안에서 쓰지 않고, 버튼 반환값으로 처리한다.
    if st.button(label, key=key, width="stretch"):
        st.session_state[SELECTED_MODEL_KEY] = int(row["model_code"])
        st.switch_page(MODEL_DETAIL_PAGE)


# ── 5. 시상대 1~3위 ──
def _image_html(url: str, alt: str) -> str:
    """차량 사진 태그를 만든다. URL이 없으면 자리 표시 상자를 만든다.

    Args:
        url: 차량 이미지 URL (image_url).
        alt: 대체 텍스트.

    Returns:
        이미지 HTML 문자열.
    """
    if not url:
        return f'<div class="podium__image podium__image--empty">{EMPTY_LABEL}</div>'
    return f'<img class="podium__image" src="{escape(url, quote=True)}" alt="{escape(alt, quote=True)}">'


def _podium_html(rank: int, row: pd.Series | None, show_brand: bool) -> str:
    """시상대 한 칸(순위 제목 · 모델명 · 사진 · 받침대) HTML을 만든다.

    Args:
        rank: 1, 2, 3 중 하나.
        row: 순위 행. None이면 '데이터 없음'.
        show_brand: True면 보조글에 브랜드명을 함께 쓴다(전체 보기).

    Returns:
        시상대 HTML 문자열(한 줄).
    """
    name = EMPTY_LABEL if row is None else str(row["model_name"])
    sub = "" if row is None else f"{int(row['sales']):,}대"
    if row is not None and show_brand:
        sub = f"{row['brand_name']} · {sub}"
    image = _image_html("" if row is None else str(row["image_url"]), name)
    # NOTE: st.markdown은 들여쓴 HTML을 코드 블록으로 보므로 한 줄로 이어 붙인다.
    parts = [
        f'<div class="podium podium--{MEDALS[rank]}">',
        CROWN_SVG if rank == 1 else "",
        f'<div class="podium__title">{LAUREL_SVG}<span>{rank}위</span>{LAUREL_SVG}</div>',
        f'<p class="podium__name">{escape(name)}</p>',
        f'<p class="podium__sub">{escape(sub)}</p>',
        image,
        f'<div class="podium__base"><span>{rank}</span></div>',
        "</div>",
    ]
    return "".join(parts)


def render_podium(ranking: pd.DataFrame, show_brand: bool) -> None:
    """시상대 1~3위를 2위·1위·3위 순서로 그린다.

    Args:
        ranking: repository.get_model_ranking()의 결과.
        show_brand: True면 브랜드명을 함께 보여준다.

    Returns:
        None
    """
    columns = st.columns(PODIUM_WIDTHS, gap="large", vertical_alignment="bottom")
    for column, rank in zip(columns, PODIUM_ORDER):
        row = _row_at(ranking, rank)
        with column, st.container(key=f"clickable-podium-{rank}"):
            st.markdown(_podium_html(rank, row, show_brand), unsafe_allow_html=True)
            _hit_area(f"hit-podium-{rank}", f"{rank}위 차량 정보 보기", row)


# ── 6. 하단 4~10위 ──
def _list_item_html(rank: int, row: pd.Series | None, show_brand: bool) -> str:
    """하단 순위 한 칸(순위 · 모델명 · 브랜드명 · 판매량) HTML을 만든다.

    Args:
        rank: 4~10.
        row: 순위 행. None이면 '데이터 없음'.
        show_brand: False면(브랜드를 고른 상태) 브랜드명을 숨긴다.

    Returns:
        HTML 문자열(한 줄).
    """
    name = EMPTY_LABEL if row is None else str(row["model_name"])
    brand = f'<div class="rank-item__brand">{escape(str(row["brand_name"]))}</div>' if row is not None and show_brand else ""
    sales = f'<div class="rank-item__sales">{int(row["sales"]):,}대</div>' if row is not None else ""
    return (
        f'<div class="rank-item"><div class="rank-item__rank">{rank}위</div>'
        f'<div class="rank-item__name">{escape(name)}</div>{brand}{sales}</div>'
    )


def render_rank_list(ranking: pd.DataFrame, show_brand: bool) -> None:
    """하단에 4~10위를 왼쪽에서 오른쪽으로 글자로만 그린다.

    Args:
        ranking: repository.get_model_ranking()의 결과.
        show_brand: False면 브랜드명을 숨긴다.

    Returns:
        None
    """
    with st.container(key="rank-list"):
        columns = st.columns(len(LIST_RANKS), gap="small")
        for column, rank in zip(columns, LIST_RANKS):
            row = _row_at(ranking, rank)
            with column, st.container(key=f"clickable-list-{rank}"):
                st.markdown(_list_item_html(rank, row, show_brand), unsafe_allow_html=True)
                _hit_area(f"hit-list-{rank}", f"{rank}위 차량 정보 보기", row)

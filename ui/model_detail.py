# ui/model_detail.py
"""
역할: 3페이지 아래쪽을 그린다. 왼쪽 차량 사진(영역 4), 오른쪽 차량 정보(영역 5),
      고른 모델이 없을 때의 안내 상자(영역 6).
누가 부르나: views/tab3.py
            ui/compare_board.py (5페이지 차량 비교가 build_photo_html·build_spec_rows를 같이 쓴다)
DB가 바뀌면 고칠 곳: 없음 (repository.get_model_detail()이 주는 표준 이름만 쓴다)
  표준 이름: model_code, model_name, brand_name, segment_name, min_price, max_price,
            fuel_type, fuel_efficiency, min_cc, max_cc, image_url
"""
from html import escape
from typing import Any

import streamlit as st

MISSING: str = "정보 없음"
PHOTO_EMPTY: str = "사진이 없습니다"
DETAIL_WIDTHS: list[int] = [6, 5]  # NOTE: 목업과 같은 사진 : 정보 = 6 : 5
PRICE_UNIT: str = "만원"  # NOTE: DB의 min_price·max_price 단위가 만원이다.
CC_UNIT: str = "cc"


# ── 0. 값 → 글자 ──
def _missing_html() -> str:
    """값이 없을 때 보여줄 흐린 글자 HTML.

    Args:
        없음

    Returns:
        HTML 문자열.
    """
    return f'<span class="car-spec__na">{MISSING}</span>'


def _number_html(value: int, unit: str) -> str:
    """숫자에 천 단위 쉼표와 단위를 붙인다. 예: 3641, "만원" → 3,641만원

    Args:
        value: 숫자.
        unit: 단위 글자.

    Returns:
        HTML 문자열. 단위는 흐린 글자로 쓴다.
    """
    return f'{value:,}<span class="car-spec__unit">{escape(unit)}</span>'


def _range_html(low: int | None, high: int | None, unit: str) -> str:
    """'최솟값 ~ 최댓값' 글자를 만든다. 한쪽만 있거나 같으면 값 하나만 쓴다.

    Args:
        low: 최솟값. 없으면 None.
        high: 최댓값. 없으면 None.
        unit: 단위 글자. 예: "만원", "cc"

    Returns:
        HTML 문자열. 둘 다 없으면 '정보 없음'.
    """
    if low is None and high is None:
        return _missing_html()
    if low is None or high is None or low == high:
        return _number_html(low if low is not None else high, unit)
    return f"{_number_html(low, unit)} ~ {_number_html(high, unit)}"


def _fuel_html(fuel_type: str | None) -> str:
    """연료 종류를 작은 알약 모양으로 나열한다. 예: "가솔린, 디젤" → [가솔린] [디젤]

    Args:
        fuel_type: 쉼표로 구분한 연료 종류 문자열.

    Returns:
        HTML 문자열. 없으면 '정보 없음'.
    """
    fuels = [part.strip() for part in (fuel_type or "").split(",") if part.strip()]
    if not fuels:
        return _missing_html()
    chips = "".join(f'<span class="car-fuel">{escape(fuel)}</span>' for fuel in fuels)
    return f'<span class="car-fuels">{chips}</span>'


def _efficiency_html(efficiency: str | None) -> str:
    """연비 글자를 줄 단위로 나눈다. 예: "복합연비 … | 복합전비 …" → 두 줄

    Args:
        efficiency: 연비 원문.

    Returns:
        HTML 문자열. 없으면 '정보 없음'.
    """
    lines = [part.strip() for part in (efficiency or "").split("|") if part.strip()]
    if not lines:
        return _missing_html()
    return "".join(f'<span class="car-spec__line">{escape(line)}</span>' for line in lines)


# ── 4. 차량 사진 ──
def build_photo_html(url: str | None, alt: str) -> str:
    """차량 사진 칸 HTML을 만든다. URL이 없으면 자리 표시 상자를 만든다. (3·5페이지 공용)

    Args:
        url: 차량 이미지 URL (image_url).
        alt: 대체 텍스트(모델명).

    Returns:
        HTML 문자열(한 줄).
    """
    if not url:
        return f'<div class="car-photo car-photo--empty">{PHOTO_EMPTY}</div>'
    image = f'<img class="car-photo__image" src="{escape(url, quote=True)}" alt="{escape(alt, quote=True)}">'
    return f'<div class="car-photo">{image}</div>'


# ── 5. 차량 정보 ──
def build_spec_rows(detail: dict[str, Any]) -> list[tuple[str, str]]:
    """정보표 다섯 줄(항목명, 값 HTML)을 만든다. (3·5페이지 공용)

    Args:
        detail: repository.get_model_detail()의 결과.

    Returns:
        [(항목명, 값 HTML), ...] 순서: 차종 · 가격 · 연료 타입 · 연비 · 배기량.
    """
    # NOTE: 3페이지와 5페이지가 같은 항목·같은 표기 규칙을 쓰도록 한곳에서만 만든다.
    segment = escape(detail["segment_name"]) if detail["segment_name"] else _missing_html()
    return [
        ("차종", segment),
        ("가격", _range_html(detail["min_price"], detail["max_price"], PRICE_UNIT)),
        ("연료 타입", _fuel_html(detail["fuel_type"])),
        ("연비", _efficiency_html(detail["fuel_efficiency"])),
        ("배기량", _range_html(detail["min_cc"], detail["max_cc"], CC_UNIT)),
    ]


def _spec_row(label: str, value_html: str) -> str:
    """정보표 한 줄(항목명 | 값) HTML.

    Args:
        label: 항목명. 예: "가격"
        value_html: 값 HTML(이미 escape 된 것).

    Returns:
        HTML 문자열(한 줄).
    """
    return f'<div class="car-spec__row"><dt>{escape(label)}</dt><dd>{value_html}</dd></div>'


def _info_html(detail: dict[str, Any]) -> str:
    """오른쪽 정보 영역(브랜드 · 모델명 · 정보표) HTML을 만든다.

    Args:
        detail: repository.get_model_detail()의 결과.

    Returns:
        HTML 문자열(한 줄).
    """
    rows = [_spec_row(label, value_html) for label, value_html in build_spec_rows(detail)]
    # NOTE: st.markdown은 들여쓴 HTML을 코드 블록으로 보므로 한 줄로 이어 붙인다.
    return (
        '<div class="car-info">'
        f'<p class="car-info__brand">{escape(detail["brand_name"] or MISSING)}</p>'
        f'<h1 class="car-info__name">{escape(detail["model_name"] or MISSING)}</h1>'
        f'<dl class="car-spec">{"".join(rows)}</dl>'
        "</div>"
    )


def render_model_detail(detail: dict[str, Any]) -> None:
    """차량 사진(왼쪽)과 정보(오른쪽)를 두 칸으로 그린다.

    Args:
        detail: repository.get_model_detail()의 결과.

    Returns:
        None
    """
    # NOTE: 모델마다 키가 달라야 모델을 바꿀 때 style.css의 페이드가 다시 재생된다. (확인 필요)
    with st.container(key=f"car-detail-{detail['model_code']}"):
        photo_col, info_col = st.columns(DETAIL_WIDTHS, gap="large")
        with photo_col:
            st.markdown(build_photo_html(detail["image_url"], detail["model_name"] or ""), unsafe_allow_html=True)
        with info_col:
            st.markdown(_info_html(detail), unsafe_allow_html=True)


# ── 6. 고른 모델이 없을 때 ──
def render_empty_state(message: str) -> None:
    """사진·정보 자리에 안내 상자를 그린다.

    Args:
        message: 안내 상자 아래쪽 설명 글자.

    Returns:
        None
    """
    st.markdown(
        '<div class="car-empty"><p class="car-empty__title">어떤 차를 볼까요?</p>'
        f'<p class="car-empty__text">{escape(message)}</p></div>',
        unsafe_allow_html=True,
    )

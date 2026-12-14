# ui/faq_search.py
"""
역할: 4페이지 FAQ 검색창과 결과 목록(영역 2)을 그린다.
      실제 검색·강조·키보드 동작은 브라우저에서 돈다(assets/faq_search.js).
      FAQ를 고르면 그 FAQ 코드를 ui/faq_board.py의 고른 FAQ 키에 넣는다.
누가 부르나: views/tab4.py
DB가 바뀌면 고칠 곳: 없음 (repository.get_faqs()가 주는 표준 이름만 쓴다)
"""
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from ui.faq_board import pin_faq

ASSET_DIR: Path = Path(__file__).resolve().parent.parent / "assets"
COMPONENT_NAME: str = "faq_search"  # NOTE: 앱 안에서 하나뿐인 이름이어야 한다. (3페이지는 car_model_search)
COMPONENT_KEY: str = "faq-search"
PLACEHOLDER: str = "FAQ 제목 검색 (예: ㅂㄹㄹㅋ, 하이브리드, 결ㅈ)"

# NOTE: 브라우저로 보내는 컬럼. JS(assets/faq_search.js)가 이 표준 이름을 쓴다. 답변은 보내지 않는다.
PAYLOAD_COLUMNS: list[str] = ["faq_code", "brand_name", "category", "sub_category", "title"]


# ── 0. 컴포넌트 등록 ──
def _read_asset(name: str) -> str:
    """assets/ 폴더의 글자 파일을 읽는다.

    Args:
        name: 파일 이름. 예: "faq_search.js"

    Returns:
        파일 내용 문자열.
    """
    return (ASSET_DIR / name).read_text(encoding="utf-8")


def _register_component() -> Any:
    """검색 컴포넌트(HTML·CSS·JS)를 Streamlit에 등록한다.

    Args:
        없음

    Returns:
        컴포넌트를 화면에 올리는 함수(ComponentRenderer).
    """
    # NOTE: 3페이지 ui/model_search.py와 같은 방식이다. 같은 내용으로 다시 등록하면 아무 일도 없다.
    return st.components.v2.component(
        COMPONENT_NAME,
        html=_read_asset("faq_search.html"),
        css=_read_asset("faq_search.css"),
        js=_read_asset("faq_search.js"),
    )


# ── 1. 브라우저로 보낼 데이터 ──
def _to_payload(faqs: pd.DataFrame) -> list[dict[str, Any]]:
    """FAQ 표를 브라우저로 보낼 목록(JSON)으로 바꾼다.

    Args:
        faqs: repository.get_faqs()의 결과(브랜드 판매 순위 → FAQ 코드 순).

    Returns:
        FAQ마다 dict 한 개. faq_code는 파이썬 int다. 카테고리가 하나뿐인 브랜드는 category가 빈 글자.
    """
    table = faqs[PAYLOAD_COLUMNS].astype(object)
    # NOTE: 카테고리가 하나뿐인 브랜드(예: 르노코리아)는 결과 오른쪽에 대분류를 쓰지 않는다. (4페이지 공통 규칙)
    single = table.groupby("brand_name")["category"].transform("nunique") <= 1
    table.loc[single, "category"] = ""
    records = table.to_dict(orient="records")
    for record in records:
        record["faq_code"] = int(record["faq_code"])
    return records


# ── 2. 검색창 + 결과 목록 ──
def _on_select() -> None:
    """검색 결과에서 FAQ를 골랐을 때 불린다. 고른 FAQ 코드를 저장한다.

    Args:
        없음

    Returns:
        None
    """
    # NOTE: 컴포넌트의 값은 st.session_state[COMPONENT_KEY]["selected"]에 들어온다. (3페이지와 같음)
    selected = st.session_state[COMPONENT_KEY].get("selected")
    if selected is not None:
        pin_faq(int(selected))


def render_faq_search(faqs: pd.DataFrame) -> None:
    """검색창과 결과 목록을 그린다. 고르면 고른 FAQ가 바뀌고 페이지가 다시 그려진다.

    Args:
        faqs: repository.get_faqs()의 결과. 5개 브랜드 전체.

    Returns:
        None
    """
    mount = _register_component()
    with st.container(key="faq-search-box"):
        mount(
            key=COMPONENT_KEY,
            data={"faqs": _to_payload(faqs), "placeholder": PLACEHOLDER},
            on_selected_change=_on_select,
        )

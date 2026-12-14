# ui/model_search.py
"""
역할: 차량 모델 검색창과 결과 목록을 그린다. (3페이지 영역 2·3, 5페이지 영역 3·4에서 같이 쓴다)
      실제 검색·강조·키보드 동작은 브라우저에서 돈다(assets/model_search.js).
      모델을 고르면 on_pick(모델 코드)를 부른다. on_pick을 주지 않으면 3페이지 동작대로
      st.session_state[SELECTED_MODEL_KEY]에 모델 코드를 넣는다.
      open_on을 주면(5페이지) 그 선택자에 맞는 요소를 눌렀을 때 검색창에 커서가 가고
      전체 모델이 판매 순위대로 펼쳐진다. 글자를 입력하면 평소처럼 검색된다.
누가 부르나: views/tab3.py, views/tab5.py
DB가 바뀌면 고칠 곳: 없음 (repository.get_search_models()가 주는 표준 이름만 쓴다)
"""
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from config.navigation import SELECTED_MODEL_KEY

ASSET_DIR: Path = Path(__file__).resolve().parent.parent / "assets"
COMPONENT_NAME: str = "car_model_search"  # NOTE: 앱 안에서 하나뿐인 이름이어야 한다.
COMPONENT_KEY: str = "model-search"  # NOTE: 3페이지 기본 키. 5페이지는 다른 키를 넘긴다.
BOX_KEY: str = "model-search-box"  # NOTE: style.css가 이 키로 결과 목록을 위로 띄운다.
PLACEHOLDER: str = "브랜드·모델명 검색 (예: ㅂㅊ, 벤츠, 쏘렌, gle)"
ALIGN_CENTER: str = "center"  # 3페이지: 검색창 가운데 정렬
ALIGN_LEFT: str = "left"  # 5페이지: 제목 아래 왼쪽 정렬

# NOTE: 브라우저로 보내는 컬럼. JS(assets/model_search.js)가 이 표준 이름을 쓴다.
PAYLOAD_COLUMNS: list[str] = [
    "model_code", "model_name", "brand_name", "segment_name", "min_price", "max_price", "rank",
]


# ── 0. 컴포넌트 등록 ──
def _read_asset(name: str) -> str:
    """assets/ 폴더의 글자 파일을 읽는다.

    Args:
        name: 파일 이름. 예: "model_search.js"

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
    # NOTE: st.components.v2.component는 Streamlit 1.68에 있는 기본 기능이다. (추가 라이브러리 아님)
    #       같은 이름·같은 내용으로 다시 등록하면 아무 일도 없다. 매번 등록해 두면 assets 파일을
    #       고쳤을 때 앱을 다시 켜지 않아도 반영된다.
    return st.components.v2.component(
        COMPONENT_NAME,
        html=_read_asset("model_search.html"),
        css=_read_asset("model_search.css"),
        js=_read_asset("model_search.js"),
    )


# ── 1. 브라우저로 보낼 데이터 ──
def _to_payload(models: pd.DataFrame) -> list[dict[str, Any]]:
    """모델 표를 브라우저로 보낼 목록(JSON)으로 바꾼다.

    Args:
        models: repository.get_search_models()의 결과(판매 순위 순서).

    Returns:
        모델마다 dict 한 개. 빈 값은 None(JSON의 null)이다.
    """
    table = models[PAYLOAD_COLUMNS].astype(object)
    # NOTE: pd.NA·NaN은 JSON으로 못 보내므로 None으로 바꾼다. 숫자는 파이썬 int로 바꾼다.
    table = table.where(table.notna(), None)
    records = table.to_dict(orient="records")
    for record in records:
        for name in ("model_code", "min_price", "max_price", "rank"):
            if record[name] is not None:
                record[name] = int(record[name])
    return records


# ── 2·3. 검색창 + 결과 목록 ──
def _select_detail_model(model_code: int) -> None:
    """3페이지 기본 동작: 고른 모델 코드를 SELECTED_MODEL_KEY에 저장한다.

    Args:
        model_code: 고른 모델 코드.

    Returns:
        None
    """
    st.session_state[SELECTED_MODEL_KEY] = model_code


def _on_select(key: str, on_pick: Callable[[int], None]) -> None:
    """검색 결과에서 모델을 골랐을 때 불린다. 고른 모델 코드를 on_pick에 넘긴다.

    Args:
        key: 컴포넌트 키. 고른 값이 st.session_state[key]["selected"]에 들어 있다.
        on_pick: 모델 코드(int)를 받아 처리하는 함수.

    Returns:
        None
    """
    # NOTE: 컴포넌트의 값은 st.session_state[key]["selected"]에 들어온다. (1.68에서 확인)
    selected = st.session_state[key].get("selected")
    if selected is not None:
        on_pick(int(selected))


def render_model_search(
    models: pd.DataFrame,
    *,
    key: str = COMPONENT_KEY,
    box_key: str = BOX_KEY,
    on_pick: Callable[[int], None] | None = None,
    in_use: Iterable[int] = (),
    align: str = ALIGN_CENTER,
    open_on: str | None = None,
) -> None:
    """검색창과 결과 목록을 그린다. 고르면 on_pick이 불리고 페이지가 다시 그려진다.

    Args:
        models: repository.get_search_models()의 결과(판매 순위 순서).
        key: 컴포넌트 키. 페이지마다 다르게 준다.
        box_key: 검색창을 감싸는 상자 키(style.css가 결과 목록을 위로 띄울 때 쓴다).
        on_pick: 고른 모델 코드를 받는 함수. None이면 3페이지 동작(SELECTED_MODEL_KEY 저장).
        in_use: 결과 목록에 '비교 중'으로 표시할 모델 코드들. (5페이지용)
        align: 검색창 정렬. ALIGN_CENTER(3페이지) 또는 ALIGN_LEFT(5페이지).
        open_on: 누르면 순위 목록을 펼칠 요소의 CSS 선택자. (5페이지 빈 칸 +) None이면 기능 꺼짐.

    Returns:
        None
    """
    mount = _register_component()
    pick = on_pick or _select_detail_model
    data = {
        "models": _to_payload(models),
        "placeholder": PLACEHOLDER,
        "inUse": [int(code) for code in in_use],  # NOTE: JS가 이 코드들에 '비교 중' 표시를 붙인다.
        "align": align,
        "openOn": open_on,  # NOTE: JS가 이 선택자에 맞는 요소의 클릭·Enter를 받아 순위 목록을 연다.
    }
    # NOTE: 콜백은 페이지를 다시 그리기 전에 실행된다. 그래서 아래 영역이 바로 새 값으로 그려진다.
    with st.container(key=box_key):
        mount(key=key, data=data, on_selected_change=lambda: _on_select(key, pick))

# views/tab3.py
"""
역할: 3페이지(탭3) 차량 정보. 위쪽 검색창으로 모델을 찾고, 아래에 사진(왼쪽)과 정보(오른쪽)를 보여준다.
      2페이지에서 차량을 누르면 그 모델 코드(SELECTED_MODEL_KEY)로 이 페이지가 열린다.
누가 부르나: app.py의 st.navigation
DB가 바뀌면 고칠 곳: 없음 (data/repository.py의 get_…() 함수만 부른다)
"""
import streamlit as st

from config.navigation import SELECTED_MODEL_KEY
from data.repository import get_model_detail, get_search_models
from ui.model_detail import render_empty_state, render_model_detail
from ui.model_search import render_model_search

EMPTY_MESSAGE: str = "위에서 브랜드나 모델명을 검색하거나, 2페이지 순위에서 차량을 누르세요."
NOT_FOUND_MESSAGE: str = "선택한 모델의 정보를 찾지 못했습니다. 위에서 다시 검색해 주세요."


def render() -> None:
    """3페이지를 그린다. (영역 1 왼쪽 탭은 app.py가 공통으로 그린다)

    Args:
        없음

    Returns:
        None
    """
    # NOTE: style.css가 3페이지에만 윗여백 등을 맞추도록 표시용 빈 태그를 둔다.
    st.markdown('<span class="model-page"></span>', unsafe_allow_html=True)

    # ── 2·3. 검색창 + 결과 목록 ──
    # NOTE: 고르면 콜백이 SELECTED_MODEL_KEY를 바꾸므로, 아래에서 읽는 값은 항상 최신이다.
    render_model_search(get_search_models())

    # ── 4·5. 차량 사진 + 정보 / 6. 고른 모델이 없을 때 ──
    model_code = st.session_state.get(SELECTED_MODEL_KEY)
    if model_code is None:
        render_empty_state(EMPTY_MESSAGE)
        return
    detail = get_model_detail(int(model_code))
    if detail is None:
        render_empty_state(NOT_FOUND_MESSAGE)
        return
    render_model_detail(detail)


render()

# views/tab3.py
"""
역할: 탭3 페이지 자리 표시. 실제 페이지가 정해지면 이 파일을 교체한다.
누가 부르나: app.py의 st.navigation
DB가 바뀌면 고칠 곳: 없음 (데이터가 필요하면 data/repository.py의 get_…() 함수만 부른다)
"""
import streamlit as st

from config.navigation import SELECTED_MODEL_KEY


def render() -> None:
    """탭3 자리 표시 화면을 그린다.

    Args:
        없음

    Returns:
        None
    """
    # TODO: 탭3 실제 화면으로 교체
    st.header("탭3")
    st.caption("준비 중인 페이지입니다.")
    # NOTE: 2페이지에서 넘어온 모델 코드 확인용. 3페이지를 만들 때 이 값으로 차량 정보를 조회한다.
    model_code = st.session_state.get(SELECTED_MODEL_KEY)
    if model_code is not None:
        st.caption(f"2페이지에서 선택한 모델 코드: {model_code}")


render()

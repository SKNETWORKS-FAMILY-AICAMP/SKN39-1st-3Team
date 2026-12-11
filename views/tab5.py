# views/tab5.py
"""
역할: 탭5 페이지 자리 표시. 실제 페이지가 정해지면 이 파일을 교체한다.
누가 부르나: app.py의 st.navigation
DB가 바뀌면 고칠 곳: 없음 (데이터가 필요하면 data/repository.py의 get_…() 함수만 부른다)
"""
import streamlit as st


def render() -> None:
    """탭5 자리 표시 화면을 그린다.

    Args:
        없음

    Returns:
        None
    """
    # TODO: 탭5 실제 화면으로 교체
    st.header("탭5")
    st.caption("준비 중인 페이지입니다.")


render()

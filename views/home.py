# views/home.py
"""
역할: 메인 페이지(탭1). 제목·부제목·자동차 이미지를 보여준다.
누가 부르나: app.py의 st.navigation (기본 페이지)
DB가 바뀌면 고칠 곳: 없음 (DB 데이터를 쓰지 않는다)
"""
from settings import HOME_IMAGE_ALT, HOME_IMAGE_URL, HOME_SUBTITLE, HOME_TITLE
from ui.hero import render_hero


def render() -> None:
    """메인 페이지를 그린다. (영역 1 왼쪽 탭은 app.py가 공통으로 그린다)

    Args:
        없음

    Returns:
        None
    """
    # ── 2~4. 제목 · 부제목 · 자동차 이미지 ──
    render_hero(HOME_TITLE, HOME_SUBTITLE, HOME_IMAGE_URL, HOME_IMAGE_ALT)


render()

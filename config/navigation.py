# config/navigation.py
"""
역할: 왼쪽 탭(레일)에 보일 페이지 5개의 파일·이름·아이콘·주소를 정의한다.
누가 부르나: app.py
DB가 바뀌면 고칠 곳: 없음
"""
from typing import TypedDict


class NavItem(TypedDict):
    """왼쪽 탭 한 칸의 정보."""

    key: str  # 주소(url_path)와 CSS 키에 쓰는 영어 이름
    file: str  # 페이지 파일 경로
    label: str  # 아이콘 아래 글자
    icon: str  # Material 아이콘


# NOTE: 첫 번째 항목이 기본(메인) 페이지다. 순서가 곧 탭 순서다.
# DESIGN: 아이콘은 Streamlit 기본 Material Symbols(Rounded) 이름이다. 선택된 탭은 style.css에서 채운 모양으로 바뀐다.
NAV_ITEMS: list[NavItem] = [
    {"key": "home", "file": "views/home.py", "label": "차추천", "icon": ":material/recommend:"},
    {"key": "tab2", "file": "views/tab2.py", "label": "랭킹", "icon": ":material/leaderboard:"},
    {"key": "tab3", "file": "views/tab3.py", "label": "차 정보", "icon": ":material/directions_car:"},
    {"key": "tab4", "file": "views/tab4.py", "label": "FAQ", "icon": ":material/help:"},
    {"key": "tab5", "file": "views/tab5.py", "label": "차량 비교", "icon": ":material/compare_arrows:"},
]

# ── 페이지 간 전달 값 ──
# NOTE: 2페이지에서 차량을 누르면 이 session_state 키에 모델 코드를 넣고 3페이지로 이동한다.
SELECTED_MODEL_KEY: str = "selected_model_code"
MODEL_DETAIL_PAGE: str = "views/tab3.py"

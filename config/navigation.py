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
# TODO: 탭2~5 이름·파일은 페이지가 정해지면 바꾼다.
NAV_ITEMS: list[NavItem] = [
    {"key": "home", "file": "views/home.py", "label": "탭1", "icon": ":material/home:"},
    {"key": "tab2", "file": "views/tab2.py", "label": "탭2", "icon": ":material/search:"},
    {"key": "tab3", "file": "views/tab3.py", "label": "탭3", "icon": ":material/settings:"},
    {"key": "tab4", "file": "views/tab4.py", "label": "탭4", "icon": ":material/favorite:"},
    {"key": "tab5", "file": "views/tab5.py", "label": "탭5", "icon": ":material/person:"},
]

# ── 페이지 간 전달 값 ──
# NOTE: 2페이지에서 차량을 누르면 이 session_state 키에 모델 코드를 넣고 3페이지로 이동한다.
SELECTED_MODEL_KEY: str = "selected_model_code"
MODEL_DETAIL_PAGE: str = "views/tab3.py"

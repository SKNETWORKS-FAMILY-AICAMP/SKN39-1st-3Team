# config/navigation.py
"""
역할: 왼쪽 탭(레일)에 보일 페이지 5개의 파일·이름·아이콘·주소와, 메인 페이지 기능 카드 3개를 정의한다.
누가 부르나: app.py, ui/home_features.py, ui/podium.py, views/tab3.py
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


# ── 메인 페이지 주요 기능 카드 ──
class HomeFeature(TypedDict):
    """메인 페이지 기능 카드 한 장의 정보."""

    page_key: str  # 누르면 이동할 탭. NAV_ITEMS의 key와 같아야 한다.
    icon: str  # ui/home_features.py의 FEATURE_ICONS 키
    title: str  # 카드 제목
    desc: str  # 카드 설명


# NOTE: 순서가 곧 화면 왼쪽부터의 카드 순서다.
HOME_FEATURES: list[HomeFeature] = [
    {
        "page_key": "tab2",
        "icon": "chart",
        "title": "브랜드별 판매 순위",
        "desc": "연도와 월을 선택해 브랜드별 차량 판매 순위를 확인할 수 있어요.",
    },
    {
        "page_key": "tab3",
        "icon": "search",
        "title": "차량 모델 조회",
        "desc": "관심 있는 차량을 모델명으로 검색해 가격, 연비, 배기량(cc) 등 상세 정보를 확인할 수 있어요.",
    },
    {
        "page_key": "tab5",
        "icon": "compare",
        "title": "차량 나란히 비교",
        "desc": "관심 차량을 최대 3대까지 선택해 모델별 주요 정보를 한 화면에서 비교할 수 있어요.",
    },
]

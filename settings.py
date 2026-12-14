# settings.py
"""
역할: 앱 전역 설정(데이터 소스, 앱 제목, 메인 페이지 문구·이미지 경로)을 모은다.
누가 부르나: app.py, views/home.py
DB가 바뀌면 고칠 곳: 없음 (DB 접속 정보는 담당 팀원의 연동 모듈에서 관리)
"""

# ── 데이터 소스 ──
# NOTE: "mock" 또는 "mysql"만 쓴다. 화면 코드는 data/repository.py를 통해서만 데이터를 받는다.
DATA_SOURCE: str = "mock"

# ── 앱 공통 ──
APP_TITLE: str = "국내 판매량 기준 자동차 랭킹"

# ── 메인 페이지(히어로) — 시안 B 승인본 ──
# NOTE: 경로는 static/ 폴더 기준이다. (.streamlit/config.toml의 enableStaticServing = true 필요)
HOME_LOGO_URL: str = "app/static/images/logo_main.png"  # 금은동 ㅊㅊㅊ + 차추천 자동차 로고(흰색)
HOME_LOGO_ALT: str = "ㅊㅊㅊ 차추천"
# NOTE: 줄바꿈(\n) 위치 그대로 두 줄로 보인다.
HOME_TAGLINE: str = "내게 맞는 차,\n한눈에 찾아보세요."
# TODO: 시안 화면에서 잘라 쓴 임시 배경(남색 + 자동차 사진). 원본 사진을 받으면 같은 이름으로 교체한다.
HOME_IMAGE_URL: str = "app/static/images/hero_bg.jpg"
HOME_IMAGE_ALT: str = "해안 도로를 달리는 은색 SUV"

# ── 메인 페이지(주요 기능 카드) ──
# NOTE: 카드 3개의 문구와 이동할 탭은 config/navigation.py의 HOME_FEATURES에 있다.
HOME_FEATURE_TITLE: str = "차추천 주요 기능"

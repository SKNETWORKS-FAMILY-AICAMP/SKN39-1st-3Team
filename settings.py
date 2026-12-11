# settings.py
"""
역할: 앱 전역 설정(데이터 소스, 앱 제목, 메인 페이지 문구·이미지 URL)을 모은다.
누가 부르나: app.py, views/home.py
DB가 바뀌면 고칠 곳: 없음 (DB 접속 정보는 담당 팀원의 연동 모듈에서 관리)
"""

# ── 데이터 소스 ──
# NOTE: "mock" 또는 "mysql"만 쓴다. 화면 코드는 data/repository.py를 통해서만 데이터를 받는다.
DATA_SOURCE: str = "mock"

# ── 앱 공통 ──
APP_TITLE: str = "국내 판매량 기준 자동차 랭킹"

# ── 메인 페이지(히어로) ──
HOME_TITLE: str = "大大大"  # TODO: 실제 서비스 제목으로 교체
HOME_SUBTITLE: str = "부제목"  # TODO: 실제 부제목으로 교체
HOME_IMAGE_URL: str = ""  # TODO: 자동차 사진 URL (비워 두면 자리 표시 상자가 보인다)
HOME_IMAGE_ALT: str = "메인 자동차 이미지"

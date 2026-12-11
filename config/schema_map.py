# config/schema_map.py
"""
역할: DB(및 mock CSV)의 테이블·컬럼명을 화면에서 쓰는 표준 이름과 연결한다.
누가 부르나: data/repository.py
DB가 바뀌면 고칠 곳: 이 파일만 고친다. (views/, ui/는 표준 이름만 쓰므로 그대로 둔다)
"""

# ── 1. 표준 이름 ──
# NOTE: 화면이 받는 판매 실적 표의 컬럼 순서. 아래 SALES_COLUMNS의 키와 같다.
#   year, month, model_code, model_name, brand_name, image_url, sales

# ── 2. MySQL 테이블 ──
# TODO(DB): 테이블 이름이 바뀌면 여기만 고친다. (sql/01_ERD.sql 기준)
SALES_TABLE: str = "ranking"
MODEL_TABLE: str = "vehicle_model"
BRAND_TABLE: str = "brand"

# NOTE: 조인 키. ranking ↔ vehicle_model, vehicle_model ↔ brand
MODEL_KEY: str = "vehicle_model_code"
BRAND_KEY: str = "brand_code"

# ── 3. MySQL 컬럼 → 표준 이름 ──
# 표준 이름: (테이블, DB 컬럼)
SALES_COLUMNS: dict[str, tuple[str, str]] = {
    "year": (SALES_TABLE, "year"),
    "month": (SALES_TABLE, "month"),
    "model_code": (SALES_TABLE, "vehicle_model_code"),
    "model_name": (MODEL_TABLE, "vehicle_model_name"),
    "brand_name": (BRAND_TABLE, "brand_name"),
    "image_url": (MODEL_TABLE, "vehicle_image"),
    # NOTE: sales_qty는 DB에서 VARCHAR라 repository에서 숫자로 바꾼다.
    "sales": (SALES_TABLE, "sales_qty"),
}

# ── 4. mock CSV (settings.DATA_SOURCE = "mock") ──
# NOTE: data/ 폴더의 원본 CSV. DB 적재 스크립트(docs/import_csv.py)와 같은 파일이다.
MOCK_SALES_FILE: str = "판매실적_차량정보.csv"
MOCK_COLUMNS: dict[str, str] = {
    "year": "기준 년도",
    "month": "기준 월",
    "source_code": "모델 번호",
    "model_name": "모델명",
    "brand_name": "브랜드",
    "brand_source_code": "브랜드 코드",
    "image_url": "이미지 URL",
    "sales": "판매 수량",
}

# ── 5. 순위에서 뺄 데이터 ──
# NOTE: 실제 차 한 대가 아닌 행들이다. (2페이지 기획 확인 사항)
#   DB에 이 행들을 구분하는 컬럼이 없어서 이름으로 뺀다.
# TODO(DB): 구분 컬럼(예: 집계 여부)이 생기면 이름 목록 대신 그 컬럼으로 바꾼다.
UNKNOWN_BRAND: str = "미상"
EXCLUDED_BRANDS: tuple[str, ...] = (UNKNOWN_BRAND,)
EXCLUDED_MODEL_NAMES: tuple[str, ...] = (
    "버스/트럭 (현대)",
    "버스 (기아)",
    "버스/특수 (기아)",
)

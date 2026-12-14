# config/schema_map.py
"""
역할: DB(및 mock CSV)의 테이블·컬럼명을 화면에서 쓰는 표준 이름과 연결한다.
누가 부르나: data/repository.py
DB가 바뀌면 고칠 곳: 이 파일만 고친다. (views/, ui/는 표준 이름만 쓰므로 그대로 둔다)
"""

# ── 1. 표준 이름 ──
# NOTE: 화면이 받는 판매 실적 표의 컬럼 순서. 아래 SALES_COLUMNS의 키와 같다.
#   year, month, model_code, model_name, brand_name, image_url, sales
# NOTE: 화면이 받는 차량 정보(3페이지)의 컬럼 순서. 아래 MODEL_COLUMNS의 키와 같다.
#   model_code, model_name, brand_name, segment_name, min_price, max_price,
#   fuel_type, fuel_efficiency, min_cc, max_cc, image_url
# NOTE: 화면이 받는 FAQ(4페이지)의 컬럼 순서. 아래 FAQ_COLUMNS의 키에서 category_path를 나눈 것이다.
#   faq_code, brand_name, category, sub_category, title, answer

# ── 2. MySQL 테이블 ──
# TODO(DB): 테이블 이름이 바뀌면 여기만 고친다. (sql/01_ERD.sql 기준)
SALES_TABLE: str = "ranking"
MODEL_TABLE: str = "vehicle_model"
BRAND_TABLE: str = "brand"
SEGMENT_TABLE: str = "segment"

# NOTE: 조인 키. ranking ↔ vehicle_model, vehicle_model ↔ brand, vehicle_model ↔ segment
MODEL_KEY: str = "vehicle_model_code"
BRAND_KEY: str = "brand_code"
SEGMENT_KEY: str = "segment_code"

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

# NOTE: 3페이지 차량 정보. 가격 단위는 만원, 배기량 단위는 cc.
MODEL_COLUMNS: dict[str, tuple[str, str]] = {
    "model_code": (MODEL_TABLE, "vehicle_model_code"),
    "model_name": (MODEL_TABLE, "vehicle_model_name"),
    "brand_name": (BRAND_TABLE, "brand_name"),
    "segment_name": (SEGMENT_TABLE, "segment_name"),
    "min_price": (MODEL_TABLE, "min_price"),
    "max_price": (MODEL_TABLE, "max_price"),
    # NOTE: '엔진' 원본 값이 연료 종류 목록이다. 예: "가솔린, 가솔린+전기, 디젤"
    "fuel_type": (MODEL_TABLE, "fuel_type"),
    # NOTE: DB 컬럼명이 fuel_effciency(철자 그대로)다. 표준 이름은 바른 철자를 쓴다.
    "fuel_efficiency": (MODEL_TABLE, "fuel_effciency"),
    "min_cc": (MODEL_TABLE, "min_cc"),
    "max_cc": (MODEL_TABLE, "max_cc"),
    "image_url": (MODEL_TABLE, "vehicle_image"),
}

# ── 4. mock CSV (settings.DATA_SOURCE = "mock") ──
# NOTE: data/ 폴더의 원본 CSV. DB 적재 스크립트(docs/import_csv.py)와 같은 파일이다.
#       판매 실적과 차량 정보가 한 파일에 같이 들어 있다.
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
    # ── 3페이지 차량 정보 ──
    "segment_name": "차종",
    "min_price": "가격최소(만원)",
    "max_price": "가격최대(만원)",
    "fuel_type": "엔진",
    "fuel_efficiency": "연비",
    "min_cc": "CC최소",
    "max_cc": "CC최대",
}

# ── 5. 순위에서 뺄 데이터 ──
# NOTE: 실제 차 한 대가 아닌 행들이다. (2페이지 기획 확인 사항) 3페이지 검색에서도 뺀다.
#   DB에 이 행들을 구분하는 컬럼이 없어서 이름으로 뺀다.
# TODO(DB): 구분 컬럼(예: 집계 여부)이 생기면 이름 목록 대신 그 컬럼으로 바꾼다.
UNKNOWN_BRAND: str = "미상"
EXCLUDED_BRANDS: tuple[str, ...] = (UNKNOWN_BRAND,)
EXCLUDED_MODEL_NAMES: tuple[str, ...] = (
    "버스/트럭 (현대)",
    "버스 (기아)",
    "버스/특수 (기아)",
)

# ── 6. 4페이지 FAQ ──
# TODO(DB): FAQ 테이블·컬럼 이름이 바뀌면 여기만 고친다. (docs/import_csv.py의 TABLE_COLUMNS["faq"] 기준)
FAQ_TABLE: str = "faq"

# NOTE: faq ↔ brand는 BRAND_KEY(brand_code)로 조인한다.
FAQ_COLUMNS: dict[str, tuple[str, str]] = {
    "faq_code": (FAQ_TABLE, "faq_code"),
    "brand_name": (BRAND_TABLE, "brand_name"),
    # NOTE: DB 컬럼명이 catregory(철자 그대로)다. 값은 "대분류 > 소분류" 한 칸이다.
    "category_path": (FAQ_TABLE, "catregory"),
    "title": (FAQ_TABLE, "title"),
    "answer": (FAQ_TABLE, "description"),
}
# NOTE: import_csv.py가 대분류와 소분류를 이 글자로 이어 붙여 저장한다. repository가 다시 나눈다.
FAQ_CATEGORY_SEPARATOR: str = " > "

# NOTE: mock CSV. FAQ 순번(1부터)이 DB의 faq_code와 같다. (import_csv.py가 같은 순서로 번호를 매긴다)
MOCK_FAQ_FILE: str = "FAQ_info.csv"
MOCK_FAQ_COLUMNS: dict[str, str] = {
    "brand_name": "브랜드",
    "category": "대분류",
    "sub_category": "소분류",
    "title": "제목",
    "answer": "디스크립션",
}
# NOTE: FAQ CSV의 브랜드명을 판매 실적의 브랜드명으로 맞춘다. (import_csv.py와 같은 별칭)
FAQ_BRAND_ALIASES: dict[str, str] = {"현대자동차": "현대", "기아자동차": "기아"}

"""두 원본 CSV를 car_comparison_rev의 기존 ERD 테이블에 적재한다."""

import argparse
import csv
from getpass import getpass
from pathlib import Path

import mysql.connector


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DATABASE = "car_comparison_rev"
UNKNOWN_BRAND = "미상"
UNKNOWN_SEGMENT = "미분류"

# ERD SQL에 정의된 실제 컬럼명과 외래 키 순서를 사용한다.
TABLE_COLUMNS = {
    "brand": ("brand_code", "brand_name", "brand_from"),
    "segment": ("segment_code", "segment_name"),
    "vehicle_model": (
        "vehicle_model_code", "vehicle_model_name", "min_price", "max_price",
        "fuel_type", "fuel_effciency", "min_cc", "max_cc", "vehicle_image",
        "brand_code", "segment_code",
    ),
    "ranking": ("year", "month", "vehicle_model_code", "sales_qty"),
    "faq": ("faq_code", "catregory", "title", "description", "brand_code"),
}


def read_csv(filename):
    # BOM을 허용하고 따옴표 안의 쉼표와 줄바꿈을 CSV 규칙에 따라 읽는다.
    with (DATA_DIR / filename).open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def optional_int(value):
    # 배기량이나 가격이 원본에 없으면 정보가 없다는 의미로 NULL을 저장한다.
    return int(value) if value else None


def build_rows():
    sales = read_csv("판매실적_차량정보.csv")
    faq = read_csv("FAQ_info.csv")

    # 브랜드명이 있는 행에서 원본 브랜드 코드와 국산/수입 구분을 먼저 수집한다.
    brand_by_source_code = {}
    origin_by_brand = {UNKNOWN_BRAND: "미"}
    origin_codes = {"국산": "N", "수입": "Y"}
    for row in sales:
        brand = row["브랜드"]
        if brand and row["브랜드 코드"]:
            brand_by_source_code[row["브랜드 코드"]] = brand
        if brand and row["브랜드 구분"]:
            origin_by_brand[brand] = origin_codes[row["브랜드 구분"]]

    # CSV에 처음 등장한 순서대로 각 종류의 코드에 1부터 번호를 부여한다.
    # ERD의 코드는 INT이므로 앞자리 0은 조회 시 LPAD로 표시한다.
    brand_codes = {}
    segment_codes = {}
    model_codes = {}
    models = {}
    rankings = {}
    for row in sales:
        source_model_code = row["모델 번호"]
        model_name = row["모델명"] or None
        brand = row["브랜드"]
        if not brand:
            source_brand_code = row["브랜드 코드"]
            # 원본의 7자리 집계 모델 번호는 브랜드 코드 3자리와 9999를 결합한다.
            if not source_brand_code and len(source_model_code) == 7 and source_model_code.endswith("9999"):
                source_brand_code = source_model_code[:3]
            brand = brand_by_source_code.get(source_brand_code, UNKNOWN_BRAND)
        brand_code = brand_codes.setdefault(brand, len(brand_codes) + 1)
        segment = row["차종"] or UNKNOWN_SEGMENT
        segment_code = segment_codes.setdefault(segment, len(segment_codes) + 1)

        # 원본 번호가 같아도 모델명이 다르면 별도 모델로 관리한다.
        model_key = (brand, source_model_code, model_name)
        model_code = model_codes.setdefault(model_key, len(model_codes) + 1)
        model = (
            model_code, model_name,
            optional_int(row["가격최소(만원)"]), optional_int(row["가격최대(만원)"]),
            row["엔진"] or None, row["연비"] or None,
            optional_int(row["CC최소"]), optional_int(row["CC최대"]),
            row["이미지 URL"] or None, brand_code, segment_code,
        )
        if models.setdefault(model_code, model) != model:
            raise ValueError(f"모델 {model_key!r}의 제원 또는 분류가 원본에서 일치하지 않습니다.")

        # 판매 실적은 연도, 월, 새 모델 코드로 연결한다. 판매 수량은 ERD의 VARCHAR에 맞춰 보존한다.
        period = (int(row["기준 년도"]), int(row["기준 월"]), model_code)
        if period in rankings:
            raise ValueError(f"중복 판매 실적 키 {period}")
        rankings[period] = (*period, row["판매 수량"] or None)

    # FAQ 브랜드 별칭은 판매 실적과 같은 브랜드 코드를 가리킨다.
    aliases = {"현대자동차": "현대", "기아자동차": "기아"}
    faqs = []
    for faq_code, row in enumerate(faq, start=1):
        name = row["브랜드"]
        brand = aliases.get(name, name)
        # 소분류가 비어 있으면 대분류만 기록한다. 제목과 답변의 원문은 그대로 유지한다.
        categories = [" ".join(row[key].split()) for key in ("대분류", "소분류")]
        category = " > ".join(filter(None, categories))
        faqs.append((faq_code, category or None, row["제목"], row["디스크립션"], brand_codes[brand]))

    if len(brand_codes) > 99 or len(segment_codes) > 999 or len(model_codes) > 9999:
        raise ValueError("새 코드가 지정된 자릿수 범위를 초과합니다.")

    return {
        "brand": [(code, name, origin_by_brand.get(name, "미")) for name, code in brand_codes.items()],
        "segment": [(code, name) for name, code in segment_codes.items()],
        "vehicle_model": list(models.values()),
        "ranking": list(rankings.values()),
        "faq": faqs,
    }


def read_tables(cursor):
    stored = {}
    for table, columns in TABLE_COLUMNS.items():
        column_list = ", ".join(f"`{column}`" for column in columns)
        cursor.execute(f"SELECT {column_list} FROM `{table}`")
        stored[table] = set(cursor.fetchall())
    return stored


def import_rows(connection, rows):
    expected = {table: set(records) for table, records in rows.items()}
    connection.start_transaction()
    try:
        with connection.cursor() as cursor:
            stored = read_tables(cursor)
            # 같은 CSV를 다시 실행할 때는 이미 검증된 데이터에 중복 삽입하지 않는다.
            if stored == expected:
                connection.rollback()
                return "이미 적재됨"
            if any(stored.values()):
                raise ValueError("대상 테이블에 기존 데이터가 있어 적재를 중단했습니다.")

            # 부모 테이블부터 입력하고 500행씩 묶어 전송한다. 값은 매개변수로 전달한다.
            for table, columns in TABLE_COLUMNS.items():
                column_list = ", ".join(f"`{column}`" for column in columns)
                placeholders = ", ".join(["%s"] * len(columns))
                statement = f"INSERT INTO `{table}` ({column_list}) VALUES ({placeholders})"
                records = rows[table]
                for start in range(0, len(records), 500):
                    cursor.executemany(statement, records[start:start + 500])

            # 원문, 코드, 건수가 실제 저장된 값과 모두 일치해야 반영한다.
            if read_tables(cursor) != expected:
                raise ValueError("적재 결과가 원본에서 변환한 데이터와 일치하지 않습니다.")
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    return "적재 완료"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1", help="MySQL 서버 주소")
    parser.add_argument("--port", type=int, default=3306, help="MySQL 접속 포트")
    parser.add_argument("--user", default="skn_ai", help="MySQL 계정 (기본값: skn_ai)")
    args = parser.parse_args()

    try:
        rows = build_rows()
        with mysql.connector.connect(
            host=args.host, port=args.port, user=args.user,
            password=getpass(f"MySQL 비밀번호 ({args.user}@{args.host}): "),
            database=DATABASE, charset="utf8mb4",
        ) as connection:
            status = import_rows(connection, rows)
    except (OSError, ValueError, KeyError, mysql.connector.Error) as error:
        parser.exit(1, f"적재 실패: {error}\n")

    counts = ", ".join(f"{table} {len(records):,}건" for table, records in rows.items())
    print(f"{status} ({counts})")


if __name__ == "__main__":
    main()

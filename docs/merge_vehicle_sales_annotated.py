"""월별 판매실적에 모델별 차량정보를 연결한다."""

# csv는 두 입력 파일에서 행을 읽고, 병합 결과를 CSV 형식에 맞춰 쓴다.
import csv
# Path로 이 스크립트가 있는 폴더와 그 안의 입력·출력 파일 경로를 만든다.
from pathlib import Path
# NamedTemporaryFile로 결과 파일과 같은 폴더에 임시 파일을 만든다.
from tempfile import NamedTemporaryFile

SAVE_FOLDER = Path(r"C:\SKN_AI_39\SKN39-1st-3Team\data")
# FOLDER = Path(__file__).resolve().parent
SALES_INPUT = SAVE_FOLDER / "판매실적_월별.csv"
VEHICLE_INPUT = SAVE_FOLDER / "차량정보.csv"
OUTPUT = SAVE_FOLDER / "판매실적_차량정보.csv"
# 판매실적의 '모델 번호'와 차량정보의 '모델코드'가 같은 값을 가리킨다.
SALES_KEY = "모델 번호"
VEHICLE_KEY = "모델코드"
BRAND_COLUMNS = ("브랜드 코드", "브랜드")
# 판매 CSV는 브랜드 열이 없는 6열 형식도 읽으므로, 필요한 판매 열만 확인한다.
SALES_COLUMNS = (
    "기준 년도", "기준 월", SALES_KEY, "모델명", "판매 수량", "이미지 URL",
)
# 차량정보에서 가져온 이 열들을 기존 판매 열 뒤에 붙인다.
VEHICLE_COLUMNS = (
    "브랜드 구분", "차종", "엔진", "CC최소", "CC최대",
    "가격최소(만원)", "가격최대(만원)", "연비",
)
# 왼쪽은 결과의 판매 열 이름, 오른쪽은 값을 가져올 차량정보의 열 이름이다.
PREFERRED_VEHICLE_FIELDS = (
    ("브랜드 코드", "브랜드코드"), ("브랜드", "브랜드"), ("이미지 URL", "이미지 URL"),
)


def read_csv(path, required_columns):
    # utf-8-sig로 열면 UTF-8 파일 앞의 BOM을 건너뛰고 헤더부터 읽을 수 있다.
    # newline=""으로 CSV 개행 처리를 csv 모듈에 맡긴다.
    with path.open(encoding="utf-8-sig", newline="") as file:
        # DictReader는 첫 줄을 헤더로 사용해 각 행을 열 이름과 값의 딕셔너리로 읽는다.
        reader = csv.DictReader(file)
        columns = reader.fieldnames or []
        # 필수 열과 중복 헤더를 검사한다. 문제가 있으면 출력 파일을 쓰기 전에 중단한다.
        missing = [column for column in required_columns if column not in columns]
        if missing:
            raise ValueError(f"{path.name}에 필요한 열이 없습니다. {', '.join(missing)}")
        if len(columns) != len(set(columns)):
            raise ValueError(f"{path.name}의 헤더에 중복된 열 이름이 있습니다.")
        rows = list(reader)
    # 머리글보다 셀이 많거나 적으면 DictReader가 None을 남긴다. 이런 행이 있으면 병합을 중단한다.
    if any(None in row or None in row.values() for row in rows):
        raise ValueError(f"{path.name}에 헤더와 열 개수가 다른 행이 있습니다.")
    return columns, rows


def write_csv(path, columns, rows):
    temporary = None
    try:
        # 결과는 UTF-8 BOM으로 저장한다. 엑셀에서 한글 인코딩을 알아보는 데 도움이 된다.
        with NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8-sig", newline="", delete=False) as file:
            temporary = Path(file.name)
            # fieldnames에 전달한 열 순서대로 헤더와 행을 쓴다.
            writer = csv.DictWriter(file, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)
        # 임시 파일을 모두 쓰고 닫은 뒤 결과 경로와 한 번에 교체해, 쓰는 중 끊겨도 기존 결과를 보존한다.
        temporary.replace(path)
    finally:
        if temporary is not None:
            # 실패로 임시 파일이 남아 있으면 정리한다. 성공한 경우에는 교체로 이미 사라져 있다.
            temporary.unlink(missing_ok=True)


def main():
    sales_columns, sales = read_csv(SALES_INPUT, SALES_COLUMNS)
    _, vehicles = read_csv(VEHICLE_INPUT, (VEHICLE_KEY,))
    # 차량정보를 모델코드별로 색인해 판매 행을 처리할 때 해당 차량을 바로 찾는다.
    vehicle_by_code = {}
    for vehicle in vehicles:
        # 모델 번호는 문자열로 유지한다. 키의 앞뒤 공백만 없애므로 앞자리 0이 있는 번호도 그대로 구분한다.
        code = vehicle[VEHICLE_KEY].strip()
        if code:
            # 같은 모델코드가 여러 번 나와도 처음 나온 차량정보를 사용한다.
            # setdefault는 이 코드가 딕셔너리에 들어 있지 않을 때만 현재 행을 추가한다.
            vehicle_by_code.setdefault(code, vehicle)

    merged = []
    matched = 0
    # 왼쪽 병합은 판매실적을 기준으로 한 행씩 차량정보를 붙인다. 같은 모델이 여러 달에 나왔어도 달마다의 판매 행이 남는다.
    for sale in sales:
        # 판매 원본 행을 복사한 뒤 병합 결과에 들어갈 값만 바꾼다.
        row = sale.copy()
        # 새 판매 CSV에 없는 브랜드 칸을 만들고, 이전 판매 CSV에 이미 있는 값은 그대로 둔다.
        for column in BRAND_COLUMNS:
            row.setdefault(column, "")
        vehicle = vehicle_by_code.get(sale[SALES_KEY].strip())
        if vehicle is not None:
            matched += 1
            # 브랜드 코드·브랜드·이미지 주소에 차량정보 값이 있을 때 그 값을 사용한다. 공란이면 판매실적의 값이 남는다.
            for sale_field, vehicle_field in PREFERRED_VEHICLE_FIELDS:
                value = vehicle.get(vehicle_field, "")
                if value.strip():
                    row[sale_field] = value
            # 판매 당시 모델명을 우선한다. 판매실적의 모델명이 비었을 때 차량정보의 이름을 채운다.
            if not row["모델명"].strip() and vehicle.get("모델명", "").strip():
                row["모델명"] = vehicle["모델명"]
        # 차량정보를 찾지 못한 판매 행도 그대로 남겨서 월별 판매량을 유지한다.
        # 차량정보가 없으면 빈 딕셔너리에서 값을 찾게 되어 추가 제원 칸이 공란으로 남는다.
        row.update({column: (vehicle or {}).get(column, "") for column in VEHICLE_COLUMNS})
        merged.append(row)

    # 빠진 브랜드 열은 기준 월 다음에 넣고, 차량 제원은 끝에 이어 붙인다.
    output_columns = sales_columns.copy()
    for index, column in enumerate(BRAND_COLUMNS, start=2):
        if column not in output_columns:
            output_columns.insert(index, column)
    output_columns.extend(column for column in VEHICLE_COLUMNS if column not in output_columns)
    write_csv(OUTPUT, output_columns, merged)
    # 매칭은 차량정보가 붙은 판매 행 수다. 미매칭은 전체 판매 행 수에서 그 수를 빼서 계산한다.
    print(f"{OUTPUT} | 전체 {len(sales):,}행 · 매칭 {matched:,}행 · 미매칭 {len(sales) - matched:,}행")


# 이 파일을 직접 실행할 때 병합 함수 main()을 호출한다.
if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, csv.Error) as error:
        raise SystemExit(f"병합 중단. {error}") from error

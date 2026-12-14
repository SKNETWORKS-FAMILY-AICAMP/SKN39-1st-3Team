"""판매실적의 모델 번호로 다나와 차량 종합정보를 수집한다."""

# argparse로 실행할 때 받은 모델 번호와 출력 경로 옵션을 읽는다.
import argparse
# csv로 판매실적을 읽고, 열 이름과 차량정보 행을 CSV 형식에 맞춰 쓴다.
import csv
# re의 정규식은 모델 번호와 가격·배기량 같은 일정한 문자열 형식을 찾는다.
import re
# time.sleep(...)으로 페이지와 재시도 요청 사이의 간격을 둔다.
import time
# unicodedata.normalize(...)로 숫자와 단위 표기를 정리한 뒤 범위를 찾는다.
import unicodedata
# Path로 스크립트 옆의 입력·출력 경로를 만들고 파일을 연다.
from pathlib import Path
# NamedTemporaryFile로 결과 CSV와 같은 폴더에 임시 파일을 만든다.
from tempfile import NamedTemporaryFile
# urljoin은 상대 이미지 경로를 절대 URL로 바꾼다. urlsplit은 URL의 프로토콜과 호스트를 확인할 때 쓴다.
from urllib.parse import urljoin, urlsplit

# requests.get(...)으로 다나와 모델 정보 페이지의 HTML을 가져온다.
import requests
# BeautifulSoup으로 HTML을 해석하고, 제목과 소개 영역의 태그를 찾는다.
from bs4 import BeautifulSoup


SAVE_FOLDER = Path(r"C:\SKN_AI_39\SKN39-1st-3Team\data")
# FOLDER = Path(__file__).resolve().parent
MONTHLY_SALES_INPUT = SAVE_FOLDER / "판매실적_월별.csv"
SALES_INPUT = SAVE_FOLDER / "판매실적.csv"
OUTPUT = SAVE_FOLDER / "차량정보.csv"
BASE_URL = "https://auto.danawa.com"
# 이전 CSV의 열 순서를 유지한다. 이미지 URL 다음에 브랜드 구분을 붙인다.
LEGACY_COLUMNS = [
    "모델코드", "브랜드코드", "브랜드", "모델명", "차종", "엔진",
    "CC최소", "CC최대", "가격최소(만원)", "가격최대(만원)", "연비",
]
IMAGE_COLUMN = "이미지 URL"
IMAGE_COLUMNS = LEGACY_COLUMNS + [IMAGE_COLUMN]
CSV_COLUMNS = IMAGE_COLUMNS + ["브랜드 구분"]
IMAGE_INDEX = len(LEGACY_COLUMNS)
MODEL_CODE = re.compile(r"[0-9]+")
BRAND_LINK = re.compile(r"^(?:https://auto\.danawa\.com)?/auto/brand\?Brand=([0-9]+)(?:&|$)")
NUMBER = r"(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)"
# 숫자는 하나만 나올 수도 있고 1,580~1,999처럼 범위로 나올 수도 있다. 끝의 ?는 두 번째 숫자 부분이 선택이라는 뜻이다.
NUMBER_RANGE = rf"({NUMBER})(?:\s*[~∼–-]\s*({NUMBER}))?"
# 가격은 문자열 시작부터 만 원 표기까지 읽고, 배기량은 같은 숫자 범위 뒤에 cc가 붙는지 확인한다.
PRICE = re.compile(rf"^{NUMBER_RANGE}\s*만\s*원")
CAPACITY = re.compile(rf"{NUMBER_RANGE}\s*cc", re.IGNORECASE)
ECONOMY = re.compile(r"^복합\s*(?:연비|전비)")


# 이미지는 웹 주소만 보관한다. 경로를 이어 붙인 뒤 HTTP 또는 HTTPS 주소인지 확인한다.
def absolute_image_url(source):
    if not source.strip():
        return ""
    try:
        url = urljoin(f"{BASE_URL}/auto/model", source.strip())
        parts = urlsplit(url)
    except ValueError:
        return ""
    return url if parts.scheme in {"http", "https"} and parts.netloc else ""


# 판매실적의 모델 번호를 키로 사용해 여러 월에 나온 같은 모델을 한 번만 조회한다.
# 종합정보에 이미지나 브랜드 코드가 비어 있을 때 판매실적의 값을 참고한다.
def sales_metadata(*, required):
    # 새 월별 파일을 먼저 읽고, 없으면 기존 브랜드별 판매 파일을 읽는다.
    source = MONTHLY_SALES_INPUT if MONTHLY_SALES_INPUT.is_file() else SALES_INPUT
    metadata = {}
    try:
        with source.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            if "모델 번호" not in (reader.fieldnames or []):
                raise ValueError(f"{source.name}에서 '모델 번호' 열을 찾지 못했습니다.")
            for row in reader:
                code = (row.get("모델 번호") or "").strip()
                # 같은 모델의 이미지 또는 브랜드 코드가 비어 있으면 뒤에 등장한 행에서 보강한다.
                if MODEL_CODE.fullmatch(code):
                    image, brand = metadata.get(code, ("", ""))
                    metadata[code] = (
                        image or absolute_image_url(row.get(IMAGE_COLUMN) or ""),
                        brand or (row.get("브랜드 코드") or "").strip(),
                    )
    except (OSError, ValueError, csv.Error):
        # 일괄 수집에는 판매 CSV가 필요하다. 단일 모델을 지정한 경우에는 입력 CSV가 없어도 조회한다.
        if required:
            raise
        return {}
    if required and not metadata:
        raise ValueError(f"{source.name}에서 조회할 모델 번호를 찾지 못했습니다.")
    return metadata


# 이전 형식의 행은 값을 보존한 채 이미지나 브랜드 구분에 필요한 열만 붙인다.
def load_models(output, metadata, brand_groups):
    if not output.exists():
        return {}
    with output.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file)
        columns = next(reader, None)
        if columns not in (LEGACY_COLUMNS, IMAGE_COLUMNS, CSV_COLUMNS):
            raise ValueError(f"{output.name}의 헤더가 예상과 다릅니다.")
        rows = list(reader)
    models = {}
    new_columns = len(CSV_COLUMNS) - len(columns)
    changed = new_columns > 0
    for row in rows:
        if len(row) != len(columns) or not MODEL_CODE.fullmatch(row[0]):
            raise ValueError(f"{output.name}에 모델코드 또는 열 구성이 올바르지 않은 행이 있습니다.")
        row.extend([""] * new_columns)
        image, brand = metadata.get(row[0], ("", ""))
        if not row[IMAGE_INDEX].strip() and image:
            row[IMAGE_INDEX] = image
            changed = True
        # 기존 차량정보의 브랜드 코드가 있을 때는 그 코드를 사용하고, 빈칸이면 판매실적에서 찾는다.
        group = brand_groups.get(row[1].strip() or brand, "미확인")
        if row[-1] != group:
            row[-1] = group
            changed = True
        # 모델코드가 중복될 때는 이미 넣은 첫 행을 사용한다.
        models.setdefault(row[0], row)
    if changed or len(models) < len(rows):
        save_models(output, models.values())
    return models


def save_models(output, rows):
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        # utf-8-sig는 엑셀에서 한글 인코딩을 알아보기 쉽게 BOM을 붙인다. newline은 CSV 개행을 csv.writer에 맡긴다.
        with NamedTemporaryFile(mode="w", dir=output.parent, encoding="utf-8-sig", newline="", delete=False) as file:
            temporary = Path(file.name)
            writer = csv.writer(file)
            writer.writerow(CSV_COLUMNS)
            writer.writerows(rows)
        # 임시 파일을 다 쓰고 닫은 뒤 결과 CSV와 교체해, 쓰기 도중 멈춰도 직전 파일을 보존한다.
        temporary.replace(output)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def fetch_page(url, label):
    # 각 요청 전에 10초 기다린다. 연결 실패와 타임아웃은 첫 시도 뒤 최대 두 번 더 시도한다.
    for attempt in range(3):
        time.sleep(10)
        try:
            response = requests.get(url, timeout=20, allow_redirects=False)
        except (requests.ConnectionError, requests.Timeout):
            if attempt == 2:
                raise
            print(f"{label} | 연결 오류로 10초 뒤 재시도 ({attempt + 1}/2)", flush=True)
            continue
        # 404면 호출한 함수에 페이지가 없다고 알린다. 다른 HTTP 오류는 raise_for_status()에서 예외가 된다.
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return BeautifulSoup(response.content, "html.parser")


def fetch_model(code):
    return fetch_page(f"{BASE_URL}/auto/model?Model={code}", code)


def load_brand_groups():
    # 자동차백과의 '자동차 브랜드' 제목 아래에 있는 국산·수입 그룹을 한 번 읽는다.
    page = fetch_page(f"{BASE_URL}/auto", "자동차 브랜드")
    heading = next(
        (tag for tag in page.find_all("h2") if tag.get_text(" ", strip=True) == "자동차 브랜드"),
        None,
    ) if page is not None else None
    if heading is None:
        raise ValueError("자동차백과에서 자동차 브랜드 목록을 찾지 못했습니다.")

    brand_groups = {}
    expected_groups = {"국산", "수입"}
    found_groups = set()
    for section in heading.parent.find_all("section", recursive=False):
        title = section.find("h3", recursive=False)
        listing = section.find("ul", recursive=False)
        group = title.get_text(" ", strip=True) if title else ""
        if group not in expected_groups or listing is None:
            continue
        found_groups.add(group)
        for link in listing.find_all("a", href=BRAND_LINK):
            code = BRAND_LINK.match(link["href"])[1]
            # 같은 브랜드 코드가 두 그룹에 모두 있으면 어느 쪽인지 확정할 수 없다.
            if brand_groups.setdefault(code, group) != group:
                brand_groups[code] = "미확인"
    if found_groups != expected_groups or not brand_groups:
        raise ValueError("자동차 브랜드의 국산·수입 목록을 확인하지 못했습니다.")
    return brand_groups


# 범위가 보이면 쉼표를 지우고 양끝을 정수로 바꾼다. 숫자가 하나면 최솟값과 최댓값이 같다.
def range_values(match):
    if match is None:
        return "", ""
    low, high = match.groups()
    return int(low.replace(",", "")), int((high or low).replace(",", ""))


def parse_model(page, code):
    # '소개'로 끝나는 제목을 기준으로 해당 모델의 소개 영역을 찾는다.
    heading = next(
        (tag for tag in page.find_all("h2") if tag.get_text(" ", strip=True).endswith(" 소개")),
        None,
    )
    if heading is None:
        raise ValueError("모델 소개 제목을 찾지 못했습니다.")
    # 제목과 같은 깊이의 왼쪽 패널에는 대표 이미지, 오른쪽 패널에는 가격과 제원이 있다.
    panels = heading.parent.find_all("div", recursive=False)
    panel = next((tag for tag in panels if "float-right" in tag.get("class", [])), None)
    blocks = panel.find_all("div", recursive=False) if panel else []
    if len(blocks) < 4:
        raise ValueError("모델 소개의 가격·제원 영역을 찾지 못했습니다.")

    brand = page.find("a", href=BRAND_LINK)
    brand_code = BRAND_LINK.match(brand["href"])[1] if brand else ""
    brand_name = brand.get_text(" ", strip=True) if brand else ""
    model_name = heading.get_text(" ", strip=True).removesuffix(" 소개")
    # 가격 칸의 첫 만 원 범위는 화면에 표시된 차량 가격이다. 뒤에 나오는 월 렌트비는 범위에 섞이지 않는다.
    price_text = unicodedata.normalize("NFKC", blocks[1].get_text(" ", strip=True))
    price_low, price_high = range_values(PRICE.match(price_text))
    image_panel = next((tag for tag in panels if "float-left" in tag.get("class", [])), None)
    # 왼쪽 패널의 직속 img에서 대표 이미지 주소를 읽는다. 안쪽 div에 있는 색상 썸네일은 범위에서 빠진다.
    image = image_panel.find("img", src=True, recursive=False) if image_panel else None
    image_url = absolute_image_url(image["src"]) if image else ""

    labels = []
    rates = []
    # 배기량 표기가 없는 전기차 등은 CC 두 칸을 공란으로 둔다.
    cc_low = cc_high = ""
    for span in blocks[3].find_all("span", recursive=False):
        value = span.get_text(" ", strip=True)
        capacity = CAPACITY.fullmatch(unicodedata.normalize("NFKC", value))
        if capacity:
            cc_low, cc_high = range_values(capacity)
        elif ECONOMY.match(value):
            if any(char.isdecimal() for char in value):
                # 연비와 전비 값은 ㎞/ℓ, ㎞/kWh 같은 화면의 단위까지 그대로 보존한다.
                rates.append(value)
        else:
            labels.append("" if value in {"-", "미정", "정보 없음"} else value)
    vehicle_type, engine = (labels + ["", ""])[:2]
    return [
        code, brand_code, brand_name, model_name, vehicle_type, engine,
        cc_low, cc_high, price_low, price_high, " | ".join(rates), image_url,
    ]


def main():
    parser = argparse.ArgumentParser(description="다나와 모델 종합정보를 차량정보 CSV로 저장합니다.")
    parser.add_argument("--model-code", help="판매실적 CSV 대신 지정한 모델 번호 한 개를 조회합니다.")
    parser.add_argument("--output", type=Path, default=OUTPUT, help="결과 CSV 경로")
    args = parser.parse_args()
    if args.model_code is not None and not MODEL_CODE.fullmatch(args.model_code):
        parser.error("--model-code에는 숫자 모델 번호를 입력하세요.")

    try:
        metadata = sales_metadata(required=args.model_code is None)
        codes = [args.model_code] if args.model_code else metadata
        brand_groups = load_brand_groups()
        models = load_models(args.output, metadata, brand_groups)
        for code in codes:
            stored = models.get(code)
            # 이미지까지 저장한 모델은 다시 요청하지 않는다. 이미지가 비어 있으면 보강할 수 있다.
            if stored and stored[IMAGE_INDEX].strip():
                print(f"{code} | 저장된 차량정보 사용", flush=True)
                continue
            page = fetch_model(code)
            if page is None:
                print(f"{code} | HTTP 404, 모델 페이지 없음", flush=True)
                continue
            try:
                model = parse_model(page, code)
            except ValueError as error:
                print(f"{code} | 페이지 구조 확인 필요 · {error}", flush=True)
                continue
            # 종합정보의 대표 이미지가 비어 있으면 판매실적의 이미지 주소를 쓴다.
            image, brand = metadata.get(code, ("", ""))
            model[IMAGE_INDEX] = model[IMAGE_INDEX] or image
            if stored:
                if not model[IMAGE_INDEX]:
                    print(f"{code} | 대표 이미지 주소 미표시", flush=True)
                    continue
                # 기존 차량정보가 있을 때는 새 이미지 주소만 채운다.
                stored[IMAGE_INDEX] = model[IMAGE_INDEX]
            else:
                # 종합정보의 브랜드 코드를 우선하고, 목록에서 찾을 수 없으면 미확인으로 둔다.
                model.append(brand_groups.get(model[1] or brand, "미확인"))
                models[code] = model
            save_models(args.output, models.values())
            if stored:
                print(f"{code} | 대표 이미지 주소 보강", flush=True)
            else:
                print(f"{code} | {model[3]} 저장", flush=True)
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(1, f"수집 중단. {error}\n")
    print(f"{args.output.resolve()} | {len(models)}행")


# 이 파일을 직접 실행할 때 main()을 호출한다.
if __name__ == "__main__":
    main()

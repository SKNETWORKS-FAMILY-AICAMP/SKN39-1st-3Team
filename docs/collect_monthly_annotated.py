"""다나와 월별 전체 모델 판매표를 수집한다."""

# csv.DictReader는 열 이름으로 값을 읽는다. csv.writer는 열과 행을 CSV 형식에 맞춰 쓴다.
import csv
# time.sleep(...)을 호출해 웹 요청 간격과 파일 잠금 재시도 간격을 둔다.
import time
# Path는 이 스크립트가 있는 폴더에서 입력과 출력 파일의 경로를 만들 때 쓴다.
from pathlib import Path
# NamedTemporaryFile로 완성본을 쓰기 전 결과 CSV와 같은 폴더에 임시 파일을 만든다.
from tempfile import NamedTemporaryFile
# urlsplit과 parse_qs는 링크에서 Model 번호를 꺼낸다. urljoin은 상대 이미지 주소를 절대 URL로 바꾼다.
from urllib.parse import parse_qs, urljoin, urlsplit

# requests.get(...)으로 다나와에 판매표가 들어 있는 페이지를 요청한다.
import requests
# BeautifulSoup은 받은 HTML에서 드롭다운, 표, 이미지 등 필요한 태그를 찾는 데 쓴다.
from bs4 import BeautifulSoup


# 입력과 출력은 스크립트가 있는 폴더를 기준으로 찾는다. START_YEAR와 END_YEAR가 수집 범위를 정한다.
SAVE_FOLDER = Path(r"C:\SKN_AI_39\SKN39-1st-3Team\data")
# FOLDER = Path(__file__).resolve().parent
BASE_URL = "https://auto.danawa.com"
START_YEAR = 2024
END_YEAR = 2026
OUTPUT = SAVE_FOLDER  / "판매실적_월별.csv"
CSV_COLUMNS = ["기준 년도", "기준 월", "모델 번호", "모델명", "판매 수량", "이미지 URL"]
# 이전 판매 CSV에는 기준 월 뒤에 브랜드 열 두 개가 더 있었다.
LEGACY_COLUMNS = CSV_COLUMNS[:2] + ["브랜드 코드", "브랜드"] + CSV_COLUMNS[2:]


# 월별 결과 CSV에서 이미 저장된 판매 행을 읽는다. 새 6열과 이전 8열 형식을 확인한다.
def load_sales():
    if not OUTPUT.exists():
        return []
    with OUTPUT.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file)
        columns = next(reader, None)
        if columns not in (CSV_COLUMNS, LEGACY_COLUMNS):
            raise ValueError(f"{OUTPUT.name}의 헤더가 예상과 다릅니다.")
        rows = list(reader)
    sales = {}
    legacy = columns == LEGACY_COLUMNS
    for row in rows:
        if len(row) != len(columns):
            raise ValueError(f"{OUTPUT.name}에 열 개수가 잘못된 행이 있습니다.")
        # 이전 8열 행에서 세 번째와 네 번째 칸을 빼고 나머지 값을 이어 붙인다.
        if legacy:
            row = row[:2] + row[4:]
        if not row[2].isdecimal():
            raise ValueError(f"{OUTPUT.name}에 모델 번호가 잘못된 행이 있습니다.")
        # 연도·월·모델 번호가 같은 행은 첫 번째만 유지한다. zfill(2) 덕분에 1과 01을 같은 월로 본다.
        sales.setdefault((row[0], row[1].zfill(2), row[2]), row)
    if legacy or len(sales) < len(rows):
        save_sales(sales.values())
    return list(sales.values())


def save_sales(sales):
    temporary = None
    try:
        # utf-8-sig는 엑셀이 한글 인코딩을 알아보도록 BOM을 붙인다. newline=""으로 개행 처리는 csv.writer에 맡긴다.
        with NamedTemporaryFile(mode="w", dir=OUTPUT.parent, encoding="utf-8-sig", newline="", delete=False) as file:
            temporary = Path(file.name)
            writer = csv.writer(file)
            writer.writerow(CSV_COLUMNS)
            writer.writerows(sales)
        # 임시 CSV를 다 쓰고 닫은 뒤 원자적으로 결과 파일을 교체한다. 교체 권한 오류는 1초 뒤 최대 네 번 더 시도한다.
        for attempt in range(5):
            try:
                temporary.replace(OUTPUT)
                break
            except PermissionError:
                if attempt == 4:
                    raise
                time.sleep(1)
    finally:
        if temporary is not None:
            # 교체에 실패해 남은 임시 파일을 정리한다. 교체 후 이미 사라진 경우도 그대로 통과한다.
            temporary.unlink(missing_ok=True)


def read_page(url):
    # 각 요청 전 10초 기다린다. 연결 오류·타임아웃이면 첫 시도 후 최대 두 번 더 시도한다.
    for attempt in range(3):
        time.sleep(10)  # 다나와자동차 이용약관상 크롤링 딜레이는 10초 https://auto.danawa.com/robots.txt
        try:
            response = requests.get(url, timeout=20, allow_redirects=False)
        except (requests.ConnectionError, requests.Timeout):
            if attempt == 2:
                raise
            print(f"연결 오류로 10초 뒤 재시도 ({attempt + 1}/2)", flush=True)
            continue
        # 403, 429 등 HTTP 오류가 들어오면 예외로 처리해 수집을 중단한다.
        response.raise_for_status()
        return BeautifulSoup(response.content, "html.parser")

# 다나와 판매실적 -> 모델탭 분석(선택 년 월에 맞춰서)
def month_sales(page, url, year, month):
    # 응답의 드롭다운에서 실제 선택된 연도·월을 읽는다. 요청한 달과 일치하는 표만 처리한다.
    select_year = page.select_one('select[aria-label="월 선택 연도"] option[selected]')
    select_month = page.select_one('select[aria-label="월 선택 월"] option[selected]')
    actual_year = select_year.get("value", "") if select_year else ""
    actual_month = select_month.get("value", "").zfill(2) if select_month else ""
    if (actual_year, actual_month) != (year, month):
        return [], "응답의 선택 월이 다릅니다."

    # caption은 표의 제목이다. '모델별 판매실적'이라는 제목의 표에서 tbody에 들어 있는 판매 행을 찾는다.
    caption = next(
        (tag for tag in page.find_all("caption") if tag.get_text(" ", strip=True) == "모델별 판매실적"),
        None,
    )
    table = caption.find_parent("table") if caption else None
    body = table.find("tbody", recursive=False) if table else None
    if body is None:
        return [], "판매표 없음"

    sales = {}
    for row in body.find_all("tr", recursive=False):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 5:
            continue
        # 파이썬의 숫자 인덱스는 0부터 시작한다. 네 번째 칸은 모델명, 다섯 번째 칸은 판매량이다.
        model_cell = cells[3]
        link = model_cell.select_one("a[href*='Model=']")
        if link is None:
            continue
        # 예를 들어 링크의 Model=4835에서 4835를 꺼낸다. 판매량은 쉼표를 지운 뒤 숫자로 검사한다.
        model = parse_qs(urlsplit(link["href"]).query).get("Model", [""])[0]
        quantity = cells[4].get_text(strip=True).replace(",", "")
        if not model.isdecimal() or not quantity.isdecimal() or model in sales:
            continue
        # 모델 칸의 이미지 태그에서 src를 읽어 절대 주소로 바꾼다. CSV에는 주소가 들어간다.
        image = model_cell.select_one("img[src]")
        source = image["src"].strip() if image else ""
        image_url = urljoin(url, source) if source else ""
        sales[model] = [
            year, month, model, model_cell.get_text(" ", strip=True),
            int(quantity), image_url,
        ]
    return list(sales.values()), f"{len(sales)}행 확인"


def collect_months(months):
    sales = load_sales()
    # 같은 월별 결과 CSV에서 판매 행이 저장된 연월을 집합으로 기억한다.
    ready = {(row[0], row[1].zfill(2)) for row in sales}
    for year_number, month_number in months:
        # 02d는 1월을 01처럼 두 자리로 표기한다.
        year, month = str(year_number), f"{month_number:02d}"
        label = f"{year}-{month}"
        # 이미 저장한 연월은 다시 실행해도 웹 요청과 대기를 건너뛴다.
        if (year, month) in ready:
            print(f"{label} | 저장된 판매표 사용", flush=True)
            continue
        # Tab=Model은 전체 모델 판매표다. 브랜드별 주소를 도는 대신 연월마다 한 페이지를 요청한다.
        url = f"{BASE_URL}/auto/record?Month={label}-00&Tab=Model"
        rows, detail = month_sales(read_page(url), url, year, month)
        # 표가 없거나 응답 월이 다르거나 읽을 행이 없으면 사유만 출력한다. 판매량 0인 행을 임의로 만들지 않는다.
        if not rows:
            print(f"{label} | {detail}", flush=True)
            continue
        # 한 달치 판매 행을 모두 읽은 직후 기존 행에 합쳐 CSV에 저장한다.
        sales.extend(rows)
        save_sales(sales)
        ready.add((year, month))
        print(f"{label} | {len(rows)}행 저장", flush=True)
    print(f"{OUTPUT} | {len(sales)}행")


# 이 파일을 직접 실행하면 지정한 연도에 대해 1월부터 12월까지 처리한다.
if __name__ == "__main__":
    try:
        collect_months((year, month) for year in range(START_YEAR, END_YEAR + 1) for month in range(1, 13))
    except (OSError, ValueError, csv.Error) as error:
        raise SystemExit(f"수집 중단. {error}") from error

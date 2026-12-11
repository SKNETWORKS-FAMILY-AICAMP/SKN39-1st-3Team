"""브랜드 공식 FAQ를 Selenium으로 읽어 하나의 CSV에 저장한다."""

# argparse로 수집할 브랜드와 CSV 저장 경로를 명령줄에서 받는다.
import argparse
# csv는 기존 결과의 행을 읽고, 새 FAQ 결과를 CSV 형식에 맞춰 쓴다.
import csv
# Path로 기본 경로와 사용자가 지정한 경로를 다룬다.
from pathlib import Path
# NamedTemporaryFile로 결과 CSV와 같은 폴더에 임시 파일을 만든다.
from tempfile import NamedTemporaryFile

# webdriver는 Chrome에서 FAQ 페이지를 열고 화면의 요소를 다룬다.
from selenium import webdriver
# 화면 갱신으로 기존 요소가 사라진 경우와 정해진 시간 안에 조건을 만족하지 못한 경우를 구분한다.
from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
# Options로 창을 표시하는 방식과 브라우저 크기 등을 설정한다.
from selenium.webdriver.chrome.options import Options
# By는 CSS 선택자나 XPath로 어떤 요소를 찾을지 지정한다.
from selenium.webdriver.common.by import By
# WebDriverWait는 화면이 바뀌는 동안 조건을 반복해서 확인한다.
from selenium.webdriver.support.ui import WebDriverWait

# KGM·르노코리아·쉐보레 수집 함수는 원본 보조 파일에서 불러온다.
from faq_other_brands import OTHER_COLLECTORS


HYUNDAI_URL = "https://www.hyundai.com/kr/ko/e/customer/center/faq"
HYUNDAI_API = "/kr/ko/gw/customer-support/v1/customer-support/faq"
KIA_URL = "https://www.kia.com/kr/customer-service/center/faq"
GENESIS_URL = "https://www.genesis.com/kr/ko/support/faq.html"
# 저장 경로를 정하지 않으면 스크립트와 같은 폴더의 브랜드_FAQ.csv를 사용한다.
# 저장 경로를 data 폴더로 설정
SAVE_FOLDER = Path(r"C:\SKN_AI_39\SKN39-1st-3Team\data")
OUTPUT = SAVE_FOLDER / "FAQ_info.csv"
# OUTPUT = Path(__file__).with_name("브랜드_FAQ.csv")
# 제목에는 질문, 디스크립션에는 답변을 넣는다. 대분류·소분류는 사이트의 탭이나 분류 제목에서 읽는다.
COLUMNS = ("브랜드", "대분류", "소분류", "제목", "디스크립션", "출처 URL")
KIA_QUESTION = "#accordion-specification .cmp-accordion__title"


# 0.2초 간격으로 조건을 다시 확인한다. 화면 갱신으로 요소가 사라지면 다음 확인에서 새 요소를 찾을 수 있다.
def wait(driver, timeout=10):
    return WebDriverWait(driver, timeout, poll_frequency=0.2, ignored_exceptions=(StaleElementReferenceException,))


# 줄바꿈이나 여러 칸 공백을 한 칸으로 정리해 질문과 답변을 비교하기 쉽게 만든다.
def clean(value):
    return " ".join((value or "").split())


def text(element, selector):
    candidates = element.find_elements(By.CSS_SELECTOR, selector)
    if not candidates:
        return ""
    # 화면에 보이는 텍스트를 먼저 읽고, 닫힌 답변처럼 숨겨진 내용은 HTML에 들어 있는 텍스트를 읽는다.
    return clean(candidates[0].get_attribute("innerText") or candidates[0].get_attribute("textContent"))


# 버튼을 화면 가운데로 옮긴 뒤 Selenium의 클릭 동작을 수행한다.
def click(driver, element):
    driver.execute_script("arguments[0].scrollIntoView({block:'center',behavior:'instant'})", element)
    element.click()


# 현재 표시된 질문의 제목을 순서대로 모아 탭이나 페이지 전환 전후에 비교한다.
def question_list(driver, selector):
    return tuple(driver.execute_script(
        "return Array.from(document.querySelectorAll(arguments[0]), node => node.textContent.trim());",
        selector,
    ))


# 기아에서 버튼을 누른 뒤 새 질문 목록이나 빈 결과가 표시될 때까지 기다린다.
def change_listing(driver, button, question_selector, *, same_questions=False):
    previous = question_list(driver, question_selector)
    cleared = False
    click(driver, button)

    def ready(browser):
        nonlocal cleared
        questions = question_list(browser, question_selector)
        if not questions:
            cleared = True
            return browser.execute_script(
                r"return /(?:검색|조회)\s*결과가\s*없습니다|등록된\s*(?:FAQ|질문)이\s*없습니다/.test(document.body.innerText);"
            )
        return cleared or questions != previous

    try:
        wait(driver).until(ready)
    except TimeoutException:
        if not (same_questions and previous and question_list(driver, question_selector) == previous):
            raise


# 현재 페이지를 처리한 뒤 화면에 표시된 다음 번호 버튼으로 이동한다.
def number_pages(driver, button_selector, question_selector):
    page = 1
    while True:
        yield page
        next_button = next(
            (button for button in driver.find_elements(By.CSS_SELECTOR, button_selector)
             if button.is_displayed() and button.is_enabled() and clean(button.text) == str(page + 1)),
            None,
        )
        if next_button is None:
            return
        change_listing(driver, next_button, question_selector)
        page += 1


def category_buttons(driver, selector):
    return {
        clean(button.text): button
        for button in driver.find_elements(By.CSS_SELECTOR, selector)
        if button.is_displayed() and clean(button.text)
    }


# 구체적인 소분류를 먼저 읽고 전체 탭을 마지막에 확인한다.
def subcategories(driver, selector, question_selector):
    labels = list(category_buttons(driver, selector))
    specific = [label for label in labels if label != "전체"]
    if not specific:
        yield ""
        return
    for label in specific + (["전체"] if "전체" in labels else []):
        button = category_buttons(driver, selector)[label]
        change_listing(driver, button, question_selector, same_questions=True)
        yield "" if label == "전체" else label


# 현대 공개 FAQ 화면이 쓰는 항목을 같은 브라우저에서 읽는다.
# 답변 HTML은 화면에 붙이지 않고 본문과 줄 구분을 읽는다.
def hyundai_faq_data(driver, path, payload=None):
    result = driver.execute_async_script(
        """
        const [url, payload, done] = arguments;
        async function load() {
            const options = payload === null ? {} : {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify(payload),
            };
            const response = await fetch(url, {...options, signal: AbortSignal.timeout(15000)});
            if (!response.ok) throw new Error("HTTP " + response.status);
            const {data, rspStatus} = await response.json();
            if (rspStatus?.rspCode !== "0000") {
                throw new Error("응답 코드 " + (rspStatus?.rspCode ?? "미확인"));
            }
            if (Array.isArray(data?.list)) {
                const template = document.createElement("template");
                for (const item of data.list) {
                    if (typeof item.faqAnswer !== "string") continue;
                    template.innerHTML = item.faqAnswer;
                    for (const node of template.content.querySelectorAll("script, style, template")) node.remove();
                    for (const node of template.content.querySelectorAll("br, p, div, li, tr, td, th")) node.after(" ");
                    for (const image of template.content.querySelectorAll("img[alt]")) image.replaceWith(image.alt);
                    item.faqAnswer = template.content.textContent;
                }
            }
            return data;
        }
        load().then(data => done({data}), error => done({error: error.message}));
        """,
        f"{HYUNDAI_API}/{path}",
        payload,
    )
    if "error" in result:
        raise RuntimeError(f"현대 FAQ {path.split('?')[0]} 조회 실패 | {result['error']}")
    return result.get("data")


# 현대는 대분류별 응답에서 소분류·질문·답변을 함께 읽는다.
def collect_hyundai(driver):
    print("현대자동차 | 공식 FAQ 목록 확인 중", flush=True)
    try:
        driver.get(HYUNDAI_URL)
    except TimeoutException as error:
        raise TimeoutException(f"{HYUNDAI_URL} | 최초 페이지 열기") from error

    categories = hyundai_faq_data(driver, "category?siteTypeCode=H&categoryType=MAIN&faqCategoryCode=Z019")
    if not isinstance(categories, list) or not categories:
        raise ValueError("현대 FAQ 대분류 목록을 읽지 못했습니다.")

    page_size = 10
    category_codes = set()
    for item in categories:
        code, category = item["faqCategoryCode"], clean(item["faqCategoryName"])
        if not code or not category or code in category_codes:
            raise ValueError("현대 FAQ 대분류에 빈 값이나 중복 코드가 있습니다.")
        category_codes.add(code)
        payload = {
            "siteTypeCode": "H", "faqCategoryCode": code, "faqCode": "", "faqSeq": "",
            "searchKeyword": "", "pageNo": 1, "pageSize": page_size, "externalYn": "",
        }
        page, pages, total = 1, 1, None
        seen = set()
        while page <= max(1, pages):
            message = f"현대 FAQ {category} | {page}페이지"
            payload["pageNo"] = page
            try:
                data = hyundai_faq_data(driver, "list", payload)
            except (RuntimeError, TimeoutException) as error:
                raise RuntimeError(f"{message} | {error}") from error
            rows = data.get("list") if isinstance(data, dict) else None
            if not isinstance(rows, list):
                raise ValueError(f"{message} | 질문 목록 누락")
            if total is None:
                total = data.get("total")
                if type(total) is not int or total < 0:
                    raise ValueError(f"{message} | 전체 건수 누락")
                pages = (total + page_size - 1) // page_size
            # 전체 건수와 페이지 정보를 대조해 빠진 목록을 저장하지 않도록 한다.
            if (
                data.get("total") != total
                or data.get("pageNum") != page
                or data.get("pages") != pages
                or data.get("hasNextPage") != (page < pages)
                or len(rows) != min(page_size, total - len(seen))
            ):
                raise ValueError(f"{message} | 페이지 정보와 질문 건수가 일치하지 않습니다.")

            # 같은 질문 번호가 다른 페이지에서 반복되면 전체 수집을 중단한다.
            for row in rows:
                key = row.get("faqSeq")
                if key is None or key == "" or key in seen:
                    raise ValueError(f"{message} | 질문 번호 누락 또는 반복")
                seen.add(key)
                if row.get("faqCategoryCode") != code:
                    raise ValueError(f"{message} | 요청한 대분류와 응답이 일치하지 않습니다.")
                question, answer = row.get("faqQuestion"), row.get("faqAnswer")
                if not isinstance(question, str) or not isinstance(answer, str):
                    raise ValueError(f"{message} | 질문 또는 답변 누락")
                subcategory = clean(row.get("faqName"))
                yield category, "" if subcategory == "전체" else subcategory, question, answer, HYUNDAI_URL
            print(f"현대자동차 | {category} | {page}/{max(1, pages)}페이지 | {len(seen)}/{total}건 확인", flush=True)
            page += 1


# 기아는 탭과 페이지를 이동하며 아코디언 안에 들어 있는 질문과 답변 텍스트를 읽는다.
def collect_kia(driver):
    driver.get(KIA_URL)
    wait(driver).until(lambda browser: question_list(browser, KIA_QUESTION))
    main_tabs = "#tab-list button.tabs__btn"
    sub_tabs = ".cmp-faq-search-tab__sub-list button.cmp-faq-search-tab__sub-btn"
    categories = list(category_buttons(driver, main_tabs))
    # TOP 10과 일반 카테고리가 겹치면 먼저 읽은 일반 카테고리를 보존한다.
    categories.sort(key=lambda label: label.upper() == "TOP 10")

    for category in categories:
        tab = category_buttons(driver, main_tabs)[category]
        parent_class = tab.find_element(By.XPATH, "..").get_dom_attribute("class") or ""
        if "is-active" not in parent_class.split():
            change_listing(driver, tab, KIA_QUESTION)
        for subcategory in subcategories(driver, sub_tabs, KIA_QUESTION):
            for _ in number_pages(driver, ".faq-bottom-paging .paging-list li a", KIA_QUESTION):
                for item in driver.find_elements(By.CSS_SELECTOR, "#accordion-specification .cmp-accordion__item"):
                    yield category, subcategory, text(item, ".cmp-accordion__title"), text(item, ".faqinner__wrap"), KIA_URL


# 제네시스는 전체 탭에 질문과 답변이 들어 있어 각 아코디언 항목의 분류·제목·본문을 읽는다.
def collect_genesis(driver):
    driver.get(GENESIS_URL)
    items = wait(driver).until(lambda browser: browser.find_elements(By.CSS_SELECTOR, ".cp-faq__accordion-item"))
    for item in items:
        yield (
            text(item, ".accordion-label").strip("[] "),
            "",
            text(item, ".accordion-title"),
            text(item, ".accordion-panel-inner"),
            GENESIS_URL,
        )


# 브랜드 이름을 해당 수집 함수와 연결한다. 모든 함수는 질문 한 건마다 분류·제목·답변·출처를 돌려준다.
COLLECTORS = {
    "현대자동차": collect_hyundai,
    "기아자동차": collect_kia,
    "제네시스": collect_genesis,
    **OTHER_COLLECTORS,
}


# 선택한 결과 경로에 기존 CSV가 있으면 헤더와 행을 확인하고, 그 내용을 이번 갱신의 시작점으로 삼는다.
def load_csv(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file)
        if next(reader, None) != list(COLUMNS):
            raise ValueError(f"{path.name}의 열 구성이 예상과 다릅니다.")
        rows = list(reader)
    if any(len(row) != len(COLUMNS) for row in rows):
        raise ValueError(f"{path.name}에 열 개수가 잘못된 행이 있습니다.")
    return rows


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        # UTF-8 BOM으로 저장해 엑셀에서 한글을 알아보기 쉽게 한다. newline 설정으로 개행을 csv.writer에 맡긴다.
        with NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8-sig", newline="", delete=False) as file:
            temporary = Path(file.name)
            writer = csv.writer(file)
            writer.writerow(COLUMNS)
            writer.writerows(rows)
        # 임시 파일을 다 쓰고 닫은 뒤 결과 파일과 교체해 쓰는 도중 실패해도 직전 결과가 남는다.
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def collect_rows(driver, brand, collector):
    rows = {}
    for category, subcategory, question, answer, source in collector(driver):
        question, answer = clean(question), clean(answer)
        if question and answer:
            # 같은 브랜드에서 공백을 정리한 질문과 답변이 같으면 먼저 읽은 행의 분류를 사용한다. 질문의 영문 대소문자는 구분하지 않는다.
            rows.setdefault((question.casefold(), answer), (brand, clean(category), clean(subcategory), question, answer, source))
    return list(rows.values())


def make_driver():
    options = Options()
    # headless는 별도 Chrome 창을 띄우지 않는 실행 방식이다. 탭을 읽을 수 있도록 화면 크기를 지정한다.
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1500,1000")
    options.page_load_strategy = "eager"
    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(25)
    return driver


def main():
    parser = argparse.ArgumentParser(description="공식 브랜드 FAQ를 CSV로 저장합니다.")
    # --brand로 수집할 브랜드 하나를 고를 수 있다. 생략하면 등록된 브랜드를 차례대로 처리한다.
    parser.add_argument("--brand", choices=COLLECTORS, help="선택한 브랜드만 갱신합니다.")
    # --output에 CSV 파일명까지 포함한 경로를 지정한다. 상대 경로는 실행한 터미널의 현재 폴더를 기준으로 한다.
    parser.add_argument("--output", type=Path, default=OUTPUT, help="결과 CSV 경로")
    args = parser.parse_args()
    brands = [args.brand] if args.brand else list(COLLECTORS)
    failures = []
    try:
        # 새 출력 경로에 CSV가 있으면 그 파일의 기존 행을 읽는다.
        rows = load_csv(args.output)
        # Chrome 한 세션을 여러 브랜드에서 사용한다. with 블록을 빠져나갈 때 브라우저가 종료된다.
        with make_driver() as driver:
            for brand in brands:
                try:
                    collected = collect_rows(driver, brand, COLLECTORS[brand])
                except Exception as error:
                    message = next((line.strip() for line in str(error).splitlines() if line.strip()), "")
                    print(f"{brand} | 수집 실패 · {type(error).__name__} {message}", flush=True)
                    failures.append(brand)
                    continue
                if not collected:
                    print(f"{brand} | 확인된 FAQ 0건", flush=True)
                    failures.append(brand)
                    continue
                # 성공한 브랜드의 행만 새 결과로 교체해 바로 저장한다. 0건이거나 실패한 브랜드의 기존 결과는 남는다.
                rows = [row for row in rows if row[0] != brand] + collected
                write_csv(args.output, rows)
                print(f"{brand} | {len(collected):,}건 저장", flush=True)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"저장 중단. {error}\n")
    print(f"{args.output.resolve()} | 유지·저장된 FAQ {len(rows):,}건")
    if failures:
        parser.exit(1, f"미완료 브랜드 {', '.join(failures)}\n")


# 이 파일을 직접 실행할 때 main()을 호출한다.
if __name__ == "__main__":
    main()

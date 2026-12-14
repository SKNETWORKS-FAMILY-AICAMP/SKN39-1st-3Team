"""KGM, 르노코리아, 쉐보레의 공개 FAQ를 읽는 Selenium 함수."""

# 이 사본은 학습용이다. 실행용 메인은 주석의 참조가 되는 원본 보조 파일의 OTHER_COLLECTORS를 읽는다.
# re는 KGM의 FAQ 건수와 쉐보레 제목 앞의 대괄호 분류를 읽는 데 사용한다.
import re

# 페이지가 갱신되어 기존 요소가 사라지는 동안 발생할 수 있는 예외를 불러온다.
from selenium.common.exceptions import StaleElementReferenceException
# By로 CSS 선택자, 요소 ID, XPath 등 HTML 요소를 찾는 방법을 고른다.
from selenium.webdriver.common.by import By
# EC의 대기 조건을 사용해 FAQ 요소가 HTML에 생겼는지 확인한다.
from selenium.webdriver.support import expected_conditions as EC
# WebDriverWait는 페이지에서 필요한 요소가 나올 때까지 조건을 반복해서 확인한다.
from selenium.webdriver.support.ui import WebDriverWait


KGM_FAQ = "https://www.kg-mobility.com/sr/online-center/faq"
RENAULT_FAQ = "https://www.renault.co.kr/e-tech-technology/faq.html"
CHEVROLET_FAQ = "https://www.chevrolet.co.kr/faq"
# 튜플의 왼쪽에는 CSV에 저장할 대분류, 오른쪽에는 공식 FAQ 주소 끝에 들어갈 항목명을 적는다.
CHEVROLET_TABS = (
    ("구매 관련", "purchasing-related"),
    ("차량 관리", "product-maintenance"),
    ("오토카드", "autocard"),
    ("통합계정 및 홈페이지 이용", "website"),
    ("장애인 차량", "disabled-vehicles"),
    ("마이링크", "mylink"),
    ("내비 업데이트", "navigation"),
    ("Android Auto/ Apple CarPlay", "android-auto-apple-carplay"),
    ("Online Shop", "online-shop"),
    ("EV 리콜", "ev-recall"),
)
KGM_CARDS = (By.CSS_SELECTOR, ".faq-list__items .accordion-item")
KGM_TITLE = ".accordion-header button > p:last-of-type"
KGM_PAGES = (By.CSS_SELECTOR, ".faq-list__items .pagnation button")


def _wait(driver, condition):
    def ready(browser):
        # 브라우저 제목에 접속 거부가 표시되면 기다리기를 멈추고 현재 주소와 함께 호출한 곳에 오류를 알린다.
        if browser.title.strip().lower() in {"access denied", "403 forbidden"}:
            raise RuntimeError(f"공식 사이트가 접속을 거부했습니다. {browser.current_url}")
        return condition(browser)

    return WebDriverWait(driver, 15, ignored_exceptions=(StaleElementReferenceException,)).until(ready)


# 화면에 보이는 텍스트를 먼저 읽고, 숨겨진 패널은 HTML 텍스트를 읽는다. 빈 줄을 정리해 답변을 만든다.
def _body(element):
    content = element.get_property("innerText") or element.get_property("textContent") or ""
    return "\n".join(line.strip() for line in content.splitlines() if line.strip())


# 클릭하기 전에 대상 버튼을 화면 가운데로 이동한다.
def _click(driver, element):
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
    element.click()


# 현재 페이지의 질문 제목을 모아 다음 페이지가 열렸는지 확인하는 데 쓴다.
def _kgm_titles(driver):
    return tuple(card.find_element(By.CSS_SELECTOR, KGM_TITLE).text.strip() for card in driver.find_elements(*KGM_CARDS))


def kgm_faq(driver):
    driver.get(KGM_FAQ)
    _wait(driver, EC.presence_of_all_elements_located(KGM_CARDS))
    count = driver.find_element(By.CSS_SELECTOR, ".faq-list__items-count").text
    # 화면에 표시된 전체 건수에서 쉼표가 포함된 숫자를 읽는다.
    total = re.search(r"\d[\d,]*", count)
    expected = int(total.group().replace(",", "")) if total else None
    collected = 0
    while True:
        titles = _kgm_titles(driver)
        for index, title in enumerate(titles):
            card = driver.find_elements(*KGM_CARDS)[index]
            labels = card.find_elements(By.CSS_SELECTOR, ".label-sticker")
            category = labels[0].text.strip() if labels else ""
            _click(driver, card.find_element(By.CSS_SELECTOR, ".accordion-header button"))
            # 질문을 클릭한 뒤 아코디언 본문을 읽을 수 있을 때까지 기다린다.
            answer = _wait(driver, lambda _: _body(card.find_element(By.CSS_SELECTOR, ".accordion-body")))
            if title and answer:
                yield category, "", title, answer, KGM_FAQ
                collected += 1

        page_buttons = [button for button in driver.find_elements(*KGM_PAGES) if button.is_displayed()]
        active_buttons = driver.find_elements(By.CSS_SELECTOR, ".faq-list__items .pagnation button.active")
        active = active_buttons[0].text.strip() if active_buttons else "1"
        # 현재 페이지 번호에서 다음 번호를 계산한다. 번호 버튼을 찾기 어려우면 '다음 페이지' 버튼을 확인한다.
        next_page = str(int(active) + 1)
        button = next((item for item in page_buttons if item.text.strip() == next_page), None)
        if button is None:
            button = next((item for item in page_buttons if item.text.strip() == "다음 페이지"), None)
        if button is None:
            break
        _click(driver, button)
        # 이전 페이지와 다른 질문 목록이 나타날 때 다음 페이지를 읽는다.
        _wait(driver, lambda browser: _kgm_titles(browser) not in ((), titles))

    # 질문과 답변을 함께 읽은 건수를 사이트의 표시 건수와 대조한다.
    if expected is not None and collected != expected:
        raise RuntimeError(f"KGM 목록은 {expected}건이나 답변까지 읽은 항목은 {collected}건입니다.")


def renault_faq(driver):
    # 르노코리아의 공개 E-Tech 기술 FAQ에 표시된 제목만 분류에 사용한다.
    driver.get(RENAULT_FAQ)
    buttons = _wait(driver, EC.presence_of_all_elements_located((By.CSS_SELECTOR, "button.Accordion__trigger[aria-controls]")))
    category = driver.find_element(By.TAG_NAME, "h1").text.strip()
    for question in buttons:
        sections = question.find_elements(By.XPATH, "preceding::h2[1]")
        subcategory = sections[0].text.strip() if sections else ""
        # aria-controls에는 이 질문 버튼이 여닫는 답변 패널의 ID가 있다. ID로 해당 패널을 바로 찾는다.
        answer_id = question.get_dom_attribute("aria-controls")
        answer = _body(driver.find_element(By.ID, answer_id))
        title = question.text.strip()
        if title and answer:
            yield category, subcategory, title, answer, RENAULT_FAQ


def chevrolet_faq(driver):
    for category, tab in CHEVROLET_TABS:
        url = f"{CHEVROLET_FAQ}/{tab}"
        driver.get(url)
        cards = _wait(driver, EC.presence_of_all_elements_located((By.CSS_SELECTOR, "gb-expander.gb-expander")))
        for card in cards:
            title = _body(card.find_element(By.CSS_SELECTOR, ".gb-expander-headline"))
            answer = _body(card.find_element(By.CSS_SELECTOR, ".gb-expander-content-body"))
            # 제목 앞에 대괄호 분류가 있으면 소분류로 분리한다. 대분류와 같으면 소분류 칸을 비운다.
            label = re.match(r"^\[([^\]]+)\]\s*(.+)$", title)
            subcategory = ""
            if label:
                subcategory, title = label.groups()
                if "".join(subcategory.split()).casefold() == "".join(category.split()).casefold():
                    subcategory = ""
            if title and answer:
                yield category, subcategory, title, answer, url


# 실행용 메인이 이 딕셔너리의 브랜드 이름과 수집 함수를 사용한다.
OTHER_COLLECTORS = {
    "KGM": kgm_faq,
    "르노코리아": renault_faq,
    "쉐보레": chevrolet_faq,
}

# data/repository.py
"""
역할: 화면이 쓰는 데이터를 표준 이름(model_code, model_name, sales 등)으로 돌려준다.
      settings.DATA_SOURCE에 따라 mock(data/ 폴더 CSV) 또는 MySQL에서 읽는다.
누가 부르나: views/tab2.py (2페이지 판매 랭킹), views/tab3.py (3페이지 차량 정보), views/tab4.py (4페이지 FAQ)
DB가 바뀌면 고칠 곳: config/schema_map.py(테이블·컬럼명), 이 파일의 _connect()(접속 방법)
"""
import re
from html import unescape
from numbers import Integral
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from config import schema_map as sm
from settings import DATA_SOURCE

DATA_DIR: Path = Path(__file__).resolve().parent
STANDARD_COLUMNS: list[str] = list(sm.SALES_COLUMNS)
NUMBER_COLUMNS: tuple[str, ...] = ("year", "month", "model_code", "sales")

# NOTE: 3페이지 차량 정보 표의 표준 컬럼. 값이 없을 수 있는 숫자는 빈칸(None)으로 둔다.
MODEL_STANDARD_COLUMNS: list[str] = list(sm.MODEL_COLUMNS)
MODEL_NUMBER_COLUMNS: tuple[str, ...] = ("min_price", "max_price", "min_cc", "max_cc")
MODEL_TEXT_COLUMNS: tuple[str, ...] = (
    "model_name", "brand_name", "segment_name", "fuel_type", "fuel_efficiency", "image_url",
)
SEARCH_COLUMNS: list[str] = [
    "model_code", "model_name", "brand_name", "segment_name", "min_price", "max_price", "rank",
]

# NOTE: 4페이지 FAQ 표의 표준 컬럼. DB의 "대분류 > 소분류" 한 칸을 category, sub_category로 나눈다.
FAQ_RAW_COLUMNS: list[str] = list(sm.FAQ_COLUMNS)
FAQ_STANDARD_COLUMNS: list[str] = ["faq_code", "brand_name", "category", "sub_category", "title", "answer"]
# NOTE: 일부 답변(현대 48개)에 원본 사이트의 HTML 조각이 섞여 있다. 화면에는 글자로만 보낸다.
LINK_TAG: re.Pattern[str] = re.compile(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.IGNORECASE | re.DOTALL)
BREAK_TAG: re.Pattern[str] = re.compile(r"<br\s*/?>|</p>|</li>|</div>", re.IGNORECASE)
# NOTE: 영어 태그 이름만 뺀다. "<공칭용량>", "< 해약 구비서류 >" 같은 본문 글자는 남긴다.
ANY_TAG: re.Pattern[str] = re.compile(r"</?[a-zA-Z][a-zA-Z0-9]*(\s[^<>]*)?/?>")


# ── 1. mock: CSV 읽기 ──
def _resolve_mock_brands(raw: pd.DataFrame) -> pd.Series:
    """브랜드명이 빈 행을 브랜드 코드로 채운다. (docs/import_csv.py와 같은 규칙)

    Args:
        raw: 원본 CSV를 문자열로 읽은 표.

    Returns:
        행마다 브랜드명. 찾지 못하면 schema_map.UNKNOWN_BRAND.
    """
    c = sm.MOCK_COLUMNS
    brand, brand_code, model_code = raw[c["brand_name"]], raw[c["brand_source_code"]], raw[c["source_code"]]
    named = raw[(brand != "") & (brand_code != "")]
    name_by_code = dict(zip(named[c["brand_source_code"]], named[c["brand_name"]]))
    # NOTE: 7자리 집계 모델 번호(브랜드 코드 3자리 + 9999)는 앞 3자리가 브랜드 코드다.
    is_group_code = (model_code.str.len() == 7) & model_code.str.endswith("9999")
    fallback_code = brand_code.where(brand_code != "", model_code.str[:3].where(is_group_code, ""))
    resolved = fallback_code.map(name_by_code).fillna(sm.UNKNOWN_BRAND)
    return brand.where(brand != "", resolved)


def _read_mock_raw() -> pd.DataFrame:
    """mock CSV를 읽고 브랜드명을 채운 뒤, DB와 같은 모델 코드를 붙인다.

    Args:
        없음

    Returns:
        원본 CSV 컬럼 + "model_code" 컬럼을 가진 표. 값은 모두 문자열(모델 코드만 정수).
    """
    c = sm.MOCK_COLUMNS
    raw = pd.read_csv(DATA_DIR / sm.MOCK_SALES_FILE, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    raw[c["brand_name"]] = _resolve_mock_brands(raw)
    # NOTE: import_csv.py처럼 (브랜드, 원본 번호, 모델명)이 처음 나온 순서로 1부터 번호를 매긴다.
    #       그래서 mock의 model_code가 DB의 vehicle_model_code와 같다.
    model_keys = [c["brand_name"], c["source_code"], c["model_name"]]
    raw["model_code"] = raw.groupby(model_keys, sort=False).ngroup() + 1
    return raw


def _read_mock() -> pd.DataFrame:
    """mock CSV를 표준 이름의 판매 실적 표로 읽는다.

    Args:
        없음

    Returns:
        표준 이름 컬럼(STANDARD_COLUMNS)을 가진 판매 실적 표. 값은 정리 전 상태.
    """
    c = sm.MOCK_COLUMNS
    raw = _read_mock_raw()
    table = {name: raw[c[name]] for name in STANDARD_COLUMNS if name != "model_code"}
    table["model_code"] = raw["model_code"]
    return pd.DataFrame(table)[STANDARD_COLUMNS]


def _read_mock_models() -> pd.DataFrame:
    """mock CSV에서 모델마다 한 줄씩 차량 정보를 뽑는다.

    Args:
        없음

    Returns:
        표준 이름 컬럼(MODEL_STANDARD_COLUMNS)을 가진 차량 정보 표. 값은 정리 전 상태.
    """
    c = sm.MOCK_COLUMNS
    raw = _read_mock_raw()
    table = {name: raw[c[name]] for name in MODEL_STANDARD_COLUMNS if name != "model_code"}
    table["model_code"] = raw["model_code"]
    # NOTE: CSV는 월마다 같은 모델이 반복된다. import_csv.py가 제원이 모두 같은지 검사하므로 첫 줄만 쓴다.
    models = pd.DataFrame(table)[MODEL_STANDARD_COLUMNS]
    return models.drop_duplicates("model_code", keep="first")


# ── 2. MySQL 읽기 ──
def _connect() -> Any:
    """MySQL에 접속한다.

    Args:
        없음

    Returns:
        mysql.connector 연결 객체.
    """
    # TODO(DB): 담당 팀원의 연동 모듈이 생기면 그 함수로 바꾼다.
    # NOTE: 접속 정보는 .streamlit/secrets.toml의 [mysql] 구역에 둔다. (git에 올리지 않는다)
    import mysql.connector  # NOTE: mock만 쓸 때는 드라이버를 불러오지 않는다.

    cfg = st.secrets["mysql"]
    return mysql.connector.connect(
        host=cfg["host"], port=int(cfg.get("port", 3306)), user=cfg["user"],
        password=cfg["password"], database=cfg["database"], charset="utf8mb4",
    )


def _select_list(columns: dict[str, tuple[str, str]]) -> str:
    """schema_map의 (테이블, 컬럼) 표로 SELECT 목록을 만든다.

    Args:
        columns: 표준 이름 → (테이블, DB 컬럼). 예: sm.SALES_COLUMNS

    Returns:
        "`테이블`.`컬럼` AS `표준 이름`, …" 문자열.
    """
    return ", ".join(f"`{table}`.`{col}` AS `{name}`" for name, (table, col) in columns.items())


def _sales_sql() -> str:
    """판매 실적을 표준 이름으로 읽는 SELECT 문을 schema_map으로 만든다.

    Args:
        없음

    Returns:
        SQL 문자열.
    """
    return (
        f"SELECT {_select_list(sm.SALES_COLUMNS)} FROM `{sm.SALES_TABLE}`"
        f" JOIN `{sm.MODEL_TABLE}` ON `{sm.MODEL_TABLE}`.`{sm.MODEL_KEY}` = `{sm.SALES_TABLE}`.`{sm.MODEL_KEY}`"
        f" JOIN `{sm.BRAND_TABLE}` ON `{sm.BRAND_TABLE}`.`{sm.BRAND_KEY}` = `{sm.MODEL_TABLE}`.`{sm.BRAND_KEY}`"
    )


def _model_sql() -> str:
    """차량 정보(모델·브랜드·차종)를 표준 이름으로 읽는 SELECT 문을 만든다.

    Args:
        없음

    Returns:
        SQL 문자열.
    """
    # NOTE: 차종이 없는 모델도 보이도록 segment는 LEFT JOIN 한다.
    return (
        f"SELECT {_select_list(sm.MODEL_COLUMNS)} FROM `{sm.MODEL_TABLE}`"
        f" JOIN `{sm.BRAND_TABLE}` ON `{sm.BRAND_TABLE}`.`{sm.BRAND_KEY}` = `{sm.MODEL_TABLE}`.`{sm.BRAND_KEY}`"
        f" LEFT JOIN `{sm.SEGMENT_TABLE}`"
        f" ON `{sm.SEGMENT_TABLE}`.`{sm.SEGMENT_KEY}` = `{sm.MODEL_TABLE}`.`{sm.SEGMENT_KEY}`"
    )


def _fetch_mysql(sql: str, columns: list[str]) -> pd.DataFrame:
    """MySQL에서 SELECT 문을 실행해 표로 돌려준다.

    Args:
        sql: 실행할 SELECT 문.
        columns: 결과 컬럼의 표준 이름(SELECT 순서와 같아야 한다).

    Returns:
        결과 표. 값은 정리 전 상태.
    """
    connection = _connect()
    try:
        cursor = connection.cursor()
        cursor.execute(sql)
        rows = cursor.fetchall()
        cursor.close()
    finally:
        connection.close()
    return pd.DataFrame(rows, columns=columns)


# ── 3. 공통 정리 ──
def _clean(table: pd.DataFrame) -> pd.DataFrame:
    """숫자 변환, 순위에서 뺄 행 제거, 연월(period) 추가를 한다.

    Args:
        table: _read_mock() 또는 MySQL에서 읽은 판매 실적 표.

    Returns:
        정리된 판매 실적 표. period = 연도*100 + 월 (예: 202401).
    """
    df = table.copy()
    for name in NUMBER_COLUMNS:
        df[name] = pd.to_numeric(df[name], errors="coerce").fillna(0).astype("int64")
    for name in ("model_name", "brand_name", "image_url"):
        df[name] = df[name].fillna("").astype(str).str.strip()
    df = df[_keep_mask(df)].copy()
    df["period"] = df["year"] * 100 + df["month"]
    return df.reset_index(drop=True)


def _keep_mask(df: pd.DataFrame) -> pd.Series:
    """순위·검색에 남길 행을 고른다. (모델명이 있고, 제외 목록에 없는 행)

    Args:
        df: model_name, brand_name 컬럼이 있는 표.

    Returns:
        남길 행이 True인 Series.
    """
    return (
        (df["model_name"] != "")
        & ~df["brand_name"].isin(sm.EXCLUDED_BRANDS)
        & ~df["model_name"].isin(sm.EXCLUDED_MODEL_NAMES)
    )


def _clean_models(table: pd.DataFrame) -> pd.DataFrame:
    """차량 정보 표의 숫자·글자를 정리하고 제외 목록을 뺀다.

    Args:
        table: _read_mock_models() 또는 MySQL에서 읽은 차량 정보 표.

    Returns:
        정리된 차량 정보 표. 가격·배기량이 없으면 빈칸(pd.NA)이다.
    """
    df = table.copy()
    df["model_code"] = pd.to_numeric(df["model_code"], errors="coerce").fillna(0).astype("int64")
    # NOTE: 가격·배기량이 비어 있는 모델이 많다(수입차, 전기차). 0이 아니라 빈칸으로 둔다.
    for name in MODEL_NUMBER_COLUMNS:
        df[name] = pd.to_numeric(df[name], errors="coerce").astype("Int64")
    for name in MODEL_TEXT_COLUMNS:
        df[name] = df[name].fillna("").astype(str).str.strip()
    return df[_keep_mask(df)].reset_index(drop=True)


@st.cache_data(ttl=600, show_spinner=False)
def _load_sales(source: str) -> pd.DataFrame:
    """데이터 소스에서 판매 실적을 읽어 정리한다. (10분 캐시)

    Args:
        source: "mock" 또는 "mysql". settings.DATA_SOURCE 값.

    Returns:
        정리된 판매 실적 표.
    """
    raw = _fetch_mysql(_sales_sql(), STANDARD_COLUMNS) if source == "mysql" else _read_mock()
    return _clean(raw)


@st.cache_data(ttl=600, show_spinner=False)
def _load_models(source: str) -> pd.DataFrame:
    """데이터 소스에서 차량 정보를 읽어 정리한다. (10분 캐시)

    Args:
        source: "mock" 또는 "mysql". settings.DATA_SOURCE 값.

    Returns:
        정리된 차량 정보 표. 모델마다 한 줄.
    """
    raw = _fetch_mysql(_model_sql(), MODEL_STANDARD_COLUMNS) if source == "mysql" else _read_mock_models()
    return _clean_models(raw)


def _none_if_missing(value: Any) -> Any:
    """pandas의 빈칸(pd.NA, NaN)을 None으로, numpy 숫자를 파이썬 숫자로 바꾼다.

    Args:
        value: 표에서 꺼낸 값 하나.

    Returns:
        None, int, 또는 원래 값.
    """
    if pd.isna(value):
        return None
    # NOTE: numpy.int64도 numbers.Integral로 잡힌다. 화면·JSON에는 파이썬 int로 넘긴다.
    return int(value) if isinstance(value, Integral) else value


# ── 4. 화면용 함수: 2페이지 ──
def get_periods() -> list[int]:
    """판매 실적이 있는 연월 목록을 돌려준다.

    Args:
        없음

    Returns:
        YYYYMM 정수 목록, 오래된 순. 예: [202401, 202402, …]
    """
    return sorted(int(p) for p in _load_sales(DATA_SOURCE)["period"].unique())


def get_brand_ranking(start: int, end: int) -> list[str]:
    """기간 안 판매량 합계로 브랜드 순서를 돌려준다.

    Args:
        start: 시작 연월(YYYYMM, 포함).
        end: 끝 연월(YYYYMM, 포함).

    Returns:
        판매량이 많은 순서의 브랜드명 목록. 기간에 판매가 없는 브랜드도 뒤에 붙는다.
    """
    df = _load_sales(DATA_SOURCE)
    in_range = df[df["period"].between(start, end)]
    totals = in_range.groupby("brand_name")["sales"].sum().reindex(df["brand_name"].unique(), fill_value=0)
    ordered = totals.rename_axis("brand_name").reset_index(name="sales")
    ordered = ordered.sort_values(["sales", "brand_name"], ascending=[False, True])
    return ordered["brand_name"].tolist()


def get_model_ranking(start: int, end: int, brand: str | None = None, limit: int = 10) -> pd.DataFrame:
    """기간(과 브랜드) 안 판매량 합계로 모델 순위를 돌려준다.

    Args:
        start: 시작 연월(YYYYMM, 포함).
        end: 끝 연월(YYYYMM, 포함).
        brand: 브랜드명. None이면 전체 브랜드.
        limit: 몇 위까지 돌려줄지.

    Returns:
        컬럼 rank, model_code, model_name, brand_name, image_url, sales. 판매량 같으면 모델명 순.
    """
    df = _load_sales(DATA_SOURCE)
    mask = df["period"].between(start, end)
    if brand is not None:
        mask &= df["brand_name"] == brand
    grouped = df[mask].groupby(["model_code", "model_name", "brand_name"], as_index=False).agg(
        image_url=("image_url", "last"), sales=("sales", "sum")
    )
    grouped = grouped[grouped["sales"] > 0].sort_values(["sales", "model_name"], ascending=[False, True])
    grouped = grouped.head(limit).reset_index(drop=True)
    grouped.insert(0, "rank", range(1, len(grouped) + 1))
    return grouped


# ── 5. 화면용 함수: 3페이지 ──
def _total_sales_rank() -> pd.DataFrame:
    """전체 기간 판매량 합계로 모델 순위를 매긴다. (2페이지 기본값 '전체 기간'과 같은 기준)

    Args:
        없음

    Returns:
        컬럼 model_code, rank. 판매량 같으면 모델명 순. 판매가 없는 모델은 들어 있지 않다.
    """
    sales = _load_sales(DATA_SOURCE)
    totals = sales.groupby(["model_code", "model_name"], as_index=False)["sales"].sum()
    totals = totals[totals["sales"] > 0].sort_values(["sales", "model_name"], ascending=[False, True])
    totals["rank"] = range(1, len(totals) + 1)
    return totals[["model_code", "rank"]]


def get_search_models() -> pd.DataFrame:
    """3페이지 검색창에 넣을 모델 목록을 판매 순위 순서로 돌려준다.

    Args:
        없음

    Returns:
        컬럼 model_code, model_name, brand_name, segment_name, min_price, max_price, rank.
        rank는 전체 기간 판매 순위(1부터). 판매 기록이 없는 모델은 rank가 빈칸이고 맨 뒤에 온다.
    """
    models = _load_models(DATA_SOURCE).merge(_total_sales_rank(), on="model_code", how="left")
    models["rank"] = models["rank"].astype("Int64")
    models = models.sort_values(["rank", "model_name"], na_position="last")
    return models[SEARCH_COLUMNS].reset_index(drop=True)


def get_model_detail(model_code: int) -> dict[str, Any] | None:
    """모델 코드 하나의 차량 정보를 돌려준다.

    Args:
        model_code: 모델 코드(DB의 vehicle_model_code). 2페이지·검색창에서 넘어온 값.

    Returns:
        표준 이름 키(MODEL_STANDARD_COLUMNS)를 가진 dict. 없는 값은 None.
        모델 코드가 없으면 None.
    """
    models = _load_models(DATA_SOURCE)
    match = models[models["model_code"] == int(model_code)]
    if match.empty:
        return None
    row = match.iloc[0]
    return {name: _none_if_missing(row[name]) for name in MODEL_STANDARD_COLUMNS}


# ── 6. FAQ 읽기·정리 ──
def _join_spaces(text: str) -> str:
    """여러 칸 띄어쓰기·줄바꿈을 한 칸으로 줄인다. (import_csv.py와 같은 규칙)

    Args:
        text: 원래 글자.

    Returns:
        정리된 글자.
    """
    return " ".join(str(text).split())


def _read_mock_faqs() -> pd.DataFrame:
    """mock FAQ CSV를 DB faq 테이블과 같은 모양(FAQ_RAW_COLUMNS)으로 읽는다.

    Args:
        없음

    Returns:
        컬럼 faq_code, brand_name, category_path, title, answer. 값은 정리 전 상태.
    """
    c = sm.MOCK_FAQ_COLUMNS
    raw = pd.read_csv(DATA_DIR / sm.MOCK_FAQ_FILE, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    # NOTE: import_csv.py처럼 CSV 순서대로 1부터 번호를 매긴다. 그래서 DB의 faq_code와 같다.
    paths = [
        sm.FAQ_CATEGORY_SEPARATOR.join(filter(None, (_join_spaces(major), _join_spaces(minor))))
        for major, minor in zip(raw[c["category"]], raw[c["sub_category"]])
    ]
    return pd.DataFrame({
        "faq_code": range(1, len(raw) + 1),
        "brand_name": raw[c["brand_name"]].replace(sm.FAQ_BRAND_ALIASES),
        "category_path": paths,
        "title": raw[c["title"]],
        "answer": raw[c["answer"]],
    })[FAQ_RAW_COLUMNS]


def _faq_sql() -> str:
    """FAQ를 표준 이름으로 읽는 SELECT 문을 schema_map으로 만든다.

    Args:
        없음

    Returns:
        SQL 문자열.
    """
    return (
        f"SELECT {_select_list(sm.FAQ_COLUMNS)} FROM `{sm.FAQ_TABLE}`"
        f" JOIN `{sm.BRAND_TABLE}` ON `{sm.BRAND_TABLE}`.`{sm.BRAND_KEY}` = `{sm.FAQ_TABLE}`.`{sm.BRAND_KEY}`"
    )


def _plain_answer(answer: str) -> str:
    """답변에 섞인 HTML 조각을 글자로 바꾼다. 링크는 "글자 (주소)"로, 줄 태그는 줄바꿈으로.

    Args:
        answer: 답변 원문.

    Returns:
        태그가 없는 글자. 앞뒤 빈칸과 세 줄 이상의 빈 줄은 줄인다.
    """
    # NOTE: 원본에 &lt;p&gt;처럼 한 번 더 바뀐 태그가 있어 먼저 되돌린 뒤 태그를 뺀다.
    text = unescape(str(answer))
    text = LINK_TAG.sub(lambda m: f"{ANY_TAG.sub('', m.group(2)).strip()} ({m.group(1)})", text)
    text = unescape(ANY_TAG.sub("", BREAK_TAG.sub("\n", text)))
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _split_category(path: str) -> tuple[str, str]:
    """"대분류 > 소분류" 글자를 (대분류, 소분류)로 나눈다.

    Args:
        path: DB category 값. 소분류가 없으면 대분류만 있다. 빈 값일 수도 있다.

    Returns:
        (대분류, 소분류). 없는 쪽은 빈 글자. 대분류가 비면 "기타".
    """
    parts = [_join_spaces(part) for part in str(path or "").split(sm.FAQ_CATEGORY_SEPARATOR.strip())]
    major = parts[0] or "기타"
    minor = " > ".join(part for part in parts[1:] if part)
    return major, minor


def _clean_faqs(table: pd.DataFrame) -> pd.DataFrame:
    """FAQ 표를 정리한다. 코드는 숫자로, 카테고리는 대분류·소분류로 나누고, 제목이 빈 행은 뺀다.

    Args:
        table: _read_mock_faqs() 또는 MySQL에서 읽은 FAQ 표(FAQ_RAW_COLUMNS).

    Returns:
        FAQ_STANDARD_COLUMNS 표. FAQ 코드 순.
    """
    df = table.copy()
    df["faq_code"] = pd.to_numeric(df["faq_code"], errors="coerce").fillna(0).astype("int64")
    for name in ("brand_name", "title"):
        df[name] = df[name].fillna("").map(_join_spaces)
    # NOTE: 답변은 줄바꿈을 살려 둔다. 화면에서 줄바꿈으로 보여 준다.
    df["answer"] = df["answer"].fillna("").map(_plain_answer)
    split = df["category_path"].fillna("").map(_split_category)
    df["category"] = split.str[0]
    df["sub_category"] = split.str[1]
    df = df[(df["title"] != "") & (df["faq_code"] > 0)]
    return df.sort_values("faq_code")[FAQ_STANDARD_COLUMNS].reset_index(drop=True)


@st.cache_data(ttl=600, show_spinner=False)
def _load_faqs(source: str) -> pd.DataFrame:
    """데이터 소스에서 FAQ를 읽어 정리한다. (10분 캐시)

    Args:
        source: "mock" 또는 "mysql". settings.DATA_SOURCE 값.

    Returns:
        정리된 FAQ 표. FAQ 코드 순.
    """
    raw = _fetch_mysql(_faq_sql(), FAQ_RAW_COLUMNS) if source == "mysql" else _read_mock_faqs()
    return _clean_faqs(raw)


def _faq_brand_order() -> list[str]:
    """FAQ가 있는 브랜드를 전체 기간 판매량 순서로 돌려준다.

    Args:
        없음

    Returns:
        브랜드명 목록. 판매 기록이 없는 브랜드는 FAQ 코드 순으로 뒤에 붙는다.
    """
    faq_brands = list(dict.fromkeys(_load_faqs(DATA_SOURCE)["brand_name"]))
    periods = get_periods()
    ranking = get_brand_ranking(periods[0], periods[-1]) if periods else []
    ranked = [brand for brand in ranking if brand in faq_brands]
    return ranked + [brand for brand in faq_brands if brand not in ranked]


# ── 7. 화면용 함수: 4페이지 ──
def get_faq_brands() -> list[dict[str, Any]]:
    """FAQ가 있는 브랜드와 FAQ 개수를 판매 순위 순서로 돌려준다.

    Args:
        없음

    Returns:
        [{"brand_name": "기아", "faq_count": 157}, …] 전체 기간 판매량 순.
    """
    counts = _load_faqs(DATA_SOURCE)["brand_name"].value_counts()
    return [{"brand_name": brand, "faq_count": int(counts[brand])} for brand in _faq_brand_order()]


def get_faq_categories(brand: str) -> list[str]:
    """브랜드의 FAQ 카테고리(대분류)를 FAQ 코드 순서로 돌려준다.

    Args:
        brand: 브랜드명.

    Returns:
        카테고리 목록. 처음 나온 FAQ 코드 순.
    """
    faqs = _load_faqs(DATA_SOURCE)
    return list(dict.fromkeys(faqs.loc[faqs["brand_name"] == brand, "category"]))


def get_faqs(brand: str | None = None, category: str | None = None) -> pd.DataFrame:
    """FAQ 목록을 돌려준다. 브랜드·카테고리를 주면 그것만 거른다.

    Args:
        brand: 브랜드명. None이면 모든 브랜드.
        category: 카테고리(대분류). None이면 모든 카테고리.

    Returns:
        FAQ_STANDARD_COLUMNS 표. 브랜드 판매 순위 → FAQ 코드 순.
    """
    faqs = _load_faqs(DATA_SOURCE)
    if brand is not None:
        faqs = faqs[faqs["brand_name"] == brand]
    if category is not None:
        faqs = faqs[faqs["category"] == category]
    order = {name: index for index, name in enumerate(_faq_brand_order())}
    ranked = faqs.assign(_brand_rank=faqs["brand_name"].map(order))
    return ranked.sort_values(["_brand_rank", "faq_code"])[FAQ_STANDARD_COLUMNS].reset_index(drop=True)


def get_faq(faq_code: int) -> dict[str, Any] | None:
    """FAQ 코드 하나의 내용을 돌려준다.

    Args:
        faq_code: FAQ 코드(DB의 faq_code). 검색창에서 넘어온 값.

    Returns:
        FAQ_STANDARD_COLUMNS 키를 가진 dict. 코드가 없으면 None.
    """
    faqs = _load_faqs(DATA_SOURCE)
    match = faqs[faqs["faq_code"] == int(faq_code)]
    if match.empty:
        return None
    row = match.iloc[0]
    return {name: _none_if_missing(row[name]) for name in FAQ_STANDARD_COLUMNS}

# data/repository.py
"""
역할: 화면이 쓰는 데이터를 표준 이름(model_code, model_name, sales 등)으로 돌려준다.
      settings.DATA_SOURCE에 따라 mock(data/ 폴더 CSV) 또는 MySQL에서 읽는다.
누가 부르나: views/tab2.py (2페이지 판매 랭킹)
DB가 바뀌면 고칠 곳: config/schema_map.py(테이블·컬럼명), 이 파일의 _connect()(접속 방법)
"""
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from config import schema_map as sm
from settings import DATA_SOURCE

DATA_DIR: Path = Path(__file__).resolve().parent
STANDARD_COLUMNS: list[str] = list(sm.SALES_COLUMNS)
NUMBER_COLUMNS: tuple[str, ...] = ("year", "month", "model_code", "sales")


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


def _read_mock() -> pd.DataFrame:
    """mock CSV를 표준 이름 표로 읽는다.

    Args:
        없음

    Returns:
        표준 이름 컬럼(STANDARD_COLUMNS)을 가진 판매 실적 표. 값은 정리 전 상태.
    """
    c = sm.MOCK_COLUMNS
    raw = pd.read_csv(DATA_DIR / sm.MOCK_SALES_FILE, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    raw[c["brand_name"]] = _resolve_mock_brands(raw)
    # NOTE: import_csv.py처럼 (브랜드, 원본 번호, 모델명)이 처음 나온 순서로 1부터 번호를 매긴다.
    #       그래서 mock의 model_code가 DB의 vehicle_model_code와 같다.
    model_keys = [c["brand_name"], c["source_code"], c["model_name"]]
    model_code = raw.groupby(model_keys, sort=False).ngroup() + 1
    table = {name: raw[c[name]] for name in STANDARD_COLUMNS if name != "model_code"}
    table["model_code"] = model_code
    return pd.DataFrame(table)[STANDARD_COLUMNS]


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


def _sales_sql() -> str:
    """판매 실적을 표준 이름으로 읽는 SELECT 문을 schema_map으로 만든다.

    Args:
        없음

    Returns:
        SQL 문자열.
    """
    select = ", ".join(f"`{table}`.`{col}` AS `{name}`" for name, (table, col) in sm.SALES_COLUMNS.items())
    return (
        f"SELECT {select} FROM `{sm.SALES_TABLE}`"
        f" JOIN `{sm.MODEL_TABLE}` ON `{sm.MODEL_TABLE}`.`{sm.MODEL_KEY}` = `{sm.SALES_TABLE}`.`{sm.MODEL_KEY}`"
        f" JOIN `{sm.BRAND_TABLE}` ON `{sm.BRAND_TABLE}`.`{sm.BRAND_KEY}` = `{sm.MODEL_TABLE}`.`{sm.BRAND_KEY}`"
    )


def _read_mysql() -> pd.DataFrame:
    """MySQL에서 판매 실적을 표준 이름 표로 읽는다.

    Args:
        없음

    Returns:
        표준 이름 컬럼(STANDARD_COLUMNS)을 가진 판매 실적 표. 값은 정리 전 상태.
    """
    connection = _connect()
    try:
        cursor = connection.cursor()
        cursor.execute(_sales_sql())
        rows = cursor.fetchall()
        cursor.close()
    finally:
        connection.close()
    return pd.DataFrame(rows, columns=STANDARD_COLUMNS)


# ── 3. 공통 정리 ──
def _clean(table: pd.DataFrame) -> pd.DataFrame:
    """숫자 변환, 순위에서 뺄 행 제거, 연월(period) 추가를 한다.

    Args:
        table: _read_mock() 또는 _read_mysql()의 결과.

    Returns:
        정리된 판매 실적 표. period = 연도*100 + 월 (예: 202401).
    """
    df = table.copy()
    for name in NUMBER_COLUMNS:
        df[name] = pd.to_numeric(df[name], errors="coerce").fillna(0).astype("int64")
    for name in ("model_name", "brand_name", "image_url"):
        df[name] = df[name].fillna("").astype(str).str.strip()
    keep = (
        (df["model_name"] != "")
        & ~df["brand_name"].isin(sm.EXCLUDED_BRANDS)
        & ~df["model_name"].isin(sm.EXCLUDED_MODEL_NAMES)
    )
    df = df[keep].copy()
    df["period"] = df["year"] * 100 + df["month"]
    return df.reset_index(drop=True)


@st.cache_data(ttl=600, show_spinner=False)
def _load_sales(source: str) -> pd.DataFrame:
    """데이터 소스에서 판매 실적을 읽어 정리한다. (10분 캐시)

    Args:
        source: "mock" 또는 "mysql". settings.DATA_SOURCE 값.

    Returns:
        정리된 판매 실적 표.
    """
    raw = _read_mysql() if source == "mysql" else _read_mock()
    return _clean(raw)


# ── 4. 화면용 함수 ──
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

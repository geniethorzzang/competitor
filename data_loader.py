# data_loader.py: CSV/Excel 로드, 컬럼 정규화, 품목 목록 및 선택 품목 1행 반환

from __future__ import annotations

import io
from typing import Optional

import pandas as pd


# 예제4_경쟁사가격비교 등과 호환되는 표준 컬럼명 (다양한 표기 허용)
STANDARD_COLUMNS = {
    "no": "No",
    "품목": "품목",
    "품목명": "품목",
    "제품": "품목",
    "제품명": "품목",
    "당사단가(usd)": "당사단가(USD)",
    "당사단가(USD)": "당사단가(USD)",
    "당사단가": "당사단가(USD)",
    "당사단가(usd)": "당사단가(USD)",
    "당사 단가(usd)": "당사단가(USD)",
    "당사 단가(USD)": "당사단가(USD)",
    "경쟁a단가": "경쟁A단가",
    "경쟁A단가": "경쟁A단가",
    "경쟁b단가": "경쟁B단가",
    "경쟁B단가": "경쟁B단가",
    "경쟁c단가": "경쟁C단가",
    "경쟁C단가": "경쟁C단가",
    "업계평균": "업계평균",
    "당사포지션": "당사포지션",
    "moq": "MOQ",
    "납기(일)": "납기(일)",
    "납기일": "납기(일)",
    "보증(년)": "보증(년)",
    "보증년": "보증(년)",
    "클레임률(%)": "클레임률(%)",
    "클레임률": "클레임률(%)",
    "주요차별점": "주요차별점",
}

# 숫자로 정규화할 컬럼
NUMERIC_COLUMNS = [
    "당사단가(USD)",
    "경쟁A단가",
    "경쟁B단가",
    "경쟁C단가",
    "업계평균",
    "MOQ",
    "납기(일)",
    "보증(년)",
    "클레임률(%)",
]


def _normalize_column_name(name: str) -> str:
    """공백·BOM·줄바꿈 제거."""
    if not isinstance(name, str):
        return ""
    s = name.strip().strip("\ufeff").replace("\r", "").replace("\n", "").strip()
    return s


def _normalize_key_for_match(name: str) -> str:
    """매칭용: 공백 제거, 전각 괄호를 반각으로, 소문자(영문 부분)."""
    if not isinstance(name, str):
        return ""
    s = name.strip()
    # 전각 괄호 → 반각
    s = s.replace("\uFF08", "(").replace("\uFF09", ")")
    s = s.replace("（", "(").replace("）", ")")
    # 모든 공백 제거
    s = "".join(s.split())
    # 영문 소문자 (USD 등)
    s = s.replace("USD", "usd").replace("MOQ", "moq")
    return s


def _map_columns(df: pd.DataFrame) -> pd.DataFrame:
    """실제 컬럼명을 표준 컬럼명으로 매핑 (예제4_경쟁사가격비교 등 호환)."""
    mapping: dict[str, str] = {}
    std_values = set(STANDARD_COLUMNS.values())
    # 표준명의 정규화 키 → 표준명
    std_keys: dict[str, str] = {}
    for std_key, std_val in STANDARD_COLUMNS.items():
        k = _normalize_key_for_match(std_key)
        std_keys[k] = std_val

    for col in df.columns:
        col_clean = _normalize_column_name(str(col))
        n = col_clean
        if n in std_values:
            mapping[col] = n
            continue
        key = _normalize_key_for_match(col_clean)
        if key in std_keys:
            mapping[col] = std_keys[key]
            continue
        # 부분 일치: 실제 컬럼이 더 긴 경우 (예: "당사 단가(USD)")
        for std_key, std_val in std_keys.items():
            if std_key in key or key in std_key:
                mapping[col] = std_val
                break
        if col not in mapping:
            mapping[col] = col
    df = df.rename(columns=mapping)
    return df


def _read_excel_with_flexible_header(buf: io.BytesIO) -> pd.DataFrame:
    """엑셀 로드 시 첫 행이 제목인 경우(헤더가 2행)도 처리."""
    df0 = pd.read_excel(buf, engine="openpyxl", header=0)
    df0_mapped = _map_columns(df0.copy())
    required = ["품목", "당사단가(USD)"]
    if all(c in df0_mapped.columns for c in required):
        return df0
    buf.seek(0)
    df1 = pd.read_excel(buf, engine="openpyxl", header=1)
    if df1.empty or len(df1.columns) < 2:
        return df0
    df1_mapped = _map_columns(df1.copy())
    if all(c in df1_mapped.columns for c in required):
        return df1
    return df0


def _to_numeric_series(s: pd.Series) -> pd.Series:
    """문자열 숫자(쉼표 등) 정리 후 numeric 변환."""
    if s.dtype == "object":
        s = s.astype(str).str.replace(",", "").str.replace(" ", "").str.strip()
    return pd.to_numeric(s, errors="coerce")


def load_uploaded_file(file) -> tuple[Optional[pd.DataFrame], Optional[str]]:
    """
    업로드된 파일(CSV/Excel)을 로드하고 표준 컬럼으로 정규화.
    반환: (DataFrame, None) 성공 시, (None, 에러메시지) 실패 시.
    """
    if file is None:
        return None, "파일이 없습니다."

    try:
        raw = file.read()
        file.seek(0)
    except Exception as e:
        return None, f"파일 읽기 실패: {e}"

    try:
        if file.name.lower().endswith(".csv"):
            df = pd.read_csv(io.BytesIO(raw), encoding="utf-8-sig")
        elif file.name.lower().endswith((".xlsx", ".xls")):
            df = _read_excel_with_flexible_header(io.BytesIO(raw))
        else:
            return None, "지원 형식: CSV, XLSX"
    except Exception as e:
        return None, f"파일 파싱 실패: {e}"

    if df is None or df.empty:
        return None, "파일 내용이 비어 있거나 헤더를 찾을 수 없습니다."

    df = _map_columns(df)

    # 필수 컬럼: 품목, 당사단가(USD)
    required = ["품목", "당사단가(USD)"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        return None, f"필수 컬럼이 없습니다: {', '.join(missing)}. 필요: No, 품목, 당사단가(USD), 경쟁A/B/C단가, 업계평균, 당사포지션, MOQ, 납기(일), 보증(년), 클레임률(%), 주요차별점"

    # 숫자 컬럼 정규화
    for col in NUMERIC_COLUMNS:
        if col in df.columns:
            df[col] = _to_numeric_series(df[col])

    return df, None


def get_product_list(df: pd.DataFrame) -> list[str]:
    """품목 컬럼에서 중복 제거·정렬된 품목 목록 반환."""
    if "품목" not in df.columns:
        return []
    items = df["품목"].dropna().astype(str).str.strip().unique().tolist()
    return sorted([i for i in items if i and i.lower() != "nan"])


def get_product_row(df: pd.DataFrame, product_name: str) -> Optional[pd.Series]:
    """선택한 품목에 해당하는 1행 반환. 없으면 None."""
    if "품목" not in df.columns or not product_name:
        return None
    mask = df["품목"].astype(str).str.strip() == product_name.strip()
    if not mask.any():
        return None
    return df.loc[mask].iloc[0]

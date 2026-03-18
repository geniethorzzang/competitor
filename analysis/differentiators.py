# analysis/differentiators.py: 주요차별점 출력 + 납기/보증/클레임률 조건부 강조

from __future__ import annotations

from typing import Optional

import pandas as pd


def _safe_float(val, default: Optional[float] = None) -> Optional[float]:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def get_differentiators(row: pd.Series) -> list[str]:
    """
    우리 제품이 강조해야 할 핵심 차별점 목록 반환.
    1) 주요차별점 컬럼 값 최우선
    2) 납기 ≤ 20일, 보증 ≥ 3년, 클레임률 < 2% 자동 강조
    """
    result: list[str] = []

    # 1순위: 주요차별점
    diff = row.get("주요차별점")
    if pd.notna(diff) and str(diff).strip():
        result.append(str(diff).strip())

    # 2순위: 자동 추출
    lead = _safe_float(row.get("납기(일)"))
    if lead is not None and lead <= 20:
        result.append(f"납기 **{int(lead)}일**로 업계 최단 수준")

    warranty = _safe_float(row.get("보증(년)"))
    if warranty is not None and warranty >= 3:
        result.append(f"보증 **{int(warranty)}년** 제공")

    claim = _safe_float(row.get("클레임률(%)"))
    if claim is not None and claim < 2:
        result.append(f"클레임률 **{claim}%**로 품질 신뢰")

    return result

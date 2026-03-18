# analysis/negotiation_args.py: TCO·안정성·고유가치 협상 논거 3가지 조건부 생성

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


def _fmt(val, default: str = "N/A") -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return default
    if isinstance(val, float):
        if val == int(val):
            return str(int(val))
        return f"{val:.1f}"
    return str(val).strip() or default


def get_negotiation_arguments(row: pd.Series) -> list[str]:
    """
    가격 협상 시 활용할 논거 3가지 문장 리스트 반환.
    [논거 1: TCO/가성비], [논거 2: 안정성·리스크], [논거 3: 고유 가치]
    """
    ours = _safe_float(row.get("당사단가(USD)"))
    avg = _safe_float(row.get("업계평균"))
    warranty = _safe_float(row.get("보증(년)"))
    claim = _safe_float(row.get("클레임률(%)"))
    lead = _safe_float(row.get("납기(일)"))
    diff = row.get("주요차별점")
    diff_str = _fmt(diff, "해당 데이터 없음") if pd.notna(diff) and str(diff).strip() else "해당 데이터 없음"

    args: list[str] = []

    # 논거 1: TCO / 가성비
    if ours is not None and avg is not None and avg > 0:
        if ours > avg:
            w = _fmt(warranty, "N")
            c = _fmt(claim, "N")
            args.append(
                f"초기 도입가는 높지만 보증기간({w}년)과 낮은 클레임률({c}%)을 고려하면 "
                "장기적인 유지보수 비용(TCO) 측면에서 훨씬 유리합니다."
            )
        else:
            pct = (avg - ours) / avg * 100
            args.append(
                f"경쟁사 대비 약 {pct:.1f}% 저렴하면서도 동등 이상의 품질을 제공하는 압도적 가성비를 제공합니다."
            )
    else:
        args.append(
            "당사 단가·업계평균 데이터가 있어야 TCO/가성비 논거를 생성할 수 있습니다. "
            "데이터를 확인해 주세요."
        )

    # 논거 2: 안정성 및 리스크 최소화
    lead_s = _fmt(lead, "N")
    claim_s = _fmt(claim, "N")
    args.append(
        f"납기 {lead_s}일 준수와 클레임률 {claim_s}% 수준으로, "
        "납기 지연이나 불량으로 인한 기회비용 손실을 원천 차단할 수 있습니다."
    )

    # 논거 3: 고유 가치
    args.append(
        f"「{diff_str}」. "
        "이러한 부가 가치는 단순 단가 차이로 환산할 수 없는 당사만의 대체 불가능한 강점입니다."
    )

    return args

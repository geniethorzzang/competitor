# analysis/price_positioning.py: 포지션 판정, 요약 문장, Plotly Bar Chart 생성

from __future__ import annotations

from typing import Optional

import pandas as pd
import plotly.graph_objects as go

PRICE_COLUMNS = [
    "당사단가(USD)",
    "경쟁A단가",
    "경쟁B단가",
    "경쟁C단가",
    "업계평균",
]


def _safe_float(val, default: Optional[float] = None) -> Optional[float]:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def get_price_position_summary(row: pd.Series) -> tuple[str, str]:
    """
    당사 단가 vs 업계평균·경쟁사 비교 후 포지션(최저가/중간가/프리미엄)과 요약 문장 반환.
    반환: (포지션 라벨, 요약 문장)
    """
    ours = _safe_float(row.get("당사단가(USD)"))
    avg = _safe_float(row.get("업계평균"))

    if ours is None:
        return "데이터 없음", "당사 단가 데이터가 없어 포지션을 판단할 수 없습니다."

    prices: list[tuple[str, Optional[float]]] = []
    for col in PRICE_COLUMNS:
        if col not in row.index:
            continue
        v = _safe_float(row[col])
        if v is not None:
            if col == "당사단가(USD)":
                label = "당사"
            elif col == "업계평균":
                label = "업계평균"
            else:
                label = col.replace("단가", "").strip()  # 경쟁A, 경쟁B, 경쟁C
            prices.append((label, v))

    if not prices:
        return "데이터 없음", "비교할 가격 데이터가 없습니다."

    valid_prices = [(lbl, v) for lbl, v in prices if v is not None]
    if not valid_prices:
        return "데이터 없음", "비교할 가격 데이터가 없습니다."

    others = [v for (lbl, v) in valid_prices if lbl != "당사"]
    if not others:
        position = "데이터 없음"
    else:
        min_other = min(others)
        max_other = max(others)
        if ours < min_other:
            position = "최저가"
        elif ours > max_other:
            position = "프리미엄"
        else:
            position = "중간가"

    # 요약 문장: 업계평균 대비 %
    if avg is not None and avg > 0:
        pct = (ours - avg) / avg * 100
        if position == "최저가":
            summary = f"당사는 업계평균 대비 약 {abs(pct):.1f}% 낮은 **최저가** 포지션으로, 가격 경쟁력이 뛰어납니다."
        elif position == "프리미엄":
            summary = f"당사는 업계평균 대비 약 {pct:.1f}% 높은 **프리미엄** 포지션으로, 가치 기반 설득이 유리합니다."
        else:
            summary = f"당사는 업계평균 대비 약 {pct:+.1f}% 수준의 **중간가** 포지션입니다."
    else:
        summary = f"당사 포지션: **{position}** (업계평균 데이터 없음)"

    return position, summary


def build_price_bar_chart(row: pd.Series) -> go.Figure:
    """당사·경쟁사·업계평균 단가를 막대 차트로 그립니다. 당사 막대만 강조 색."""
    labels: list[str] = []
    values: list[float] = []
    colors: list[str] = []

    order = ["당사", "경쟁A", "경쟁B", "경쟁C", "업계평균"]
    col_map = {
        "당사": "당사단가(USD)",
        "경쟁A": "경쟁A단가",
        "경쟁B": "경쟁B단가",
        "경쟁C": "경쟁C단가",
        "업계평균": "업계평균",
    }

    for lbl in order:
        col = col_map.get(lbl)
        if col not in row.index:
            continue
        v = _safe_float(row[col])
        if v is not None:
            labels.append(lbl)
            values.append(v)
            colors.append("#1f77b4" if lbl == "당사" else "rgba(150,150,150,0.7)")

    if not labels:
        fig = go.Figure()
        fig.add_annotation(text="표시할 가격 데이터가 없습니다.", xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False)
        return fig

    fig = go.Figure(
        data=[
            go.Bar(
                x=labels,
                y=values,
                marker_color=colors,
                text=[f"${v:,.0f}" for v in values],
                textposition="outside",
            )
        ]
    )
    fig.update_layout(
        title="가격 비교 (USD)",
        xaxis_title="",
        yaxis_title="단가 (USD)",
        template="plotly_white",
        showlegend=False,
        margin=dict(b=80, t=50),
    )
    return fig

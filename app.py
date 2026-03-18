# app.py: 경쟁사 가격 비교 B2B 영업 지원 Streamlit 앱

from __future__ import annotations

import pandas as pd
import streamlit as st

from data_loader import (
    get_product_list,
    get_product_row,
    load_uploaded_file,
)
from analysis.price_positioning import (
    build_price_bar_chart,
    get_price_position_summary,
)
from analysis.differentiators import get_differentiators
from analysis.negotiation_args import get_negotiation_arguments


st.set_page_config(
    page_title="경쟁사 가격 비교 · B2B 영업 지원",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("경쟁사 가격 비교 · B2B 영업 지원")
st.caption("데이터를 업로드하고 품목을 선택하면 가격 포지셔닝, 차별점, 협상 논거를 자동 도출합니다.")

# ----- 사이드바: 파일 업로드, 품목 선택 -----
with st.sidebar:
    st.header("데이터 입력")
    uploaded = st.file_uploader(
        "경쟁사 가격 비교 데이터 (CSV / Excel)",
        type=["csv", "xlsx", "xls"],
        help="No, 품목, 당사단가(USD), 경쟁A/B/C단가, 업계평균, MOQ, 납기(일), 보증(년), 클레임률(%), 주요차별점 컬럼을 포함해 주세요.",
    )

    df = None
    err = None
    if uploaded:
        df, err = load_uploaded_file(uploaded)
        if err:
            st.error(err)
        elif df is not None:
            st.session_state["competitor_df"] = df
            products = get_product_list(df)
            if not products:
                st.warning("품목 데이터가 없습니다. '품목' 컬럼을 확인해 주세요.")
            else:
                selected = st.selectbox(
                    "품목 선택",
                    options=products,
                    key="product_select",
                )
                st.session_state["selected_product"] = selected
                st.success(f"품목 **{selected}** 선택됨")

if not uploaded:
    st.info("👈 좌측 사이드바에서 **경쟁사 가격 비교 데이터(CSV/Excel)** 를 업로드한 뒤, 품목을 선택해 주세요.")
    st.stop()

if err:
    st.stop()

df = st.session_state.get("competitor_df")
if df is None:
    st.warning("데이터를 불러오는 중이거나 로드에 실패했습니다. 파일을 다시 업로드해 주세요.")
    st.stop()

products = get_product_list(df)
if not products:
    st.warning("품목 목록이 비어 있습니다.")
    st.stop()

# 사이드바에서 선택한 품목 사용 (세션에 없으면 첫 번째 품목)
selected = st.session_state.get("selected_product") or st.session_state.get("product_select") or products[0]
if selected not in products:
    selected = products[0]

row = get_product_row(df, selected)
if row is None:
    st.warning("선택한 품목에 해당하는 데이터가 없습니다.")
    st.stop()

# ----- 메인: 지표 요약 -----
position, summary = get_price_position_summary(row)
def _metric_val(num) -> str:
    if num is None or (isinstance(num, float) and pd.isna(num)):
        return "—"
    try:
        f = float(num)
        return f"{f:,.0f}" if f == int(f) else f"{f:,.1f}"
    except (TypeError, ValueError):
        return str(num) if num else "—"

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("당사 단가 (USD)", _metric_val(row.get("당사단가(USD)")))
with col2:
    st.metric("업계 평균 (USD)", _metric_val(row.get("업계평균")))
with col3:
    st.metric("포지션", position)
with col4:
    lead = row.get("납기(일)")
    st.metric("납기 (일)", f"{int(lead)}" if lead is not None and not pd.isna(lead) else "—")

st.markdown(f"**요약:** {summary}")

# ----- 가격 비교 차트 -----
st.subheader("가격 포지셔닝")
fig = build_price_bar_chart(row)
st.plotly_chart(fig, use_container_width=True)

# ----- 핵심 차별점 -----
st.subheader("우리 제품이 강조해야 할 핵심 차별점")
diffs = get_differentiators(row)
if diffs:
    for d in diffs:
        st.markdown(f"- {d}")
else:
    st.markdown("*주요차별점 및 자동 추출 항목이 없습니다. 납기(일), 보증(년), 클레임률(%), 주요차별점 데이터를 확인해 주세요.*")

# ----- 협상 논거 3가지 -----
st.subheader("가격 협상 시 활용할 수 있는 논거 3가지")
args = get_negotiation_arguments(row)
titles = ["**논거 1: TCO(총소유비용) / 가성비**", "**논거 2: 안정성 및 리스크 최소화**", "**논거 3: 고유 가치**"]
for i, (title, body) in enumerate(zip(titles, args)):
    st.markdown(f"{title}  \n{body}")

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ------------------------------------------------------------------
# 기본 설정
# ------------------------------------------------------------------
st.set_page_config(
    page_title="전력 관제실 · 최대전력 수급 비교",
    page_icon="⚡",
    layout="wide",
)

MONTHS = ["1월", "2월", "3월", "4월", "5월", "6월", "7월", "8월", "9월", "10월", "11월", "12월"]
PALETTE = ["#FFB454", "#5EEAD4", "#F472B6", "#A78BFA"]
RECORD_COLOR = "#FF6B6B"

# ------------------------------------------------------------------
# 스타일 (사이트와 톤을 맞춘 다크 · 앰버 테마)
# ------------------------------------------------------------------
st.markdown(
    """
    <style>
    .stApp { background-color: #0A1420; }
    h1, h2, h3 { font-family: 'Georgia', serif; }
    .eyebrow {
        font-family: monospace; font-size: 0.8rem; letter-spacing: 0.18em;
        color: #FFB454; text-transform: uppercase; margin-bottom: 0.2rem;
    }
    .source-note {
        font-family: monospace; font-size: 0.78rem; color: #5C7392;
    }
    div[data-testid="stMetric"] {
        background-color: #0F1E30; border: 1px solid rgba(148,197,255,0.16);
        border-radius: 10px; padding: 14px 16px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------
# 데이터 로드
# ------------------------------------------------------------------
@st.cache_data
def load_data():
    df = pd.read_csv("data/power_data.csv", dtype={"연도": str})
    df = df.set_index("연도")
    df = df.sort_index(key=lambda idx: idx.astype(int))
    return df

df = load_data()
years = list(df.index)

def annual_max(year):
    row = df.loc[year].dropna()
    if row.empty:
        return None, None
    return row.max(), row.idxmax()

annual_summary = pd.DataFrame(
    [{"연도": y, "최대전력": annual_max(y)[0], "기록월": annual_max(y)[1]} for y in years]
).dropna(subset=["최대전력"])

record_row = annual_summary.loc[annual_summary["최대전력"].idxmax()]
record_year = record_row["연도"]
record_month = record_row["기록월"]
record_value = record_row["최대전력"]

# ------------------------------------------------------------------
# 헤더
# ------------------------------------------------------------------
st.markdown('<div class="eyebrow">POWER GRID · MONTHLY PEAK LOAD</div>', unsafe_allow_html=True)
st.title("⚡ 전력 관제실")
st.write(
    "1993년부터 지금까지의 월별 최대전력(MW) 실적을 한눈에 비교합니다. "
    "연도를 선택해 겹쳐보고, 역대 최고 기록이 언제 세워졌는지 확인하세요."
)
st.markdown(
    '<div class="source-note">DATA — 전력거래소(KPX) 전력통계정보시스템(EPSIS) · 최대전력 월별 실적, 단위 MW</div>',
    unsafe_allow_html=True,
)
st.divider()

# ------------------------------------------------------------------
# 상단 지표 카드
# ------------------------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("역대 최고 전력수요", f"{record_value:,.0f} MW", f"{record_year}년 {record_month}")
c2.metric("가장 오래된 기록", f"{years[0]}년")
c3.metric("가장 최근 기록", f"{years[-1]}년")
latest_complete_year = annual_summary["연도"].iloc[-1]
c4.metric(
    f"{latest_complete_year}년 최고",
    f"{annual_summary['최대전력'].iloc[-1]:,.0f} MW",
)

st.divider()

# ------------------------------------------------------------------
# 01. 연도별 최고 전력수요 추이
# ------------------------------------------------------------------
st.header("01 · 연도별 최고 전력수요 추이")
st.caption("매년 12개월 중 가장 높았던 전력수요(연간 최대전력)입니다. 막대에 마우스를 올리면 정확한 수치를 볼 수 있어요.")

year_range = st.slider(
    "표시할 연도 범위",
    min_value=int(years[0]),
    max_value=int(years[-1]),
    value=(int(years[0]), int(years[-1])),
)
range_df = annual_summary[
    (annual_summary["연도"].astype(int) >= year_range[0])
    & (annual_summary["연도"].astype(int) <= year_range[1])
]

bar_colors = [RECORD_COLOR if y == record_year else "#FFB454" for y in range_df["연도"]]

fig_annual = go.Figure(
    go.Bar(
        x=range_df["연도"],
        y=range_df["최대전력"],
        marker_color=bar_colors,
        customdata=range_df["기록월"],
        hovertemplate="%{x}년<br>%{y:,.0f} MW · %{customdata}<extra></extra>",
    )
)
fig_annual.update_layout(
    plot_bgcolor="#0F1E30",
    paper_bgcolor="rgba(0,0,0,0)",
    font_color="#E8F1FF",
    height=420,
    margin=dict(t=10, l=10, r=10, b=10),
    xaxis=dict(gridcolor="rgba(148,197,255,0.08)", type="category"),
    yaxis=dict(gridcolor="rgba(148,197,255,0.08)", title="MW"),
)
st.plotly_chart(fig_annual, use_container_width=True)

st.divider()

# ------------------------------------------------------------------
# 02. 연도별 월별 비교
# ------------------------------------------------------------------
st.header("02 · 연도별 월별 비교")
st.caption("최대 4개 연도를 골라 1월~12월 전력수요 곡선을 겹쳐 비교해보세요.")

default_years = years[-4:-1] if len(years) >= 4 else years
selected_years = st.multiselect(
    "비교할 연도 선택 (최대 4개)",
    options=years,
    default=default_years,
    max_selections=4,
)

if selected_years:
    fig_line = go.Figure()
    for i, y in enumerate(selected_years):
        fig_line.add_trace(
            go.Scatter(
                x=MONTHS,
                y=df.loc[y].values,
                mode="lines+markers",
                name=f"{y}년",
                line=dict(color=PALETTE[i % len(PALETTE)], width=2.5),
                marker=dict(size=6),
                connectgaps=False,
                hovertemplate="%{x} · %{y:,.0f} MW<extra>%{fullData.name}</extra>",
            )
        )
    fig_line.update_layout(
        plot_bgcolor="#0F1E30",
        paper_bgcolor="rgba(0,0,0,0)",
        font_color="#E8F1FF",
        height=420,
        margin=dict(t=10, l=10, r=10, b=10),
        xaxis=dict(gridcolor="rgba(148,197,255,0.08)"),
        yaxis=dict(gridcolor="rgba(148,197,255,0.08)", title="MW"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        hovermode="x unified",
    )
    st.plotly_chart(fig_line, use_container_width=True)

    cards = st.columns(len(selected_years))
    for col, y, color in zip(cards, selected_years, PALETTE):
        v, m = annual_max(y)
        col.markdown(
            f"""
            <div style="background:#0F1E30;border:1px solid rgba(148,197,255,0.16);
                        border-radius:8px;padding:12px 14px;font-family:monospace;">
                <span style="display:inline-block;width:10px;height:10px;border-radius:50%;
                             background:{color};margin-right:6px;"></span><b>{y}년</b><br>
                <span style="color:#8FA6C4;font-size:0.85rem;">연간 최고
                <b style="color:{color};">{v:,.0f} MW</b></span><br>
                <span style="color:#8FA6C4;font-size:0.85rem;">기록 월 {m}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
else:
    st.info("비교할 연도를 하나 이상 선택해주세요.")

st.divider()

# ------------------------------------------------------------------
# 03. 원자료
# ------------------------------------------------------------------
st.header("03 · 원자료")
st.caption("전체 연도·월별 원자료입니다. 각 연도(행)에서 가장 높은 값은 강조 표시됩니다.")

with st.expander("표 펼치기 / 접기"):
    def highlight_row_max(row):
        m = row.max(skipna=True)
        return ["color:#FFB454;font-weight:700;" if v == m else "" for v in row]

    styled = df.sort_index(key=lambda idx: idx.astype(int), ascending=False).style.apply(
        highlight_row_max, axis=1
    ).format(precision=0, na_rep="–")
    st.dataframe(styled, use_container_width=True, height=460)

    csv_bytes = df.to_csv().encode("utf-8-sig")
    st.download_button(
        "CSV로 다운로드",
        data=csv_bytes,
        file_name="power_max_monthly.csv",
        mime="text/csv",
    )

st.divider()
st.caption(
    "이 대시보드의 데이터는 전력거래소 EPSIS에서 내려받은 월별 최대전력 실적을 그대로 사용합니다 "
    "(값이 없는 달은 빈 칸으로 처리). · Streamlit Community Cloud로 배포되었습니다."
)

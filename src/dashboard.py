import streamlit as st
import yfinance as yf
import requests
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime, timedelta

# 페이지 기본 설정
st.set_page_config(page_title="데일리 마켓 대시보드", page_icon="📊", layout="wide")

st.title("📊 Daily Investment Dashboard")
st.caption(f"조회 기준 시각 (로컬): {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
st.markdown("---")

# =====================================================================
# 데이터 조회 함수들
# =====================================================================

@st.cache_data(ttl=3600)
def get_today_summary():
    """상단 메트릭용 전일 대비 데이터"""
    tickers = {
        "VIX": "^VIX",
        "USD/KRW": "USDKRW=X",
        "Dollar_Index": "DX-Y.NYB",
        "US_10Y_Yield": "^TNX"
    }
    summary = {}
    for name, ticker in tickers.items():
        try:
            data = yf.Ticker(ticker).history(period="2d")
            if not data.empty and len(data) >= 2:
                current_val = data['Close'].iloc[-1]
                prev_val = data['Close'].iloc[-2]
                delta = current_val - prev_val
                summary[name] = (current_val, delta)
            else:
                summary[name] = ("Error", 0.0)
        except Exception:
            summary[name] = ("Error", 0.0)
    return summary

@st.cache_data(ttl=3600)
def get_today_fng():
    """공포 탐욕 지수 당일 수치 및 분류 가져오기"""
    try:
        url = "https://api.alternative.me/fng/?limit=1"
        response = requests.get(url).json()
        value = int(response['data'][0]['value'])
        return value
    except Exception:
        return None

# 당일 요약 데이터 로드
summary_data = get_today_summary()
fng_val = get_today_fng()

# =====================================================================
# 상단 영역: 한눈에 보는 요약 지표
# =====================================================================

col1, col2, col3 = st.columns(3)
with col1:
    st.subheader("💡 시장 심리")
    vix_val, vix_delta = summary_data.get("VIX", ("Error", 0.0))
    if isinstance(vix_val, float):
        st.metric("VIX (변동성 지수)", f"{vix_val:.2f}", f"{vix_delta:.2f}", delta_color="inverse")
    else:
        st.metric("VIX", "Error")
        
    # 공포 탐욕 지수 조건부 색상 지정 및 출력
    if fng_val is not None:
        if fng_val <= 25:
            color = "🔴 극도의 공포 (Extreme Fear)"
        elif fng_val <= 45:
            color = "🟠 공포 (Fear)"
        elif fng_val <= 55:
            color = "🟡 중립 (Neutral)"
        elif fng_val <= 75:
            color = "🟢 탐욕 (Greed)"
        else:
            color = "🔥 극도의 탐욕 (Extreme Greed)"
            
        st.metric("Fear & Greed Index", f"{fng_val}점", color)
    else:
        st.metric("Fear & Greed Index", "Error")

with col2:
    st.subheader("💵 환율 및 달러")
    krw_val, krw_delta = summary_data.get("USD/KRW", ("Error", 0.0))
    if isinstance(krw_val, float):
        st.metric("원/달러 환율", f"{krw_val:.2f} 원", f"{krw_delta:.2f} 원")
    dxy_val, dxy_delta = summary_data.get("Dollar_Index", ("Error", 0.0))
    if isinstance(dxy_val, float):
        st.metric("달러 인덱스 (DXY)", f"{dxy_val:.2f}", f"{dxy_delta:.2f}")

with col3:
    st.subheader("🏦 글로벌 금리 (10년물)")
    us10_val, us10_delta = summary_data.get("US_10Y_Yield", ("Error", 0.0))
    if isinstance(us10_val, float):
        st.metric("미국 10년물 국채 금리", f"{us10_val:.3f} %", f"{us10_delta:.3f} %")
    st.metric("일본 10년물 국채 금리 (참고)", "1.020 %")

# 공포-탐욕 지수 직관적 가이드 테이블 추가
st.markdown("#### 🎯 공포 & 탐욕 지수 매매 가이드")
fng_table = """
| 점수 구간 | 시장 상태 | 투자 심리 의미 | 대응 전략 비유 |
| :---: | :---: | :--- | :--- |
| **0 ~ 25** | 🔴 극도의 공포 | 시장이 패닉에 빠져 무차별 매도 중 | **"남들이 공포에 질렸을 때 욕심을 내라" (매수 기회 탐색)** |
| **26 ~ 45** | 🟠 공포 | 투자자들이 위축되고 주가가 하락 압력을 받음 | 분할 매수 관점 접근 가능 |
| **46 ~ 55** | 🟡 중립 | 방향성 탐색 구간, 관망세 짙음 | 기존 포지션 유지 및 대기 |
| **56 ~ 75** | 🟢 탐욕 | 주가 상승으로 인해 포모(FOMO) 현상 발생 시작 | 추격 매수 자제, 리스크 관리 |
| **76 ~ 100** | 🔥 극도의 탐욕 | 시장이 미쳐 날뛰는 중, 거품 경보 | **"남들이 탐욕을 부릴 때 공포를 느껴라" (익절 및 현금화)** |
"""
st.markdown(fng_table)
st.markdown("---")

# =====================================================================
# 중단 영역: 기간 선택 박스 (Date Input)
# =====================================================================
st.subheader("📅 차트 조회 기간 설정")

default_start = datetime.now() - timedelta(days=30)
default_end = datetime.now()

date_range = st.date_input(
    "조회할 범위를 선택하세요 (시작일과 종료일을 각각 클릭)",
    value=(default_start, default_end),
    max_value=datetime.now()
)

# 역사적 데이터 조회 함수 (들여쓰기 오류 방지 및 S&P500 추가)
@st.cache_data(ttl=600)
def get_historical_data(start, end):
    tickers = {
        "VIX": "^VIX",
        "USD/KRW": "USDKRW=X",
        "Dollar_Index": "DX-Y.NYB",
        "US_10Y_Yield": "^TNX",
        "SP500": "^GSPC"
    }
    histories = {}
    for name, ticker in tickers.items():
        try:
            data = yf.Ticker(ticker).history(start=start, end=end)
            if not data.empty:
                df = data.reset_index()
                df['Date_Str'] = df['Date'].dt.strftime('%Y-%m-%d')
                histories[name] = df
        except Exception:
            pass
    return histories

@st.cache_data(ttl=600)
def get_historical_fng(limit):
    try:
        url = f"https://api.alternative.me/fng/?limit={limit}"
        response = requests.get(url).json()
        dates = [datetime.fromtimestamp(int(x['timestamp'])).strftime('%Y-%m-%d') for x in response['data']][::-1]
        values = [int(x['value']) for x in response['data']][::-1]
        return pd.DataFrame({"Date_Str": dates, "FNG_Value": values})
    except Exception:
        return pd.DataFrame()

# 날짜 범위가 정상적으로 지정되었을 때만 처리
if len(date_range) == 2:
    start_date, end_date = date_range
    start_str = start_date.strftime('%Y-%m-%d')
    end_str = (end_date + timedelta(days=1)).strftime('%Y-%m-%d')
    
    delta_days = (end_date - start_date).days + 2

    histories = get_historical_data(start_str, end_str)
    fng_df = get_historical_fng(delta_days)

    st.markdown(f"**📊 현재 차트 조회 기간:** `{start_str}` ~ `{end_date.strftime('%Y-%m-%d')}`")
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["📉 VIX", "📊 Fear & Greed + S&P500", "💱 원/달러 환율", "💵 달러 인덱스", "🇺🇸 미 국채 금리"])

    with tab1:
        if "VIX" in histories and not histories["VIX"].empty:
            fig = px.line(histories["VIX"], x='Date', y='Close', markers=True, title="VIX Index Trend")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("해당 기간의 VIX 데이터를 불러올 수 없습니다.")

    with tab2:
        st.markdown("#### 🤔 공포 탐욕 지수와 실제 주가 지수(S&P 500) 비교")
        if not fng_df.empty and "SP500" in histories:
            merged_df = pd.merge(fng_df, histories["SP500"], on="Date_Str", how="inner")
            
            if not merged_df.empty:
                fig = go.Figure()

                # 왼쪽 Y축: Fear & Greed 점수
                fig.add_trace(go.Scatter(
                    x=merged_df['Date_Str'], y=merged_df['FNG_Value'],
                    name='Fear & Greed 점수',
                    mode='lines+markers',
                    line=dict(color='orange', width=3),
                    yaxis='y1'
                ))

                # 오른쪽 Y축: S&P 500 지수
                fig.add_trace(go.Scatter(
                    x=merged_df['Date_Str'], y=merged_df['Close'],
                    name='S&P 500 지수',
                    mode='lines',
                    line=dict(color='dodgerblue', width=2, dash='dash'),
                    yaxis='y2'
                ))

                # 최신 Plotly 문법에 맞춘 듀얼 Y축 레이아웃 구성
                fig.update_layout(
                    title="Fear & Greed vs S&P 500 결합 트렌드",
                    xaxis=dict(title="날짜"),
                    yaxis=dict(
                        title=dict(
                            text="Fear & Greed 점수 (0~100)",
                            font=dict(color="orange")
                        ),
                        tickfont=dict(color="orange"),
                        range=[0, 100]
                    ),
                    yaxis2=dict(
                        title=dict(
                            text="S&P 500 지수 ($)",
                            font=dict(color="dodgerblue")
                        ),
                        tickfont=dict(color="dodgerblue"),
                        overlaying='y',
                        side='right'
                    ),
                    legend=dict(x=0.01, y=0.99, bgcolor="rgba(255,255,255,0.5)")
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("선택한 기간에 매칭되는 결합 데이터가 부족합니다. 기간을 조금 더 늘려보세요.")
        else:
            st.warning("데이터를 불러올 수 없습니다.")

    with tab3:
        if "USD/KRW" in histories and not histories["USD/KRW"].empty:
            fig = px.line(histories["USD/KRW"], x='Date', y='Close', markers=True, title="USD/KRW Trend")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("해당 기간의 환율 데이터를 불러올 수 없습니다.")

    with tab4:
        if "Dollar_Index" in histories and not histories["Dollar_Index"].empty:
            fig = px.line(histories["Dollar_Index"], x='Date', y='Close', markers=True, title="Dollar Index Trend")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("해당 기간의 달러 인덱스 데이터를 불러올 수 없습니다.")

    with tab5:
        if "US_10Y_Yield" in histories and not histories["US_10Y_Yield"].empty:
            fig = px.line(histories["US_10Y_Yield"], x='Date', y='Close', markers=True, title="US 10Y Yield Trend")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("해당 기간의 미국 국채 금리 데이터를 불러올 수 없습니다.")
else:
    st.info("💡 달력에서 종료 날짜까지 선택 완료하시면 차트가 렌더링됩니다.")
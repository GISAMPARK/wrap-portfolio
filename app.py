import os
from datetime import datetime, timezone, timedelta
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import yfinance as yf
from functools import reduce

st.set_page_config(layout="wide", page_title="박프로의 자산관리", page_icon="logo.png")

# 👇 스마트폰·아이패드 앱 아이콘 및 반응형 화면 최적화 CSS 적용 👇
st.markdown("""
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
    <meta name="apple-mobile-web-app-title" content="박프로의 자산관리">
    <meta name="mobile-web-app-capable" content="yes">
    <link rel="apple-touch-icon" href="logo.png">
    <link rel="icon" type="image/png" sizes="192x192" href="logo.png">
    <style>
        /* 스마트폰·아이패드 가로 스크롤 및 터치 최적화 */
        div[data-testid="stMarkdownContainer"] {
            overflow-x: auto;
            -webkit-overflow-scrolling: touch;
        }
        button[data-baseweb="tab"] {
            white-space: nowrap;
        }
        @media (max-width: 1024px) {
            .main-hero {
                padding: 20px 18px !important;
                border-radius: 12px !important;
            }
            .main-hero-title {
                font-size: 22px !important;
            }
            .main-hero-sub {
                font-size: 13px !important;
            }
            div[data-testid="stMarkdownContainer"] table {
                min-width: 680px;
                font-size: 12.5px !important;
            }
            div[data-testid="stMetric"] {
                padding: 10px 12px !important;
            }
        }
        .main-hero {
            background: linear-gradient(135deg, #0F1E36 0%, #1A3358 55%, #244775 100%);
            border-radius: 16px;
            padding: 32px 36px;
            margin-bottom: 20px;
            box-shadow: 0 10px 28px rgba(15, 30, 54, 0.16);
            border-left: 6px solid #C8A96A;
            position: relative;
            overflow: hidden;
        }
        .main-hero::after {
            content: "";
            position: absolute;
            top: -40px;
            right: -40px;
            width: 220px;
            height: 220px;
            background: radial-gradient(circle, rgba(200, 169, 106, 0.18) 0%, rgba(200, 169, 106, 0) 70%);
            pointer-events: none;
        }
        .main-hero-kicker {
            color: #D8BE84;
            font-size: 13px;
            font-weight: 600;
            letter-spacing: 0.12em;
            margin-bottom: 8px;
        }
        .main-hero-title {
            color: #FFFFFF;
            font-size: 30px;
            font-weight: 700;
            margin: 0 0 8px 0;
            letter-spacing: -0.02em;
        }
        .main-hero-sub {
            color: rgba(255, 255, 255, 0.78);
            font-size: 15px;
            margin: 0;
        }
        .login-card {
            background: linear-gradient(135deg, #0F1E36 0%, #1B365D 100%);
            border-radius: 16px;
            padding: 28px 32px;
            margin-bottom: 18px;
            border-left: 5px solid #C8A96A;
            box-shadow: 0 8px 24px rgba(15, 30, 54, 0.15);
        }
        .login-card h2 {
            color: #FFFFFF;
            margin: 0 0 6px 0;
            font-size: 24px;
        }
        .login-card p {
            color: rgba(255, 255, 255, 0.8);
            margin: 0;
            font-size: 14px;
        }
        div[data-testid="stMetric"] {
            background-color: #F8FAFC;
            border: 1px solid #E6ECF5;
            border-radius: 12px;
            padding: 14px 16px;
        }
    </style>
""", unsafe_allow_html=True)
# ==========================================
# 🔒 프라이빗 보안: 비밀번호 잠금 기능
# ==========================================
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False

if not st.session_state["authenticated"]:
    st.markdown("<br><br><br>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("""
            <div class="login-card">
                <h2>박프로의 자산관리</h2>
                <p>안전한 고객 자산 현황 열람을 위해 비밀번호를 입력해 주세요.</p>
            </div>
        """, unsafe_allow_html=True)
        pwd = st.text_input("비밀번호", type="password")
        if st.button("입장하기", use_container_width=True):
            if pwd == "0311":
                st.session_state["authenticated"] = True
                st.rerun()  
            else:
                st.error("🚨 비밀번호가 틀렸습니다. 다시 확인해 주세요.")
    st.stop()  

# ==========================================
# 💡 데이터 연동 설정
# ==========================================
SHEET_ID = "1kQGu9NH2iKmBTYDMTEHxxlPnTIFOEoTyB9fN6Cf-gek"

RAP_SHEET_GID = "1303130540"
REP_SHEET_GID = "1430586087"
PENSION_SHEET_GID = "282799969"
IRP_SHEET_GID = "1167441523"
STOCK_SHEET_GID = "1558094314"
FUND_SHEET_GID = "256074588"
ISA_SHEET_GID = "1361728787"
INS_CONTRACT_GID = "1172354975"
INS_RIDER_GID = "860620239"
INS_ANALYSIS_GID = "1661505571"

def mask_name(name):
    name = str(name).strip()
    if len(name) <= 1: return name
    elif len(name) == 2: return name[0] + "*"
    else: return name[0] + "*" * (len(name) - 2) + name[-1]

def normalize_pct_series(series):
    raw = series.astype(str)
    has_pct = raw.str.contains('%', na=False)
    num = pd.to_numeric(raw.str.replace(r'[^0-9.-]', '', regex=True), errors='coerce').fillna(0)
    return num.where(has_pct | (num.abs() > 10), (num * 100)).round(2)

@st.cache_data(ttl=900)
def get_market_indices():
    indices = {"코스피": "^KS11", "코스닥": "^KQ11", "S&P 500": "^GSPC", "나스닥": "^IXIC"}
    data = {}
    for name, ticker in indices.items():
        try:
            tk = yf.Ticker(ticker)
            hist = tk.history(period="10d").dropna(subset=['Close'])
            if len(hist) >= 2:
                data[name] = (hist['Close'].iloc[-1], ((hist['Close'].iloc[-1] - hist['Close'].iloc[-2]) / hist['Close'].iloc[-2]) * 100)
            else:
                data[name] = (hist['Close'].iloc[-1] if len(hist)==1 else 0, 0.0)
        except:
            data[name] = (0, 0)
    return data

# ==========================================
# 🛡️ 데이터 로드 함수들
# ==========================================
@st.cache_data(ttl=60)
def load_rep_data():
    if not REP_SHEET_GID: return pd.DataFrame()
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={REP_SHEET_GID}"
    try:
        df = pd.read_csv(url, on_bad_lines='skip')
        if df.empty or (len(df.columns) > 0 and '<html' in str(df.columns[0]).lower()): return pd.DataFrame()
        
        df.columns = [str(c).replace('\n', '').strip() for c in df.columns]
        
        if '상품명' in df.columns:
            df['상품명'] = df['상품명'].apply(lambda x: str(x).strip())
            def is_valid(name):
                if len(name) < 2: return False
                if name in ['1M', '3M', '6M', '1Y', '(단위:억원)', '수익률', '상품명', '기준일', 'nan', 'None']: return False
                try:
                    float(name.replace(',', ''))
                    return False
                except:
                    return True
            df = df[df['상품명'].apply(is_valid)]
            
        for col in df.columns:
            if col not in ['상품명', '기준일']:
                df[col] = df[col].astype(str).str.replace(r'[^0-9.-]', '', regex=True)
                df[col] = pd.to_numeric(df[col], errors='coerce')
                
        if '기준일' in df.columns:
            df['기준일'] = pd.to_datetime(df['기준일'], errors='coerce')
        return df
    except: 
        return pd.DataFrame()

@st.cache_data(ttl=60)
def load_rap_data():
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={RAP_SHEET_GID}"
    try:
        df = pd.read_csv(url, on_bad_lines='skip')
        if df.empty or (len(df.columns) > 0 and '<html' in str(df.columns[0]).lower()): return pd.DataFrame()
        
        df.columns = [str(c).replace(' ', '').strip() for c in df.columns]
        
        if '총수익률(%)' in df.columns: df.rename(columns={'총수익률(%)': '수익률(%)'}, inplace=True)
        if '랩종류' in df.columns and '계좌명' not in df.columns: df.rename(columns={'랩종류': '계좌명'}, inplace=True)
        
        if '고객명' in df.columns:
            df['고객명'] = df['고객명'].apply(lambda x: str(x).strip())
            df = df[(df['고객명'] != '') & (df['고객명'] != 'nan') & (df['고객명'] != 'None')]
            df = df.dropna(subset=['고객명'])
            
        if '계좌명' not in df.columns: df['계좌명'] = '기본투자'
        df['계좌명'] = df['계좌명'].apply(lambda x: str(x).replace('랩', '투자'))
        
        cols_to_clean = ['초기투자금', '추가투자금', '정산수익금', '누적수익금', '투자원금', '총투자금', '평가자산', '원금대비수익률(%)', '수익률(%)']
        for col in cols_to_clean:
            if col in df.columns:
                df[col] = df[col].astype(str).str.replace(r'[^0-9.-]', '', regex=True)
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
                
        if '날짜' in df.columns: df['날짜'] = pd.to_datetime(df['날짜'], errors='coerce')
        return df
    except:
        return pd.DataFrame()

@st.cache_data(ttl=60)
def load_pension_sheet(gid, default_acc_name):
    if not gid: return pd.DataFrame()
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={gid}"
    try:
        df = pd.read_csv(url, on_bad_lines='skip')
        if df.empty or (len(df.columns) > 0 and '<html' in str(df.columns[0]).lower()): return pd.DataFrame()
        
        df.columns = [str(c).replace(' ', '').strip() for c in df.columns]
        
        if '고객명' in df.columns:
            df['고객명'] = df['고객명'].apply(lambda x: str(x).strip())
            df = df[(df['고객명'] != '') & (df['고객명'] != 'nan') & (df['고객명'] != 'None')]
            df = df.dropna(subset=['고객명'])
            
        if '계좌명' not in df.columns:
            df['계좌명'] = default_acc_name
        else:
            df['계좌명'] = df['계좌명'].fillna(default_acc_name).astype(str).str.strip()
            df.loc[df['계좌명'] == '', '계좌명'] = default_acc_name
            
        if '계좌명' in df.columns and '고객명' in df.columns and '날짜' in df.columns and not df.empty:
            df['temp_count'] = df.groupby(['고객명', '날짜', '계좌명']).cumcount() + 1
            df['계좌명'] = df.apply(lambda x: f"{x['계좌명']}_{x['temp_count']}" if x['temp_count'] > 1 else x['계좌명'], axis=1)
            
        for col in ['납입원금', '평가금액', '올해납입액']:
            if col in df.columns:
                df[col] = df[col].astype(str).str.replace(r'[^0-9.-]', '', regex=True)
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
                
        if '수익률(%)' in df.columns:
            df['수익률(%)'] = normalize_pct_series(df['수익률(%)'])
        elif '평가금액' in df.columns and '납입원금' in df.columns:
            df['수익률(%)'] = df.apply(lambda r: round((r['평가금액'] / r['납입원금']) * 100, 2) if r['납입원금'] else 0.0, axis=1)
            
        if '날짜' in df.columns: df['날짜'] = pd.to_datetime(df['날짜'], errors='coerce')
        return df
    except:
        return pd.DataFrame()

@st.cache_data(ttl=60)
def load_stock_data():
    if not STOCK_SHEET_GID: return pd.DataFrame()
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={STOCK_SHEET_GID}"
    try:
        df = pd.read_csv(url, on_bad_lines='skip')
        if df.empty or (len(df.columns) > 0 and '<html' in str(df.columns[0]).lower()): return pd.DataFrame()
        
        df.columns = [str(c).replace(' ', '').strip() for c in df.columns]
        
        if '고객명' in df.columns:
            df['고객명'] = df['고객명'].apply(lambda x: str(x).strip())
            df = df[(df['고객명'] != '') & (df['고객명'] != 'nan') & (df['고객명'] != 'None')]
            df = df.dropna(subset=['고객명'])
            
        if '원금' in df.columns and '투자원금' not in df.columns:
            df.rename(columns={'원금': '투자원금'}, inplace=True)
            
        if '날짜' in df.columns: df['날짜'] = pd.to_datetime(df['날짜'], errors='coerce')
        
        if '고객명' in df.columns and '날짜' in df.columns and not df.empty:
            df['계좌순번'] = df.groupby(['고객명', '날짜']).cumcount() + 1
            df['계좌명'] = df['계좌순번'].apply(lambda x: f"위탁계좌 {x}")
            
        for col in ['투자원금', '평가금액', '갯수']:
            if col in df.columns:
                df[col] = df[col].astype(str).str.replace(r'[^0-9.-]', '', regex=True)
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        if '수익률(%)' in df.columns:
            df['수익률(%)'] = normalize_pct_series(df['수익률(%)'])
        return df
    except:
        return pd.DataFrame()

@st.cache_data(ttl=60)
def load_fund_data():
    if not FUND_SHEET_GID: return pd.DataFrame()
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={FUND_SHEET_GID}"
    try:
        df = pd.read_csv(url, on_bad_lines='skip')
        if df.empty or (len(df.columns) > 0 and '<html' in str(df.columns[0]).lower()): return pd.DataFrame()
        
        df.columns = [str(c).replace(' ', '').strip() for c in df.columns]
        
        if '원금' in df.columns and '투자원금' not in df.columns:
            df.rename(columns={'원금': '투자원금'}, inplace=True)
        if '평가자산' in df.columns and '평가금액' not in df.columns:
            df.rename(columns={'평가자산': '평가금액'}, inplace=True)
            
        if '고객명' in df.columns:
            df['고객명'] = df['고객명'].apply(lambda x: str(x).strip())
            df = df[(df['고객명'] != '') & (df['고객명'] != 'nan') & (df['고객명'] != 'None')]
            df = df.dropna(subset=['고객명'])
            
        if '계좌명' not in df.columns:
            df['계좌명'] = '수익증권계좌'
        else:
            df['계좌명'] = df['계좌명'].fillna('수익증권계좌').astype(str).str.strip()
            df.loc[df['계좌명'] == '', '계좌명'] = '수익증권계좌'
            
        if '고객명' in df.columns and '날짜' in df.columns and not df.empty:
            df['temp_count'] = df.groupby(['고객명', '날짜', '계좌명']).cumcount() + 1
            df['계좌명'] = df.apply(lambda x: f"{x['계좌명']}_{x['temp_count']}" if x['temp_count'] > 1 else x['계좌명'], axis=1)
            
        for col in ['투자원금', '평가금액']:
            if col in df.columns:
                df[col] = df[col].astype(str).str.replace(r'[^0-9.-]', '', regex=True)
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
                
        if '수익률(%)' in df.columns:
            df['수익률(%)'] = normalize_pct_series(df['수익률(%)'])
        elif '평가금액' in df.columns and '투자원금' in df.columns:
            df['수익률(%)'] = df.apply(lambda r: round((r['평가금액'] / r['투자원금']) * 100, 2) if r['투자원금'] else 0.0, axis=1)
            
        if '날짜' in df.columns: df['날짜'] = pd.to_datetime(df['날짜'], errors='coerce')
        return df
    except:
        return pd.DataFrame()

@st.cache_data(ttl=60)
def load_isa_data():
    if not ISA_SHEET_GID: return pd.DataFrame()
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={ISA_SHEET_GID}"
    try:
        df = pd.read_csv(url, on_bad_lines='skip')
        if df.empty or (len(df.columns) > 0 and '<html' in str(df.columns[0]).lower()): return pd.DataFrame()
        
        df.columns = [str(c).replace(' ', '').strip() for c in df.columns]
        
        if '원금' in df.columns and '투자원금' not in df.columns:
            df.rename(columns={'원금': '투자원금'}, inplace=True)
        if '평가자산' in df.columns and '평가금액' not in df.columns:
            df.rename(columns={'평가자산': '평가금액'}, inplace=True)
        if '총수익률(%)' in df.columns and '수익률(%)' not in df.columns:
            df.rename(columns={'총수익률(%)': '수익률(%)'}, inplace=True)
            
        if '고객명' in df.columns:
            df['고객명'] = df['고객명'].apply(lambda x: str(x).strip())
            df = df[(df['고객명'] != '') & (df['고객명'] != 'nan') & (df['고객명'] != 'None')]
            df = df.dropna(subset=['고객명'])
            
        if '계좌명' not in df.columns:
            df['계좌명'] = 'ISA계좌'
        else:
            df['계좌명'] = df['계좌명'].fillna('ISA계좌').astype(str).str.replace('일임형', '').str.strip()
            df.loc[df['계좌명'] == '', '계좌명'] = 'ISA계좌'
            
        if '고객명' in df.columns and '날짜' in df.columns and not df.empty:
            df['temp_count'] = df.groupby(['고객명', '날짜', '계좌명']).cumcount() + 1
            df['계좌명'] = df.apply(lambda x: f"{x['계좌명']}_{x['temp_count']}" if x['temp_count'] > 1 else x['계좌명'], axis=1)
            
        for col in ['투자원금', '평가금액']:
            if col in df.columns:
                df[col] = df[col].astype(str).str.replace(r'[^0-9.-]', '', regex=True)
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
                
        if '수익률(%)' in df.columns:
            df['수익률(%)'] = normalize_pct_series(df['수익률(%)'])
        elif '평가금액' in df.columns and '투자원금' in df.columns:
            df['수익률(%)'] = df.apply(lambda r: round((r['평가금액'] / r['투자원금']) * 100, 2) if r['투자원금'] else 0.0, axis=1)
            
        if '날짜' in df.columns: df['날짜'] = pd.to_datetime(df['날짜'], errors='coerce')
        return df
    except:
        return pd.DataFrame()

@st.cache_data(ttl=60)
def load_ins_contracts():
    if not INS_CONTRACT_GID: return pd.DataFrame()
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={INS_CONTRACT_GID}"
    try:
        df = pd.read_csv(url, on_bad_lines='skip')
        if df.empty or (len(df.columns) > 0 and '<html' in str(df.columns[0]).lower()): return pd.DataFrame()
        df.columns = [str(c).replace(' ', '').strip() for c in df.columns]
        if '고객명' in df.columns:
            df['고객명'] = df['고객명'].apply(lambda x: str(x).strip())
            df = df[(df['고객명'] != '') & (df['고객명'] != 'nan') & (df['고객명'] != 'None')]
        if '월보험료' in df.columns:
            df['월보험료'] = pd.to_numeric(df['월보험료'].astype(str).str.replace(r'[^0-9.-]', '', regex=True), errors='coerce').fillna(0)
        return df
    except:
        return pd.DataFrame()

@st.cache_data(ttl=60)
def load_ins_riders():
    if not INS_RIDER_GID: return pd.DataFrame()
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={INS_RIDER_GID}"
    try:
        df = pd.read_csv(url, on_bad_lines='skip')
        if df.empty or (len(df.columns) > 0 and '<html' in str(df.columns[0]).lower()): return pd.DataFrame()
        df.columns = [str(c).replace(' ', '').strip() for c in df.columns]
        if '고객명' in df.columns:
            df['고객명'] = df['고객명'].apply(lambda x: str(x).strip())
            df = df[(df['고객명'] != '') & (df['고객명'] != 'nan') & (df['고객명'] != 'None')]
        for c in ['보험사', '상품명', '담보/특약명', '가입금액', '보장구분', '보상키워드', '지급조건/주의사항']:
            if c in df.columns:
                df[c] = df[c].fillna('').astype(str).str.strip()
        return df
    except:
        return pd.DataFrame()

@st.cache_data(ttl=60)
def load_ins_analysis():
    if not INS_ANALYSIS_GID: return pd.DataFrame()
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={INS_ANALYSIS_GID}"
    try:
        df = pd.read_csv(url, on_bad_lines='skip')
        if df.empty or (len(df.columns) > 0 and '<html' in str(df.columns[0]).lower()): return pd.DataFrame()
        df.columns = [str(c).replace(' ', '').strip() for c in df.columns]
        if '고객명' in df.columns:
            df['고객명'] = df['고객명'].apply(lambda x: str(x).strip())
            df = df[(df['고객명'] != '') & (df['고객명'] != 'nan') & (df['고객명'] != 'None')]
        for c in ['보장구분', '보장내용', '현재보장금액']:
            if c in df.columns:
                df[c] = df[c].fillna('').astype(str).str.strip()
        return df
    except:
        return pd.DataFrame()

# ==========================================
# 🖥️ 메인 화면 구성
# ==========================================
st.markdown("""
    <div class="main-hero">
        <div class="main-hero-kicker">맞춤형 프라이빗 자산관리 리포트</div>
        <div class="main-hero-title">박프로의 자산관리</div>
        <div class="main-hero-sub">고객별 통합 포트폴리오 · 월배당 펀드 설계 · 보장분석 · 주요 증시 현황</div>
    </div>
""", unsafe_allow_html=True)

df_rap = load_rap_data()
df_pen = load_pension_sheet(PENSION_SHEET_GID, "연금저축")
df_irp = load_pension_sheet(IRP_SHEET_GID, "IRP")
df_stock = load_stock_data()
df_fund = load_fund_data()
df_isa = load_isa_data()
df_ins_contract = load_ins_contracts()
df_ins_rider = load_ins_riders()
df_ins_analysis = load_ins_analysis()
rep_df = load_rep_data()

if df_rap.empty and df_pen.empty and df_irp.empty and df_stock.empty and df_fund.empty and df_isa.empty and df_ins_contract.empty and df_ins_analysis.empty:
    st.error("🚨 데이터를 불러올 수 없습니다! 구글 시트 우측 상단 [공유] 버튼을 눌러 **'링크가 있는 모든 사용자(뷰어)'**로 다시 변경해 주세요!")

st.markdown("---")
market_data = get_market_indices()
col_kr, col_us = st.columns(2)
with col_kr:
    st.markdown(f"#### 🇰🇷 국내 증시", unsafe_allow_html=True)
    k1, k2 = st.columns(2)
    k1.metric(label="코스피", value=f"{market_data['코스피'][0]:,.2f}", delta=f"{market_data['코스피'][1]:.2f}%")
    k2.metric(label="코스닥", value=f"{market_data['코스닥'][0]:,.2f}", delta=f"{market_data['코스닥'][1]:.2f}%")
with col_us:
    st.markdown(f"#### 🇺🇸 미국 증시", unsafe_allow_html=True)
    u1, u2 = st.columns(2)
    u1.metric(label="S&P 500", value=f"{market_data['S&P 500'][0]:,.2f}", delta=f"{market_data['S&P 500'][1]:.2f}%")
    u2.metric(label="나스닥", value=f"{market_data['나스닥'][0]:,.2f}", delta=f"{market_data['나스닥'][1]:.2f}%")
st.markdown("---")


def render_insurance_section(client, safe_client_name, key_prefix="vip"):
    c_ins_con = df_ins_contract[df_ins_contract["고객명"] == client].copy() if not df_ins_contract.empty else pd.DataFrame()
    c_ins_rid = df_ins_rider[df_ins_rider["고객명"] == client].copy() if not df_ins_rider.empty else pd.DataFrame()
    c_ins_ana = df_ins_analysis[df_ins_analysis["고객명"] == client].copy() if not df_ins_analysis.empty else pd.DataFrame()

    st.markdown(f"## {safe_client_name} 고객님 보장분석 및 보험 현황")

    if not c_ins_con.empty:
        active_ins = c_ins_con[c_ins_con.get('상태', '유지').astype(str).str.strip() != '해지'] if '상태' in c_ins_con.columns else c_ins_con
        non_silson = active_ins[~active_ins['상품명'].astype(str).str.contains('실손|실비', na=False)] if '상품명' in active_ins.columns else active_ins
        total_premium = non_silson['월보험료'].sum() if '월보험료' in non_silson.columns else 0

        ic1, ic2 = st.columns(2)
        ic1.metric("유지 중인 보장성보험", f"{len(active_ins)}건")
        ic2.metric("월 총 보험료 (실손 제외)", f"{total_premium:,.0f}원")
    st.markdown("---")

    # 📋 현재 기준 보장분석 요약표 (보장구분별 깔끔한 병합 테이블)
    if not c_ins_ana.empty and '보장내용' in c_ins_ana.columns:
        st.markdown(f"#### 📋 {safe_client_name} 고객님 보장분석 (현재 보장 기준)")
        cat_colors = {
            "상속": "#F1F5F9",
            "의료비": "#E0F2FE",
            "3대질병": "#FEE2E2",
            "수술비": "#FEF3C7",
            "입원비": "#ECFDF5",
            "상해": "#F3E8FF",
            "운전자": "#E2E8F0",
            "배상": "#E0E7FF",
            "기타": "#F8FAFC",
            "보험료": "#DBEAFE",
            "부담보": "#FFEDD5"
        }
        rows_list = c_ins_ana.to_dict('records')
        # 연속된 동일 보장구분 rowspan 계산
        rowspans = []
        i = 0
        while i < len(rows_list):
            cat = rows_list[i].get('보장구분', '')
            j = i + 1
            while j < len(rows_list) and rows_list[j].get('보장구분', '') == cat:
                j += 1
            rowspans.append(j - i)
            for _ in range(j - i - 1):
                rowspans.append(0)
            i = j

        ana_html = '''
        <div style="border: 1px solid #CBD5E1; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 14px rgba(15, 30, 54, 0.06); margin-bottom: 18px;">
        <table style="width: 100%; border-collapse: collapse; font-size: 15px; font-family: 'Malgun Gothic', sans-serif;">
            <thead>
                <tr style="background: linear-gradient(90deg, #0F1E36 0%, #1B365D 100%); color: #FFFFFF;">
                    <th style="padding: 13px 14px; width: 13%; text-align: center; font-weight: 700;">보장구분</th>
                    <th style="padding: 13px 16px; width: 27%; text-align: left; font-weight: 700;">보장내용</th>
                    <th style="padding: 13px 18px; width: 60%; text-align: left; font-weight: 700;">현재 보장금액</th>
                </tr>
            </thead>
            <tbody>
        '''
        for idx_r, row_a in enumerate(rows_list):
            cat = row_a.get('보장구분', '')
            item = row_a.get('보장내용', '')
            val = row_a.get('현재보장금액', '-')
            bg_cat = cat_colors.get(cat, "#F8FAFC")
            is_empty_val = (val in ['', '-', 'X', '미가입 (-)'])
            val_color = "#94A3B8" if is_empty_val else ("#CD2E3A" if cat in ['3대질병', '보험료'] else "#0F1E36")
            val_weight = "normal" if is_empty_val else "700"
            border_top = "2px solid #CBD5E1" if (rowspans[idx_r] > 0 and idx_r > 0) else "1px solid #E2E8F0"
            ana_html += f"<tr style='border-top: {border_top}; background-color: #FFFFFF;'>"
            if rowspans[idx_r] > 0:
                ana_html += f"<td rowspan='{rowspans[idx_r]}' style='padding: 11px 10px; text-align: center; font-weight: 700; color: #0F1E36; background-color: {bg_cat}; border-right: 1px solid #CBD5E1; vertical-align: middle;'>{cat}</td>"
            ana_html += f"<td style='padding: 11px 16px; font-weight: 600; color: #334155; border-right: 1px solid #F1F5F9;'>{item}</td>"
            ana_html += f"<td style='padding: 11px 18px; font-weight: {val_weight}; color: {val_color}; line-height: 1.5;'>{val}</td>"
            ana_html += "</tr>"
        ana_html += "</tbody></table></div>"
        st.markdown(ana_html, unsafe_allow_html=True)
        st.markdown("---")

    terms_link_map = {}
    if not c_ins_con.empty:
        st.markdown("#### 📋 보유 보험 계약 목록")
        ins_html = '''
        <table style="width: 100%; text-align: center; border-collapse: collapse; font-size: 15px; font-family: 'Malgun Gothic', sans-serif;">
            <thead>
                <tr style="background-color: #f0f2f6; border-bottom: 2px solid #ccc;">
                    <th style="padding: 10px;">보험사</th>
                    <th style="padding: 10px;">상품명</th>
                    <th style="padding: 10px;">가입일</th>
                    <th style="padding: 10px;">납입/만기</th>
                    <th style="padding: 10px;">월 보험료</th>
                    <th style="padding: 10px;">상태</th>
                    <th style="padding: 10px;">증권 · 약관</th>
                </tr>
            </thead>
            <tbody>
        '''
        for _, row in c_ins_con.iterrows():
            ins_co = str(row.get('보험사', ''))
            prod = str(row.get('상품명', ''))
            start_d = str(row.get('가입일', ''))
            term_str = str(row.get('납입/만기', ''))
            prem = float(row.get('월보험료', 0) or 0)
            is_silson = ('실손' in prod) or ('실비' in prod)
            prem_str = "갱신형(미표기)" if (is_silson or prem <= 0) else f"{prem:,.0f}원"
            stat = str(row.get('상태', '유지'))
            pol_url = str(row.get('증권링크', '')).strip()
            trm_url = str(row.get('약관링크', '')).strip()
            if trm_url.startswith('http'):
                terms_link_map[ins_co] = trm_url
            links = []
            if pol_url.startswith('http'):
                links.append(f"<a href='{pol_url}' target='_blank' style='text-decoration:none; padding:4px 8px; background:#1B365D; color:#fff; border-radius:6px; font-size:13px;'>📄 증권</a>")
            if trm_url.startswith('http'):
                links.append(f"<a href='{trm_url}' target='_blank' style='text-decoration:none; padding:4px 8px; background:#C8A96A; color:#fff; border-radius:6px; font-size:13px;'>📘 약관</a>")
            link_html = " ".join(links) if links else "-"
            ins_html += f"<tr><td style='padding:10px; border-bottom:1px solid #eaeaea; font-weight:bold;'>{ins_co}</td>"
            ins_html += f"<td style='padding:10px; border-bottom:1px solid #eaeaea; text-align:left;'>{prod}</td>"
            ins_html += f"<td style='padding:10px; border-bottom:1px solid #eaeaea;'>{start_d}</td>"
            ins_html += f"<td style='padding:10px; border-bottom:1px solid #eaeaea;'>{term_str}</td>"
            ins_html += f"<td style='padding:10px; border-bottom:1px solid #eaeaea; font-weight:bold;'>{prem_str}</td>"
            ins_html += f"<td style='padding:10px; border-bottom:1px solid #eaeaea;'>{stat}</td>"
            ins_html += f"<td style='padding:10px; border-bottom:1px solid #eaeaea;'>{link_html}</td></tr>"
        ins_html += "</tbody></table><br>"
        st.markdown(ins_html, unsafe_allow_html=True)
        st.markdown("---")

    st.markdown("#### 🔍 질병명 · 수술명 스마트 보상 특약 검색")
    st.caption("구체적인 시술명이나 질병명(예: 스텐트삽입수술, 대장용종, 코일색전술, 백내장, 맹장, 자궁근종, 디스크, 암 등)을 입력하면 약관 기준 해당 질환과 보상 가능 특약·제외 주의사항까지 상세히 찾아줍니다.")

    sc1, sc2 = st.columns([3, 1])
    with sc1:
        query = st.text_input(
            "질병명 또는 수술·시술명 검색",
            placeholder="예: 스텐트삽입수술, 코일색전술, 대장용종, 백내장, 맹장, 담석, 자궁근종, 디스크, 암, 골절 등",
            key=f"{key_prefix}_ins_claim_search_{client}"
        ).strip()
    with sc2:
        st.markdown("<br>", unsafe_allow_html=True)
        surgery_only = st.checkbox("수술 특약만 보기", value=False, key=f"{key_prefix}_ins_surg_only_{client}")

    MEDICAL_CLAIM_RULES = [
        {
            "triggers": ["스텐트", "관상동맥성형", "풍선확장", "혈관성형", "관상동맥중재"],
            "title": "스텐트 삽입술 / 혈관성형술 (비관혈 혈관 시술)",
            "guide": "주로 **허혈성심장질환(협심증·심근경색)** 또는 **뇌혈관질환(뇌경색·경동맥협착)** 치료를 위한 **비관혈 혈관 시술**입니다. 보통 **뇌혈관·허혈성심장 수술비, 5대질환(비관혈 포함), 64대(7대)질병수술비, 질병 3종수술비, 질병수술비, 실손**에서 중복 보장을 검토하며, **관혈전용 특약(32대 관혈 등)은 비관혈 시술이라 제외**될 수 있습니다.",
            "expand": ["스텐트", "뇌혈관질환수술", "허혈성심장질환수술", "5대질환", "7대질병", "질병 1~5종", "질병수술비", "기본형 실손"],
            "non_open_surgery": True
        },
        {
            "triggers": ["코일", "색전술", "클립", "결찰술", "뇌동맥류", "뇌출혈수술", "뇌경색수술", "개두술"],
            "title": "뇌혈관질환 수술 · 시술 (코일색전술 / 클립결찰술 등)",
            "guide": "**뇌혈관질환(뇌동맥류·뇌출혈·뇌경색)** 치료 목적의 수술·시술입니다. **뇌혈관질환수술비, 5대질환수술비, 64대(7대)질병수술비, 질병 3종(개두술 시 5종), 질병수술비, 실손** 보장을 검토합니다. (코일색전술은 비관혈 시술로 관혈전용 특약 제외 여부 확인)",
            "expand": ["뇌혈관질환", "5대질환", "7대질병", "질병 1~5종", "질병수술비", "기본형 실손", "납입면제"],
            "non_open_surgery": True
        },
        {
            "triggers": ["용종", "폴립", "내시경절제", "대장내시경", "위내시경", "점막절제"],
            "title": "소화기 용종 제거술 (대장용종 · 위용종 내시경 절제)",
            "guide": "조직검사 결과 **양성신생물(D12·D13 등)**이면 **질병수술비, 질병 1~5종(보통 1~2종), 64대(다빈도38대)질병수술비, 실손** 보장을 검토합니다. (비관혈 내시경 시술이므로 관혈전용 특약은 제외 / 만약 제자리암·점막내암 판정 시 **유사암진단비·암수술비·납입면제**까지 추가 검토!)",
            "expand": ["용종", "다빈도38대", "질병 1~5종", "질병수술비", "기본형 실손", "유사암"],
            "non_open_surgery": True
        },
        {
            "triggers": ["백내장", "수정체", "인공수정체", "다초점"],
            "title": "백내장 수술 (수정체 적출 및 인공수정체 삽입술)",
            "guide": "**백내장 전용 수술비, 질병수술비, 질병 1~5종(보통 1종), 실손(입·통원 기준 확인)** 보장을 검토합니다.",
            "expand": ["백내장", "질병 1~5종", "질병수술비", "기본형 실손"],
            "non_open_surgery": False
        },
        {
            "triggers": ["치핵", "치질", "치루", "항문"],
            "title": "치핵 · 항문 질환 수술",
            "guide": "**64대(치핵)수술비, 질병수술비, 질병 1~5종(보통 1종), 실손** 보장을 검토합니다.",
            "expand": ["치핵", "질병 1~5종", "질병수술비", "기본형 실손"],
            "non_open_surgery": False
        },
        {
            "triggers": ["맹장", "충수염", "충수절제"],
            "title": "급성 충수염 (맹장) 수술",
            "guide": "**질병수술비, 질병 1~5종(보통 2종), 64대(다빈도38대-특정장질환), 실손** 보장을 검토합니다.",
            "expand": ["충수염", "다빈도38대", "질병 1~5종", "질병수술비", "기본형 실손"],
            "non_open_surgery": False
        },
        {
            "triggers": ["담석", "담낭", "쓸개", "담도"],
            "title": "담석증 · 담낭절제술",
            "guide": "**64대(다빈도38대), 질병 1~5종(보통 2~3종), 질병수술비, 실손** 보장을 검토합니다. (개복 관혈수술 시 32대 관혈수술비 추가 검토)",
            "expand": ["담석", "다빈도38대", "32대질병", "질병 1~5종", "질병수술비", "기본형 실손"],
            "non_open_surgery": False
        },
        {
            "triggers": ["자궁근종", "난소낭종", "자궁선근증", "하이푸", "자궁적출"],
            "title": "여성생식기 양성종양 (자궁근종 · 난소낭종 등)",
            "guide": "**64대(다빈도38대-여성생식기양성종양), 64대(관절염·생식기질환), 질병 1~5종(보통 2~3종), 질병수술비, 실손** 보장을 검토합니다. (자궁·양측난소 적출 시 질병후유장해 추가 검토)",
            "expand": ["자궁근종", "다빈도38대", "생식기질환", "질병 1~5종", "질병수술비", "질병후유장해", "기본형 실손"],
            "non_open_surgery": False
        },
        {
            "triggers": ["맘모톰", "유방섬유선종", "유방종양", "유방결절"],
            "title": "유방 양성종양 (맘모톰 · 섬유선종 절제술)",
            "guide": "**64대(다빈도38대-유방의 장애), 질병 1~5종(보통 1종), 질병수술비, 실손** 보장을 검토합니다. (악성 판정 시 암진단비·암수술비·납입면제 적용)",
            "expand": ["유방", "다빈도38대", "질병 1~5종", "질병수술비", "기본형 실손"],
            "non_open_surgery": True
        },
        {
            "triggers": ["디스크", "추간판", "척추", "협착증", "허리수술", "신경성형"],
            "title": "추간판장애(디스크) · 척추질환 수술",
            "guide": "**64대(다빈도38대-추간판장애/척추병증), 질병 1~5종(보통 2~3종), 질병수술비, 실손(도수·MRI 포함), 질병후유장해**를 검토합니다. **⚠️ 증권상 척추/요추부 부담보(면책) 기간 만료 여부를 반드시 확인하세요!**",
            "expand": ["디스크", "추간판", "다빈도38대", "질병 1~5종", "질병수술비", "질병후유장해", "도수", "MRI", "기본형 실손"],
            "non_open_surgery": False
        },
        {
            "triggers": ["결석", "요로결석", "신장결석", "방광결석", "쇄석술"],
            "title": "요로·신장·방광 결석 (체외충격파쇄석술 등)",
            "guide": "**64대(다빈도38대-비뇨계통/방광결석), 질병 1~5종(체외충격파쇄석술 보통 2종), 질병수술비, 실손** 보장을 검토합니다.",
            "expand": ["결석", "다빈도38대", "질병 1~5종", "질병수술비", "기본형 실손"],
            "non_open_surgery": True
        },
        {
            "triggers": ["갑상선", "갑상선암", "갑상선결절"],
            "title": "갑상선 질환 / 갑상선암",
            "guide": "양성 갑상선질환 수술은 **64대(특정15대), 질병 1~5종, 질병수술비, 실손**을, **갑상선암(유사암)** 진단·수술 시에는 **유사암진단비, 암수술비(유사암 20%), 질병 1~5종, 질병수술비, 보험료 납입면제**까지 모두 검토합니다.",
            "expand": ["갑상선", "특정15대", "유사암", "암수술", "질병 1~5종", "질병수술비", "납입면제", "기본형 실손"],
            "non_open_surgery": False
        },
        {
            "triggers": ["제왕절개", "출산", "분만"],
            "title": "제왕절개 · 임신/출산 관련 시술",
            "guide": "**⚠️ 약관상 정상 임신·출산(제왕절개 포함)은 일반 질병수술비·종수술·실손에서 면책(제외)**되는 경우가 많습니다. 반드시 해당 상품 약관의 임신·출산 면책 조항과 예외(질병 합병증 등)를 확인하세요.",
            "expand": ["질병수술비", "질병 1~5종", "기본형 실손"],
            "non_open_surgery": False
        },
        {
            "triggers": ["암", "악성신생물", "유방암", "위암", "대장암", "폐암", "간암", "자궁암", "난소암", "항암"],
            "title": "암(악성신생물) 진단 · 수술 · 항암치료",
            "guide": "**암진단비, 암수술비, 질병 5종수술비, 질병수술비, 항암방사선·약물치료비, 암입원일당, 보험료 납입면제, 실손의료비**까지 중복 보장을 모두 검토합니다.",
            "expand": ["암진단", "유사암", "암수술", "항암", "암입원", "질병 1~5종", "질병수술비", "납입면제", "기본형 실손"],
            "non_open_surgery": False
        },
        {
            "triggers": ["골절", "인대", "십자인대", "연골", "깁스", "화상", "열상", "철심", "교통사고"],
            "title": "상해 사고 (골절 · 인대파열 · 깁스 · 화상 등)",
            "guide": "**상해수술비, 상해 1~5종수술비, 골절진단비(5대골절/신골절), 깁스치료비, 화상진단비, 응급실내원비, 실손** 보장을 검토합니다.",
            "expand": ["상해수술", "상해 1~5종", "골절", "깁스", "화상", "응급실", "기본형 실손"],
            "non_open_surgery": False
        }
    ]

    if not c_ins_rid.empty:
        search_df = c_ins_rid.copy()
        if surgery_only and '보장구분' in search_df.columns:
            search_df = search_df[search_df['보장구분'].str.contains('수술|실손', na=False)]

        if query:
            q_clean = query.replace(" ", "")
            matched_rule = None
            for rule in MEDICAL_CLAIM_RULES:
                if any(tr in q_clean or tr in query for tr in rule["triggers"]):
                    matched_rule = rule
                    break

            searchable = (
                search_df.get('담보/특약명', '') + ' ' +
                search_df.get('보장구분', '') + ' ' +
                search_df.get('보상키워드', '') + ' ' +
                search_df.get('지급조건/주의사항', '')
            )

            if matched_rule:
                st.markdown(f"""
                <div style="background:#EDF2FA; border-left:5px solid #1B365D; border-radius:8px; padding:14px 18px; margin-bottom:14px; font-family:'Malgun Gothic',sans-serif;">
                    <div style="font-size:16px; font-weight:bold; color:#0F1E36; margin-bottom:6px;">📌 {matched_rule['title']}</div>
                    <div style="font-size:14px; color:#334155; line-height:1.6;">{matched_rule['guide']}</div>
                </div>
                """, unsafe_allow_html=True)
                mask = pd.Series(False, index=search_df.index)
                for kw in matched_rule["expand"]:
                    mask = mask | searchable.str.contains(kw, case=False, na=False, regex=False)
                matched = search_df[mask].copy()
            else:
                raw_tokens = [t.strip() for t in query.replace(',', ' ').split() if t.strip()]
                expanded_tokens = []
                for tok in raw_tokens:
                    expanded_tokens.append(tok)
                    for suf in ["삽입수술", "제거수술", "절제수술", "삽입술", "절제술", "제거술", "수술비", "수술", "시술", "치료", "진단"]:
                        if tok.endswith(suf) and len(tok) > len(suf) + 1:
                            expanded_tokens.append(tok[:-len(suf)])
                mask = pd.Series(False, index=search_df.index)
                for tok in set(expanded_tokens):
                    mask = mask | searchable.str.contains(tok, case=False, na=False, regex=False)
                matched = search_df[mask].copy()

            if not matched.empty:
                st.success(f"✅ **'{query}'** 관련 보상 검토 가능 특약 **{len(matched)}건**을 찾았습니다.")
                m_html = '''
                <table style="width: 100%; text-align: left; border-collapse: collapse; font-size: 15px; font-family: 'Malgun Gothic', sans-serif;">
                    <thead>
                        <tr style="background-color: #EDF2FA; border-bottom: 2px solid #1B365D;">
                            <th style="padding: 10px;">보험사</th>
                            <th style="padding: 10px;">보장 상태</th>
                            <th style="padding: 10px;">보상 가능 특약명</th>
                            <th style="padding: 10px;">가입금액</th>
                            <th style="padding: 10px;">약관 기준 안내 · 주의사항</th>
                        </tr>
                    </thead>
                    <tbody>
                '''
                is_non_open = bool(matched_rule and matched_rule.get("non_open_surgery"))
                for _, r in matched.iterrows():
                    co = r.get('보험사', '')
                    r_name = r.get('담보/특약명', '')
                    r_cat = r.get('보장구분', '')
                    t_url = terms_link_map.get(co, '')
                    co_badge = f"<b>{co}</b><br><a href='{t_url}' target='_blank' style='font-size:12px; color:#1B365D;'>📘 약관확인</a>" if t_url else f"<b>{co}</b>"
                    if is_non_open and '관혈' in r_name and '비관혈' not in r.get('지급조건/주의사항', ''):
                        stat_badge = "<span style='background:#FEF3C7; color:#B45309; padding:3px 7px; border-radius:5px; font-size:12px; font-weight:bold;'>⚠️ 관혈전용 주의</span>"
                    elif '실손' in r_cat:
                        stat_badge = "<span style='background:#E0F2FE; color:#0369A1; padding:3px 7px; border-radius:5px; font-size:12px; font-weight:bold;'>📋 실손 비례</span>"
                    elif '납입면제' in r_cat:
                        stat_badge = "<span style='background:#FCE7F3; color:#BE185D; padding:3px 7px; border-radius:5px; font-size:12px; font-weight:bold;'>🎁 납입면제</span>"
                    else:
                        stat_badge = "<span style='background:#DCFCE7; color:#15803D; padding:3px 7px; border-radius:5px; font-size:12px; font-weight:bold;'>✅ 보상 검토</span>"
                    m_html += f"<tr><td style='padding:10px; border-bottom:1px solid #eaeaea;'>{co_badge}</td>"
                    m_html += f"<td style='padding:10px; border-bottom:1px solid #eaeaea; white-space:nowrap;'>{stat_badge}</td>"
                    m_html += f"<td style='padding:10px; border-bottom:1px solid #eaeaea; font-weight:bold; color:#0F1E36;'>{r_name}</td>"
                    m_html += f"<td style='padding:10px; border-bottom:1px solid #eaeaea; color:#CD2E3A; font-weight:bold;'>{r.get('가입금액','')}</td>"
                    m_html += f"<td style='padding:10px; border-bottom:1px solid #eaeaea; font-size:14px; color:#444;'>{r.get('지급조건/주의사항','')}</td></tr>"
                m_html += "</tbody></table><br>"
                st.markdown(m_html, unsafe_allow_html=True)
                st.caption("※ 실제 보험금 지급 여부는 진단코드(KCD) 및 약관의 수술분류표·부담보 기간을 최종 확인해 주세요.")
            else:
                st.warning(f"'{query}'와 일치하는 특약이 없습니다. 다른 질병명·수술명(예: 용종, 백내장, 골절, 암, 실손 등)으로 검색해 보세요.")
        else:
            with st.expander(f"📋 전체 가입 특약 목록 보기 (총 {len(search_df)}건)"):
                display_cols = [c for c in ['보험사', '상품명', '담보/특약명', '가입금액', '보장구분', '지급조건/주의사항'] if c in search_df.columns]
                st.dataframe(search_df[display_cols], use_container_width=True, hide_index=True)
    else:
        st.info("등록된 특약 상세 정보가 아직 없습니다.")

if "is_admin" not in st.session_state:
    st.session_state["is_admin"] = False

with st.sidebar:
    st.markdown("<br>", unsafe_allow_html=True)
    with st.expander("⚙️ 설정", expanded=False):
        if not st.session_state["is_admin"]:
            admin_pw = st.text_input("관리자 코드", type="password", key="admin_pw_input")
            if st.button("확인", key="admin_pw_btn", use_container_width=True):
                if admin_pw == "031199":
                    st.session_state["is_admin"] = True
                    st.rerun()
                else:
                    st.error("코드가 올바르지 않습니다.")
        else:
            st.success("🔓 관리자 모드 활성화")
            if st.button("🔒 관리자 모드 잠그기", key="admin_lock_btn", use_container_width=True):
                st.session_state["is_admin"] = False
                st.rerun()

tab_titles = ["👑 VIP 자산관리 고객", "🩺 보험자산관리 고객", "🏆 랩어카운트 평균수익률", "🏢 본사 대표계좌 운용성과", "💵 월배당 펀드 설계", "📚 펀드 라인업"]
if st.session_state["is_admin"]:
    tab_titles.append("🔒 성과보수 예상 (관리자)")
tabs = st.tabs(tab_titles)

# VIP 자산관리 고객 목록 (자산관리 시트 보유 고객)
vip_clients_set = set()
for _df in [df_rap, df_pen, df_irp, df_stock, df_fund, df_isa]:
    if not _df.empty and '고객명' in _df.columns:
        vip_clients_set.update(_df["고객명"].dropna().astype(str).str.strip().unique())
vip_clients_set.discard("")
vip_client_list = sorted(list(vip_clients_set))

# 전체 보험 고객 목록 (보험 시트 보유 고객)
ins_clients_set = set()
for _df in [df_ins_contract, df_ins_analysis, df_ins_rider]:
    if not _df.empty and '고객명' in _df.columns:
        ins_clients_set.update(_df["고객명"].dropna().astype(str).str.strip().unique())
ins_clients_set.discard("")
ins_only_list = sorted(list(ins_clients_set - vip_clients_set))
ins_all_list = sorted(list(ins_clients_set))

# ==========================================
# 1️⃣ 첫 번째 탭: VIP 자산관리 고객
# ==========================================
with tabs[0]:
    st.header("👑 VIP 자산관리 고객 포트폴리오")
    selected_client = st.selectbox("👤 VIP 고객명 검색:", ["--- 고객을 선택하세요 ---"] + vip_client_list, key="vip_client_select")
    
    if selected_client != "--- 고객을 선택하세요 ---":
        client = selected_client
        safe_client_name = mask_name(client)
        
        client_main_tabs = st.tabs(["💰 자산관리", "🩺 보장성보험"])
        
        with client_main_tabs[0]:
            c_rap = df_rap[df_rap["고객명"] == client].sort_values(by="날짜") if not df_rap.empty else pd.DataFrame()
            c_pen = df_pen[df_pen["고객명"] == client].sort_values(by="날짜") if not df_pen.empty else pd.DataFrame()
            c_irp = df_irp[df_irp["고객명"] == client].sort_values(by="날짜") if not df_irp.empty else pd.DataFrame()
            c_stock = df_stock[df_stock["고객명"] == client].sort_values(by="날짜") if not df_stock.empty else pd.DataFrame()
            c_fund = df_fund[df_fund["고객명"] == client].sort_values(by="날짜") if not df_fund.empty else pd.DataFrame()
            c_isa = df_isa[df_isa["고객명"] == client].sort_values(by="날짜") if not df_isa.empty else pd.DataFrame()

            total_rap_asset, total_rap_prin = 0, 0
            total_pen_asset, total_pen_prin, total_tax_paid = 0, 0, 0
            total_irp_asset, total_irp_prin, total_irp_tax_paid = 0, 0, 0
            total_stock_asset, total_stock_prin = 0, 0
            total_fund_asset, total_fund_prin = 0, 0
            total_isa_asset, total_isa_prin = 0, 0

            terminated_accounts = []
            detailed_rows = []

            if not c_rap.empty:
                for acc in c_rap['계좌명'].unique():
                    acc_df = c_rap[c_rap['계좌명'] == acc]
                    latest = acc_df.iloc[-1]
                    if str(latest.get('비고', '운용중')).strip() == '해지':
                        terminated_accounts.append(acc)
                    else:
                        eval_amt = latest.get('평가자산', 0)
                        prin_amt = latest.get('투자원금', 0)
                        total_rap_asset += eval_amt
                        total_rap_prin += prin_amt
                        ret = ((eval_amt - prin_amt) / prin_amt * 100) if prin_amt else 0
                        detailed_rows.append({"구분": "🟦 랩", "계좌": acc, "원금": prin_amt, "평가액": eval_amt, "수익률": ret})

            if not c_isa.empty:
                for acc in c_isa['계좌명'].unique():
                    acc_df = c_isa[c_isa['계좌명'] == acc]
                    latest = acc_df.iloc[-1]
                    if str(latest.get('비고', '운용중')).strip() == '해지':
                        terminated_accounts.append(acc)
                    else:
                        eval_amt = latest.get('평가금액', 0)
                        prin_amt = latest.get('투자원금', 0)
                        total_isa_asset += eval_amt
                        total_isa_prin += prin_amt
                        ret = ((eval_amt - prin_amt) / prin_amt * 100) if prin_amt else 0
                        detailed_rows.append({"구분": "🟪 ISA계좌", "계좌": acc, "원금": prin_amt, "평가액": eval_amt, "수익률": ret})

            current_kst_year = datetime.now(timezone(timedelta(hours=9))).year

            if not c_pen.empty:
                for acc in c_pen['계좌명'].unique():
                    latest = c_pen[c_pen['계좌명'] == acc].iloc[-1]
                    eval_amt = latest.get('평가금액', 0)
                    prin_amt = latest.get('납입원금', 0)
                    ret = ((eval_amt - prin_amt) / prin_amt * 100) if prin_amt else 0
                    total_pen_asset += eval_amt
                    total_pen_prin += prin_amt
                    _dt_pen = pd.to_datetime(latest.get('날짜'), errors='coerce')
                    if pd.notna(_dt_pen) and _dt_pen.year == current_kst_year:
                        total_tax_paid += latest.get('올해납입액', 0)
                    detailed_rows.append({"구분": "🟩 연금저축", "계좌": acc, "원금": prin_amt, "평가액": eval_amt, "수익률": ret})

            if not c_irp.empty:
                for acc in c_irp['계좌명'].unique():
                    latest = c_irp[c_irp['계좌명'] == acc].iloc[-1]
                    eval_amt = latest.get('평가금액', 0)
                    prin_amt = latest.get('납입원금', 0)
                    ret = ((eval_amt - prin_amt) / prin_amt * 100) if prin_amt else 0
                    total_irp_asset += eval_amt
                    total_irp_prin += prin_amt
                    _dt_irp = pd.to_datetime(latest.get('날짜'), errors='coerce')
                    if pd.notna(_dt_irp) and _dt_irp.year == current_kst_year:
                        total_irp_tax_paid += latest.get('올해납입액', 0)
                    detailed_rows.append({"구분": "🟩 IRP", "계좌": acc, "원금": prin_amt, "평가액": eval_amt, "수익률": ret})

            if not c_stock.empty:
                for acc in c_stock['계좌명'].unique():
                    latest = c_stock[c_stock['계좌명'] == acc].iloc[-1]
                    eval_amt = latest.get('평가금액', 0)
                    prin_amt = latest.get('투자원금', 0)
                    ret = ((eval_amt - prin_amt) / prin_amt * 100) if prin_amt else 0
                    total_stock_asset += eval_amt
                    total_stock_prin += prin_amt
                    detailed_rows.append({"구분": "🟧 위탁(주식)", "계좌": acc, "원금": prin_amt, "평가액": eval_amt, "수익률": ret})

            if not c_fund.empty:
                for acc in c_fund['계좌명'].unique():
                    acc_df = c_fund[c_fund['계좌명'] == acc]
                    latest = acc_df.iloc[-1]
                    if str(latest.get('비고', '운용중')).strip() == '해지':
                        terminated_accounts.append(acc)
                    else:
                        eval_amt = latest.get('평가금액', 0)
                        prin_amt = latest.get('투자원금', 0)
                        total_fund_asset += eval_amt
                        total_fund_prin += prin_amt
                        ret = ((eval_amt - prin_amt) / prin_amt * 100) if prin_amt else 0
                        detailed_rows.append({"구분": "🟨 수익증권", "계좌": acc, "원금": prin_amt, "평가액": eval_amt, "수익률": ret})

            total_asset = total_rap_asset + total_isa_asset + total_pen_asset + total_irp_asset + total_stock_asset + total_fund_asset
            total_prin = total_rap_prin + total_isa_prin + total_pen_prin + total_irp_prin + total_stock_prin + total_fund_prin

            st.markdown(f"## {safe_client_name} 고객님 종합 자산 현황")

            c_title1, c_title2 = st.columns([1, 1])
            with c_title1:
                st.markdown(f"### 💰 총 운용 금융자산: **<span style='color:#CD2E3A;'>{total_asset:,.0f}원</span>**", unsafe_allow_html=True)
            with c_title2:
                tax_limit = 9000000
                total_tax_all = total_tax_paid + total_irp_tax_paid
                progress = min(total_tax_all / tax_limit, 1.0)
                st.markdown(f"**🛡️ {current_kst_year}년 연금/IRP 세액공제 납입: <span style='color:#1F77B4;'>{total_tax_all:,.0f}원</span> / 한도 900만 원**", unsafe_allow_html=True)
                st.progress(progress)

            if terminated_accounts:
                st.warning(f"🛑 해지된 계좌 내역이 존재하여 위 자산 합산에서는 제외되었습니다.")
            st.markdown("---")

            col_chart, col_detail = st.columns([1, 1.3])

            pie_data = pd.DataFrame({
                '자산 구분': ['투자자산(랩)', '절세자산(ISA)', '노후자산(연금저축)', '노후자산(IRP)', '위탁자산(주식)', '수익증권자산'],
                '금액': [total_rap_asset, total_isa_asset, total_pen_asset, total_irp_asset, total_stock_asset, total_fund_asset]
            })
            pie_data = pie_data[pie_data['금액'] > 0]

            with col_chart:
                if not pie_data.empty:
                    current_textposition = 'inside' if len(pie_data) == 1 else 'outside'

                    fig_pie = px.pie(pie_data, values='금액', names='자산 구분', hole=0.5,
                                     color='자산 구분', color_discrete_map={
                                         '투자자산(랩)': '#1F77B4',
                                         '절세자산(ISA)': '#9467BD',
                                         '노후자산(연금저축)': '#2CA02C',
                                         '노후자산(IRP)': '#98DF8A',
                                         '위탁자산(주식)': '#FF7F0E',
                                         '수익증권자산': '#E3B505'
                                     })
                    fig_pie.update_traces(textposition=current_textposition, textinfo='label+percent', textfont_size=15, pull=[0.02]*len(pie_data))
                    fig_pie.update_layout(showlegend=False, margin=dict(t=40, b=40, l=40, r=40), height=400)
                    st.plotly_chart(fig_pie, use_container_width=True)

            with col_detail:
                st.markdown("#### 📋 자산별 운용 세부 현황")
                html_table = '''
                <div style="padding-top: 15px;">
                <table style="width: 100%; text-align: center; border-collapse: collapse; font-size: 16px; font-family: 'Malgun Gothic', sans-serif;">
                    <thead>
                        <tr style="background-color: #f0f2f6; border-bottom: 2px solid #ccc;">
                            <th style="padding: 12px; font-weight: bold; color: #333;">구분</th>
                            <th style="padding: 12px; font-weight: bold; color: #333;">계좌명</th>
                            <th style="padding: 12px; font-weight: bold; color: #333;">투자원금</th>
                            <th style="padding: 12px; font-weight: bold; color: #333;">현재평가액</th>
                            <th style="padding: 12px; font-weight: bold; color: #333;">수익률</th>
                        </tr>
                    </thead>
                    <tbody>
                '''
                for r in detailed_rows:
                    html_table += f"<tr><td style='padding: 10px; border-bottom: 1px solid #eaeaea;'>{r['구분']}</td>"
                    html_table += f"<td style='padding: 10px; border-bottom: 1px solid #eaeaea;'>{r['계좌']}</td>"
                    html_table += f"<td style='padding: 10px; border-bottom: 1px solid #eaeaea;'>{r['원금']:,.0f}</td>"
                    html_table += f"<td style='padding: 10px; border-bottom: 1px solid #eaeaea;'>{r['평가액']:,.0f}</td>"
                    html_table += f"<td style='padding: 10px; border-bottom: 1px solid #eaeaea;'>{r['수익률']:.2f}%</td></tr>"

                tot_ret = ((total_asset - total_prin) / total_prin * 100) if total_prin else 0
                html_table += f'''
                    <tr style="background-color: #e6f0ff; border-top: 2px solid #4a90e2; font-size: 18px;">
                        <td colspan="2" style="padding: 15px; font-weight: bold; color: #000;">✨ 총 합계</td>
                        <td style="padding: 15px; font-weight: bold; color: #000;">{total_prin:,.0f}</td>
                        <td style="padding: 15px; font-weight: bold; color: #CD2E3A;">{total_asset:,.0f}</td>
                        <td style="padding: 15px; font-weight: bold; color: #CD2E3A;">{tot_ret:.2f}%</td>
                    </tr>
                    </tbody>
                </table>
                </div>
                '''
                st.markdown(html_table, unsafe_allow_html=True)
                st.markdown("<br>", unsafe_allow_html=True)

            st.markdown("---")

            st.markdown("#### 📈 고객 총자산 성장 추이")

            def get_clean_history(df, eval_col, prin_col):
                df_clean = df.dropna(subset=['날짜']).copy()
                if df_clean.empty: return pd.DataFrame()

                if '비고' in df_clean.columns:
                    mask = df_clean['비고'].astype(str).str.strip() == '해지'
                    df_clean.loc[mask, eval_col] = 0
                    df_clean.loc[mask, prin_col] = 0

                p_eval = df_clean.pivot_table(index='날짜', columns='계좌명', values=eval_col, aggfunc='last').ffill().fillna(0)
                p_prin = df_clean.pivot_table(index='날짜', columns='계좌명', values=prin_col, aggfunc='last').ffill().fillna(0)

                res = pd.DataFrame({
                    '날짜': p_eval.index,
                    f'{eval_col}_sum': p_eval.sum(axis=1).values,
                    f'{prin_col}_sum': p_prin.sum(axis=1).values
                })
                return res

            dfs_to_merge = []
            if not c_rap.empty:
                rap_hist = get_clean_history(c_rap, '평가자산', '투자원금')
                if not rap_hist.empty:
                    rap_hist.rename(columns={'평가자산_sum': '랩_평가', '투자원금_sum': '랩_원금'}, inplace=True)
                    dfs_to_merge.append(rap_hist)

            if not c_isa.empty:
                isa_hist = get_clean_history(c_isa, '평가금액', '투자원금')
                if not isa_hist.empty:
                    isa_hist.rename(columns={'평가금액_sum': 'ISA_평가', '투자원금_sum': 'ISA_원금'}, inplace=True)
                    dfs_to_merge.append(isa_hist)

            if not c_pen.empty:
                pen_hist = get_clean_history(c_pen, '평가금액', '납입원금')
                if not pen_hist.empty:
                    pen_hist.rename(columns={'평가금액_sum': '연금저축_평가', '납입원금_sum': '연금저축_원금'}, inplace=True)
                    dfs_to_merge.append(pen_hist)

            if not c_irp.empty:
                irp_hist = get_clean_history(c_irp, '평가금액', '납입원금')
                if not irp_hist.empty:
                    irp_hist.rename(columns={'평가금액_sum': 'IRP_평가', '납입원금_sum': 'IRP_원금'}, inplace=True)
                    dfs_to_merge.append(irp_hist)

            if not c_stock.empty:
                stock_hist = get_clean_history(c_stock, '평가금액', '투자원금')
                if not stock_hist.empty:
                    stock_hist.rename(columns={'평가금액_sum': '주식_평가', '투자원금_sum': '주식_원금'}, inplace=True)
                    dfs_to_merge.append(stock_hist)

            if not c_fund.empty:
                fund_hist = get_clean_history(c_fund, '평가금액', '투자원금')
                if not fund_hist.empty:
                    fund_hist.rename(columns={'평가금액_sum': '수익증권_평가', '투자원금_sum': '수익증권_원금'}, inplace=True)
                    dfs_to_merge.append(fund_hist)

            if dfs_to_merge:
                merged = reduce(lambda left, right: pd.merge(left, right, on=['날짜'], how='outer'), dfs_to_merge)
                merged = merged.sort_values('날짜').ffill().fillna(0)

                eval_cols = [c for c in merged.columns if '_평가' in c]
                prin_cols = [c for c in merged.columns if '_원금' in c]

                merged['총자산_평가'] = merged[eval_cols].sum(axis=1)
                merged['총자산_원금'] = merged[prin_cols].sum(axis=1)

                merged['수익률(%)'] = 0.0
                mask = merged['총자산_원금'] > 0
                merged.loc[mask, '수익률(%)'] = ((merged.loc[mask, '총자산_평가'] - merged.loc[mask, '총자산_원금']) / merged.loc[mask, '총자산_원금']) * 100

                fig_trend = px.area(merged, x='날짜', y='총자산_평가', title="날짜별 금융자산 합산 우상향 지표", color_discrete_sequence=['#CD2E3A'])
                fig_trend.update_traces(
                    mode='lines+markers', 
                    marker=dict(size=6),
                    hovertemplate="<b><span style='font-size:18px;'>%{x|%Y년 %m월 %d일}</span></b><br><br>" +
                                  "<b><span style='font-size:22px;'>💰 총 평가금액: %{y:,.0f}원</span></b><br>" +
                                  "<b><span style='font-size:22px; color:#1F77B4;'>📈 총 수익률: %{customdata[0]:.2f}%</span></b><extra></extra>",
                    customdata=merged[['수익률(%)']]
                )
                fig_trend.update_layout(hoverlabel=dict(font=dict(size=18)))
                fig_trend.update_xaxes(tickformat="%y년 %m월", dtick="M1") 
                fig_trend.update_yaxes(title="총자산")
                st.plotly_chart(fig_trend, use_container_width=True)
            else:
                st.info("자산 성장 추이를 그릴 과거 날짜 데이터가 부족합니다.")

            st.markdown("---")

            sub_tabs = st.tabs([
                "📈 랩어카운트 상세",
                "💎 ISA계좌 상세",
                "🛡️ 연금저축 상세",
                "🏦 IRP 상세",
                "📊 위탁계좌(주식) 상세",
                "🧺 수익증권계좌 상세"
            ])

            with sub_tabs[0]:
                if not c_rap.empty:
                    for acc in c_rap['계좌명'].unique():
                        acc_df = c_rap[c_rap['계좌명'] == acc].copy()
                        latest = acc_df.iloc[-1]
                        status = str(latest.get('비고', '운용중')).strip()

                        if status == '해지':
                            st.markdown(f"#### 🛑 [{acc}] <span style='color:red; font-size:16px;'>(해지)</span>", unsafe_allow_html=True)
                        else:
                            st.markdown(f"#### 📊 [{acc}]")

                        eval_val = float(latest.get('평가자산', 0) or 0)
                        prin_val = float(latest.get('투자원금', 0) or 0)
                        target_val = float(latest.get('총투자금', 0) or 0)
                        if target_val <= 0:
                            target_val = prin_val
                        target_diff_pct = ((eval_val - target_val) / target_val * 100) if target_val > 0 else 0.0
                        target_diff_str = f"+{target_diff_pct:.2f}%" if target_diff_pct >= 0 else f"{target_diff_pct:.2f}%"

                        c1, c2, c3, c4, c5 = st.columns(5)
                        c1.metric("평가자산", f"{eval_val:,.0f}원")
                        c2.metric("투자원금", f"{prin_val:,.0f}원")
                        c3.metric("🎯 목표자산", f"{target_val:,.0f}원", delta=f"목표대비 {target_diff_str}")

                        val_tot_ret = latest.get('수익률(%)', 0)
                        val_prin_ret = latest.get('원금대비수익률(%)', val_tot_ret) 
                        c4.metric("원금대비 수익률", f"{val_prin_ret}%")
                        c5.metric("총 수익률", f"{val_tot_ret}%")

                        # 💡 피드백 반영: 잃어버렸던 '정산수익금' 아코디언(화살표) 메뉴 완벽 복구!
                        if '정산수익금' in acc_df.columns and acc_df['정산수익금'].sum() > 0:
                            with st.expander(f"💵 {acc} 연도별 정산수익금 내역 보기"):
                                acc_df_settle = acc_df[acc_df['정산수익금'] > 0].copy()
                                acc_df_settle['연도'] = acc_df_settle['날짜'].dt.year.astype(str) + "년"
                                yearly_settle = acc_df_settle.groupby('연도')['정산수익금'].sum().reset_index()

                                settle_html = "<table style='width: 100%; text-align: center; border-collapse: collapse; font-size: 16px;'>"
                                settle_html += "<tr style='background-color: #f0f2f6; border-bottom: 2px solid #ccc;'><th>정산 연도</th><th>정산수익금 합계</th></tr>"
                                for _, row in yearly_settle.iterrows():
                                    settle_html += f"<tr><td style='padding: 10px; border-bottom: 1px solid #eaeaea;'>{row['연도']}</td><td style='padding: 10px; border-bottom: 1px solid #eaeaea; color: #CD2E3A; font-weight: bold;'>{row['정산수익금']:,.0f}원</td></tr>"
                                settle_html += "</table><br>"
                                st.markdown(settle_html, unsafe_allow_html=True)

                        if "원금대비수익률(%)" in acc_df.columns:
                            color = '#888888' if status == '해지' else '#FF7F0E'
                            acc_df['목표자산'] = acc_df['총투자금'].where(acc_df['총투자금'] > 0, acc_df['투자원금']) if '총투자금' in acc_df.columns else acc_df['투자원금']
                            acc_df['목표대비증감(%)'] = acc_df.apply(
                                lambda r: ((r['평가자산'] - r['목표자산']) / r['목표자산'] * 100) if r['목표자산'] > 0 else 0.0,
                                axis=1
                            )
                            acc_df['목표대비표기'] = acc_df['목표대비증감(%)'].apply(lambda v: f"+{v:.2f}%" if v >= 0 else f"{v:.2f}%")

                            fig1 = px.line(
                                acc_df,
                                x="날짜",
                                y="원금대비수익률(%)",
                                markers=True,
                                title=f"🟠 {acc} 수익률 추이  |  🎯 목표자산: {target_val:,.0f}원 ({target_diff_str})",
                                custom_data=['평가자산', '목표자산', '목표대비표기']
                            )
                            fig1.update_traces(
                                line=dict(width=3, color=color),
                                hovertemplate="<b>%{x|%Y년 %m월 %d일}</b><br>" +
                                              "원금대비 수익률: <b>%{y:.2f}%</b><br>" +
                                              "평가자산: <b>%{customdata[0]:,.0f}원</b><br>" +
                                              "🎯 목표자산: <b>%{customdata[1]:,.0f}원</b><br>" +
                                              "목표대비: <b>%{customdata[2]}</b><extra></extra>"
                            )
                            if prin_val > 0 and target_val > 0:
                                target_line_y = (target_val / prin_val) * 100
                                fig1.add_hline(
                                    y=target_line_y,
                                    line_dash="dash",
                                    line_color="#CD2E3A",
                                    annotation_text=f"🎯 목표자산 {target_val:,.0f}원 (현재 {target_diff_str})",
                                    annotation_position="top right",
                                    annotation_font_color="#CD2E3A"
                                )
                            fig1.update_xaxes(tickformat="%y년 %m월", dtick="M1")
                            st.plotly_chart(fig1, use_container_width=True)
                        st.markdown("<hr style='border: 1px dashed #ddd;'>", unsafe_allow_html=True)
                else: st.info("내역이 없습니다.")

            with sub_tabs[1]:
                if not c_isa.empty:
                    for acc in c_isa['계좌명'].unique():
                        acc_df = c_isa[c_isa['계좌명'] == acc].copy()
                        latest = acc_df.iloc[-1]
                        status = str(latest.get('비고', '운용중')).strip()

                        if status == '해지':
                            st.markdown(f"#### 🛑 [{acc}] <span style='color:red; font-size:16px;'>(해지)</span>", unsafe_allow_html=True)
                        else:
                            st.markdown(f"#### 💎 [{acc}]")

                        c1, c2, c3 = st.columns(3)
                        c1.metric("평가금액", f"{latest.get('평가금액', 0):,.0f}원")
                        c2.metric("투자원금", f"{latest.get('투자원금', 0):,.0f}원")
                        c3.metric("총 수익률(%)", f"{latest.get('수익률(%)', 0)}%")

                        if "수익률(%)" in acc_df.columns:
                            color = '#888888' if status == '해지' else '#9467BD'
                            fig_isa = px.line(acc_df, x="날짜", y="수익률(%)", markers=True, title=f"🟣 {acc} 총 수익률 추이")
                            fig_isa.update_traces(line=dict(width=3, color=color))
                            fig_isa.update_xaxes(tickformat="%y년 %m월", dtick="M1")
                            st.plotly_chart(fig_isa, use_container_width=True)

                        st.markdown("<hr style='border: 1px dashed #ddd;'>", unsafe_allow_html=True)
                else: st.info("ISA계좌 내역이 없습니다.")

            with sub_tabs[2]:
                if not c_pen.empty:
                    for acc in c_pen['계좌명'].unique():
                        acc_df = c_pen[c_pen['계좌명'] == acc]
                        latest = acc_df.iloc[-1]
                        st.markdown(f"#### 🛡️ [{acc}]")
                        c1, c2, c3 = st.columns(3)
                        c1.metric("평가금액", f"{latest.get('평가금액', 0):,.0f}원")
                        c2.metric("납입원금", f"{latest.get('납입원금', 0):,.0f}원")
                        c3.metric("총 수익률(%)", f"{latest.get('수익률(%)', 0)}%")

                        if "수익률(%)" in acc_df.columns:
                            fig2 = px.line(acc_df, x="날짜", y="수익률(%)", markers=True, title=f"🟢 {acc} 총 수익률 추이")
                            fig2.update_traces(line=dict(width=3, color='#2CA02C'))
                            fig2.update_xaxes(tickformat="%y년 %m월", dtick="M1")
                            st.plotly_chart(fig2, use_container_width=True)

                        st.markdown("<hr style='border: 1px dashed #ddd;'>", unsafe_allow_html=True)
                else: st.info("연금저축 내역이 없습니다.")

            with sub_tabs[3]:
                if not c_irp.empty:
                    for acc in c_irp['계좌명'].unique():
                        acc_df = c_irp[c_irp['계좌명'] == acc]
                        latest = acc_df.iloc[-1]
                        st.markdown(f"#### 🏦 [{acc}]")
                        c1, c2, c3 = st.columns(3)
                        c1.metric("평가금액", f"{latest.get('평가금액', 0):,.0f}원")
                        c2.metric("납입원금", f"{latest.get('납입원금', 0):,.0f}원")
                        c3.metric("총 수익률(%)", f"{latest.get('수익률(%)', 0)}%")

                        if "수익률(%)" in acc_df.columns:
                            fig_irp = px.line(acc_df, x="날짜", y="수익률(%)", markers=True, title=f"🟢 {acc} 총 수익률 추이")
                            fig_irp.update_traces(line=dict(width=3, color='#2CA02C'))
                            fig_irp.update_xaxes(tickformat="%y년 %m월", dtick="M1")
                            st.plotly_chart(fig_irp, use_container_width=True)

                        st.markdown("<hr style='border: 1px dashed #ddd;'>", unsafe_allow_html=True)
                else: st.info("IRP 내역이 없습니다.")

            with sub_tabs[4]:
                if not c_stock.empty:
                    for acc in c_stock['계좌명'].unique():
                        acc_df = c_stock[c_stock['계좌명'] == acc]
                        latest = acc_df.iloc[-1]
                        st.markdown(f"#### 📈 [{acc}]")

                        c1, c2, c3 = st.columns(3)
                        c1.metric("평가금액", f"{latest.get('평가금액', 0):,.0f}원")
                        c2.metric("투자원금", f"{latest.get('투자원금', 0):,.0f}원")
                        c3.metric("총 수익률(%)", f"{latest.get('수익률(%)', 0)}%")

                        if '갯수' in acc_df.columns:
                            cnt = int(latest.get('갯수', 0))
                            if cnt > 0:
                                st.caption(f"📌 계좌 순번: {cnt}")

                        if "수익률(%)" in acc_df.columns:
                            fig3 = px.line(acc_df, x="날짜", y="수익률(%)", markers=True, title=f"🔵 {acc} 총 수익률 추이")
                            fig3.update_traces(line=dict(width=3, color='#1F77B4'))
                            fig3.update_xaxes(tickformat="%y년 %m월", dtick="M1")
                            st.plotly_chart(fig3, use_container_width=True)

                        st.markdown("<hr style='border: 1px dashed #ddd;'>", unsafe_allow_html=True)
                else: st.info("위탁계좌 내역이 없습니다.")

            with sub_tabs[5]:
                if not c_fund.empty:
                    for acc in c_fund['계좌명'].unique():
                        acc_df = c_fund[c_fund['계좌명'] == acc].copy()
                        latest = acc_df.iloc[-1]
                        status = str(latest.get('비고', '운용중')).strip()

                        if status == '해지':
                            st.markdown(f"#### 🛑 [{acc}] <span style='color:red; font-size:16px;'>(해지)</span>", unsafe_allow_html=True)
                        else:
                            st.markdown(f"#### 🧺 [{acc}]")

                        c1, c2, c3 = st.columns(3)
                        c1.metric("평가금액", f"{latest.get('평가금액', 0):,.0f}원")
                        c2.metric("투자원금", f"{latest.get('투자원금', 0):,.0f}원")
                        c3.metric("총 수익률(%)", f"{latest.get('수익률(%)', 0)}%")

                        if "수익률(%)" in acc_df.columns:
                            color = '#888888' if status == '해지' else '#E3B505'
                            fig_fund = px.line(acc_df, x="날짜", y="수익률(%)", markers=True, title=f"🟡 {acc} 총 수익률 추이")
                            fig_fund.update_traces(line=dict(width=3, color=color))
                            fig_fund.update_xaxes(tickformat="%y년 %m월", dtick="M1")
                            st.plotly_chart(fig_fund, use_container_width=True)

                        st.markdown("<hr style='border: 1px dashed #ddd;'>", unsafe_allow_html=True)
                else: st.info("수익증권계좌 내역이 없습니다.")
        
        with client_main_tabs[1]:
            render_insurance_section(client, safe_client_name, key_prefix="vip")
    else:
        st.info("👆 위 검색창을 클릭하여 조회할 VIP 고객을 선택해 주세요.")

# ==========================================
# 2️⃣ 두 번째 탭: 보험자산관리 고객
# ==========================================
with tabs[1]:
    st.header("🩺 보험자산관리 고객 보장현황")
    col_ins_sel, col_ins_chk = st.columns([3, 1])
    with col_ins_chk:
        st.markdown("<br>", unsafe_allow_html=True)
        include_vip_in_ins = st.checkbox("VIP 고객 포함 보기", value=False, key="ins_include_vip")
    target_ins_list = ins_all_list if include_vip_in_ins else (ins_only_list if ins_only_list else ins_all_list)
    with col_ins_sel:
        selected_ins_client = st.selectbox(
            f"👤 보험 고객명 검색 (총 {len(target_ins_list)}명):",
            ["--- 고객을 선택하세요 ---"] + target_ins_list,
            key="ins_client_select"
        )
    if selected_ins_client != "--- 고객을 선택하세요 ---":
        render_insurance_section(selected_ins_client, mask_name(selected_ins_client), key_prefix="ins")
    else:
        st.info("👆 위 검색창을 클릭하여 조회할 보험 고객을 선택해 주세요.")

# ==========================================
# 3️⃣ 세 번째 탭: 랩어카운트 평균수익률
# ==========================================
with tabs[2]:
    st.header("🏆 가입 연도 및 투자 종류별 평균 수익률")
    if not df_rap.empty:
        if '수익률(%)' in df_rap.columns:
            active_df = df_rap[df_rap['비고'] != '해지'].copy() if '비고' in df_rap.columns else df_rap.copy()
            if not active_df.empty:
                if '투자시작일' in active_df.columns:
                    latest_df = active_df.sort_values('날짜').groupby(['고객명', '계좌명']).tail(1).copy()
                    latest_df['가입연도'] = latest_df['투자시작일'].astype(str).str.strip().str[:4] + "년"
                    cols_to_mean = [c for c in ['원금대비수익률(%)', '수익률(%)'] if c in latest_df.columns]
                    yearly_avg = latest_df.groupby(['가입연도', '계좌명'])[cols_to_mean].mean().reset_index().round(2)
                    
                    st.markdown("<br>", unsafe_allow_html=True)
                    
                    fig_bar = px.bar(
                        yearly_avg, 
                        x='가입연도', 
                        y='수익률(%)', 
                        color='계좌명', 
                        barmode='group',
                        text='수익률(%)',
                        color_discrete_map={'미국투자': '#1F77B4', '국내투자': '#FF7F0E'},
                        title="📊 연도별 랩어카운트 평균 수익률 시각화"
                    )
                    fig_bar.update_traces(texttemplate='%{text}%', textposition='outside')
                    fig_bar.update_layout(height=450, hoverlabel=dict(font_size=16), yaxis_title="평균 수익률(%)")
                    st.plotly_chart(fig_bar, use_container_width=True)
                    
                    st.markdown("<hr style='border: 1px dashed #ddd;'>", unsafe_allow_html=True)
                    st.markdown("#### 📌 상세 수익률 현황 (미국 vs 국내)")
                    
                    us_df = yearly_avg[yearly_avg['계좌명'].str.contains('미국')].copy()
                    kr_df = yearly_avg[yearly_avg['계좌명'].str.contains('국내')].copy()
                    
                    col_us, col_kr = st.columns(2)
                    
                    with col_us:
                        st.markdown("##### 🇺🇸 미국투자 평균 수익률")
                        if not us_df.empty:
                            us_html = "<table style='width: 100%; text-align: center; border-collapse: collapse; font-size: 16px;'>"
                            us_html += "<tr style='background-color: #e6f2ff; border-bottom: 2px solid #1F77B4;'><th>가입연도</th><th>원금대비수익률</th><th>총 수익률</th></tr>"
                            for _, row in us_df.iterrows():
                                val1 = row.get('원금대비수익률(%)', row['수익률(%)'])
                                val2 = row['수익률(%)']
                                us_html += f"<tr><td style='padding: 12px; border-bottom: 1px solid #ddd;'><b>{row['가입연도']}</b></td><td style='padding: 12px; border-bottom: 1px solid #ddd; color: #CD2E3A;'>{val1:.2f}%</td><td style='padding: 12px; border-bottom: 1px solid #ddd; color: #CD2E3A; font-weight: bold; font-size: 18px;'>{val2:.2f}%</td></tr>"
                            us_html += "</table>"
                            st.markdown(us_html, unsafe_allow_html=True)
                        else:
                            st.info("미국투자 데이터가 없습니다.")
                            
                    with col_kr:
                        st.markdown("##### 🇰🇷 국내투자 평균 수익률")
                        if not kr_df.empty:
                            kr_html = "<table style='width: 100%; text-align: center; border-collapse: collapse; font-size: 16px;'>"
                            kr_html += "<tr style='background-color: #fff0e6; border-bottom: 2px solid #FF7F0E;'><th>가입연도</th><th>원금대비수익률</th><th>총 수익률</th></tr>"
                            for _, row in kr_df.iterrows():
                                val1 = row.get('원금대비수익률(%)', row['수익률(%)'])
                                val2 = row['수익률(%)']
                                kr_html += f"<tr><td style='padding: 12px; border-bottom: 1px solid #ddd;'><b>{row['가입연도']}</b></td><td style='padding: 12px; border-bottom: 1px solid #ddd; color: #CD2E3A;'>{val1:.2f}%</td><td style='padding: 12px; border-bottom: 1px solid #ddd; color: #CD2E3A; font-weight: bold; font-size: 18px;'>{val2:.2f}%</td></tr>"
                            kr_html += "</table>"
                            st.markdown(kr_html, unsafe_allow_html=True)
                        else:
                            st.info("국내투자 데이터가 없습니다.")

                else:
                    st.warning("투자시작일 데이터가 필요합니다.")
            else:
                st.info("현재 운용중인 데이터가 없습니다.")
        else:
            st.warning("데이터에 '수익률(%)' 열이 없습니다.")
    else:
        st.info("현재 분석 가능한 랩어카운트 데이터가 없습니다.")

# ==========================================
# 4️⃣ 네 번째 탭: 본사 대표계좌 운용성과
# ==========================================
with tabs[3]:
    st.header("🏢 본사 대표계좌 운용성과")
    if not rep_df.empty and '기준일' in rep_df.columns:
        clean_rep_df = rep_df.dropna(subset=['기준일']).copy()
        
        if not clean_rep_df.empty:
            latest_date = clean_rep_df['기준일'].max()
            latest_date_str = latest_date.strftime('%Y년 %m월 %d일') if isinstance(latest_date, pd.Timestamp) else str(latest_date)
            st.markdown(f"#### 📅 최근 업데이트 기준일: **{latest_date_str}**")
            
            latest_df = clean_rep_df[clean_rep_df['기준일'] == latest_date].copy()
            display_df = latest_df.copy()
            display_df['기준일'] = display_df['기준일'].dt.strftime('%Y-%m-%d') if pd.api.types.is_datetime64_any_dtype(display_df['기준일']) else display_df['기준일']
            
            dynamic_table_height = (len(display_df) * 36) + 42 
            st.dataframe(display_df, use_container_width=True, height=dynamic_table_height)
            
            st.markdown("<br>", unsafe_allow_html=True)
            
            st.markdown("#### 📈 과거부터 현재까지 1Y 수익률 추이")
            
            if len(clean_rep_df['기준일'].unique()) > 1:
                trend_df = clean_rep_df.dropna(subset=['1Y']).sort_values('기준일')
                
                fig_trend = px.line(trend_df, x='기준일', y='1Y', color='상품명', markers=True)
                fig_trend.update_xaxes(title=None, tickformat="%y년 %m월 %d일")
                fig_trend.update_yaxes(title="1Y 수익률(%)")
                
                fig_trend.update_traces(
                    line=dict(width=4), 
                    hovertemplate="<b><span style='font-size:16px;'>%{x|%Y년 %m월 %d일}</span></b><br>" +
                                  "<b><span style='font-size:20px; color:#1F77B4;'>수익률: %{y:.2f}%</span></b><extra></extra>"
                )
                
                fig_trend.update_layout(height=900, hoverlabel=dict(font=dict(size=18)))
                st.plotly_chart(fig_trend, use_container_width=True)
            else:
                st.info("💡 과거 데이터가 앞으로 더 누적되면 여기에 시계열 추이 선 그래프가 화려하게 나타납니다.")
        else:
            st.info("데이터를 불러오는 중이거나 아직 입력되지 않았습니다.")
    else:
        st.info("데이터를 불러오는 중이거나 아직 입력되지 않았습니다.")

# ==========================================
# 📚 온라인 펀드 라인업 로드 함수 (월배당 설계 & 펀드 라인업 공용)
# ==========================================
@st.cache_data(ttl=3600)
def load_fund_lineup():
    csv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fund_lineup.csv")
    if not os.path.exists(csv_path):
        return pd.DataFrame()
    df_fl = pd.read_csv(csv_path, encoding="utf-8-sig")
    num_cols = ["설정액(억원)", "기준가", "총보수(%)", "선취수수료(%)", "1개월(%)", "3개월(%)", "6개월(%)", "1년(%)", "3년(%)"]
    for c in num_cols:
        if c in df_fl.columns:
            df_fl[c] = pd.to_numeric(df_fl[c].astype(str).str.replace(",", "", regex=False), errors="coerce")
    for c in ["펀드명", "운용사", "대분류", "투자유형", "위험등급", "클래스구분", "계좌구분", "월지급여부", "설정일"]:
        if c in df_fl.columns:
            df_fl[c] = df_fl[c].fillna("").astype(str).str.strip()
    return df_fl

# ==========================================
# 5️⃣ 다섯 번째 탭: 월배당 펀드 맞춤 설계 (유안타 온라인 정기배당 전체)
# ==========================================
with tabs[4]:
    st.header("💵 월배당 펀드 맞춤 설계 (유안타 온라인 정기배당 전체)")
    st.caption("유안타증권 온라인·모바일 매수 가능 월배당 펀드 5종의 연·월 배당률, 지급 시기, 배당 구조와 예상 월배당금을 한눈에 비교해 볼 수 있습니다.")

    # 실제 테스트 계좌(총 4만원) 월별 실제 배당금(세후 실수령) 누적 기록
    TEST_FUND_PRINCIPALS = {"피델리티": 13200, "다올": 13200, "에이비": 13600}
    TEST_DIVIDEND_HISTORY = [
        {"지급월": "2026-12", "피델리티": 30, "다올": 72, "에이비": 104},
    ]

    _hist_cnt = len(TEST_DIVIDEND_HISTORY)
    _avg_fid_m = sum(x["피델리티"] for x in TEST_DIVIDEND_HISTORY) / _hist_cnt
    _avg_daol_m = sum(x["다올"] for x in TEST_DIVIDEND_HISTORY) / _hist_cnt
    _avg_ab_m = sum(x["에이비"] for x in TEST_DIVIDEND_HISTORY) / _hist_cnt
    _avg_tot_m = _avg_fid_m + _avg_daol_m + _avg_ab_m
    _tot_test_prin = sum(TEST_FUND_PRINCIPALS.values())

    _avg_fid_after = (_avg_fid_m / TEST_FUND_PRINCIPALS["피델리티"]) * 12.0 * 100.0
    _avg_daol_after = (_avg_daol_m / TEST_FUND_PRINCIPALS["다올"]) * 12.0 * 100.0
    _avg_ab_after = (_avg_ab_m / TEST_FUND_PRINCIPALS["에이비"]) * 12.0 * 100.0
    _avg_tot_after = (_avg_tot_m / _tot_test_prin) * 12.0 * 100.0

    # 세후 실수령 기준을 세전 연 분배율로 환산 (세후 모드 선택 시 실측 평균과 정확히 일치)
    _def_r_fid = round(_avg_fid_after / 0.846, 2)
    _def_r_daol = round(_avg_daol_after / 0.846, 2)
    _def_r_ab = round(_avg_ab_after / 0.846, 2)

    # 0. 월배당 펀드 5종 배당 핵심 비교표 (연배당률 · 월배당률 · 배당주기 · 지급시기 · 배당특징 중심)
    st.markdown("#### 📋 유안타증권 온라인 월배당 펀드 5종 배당 핵심 비교")
    div_spec_rows = [
        {
            "펀드명": "피델리티 월지급식 글로벌 배당 인컴",
            "가입유형": "온라인 선취형 (A-e) · 글로벌 배당주",
            "연배당률": f"세전 약 {_def_r_fid:.2f}%<br><span style='color:#15803D; font-size:12px;'>세후 연 {_avg_fid_after:.2f}%</span>",
            "월배당률": f"세전 약 {_def_r_fid/12:.2f}%<br><span style='color:#15803D; font-size:12px;'>세후 월 {_avg_fid_after/12:.2f}%</span>",
            "배당주기": "<span style='background:#EFF6FF; color:#1D4ED8; padding:3px 8px; border-radius:4px; font-weight:bold;'>매월 1회</span>",
            "지급시기": "<b>매월 초~중순</b><br><span style='color:#64748B; font-size:12px;'>전월 말 결산 후 5영업일 이내</span>",
            "특징": "전 세계 우량 배당주에 분산 투자. 고정 목표 분배율 없이 실제 배당 수익 위주로 지급해 <b>원금 성장과 안정 배당</b>을 동시에 추구."
        },
        {
            "펀드명": "삼성 ETF를 담아 매월 두 번 배당",
            "가입유형": "온라인 선취형(Ae)·미징구형(Ce) · 채권혼합",
            "연배당률": "목표 연 5.00%<br><span style='color:#64748B; font-size:12px;'>세후 예상 연 4.23%</span>",
            "월배당률": "목표 월 0.42%<br><span style='color:#7C3AED; font-size:12px; font-weight:bold;'>1회당 약 0.21% × 2회</span>",
            "배당주기": "<span style='background:#F5F3FF; color:#6D28D9; padding:3px 8px; border-radius:4px; font-weight:bold;'>매월 2회</span>",
            "지급시기": "<b>매월 1일 · 15일</b><br><span style='color:#6D28D9; font-size:12px;'>보름 간격 월 2회 분할 입금</span>",
            "특징": "<b>국내 최초 월 2회 배당 공모펀드.</b> 고배당주·커버드콜·리츠·채권 상장지수펀드(ETF)를 자동 조합해 1일과 15일에 나눠 지급하며, 하락장엔 채권 비중을 조절해 방어."
        },
        {
            "펀드명": "신한 MAN 글로벌 하이일드 월배당",
            "가입유형": "온라인 선취형(A-e)·미징구형(C-e) · 해외채권(환헤지)",
            "연배당률": "목표 연 7.00%<br><span style='color:#64748B; font-size:12px;'>세후 예상 연 5.92%</span>",
            "월배당률": "목표 월 0.58%<br><span style='color:#64748B; font-size:12px;'>세후 예상 월 0.49%</span>",
            "배당주기": "<span style='background:#FDF2F8; color:#BE185D; padding:3px 8px; border-radius:4px; font-weight:bold;'>매월 1회</span>",
            "지급시기": "<b>매월 중순~하순</b><br><span style='color:#64748B; font-size:12px;'>월중 기준일 경과 후 입금</span>",
            "특징": "글로벌 하이일드 회사채의 높은 이자 수익을 바탕으로 <b>연 7% 수준</b>을 목표로 매월 지급. 환헤지(H) 적용으로 환율 변동 부담을 낮춘 채권형 월배당."
        },
        {
            "펀드명": "다올 월지급 미국 폴른엔젤 하이일드",
            "가입유형": "온라인 선취형(Ae)·미징구형(Ce) · 미국채권(환헤지)",
            "연배당률": f"세전 약 {_def_r_daol:.2f}%<br><span style='color:#15803D; font-size:12px;'>세후 연 {_avg_daol_after:.2f}%</span>",
            "월배당률": f"세전 약 {_def_r_daol/12:.2f}%<br><span style='color:#15803D; font-size:12px;'>세후 월 {_avg_daol_after/12:.2f}%</span>",
            "배당주기": "<span style='background:#F0FDFA; color:#0F766E; padding:3px 8px; border-radius:4px; font-weight:bold;'>매월 1회</span>",
            "지급시기": "<b>매월 하순</b><br><span style='color:#64748B; font-size:12px;'>매월 20일 기준 · 5영업일 이내</span>",
            "특징": "우량 등급에서 잠시 내려온 미국 회사채(폴른엔젤)에 투자해 일반 하이일드보다 신용 안정성을 챙기면서 높은 이자를 매월 20일 기준으로 지급."
        },
        {
            "펀드명": "에이비(AB) 월지급 글로벌 고수익",
            "가입유형": "온라인 선취형 (Ae) · 글로벌 고수익 채권",
            "연배당률": f"세전 약 {_def_r_ab:.2f}%<br><span style='color:#15803D; font-size:12px;'>세후 연 {_avg_ab_after:.2f}%</span>",
            "월배당률": f"세전 약 {_def_r_ab/12:.2f}%<br><span style='color:#15803D; font-size:12px;'>세후 월 {_avg_ab_after/12:.2f}%</span>",
            "배당주기": "<span style='background:#FFFBEB; color:#B45309; padding:3px 8px; border-radius:4px; font-weight:bold;'>매월 1회</span>",
            "지급시기": "<b>매월 하순</b><br><span style='color:#64748B; font-size:12px;'>매월 20일 기준 · 5영업일 이내</span>",
            "특징": "전 세계 고수익·신흥국 채권 이자를 바탕으로 <b>5종 중 월배당 체감이 가장 높음</b>. 단, 하락장 시 분배금 지급으로 기준가가 내려갈 수 있어 주식형과 분산 권장."
        },
    ]

    spec_html = []
    spec_html.append('<table style="width:100%; border-collapse:collapse; font-size:13.5px; font-family:\'Malgun Gothic\',sans-serif; margin-bottom:10px;">')
    spec_html.append('<thead><tr style="background:#0F1E36; color:#FFFFFF; text-align:center;">'
        '<th style="padding:10px; text-align:left; width:21%;">펀드명 (가입 유형)</th>'
        '<th style="padding:10px; width:13%;">연 배당률</th>'
        '<th style="padding:10px; width:13%;">월 배당률</th>'
        '<th style="padding:10px; width:9%;">배당주기</th>'
        '<th style="padding:10px; width:15%;">매월 지급 시기</th>'
        '<th style="padding:10px; text-align:left; width:29%;">배당 구조 및 핵심 특징</th>'
        '</tr></thead><tbody>')
    for idx_s, sr in enumerate(div_spec_rows):
        bg_s = "#FFFFFF" if idx_s % 2 == 0 else "#F8FAFC"
        spec_html.append(
            f'<tr style="background:{bg_s}; border-bottom:1px solid #E2E8F0; vertical-align:middle;">'
            f'<td style="padding:10px;"><b style="color:#0F1E36;">{sr["펀드명"]}</b><br><span style="font-size:11.5px; color:#64748B;">{sr["가입유형"]}</span></td>'
            f'<td style="padding:10px; text-align:center; font-weight:bold;">{sr["연배당률"]}</td>'
            f'<td style="padding:10px; text-align:center; font-weight:bold;">{sr["월배당률"]}</td>'
            f'<td style="padding:10px; text-align:center; white-space:nowrap;">{sr["배당주기"]}</td>'
            f'<td style="padding:10px; text-align:center;">{sr["지급시기"]}</td>'
            f'<td style="padding:10px; line-height:1.55; color:#334155;">{sr["특징"]}</td>'
            f'</tr>'
        )
    spec_html.append('</tbody></table>')
    st.markdown("".join(spec_html), unsafe_allow_html=True)

    # 월초 -> 월중 -> 월말 배당 캘린더 요약 배너
    st.markdown(
        '<div style="background:#F8FAFC; border:1px solid #CBD5E1; border-left:5px solid #0F1E36; border-radius:10px; padding:12px 16px; margin-bottom:14px; font-size:13.5px; font-family:\'Malgun Gothic\',sans-serif; color:#1E293B;">'
        '<b>🗓️ 한 달 배당 입금 흐름 (조합 투자 시 월 3~4회 현금흐름 완성)</b><br>'
        '<span style="color:#6D28D9; font-weight:bold;">① 매월 1일</span> 삼성 매월2회 (1차) &nbsp;→&nbsp; '
        '<span style="color:#1D4ED8; font-weight:bold;">② 매월 초~중순</span> 피델리티 배당 인컴 &nbsp;→&nbsp; '
        '<span style="color:#6D28D9; font-weight:bold;">③ 매월 15일</span> 삼성 매월2회 (2차) &nbsp;→&nbsp; '
        '<span style="color:#BE185D; font-weight:bold;">④ 매월 중~하순</span> 신한 MAN 하이일드 &nbsp;→&nbsp; '
        '<span style="color:#0F766E; font-weight:bold;">⑤ 매월 하순(20일 기준)</span> 다올 폴른엔젤 · 에이비 고수익'
        '</div>',
        unsafe_allow_html=True
    )

    # 내부 기준 분배율 자동 적용 (테스트 계좌 누적 평균 및 최신 분배율, 화면 비노출)
    r_fid = _def_r_fid
    r_daol = _def_r_daol
    r_ab = _def_r_ab
    r_shinhan = 7.00
    r_samsung = 5.00

    # 적합성 진단형 4단계 5종 조합 정의 (초고배당 / 고배당 / 안정배당 / 저배당)
    SUITABILITY_PRESETS = {
        "🔥 초고배당 (월배당 극대화)": {"fid": 5, "sam": 10, "shi": 15, "daol": 25, "ab": 45, "desc": "매달 받는 현금흐름을 최대로 끌어올리는 공격적 월배당 조합"},
        "⚡ 고배당 (현금흐름 중시)": {"fid": 15, "sam": 15, "shi": 20, "daol": 25, "ab": 25, "desc": "높은 월배당을 챙기면서 5종으로 고르게 분산하는 조합"},
        "⚖️ 안정배당 (원금·배당 균형)": {"fid": 35, "sam": 25, "shi": 15, "daol": 15, "ab": 10, "desc": "배당주 성장과 채권 이자의 균형을 맞춘 대표 추천 조합"},
        "🛡️ 저배당 (원금 성장 우선)": {"fid": 55, "sam": 25, "shi": 10, "daol": 5, "ab": 5, "desc": "장기 원금 성장을 최우선으로 하면서 꾸준한 배당을 받는 조합"},
    }
    preset_keys = list(SUITABILITY_PRESETS.keys())

    if "md_suit_choice" not in st.session_state:
        st.session_state["md_suit_choice"] = preset_keys[2]  # 기본: 안정배당
    if "md_lump_man" not in st.session_state:
        st.session_state["md_lump_man"] = 5000

    def _sync_suitability_amounts():
        sel = st.session_state.get("md_suit_choice", preset_keys[2])
        tot_m = int(st.session_state.get("md_lump_man", 5000))
        p = SUITABILITY_PRESETS.get(sel, SUITABILITY_PRESETS[preset_keys[2]])
        v_fid = round(tot_m * p["fid"] / 100)
        v_sam = round(tot_m * p["sam"] / 100)
        v_shi = round(tot_m * p["shi"] / 100)
        v_daol = round(tot_m * p["daol"] / 100)
        v_ab = max(0, tot_m - (v_fid + v_sam + v_shi + v_daol))
        st.session_state["calc_amt_fid"] = v_fid
        st.session_state["calc_amt_sam"] = v_sam
        st.session_state["calc_amt_shi"] = v_shi
        st.session_state["calc_amt_daol"] = v_daol
        st.session_state["calc_amt_ab"] = v_ab

    if "calc_amt_fid" not in st.session_state:
        _sync_suitability_amounts()

    st.markdown("---")
    st.markdown("#### 🎯 고객 성향별 맞춤 배당 조합 선택 (적합성 진단형)")
    suit_choice = st.radio(
        "투자 성향에 맞는 배당 유형을 선택하면 아래 5개 펀드 금액 계산기와 그래프에 즉시 반영됩니다.",
        preset_keys,
        horizontal=True,
        key="md_suit_choice",
        on_change=_sync_suitability_amounts
    )
    st.caption(f"💡 **{suit_choice}**: {SUITABILITY_PRESETS[suit_choice]['desc']}")

    c_inp1, c_inp2 = st.columns(2)
    c_inp1.number_input("💰 목돈 투자금 (만원)", min_value=0, max_value=500000, step=500, key="md_lump_man", on_change=_sync_suitability_amounts)
    monthly_man = c_inp2.number_input("🗓️ 매월 추가 적립금 (만원)", min_value=0, max_value=10000, value=50, step=10, key="md_monthly_man")
    tax_mult = 0.846
    tax_label = "세후"

    # 1. 펀드별 투자금액 직접 입력 월배당 계산기 (성향 선택 시 자동 채워지며 개별 수정도 가능)
    st.markdown("#### 🧮 펀드별 투자금액 및 예상 월배당 계산기")
    st.caption("성향을 선택하면 5개 펀드 금액이 자동 배분되며, 원하는 펀드 금액을 직접 수정하셔도 아래 표와 그래프에 즉시 반영됩니다.")

    dc1, dc2, dc3, dc4, dc5 = st.columns(5)
    amt_fid_m = dc1.number_input("① 피델리티 배당 인컴 (만원)", min_value=0, max_value=500000, step=100, key="calc_amt_fid")
    amt_sam_m = dc2.number_input("② 삼성 매월2회 배당 (만원)", min_value=0, max_value=500000, step=100, key="calc_amt_sam")
    amt_shi_m = dc3.number_input("③ 신한 MAN 월배당 (만원)", min_value=0, max_value=500000, step=100, key="calc_amt_shi")
    amt_daol_m = dc4.number_input("④ 다올 폴른엔젤 (만원)", min_value=0, max_value=500000, step=100, key="calc_amt_daol")
    amt_ab_m = dc5.number_input("⑤ 에이비 고수익 (만원)", min_value=0, max_value=500000, step=100, key="calc_amt_ab")

    direct_items = [
        {"명": "피델리티 월지급식 글로벌 배당 인컴", "약칭": "피델리티 배당 인컴", "금액": amt_fid_m, "연율": r_fid, "지급": "매월 초~중순 (월 1회)", "횟수": 1, "색상": "#1D4ED8"},
        {"명": "삼성 ETF를 담아 매월 두 번 배당", "약칭": "삼성 매월2회 배당", "금액": amt_sam_m, "연율": r_samsung, "지급": "매월 1일 · 15일 (월 2회)", "횟수": 2, "색상": "#7C3AED"},
        {"명": "신한 MAN 글로벌 하이일드 월배당", "약칭": "신한 MAN 월배당", "금액": amt_shi_m, "연율": r_shinhan, "지급": "매월 중순~하순 (월 1회)", "횟수": 1, "색상": "#DB2777"},
        {"명": "다올 월지급 미국 폴른엔젤 하이일드", "약칭": "다올 폴른엔젤 채권", "금액": amt_daol_m, "연율": r_daol, "지급": "매월 하순 · 20일 기준 (월 1회)", "횟수": 1, "색상": "#0D9488"},
        {"명": "에이비(AB) 월지급 글로벌 고수익", "약칭": "에이비 고수익 채권", "금액": amt_ab_m, "연율": r_ab, "지급": "매월 하순 · 20일 기준 (월 1회)", "횟수": 1, "색상": "#D97706"},
    ]

    d_tot_man = sum(x["금액"] for x in direct_items)
    lump_man = d_tot_man
    lump_won = d_tot_man * 10000.0
    d_tot_m_pre = sum((di["금액"] * 10000.0) * (di["연율"] / 100.0) / 12.0 for di in direct_items)
    d_tot_m_aft = d_tot_m_pre * 0.846
    blend_rate = ((d_tot_m_pre * 12.0) / lump_won * 100.0) if lump_won > 0 else 0.0
    est_monthly_disp = d_tot_m_aft
    est_annual_disp = est_monthly_disp * 12.0

    km1, km2, km3, km4 = st.columns(4)
    km1.metric("총 투자금액", f"{d_tot_man:,.0f}만원")
    km2.metric("조합 평균 예상 연 배당률", f"연 {blend_rate:.2f}%", "세전 기준")
    km3.metric(f"예상 월 배당금 ({tax_label})", f"{est_monthly_disp:,.0f}원", "매월 수령 예상")
    km4.metric(f"예상 연 배당금 합계 ({tax_label})", f"{est_annual_disp:,.0f}원")

    col_tbl, col_pie = st.columns([1.75, 1.0])
    with col_tbl:
        d_rows = []
        d_rows.append('<table style="width:100%; border-collapse:collapse; font-size:13.5px; font-family:\'Malgun Gothic\',sans-serif; margin-top:6px;">')
        d_rows.append('<thead><tr style="background:#0F1E36; color:#FFFFFF; text-align:center;">'
            '<th style="padding:10px; text-align:left;">펀드명</th>'
            '<th style="padding:10px;">비중</th>'
            '<th style="padding:10px; text-align:right;">투자금액</th>'
            '<th style="padding:10px; text-align:center;">연 배당률</th>'
            '<th style="padding:10px; text-align:right; background:#1E3A8A;">예상 월 배당금 · 세전 (세후)</th>'
            '<th style="padding:10px; text-align:right;">연간 합계 · 세전 (세후)</th>'
            '</tr></thead><tbody>')

        for di in direct_items:
            won = di["금액"] * 10000.0
            pct_share = (di["금액"] / d_tot_man * 100.0) if d_tot_man > 0 else 0.0
            m_pre = won * (di["연율"] / 100.0) / 12.0
            m_aft = m_pre * 0.846
            y_pre = m_pre * 12.0
            y_aft = m_aft * 12.0

            if di["금액"] == 0:
                row_style = "background:#F8FAFC; color:#94A3B8; border-bottom:1px solid #E2E8F0;"
                m_cell = "0원 (세후 0원)"
                y_cell = "0원 (세후 0원)"
            else:
                row_style = "background:#FFFFFF; color:#0F1E36; border-bottom:1px solid #E2E8F0;"
                if di["횟수"] == 2:
                    half_pre = m_pre / 2.0
                    half_aft = m_aft / 2.0
                    m_cell = (
                        f"<b>{m_pre:,.0f}원</b> <span style='color:#15803D; font-weight:bold;'>(세후 {m_aft:,.0f}원)</span>"
                        f"<br><span style='font-size:11.5px; color:#6D28D9;'>↳ 1차(1일): {half_pre:,.0f}원 (세후 {half_aft:,.0f}원)</span>"
                        f"<br><span style='font-size:11.5px; color:#6D28D9;'>↳ 2차(15일): {half_pre:,.0f}원 (세후 {half_aft:,.0f}원)</span>"
                    )
                else:
                    m_cell = f"<b>{m_pre:,.0f}원</b> <span style='color:#15803D; font-weight:bold;'>(세후 {m_aft:,.0f}원)</span>"
                y_cell = f"{y_pre:,.0f}원 <span style='color:#475569;'>(세후 {y_aft:,.0f}원)</span>"

            d_rows.append(
                f'<tr style="{row_style}">'
                f'<td style="padding:9px; font-weight:bold;">{di["명"]}<br><span style="font-size:11.5px; color:#64748B; font-weight:normal;">{di["지급"]}</span></td>'
                f'<td style="padding:9px; text-align:center; font-weight:bold; color:{di["색상"]};">{pct_share:.0f}%</td>'
                f'<td style="padding:9px; text-align:right;">{di["금액"]:,}만원</td>'
                f'<td style="padding:9px; text-align:center;">연 {di["연율"]:.2f}%</td>'
                f'<td style="padding:9px; text-align:right; background:#F0FDF4; line-height:1.55;">{m_cell}</td>'
                f'<td style="padding:9px; text-align:right;">{y_cell}</td>'
                f'</tr>'
            )

        d_rows.append(
            f'<tr style="background:#F1F5F9; border-top:2px solid #0F1E36; font-weight:bold;">'
            f'<td style="padding:10px;">총 합계</td>'
            f'<td style="padding:10px; text-align:center;">100%</td>'
            f'<td style="padding:10px; text-align:right;">{d_tot_man:,}만원</td>'
            f'<td style="padding:10px; text-align:center;">평균 {blend_rate:.2f}%</td>'
            f'<td style="padding:10px; text-align:right; background:#DCFCE7; color:#0F1E36;">월 {d_tot_m_pre:,.0f}원 <span style="color:#15803D;">(세후 {d_tot_m_aft:,.0f}원)</span></td>'
            f'<td style="padding:10px; text-align:right;">연 {d_tot_m_pre*12:,.0f}원 <span style="color:#475569;">(세후 {d_tot_m_aft*12:,.0f}원)</span></td>'
            f'</tr></tbody></table><br>'
        )
        st.markdown("".join(d_rows), unsafe_allow_html=True)

    with col_pie:
        pie_df = pd.DataFrame([{"펀드": di["약칭"], "금액": di["금액"]} for di in direct_items if di["금액"] > 0])
        if not pie_df.empty:
            fig_md_pie = px.pie(
                pie_df, names="펀드", values="금액", hole=0.46,
                color="펀드",
                color_discrete_map={
                    "피델리티 배당 인컴": "#1D4ED8",
                    "삼성 매월2회 배당": "#7C3AED",
                    "신한 MAN 월배당": "#DB2777",
                    "다올 폴른엔젤 채권": "#0D9488",
                    "에이비 고수익 채권": "#D97706"
                }
            )
            fig_md_pie.update_traces(textinfo="label+percent", textfont_size=12.5)
            fig_md_pie.update_layout(height=320, margin=dict(t=15, b=10, l=10, r=10), showlegend=False)
            st.plotly_chart(fig_md_pie, use_container_width=True)

    # 🔒 관리자 모드 활성화 시에만 표시: 월배당 펀드 예상 투권인 수수료 (선취·후취 60% + 유지보수 60%)
    if st.session_state.get("is_admin", False):
        st.markdown(
            '<div style="background:#FFF7ED; border:1px solid #FDBA74; border-left:5px solid #EA580C; border-radius:10px; padding:12px 16px; margin-bottom:10px; font-family:\'Malgun Gothic\',sans-serif;">'
            '<b style="color:#9A3412; font-size:15px;">🔒 [관리자 전용] 월배당 펀드 예상 투권인 수수료 (선취·후취 60% + 유지보수 60%)</b><br>'
            '<span style="font-size:12.5px; color:#7C2D12;">위 계산기에 입력한 펀드별 투자금액을 기준으로 자동 계산됩니다. 왼쪽 설정에서 관리자 모드를 잠그면 고객 화면에서 완전히 숨겨집니다.</span>'
            '</div>',
            unsafe_allow_html=True
        )
        cls_c1, cls_c2, cls_c3 = st.columns(3)
        cls_sam = cls_c1.radio("삼성 매월2회 클래스", ["선취형(Ae · 선취0.25% / 유지0.20%)", "미징구형(Ce · 선취0% / 유지0.28%)"], horizontal=True, key="adm_cls_sam_v2")
        cls_shi = cls_c2.radio("신한 MAN 클래스", ["선취형(A-e · 선취0.40% / 유지0.30%)", "미징구형(C-e · 선취0% / 유지0.50%)"], horizontal=True, key="adm_cls_shi_v2")
        cls_daol = cls_c3.radio("다올 폴른엔젤 클래스", ["선취형(Ae · 선취0.40% / 유지0.325%)", "미징구형(Ce · 선취0% / 유지0.50%)"], horizontal=True, key="adm_cls_daol_v2")

        _def_front_sam = 0.25 if cls_sam.startswith("선취형") else 0.00
        _def_trail_sam = 0.20 if cls_sam.startswith("선취형") else 0.28
        _def_front_shi = 0.40 if cls_shi.startswith("선취형") else 0.00
        _def_trail_shi = 0.30 if cls_shi.startswith("선취형") else 0.50
        _def_front_daol = 0.40 if cls_daol.startswith("선취형") else 0.00
        _def_trail_daol = 0.325 if cls_daol.startswith("선취형") else 0.500

        with st.expander("⚙️ [관리자] 펀드별 선취·후취 수수료율 및 연 판매보수(유지보수)율 미세 조정", expanded=False):
            fa1, fa2, fa3, fa4, fa5 = st.columns(5)
            f_fr_fid = fa1.number_input("피델리티 선취(%)", 0.0, 5.0, 0.50, 0.05, format="%.2f", key="adm_fr_fid")
            f_tr_fid = fa1.number_input("피델리티 연판매보수(%)", 0.0, 3.0, 0.35, 0.05, format="%.3f", key="adm_tr_fid")

            f_fr_sam = fa2.number_input("삼성 선취(%)", 0.0, 5.0, _def_front_sam, 0.05, format="%.2f", key=f"adm_fr_sam_{cls_sam[:3]}")
            f_tr_sam = fa2.number_input("삼성 연판매보수(%)", 0.0, 3.0, _def_trail_sam, 0.05, format="%.3f", key=f"adm_tr_sam_{cls_sam[:3]}")

            f_fr_shi = fa3.number_input("신한 선취(%)", 0.0, 5.0, _def_front_shi, 0.05, format="%.2f", key=f"adm_fr_shi_{cls_shi[:3]}")
            f_tr_shi = fa3.number_input("신한 연판매보수(%)", 0.0, 3.0, _def_trail_shi, 0.05, format="%.3f", key=f"adm_tr_shi_{cls_shi[:3]}")

            f_fr_daol = fa4.number_input("다올 선취(%)", 0.0, 5.0, _def_front_daol, 0.05, format="%.2f", key=f"adm_fr_daol_{cls_daol[:3]}")
            f_tr_daol = fa4.number_input("다올 연판매보수(%)", 0.0, 3.0, _def_trail_daol, 0.05, format="%.3f", key=f"adm_tr_daol_{cls_daol[:3]}")

            f_fr_ab = fa5.number_input("에이비 선취(%)", 0.0, 5.0, 0.50, 0.05, format="%.2f", key="adm_fr_ab")
            f_tr_ab = fa5.number_input("에이비 연판매보수(%)", 0.0, 3.0, 0.35, 0.05, format="%.3f", key="adm_tr_ab")

        fa_items = [
            {"명": "피델리티 글로벌 배당 인컴 (A-e)", "금액": amt_fid_m, "선취": f_fr_fid, "유지": f_tr_fid},
            {"명": f"삼성 매월 두 번 배당 ({'Ae' if cls_sam.startswith('선취형') else 'Ce'})", "금액": amt_sam_m, "선취": f_fr_sam, "유지": f_tr_sam},
            {"명": f"신한 MAN 하이일드 월배당 ({'A-e' if cls_shi.startswith('선취형') else 'C-e'})", "금액": amt_shi_m, "선취": f_fr_shi, "유지": f_tr_shi},
            {"명": f"다올 미국 폴른엔젤 ({'Ae' if cls_daol.startswith('선취형') else 'Ce'})", "금액": amt_daol_m, "선취": f_fr_daol, "유지": f_tr_daol},
            {"명": "에이비 글로벌 고수익 (Ae)", "금액": amt_ab_m, "선취": f_fr_ab, "유지": f_tr_ab},
        ]

        tot_fa_front = 0.0
        tot_fa_trail_y = 0.0
        fa_rows = []
        fa_rows.append('<table style="width:100%; border-collapse:collapse; font-size:13.5px; font-family:\'Malgun Gothic\',sans-serif;">')
        fa_rows.append('<thead><tr style="background:#7C2D12; color:#FFFFFF; text-align:center;">'
            '<th style="padding:9px; text-align:left;">펀드명 (선택 클래스)</th>'
            '<th style="padding:9px; text-align:right;">투자금액</th>'
            '<th style="padding:9px;">선취·후취율</th>'
            '<th style="padding:9px; text-align:right; background:#9A3412;">내 선취 수수료 (60%)</th>'
            '<th style="padding:9px;">연 판매보수율</th>'
            '<th style="padding:9px; text-align:right; background:#9A3412;">내 연 유지보수 (60%)</th>'
            '<th style="padding:9px; text-align:right;">월 환산 유지보수</th>'
            '<th style="padding:9px; text-align:right; background:#14532D;">1년차 총 예상</th>'
            '<th style="padding:9px; text-align:right;">3년 누적 예상</th>'
            '</tr></thead><tbody>')

        for item in fa_items:
            won = item["금액"] * 10000.0
            my_front = won * (item["선취"] / 100.0) * 0.60
            my_trail_y = won * (item["유지"] / 100.0) * 0.60
            my_trail_m = my_trail_y / 12.0
            tot_1y = my_front + my_trail_y
            tot_3y = my_front + (my_trail_y * 3.0)
            tot_fa_front += my_front
            tot_fa_trail_y += my_trail_y
            r_bg = "#F8FAFC" if item["금액"] == 0 else "#FFFFFF"
            r_col = "#94A3B8" if item["금액"] == 0 else "#0F1E36"
            fa_rows.append(
                f'<tr style="background:{r_bg}; color:{r_col}; border-bottom:1px solid #E2E8F0;">'
                f'<td style="padding:9px; font-weight:bold;">{item["명"]}</td>'
                f'<td style="padding:9px; text-align:right;">{item["금액"]:,}만원</td>'
                f'<td style="padding:9px; text-align:center;">{item["선취"]:.2f}%</td>'
                f'<td style="padding:9px; text-align:right; font-weight:bold; color:#C2410C; background:#FFF7ED;">{my_front:,.0f}원</td>'
                f'<td style="padding:9px; text-align:center;">{item["유지"]:.3f}%</td>'
                f'<td style="padding:9px; text-align:right; font-weight:bold; color:#C2410C; background:#FFF7ED;">{my_trail_y:,.0f}원</td>'
                f'<td style="padding:9px; text-align:right;">월 {my_trail_m:,.0f}원</td>'
                f'<td style="padding:9px; text-align:right; font-weight:bold; color:#15803D; background:#F0FDF4;">{tot_1y:,.0f}원</td>'
                f'<td style="padding:9px; text-align:right; font-weight:bold;">{tot_3y:,.0f}원</td>'
                f'</tr>'
            )

        fa_rows.append(
            f'<tr style="background:#FFEDD5; border-top:2px solid #9A3412; font-weight:bold; color:#0F1E36;">'
            f'<td style="padding:10px;">합계 (투권인 60% 적용)</td>'
            f'<td style="padding:10px; text-align:right;">{d_tot_man:,}만원</td>'
            f'<td style="padding:10px; text-align:center;">-</td>'
            f'<td style="padding:10px; text-align:right; color:#9A3412;">{tot_fa_front:,.0f}원</td>'
            f'<td style="padding:10px; text-align:center;">-</td>'
            f'<td style="padding:10px; text-align:right; color:#9A3412;">연 {tot_fa_trail_y:,.0f}원</td>'
            f'<td style="padding:10px; text-align:right;">월 {tot_fa_trail_y/12:,.0f}원</td>'
            f'<td style="padding:10px; text-align:right; color:#15803D; background:#DCFCE7;">{tot_fa_front + tot_fa_trail_y:,.0f}원</td>'
            f'<td style="padding:10px; text-align:right;">{tot_fa_front + tot_fa_trail_y*3:,.0f}원</td>'
            f'</tr></tbody></table><br>'
        )

        am1, am2, am3, am4 = st.columns(4)
        am1.metric("입력 투자 유치금 합계", f"{d_tot_man:,}만원")
        am2.metric("가입 시 내 선취 수수료 (60%)", f"{tot_fa_front:,.0f}원", "가입 시 1회")
        am3.metric("매년 내 유지보수 (60%)", f"{tot_fa_trail_y:,.0f}원", f"월 약 {tot_fa_trail_y/12:,.0f}원")
        am4.metric("1년차 총 예상 수수료", f"{tot_fa_front + tot_fa_trail_y:,.0f}원", f"3년 누적 {tot_fa_front + tot_fa_trail_y*3:,.0f}원")
        st.markdown("".join(fa_rows), unsafe_allow_html=True)
        st.caption("※ 투권인 수수료 공식: 선취(또는 후취) 수수료 × 60% + 연 판매보수(유지보수) × 60%. 각 펀드의 연 판매보수는 총보수 중 판매사 몫 기준 참고치이며, 위 조정 메뉴에서 실제 전산 보수율로 바로 수정할 수 있습니다.")

    st.markdown("---")

    # 3. 투자 금액별 성향별 예상 월배당금 한눈에 비교표 (초고배당 / 고배당 / 안정배당 / 저배당)
    st.markdown(f"#### 📋 투자 금액별 성향별 예상 월배당금 비교표 ({tax_label} 기준)")
    def _calc_preset_rate(pk):
        p = SUITABILITY_PRESETS[pk]
        return (p["fid"] * r_fid + p["sam"] * r_samsung + p["shi"] * r_shinhan + p["daol"] * r_daol + p["ab"] * r_ab) / 100.0

    rate_ultra = _calc_preset_rate(preset_keys[0])
    rate_high = _calc_preset_rate(preset_keys[1])
    rate_bal = _calc_preset_rate(preset_keys[2])
    rate_low = _calc_preset_rate(preset_keys[3])

    tiers_man = [1000, 2000, 3000, 5000, 10000, 20000, 30000, 50000]
    t_rows = []
    t_rows.append('<table style="width:100%; border-collapse:collapse; font-size:14px; font-family:\'Malgun Gothic\',sans-serif;">')
    t_rows.append('<thead><tr style="background:#0F1E36; color:#FFFFFF; text-align:center;">'
        '<th style="padding:10px;">투자 금액</th>'
        f'<th style="padding:10px; text-align:right;">🔥 초고배당<br><span style="font-size:11px; font-weight:normal;">(연 {rate_ultra:.2f}%)</span></th>'
        f'<th style="padding:10px; text-align:right;">⚡ 고배당<br><span style="font-size:11px; font-weight:normal;">(연 {rate_high:.2f}%)</span></th>'
        f'<th style="padding:10px; text-align:right;">⚖️ 안정배당<br><span style="font-size:11px; font-weight:normal;">(연 {rate_bal:.2f}%)</span></th>'
        f'<th style="padding:10px; text-align:right;">🛡️ 저배당<br><span style="font-size:11px; font-weight:normal;">(연 {rate_low:.2f}%)</span></th>'
        f'<th style="padding:10px; text-align:right; background:#1E3A8A;">현재 조합 (월 / 연)<br><span style="font-size:11px; font-weight:normal;">(연 {blend_rate:.2f}%)</span></th>'
        '</tr></thead><tbody>')

    for tm in tiers_man:
        tw = tm * 10000
        m_ul = tw * (rate_ultra / 100.0) / 12.0 * tax_mult
        m_hi = tw * (rate_high / 100.0) / 12.0 * tax_mult
        m_ba = tw * (rate_bal / 100.0) / 12.0 * tax_mult
        m_lo = tw * (rate_low / 100.0) / 12.0 * tax_mult
        m_cur = tw * (blend_rate / 100.0) / 12.0 * tax_mult
        y_cur = m_cur * 12.0
        amt_label = f"{tm//10000}억원" if tm >= 10000 and tm % 10000 == 0 else f"{tm:,}만원"
        is_sel = (tm == lump_man)
        row_bg = "#EFF6FF" if is_sel else "#FFFFFF"
        t_rows.append(
            f'<tr style="background:{row_bg}; border-bottom:1px solid #E2E8F0;">'
            f'<td style="padding:9px; text-align:center; font-weight:bold; color:#0F1E36;">{amt_label}</td>'
            f'<td style="padding:9px; text-align:right;">월 {m_ul:,.0f}원</td>'
            f'<td style="padding:9px; text-align:right;">월 {m_hi:,.0f}원</td>'
            f'<td style="padding:9px; text-align:right;">월 {m_ba:,.0f}원</td>'
            f'<td style="padding:9px; text-align:right;">월 {m_lo:,.0f}원</td>'
            f'<td style="padding:9px; text-align:right; font-weight:bold; color:#15803D; background:#F0FDF4;">월 {m_cur:,.0f}원 <span style="color:#475569; font-weight:normal;">(연 {y_cur:,.0f}원)</span></td>'
            f'</tr>'
        )
    t_rows.append('</tbody></table><br>')
    st.markdown("".join(t_rows), unsafe_allow_html=True)

    # 4. 장기 모으기(목돈 + 매월 적립) 시뮬레이션
    st.markdown(f"#### 📈 장기 모으기 시뮬레이션 (목돈 {lump_man:,.0f}만원 + 매월 {monthly_man:,.0f}만원 적립 · {tax_label} 기준)")
    monthly_won = monthly_man * 10000
    m_rate_eff = (blend_rate / 100.0) / 12.0 * tax_mult

    sim_years = [1, 3, 5, 10]
    sim_records = []
    chart_records = []
    bal_cash = float(lump_won)
    bal_reinv = float(lump_won)
    cum_div_cash = 0.0

    for yr in range(1, 11):
        for _ in range(12):
            div_c = bal_cash * m_rate_eff
            cum_div_cash += div_c
            bal_cash += monthly_won

            div_r = bal_reinv * m_rate_eff
            bal_reinv += monthly_won + div_r

        m_div_cash = bal_cash * m_rate_eff
        m_div_reinv = bal_reinv * m_rate_eff
        chart_records.append({
            "경과년수": f"{yr}년차",
            "분배금 매월 수령 시 월배당(원)": round(m_div_cash),
            "분배금 재투자 시 월배당(원)": round(m_div_reinv)
        })
        if yr in sim_years:
            sim_records.append({
                "기간": f"{yr}년 후",
                "총 납입원금": f"{bal_cash/10000:,.0f}만원",
                "누적 수령 분배금": f"{cum_div_cash:,.0f}원",
                "예상 월배당 (매월 수령 기준)": f"월 {m_div_cash:,.0f}원",
                "예상 평가자산 (분배금 재투자 시)": f"{bal_reinv/10000:,.0f}만원",
                "예상 월배당 (분배금 재투자 시)": f"월 {m_div_reinv:,.0f}원"
            })

    st.dataframe(pd.DataFrame(sim_records), use_container_width=True, hide_index=True)

    ch_df = pd.DataFrame(chart_records)
    fig_sim = go.Figure()
    fig_sim.add_trace(go.Bar(
        x=ch_df["경과년수"], y=ch_df["분배금 매월 수령 시 월배당(원)"],
        name="분배금 매월 수령 시 예상 월배당", marker_color="#1D4ED8"
    ))
    fig_sim.add_trace(go.Bar(
        x=ch_df["경과년수"], y=ch_df["분배금 재투자 시 월배당(원)"],
        name="분배금 재투자(복리) 시 예상 월배당", marker_color="#0D9488"
    ))
    fig_sim.update_layout(
        barmode="group", height=360,
        yaxis_title="예상 월배당금 (원)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(t=35, b=20, l=20, r=20)
    )
    st.plotly_chart(fig_sim, use_container_width=True)

    st.markdown("---")

    # 5. 고객 안내용 월배당 5종 핵심 특징 카드
    st.markdown("#### 💡 유안타 온라인 월배당 5종 핵심 포인트")
    fc1, fc2, fc3 = st.columns(3)
    with fc1:
        st.markdown(
            '<div style="background:#EFF6FF; border-left:4px solid #1D4ED8; border-radius:10px; padding:16px; height:100%; font-family:\'Malgun Gothic\',sans-serif;">'
            '<div style="font-size:15px; font-weight:bold; color:#1E3A8A; margin-bottom:6px;">① 피델리티 글로벌 배당 인컴</div>'
            '<div style="font-size:13px; color:#334155; line-height:1.6;">전 세계 우량 배당주에 분산 투자하여 <b>원금 성장과 꾸준한 배당</b>을 함께 노리는 핵심 기둥 역할입니다.</div>'
            '</div>', unsafe_allow_html=True
        )
    with fc2:
        st.markdown(
            '<div style="background:#F0FDFA; border-left:4px solid #0D9488; border-radius:10px; padding:16px; height:100%; font-family:\'Malgun Gothic\',sans-serif;">'
            '<div style="font-size:15px; font-weight:bold; color:#115E59; margin-bottom:6px;">② 다올 미국 폴른엔젤 하이일드</div>'
            '<div style="font-size:13px; color:#334155; line-height:1.6;">신용등급이 잠시 내려갔다가 회복을 노리는 <b>미국 우량 회사채</b>에 투자해 이자와 안정감을 더해줍니다.</div>'
            '</div>', unsafe_allow_html=True
        )
    with fc3:
        st.markdown(
            '<div style="background:#FFFBEB; border-left:4px solid #D97706; border-radius:10px; padding:16px; height:100%; font-family:\'Malgun Gothic\',sans-serif;">'
            '<div style="font-size:15px; font-weight:bold; color:#92400E; margin-bottom:6px;">③ 에이비 글로벌 고수익 채권</div>'
            '<div style="font-size:13px; color:#334155; line-height:1.6;">전 세계 고수익 채권 이자를 바탕으로 <b>매달 들어오는 분배금 체감</b>을 높여주는 월배당 보너스 역할입니다.</div>'
            '</div>', unsafe_allow_html=True
        )
    st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
    fc4, fc5 = st.columns(2)
    with fc4:
        st.markdown(
            '<div style="background:#F5F3FF; border-left:4px solid #7C3AED; border-radius:10px; padding:16px; height:100%; font-family:\'Malgun Gothic\',sans-serif;">'
            '<div style="font-size:15px; font-weight:bold; color:#5B21B6; margin-bottom:6px;">④ 삼성 매월 두 번 배당 (채권혼합)</div>'
            '<div style="font-size:13px; color:#334155; line-height:1.6;">상장지수펀드(ETF)에 분산 투자하며 <b>한 달에 두 번(월 2회) 배당</b>을 지급해 현금흐름 체감이 뛰어난 상품입니다.</div>'
            '</div>', unsafe_allow_html=True
        )
    with fc5:
        st.markdown(
            '<div style="background:#FDF2F8; border-left:4px solid #DB2777; border-radius:10px; padding:16px; height:100%; font-family:\'Malgun Gothic\',sans-serif;">'
            '<div style="font-size:15px; font-weight:bold; color:#9D174D; margin-bottom:6px;">⑤ 신한 MAN 글로벌 하이일드 월배당</div>'
            '<div style="font-size:13px; color:#334155; line-height:1.6;">글로벌 하이일드 채권에 환헤지(H) 전략으로 투자하며 <b>매월 정기 분배금</b>을 지급하는 채권형 월배당 상품입니다.</div>'
            '</div>', unsafe_allow_html=True
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.caption("※ 본 시뮬레이션은 입력된 예상 분배율 기준의 참고용 계산이며, 실제 월 분배금은 시장 상황과 운용 성과에 따라 매월 달라질 수 있습니다. 또한 고수익 채권형 월지급식 펀드는 분배금 지급 과정에서 기준가(원금 평가액)가 변동될 수 있으므로 주식형 배당 펀드와 적절히 분산 투자하는 것을 권장합니다.")

# ==========================================
# 6️⃣ 여섯 번째 탭: 유안타증권 온라인 펀드 라인업
# ==========================================
with tabs[5]:
    st.header("📚 유안타증권 온라인 펀드 라인업")
    st.caption("유안타증권에서 온라인·모바일로 바로 가입할 수 있는 전체 펀드 목록입니다.")

    df_fl = load_fund_lineup()
    if df_fl.empty:
        st.info("펀드 라인업 파일(fund_lineup.csv)을 불러올 수 없습니다.")
    else:
        # 🌟 2027년 박프로 추천 펀드 조합 (상담용)
        st.markdown("#### 🌟 2027년 추천 펀드 조합 (S&P500 · 나스닥100 초과수익 설계)")
        REC_2027_PORTFOLIOS = {
            "🔥 추천 조합 ① 미국·AI 초격차 성장형 (초과수익 집중)": {
                "desc": "미국 대표 500개 기업(S&P500)을 중심에 두고, 앞으로 10년을 이끌 글로벌 반도체·AI 상위 10개 기업·우주항공에 분산 투자해 지수 대비 초과수익을 노리는 조합입니다.",
                "items": [
                    {"검색명": "삼성미국S&P500인덱스증권자투자신탁UH[주식]Ae클래스", "표시명": "삼성 미국 S&P500 인덱스 (UH)", "약칭": "미국 S&P500", "비중": 40, "역할": "미국 대표 500대 기업 기본 기둥", "색상": "#1D4ED8"},
                    {"검색명": "삼성글로벌반도체증권자투자신탁UH[주식]Ae클래스", "표시명": "삼성 글로벌 반도체 (UH)", "약칭": "글로벌 반도체", "비중": 30, "역할": "AI 시대 핵심 반도체 수익 엔진", "색상": "#7C3AED"},
                    {"검색명": "한국투자글로벌AI&반도체TOP10증권자투자신탁H(주식)종류A-e", "표시명": "한국투자 글로벌 AI&반도체 TOP10 (H)", "약칭": "AI&반도체 TOP10", "비중": 20, "역할": "글로벌 AI·반도체 최상위 10개 집중", "색상": "#0D9488"},
                    {"검색명": "NH-Amundi글로벌우주항공증권자투자신탁(UH)[주식]ClassAe", "표시명": "NH-Amundi 글로벌 우주항공 (UH)", "약칭": "글로벌 우주항공", "비중": 10, "역할": "방산·우주항공 차세대 성장 테마", "색상": "#D97706"},
                ]
            },
            "⚡ 추천 조합 ② 심플 미국 핵심 3종 (이해하기 쉬운 분산)": {
                "desc": "미국 대표 지수(S&P500)와 미국 반도체 지수, 글로벌 빅테크 1등주 3가지만 깔끔하게 묶어 누구나 쉽게 이해하고 장기 적립하기 좋은 조합입니다.",
                "items": [
                    {"검색명": "삼성미국S&P500인덱스증권자투자신탁UH[주식]Ae클래스", "표시명": "삼성 미국 S&P500 인덱스 (UH)", "약칭": "미국 S&P500", "비중": 40, "역할": "미국 대표 지수 중심축", "색상": "#1D4ED8"},
                    {"검색명": "유리필라델피아반도체인덱스증권자투자신탁UH[주식]ClassA-e", "표시명": "유리 필라델피아 반도체 인덱스 (UH)", "약칭": "필라델피아 반도체", "비중": 30, "역할": "미국 반도체 대표 지수 추종", "색상": "#7C3AED"},
                    {"검색명": "다올글로벌빅테크1등주증권투자신탁[주식]종류Ae", "표시명": "다올 글로벌 빅테크 1등주", "약칭": "글로벌 빅테크", "비중": 30, "역할": "나스닥100 대체 · 글로벌 기술 1등주", "색상": "#0D9488"},
                ]
            }
        }

        rc_top1, rc_top2 = st.columns([2.2, 1.0])
        rec_choice = rc_top1.radio("추천 조합 선택", list(REC_2027_PORTFOLIOS.keys()), horizontal=True, key="fl_rec_2027_choice")
        rec_inv_man = rc_top2.number_input("💰 상담용 투자금액 (만원)", min_value=100, max_value=500000, value=3000, step=500, key="fl_rec_2027_amt")
        rec_info = REC_2027_PORTFOLIOS[rec_choice]
        st.caption(f"💡 {rec_info['desc']}")

        rec_col_tbl, rec_col_pie = st.columns([1.85, 1.0])
        with rec_col_tbl:
            r_rows = []
            r_rows.append('<table style="width:100%; border-collapse:collapse; font-size:13.5px; font-family:\'Malgun Gothic\',sans-serif;">')
            r_rows.append('<thead><tr style="background:#0F1E36; color:#FFFFFF; text-align:center;">'
                '<th style="padding:10px; text-align:left;">추천 펀드명 (역할)</th>'
                '<th style="padding:10px;">비중</th>'
                '<th style="padding:10px; text-align:right;">배분 금액</th>'
                '<th style="padding:10px; text-align:right;">설정액</th>'
                '<th style="padding:10px; text-align:right;">총보수</th>'
                '<th style="padding:10px; text-align:right;">최근 1년</th>'
                '<th style="padding:10px; text-align:right; background:#1E3A8A;">최근 3년</th>'
                '</tr></thead><tbody>')

            w_1y_sum = 0.0
            w_3y_sum = 0.0
            w_fee_sum = 0.0
            for ri in rec_info["items"]:
                matched = df_fl[df_fl["펀드명"] == ri["검색명"]]
                if not matched.empty:
                    mrow = matched.iloc[0]
                    aum_val = mrow.get("설정액(억원)", 0)
                    fee_val = float(mrow.get("총보수(%)", 0) or 0)
                    y1_val = float(mrow.get("1년(%)", 0) or 0)
                    y3_val = float(mrow.get("3년(%)", 0) or 0)
                    aum_txt = f"{aum_val:,.0f}억" if pd.notna(aum_val) and aum_val > 0 else "-"
                else:
                    fee_val, y1_val, y3_val = 0.0, 0.0, 0.0
                    aum_txt = "-"

                w_ratio = ri["비중"] / 100.0
                w_1y_sum += y1_val * w_ratio
                w_3y_sum += y3_val * w_ratio
                w_fee_sum += fee_val * w_ratio
                alloc_m = rec_inv_man * w_ratio
                y1_col = "#DC2626" if y1_val > 0 else ("#2563EB" if y1_val < 0 else "#334155")
                y3_col = "#DC2626" if y3_val > 0 else ("#2563EB" if y3_val < 0 else "#334155")

                r_rows.append(
                    f'<tr style="background:#FFFFFF; border-bottom:1px solid #E2E8F0;">'
                    f'<td style="padding:9px;"><b style="color:#0F1E36;">{ri["표시명"]}</b><br><span style="font-size:11.5px; color:#64748B;">{ri["역할"]}</span></td>'
                    f'<td style="padding:9px; text-align:center; font-weight:bold; color:{ri["색상"]};">{ri["비중"]}%</td>'
                    f'<td style="padding:9px; text-align:right; font-weight:bold;">{alloc_m:,.0f}만원</td>'
                    f'<td style="padding:9px; text-align:right;">{aum_txt}</td>'
                    f'<td style="padding:9px; text-align:right;">{fee_val:.3f}%</td>'
                    f'<td style="padding:9px; text-align:right; font-weight:bold; color:{y1_col};">{y1_val:+.2f}%</td>'
                    f'<td style="padding:9px; text-align:right; font-weight:bold; color:{y3_col}; background:#EFF6FF;">{y3_val:+.2f}%</td>'
                    f'</tr>'
                )

            r_rows.append(
                f'<tr style="background:#F1F5F9; border-top:2px solid #0F1E36; font-weight:bold;">'
                f'<td style="padding:10px;">조합 가중 평균 (비중 합계 100%)</td>'
                f'<td style="padding:10px; text-align:center;">100%</td>'
                f'<td style="padding:10px; text-align:right;">{rec_inv_man:,}만원</td>'
                f'<td style="padding:10px; text-align:center;">-</td>'
                f'<td style="padding:10px; text-align:right;">{w_fee_sum:.3f}%</td>'
                f'<td style="padding:10px; text-align:right; color:#DC2626;">{w_1y_sum:+.2f}%</td>'
                f'<td style="padding:10px; text-align:right; color:#DC2626; background:#DBEAFE;">{w_3y_sum:+.2f}%</td>'
                f'</tr></tbody></table>'
            )
            st.markdown("".join(r_rows), unsafe_allow_html=True)

        with rec_col_pie:
            rec_pie_df = pd.DataFrame([{"펀드": ri["약칭"], "비중": ri["비중"]} for ri in rec_info["items"]])
            rec_color_map = {ri["약칭"]: ri["색상"] for ri in rec_info["items"]}
            fig_rec_pie = px.pie(rec_pie_df, names="펀드", values="비중", hole=0.46, color="펀드", color_discrete_map=rec_color_map)
            fig_rec_pie.update_traces(textinfo="label+percent", textfont_size=12.5)
            fig_rec_pie.update_layout(height=270, margin=dict(t=10, b=10, l=10, r=10), showlegend=False)
            st.plotly_chart(fig_rec_pie, use_container_width=True)

        st.caption("※ 과거 수익률은 미래 수익을 보장하지 않습니다. 반도체·AI 테마 비중이 포함되어 변동성이 있을 수 있으므로 적립식·분할 매수를 권장합니다.")
        st.markdown("---")

        # 필터 영역
        st.markdown("#### 🔍 전체 온라인 펀드 검색")
        fl_c1, fl_c2, fl_c3, fl_c4 = st.columns([2.0, 1.0, 1.0, 1.1])
        fl_query = fl_c1.text_input("🔍 펀드명 · 운용사 검색", placeholder="예: 배당, 미국, 인도, 반도체, 채권, 월배당, 피델리티", key="fl_query")
        cat_opts = ["전체"] + [c for c in ["국내주식", "해외주식", "국내채권", "해외채권", "혼합형", "기타"] if c in df_fl["대분류"].unique()]
        fl_cat = fl_c2.selectbox("📂 투자유형", cat_opts, key="fl_cat")
        fl_acct = fl_c3.selectbox("🏦 계좌구분", ["전체", "일반펀드", "연금펀드"], key="fl_acct")
        risk_order = ["매우높은위험", "높은위험", "다소높은위험", "보통위험", "낮은위험", "매우낮은위험"]
        risk_opts = ["전체"] + [r for r in risk_order if r in df_fl["위험등급"].unique()]
        fl_risk = fl_c4.selectbox("⚠️ 위험등급", risk_opts, key="fl_risk")

        fl_c5, fl_c6, fl_c7, fl_c8 = st.columns([1.2, 1.05, 1.15, 1.15])
        fl_sort = fl_c5.selectbox(
            "📊 정렬 기준",
            ["1년 수익률 높은순", "3년 수익률 높은순", "6개월 수익률 높은순", "3개월 수익률 높은순", "1개월 수익률 높은순", "설정액 큰순", "총보수 낮은순"],
            key="fl_sort"
        )
        only_monthly = fl_c6.checkbox("💵 월배당·월지급만 보기", value=False, key="fl_only_monthly")
        only_div_income = fl_c7.checkbox("💰 배당·인컴·커버드콜만 보기", value=False, key="fl_only_div_income")
        only_no_front = fl_c8.checkbox("📉 선취수수료 없음 (0%)", value=False, key="fl_only_no_front")

        # 필터링 적용
        filt_fl = df_fl.copy()
        if fl_query.strip():
            q_toks = [t.strip() for t in fl_query.strip().split() if t.strip()]
            for tok in q_toks:
                filt_fl = filt_fl[
                    filt_fl["펀드명"].str.contains(tok, case=False, na=False, regex=False) |
                    filt_fl["운용사"].str.contains(tok, case=False, na=False, regex=False) |
                    filt_fl["투자유형"].str.contains(tok, case=False, na=False, regex=False)
                ]
        if fl_cat != "전체":
            filt_fl = filt_fl[filt_fl["대분류"] == fl_cat]
        if fl_acct != "전체":
            filt_fl = filt_fl[filt_fl["계좌구분"] == fl_acct]
        if fl_risk != "전체":
            filt_fl = filt_fl[filt_fl["위험등급"] == fl_risk]
        if only_monthly:
            filt_fl = filt_fl[
                (filt_fl["월지급여부"].isin(["월배당", "월지급"])) |
                (filt_fl["펀드명"].str.contains("월지급|월배당|월분배|매월", case=False, na=False))
            ]
        if only_div_income:
            filt_fl = filt_fl[filt_fl["펀드명"].str.contains("배당|인컴|커버드콜|월지급|월분배|매월", case=False, na=False)]
        if only_no_front:
            filt_fl = filt_fl[filt_fl["선취수수료(%)"].fillna(0) == 0]

        sort_map = {
            "1년 수익률 높은순": ("1년(%)", False),
            "3년 수익률 높은순": ("3년(%)", False),
            "6개월 수익률 높은순": ("6개월(%)", False),
            "3개월 수익률 높은순": ("3개월(%)", False),
            "1개월 수익률 높은순": ("1개월(%)", False),
            "설정액 큰순": ("설정액(억원)", False),
            "총보수 낮은순": ("총보수(%)", True),
        }
        s_col, s_asc = sort_map[fl_sort]
        filt_fl = filt_fl.sort_values(by=s_col, ascending=s_asc, na_position="last")

        # 요약 카드
        fm1, fm2, fm3, fm4 = st.columns(4)
        fm1.metric("전체 온라인 펀드", f"{len(df_fl):,}개")
        fm2.metric("일반 펀드계좌용", f"{int((df_fl['계좌구분'] == '일반펀드').sum()):,}개")
        fm3.metric("연금·퇴직연금용", f"{int((df_fl['계좌구분'] == '연금펀드').sum()):,}개")
        fm4.metric("현재 검색 결과", f"{len(filt_fl):,}개")
        st.markdown("---")

        if filt_fl.empty:
            st.warning("조건에 맞는 펀드가 없습니다. 검색어나 필터를 조정해 보세요.")
        else:
            disp_cols = ["펀드명", "운용사", "대분류", "계좌구분", "위험등급", "클래스구분", "설정액(억원)", "총보수(%)", "선취수수료(%)", "1개월(%)", "3개월(%)", "6개월(%)", "1년(%)", "3년(%)", "설정일"]
            disp_cols = [c for c in disp_cols if c in filt_fl.columns]
            st.dataframe(
                filt_fl[disp_cols],
                use_container_width=True,
                hide_index=True,
                height=620,
                column_config={
                    "펀드명": st.column_config.TextColumn("펀드명", width="large"),
                    "설정액(억원)": st.column_config.NumberColumn("설정액(억)", format="%,.0f"),
                    "총보수(%)": st.column_config.NumberColumn("총보수(%)", format="%.3f%%"),
                    "선취수수료(%)": st.column_config.NumberColumn("선취(%)", format="%.2f%%"),
                    "1개월(%)": st.column_config.NumberColumn("1개월", format="%+.2f%%"),
                    "3개월(%)": st.column_config.NumberColumn("3개월", format="%+.2f%%"),
                    "6개월(%)": st.column_config.NumberColumn("6개월", format="%+.2f%%"),
                    "1년(%)": st.column_config.NumberColumn("1년", format="%+.2f%%"),
                    "3년(%)": st.column_config.NumberColumn("3년", format="%+.2f%%"),
                }
            )
            st.caption("※ 표 상단의 항목 이름을 누르시면 원하시는 기준으로 즉시 다시 정렬할 수 있습니다. (유안타증권 온라인·모바일 가입 가능 펀드 기준)")

# ==========================================
# 7️⃣ 관리자 전용 탭: 랩어카운트 성과보수 예상금액
# ==========================================
if st.session_state.get("is_admin", False):
    with tabs[6]:
        st.header("🔒 랩어카운트 성과보수 예상금액 (관리자 전용)")
        st.caption("※ 왼쪽 설정 메뉴에서 [관리자 모드 잠그기]를 누르면 이 탭은 화면에서 완전히 사라집니다.")

        if not df_rap.empty:
            latest_all_rap = df_rap.sort_values('날짜').groupby(['고객명', '계좌명'], as_index=False).tail(1).copy()
            latest_rap = latest_all_rap[latest_all_rap.get('비고', '운용중').astype(str).str.strip() != '해지'].copy() if '비고' in latest_all_rap.columns else latest_all_rap.copy()
            if not latest_rap.empty:
                latest_ref_dt = latest_rap['날짜'].max()
                latest_ref_str = latest_ref_dt.strftime('%Y-%m-%d') if isinstance(latest_ref_dt, pd.Timestamp) else str(latest_ref_dt)[:10]
                # 최신 기준일에 운용중인 계좌만 유지 (과거에 이미 종료·해지되어 최신 기준일에 없는 계좌 제외)
                latest_rap = latest_rap[latest_rap['날짜'] == latest_ref_dt].copy()
                st.info(f"📅 **마지막 기재 기준일: {latest_ref_str}** | 아래 표의 수익률과 성과보수는 **총 투자금(전년도 정산 후 랩어카운트 총 금액)** 대비 최신 평가금액 기준으로 계산됩니다.")

                # 고객별 랩 성과보수 유형 (10%-30% vs 8%-20%)
                FEE_10_30_CLIENTS = {"박윤택", "이영국", "임경희"}

                sim_mode = st.radio(
                    "계산 기준 선택",
                    ["현재 평가자산 기준", "가상 목표 수익률 시뮬레이션"],
                    horizontal=True,
                    key="admin_fee_sim_mode"
                )

                sim_target_pct = None
                if sim_mode == "가상 목표 수익률 시뮬레이션":
                    sim_target_pct = st.slider(
                        "가상 총 투자금 대비 수익률 (%) 설정 (예: +25% 도달 시 예상 성과보수 및 내 수수료)",
                        min_value=8, max_value=100, value=25, step=1
                    )

                fee_rows = []
                for _, row in latest_rap.iterrows():
                    cname = str(row.get('고객명', '')).strip()
                    acc = str(row.get('계좌명', '')).strip()
                    start_dt = str(row.get('투자시작일', '')).strip()
                    row_dt = row.get('날짜', latest_ref_dt)
                    prin = float(row.get('투자원금', 0) or 0)
                    tot_inv = float(row.get('총투자금', 0) or 0)
                    if tot_inv <= 0:
                        tot_inv = prin
                    eval_amt = float(row.get('평가자산', 0) or 0)
                    if tot_inv <= 0:
                        continue

                    if cname in FEE_10_30_CLIENTS:
                        fee_type = "10%-30%"
                        hurdle_rate = 0.10
                        perf_rate = 0.30
                    else:
                        fee_type = "8%-20%"
                        hurdle_rate = 0.08
                        perf_rate = 0.20

                    if sim_target_pct is not None:
                        calc_eval = tot_inv * (1.0 + sim_target_pct / 100.0)
                    else:
                        calc_eval = eval_amt

                    # 계약일 기준 연차(1년차/2년차/3년차), 정산예정 월/일, 그리고 미국랩 2026-04-01 이후 50% 여부 판정
                    settle_md = "-"
                    settle_month = 99
                    year_stage = "-"
                    year_num = 1
                    is_us_wrap = ("미국" in acc) or ("글로벌" in acc) or ("홈런" in acc)
                    my_rate_after_team = 0.60
                    try:
                        s_ts = pd.to_datetime(start_dt, errors='coerce')
                        r_ts = pd.to_datetime(row_dt, errors='coerce')
                        if pd.notna(s_ts):
                            settle_md = f"{s_ts.month:02d}월 {s_ts.day:02d}일"
                            settle_month = s_ts.month
                            if is_us_wrap and s_ts >= pd.Timestamp("2026-04-01"):
                                my_rate_after_team = 0.50
                            if pd.notna(r_ts):
                                full_years = (r_ts.year - s_ts.year) - (1 if (r_ts.month, r_ts.day) < (s_ts.month, s_ts.day) else 0)
                                year_num = max(1, full_years + 1)
                                year_stage = f"{year_num}년차"
                    except:
                        pass

                    profit = calc_eval - tot_inv
                    ret_pct = (profit / tot_inv) * 100.0
                    hurdle_amt = tot_inv * hurdle_rate
                    excess_profit = max(0.0, profit - hurdle_amt)
                    total_perf_fee = excess_profit * perf_rate
                    # 랩운용팀 30% 제외 후 나머지(70%)에서 60% (미국랩 2026년 4월 이후 가입자는 50%)
                    after_team_fee = total_perf_fee * 0.70
                    my_expected_fee = after_team_fee * my_rate_after_team
                    my_rate_label = "50% (미4월+)" if my_rate_after_team == 0.50 else "60%"

                    gap_to_hurdle = max(0.0, (hurdle_rate * 100.0) - ret_pct)

                    fee_rows.append({
                        "고객명": cname,
                        "계좌명": acc,
                        "연차": year_stage,
                        "_year_num": year_num,
                        "보수유형": fee_type,
                        "수수료율표기": my_rate_label,
                        "계약일": start_dt,
                        "정산예정": settle_md,
                        "_settle_month": settle_month,
                        "총투자금": tot_inv,
                        "기준평가액": calc_eval,
                        "수익률(%)": ret_pct,
                        "허들초과수익": excess_profit,
                        "총성과보수": total_perf_fee,
                        "내예상수령액": my_expected_fee,
                        "허들까지남은(%)": gap_to_hurdle
                    })

                fee_df = pd.DataFrame(fee_rows)
                if not fee_df.empty:
                    fee_df = fee_df.sort_values(by=["총성과보수", "_year_num", "_settle_month", "고객명"], ascending=[False, False, True, True])

                    tot_accounts = len(fee_df)
                    tot_inv_sum = fee_df["총투자금"].sum()
                    active_fee_cnt = int((fee_df["총성과보수"] > 0).sum())
                    tot_perf_fee = fee_df["총성과보수"].sum()
                    tot_my_fee = fee_df["내예상수령액"].sum()

                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("운용중 랩 / 총 투자금 합계", f"{tot_accounts}계좌", f"{tot_inv_sum/100000000:,.2f}억원")
                    m2.metric("성과보수 발생 계좌", f"{active_fee_cnt} / {tot_accounts}계좌")
                    m3.metric("고객 예상 총 성과보수", f"{tot_perf_fee:,.0f}원")
                    m4.metric("내 예상 수수료 합계", f"{tot_my_fee:,.0f}원", "운용팀 30% 제외 후 60%/50%")
                    st.markdown("---")

                    mode_label = f"가상 수익률 +{sim_target_pct}% 적용 기준" if sim_target_pct is not None else f"{latest_ref_str} 평가액 vs 총 투자금 기준"
                    st.markdown(f"#### 📋 고객별 랩어카운트 성과보수 예상 상세 ({mode_label})")

                    tbl_rows = []
                    tbl_rows.append('<table style="width:100%; border-collapse:collapse; font-size:14px; font-family:\'Malgun Gothic\',sans-serif;">')
                    tbl_rows.append('<thead><tr style="background:#0F1E36; color:#FFFFFF; text-align:center;">'
                        '<th style="padding:10px;">고객명</th>'
                        '<th style="padding:10px;">계좌명</th>'
                        '<th style="padding:10px;">계약일(연차)</th>'
                        '<th style="padding:10px;">유형(적용율)</th>'
                        '<th style="padding:10px;">정산예정</th>'
                        '<th style="padding:10px; text-align:right;">총 투자금</th>'
                        '<th style="padding:10px; text-align:right;">기준 평가금액</th>'
                        '<th style="padding:10px; text-align:right;">총투자금 대비</th>'
                        '<th style="padding:10px; text-align:right;">기준초과수익</th>'
                        '<th style="padding:10px; text-align:right;">고객 성과보수</th>'
                        '<th style="padding:10px; text-align:right; background:#1E3A8A;">내 예상 수수료</th>'
                        '</tr></thead><tbody>')
                    for _, fr in fee_df.iterrows():
                        has_fee = fr["총성과보수"] > 0
                        row_bg = "#F0FDF4" if has_fee else "#FFFFFF"
                        ret_color = "#DC2626" if fr["수익률(%)"] > 0 else ("#2563EB" if fr["수익률(%)"] < 0 else "#334155")
                        yr_n = fr["_year_num"]
                        if yr_n >= 3:
                            yr_badge = f"<span style='background:#FEF3C7; color:#B45309; padding:2px 6px; border-radius:4px; font-size:12px; font-weight:bold;'>{fr['연차']}</span>"
                        elif yr_n == 2:
                            yr_badge = f"<span style='background:#F3E8FF; color:#7E22CE; padding:2px 6px; border-radius:4px; font-size:12px; font-weight:bold;'>{fr['연차']}</span>"
                        else:
                            yr_badge = f"<span style='background:#E0F2FE; color:#0369A1; padding:2px 6px; border-radius:4px; font-size:12px; font-weight:bold;'>{fr['연차']}</span>"
                        fee_txt = f"<b>{fr['총성과보수']:,.0f}원</b>" if has_fee else f"<span style='color:#94A3B8;'>0원 (허들까지 +{fr['허들까지남은(%)']:.1f}%p)</span>"
                        my_txt = f"<b style='color:#15803D;'>{fr['내예상수령액']:,.0f}원</b>" if has_fee else "<span style='color:#94A3B8;'>0원</span>"
                        my_bg = "#DCFCE7" if has_fee else "#F8FAFC"
                        rate_bg = "#FEF2F2" if "50%" in fr["수수료율표기"] else "#EFF6FF"
                        rate_col = "#B91C1C" if "50%" in fr["수수료율표기"] else "#1D4ED8"
                        tbl_rows.append(
                            f'<tr style="background:{row_bg}; border-bottom:1px solid #E2E8F0;">'
                            f'<td style="padding:9px; text-align:center; font-weight:bold;">{fr["고객명"]}</td>'
                            f'<td style="padding:9px; text-align:center;">{fr["계좌명"]}</td>'
                            f'<td style="padding:9px; text-align:center; white-space:nowrap;">{fr["계약일"]} {yr_badge}</td>'
                            f'<td style="padding:9px; text-align:center; white-space:nowrap;"><span style="background:{rate_bg}; color:{rate_col}; padding:2px 6px; border-radius:4px; font-size:12px; font-weight:bold;">{fr["보수유형"]} · {fr["수수료율표기"]}</span></td>'
                            f'<td style="padding:9px; text-align:center;">{fr["정산예정"]}</td>'
                            f'<td style="padding:9px; text-align:right;">{fr["총투자금"]:,.0f}원</td>'
                            f'<td style="padding:9px; text-align:right;">{fr["기준평가액"]:,.0f}원</td>'
                            f'<td style="padding:9px; text-align:right; color:{ret_color}; font-weight:bold;">{fr["수익률(%)"]:+.2f}%</td>'
                            f'<td style="padding:9px; text-align:right;">{fr["허들초과수익"]:,.0f}원</td>'
                            f'<td style="padding:9px; text-align:right;">{fee_txt}</td>'
                            f'<td style="padding:9px; text-align:right; background:{my_bg};">{my_txt}</td>'
                            f'</tr>'
                        )
                    tot_eval_sum = fee_df["기준평가액"].sum()
                    tot_ret_pct = ((tot_eval_sum - tot_inv_sum) / tot_inv_sum * 100.0) if tot_inv_sum > 0 else 0.0
                    tbl_rows.append(
                        f'<tr style="background:#F1F5F9; border-top:2px solid #0F1E36; font-weight:bold;">'
                        f'<td colspan="5" style="padding:10px; text-align:center;">합계 ({tot_accounts}개 계좌)</td>'
                        f'<td style="padding:10px; text-align:right;">{tot_inv_sum:,.0f}원</td>'
                        f'<td style="padding:10px; text-align:right;">{tot_eval_sum:,.0f}원</td>'
                        f'<td style="padding:10px; text-align:right;">{tot_ret_pct:+.2f}%</td>'
                        f'<td style="padding:10px; text-align:right;">{fee_df["허들초과수익"].sum():,.0f}원</td>'
                        f'<td style="padding:10px; text-align:right; color:#0F1E36;">{tot_perf_fee:,.0f}원</td>'
                        f'<td style="padding:10px; text-align:right; color:#15803D; background:#DCFCE7;">{tot_my_fee:,.0f}원</td>'
                        f'</tr></tbody></table><br>'
                    )
                    st.markdown("".join(tbl_rows), unsafe_allow_html=True)

                    # 월별 정산 일정 요약
                    st.markdown("#### 📅 월별 정산 도래 계좌 현황")
                    monthly_df = fee_df[fee_df["_settle_month"] <= 12].groupby("_settle_month", as_index=False).agg(
                        계좌수=("고객명", "count"),
                        고객목록=("고객명", lambda x: ", ".join(x)),
                        총투자금=("총투자금", "sum"),
                        고객성과보수=("총성과보수", "sum"),
                        내예상수수료=("내예상수령액", "sum")
                    )
                    if not monthly_df.empty:
                        monthly_df["정산월"] = monthly_df["_settle_month"].apply(lambda m: f"{int(m)}월")
                        monthly_disp = monthly_df[["정산월", "계좌수", "고객목록", "총투자금", "고객성과보수", "내예상수수료"]].copy()
                        for col_m in ["총투자금", "고객성과보수", "내예상수수료"]:
                            monthly_disp[col_m] = monthly_disp[col_m].apply(lambda v: f"{v:,.0f}원")
                        st.dataframe(monthly_disp, use_container_width=True, hide_index=True)

                    st.caption("※ 내 예상 수수료 계산 공식: 고객 성과보수 × 70%(랩운용팀 30% 제외) × 60% [단, 미국랩(유동원 홈런랩) 2026년 4월 1일 이후 가입 계좌는 50% 적용 · 국내랩은 가입일 무관 60% 적용].")
            else:
                st.info("운용 중인 랩어카운트 계좌가 없습니다.")
        else:
            st.info("랩어카운트 데이터가 없습니다.")

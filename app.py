import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import yfinance as yf
from functools import reduce

st.set_page_config(layout="wide", page_title="종합 자산관리 대시보드", page_icon="logo.png")

# 👇 스마트폰 바탕화면 앱 아이콘 및 고급 상단 테마 CSS 적용 👇
st.markdown("""
    <link rel="apple-touch-icon" href="logo.png">
    <link rel="icon" type="image/png" sizes="192x192" href="logo.png">
    <style>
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
                <h2>종합 자산관리 대시보드</h2>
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
        <div class="main-hero-kicker">맞춤형 자산관리 리포트</div>
        <div class="main-hero-title">종합 자산관리 대시보드</div>
        <div class="main-hero-sub">고객별 통합 포트폴리오 · 계좌별 수익률 추이 · 주요 증시 현황</div>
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

tab_titles = ["👑 VIP 자산관리 고객", "🩺 보험자산관리 고객", "🏆 랩어카운트 평균수익률", "🏢 본사 대표계좌 운용성과"]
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

            if not c_pen.empty:
                for acc in c_pen['계좌명'].unique():
                    latest = c_pen[c_pen['계좌명'] == acc].iloc[-1]
                    eval_amt = latest.get('평가금액', 0)
                    prin_amt = latest.get('납입원금', 0)
                    ret = ((eval_amt - prin_amt) / prin_amt * 100) if prin_amt else 0
                    total_pen_asset += eval_amt
                    total_pen_prin += prin_amt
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
                st.markdown(f"**🛡️ 올해 연금/IRP 세액공제 납입: <span style='color:#1F77B4;'>{total_tax_all:,.0f}원</span> / 한도 900만 원**", unsafe_allow_html=True)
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
# 5️⃣ 관리자 전용 탭: 랩어카운트 성과보수 예상금액
# ==========================================
if st.session_state.get("is_admin", False):
    with tabs[4]:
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

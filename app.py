import html
import json
import math
import os
import ssl
import urllib.parse
import urllib.request
from functools import reduce

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

try:
    import yfinance as yf
except ImportError:
    yf = None

# ==========================================
# 페이지 기본 설정
# ==========================================
_PAGE_ICON = "logo.png" if os.path.exists("logo.png") else "💼"
st.set_page_config(
    layout="wide",
    page_title="프라이빗 종합 자산관리 현황판",
    page_icon=_PAGE_ICON,
    initial_sidebar_state="expanded",
)

def render_html(markup: str) -> None:
    """마크다운 코드블록 오인식을 방지하기 위해 선행 공백과 빈 줄을 제거해 HTML로 렌더링합니다."""
    cleaned = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


# 스마트폰 바탕화면 앱 아이콘 메타 태그
render_html("""
    <link rel="apple-touch-icon" href="logo.png">
    <link rel="icon" type="image/png" sizes="192x192" href="logo.png">
    """)

# ==========================================
# 프라이빗 뱅킹(PB) 전용 스타일 시트
# ==========================================
CUSTOM_CSS = """
<style>
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.css');

html, body, [class*="css"] {
    font-family: 'Pretendard', 'Malgun Gothic', -apple-system, BlinkMacSystemFont, sans-serif;
    color: #1E293B;
}

.stApp {
    background-color: #F6F8FB;
}

.block-container {
    padding-top: 1.4rem;
    padding-bottom: 3rem;
    max-width: 1440px;
}

/* 상단 브랜드 배너 */
.pb-hero {
    background: linear-gradient(135deg, #0B1F33 0%, #163859 60%, #1E4970 100%);
    color: #FFFFFF;
    padding: 26px 32px;
    border-radius: 16px;
    border-bottom: 3px solid #C5A059;
    box-shadow: 0 10px 28px rgba(11, 31, 51, 0.14);
    margin-bottom: 18px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 16px;
}
.pb-hero-sub {
    font-size: 12px;
    letter-spacing: 2px;
    color: #DFC080;
    font-weight: 600;
    margin-bottom: 6px;
}
.pb-hero-title {
    font-size: 27px;
    font-weight: 800;
    letter-spacing: -0.5px;
    margin: 0;
    color: #FFFFFF;
}
.pb-hero-desc {
    font-size: 13.5px;
    color: #CBD5E1;
    margin-top: 6px;
}
.pb-hero-badge {
    background: rgba(255, 255, 255, 0.10);
    border: 1px solid rgba(223, 192, 128, 0.45);
    padding: 10px 18px;
    border-radius: 12px;
    text-align: right;
    min-width: 185px;
}
.pb-hero-badge-label {
    font-size: 11.5px;
    color: #DFC080;
    font-weight: 600;
}
.pb-hero-badge-val {
    font-size: 16px;
    font-weight: 700;
    color: #FFFFFF;
    margin-top: 2px;
}

/* 증시 티커 바 */
.market-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 12px;
    margin-bottom: 20px;
}
@media (max-width: 900px) {
    .market-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
.market-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 13px 16px;
    box-shadow: 0 2px 8px rgba(15, 37, 55, 0.04);
    display: flex;
    justify-content: space-between;
    align-items: center;
}
.market-region {
    font-size: 11px;
    color: #64748B;
    font-weight: 600;
}
.market-name {
    font-size: 14px;
    font-weight: 700;
    color: #0F2537;
    margin-top: 2px;
}
.market-val {
    font-size: 17px;
    font-weight: 800;
    color: #0F2537;
    text-align: right;
}
.market-delta-up {
    font-size: 12.5px;
    font-weight: 700;
    color: #D93025;
    text-align: right;
}
.market-delta-down {
    font-size: 12.5px;
    font-weight: 700;
    color: #1A73E8;
    text-align: right;
}
.market-delta-flat {
    font-size: 12.5px;
    font-weight: 600;
    color: #64748B;
    text-align: right;
}

/* KPI 카드 */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 14px;
    margin: 12px 0 20px 0;
}
@media (max-width: 960px) {
    .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
.kpi-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-top: 3px solid #0F2537;
    border-radius: 14px;
    padding: 18px 20px;
    box-shadow: 0 4px 14px rgba(15, 37, 55, 0.05);
}
.kpi-card.accent-gold { border-top-color: #C5A059; }
.kpi-card.accent-red { border-top-color: #D93025; }
.kpi-card.accent-blue { border-top-color: #1A73E8; }
.kpi-card.accent-navy { border-top-color: #0F2537; }
.kpi-label {
    font-size: 12.5px;
    font-weight: 600;
    color: #64748B;
    margin-bottom: 8px;
}
.kpi-value {
    font-size: 24px;
    font-weight: 800;
    color: #0F2537;
    letter-spacing: -0.5px;
    line-height: 1.2;
}
.kpi-value.up { color: #D93025; }
.kpi-value.down { color: #1A73E8; }
.kpi-sub {
    font-size: 12px;
    color: #64748B;
    margin-top: 6px;
}

/* 섹션 카드 & 헤더 */
.pb-section-title {
    font-size: 18px;
    font-weight: 800;
    color: #0F2537;
    border-left: 4px solid #C5A059;
    padding-left: 11px;
    margin: 10px 0 14px 0;
}
.pb-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 20px 22px;
    box-shadow: 0 3px 12px rgba(15, 37, 55, 0.04);
    margin-bottom: 16px;
}

/* 세액공제 진단 카드 */
.tax-box {
    background: linear-gradient(135deg, #F8FAFC 0%, #EEF4FA 100%);
    border: 1px solid #CBD5E1;
    border-left: 4px solid #0F2537;
    border-radius: 14px;
    padding: 16px 20px;
    margin-bottom: 18px;
}
.tax-header {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 10px;
}
.tax-title {
    font-size: 14.5px;
    font-weight: 700;
    color: #0F2537;
}
.tax-amount {
    font-size: 15px;
    font-weight: 800;
    color: #163859;
}
.tax-bar-bg {
    width: 100%;
    height: 10px;
    background: #DCE5F0;
    border-radius: 999px;
    overflow: hidden;
    margin-bottom: 10px;
}
.tax-bar-fill {
    height: 100%;
    background: linear-gradient(90deg, #0F2537, #C5A059);
    border-radius: 999px;
}
.tax-meta {
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
    font-size: 12.5px;
    color: #475569;
}

/* 전문 금융 테이블 */
.pb-table-wrap {
    overflow-x: auto;
    border-radius: 12px;
    border: 1px solid #E2E8F0;
    background: #FFFFFF;
}
.pb-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13.5px;
}
.pb-table thead th {
    background-color: #0F2537;
    color: #FFFFFF;
    padding: 10px 10px;
    font-weight: 600;
    text-align: center;
    white-space: nowrap;
}
.pb-table tbody td {
    padding: 10px 10px;
    border-bottom: 1px solid #EDF2F7;
    text-align: right;
    white-space: nowrap;
    color: #1E293B;
}
.pb-table tbody td.center { text-align: center; }
.pb-table tbody td.left { text-align: left; white-space: normal; word-break: keep-all; }
.pb-table tbody tr:hover { background-color: #F8FAFC; }
.pb-table tbody tr.total-row {
    background-color: #EFF4FA;
    border-top: 2px solid #0F2537;
    font-weight: 800;
    font-size: 15px;
}
.num-up { color: #D93025 !important; font-weight: 700; }
.num-down { color: #1A73E8 !important; font-weight: 700; }
.num-flat { color: #475569 !important; font-weight: 600; }

/* 계좌 구분 배지 */
.cat-badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: -0.2px;
}
.cat-rap   { background: #E6F0FA; color: #164E87; }
.cat-isa   { background: #F1EAF9; color: #6B3FA0; }
.cat-pen   { background: #E6F6EC; color: #1A7443; }
.cat-irp   { background: #E6F4F1; color: #0F6B5E; }
.cat-stock { background: #FFF1E6; color: #C2590E; }
.cat-fund  { background: #FEF8E1; color: #9A7400; }
.cat-term  { background: #FEE2E2; color: #B91C1C; }

/* 탭 스타일 */
.stTabs [data-baseweb="tab-list"] {
    gap: 6px;
    background-color: #EBF0F6;
    padding: 6px;
    border-radius: 12px;
}
.stTabs [data-baseweb="tab"] {
    height: 42px;
    border-radius: 8px;
    padding: 0 18px;
    font-weight: 700;
    font-size: 14.5px;
    color: #475569;
    background-color: transparent;
}
.stTabs [aria-selected="true"] {
    background-color: #0F2537 !important;
    color: #FFFFFF !important;
    box-shadow: 0 2px 8px rgba(15, 37, 55, 0.18);
}

/* 로그인 카드 */
.login-shell {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-top: 5px solid #0F2537;
    border-radius: 18px;
    padding: 36px 34px 28px 34px;
    box-shadow: 0 16px 40px rgba(15, 37, 55, 0.10);
    margin-top: 32px;
}
.login-eyebrow {
    font-size: 11.5px;
    font-weight: 700;
    letter-spacing: 2px;
    color: #B89347;
    margin-bottom: 6px;
}
.login-title {
    font-size: 24px;
    font-weight: 800;
    color: #0F2537;
    margin-bottom: 8px;
}
.login-desc {
    font-size: 13.5px;
    color: #64748B;
    margin-bottom: 20px;
}

/* 사이드바 정돈 */
section[data-testid="stSidebar"] {
    background-color: #0F2537;
    color: #E2E8F0;
}
section[data-testid="stSidebar"] * {
    color: #E2E8F0;
}
section[data-testid="stSidebar"] .stButton > button {
    background-color: #C5A059;
    color: #0B1F33 !important;
    font-weight: 700;
    border: none;
    border-radius: 10px;
    width: 100%;
}
section[data-testid="stSidebar"] .stButton > button:hover {
    background-color: #DFC080;
}
.sidebar-stat {
    background: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 12px;
    padding: 12px 14px;
    margin-bottom: 10px;
}
.sidebar-stat-label {
    font-size: 11.5px;
    color: #94A3B8 !important;
}
.sidebar-stat-val {
    font-size: 17px;
    font-weight: 800;
    color: #FFFFFF !important;
    margin-top: 2px;
}
</style>
"""
render_html(CUSTOM_CSS)

# ==========================================
# 프라이빗 보안: 비밀번호 잠금
# ==========================================
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False

if not st.session_state["authenticated"]:
    _, col_mid, _ = st.columns([1.2, 1.8, 1.2])
    with col_mid:
        render_html("""
            <div class="login-shell">
                <div class="login-eyebrow">전담 자산관리 포털</div>
                <div class="login-title">프라이빗 종합 자산관리 현황판</div>
                <div class="login-desc">고객 자산 정보 보호를 위해 비밀번호를 입력한 뒤 입장해 주세요.</div>
            </div>
            """)
        with st.form("login_form", clear_on_submit=False):
            pwd = st.text_input("비밀번호", type="password", placeholder="비밀번호를 입력하세요")
            submitted = st.form_submit_button("입장하기", width="stretch")
            if submitted:
                if pwd == "0311":
                    st.session_state["authenticated"] = True
                    st.rerun()
                else:
                    st.error("비밀번호가 올바르지 않습니다. 다시 확인해 주세요.")
    st.stop()

# ==========================================
# 데이터 연동 설정 (시트 고유 번호 기반)
# ==========================================
SHEET_ID = "1kQGu9NH2iKmBTYDMTEHxxlPnTIFOEoTyB9fN6Cf-gek"

RAP_SHEET_GID = "1303130540"       # 랩어카운트 투자현황
REP_SHEET_GID = "1430586087"       # 본사대표계좌
PENSION_SHEET_GID = "282799969"    # 연금저축
IRP_SHEET_GID = "1167441523"       # IRP
STOCK_SHEET_GID = "1558094314"     # 주식계좌
FUND_SHEET_GID = "256074588"       # 펀드계좌
ISA_SHEET_GID = "1361728787"       # ISA계좌

ASSET_COLORS = {
    "랩어카운트": "#164E87",
    "ISA계좌": "#6B3FA0",
    "연금저축": "#1A7443",
    "IRP": "#0F6B5E",
    "주식계좌": "#C2590E",
    "펀드계좌": "#C59B1B",
}

CAT_BADGE_CLASS = {
    "랩어카운트": "cat-rap",
    "ISA계좌": "cat-isa",
    "연금저축": "cat-pen",
    "IRP": "cat-irp",
    "주식계좌": "cat-stock",
    "펀드계좌": "cat-fund",
}

# ==========================================
# 유틸리티 함수
# ==========================================
def mask_name(name: str, enabled: bool = True) -> str:
    name = str(name).strip()
    if not enabled or len(name) <= 1:
        return name
    if len(name) == 2:
        return name[0] + "*"
    return name[0] + "*" * (len(name) - 2) + name[-1]


def fmt_krw(val: float) -> str:
    return f"{val:,.0f}원"


def fmt_signed_krw(val: float) -> str:
    if val > 0:
        return f"+{val:,.0f}원"
    if val < 0:
        return f"{val:,.0f}원"
    return "0원"


def fmt_signed_pct(val: float) -> str:
    if val > 0:
        return f"+{val:.2f}%"
    if val < 0:
        return f"{val:.2f}%"
    return "0.00%"


def delta_class(val: float) -> str:
    if val > 0:
        return "num-up"
    if val < 0:
        return "num-down"
    return "num-flat"


def kpi_value_class(val: float) -> str:
    if val > 0:
        return "up"
    if val < 0:
        return "down"
    return ""


def calc_net_return(eval_amt: float, prin_amt: float) -> float:
    if prin_amt and prin_amt > 0:
        return ((eval_amt - prin_amt) / prin_amt) * 100.0
    return 0.0


def normalize_pct_series(series: pd.Series) -> pd.Series:
    raw = series.astype(str)
    has_pct = raw.str.contains("%", na=False)
    num = pd.to_numeric(raw.str.replace(r"[^0-9.-]", "", regex=True), errors="coerce").fillna(0)
    return num.where(has_pct | (num.abs() > 10), (num * 100)).round(2)


def is_terminated(row) -> bool:
    return str(row.get("비고", "운용중")).strip() == "해지"


def style_plotly_layout(fig, height=380, y_title=None, show_legend=True):
    fig.update_layout(
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Pretendard, Malgun Gothic, sans-serif", color="#1E293B", size=13),
        margin=dict(t=46, b=36, l=16, r=16),
        showlegend=show_legend,
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#0F2537", font_color="#FFFFFF", font_size=13),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_xaxes(showgrid=False, linecolor="#CBD5E1")
    fig.update_yaxes(gridcolor="#EDF2F7", zerolinecolor="#CBD5E1", title=y_title)
    return fig


def _parse_float(val):
    if val is None:
        return None
    s = str(val).replace(",", "").replace("%", "").strip()
    if s in ("", "-", "nan", "None"):
        return None
    try:
        return float(s)
    except Exception:
        return None


@st.cache_data(ttl=600)
def fetch_yuanta_funds(
    keyword: str = "",
    sort_code: str = "12",
    page_idx: int = 1,
    page_size: int = 40,
    fnd_tp: str = "",
    invst_tp: str = "",
    risk_cd: str = "",
):
    """유안타증권 공식 펀드검색(MA_0102001_P1D1.cmd)에서 실시간 펀드 목록을 조회합니다."""
    endpoint = "https://www.myasset.com/myasset/mall/fund/fundFind/MA_0102001_P1D1.cmd"
    payload = {
        "isuNm": keyword.strip(),
        "fndTpCdList": fnd_tp,
        "zrnFrstTpList": invst_tp,
        "operScaleTpList": "",
        "operScaleLwlmtAmt": "",
        "invstInclinList": risk_cd,
        "fndOtcm": "",
        "fndOtcmPdTpCd": "",
        "fndOtcmYdTpCd": "",
        "mngComCdList": "",
        "inqPageIdx": str(page_idx),
        "pageForVwCnt": str(page_size),
        "sortBasTpCd": sort_code,
        "fndQryTp": "",
        "prodEvalGrdCd": "",
        "jkind": "",
        "jkind2": "",
        "jcode": "",
        "jcodename": "",
        "isuCd": "",
    }
    data = urllib.parse.urlencode(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "X-Requested-With": "XMLHttpRequest",
        "Origin": "https://www.myasset.com",
        "Referer": "https://www.myasset.com/myasset/mall/fund/fundFind/MA_0102001_P1.cmd",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
    }

    req = urllib.request.Request(endpoint, data=data, headers=headers, method="POST")
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=12, context=ctx) as resp:
            raw_text = resp.read().decode("utf-8", errors="replace")
        parsed = json.loads(raw_text)
        items = parsed.get("dsLst", []) if isinstance(parsed, dict) else []
        if not isinstance(items, list):
            return pd.DataFrame(), 0, None

        total_cnt = 0
        rows = []
        for it in items:
            if not isinstance(it, dict):
                continue
            if total_cnt == 0 and it.get("totalRepIsuCnt"):
                t_val = _parse_float(it.get("totalRepIsuCnt"))
                if t_val is not None:
                    total_cnt = int(t_val)
            isu_cd = str(it.get("isuCd", "")).strip()
            rows.append(
                {
                    "펀드코드": isu_cd,
                    "대표코드": str(it.get("repIsuCd", "")).strip(),
                    "대표여부": str(it.get("repClassPrior", "0")).strip() == "0",
                    "펀드명": str(it.get("isuNm", "")).strip(),
                    "클래스구분": str(it.get("korClssTpNm", "")).strip(),
                    "운용사": str(it.get("mngComNm", "")).strip(),
                    "투자유형": str(it.get("housAddInvstTpNm", "")).strip(),
                    "위험등급": str(it.get("fundRskGrdNm", "")).strip(),
                    "설정일": str(it.get("mngComEstbDd", "")).strip(),
                    "설정액(억)": _parse_float(it.get("famlyFndEstbAmt")),
                    "기준가": _parse_float(it.get("basPrc")),
                    "전일대비": _parse_float(it.get("basPrcIncdec")),
                    "총보수(%)": _parse_float(it.get("totPay")),
                    "선취수수료(%)": _parse_float(it.get("iadvRwdRt")),
                    "1개월(%)": _parse_float(it.get("MmYd1")),
                    "3개월(%)": _parse_float(it.get("MmYd3")),
                    "6개월(%)": _parse_float(it.get("MmYd6")),
                    "1년(%)": _parse_float(it.get("yy1Yd")),
                    "2년(%)": _parse_float(it.get("yy2Yd")),
                    "3년(%)": _parse_float(it.get("yy3Yd")),
                    "설정후(%)": _parse_float(it.get("estbDdAfYd")),
                    "온라인여부": str(it.get("trdcomTp", "")).strip() == "Y",
                    "비과세해외여부": str(it.get("ntaxFrgnFndYn", "")).strip() == "Y",
                    "상세주소": (
                        f"https://www.myasset.com/myasset/mall/fund/fundFind/MA_0102002_T1.cmd?isuCd={isu_cd}"
                        if isu_cd
                        else "https://www.myasset.com/myasset/mall/fund/fundFind/MA_0102001_P1.cmd"
                    ),
                }
            )
        return pd.DataFrame(rows), total_cnt, None
    except Exception as exc:
        return pd.DataFrame(), 0, str(exc)


@st.cache_data(ttl=900)
def get_market_indices():
    indices = [
        ("국내", "코스피", "^KS11"),
        ("국내", "코스닥", "^KQ11"),
        ("미국", "S&P 500", "^GSPC"),
        ("미국", "나스닥", "^IXIC"),
    ]
    result = []
    for region, name, ticker in indices:
        if yf is None:
            result.append((region, name, 0.0, 0.0))
            continue
        try:
            hist = yf.Ticker(ticker).history(period="10d").dropna(subset=["Close"])
            if len(hist) >= 2:
                curr = float(hist["Close"].iloc[-1])
                prev = float(hist["Close"].iloc[-2])
                pct = ((curr - prev) / prev) * 100.0 if prev else 0.0
                result.append((region, name, curr, pct))
            elif len(hist) == 1:
                result.append((region, name, float(hist["Close"].iloc[-1]), 0.0))
            else:
                result.append((region, name, 0.0, 0.0))
        except Exception:
            result.append((region, name, 0.0, 0.0))
    return result


# ==========================================
# 구글 시트 데이터 로드 함수
# ==========================================
def _read_sheet_csv(gid: str) -> pd.DataFrame:
    if not gid:
        return pd.DataFrame()
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={gid}"
    try:
        df = pd.read_csv(url, on_bad_lines="skip")
        if df.empty or (len(df.columns) > 0 and "<html" in str(df.columns[0]).lower()):
            return pd.DataFrame()
        return df
    except Exception:
        return pd.DataFrame()


def _clean_client_col(df: pd.DataFrame) -> pd.DataFrame:
    if "고객명" in df.columns:
        df["고객명"] = df["고객명"].apply(lambda x: str(x).strip())
        df = df[(df["고객명"] != "") & (df["고객명"] != "nan") & (df["고객명"] != "None")]
        df = df.dropna(subset=["고객명"])
    return df


def _clean_numeric_cols(df: pd.DataFrame, cols: list) -> pd.DataFrame:
    for col in cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.replace(r"[^0-9.-]", "", regex=True)
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    return df


@st.cache_data(ttl=60)
def load_rep_data():
    df = _read_sheet_csv(REP_SHEET_GID)
    if df.empty:
        return df

    df.columns = [str(c).replace("\n", "").strip() for c in df.columns]

    if "상품명" in df.columns:
        df["상품명"] = df["상품명"].apply(lambda x: str(x).strip())

        def is_valid(name):
            if len(name) < 2:
                return False
            if name in ["1M", "3M", "6M", "1Y", "(단위:억원)", "수익률", "상품명", "기준일", "nan", "None"]:
                return False
            try:
                float(name.replace(",", ""))
                return False
            except Exception:
                return True

        df = df[df["상품명"].apply(is_valid)]

    for col in df.columns:
        if col not in ["상품명", "기준일"]:
            df[col] = df[col].astype(str).str.replace(r"[^0-9.-]", "", regex=True)
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if "기준일" in df.columns:
        df["기준일"] = pd.to_datetime(df["기준일"], errors="coerce")
    return df


@st.cache_data(ttl=60)
def load_rap_data():
    df = _read_sheet_csv(RAP_SHEET_GID)
    if df.empty:
        return df

    df.columns = [str(c).replace(" ", "").strip() for c in df.columns]

    if "총수익률(%)" in df.columns:
        df.rename(columns={"총수익률(%)": "수익률(%)"}, inplace=True)
    if "랩종류" in df.columns and "계좌명" not in df.columns:
        df.rename(columns={"랩종류": "계좌명"}, inplace=True)

    df = _clean_client_col(df)

    if "계좌명" not in df.columns:
        df["계좌명"] = "기본투자"
    df["계좌명"] = df["계좌명"].apply(lambda x: str(x).replace("랩", "투자").strip())

    cols = [
        "초기투자금",
        "추가투자금",
        "정산수익금",
        "누적수익금",
        "투자원금",
        "총투자금",
        "평가자산",
        "원금대비수익률(%)",
        "수익률(%)",
    ]
    df = _clean_numeric_cols(df, cols)

    if {"평가자산", "투자원금"}.issubset(df.columns):
        df["원금대비수익률(%)"] = df.apply(
            lambda r: round(calc_net_return(float(r["평가자산"]), float(r["투자원금"])), 2),
            axis=1,
        )
    if "평가자산" in df.columns:
        df["수익률(%)"] = df.apply(
            lambda r: round(
                calc_net_return(
                    float(r["평가자산"]),
                    float(r["총투자금"]) if ("총투자금" in df.columns and float(r.get("총투자금", 0)) > 0) else float(r.get("투자원금", 0)),
                ),
                2,
            ),
            axis=1,
        )

    if "날짜" in df.columns:
        df["날짜"] = pd.to_datetime(df["날짜"], errors="coerce")
    return df


@st.cache_data(ttl=60)
def load_pension_sheet(gid: str, default_acc_name: str):
    df = _read_sheet_csv(gid)
    if df.empty:
        return df

    df.columns = [str(c).replace(" ", "").strip() for c in df.columns]
    df = _clean_client_col(df)

    if "계좌명" not in df.columns:
        df["계좌명"] = default_acc_name
    else:
        df["계좌명"] = df["계좌명"].fillna(default_acc_name).astype(str).str.strip()
        df.loc[df["계좌명"] == "", "계좌명"] = default_acc_name

    if "날짜" in df.columns:
        df["날짜"] = pd.to_datetime(df["날짜"], errors="coerce")

    if {"계좌명", "고객명", "날짜"}.issubset(df.columns) and not df.empty:
        df["temp_count"] = df.groupby(["고객명", "날짜", "계좌명"]).cumcount() + 1
        df["계좌명"] = df.apply(
            lambda x: f"{x['계좌명']}_{x['temp_count']}" if x["temp_count"] > 1 else x["계좌명"],
            axis=1,
        )

    df = _clean_numeric_cols(df, ["납입원금", "평가금액", "올해납입액"])

    if {"평가금액", "납입원금"}.issubset(df.columns):
        df["순수익률(%)"] = df.apply(
            lambda r: round(calc_net_return(r["평가금액"], r["납입원금"]), 2), axis=1
        )
    elif "수익률(%)" in df.columns:
        df["순수익률(%)"] = normalize_pct_series(df["수익률(%)"])
    else:
        df["순수익률(%)"] = 0.0

    return df


@st.cache_data(ttl=60)
def load_stock_data():
    df = _read_sheet_csv(STOCK_SHEET_GID)
    if df.empty:
        return df

    df.columns = [str(c).replace(" ", "").strip() for c in df.columns]
    df = _clean_client_col(df)

    if "원금" in df.columns and "투자원금" not in df.columns:
        df.rename(columns={"원금": "투자원금"}, inplace=True)

    if "날짜" in df.columns:
        df["날짜"] = pd.to_datetime(df["날짜"], errors="coerce")

    if {"고객명", "날짜"}.issubset(df.columns) and not df.empty:
        df["계좌순번"] = df.groupby(["고객명", "날짜"]).cumcount() + 1
        df["계좌명"] = df["계좌순번"].apply(lambda x: f"주식계좌 {x}")

    df = _clean_numeric_cols(df, ["투자원금", "평가금액", "갯수"])

    if {"평가금액", "투자원금"}.issubset(df.columns):
        df["순수익률(%)"] = df.apply(
            lambda r: round(calc_net_return(r["평가금액"], r["투자원금"]), 2), axis=1
        )
    elif "수익률(%)" in df.columns:
        df["순수익률(%)"] = normalize_pct_series(df["수익률(%)"])
    else:
        df["순수익률(%)"] = 0.0

    return df


@st.cache_data(ttl=60)
def load_fund_data():
    df = _read_sheet_csv(FUND_SHEET_GID)
    if df.empty:
        return df

    df.columns = [str(c).replace(" ", "").strip() for c in df.columns]

    if "원금" in df.columns and "투자원금" not in df.columns:
        df.rename(columns={"원금": "투자원금"}, inplace=True)
    if "평가자산" in df.columns and "평가금액" not in df.columns:
        df.rename(columns={"평가자산": "평가금액"}, inplace=True)

    df = _clean_client_col(df)

    if "계좌명" not in df.columns:
        df["계좌명"] = "펀드계좌"
    else:
        df["계좌명"] = (
            df["계좌명"]
            .fillna("펀드계좌")
            .astype(str)
            .str.replace("수익증권계좌", "펀드계좌")
            .str.replace("수익증권", "펀드")
            .str.strip()
        )
        df.loc[df["계좌명"] == "", "계좌명"] = "펀드계좌"

    if "날짜" in df.columns:
        df["날짜"] = pd.to_datetime(df["날짜"], errors="coerce")

    if {"고객명", "날짜", "계좌명"}.issubset(df.columns) and not df.empty:
        df["temp_count"] = df.groupby(["고객명", "날짜", "계좌명"]).cumcount() + 1
        df["계좌명"] = df.apply(
            lambda x: f"{x['계좌명']}_{x['temp_count']}" if x["temp_count"] > 1 else x["계좌명"],
            axis=1,
        )

    df = _clean_numeric_cols(df, ["투자원금", "평가금액"])

    if {"평가금액", "투자원금"}.issubset(df.columns):
        df["순수익률(%)"] = df.apply(
            lambda r: round(calc_net_return(r["평가금액"], r["투자원금"]), 2), axis=1
        )
    elif "수익률(%)" in df.columns:
        df["순수익률(%)"] = normalize_pct_series(df["수익률(%)"])
    else:
        df["순수익률(%)"] = 0.0

    return df


@st.cache_data(ttl=60)
def load_isa_data():
    df = _read_sheet_csv(ISA_SHEET_GID)
    if df.empty:
        return df

    df.columns = [str(c).replace(" ", "").strip() for c in df.columns]

    if "원금" in df.columns and "투자원금" not in df.columns:
        df.rename(columns={"원금": "투자원금"}, inplace=True)
    if "평가자산" in df.columns and "평가금액" not in df.columns:
        df.rename(columns={"평가자산": "평가금액"}, inplace=True)
    if "총수익률(%)" in df.columns and "수익률(%)" not in df.columns:
        df.rename(columns={"총수익률(%)": "수익률(%)"}, inplace=True)

    df = _clean_client_col(df)

    if "계좌명" not in df.columns:
        df["계좌명"] = "ISA"
    else:
        df["계좌명"] = (
            df["계좌명"]
            .fillna("ISA")
            .astype(str)
            .str.replace("일임형", "")
            .str.strip()
        )
        df.loc[df["계좌명"] == "", "계좌명"] = "ISA"

    if "날짜" in df.columns:
        df["날짜"] = pd.to_datetime(df["날짜"], errors="coerce")

    if {"고객명", "날짜", "계좌명"}.issubset(df.columns) and not df.empty:
        df["temp_count"] = df.groupby(["고객명", "날짜", "계좌명"]).cumcount() + 1
        df["계좌명"] = df.apply(
            lambda x: f"{x['계좌명']}_{x['temp_count']}" if x["temp_count"] > 1 else x["계좌명"],
            axis=1,
        )

    df = _clean_numeric_cols(df, ["투자원금", "평가금액"])

    if {"평가금액", "투자원금"}.issubset(df.columns):
        df["순수익률(%)"] = df.apply(
            lambda r: round(calc_net_return(r["평가금액"], r["투자원금"]), 2), axis=1
        )
    elif "수익률(%)" in df.columns:
        df["순수익률(%)"] = normalize_pct_series(df["수익률(%)"])
    else:
        df["순수익률(%)"] = 0.0

    return df


# ==========================================
# 데이터 통합 집계 함수
# ==========================================
def extract_latest_accounts(df_rap, df_isa, df_pen, df_irp, df_stock, df_fund):
    """모든 계좌군에서 고객별·계좌별 최신 스냅샷을 추출합니다."""
    records = []

    sources = [
        ("랩어카운트", df_rap, "평가자산", "투자원금", False),
        ("ISA계좌", df_isa, "평가금액", "투자원금", False),
        ("연금저축", df_pen, "평가금액", "납입원금", True),
        ("IRP", df_irp, "평가금액", "납입원금", True),
        ("주식계좌", df_stock, "평가금액", "투자원금", False),
        ("펀드계좌", df_fund, "평가금액", "투자원금", False),
    ]

    for category, df, eval_col, prin_col, has_tax in sources:
        if df.empty or "고객명" not in df.columns or "계좌명" not in df.columns:
            continue
        sorted_df = df.sort_values("날짜") if "날짜" in df.columns else df.copy()
        for (client, acc), grp in sorted_df.groupby(["고객명", "계좌명"]):
            latest = grp.iloc[-1]
            term = is_terminated(latest)
            eval_amt = float(latest.get(eval_col, 0))
            prin_amt = float(latest.get(prin_col, 0))
            tax_paid = float(latest.get("올해납입액", 0)) if has_tax else 0.0
            profit = eval_amt - prin_amt
            ret = calc_net_return(eval_amt, prin_amt)

            records.append(
                {
                    "고객명": client,
                    "자산군": category,
                    "계좌명": acc,
                    "기준일": latest.get("날짜", pd.NaT),
                    "투자원금": prin_amt,
                    "평가금액": eval_amt,
                    "평가손익": profit,
                    "수익률(%)": ret,
                    "올해납입액": tax_paid,
                    "해지여부": term,
                }
            )
    return pd.DataFrame(records)


def get_clean_history(df: pd.DataFrame, eval_col: str, prin_col: str) -> pd.DataFrame:
    if df.empty or "날짜" not in df.columns:
        return pd.DataFrame()
    df_clean = df.dropna(subset=["날짜"]).copy()
    if df_clean.empty:
        return pd.DataFrame()

    if "비고" in df_clean.columns:
        mask = df_clean["비고"].astype(str).str.strip() == "해지"
        df_clean.loc[mask, eval_col] = 0
        df_clean.loc[mask, prin_col] = 0

    p_eval = (
        df_clean.pivot_table(index="날짜", columns="계좌명", values=eval_col, aggfunc="last")
        .ffill()
        .fillna(0)
    )
    p_prin = (
        df_clean.pivot_table(index="날짜", columns="계좌명", values=prin_col, aggfunc="last")
        .ffill()
        .fillna(0)
    )

    return pd.DataFrame(
        {
            "날짜": p_eval.index,
            f"{eval_col}_sum": p_eval.sum(axis=1).values,
            f"{prin_col}_sum": p_prin.sum(axis=1).values,
        }
    )


def render_kpi_cards(items):
    """4개 항목 리스트 [(라벨, 값, 보조문구, 강조테두리클래스, 값색상클래스)]를 렌더링합니다."""
    cards_html = '<div class="kpi-grid">'
    for label, value, sub, border_cls, val_cls in items:
        cards_html += f"""
        <div class="kpi-card {border_cls}">
            <div class="kpi-label">{html.escape(label)}</div>
            <div class="kpi-value {val_cls}">{html.escape(value)}</div>
            <div class="kpi-sub">{html.escape(sub)}</div>
        </div>
        """
    cards_html += "</div>"
    render_html(cards_html)


def render_account_detail_section(
    df_sub: pd.DataFrame,
    category: str,
    eval_col: str,
    prin_col: str,
    accent_color: str,
    empty_msg: str,
    is_rap: bool = False,
    show_stock_seq: bool = False,
):
    if df_sub.empty:
        st.info(empty_msg)
        return

    for acc in df_sub["계좌명"].unique():
        acc_df = df_sub[df_sub["계좌명"] == acc].sort_values("날짜").copy()
        latest = acc_df.iloc[-1]
        terminated = is_terminated(latest)

        eval_amt = float(latest.get(eval_col, 0))
        prin_amt = float(latest.get(prin_col, 0))
        profit = eval_amt - prin_amt
        net_ret = calc_net_return(eval_amt, prin_amt)

        badge_cls = "cat-term" if terminated else CAT_BADGE_CLASS.get(category, "cat-rap")
        status_txt = "해지 계좌" if terminated else "운용 중"
        latest_dt = latest.get("날짜")
        dt_str = latest_dt.strftime("%Y-%m-%d") if pd.notna(latest_dt) else "-"

        render_html(f"""
            <div style="display:flex; justify-content:space-between; align-items:center; margin:8px 0 6px 0; flex-wrap:wrap; gap:8px;">
                <div style="display:flex; align-items:center; gap:10px;">
                    <span class="cat-badge {badge_cls}">{status_txt}</span>
                    <span style="font-size:18px; font-weight:800; color:#0F2537;">{html.escape(str(acc))}</span>
                </div>
                <span style="font-size:12.5px; color:#64748B;">최종 기준일: {dt_str}</span>
            </div>
            """)

        if is_rap:
            val_tot_ret = float(latest.get("수익률(%)", net_ret))
            val_prin_ret = float(latest.get("원금대비수익률(%)", net_ret))
            render_kpi_cards(
                [
                    ("현재 평가자산", fmt_krw(eval_amt), f"평가손익 {fmt_signed_krw(profit)}", "accent-navy", ""),
                    ("투자원금", fmt_krw(prin_amt), f"초기 {fmt_krw(float(latest.get('초기투자금', 0)))}", "accent-gold", ""),
                    ("원금대비 수익률", fmt_signed_pct(val_prin_ret), "평가금액 기준 수익률", "accent-red" if val_prin_ret >= 0 else "accent-blue", kpi_value_class(val_prin_ret)),
                    ("누적 총 수익률", fmt_signed_pct(val_tot_ret), "정산수익금 포함 기준", "accent-red" if val_tot_ret >= 0 else "accent-blue", kpi_value_class(val_tot_ret)),
                ]
            )

            # 연도별 정산수익금 내역 아코디언 완벽 보존
            if "정산수익금" in acc_df.columns and acc_df["정산수익금"].sum() > 0:
                with st.expander(f"{acc} 연도별 정산수익금 내역 보기"):
                    acc_df_settle = acc_df[acc_df["정산수익금"] > 0].copy()
                    acc_df_settle["연도"] = acc_df_settle["날짜"].dt.year.astype(str) + "년"
                    yearly_settle = acc_df_settle.groupby("연도")["정산수익금"].sum().reset_index()

                    settle_html = '<div class="pb-table-wrap"><table class="pb-table"><thead><tr><th>정산 연도</th><th>정산수익금 합계</th></tr></thead><tbody>'
                    for _, row in yearly_settle.iterrows():
                        settle_html += f"<tr><td class='center'><b>{row['연도']}</b></td><td class='num-up'>{row['정산수익금']:,.0f}원</td></tr>"
                    settle_html += f"<tr class='total-row'><td class='center'>총 정산수익금</td><td class='num-up'>{yearly_settle['정산수익금'].sum():,.0f}원</td></tr>"
                    settle_html += "</tbody></table></div>"
                    render_html(settle_html)
        else:
            sub_info = ""
            if "올해납입액" in acc_df.columns:
                sub_info = f"올해 납입액 {fmt_krw(float(latest.get('올해납입액', 0)))}"
            elif show_stock_seq and "갯수" in acc_df.columns and int(latest.get("갯수", 0)) > 0:
                sub_info = f"계좌 순번 {int(latest.get('갯수', 0))}"
            else:
                sub_info = f"최근 기준일 {dt_str}"

            render_kpi_cards(
                [
                    ("현재 평가금액", fmt_krw(eval_amt), sub_info, "accent-navy", ""),
                    ("투자 원금", fmt_krw(prin_amt), "실제 납입·투자 기준", "accent-gold", ""),
                    ("평가 손익", fmt_signed_krw(profit), "현재 평가금액 - 원금", "accent-red" if profit >= 0 else "accent-blue", kpi_value_class(profit)),
                    ("순 수익률", fmt_signed_pct(net_ret), "원금 대비 실제 수익률", "accent-red" if net_ret >= 0 else "accent-blue", kpi_value_class(net_ret)),
                ]
            )

        # 추이 차트 (평가액 vs 원금 & 수익률 나란히)
        valid_hist = acc_df.dropna(subset=["날짜"]).copy()
        if len(valid_hist) >= 2:
            line_color = "#94A3B8" if terminated else accent_color
            ch1, ch2 = st.columns(2)

            with ch1:
                fig_amt = go.Figure()
                fig_amt.add_trace(
                    go.Scatter(
                        x=valid_hist["날짜"],
                        y=valid_hist[eval_col],
                        mode="lines+markers",
                        name="평가금액",
                        line=dict(color=line_color, width=3),
                        fill="tozeroy",
                        fillcolor="rgba(15, 37, 55, 0.06)",
                        hovertemplate="%{x|%Y-%m-%d}<br>평가금액: %{y:,.0f}원<extra></extra>",
                    )
                )
                fig_amt.add_trace(
                    go.Scatter(
                        x=valid_hist["날짜"],
                        y=valid_hist[prin_col],
                        mode="lines",
                        name="투자원금",
                        line=dict(color="#94A3B8", width=2, dash="dot"),
                        hovertemplate="%{x|%Y-%m-%d}<br>투자원금: %{y:,.0f}원<extra></extra>",
                    )
                )
                fig_amt.update_layout(title=dict(text=f"{acc} 평가금액 · 원금 추이", font=dict(size=14, color="#0F2537")))
                style_plotly_layout(fig_amt, height=320, y_title="금액(원)")
                fig_amt.update_xaxes(tickformat="%y.%m")
                st.plotly_chart(fig_amt, width="stretch")

            with ch2:
                ret_col = "원금대비수익률(%)" if (is_rap and "원금대비수익률(%)" in valid_hist.columns) else "순수익률(%)"
                if ret_col not in valid_hist.columns:
                    valid_hist[ret_col] = valid_hist.apply(
                        lambda r: round(calc_net_return(r.get(eval_col, 0), r.get(prin_col, 0)), 2), axis=1
                    )
                fig_ret = go.Figure()
                fig_ret.add_trace(
                    go.Scatter(
                        x=valid_hist["날짜"],
                        y=valid_hist[ret_col],
                        mode="lines+markers",
                        name="수익률(%)",
                        line=dict(color=line_color, width=3),
                        hovertemplate="%{x|%Y-%m-%d}<br>수익률: %{y:+.2f}%<extra></extra>",
                    )
                )
                fig_ret.add_hline(y=0, line_dash="dash", line_color="#CBD5E1", line_width=1)
                fig_ret.update_layout(title=dict(text=f"{acc} 수익률 추이 (%)", font=dict(size=14, color="#0F2537")))
                style_plotly_layout(fig_ret, height=320, y_title="수익률(%)", show_legend=False)
                fig_ret.update_xaxes(tickformat="%y.%m")
                st.plotly_chart(fig_ret, width="stretch")

        with st.expander(f"{acc} 기간별 기록 상세 보기 ({len(acc_df)}건)"):
            hist_cols = [c for c in ["날짜", prin_col, eval_col, "올해납입액", "정산수익금", "원금대비수익률(%)", "수익률(%)", "순수익률(%)", "비고"] if c in acc_df.columns]
            hist_view = acc_df[hist_cols].sort_values("날짜", ascending=False).copy()
            if "날짜" in hist_view.columns:
                hist_view["날짜"] = hist_view["날짜"].dt.strftime("%Y-%m-%d")
            st.dataframe(hist_view, width="stretch", hide_index=True)

        render_html("<hr style='border: none; border-top: 1px solid #E2E8F0; margin: 18px 0 22px 0;'>")


# ==========================================
# 전체 데이터 로드
# ==========================================
df_rap = load_rap_data()
df_pen = load_pension_sheet(PENSION_SHEET_GID, "연금저축")
df_irp = load_pension_sheet(IRP_SHEET_GID, "IRP")
df_stock = load_stock_data()
df_fund = load_fund_data()
df_isa = load_isa_data()
rep_df = load_rep_data()

all_loaded_dfs = [df_rap, df_pen, df_irp, df_stock, df_fund, df_isa]
all_dates = [
    d["날짜"].max()
    for d in all_loaded_dfs
    if not d.empty and "날짜" in d.columns and d["날짜"].notna().any()
]
global_latest_date = max(all_dates) if all_dates else pd.NaT
latest_date_display = global_latest_date.strftime("%Y년 %m월 %d일") if pd.notna(global_latest_date) else "확인 중"

latest_accounts_df = extract_latest_accounts(df_rap, df_isa, df_pen, df_irp, df_stock, df_fund)
active_accounts_df = (
    latest_accounts_df[~latest_accounts_df["해지여부"]].copy()
    if not latest_accounts_df.empty
    else pd.DataFrame()
)

total_aum = float(active_accounts_df["평가금액"].sum()) if not active_accounts_df.empty else 0.0
total_aum_prin = float(active_accounts_df["투자원금"].sum()) if not active_accounts_df.empty else 0.0
total_aum_profit = total_aum - total_aum_prin
total_aum_ret = calc_net_return(total_aum, total_aum_prin)
total_client_cnt = int(active_accounts_df["고객명"].nunique()) if not active_accounts_df.empty else 0
total_active_acc_cnt = len(active_accounts_df)

# 좌측 사이드바용 자산군별 수익률 (연금저축·IRP / 국내 랩어카운트 / 미국 랩어카운트)
if not active_accounts_df.empty:
    pen_irp_active_df = active_accounts_df[active_accounts_df["자산군"].isin(["연금저축", "IRP"])]
    pen_sidebar_ret = (
        calc_net_return(float(pen_irp_active_df["평가금액"].sum()), float(pen_irp_active_df["투자원금"].sum()))
        if not pen_irp_active_df.empty
        else None
    )
else:
    pen_sidebar_ret = None

kr_rap_ret, us_rap_ret = None, None
if not df_rap.empty and "계좌명" in df_rap.columns:
    rap_latest_all = df_rap.sort_values("날짜").groupby(["고객명", "계좌명"]).tail(1).copy()
    rap_latest_sb = (
        rap_latest_all[rap_latest_all["비고"].astype(str).str.strip() != "해지"].copy()
        if "비고" in rap_latest_all.columns
        else rap_latest_all.copy()
    )
    if not rap_latest_sb.empty:
        def _rap_weighted_ret(sub_df):
            if sub_df.empty:
                return None
            eval_sum = float(sub_df["평가자산"].sum()) if "평가자산" in sub_df.columns else 0.0
            base_col = "총투자금" if ("총투자금" in sub_df.columns and float(sub_df["총투자금"].sum()) > 0) else "투자원금"
            base_sum = float(sub_df[base_col].sum()) if base_col in sub_df.columns else 0.0
            return calc_net_return(eval_sum, base_sum) if base_sum > 0 else None

        kr_rows = rap_latest_sb[rap_latest_sb["계좌명"].astype(str).str.contains("국내", na=False)]
        us_rows = rap_latest_sb[rap_latest_sb["계좌명"].astype(str).str.contains("미국", na=False)]
        kr_rap_ret = _rap_weighted_ret(kr_rows)
        us_rap_ret = _rap_weighted_ret(us_rows)


def _sidebar_ret_html(val):
    if val is None:
        return '<span style="color:#94A3B8 !important; font-weight:700;">-</span>'
    color = "#FF8A80" if val >= 0 else "#82B1FF"
    return f'<span style="color:{color} !important; font-weight:800;">{fmt_signed_pct(val)}</span>'


# ==========================================
# 사이드바: 전문가 제어 패널
# ==========================================
with st.sidebar:
    render_html("""
        <div style="padding: 6px 0 14px 0; border-bottom: 1px solid rgba(255,255,255,0.14); margin-bottom: 16px;">
            <div style="font-size:11px; letter-spacing:2px; color:#DFC080; font-weight:700;">전담 관리자 메뉴</div>
            <div style="font-size:20px; font-weight:800; color:#FFFFFF; margin-top:4px;">자산관리 제어 패널</div>
        </div>
        """)

    mask_enabled = st.toggle("고객명 가림 모드 (브리핑용)", value=True, help="고객과 화면을 함께 볼 때 성함을 가려 표시합니다.")

    if st.button("최신 자료 다시 불러오기"):
        st.cache_data.clear()
        st.rerun()

    render_html("<div style='height:12px;'></div>")

    render_html(f"""
        <div class="sidebar-stat">
            <div class="sidebar-stat-label">총 관리 금융자산</div>
            <div class="sidebar-stat-val">{fmt_krw(total_aum)}</div>
        </div>
        <div class="sidebar-stat">
            <div class="sidebar-stat-label" style="margin-bottom:8px;">주요 운용 수익률 현황</div>
            <div style="display:flex; justify-content:space-between; align-items:center; padding:5px 0; border-bottom:1px solid rgba(255,255,255,0.08); font-size:13.5px;">
                <span style="color:#CBD5E1 !important;">연금저축 · IRP</span>
                {_sidebar_ret_html(pen_sidebar_ret)}
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; padding:5px 0; border-bottom:1px solid rgba(255,255,255,0.08); font-size:13.5px;">
                <span style="color:#CBD5E1 !important;">국내 랩어카운트</span>
                {_sidebar_ret_html(kr_rap_ret)}
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; padding:5px 0 2px 0; font-size:13.5px;">
                <span style="color:#CBD5E1 !important;">미국 랩어카운트</span>
                {_sidebar_ret_html(us_rap_ret)}
            </div>
        </div>
        <div class="sidebar-stat">
            <div class="sidebar-stat-label">관리 고객 / 운용 계좌</div>
            <div class="sidebar-stat-val">{total_client_cnt}명 / {total_active_acc_cnt}계좌</div>
        </div>
        <div class="sidebar-stat">
            <div class="sidebar-stat-label">최신 자료 기준일</div>
            <div class="sidebar-stat-val" style="font-size:14.5px;">{latest_date_display}</div>
        </div>
        """)

    render_html("""
        <div style="margin-top:18px; font-size:11.5px; color:#94A3B8; line-height:1.6;">
            • 수익률 기준: 실제 원금 대비 순수익률<br>
            • 해지 계좌는 총자산 합산에서 자동 제외<br>
            • 구글 표 문서와 1분 단위로 자동 연동
        </div>
        """)

# ==========================================
# 상단 브랜드 헤더 & 증시 티커 바
# ==========================================
render_html(f"""
    <div class="pb-hero">
        <div>
            <div class="pb-hero-sub">전담 자산관리 종합 보고서</div>
            <div class="pb-hero-title">프라이빗 종합 자산관리 현황판</div>
            <div class="pb-hero-desc">랩어카운트 · ISA계좌 · 연금저축 · IRP · 주식계좌 · 펀드계좌 통합 분석 보고서</div>
        </div>
        <div class="pb-hero-badge">
            <div class="pb-hero-badge-label">최신 자료 기준일</div>
            <div class="pb-hero-badge-val">{latest_date_display}</div>
        </div>
    </div>
    """)

if all(d.empty for d in all_loaded_dfs):
    st.error("구글 표 문서에서 자료를 불러오지 못했습니다. 문서 공유 설정을 '링크가 있는 모든 사용자'로 확인해 주세요.")

market_list = get_market_indices()
market_html = '<div class="market-grid">'
for region, m_name, m_val, m_pct in market_list:
    if m_pct > 0:
        d_cls, arrow = "market-delta-up", "▲"
    elif m_pct < 0:
        d_cls, arrow = "market-delta-down", "▼"
    else:
        d_cls, arrow = "market-delta-flat", "-"
    val_text = f"{m_val:,.2f}" if m_val > 0 else "조회 대기"
    pct_text = f"{arrow} {abs(m_pct):.2f}%" if m_val > 0 else "-"
    market_html += f"""
    <div class="market-card">
        <div>
            <div class="market-region">{region} 주요 지수</div>
            <div class="market-name">{m_name}</div>
        </div>
        <div>
            <div class="market-val">{val_text}</div>
            <div class="{d_cls}">{pct_text}</div>
        </div>
    </div>
    """
market_html += "</div>"
render_html(market_html)

# ==========================================
# 메인 5개 전문 탭
# ==========================================
tabs = st.tabs(
    [
        "개별 고객 종합 브리핑",
        "전체 고객 자산 총괄",
        "랩어카운트 성과 분석",
        "본사 대표계좌 운용성과",
        "유안타 펀드 라인업",
    ]
)

# ------------------------------------------
# 탭 1: 개별 고객 종합 브리핑
# ------------------------------------------
with tabs[0]:
    all_clients = set()
    for _df in all_loaded_dfs:
        if not _df.empty and "고객명" in _df.columns:
            all_clients.update(_df["고객명"].dropna().unique())
    client_list = sorted(list(all_clients))

    sel_col1, sel_col2 = st.columns([2.2, 1.8])
    with sel_col1:
        selected_client = st.selectbox(
            "조회할 고객을 선택하세요",
            ["--- 고객을 선택하세요 ---"] + client_list,
            label_visibility="visible",
        )

    if selected_client != "--- 고객을 선택하세요 ---":
        client = selected_client
        display_name = mask_name(client, mask_enabled)

        c_rap = df_rap[df_rap["고객명"] == client].sort_values("날짜") if not df_rap.empty else pd.DataFrame()
        c_isa = df_isa[df_isa["고객명"] == client].sort_values("날짜") if not df_isa.empty else pd.DataFrame()
        c_pen = df_pen[df_pen["고객명"] == client].sort_values("날짜") if not df_pen.empty else pd.DataFrame()
        c_irp = df_irp[df_irp["고객명"] == client].sort_values("날짜") if not df_irp.empty else pd.DataFrame()
        c_stock = df_stock[df_stock["고객명"] == client].sort_values("날짜") if not df_stock.empty else pd.DataFrame()
        c_fund = df_fund[df_fund["고객명"] == client].sort_values("날짜") if not df_fund.empty else pd.DataFrame()

        c_all_latest = (
            latest_accounts_df[latest_accounts_df["고객명"] == client].copy()
            if not latest_accounts_df.empty
            else pd.DataFrame()
        )
        c_active = c_all_latest[~c_all_latest["해지여부"]].copy() if not c_all_latest.empty else pd.DataFrame()
        c_terminated = c_all_latest[c_all_latest["해지여부"]].copy() if not c_all_latest.empty else pd.DataFrame()

        total_asset = float(c_active["평가금액"].sum()) if not c_active.empty else 0.0
        total_prin = float(c_active["투자원금"].sum()) if not c_active.empty else 0.0
        total_profit = total_asset - total_prin
        total_ret = calc_net_return(total_asset, total_prin)

        pen_tax_paid = float(c_active[c_active["자산군"] == "연금저축"]["올해납입액"].sum()) if not c_active.empty else 0.0
        irp_tax_paid = float(c_active[c_active["자산군"] == "IRP"]["올해납입액"].sum()) if not c_active.empty else 0.0
        total_tax_all = pen_tax_paid + irp_tax_paid

        with sel_col2:
            active_cats = c_active["자산군"].unique().tolist() if not c_active.empty else []
            badges_html = "".join(
                f'<span class="cat-badge {CAT_BADGE_CLASS.get(cat, "cat-rap")}" style="margin-right:6px;">{cat}</span>'
                for cat in active_cats
            )
            render_html(f"""
                <div style="padding-top:28px; text-align:right;">
                    <span style="font-size:13px; color:#64748B; margin-right:8px;">보유 자산군 ({len(c_active)}계좌)</span>
                    {badges_html if badges_html else '<span class="cat-badge cat-term">운용 계좌 없음</span>'}
                </div>
                """)

        render_html(f'<div class="pb-section-title">{html.escape(display_name)} 고객님 종합 자산 브리핑</div>')

        # 핵심 KPI 4종
        render_kpi_cards(
            [
                ("총 운용 금융자산", fmt_krw(total_asset), f"운용 계좌 {len(c_active)}건 합계", "accent-navy", ""),
                ("총 투자원금", fmt_krw(total_prin), "해지 계좌 제외 실납입 기준", "accent-gold", ""),
                ("총 평가손익", fmt_signed_krw(total_profit), "총 평가자산 - 총 투자원금", "accent-red" if total_profit >= 0 else "accent-blue", kpi_value_class(total_profit)),
                ("종합 수익률", fmt_signed_pct(total_ret), "가중평균 순수익률", "accent-red" if total_ret >= 0 else "accent-blue", kpi_value_class(total_ret)),
            ]
        )

        # 세액공제 진단 카드
        tax_limit = 9_000_000
        tax_remain = max(tax_limit - total_tax_all, 0)
        tax_ratio = min((total_tax_all / tax_limit) * 100.0, 100.0)
        eligible_pen = min(pen_tax_paid, 6_000_000)
        eligible_total = min(eligible_pen + irp_tax_paid, tax_limit)
        est_refund_165 = eligible_total * 0.165
        est_refund_132 = eligible_total * 0.132

        render_html(f"""
            <div class="tax-box">
                <div class="tax-header">
                    <div class="tax-title">올해 연금저축 · IRP 세액공제 납입 진단 (합산 한도 900만 원)</div>
                    <div class="tax-amount">{fmt_krw(total_tax_all)} / 9,000,000원 ({tax_ratio:.1f}%)</div>
                </div>
                <div class="tax-bar-bg">
                    <div class="tax-bar-fill" style="width:{tax_ratio:.1f}%;"></div>
                </div>
                <div class="tax-meta">
                    <span>연금저축 납입: <b>{fmt_krw(pen_tax_paid)}</b> · IRP 납입: <b>{fmt_krw(irp_tax_paid)}</b></span>
                    <span>잔여 공제한도: <b style="color:#0F2537;">{fmt_krw(tax_remain)}</b> · 예상 환급액: <b>{fmt_krw(est_refund_132)} ~ {fmt_krw(est_refund_165)}</b> (13.2%~16.5%)</span>
                </div>
            </div>
            """)

        if not c_terminated.empty:
            term_names = ", ".join(c_terminated["계좌명"].astype(str).tolist())
            st.warning(f"해지된 계좌({term_names})는 위 총자산 합산에서 자동으로 제외되었습니다.")

        # 자산 배분 차트 + 세부 운용 현황표
        col_chart, col_detail = st.columns([1.0, 1.45])

        with col_chart:
            render_html('<div class="pb-section-title">포트폴리오 자산 배분</div>')
            if not c_active.empty:
                pie_df = (
                    c_active.groupby("자산군", as_index=False)["평가금액"]
                    .sum()
                    .query("평가금액 > 0")
                    .sort_values("평가금액", ascending=False)
                )
                if not pie_df.empty:
                    fig_pie = px.pie(
                        pie_df,
                        values="평가금액",
                        names="자산군",
                        hole=0.58,
                        color="자산군",
                        color_discrete_map=ASSET_COLORS,
                    )
                    fig_pie.update_traces(
                        textposition="inside" if len(pie_df) == 1 else "outside",
                        textinfo="label+percent",
                        textfont_size=13,
                        hovertemplate="<b>%{label}</b><br>평가금액: %{value:,.0f}원<br>비중: %{percent}<extra></extra>",
                    )
                    fig_pie.update_layout(
                        showlegend=False,
                        height=380,
                        paper_bgcolor="#FFFFFF",
                        margin=dict(t=28, b=28, l=28, r=28),
                        annotations=[
                            dict(
                                text=f"<span style='font-size:12px;color:#64748B;'>총 평가자산</span><br><b>{total_asset/10000:,.0f}만 원</b>",
                                x=0.5,
                                y=0.5,
                                font_size=15,
                                showarrow=False,
                            )
                        ],
                    )
                    st.plotly_chart(fig_pie, width="stretch")
                else:
                    st.info("표시할 평가자산이 없습니다.")
            else:
                st.info("운용 중인 계좌가 없습니다.")

        with col_detail:
            render_html('<div class="pb-section-title">자산별 세부 운용 현황</div>')
            if not c_active.empty:
                table_html = """
                <div class="pb-table-wrap">
                <table class="pb-table">
                    <thead>
                        <tr>
                            <th>구분</th>
                            <th>계좌명</th>
                            <th>투자원금</th>
                            <th>현재평가액</th>
                            <th>평가손익</th>
                            <th>수익률</th>
                            <th>비중</th>
                        </tr>
                    </thead>
                    <tbody>
                """
                for _, r in c_active.sort_values("평가금액", ascending=False).iterrows():
                    cat = str(r["자산군"])
                    b_cls = CAT_BADGE_CLASS.get(cat, "cat-rap")
                    d_cls = delta_class(r["평가손익"])
                    weight = (r["평가금액"] / total_asset * 100.0) if total_asset > 0 else 0.0
                    table_html += f"""
                    <tr>
                        <td class="center"><span class="cat-badge {b_cls}">{html.escape(cat)}</span></td>
                        <td class="left"><b>{html.escape(str(r['계좌명']))}</b></td>
                        <td>{r['투자원금']:,.0f}원</td>
                        <td><b>{r['평가금액']:,.0f}원</b></td>
                        <td class="{d_cls}">{fmt_signed_krw(r['평가손익'])}</td>
                        <td class="{d_cls}">{fmt_signed_pct(r['수익률(%)'])}</td>
                        <td>{weight:.1f}%</td>
                    </tr>
                    """
                tot_cls = delta_class(total_profit)
                table_html += f"""
                    <tr class="total-row">
                        <td colspan="2" class="center">총 합계</td>
                        <td>{total_prin:,.0f}원</td>
                        <td>{total_asset:,.0f}원</td>
                        <td class="{tot_cls}">{fmt_signed_krw(total_profit)}</td>
                        <td class="{tot_cls}">{fmt_signed_pct(total_ret)}</td>
                        <td>100.0%</td>
                    </tr>
                    </tbody>
                </table>
                </div>
                """
                render_html(table_html)
            else:
                st.info("세부 운용 현황이 없습니다.")

        render_html("<div style='height:18px;'></div>")

        # 고객 총자산 성장 추이 (평가액 vs 투자원금)
        tr_head1, tr_head2 = st.columns([2.5, 1])
        with tr_head1:
            render_html('<div class="pb-section-title">총자산 성장 추이 (평가금액 vs 투자원금)</div>')
        with tr_head2:
            period_opt = st.radio(
                "조회 기간",
                ["전체", "최근 6개월", "최근 3개월"],
                horizontal=True,
                label_visibility="collapsed",
            )

        dfs_to_merge = []
        hist_sources = [
            (c_rap, "평가자산", "투자원금", "랩"),
            (c_isa, "평가금액", "투자원금", "ISA"),
            (c_pen, "평가금액", "납입원금", "연금저축"),
            (c_irp, "평가금액", "납입원금", "IRP"),
            (c_stock, "평가금액", "투자원금", "주식"),
            (c_fund, "평가금액", "투자원금", "펀드"),
        ]
        for sub_df, e_col, p_col, prefix in hist_sources:
            h_df = get_clean_history(sub_df, e_col, p_col)
            if not h_df.empty:
                h_df.rename(
                    columns={f"{e_col}_sum": f"{prefix}_평가", f"{p_col}_sum": f"{prefix}_원금"},
                    inplace=True,
                )
                dfs_to_merge.append(h_df)

        if dfs_to_merge:
            merged = reduce(lambda l, r: pd.merge(l, r, on=["날짜"], how="outer"), dfs_to_merge)
            merged = merged.sort_values("날짜").ffill().fillna(0)

            eval_cols = [c for c in merged.columns if "_평가" in c]
            prin_cols = [c for c in merged.columns if "_원금" in c]
            merged["총자산_평가"] = merged[eval_cols].sum(axis=1)
            merged["총자산_원금"] = merged[prin_cols].sum(axis=1)
            merged["평가손익"] = merged["총자산_평가"] - merged["총자산_원금"]
            merged["수익률(%)"] = merged.apply(
                lambda r: calc_net_return(r["총자산_평가"], r["총자산_원금"]), axis=1
            )

            max_dt = merged["날짜"].max()
            if period_opt == "최근 6개월":
                merged_view = merged[merged["날짜"] >= (max_dt - pd.DateOffset(months=6))]
            elif period_opt == "최근 3개월":
                merged_view = merged[merged["날짜"] >= (max_dt - pd.DateOffset(months=3))]
            else:
                merged_view = merged

            fig_trend = go.Figure()
            fig_trend.add_trace(
                go.Scatter(
                    x=merged_view["날짜"],
                    y=merged_view["총자산_평가"],
                    mode="lines+markers",
                    name="총 평가금액",
                    line=dict(color="#0F2537", width=3),
                    marker=dict(size=6, color="#C5A059", line=dict(color="#0F2537", width=1.5)),
                    fill="tozeroy",
                    fillcolor="rgba(15, 37, 55, 0.08)",
                    customdata=merged_view[["총자산_원금", "평가손익", "수익률(%)"]],
                    hovertemplate=(
                        "<b>%{x|%Y년 %m월 %d일}</b><br>"
                        "총 평가금액: <b>%{y:,.0f}원</b><br>"
                        "총 투자원금: %{customdata[0]:,.0f}원<br>"
                        "평가손익: %{customdata[1]:+,.0f}원 (%{customdata[2]:+.2f}%)<extra></extra>"
                    ),
                )
            )
            fig_trend.add_trace(
                go.Scatter(
                    x=merged_view["날짜"],
                    y=merged_view["총자산_원금"],
                    mode="lines",
                    name="총 투자원금",
                    line=dict(color="#94A3B8", width=2, dash="dash"),
                    hoverinfo="skip",
                )
            )
            style_plotly_layout(fig_trend, height=390, y_title="금액 (원)")
            fig_trend.update_xaxes(tickformat="%y년 %m월")
            st.plotly_chart(fig_trend, width="stretch")
        else:
            st.info("자산 성장 추이를 그릴 과거 날짜 기록이 아직 충분하지 않습니다.")

        render_html("<div style='height:12px;'></div>")
        render_html('<div class="pb-section-title">계좌별 세부 운용 내역</div>')

        sub_tabs = st.tabs(
            [
                "랩어카운트 상세",
                "ISA계좌 상세",
                "연금저축 상세",
                "IRP 상세",
                "주식계좌 상세",
                "펀드계좌 상세",
            ]
        )

        with sub_tabs[0]:
            render_account_detail_section(
                c_rap, "랩어카운트", "평가자산", "투자원금", "#164E87", "랩어카운트 보유 내역이 없습니다.", is_rap=True
            )
        with sub_tabs[1]:
            render_account_detail_section(
                c_isa, "ISA계좌", "평가금액", "투자원금", "#6B3FA0", "ISA계좌 보유 내역이 없습니다."
            )
        with sub_tabs[2]:
            render_account_detail_section(
                c_pen, "연금저축", "평가금액", "납입원금", "#1A7443", "연금저축 보유 내역이 없습니다."
            )
        with sub_tabs[3]:
            render_account_detail_section(
                c_irp, "IRP", "평가금액", "납입원금", "#0F6B5E", "IRP 보유 내역이 없습니다."
            )
        with sub_tabs[4]:
            render_account_detail_section(
                c_stock, "주식계좌", "평가금액", "투자원금", "#C2590E", "주식계좌 보유 내역이 없습니다.", show_stock_seq=True
            )
        with sub_tabs[5]:
            render_account_detail_section(
                c_fund, "펀드계좌", "평가금액", "투자원금", "#C59B1B", "펀드계좌 보유 내역이 없습니다."
            )
    else:
        st.info("위 선택 창에서 조회할 고객님을 선택하면 종합 자산 브리핑과 계좌별 세부 분석이 표시됩니다.")

# ------------------------------------------
# 탭 2: 전체 고객 자산 총괄 (어드바이저 전용)
# ------------------------------------------
with tabs[1]:
    render_html('<div class="pb-section-title">전체 관리자산 총괄 현황</div>')

    if not active_accounts_df.empty:
        render_kpi_cards(
            [
                ("총 관리 금융자산", fmt_krw(total_aum), f"관리 고객 {total_client_cnt}명 · 운용 계좌 {total_active_acc_cnt}건", "accent-navy", ""),
                ("총 투자원금 합계", fmt_krw(total_aum_prin), "전체 활성 계좌 원금 합계", "accent-gold", ""),
                ("총 평가손익 합계", fmt_signed_krw(total_aum_profit), "전체 고객 누적 평가손익", "accent-red" if total_aum_profit >= 0 else "accent-blue", kpi_value_class(total_aum_profit)),
                ("가중평균 수익률", fmt_signed_pct(total_aum_ret), "전체 관리자산 기준 순수익률", "accent-red" if total_aum_ret >= 0 else "accent-blue", kpi_value_class(total_aum_ret)),
            ]
        )

        cat_summary = (
            active_accounts_df.groupby("자산군", as_index=False)
            .agg(계좌수=("계좌명", "count"), 투자원금=("투자원금", "sum"), 평가금액=("평가금액", "sum"))
            .sort_values("평가금액", ascending=False)
        )
        cat_summary["평가손익"] = cat_summary["평가금액"] - cat_summary["투자원금"]
        cat_summary["수익률(%)"] = cat_summary.apply(
            lambda r: round(calc_net_return(r["평가금액"], r["투자원금"]), 2), axis=1
        )
        cat_summary["비중(%)"] = (cat_summary["평가금액"] / total_aum * 100.0).round(1) if total_aum > 0 else 0.0

        ov1, ov2 = st.columns([1.0, 1.35])
        with ov1:
            fig_all_pie = px.pie(
                cat_summary,
                values="평가금액",
                names="자산군",
                hole=0.56,
                color="자산군",
                color_discrete_map=ASSET_COLORS,
                title="자산군별 관리자산 비중",
            )
            fig_all_pie.update_traces(
                textposition="outside",
                textinfo="label+percent",
                hovertemplate="<b>%{label}</b><br>평가금액: %{value:,.0f}원<br>비중: %{percent}<extra></extra>",
            )
            fig_all_pie.update_layout(
                showlegend=False,
                height=370,
                paper_bgcolor="#FFFFFF",
                margin=dict(t=46, b=24, l=24, r=24),
            )
            st.plotly_chart(fig_all_pie, width="stretch")

        with ov2:
            fig_cat_bar = go.Figure()
            fig_cat_bar.add_trace(
                go.Bar(
                    x=cat_summary["자산군"],
                    y=cat_summary["투자원금"],
                    name="투자원금",
                    marker_color="#CBD5E1",
                    hovertemplate="%{x}<br>투자원금: %{y:,.0f}원<extra></extra>",
                )
            )
            fig_cat_bar.add_trace(
                go.Bar(
                    x=cat_summary["자산군"],
                    y=cat_summary["평가금액"],
                    name="현재 평가금액",
                    marker_color="#0F2537",
                    hovertemplate="%{x}<br>평가금액: %{y:,.0f}원<extra></extra>",
                )
            )
            fig_cat_bar.update_layout(
                barmode="group",
                title=dict(text="자산군별 투자원금 vs 현재 평가금액", font=dict(size=15, color="#0F2537")),
            )
            style_plotly_layout(fig_cat_bar, height=370, y_title="금액 (원)")
            st.plotly_chart(fig_cat_bar, width="stretch")

        # 고객별 종합 현황 테이블
        render_html('<div class="pb-section-title">고객별 종합 자산 순위 및 세액공제 현황</div>')

        client_summary = (
            active_accounts_df.groupby("고객명", as_index=False)
            .agg(
                보유계좌수=("계좌명", "count"),
                투자원금=("투자원금", "sum"),
                평가금액=("평가금액", "sum"),
                올해연금납입=("올해납입액", "sum"),
            )
            .sort_values("평가금액", ascending=False)
        )
        client_summary["평가손익"] = client_summary["평가금액"] - client_summary["투자원금"]
        client_summary["수익률(%)"] = client_summary.apply(
            lambda r: round(calc_net_return(r["평가금액"], r["투자원금"]), 2), axis=1
        )
        client_summary["세액공제잔여"] = (9_000_000 - client_summary["올해연금납입"]).clip(lower=0)
        client_summary["표시고객명"] = client_summary["고객명"].apply(lambda n: mask_name(n, mask_enabled))

        cs_html = """
        <div class="pb-table-wrap">
        <table class="pb-table">
            <thead>
                <tr>
                    <th>순위</th>
                    <th>고객명</th>
                    <th>운용 계좌</th>
                    <th>총 투자원금</th>
                    <th>총 평가자산</th>
                    <th>평가손익</th>
                    <th>수익률</th>
                    <th>올해 연금·IRP 납입</th>
                    <th>세액공제 잔여한도</th>
                </tr>
            </thead>
            <tbody>
        """
        for idx, (_, r) in enumerate(client_summary.iterrows(), start=1):
            d_cls = delta_class(r["평가손익"])
            rem_style = "color:#D93025; font-weight:700;" if (r["올해연금납입"] > 0 and r["세액공제잔여"] > 0) else "color:#64748B;"
            cs_html += f"""
            <tr>
                <td class="center"><b>{idx}</b></td>
                <td class="center"><b>{html.escape(str(r['표시고객명']))}</b></td>
                <td class="center">{int(r['보유계좌수'])}건</td>
                <td>{r['투자원금']:,.0f}원</td>
                <td><b>{r['평가금액']:,.0f}원</b></td>
                <td class="{d_cls}">{fmt_signed_krw(r['평가손익'])}</td>
                <td class="{d_cls}">{fmt_signed_pct(r['수익률(%)'])}</td>
                <td>{r['올해연금납입']:,.0f}원</td>
                <td style="{rem_style}">{r['세액공제잔여']:,.0f}원</td>
            </tr>
            """
        cs_html += "</tbody></table></div>"
        render_html(cs_html)

        # 연말 세액공제 상담 포인트 (연금/IRP 보유 고객 중 한도 미달자)
        pension_holders = set(
            active_accounts_df[active_accounts_df["자산군"].isin(["연금저축", "IRP"])]["고객명"].unique()
        )
        under_limit = client_summary[
            client_summary["고객명"].isin(pension_holders) & (client_summary["세액공제잔여"] > 0)
        ].sort_values("세액공제잔여", ascending=False)

        if not under_limit.empty:
            render_html("<div style='height:18px;'></div>")
            render_html('<div class="pb-section-title">세액공제 한도(900만 원) 추가 납입 안내 대상 고객</div>')
            ul_cols = st.columns(min(len(under_limit), 4))
            for i, (_, r) in enumerate(under_limit.iterrows()):
                with ul_cols[i % len(ul_cols)]:
                    render_html(f"""
                        <div class="pb-card" style="padding:14px 16px; border-left:4px solid #C5A059;">
                            <div style="font-size:15px; font-weight:800; color:#0F2537;">{html.escape(str(r['표시고객명']))} 고객님</div>
                            <div style="font-size:12.5px; color:#64748B; margin-top:4px;">올해 납입: {fmt_krw(r['올해연금납입'])}</div>
                            <div style="font-size:14px; font-weight:800; color:#D93025; margin-top:6px;">잔여 한도: {fmt_krw(r['세액공제잔여'])}</div>
                        </div>
                        """)
    else:
        st.info("집계할 운용 계좌 데이터가 없습니다.")

# ------------------------------------------
# 탭 3: 랩어카운트 성과 분석
# ------------------------------------------
with tabs[2]:
    render_html('<div class="pb-section-title">가입 연도 및 투자 전략별 랩어카운트 평균 수익률</div>')

    if not df_rap.empty and "수익률(%)" in df_rap.columns:
        latest_all_rap = df_rap.sort_values("날짜").groupby(["고객명", "계좌명"]).tail(1).copy()
        latest_rap = (
            latest_all_rap[latest_all_rap["비고"].astype(str).str.strip() != "해지"].copy()
            if "비고" in latest_all_rap.columns
            else latest_all_rap.copy()
        )
        if not latest_rap.empty and "투자시작일" in latest_rap.columns:
            latest_rap["가입연도"] = latest_rap["투자시작일"].astype(str).str.strip().str[:4] + "년"

            rap_eval_sum = float(latest_rap["평가자산"].sum()) if "평가자산" in latest_rap.columns else 0.0
            rap_prin_sum = float(latest_rap["투자원금"].sum()) if "투자원금" in latest_rap.columns else 0.0
            rap_avg_tot = float(latest_rap["수익률(%)"].mean())
            rap_avg_prin = float(latest_rap["원금대비수익률(%)"].mean()) if "원금대비수익률(%)" in latest_rap.columns else rap_avg_tot

            render_kpi_cards(
                [
                    ("운용 중 랩 계좌", f"{len(latest_rap)}계좌", f"보유 고객 {latest_rap['고객명'].nunique()}명", "accent-navy", ""),
                    ("랩 총 평가자산", fmt_krw(rap_eval_sum), f"총 투자원금 {fmt_krw(rap_prin_sum)}", "accent-gold", ""),
                    ("평균 원금대비 수익률", fmt_signed_pct(rap_avg_prin), "운용 계좌 단순 평균", "accent-red" if rap_avg_prin >= 0 else "accent-blue", kpi_value_class(rap_avg_prin)),
                    ("평균 누적 총 수익률", fmt_signed_pct(rap_avg_tot), "정산수익금 포함 평균", "accent-red" if rap_avg_tot >= 0 else "accent-blue", kpi_value_class(rap_avg_tot)),
                ]
            )

            agg_dict = {"계좌수": ("고객명", "count"), "수익률(%)": ("수익률(%)", "mean")}
            if "원금대비수익률(%)" in latest_rap.columns:
                agg_dict["원금대비수익률(%)"] = ("원금대비수익률(%)", "mean")

            yearly_avg = latest_rap.groupby(["가입연도", "계좌명"], as_index=False).agg(**agg_dict).round(2)

            fig_bar = px.bar(
                yearly_avg,
                x="가입연도",
                y="수익률(%)",
                color="계좌명",
                barmode="group",
                text="수익률(%)",
                color_discrete_map={"미국투자": "#0F2537", "국내투자": "#C5A059"},
                title="가입 연도별 랩어카운트 평균 누적 수익률 (%)",
            )
            fig_bar.update_traces(texttemplate="%{text:+.2f}%", textposition="outside")
            style_plotly_layout(fig_bar, height=420, y_title="평균 수익률 (%)")
            st.plotly_chart(fig_bar, width="stretch")

            render_html('<div class="pb-section-title">전략별 상세 수익률 비교 (미국투자 vs 국내투자)</div>')

            us_df = yearly_avg[yearly_avg["계좌명"].str.contains("미국")].copy()
            kr_df = yearly_avg[yearly_avg["계좌명"].str.contains("국내")].copy()

            col_us, col_kr = st.columns(2)

            for col_box, title_txt, sub_df in [
                (col_us, "미국투자 평균 수익률", us_df),
                (col_kr, "국내투자 평균 수익률", kr_df),
            ]:
                with col_box:
                    st.markdown(f"**{title_txt}**")
                    if not sub_df.empty:
                        tbl = """
                        <div class="pb-table-wrap">
                        <table class="pb-table">
                            <thead>
                                <tr>
                                    <th>가입연도</th>
                                    <th>계좌 수</th>
                                    <th>원금대비 수익률</th>
                                    <th>누적 총 수익률</th>
                                </tr>
                            </thead>
                            <tbody>
                        """
                        for _, row in sub_df.iterrows():
                            v1 = float(row.get("원금대비수익률(%)", row["수익률(%)"]))
                            v2 = float(row["수익률(%)"])
                            tbl += f"""
                            <tr>
                                <td class="center"><b>{row['가입연도']}</b></td>
                                <td class="center">{int(row['계좌수'])}건</td>
                                <td class="{delta_class(v1)}">{fmt_signed_pct(v1)}</td>
                                <td class="{delta_class(v2)}" style="font-size:15.5px;">{fmt_signed_pct(v2)}</td>
                            </tr>
                            """
                        tbl += "</tbody></table></div>"
                        render_html(tbl)
                    else:
                        st.info(f"{title_txt} 자료가 없습니다.")
        else:
            st.info("운용 중인 랩어카운트 또는 투자시작일 자료가 없습니다.")
    else:
        st.info("분석 가능한 랩어카운트 데이터가 없습니다.")

# ------------------------------------------
# 탭 4: 본사 대표계좌 운용성과
# ------------------------------------------
with tabs[3]:
    render_html('<div class="pb-section-title">본사 대표계좌 운용성과 분석</div>')

    if not rep_df.empty and "기준일" in rep_df.columns:
        clean_rep_df = rep_df.dropna(subset=["기준일"]).copy()
        if not clean_rep_df.empty:
            rep_latest_dt = clean_rep_df["기준일"].max()
            rep_dt_str = rep_latest_dt.strftime("%Y년 %m월 %d일") if isinstance(rep_latest_dt, pd.Timestamp) else str(rep_latest_dt)

            st.markdown(f"**최근 업데이트 기준일:** {rep_dt_str}")

            latest_rep = clean_rep_df[clean_rep_df["기준일"] == rep_latest_dt].copy()
            sort_candidates = [c for c in ["1Y", "6M", "3M", "1M", "평가자산"] if c in latest_rep.columns]
            if sort_candidates:
                latest_rep = latest_rep.sort_values(sort_candidates[0], ascending=False, na_position="last")

            # 세련된 대표계좌 성과표
            rep_cols = [c for c in ["상품명", "1M", "3M", "6M", "1Y", "평가자산"] if c in latest_rep.columns]
            col_labels = {
                "상품명": "대표 상품명",
                "1M": "1개월 수익률",
                "3M": "3개월 수익률",
                "6M": "6개월 수익률",
                "1Y": "1년 수익률",
                "평가자산": "운용 규모(억원)",
            }

            rep_html = '<div class="pb-table-wrap"><table class="pb-table"><thead><tr>'
            for c in rep_cols:
                rep_html += f"<th>{col_labels.get(c, c)}</th>"
            rep_html += "</tr></thead><tbody>"

            for _, row in latest_rep.iterrows():
                rep_html += "<tr>"
                for c in rep_cols:
                    val = row.get(c)
                    if c == "상품명":
                        rep_html += f"<td class='left'><b>{html.escape(str(val))}</b></td>"
                    elif c in ["1M", "3M", "6M", "1Y"]:
                        if pd.notna(val):
                            rep_html += f"<td class='{delta_class(float(val))}'>{fmt_signed_pct(float(val))}</td>"
                        else:
                            rep_html += "<td class='num-flat'>-</td>"
                    else:
                        if pd.notna(val):
                            rep_html += f"<td>{float(val):,.1f}</td>"
                        else:
                            rep_html += "<td class='num-flat'>-</td>"
                rep_html += "</tr>"
            rep_html += "</tbody></table></div>"
            render_html(rep_html)

            render_html("<div style='height:22px;'></div>")
            render_html('<div class="pb-section-title">기간별 대표계좌 수익률 시계열 추이</div>')

            if len(clean_rep_df["기준일"].unique()) > 1:
                avail_metrics = [c for c in ["1Y", "6M", "3M", "1M"] if c in clean_rep_df.columns]
                metric_labels = {"1Y": "1년 수익률", "6M": "6개월 수익률", "3M": "3개월 수익률", "1M": "1개월 수익률"}
                all_products = sorted(clean_rep_df["상품명"].dropna().unique().tolist())

                f1, f2 = st.columns([1, 3])
                with f1:
                    chosen_metric = st.selectbox(
                        "비교 수익률 기간",
                        avail_metrics,
                        format_func=lambda k: metric_labels.get(k, k),
                    )
                with f2:
                    selected_products = st.multiselect(
                        "비교할 대표 상품 선택 (비워두면 전체 표시)",
                        options=all_products,
                        default=all_products[:8] if len(all_products) > 8 else all_products,
                    )

                plot_df = clean_rep_df.dropna(subset=[chosen_metric]).sort_values("기준일")
                if selected_products:
                    plot_df = plot_df[plot_df["상품명"].isin(selected_products)]

                if not plot_df.empty:
                    fig_rep = px.line(
                        plot_df,
                        x="기준일",
                        y=chosen_metric,
                        color="상품명",
                        markers=True,
                    )
                    fig_rep.update_traces(
                        line=dict(width=3),
                        hovertemplate="%{x|%Y-%m-%d}<br>%{fullData.name}: <b>%{y:+.2f}%</b><extra></extra>",
                    )
                    fig_rep.add_hline(y=0, line_dash="dash", line_color="#CBD5E1", line_width=1)
                    style_plotly_layout(fig_rep, height=580, y_title=f"{metric_labels.get(chosen_metric, chosen_metric)} (%)")
                    fig_rep.update_xaxes(tickformat="%y.%m.%d")
                    st.plotly_chart(fig_rep, width="stretch")
                else:
                    st.info("선택한 조건에 해당하는 추이 데이터가 없습니다.")
            else:
                st.info("과거 기준일 데이터가 더 누적되면 시계열 비교 그래프가 표시됩니다.")
        else:
            st.info("본사 대표계좌 자료를 불러오는 중이거나 아직 입력되지 않았습니다.")
    else:
        st.info("본사 대표계좌 자료를 불러오는 중이거나 아직 입력되지 않았습니다.")

# ------------------------------------------
# 탭 5: 유안타 펀드 라인업 (실시간 연동)
# ------------------------------------------
with tabs[4]:
    fl_h1, fl_h2 = st.columns([3.2, 1.0])
    with fl_h1:
        render_html('<div class="pb-section-title">유안타증권 실시간 펀드 라인업 검색</div>')
    with fl_h2:
        st.link_button(
            "유안타 공식 펀드찾기 열기",
            "https://www.myasset.com/myasset/mall/fund/fundFind/MA_0102001_P1.cmd",
            width="stretch",
        )

    # 1행 검색 조건 (키워드 · 정렬 · 페이지)
    s1, s2, s3 = st.columns([2.4, 1.2, 0.8])
    with s1:
        fund_keyword = st.text_input(
            "펀드명 · 운용사 검색",
            placeholder="예: 미국, 배당, 채권, 연금, 인디아, 삼성, 피델리티",
            key="yuanta_fund_kw",
        )
    with s2:
        sort_map = {
            "1년 수익률순": "12",
            "6개월 수익률순": "06",
            "3개월 수익률순": "03",
            "1개월 수익률순": "01",
            "펀드 규모순": "99",
        }
        selected_sort_label = st.selectbox("정렬 기준", list(sort_map.keys()), key="yuanta_fund_sort")
        selected_sort_code = sort_map[selected_sort_label]
    with s3:
        fund_page = st.number_input("페이지", min_value=1, max_value=30, value=1, step=1, key="yuanta_fund_page")

    # 2행 세부 필터 (가입구분 · 투자유형 · 위험등급 · 대표클래스)
    fc1, fc2, fc3, fc4 = st.columns([1.1, 1.1, 1.1, 0.9])
    with fc1:
        fnd_tp_map = {
            "전체": "",
            "일반펀드": "1",
            "연금펀드": "2",
            "비과세해외펀드": "8",
            "온라인전용": "ONLINE",
        }
        sel_fnd_tp_label = st.selectbox("가입 구분", list(fnd_tp_map.keys()), key="yuanta_fnd_tp")
        sel_fnd_tp = fnd_tp_map[sel_fnd_tp_label]
    with fc2:
        invst_tp_map = {
            "전체": "",
            "국내주식형": "20",
            "해외주식형": "60",
            "국내채권형": "10",
            "해외채권형": "50",
            "기타": "ETC",
        }
        sel_invst_label = st.selectbox("투자 유형", list(invst_tp_map.keys()), key="yuanta_invst_tp")
        sel_invst_code = invst_tp_map[sel_invst_label]
    with fc3:
        risk_map = {
            "전체": "",
            "매우높은위험": "01",
            "높은위험": "02",
            "보통위험": "03",
            "낮은위험": "04",
            "매우낮은위험": "05",
        }
        sel_risk_label = st.selectbox("위험 등급", list(risk_map.keys()), key="yuanta_risk_tp")
        sel_risk_code = risk_map[sel_risk_label]
    with fc4:
        render_html("<div style='height:28px;'></div>")
        rep_only = st.checkbox("대표클래스만 보기", value=True, key="yuanta_rep_only")

    server_fnd_tp = sel_fnd_tp if sel_fnd_tp in ("1", "2", "8") else ""
    server_invst_tp = sel_invst_code if sel_invst_code in ("10", "20", "50", "60") else ""

    with st.spinner("유안타증권 실시간 펀드 목록을 불러오는 중입니다..."):
        fund_df, fund_total_cnt, fund_err = fetch_yuanta_funds(
            keyword=fund_keyword,
            sort_code=selected_sort_code,
            page_idx=int(fund_page),
            page_size=40,
            fnd_tp=server_fnd_tp,
            invst_tp=server_invst_tp,
            risk_cd=sel_risk_code,
        )

        # 서버 측 필터 조합이 비어 돌아온 경우 기본 조회 후 클라이언트 필터로 안전하게 보완
        if fund_err is None and fund_df.empty and (server_fnd_tp or server_invst_tp or sel_risk_code):
            fund_df, fund_total_cnt, fund_err = fetch_yuanta_funds(
                keyword=fund_keyword,
                sort_code=selected_sort_code,
                page_idx=int(fund_page),
                page_size=40,
            )

    if fund_err is not None:
        st.warning(
            "유안타증권 실시간 펀드 서버에 일시적으로 연결하지 못했습니다. "
            "잠시 후 다시 시도하시거나 오른쪽 위 '유안타 공식 펀드찾기 열기' 단추를 이용해 주세요."
        )
        st.caption(f"연결 참고 정보: {fund_err}")
    elif fund_df.empty:
        st.info("검색 조건에 해당하는 펀드가 없습니다. 검색어나 필터 조건을 넓혀 다시 확인해 주세요.")
    else:
        view_df = fund_df.copy()

        # 클라이언트 측 정밀 보정 필터
        if rep_only and "대표여부" in view_df.columns:
            rep_filtered = view_df[view_df["대표여부"]]
            if not rep_filtered.empty:
                view_df = rep_filtered

        # 파생형 펀드 전체 자동 제외 (투자권유대행인 보수 대상 외 상품 제외)
        deriv_mask = (
            view_df["펀드명"].astype(str).str.contains("파생", na=False)
            | view_df["투자유형"].astype(str).str.contains("파생", na=False)
            | view_df["클래스구분"].astype(str).str.contains("파생", na=False)
        )
        excluded_deriv_cnt = int(deriv_mask.sum())
        view_df = view_df[~deriv_mask].copy()

        if sel_fnd_tp_label == "연금펀드":
            pen_mask = view_df["클래스구분"].str.contains("연금", na=False) | view_df["펀드명"].str.contains("연금", na=False)
            view_df = view_df[pen_mask]
        elif sel_fnd_tp_label == "온라인전용":
            view_df = view_df[view_df["온라인여부"]]
        elif sel_fnd_tp_label == "비과세해외펀드":
            ntax_f = view_df[view_df["비과세해외여부"]]
            if not ntax_f.empty:
                view_df = ntax_f

        if sel_invst_label != "전체":
            if sel_invst_label == "기타":
                known_types = ["국내주식형", "해외주식형", "국내채권형", "해외채권형"]
                view_df = view_df[~view_df["투자유형"].isin(known_types)]
            else:
                inv_f = view_df[view_df["투자유형"].str.contains(sel_invst_label.replace("형", ""), na=False)]
                if not inv_f.empty:
                    view_df = inv_f

        if sel_risk_label != "전체":
            rsk_f = view_df[view_df["위험등급"] == sel_risk_label]
            if not rsk_f.empty:
                view_df = rsk_f

        total_pages = max(1, math.ceil(fund_total_cnt / 40)) if fund_total_cnt > 0 else 1
        valid_1y = view_df["1년(%)"].dropna() if not view_df.empty else pd.Series(dtype=float)
        avg_1y = float(valid_1y.mean()) if not valid_1y.empty else 0.0
        best_1y_val = float(valid_1y.max()) if not valid_1y.empty else 0.0
        best_1y_name = "-"
        if not valid_1y.empty:
            best_row = view_df.loc[valid_1y.idxmax()]
            raw_best_name = str(best_row["펀드명"])
            best_1y_name = raw_best_name[:18] + ("..." if len(raw_best_name) > 18 else "")

        render_kpi_cards(
            [
                ("유안타 검색 결과", f"{fund_total_cnt:,}건" if fund_total_cnt else f"{len(view_df):,}건", f"전체 약 {total_pages}페이지 중 {int(fund_page)}페이지", "accent-navy", ""),
                ("현재 화면 표시", f"{len(view_df)}개 펀드", f"{'대표클래스' if rep_only else '전체 클래스'} · 파생형 {excluded_deriv_cnt}건 제외", "accent-gold", ""),
                ("목록 평균 1년 수익률", fmt_signed_pct(avg_1y) if not valid_1y.empty else "-", f"정렬: {selected_sort_label}", "accent-red" if avg_1y >= 0 else "accent-blue", kpi_value_class(avg_1y) if not valid_1y.empty else ""),
                ("목록 최고 1년 수익률", fmt_signed_pct(best_1y_val) if not valid_1y.empty else "-", best_1y_name, "accent-red" if best_1y_val >= 0 else "accent-blue", kpi_value_class(best_1y_val) if not valid_1y.empty else ""),
            ]
        )

        if view_df.empty:
            st.info("세부 필터 조건에 일치하는 펀드가 현재 페이지에 없습니다. 다른 페이지로 이동하거나 필터를 조정해 주세요.")
        else:
            def _fmt_opt_pct(v):
                if v is None or pd.isna(v):
                    return "<td class='num-flat'>-</td>"
                fv = float(v)
                return f"<td class='{delta_class(fv)}'>{fmt_signed_pct(fv)}</td>"

            def _risk_badge(r_name):
                if r_name == "매우높은위험":
                    return "<span class='cat-badge cat-term'>매우높은위험</span>"
                if r_name == "높은위험":
                    return "<span class='cat-badge cat-stock'>높은위험</span>"
                if r_name == "보통위험":
                    return "<span class='cat-badge cat-fund'>보통위험</span>"
                if r_name in ("낮은위험", "매우낮은위험"):
                    return f"<span class='cat-badge cat-pen'>{html.escape(r_name)}</span>"
                return f"<span class='cat-badge cat-rap'>{html.escape(r_name or '-')}</span>"

            fl_html = """
            <div class="pb-table-wrap">
            <table class="pb-table">
                <thead>
                    <tr>
                        <th>펀드명 / 운용사 · 클래스</th>
                        <th>유형</th>
                        <th>위험등급</th>
                        <th>기준가</th>
                        <th>1개월</th>
                        <th>3개월</th>
                        <th>6개월</th>
                        <th>1년</th>
                        <th>3년</th>
                        <th>총보수</th>
                        <th>규모(억)</th>
                        <th>상세</th>
                    </tr>
                </thead>
                <tbody>
            """
            for _, row in view_df.iterrows():
                fname = html.escape(str(row["펀드명"]))
                mng = html.escape(str(row["운용사"]))
                cls_nm = html.escape(str(row["클래스구분"]))
                itype = html.escape(str(row["투자유형"] or "-"))
                nav_str = f"{float(row['기준가']):,.2f}" if pd.notna(row["기준가"]) else "-"
                fee_str = f"{float(row['총보수(%)']):.2f}%" if pd.notna(row["총보수(%)"]) else "-"
                aum_str = f"{float(row['설정액(억)']):,.0f}" if pd.notna(row["설정액(억)"]) else "-"
                detail_url = html.escape(str(row["상세주소"]))

                fl_html += f"""
                <tr>
                    <td class="left" style="min-width:250px;">
                        <div style="font-weight:700; color:#0F2537; line-height:1.35;">{fname}</div>
                        <div style="font-size:11.5px; color:#64748B; margin-top:2px;">{mng} · {cls_nm}</div>
                    </td>
                    <td class="center"><span class="cat-badge cat-rap">{itype}</span></td>
                    <td class="center">{_risk_badge(str(row['위험등급']))}</td>
                    <td>{nav_str}</td>
                    {_fmt_opt_pct(row['1개월(%)'])}
                    {_fmt_opt_pct(row['3개월(%)'])}
                    {_fmt_opt_pct(row['6개월(%)'])}
                    {_fmt_opt_pct(row['1년(%)'])}
                    {_fmt_opt_pct(row['3년(%)'])}
                    <td>{fee_str}</td>
                    <td>{aum_str}</td>
                    <td class="center"><a href="{detail_url}" target="_blank" style="color:#0F2537; font-weight:700; text-decoration:none; border:1px solid #CBD5E1; padding:4px 8px; border-radius:6px; font-size:12px;">보기</a></td>
                </tr>
                """
            fl_html += "</tbody></table></div>"
            render_html(fl_html)

            # 최대 3개 펀드 성과 비교 섹션
            render_html("<div style='height:20px;'></div>")
            render_html('<div class="pb-section-title">선택 펀드 성과 비교 분석 (최대 3개)</div>')

            fund_choices = view_df["펀드명"].dropna().unique().tolist()
            selected_compare = st.multiselect(
                "비교할 펀드를 최대 3개까지 선택하세요",
                options=fund_choices,
                default=fund_choices[:3] if len(fund_choices) >= 3 else fund_choices,
                max_selections=3,
                key="yuanta_fund_compare",
            )

            if selected_compare:
                comp_df = view_df[view_df["펀드명"].isin(selected_compare)].drop_duplicates(subset=["펀드명"]).copy()
                period_cols = ["1개월(%)", "3개월(%)", "6개월(%)", "1년(%)", "2년(%)", "3년(%)"]
                melt_rows = []
                for _, crow in comp_df.iterrows():
                    short_nm = str(crow["펀드명"])
                    short_nm = short_nm[:22] + ("..." if len(short_nm) > 22 else "")
                    for pcol in period_cols:
                        if pd.notna(crow.get(pcol)):
                            melt_rows.append(
                                {
                                    "펀드명": short_nm,
                                    "기간": pcol.replace("(%)", ""),
                                    "수익률(%)": float(crow[pcol]),
                                }
                            )
                if melt_rows:
                    comp_plot_df = pd.DataFrame(melt_rows)
                    fig_comp = px.bar(
                        comp_plot_df,
                        x="기간",
                        y="수익률(%)",
                        color="펀드명",
                        barmode="group",
                        text="수익률(%)",
                        color_discrete_sequence=["#0F2537", "#C5A059", "#1A7443"],
                        title="선택 펀드 기간별 수익률 비교 (%)",
                    )
                    fig_comp.update_traces(texttemplate="%{text:+.1f}%", textposition="outside")
                    fig_comp.add_hline(y=0, line_dash="dash", line_color="#CBD5E1", line_width=1)
                    style_plotly_layout(fig_comp, height=390, y_title="수익률 (%)")
                    st.plotly_chart(fig_comp, width="stretch")

                # 핵심 제원 비교표
                cmp_html = """
                <div class="pb-table-wrap">
                <table class="pb-table">
                    <thead>
                        <tr>
                            <th>펀드명</th>
                            <th>운용사</th>
                            <th>설정일</th>
                            <th>규모(억)</th>
                            <th>총보수</th>
                            <th>선취수수료</th>
                            <th>설정 이후 누적</th>
                        </tr>
                    </thead>
                    <tbody>
                """
                for _, crow in comp_df.iterrows():
                    aum_s = f"{float(crow['설정액(억)']):,.0f}억" if pd.notna(crow["설정액(억)"]) else "-"
                    fee_s = f"{float(crow['총보수(%)']):.2f}%" if pd.notna(crow["총보수(%)"]) else "-"
                    front_s = f"{float(crow['선취수수료(%)']):.2f}%" if pd.notna(crow["선취수수료(%)"]) else "-"
                    cmp_html += f"""
                    <tr>
                        <td class="left"><b>{html.escape(str(crow['펀드명']))}</b></td>
                        <td class="center">{html.escape(str(crow['운용사']))}</td>
                        <td class="center">{html.escape(str(crow['설정일'] or '-'))}</td>
                        <td>{aum_s}</td>
                        <td>{fee_s}</td>
                        <td>{front_s}</td>
                        {_fmt_opt_pct(crow['설정후(%)'])}
                    </tr>
                    """
                cmp_html += "</tbody></table></div>"
                render_html(cmp_html)

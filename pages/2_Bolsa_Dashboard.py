import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import yfinance as yf
from datetime import datetime
import pytz

st.set_page_config(page_title="Dashboard Bursă", layout="wide", initial_sidebar_state="collapsed")

# --- CSS RESPONSIVE (ADAPTARE AUTOMATĂ LA ECRAN) ---
st.markdown("""
<style>
    .stApp {
        background-color: #0b0e14;
        color: #e6edf3;
    }
    .block-container {
        padding-top: 2.8rem !important;
        padding-bottom: 1rem !important;
        padding-left: 1rem !important;
        padding-right: 1rem !important;
        max-width: 100% !important;
    }
    .kpi-card {
        background-color: #131722;
        border: 1px solid #2a2e39;
        border-radius: 6px;
        padding: 8px 10px;
        height: 100%;
        display: flex;
        flex-direction: column;
        justify-content: center;
    }
    .kpi-label {
        font-size: clamp(9px, 0.75vw, 11px);
        color: #8b949e;
        text-transform: uppercase;
        font-weight: 700;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .kpi-value {
        font-size: clamp(14px, 1.35vw, 21px);
        font-weight: 800;
        color: #ffffff;
        white-space: nowrap;
    }
    .kpi-sub {
        font-size: clamp(10px, 0.8vw, 12px);
        font-weight: 700;
    }
    .kpi-green { color: #00e676; }
    .kpi-red { color: #ff5252; }
    .ticker-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 6px;
        height: 100%;
    }
    .ticker-box {
        background-color: #131722;
        border: 1px solid #2a2e39;
        border-radius: 6px;
        padding: 6px 8px;
        text-align: center;
    }
    .mini-stat {
        background-color: #131722;
        border: 1px solid #232734;
        border-radius: 5px;
        padding: 6px 8px;
        text-align: center;
    }
    .section-banner-green {
        background-color: #00b050;
        color: #000000;
        font-weight: 800;
        text-align: center;
        padding: 5px;
        border-radius: 4px;
        font-size: clamp(11px, 0.95vw, 14px);
        margin-bottom: 8px;
        text-transform: uppercase;
    }
    .crypto-card {
        background-color: #131722;
        border: 1px solid #232734;
        border-radius: 6px;
        padding: 7px 9px;
        margin-bottom: 4px;
    }
    @media (max-width: 900px) {
        .ticker-grid { grid-template-columns: repeat(2, 1fr); }
    }
</style>
""", unsafe_allow_html=True)

# --- DATE LIVE PRIN YAHOO FINANCE ---
@st.cache_data(ttl=120)
def get_live_quotes():
    tickers = ["BTC-USD", "ETH-USD", "QNT-USD", "XRP-USD", "SOL-USD", "^GSPC", "GC=F", "^VIX"]
    rez = {}
    try:
        data = yf.download(tickers, period="5d", interval="1h", progress=False, group_by="ticker")
        for t in tickers:
            df_t = data[t].dropna()
            if len(df_t) >= 2:
                last_p = float(df_t["Close"].iloc[-1])
                prev_p = float(df_t["Close"].iloc[-24]) if len(df_t) >= 24 else float(df_t["Close"].iloc[0])
                chg = ((last_p - prev_p) / prev_p) * 100
                spark = df_t["Close"].tail(24).tolist()
                rez[t] = {"price": last_p, "chg": chg, "spark": spark}
    except Exception:
        pass
    return rez

quotes = get_live_quotes()

def fmt_q(sym, dec=2, fallback_p=0.0, fallback_c=0.0):
    q = quotes.get(sym, {})
    p = q.get("price", fallback_p)
    c = q.get("chg", fallback_c)
    cls = "kpi-green" if c >= 0 else "kpi-red"
    arrow = "↑" if c >= 0 else "↓"
    return f"{p:,.{dec}f}", f'<span class="{cls}">{arrow} {c:+.2f}%</span>', q.get("spark", [1, 1.01, 0.99, 1.02])

# --- RÂNDUL 1: ANTET KPI & INDICI PIEȚE ---
col_h1, col_h2, col_h3, col_h4, col_h5 = st.columns([1.8, 2.2, 3.6, 1.5, 1.7])

with col_h1:
    st.markdown("""
    <div class="kpi-card">
        <div class="kpi-label">VALOARE PORTOFOLIU</div>
        <div class="kpi-value">20.655,87 €</div>
    </div>
    """, unsafe_allow_html=True)

with col_h2:
    st.markdown("""
    <div class="kpi-card">
        <div class="kpi-label">PROFIT TOTAL DE LA ÎNCEPUT</div>
        <div class="kpi-value"><span class="kpi-green">+16,60% • +2.990,14 €</span></div>
    </div>
    """, unsafe_allow_html=True)

with col_h3:
    btc_p, btc_c, _ = fmt_q("BTC-USD", 0, 70500, 0.5)
    sp_p, sp_c, _ = fmt_q("^GSPC", 2, 6850, -0.4)
    au_p, au_c, _ = fmt_q("GC=F", 1, 2920, 0.8)
    vix_p, vix_c, _ = fmt_q("^VIX", 2, 18.5, -1.2)
    st.markdown(f"""
    <div class="ticker-grid">
        <div class="ticker-box"><div class="kpi-label">BTC / USD</div><div class="kpi-value" style="font-size:15px;">{btc_p}</div><div class="kpi-sub">{btc_c}</div></div>
        <div class="ticker-box"><div class="kpi-label">S&P 500</div><div class="kpi-value" style="font-size:15px;">{sp_p}</div><div class="kpi-sub">{sp_c}</div></div>
        <div class="ticker-box"><div class="kpi-label">AUR (XAU)</div><div class="kpi-value" style="font-size:15px;">{au_p}</div><div class="kpi-sub">{au_c}</div></div>
        <div class="ticker-box"><div class="kpi-label">INDICE VIX</div><div class="kpi-value" style="font-size:15px;">{vix_p}</div><div class="kpi-sub">{vix_c}</div></div>
    </div>
    """, unsafe_allow_html=True)

with col_h4:
    st.markdown("""
    <div class="kpi-card">
        <div class="kpi-label">NUMERAR DISPONIBIL</div>
        <div class="kpi-value">5.911,87 €</div>
    </div>
    """, unsafe_allow_html=True)

with col_h5:
    madrid_tz = pytz.timezone("Europe/Madrid")
    now_madrid = datetime.now(madrid_tz).strftime("%H:%M:%S • %d/%m/%Y")
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">ACTUALIZARE (MADRID)</div>
        <div style="font-size:12px; color:#00e676; font-weight:700;">{now_madrid}</div>
        <div style="font-size:11px; color:#8b949e;">53 Poziții • Date Live</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

# --- RÂNDUL 2: REZUMAT PORTOFOLIU, STATUS BURSE & ALOCARE ---
c_mid1, c_mid2, c_mid3 = st.columns([2.6, 2.2, 2.6])

with c_mid1:
    st.markdown("<div style='font-size:13px; font-weight:700; margin-bottom:4px;'>Companiile din portofoliul meu <span style='background:#232734; padding:2px 6px; border-radius:4px;'>53</span></div>", unsafe_allow_html=True)
    b1, b2, b3, b4, b5 = st.columns(5)
    b1.button("TOATE", use_container_width=True)
    b2.button("ACȚIUNI", use_container_width=True)
    b3.button("ETF / ETC", use_container_width=True)
    b4.button("CRYPTO", use_container_width=True)
    b5.button("RSI ≤ 30", use_container_width=True)

    st.markdown("""
    <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:6px; margin-top:4px;">
        <div class="mini-stat"><div class="kpi-label">VALOARE PORTOFOLIU</div><div class="kpi-value" style="font-size:16px;">20.655,87 €</div></div>
        <div class="mini-stat"><div class="kpi-label">VARIAȚIE AZI</div><div class="kpi-value" style="font-size:16px; color:#ff5252;">-34,74 € (-0,17%)</div></div>
        <div class="mini-stat"><div class="kpi-label">CAPITAL INVESTIT</div><div class="kpi-value" style="font-size:16px;">17.797,20 €</div></div>
    </div>
    """, unsafe_allow_html=True)

with c_mid2:
    st.markdown("""
    <div class="kpi-card" style="text-align:center;">
        <div style="font-weight:800; font-size:14px;">🏛️ STATUS BURSE LIVE</div>
        <div style="font-size:12px; color:#8b949e; margin-top:4px;">🇺🇸 Wall Street: deschidere la 15:30 CET</div>
        <div style="font-size:12px; margin-top:4px;">🇪🇸 Europa / Xetra / Madrid: <span class="kpi-green">● DESCHISĂ</span></div>
        <div style="font-size:11px; color:#8b949e; margin-top:4px;">🪙 Piața Crypto: <span class="kpi-green">● 24/7 ACTIVĂ</span></div>
    </div>
    """, unsafe_allow_html=True)

with c_mid3:
    alloc_df = pd.DataFrame({
        "Categorie": ["ETF-uri", "Acțiuni", "Crypto", "ETC (Aur)"],
        "Procent": [74.4, 10.0, 12.1, 3.5]
    })
    fig_alloc = go.Figure(go.Bar(
        x=alloc_df["Procent"],
        y=alloc_df["Categorie"],
        orientation="h",
        marker_color=["#2962ff", "#00b0ff", "#ff9100", "#ffd600"],
        text=[f"{p:.1f}%" for p in alloc_df["Procent"]],
        textposition="outside",
        textfont=dict(color="#e6edf3", size=11)
    ))
    fig_alloc.update_layout(
        height=125, margin=dict(l=5, r=40, t=5, b=5),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(visible=False, range=[0, 92]),
        yaxis=dict(color="#e6edf3", autorange="reversed", tickfont=dict(size=11))
    )
    st.plotly_chart(fig_alloc, use_container_width=True, config={"displayModeBar": False})

st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

# --- RÂNDUL 3: CELE 3 COLOANE PRINCIPALE ---
col_div, col_cry, col_dep = st.columns([1.2, 1.3, 1.2])

# 1. DIVIDENDE ÎNCASATE
with col_div:
    st.markdown('<div class="section-banner-green">DIVIDENDE ÎNCASATE</div>', unsafe_allow_html=True)
    st.markdown("""
    <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:6px; margin-bottom:8px;">
        <div class="mini-stat"><div class="kpi-label">TOTAL NET</div><div class="kpi-value" style="font-size:15px; color:#00e676;">+658,49 €</div></div>
        <div class="mini-stat"><div class="kpi-label">ANUL ACESTA (2026)</div><div class="kpi-value" style="font-size:15px; color:#00e676;">+366,12 €</div></div>
        <div class="mini-stat"><div class="kpi-label">LUNA ACEASTA</div><div class="kpi-value" style="font-size:15px; color:#00e676;">+18,81 €</div></div>
    </div>
    """, unsafe_allow_html=True)

    luni_div = ["Apr 24", "Iul 24", "Oct 24", "Ian 25", "Apr 25", "Iul 25", "Oct 25", "Ian 26", "Apr 26", "Iul 26", "Oct 26", "Dec 26"]
    val_div = [6.3, 11.9, 13.7, 26.7, 25.0, 29.0, 31.6, 33.2, 42.9, 39.3, 27.6, 24.1]
    culori_div = ["#2979ff"]*3 + ["#ffd600"]*4 + ["#00e676"]*5

    fig_div = go.Figure(go.Bar(
        x=luni_div, y=val_div, marker_color=culori_div,
        text=[f"{v:.1f}" for v in val_div], textposition="outside",
        textfont=dict(size=9, color="#e6edf3")
    ))
    fig_div.update_layout(
        height=330, margin=dict(l=8, r=8, t=22, b=35),
        paper_bgcolor="#131722", plot_bgcolor="#131722",
        yaxis=dict(visible=False, range=[0, 52]),
        xaxis=dict(color="#8b949e", tickfont=dict(size=9), tickangle=-35)
    )
    st.plotly_chart(fig_div, use_container_width=True, config={"displayModeBar": False})

# 2. CRYPTO ÎN TIMP REAL
with col_cry:
    st.markdown('<div class="section-banner-green">CRYPTO ÎN TIMP REAL</div>', unsafe_allow_html=True)
    st.markdown("""
    <div style="display:grid; grid-template-columns: repeat(2, 1fr); gap:6px; margin-bottom:8px;">
        <div class="mini-stat"><div class="kpi-label">VALOARE CRYPTO</div><div class="kpi-value" style="font-size:15px;">557,52 €</div></div>
        <div class="mini-stat"><div class="kpi-label">PROFIT / PIERDERE</div><div class="kpi-value" style="font-size:15px; color:#ff5252;">-93,38 €</div></div>
    </div>
    """, unsafe_allow_html=True)

    monede = [
        ("BTC-USD", "Bitcoin", 0.00858, "370,84 €", "-74,57 €", 70500),
        ("ETH-USD", "Ethereum", 0.1098, "147,31 €", "-8,58 €", 2150),
        ("QNT-USD", "Quant", 0.202, "21,34 €", "-7,19 €", 95),
        ("XRP-USD", "Ripple", 25.0, "18,04 €", "-3,03 €", 1.45),
        ("SOL-USD", "Solana", 0.10, "5,72 €", "-1,12 €", 135),
    ]

    for i in range(0, len(monede), 2):
        row_cols = st.columns(2)
        for j in range(2):
            if i + j < len(monede):
                sim, nume, qty, val_eur, pg_eur, fb_p = monede[i + j]
                q = quotes.get(sim, {})
                price = q.get("price", fb_p)
                chg = q.get("chg", 0.0)
                spark = q.get("spark", [1, 1.01, 0.99, 1.02])
                color_line = "#00e676" if chg >= 0 else "#ff5252"

                with row_cols[j]:
                    st.markdown(f"""
                    <div class="crypto-card">
                        <div style="display:flex; justify-content:space-between; font-size:11px;">
                            <b>{nume}</b> <span style="color:#8b949e;">{sim}</span>
                        </div>
                        <div style="display:flex; justify-content:space-between; align-items:baseline;">
                            <span style="font-size:14px; font-weight:700;">{price:,.2f} <small>USD</small></span>
                            <span style="color:{color_line}; font-size:10px; font-weight:700;">{chg:+.2f}%</span>
                        </div>
                        <div style="font-size:10px; color:#8b949e; margin-top:2px;">
                            {qty} unit. • {val_eur} <span style="color:#ff5252; float:right;">{pg_eur}</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    fig_sp = go.Figure(go.Scatter(
                        y=spark, mode="lines", line=dict(color=color_line, width=1.8),
                        fill="tozeroy", fillcolor="rgba(0,230,118,0.08)" if chg >= 0 else "rgba(255,82,82,0.08)"
                    ))
                    fig_sp.update_layout(
                        height=38, margin=dict(l=0, r=0, t=0, b=0),
                        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                        xaxis=dict(visible=False), yaxis=dict(visible=False)
                    )
                    st.plotly_chart(fig_sp, use_container_width=True, config={"displayModeBar": False}, key=f"sp_{sim}")

# 3. BANI DEPUȘI ÎN CONT
with col_dep:
    st.markdown('<div class="section-banner-green">BANI DEPUȘI ÎN CONT</div>', unsafe_allow_html=True)
    st.markdown("""
    <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:6px; margin-bottom:8px;">
        <div class="mini-stat"><div class="kpi-label">TOTAL DEPUS</div><div class="kpi-value" style="font-size:15px;">18.015,00 €</div></div>
        <div class="mini-stat"><div class="kpi-label">ANUL ACESTA (2026)</div><div class="kpi-value" style="font-size:15px; color:#00e676;">+8.000,00 €</div></div>
        <div class="mini-stat"><div class="kpi-label">LUNA ACEASTA</div><div class="kpi-value" style="font-size:15px; color:#00e676;">+545,91 €</div></div>
    </div>
    """, unsafe_allow_html=True)

    luni_dep = ["Apr 24", "Iul 24", "Oct 24", "Ian 25", "Apr 25", "Iul 25", "Oct 25", "Ian 26", "Apr 26", "Iul 26", "Oct 26", "Dec 26"]
    val_dep = [1115, 1278, 300, 350, 200, 150, 820, 400, 1180, 1250, 1100, 501]
    culori_dep = ["#2979ff"]*3 + ["#ffd600"]*4 + ["#00e676"]*5

    fig_dep = go.Figure(go.Bar(
        x=luni_dep, y=val_dep, marker_color=culori_dep,
        text=[str(v) for v in val_dep], textposition="outside",
        textfont=dict(size=9, color="#e6edf3")
    ))
    fig_dep.update_layout(
        height=330, margin=dict(l=8, r=8, t=22, b=35),
        paper_bgcolor="#131722", plot_bgcolor="#131722",
        yaxis=dict(visible=False, range=[0, 1500]),
        xaxis=dict(color="#8b949e", tickfont=dict(size=9), tickangle=-35)
    )
    st.plotly_chart(fig_dep, use_container_width=True, config={"displayModeBar": False})

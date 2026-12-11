import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import requests
from datetime import datetime, timezone
import pytz

# Configurare pagină (funcționează independent pe pagina 2)
st.set_page_config(page_title="Bolsa Dashboard", layout="wide", initial_sidebar_state="collapsed")

# Stil CSS personalizat pentru tema Dark & carduri
st.markdown("""
<style>
    .stApp {
        background-color: #0b0e14;
        color: #e6edf3;
    }
    .block-container {
        padding-top: 1rem;
        padding-bottom: 1rem;
        max-width: 98%;
    }
    .kpi-card {
        background-color: #131722;
        border: 1px solid #2a2e39;
        border-radius: 6px;
        padding: 10px 14px;
    }
    .kpi-label {
        font-size: 11px;
        color: #8b949e;
        text-transform: uppercase;
        font-weight: 600;
    }
    .kpi-value {
        font-size: 22px;
        font-weight: 700;
        color: #ffffff;
    }
    .kpi-green { color: #00e676; font-weight: 700; }
    .kpi-red { color: #ff5252; font-weight: 700; }
    .section-banner-green {
        background-color: #00b050;
        color: #000000;
        font-weight: 800;
        text-align: center;
        padding: 6px;
        border-radius: 4px;
        font-size: 14px;
        margin-bottom: 10px;
        text-transform: uppercase;
    }
    .crypto-card {
        background-color: #131722;
        border: 1px solid #232734;
        border-radius: 6px;
        padding: 8px 10px;
        margin-bottom: 8px;
    }
</style>
""", unsafe_allow_html=True)

# --- FUNCȚII DATE LIVE (CRYPTO & INDICI) ---
@st.cache_data(ttl=60)
def get_crypto_prices():
    url = "https://coingecko.com"
    params = {
        "vs_currency": "usd",
        "ids": "bitcoin,ethereum,quant-network,ripple,solana",
        "sparkline": "true",
        "price_change_percentage": "24h"
    }
    try:
        r = requests.get(url, params=params, timeout=5)
        if r.status_code == 200:
            return {item["id"]: item for item in r.json()}
    except Exception:
        pass
    return {}

crypto_data = get_crypto_prices()

# --- RÂNDUL 1: ANTET KPI & TICKERE ---
col_h1, col_h2, col_h3, col_h4, col_h5 = st.columns([2.2, 2.2, 3.2, 1.5, 1.5])

with col_h1:
    st.markdown("""
    <div class="kpi-card">
        <div class="kpi-label">VALOR CARTERA</div>
        <div class="kpi-value">20.655,87 €</div>
    </div>
    """, unsafe_allow_html=True)

with col_h2:
    st.markdown("""
    <div class="kpi-card">
        <div class="kpi-label">TOTAL DESDE EL INICIO</div>
        <div class="kpi-value"><span class="kpi-green">+16,60% • +2990,14 €</span></div>
    </div>
    """, unsafe_allow_html=True)

with col_h3:
    t1, t2, t3, t4 = st.columns(4)
    btc_p = crypto_data.get("bitcoin", {}).get("current_price", 46820)
    btc_c = crypto_data.get("bitcoin", {}).get("price_change_percentage_24h", -0.11)
    t1.metric("BTC/USD", f"{btc_p:,.0f}", f"{btc_c:+.2f}%")
    t2.metric("S&P 500", "7.046,57", "-3,81%")
    t3.metric("XAU/USD", "3.729,10", "+1,25%")
    t4.metric("VIX", "27,06", "+3,15%")

with col_h4:
    st.markdown("""
    <div class="kpi-card">
        <div class="kpi-label">CASH DISPONIBLE</div>
        <div class="kpi-value" style="font-size:18px;">5.911,87 €</div>
    </div>
    """, unsafe_allow_html=True)

with col_h5:
    madrid_tz = pytz.timezone("Europe/Madrid")
    now_madrid = datetime.now(madrid_tz).strftime("%H:%M:%S %d/%m/%Y")
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">ACTUALIZACIÓN (MADRID)</div>
        <div style="font-size:13px; color:#00e676; font-weight:700;">{now_madrid}</div>
        <div style="font-size:11px; color:#8b949e;">53 Posiciones • Live</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# --- RÂNDUL 2: REZUMAT PORTOFOLIU & STATUS BURSE ---
c_mid1, c_mid2, c_mid3 = st.columns([2.5, 2.5, 2.5])

with c_mid1:
    st.markdown("**Compañías de mi portafolio** `53`")
    f_cols = st.columns(5)
    f_cols[0].button("TODOS", use_container_width=True)
    f_cols[1].button("ACCIONES", use_container_width=True)
    f_cols[2].button("ETF / ETC", use_container_width=True)
    f_cols[3].button("CRYPTO", use_container_width=True)
    f_cols[4].button("RSI ≤ 30", use_container_width=True)

    m1, m2, m3 = st.columns(3)
    m1.metric("VALOR CARTERA", "20.655,87 €")
    m2.metric("VARIACIÓN HOY", "-34,74 €", "-0,17%")
    m3.metric("CAPITAL INVERTIDO", "17.797,20 €")

with c_mid2:
    st.markdown("""
    <div class="kpi-card" style="text-align:center;">
        <div style="font-weight:700; font-size:14px;">🏛️ WALL STREET LIVE</div>
        <div style="font-size:12px; color:#8b949e;">Se deschide în 4h 29m (15:30 CET)</div>
        <div style="margin-top:6px; font-size:13px;">🇪🇸 Madrid: <span class="kpi-green">● DESCHISĂ</span></div>
    </div>
    """, unsafe_allow_html=True)

with c_mid3:
    alloc_df = pd.DataFrame({
        "Categoría": ["ETF", "ETC", "CRYPTO", "ETC (Aur)"],
        "Procent": [74.4, 10.0, 12.1, 3.5]
    })
    fig_alloc = go.Figure(go.Bar(
        x=alloc_df["Procent"],
        y=alloc_df["Categoría"],
        orientation="h",
        marker_color=["#2962ff", "#00b0ff", "#ff9100", "#ffd600"],
        text=[f"{p:.1f}%" for p in alloc_df["Procent"]],
        textposition="outside"
    ))
    fig_alloc.update_layout(
        height=130, margin=dict(l=10, r=40, t=5, b=5),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(visible=False, range=[0, 90]),
        yaxis=dict(color="#e6edf3", autorange="reversed")
    )
    st.plotly_chart(fig_alloc, use_container_width=True, config={"displayModeBar": False})

st.markdown("---")

# --- RÂNDUL 3: CELE 3 COLOANE PRINCIPALE (DIVIDENDE | CRYPTO | DEPUNERI) ---
col_div, col_cry, col_dep = st.columns([1.2, 1.3, 1.2])

# 1. DIVIDENDOS RECIBIDOS
with col_div:
    st.markdown('<div class="section-banner-green">DIVIDENDOS RECIBIDOS</div>', unsafe_allow_html=True)
    d1, d2, d3 = st.columns(3)
    d1.metric("TOTAL NETO", "+658,49 €")
    d2.metric("ESTE AÑO (2026)", "+366,12 €")
    d3.metric("ESTE MES", "+18,81 €")

    luni_div = ["abr 2024", "jul", "oct", "ene 2025", "abr", "jul", "oct", "ene 2026", "abr", "jul", "oct", "dic"]
    val_div = [6.3, 11.9, 13.7, 26.7, 25.0, 29.0, 31.6, 33.2, 42.9, 39.3, 27.6, 24.1]
    culori_div = ["#2979ff"]*3 + ["#ffd600"]*4 + ["#00e676"]*5

    fig_div = go.Figure(go.Bar(
        x=luni_div, y=val_div, marker_color=culori_div,
        text=[f"{v:.1f}" for v in val_div], textposition="outside",
        textfont=dict(size=9, color="#e6edf3")
    ))
    fig_div.update_layout(
        height=340, margin=dict(l=10, r=10, t=25, b=30),
        paper_bgcolor="#131722", plot_bgcolor="#131722",
        yaxis=dict(visible=False, range=[0, 50]),
        xaxis=dict(color="#8b949e", tickfont=dict(size=10))
    )
    st.plotly_chart(fig_div, use_container_width=True, config={"displayModeBar": False})

# 2. CRYPTO EN VIVO
with col_cry:
    st.markdown('<div class="section-banner-green">CRYPTO EN VIVO</div>', unsafe_allow_html=True)
    c_top1, c_top2 = st.columns(2)
    c_top1.metric("VALOR CRYPTO", "557,52 €")
    c_top2.metric("P/G CRYPTO", "-93,38 €", delta_color="inverse")

    monede = [
        ("bitcoin", "Bitcoin", "BTC-USD", 0.00858, "370,84 €", "-74,57 €"),
        ("ethereum", "Ethereum", "ETH-USD", 0.1098, "147,31 €", "-8,58 €"),
        ("quant-network", "Quant", "QNT-USD", 0.202, "21,34 €", "-7,19 €"),
        ("ripple", "Ripple", "XRP-USD", 25.0, "18,04 €", "-3,03 €"),
        ("solana", "Solana", "SOL-USD", 0.10, "5,72 €", "-1,12 €"),
    ]

    for i in range(0, len(monede), 2):
        row_cols = st.columns(2)
        for j in range(2):
            if i + j < len(monede):
                cid, nume, sim, qty, val_eur, pg_eur = monede[i + j]
                info = crypto_data.get(cid, {})
                price = info.get("current_price", 0.0)
                chg = info.get("price_change_percentage_24h", 0.0)
                spark = info.get("sparkline_in_7d", {}).get("price", [1, 1.02, 0.99, 1.01])[-24:]
                color_line = "#00e676" if chg >= 0 else "#ff5252"

                with row_cols[j]:
                    st.markdown(f"""
                    <div class="crypto-card">
                        <div style="display:flex; justify-content:space-between; font-size:12px;">
                            <b>{nume}</b> <span style="color:#8b949e;">{sim}</span>
                        </div>
                        <div style="display:flex; justify-content:space-between; align-items:baseline;">
                            <span style="font-size:16px; font-weight:700;">{price:,.2f} <small>USD</small></span>
                            <span style="color:{color_line}; font-size:11px; font-weight:700;">{chg:+.2f}% 24h</span>
                        </div>
                        <div style="font-size:10px; color:#8b949e; margin-top:2px;">
                            {qty} uds • {val_eur} <span style="color:#ff5252; float:right;">{pg_eur}</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    fig_sp = go.Figure(go.Scatter(
                        y=spark, mode="lines", line=dict(color=color_line, width=1.8),
                        fill="tozeroy", fillcolor="rgba(0,230,118,0.08)" if chg >= 0 else "rgba(255,82,82,0.08)"
                    ))
                    fig_sp.update_layout(
                        height=45, margin=dict(l=0, r=0, t=0, b=0),
                        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                        xaxis=dict(visible=False), yaxis=dict(visible=False)
                    )
                    st.plotly_chart(fig_sp, use_container_width=True, config={"displayModeBar": False}, key=f"sp_{cid}")

# 3. DINERO INGRESADO
with col_dep:
    st.markdown('<div class="section-banner-green">DINERO INGRESADO</div>', unsafe_allow_html=True)
    p1, p2, p3 = st.columns(3)
    p1.metric("TOTAL INGRESADO", "18.015,00 €")
    p2.metric("ESTE AÑO (2026)", "+8.000,00 €")
    p3.metric("ESTE MES", "+545,91 €")

    luni_dep = ["abr 2024", "jul", "oct", "ene 2025", "abr", "jul", "oct", "ene 2026", "abr", "jul", "oct", "dic"]
    val_dep = [1115, 1278, 300, 350, 200, 150, 820, 400, 1180, 1250, 1100, 501]
    culori_dep = ["#2979ff"]*3 + ["#ffd600"]*4 + ["#00e676"]*5

    fig_dep = go.Figure(go.Bar(
        x=luni_dep, y=val_dep, marker_color=culori_dep,
        text=[str(v) for v in val_dep], textposition="outside",
        textfont=dict(size=9, color="#e6edf3")
    ))
    fig_dep.update_layout(
        height=340, margin=dict(l=10, r=10, t=25, b=30),
        paper_bgcolor="#131722", plot_bgcolor="#131722",
        yaxis=dict(visible=False, range=[0, 1500]),
        xaxis=dict(color="#8b949e", tickfont=dict(size=10))
    )
    st.plotly_chart(fig_dep, use_container_width=True, config={"displayModeBar": False})


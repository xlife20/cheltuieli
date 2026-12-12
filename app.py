import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.graph_objects as go
from datetime import datetime
import pytz

# 1. CONFIGURARE PAGINĂ
st.set_page_config(page_title="Bolsa Dashboard", layout="wide", initial_sidebar_state="collapsed")

# 2. STILIZARE CSS (Dark Mode)
st.markdown("""
<style>
[data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu { display: none !important; }
.stApp { background-color: #0e1117 !important; color: #f1f5f9; font-family: 'Segoe UI', sans-serif; }
.block-container { padding: 0.8rem 1.2rem 1rem !important; max-width: 100% !important; }
hr { margin: 0.6rem 0 !important; border-color: #1e2530 !important; }

.kpi-card {
    background-color: #161b22;
    border: 1px solid #262b34;
    border-radius: 8px;
    padding: 8px 12px;
}
.kpi-title { font-size: 0.72rem; color: #94a3b8; text-transform: uppercase; font-weight: 600; }
.kpi-val { font-size: 1.3rem; font-weight: 700; color: #ffffff; margin-top: 2px; }
.pos { color: #22c55e; }
.neg { color: #ef4444; }

.ticker-box {
    border-radius: 6px;
    padding: 6px 8px;
    text-align: center;
    font-weight: 700;
}
.ticker-green { background-color: rgba(34, 197, 94, 0.25); border: 1px solid #22c55e; }
.ticker-red { background-color: rgba(239, 68, 68, 0.25); border: 1px solid #ef4444; }

.crypto-card {
    background-color: #161b22;
    border: 1px solid #262b34;
    border-radius: 8px;
    padding: 10px;
}
.section-banner {
    background-color: #14532d;
    color: #ffffff;
    text-align: center;
    padding: 5px;
    font-weight: 700;
    border-radius: 5px;
    margin: 10px 0;
    letter-spacing: 1px;
}
</style>
""", unsafe_allow_html=True)

def fmt_eu(val, decimals=2):
    return f"{val:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")

# 3. ÎNCĂRCARE ȘI PROCESARE DATE DIN CSV-URILE TALE
@st.cache_data(ttl=120)
def load_real_data():
    df_p = pd.read_csv("portofoliu_baza.csv")
    df_c = pd.read_csv("cash_operations.csv")

    dup_types = ["Deposit", "Withdrawal", "Subaccount transfer", "Free funds interest", "Free funds interest tax", "Correction"]
    mask_dup = df_c["Tip"].isin(dup_types)
    df_c_clean = pd.concat([
        df_c[mask_dup].drop_duplicates(subset=["Data", "Tip", "Suma"]),
        df_c[~mask_dup]
    ]).sort_values("Data")

    cash_disponibil = df_c_clean["Suma"].sum()
    depuneri_nete = df_c_clean[df_c_clean["Tip"].isin(["Deposit", "Withdrawal"])]["Suma"].sum()
    dividende_nete = df_c_clean[df_c_clean["Tip"].isin(["Dividend", "Withholding tax"])]["Suma"].sum()

    def map_cat(row):
        t = str(row["Tiker"])
        s = str(row["Sector"])
        if t in ["VBTC.DE", "VETH.DE", "VT0P.DE"]:
            return "CRYPTO"
        if t in ["ISLN.L", "EGLN.L", "SGLD.L", "4GLD.DE"]:
            return "ETC"
        if s == "ETF" or t in ["COPX.L", "URNU.DE", "FGEA.DE", "VGWE.DE"]:
            return "ETF"
        return "STOCK"

    df_p["Categorie"] = df_p.apply(map_cat, axis=1)
    df_p["PnL"] = df_p["Valoare piață"] - df_p["Valoare investită"]
    df_p["PnL_pct"] = np.where(df_p["Valoare investită"] > 0, (df_p["PnL"] / df_p["Valoare investită"]) * 100, 0.0)

    return df_p, df_c_clean, cash_disponibil, depuneri_nete, dividende_nete

@st.cache_data(ttl=60)
def get_market_data():
    tickers = {"BTC": "BTC-USD", "SP500": "^GSPC", "XAU": "GC=F", "VIX": "^VIX",
               "ETH": "ETH-USD", "QNT": "QNT-USD", "XRP": "XRP-USD", "SOL": "SOL-USD"}
    data = {}
    for name, sym in tickers.items():
        try:
            hist = yf.Ticker(sym).history(period="2d", interval="15m")
            curr = hist["Close"].iloc[-1]
            prev = hist["Close"].iloc[0]
            pct = ((curr - prev) / prev) * 100
            data[name] = {"price": curr, "pct": pct, "series": hist["Close"].tail(40).tolist()}
        except Exception:
            data[name] = {"price": 0.0, "pct": 0.0, "series": []}
    return data

df_p, df_c, cash_disp, depuneri_nete, dividende_nete = load_real_data()
mkt = get_market_data()

# Calcul KPI-uri globale
val_piata = df_p["Valoare piață"].sum()
val_investita = df_p["Valoare investită"].sum()
valor_cartera = val_piata + cash_disp
profit_total = valor_cartera - depuneri_nete
randament_total = (profit_total / depuneri_nete * 100) if depuneri_nete > 0 else 0.0
nr_pozitii = len(df_p)

count_drop15 = len(df_p[df_p["PnL_pct"] <= -15.0])
count_rsi30 = len(df_p[df_p["RSI (14)"] <= 30.0])

# 4. BARA DE NAVIGARE ÎNTRE PAGINI
nav1, nav2, nav3, nav4 = st.columns(4)
with nav1:
    st.page_link("app.py", label="🏠 Acasă (Dashboard)", use_container_width=True)
with nav2:
    st.page_link("pages/2_Bolsa_Dashboard.py", label="📈 Bolsa Dashboard", use_container_width=True)
with nav3:
    st.page_link("pages/3_Portofoliu_Recomandat.py", label="⭐ Portofoliu Recomandat", use_container_width=True)
with nav4:
    st.page_link("pages/XTB.py", label="💼 XTB Extras", use_container_width=True)

st.markdown("<hr>", unsafe_allow_html=True)

# 5. HEADER & KPI-URI PRINCIPALE
c1, c2, c3, c4, c5, c6, c7, c8, c9 = st.columns([1.4, 1.5, 2.0, 0.9, 0.9, 0.9, 0.9, 1.3, 1.2])

with c1:
    st.markdown("### 📊 Bolsa Dashboard")
with c2:
    st.markdown(f"""<div class="kpi-card"><div class="kpi-title">VALOR CARTERA</div>
    <div class="kpi-val">{fmt_eu(valor_cartera)} €</div></div>""", unsafe_allow_html=True)
with c3:
    pnl_cls = "pos" if profit_total >= 0 else "neg"
    sign_p = "+" if profit_total >= 0 else ""
    st.markdown(f"""<div class="kpi-card"><div class="kpi-title">TOTAL DESDE EL INICIO</div>
    <div class="kpi-val {pnl_cls}">{sign_p}{fmt_eu(randament_total)}% • {sign_p}{fmt_eu(profit_total)} €</div></div>""", unsafe_allow_html=True)

def render_ticker(col, label, key):
    item = mkt[key]
    cls = "ticker-green" if item["pct"] >= 0 else "ticker-red"
    sign = "+" if item["pct"] >= 0 else ""
    with col:
        st.markdown(f"""<div class="ticker-box {cls}">
        <div style="font-size:0.7rem;color:#cbd5e1;">{label}</div>
        <div style="font-size:0.95rem;">{fmt_eu(item['price'])}</div>
        <div style="font-size:0.75rem;">{sign}{fmt_eu(item['pct'])}%</div></div>""", unsafe_allow_html=True)

render_ticker(c4, "BTC/USD", "BTC")
render_ticker(c5, "S&P 500", "SP500")
render_ticker(c6, "XAU/USD", "XAU")
render_ticker(c7, "VIX", "VIX")

with c8:
    st.markdown(f"""<div class="kpi-card"><div class="kpi-title">CASH DISPONIBLE</div>
    <div class="kpi-val">{fmt_eu(cash_disp)} €</div></div>""", unsafe_allow_html=True)
with c9:
    st.markdown(f"""<div class="kpi-card"><div class="kpi-title">ACTIVOS</div>
    <div class="kpi-val" style="color:#38bdf8;">{nr_pozitii} POSICIONES</div></div>""", unsafe_allow_html=True)

st.markdown("<hr>", unsafe_allow_html=True)

# 6. STATUS PIAȚĂ & FILTRE
col_f, col_w, col_t = st.columns([5, 3, 2])
with col_f:
    st.markdown(
        f"**Compañías de mi portafolio** &nbsp; "
        f"<span style='background:#7f1d1d;padding:2px 8px;border-radius:4px;font-size:0.8rem;'>-15%: {count_drop15}</span> &nbsp; "
        f"<span style='background:#1e293b;padding:2px 8px;border-radius:4px;font-size:0.8rem;'>RSI ≤ 30: {count_rsi30}</span> &nbsp; "
        f"<span style='background:#14532d;padding:2px 8px;border-radius:4px;font-size:0.8rem;'>Dividende nete: {fmt_eu(dividende_nete)} €</span>",
        unsafe_allow_html=True
    )
    filtro = st.radio("Filtru", ["TODOS", "STOCK", "ETF", "ETC", "CRYPTO", "-15% ALERTAS", "RSI ≤ 30"], horizontal=True, label_visibility="collapsed")

with col_w:
    ny_time = datetime.now(pytz.timezone("America/New_York"))
    is_weekend = ny_time.weekday() >= 5
    status_txt = "Weekend - bursa închisă" if is_weekend else "Piață deschisă"
    st.markdown(f"<div style='text-align:center;padding-top:8px;'>🏛️ <b>WALL STREET</b><br><span style='color:#ef4444;'>■</span> {status_txt}</div>", unsafe_allow_html=True)

with col_t:
    local_time = datetime.now(pytz.timezone("Europe/Madrid"))
    st.markdown(f"<div style='text-align:right;font-size:0.8rem;'>ACTUALIZACIÓN<br>🇺🇸 {ny_time.strftime('%H:%M:%S')} New York<br><b style='color:#22c55e;font-size:0.95rem;'>{local_time.strftime('%H:%M:%S')} {local_time.strftime('%d/%m/%Y')}</b></div>", unsafe_allow_html=True)

df_filtered = df_p.copy()
if filtro in ["STOCK", "ETF", "ETC", "CRYPTO"]:
    df_filtered = df_p[df_p["Categorie"] == filtro]
elif filtro == "-15% ALERTAS":
    df_filtered = df_p[df_p["PnL_pct"] <= -15.0]
elif filtro == "RSI ≤ 30":
    df_filtered = df_p[df_p["RSI (14)"] <= 30.0]

with st.expander(f"📋 Vezi detaliu poziții ({len(df_filtered)} active selectate)", expanded=(filtro != "TODOS")):
    cols_show = ["Tiker", "Companie", "Categorie", "Acțiuni", "Preț mediu", "Preț curent", "Valoare investită", "Valoare piață", "PnL", "PnL_pct", "RSI (14)", "Div. %"]
    st.dataframe(
        df_filtered[cols_show].style.format({
            "Acțiuni": "{:.4f}", "Preț mediu": "{:.2f}", "Preț curent": "{:.2f}",
            "Valoare investită": "{:.2f} €", "Valoare piață": "{:.2f} €",
            "PnL": "{:+.2f} €", "PnL_pct": "{:+.2f}%", "RSI (14)": "{:.1f}", "Div. %": "{:.2f}%"
        }),
        use_container_width=True, hide_index=True
    )

st.markdown("<hr>", unsafe_allow_html=True)

# 7. GRAFICE ALOCARE PE CATEGORII ȘI CRYPTO
col_alloc1, col_alloc2 = st.columns(2)

def make_hbar(labels, values, amounts, colors):
    fig = go.Figure(go.Bar(
        x=values, y=labels, orientation='h',
        marker_color=colors,
        text=[f"{fmt_eu(v)}% ({fmt_eu(a)} €)" for v, a in zip(values, amounts)],
        textposition='outside'
    ))
    max_v = max(values) if len(values) > 0 and max(values) > 0 else 100
    fig.update_layout(
        height=175, margin=dict(l=10, r=85, t=10, b=10),
        paper_bgcolor="#161b22", plot_bgcolor="#161b22",
        font=dict(color="#f1f5f9", size=11),
        xaxis=dict(showgrid=False, visible=False, range=[0, max_v * 1.45]),
        yaxis=dict(autorange="reversed")
    )
    return fig

with col_alloc1:
    cat_grp = df_p.groupby("Categorie")["Valoare piață"].sum().reindex(["STOCK", "ETF", "ETC", "CRYPTO"]).fillna(0)
    cat_pct = (cat_grp / val_piata * 100) if val_piata > 0 else cat_grp
    st.caption("**Asignación por categorías** (calculat din `portofoliu_baza.csv`)")
    st.plotly_chart(
        make_hbar(cat_grp.index.tolist(), cat_pct.values.tolist(), cat_grp.values.tolist(),
                  ["#0284c7", "#3b82f6", "#60a5fa", "#f59e0b"]),
        use_container_width=True, config={"displayModeBar": False}
    )

with col_alloc2:
    crypto_map = {"VBTC.DE": "Bitcoin", "VETH.DE": "Ethereum", "VT0P.DE": "Crypto Leaders"}
    df_cr = df_p[df_p["Tiker"].isin(crypto_map.keys())].copy()
    df_cr["Nume"] = df_cr["Tiker"].map(crypto_map)
    cr_tot = df_cr["Valoare piață"].sum()
    df_cr["Pct"] = (df_cr["Valoare piață"] / cr_tot * 100) if cr_tot > 0 else 0
    df_cr = df_cr.sort_values("Valoare piață", ascending=False)

    st.caption(f"**Crypto : cuánto representa cada una** (Total crypto: {fmt_eu(cr_tot)} €)")
    st.plotly_chart(
        make_hbar(df_cr["Nume"].tolist(), df_cr["Pct"].tolist(), df_cr["Valoare piață"].tolist(),
                  ["#f59e0b", "#3b82f6", "#ea580c"]),
        use_container_width=True, config={"displayModeBar": False}
    )

# 8. SECȚIUNEA CRYPTO EN VIVO
st.markdown('<div class="section-banner">CRYPTO EN VIVO ₿</div>', unsafe_allow_html=True)

def get_pos_info(ticker_csv):
    row = df_p[df_p["Tiker"] == ticker_csv]
    if row.empty:
        return "En vigilancia • sin posición", None
    r = row.iloc[0]
    pnl = r["Valoare piață"] - r["Valoare investită"]
    return f"{fmt_eu(r['Acțiuni'], 2)} uds • {fmt_eu(r['Valoare piață'])} €", pnl

btc_txt, btc_pnl = get_pos_info("VBTC.DE")
eth_txt, eth_pnl = get_pos_info("VETH.DE")
top_txt, top_pnl = get_pos_info("VT0P.DE")

crypto_cards = [
    ("Bitcoin (VBTC.DE)", "BTC", btc_txt, btc_pnl),
    ("Ethereum (VETH.DE)", "ETH", eth_txt, eth_pnl),
    ("Crypto Leaders (VT0P)", "QNT", top_txt, top_pnl),
    ("Ripple", "XRP", "En vigilancia • sin posición", None),
    ("Solana", "SOL", "En vigilancia • sin posición", None)
]

cols_crypto = st.columns(5)

for idx, (name, sym, pos_txt, pnl_val) in enumerate(crypto_cards):
    d = mkt[sym]
    is_pos = d["pct"] >= 0
    line_color = "#22c55e" if is_pos else "#ef4444"
    fill_color = "rgba(34,197,94,0.15)" if is_pos else "rgba(239,68,68,0.15)"
    sign = "+" if is_pos else ""

    fig_spark = go.Figure(go.Scatter(
        y=d["series"], mode="lines",
        line=dict(color=line_color, width=2),
        fill="tozeroy", fillcolor=fill_color
    ))
    fig_spark.update_layout(
        height=90, margin=dict(l=0, r=0, t=5, b=5),
        paper_bgcolor="#161b22", plot_bgcolor="#161b22",
        xaxis=dict(visible=False), yaxis=dict(visible=False)
    )

    pnl_html = ""
    if pnl_val is not None:
        p_cls = "pos" if pnl_val >= 0 else "neg"
        p_sgn = "+" if pnl_val >= 0 else ""
        pnl_html = f"<b class='{p_cls}'>{p_sgn}{fmt_eu(pnl_val)} €</b>"

    with cols_crypto[idx]:
        st.markdown(f"""<div class="crypto-card">
            <div style="display:flex;justify-content:space-between;">
                <b>{name}</b><span style="color:#94a3b8;font-size:0.75rem;">{sym}-USD</span>
            </div>
            <div style="display:flex;justify-content:space-between;align-items:baseline;">
                <span style="font-size:1.2rem;font-weight:700;">{fmt_eu(d['price'])} <small style="font-size:0.7rem;">USD</small></span>
                <span class="{'pos' if is_pos else 'neg'}" style="font-size:0.8rem;font-weight:600;">{sign}{fmt_eu(d['pct'])}% 24h</span>
            </div>
        </div>""", unsafe_allow_html=True)
        st.plotly_chart(fig_spark, use_container_width=True, config={"displayModeBar": False})
        st.markdown(f"<div style='font-size:0.72rem;color:#94a3b8;display:flex;justify-content:space-between;'><span>{pos_txt}</span>{pnl_html}</div>", unsafe_allow_html=True)

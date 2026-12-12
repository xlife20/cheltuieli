import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import yfinance as yf
from datetime import datetime
import pytz
import os

st.set_page_config(page_title="Dashboard Bursă", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    [data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu { display: none !important; }

    .stApp {
        background-color: #0b0e14;
        color: #e6edf3;
    }
    .block-container {
        padding-top: 0.8rem !important;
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

# BARA DE NAVIGARE SUS
nav1, nav2, nav3, nav4 = st.columns(4)
with nav1:
    st.page_link("app.py", label="🏠 Acasă (Dashboard)", use_container_width=True)
with nav2:
    st.page_link("pages/2_Bolsa_Dashboard.py", label="📈 Bolsa Dashboard", use_container_width=True)
with nav3:
    st.page_link("pages/3_Portofoliu_Recomandat.py", label="⭐ Portofoliu Recomandat", use_container_width=True)
with nav4:
    st.page_link("pages/XTB.py", label="💼 XTB Extras", use_container_width=True)
st.markdown("<hr style='margin: 0.5rem 0; border-color: #232734;'>", unsafe_allow_html=True)

def clasifica_activ(row):
    t = str(row.get("Tiker", "")).upper()
    s = str(row.get("Sector", "")).upper()
    if t in ["VBTC.DE", "VETH.DE", "VT0P.DE", "VSOL.DE", "VXRP.DE"]:
        return "CRYPTO"
    if t in ["ISLN.L", "EGLN.L", "SGLD.L", "4GLD.DE"]:
        return "ETC (Aur/Argint)"
    if s == "ETF" or t in ["SPYD.DE", "SXR8.DE", "SXRV.DE", "COPX.L", "URNU.DE", "FGEA.DE", "VGWE.DE"]:
        return "ETF-uri"
    return "Acțiuni"

@st.cache_data(ttl=60)
def load_portfolio():
    if not os.path.exists("portofoliu_baza.csv"):
        return pd.DataFrame()

    df = pd.read_csv("portofoliu_baza.csv")
    for col in ["Acțiuni", "Preț mediu", "RSI (14)", "vs SMA 200 %", "Preț curent", "Valoare investită", "Valoare piață", "Divid. / an (Est.)"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    df["Categorie"] = df.apply(clasifica_activ, axis=1)

    lista_tikere = df["Tiker"].dropna().unique().tolist() + ["EURUSD=X", "EURGBP=X"]
    preturi_live = {}
    try:
        data_live = yf.download(lista_tikere, period="2d", interval="1h", progress=False, group_by="ticker")
        for t in lista_tikere:
            if t in data_live and not data_live[t]["Close"].dropna().empty:
                preturi_live[t] = float(data_live[t]["Close"].dropna().iloc[-1])
    except Exception:
        pass

    eur_usd = preturi_live.get("EURUSD=X", 1.0775)
    eur_gbp = preturi_live.get("EURGBP=X", 0.8350)

    def actualizeaza_rand(row):
        t = str(row["Tiker"]).strip()
        qty = float(row["Acțiuni"])
        p_curent = preturi_live.get(t, float(row["Preț curent"]))

        if t.endswith((".DE", ".MC", ".MI")):
            val_eur = qty * p_curent
        elif t.endswith(".L"):
            if t in ["BATS.L", "ABF.L"]:
                p_gbp = p_curent / 100.0 if p_curent > 200 else p_curent
                val_eur = ((qty * p_gbp) / eur_gbp) * 0.995
            else:
                val_eur = ((qty * p_curent) / eur_usd) * 0.995
        else:
            val_eur = ((qty * p_curent) / eur_usd) * 0.995

        inv_eur = float(row["Valoare investită"])
        profit_eur = val_eur - inv_eur
        rand_pct = (profit_eur / inv_eur * 100) if inv_eur > 0 else 0.0
        return pd.Series([round(p_curent, 4), round(val_eur, 2), round(profit_eur, 2), round(rand_pct, 2)])

    df[["Preț curent", "Valoare piață", "Profit Real (€)", "Randament Real %"]] = df.apply(actualizeaza_rand, axis=1)
    return df

@st.cache_data(ttl=60)
def load_cash_stats():
    luni_ro = {
        "01": "Ian", "02": "Feb", "03": "Mar", "04": "Apr", "05": "Mai", "06": "Iun",
        "07": "Iul", "08": "Aug", "09": "Sep", "10": "Oct", "11": "Nov", "12": "Dec"
    }
    def fmt_luna(ym):
        p = str(ym).split("-")
        return f"{luni_ro.get(p[1], p[1])} {p[0][2:]}" if len(p) == 2 else str(ym)

    if not os.path.exists("cash_operations.csv"):
        return {
            "div_net_tot": 0.0, "luni_div": [], "val_div": [],
            "dep_tot": 0.0, "dep_an": 0.0, "dep_luna": 0.0, "luni_dep": [], "val_dep": []
        }

    dfc = pd.read_csv("cash_operations.csv").fillna("")
    dfc = dfc.drop_duplicates()
    dfc["Suma"] = pd.to_numeric(dfc["Suma"], errors="coerce").fillna(0.0)
    dfc["Tip_up"] = dfc["Tip"].astype(str).str.upper()

    mask_div = dfc["Tip_up"].str.contains("DIVID|WITHHOLDING", na=False)
    df_div = dfc[mask_div].copy()
    div_net_tot = round(float(df_div["Suma"].sum()), 2)
    grp_div = df_div.groupby("Luna")["Suma"].sum().reset_index().sort_values("Luna").tail(12)
    luni_div = [fmt_luna(x) for x in grp_div["Luna"]]
    val_div = [round(float(x), 2) for x in grp_div["Suma"]]

    mask_dep = dfc["Tip_up"].str.contains("DEPOSIT|WITHDRAW", na=False)
    df_dep = dfc[mask_dep].copy()
    dep_tot = round(float(df_dep["Suma"].sum()), 2)
    now_dt = datetime.now()
    an_curent = str(now_dt.year)
    luna_curenta = now_dt.strftime("%Y-%m")
    dep_an = round(float(df_dep[df_dep["Luna"].astype(str).str.startswith(an_curent)]["Suma"].sum()), 2)
    dep_luna = round(float(df_dep[df_dep["Luna"].astype(str) == luna_curenta]["Suma"].sum()), 2)
    grp_dep = df_dep.groupby("Luna")["Suma"].sum().reset_index().sort_values("Luna").tail(12)
    luni_dep = [fmt_luna(x) for x in grp_dep["Luna"]]
    val_dep = [round(float(x), 2) for x in grp_dep["Suma"]]

    return {
        "div_net_tot": div_net_tot, "luni_div": luni_div, "val_div": val_div,
        "dep_tot": dep_tot, "dep_an": dep_an, "dep_luna": dep_luna, "luni_dep": luni_dep, "val_dep": val_dep
    }

df_port = load_portfolio()
cash_stats = load_cash_stats()

tot_investit = float(df_port["Valoare investită"].sum()) if not df_port.empty else 0.0
tot_piata = float(df_port["Valoare piață"].sum()) if not df_port.empty else 0.0
tot_profit = tot_piata - tot_investit
tot_rand_pct = (tot_profit / tot_investit * 100) if tot_investit > 0 else 0.0
nr_pozitii = len(df_port)
div_anual_est = float(df_port["Divid. / an (Est.)"].sum()) if not df_port.empty else 0.0

@st.cache_data(ttl=120)
def get_live_quotes():
    tickers = ["BTC-EUR", "ETH-EUR", "SOL-EUR", "XRP-EUR", "^GSPC", "GC=F", "^VIX"]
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

col_h1, col_h2, col_h3, col_h4, col_h5 = st.columns([1.8, 2.2, 3.6, 1.5, 1.7])

with col_h1:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">VALOARE PORTOFOLIU</div>
        <div class="kpi-value">{tot_piata:,.2f} €</div>
    </div>
    """, unsafe_allow_html=True)

with col_h2:
    p_cls = "kpi-green" if tot_profit >= 0 else "kpi-red"
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">PROFIT TOTAL DE LA ÎNCEPUT</div>
        <div class="kpi-value"><span class="{p_cls}">{tot_rand_pct:+.2f}% • {tot_profit:+,.2f} €</span></div>
    </div>
    """, unsafe_allow_html=True)

with col_h3:
    btc_p, btc_c, _ = fmt_q("BTC-EUR", 0, 40200, -2.5)
    sp_p, sp_c, _ = fmt_q("^GSPC", 2, 7046.57, -0.4)
    au_p, au_c, _ = fmt_q("GC=F", 1, 3729.1, 1.2)
    vix_p, vix_c, _ = fmt_q("^VIX", 2, 27.06, 3.1)
    st.markdown(f"""
    <div class="ticker-grid">
        <div class="ticker-box"><div class="kpi-label">BTC / EUR</div><div class="kpi-value" style="font-size:15px;">{btc_p} €</div><div class="kpi-sub">{btc_c}</div></div>
        <div class="ticker-box"><div class="kpi-label">S&P 500</div><div class="kpi-value" style="font-size:15px;">{sp_p}</div><div class="kpi-sub">{sp_c}</div></div>
        <div class="ticker-box"><div class="kpi-label">AUR (XAU)</div><div class="kpi-value" style="font-size:15px;">{au_p}</div><div class="kpi-sub">{au_c}</div></div>
        <div class="ticker-box"><div class="kpi-label">INDICE VIX</div><div class="kpi-value" style="font-size:15px;">{vix_p}</div><div class="kpi-sub">{vix_c}</div></div>
    </div>
    """, unsafe_allow_html=True)

with col_h4:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">DIVIDENDE EST. / AN</div>
        <div class="kpi-value" style="color:#00e676;">+{div_anual_est:,.2f} €</div>
    </div>
    """, unsafe_allow_html=True)

with col_h5:
    madrid_tz = pytz.timezone("Europe/Madrid")
    now_madrid = datetime.now(madrid_tz).strftime("%H:%M:%S • %d/%m/%Y")
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">ACTUALIZARE (MADRID)</div>
        <div style="font-size:12px; color:#00e676; font-weight:700;">{now_madrid}</div>
        <div style="font-size:11px; color:#8b949e;">{nr_pozitii} Poziții • CSV Conectat</div>
    </div>
    """, unsafe_allow_html=True)
st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

if "filtru_cat" not in st.session_state:
    st.session_state.filtru_cat = "TOATE"

c_mid1, c_mid2, c_mid3 = st.columns([2.6, 2.2, 2.6])

with c_mid1:
    st.markdown(f"<div style='font-size:13px; font-weight:700; margin-bottom:4px;'>Companiile din portofoliul meu <span style='background:#232734; padding:2px 6px; border-radius:4px;'>{nr_pozitii}</span></div>", unsafe_allow_html=True)
    b1, b2, b3, b4, b5 = st.columns(5)
    if b1.button("TOATE", use_container_width=True):
        st.session_state.filtru_cat = "TOATE"
    if b2.button("ACȚIUNI", use_container_width=True):
        st.session_state.filtru_cat = "ACȚIUNI"
    if b3.button("ETF / ETC", use_container_width=True):
        st.session_state.filtru_cat = "ETF / ETC"
    if b4.button("CRYPTO", use_container_width=True):
        st.session_state.filtru_cat = "CRYPTO"
    if b5.button("RSI ≤ 30", use_container_width=True):
        st.session_state.filtru_cat = "RSI30"

    p_color = "#00e676" if tot_profit >= 0 else "#ff5252"
    st.markdown(f"""
    <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:6px; margin-top:4px;">
        <div class="mini-stat"><div class="kpi-label">VALOARE PORTOFOLIU</div><div class="kpi-value" style="font-size:16px;">{tot_piata:,.2f} €</div></div>
        <div class="mini-stat"><div class="kpi-label">PROFIT / PIERDERE</div><div class="kpi-value" style="font-size:16px; color:{p_color};">{tot_profit:+,.2f} € ({tot_rand_pct:+.1f}%)</div></div>
        <div class="mini-stat"><div class="kpi-label">CAPITAL INVESTIT</div><div class="kpi-value" style="font-size:16px;">{tot_investit:,.2f} €</div></div>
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
    if not df_port.empty and tot_piata > 0:
        grp = df_port.groupby("Categorie")["Valoare piață"].sum().reset_index()
        grp["Procent"] = (grp["Valoare piață"] / tot_piata) * 100
        grp = grp.sort_values("Procent", ascending=False)
    else:
        grp = pd.DataFrame({"Categorie": ["Acțiuni", "ETF-uri", "Crypto", "ETC (Aur/Argint)"], "Procent": [78, 10, 6, 6]})

    fig_alloc = go.Figure(go.Bar(
        x=grp["Procent"],
        y=grp["Categorie"],
        orientation="h",
        marker_color=["#2962ff", "#00b0ff", "#ff9100", "#ffd600"][:len(grp)],
        text=[f"{p:.1f}%" for p in grp["Procent"]],
        textposition="outside",
        textfont=dict(color="#e6edf3", size=11)
    ))
    fig_alloc.update_layout(
        height=125, margin=dict(l=5, r=40, t=5, b=5),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(visible=False, range=[0, 100]),
        yaxis=dict(color="#e6edf3", autorange="reversed", tickfont=dict(size=11))
    )
    st.plotly_chart(fig_alloc, use_container_width=True, config={"displayModeBar": False})

st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

col_div, col_cry, col_dep = st.columns([1.2, 1.3, 1.2])

with col_div:
    st.markdown('<div class="section-banner-green">DIVIDENDE ÎNCASATE</div>', unsafe_allow_html=True)
    div_net_tot = cash_stats["div_net_tot"]
    luni_div = cash_stats["luni_div"]
    val_div = cash_stats["val_div"]

    st.markdown(f"""
    <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:6px; margin-bottom:8px;">
        <div class="mini-stat"><div class="kpi-label">TOTAL NET</div><div class="kpi-value" style="font-size:15px; color:#00e676;">+{div_net_tot:,.2f} €</div></div>
        <div class="mini-stat"><div class="kpi-label">ESTIMAT ANUAL</div><div class="kpi-value" style="font-size:15px; color:#00e676;">+{div_anual_est:,.2f} €</div></div>
        <div class="mini-stat"><div class="kpi-label">MEDIE LUNARĂ</div><div class="kpi-value" style="font-size:15px; color:#00e676;">+{div_anual_est/12:,.2f} €</div></div>
    </div>
    """, unsafe_allow_html=True)

    if luni_div and val_div:
        culori_div = ["#2979ff" if "24" in l else ("#ffd600" if "25" in l else "#00e676") for l in luni_div]
        max_div = max(val_div) * 1.25 if max(val_div) > 0 else 50
        fig_div = go.Figure(go.Bar(
            x=luni_div, y=val_div, marker_color=culori_div,
            text=[f"{v:.1f}" for v in val_div], textposition="outside",
            textfont=dict(size=9, color="#e6edf3")
        ))
        fig_div.update_layout(
            height=310, margin=dict(l=8, r=8, t=22, b=35),
            paper_bgcolor="#131722", plot_bgcolor="#131722",
            yaxis=dict(visible=False, range=[0, max_div]),
            xaxis=dict(color="#8b949e", tickfont=dict(size=9), tickangle=-35)
        )
        st.plotly_chart(fig_div, use_container_width=True, config={"displayModeBar": False})
    else:
        st.info("Importă extrasul XTB (Cash Operations) din pagina principală pentru a afișa graficul dividendelor.")

with col_cry:
    st.markdown('<div class="section-banner-green">CRYPTO ÎN TIMP REAL (EUR)</div>', unsafe_allow_html=True)
    df_crypto = df_port[df_port["Categorie"] == "CRYPTO"] if not df_port.empty else pd.DataFrame()
    val_cry_tot = float(df_crypto["Valoare piață"].sum()) if not df_crypto.empty else 0.0
    inv_cry_tot = float(df_crypto["Valoare investită"].sum()) if not df_crypto.empty else 0.0
    pg_cry_tot = val_cry_tot - inv_cry_tot
    cry_color = "#00e676" if pg_cry_tot >= 0 else "#ff5252"

    st.markdown(f"""
    <div style="display:grid; grid-template-columns: repeat(2, 1fr); gap:6px; margin-bottom:8px;">
        <div class="mini-stat"><div class="kpi-label">VALOARE CRYPTO (ETN)</div><div class="kpi-value" style="font-size:15px;">{val_cry_tot:,.2f} €</div></div>
        <div class="mini-stat"><div class="kpi-label">PROFIT / PIERDERE</div><div class="kpi-value" style="font-size:15px; color:{cry_color};">{pg_cry_tot:+,.2f} €</div></div>
    </div>
    """, unsafe_allow_html=True)

    def get_etn_info(tiker_csv):
        if not df_port.empty and tiker_csv in df_port["Tiker"].values:
            r = df_port[df_port["Tiker"] == tiker_csv].iloc[0]
            pg_val = float(r["Profit Real (€)"])
            return r["Acțiuni"], f"{r['Valoare piață']:,.2f} €", f"{pg_val:+,.2f} €", ("#00e676" if pg_val >= 0 else "#ff5252")
        return 0.0, "0,00 €", "0,00 €", "#8b949e"

    btc_q, btc_v, btc_pg, btc_clr = get_etn_info("VBTC.DE")
    eth_q, eth_v, eth_pg, eth_clr = get_etn_info("VETH.DE")
    sol_q, sol_v, sol_pg, sol_clr = get_etn_info("VT0P.DE")
    xrp_q, xrp_v, xrp_pg, xrp_clr = get_etn_info("VXRP.DE")

    monede = [
        ("BTC-EUR", "Bitcoin (VBTC)", btc_q, btc_v, btc_pg, btc_clr, 40200),
        ("ETH-EUR", "Ethereum (VETH)", eth_q, eth_v, eth_pg, eth_clr, 1250),
        ("SOL-EUR", "Solana / Alt (VT0P)", sol_q, sol_v, sol_pg, sol_clr, 49.5),
        ("XRP-EUR", "Ripple (XRP)", xrp_q, xrp_v, xrp_pg, xrp_clr, 0.67),
    ]

    for i in range(0, len(monede), 2):
        row_cols = st.columns(2)
        for j in range(2):
            if i + j < len(monede):
                sim, nume, qty, val_eur, pg_eur, pg_clr, fb_p = monede[i + j]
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
                            <span style="font-size:14px; font-weight:700;">{price:,.2f} <small>EUR</small></span>
                            <span style="color:{color_line}; font-size:10px; font-weight:700;">{chg:+.2f}%</span>
                        </div>
                        <div style="font-size:10px; color:#8b949e; margin-top:2px;">
                            {qty:g} unit. • {val_eur} <span style="color:{pg_clr}; float:right;">{pg_eur}</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    fig_sp = go.Figure(go.Scatter(
                        y=spark, mode="lines", line=dict(color=color_line, width=1.8),
                        fill="tozeroy", fillcolor="rgba(0,230,118,0.08)" if chg >= 0 else "rgba(255,82,82,0.08)"
                    ))
                    fig_sp.update_layout(
                        height=44, margin=dict(l=0, r=0, t=0, b=0),
                        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                        xaxis=dict(visible=False), yaxis=dict(visible=False)
                    )
                    st.plotly_chart(fig_sp, use_container_width=True, config={"displayModeBar": False}, key=f"sp_{sim}")

with col_dep:
    st.markdown('<div class="section-banner-green">BANI DEPUȘI ÎN CONT</div>', unsafe_allow_html=True)
    dep_tot = cash_stats["dep_tot"] if cash_stats["dep_tot"] > 0 else tot_investit
    dep_an = cash_stats["dep_an"]
    dep_luna = cash_stats["dep_luna"]
    luni_dep = cash_stats["luni_dep"]
    val_dep = cash_stats["val_dep"]

    st.markdown(f"""
    <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:6px; margin-bottom:8px;">
        <div class="mini-stat"><div class="kpi-label">TOTAL DEPUS</div><div class="kpi-value" style="font-size:15px;">{dep_tot:,.2f} €</div></div>
        <div class="mini-stat"><div class="kpi-label">ANUL ACESTA ({datetime.now().year})</div><div class="kpi-value" style="font-size:15px; color:#00e676;">+{dep_an:,.2f} €</div></div>
        <div class="mini-stat"><div class="kpi-label">LUNA ACEASTA</div><div class="kpi-value" style="font-size:15px; color:#00e676;">+{dep_luna:,.2f} €</div></div>
    </div>
    """, unsafe_allow_html=True)

    if luni_dep and val_dep:
        culori_dep = ["#2979ff" if "24" in l else ("#ffd600" if "25" in l else "#00e676") for l in luni_dep]
        max_dep = max(val_dep) * 1.25 if max(val_dep) > 0 else 1500
        fig_dep = go.Figure(go.Bar(
            x=luni_dep, y=val_dep, marker_color=culori_dep,
            text=[f"{v:.0f}" for v in val_dep], textposition="outside",
            textfont=dict(size=9, color="#e6edf3")
        ))
        fig_dep.update_layout(
            height=310, margin=dict(l=8, r=8, t=22, b=35),
            paper_bgcolor="#131722", plot_bgcolor="#131722",
            yaxis=dict(visible=False, range=[0, max_dep]),
            xaxis=dict(color="#8b949e", tickfont=dict(size=9), tickangle=-35)
        )
        st.plotly_chart(fig_dep, use_container_width=True, config={"displayModeBar": False})
    else:
        st.info("Importă extrasul XTB (Cash Operations) din pagina principală pentru a afișa depunerile.")

st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
if not df_port.empty:
    df_afis = df_port.copy()
    f = st.session_state.filtru_cat
    if f == "ACȚIUNI":
        df_afis = df_afis[df_afis["Categorie"] == "Acțiuni"]
    elif f == "ETF / ETC":
        df_afis = df_afis[df_afis["Categorie"].isin(["ETF-uri", "ETC (Aur/Argint)"])]
    elif f == "CRYPTO":
        df_afis = df_afis[df_afis["Categorie"] == "CRYPTO"]
    elif f == "RSI30":
        df_afis = df_afis[(df_afis["RSI (14)"] > 0) & (df_afis["RSI (14)"] <= 30)]

    st.markdown(f"**Poziții afișate ({f}):** `{len(df_afis)} poziții`")
    coloane_vizibile = [
        "Tiker", "Companie", "Categorie", "Acțiuni", "Preț mediu", "Preț curent",
        "Valoare investită", "Valoare piață", "Profit Real (€)", "Randament Real %",
        "RSI (14)", "vs SMA 200 %"
    ]
    coloane_exist = [c for c in coloane_vizibile if c in df_afis.columns]
    st.dataframe(
        df_afis[coloane_exist].sort_values("Valoare piață", ascending=False),
        use_container_width=True,
        hide_index=True,
        height=320
    )

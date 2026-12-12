import base64
from datetime import date
import io
from pathlib import Path
import time
import zipfile
import pandas as pd
import requests
import streamlit as st

try:
    import yfinance as yf
except ImportError:
    yf = None

st.set_page_config(page_title="Portofoliu Investiții", layout="wide", initial_sidebar_state="collapsed")

nav1, nav2, nav3, nav4 = st.columns(4)
with nav1:
    st.page_link("app.py", label="🏠 Acasă (Dashboard)", use_container_width=True)
with nav2:
    st.page_link("pages/2_Bolsa_Dashboard.py", label="📈 Bolsa Dashboard", use_container_width=True)
with nav3:
    st.page_link("pages/3_Portofoliu_Recomandat.py", label="⭐ Portofoliu Recomandat", use_container_width=True)
with nav4:
    st.page_link("pages/XTB.py", label="💼 XTB Extras", use_container_width=True)
st.markdown("""
<style>
@keyframes loadBar {
    0% { width: 0%; background-color: #3b82f6; }
    80% { width: 95%; background-color: #3b82f6; }
    100% { width: 100%; background-color: #22c55e; }
}
.page-load-bar {
    height: 4px;
    width: 100%;
    background-color: #22c55e;
    border-radius: 3px;
    margin-top: -10px;
    margin-bottom: 10px;
    animation: loadBar 0.8s ease-out forwards;
    box-shadow: 0 0 8px rgba(34, 197, 94, 0.5);
}
</style>
<div class="page-load-bar"></div>
""", unsafe_allow_html=True)

DATA_START = date(2025, 2, 11)
BASE_DIR = Path(__file__).parent.parent
TIKERE_LSE_USD = {"ISLN.L", "EGLN.L", "SGLD.L", "COPX.L"}

st.markdown("""<style>
[data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu { display: none !important; }
.stApp { background: #13161b !important; color: #f1f5f9 !important; }
.block-container { padding: 0.8rem 1.2rem 1rem !important; max-width: 100% !important; }
h1, h2, h3, h4, p, span, label { color: #f1f5f9; }
hr { margin: 0.6rem 0 !important; border-color: #262b34 !important; }
.kpi { border: 1px solid #262b34; border-radius: 10px; padding: 8px 14px; background: #181c23; height: 70px; display: flex; flex-direction: column; justify-content: center; }
.pill { display: inline-flex; align-items: center; justify-content: center; background: rgba(34,197,94,0.14); color: #4ade80 !important; border: 1px solid rgba(34,197,94,0.3); padding: 3px 10px; border-radius: 14px; font-size: 0.8rem; font-weight: 600; width: 100%; }
.timer-pill { display: inline-flex; align-items: center; justify-content: center; background: rgba(37,99,235,0.18); color: #60a5fa !important; border: 1px solid rgba(59,130,246,0.35); padding: 3px 10px; border-radius: 14px; font-size: 0.78rem; font-weight: 600; width: 100%; margin-top: 4px; }
div.stButton > button { background: #181c23 !important; color: #e2e8f0 !important; border: 1px solid #2c323d !important; border-radius: 8px !important; font-weight: 600 !important; }
div.stButton > button:hover { border-color: #3b82f6 !important; color: #fff !important; }
div.stButton > button[kind="primary"] { background: #dc2626 !important; border-color: #ef4444 !important; color: #ffffff !important; }
.tbl-box { width: 100%; max-height: 60vh; overflow: auto; border: 1px solid #262b34; border-radius: 10px; background: #181c23; }
table.stbl { width: 100%; border-collapse: collapse; font-size: 0.84rem; }
table.stbl th { position: sticky; top: 0; background: #12151a !important; color: #facc15 !important; padding: 9px 10px; text-align: left; font-size: 0.74rem; text-transform: uppercase; z-index: 4; }
table.stbl td { padding: 7px 10px; border-bottom: 1px solid #222730 !important; white-space: nowrap; }
table.stbl tr:nth-child(even) td { background: #161a20; }
.num { text-align: right !important; display: block; }
.pos { color: #4ade80 !important; font-weight: 600; }
.neg { color: #f87171 !important; font-weight: 600; }
</style>""", unsafe_allow_html=True)

def salveaza_csv_pe_github(nume_fisier, df):
    try:
        token = str(st.secrets.get("GITHUB_TOKEN", "")).strip()
        repo = str(st.secrets.get("GITHUB_REPO", "xlife20/portofolioXTB")).strip().replace("https://github.com", "").strip("/")
        if not token:
            return False, "Lipsește GITHUB_TOKEN în Secrets."
        host = "api." + "github." + "com"
        url = f"https://{host}/repos/{repo}/contents/{nume_fisier}"
        headers = {"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
        r_get = requests.get(url, headers=headers, timeout=10)
        sha = r_get.json().get("sha") if r_get.status_code == 200 else None
        payload = {"message": f"Update {nume_fisier}", "content": base64.b64encode(df.to_csv(index=False).encode("utf-8")).decode("utf-8")}
        if sha:
            payload["sha"] = sha
        r_put = requests.put(url, headers=headers, json=payload, timeout=10)
        return (r_put.status_code in (200, 201)), f"Salvat pe GitHub ({r_put.status_code})"
    except Exception as e:
        return False, str(e)

@st.cache_data(ttl=58, show_spinner=False)
def preia_cotatii_live(tikere):
    preturi, surse = {}, {}
    for t in list(tikere) + ["EURUSD=X", "EURGBP=X"]:
        tc = t.replace(".US", "")
        if yf is not None:
            try:
                fi = yf.Ticker(tc).fast_info
                p = fi.get("lastPrice") or fi.get("regularMarketPrice")
                if p and float(p) > 0:
                    val = float(p) / 100.0 if tc.endswith(".L") and float(p) > 500 else float(p)
                    preturi[t] = round(val, 5 if t.endswith("=X") else 4)
                    if not t.endswith("=X"):
                        surse[t] = "YF"
            except Exception:
                pass
    return preturi, surse

@st.cache_data(ttl=3600, show_spinner=False)
def preia_fundamentale_si_tehnice(tiker):
    tc = tiker.replace(".US", "")
    rez = {"nume": None, "isin": None, "sector": None, "rsi": None, "sma200_pct": None, "div_rate": 0.0}
    if yf is not None:
        try:
            tk = yf.Ticker(tc)
            info = tk.info or {}
            rez["nume"] = info.get("shortName") or info.get("longName")
            rez["sector"] = info.get("sector") or ("ETF" if info.get("quoteType") == "ETF" else None)
            rez["div_rate"] = float(info.get("dividendRate") or 0.0)
            if getattr(tk, "isin", None) and str(tk.isin) != "-":
                rez["isin"] = str(tk.isin).strip()
            hist = tk.history(period="1y", auto_adjust=True)
            if hist is not None and len(hist) >= 20:
                close = hist["Close"].dropna()
                delta = close.diff()
                gain = delta.clip(lower=0).ewm(alpha=1/14, min_periods=14, adjust=False).mean()
                loss = (-delta.clip(upper=0)).ewm(alpha=1/14, min_periods=14, adjust=False).mean()
                rsi = (100 - (100 / (1 + gain / loss.replace(0, float("nan"))))).iloc[-1]
                if pd.notna(rsi):
                    rez["rsi"] = round(float(rsi), 1)
                if len(close) >= 200 and float(close.tail(200).mean()) > 0:
                    sma = float(close.tail(200).mean())
                    rez["sma200_pct"] = round((float(close.iloc[-1]) - sma) / sma * 100.0, 2)
        except Exception:
            pass
    return rez

@st.cache_data(ttl=600, show_spinner=False)
def _cauta_sugestii_yf(q):
    if len(q.strip()) < 2:
        return []
    try:
        yh = "query2." + "finance." + "yahoo." + "com"
        r = requests.get(f"https://{yh}/v1/finance/search", params={"q": q.strip(), "quotesCount": 6}, headers={"User-Agent": "Mozilla/5.0"}, timeout=4)
        out = []
        for it in r.json().get("quotes", []):
            sym = str(it.get("symbol", "")).strip().upper()
            if sym and "=" not in sym and "^" not in sym:
                nume = str(it.get("longname") or it.get("shortname") or sym).strip()
                mon = "USD" if sym in TIKERE_LSE_USD else ("EUR" if sym.endswith((".DE", ".MC", ".MI", ".PA")) else ("GBP" if sym.endswith(".L") else "USD"))
                out.append({"eticheta": f"{sym} — {nume} ({mon})", "tiker": sym, "isin": it.get("isin"), "nume": nume, "mon": mon})
        return out
    except Exception:
        return []

def _rezolva_isin_sau_tiker(cod):
    c = cod.strip().upper().replace(".US", "")
    sugs = _cauta_sugestii_yf(c)
    if sugs:
        return sugs[0]["tiker"], sugs[0]["nume"], sugs[0]["isin"], sugs[0]["mon"]
    mon = "EUR" if c.endswith((".DE", ".MC", ".MI")) else ("GBP" if c.endswith(".L") else "USD")
    return c, c, None, mon

def extrage_tabele_din_fisiere(lista_fisiere):
    tabele = []
    for it in lista_fisiere:
        n, buf = it["nume"].lower(), io.BytesIO(it["bytes"])
        if n.endswith(".zip"):
            with zipfile.ZipFile(buf) as zf:
                for e in zf.namelist():
                    if not e.startswith("__MACOSX") and e.lower().endswith((".xlsx", ".csv")):
                        b = io.BytesIO(zf.read(e))
                        if e.lower().endswith(".xlsx"):
                            xls = pd.ExcelFile(b)
                            tabele.extend((s, pd.read_excel(xls, sheet_name=s, header=None)) for s in xls.sheet_names)
                        else:
                            tabele.append((e, pd.read_csv(b, header=None, sep=None, engine="python")))
        elif n.endswith(".xlsx"):
            xls = pd.ExcelFile(buf)
            tabele.extend((s, pd.read_excel(xls, sheet_name=s, header=None)) for s in xls.sheet_names)
        elif n.endswith(".csv"):
            tabele.append((n, pd.read_csv(buf, header=None, sep=None, engine="python")))
    return tabele

def incarca_date_portofoliu():
    df_rec = pd.read_csv(BASE_DIR / "recomandate.csv")
    df_port = pd.read_csv(BASE_DIR / "portofoliu_baza.csv")
    tikere = tuple(sorted(set(df_rec["Tiker"]).union(set(df_port["Tiker"]))))
    preturi, surse = preia_cotatii_live(tikere)
    fx = {"EUR": 1.0, "USD": (1.0 / preturi.get("EURUSD=X", 1.0775)) * 0.995, "GBP": (1.0 / preturi.get("EURGBP=X", 0.8350)) * 0.995}

    for i, r in df_port.iterrows():
        t = str(r["Tiker"]).strip()
        mon = "USD" if t in TIKERE_LSE_USD else ("EUR" if t.endswith((".DE", ".MC", ".MI")) else ("GBP" if t.endswith(".L") else str(r["Mon."]).strip().upper()))
        df_port.at[i, "Mon."] = mon
        if t in preturi:
            df_port.at[i, "Preț curent"] = preturi[t]
            val_n = round(float(r["Acțiuni"]) * preturi[t] * fx.get(mon, 1.0), 2)
            inv = float(r["Valoare investită"])
            if val_n > 0:
                df_port.at[i, "Valoare piață"] = val_n
                df_port.at[i, "Profit / Pierdere"] = round(val_n - inv, 2)
                if inv > 0:
                    df_port.at[i, "Rand. %"] = round((val_n - inv) / inv * 100.0, 2)

    tot = float(df_port["Valoare piață"].sum())
    if tot > 0:
        df_port["Pond. %"] = (df_port["Valoare piață"] / tot * 100.0).round(2)

    map_p = df_port.set_index("Tiker").to_dict("index")
    for i, r in df_rec.iterrows():
        t = r["Tiker"]
        if t in preturi:
            df_rec.at[i, "Preț Ref."] = preturi[t]
        if t in map_p:
            pr = map_p[t]
            df_rec.at[i, "Mon."] = pr["Mon."]
            if float(pr["Valoare investită"] or 0) > 0:
                df_rec.at[i, "Investit Real"] = float(pr["Valoare investită"])
            df_rec.at[i, "Valoare Piață"] = float(pr["Valoare piață"] or 0)
            df_rec.at[i, "Profit / Pierdere"] = round(float(df_rec.at[i, "Valoare Piață"]) - float(df_rec.at[i, "Investit Real"] or 0), 2)

    if st.session_state.get("salveaza_gh_acum"):
        salveaza_csv_pe_github("recomandate.csv", df_rec)
        salveaza_csv_pe_github("portofoliu_baza.csv", df_port)
        st.session_state["salveaza_gh_acum"] = False

    return df_rec, df_port, DATA_START, surse

def filtreaza_text(df, q_raw, col_nume, col_extra):
    q = q_raw.strip().lower()
    if not q:
        return df
    return df[df["Tiker"].str.lower().str.contains(q, na=False) | df[col_nume].str.lower().str.contains(q, na=False) | df[col_extra].str.lower().str.contains(q, na=False)]

@st.fragment(run_every="60s")
def panou_live():
    _, df_port, data_start, surse = incarca_date_portofoliu()
    azi = date.today()
    ani, luni, zile = azi.year - data_start.year, azi.month - data_start.month, azi.day - data_start.day
    if zile < 0:
        luni, zile = luni - 1, zile + 30
    if luni < 0:
        ani, luni = ani - 1, luni + 12

    inv_t, val_t = float(df_port["Valoare investită"].sum()), float(df_port["Valoare piață"].sum())
    prof_t = val_t - inv_t
    rand_t = (prof_t / inv_t * 100.0) if inv_t > 0 else 0.0

    c1, c2, c3, c4, c5, c6 = st.columns((1.0, 1.25, 1.15, 1.15, 1.0, 1.05))
    c1.markdown(f"<div style='font-size:1.55rem;font-weight:700;padding-top:16px;'>{data_start.strftime('%d.%m.%Y')}</div>", unsafe_allow_html=True)
    with c2:
        st.markdown(f"<div class='pill'>&uarr; {ani} ani, {luni} luni, {zile} zile</div><div class='timer-pill'>🔄 Live ({len(surse)} YF)</div>", unsafe_allow_html=True)
    for col, t, v, clr in (
        (c3, "Sumă Reală Investită", f"{inv_t:.2f} €", "#f1f5f9"),
        (c4, "Valoare Actuală", f"{val_t:.2f} €", "#f1f5f9"),
        (c5, "Randament", f"{rand_t:+.2f}%", "#4ade80" if rand_t >= 0 else "#f87171"),
        (c6, "Profit", f"{prof_t:+.2f} €", "#4ade80" if prof_t >= 0 else "#f87171"),
    ):
        col.markdown(f"<div class='kpi'><div style='font-size:0.74rem;color:#94a3b8;text-transform:uppercase;'>{t}</div><div style='font-size:1.45rem;font-weight:700;color:{clr};'>{v}</div></div>", unsafe_allow_html=True)

    st.divider()
    b_imp, b_exp = st.columns(2)
    if b_imp.button("📤 Importă Raport XTB", use_container_width=True):
        st.session_state["imp"] = not st.session_state.get("imp", False)
        st.rerun(scope="fragment")
    if b_exp.button("📥 Exportă Date", use_container_width=True):
        st.session_state["exp"] = not st.session_state.get("exp", False)
        st.rerun(scope="fragment")

    if st.session_state.get("imp"):
        fis = st.file_uploader("Încarcă raport XTB (.zip, .xlsx, .csv):", type=("zip", "xlsx", "csv"), accept_multiple_files=True)
        if fis and st.button("Procesează și Salvează", type="primary"):
            st.session_state["fisiere_incarcate"] = [{"nume": f.name, "bytes": f.getvalue()} for f in fis]
            st.session_state["salveaza_gh_acum"] = True
            st.session_state["imp"] = False
            st.rerun(scope="fragment")

    if st.session_state.get("exp"):
        cc, cx, _ = st.columns((1.1, 1.1, 2.8))
        cc.download_button("⬇️ Descarcă CSV Complet", data=df_port.to_csv(index=False).encode("utf-8-sig"), file_name=f"portofoliu_{azi}.csv", mime="text/csv", use_container_width=True)
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as w:
            df_port.to_excel(w, index=False)
        cx.download_button("⬇️ Descarcă Excel Complet", data=buf.getvalue(), file_name=f"portofoliu_{azi}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)

    st.markdown(f"<h4 style='margin:0.4rem 0;'>📁 Portofoliu Complet — {len(df_port)} Poziții</h4>", unsafe_allow_html=True)
    opt_p = ("Foarte ridicată", "Ridicată", "Medie", "Scăzută")
    sel_p = st.session_state.setdefault("f_prio", list(opt_p))
    for c, p in zip(st.columns(4), opt_p):
        if c.button(f"{'✅ ' if p in sel_p else ''}{p}", key=f"bp_{p}", use_container_width=True):
            sel_p.remove(p) if p in sel_p else sel_p.append(p)
            st.rerun(scope="fragment")

    df_t = df_port[df_port["PRIORITATE"].isin(sel_p)].copy()
    df_t["vs_med"] = (df_t["Preț curent"] - df_t["Preț mediu"]) / df_t["Preț mediu"] * 100.0
    cond = {"RSI ≤ 30": df_t["RSI (14)"] <= 30, "Sub SMA 200": df_t["vs SMA 200 %"] < 0, "Scădere ≥ 5%": df_t["vs_med"] <= -5, "Scădere ≥ 10%": df_t["vs_med"] <= -10, "Scădere ≥ 15%": df_t["vs_med"] <= -15}
    sel = st.session_state.setdefault("f_univ", [])
    for i, (c, o) in enumerate(zip(st.columns(5), cond)):
        if c.button(f"{'✅ ' if o in sel else ''}{o}", key=f"fc_{i}", use_container_width=True):
            sel.remove(o) if o in sel else sel.append(o)
            st.rerun(scope="fragment")
    for o in sel:
        df_t = df_t[cond[o].fillna(False)]

    q = st.text_input("Caută", placeholder="🔍 Caută tiker...", label_visibility="collapsed", key="qc")
    df_f = filtreaza_text(df_t.drop(columns=["vs_med"], errors="ignore"), q, "Companie", "Sector")

    fmt = {"Preț mediu": "{:.2f}", "Preț curent": "{:.2f}", "Valoare investită": "{:.2f}", "Valoare piață": "{:.2f}", "Profit / Pierdere": "{:+.2f}", "Rand. %": "{:+.2f}%", "Pond. %": "{:.2f}%"}
    out = df_f.copy()
    for c, f in fmt.items():
        if c in out.columns:
            out[c] = out[c].apply(lambda v, f=f, ic=(c in {"Profit / Pierdere", "Rand. %", "vs SMA 200 %"}): "<span class='num'>—</span>" if pd.isna(v) else f"<span class='num {'pos' if ic and v>0 else ('neg' if ic and v<0 else '')}'>{f.format(v)}</span>")
    st.markdown(f"<div class='tbl-box'>{out.fillna('—').to_html(index=False, classes='stbl', border=0, escape=False)}</div>", unsafe_allow_html=True)

panou_live()

import base64
from datetime import date
import io
import json
from pathlib import Path
import time
import zipfile
import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components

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
st.markdown("<hr>", unsafe_allow_html=True)

DATA_START = date(2025, 2, 11)
BASE_DIR = Path(__file__).parent.parent

st.markdown("""<style>
[data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu { display: none !important; }
.stApp { background: #13161b !important; color: #f1f5f9 !important; }
.block-container { padding: 0.8rem 1.2rem 1rem !important; max-width: 100% !important; }
h1, h2, h3, h4, p, span, label { color: #f1f5f9; }
hr { margin: 0.6rem 0 !important; border-color: #262b34 !important; }
[data-stale="true"], .stApp [data-stale="true"], [data-testid="stAppViewBlockContainer"], div[data-testid="stVerticalBlock"] { opacity: 1 !important; transition: none !important; }
[data-testid="stStatusWidget"] { display: none !important; }

.kpi { border: 1px solid #262b34; border-radius: 10px; padding: 8px 14px; background: #181c23; height: 70px; display: flex; flex-direction: column; justify-content: center; }
.pill { display: inline-flex; align-items: center; justify-content: center; background: rgba(34,197,94,0.14); color: #4ade80 !important; border: 1px solid rgba(34,197,94,0.3); padding: 3px 10px; border-radius: 14px; font-size: 0.8rem; font-weight: 600; width: 100%; margin-top: 2px; white-space: nowrap; }
.timer-pill { display: inline-flex; align-items: center; justify-content: center; background: rgba(37,99,235,0.18); color: #60a5fa !important; border: 1px solid rgba(59,130,246,0.35); padding: 3px 10px; border-radius: 14px; font-size: 0.78rem; font-weight: 600; width: 100%; margin-top: 4px; white-space: nowrap; }

div.stButton > button { background: #181c23 !important; color: #e2e8f0 !important; border: 1px solid #2c323d !important; border-radius: 8px !important; font-weight: 600 !important; padding: 0.35rem 0.75rem !important; }
div.stButton > button:hover { background: #20252f !important; border-color: #3b82f6 !important; color: #fff !important; }
div.stButton > button[kind="primary"] { background: #dc2626 !important; border-color: #ef4444 !important; color: #ffffff !important; }
div.stButton > button[kind="primary"]:hover { background: #b91c1c !important; border-color: #f87171 !important; color: #ffffff !important; }
div[data-testid="stTextInput"] input { background: #181c23 !important; color: #f1f5f9 !important; border: 1px solid #2c323d !important; border-radius: 8px !important; padding: 0.35rem 0.65rem !important; font-size: 0.85rem !important; }

.tbl-box { width: 100%; max-height: 62vh; overflow: auto; border: 1px solid #262b34; border-radius: 10px; background: #181c23; margin-bottom: 0.8rem; }
table.stbl { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 0.84rem; }
table.stbl thead th { position: sticky; top: 0; z-index: 4; background: #12151a !important; color: #facc15 !important; font-weight: 700; font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.03em; padding: 10px 12px; border-bottom: 1px solid #2e3440 !important; white-space: nowrap; text-align: left; }
table.stbl td { padding: 8px 12px; border-bottom: 1px solid #222730 !important; white-space: nowrap; color: #e2e8f0 !important; }
table.stbl tr:nth-child(even) td { background: #161a20; }
table.stbl tr:hover td { background: #212630 !important; }
table.stbl tr:last-child td { border-bottom: none !important; }

table.stbl th:first-child, table.stbl td:first-child { position: sticky; left: 0; background: #181c23; z-index: 2; border-right: 1px solid #262b34; font-weight: 700; color: #fff !important; }
table.stbl thead th:first-child { background: #12151a !important; color: #facc15 !important; z-index: 5; }
table.stbl tr:nth-child(even) td:first-child { background: #161a20; }
table.stbl tr:hover td:first-child { background: #212630 !important; }

.num { text-align: right !important; font-variant-numeric: tabular-nums; display: block; }
.pos { color: #4ade80 !important; font-weight: 600; }
.neg { color: #f87171 !important; font-weight: 600; }
</style>""", unsafe_allow_html=True)

TIKERE_LSE_USD = {"ISLN.L", "EGLN.L", "SGLD.L", "COPX.L"}

def afiseaza_tabel(df, fmt):
    out = df.copy()
    col_color = {"Profit / Pierdere", "Rand. %", "vs Preț Mediu %", "vs SMA 200 %"}
    for c in out.columns:
        if c in fmt:
            f = fmt[c]
            is_c = c in col_color
            out[c] = out[c].apply(
                lambda v, f=f, is_c=is_c: (
                    "<span class='num'>—</span>"
                    if (pd.isna(v) or not isinstance(v, (int, float)))
                    else f"<span class='num {'pos' if (is_c and v > 0) else ('neg' if (is_c and v < 0) else '')}'>{f.format(v)}</span>"
                )
            )
    html = out.fillna("—").to_html(index=False, classes="stbl", border=0, escape=False)
    st.markdown(f"<div class='tbl-box'>{html}</div>", unsafe_allow_html=True)

TV_MAP = {
    "SXR8.DE": "XETR:SXR8", "SXRV.DE": "XETR:SXRV", "FGEA.DE": "XETR:FGEA",
    "VGWE.DE": "XETR:VGWE", "4GLD.DE": "XETR:4GLD", "SPYD.DE": "XETR:SPYD",
    "RHM.DE": "XETR:RHM", "VETH.DE": "XETR:VETH", "VT0P.DE": "XETR:VT0P",
    "VBTC.DE": "XETR:VBTC", "URNU.DE": "XETR:URNU",
    "BATS.L": "LSE:BATS", "ISLN.L": "LSE:ISLN", "ABF.L": "LSE:ABF",
    "EGLN.L": "LSE:EGLN", "SGLD.L": "LSE:SGLD", "COPX.L": "LSE:COPX",
    "SAB.MC": "BME:SAB", "TISG.MI": "MIL:TISG",
}

def _tv_simboluri(tiker):
    sym = TV_MAP.get(tiker)
    if sym:
        return (sym,)
    baza = tiker.partition(".")[0]
    if tiker.endswith(".DE"):
        return (f"XETR:{baza}", f"FWB:{baza}")
    if tiker.endswith(".L"):
        return (f"LSE:{baza}",)
    if tiker.endswith(".MC"):
        return (f"BME:{baza}",)
    if tiker.endswith(".MI"):
        return (f"MIL:{baza}",)
    return tuple(f"{b}:{baza}" for b in ("NYSE", "NASDAQ", "AMEX", "XETR", "LSE", "BME", "MIL"))

def _scan_tradingview(tiker, coloane):
    tv_host = "scanner." + "tradingview." + "com"
    tv_url = f"https://{tv_host}/global/scan"
    for s in _tv_simboluri(tiker):
        try:
            r = requests.post(tv_url, json={"symbols": {"tickers": [s]}, "columns": list(coloane)}, timeout=4)
            data = r.json().get("data", list())
            if data and data[0].get("d"):
                return s, data[0]["d"]
        except Exception:
            continue
    return None, None

def _pret_tradingview(tiker):
    s, d = _scan_tradingview(tiker, ("close",))
    if d and d[0] is not None:
        val = float(d[0])
        return val / 100.0 if s and s.startswith("LSE:") and val > 500 else val
    return None

@st.cache_data(ttl=58, show_spinner=False)
def preia_cotatii_live(tikere):
    preturi, surse = {}, {}
    lista_ext = list(tikere) + ["EURUSD=X", "EURGBP=X"]
    for t in lista_ext:
        t_clean = t.replace(".US", "")
        val = None
        if yf is not None:
            try:
                fi = yf.Ticker(t_clean).fast_info
                p = fi.get("lastPrice") or fi.get("regularMarketPrice")
                if p and float(p) > 0:
                    val = float(p)
                    if t_clean.endswith(".L") and val > 500:
                        val = val / 100.0
                    if not t.endswith("=X"):
                        surse[t] = "YF"
            except Exception:
                val = None
        if val is None and not t.endswith("=X"):
            val = _pret_tradingview(t_clean)
            if val is not None:
                surse[t] = "TV"
        if val is not None and val > 0:
            preturi[t] = round(val, 5 if t.endswith("=X") else 4)
    return preturi, surse

@st.cache_data(ttl=600, show_spinner=False)
def _cauta_sugestii_yf(query_txt):
    q = query_txt.strip()
    if len(q) < 2:
        return []
    sugestii = []
    try:
        yf_host = "query2." + "finance." + "yahoo." + "com"
        r = requests.get(
            f"https://{yf_host}/v1/finance/search",
            params={"q": q, "quotesCount": 8, "newsCount": 0},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4
        )
        if r.status_code == 200:
            for item in r.json().get("quotes", []):
                sym = str(item.get("symbol", "")).strip().upper()
                if not sym or "=" in sym or "^" in sym:
                    continue
                nume = str(item.get("longname") or item.get("shortname") or sym).strip()
                isin = str(item.get("isin") or "").strip().upper()
                if sym in TIKERE_LSE_USD:
                    mon = "USD"
                elif sym.endswith((".DE", ".MC", ".MI", ".PA", ".AS")):
                    mon = "EUR"
                elif sym.endswith(".L"):
                    mon = "GBP"
                else:
                    mon = "USD"
                eticheta = f"{sym} | {isin if isin else 'ISIN auto'} — {nume} ({mon})"
                sugestii.append({"eticheta": eticheta, "tiker": sym, "isin": isin or None, "nume": nume, "mon": mon})
    except Exception:
        pass
    return sugestii

def _rezolva_isin_sau_tiker(cod_input):
    cod = cod_input.strip().upper().replace(".US", "")
    este_isin = len(cod) == 12 and cod[:2].isalpha() and cod[2:].isalnum()
    tiker_rez, nume_rez, isin_rez = (None if este_isin else cod), None, (cod if este_isin else None)

    for s in _cauta_sugestii_yf(cod):
        if este_isin or s["tiker"] == cod:
            tiker_rez = s["tiker"]
            nume_rez = s["nume"]
            if s["isin"]:
                isin_rez = s["isin"]
            break

    try:
        fg_host = "api." + "openfigi." + "com"
        figi_url = f"https://{fg_host}/v3/mapping"
        if este_isin:
            job = {"idType": "ID_ISIN", "idValue": cod}
        else:
            baza = (tiker_rez or cod).partition(".")[0]
            exch_map = {"DE": "GR", "L": "LN", "MC": "SM", "MI": "IM"}
            suf = (tiker_rez or cod).partition(".")[2]
            job = {"idType": "TICKER", "idValue": baza}
            if suf in exch_map:
                job["exchCode"] = exch_map[suf]
            elif not suf:
                job["exchCode"] = "US"

        r = requests.post(figi_url, json=[job], headers={"Content-Type": "application/json"}, timeout=5)
        if r.status_code == 200:
            arr = r.json()
            if arr and isinstance(arr, list) and arr[0].get("data"):
                item = arr[0]["data"][0]
                if not nume_rez and item.get("name"):
                    nume_rez = str(item["name"]).strip().title()
                if este_isin and not tiker_rez and item.get("ticker"):
                    tk_fg = str(item["ticker"]).strip().upper()
                    ex_fg = str(item.get("exchCode", "")).strip().upper()
                    rev_map = {"GR": ".DE", "GY": ".DE", "LN": ".L", "SM": ".MC", "IM": ".MI"}
                    tiker_rez = tk_fg + rev_map.get(ex_fg, "")
    except Exception:
        pass

    tk_final = (tiker_rez or cod).replace(".US", "")
    if tk_final in TIKERE_LSE_USD:
        mon_auto = "USD"
    elif tk_final.endswith((".DE", ".MC", ".MI", ".PA", ".AS")):
        mon_auto = "EUR"
    elif tk_final.endswith(".L"):
        mon_auto = "GBP"
    else:
        mon_auto = "USD"

    if yf is not None and tk_final not in TIKERE_LSE_USD:
        try:
            cur_yf = yf.Ticker(tk_final).fast_info.get("currency")
            if cur_yf and str(cur_yf).upper() in ("EUR", "USD", "GBP"):
                mon_auto = str(cur_yf).upper()
            elif cur_yf and str(cur_yf) == "GBp":
                mon_auto = "GBP"
        except Exception:
            pass
    if not isin_rez:
        try:
            q_host = "query1." + "finance." + "yahoo." + "com"
            r_q = requests.get(
                f"https://{q_host}/v7/finance/quote",
                params={"symbols": tk_final},
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=4
            )
            if r_q.status_code == 200:
                res_list = r_q.json().get("quoteResponse", {}).get("result", [])
                if res_list and res_list[0].get("isin"):
                    isin_rez = str(res_list[0]["isin"]).strip().upper()
        except Exception:
            pass

    if not isin_rez and nume_rez:
        try:
            gleif_host = "api." + "gleif." + "org"
            r_g = requests.get(
                f"https://{gleif_host}/api/v1/lei-records",
                params={"filter[entity.legalName]": nume_rez, "page[size]": 3},
                timeout=4
            )
            if r_g.status_code == 200:
                data_g = r_g.json().get("data", [])
                if data_g:
                    lei_cod = data_g[0].get("id")
                    if lei_cod:
                        r_isin = requests.get(f"https://{gleif_host}/api/v1/lei-records/{lei_cod}/isins", timeout=4)
                        if r_isin.status_code == 200:
                            for item_i in r_isin.json().get("data", []):
                                cand = str(item_i.get("attributes", {}).get("isin") or "").strip().upper()
                                if len(cand) == 12 and cand[:2].isalpha() and cand[2:].isalnum():
                                    isin_rez = cand
                                    break
        except Exception:
            pass

    return tk_final, nume_rez, isin_rez, mon_auto

@st.cache_data(ttl=3600, show_spinner=False)
def preia_fundamentale_si_tehnice(tiker):
    tiker = tiker.replace(".US", "")
    rez = {"nume": None, "isin": None, "sector": None, "rsi": None, "sma200_pct": None, "div_rate": 0.0}
    if yf is not None:
        try:
            tk = yf.Ticker(tiker)
            try:
                isin_val = tk.isin
                if isin_val and str(isin_val) != "-":
                    rez["isin"] = str(isin_val).strip()
            except Exception:
                pass

            info = tk.info or {}
            rez["nume"] = info.get("shortName") or info.get("longName")
            rez["sector"] = info.get("sector") or ("ETF" if info.get("quoteType") == "ETF" else None)
            rez["div_rate"] = float(info.get("dividendRate") or 0.0)

            hist = tk.history(period="1y", auto_adjust=True)
            if hist is not None and len(hist) >= 20:
                close = hist["Close"].dropna()
                if len(close) >= 15:
                    delta = close.diff()
                    gain = delta.clip(lower=0).ewm(alpha=1/14, min_periods=14, adjust=False).mean()
                    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, min_periods=14, adjust=False).mean()
                    rs = gain / loss.replace(0, float("nan"))
                    rsi_val = (100 - (100 / (1 + rs))).iloc[-1]
                    if pd.notna(rsi_val):
                        rez["rsi"] = round(float(rsi_val), 1)
                if len(close) >= 200:
                    sma200 = float(close.tail(200).mean())
                    if sma200 > 0:
                        rez["sma200_pct"] = round((float(close.iloc[-1]) - sma200) / sma200 * 100.0, 2)
        except Exception:
            pass

    if rez["nume"] is None or rez["isin"] is None:
        _, n_fg, i_fg, _ = _rezolva_isin_sau_tiker(tiker)
        if rez["nume"] is None and n_fg:
            rez["nume"] = n_fg
        if rez["isin"] is None and i_fg:
            rez["isin"] = i_fg

    if any(rez[k] is None for k in ("nume", "sector", "rsi", "sma200_pct")):
        s, d = _scan_tradingview(tiker, ("description", "sector", "RSI", "close", "SMA200", "dividends_yield_current", "type"))
        if d:
            if rez["nume"] is None and d[0]:
                rez["nume"] = str(d[0]).strip()
            if rez["sector"] is None:
                if d[1]:
                    rez["sector"] = str(d[1]).strip()
                elif len(d) > 6 and str(d[6]).lower() in ("fund", "etf"):
                    rez["sector"] = "ETF"
            if rez["rsi"] is None and d[2] is not None:
                rez["rsi"] = round(float(d[2]), 1)
            if rez["sma200_pct"] is None and d[3] is not None and d[4] is not None and float(d[4]) > 0:
                rez["sma200_pct"] = round((float(d[3]) - float(d[4])) / float(d[4]) * 100.0, 2)
            if rez["div_rate"] == 0.0 and d[3] is not None and len(d) > 5 and d[5] is not None and float(d[5]) > 0:
                p_tv = float(d[3]) / 100.0 if s and s.startswith("LSE:") and float(d[3]) > 500 else float(d[3])
                rez["div_rate"] = round(p_tv * float(d[5]) / 100.0, 4)

    return rez

def extrage_tabele_din_fisiere(lista_fisiere):
    tabele = list()
    for item in lista_fisiere:
        nume = item["nume"].lower()
        buf = io.BytesIO(item["bytes"])
        if nume.endswith(".zip"):
            with zipfile.ZipFile(buf) as zf:
                for e in zf.namelist():
                    if not e.startswith("__MACOSX") and e.lower().endswith((".xlsx", ".csv")):
                        b = io.BytesIO(zf.read(e))
                        if e.lower().endswith(".xlsx"):
                            xls = pd.ExcelFile(b)
                            tabele.extend((s, pd.read_excel(xls, sheet_name=s, header=None)) for s in xls.sheet_names)
                        else:
                            tabele.append((e, pd.read_csv(b, header=None, sep=None, engine="python")))
        elif nume.endswith(".xlsx"):
            xls = pd.ExcelFile(buf)
            tabele.extend((s, pd.read_excel(xls, sheet_name=s, header=None)) for s in xls.sheet_names)
        elif nume.endswith(".csv"):
            tabele.append((nume, pd.read_csv(buf, header=None, sep=None, engine="python")))
    return tabele

def salveaza_csv_pe_github(nume_fisier, df):
    try:
        token = str(st.secrets.get("GITHUB_TOKEN", "")).strip()
        repo = str(st.secrets.get("GITHUB_REPO", "xlife20/portofolioXTB")).strip()
        repo = repo.replace("https://github.com", "").replace("http://github.com", "").strip("/")
        if not token:
            return False, "Lipsește GITHUB_TOKEN în Streamlit Secrets."

        host = "api." + "github." + "com"
        url = f"https://{host}/repos/{repo}/contents/{nume_fisier}"
        headers = {"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
        r_get = requests.get(url, headers=headers, timeout=10)
        sha = r_get.json().get("sha") if r_get.status_code == 200 else None

        continut_b64 = base64.b64encode(df.to_csv(index=False).encode("utf-8")).decode("utf-8")
        payload = {"message": f"Auto-update {nume_fisier} din import XTB", "content": continut_b64}
        if sha:
            payload["sha"] = sha

        r_put = requests.put(url, headers=headers, json=payload, timeout=10)
        if r_put.status_code in (200, 201):
            return True, "Salvat permanent pe GitHub."
        return False, f"Eroare GitHub ({r_put.status_code})"
    except Exception as e:
        return False, f"Eroare conexiune GitHub: {e}"

DEFAULT_UI_XTB = {
DEFAULT_UI_XTB = {
    "ordine_blocuri": ["KPI-uri", "Import / Export", "Filtre & Priorități", "Tabel Portofoliu"],
    "pozitie_import": "Stânga",
    "latime_import": 50,
    "font_butoane": 14,
    "inaltime_butoane": 38,
    "font_tabel": 13,
    "inaltime_tabel": 520,
}

def incarca_ui_xtb():
    cfg = DEFAULT_UI_XTB.copy()
    p_cfg = BASE_DIR / "ui_config_xtb.json"
    if p_cfg.exists():
        try:
            cfg.update(json.loads(p_cfg.read_text(encoding="utf-8")))
        except Exception:
            pass
    return cfg

def salveaza_ui_xtb_pe_github(cfg):
    try:
        token = str(st.secrets.get("GITHUB_TOKEN", "")).strip()
        repo = str(st.secrets.get("GITHUB_REPO", "xlife20/portofolioXTB")).strip()
        repo = repo.replace("https://github.com", "").replace("http://github.com", "").strip("/")
        if not token:
            return False, "Lipsește GITHUB_TOKEN în Streamlit Secrets."
        host = "api." + "github." + "com"
        url = f"https://{host}/repos/{repo}/contents/ui_config_xtb.json"
        headers = {"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
        r_get = requests.get(url, headers=headers, timeout=10)
        sha = r_get.json().get("sha") if r_get.status_code == 200 else None
        continut_b64 = base64.b64encode(json.dumps(cfg, indent=2, ensure_ascii=False).encode("utf-8")).decode("utf-8")
        payload = {"message": "Update design ui_config_xtb.json", "content": continut_b64}
        if sha:
            payload["sha"] = sha
        r_put = requests.put(url, headers=headers, json=payload, timeout=10)
        if r_put.status_code in (200, 201):
            return True, "✅ Aspectul a fost salvat permanent pe GitHub!"
        return False, f"Eroare GitHub ({r_put.status_code})"
    except Exception as e:
        return False, f"Eroare: {e}"

def _detecteaza_moneda_tiker(tiker_xtb, mon_default="USD"):
    if tiker_xtb in TIKERE_LSE_USD:
        return "USD"
    if tiker_xtb.endswith((".DE", ".MC", ".MI", ".PA", ".AS")):
        return "EUR"
    if tiker_xtb.endswith(".L"):
        return "GBP"
    return mon_default

@st.cache_data(ttl=86400, show_spinner=False)
def _istoric_fx_zilnic():
    fx_map = {"USD": {}, "GBP": {}}
    if yf is None:
        return fx_map
    for par, mon in (("EURUSD=X", "USD"), ("EURGBP=X", "GBP")):
        try:
            h = yf.Ticker(par).history(period="5y", interval="1d")
            if h is not None and not h.empty:
                for idx_dt, row in h.iterrows():
                    val_c = float(row["Close"])
                    if val_c > 0:
                        fx_map[mon][idx_dt.strftime("%Y-%m-%d")] = val_c
        except Exception:
            pass
    return fx_map

def _curs_la_data(fx_map, mon, dt_obj):
    if mon == "EUR":
        return 1.0
    fallback = 1.0775 if mon == "USD" else 0.8350
    serie = fx_map.get(mon, {})
    if not serie or dt_obj is None:
        return (1.0 / fallback) * 1.005
    for delta_zile in range(0, 7):
        cheie = (dt_obj - pd.Timedelta(days=delta_zile)).strftime("%Y-%m-%d")
        if cheie in serie:
            return (1.0 / serie[cheie]) * 1.005
    return (1.0 / fallback) * 1.005

def _extrage_cash_operations(tabele):
    rows_cash = []
    for _, raw in tabele:
        if raw is None or raw.empty:
            continue
        for hdr in range(len(raw)):
            linie_txt = " ".join(str(x).lower() for x in raw.iloc[hdr].values)
            if (any(k in linie_txt for k in ("type", "tipo"))
                    and any(k in linie_txt for k in ("time", "fecha", "hora"))
                    and any(k in linie_txt for k in ("amount", "importe", "suma"))
                    and "volume" not in linie_txt and "volumen" not in linie_txt):

                sub = raw.iloc[hdr + 1:].copy()
                sub.columns = [str(c).strip() for c in raw.iloc[hdr].values]
                col = lambda chei: next((c for c in sub.columns if any(k in c.lower() for k in chei)), None)

                c_typ = col(("type", "tipo"))
                c_tm = col(("time", "fecha", "hora", "data"))
                c_sym = col(("ticker", "symbol", "instrument", "símbolo"))
                c_amt = col(("amount", "importe", "suma"))
                if not (c_typ and c_tm and c_amt):
                    continue

                num_val = lambda val: pd.to_numeric(str(val).replace("€", "").replace("$", "").replace("£", "").replace(",", ".").strip(), errors="coerce") if pd.notna(val) else None

                for _, r in sub.iterrows():
                    primul_cel = str(r.iloc[0]).strip().lower()
                    if primul_cel in ("account number", "closed positions", "open positions", "total"):
                        break
                    tip = str(r.get(c_typ, "")).strip()
                    if not tip or tip.lower() in ("nan", "none", "total"):
                        continue
                    dt_val = pd.to_datetime(r.get(c_tm), dayfirst=True, errors="coerce")
                    amt_val = num_val(r.get(c_amt))
                    sym_val = str(r.get(c_sym, "")).strip() if c_sym and pd.notna(r.get(c_sym)) else ""
                    if pd.notna(dt_val) and pd.notna(amt_val):
                        rows_cash.append({
                            "Data": dt_val.strftime("%Y-%m-%d %H:%M:%S"),
                            "Luna": dt_val.strftime("%Y-%m"),
                            "Tip": tip,
                            "Simbol": sym_val,
                            "Suma": round(float(amt_val), 2),
                        })
    if not rows_cash:
        return pd.DataFrame()
    df_c = pd.DataFrame(rows_cash)
    df_c["Simbol"] = df_c["Simbol"].fillna("")
    df_c = df_c.drop_duplicates(subset=["Data", "Tip", "Simbol", "Suma"])
    return df_c.sort_values("Data").reset_index(drop=True)
def incarca_date_portofoliu():
    df_rec = pd.read_csv(BASE_DIR / "recomandate.csv")
    df_port = pd.read_csv(BASE_DIR / "portofoliu_baza.csv")
    data_start = DATA_START
    df_cash_nou = pd.DataFrame()
    rows_tranzactii = []

    if "fisiere_incarcate" in st.session_state and st.session_state["fisiere_incarcate"]:
        tabele = extrage_tabele_din_fisiere(st.session_state["fisiere_incarcate"])
        df_cash_nou = _extrage_cash_operations(tabele)
        map_rec = {t.partition(".")[0]: t for t in df_rec["Tiker"]}
        map_port = {t.partition(".")[0]: t for t in df_port["Tiker"]}
        fx_istoric = _istoric_fx_zilnic()
        upd = {}

        for foaie, raw in tabele:
            if raw is None or raw.empty:
                continue
            if any(x in foaie.lower() for x in ("closed", "cerrad", "cash", "efectivo")):
                continue

            for hdr in range(len(raw)):
                linie_txt = " ".join(str(x).lower() for x in raw.iloc[hdr].values)
                if "ticker" in linie_txt and "volume" in linie_txt and "open price" in linie_txt:
                    sub = raw.iloc[hdr + 1:].copy()
                    sub.columns = [str(c).strip() for c in raw.iloc[hdr].values]
                    col = lambda chei: next((c for c in sub.columns if any(k in c.lower() for k in chei)), None)

                    c_sym = col(("ticker", "symbol", "símbolo", "tiker"))
                    c_typ = col(("type", "tipo"))
                    c_dt = col(("open time", "hora", "fecha", "data"))
                    c_val = col(("value", "market", "mercado"))
                    c_pr = col(("net profit", "profit", "beneficio"))
                    c_vol = col(("volume", "volumen"))
                    c_op = col(("open price", "precio apertura"))
                    c_cur = col(("currency", "moneda", "divisa"))

                    if not c_sym:
                        continue

                    if c_dt:
                        dt = [d.date() for d in pd.to_datetime(sub[c_dt], dayfirst=True, errors="coerce").dropna() if date(2015, 1, 1) <= d.date() <= date.today()]
                        if dt:
                            data_start = min(data_start, min(dt))

                    mon_foaie = "EUR" if "eur" in foaie.lower() else ("GBP" if "gbp" in foaie.lower() else "USD")
                    num_val = lambda val: pd.to_numeric(str(val).replace("€", "").replace("$", "").replace("£", "").replace(",", ".").strip(), errors="coerce") if pd.notna(val) else None

                    for _, r in sub.iterrows():
                        primul_cel = str(r.iloc[0]).strip().lower()
                        if primul_cel in ("account number", "closed positions", "cash operations", "total"):
                            break

                        if c_typ:
                            tip_row = str(r.get(c_typ, "")).strip().upper()
                            if tip_row not in ("BUY", "SELL"):
                                continue

                        raw_sym = str(r.get(c_sym, "")).strip().upper()
                        if not raw_sym or raw_sym in ("NAN", "NONE", "TOTAL") or "CVR" in raw_sym or ("." not in raw_sym and len(raw_sym) >= 12):
                            continue

                        baza = raw_sym.partition(".")[0]
                        tiker_xtb = raw_sym.replace(".PL", ".DE").replace(".ES", ".MC").replace(".IT", ".MI").replace(".US", "")
                        if tiker_xtb.endswith(".UK"):
                            tiker_xtb = tiker_xtb[:-3] + ".L"

                        mon_detectata = _detecteaza_moneda_tiker(tiker_xtb, mon_foaie)
                        d = upd.setdefault(baza, {
                            "tiker": tiker_xtb, "mon": mon_detectata,
                            "inv": 0.0, "val": 0.0, "pr": 0.0, "vol": 0.0, "cost_tot": 0.0,
                            "fi": False, "fv": False, "fp": False
                        })
                        if c_cur and pd.notna(r.get(c_cur)):
                            m_txt = str(r.get(c_cur)).strip().upper()
                            if m_txt in ("EUR", "USD", "GBP") and tiker_xtb not in TIKERE_LSE_USD:
                                d["mon"] = m_txt

                        v_vol = num_val(r.get(c_vol)) if c_vol else None
                        v_op = num_val(r.get(c_op)) if c_op else None
                        v_val = num_val(r.get(c_val)) if c_val else None
                        v_pr = num_val(r.get(c_pr)) if c_pr else None
                        dt_row = pd.to_datetime(r.get(c_dt), dayfirst=True, errors="coerce") if c_dt else None

                        if pd.notna(v_vol):
                            d["vol"] += float(v_vol)
                            if pd.notna(v_op):
                                d["cost_tot"] += float(v_vol) * float(v_op)
                        if pd.notna(v_val):
                            d["val"] += float(v_val)
                            d["fv"] = True
                        if pd.notna(v_pr):
                            d["pr"] += float(v_pr)
                            d["fp"] = True

                        if pd.notna(v_val) and pd.notna(v_pr):
                            d["inv"] += float(v_val) - float(v_pr)
                            d["fi"] = True
                        elif pd.notna(v_vol) and pd.notna(v_op):
                            p_unit = float(v_op) / 100.0 if (d["mon"] == "GBP" and float(v_op) > 200) else float(v_op)
                            rata_fx_zi = _curs_la_data(fx_istoric, d["mon"], dt_row if pd.notna(dt_row) else None)
                            d["inv"] += float(v_vol) * p_unit * rata_fx_zi
                            d["fi"] = True

                        if pd.notna(v_vol) and pd.notna(v_op):
                            p_unit_orig = float(v_op) / 100.0 if (d["mon"] == "GBP" and float(v_op) > 200) else float(v_op)
                            rata_fx_tr = _curs_la_data(fx_istoric, d["mon"], dt_row if pd.notna(dt_row) else None)
                            p_unit_eur = round(p_unit_orig * rata_fx_tr, 4)
                            tot_eur = round(float(v_val) - float(v_pr), 2) if (pd.notna(v_val) and pd.notna(v_pr)) else round(float(v_vol) * p_unit_eur, 2)
                            if float(v_vol) > 0 and tot_eur > 0:
                                p_unit_eur = round(tot_eur / float(v_vol), 4)
                            rows_tranzactii.append({
                                "Tiker": tiker_xtb,
                                "Data": dt_row.strftime("%Y-%m-%d %H:%M:%S") if pd.notna(dt_row) else "",
                                "Cantitate": round(float(v_vol), 4),
                                "Pret_Orig": round(p_unit_orig, 4),
                                "Moneda": d["mon"],
                                "Pret_EUR": p_unit_eur,
                                "Total_EUR": tot_eur,
                            })

        noi_port = []
        for baza, d in upd.items():
            p_med = round(d["cost_tot"] / d["vol"], 4) if d["vol"] > 0 and d["cost_tot"] > 0 else 0.0
            if baza in map_rec:
                idx = df_rec["Tiker"] == map_rec[baza]
                if d["fi"]:
                    df_rec.loc[idx, "Investit Real"] = round(d["inv"], 2)
                if d["fv"]:
                    df_rec.loc[idx, "Valoare Piață"] = round(d["val"], 2)
                if d["fp"]:
                    df_rec.loc[idx, "Profit / Pierdere"] = round(d["pr"], 2)

            if baza in map_port:
                idx = df_port["Tiker"] == map_port[baza]
                df_port.loc[idx, "Mon."] = d["mon"]
                if d["fi"]:
                    df_port.loc[idx, "Valoare investită"] = round(d["inv"], 2)
                if d["fv"]:
                    df_port.loc[idx, "Valoare piață"] = round(d["val"], 2)
                if d["fp"]:
                    df_port.loc[idx, "Profit / Pierdere"] = round(d["pr"], 2)
                if d["vol"] > 0:
                    df_port.loc[idx, "Acțiuni"] = round(d["vol"], 4)
                if p_med > 0:
                    df_port.loc[idx, "Preț mediu"] = round(p_med, 2)
            elif d["vol"] > 0 or d["val"] > 0:
                noi_port.append({
                    "Tiker": d["tiker"], "Companie": d["tiker"],
                    "Acțiuni": round(d["vol"], 4), "Preț mediu": round(p_med, 2),
                    "Sector": "Import XTB", "RSI (14)": None, "vs SMA 200 %": None,
                    "Preț curent": round(p_med, 2), "Mon.": d["mon"],
                    "Valoare investită": round(d["inv"], 2),
                    "Valoare piață": round(d["val"], 2),
                    "Divid.": 0.0, "Divid. / an (Est.)": 0.0,
                    "Div. %": None, "YoC %": None,
                    "Profit / Pierdere": round(d["pr"], 2),
                    "Rand. %": round((d["pr"] / d["inv"] * 100.0), 2) if d["inv"] > 0 else 0.0,
                    "Pond. %": 0.0,
                    "DECIZIE": "POZIȚIE NOUĂ XTB", "PRIORITATE": "Medie",
                    "OBSERVAȚII / CE VERIFICI": "Adăugată automat la importul raportului XTB."
                })

        if noi_port:
            df_port = pd.concat([df_port, pd.DataFrame(noi_port)], ignore_index=True)

    for i, r in df_port.iterrows():
        t = r["Tiker"]
        lipsa_nume = pd.isna(r["Companie"]) or str(r["Companie"]).strip() in ("", t)
        lipsa_sec = pd.isna(r["Sector"]) or str(r["Sector"]).strip() in ("", "Import XTB")
        lipsa_teh = pd.isna(r["RSI (14)"]) or pd.isna(r["vs SMA 200 %"])
        if lipsa_nume or lipsa_sec or lipsa_teh:
            meta = preia_fundamentale_si_tehnice(t)
            if lipsa_nume and meta["nume"]:
                df_port.at[i, "Companie"] = meta["nume"]
            if lipsa_sec and meta["sector"]:
                df_port.at[i, "Sector"] = meta["sector"]
            if pd.isna(r["RSI (14)"]) and meta["rsi"] is not None:
                df_port.at[i, "RSI (14)"] = meta["rsi"]
            if pd.isna(r["vs SMA 200 %"]) and meta["sma200_pct"] is not None:
                df_port.at[i, "vs SMA 200 %"] = meta["sma200_pct"]
            if meta["div_rate"] > 0 and float(r["Acțiuni"]) > 0 and float(r.get("Divid. / an (Est.)", 0) or 0) == 0:
                df_port.at[i, "Divid. / an (Est.)"] = round(meta["div_rate"] * float(r["Acțiuni"]), 2)

    for i, r in df_rec.iterrows():
        t = r["Tiker"]
        lipsa_nume = pd.isna(r["Instrument / Companie"]) or str(r["Instrument / Companie"]).strip() in ("", t)
        lipsa_isin = pd.isna(r["ISIN"]) or str(r["ISIN"]).strip() in ("", "Import XTB", "—")
        if lipsa_nume or lipsa_isin:
            meta = preia_fundamentale_si_tehnice(t)
            if lipsa_nume and meta["nume"]:
                df_rec.at[i, "Instrument / Companie"] = meta["nume"]
            if lipsa_isin and meta["isin"]:
                df_rec.at[i, "ISIN"] = meta["isin"]

    toate_tikere = tuple(sorted(set(df_rec["Tiker"]).union(set(df_port["Tiker"]))))
    preturi_live, surse_live = preia_cotatii_live(toate_tikere)

    eur_usd = preturi_live.get("EURUSD=X", 1.0775)
    eur_gbp = preturi_live.get("EURGBP=X", 0.8350)
    fx_live = {
        "EUR": 1.0,
        "USD": (1.0 / eur_usd) * 0.995,
        "GBP": (1.0 / eur_gbp) * 0.995,
    }

    for i, r in df_port.iterrows():
        t = str(r["Tiker"]).strip()
        mon = _detecteaza_moneda_tiker(t, str(r["Mon."]).strip().upper())
        df_port.at[i, "Mon."] = mon
        if t in preturi_live:
            p_nou = preturi_live[t]
            df_port.at[i, "Preț curent"] = p_nou
            act = float(r["Acțiuni"])
            inv = float(r["Valoare investită"])
            val_noua = round(act * p_nou * fx_live.get(mon, 1.0), 2)
            if val_noua > 0:
                df_port.at[i, "Valoare piață"] = val_noua
                df_port.at[i, "Profit / Pierdere"] = round(val_noua - inv, 2)
                if inv > 0:
                    df_port.at[i, "Rand. %"] = round((val_noua - inv) / inv * 100.0, 2)
                div_an = float(df_port.at[i, "Divid. / an (Est.)"] or 0.0)
                if div_an > 0:
                    df_port.at[i, "Div. %"] = round(div_an / val_noua * 100.0, 2)
                    if inv > 0:
                        df_port.at[i, "YoC %"] = round(div_an / inv * 100.0, 2)

    tot_port = float(df_port["Valoare piață"].sum())
    if tot_port > 0:
        df_port["Pond. %"] = (df_port["Valoare piață"] / tot_port * 100.0).round(2)

    map_port_rows = df_port.set_index("Tiker").to_dict("index")
    for i, r in df_rec.iterrows():
        t = r["Tiker"]
        if t in preturi_live:
            df_rec.at[i, "Preț Ref."] = preturi_live[t]
        if t in map_port_rows:
            pr_row = map_port_rows[t]
            df_rec.at[i, "Mon."] = pr_row["Mon."]
            inv_port = float(pr_row["Valoare investită"] or 0.0)
            if inv_port == 0 and float(pr_row["Acțiuni"] or 0.0) > 0 and float(pr_row["Preț mediu"] or 0.0) > 0:
                inv_port = round(float(pr_row["Acțiuni"]) * float(pr_row["Preț mediu"]) * fx_live.get(pr_row["Mon."], 1.0), 2)
                df_port.loc[df_port["Tiker"] == t, "Valoare investită"] = inv_port
            if inv_port > 0:
                df_rec.at[i, "Investit Real"] = inv_port
            inv_final = float(df_rec.at[i, "Investit Real"] or 0.0)
            val_final = float(pr_row["Valoare piață"] or 0.0)
            if inv_final > 0 or val_final > 0:
                df_rec.at[i, "Valoare Piață"] = val_final
                df_rec.at[i, "Profit / Pierdere"] = round(val_final - inv_final, 2)

    if st.session_state.get("salveaza_gh_acum"):
        ok1, msg1 = salveaza_csv_pe_github("recomandate.csv", df_rec)
        ok2, msg2 = salveaza_csv_pe_github("portofoliu_baza.csv", df_port)
        if not df_cash_nou.empty:
            if (BASE_DIR / "cash_operations.csv").exists():
                df_cash_vechi = pd.read_csv(BASE_DIR / "cash_operations.csv").fillna({"Simbol": ""})
                df_cash_tot = pd.concat([df_cash_vechi, df_cash_nou], ignore_index=True).drop_duplicates(subset=["Data", "Tip", "Simbol", "Suma"]).sort_values("Data")
            else:
                df_cash_tot = df_cash_nou
            salveaza_csv_pe_github("cash_operations.csv", df_cash_tot)
        if rows_tranzactii:
            df_tr = pd.DataFrame(rows_tranzactii).drop_duplicates().sort_values("Data")
            salveaza_csv_pe_github("tranzactii_xtb.csv", df_tr)

        st.session_state["salveaza_gh_acum"] = False
        if ok1 and ok2:
            st.session_state["imp_status"] = ("success", "✅ Importat (poziții + dividende + depuneri) și salvat permanent pe GitHub!")
        else:
            st.session_state["imp_status"] = ("error", f"⚠️ Importat în sesiune, dar nesalvat pe GitHub: {msg1} / {msg2}")

    return df_rec, df_port, data_start, surse_live
def filtreaza_text(df, q_raw, col_nume, col_extra):
    q = q_raw.strip().lower()
    if not q:
        return df
    m_exact = df["Tiker"].str.lower().str.replace(r"\..*", "", regex=True) == q
    if m_exact.any():
        return df[m_exact]
    return df[
        df["Tiker"].str.lower().str.contains(q, na=False)
        | df[col_nume].str.lower().str.contains(q, na=False)
        | df[col_extra].str.lower().str.contains(q, na=False)
    ]

@st.fragment(run_every="60s")
def panou_live():
    if "ui_xtb" not in st.session_state:
        st.session_state["ui_xtb"] = incarca_ui_xtb()
    ui = st.session_state["ui_xtb"]

    st.markdown(f"""<style>
    div.stButton > button {{
        font-size: {ui['font_butoane']}px !important;
        min-height: {ui['inaltime_butoane']}px !important;
    }}
    table.stbl {{
        font-size: {ui['font_tabel']}px !important;
    }}
    .tbl-box {{
        max-height: {ui['inaltime_tabel']}px !important;
    }}
    </style>""", unsafe_allow_html=True)

    _, col_gear = st.columns((4.2, 0.8))
    with col_gear:
        show_ed = st.session_state.setdefault("show_ui_ed", False)
        if st.button("🎨 Personalizează", key="btn_toggle_ui_ed", use_container_width=True):
            st.session_state.show_ui_ed = not show_ed
            st.rerun(scope="fragment")

    if st.session_state.show_ui_ed:
        with st.container(border=True):
            st.markdown("**🎨 Editor Aspect & Poziție (modificările se văd instant)**")
            ec1, ec2, ec3 = st.columns((1.6, 1.2, 1.2))
            with ec1:
                noua_ordine = st.multiselect(
                    "Ordinea blocurilor pe pagină (de sus în jos):",
                    options=["KPI-uri", "Import / Export", "Filtre & Priorități", "Tabel Portofoliu"],
                    default=ui["ordine_blocuri"],
                    key="ed_ord_bloc"
                )
                if len(noua_ordine) == 4:
                    ui["ordine_blocuri"] = noua_ordine
                ui["pozitie_import"] = st.radio(
                    "Poziția butonului Importă Raport XTB:",
                    ["Stânga", "Dreapta"],
                    index=0 if ui["pozitie_import"] == "Stânga" else 1,
                    horizontal=True,
                    key="ed_poz_imp"
                )
            with ec2:
                ui["font_butoane"] = st.slider("Mărime scris butoane (px)", 11, 20, int(ui["font_butoane"]), key="ed_fb")
                ui["inaltime_butoane"] = st.slider("Înălțime butoane (px)", 30, 65, int(ui["inaltime_butoane"]), key="ed_hb")
                ui["latime_import"] = st.slider("Lățime buton Import (%)", 20, 80, int(ui["latime_import"]), key="ed_wi")
            with ec3:
                ui["font_tabel"] = st.slider("Mărime scris tabel (px)", 10, 18, int(ui["font_tabel"]), key="ed_ft")
                ui["inaltime_tabel"] = st.slider("Înălțime tabel (px)", 250, 850, int(ui["inaltime_tabel"]), step=20, key="ed_ht")

            sb1, sb2, _ = st.columns((1.3, 1.1, 2.6))
            if sb1.button("💾 Salvează Aspectul pe GitHub", type="primary", use_container_width=True, key="btn_save_ui"):
                ok_u, msg_u = salveaza_ui_xtb_pe_github(ui)
                if ok_u:
                    st.success(msg_u)
                else:
                    st.error(msg_u)
            if sb2.button("🔄 Resetează Implicit", use_container_width=True, key="btn_reset_ui"):
                st.session_state["ui_xtb"] = DEFAULT_UI_XTB.copy()
                st.rerun(scope="fragment")

    df_rec, df_port, data_start, surse_live = incarca_date_portofoliu()
    azi = date.today()
    ani, luni, zile = azi.year - data_start.year, azi.month - data_start.month, azi.day - data_start.day
    if zile < 0:
        luni, zile = luni - 1, zile + 30
    if luni < 0:
        ani, luni = ani - 1, luni + 12

    def render_kpi():
        inv_t = float(df_port["Valoare investită"].astype(float).sum())
        val_t = float(df_port["Valoare piață"].astype(float).sum())
        prof_t = val_t - inv_t
        rand_t = (prof_t / inv_t * 100.0) if inv_t > 0 else 0.0
        nr_yf = sum(1 for s in surse_live.values() if s == "YF")
        nr_tv = sum(1 for s in surse_live.values() if s == "TV")

        c_data, c_timp, c_inv, c_val, c_rand, c_prof = st.columns((1.0, 1.25, 1.15, 1.15, 1.0, 1.05))
        c_data.markdown(f"<div style='font-size:1.55rem;font-weight:700;padding-top:16px;white-space:nowrap;'>{data_start.strftime('%d.%m.%Y')}</div>", unsafe_allow_html=True)
        sec_ramase = 60 - (int(time.time()) % 60)
        with c_timp:
            st.markdown(f"<div class='pill'>&uarr; {ani} {'an' if ani==1 else 'ani'}, {luni} {'lună' if luni==1 else 'luni'}, {zile} {'zi' if zile==1 else 'zile'}</div>", unsafe_allow_html=True)
            st.markdown(f"<div id='live-cd' class='timer-pill'>🔄 Live {sec_ramase}s (YF:{nr_yf} TV:{nr_tv})</div>", unsafe_allow_html=True)
            components.html(f"""<script>
            const el = window.parent.document.getElementById('live-cd');
            if (el) {{
                clearInterval(window._liveTimer);
                const upd = () => {{
                    const s = 60 - (Math.floor(Date.now() / 1000) % 60);
                    el.innerText = '🔄 Live ' + s + 's (YF:{nr_yf} TV:{nr_tv})';
                }};
                upd();
                window._liveTimer = setInterval(upd, 1000);
            }}
            </script>""", height=0)

        for col, titlu, val, clr in (
            (c_inv, "Sumă Reală Investită", f"{inv_t:.2f} €", "#f1f5f9"),
            (c_val, "Valoare Actuală", f"{val_t:.2f} €", "#f1f5f9"),
            (c_rand, "Randament", f"{rand_t:+.2f}%", "#4ade80" if rand_t >= 0 else "#f87171"),
            (c_prof, "Profit", f"{prof_t:+.2f} €", "#4ade80" if prof_t >= 0 else "#f87171")
        ):
            col.markdown(f"<div class='kpi'><div style='font-size:0.74rem;color:#94a3b8;text-transform:uppercase;margin-bottom:2px;'>{titlu}</div><div style='font-size:1.45rem;font-weight:700;line-height:1.15;color:{clr};'>{val}</div></div>", unsafe_allow_html=True)
        st.divider()

    def render_import_export():
        imp = st.session_state.setdefault("imp", False)
        exp = st.session_state.setdefault("exp", False)
        w_imp = int(ui["latime_import"])
        w_exp = 100 - w_imp

        if ui["pozitie_import"] == "Stânga":
            c_left, c_right = st.columns((w_imp, w_exp))
            if c_left.button("📤 Importă Raport XTB", key="btn_imp_xtb", use_container_width=True):
                st.session_state.imp = not imp
                st.rerun(scope="fragment")
            if c_right.button("📥 Exportă Date", key="btn_exp_xtb", use_container_width=True):
                st.session_state.exp = not exp
                st.rerun(scope="fragment")
        else:
            c_left, c_right = st.columns((w_exp, w_imp))
            if c_left.button("📥 Exportă Date", key="btn_exp_xtb", use_container_width=True):
                st.session_state.exp = not exp
                st.rerun(scope="fragment")
            if c_right.button("📤 Importă Raport XTB", key="btn_imp_xtb", use_container_width=True):
                st.session_state.imp = not imp
                st.rerun(scope="fragment")

        if "imp_status" in st.session_state and st.session_state["imp_status"]:
            st_tip, st_txt = st.session_state["imp_status"]
            if st_tip == "success":
                st.success(st_txt)
            else:
                st.error(st_txt)

        if st.session_state.imp:
            with st.container(border=True):
                lista_fis = st.file_uploader(
                    "Încarcă arhiva .zip sau fișierele .xlsx / .csv descărcate din XTB:",
                    type=("zip", "xlsx", "csv"),
                    accept_multiple_files=True,
                    key="xtb_multi_uploader"
                )
                if lista_fis and st.button("Procesează și Actualizează", type="primary", key="btn_proceseaza_xtb"):
                    try:
                        fisiere_pregatite = [{"nume": f.name, "bytes": f.getvalue()} for f in lista_fis]
                        if not extrage_tabele_din_fisiere(fisiere_pregatite):
                            raise ValueError("Nu s-au găsit tabele valide.")
                        st.session_state["fisiere_incarcate"] = fisiere_pregatite
                        st.session_state["salveaza_gh_acum"] = True
                        nume_lista = ", ".join(f["nume"] for f in fisiere_pregatite)
                        st.session_state["imp_status"] = ("success", f"✅ Upload reușit: **{nume_lista}**")
                        st.session_state.imp = False
                    except Exception as err:
                        st.session_state["imp_status"] = ("error", f"❌ Upload eșuat: {err}")
                    st.rerun(scope="fragment")

        if st.session_state.exp:
            c_csv, c_xls, _ = st.columns((1.1, 1.1, 2.8))
            nume_fis = f"portofoliu_complet_{azi}"
            with c_csv:
                st.download_button("⬇️ Descarcă CSV Complet", data=df_port.to_csv(index=False).encode("utf-8-sig"), file_name=f"{nume_fis}.csv", mime="text/csv", use_container_width=True, key="dl_csv_btn")
            with c_xls:
                buf_xls = io.BytesIO()
                with pd.ExcelWriter(buf_xls, engine="openpyxl") as writer:
                    df_port.to_excel(writer, index=False, sheet_name="Portofoliu")
                st.download_button("⬇️ Descarcă Excel Complet", data=buf_xls.getvalue(), file_name=f"{nume_fis}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True, key="dl_xls_btn")

    def render_filtre():
        st.markdown(f"<h4 style='margin:0.4rem 0;'>📁 Portofoliu Complet — {len(df_port)} Poziții</h4>", unsafe_allow_html=True)
        opt_p = ("Foarte ridicată", "Ridicată", "Medie", "Scăzută")
        sel_p = st.session_state.setdefault("f_prio", list(opt_p))
        for c, p in zip(st.columns(4), opt_p):
            if c.button(f"{'✅ ' if p in sel_p else ''}{p}", key=f"bp_{p}", use_container_width=True):
                if p in sel_p:
                    sel_p.remove(p)
                else:
                    sel_p.append(p)
                st.rerun(scope="fragment")

        df_tmp = df_port[df_port["PRIORITATE"].isin(sel_p)].copy()
        if "Preț mediu" in df_tmp.columns and "Preț curent" in df_tmp.columns:
            df_tmp["vs Preț Mediu %"] = (df_tmp["Preț curent"] - df_tmp["Preț mediu"]) / df_tmp["Preț mediu"] * 100.0

        cond = {
            "RSI ≤ 30": df_tmp["RSI (14)"] <= 30,
            "Sub SMA 200": df_tmp["vs SMA 200 %"] < 0,
            "Scădere ≥ 5% vs Mediu": df_tmp["vs Preț Mediu %"] <= -5.0,
            "Scădere ≥ 10% vs Mediu": df_tmp["vs Preț Mediu %"] <= -10.0,
            "Scădere ≥ 15% vs Mediu": df_tmp["vs Preț Mediu %"] <= -15.0,
        }
        sel = st.session_state.setdefault("f_univ", list())
        for i, (c, opt) in enumerate(zip(st.columns(5), cond)):
            if c.button(f"{'✅ ' if opt in sel else ''}{opt}", key=f"f_comp_{i}", use_container_width=True):
                if opt in sel:
                    sel.remove(opt)
                else:
                    sel.append(opt)
                st.rerun(scope="fragment")

        if sel:
            mask = pd.Series(True, index=df_tmp.index)
            for o in sel:
                mask = mask & cond[o].fillna(False)
            df_tmp = df_tmp[mask]

        c_search_c, _ = st.columns((1.15, 3.85))
        with c_search_c:
            q_comp = st.text_input("Caută în Portofoliu Complet", placeholder="🔍 Caută tiker...", label_visibility="collapsed", key="q_comp")
        st.session_state["_df_xtb_filtrat"] = filtreaza_text(df_tmp, q_comp, "Companie", "Sector")

    def render_tabel():
        df_f = st.session_state.get("_df_xtb_filtrat", df_port)
        if df_f.empty:
            st.info("Nicio poziție din portofoliu nu îndeplinește criteriile selectate.")
        else:
            afiseaza_tabel(df_f.drop(columns=["vs Preț Mediu %"], errors="ignore"), {
                "Preț mediu": "{:.2f}", "Preț curent": "{:.2f}",
                "Valoare investită": "{:.2f}", "Valoare piață": "{:.2f}",
                "Profit / Pierdere": "{:+.2f}", "Rand. %": "{:+.2f}%", "Pond. %": "{:.2f}%"
            })

    if "_df_xtb_filtrat" not in st.session_state:
        st.session_state["_df_xtb_filtrat"] = df_port

    mapa_blocuri = {
        "KPI-uri": render_kpi,
        "Import / Export": render_import_export,
        "Filtre & Priorități": render_filtre,
        "Tabel Portofoliu": render_tabel,
    }
    for nume_bloc in ui["ordine_blocuri"]:
        if nume_bloc in mapa_blocuri:
            mapa_blocuri[nume_bloc]()

panou_live()

import base64
from datetime import date
import io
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

st.set_page_config(page_title="Portofoliu Investiții", layout="wide")
DATA_START = date(2025, 2, 11)
BASE_DIR = Path(__file__).parent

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
        repo = str(st.secrets.get("GITHUB_REPO", "xlife20/cheltuieli")).strip()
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
    df_rec, df_port, data_start, surse_live = incarca_date_portofoliu()
    azi = date.today()
    ani, luni, zile = azi.year - data_start.year, azi.month - data_start.month, azi.day - data_start.day
    if zile < 0:
        luni, zile = luni - 1, zile + 30
    if luni < 0:
        ani, luni = ani - 1, luni + 12

    df_rec["Investit EUR (Real)"] = df_rec["Investit Real"].astype(float)
    df_rec["Valoare EUR (Real)"] = df_rec["Valoare Piață"].astype(float)

    inv_t = float(df_rec["Investit EUR (Real)"].sum())
    val_t = float(df_rec["Valoare EUR (Real)"].sum())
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
    sec = st.session_state.setdefault("sec", "rec")
    imp = st.session_state.setdefault("imp", False)
    exp = st.session_state.setdefault("exp", False)

    b1, b2, b3, b4 = st.columns(4)
    if b1.button("⭐ Portofoliu Recomandat", use_container_width=True):
        st.session_state.sec = None if sec == "rec" else "rec"
        st.rerun(scope="fragment")
    if b2.button("📁 Portofoliu Complet", use_container_width=True):
        st.session_state.sec = None if sec == "comp" else "comp"
        st.rerun(scope="fragment")
    if b3.button("📤 Importă Raport XTB", use_container_width=True):
        st.session_state.imp = not imp
        st.rerun(scope="fragment")
    if b4.button("📥 Exportă Date", use_container_width=True):
        st.session_state.exp = not exp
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
            if lista_fis:
                if st.button("Procesează și Actualizează", type="primary", key="btn_proceseaza_xtb"):
                    try:
                        fisiere_pregatite = [{"nume": f.name, "bytes": f.getvalue()} for f in lista_fis]
                        tabele_test = extrage_tabele_din_fisiere(fisiere_pregatite)
                        if not tabele_test:
                            raise ValueError("Nu s-au găsit tabele valide (.xlsx / .csv) în fișierele selectate.")

                        st.session_state["fisiere_incarcate"] = fisiere_pregatite
                        st.session_state["salveaza_gh_acum"] = True
                        nume_lista = ", ".join(f["nume"] for f in fisiere_pregatite)
                        st.session_state["imp_status"] = (
                            "success",
                            f"✅ Upload și actualizare reușite ({len(fisiere_pregatite)} fișiere): **{nume_lista}**"
                        )
                        st.session_state.imp = False
                    except Exception as err:
                        st.session_state["imp_status"] = (
                            "error",
                            f"❌ Upload eșuat: {type(err).__name__} — {err}"
                        )
                    st.rerun(scope="fragment")

    if st.session_state.exp:
        c_sel, c_csv, c_xls = st.columns((2.2, 1.0, 1.0))
        with c_sel:
            alegere_exp = st.selectbox(
                "Alege tabelul pentru export",
                (
                    "⭐ Portofoliu Recomandat (Planuri Unite)",
                    "📋 Plan XTB Investiții (Poziții Plan)",
                    "📁 Portofoliu Complet (Toate Pozițiile)",
                ),
                label_visibility="collapsed",
                key="sel_export_tbl",
            )

        if alegere_exp.startswith("⭐"):
            df_exp = df_rec.merge(
                df_port[["Tiker", "Acțiuni", "RSI (14)", "vs SMA 200 %", "Preț mediu", "Preț curent"]],
                on="Tiker", how="left"
            ).rename(columns={"Acțiuni": "Acțiuni deținute"})
            df_exp["vs Preț Mediu %"] = ((df_exp["Preț curent"] - df_exp["Preț mediu"]) / df_exp["Preț mediu"] * 100.0).round(2)
            m1 = df_exp["Plan XTB / Categorie"].str.startswith("Plan 1")
            m2 = df_exp["Plan XTB / Categorie"].str.startswith("Plan 2")
            unite = list()
            for nume_p, m in (("PLAN 1", m1), ("PLAN 2", m2)):
                sp = df_exp[m]
                if not sp.empty:
                    unite.append({
                        "Tiker": nume_p, "ISIN": "Plan XTB",
                        "Instrument / Companie": " + ".join(sp["Tiker"]),
                        "Acțiuni deținute": round(sp["Acțiuni deținute"].fillna(0).sum(), 4),
                        "Valoare Piață": round(sp["Valoare Piață"].sum(), 2),
                        "Mon.": "EUR",
                        "Investit EUR (Real)": round(sp["Investit EUR (Real)"].sum(), 2),
                        "Valoare EUR (Real)": round(sp["Valoare EUR (Real)"].sum(), 2),
                        "Profit / Pierdere": round(sp["Profit / Pierdere"].sum(), 2),
                        "RSI (14)": round(sp["RSI (14)"].mean(), 1) if sp["RSI (14)"].notna().any() else None,
                        "vs SMA 200 %": round(sp["vs SMA 200 %"].mean(), 2) if sp["vs SMA 200 %"].notna().any() else None,
                        "Mod Execuție": sp["Mod Execuție"].iloc[0],
                    })
            df_exp = pd.concat([pd.DataFrame(unite), df_exp[~(m1 | m2)]], ignore_index=True)
            nume_fis = f"portofoliu_recomandat_{azi}"
        elif alegere_exp.startswith("📋"):
            df_exp = df_rec[df_rec["Plan XTB / Categorie"].str.startswith("Plan ")].merge(
                df_port[["Tiker", "Acțiuni", "RSI (14)", "vs SMA 200 %", "Preț mediu", "Preț curent"]],
                on="Tiker", how="left"
            ).rename(columns={"Acțiuni": "Acțiuni deținute"})
            df_exp["vs Preț Mediu %"] = ((df_exp["Preț curent"] - df_exp["Preț mediu"]) / df_exp["Preț mediu"] * 100.0).round(2)
            nume_fis = f"plan_xtb_investitii_{azi}"
        else:
            df_exp = df_port.copy()
            nume_fis = f"portofoliu_complet_{azi}"

        with c_csv:
            st.download_button(
                "⬇️ Descarcă CSV",
                data=df_exp.to_csv(index=False).encode("utf-8-sig"),
                file_name=f"{nume_fis}.csv",
                mime="text/csv",
                use_container_width=True,
                key="dl_csv_btn",
            )
        with c_xls:
            buf_xls = io.BytesIO()
            with pd.ExcelWriter(buf_xls, engine="openpyxl") as writer:
                df_exp.to_excel(writer, index=False, sheet_name="Portofoliu")
            st.download_button(
                "⬇️ Descarcă Excel",
                data=buf_xls.getvalue(),
                file_name=f"{nume_fis}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
                key="dl_xls_btn",
            )

    cols_std = (
        "Tiker", "ISIN", "Instrument / Companie", "Acțiuni deținute",
        "Valoare Piață", "Mon.", "Investit EUR (Real)", "Valoare EUR (Real)",
        "Profit / Pierdere", "RSI (14)", "vs SMA 200 %", "Preț mediu",
        "Preț curent", "vs Preț Mediu %", "Mod Execuție"
    )
    fmt_std = {
        "Acțiuni deținute": "{:.4f}", "Valoare Piață": "{:.2f}",
        "Investit EUR (Real)": "{:.2f} €", "Valoare EUR (Real)": "{:.2f} €",
        "Profit / Pierdere": "{:+.2f}", "RSI (14)": "{:.1f}",
        "vs SMA 200 %": "{:+.2f}%", "Preț mediu": "{:.2f}",
        "Preț curent": "{:.2f}", "vs Preț Mediu %": "{:+.2f}%"
    }

    def aplica_filtre_tehnice(df_in, cheie_prefix):
        if "vs Preț Mediu %" not in df_in.columns and "Preț mediu" in df_in.columns and "Preț curent" in df_in.columns:
            df_in = df_in.copy()
            df_in["vs Preț Mediu %"] = (df_in["Preț curent"] - df_in["Preț mediu"]) / df_in["Preț mediu"] * 100.0

        cond = {
            "RSI ≤ 30": df_in["RSI (14)"] <= 30,
            "Sub SMA 200": df_in["vs SMA 200 %"] < 0,
            "Scădere ≥ 5% vs Mediu": df_in["vs Preț Mediu %"] <= -5.0,
            "Scădere ≥ 10% vs Mediu": df_in["vs Preț Mediu %"] <= -10.0,
            "Scădere ≥ 15% vs Mediu": df_in["vs Preț Mediu %"] <= -15.0,
        }
        sel = st.session_state.setdefault("f_univ", list())
        for i, (c, opt) in enumerate(zip(st.columns(5), cond)):
            if c.button(f"{'✅ ' if opt in sel else ''}{opt}", key=f"{cheie_prefix}_{i}", use_container_width=True):
                if opt in sel:
                    sel.remove(opt)
                else:
                    sel.append(opt)
                st.rerun(scope="fragment")

        if sel:
            mask = pd.Series(True, index=df_in.index)
            for o in sel:
                mask = mask & cond[o].fillna(False)
            df_in = df_in[mask]
        return df_in

    if st.session_state.sec == "rec":
        ext = df_rec.merge(
            df_port[["Tiker", "Acțiuni", "RSI (14)", "vs SMA 200 %", "Preț mediu", "Preț curent"]],
            on="Tiker", how="left"
        ).rename(columns={"Acțiuni": "Acțiuni deținute"})
        ext["vs Preț Mediu %"] = (ext["Preț curent"] - ext["Preț mediu"]) / ext["Preț mediu"] * 100.0
        for idx_r, r_row in ext.iterrows():
            if pd.isna(r_row["RSI (14)"]) or pd.isna(r_row["vs SMA 200 %"]) or pd.isna(r_row["Preț curent"]):
                meta_r = preia_fundamentale_si_tehnice(r_row["Tiker"])
                if pd.isna(r_row["RSI (14)"]) and meta_r["rsi"] is not None:
                    ext.at[idx_r, "RSI (14)"] = meta_r["rsi"]
                if pd.isna(r_row["vs SMA 200 %"]) and meta_r["sma200_pct"] is not None:
                    ext.at[idx_r, "vs SMA 200 %"] = meta_r["sma200_pct"]
                if pd.isna(r_row["Preț curent"]) and pd.notna(r_row["Preț Ref."]):
                    ext.at[idx_r, "Preț curent"] = r_row["Preț Ref."]
            if pd.isna(r_row["Acțiuni deținute"]):
                ext.at[idx_r, "Acțiuni deținute"] = 0.0

        mask_p1 = ext["Plan XTB / Categorie"].str.startswith("Plan 1")
        mask_p2 = ext["Plan XTB / Categorie"].str.startswith("Plan 2")
        randuri_unite = list()
        for idx_p, m in (("PLAN 1", mask_p1), ("PLAN 2", mask_p2)):
            sub_p = ext[m]
            if not sub_p.empty:
                randuri_unite.append({
                    "Tiker": idx_p,
                    "ISIN": "Plan XTB",
                    "Instrument / Companie": " + ".join(sub_p["Tiker"]),
                    "Acțiuni deținute": round(sub_p["Acțiuni deținute"].fillna(0).sum(), 4),
                    "Valoare Piață": round(sub_p["Valoare Piață"].sum(), 2),
                    "Mon.": "EUR",
                    "Investit EUR (Real)": round(sub_p["Investit EUR (Real)"].sum(), 2),
                    "Valoare EUR (Real)": round(sub_p["Valoare EUR (Real)"].sum(), 2),
                    "Profit / Pierdere": round(sub_p["Profit / Pierdere"].sum(), 2),
                    "RSI (14)": round(sub_p["RSI (14)"].mean(), 1) if sub_p["RSI (14)"].notna().any() else None,
                    "vs SMA 200 %": round(sub_p["vs SMA 200 %"].mean(), 2) if sub_p["vs SMA 200 %"].notna().any() else None,
                    "Preț mediu": None,
                    "Preț curent": None,
                    "vs Preț Mediu %": None,
                    "Mod Execuție": sub_p["Mod Execuție"].iloc[0]
                })
        ext_unit = pd.concat([pd.DataFrame(randuri_unite), ext[~(mask_p1 | mask_p2)]], ignore_index=True)
        st.page_link("pages/2_Bolsa_Dashboard.py", label="📊 Deschide Bolsa Dashboard")

        st.markdown(f"<h4 style='margin:0.4rem 0;'>⭐ Portofoliu Recomandat — {len(ext_unit)} Poziții (Planuri Unite)</h4>", unsafe_allow_html=True)
        ext_unit = aplica_filtre_tehnice(ext_unit, "f_rec")

        c_search, c_plan, c_edit, _ = st.columns((1.15, 1.35, 1.25, 1.25))
        with c_search:
            q_rec = st.text_input("Caută", placeholder="🔍 Caută tiker...", label_visibility="collapsed", key="q_rec")
        with c_plan:
            if st.button("📋 Plan XTB Investiții", key="btn_plan_xtb", use_container_width=True):
                st.session_state.sec = "plan"
                st.rerun(scope="fragment")
        with c_edit:
            edit_rec = st.session_state.setdefault("edit_rec", False)
            if st.button("⚙️ Editează Lista", key="btn_edit_rec", use_container_width=True):
                st.session_state.edit_rec = not edit_rec
                st.rerun(scope="fragment")

        if st.session_state.edit_rec:
            with st.container(border=True):
                c_add1, c_add2 = st.columns((3.8, 1.2))
                t_nou_raw = c_add1.text_input(
                    "Tiker sau ISIN",
                    placeholder="Scrie Tiker sau ISIN (ex: MSFT, EUNL.DE, US5949181045)...",
                    label_visibility="collapsed",
                    key="in_tiker_nou"
                ).strip()

                sugestii = _cauta_sugestii_yf(t_nou_raw) if len(t_nou_raw) >= 2 else []
                ales_din_lista = None
                if sugestii:
                    opt_sug = ["— Selectează din sugestii (sau apasă direct Adaugă) —"] + [s["eticheta"] for s in sugestii]
                    sel_sug = c_add1.selectbox("Sugestii găsite", opt_sug, label_visibility="collapsed", key="sel_sug_auto")
                    if sel_sug != opt_sug[0]:
                        ales_din_lista = next((s for s in sugestii if s["eticheta"] == sel_sug), None)

                if c_add2.button("➕ Adaugă", type="primary", use_container_width=True, key="btn_add_rec"):
                    cod_de_adaugat = ales_din_lista["tiker"] if ales_din_lista else t_nou_raw
                    if not cod_de_adaugat:
                        st.warning("Introdu un Tiker sau un ISIN valid.")
                    else:
                        t_rez, nume_rez, isin_rez, mon_auto = _rezolva_isin_sau_tiker(cod_de_adaugat)
                        if ales_din_lista:
                            nume_rez = ales_din_lista["nume"] or nume_rez
                            isin_rez = ales_din_lista["isin"] or isin_rez
                            mon_auto = ales_din_lista["mon"] or mon_auto

                        if t_rez in set(df_rec["Tiker"].str.upper()):
                            st.warning(f"Instrumentul {t_rez} există deja în Portofoliu Recomandat.")
                        else:
                            meta_nou = preia_fundamentale_si_tehnice(t_rez)
                            pret_map, _ = preia_cotatii_live((t_rez,))
                            p_ref = pret_map.get(t_rez)
                            isin_final = isin_rez or meta_nou["isin"] or "—"
                            nume_final = nume_rez or meta_nou["nume"] or t_rez

                            inv_init, val_init, prof_init = 0.0, 0.0, 0.0
                            if t_rez in set(df_port["Tiker"].str.upper()):
                                r_p = df_port[df_port["Tiker"].str.upper() == t_rez].iloc[0]
                                inv_init = float(r_p["Valoare investită"] or 0.0)
                                val_init = float(r_p["Valoare piață"] or 0.0)
                                prof_init = round(val_init - inv_init, 2)

                            rand_nou = pd.DataFrame([{
                                "Tiker": t_rez,
                                "ISIN": isin_final,
                                "Instrument / Companie": nume_final,
                                "Plan XTB / Categorie": "Poziție Recomandată",
                                "Alocare Plan": "Individual",
                                "Investit Real": inv_init,
                                "Valoare Piață": val_init,
                                "Mon.": mon_auto,
                                "Profit / Pierdere": prof_init,
                                "Preț Ref.": p_ref,
                                "Zona 1 (-3%)": None,
                                "Zona 2 (-6%)": None,
                                "Mod Execuție": "Păstrează; monitorizează"
                            }])
                            df_rec_upd = pd.concat([df_rec.drop(columns=["Investit EUR (Real)", "Valoare EUR (Real)"], errors="ignore"), rand_nou], ignore_index=True)
                            ok_gh, msg_gh = salveaza_csv_pe_github("recomandate.csv", df_rec_upd)
                            if ok_gh:
                                st.session_state["imp_status"] = ("success", f"✅ Adăugat **{t_rez}** | ISIN: **{isin_final}** ({mon_auto}) și salvat pe GitHub!")
                            else:
                                st.session_state["imp_status"] = ("error", f"⚠️ Eroare salvare GitHub: {msg_gh}")
                            st.rerun(scope="fragment")

                c_del1, c_del2 = st.columns((3.8, 1.2))
                opt_del = [f"{r['Tiker']} | {r['ISIN']} — {r['Instrument / Companie']}" for _, r in df_rec.iterrows()]
                sel_del = c_del1.selectbox("Selectează tiker de șters", opt_del, label_visibility="collapsed", key="sel_del_rec")
                if c_del2.button("🗑️ Șterge", use_container_width=True, key="btn_del_rec"):
                    t_del = sel_del.split(" | ")[0].strip()
                    df_rec_upd = df_rec[df_rec["Tiker"] != t_del].drop(columns=["Investit EUR (Real)", "Valoare EUR (Real)"], errors="ignore")
                    ok_gh, msg_gh = salveaza_csv_pe_github("recomandate.csv", df_rec_upd)
                    if ok_gh:
                        st.session_state["imp_status"] = ("success", f"🗑️ Tikerul **{t_del}** a fost șters și salvat pe GitHub!")
                    else:
                        st.session_state["imp_status"] = ("error", f"⚠️ Eroare salvare GitHub: {msg_gh}")
                    st.rerun(scope="fragment")

        if q_rec:
            q = q_rec.strip().lower()
            ext_unit = ext_unit[
                ext_unit["Tiker"].str.lower().str.contains(q, na=False)
                | ext_unit["Instrument / Companie"].str.lower().str.contains(q, na=False)
                | ext_unit["ISIN"].str.lower().str.contains(q, na=False)
            ]

        if ext_unit.empty:
            st.info("Nicio poziție nu îndeplinește criteriile selectate.")
        else:
            afiseaza_tabel(ext_unit[list(cols_std)], fmt_std)

    elif st.session_state.sec == "plan":
        df_planuri = df_rec[df_rec["Plan XTB / Categorie"].str.startswith("Plan ")].merge(
            df_port[["Tiker", "Acțiuni", "RSI (14)", "vs SMA 200 %", "Preț mediu", "Preț curent"]],
            on="Tiker", how="left"
        ).rename(columns={"Acțiuni": "Acțiuni deținute"})
        df_planuri["vs Preț Mediu %"] = (df_planuri["Preț curent"] - df_planuri["Preț mediu"]) / df_planuri["Preț mediu"] * 100.0
        st.markdown(f"<h4 style='margin:0.4rem 0;'>📋 Plan XTB Investiții — {len(df_planuri)} Poziții</h4>", unsafe_allow_html=True)

        df_planuri = aplica_filtre_tehnice(df_planuri, "f_plan")

        c_search_p, c_back_p, _ = st.columns((1.15, 1.35, 2.5))
        with c_search_p:
            q_plan = st.text_input("Caută în planuri", placeholder="🔍 Caută tiker...", label_visibility="collapsed", key="q_plan")
        with c_back_p:
            if st.button("✅ Plan XTB Investiții", key="btn_plan_close", use_container_width=True):
                st.session_state.sec = "rec"
                st.rerun(scope="fragment")

        df_planuri = filtreaza_text(df_planuri, q_plan, "Instrument / Companie", "Plan XTB / Categorie")
        if df_planuri.empty:
            st.info("Nicio poziție din planuri nu îndeplinește criteriile selectate.")
        else:
            afiseaza_tabel(df_planuri[list(cols_std)], fmt_std)

    elif st.session_state.sec == "comp":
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

        df_f = df_port[df_port["PRIORITATE"].isin(sel_p)].copy()
        df_f = aplica_filtre_tehnice(df_f, "f_comp")

        c_search_c, _ = st.columns((1.15, 3.85))
        with c_search_c:
            q_comp = st.text_input("Caută în Portofoliu Complet", placeholder="🔍 Caută tiker...", label_visibility="collapsed", key="q_comp")

        df_f = filtreaza_text(df_f, q_comp, "Companie", "Sector")
        if df_f.empty:
            st.info("Nicio poziție din portofoliu nu îndeplinește criteriile selectate.")
        else:
            afiseaza_tabel(df_f.drop(columns=["vs Preț Mediu %"], errors="ignore"), {
                "Preț mediu": "{:.2f}", "Preț curent": "{:.2f}",
                "Valoare investită": "{:.2f}", "Valoare piață": "{:.2f}",
                "Profit / Pierdere": "{:+.2f}", "Rand. %": "{:+.2f}%", "Pond. %": "{:.2f}%"
            })

panou_live()

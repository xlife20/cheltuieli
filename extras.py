from datetime import date
import io
import zipfile
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import yfinance as yf

st.set_page_config(page_title="Portofoliu Investiții", layout="wide")

DATA_PRIMA_INVESTITIE = date(2025, 2, 11)

coloane_recomandat = [
    "Tiker", "ISIN", "Instrument / Companie", "Plan XTB / Categorie",
    "Alocare Plan", "Investit Real", "Valoare Piață", "Mon.",
    "Profit / Pierdere", "Preț Ref.", "Zona 1 (-3%)", "Zona 2 (-6%)", "Mod Execuție"
]

date_recomandat = [
    ["SXR8.DE", "IE00B5BMR087", "iShares Core S&P 500 ETF", "Plan 1: sp500 nasdaq100", "80% din plan", 23.76, 28.37, "EUR", 4.61, 718.30, 700.0, 675.0, "Manual la retroceso (urmărești SXR8.DE)"],
    ["SXRV.DE", "IE00B53SZB19", "iShares NASDAQ 100 ETF", "Plan 1: sp500 nasdaq100", "20% din plan", 21.29, 26.17, "EUR", 4.88, 1433.60, 1390.0, 1345.0, "Manual la retroceso (împreună cu SXR8)"],
    ["FGEA.DE", "IE000YUTMIU2", "Fidelity Global Quality Income", "Plan 2: Global Calitate & Aur", "50% din plan", 0.00, 0.00, "EUR", 0.00, 10.50, None, None, "Plan nou creat – Automat lunar (DCA)"],
    ["VGWE.DE", "IE00BK5BR626", "Vanguard FTSE All-World High Div", "Plan 2: Global Calitate & Aur", "30% din plan", 0.00, 0.00, "EUR", 0.00, 72.50, None, None, "Plan nou creat – Automat lunar (DCA)"],
    ["4GLD.DE", "DE000A0S9GB0", "Xetra-Gold Bearer Notes ETC", "Plan 2: Global Calitate & Aur", "20% din plan", 0.00, 0.00, "EUR", 0.00, 81.20, None, None, "Plan nou creat – Automat lunar (0% TER)"],
    ["SPYD.DE", "IE00B6YX5D40", "SPDR S&P US Dividend Aristocrats", "ETF Dividende (Deținut)", "Individual", 51.01, 62.11, "EUR", 12.97, 82.82, 80.0, 77.0, "Păstrează; încasează dividendele"],
    ["PEP", "US7134481081", "PepsiCo", "Acțiune Recomandată (Deținută)", "Individual", 37.22, 37.85, "USD", 2.48, 137.10, 134.0, 130.0, "Acumulare graduală la retroceso"],
    ["VICI", "US9256521090", "VICI Properties", "REIT Recomandat (Deținut)", "Individual", 80.25, 67.00, "USD", -9.27, 24.27, 23.5, 22.5, "Acumulare mică la retroceso"],
    ["NVO", "DK0062498333", "Novo Nordisk", "Acțiune Calitate (Deținută)", "Individual", 199.74, 187.44, "USD", -6.13, 40.74, 39.5, 38.0, "Păstrează; acumulare graduală"],
    ["RHM.DE", "DE0007030009", "Rheinmetall", "Acțiune Apărare (Deținută)", "Individual", 184.77, 155.64, "EUR", -28.78, 778.20, 750.0, 720.0, "Păstrează; nu mări automat"],
    ["INTC", "US4581401001", "Intel", "Acțiune Tech (Deținută)", "Individual", 54.69, 152.80, "USD", 98.11, 55.35, 52.0, 49.0, "Păstrează; redresare în curs"],
    ["BATS.L", "GB0002875804", "British American Tobacco", "Acțiune Dividende (Deținută)", "Individual", 73.09, 110.81, "GBP", 47.55, 46.24, 44.5, 43.0, "Păstrează; dividend atractiv"],
    ["ZTS", "US98978V1035", "Zoetis", "Acțiune Calitate (Deținută)", "Individual", 78.28, 77.28, "USD", -0.21, 83.98, 81.0, 78.5, "Păstrează; așteaptă"],
    ["MCD", "US5801351017", "McDonald's", "Acțiune Defensivă (Deținută)", "Individual", 63.95, 65.18, "USD", 1.91, 283.35, 275.0, 266.0, "Păstrează; nucleu defensiv"],
    ["O", "US7561091049", "Realty Income", "REIT Lunar (Deținut)", "Individual", 52.63, 54.53, "USD", 5.28, 59.26, 57.5, 55.5, "Păstrează; dividend lunar"],
    ["BMY", "US1101221083", "Bristol-Myers Squibb", "Acțiune Pharma (Deținută)", "Individual", 20.13, 28.56, "USD", 9.54, 62.08, 60.0, 58.0, "Păstrează; monitorizează"],
    ["OXY", "US6745991058", "Occidental Petroleum", "Acțiune Energie (Deținută)", "Individual", 18.42, 25.04, "USD", 7.12, 54.42, 52.5, 50.5, "Păstrează; ciclicitate petrol"]
]

coloane_portofoliu = [
    "Tiker", "Companie", "Acțiuni", "Preț mediu", "Sector", "RSI (14)",
    "vs SMA 200 %", "Preț curent", "Mon.", "Valoare investită", "Valoare piață",
    "Divid.", "Divid. / an (Est.)", "Div. %", "YoC %", "Profit / Pierdere",
    "Rand. %", "Pond. %", "DECIZIE", "PRIORITATE", "OBSERVAȚII / CE VERIFICI"
]
date_portofoliu = [
    ["LYB", "LyondellBasell", 5.5, 51.39, "Materials", 32.6, -15.98, 53.04, "USD", 260.09, 268.44, 25.61, 13.97, 5.20, 5.37, 33.97, 13.06, 9.66, "NU MĂRI", "Ridicată", "Ciclicitate chimică; dividend redus anterior; reevaluează fluxul de numerar și datorie."],
    ["ARE", "Alexandria Real Estate", 7.0, 58.88, "Real Estate", 38.7, -16.60, 39.17, "USD", 379.30, 252.31, 15.90, 18.55, 7.35, 4.89, -111.09, -29.29, 9.08, "REEVALUARE / POSIBILĂ REDUCERE", "Foarte ridicată", "Pondere mare și pierdere importantă; verifică FFO, ocupare, refinanțări și datorie."],
    ["GLAD", "Gladstone Capital", 12.0, 18.11, "Financials", 38.1, -3.03, 17.59, "USD", 199.98, 194.24, 1.69, 21.86, 11.26, 10.93, -4.06, -2.03, 6.99, "NU MĂRI", "Ridicată", "Randament mare; urmărește NII, NAV, credite neperformante și acoperirea dividendului."],
    ["NVO", "Novo Nordisk", 5.0, 43.41, "Healthcare", 51.6, -3.00, 40.74, "USD", 199.74, 187.44, 6.17, 8.53, 4.55, 4.27, -6.13, -3.07, 6.75, "PĂSTREAZĂ; ACUMULARE GRADUALĂ", "Medie", "Creștere și competiție; urmărește vânzările, marjele și cota de piață."],
    ["RHM.DE", "Rheinmetall", 0.2, 923.84, "Industrials", 43.8, -31.59, 778.20, "EUR", 184.77, 155.64, 0.35, 2.30, 1.48, 1.24, -28.78, -15.58, 5.60, "PĂSTREAZĂ; NU MĂRI AUTOMAT", "Medie", "Expunere industrială/de apărare; risc de evaluare și volatilitate."],
    ["INTC", "Intel", 3.0, 19.81, "Technology", 39.8, -37.24, 55.35, "USD", 54.69, 152.80, 0.0, 0.0, None, None, 98.11, 179.40, 5.50, "PĂSTREAZĂ", "Medie", "Redresare operațională, dar investiții mari și risc de execuție."],
    ["CMCSA", "Comcast", 6.0, 24.77, "Communication Services", 69.3, 9.71, 27.31, "USD", 136.75, 150.78, 4.17, 7.29, 4.83, 5.33, 18.20, 13.31, 5.43, "PĂSTREAZĂ; NU MĂRI", "Medie", "Afacere matură; urmărește fluxul de numerar și pierderea abonaților."],
    ["KHC", "Kraft Heinz", 5.0, 23.65, "Consumer Staples", 55.2, 8.94, 25.34, "USD", 108.82, 116.59, 4.58, 7.36, 6.31, 6.76, 12.35, 11.35, 4.20, "NU MĂRI", "Ridicată", "Presiune pe vânzări și profit operațional; verifică sustenabilitatea dividendului."],
    ["BATS.L", "British American Tobacco", 2.0, 30.50, "Consumer Staples", 55.5, 4.67, 46.24, "GBP", 73.09, 110.81, 9.83, 5.84, 5.27, 7.99, 47.55, 65.06, 3.99, "PĂSTREAZĂ", "Medie", "Dividend și numerar atractive; risc de reglementare și tranziție de produs."],
    ["ZTS", "Zoetis", 1.0, 85.07, "Healthcare", 57.6, -3.39, 83.98, "USD", 78.28, 77.28, 0.79, 1.95, 2.52, 2.49, -0.21, -0.27, 2.78, "PĂSTREAZĂ; AȘTEAPTĂ", "Medie", "Companie de calitate, dar urmărește redresarea creșterii și marjelor."],
    ["ISLN.L", "iShares Physical Silver ETC", 1.869, 50.02, "Commodities", 45.1, -30.57, 42.97, "USD", 86.03, 73.90, 0.0, 0.0, None, None, -12.13, -14.10, 2.66, "PĂSTREAZĂ LIMITAT", "Medie", "Expunere la argint; volatilă și fără venit din dividende."],
    ["VETH.DE", "VanEck Ethereum ETN", 9.0, 10.64, "Crypto / ETN", 29.2, -27.54, 8.01, "EUR", 95.80, 72.13, 0.0, 0.0, None, None, -23.67, -24.71, 2.60, "NU MĂRI", "Ridicată", "ETN crypto cu risc ridicat și costuri; verifică prospectul și emitentul."],
    ["VICI", "VICI Properties", 3.0, 29.07, "Real Estate", 46.4, -6.06, 24.27, "USD", 80.25, 67.00, 3.98, 5.00, 7.46, 6.23, -9.27, -11.55, 2.41, "PĂSTREAZĂ; ACUMULARE MICĂ", "Medie", "REIT cu venituri contractuale; urmărește AFFO, leverage și dobânzi."],
    ["MCD", "McDonald's", 0.25, 278.00, "Consumer Discretionary", 64.1, 3.50, 283.35, "USD", 63.95, 65.18, 0.68, 1.73, 2.65, 2.70, 1.91, 2.99, 2.35, "PĂSTREAZĂ", "Scăzută", "Afacere globală matură; urmărește evaluarea și creșterea comparabilă."],
    ["SPYD.DE", "SPDR S&P US Dividend Aristocrats", 0.75, 68.01, "ETF", 60.4, 12.45, 82.82, "EUR", 51.01, 62.11, 1.86, 1.13, 1.82, 2.22, 12.97, 25.42, 2.24, "PĂSTREAZĂ", "Medie", "ETF orientat spre dividende; înlocuit în planul nou de FGEA.DE + VGWE.DE (Acc)."],
    ["UGI", "UGI Corporation", 2.0, 31.89, "Utilities", 27.4, -7.68, 33.15, "USD", 58.68, 61.01, 3.32, 2.76, 4.52, 4.70, 5.65, 9.63, 2.20, "PĂSTREAZĂ; NU MĂRI", "Medie", "Utilități/energie; urmărește datorie, flux de numerar și profit ajustat."],
    ["VT0P.DE", "VanEck Crypto Leaders ETN", 12.0, 5.74, "Crypto / ETN", 28.6, -25.65, 4.89, "EUR", 68.89, 58.67, 0.0, 0.0, None, None, -10.22, -14.84, 2.11, "REDU / VERIFICĂ PROSPECTUL", "Ridicată", "Instrument cu risc de emitent/structură; verifică exact activul suport și leverage."],
    ["O", "Realty Income", 1.0, 57.20, "Real Estate", 54.7, -0.86, 59.26, "USD", 52.63, 54.53, 3.38, 2.99, 5.49, 5.69, 5.28, 10.03, 1.96, "PĂSTREAZĂ", "Medie", "REIT lunar; monitorizează AFFO, datorie și costul finanțării."],
    ["PFE", "Pfizer", 2.0, 23.62, "Healthcare", 51.4, 8.80, 28.73, "USD", 43.48, 52.87, 3.84, 3.17, 5.99, 7.28, 13.24, 30.44, 1.90, "PĂSTREAZĂ; NU MĂRI", "Medie", "Dividend atractiv, dar creștere și expirări de brevete de urmărit."],
    ["VBTC.DE", "VanEck Bitcoin ETN", 2.0, 30.58, "Crypto / ETN", 27.4, -28.61, 23.44, "EUR", 61.17, 46.88, 0.0, 0.0, None, None, -14.28, -23.35, 1.69, "PĂSTREAZĂ LIMITAT", "Ridicată", "Expunere Bitcoin; volatilitate mare. Nu depăși limita crypto stabilită."],
    ["ABF.L", "Associated British Foods", 2.0, 18.83, "Consumer Staples", 39.1, -0.35, 19.19, "GBP", 45.13, 45.99, 1.92, 1.51, 3.28, 3.35, 2.78, 6.15, 1.66, "PĂSTREAZĂ; MONITORIZEAZĂ", "Medie", "Diversificată, dar profit operațional sub presiune."],
    ["VZ", "Verizon", 1.0, 40.45, "Communication Services", 67.9, 6.46, 49.03, "USD", 37.22, 45.12, 2.06, 2.59, 5.74, 6.96, 9.96, 26.75, 1.62, "PĂSTREAZĂ; NU MĂRI", "Medie", "Dividend ridicat; urmărește datoria și fluxul de numerar."],
    ["NKE", "Nike", 1.4001, 48.65, "Consumer Discretionary", 42.8, -17.42, 34.38, "USD", 62.68, 44.29, 1.39, 2.11, 4.77, 3.37, -17.00, -27.12, 1.59, "AȘTEAPTĂ REDRESAREA", "Medie", "Redresare incompletă; urmărește stocurile, marjele și vânzările."],
    ["TGT", "Target", 0.25, 87.12, "Consumer Discretionary", 59.3, 24.46, 173.68, "USD", 20.04, 39.96, 1.00, 1.06, 2.65, 5.28, 20.91, 104.35, 1.44, "PĂSTREAZĂ; MONITORIZEAZĂ", "Medie", "Redresare comercială; separă îmbunătățirea operațională de efectele excepționale."],
    ["PEP", "PepsiCo", 0.3, 134.83, "Consumer Staples", 45.9, -2.56, 137.10, "USD", 37.22, 37.85, 1.85, 1.62, 4.28, 4.35, 2.48, 6.65, 1.36, "PĂSTREAZĂ; ACUMULARE GRADUALĂ", "Scăzută", "Consum defensiv și dividend; cumpără la evaluare rezonabilă."],
    ["CCCC", "C4 Therapeutics", 11.0, 2.21, "Healthcare", 52.0, -4.85, 3.18, "USD", 22.42, 32.19, 0.0, 0.0, None, None, 9.77, 43.60, 1.16, "REVIZUIRE SPECULATIVĂ", "Ridicată", "Poziție cu caracter speculativ; verifică lichiditatea și raportările."],
    ["EGLN.L", "iShares Physical Gold ETC", 0.5, 63.19, "Commodities", 52.4, -8.03, 67.43, "USD", 29.07, 31.02, 0.0, 0.0, None, None, 1.95, 6.71, 1.12, "PĂSTREAZĂ; ALEGERE UNICĂ AUR", "Medie", "Expunere aur; evită dublarea inutilă cu SGLD."],
    ["BMY", "Bristol-Myers Squibb", 0.5, 43.76, "Healthcare", 50.0, 4.01, 62.08, "USD", 20.13, 28.56, 1.11, 1.16, 4.06, 5.76, 9.54, 47.38, 1.03, "PĂSTREAZĂ; MONITORIZEAZĂ", "Medie", "Urmărește pipeline-ul, expirările de brevete și fluxul de numerar."],
    ["SXR8.DE", "iShares Core S&P 500 ETF", 0.0395, 601.51, "ETF", 46.7, 3.23, 718.30, "EUR", 23.76, 28.37, 0.0, 0.0, None, None, 4.61, 19.42, 1.02, "CUMPĂRARE PRIORITARĂ (80% PLAN 1)", "Scăzută", "ETF nucleu diversificat S&P 500; alimentează la retroceso."],
    ["SXRV.DE", "iShares NASDAQ 100 ETF", 0.0187, 1138.39, "ETF", 45.8, -1.44, 1399.60, "EUR", 21.29, 26.17, 0.0, 0.0, None, None, 4.88, 22.95, 0.94, "PĂSTREAZĂ (20% PLAN 1)", "Medie", "Expunere tech în Planul 1 XTB alături de SXR8.DE."],
    ["OXY", "Occidental Petroleum", 0.5, 40.03, "Energy", 40.3, -4.68, 54.42, "USD", 18.42, 25.04, 0.50, 0.48, 1.91, 2.60, 7.12, 38.66, 0.90, "PĂSTREAZĂ; MONITORIZEAZĂ", "Medie", "Ciclicitate petrol; urmărește prețul petrolului și reducerea datoriei."],
    ["SGLD.L", "Invesco Physical Gold ETC", 0.0731, 366.99, "Commodities", 49.4, -12.83, 363.21, "USD", 24.69, 24.43, 0.0, 0.0, None, None, -0.25, -1.03, 0.88, "ALEGE EGLN SAU SGLD", "Medie", "Dublură de expunere la aur; compară costul, spread-ul și structura."],
    ["F", "Ford Motor", 2.0, 9.15, "Consumer Discretionary", 47.9, -8.20, 11.79, "USD", 16.84, 21.70, 1.82, 1.10, 5.09, 6.56, 6.68, 39.66, 0.78, "PĂSTREAZĂ MIC; NU MĂRI", "Ridicată", "Ciclicitate auto, marje și tranziție EV."],
    ["COPX.L", "Global X Copper Miners ETF", 0.3536, 55.48, "ETF", 44.3, -21.16, 49.65, "USD", 18.05, 16.15, 0.0, 0.0, None, None, -1.90, -10.51, 0.58, "PĂSTREAZĂ SPECULATIV", "Ridicată", "ETF mineri cupru; volatilitate și risc ciclic."],
    ["URNU.DE", "Global X Uranium ETF", 0.9023, 19.19, "ETF", 45.0, -31.31, 15.83, "EUR", 17.32, 14.29, 0.0, 0.0, None, None, -3.03, -17.49, 0.51, "NU MĂRI", "Ridicată", "Expunere tematică uraniu; volatilitate și risc de evaluare."],
    ["SAB.MC", "Banco Sabadell", 4.0, 2.97, "Financials", 48.0, 10.08, 3.55, "EUR", 11.88, 14.19, 1.62, 2.28, 16.07, 19.19, 3.93, 33.06, 0.51, "PĂSTREAZĂ; MONITORIZEAZĂ", "Medie", "Bancă; urmărește marja netă de dobândă, creditele neperformante și evaluarea."],
    ["SOFI", "SoFi Technologies", 1.0, 18.67, "Financials", 39.2, -22.01, 13.08, "USD", 17.18, 12.04, 0.0, 0.0, None, None, -5.14, -29.94, 0.43, "PĂSTREAZĂ MIC; NU MĂRI", "Ridicată", "Creștere, dar volatilitate și risc de evaluare; poziție speculativă."],
    ["MPW", "Medical Properties Trust", 3.0, 4.74, "Real Estate", None, None, 1.94, "USD", 13.09, 5.36, 1.10, 0.0, None, None, -6.63, -50.67, 0.19, "REEVALUARE / POSIBILĂ IEȘIRE", "Foarte ridicată", "Risc imobiliar/finanțare și istoric de dividend sub presiune."],
    ["TISG.MI", "The Italian Sea Group", 6.0, 1.75, "Industrials", 24.2, -49.15, 0.605, "EUR", 10.50, 3.63, 0.0, 0.0, None, None, -6.87, -65.43, 0.13, "REEVALUARE / POSIBILĂ IEȘIRE", "Foarte ridicată", "Pierdere mare în CSV; cere verificare fundamentală și lichiditate."],
        ["ICU", "SeaStar Medical", 2.0, 5.68, "Healthcare", 23.9, -81.82, 0.576, "USD", 10.45, 1.06, 0.0, 0.0, None, None, -9.39, -89.85, 0.04, "REEVALUARE / POSIBILĂ IEȘIRE", "Foarte ridicată", "Pierdere extremă; verifică diluarea, numerarul și continuitatea activității."],
    ["YYAI", "AiRWA", 0.0375, 1198.82, "Technology", 42.2, -99.71, 0.716, "USD", 41.37, 0.02, 0.0, 0.0, None, None, -41.34, -99.94, 0.00, "REEVALUARE / POSIBILĂ IEȘIRE", "Foarte ridicată", "Pierdere extremă; verifică dacă instrumentul mai este lichid și situația emitentului."]
]

df_recomandat_baza = pd.DataFrame(date_recomandat, columns=coloane_recomandat)
df_portofoliu_baza = pd.DataFrame(date_portofoliu, columns=coloane_portofoliu)

def curata_simbol(simbol):
    s = str(simbol).strip().upper()
    return s.split(".")[0] if "." in s else s

def to_float(val):
    if pd.isna(val):
        return None
    s = str(val).replace("€", "").replace("$", "").replace("£", "").replace("%", "").replace("+", "").replace(" ", "").strip()
    if "," in s and "." in s:
        s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None

def proceseaza_tabele_import(lista_df, df_rec, df_port):
    tikere_rec = {curata_simbol(t): t for t in df_rec["Tiker"]}
    tikere_port = {curata_simbol(t): t for t in df_port["Tiker"]}
    toate_tikerele = set(tikere_rec.keys()) | set(tikere_port.keys())

    prima_data = DATA_PRIMA_INVESTITIE
    actualizari = {}
    foi_citite = 0

    for nume_foaie, df_raw in lista_df:
        if df_raw is None or df_raw.empty:
            continue
        foi_citite += 1
        df_sub = None
        for i in range(min(50, len(df_raw))):
            rand_str = " ".join(str(x).lower() for x in df_raw.iloc[i].values if pd.notna(x))
            if any(k in rand_str for k in ["symbol", "símbolo", "simbolo", "tiker", "ticker"]):
                df_sub = df_raw.iloc[i + 1:].copy()
                df_sub.columns = [str(c).strip() for c in df_raw.iloc[i].values]
                break

        if df_sub is None:
            continue

        cols_lower = {c.lower(): c for c in df_sub.columns}
        col_sym = next((cols_lower[k] for k in cols_lower if any(x in k for x in ["symbol", "símbolo", "simbolo", "tiker", "ticker"])), None)
        col_date = next((cols_lower[k] for k in cols_lower if any(x in k for x in ["open time", "hora de apertura", "fecha", "data", "date", "time"])), None)
        col_inv = next((cols_lower[k] for k in cols_lower if any(x in k for x in ["purchase value", "valor de compra", "investit", "invested"])), None)
        col_val = next((cols_lower[k] for k in cols_lower if any(x in k for x in ["market value", "valor de mercado", "valoare pia"])), None)
        col_prof = next((cols_lower[k] for k in cols_lower if any(x in k for x in ["profit", "beneficio", "pierdere", "gross p/l", "net p/l"])), None)
        col_vol = next((cols_lower[k] for k in cols_lower if any(x in k for x in ["volume", "volumen", "acțiuni", "actiuni", "shares"])), None)

        if col_date:
            date_parsate = pd.to_datetime(df_sub[col_date], dayfirst=True, errors="coerce").dropna()
            date_valide = [d.date() for d in date_parsate if date(2015, 1, 1) <= d.date() <= date.today()]
            if date_valide and min(date_valide) < prima_data:
                prima_data = min(date_valide)

        este_inchis = any(x in nume_foaie.lower() for x in ["closed", "cerrad", "cash", "efectivo"])
        if not col_sym or este_inchis:
            continue

        for _, row in df_sub.iterrows():
            raw_sym = row.get(col_sym)
            if pd.isna(raw_sym):
                continue
            baza = curata_simbol(raw_sym)
            if baza not in toate_tikerele:
                continue

            if baza not in actualizari:
                actualizari[baza] = {"inv": 0.0, "val": 0.0, "prof": 0.0, "vol": 0.0, "gasit_inv": False, "gasit_val": False, "gasit_prof": False}

            if col_inv and to_float(row.get(col_inv)) is not None:
                actualizari[baza]["inv"] += to_float(row.get(col_inv))
                actualizari[baza]["gasit_inv"] = True
            if col_val and to_float(row.get(col_val)) is not None:
                actualizari[baza]["val"] += to_float(row.get(col_val))
                actualizari[baza]["gasit_val"] = True
            if col_prof and to_float(row.get(col_prof)) is not None:
                actualizari[baza]["prof"] += to_float(row.get(col_prof))
                actualizari[baza]["gasit_prof"] = True
            if col_vol and to_float(row.get(col_vol)) is not None:
                actualizari[baza]["vol"] += to_float(row.get(col_vol))

    for baza, d in actualizari.items():
        if baza in tikere_rec:
            idx = df_rec[df_rec["Tiker"] == tikere_rec[baza]].index
            if d["gasit_inv"]:
                df_rec.loc[idx, "Investit Real"] = round(d["inv"], 2)
            if d["gasit_val"]:
                df_rec.loc[idx, "Valoare Piață"] = round(d["val"], 2)
            if d["gasit_prof"]:
                df_rec.loc[idx, "Profit / Pierdere"] = round(d["prof"], 2)
        if baza in tikere_port:
            idx = df_port[df_port["Tiker"] == tikere_port[baza]].index
            if d["gasit_inv"]:
                df_port.loc[idx, "Valoare investită"] = round(d["inv"], 2)
            if d["gasit_val"]:
                df_port.loc[idx, "Valoare piață"] = round(d["val"], 2)
            if d["gasit_prof"]:
                df_port.loc[idx, "Profit / Pierdere"] = round(d["prof"], 2)
            if d["vol"] > 0:
                df_port.loc[idx, "Acțiuni"] = round(d["vol"], 4)

    return df_rec, df_port, prima_data, len(actualizari), foi_citite

@st.cache_data(ttl=60, show_spinner=False)
def preia_date_piata_live(lista_tikere):
    rezultate = {"fx_usd": 0.92, "fx_gbp": 1.17, "preturi": {}}
    toate = list(set(lista_tikere + ["EURUSD=X", "EURGBP=X"]))
    try:
        df_hist = yf.download(toate, period="1y", interval="1d", group_by="ticker", progress=False, threads=True)
        if not df_hist.empty:
            if "EURUSD=X" in df_hist and not df_hist["EURUSD=X"]["Close"].dropna().empty:
                eur_usd = float(df_hist["EURUSD=X"]["Close"].dropna().iloc[-1])
                if eur_usd > 0:
                    rezultate["fx_usd"] = round(1.0 / eur_usd, 4)
            if "EURGBP=X" in df_hist and not df_hist["EURGBP=X"]["Close"].dropna().empty:
                eur_gbp = float(df_hist["EURGBP=X"]["Close"].dropna().iloc[-1])
                if eur_gbp > 0:
                    rezultate["fx_gbp"] = round(1.0 / eur_gbp, 4)

            for tk in lista_tikere:
                if tk in df_hist:
                    closes = df_hist[tk]["Close"].dropna()
                    if not closes.empty:
                        pret = float(closes.iloc[-1])
                        if tk.endswith(".L") and tk not in ["ISLN.L", "EGLN.L", "SGLD.L", "COPX.L"] and pret > 100:
                            pret = pret / 100.0
                        sma200 = float(closes.tail(200).mean()) if len(closes) >= 200 else float(closes.mean())
                        vs_sma = ((pret - sma200) / sma200 * 100.0) if sma200 > 0 else 0.0
                        delta = closes.diff()
                        gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
                        loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
                        rs = gain / loss
                        rsi_val = float((100 - (100 / (1 + rs))).iloc[-1]) if not loss.empty and loss.iloc[-1] != 0 else 50.0
                        rezultate["preturi"][tk] = {
                            "pret": round(pret, 4),
                            "rsi": round(rsi_val, 1),
                            "vs_sma": round(vs_sma, 2)
                        }
    except Exception:
        pass
    return rezultate

def afiseaza_tabel_antracit(df_in, formatari=None):
    df_show = df_in.copy()
    if formatari:
        for col, fmt in formatari.items():
            if col in df_show.columns:
                df_show[col] = df_show[col].apply(
                    lambda v: fmt.format(v) if pd.notna(v) and isinstance(v, (int, float)) else ("—" if pd.isna(v) else v)
                )
    df_show = df_show.fillna("—")
    html_tbl = df_show.to_html(index=False, classes="tabel-antracit", border=0)
    st.markdown(f"<div class='tabel-antracit-wrap'>{html_tbl}</div>", unsafe_allow_html=True)
st.markdown("""
    <style>
        .stApp {
            background-color: #24262b !important;
            color: #ffffff !important;
        }
        [data-testid="stHeader"] {
            background-color: #24262b !important;
        }
        .block-container {
            padding-top: 2.6rem !important;
            padding-bottom: 1rem !important;
            color: #ffffff !important;
        }
        h1, h2, h3, p, span, label, div {
            color: #ffffff;
        }
        hr {
            margin-top: 0.8rem !important;
            margin-bottom: 0.8rem !important;
            border-color: #3f434a !important;
        }
        .card-kpi {
            border: 2px solid #000000;
            border-radius: 6px;
            padding: 8px 12px;
            text-align: center;
            background-color: #000000;
            height: 76px;
            display: flex;
            flex-direction: column;
            justify-content: center;
        }
        .card-label {
            font-size: 0.82rem;
            color: #ffffff !important;
            opacity: 0.85;
            margin-bottom: 2px;
        }
        .card-val {
            font-size: 1.55rem;
            font-weight: 700;
            line-height: 1.15;
            color: #ffffff;
        }
        .data-mare {
            font-size: 1.65rem;
            font-weight: 600;
            padding-top: 20px;
            white-space: nowrap;
            color: #ffffff !important;
        }
        .pill-stack {
            display: flex;
            flex-direction: column;
            align-items: flex-start;
            gap: 6px;
            padding-top: 10px;
        }
        .timp-pill {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            background-color: rgba(34, 197, 94, 0.2);
            color: #4ade80 !important;
            padding: 4px 12px;
            border-radius: 14px;
            font-size: 0.85rem;
            font-weight: 600;
            width: 175px;
            white-space: nowrap;
        }
        div.stButton > button {
            background-color: #000000 !important;
            color: #ffffff !important;
            border: 1px solid #000000 !important;
        }
        div.stButton > button:hover {
            background-color: #141518 !important;
            color: #ffffff !important;
            border: 1px solid #4ade80 !important;
        }
        .tabel-antracit-wrap {
            width: 100%;
            overflow-x: auto;
            border: 2px solid #000000;
            border-radius: 6px;
            background-color: #24262b;
            margin-bottom: 1rem;
        }
        table.tabel-antracit {
            width: 100%;
            border-collapse: collapse;
            background-color: #24262b !important;
            color: #ffffff !important;
            font-size: 0.86rem;
        }
        table.tabel-antracit th {
            background-color: #1b1d21 !important;
            color: #ffffff !important;
            font-weight: 700;
            text-align: left;
            padding: 8px 10px;
            border-bottom: 2px solid #000000 !important;
            border-right: 1px solid #000000 !important;
            white-space: nowrap;
        }
        table.tabel-antracit td {
            background-color: #24262b !important;
            color: #ffffff !important;
            padding: 7px 10px;
            border-bottom: 1px solid #000000 !important;
            border-right: 1px solid #000000 !important;
            white-space: nowrap;
        }
        table.tabel-antracit tr:hover td {
            background-color: #2e3138 !important;
        }
    </style>
""", unsafe_allow_html=True)

if "arata_import" not in st.session_state:
    st.session_state.arata_import = False
if "sectiune_activa" not in st.session_state:
    st.session_state.sectiune_activa = None

df_recomandat = df_recomandat_baza.copy()
df_portofoliu = df_portofoliu_baza.copy()
data_start_detectata = DATA_PRIMA_INVESTITIE

if "fisier_bytes" in st.session_state:
    tabele_gasite = []
    nume = st.session_state["fisier_nume"]
    buf = io.BytesIO(st.session_state["fisier_bytes"])
    try:
        if nume.endswith(".zip"):
            with zipfile.ZipFile(buf) as zf:
                for entry in zf.namelist():
                    if entry.lower().endswith(".xlsx") and not entry.startswith("__MACOSX"):
                        with zf.open(entry) as f:
                            xls = pd.ExcelFile(io.BytesIO(f.read()))
                            for sheet in xls.sheet_names:
                                tabele_gasite.append((sheet, pd.read_excel(xls, sheet_name=sheet, header=None)))
                    elif entry.lower().endswith(".csv") and not entry.startswith("__MACOSX"):
                        with zf.open(entry) as f:
                            tabele_gasite.append((entry, pd.read_csv(f, header=None)))
        elif nume.endswith(".xlsx"):
            xls = pd.ExcelFile(buf)
            for sheet in xls.sheet_names:
                tabele_gasite.append((sheet, pd.read_excel(xls, sheet_name=sheet, header=None)))
        elif nume.endswith(".csv"):
            tabele_gasite.append((nume, pd.read_csv(buf, header=None)))

        df_recomandat, df_portofoliu, data_start_detectata, nr_actualizate, nr_foi = proceseaza_tabele_import(
            tabele_gasite, df_recomandat, df_portofoliu
        )
    except Exception as e:
        st.error(f"Eroare la citirea fișierului: {e}")

toate_tikerele_live = list(set(df_portofoliu["Tiker"].tolist() + df_recomandat["Tiker"].tolist()))
date_live = preia_date_piata_live(toate_tikerele_live)
preturi_live = date_live.get("preturi", {})

if preturi_live:
    for idx, row in df_portofoliu.iterrows():
        tk = row["Tiker"]
        if tk in preturi_live:
            p_nou = preturi_live[tk]["pret"]
            df_portofoliu.loc[idx, "Preț curent"] = p_nou
            df_portofoliu.loc[idx, "RSI (14)"] = preturi_live[tk]["rsi"]
            df_portofoliu.loc[idx, "vs SMA 200 %"] = preturi_live[tk]["vs_sma"]
            if row["Acțiuni"] > 0 and row["Preț mediu"] > 0:
                val_noua = row["Valoare investită"] * (p_nou / row["Preț mediu"])
                df_portofoliu.loc[idx, "Valoare piață"] = round(val_noua, 2)
                df_portofoliu.loc[idx, "Profit / Pierdere"] = round(val_noua - row["Valoare investită"], 2)

    for idx, row in df_recomandat.iterrows():
        tk = row["Tiker"]
        if tk in preturi_live and row["Investit Real"] > 0:
            match_port = df_portofoliu[df_portofoliu["Tiker"] == tk]
            if not match_port.empty:
                df_recomandat.loc[idx, "Valoare Piață"] = float(match_port["Valoare piață"].iloc[0])
                df_recomandat.loc[idx, "Profit / Pierdere"] = float(match_port["Profit / Pierdere"].iloc[0])
azi = date.today()
ani_t = azi.year - data_start_detectata.year
luni_t = azi.month - data_start_detectata.month
zile_t = azi.day - data_start_detectata.day
if zile_t < 0:
    luni_t -= 1
    zile_t += 30
if luni_t < 0:
    ani_t -= 1
    luni_t += 12

text_ani = f"{ani_t} an" if ani_t == 1 else f"{ani_t} ani"
text_luni = f"{luni_t} lună" if luni_t == 1 else f"{luni_t} luni"
text_zile = f"{zile_t} zi" if zile_t == 1 else f"{zile_t} zile"

fx_map = {"EUR": 1.0, "USD": date_live["fx_usd"], "GBP": date_live["fx_gbp"]}
df_rec_calc = df_recomandat.copy()
df_rec_calc["Investit EUR (Real)"] = df_rec_calc.apply(lambda r: r["Investit Real"] * fx_map[r["Mon."]], axis=1)
df_rec_calc["Valoare EUR (Real)"] = df_rec_calc.apply(lambda r: r["Valoare Piață"] * fx_map[r["Mon."]], axis=1)

real_investit_rec = float(df_rec_calc["Investit EUR (Real)"].sum())
real_valoare_rec = float(df_rec_calc["Valoare EUR (Real)"].sum())
real_profit_rec = real_valoare_rec - real_investit_rec
real_pct_rec = (real_profit_rec / real_investit_rec * 100.0) if real_investit_rec > 0 else 0.0

culoare_profit = "#22c55e" if real_profit_rec >= 0 else "#ef4444"

col_d, col_t, col_inv, col_val, col_rand, col_prof = st.columns([1.05, 1.15, 1.15, 1.15, 1.05, 1.05])

with col_d:
    st.markdown(f"<div class='data-mare'>{data_start_detectata.strftime('%d.%m.%Y')}</div>", unsafe_allow_html=True)

with col_t:
    st.markdown(f"""
        <div class='pill-stack'>
            <div class='timp-pill'>↑ {text_ani}, {text_luni}, {text_zile}</div>
        </div>
    """, unsafe_allow_html=True)
    components.html("""
        <style>
            body { margin: 0; padding: 0; background: transparent; overflow: hidden; font-family: sans-serif; }
            #btn-timer {
                width: 175px;
                padding: 4px 12px;
                border-radius: 14px;
                background-color: #2563eb;
                color: #ffffff;
                border: none;
                font-size: 0.85rem;
                font-weight: 600;
                cursor: pointer;
                text-align: center;
                white-space: nowrap;
            }
            #btn-timer:hover { background-color: #1d4ed8; }
        </style>
        <button id="btn-timer" onclick="window.parent.location.reload()">🔄 Update în 60s</button>
        <script>
            let sec = 60;
            const btn = document.getElementById("btn-timer");
            setInterval(() => {
                sec--;
                if (sec <= 0) {
                    btn.innerText = "🔄 Se actualizează...";
                    window.parent.location.reload();
                } else {
                    btn.innerText = "🔄 Update în " + sec + "s";
                }
            }, 1000);
        </script>
    """, height=30)

with col_inv:
    st.markdown(f"""
        <div class='card-kpi'>
            <div class='card-label'>Sumă Reală Investită</div>
            <div class='card-val'>{real_investit_rec:.2f} €</div>
        </div>
    """, unsafe_allow_html=True)

with col_val:
    st.markdown(f"""
        <div class='card-kpi'>
            <div class='card-label'>Valoare Actuală</div>
            <div class='card-val'>{real_valoare_rec:.2f} €</div>
        </div>
    """, unsafe_allow_html=True)

with col_rand:
    st.markdown(f"""
        <div class='card-kpi'>
            <div class='card-label'>Randament</div>
            <div class='card-val'>{real_pct_rec:+.2f}%</div>
        </div>
    """, unsafe_allow_html=True)

with col_prof:
    st.markdown(f"""
        <div class='card-kpi'>
            <div class='card-label'>Profit</div>
            <div class='card-val' style='color: {culoare_profit};'>{real_profit_rec:+.2f} €</div>
        </div>
    """, unsafe_allow_html=True)

st.divider()

b_rec, b_comp, b_imp = st.columns(3)
with b_rec:
    if st.button("⭐ Portofoliu Recomandat", use_container_width=True):
        st.session_state.sectiune_activa = None if st.session_state.sectiune_activa == "recomandat" else "recomandat"
with b_comp:
    if st.button("📁 Portofoliu Complet", use_container_width=True):
        st.session_state.sectiune_activa = None if st.session_state.sectiune_activa == "complet" else "complet"
with b_imp:
    if st.button("📤 Importă Raport XTB", use_container_width=True):
        st.session_state.arata_import = not st.session_state.arata_import

if st.session_state.arata_import:
    fisier_incarcat = st.file_uploader(
        "Încarcă arhiva .zip sau fișierele .xlsx / .csv descărcate din XTB:",
        type=["zip", "xlsx", "csv"]
    )
    if fisier_incarcat is not None:
        st.session_state["fisier_bytes"] = fisier_incarcat.getvalue()
        st.session_state["fisier_nume"] = fisier_incarcat.name.lower()
        st.rerun()
    if "fisier_nume" in st.session_state:
        st.success(f"✅ Raport încărcat: **{st.session_state['fisier_nume']}** (Data start: **{data_start_detectata}**)")

nr_poz_rec = len(df_recomandat)
nr_poz_rec_active = int((df_recomandat["Investit Real"] > 0).sum())
nr_poz_rec_noi = nr_poz_rec - nr_poz_rec_active
nr_poz_total = len(df_portofoliu)

if st.session_state.sectiune_activa == "recomandat":
    st.markdown(
        f"<h3 style='text-align: center; margin-top: 0.4rem;'>⭐ Portofoliu Recomandat — {nr_poz_rec} Poziții</h3>",
        unsafe_allow_html=True
    )

    df_tech = df_portofoliu[["Tiker", "RSI (14)", "vs SMA 200 %", "Preț mediu", "Preț curent"]].copy()
    df_rec_ext = df_rec_calc.merge(df_tech, on="Tiker", how="left")
    df_rec_ext["Scadere_Mediu_%"] = (
        (df_rec_ext["Preț curent"] - df_rec_ext["Preț mediu"]) / df_rec_ext["Preț mediu"] * 100.0
    )

    optiuni_rec = [
        "RSI < 30 & sub SMA 200",
        "Scădere ≥ 5% vs Preț Mediu",
        "Scădere ≥ 10% vs Preț Mediu",
        "Scădere ≥ 15% vs Preț Mediu"
    ]
    if "filtre_rec_selectate" not in st.session_state:
        st.session_state.filtre_rec_selectate = []

    cols_r = st.columns(len(optiuni_rec))
    for i, opt in enumerate(optiuni_rec):
        este_activ = opt in st.session_state.filtre_rec_selectate
        eticheta = f"✅ {opt}" if este_activ else opt
        with cols_r[i]:
            if st.button(eticheta, key=f"btn_rec_{i}", use_container_width=True):
                if este_activ:
                    st.session_state.filtre_rec_selectate.remove(opt)
                else:
                    st.session_state.filtre_rec_selectate.append(opt)
                st.rerun()

    df_rec_afis = df_rec_ext.copy()
    if st.session_state.filtre_rec_selectate:
        masca = pd.Series(False, index=df_rec_afis.index)
        if "RSI < 30 & sub SMA 200" in st.session_state.filtre_rec_selectate:
            masca = masca | ((df_rec_afis["RSI (14)"] < 30) & (df_rec_afis["vs SMA 200 %"] < 0))
        if "Scădere ≥ 5% vs Preț Mediu" in st.session_state.filtre_rec_selectate:
            masca = masca | (df_rec_afis["Scadere_Mediu_%"] <= -5.0)
        if "Scădere ≥ 10% vs Preț Mediu" in st.session_state.filtre_rec_selectate:
            masca = masca | (df_rec_afis["Scadere_Mediu_%"] <= -10.0)
        if "Scădere ≥ 15% vs Preț Mediu" in st.session_state.filtre_rec_selectate:
            masca = masca | (df_rec_afis["Scadere_Mediu_%"] <= -15.0)
        df_rec_afis = df_rec_afis[masca]

    cols_afisare = [
        "Tiker", "ISIN", "Instrument / Companie", "Plan XTB / Categorie",
        "Alocare Plan", "Investit Real", "Valoare Piață", "Mon.",
        "Investit EUR (Real)", "Valoare EUR (Real)", "Profit / Pierdere",
        "RSI (14)", "vs SMA 200 %", "Preț mediu", "Preț curent", "Scadere_Mediu_%",
        "Preț Ref.", "Zona 1 (-3%)", "Zona 2 (-6%)", "Mod Execuție"
    ]

    if df_rec_afis.empty:
        st.info("Nicio poziție din Portofoliul Recomandat nu îndeplinește criteriile selectate momentan.")
    else:
        afiseaza_tabel_antracit(
            df_rec_afis[cols_afisare].rename(columns={"Scadere_Mediu_%": "vs Preț Mediu %"}),
            formatari={
                "Investit Real": "{:.2f}",
                "Valoare Piață": "{:.2f}",
                "Investit EUR (Real)": "{:.2f} €",
                "Valoare EUR (Real)": "{:.2f} €",
                "Profit / Pierdere": "{:+.2f}",
                "RSI (14)": "{:.1f}",
                "vs SMA 200 %": "{:+.2f}%",
                "Preț mediu": "{:.2f}",
                "Preț curent": "{:.2f}",
                "vs Preț Mediu %": "{:+.2f}%",
                "Preț Ref.": "{:.2f}",
                "Zona 1 (-3%)": "{:.2f}",
                "Zona 2 (-6%)": "{:.2f}",
            }
        )

elif st.session_state.sectiune_activa == "complet":
    st.markdown(
        f"<h3 style='text-align: center; margin-top: 0.4rem;'>📁 Portofoliu Complet — {nr_poz_total} Poziții</h3>",
        unsafe_allow_html=True
    )

    optiuni_prio = ["Foarte ridicată", "Ridicată", "Medie", "Scăzută"]
    if "prio_selectate" not in st.session_state:
        st.session_state.prio_selectate = optiuni_prio.copy()

    cols_p = st.columns(len(optiuni_prio))
    for i, p in enumerate(optiuni_prio):
        este_activ = p in st.session_state.prio_selectate
        eticheta = f"✅ {p}" if este_activ else p
        with cols_p[i]:
            if st.button(eticheta, key=f"btn_prio_{p}", use_container_width=True):
                if este_activ:
                    st.session_state.prio_selectate.remove(p)
                else:
                    st.session_state.prio_selectate.append(p)
                st.rerun()

    df_filtrat = df_portofoliu[df_portofoliu["PRIORITATE"].isin(st.session_state.prio_selectate)]

    afiseaza_tabel_antracit(
        df_filtrat,
        formatari={
            "Preț mediu": "{:.2f}",
            "Preț curent": "{:.2f}",
            "Valoare investită": "{:.2f}",
            "Valoare piață": "{:.2f}",
            "Profit / Pierdere": "{:+.2f}",
            "Rand. %": "{:+.2f}%",

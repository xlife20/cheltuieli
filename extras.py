from datetime import date
import io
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

COL_REC = (
    "Tiker", "ISIN", "Instrument / Companie", "Plan XTB / Categorie",
    "Alocare Plan", "Investit Real", "Valoare Piață", "Mon.",
    "Profit / Pierdere", "Preț Ref.", "Zona 1 (-3%)", "Zona 2 (-6%)", "Mod Execuție"
)

DATA_REC = (
    ("SXR8.DE", "IE00B5BMR087", "iShares Core S&P 500 ETF", "Plan 1: S&P 500 + Nasdaq 100", "80% din Plan 1", 23.76, 28.37, "EUR", 4.61, 718.30, 700.0, 675.0, "Manual la retroceso (urmărești SXR8.DE)"),
    ("SXRV.DE", "IE00B53SZB19", "iShares NASDAQ 100 ETF", "Plan 1: S&P 500 + Nasdaq 100", "20% din Plan 1", 21.29, 26.17, "EUR", 4.88, 1433.60, 1390.0, 1345.0, "Manual la retroceso (împreună cu SXR8)"),
    ("FGEA.DE", "IE000YUTMIU2", "Fidelity Global Quality Income", "Plan 2: FGEA.DE (Calitate)", "Țintă 50% (P2-P4)", 0.00, 0.00, "EUR", 0.00, 10.50, None, None, "Plan 2 separat – Cumpără dacă ponderea < 50%"),
    ("VGWE.DE", "IE00BK5BR626", "Vanguard FTSE All-World High Div", "Plan 3: VGWE.DE (Dividende)", "Țintă 30% (P2-P4)", 0.00, 0.00, "EUR", 0.00, 72.50, None, None, "Plan 3 separat – Cumpără dacă ponderea < 30%"),
    ("4GLD.DE", "DE000A0S9GB0", "Xetra-Gold Bearer Notes ETC", "Plan 4: 4GLD.DE (Aur)", "Țintă 20% (P2-P4)", 0.00, 0.00, "EUR", 0.00, 81.20, None, None, "Plan 4 separat – Cumpără dacă ponderea < 20% (0% TER)"),
    ("SPYD.DE", "IE00B6YX5D40", "SPDR S&P US Dividend Aristocrats", "ETF Dividende (Deținut)", "Individual", 51.01, 62.11, "EUR", 12.97, 82.82, 80.0, 77.0, "Păstrează; încasează dividendele"),
    ("PEP", "US7134481081", "PepsiCo", "Acțiune Recomandată (Deținută)", "Individual", 37.22, 37.85, "USD", 2.48, 137.10, 134.0, 130.0, "Acumulare graduală la retroceso"),
    ("VICI", "US9256521090", "VICI Properties", "REIT Recomandat (Deținut)", "Individual", 80.25, 67.00, "USD", -9.27, 24.27, 23.5, 22.5, "Acumulare mică la retroceso"),
    ("NVO", "DK0062498333", "Novo Nordisk", "Acțiune Calitate (Deținută)", "Individual", 199.74, 187.44, "USD", -6.13, 40.74, 39.5, 38.0, "Păstrează; acumulare graduală"),
    ("RHM.DE", "DE0007030009", "Rheinmetall", "Acțiune Apărare (Deținută)", "Individual", 184.77, 155.64, "EUR", -28.78, 778.20, 750.0, 720.0, "Păstrează; nu mări automat"),
    ("INTC", "US4581401001", "Intel", "Acțiune Tech (Deținută)", "Individual", 54.69, 152.80, "USD", 98.11, 55.35, 52.0, 49.0, "Păstrează; redresare în curs"),
    ("BATS.L", "GB0002875804", "British American Tobacco", "Acțiune Dividende (Deținută)", "Individual", 73.09, 110.81, "GBP", 47.55, 46.24, 44.5, 43.0, "Păstrează; dividend atractiv"),
    ("ZTS", "US98978V1035", "Zoetis", "Acțiune Calitate (Deținută)", "Individual", 78.28, 77.28, "USD", -0.21, 83.98, 81.0, 78.5, "Păstrează; așteaptă"),
    ("MCD", "US5801351017", "McDonald's", "Acțiune Defensivă (Deținută)", "Individual", 63.95, 65.18, "USD", 1.91, 283.35, 275.0, 266.0, "Păstrează; nucleu defensiv"),
    ("O", "US7561091049", "Realty Income", "REIT Lunar (Deținut)", "Individual", 52.63, 54.53, "USD", 5.28, 59.26, 57.5, 55.5, "Păstrează; dividend lunar"),
    ("BMY", "US1101221083", "Bristol-Myers Squibb", "Acțiune Pharma (Deținută)", "Individual", 20.13, 28.56, "USD", 9.54, 62.08, 60.0, 58.0, "Păstrează; monitorizează"),
    ("OXY", "US6745991058", "Occidental Petroleum", "Acțiune Energie (Deținută)", "Individual", 18.42, 25.04, "USD", 7.12, 54.42, 52.5, 50.5, "Păstrează; ciclicitate petrol")
)

COL_PORT = (
    "Tiker", "Companie", "Acțiuni", "Preț mediu", "Sector", "RSI (14)",
    "vs SMA 200 %", "Preț curent", "Mon.", "Valoare investită", "Valoare piață",
    "Divid.", "Divid. / an (Est.)", "Div. %", "YoC %", "Profit / Pierdere",
    "Rand. %", "Pond. %", "DECIZIE", "PRIORITATE", "OBSERVAȚII / CE VERIFICI"
)

DATA_PORT = (
    ("LYB", "LyondellBasell", 5.5, 51.39, "Materials", 32.6, -15.98, 53.04, "USD", 260.09, 268.44, 25.61, 13.97, 5.20, 5.37, 33.97, 13.06, 9.66, "NU MĂRI", "Ridicată", "Ciclicitate chimică; dividend redus anterior; reevaluează fluxul de numerar și datorie."),
    ("ARE", "Alexandria Real Estate", 7.0, 58.88, "Real Estate", 38.7, -16.60, 39.17, "USD", 379.30, 252.31, 15.90, 18.55, 7.35, 4.89, -111.09, -29.29, 9.08, "REEVALUARE / POSIBILĂ REDUCERE", "Foarte ridicată", "Pondere mare și pierdere importantă; verifică AFFO, ocupare (>92%), refinanțări și datorie."),
    ("GLAD", "Gladstone Capital", 12.0, 18.11, "Financials", 38.1, -3.03, 17.59, "USD", 199.98, 194.24, 1.69, 21.86, 11.26, 10.93, -4.06, -2.03, 6.99, "NU MĂRI", "Ridicată", "Randament mare; urmărește NII, NAV, credite neperformante și acoperirea dividendului."),
    ("NVO", "Novo Nordisk", 5.0, 43.41, "Healthcare", 51.6, -3.00, 40.74, "USD", 199.74, 187.44, 6.17, 8.53, 4.55, 4.27, -6.13, -3.07, 6.75, "PĂSTREAZĂ; ACUMULARE GRADUALĂ", "Medie", "Creștere și competiție; urmărește vânzările, marjele și cota de piață."),
    ("RHM.DE", "Rheinmetall", 0.2, 923.84, "Industrials", 43.8, -31.59, 778.20, "EUR", 184.77, 155.64, 0.35, 2.30, 1.48, 1.24, -28.78, -15.58, 5.60, "PĂSTREAZĂ; NU MĂRI AUTOMAT", "Medie", "Expunere industrială/de apărare; risc de evaluare și volatilitate."),
    ("INTC", "Intel", 3.0, 19.81, "Technology", 39.8, -37.24, 55.35, "USD", 54.69, 152.80, 0.0, 0.0, None, None, 98.11, 179.40, 5.50, "PĂSTREAZĂ", "Medie", "Redresare operațională, dar investiții mari și risc de execuție."),
    ("CMCSA", "Comcast", 6.0, 24.77, "Communication Services", 69.3, 9.71, 27.31, "USD", 136.75, 150.78, 4.17, 7.29, 4.83, 5.33, 18.20, 13.31, 5.43, "PĂSTREAZĂ; NU MĂRI", "Medie", "Afacere matură; urmărește fluxul de numerar și pierderea abonaților."),
    ("KHC", "Kraft Heinz", 5.0, 23.65, "Consumer Staples", 55.2, 8.94, 25.34, "USD", 108.82, 116.59, 4.58, 7.36, 6.31, 6.76, 12.35, 11.35, 4.20, "NU MĂRI", "Ridicată", "Presiune pe vânzări și profit operațional; verifică sustenabilitatea dividendului."),
    ("BATS.L", "British American Tobacco", 2.0, 30.50, "Consumer Staples", 55.5, 4.67, 46.24, "GBP", 73.09, 110.81, 9.83, 5.84, 5.27, 7.99, 47.55, 65.06, 3.99, "PĂSTREAZĂ", "Medie", "Dividend și numerar atractive; risc de reglementare și tranziție de produs."),
    ("ZTS", "Zoetis", 1.0, 85.07, "Healthcare", 57.6, -3.39, 83.98, "USD", 78.28, 77.28, 0.79, 1.95, 2.52, 2.49, -0.21, -0.27, 2.78, "PĂSTREAZĂ; AȘTEAPTĂ", "Medie", "Companie de calitate, dar urmărește redresarea creșterii și marjelor."),
    ("ISLN.L", "iShares Physical Silver ETC", 1.869, 50.02, "Commodities", 45.1, -30.57, 42.97, "USD", 86.03, 73.90, 0.0, 0.0, None, None, -12.13, -14.10, 2.66, "PĂSTREAZĂ LIMITAT", "Medie", "Expunere la argint; volatilă și fără venit din dividende."),
    ("VETH.DE", "VanEck Ethereum ETN", 9.0, 10.64, "Crypto / ETN", 29.2, -27.54, 8.01, "EUR", 95.80, 72.13, 0.0, 0.0, None, None, -23.67, -24.71, 2.60, "NU MĂRI", "Ridicată", "ETN crypto cu risc ridicat și costuri; verifică prospectul și emitentul."),
    ("VICI", "VICI Properties", 3.0, 29.07, "Real Estate", 46.4, -6.06, 24.27, "USD", 80.25, 67.00, 3.98, 5.00, 7.46, 6.23, -9.27, -11.55, 2.41, "PĂSTREAZĂ; ACUMULARE MICĂ", "Medie", "REIT cu venituri contractuale; urmărește AFFO, leverage și dobânzi."),
    ("MCD", "McDonald's", 0.25, 278.00, "Consumer Discretionary", 64.1, 3.50, 283.35, "USD", 63.95, 65.18, 0.68, 1.73, 2.65, 2.70, 1.91, 2.99, 2.35, "PĂSTREAZĂ", "Scăzută", "Afacere globală matură; urmărește evaluarea și creșterea comparabilă."),
    ("SPYD.DE", "SPDR S&P US Dividend Aristocrats", 0.75, 68.01, "ETF", 60.4, 12.45, 82.82, "EUR", 51.01, 62.11, 1.86, 1.13, 1.82, 2.22, 12.97, 25.42, 2.24, "PĂSTREAZĂ", "Medie", "ETF orientat spre dividende; înlocuit în planurile noi de FGEA.DE + VGWE.DE."),
    ("UGI", "UGI Corporation", 2.0, 31.89, "Utilities", 27.4, -7.68, 33.15, "USD", 58.68, 61.01, 3.32, 2.76, 4.52, 4.70, 5.65, 9.63, 2.20, "PĂSTREAZĂ; NU MĂRI", "Medie", "Utilități/energie; urmărește datorie, flux de numerar și profit ajustat."),
    ("VT0P.DE", "VanEck Crypto Leaders ETN", 12.0, 5.74, "Crypto / ETN", 28.6, -25.65, 4.89, "EUR", 68.89, 58.67, 0.0, 0.0, None, None, -10.22, -14.84, 2.11, "REDU / VERIFICĂ PROSPECTUL", "Ridicată", "Instrument cu risc de emitent/structură; verifică exact activul suport și leverage."),
    ("O", "Realty Income", 1.0, 57.20, "Real Estate", 54.7, -0.86, 59.26, "USD", 52.63, 54.53, 3.38, 2.99, 5.49, 5.69, 5.28, 10.03, 1.96, "PĂSTREAZĂ", "Medie", "REIT lunar; monitorizează AFFO, datorie și costul finanțării."),
    ("PFE", "Pfizer", 2.0, 23.62, "Healthcare", 51.4, 8.80, 28.73, "USD", 43.48, 52.87, 3.84, 3.17, 5.99, 7.28, 13.24, 30.44, 1.90, "PĂSTREAZĂ; NU MĂRI", "Medie", "Dividend atractiv, dar creștere și expirări de brevete de urmărit."),
    ("VBTC.DE", "VanEck Bitcoin ETN", 2.0, 30.58, "Crypto / ETN", 27.4, -28.61, 23.44, "EUR", 61.17, 46.88, 0.0, 0.0, None, None, -14.28, -23.35, 1.69, "PĂSTREAZĂ LIMITAT", "Ridicată", "Expunere Bitcoin; volatilitate mare. Nu depăși limita crypto stabilită."),
    ("ABF.L", "Associated British Foods", 2.0, 18.83, "Consumer Staples", 39.1, -0.35, 19.19, "GBP", 45.13, 45.99, 1.92, 1.51, 3.28, 3.35, 2.78, 6.15, 1.66, "PĂSTREAZĂ; MONITORIZEAZĂ", "Medie", "Diversificată, dar profit operațional sub presiune."),
    ("VZ", "Verizon", 1.0, 40.45, "Communication Services", 67.9, 6.46, 49.03, "USD", 37.22, 45.12, 2.06, 2.59, 5.74, 6.96, 9.96, 26.75, 1.62, "PĂSTREAZĂ; NU MĂRI", "Medie", "Dividend ridicat; urmărește datoria și fluxul de numerar."),
    ("NKE", "Nike", 1.4001, 48.65, "Consumer Discretionary", 42.8, -17.42, 34.38, "USD", 62.68, 44.29, 1.39, 2.11, 4.77, 3.37, -17.00, -27.12, 1.59, "AȘTEAPTĂ REDRESAREA", "Medie", "Redresare incompletă; urmărește stocurile, marjele și vânzările."),
    ("PEP", "PepsiCo", 0.3, 134.83, "Consumer Staples", 45.9, -2.56, 137.10, "USD", 37.22, 37.85, 1.85, 1.62, 4.28, 4.35, 2.48, 6.65, 1.36, "PĂSTREAZĂ; ACUMULARE GRADUALĂ", "Scăzută", "Consum defensiv și dividend; cumpără la evaluare rezonabilă."),
    ("CCCC", "C4 Therapeutics", 11.0, 2.21, "Healthcare", 52.0, -4.85, 3.18, "USD", 22.42, 32.19, 0.0, 0.0, None, None, 9.77, 43.60, 1.16, "REVIZUIRE SPECULATIVĂ", "Ridicată", "Poziție cu caracter speculativ; verifică lichiditatea și raportările."),
    ("EGLN.L", "iShares Physical Gold ETC", 0.5, 63.19, "Commodities", 52.4, -8.03, 67.43, "USD", 29.07, 31.02, 0.0, 0.0, None, None, 1.95, 6.71, 1.12, "PĂSTREAZĂ; ALEGERE UNICĂ AUR", "Medie", "Expunere aur; evită dublarea inutilă cu SGLD."),
    ("BMY", "Bristol-Myers Squibb", 0.5, 43.76, "Healthcare", 50.0, 4.01, 62.08, "USD", 20.13, 28.56, 1.11, 1.16, 4.06, 5.76, 9.54, 47.38, 1.03, "PĂSTREAZĂ; MONITORIZEAZĂ", "Medie", "Urmărește pipeline-ul, expirările de brevete și fluxul de numerar."),
    ("SXR8.DE", "iShares Core S&P 500 ETF", 0.0395, 601.51, "ETF", 46.7, 3.23, 718.30, "EUR", 23.76, 28.37, 0.0, 0.0, None, None, 4.61, 19.42, 1.02, "CUMPĂRARE PRIORITARĂ (80% PLAN 1)", "Scăzută", "ETF nucleu diversificat S&P 500; alimentează la retroceso."),
    ("SXRV.DE", "iShares NASDAQ 100 ETF", 0.0187, 1138.39, "ETF", 45.8, -1.44, 1399.60, "EUR", 21.29, 26.17, 0.0, 0.0, None, None, 4.88, 22.95, 0.94, "PĂSTREAZĂ (20% PLAN 1)", "Medie", "Expunere tech în Planul 1 XTB alături de SXR8.DE."),
    ("OXY", "Occidental Petroleum", 0.5, 40.03, "Energy", 40.3, -4.68, 54.42, "USD", 18.42, 25.04, 0.50, 0.48, 1.91, 2.60, 7.12, 38.66, 0.90, "PĂSTREAZĂ; MONITORIZEAZĂ", "Medie", "Ciclicitate petrol; urmărește prețul petrolului și reducerea datoriei."),
    ("SGLD.L", "Invesco Physical Gold ETC", 0.0731, 366.99, "Commodities", 49.4, -12.83, 363.21, "USD", 24.69, 24.43, 0.0, 0.0, None, None, -0.25, -1.03, 0.88, "ALEGE EGLN SAU SGLD", "Medie", "Dublură de expunere la aur; compară costul, spread-ul și structura."),
    ("F", "Ford Motor", 2.0, 9.15, "Consumer Discretionary", 47.9, -8.20, 11.79, "USD", 16.84, 21.70, 1.82, 1.10, 5.09, 6.56, 6.68, 39.66, 0.78, "PĂSTREAZĂ MIC; NU MĂRI", "Ridicată", "Ciclicitate auto, marje și tranziție EV."),
    ("COPX.L", "Global X Copper Miners ETF", 0.3536, 55.48, "ETF", 44.3, -21.16, 49.65, "USD", 18.05, 16.15, 0.0, 0.0, None, None, -1.90, -10.51, 0.58, "PĂSTREAZĂ SPECULATIV", "Ridicată", "ETF mineri cupru; volatilitate și risc ciclic."),
    ("URNU.DE", "Global X Uranium ETF", 0.9023, 19.19, "ETF", 45.0, -31.31, 15.83, "EUR", 17.32, 14.29, 0.0, 0.0, None, None, -3.03, -17.49, 0.51, "NU MĂRI", "Ridicată", "Expunere tematică uraniu; volatilitate și risc de evaluare."),
    ("SAB.MC", "Banco Sabadell", 4.0, 2.97, "Financials", 48.0, 10.08, 3.55, "EUR", 11.88, 14.19, 1.62, 2.28, 16.07, 19.19, 3.93, 33.06, 0.51, "PĂSTREAZĂ; MONITORIZEAZĂ", "Medie", "Bancă; urmărește marja netă de dobândă, creditele neperformante și evaluarea."),
    ("SOFI", "SoFi Technologies", 1.0, 18.67, "Financials", 39.2, -22.01, 13.08, "USD", 17.18, 12.04, 0.0, 0.0, None, None, -5.14, -29.94, 0.43, "PĂSTREAZĂ MIC; NU MĂRI", "Ridicată", "Creștere, dar volatilitate și risc de evaluare; poziție speculativă."),
    ("MPW", "Medical Properties Trust", 3.0, 4.74, "Real Estate", None, None, 1.94, "USD", 13.09, 5.36, 1.10, 0.0, None, None, -6.63, -50.67, 0.19, "REEVALUARE / POSIBILĂ IEȘIRE", "Foarte ridicată", "Risc imobiliar/finanțare și istoric de dividend sub presiune."),
    ("TISG.MI", "The Italian Sea Group", 6.0, 1.75, "Industrials", 24.2, -49.15, 0.605, "EUR", 10.50, 3.63, 0.0, 0.0, None, None, -6.87, -65.43, 0.13, "REEVALUARE / POSIBILĂ IEȘIRE", "Foarte ridicată", "Pierdere mare în CSV; cere verificare fundamentală și lichiditate."),
    ("ICU", "SeaStar Medical", 2.0, 5.68, "Healthcare", 23.9, -81.82, 0.576, "USD", 10.45, 1.06, 0.0, 0.0, None, None, -9.39, -89.85, 0.04, "REEVALUARE / POSIBILĂ IEȘIRE", "Foarte ridicată", "Pierdere extremă; verifică diluarea, numerarul și continuitatea activității."),
    ("YYAI", "AiRWA", 0.0375, 1198.82, "Technology", 42.2, -99.71, 0.716, "USD", 41.37, 0.02, 0.0, 0.0, None, None, -41.34, -99.94, 0.00, "REEVALUARE / POSIBILĂ IEȘIRE", "Foarte ridicată", "Pierdere extremă; verifică dacă instrumentul mai este lichid și situația emitentului.")
)

st.markdown("""<style>
[data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu, footer { display: none !important; }
.stApp { background: #13161b !important; color: #f1f5f9 !important; }
.block-container { padding: 0.8rem 1.2rem 1rem !important; max-width: 100% !important; }
h1, h2, h3, h4, p, span, label { color: #f1f5f9; }
hr { margin: 0.6rem 0 !important; border-color: #262b34 !important; }

.kpi { border: 1px solid #262b34; border-radius: 10px; padding: 8px 14px; background: #181c23; height: 70px; display: flex; flex-direction: column; justify-content: center; }
.pill { display: inline-flex; align-items: center; justify-content: center; background: rgba(34,197,94,0.14); color: #4ade80 !important; border: 1px solid rgba(34,197,94,0.3); padding: 3px 10px; border-radius: 14px; font-size: 0.8rem; font-weight: 600; width: 100%; margin-top: 2px; white-space: nowrap; }
.timer-pill { display: inline-flex; align-items: center; justify-content: center; background: rgba(37,99,235,0.18); color: #60a5fa !important; border: 1px solid rgba(59,130,246,0.35); padding: 3px 10px; border-radius: 14px; font-size: 0.78rem; font-weight: 600; width: 100%; margin-top: 4px; white-space: nowrap; }

div.stButton > button, div[data-testid="stDownloadButton"] > button { background: #181c23 !important; color: #e2e8f0 !important; border: 1px solid #2c323d !important; border-radius: 8px !important; font-weight: 600 !important; padding: 0.35rem 0.75rem !important; }
div.stButton > button:hover, div[data-testid="stDownloadButton"] > button:hover { background: #20252f !important; border-color: #3b82f6 !important; color: #fff !important; }
div[data-testid="stTextInput"] input { background: #181c23 !important; color: #f1f5f9 !important; border: 1px solid #2c323d !important; border-radius: 8px !important; padding: 0.35rem 0.65rem !important; font-size: 0.85rem !important; }
div[data-testid="stSelectbox"] > div > div { background: #181c23 !important; color: #f1f5f9 !important; border: 1px solid #2c323d !important; border-radius: 8px !important; }

.tbl-box { width: 100%; max-height: 60vh; overflow: auto; border: 1px solid #262b34; border-radius: 10px; background: #181c23; margin-bottom: 0.8rem; }
table.stbl { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 0.84rem; }
table.stbl thead th { position: sticky; top: 0; z-index: 4; background: #12151a !important; color: #94a3b8 !important; font-weight: 600; font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.03em; padding: 10px 12px; border-bottom: 1px solid #2e3440 !important; white-space: nowrap; text-align: left; }
table.stbl td { padding: 8px 12px; border-bottom: 1px solid #222730 !important; white-space: nowrap; color: #e2e8f0 !important; }
table.stbl tr:nth-child(even) td { background: #161a20; }
table.stbl tr:hover td { background: #212630 !important; }
table.stbl tr:last-child td { border-bottom: none !important; }

table.stbl th:first-child, table.stbl td:first-child { position: sticky; left: 0; background: #181c23; z-index: 2; border-right: 1px solid #262b34; font-weight: 700; color: #fff !important; }
table.stbl thead th:first-child { background: #12151a !important; z-index: 5; }
table.stbl tr:nth-child(even) td:first-child { background: #161a20; }
table.stbl tr:hover td:first-child { background: #212630 !important; }

.num { text-align: right !important; font-variant-numeric: tabular-nums; display: block; }
.pos { color: #4ade80 !important; font-weight: 600; }
.neg { color: #f87171 !important; font-weight: 600; }
</style>""", unsafe_allow_html=True)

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

def _pret_tradingview(tiker):
    sym = TV_MAP.get(tiker)
    baza = tiker.partition(".")[0]
    lista = (sym,) if sym else tuple(f"{b}:{baza}" for b in ("NASDAQ", "NYSE", "AMEX", "XETR", "LSE", "BME", "MIL"))
    for s in lista:
        try:
            r = requests.post("https://tradingview.com", json={"symbols": {"tickers": [s]}, "columns": ["close"]}, timeout=3)
            data = r.json().get("data", list())
            if data and data[0].get("d") and data[0]["d"][0] is not None:
                val = float(data[0]["d"][0])
                return val / 100.0 if s.startswith("LSE:") and val > 500 else val
        except Exception:
            continue
    return None

@st.cache_data(ttl=3600, show_spinner=False)
def preia_indicatori_tehnici(tikere):
    tech = {}
    if yf is None:
        return tech
    for t in tikere:
        try:
            hist = yf.Ticker(t).history(period="1y", interval="1d", auto_adjust=True)
            if hist is None or len(hist) < 20:
                continue
            close = hist["Close"].dropna()
            if t.endswith(".L") and float(close.iloc[-1]) > 500:
                close = close / 100.0
            ultim = float(close.iloc[-1])

            delta = close.diff()
            gain = delta.clip(lower=0).ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
            loss = (-delta.clip(upper=0)).ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
            rs = gain / loss.replace(0, float("nan"))
            rsi_val = float((100 - (100 / (1 + rs))).iloc[-1])

            sma200_pct = None
            if len(close) >= 200:
                sma200 = float(close.tail(200).mean())
                if sma200 > 0:
                    sma200_pct = round((ultim - sma200) / sma200 * 100.0, 2)

            tech[t] = (round(rsi_val, 1) if pd.notna(rsi_val) else None, sma200_pct)
        except Exception:
            continue
    return tech

@st.cache_data(ttl=55, show_spinner=False)
def preia_cotatii_live(tikere):
    preturi, surse = {}, {}
    for t in tikere:
        val = None
        if yf is not None:
            try:
                fi = yf.Ticker(t).fast_info
                p = fi.get("lastPrice") or fi.get("regularMarketPrice")
                if p and float(p) > 0:
                    val = float(p)
                    if t.endswith(".L") and val > 500:
                        val = val / 100.0
                    surse[t] = "YF"
            except Exception:
                val = None
        if val is None:
            val = _pret_tradingview(t)
            if val is not None:
                surse[t] = "TV"
        if val is not None and val > 0:
            preturi[t] = round(val, 4)
    return preturi, surse

def proceseaza_raport_xtb(fisier_bytes, nume_fisier, df_rec_in, df_port_in, start_init):
    df_r = df_rec_in.copy()
    df_p = df_port_in.copy()
    d_start = start_init
    tabele = list()
    nume = nume_fisier.lower()
    buf = io.BytesIO(fisier_bytes)

    if nume.endswith(".zip"):
        with zipfile.ZipFile(buf) as zf:
            for e in zf.namelist():
                if not e.startswith("__MACOSX") and e.lower().endswith((".xlsx", ".csv")):
                    b = io.BytesIO(zf.read(e))
                    if e.lower().endswith(".xlsx"):
                        xls = pd.ExcelFile(b)
                        tabele.extend((s, pd.read_excel(xls, sheet_name=s, header=None)) for s in xls.sheet_names)
                    else:
                        tabele.append((e, pd.read_csv(b, header=None)))
    elif nume.endswith(".xlsx"):
        xls = pd.ExcelFile(buf)
        tabele.extend((s, pd.read_excel(xls, sheet_name=s, header=None)) for s in xls.sheet_names)
    elif nume.endswith(".csv"):
        tabele.append((nume, pd.read_csv(buf, header=None)))

    if not tabele:
        return df_r, df_p, d_start, 0, "Fișierul nu conține tabele .xlsx sau .csv valide.", pd.DataFrame(), pd.DataFrame()

    upd = {}
    foi_deschise_gasite = False
    lista_cumparaturi = list()
    lista_vandute = list()

    for foaie, raw in tabele:
        if raw is None or raw.empty:
            continue
        hdr = next((i for i in range(min(50, len(raw))) if any(k in " ".join(str(x).lower() for x in raw.iloc[i].values) for k in ("symbol", "símbolo", "tiker"))), None)
        if hdr is None:
            continue
        sub = raw.iloc[hdr + 1:].copy()
        sub.columns = [str(c).strip() for c in raw.iloc[hdr].values]
        col = lambda chei: next((c for c in sub.columns if any(k in c.lower() for k in chei)), None)
        c_sym = col(("symbol", "símbolo", "tiker"))
        c_dt = col(("open time", "hora", "fecha", "data"))
        c_cdt = col(("close time", "cierre", "data închidere"))
        c_inv = col(("purchase", "compra", "invest"))
        c_val = col(("market", "mercado", "pia"))
        c_pr = col(("profit", "beneficio", "p/l"))
        c_vol = col(("volume", "volumen", "acțiuni"))
        c_open_p = col(("open price", "precio de apertura", "preț deschidere"))
        c_close_p = col(("close price", "precio de cierre", "preț închidere"))
        c_cur_p = col(("market price", "precio de mercado", "preț curent"))
        c_cur = col(("currency", "divisa", "mon"))

        if c_dt:
            dt = [d.date() for d in pd.to_datetime(sub[c_dt], dayfirst=True, errors="coerce").dropna() if date(2015, 1, 1) <= d.date() <= date.today()]
            if dt:
                d_start = min(d_start, min(dt))

        if not c_sym or any(x in foaie.lower() for x in ("cash", "efectivo")):
            continue

        este_inchis = any(x in foaie.lower() for x in ("closed", "cerrad"))
        if not este_inchis:
            foi_deschise_gasite = True

        for _, r in sub.iterrows():
            raw_sym = str(r.get(c_sym, "")).strip().upper()
            if not raw_sym or raw_sym in ("NAN", "NONE", "TOTAL"):
                continue
            baza = raw_sym.partition(".")[0]
            mon_r = str(r.get(c_cur, "USD")).strip().upper() if c_cur and pd.notna(r.get(c_cur)) else "USD"
            if mon_r not in ("EUR", "USD", "GBP"):
                mon_r = "USD"

            vol_rand = 0.0
            if c_vol and pd.notna(r.get(c_vol)):
                v_vol = pd.to_numeric(str(r.get(c_vol)).replace(",", ".").strip(), errors="coerce")
                if pd.notna(v_vol):
                    vol_rand = float(v_vol)

            op_val = None
            if c_open_p and pd.notna(r.get(c_open_p)):
                v_op = pd.to_numeric(str(r.get(c_open_p)).replace(",", ".").strip(), errors="coerce")
                if pd.notna(v_op):
                    op_val = float(v_op)

            cp_val = None
            if c_close_p and pd.notna(r.get(c_close_p)):
                v_cp = pd.to_numeric(str(r.get(c_close_p)).replace(",", ".").strip(), errors="coerce")
                if pd.notna(v_cp):
                    cp_val = float(v_cp)

            inv_r = pd.to_numeric(str(r.get(c_inv)).replace("€", "").replace("$", "").replace("£", "").replace(",", ".").strip(), errors="coerce") if c_inv and pd.notna(r.get(c_inv)) else None
            val_r = pd.to_numeric(str(r.get(c_val)).replace("€", "").replace("$", "").replace("£", "").replace(",", ".").strip(), errors="coerce") if c_val and pd.notna(r.get(c_val)) else None
            pr_r = pd.to_numeric(str(r.get(c_pr)).replace("€", "").replace("$", "").replace("£", "").replace(",", ".").strip(), errors="coerce") if c_pr and pd.notna(r.get(c_pr)) else None

            data_open_str = str(r.get(c_dt, "—")).split(" ")[0] if c_dt and pd.notna(r.get(c_dt)) else "—"
            data_close_str = str(r.get(c_cdt, "—")).split(" ")[0] if c_cdt and pd.notna(r.get(c_cdt)) else data_open_str

            if este_inchis:
                if vol_rand > 0:
                    lista_vandute.append({
                        "Tiker": raw_sym,
                        "Tiker Bază": baza,
                        "Data Vânzare": data_close_str,
                        "Acțiuni": round(vol_rand, 4),
                        "Preț Cumpărare": round(op_val, 4) if op_val is not None else None,
                        "Preț Vânzare": round(cp_val, 4) if cp_val is not None else None,
                        "Mon.": mon_r,
                        "Profit / Pierdere": round(float(pr_r), 2) if pd.notna(pr_r) else 0.0
                    })
                continue

            if vol_rand > 0:
                lista_cumparaturi.append({
                    "Tiker": raw_sym,
                    "Tiker Bază": baza,
                    "Data Cumpărare": data_open_str,
                    "Acțiuni": round(vol_rand, 4),
                    "Preț Achiziție": round(op_val, 4) if op_val is not None else None,
                    "Mon.": mon_r,
                    "Sumă Investită": round(float(inv_r), 2) if pd.notna(inv_r) else 0.0,
                    "Valoare Actuală": round(float(val_r), 2) if pd.notna(val_r) else 0.0,
                    "Profit / Pierdere": round(float(pr_r), 2) if pd.notna(pr_r) else 0.0
                })

            d = upd.setdefault(baza, {
                "raw_sym": raw_sym, "inv": 0.0, "val": 0.0, "pr": 0.0, "vol": 0.0,
                "cost_ponderat": 0.0, "cur_p": None, "mon": mon_r,
                "fi": False, "fv": False, "fp": False
            })
            d["vol"] += vol_rand
            if op_val is not None and vol_rand > 0:
                d["cost_ponderat"] += op_val * vol_rand
@st.fragment(run_every="60s")
def panou_live():
    df_rec, df_port, data_start, surse_live, df_cump, df_vand = incarca_date_portofoliu()
    azi = date.today()
    ani, luni, zile = azi.year - data_start.year, azi.month - data_start.month, azi.day - data_start.day
    if zile < 0:
        luni, zile = luni - 1, zile + 30
    if luni < 0:
        ani, luni = ani - 1, luni + 12

    fx = {"EUR": 1.0, "USD": 0.92, "GBP": 1.17}
    df_rec["Investit EUR (Real)"] = df_rec.apply(lambda r: r["Investit Real"] * fx[r["Mon."]], axis=1)
    df_rec["Valoare EUR (Real)"] = df_rec.apply(lambda r: r["Valoare Piață"] * fx[r["Mon."]], axis=1)
    inv_t = float(df_rec["Investit EUR (Real)"].sum())
    val_t = float(df_rec["Valoare EUR (Real)"].sum())
    prof_t = val_t - inv_t
    rand_t = (prof_t / inv_t * 100.0) if inv_t > 0 else 0.0

    nr_yf = sum(1 for s in surse_live.values() if s == "YF")
    nr_tv = sum(1 for s in surse_live.values() if s == "TV")

    c_data, c_timp, c_inv, c_val, c_rand, c_prof = st.columns((1.0, 1.25, 1.15, 1.15, 1.0, 1.05))
    c_data.markdown(f"<div style='font-size:1.55rem;font-weight:700;padding-top:16px;white-space:nowrap;'>{data_start.strftime('%d.%m.%Y')}</div>", unsafe_allow_html=True)
    with c_timp:
        st.markdown(f"<div class='pill'>&uarr; {ani} {'an' if ani==1 else 'ani'}, {luni} {'lună' if luni==1 else 'luni'}, {zile} {'zi' if zile==1 else 'zile'}</div>", unsafe_allow_html=True)
        st.markdown(f"<div id='live-cd' class='timer-pill'>🔄 Live 60s (YF:{nr_yf} TV:{nr_tv})</div>", unsafe_allow_html=True)
        components.html(f"""<script>
        const el = window.parent.document.getElementById('live-cd');
        if (el) {{
            let s = 60;
            clearInterval(window._liveTimer);
            window._liveTimer = setInterval(() => {{
                s--;
                if (s <= 0) {{
                    el.innerText = '🔄 Actualizare...';
                    s = 60;
                }} else {{
                    el.innerText = '🔄 Live ' + s + 's (YF:{nr_yf} TV:{nr_tv})';
                }}
            }}, 1000);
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
    vand_open = st.session_state.setdefault("vand_open", False)

    b1, b2, b3, b4, b5 = st.columns(5)
    if b1.button("⭐ Portofoliu Recomandat", use_container_width=True):
        st.session_state.sec = None if sec == "rec" else "rec"
        st.rerun(scope="fragment")
    if b2.button("📁 Portofoliu Complet", use_container_width=True):
        st.session_state.sec = None if sec == "comp" else "comp"
        st.rerun(scope="fragment")
    if b3.button("📉 Tikere Vândute", use_container_width=True):
        st.session_state.vand_open = not vand_open
        st.rerun(scope="fragment")
    if b4.button("📤 Importă Raport XTB", use_container_width=True):
        st.session_state.imp = not imp
        st.rerun(scope="fragment")
    if b5.button("📥 Exportă Date", use_container_width=True):
        st.session_state.exp = not exp
        st.rerun(scope="fragment")

    if st.session_state.vand_open:
        st.markdown("<h4 style='margin:0.5rem 0 0.2rem;color:#f87171;'>📉 Istoric Tikere Vândute (Poziții Închise XTB)</h4>", unsafe_allow_html=True)
        if df_vand.empty:
            st.info("ℹ️ Încarcă raportul complet XTB (.xlsx sau .zip cu foaia Closed Positions) folosind butonul **📤 Importă Raport XTB** pentru a vedea pozițiile vândute.")
        else:
            afiseaza_tabel(
                df_vand.drop(columns=["Tiker Bază"], errors="ignore"),
                {"Acțiuni": "{:.4f}", "Preț Cumpărare": "{:.2f}", "Preț Vânzare": "{:.2f}", "Profit / Pierdere": "{:+.2f}"}
            )

    if st.session_state.imp:
        c_up, c_btn_imp = st.columns((3.0, 1.2))
        with c_up:
            fis = st.file_uploader(
                "Selectează arhiva .zip sau fișierele .xlsx / .csv descărcate din XTB:",
                type=("zip", "xlsx", "csv"),
                key="uploader_xtb",
            )
        with c_btn_imp:
            st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
            if st.button("🚀 Încarcă datele", key="btn_confirma_import", use_container_width=True):
                if fis is None:
                    st.session_state["imp_msg"] = ("err", "❌ Nu ai selectat niciun fișier. Alege mai întâi un raport XTB.")
                else:
                    try:
                        raw_b = fis.getvalue()
                        _, _, d_nou, nr_poz, err_txt, _, _ = proceseaza_raport_xtb(
                            raw_b, fis.name, pd.DataFrame(DATA_REC, columns=COL_REC), pd.DataFrame(DATA_PORT, columns=COL_PORT), DATA_START
                        )
                        if err_txt or nr_poz == 0:
                            st.session_state["imp_msg"] = ("err", f"❌ Încărcare eșuată pentru **{fis.name}**: {err_txt or 'Date invalide.'}")
                        else:
                            st.session_state["fisier_bytes"] = raw_b
                            st.session_state["fisier_nume"] = fis.name
                            st.session_state["imp_msg"] = ("ok", f"✅ Datele din **{fis.name}** au fost încărcate cu succes! ({nr_poz} poziții active, data start: {d_nou.strftime('%d.%m.%Y')})")
                    except Exception as ex:
                        st.session_state["imp_msg"] = ("err", f"❌ Eroare la citirea fișierului **{fis.name}**: {ex}")
                st.rerun(scope="fragment")

        if "imp_msg" in st.session_state:
            tip_m, txt_m = st.session_state["imp_msg"]
            if tip_m == "ok":
                st.success(txt_m)
            else:
                st.error(txt_m)

    if st.session_state.exp:
        c_sel, c_csv, c_xls = st.columns((2.2, 1.0, 1.0))
        with c_sel:
            alegere_exp = st.selectbox(
                "Alege tabelul pentru export",
                (
                    "⭐ Portofoliu Recomandat (Planuri Unite)",
                    "📋 Plan XTB Investiții (4 Planuri)",
                    "📁 Portofoliu Complet (Toate Pozițiile)",
                    "📉 Tikere Vândute (Istoric Închideri)",
                ),
                label_visibility="collapsed",
                key="sel_export_tbl",
            )

        if alegere_exp.startswith("⭐"):
            df_exp = df_rec.merge(df_port[["Tiker", "RSI (14)", "vs SMA 200 %", "Preț mediu", "Preț curent"]], on="Tiker", how="left")
            df_exp["vs Preț Mediu %"] = ((df_exp["Preț curent"] - df_exp["Preț mediu"]) / df_exp["Preț mediu"] * 100.0).round(2)
            m1 = df_exp["Plan XTB / Categorie"].str.startswith("Plan 1")
            unite = list()
            sp1 = df_exp[m1]
            if not sp1.empty:
                unite.append({
                    "Tiker": "PLAN 1", "ISIN": "Plan XTB",
                    "Instrument / Companie": " + ".join(sp1["Tiker"]),
                    "Plan XTB / Categorie": sp1["Plan XTB / Categorie"].iloc[0],
                    "Alocare Plan": "100% Plan 1",
                    "Investit Real": round(sp1["Investit Real"].sum(), 2),
                    "Valoare Piață": round(sp1["Valoare Piață"].sum(), 2),
                    "Mon.": "EUR",
                    "Investit EUR (Real)": round(sp1["Investit EUR (Real)"].sum(), 2),
                    "Valoare EUR (Real)": round(sp1["Valoare EUR (Real)"].sum(), 2),
                    "Profit / Pierdere": round(sp1["Profit / Pierdere"].sum(), 2),
                    "RSI (14)": round(sp1["RSI (14)"].mean(), 1) if sp1["RSI (14)"].notna().any() else None,
                    "vs SMA 200 %": round(sp1["vs SMA 200 %"].mean(), 2) if sp1["vs SMA 200 %"].notna().any() else None,
                    "Mod Execuție": sp1["Mod Execuție"].iloc[0],
                })
            df_exp = pd.concat([pd.DataFrame(unite), df_exp[~m1]], ignore_index=True)
            nume_fis = f"portofoliu_recomandat_{azi}"
        elif alegere_exp.startswith("📋"):
            df_exp = df_rec[df_rec["Plan XTB / Categorie"].str.startswith("Plan ")].merge(
                df_port[["Tiker", "RSI (14)", "vs SMA 200 %", "Preț mediu", "Preț curent"]], on="Tiker", how="left"
            )
            df_exp["vs Preț Mediu %"] = ((df_exp["Preț curent"] - df_exp["Preț mediu"]) / df_exp["Preț mediu"] * 100.0).round(2)
            nume_fis = f"plan_xtb_investitii_{azi}"
        elif alegere_exp.startswith("📉"):
            df_exp = df_vand.drop(columns=["Tiker Bază"], errors="ignore")
            nume_fis = f"tikere_vandute_{azi}"
        else:
            df_exp = df_port.copy()
            nume_fis = f"portofoliu_complet_{azi}"

        def confirma_export(fmt_nume, tbl_nume, nr_randuri):
            if nr_randuri == 0:
                st.session_state["exp_msg"] = ("err", f"❌ Export eșuat: Tabelul **{tbl_nume}** nu conține date.")
            else:
                st.session_state["exp_msg"] = ("ok", f"✅ Tabelul **{tbl_nume}** ({nr_randuri} rânduri) a fost descărcat cu succes în format **{fmt_nume}**!") 
            with c_csv:
                st.download_button(
                    "⬇️ Descarcă CSV",
                    data=df_exp.to_csv(index=False).encode("utf-8-sig"),
                    file_name=f"{nume_fis}.csv",
                    mime="text/csv",
                    use_container_width=True,
                    key="dl_csv_btn",
                    on_click=confirma_export,
                    args=("CSV", alegere_exp, len(df_exp)),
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
                    on_click=confirma_export,
                    args=("Excel (.xlsx)", alegere_exp, len(df_exp)),
                )
    
            if "exp_msg" in st.session_state:
                tip_e, txt_e = st.session_state["exp_msg"]
                if tip_e == "ok":
                    st.success(txt_e)
                else:
                    st.error(txt_e)
    
        def afiseaza_detaliu_achizitii(tiker_ales):
            if not tiker_ales or tiker_ales == "— Selectează tiker pentru detalii cumpărături —":
                return
            baza_sel = tiker_ales.partition(".")[0]
            st.markdown(f"<h5 style='margin:0.4rem 0 0.2rem;color:#60a5fa;'>🧾 Istoric Cumpărături pentru {tiker_ales}</h5>", unsafe_allow_html=True)
            if not df_cump.empty and baza_sel in set(df_cump["Tiker Bază"]):
                sub_c = df_cump[df_cump["Tiker Bază"] == baza_sel].drop(columns=["Tiker Bază"], errors="ignore")
                afiseaza_tabel(sub_c, {"Acțiuni": "{:.4f}", "Preț Achiziție": "{:.2f}", "Sumă Investită": "{:.2f}", "Valoare Actuală": "{:.2f}", "Profit / Pierdere": "{:+.2f}"})
            else:
                row_p = df_port[df_port["Tiker"].str.partition(".")[0] == baza_sel]
                if not row_p.empty:
                    r0 = row_p.iloc[0]
                    df_fallback = pd.DataFrame([{
                        "Tiker": r0["Tiker"], "Data Cumpărare": data_start.strftime("%d.%m.%Y"),
                        "Acțiuni": r0["Acțiuni"], "Preț Achiziție": r0["Preț mediu"], "Mon.": r0["Mon."],
                        "Sumă Investită": r0["Valoare investită"], "Valoare Actuală": r0["Valoare piață"],
                        "Profit / Pierdere": r0["Profit / Pierdere"]
                    }])
                    afiseaza_tabel(df_fallback, {"Acțiuni": "{:.4f}", "Preț Achiziție": "{:.2f}", "Sumă Investită": "{:.2f}", "Valoare Actuală": "{:.2f}", "Profit / Pierdere": "{:+.2f}"})
                st.caption("ℹ️ Pentru a vedea fiecare tranșă individuală de cumpărare, încarcă raportul XTB prin butonul **📤 Importă Raport XTB**.")
    
        cols_std = (
            "Tiker", "ISIN", "Instrument / Companie", "Plan XTB / Categorie",
            "Alocare Plan", "Investit Real", "Valoare Piață", "Mon.",
            "Investit EUR (Real)", "Valoare EUR (Real)", "Profit / Pierdere",
            "RSI (14)", "vs SMA 200 %", "Preț mediu", "Preț curent",
            "vs Preț Mediu %", "Preț Ref.", "Zona 1 (-3%)", "Zona 2 (-6%)", "Mod Execuție"
        )
        fmt_std = {
            "Investit Real": "{:.2f}", "Valoare Piață": "{:.2f}",
            "Investit EUR (Real)": "{:.2f} €", "Valoare EUR (Real)": "{:.2f} €",
            "Profit / Pierdere": "{:+.2f}", "RSI (14)": "{:.1f}",
            "vs SMA 200 %": "{:+.2f}%", "Preț mediu": "{:.2f}",
            "Preț curent": "{:.2f}", "vs Preț Mediu %": "{:+.2f}%",
            "Preț Ref.": "{:.2f}", "Zona 1 (-3%)": "{:.2f}", "Zona 2 (-6%)": "{:.2f}"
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
            ext = df_rec.merge(df_port[["Tiker", "RSI (14)", "vs SMA 200 %", "Preț mediu", "Preț curent"]], on="Tiker", how="left")
            ext["vs Preț Mediu %"] = (ext["Preț curent"] - ext["Preț mediu"]) / ext["Preț mediu"] * 100.0
    
            mask_p1 = ext["Plan XTB / Categorie"].str.startswith("Plan 1")
            randuri_unite = list()
            sub_p1 = ext[mask_p1]
            if not sub_p1.empty:
                randuri_unite.append({
                    "Tiker": "PLAN 1", "ISIN": "Plan XTB",
                    "Instrument / Companie": " + ".join(sub_p1["Tiker"]),
                    "Plan XTB / Categorie": sub_p1["Plan XTB / Categorie"].iloc[0],
                    "Alocare Plan": "100% Plan 1",
                    "Investit Real": round(sub_p1["Investit Real"].sum(), 2),
                    "Valoare Piață": round(sub_p1["Valoare Piață"].sum(), 2),
                    "Mon.": "EUR",
                    "Investit EUR (Real)": round(sub_p1["Investit EUR (Real)"].sum(), 2),
                    "Valoare EUR (Real)": round(sub_p1["Valoare EUR (Real)"].sum(), 2),
                    "Profit / Pierdere": round(sub_p1["Profit / Pierdere"].sum(), 2),
                    "RSI (14)": round(sub_p1["RSI (14)"].mean(), 1) if sub_p1["RSI (14)"].notna().any() else None,
                    "vs SMA 200 %": round(sub_p1["vs SMA 200 %"].mean(), 2) if sub_p1["vs SMA 200 %"].notna().any() else None,
                    "Preț mediu": None, "Preț curent": None, "vs Preț Mediu %": None,
                    "Preț Ref.": None, "Zona 1 (-3%)": None, "Zona 2 (-6%)": None,
                    "Mod Execuție": sub_p1["Mod Execuție"].iloc[0]
                })
            ext_unit = pd.concat([pd.DataFrame(randuri_unite), ext[~mask_p1]], ignore_index=True)
    
            st.markdown(f"<h4 style='margin:0.4rem 0;'>⭐ Portofoliu Recomandat — {len(ext_unit)} Poziții (4 Planuri XTB)</h4>", unsafe_allow_html=True)
            ext_unit = aplica_filtre_tehnice(ext_unit, "f_rec")
    
            c_search, c_plan, c_det, _ = st.columns((1.1, 1.35, 1.55, 1.0))
            with c_search:
                q_rec = st.text_input("Caută", placeholder="🔍 Caută tiker...", label_visibility="collapsed", key="q_rec")
            with c_plan:
                if st.button("📋 Plan XTB Investiții (4 Planuri)", key="btn_plan_xtb", use_container_width=True):
                    st.session_state.sec = "plan"
                    st.rerun(scope="fragment")
            with c_det:
                opt_tik_rec = ["— Selectează tiker pentru detalii cumpărături —"] + [t for t in ext_unit["Tiker"] if t != "PLAN 1"]
                sel_tik_rec = st.selectbox("Detalii tiker rec", opt_tik_rec, label_visibility="collapsed", key="sel_tik_rec")
    
            afiseaza_detaliu_achizitii(sel_tik_rec)
            ext_unit = filtreaza_text(ext_unit, q_rec, "Instrument / Companie", "Plan XTB / Categorie")
            if ext_unit.empty:
                st.info("Nicio poziție nu îndeplinește criteriile selectate.")
            else:
                afiseaza_tabel(ext_unit[list(cols_std)], fmt_std)
    
        elif st.session_state.sec == "plan":
            df_planuri = df_rec[df_rec["Plan XTB / Categorie"].str.startswith("Plan ")].merge(
                df_port[["Tiker", "RSI (14)", "vs SMA 200 %", "Preț mediu", "Preț curent"]], on="Tiker", how="left"
            )
            df_planuri["vs Preț Mediu %"] = (df_planuri["Preț curent"] - df_planuri["Preț mediu"]) / df_planuri["Preț mediu"] * 100.0
    
            tinte_p24 = {"FGEA.DE": 50.0, "VGWE.DE": 30.0, "4GLD.DE": 20.0}
            val_p24 = float(df_planuri[df_planuri["Tiker"].isin(tinte_p24)]["Valoare EUR (Real)"].sum())
            for idx_r, row_p in df_planuri.iterrows():
                tk = row_p["Tiker"]
                if tk in tinte_p24:
                    tinta = tinte_p24[tk]
                    pond_act = (float(row_p["Valoare EUR (Real)"]) / val_p24 * 100.0) if val_p24 > 0 else 0.0
                    status_aloc = f"CUMPĂRĂ ({pond_act:.1f}% / {tinta:.0f}%)" if pond_act < tinta else f"AȘTEAPTĂ ({pond_act:.1f}% / {tinta:.0f}%)"
                    df_planuri.at[idx_r, "Alocare Plan"] = status_aloc
    
            st.markdown(f"<h4 style='margin:0.4rem 0;'>📋 Plan XTB Investiții — 4 Planuri ({len(df_planuri)} Poziții)</h4>", unsafe_allow_html=True)
            df_planuri = aplica_filtre_tehnice(df_planuri, "f_plan")
    
            c_search_p, c_back_p, c_det_p, _ = st.columns((1.1, 1.35, 1.55, 1.0))
            with c_search_p:
                q_plan = st.text_input("Caută în planuri", placeholder="🔍 Caută tiker...", label_visibility="collapsed", key="q_plan")
            with c_back_p:
                if st.button("✅ Plan XTB Investiții (4 Planuri)", key="btn_plan_close", use_container_width=True):
                    st.session_state.sec = "rec"
                    st.rerun(scope="fragment")
            with c_det_p:
                opt_tik_p = ["— Selectează tiker pentru detalii cumpărături —"] + list(df_planuri["Tiker"])
                sel_tik_p = st.selectbox("Detalii tiker plan", opt_tik_p, label_visibility="collapsed", key="sel_tik_p")

        afiseaza_detaliu_achizitii(sel_tik_p)

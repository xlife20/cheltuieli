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
    ("SXR8.DE", "IE00B5BMR087", "iShares Core S&P 500 ETF", "Plan 1: sp500 nasdaq100", "80% din plan", 23.76, 28.37, "EUR", 4.61, 718.30, 700.0, 675.0, "Manual la retroceso (urmărești SXR8.DE)"),
    ("SXRV.DE", "IE00B53SZB19", "iShares NASDAQ 100 ETF", "Plan 1: sp500 nasdaq100", "20% din plan", 21.29, 26.17, "EUR", 4.88, 1433.60, 1390.0, 1345.0, "Manual la retroceso (împreună cu SXR8)"),
    ("FGEA.DE", "IE000YUTMIU2", "Fidelity Global Quality Income", "Plan 2: Global Calitate & Aur", "50% din plan", 0.00, 0.00, "EUR", 0.00, 10.50, None, None, "Plan nou creat – Automat lunar (DCA)"),
    ("VGWE.DE", "IE00BK5BR626", "Vanguard FTSE All-World High Div", "Plan 2: Global Calitate & Aur", "30% din plan", 0.00, 0.00, "EUR", 0.00, 72.50, None, None, "Plan nou creat – Automat lunar (DCA)"),
    ("4GLD.DE", "DE000A0S9GB0", "Xetra-Gold Bearer Notes ETC", "Plan 2: Global Calitate & Aur", "20% din plan", 0.00, 0.00, "EUR", 0.00, 81.20, None, None, "Plan nou creat – Automat lunar (0% TER)"),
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
    ("ARE", "Alexandria Real Estate", 7.0, 58.88, "Real Estate", 38.7, -16.60, 39.17, "USD", 379.30, 252.31, 15.90, 18.55, 7.35, 4.89, -111.09, -29.29, 9.08, "REEVALUARE / POSIBILĂ REDUCERE", "Foarte ridicată", "Pondere mare și pierdere importantă; verifică FFO, ocupare, refinanțări și datorie."),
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
    ("SPYD.DE", "SPDR S&P US Dividend Aristocrats", 0.75, 68.01, "ETF", 60.4, 12.45, 82.82, "EUR", 51.01, 62.11, 1.86, 1.13, 1.82, 2.22, 12.97, 25.42, 2.24, "PĂSTREAZĂ", "Medie", "ETF orientat spre dividende; înlocuit în planul nou de FGEA.DE + VGWE.DE (Acc)."),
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

div.stButton > button { background: #181c23 !important; color: #e2e8f0 !important; border: 1px solid #2c323d !important; border-radius: 8px !important; font-weight: 600 !important; padding: 0.35rem 0.75rem !important; }
div.stButton > button:hover { background: #20252f !important; border-color: #3b82f6 !important; color: #fff !important; }
div.stButton > button[kind="primary"] { background: #dc2626 !important; border-color: #ef4444 !important; color: #ffffff !important; }
div.stButton > button[kind="primary"]:hover { background: #b91c1c !important; border-color: #f87171 !important; color: #ffffff !important; }
div[data-testid="stTextInput"] input { background: #181c23 !important; color: #f1f5f9 !important; border: 1px solid #2c323d !important; border-radius: 8px !important; padding: 0.35rem 0.65rem !important; font-size: 0.85rem !important; }

.tbl-box { width: 100%; max-height: 62vh; overflow: auto; border: 1px solid #262b34; border-radius: 10px; background: #181c23; margin-bottom: 0.8rem; }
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
                            tabele.append((e, pd.read_csv(b, header=None)))
        elif nume.endswith(".xlsx"):
            xls = pd.ExcelFile(buf)
            tabele.extend((s, pd.read_excel(xls, sheet_name=s, header=None)) for s in xls.sheet_names)
        elif nume.endswith(".csv"):
            tabele.append((nume, pd.read_csv(buf, header=None)))
    return tabele

def incarca_date_portofoliu():
    df_rec = pd.DataFrame(DATA_REC, columns=COL_REC)
    df_port = pd.DataFrame(DATA_PORT, columns=COL_PORT)
    data_start = DATA_START

    if "fisiere_incarcate" in st.session_state and st.session_state["fisiere_incarcate"]:
        tabele = extrage_tabele_din_fisiere(st.session_state["fisiere_incarcate"])
        map_rec = {t.partition(".")[0]: t for t in df_rec["Tiker"]}
        map_port = {t.partition(".")[0]: t for t in df_port["Tiker"]}
        upd = {}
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
            c_inv = col(("purchase", "compra", "invest"))
            c_val = col(("market", "mercado", "pia"))
            c_pr = col(("profit", "beneficio", "p/l"))
            c_vol = col(("volume", "volumen", "acțiuni"))
            if c_dt:
                dt = [d.date() for d in pd.to_datetime(sub[c_dt], dayfirst=True, errors="coerce").dropna() if date(2015, 1, 1) <= d.date() <= date.today()]
                if dt:
                    data_start = min(data_start, min(dt))
            if not c_sym or any(x in foaie.lower() for x in ("closed", "cerrad", "cash", "efectivo")):
                continue
            for _, r in sub.iterrows():
                baza = str(r.get(c_sym, "")).strip().upper().partition(".")[0]
                if baza not in map_rec and baza not in map_port:
                    continue
                d = upd.setdefault(baza, {"inv": 0.0, "val": 0.0, "pr": 0.0, "vol": 0.0, "fi": False, "fv": False, "fp": False})
                for c, k, fl in ((c_inv, "inv", "fi"), (c_val, "val", "fv"), (c_pr, "pr", "fp"), (c_vol, "vol", None)):
                    v = pd.to_numeric(str(r.get(c)).replace("€", "").replace("$", "").replace("£", "").replace(",", ".").strip(), errors="coerce") if c and pd.notna(r.get(c)) else None
                    if pd.notna(v):
                        d[k] += float(v)
                        if fl:
                            d[fl] = True
        for baza, d in upd.items():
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
                if d["fi"]:
                    df_port.loc[idx, "Valoare investită"] = round(d["inv"], 2)
                if d["fv"]:
                    df_port.loc[idx, "Valoare piață"] = round(d["val"], 2)
                if d["fp"]:
                    df_port.loc[idx, "Profit / Pierdere"] = round(d["pr"], 2)
                if d["vol"] > 0:
                    df_port.loc[idx, "Acțiuni"] = round(d["vol"], 4)

    toate_tikere = tuple(sorted(set(df_rec["Tiker"]).union(set(df_port["Tiker"]))))
    preturi_live, surse_live = preia_cotatii_live(toate_tikere)
    fx_live = {"EUR": 1.0, "USD": 0.92, "GBP": 1.17}

    for i, r in df_port.iterrows():
        t = r["Tiker"]
        if t in preturi_live:
            p_nou = preturi_live[t]
            df_port.at[i, "Preț curent"] = p_nou
            act = float(r["Acțiuni"])
            inv = float(r["Valoare investită"])
            mon = r["Mon."]
            val_noua = round(act * p_nou * fx_live.get(mon, 1.0), 2)
            if val_noua > 0:
                df_port.at[i, "Valoare piață"] = val_noua
                df_port.at[i, "Profit / Pierdere"] = round(val_noua - inv, 2)
                if inv > 0:
                    df_port.at[i, "Rand. %"] = round((val_noua - inv) / inv * 100.0, 2)

    tot_port = float(df_port["Valoare piață"].sum())
    if tot_port > 0:
        df_port["Pond. %"] = (df_port["Valoare piață"] / tot_port * 100.0).round(2)

    map_port_rows = df_port.set_index("Tiker").to_dict("index")
    for i, r in df_rec.iterrows():
        t = r["Tiker"]
        if t in preturi_live:
            df_rec.at[i, "Preț Ref."] = preturi_live[t]
        if t in map_port_rows and float(r["Investit Real"]) > 0:
            pr_row = map_port_rows[t]
            df_rec.at[i, "Valoare Piață"] = pr_row["Valoare piață"]
            df_rec.at[i, "Profit / Pierdere"] = pr_row["Profit / Pierdere"]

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
                    "📋 Plan XTB Investiții (5 Poziții)",
                    "📁 Portofoliu Complet (Toate Pozițiile)",
                ),
                label_visibility="collapsed",
                key="sel_export_tbl",
            )

        if alegere_exp.startswith("⭐"):
            df_exp = df_rec.merge(df_port[["Tiker", "RSI (14)", "vs SMA 200 %", "Preț mediu", "Preț curent"]], on="Tiker", how="left")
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
                        "Plan XTB / Categorie": sp["Plan XTB / Categorie"].iloc[0],
                        "Alocare Plan": "100% plan",
                        "Investit Real": round(sp["Investit Real"].sum(), 2),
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
                df_port[["Tiker", "RSI (14)", "vs SMA 200 %", "Preț mediu", "Preț curent"]], on="Tiker", how="left"
            )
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
        mask_p2 = ext["Plan XTB / Categorie"].str.startswith("Plan 2")
        randuri_unite = list()
        for idx_p, m in (("PLAN 1", mask_p1), ("PLAN 2", mask_p2)):
            sub_p = ext[m]
            if not sub_p.empty:
                randuri_unite.append({
                    "Tiker": idx_p,
                    "ISIN": "Plan XTB",
                    "Instrument / Companie": " + ".join(sub_p["Tiker"]),
                    "Plan XTB / Categorie": sub_p["Plan XTB / Categorie"].iloc[0],
                    "Alocare Plan": "100% plan",
                    "Investit Real": round(sub_p["Investit Real"].sum(), 2),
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
                    "Preț Ref.": None,
                    "Zona 1 (-3%)": None,
                    "Zona 2 (-6%)": None,
                    "Mod Execuție": sub_p["Mod Execuție"].iloc[0]
                })
        ext_unit = pd.concat([pd.DataFrame(randuri_unite), ext[~(mask_p1 | mask_p2)]], ignore_index=True)

        st.markdown(f"<h4 style='margin:0.4rem 0;'>⭐ Portofoliu Recomandat — {len(ext_unit)} Poziții (Planuri Unite)</h4>", unsafe_allow_html=True)
        ext_unit = aplica_filtre_tehnice(ext_unit, "f_rec")

        c_search, c_plan, _ = st.columns((1.15, 1.35, 2.5))
        with c_search:
            q_rec = st.text_input("Caută", placeholder="🔍 Caută tiker...", label_visibility="collapsed", key="q_rec")
        with c_plan:
            if st.button("📋 Plan XTB Investiții", key="btn_plan_xtb", use_container_width=True):
                st.session_state.sec = "plan"
                st.rerun(scope="fragment")

        if q_rec:
            q = q_rec.strip().lower()
            ext_unit = ext_unit[
                ext_unit["Tiker"].str.lower().str.contains(q, na=False)
                | ext_unit["Instrument / Companie"].str.lower().str.contains(q, na=False)
                | ext_unit["ISIN"].str.lower().str.contains(q, na=False)
                | ext_unit["Plan XTB / Categorie"].str.lower().str.contains(q, na=False)
            ]

        if ext_unit.empty:
            st.info("Nicio poziție nu îndeplinește criteriile selectate.")
        else:
            afiseaza_tabel(ext_unit[list(cols_std)], fmt_std)

    elif st.session_state.sec == "plan":
        df_planuri = df_rec[df_rec["Plan XTB / Categorie"].str.startswith("Plan ")].merge(
            df_port[["Tiker", "RSI (14)", "vs SMA 200 %", "Preț mediu", "Preț curent"]], on="Tiker", how="left"
        )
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
            st.subheader("Sumar pe Monede (Fără conversie FX)")
            afiseaza_tabel(
                df_f.groupby("Mon.", as_index=False)[["Valoare investită", "Valoare piață", "Profit / Pierdere"]].sum(),
                {"Valoare investită": "{:.2f}", "Valoare piață": "{:.2f}", "Profit / Pierdere": "{:+.2f}"}
            )

panou_live()

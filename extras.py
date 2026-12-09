from datetime import date
import io
import zipfile
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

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
    ("TGT", "Target", 0.25, 87.12, "Consumer Discretionary", 59.3, 24.46, 173.68, "USD", 20.04, 39.96, 1.00, 1.06, 2.65, 5.28, 20.91, 104.35, 1.44, "PĂSTREAZĂ; MONITORIZEAZĂ", "Medie", "Redresare comercială; separă îmbunătățirea operațională de efectele excepționale."),

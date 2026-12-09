from datetime import date, timedelta
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Portofoliu Investiții", layout="wide")

# --- ISTORIC REAL PORTOFOLIU (Adaugă un rând nou aici când actualizezi datele) ---
# Format: ["AAAA-LL-ZZ", Total_Investit_EUR, Valoare_Actuala_EUR]
ISTORIC_PORTOFOLIU = [
    ["2026-12-09", 1072.81, 1106.79],
]

coloane_recomandat = [
    "Tiker", "ISIN", "Instrument / Companie", "Plan XTB / Categorie",
    "Alocare Plan", "Investit Real", "Valoare Piață", "Mon.",
    "Valoare EUR (Est.)", "Profit / Pierdere", "Preț Ref.",
    "Zona 1 (-3%)", "Zona 2 (-6%)", "Mod Execuție"
]

# Date reale din CSV-ul tău + noul plan creat (cu 0.00 EUR momentan)
date_recomandat = [
    ["SXR8.DE", "IE00B5BMR087", "iShares Core S&P 500 ETF", "Plan 1: sp500 nasdaq100", "80% din plan", 23.76, 28.37, "EUR", 28.37, 4.61, 718.30, 700.0, 675.0, "Manual la retroceso (urmărești SXR8.DE)"],
    ["SXRV.DE", "IE00B53SZB19", "iShares NASDAQ 100 ETF", "Plan 1: sp500 nasdaq100", "20% din plan", 21.29, 26.17, "EUR", 26.17, 4.88, 1433.60, 1390.0, 1345.0, "Manual la retroceso (împreună cu SXR8)"],
    ["FGEA.DE", "IE000YUTMIU2", "Fidelity Global Quality Income", "Plan 2: Global Calitate & Aur", "50% din plan", 0.00, 0.00, "EUR", 0.00, 0.00, 10.50, None, None, "Plan nou creat – Automat lunar (DCA)"],
    ["VGWE.DE", "IE00BK5BR626", "Vanguard FTSE All-World High Div", "Plan 2: Global Calitate & Aur", "30% din plan", 0.00, 0.00, "EUR", 0.00, 0.00, 72.50, None, None, "Plan nou creat – Automat lunar (DCA)"],
    ["4GLD.DE", "DE000A0S9GB0", "Xetra-Gold Bearer Notes ETC", "Plan 2: Global Calitate & Aur", "20% din plan", 0.00, 0.00, "EUR", 0.00, 0.00, 81.20, None, None, "Plan nou creat – Automat lunar (0% TER)"],
    ["SPYD.DE", "IE00B6YX5D40", "SPDR S&P US Dividend Aristocrats", "ETF Dividende (Deținut)", "Individual", 51.01, 62.11, "EUR", 62.11, 12.97, 82.82, 80.0, 77.0, "Păstrează; încasează dividendele"],
    ["PEP", "US7134481081", "PepsiCo", "Acțiune Recomandată (Deținută)", "Individual", 37.22, 37.85, "USD", 34.82, 2.48, 137.10, 134.0, 130.0, "Acumulare graduală la retroceso"],
    ["VICI", "US9256521090", "VICI Properties", "REIT Recomandat (Deținut)", "Individual", 80.25, 67.00, "USD", 61.64, -9.27, 24.27, 23.5, 22.5, "Acumulare mică la retroceso"],
    ["NVO", "DK0062498333", "Novo Nordisk", "Acțiune Calitate (Deținută)", "Individual", 199.74, 187.44, "USD", 172.44, -6.13, 40.74, 39.5, 38.0, "Păstrează; acumulare graduală"],
    ["RHM.DE", "DE0007030009", "Rheinmetall", "Acțiune Apărare (Deținută)", "Individual", 184.77, 155.64, "EUR", 155.64, -28.78, 778.20, 750.0, 720.0, "Păstrează; nu mări automat"],
    ["INTC", "US4581401001", "Intel", "Acțiune Tech (Deținută)", "Individual", 54.69, 152.80, "USD", 140.58, 98.11, 55.35, 52.0, 49.0, "Păstrează; redresare în curs"],
    ["BATS.L", "GB0002875804", "British American Tobacco", "Acțiune Dividende (Deținută)", "Individual", 73.09, 110.81, "GBP", 129.65, 47.55, 46.24, 44.5, 43.0, "Păstrează; dividend atractiv"],
    ["ZTS", "US98978V1035", "Zoetis", "Acțiune Calitate (Deținută)", "Individual", 78.28, 77.28, "USD", 71.10, -0.21, 83.98, 81.0, 78.5, "Păstrează; așteaptă"],
    ["MCD", "US5801351017", "McDonald's", "Acțiune Defensivă (Deținută)", "Individual", 63.95, 65.18, "USD", 59.97, 1.91, 283.35, 275.0, 266.0, "Păstrează; nucleu defensiv"],
    ["O", "US7561091049", "Realty Income", "REIT Lunar (Deținut)", "Individual", 52.63, 54.53, "USD", 50.17, 5.28, 59.26, 57.5, 55.5, "Păstrează; dividend lunar"],
    ["BMY", "US1101221083", "Bristol-Myers Squibb", "Acțiune Pharma (Deținută)", "Individual", 20.13, 28.56, "USD", 26.28, 9.54, 62.08, 60.0, 58.0, "Păstrează; monitorizează"],
    ["OXY", "US6745991058", "Occidental Petroleum", "Acțiune Energie (Deținută)", "Individual", 18.42, 25.04, "USD", 23.04, 7.12, 54.42, 52.5, 50.5, "Păstrează; ciclicitate petrol"]
]

df_recomandat = pd.DataFrame(date_recomandat, columns=coloane_recomandat)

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
    ["BMY", "Bristol-Myers Squibb", 0.5, 43.76, "Healthcare", 50.0, 4.01, 62.08, "USD", 20.13, 28.56, 1.11, 1.16, 4.06, 5.76, 9.54, 47.38, 1.03, "PĂSTREAZĂ; MONITORIZEAZĂ", "Medie", "Urmărește pipeline-ul, expirările de brevete și fluxul de numerar."],
    ["SXR8.DE", "iShares Core S&P 500 ETF", 0.0395, 601.51, "ETF", 46.7, 3.23, 718.30, "EUR", 23.76, 28.37, 0.0, 0.0, None, None, 4.61, 19.42, 1.02, "CUMPĂRARE PRIORITARĂ (80% PLAN 1)", "Scăzută", "ETF nucleu diversificat S&P 500; alimentează la retroceso."],
    ["SXRV.DE", "iShares NASDAQ 100 ETF", 0.0187, 1138.39, "ETF", 45.8, -1.44, 1399.60, "EUR", 21.29, 26.17, 0.0, 0.0, None, None, 4.88, 22.95, 0.94, "PĂSTREAZĂ (20% PLAN 1)", "Medie", "Expunere tech în Planul 1 XTB alături de SXR8.DE."],
    ["OXY", "Occidental Petroleum", 0.5, 40.03, "Energy", 40.3, -4.68, 54.42, "USD", 18.42, 25.04, 0.50, 0.48, 1.91, 2.60, 7.12, 38.66, 0.90, "PĂSTREAZĂ; MONITORIZEAZĂ", "Medie", "Ciclicitate petrol; urmărește prețul petrolului și reducerea datoriei."],
    ["F", "Ford Motor", 2.0, 9.15, "Consumer Discretionary", 47.9, -8.20, 11.79, "USD", 16.84, 21.70, 1.82, 1.10, 5.09, 6.56, 6.68, 39.66, 0.78, "PĂSTREAZĂ MIC; NU MĂRI", "Ridicată", "Ciclicitate auto, marje și tranziție EV."],
    ["SAB.MC", "Banco Sabadell", 4.0, 2.97, "Financials", 48.0, 10.08, 3.55, "EUR", 11.88, 14.19, 1.62, 2.28, 16.07, 19.19, 3.93, 33.06, 0.51, "PĂSTREAZĂ; MONITORIZEAZĂ", "Medie", "Bancă; urmărește marja netă de dobândă, creditele neperformante și evaluarea."],
    ["SOFI", "SoFi Technologies", 1.0, 18.67, "Financials", 39.2, -22.01, 13.08, "USD", 17.18, 12.04, 0.0, 0.0, None, None, -5.14, -29.94, 0.43, "PĂSTREAZĂ MIC; NU MĂRI", "Ridicată", "Creștere, dar volatilitate și risc de evaluare; poziție speculativă."],
    ["MPW", "Medical Properties Trust", 3.0, 4.74, "Real Estate", None, None, 1.94, "USD", 13.09, 5.36, 1.10, 0.0, None, None, -6.63, -50.67, 0.19, "REEVALUARE / POSIBILĂ IEȘIRE", "Foarte ridicată", "Risc imobiliar/finanțare și istoric de dividend sub presiune."],
    ["TISG.MI", "The Italian Sea Group", 6.0, 1.75, "Industrials", 24.2, -49.15, 0.605, "EUR", 10.50, 3.63, 0.0, 0.0, None, None, -6.87, -65.43, 0.13, "REEVALUARE / POSIBILĂ IEȘIRE", "Foarte ridicată", "Pierdere mare în CSV; cere verificare fundamentală și lichiditate."],
    ["ICU", "SeaStar Medical", 2.0, 5.68, "Healthcare", 23.9, -81.82, 0.576, "USD", 10.45, 1.06, 0.0, 0.0, None, None, -9.39, -89.85, 0.04, "REEVALUARE / POSIBILĂ IEȘIRE", "Foarte ridicată", "Pierdere extremă; verifică diluarea, numerarul și continuitatea activității."],
    ["YYAI", "AiRWA", 0.0375, 1198.82, "Technology", 42.2, -99.71, 0.716, "USD", 41.37, 0.02, 0.0, 0.0, None, None, -41.34, -99.94, 0.00, "REEVALUARE / POSIBILĂ IEȘIRE", "Foarte ridicată", "Pierdere extremă; verifică dacă instrumentul mai este lichid și situația emitentului."]
]


df_portofoliu = pd.DataFrame(date_portofoliu, columns=coloane_portofoliu)

ghid = [
    "1. DATE REALE ÎN TABEL: Tabelul de sus conține sumele reale investite în acțiunile și ETF-urile recomandate, plus noul plan creat (FGEA.DE, VGWE.DE, 4GLD.DE) cu 0.00 EUR momentan.",
    "2. CUM ACTUALIZEZI ISTORICUL PERMANENT: Deschide extras.py pe GitHub și adaugă un rând nou în ISTORIC_PORTOFOLIU (ex: ['2026-12-16', 1150.00, 1195.50]).",
    "3. PLAN 1 XTB (sp500 nasdaq100): 80% SXR8.DE + 20% SXRV.DE (100% EUR, Acc). Alimentează manual la retroceso urmărind SXR8.DE (700 € / 675 € / 646 €).",
    "4. PLAN 2 XTB (Global Calitate & Aur): 50% FGEA.DE + 30% VGWE.DE + 20% 4GLD.DE (100% EUR, Acc, 0% FX). Ideal pentru alimentare automată lunară.",
    "5. REGULĂ DE AUR: Nu mări pozițiile speculative sau cu prioritate 'Foarte ridicată' doar pentru a scădea prețul mediu."
]

def calculeaza_evolutie_reala(df_hist, zile_inapoi):
    if len(df_hist) < 2:
        return 0.0, 0.0
    ultima_zi = df_hist["Data"].iloc[-1]
    tinta_data = ultima_zi - timedelta(days=zile_inapoi)
    anterioare = df_hist[df_hist["Data"] <= tinta_data]
    ref = anterioare.iloc[-1] if not anterioare.empty else df_hist.iloc[0]
    ult = df_hist.iloc[-1]
    profit_ref = ref["Valoare Actuală (EUR)"] - ref["Total Investit (EUR)"]
    profit_ult = ult["Valoare Actuală (EUR)"] - ult["Total Investit (EUR)"]
    delta_eur = profit_ult - profit_ref
    delta_pct = (delta_eur / ref["Valoare Actuală (EUR)"] * 100.0) if ref["Valoare Actuală (EUR)"] > 0 else 0.0
    return delta_eur, delta_pct

st.title("📊 Portofoliu & Planuri de Investiții XTB")

tab1, tab2, tab3 = st.tabs([
    "⭐ Portofoliu Recomandat & Contor",
    "📁 Portofoliu Vechi (37 Poziții)",
    "📖 Ghid & Reguli"
])

with tab1:
    st.subheader("⏱️ Contor & Istoric Evoluție Portofoliu")

    df_istoric_baza = pd.DataFrame(
        ISTORIC_PORTOFOLIU,
        columns=["Data", "Total Investit (EUR)", "Valoare Actuală (EUR)"]
    )
    df_istoric_baza["Data"] = pd.to_datetime(df_istoric_baza["Data"]).dt.date

    with st.expander("📝 Vezi / Testează Înregistrările din Istoric (Poți adăuga rânduri noi)", expanded=False):
        df_editat = st.data_editor(
            df_istoric_baza,
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            column_config={
                "Data": st.column_config.DateColumn("Data", format="YYYY-MM-DD", required=True),
                "Total Investit (EUR)": st.column_config.NumberColumn(format="%.2f €", min_value=0.0, required=True),
                "Valoare Actuală (EUR)": st.column_config.NumberColumn(format="%.2f €", min_value=0.0, required=True),
            }
        )

    df_valid = df_editat.dropna().sort_values("Data").reset_index(drop=True)
    if df_valid.empty:
        df_valid = df_istoric_baza

    data_start = df_valid["Data"].iloc[0]
    total_investit = float(df_valid["Total Investit (EUR)"].iloc[-1])
    valoare_actuala = float(df_valid["Valoare Actuală (EUR)"].iloc[-1])
    profit_total_eur = valoare_actuala - total_investit
    profit_total_pct = (profit_total_eur / total_investit * 100.0) if total_investit > 0 else 0.0

    zile_reale = (date.today() - data_start).days
    ani_t = max(zile_reale, 0) // 365
    luni_t = (max(zile_reale, 0) % 365) // 30
    zile_t = (max(zile_reale, 0) % 365) % 30

    k1, k2, k3 = st.columns(3)
    k1.metric("Durată Portofoliu", f"{max(zile_reale, 0)} zile", f"Start: {data_start} ({ani_t}a {luni_t}l {zile_t}z)")
    k2.metric("Total Investit (Real)", f"{total_investit:.2f} €", f"Valoare actuală: {valoare_actuala:.2f} €")
    k3.metric("Profit / Pierdere Totală", f"{profit_total_eur:+.2f} €", f"{profit_total_pct:+.2f}%")

    d1_eur, d1_pct = calculeaza_evolutie_reala(df_valid, 1)
    d7_eur, d7_pct = calculeaza_evolutie_reala(df_valid, 7)
    d30_eur, d30_pct = calculeaza_evolutie_reala(df_valid, 30)
    d365_eur, d365_pct = calculeaza_evolutie_reala(df_valid, 365)

    st.markdown("**📈 Creștere Reală (Din Istoricul Înregistrărilor):**")
    g1, g2, g3, g4 = st.columns(4)
    g1.metric("Creștere / 1 Zi", f"{d1_eur:+.2f} €", f"{d1_pct:+.2f}%")
    g2.metric("Creștere / 7 Zile", f"{d7_eur:+.2f} €", f"{d7_pct:+.2f}%")
    g3.metric("Creștere / Lună (30z)", f"{d30_eur:+.2f} €", f"{d30_pct:+.2f}%")
    g4.metric("Creștere / An (365z)", f"{d365_eur:+.2f} €", f"{d365_pct:+.2f}%")

    if len(df_valid) >= 2:
        st.line_chart(df_valid.set_index("Data")[["Total Investit (EUR)", "Valoare Actuală (EUR)"]])

    st.divider()
    st.subheader("⭐ Portofoliu Recomandat (Date Reale + Planul Nou Creat)")

    total_rec_eur = df_recomandat["Valoare EUR (Est.)"].sum()
    st.caption(f"Valoare estimată a acestor poziții recomandate: **{total_rec_eur:.2f} EUR** (include noul plan cu 0.00 EUR momentan).")

    st.dataframe(
        df_recomandat.set_index("Tiker"),
        use_container_width=True,
        column_config={
            "Tiker": st.column_config.TextColumn("Tiker", pinned=True),
            "Investit Real": st.column_config.NumberColumn(format="%.2f"),
            "Valoare Piață": st.column_config.NumberColumn(format="%.2f"),
            "Valoare EUR (Est.)": st.column_config.NumberColumn(format="%.2f €"),
            "Profit / Pierdere": st.column_config.NumberColumn(format="%+.2f")
        }
    )

with tab2:
    col1, col2 = st.columns(2)
    with col1:
        prioritati = st.multiselect(
            "Filtrează după Prioritate:",
            options=df_portofoliu["PRIORITATE"].unique(),
            default=df_portofoliu["PRIORITATE"].unique()
        )
    with col2:
        monede = st.multiselect(
            "Filtrează după Monedă:",
            options=df_portofoliu["Mon."].unique(),
            default=df_portofoliu["Mon."].unique()
        )

    df_filtrat = df_portofoliu[
        (df_portofoliu["PRIORITATE"].isin(prioritati)) &
        (df_portofoliu["Mon."].isin(monede))
    ]

    st.dataframe(
        df_filtrat.set_index("Tiker"),
        use_container_width=True,
        column_config={
            "Tiker": st.column_config.TextColumn("Tiker", pinned=True)
        }
    )

    st.subheader("Sumar pe Monede (Fără conversie FX)")
    sumar_fx = df_filtrat.groupby("Mon.", as_index=False)[["Valoare investită", "Valoare piață", "Profit / Pierdere"]].sum()
    st.dataframe(sumar_fx, hide_index=True)

with tab3:
    st.subheader("Reguli de Administrare și Fiscalitate (Spania)")
    for regula in ghid:
        st.info(regula)


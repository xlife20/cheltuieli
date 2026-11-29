import streamlit as st
import pandas as pd
import io

st.set_page_config(page_title="Extras Bancar CaixaBank", page_icon="💳", layout="wide")
st.title("💳 Analiză Extras Bancar CaixaBank (EUR)")

# Funcție inteligentă de clasificare pe categorii
def clasifica_categorie(concepto, suma):
    c = str(concepto).upper()
    
    # VENITURI
    if suma > 0:
        if "NOMINA" in c or "TRANSF. A SU FAVOR" in c:
            return "💰 Salariu / Venit Principal"
        elif "BIZUM" in c:
            return "📲 Bizum Primit"
        elif "INGRESO CAJERO" in c:
            return "🏧 Depunere Numerar (Bancomat)"
        elif "CONSTIT. PRESTAMO" in c:
            return "🏦 Împrumut Bancar Primit"
        elif "TRANSFER" in c:
            return "🔄 Transfer Primit"
        elif "AMAZON" in c or "PAYU" in c:
            return "↩️ Rambursare Cumpărături"
        else:
            return "➕ Alte Venituri"
            
    # CHELTUIELI
    else:
        if "AEAT" in c or "EMBARGOS" in c or "AJUNTAMENT" in c or "REGISTRO PROPIEDA" in c:
            return "🏛️ Taxe și Impozite (AEAT / Stat)"
        elif "APLAZAM" in c or "PRESTAMO" in c or "PRS326" in c or "MYCARD" in c or "CRED " in c or "FINANCIE" in c:
            return "🏦 Rate, Credite și Carduri"
        elif "BIZUM" in c:
            return "📲 Bizum Trimis"
        elif "PAG NOMINAS" in c or "NOMINA" in c:
            return "💼 Plăți Salarii / Transferuri"
        elif any(k in c for k in ["ALDI", "MERCADONA", "CONSUM", "LIDL", "SUPER ", "MASYMAS", "UNIDE", "FORN"]):
            return "🛒 Supermarket și Alimente"
        elif any(k in c for k in ["ESTANC", "TABACOS", "EXPENDEDURIA", "MAQUINA VENDING"]):
            return "🚬 Tutun / Estanco"
        elif any(k in c for k in ["GENERALI", "MULTISEGUROS", "MYBOX"]):
            return "🛡️ Asigurări"
        elif any(k in c for k in ["PLENERGY", "E.S.", "PARKING", "ORA BENIDORM"]):
            return "⛽ Combustibil și Parcare"
        elif any(k in c for k in ["MCDONALD", "KFC", "BAR ", "KEBAB", "CAFE", "COPACABANA", "JIAN FANG", "DUMBRAVA", "PELUQUER", "ARENAL", "OCEANOGRA", "DELFINARIO", "HUMEDALES"]):
            return "🍔 Restaurante, Timp Liber și Îngrijire"
        elif any(k in c for k in ["AMAZON", "LEROY MERLIN", "PEPCO", "AZULEJOS", "PAYU", "NETFLIX"]):
            return "📦 Cumpărături Online, Casă și Abonamente"
        elif "REINT.CAJERO" in c:
            return "🏧 Retragere Numerar"
        elif "REVOLUT" in c or "TRANSFER" in c or c.startswith("IRF") or c.startswith("OBA") or c == "A":
            return "🔄 Transferuri / Revolut"
        else:
            return "📌 Alte Cheltuieli"

# Funcție de citire exactă a CSV-ului CaixaBank
def proceseaza_csv_caixabank(fisier):
    continut = fisier.getvalue().decode("utf-8", errors="ignore")
    linii = [l for l in continut.splitlines() if l.strip() and l.strip() != ";;;"]
    
    # Căutăm linia de antet "Concepto;Fecha;Importe;Saldo"
    start_row = 0
    for i, linie in enumerate(linii):
        if "Concepto;Fecha;Importe" in linie or "Concepto,Fecha,Importe" in linie:
            start_row = i
            break
            
    sep = ";" if ";" in linii[start_row] else ","
    df = pd.read_csv(io.StringIO("\n".join(linii[start_row:])), sep=sep)
    df = df.dropna(subset=["Concepto", "Fecha", "Importe"])
    
    # Curățare Importe și Saldo
    def curata_numar(val):
        s = str(val).replace("EUR", "").replace("€", "").strip()
        if "," in s and "." in s:
            s = s.replace(".", "").replace(",", ".")
        elif "," in s:
            s = s.replace(",", ".")
        return float(s)

    df["Suma (€)"] = df["Importe"].apply(curata_numar)
    if "Saldo" in df.columns:
        df["Sold Banca (€)"] = df["Saldo"].apply(curata_numar)
        
    df["Tip"] = df["Suma (€)"].apply(lambda x: "Venit" if x > 0 else "Cheltuiala")
    df["Categorie"] = df.apply(lambda r: clasifica_categorie(r["Concepto"], r["Suma (€)"]), axis=1)
    df["Data_dt"] = pd.to_datetime(df["Fecha"], format="%d/%m/%Y", errors="coerce")
    df["Luna"] = df["Data_dt"].dt.strftime("%Y-%m")
    
    # Redenumim coloanele curat
    coloane_finale = ["Fecha", "Luna", "Concepto", "Categorie", "Tip", "Suma (€)"]
    if "Sold Banca (€)" in df.columns:
        coloane_finale.append("Sold Banca (€)")
        
    df_final = df[coloane_finale].rename(columns={"Fecha": "Data", "Concepto": "Descriere"})
    return df_final

# Interfața de încărcare
fisier = st.file_uploader("📂 Încarcă fișierul CSV descărcat din CaixaBank", type=["csv"])

if fisier is not None:
    df = proceseaza_csv_caixabank(fisier)
    
    # Filtru opțional pe lună
    luni_disponibile = ["Toate lunile"] + sorted(df["Luna"].dropna().unique().tolist(), reverse=True)
    luna_selectata = st.selectbox("📅 Filtrează după lună:", luni_disponibile)
    
    if luna_selectata != "Toate lunile":
        df_afisat = df[df["Luna"] == luna_selectata].copy()
    else:
        df_afisat = df.copy()

    # Indicatori principali
    venituri = df_afisat[df_afisat["Suma (€)"] > 0]["Suma (€)"].sum()
    cheltuieli = df_afisat[df_afisat["Suma (€)"] < 0]["Suma (€)"].sum()
    balanta = venituri + cheltuieli

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Venituri", f"{venituri:,.2f} €")
    c2.metric("Total Cheltuieli", f"{cheltuieli:,.2f} €")
    c3.metric("Diferență Netă", f"{balanta:,.2f} €")
    if "Sold Banca (€)" in df_afisat.columns and not df_afisat.empty:
        c4.metric("Sold Ultima Tranzacție", f"{df_afisat.iloc['Sold Banca (€)']:,.2f} €")

    st.divider()

    # Tabele pe categorii
    col_st, col_dr = st.columns(2)
    with col_st:
        st.subheader("📉 Cheltuieli pe Categorii")
        df_ch = df_afisat[df_afisat["Suma (€)"] < 0].groupby("Categorie")["Suma (€)"].agg(["count", "sum"]).reset_index()
        df_ch.columns = ["Categorie", "Nr. Plăți", "Total (€)"]
        df_ch = df_ch.sort_values(by="Total (€)", ascending=True)
        st.dataframe(df_ch, use_container_width=True, hide_index=True)

    with col_dr:
        st.subheader("📈 Venituri pe Categorii")
        df_ven = df_afisat[df_afisat["Suma (€)"] > 0].groupby("Categorie")["Suma (€)"].agg(["count", "sum"]).reset_index()
        df_ven.columns = ["Categorie", "Nr. Încasări", "Total (€)"]
        df_ven = df_ven.sort_values(by="Total (€)", ascending=False)
        st.dataframe(df_ven, use_container_width=True, hide_index=True)

    st.divider()

    # Tabelul complet al tranzacțiilor
    st.subheader("📋 Toate Tranzacțiile Clasificate")
    st.dataframe(df_afisat, use_container_width=True, hide_index=True)

    # Descărcare Excel cu două foi (Tranzacții + Sumar Categorii)
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df_afisat.to_excel(writer, sheet_name="Tranzactii", index=False)
        df_ch.to_excel(writer, sheet_name="Cheltuieli_Categorii", index=False)
        df_ven.to_excel(writer, sheet_name="Venituri_Categorii", index=False)

    st.download_button(
        label="📥 Descarcă Raport Complet Excel (.xlsx)",
        data=buffer.getvalue(),
        file_name=f"Raport_CaixaBank_{luna_selectata}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
else:
    st.info("Încarcă fișierul CSV de la CaixaBank pentru a vedea automat categoriile și totalurile.")

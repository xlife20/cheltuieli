import streamlit as st
import pandas as pd
import xml.etree.ElementTree as ET
import io

st.set_page_config(page_title="Extras Bancar CaixaBank", page_icon="💳", layout="centered")
st.title("💳 Extras Bancar - Venituri și Cheltuieli (EUR)")

if "tranzactii" not in st.session_state:
    st.session_state.tranzactii = []

# 1. Funcție pentru citirea fișierelor CSV (CaixaBank sau standard)
def citeste_csv(fisier):
    continut = fisier.getvalue().decode("utf-8", errors="ignore")
    linii = continut.splitlines()
    
    # Căutăm rândul de antet (unde apare Fecha / Concepto / Importe sau Data / Suma)
    start_row = 0
    for i, linie in enumerate(linii):
        if any(cuv in linie.lower() for cuv in ["fecha", "concepto", "importe", "data", "descriere", "suma"]):
            start_row = i
            break
            
    separator = ";" if ";" in linii[start_row] else ","
    df_csv = pd.read_csv(io.StringIO("\n".join(linii[start_row:])), sep=separator)
    
    # Identificăm automat coloanele
    col_data = next((c for c in df_csv.columns if any(k in str(c).lower() for k in ["fecha", "data", "date"])), df_csv.columns)
    col_desc = next((c for c in df_csv.columns if any(k in str(c).lower() for k in ["concepto", "descri", "movimiento", "detalle"])), df_csv.columns[1] if len(df_csv.columns) > 1 else df_csv.columns)
    col_suma = next((c for c in df_csv.columns if any(k in str(c).lower() for k in ["importe", "suma", "amount", "valor"])), df_csv.columns[-1])
    
    date_extrase = []
    for _, row in df_csv.iterrows():
        val_suma = str(row[col_suma]).strip()
        if not val_suma or val_suma.lower() == "nan":
            continue
            
        # Curățăm formatul european (ex: "-1.250,50 €" -> -1250.50)
        val_suma = val_suma.replace("€", "").replace("EUR", "").strip()
        if "," in val_suma and "." in val_suma:
            val_suma = val_suma.replace(".", "").replace(",", ".")
        elif "," in val_suma:
            val_suma = val_suma.replace(",", ".")
            
        try:
            suma_num = float(val_suma)
        except ValueError:
            continue
            
        tip = "Cheltuiala" if suma_num < 0 else "Venit"
        date_extrase.append({
            "Data": str(row[col_data]).strip(),
            "Descriere": str(row[col_desc]).strip(),
            "Tip": tip,
            "Suma": round(suma_num, 2)
        })
    return date_extrase

# 2. Funcție pentru citirea fișierului XML CaixaBank
def citeste_xml_caixabank(fisier):
    continut = fisier.getvalue().decode("utf-8", errors="ignore")
    root = ET.fromstring(continut)
    ns = {"ss": "urn:schemas-microsoft-com:office:spreadsheet"}
    date_extrase = []
    sectiune = "Cheltuiala"
    
    for row in root.findall(".//ss:Row", ns):
        celule = [c.find("ss:Data", ns).text if c.find("ss:Data", ns) is not None else "" for c in row.findall("ss:Cell", ns)]
        text_rand = " ".join([str(x) for x in celule if x])
        if "Ingresos por categoría" in text_rand:
            sectiune = "Venit"
            continue
        elif "Gastos por categoría" in text_rand:
            sectiune = "Cheltuiala"
            continue
        elif any(k in text_rand for k in ["Total ", "Fecha:", "Mis Finanzas"]):
            continue
            
        numere = []
        for val in celule:
            try:
                if val is not None and val.strip() != "":
                    numere.append(float(val))
            except ValueError:
                pass
        if len(numere) >= 3:
            suma_finala = -abs(numere) if sectiune == "Cheltuiala" else abs(numere)
            date_extrase.append({
                "Data": "Perioadă CaixaBank",
                "Descriere": f"Grup CaixaBank ({int(numere)} mișcări)",
                "Tip": sectiune,
                "Suma": round(suma_finala, 2)
            })
    return date_extrase

# Secțiunea de încărcare fișiere (CSV, XLS, XML)
st.subheader("📂 Încarcă extras bancar (.csv, .xls, .xml)")
fisier_incarcat = st.file_uploader("Selectează fișierul CSV sau Excel", type=["csv", "xls", "xml", "xlsx"])

if fisier_incarcat is not None:
    if st.button("Importă datele din fișier"):
        try:
            nume = fisier_incarcat.name.lower()
            if nume.endswith(".csv"):
                noi_tranzactii = citeste_csv(fisier_incarcat)
            elif nume.endswith(".xlsx"):
                df_xl = pd.read_excel(fisier_incarcat)
                noi_tranzactii = df_xl.to_dict("records")
            else:
                noi_tranzactii = citeste_xml_caixabank(fisier_incarcat)
                
            if noi_tranzactii:
                st.session_state.tranzactii.extend(noi_tranzactii)
                st.success(f"Au fost importate {len(noi_tranzactii)} tranzacții cu succes!")
            else:
                st.warning("Nu s-au găsit tranzacții valide în fișier.")
        except Exception as e:
            st.error(f"Eroare la citirea fișierului: {e}")

st.divider()

# Sold inițial și adăugare manuală
sold_initial = st.number_input("Sold inițial în cont (€):", value=0.0, step=50.0)

with st.form("form_tranzactie", clear_on_submit=True):
    st.write("**Adaugă manual o tranzacție:**")
    col1, col2 = st.columns(2)
    with col1:
        data = st.date_input("Data")
        tip = st.selectbox("Tip tranzacție", ["Venit", "Cheltuiala"])
    with col2:
        descriere = st.text_input("Descriere (ex: Bizum, Mercadona, Salariu)")
        suma = st.number_input("Sumă (€)", min_value=0.01, step=10.0)
        
    if st.form_submit_button("Adaugă în extras") and descriere:
        suma_finala = -abs(suma) if tip == "Cheltuiala" else abs(suma)
        st.session_state.tranzactii.append({
            "Data": str(data),
            "Descriere": descriere,
            "Tip": tip,
            "Suma": round(suma_finala, 2)
        })

# Tabel final și sumar
lista_completa = [{"Data": "Start", "Descriere": "Sold inițial", "Tip": "Venit", "Suma": sold_initial}] + st.session_state.tranzactii
df = pd.DataFrame(lista_completa)
df["Sold Curent (€)"] = df["Suma"].cumsum().round(2)

st.subheader("📊 Extras Bancar")
st.dataframe(df, use_container_width=True)

total_venituri = df[df["Suma"] > 0]["Suma"].sum() - sold_initial
total_cheltuieli = df[df["Suma"] < 0]["Suma"].sum()
sold_final = df["Suma"].sum()

c1, c2, c3 = st.columns(3)
c1.metric("Total Venituri", f"{total_venituri:,.2f} €")
c2.metric("Total Cheltuieli", f"{total_cheltuieli:,.2f} €")
c3.metric("Sold Final", f"{sold_final:,.2f} €")

# Export CSV și Excel
col_b1, col_b2, col_b3 = st.columns(3)
with col_b1:
    st.download_button(
        label="📥 Descarcă CSV",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name="Extras_Bancar.csv",
        mime="text/csv"
    )
with col_b2:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False)
    st.download_button(
        label="📥 Descarcă Excel",
        data=buffer.getvalue(),
        file_name="Extras_Bancar.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
with col_b3:
    if st.button("🗑️ Resetează tabelul"):
        st.session_state.tranzactii = []
        st.rerun()

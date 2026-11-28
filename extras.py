import streamlit as st
import pandas as pd
import xml.etree.ElementTree as ET
import io

st.set_page_config(page_title="Extras Bancar CaixaBank", page_icon="💳", layout="centered")
st.title("💳 Extras Bancar - Venituri și Cheltuieli (EUR)")

if "tranzactii" not in st.session_state:
    st.session_state.tranzactii = []

# Funcție pentru citirea fișierului XML descărcat din CaixaBank (Mis Finanzas)
def citeste_xml_caixabank(fisier):
    continut = fisier.read().decode("utf-8", errors="ignore")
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
        elif "Total " in text_rand or "Fecha:" in text_rand or "Mis Finanzas" in text_rand:
            continue
            
        # Extragem rândurile numerice (Sumă, Procent, Nr. Mișcări)
        numere = []
        for val in celule:
            try:
                if val is not None and val.strip() != "":
                    numere.append(float(val))
            except ValueError:
                pass
                
        if len(numere) >= 3:
            suma = numere[0]
            nr_miscari = int(numere[2])
            suma_finala = -abs(suma) if sectiune == "Cheltuiala" else abs(suma)
            date_extrase.append({
                "Data": "Dec 2025 - Nov 2026",
                "Descriere": f"Grup CaixaBank ({nr_miscari} mișcări)",
                "Tip": sectiune,
                "Suma": round(suma_finala, 2)
            })
    return date_extrase

# 1. Încărcare fișier CaixaBank
st.subheader("📂 Încarcă extras CaixaBank (.xls / .xml)")
fisier_incarcat = st.file_uploader("Selectează fișierul descărcat din CaixaBank", type=["xls", "xml", "xlsx"])

if fisier_incarcat is not None:
    if st.button("Importă datele din fișier"):
        try:
            noi_tranzactii = citeste_xml_caixabank(fisier_incarcat)
            if noi_tranzactii:
                st.session_state.tranzactii.extend(noi_tranzactii)
                st.success(f"Au fost importate {len(noi_tranzactii)} poziții din CaixaBank!")
            else:
                st.warning("Nu s-au găsit date compatibile în acest fișier.")
        except Exception as e:
            st.error(f"Eroare la citirea fișierului: {e}")

st.divider()

# 2. Sold inițial și adăugare manuală
sold_initial = st.number_input("Sold inițial în cont (€):", value=1071.43, step=50.0)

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

# 3. Tabel final și sumar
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

# 4. Export Excel curat (.xlsx)
buffer = io.BytesIO()
with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
    df.to_excel(writer, index=False)

col_b1, col_b2 = st.columns(2)
with col_b1:
    st.download_button(
        label="📥 Descarcă Excel (.xlsx)",
        data=buffer.getvalue(),
        file_name="Extras_CaixaBank_Curat.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
with col_b2:
    if st.button("🗑️ Resetează tabelul"):
        st.session_state.tranzactii = []
        st.rerun()

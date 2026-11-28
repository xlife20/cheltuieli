import streamlit as st
import pandas as pd
import io

st.set_page_config(page_title="Extras Bancar", page_icon="💳", layout="centered")
st.title("💳 Extras Bancar - Venituri și Cheltuieli")

# Păstrăm tranzacțiile în memoria sesiunii
if "tranzactii" not in st.session_state:
    st.session_state.tranzactii = []

# 1. Sold inițial
sold_initial = st.number_input("Sold inițial în cont:", min_value=0.0, value=1000.0, step=50.0)

# 2. Formular pentru adăugare tranzacții
st.subheader("Adaugă o tranzacție nouă")
with st.form("form_tranzactie", clear_on_submit=True):
    col1, col2 = st.columns(2)
    with col1:
        data = st.date_input("Data")
        tip = st.selectbox("Tip tranzacție", ["Venit", "Cheltuiala"])
    with col2:
        descriere = st.text_input("Descriere (ex: Salariu, Chirie, Supermarket)")
        suma = st.number_input("Sumă", min_value=0.01, step=10.0)
        
    adauga = st.form_submit_button("Adaugă în extras")
    
    if adauga and descriere:
        suma_finala = -abs(suma) if tip == "Cheltuiala" else abs(suma)
        st.session_state.tranzactii.append({
            "Data": str(data),
            "Descriere": descriere,
            "Tip": tip,
            "Suma": suma_finala
        })

# 3. Construirea și afișarea extrasului bancar
lista_completa = [{"Data": "Start", "Descriere": "Sold initial", "Tip": "Venit", "Suma": sold_initial}] + st.session_state.tranzactii
df = pd.DataFrame(lista_completa)
df["Sold Curent"] = df["Suma"].cumsum()

st.subheader("📊 Extras Bancar")
st.dataframe(df, use_container_width=True)

# 4. Sumar financiar
total_venituri = df[df["Suma"] > 0]["Suma"].sum() - sold_initial
total_cheltuieli = df[df["Suma"] < 0]["Suma"].sum()
sold_final = df["Suma"].sum()

c1, c2, c3 = st.columns(3)
c1.metric("Total Venituri", f"{total_venituri:.2f}")
c2.metric("Total Cheltuieli", f"{total_cheltuieli:.2f}")
c3.metric("Sold Final", f"{sold_final:.2f}")

# 5. Buton descărcare Excel și resetare
buffer = io.BytesIO()
with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
    df.to_excel(writer, index=False)

col_btn1, col_btn2 = st.columns(2)
with col_btn1:
    st.download_button(
        label="📥 Descarcă Excel (.xlsx)",
        data=buffer.getvalue(),
        file_name="Extras_Bancar.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
with col_btn2:
    if st.button("🗑️ Șterge toate tranzacțiile"):
        st.session_state.tranzactii = []
        st.rerun()

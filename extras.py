import streamlit as st
import pandas as pd
import io

st.set_page_config(page_title="Extras Bancar CaixaBank", page_icon="💳", layout="wide")
st.title("💳 Analiză Extras Bancar CaixaBank (Anual & Lunar)")

# 1. Funcție de clasificare pe categorii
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

# 2. Procesare CSV CaixaBank
def proceseaza_fisiere_csv(lista_fisiere):
    toate_df = []
    
    for fisier in lista_fisiere:
        continut = fisier.getvalue().decode("utf-8", errors="ignore")
        linii = [l for l in continut.splitlines() if l.strip() and l.strip() != ";;;"]
        
        start_row = 0
        for i, linie in enumerate(linii):
            if "Concepto;Fecha;Importe" in linie or "Concepto,Fecha,Importe" in linie:
                start_row = i
                break
                
        sep = ";" if ";" in linii[start_row] else ","
        df = pd.read_csv(io.StringIO("\n".join(linii[start_row:])), sep=sep)
        df = df.dropna(subset=["Concepto", "Fecha", "Importe"])
        toate_df.append(df)
        
    df_total = pd.concat(toate_df, ignore_index=True)
    
    def curata_numar(val):
        s = str(val).replace("EUR", "").replace("€", "").strip()
        if "," in s and "." in s:
            s = s.replace(".", "").replace(",", ".")
        elif "," in s:
            s = s.replace(",", ".")
        return float(s)

    df_total["Suma (€)"] = df_total["Importe"].apply(curata_numar)
    if "Saldo" in df_total.columns:
        df_total["Sold Banca (€)"] = df_total["Saldo"].apply(curata_numar)
        
    df_total["Tip"] = df_total["Suma (€)"].apply(lambda x: "Venit" if x > 0 else "Cheltuiala")
    df_total["Categorie"] = df_total.apply(lambda r: clasifica_categorie(r["Concepto"], r["Suma (€)"]), axis=1)
    df_total["Data_dt"] = pd.to_datetime(df_total["Fecha"], format="%d/%m/%Y", errors="coerce")
    df_total = df_total.dropna(subset=["Data_dt"])
    
    df_total["An"] = df_total["Data_dt"].dt.year.astype(str)
    df_total["Nr_Luna"] = df_total["Data_dt"].dt.month
    
    nume_luni = {
        1: "01 - Ianuarie", 2: "02 - Februarie", 3: "03 - Martie", 4: "04 - Aprilie",
        5: "05 - Mai", 6: "06 - Iunie", 7: "07 - Iulie", 8: "08 - August",
        9: "09 - Septembrie", 10: "10 - Octombrie", 11: "11 - Noiembrie", 12: "12 - Decembrie"
    }
    df_total["Luna"] = df_total["Nr_Luna"].map(nume_luni)
    
    coloane_dup = ["Fecha", "Concepto", "Suma (€)"]
    if "Sold Banca (€)" in df_total.columns:
        coloane_dup.append("Sold Banca (€)")
    df_total = df_total.drop_duplicates(subset=coloane_dup)
    
    coloane_finale = ["Fecha", "An", "Luna", "Concepto", "Categorie", "Tip", "Suma (€)"]
    if "Sold Banca (€)" in df_total.columns:
        coloane_finale.append("Sold Banca (€)")
        
    return df_total[coloane_finale].rename(columns={"Fecha": "Data", "Concepto": "Descriere"})

# 3. Interfața de încărcare
fisiere = st.file_uploader(
    "📂 Încarcă unul sau mai multe fișiere CSV de la CaixaBank",
    type=["csv"],
    accept_multiple_files=True
)

if fisiere:
    df = proceseaza_fisiere_csv(fisiere)
    
    # PASUL 1: Alegerea Anului
    ani_disponibili = sorted(df["An"].unique().tolist(), reverse=True)
    an_selectat = st.selectbox("📆 1. Alege Anul:", ani_disponibili)
    df_an = df[df["An"] == an_selectat].copy()
    
    st.subheader(f"📊 Situația Lunară pe Anul {an_selectat}")
    sumar_lunar = df_an.groupby("Luna").apply(
        lambda g: pd.Series({
            "Venituri (€)": g[g["Suma (€)"] > 0]["Suma (€)"].sum(),
            "Cheltuieli (€)": g[g["Suma (€)"] < 0]["Suma (€)"].sum(),
            "Diferență Netă (€)": g["Suma (€)"].sum(),
            "Nr. Tranzacții": len(g)
        })
    ).reset_index().sort_values("Luna")
    
    col_tabel_an, col_grafic_an = st.columns([1.2, 1])
    with col_tabel_an:
        st.dataframe(sumar_lunar, use_container_width=True, hide_index=True)
    with col_grafic_an:
        grafic_df = sumar_lunar.set_index("Luna")[["Venituri (€)", "Cheltuieli (€)"]].copy()
        grafic_df["Cheltuieli (€)"] = grafic_df["Cheltuieli (€)"].abs()
        st.bar_chart(grafic_df)

    st.divider()

    # PASUL 2: Alegerea Lunii
    luni_din_an = ["Tot anul " + an_selectat] + sorted(df_an["Luna"].unique().tolist(), reverse=True)
    luna_selectata = st.selectbox(f"📅 2. Intră pe o lună din {an_selectat} pentru detalii:", luni_din_an)
    
    if luna_selectata.startswith("Tot anul"):
        df_afisat = df_an.copy()
    else:
        df_afisat = df_an[df_an["Luna"] == luna_selectata].copy()

    # Metrici
    venituri = df_afisat[df_afisat["Suma (€)"] > 0]["Suma (€)"].sum()
    cheltuieli = df_afisat[df_afisat["Suma (€)"] < 0]["Suma (€)"].sum()
    balanta = venituri + cheltuieli

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Venituri", f"{venituri:,.2f} €")
    c2.metric("Total Cheltuieli", f"{cheltuieli:,.2f} €")
    c3.metric("Diferență Netă", f"{balanta:,.2f} €")
    if "Sold Banca (€)" in df_afisat.columns and not df_afisat.empty:
        sold_ultim = df_afisat["Sold Banca (€)"].values
        c4.metric("Sold Final Perioadă", f"{sold_ultim:,.2f} €")

    st.info("💡 **Sfat:** Dă click pe căsuța din stânga oricărei categorii din tabelele de mai jos pentru a vedea exact ce plăți sau încasări conține!")

    # Tabele interactive pe categorii
    col_st, col_dr = st.columns(2)
    
    with col_st:
        st.subheader(f"📉 Cheltuieli pe Categorii ({luna_selectata})")
        df_ch = df_afisat[df_afisat["Suma (€)"] < 0].groupby("Categorie")["Suma (€)"].agg(["count", "sum"]).reset_index()
        df_ch.columns = ["Categorie", "Nr. Plăți", "Total (€)"]
        df_ch = df_ch.sort_values(by="Total (€)", ascending=True).reset_index(drop=True)
        
        event_ch = st.dataframe(
            df_ch,
            use_container_width=True,
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
            key="tabel_cheltuieli"
        )

    with col_dr:
        st.subheader(f"📈 Venituri pe Categorii ({luna_selectata})")
        df_ven = df_afisat[df_afisat["Suma (€)"] > 0].groupby("Categorie")["Suma (€)"].agg(["count", "sum"]).reset_index()
        df_ven.columns = ["Categorie", "Nr. Încasări", "Total (€)"]
        df_ven = df_ven.sort_values(by="Total (€)", ascending=False).reset_index(drop=True)
        
        event_ven = st.dataframe(
            df_ven,
            use_container_width=True,
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
            key="tabel_venituri"
        )

    # Afișarea detaliilor pentru categoria selectată cu click
    cat_selectata = None
    if len(event_ch.selection.rows) > 0:
        idx = event_ch.selection.rows
        cat_selectata = df_ch.loc[idx, "Categorie"]
    elif len(event_ven.selection.rows) > 0:
        idx = event_ven.selection.rows
        cat_selectata = df_ven.loc[idx, "Categorie"]

    if cat_selectata:
        st.success(f"🔍 **Detalii pentru categoria: {cat_selectata}**")
        df_detalii = df_afisat[df_afisat["Categorie"] == cat_selectata]
        st.dataframe(df_detalii, use_container_width=True, hide_index=True)

    st.divider()

    # Tabelul complet al tranzacțiilor
    st.subheader(f"📋 Toate Tranzacțiile ({luna_selectata})")
    st.dataframe(df_afisat, use_container_width=True, hide_index=True)

    # Descărcare Excel
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        sumar_lunar.to_excel(writer, sheet_name=f"Sumar_Lunar_{an_selectat}", index=False)

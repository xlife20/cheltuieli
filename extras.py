st.markdown("""
   <style>
       .block-container {
            padding-top: 2.8rem !important;
            padding-top: 2.6rem !important;
           padding-bottom: 1rem !important;
       }
        h1 {
            padding-top: 0rem !important;
            margin-top: 0rem !important;
            font-size: 1.9rem !important;
        }
       hr {
            margin-top: 0.6rem !important;
            margin-bottom: 0.6rem !important;
            margin-top: 0.8rem !important;
            margin-bottom: 0.8rem !important;
        }
        .card-kpi {
            border: 1px solid #333;
            border-radius: 6px;
            padding: 8px 12px;
            text-align: center;
            background-color: transparent;
            height: 76px;
            display: flex;
            flex-direction: column;
            justify-content: center;
        }
        .card-label {
            font-size: 0.82rem;
            opacity: 0.8;
            margin-bottom: 2px;
        }
        .card-val {
            font-size: 1.55rem;
            font-weight: 700;
            line-height: 1.15;
        }
        .data-mare {
            font-size: 1.65rem;
            font-weight: 600;
            padding-top: 20px;
            white-space: nowrap;
        }
        .timp-pill {
            display: inline-block;
            background-color: rgba(33, 195, 84, 0.14);
            color: #15803d;
            padding: 4px 10px;
            border-radius: 14px;
            font-size: 0.85rem;
            font-weight: 600;
            margin-top: 24px;
            white-space: nowrap;
       }
   </style>
""", unsafe_allow_html=True)


st.title("📊 Portofoliu & Planuri de Investiții XTB")

if "arata_import" not in st.session_state:
st.session_state.arata_import = False
if "sectiune_activa" not in st.session_state:
@@ -249,21 +279,23 @@
except Exception as e:
st.error(f"Eroare la citirea fișierului: {e}")

# --- 1. SUS DE TOT: DATA PRIMEI INVESTIȚII (TEXT DIRECT) + CRONOMETRUL ---
zile_reale = max((date.today() - data_start_detectata).days, 0)
ani_t = zile_reale // 365
luni_t = (zile_reale % 365) // 30
zile_t = (zile_reale % 365) % 30

c_top1, c_top2 = st.columns(2)
c_top1.metric("📅 Data Primei Investiții", data_start_detectata.strftime("%d.%m.%Y"), "Prima tranzacție în XTB")
c_top2.metric("⏱️ Timp Trecut de la Prima Investiție", f"{zile_reale} zile", f"{ani_t} ani, {luni_t} luni, {zile_t} zile")
# --- CALCULE REAL-TIME ---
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

st.divider()

# --- 2. SUMA REALĂ INVESTITĂ (17 POZIȚII) & RANDAMENTUL ---
fx_map = {"EUR": 1.0, "USD": 0.92, "GBP": 1.17}

df_rec_calc = df_recomandat.copy()
df_rec_calc["Investit EUR (Real)"] = df_rec_calc.apply(lambda r: r["Investit Real"] * fx_map[r["Mon."]], axis=1)
df_rec_calc["Valoare EUR (Real)"] = df_rec_calc.apply(lambda r: r["Valoare Piață"] * fx_map[r["Mon."]], axis=1)
@@ -273,25 +305,58 @@
real_profit_rec = real_valoare_rec - real_investit_rec
real_pct_rec = (real_profit_rec / real_investit_rec * 100.0) if real_investit_rec > 0 else 0.0

nr_poz_rec = len(df_recomandat)
nr_poz_rec_active = int((df_recomandat["Investit Real"] > 0).sum())
nr_poz_rec_noi = nr_poz_rec - nr_poz_rec_active
nr_poz_total = len(df_portofoliu)

m1, m2, m3 = st.columns(3)
m1.metric(f"💶 Sumă Reală Investită ({nr_poz_rec} Poziții)", f"{real_investit_rec:.2f} €", f"{nr_poz_rec_active} active + {nr_poz_rec_noi} noi")
m2.metric(f"💼 Valoare Actuală ({nr_poz_rec} Poziții)", f"{real_valoare_rec:.2f} €", "Convertit în EUR")
m3.metric("📈 Randament (17 Poziții)", f"{real_pct_rec:+.2f}%", f"{real_profit_rec:+.2f} €")
culoare_profit = "#eab308" if real_profit_rec >= 0 else "#ef4444"

# --- RÂNDUL 1 EXACT CA ÎN SCHIȚĂ (6 COLOANE PE UN SINGUR RÂND) ---
col_d, col_t, col_inv, col_val, col_rand, col_prof = st.columns([1.05, 1.15, 1.15, 1.15, 1.05, 1.05])

with col_d:
    st.markdown(f"<div class='data-mare'>{data_start_detectata.strftime('%d.%m.%Y')}</div>", unsafe_allow_html=True)

with col_t:
    st.markdown(f"<div class='timp-pill'>↑ {text_ani}, {text_luni}, {text_zile}</div>", unsafe_allow_html=True)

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

# --- 3. CELE 3 BUTOANE (IMPORTUL ULTIMUL ÎN DREAPTA) ---
# --- RÂNDUL 2: CELE 3 BUTOANE EXACT CA ÎN SCHIȚĂ ---
b_rec, b_comp, b_imp = st.columns(3)
with b_rec:
    if st.button(f"⭐ Portofoliu Recomandat ({nr_poz_rec} Poziții)", use_container_width=True):
    if st.button("⭐ Portofoliu Recomandat", use_container_width=True):
st.session_state.sectiune_activa = None if st.session_state.sectiune_activa == "recomandat" else "recomandat"
with b_comp:
    if st.button(f"📁 Portofoliu Complet ({nr_poz_total} Poziții)", use_container_width=True):
    if st.button("📁 Portofoliu Complet", use_container_width=True):
st.session_state.sectiune_activa = None if st.session_state.sectiune_activa == "complet" else "complet"
with b_imp:
if st.button("📤 Importă Raport XTB", use_container_width=True):
@@ -309,27 +374,32 @@
if "fisier_nume" in st.session_state:
st.success(f"✅ Raport încărcat: **{st.session_state['fisier_nume']}** (Data start: **{data_start_detectata}**)")

nr_poz_rec = len(df_recomandat)
nr_poz_rec_active = int((df_recomandat["Investit Real"] > 0).sum())
nr_poz_rec_noi = nr_poz_rec - nr_poz_rec_active
nr_poz_total = len(df_portofoliu)

if st.session_state.sectiune_activa == "recomandat":
st.subheader(f"⭐ Portofoliu Recomandat — {nr_poz_rec} Poziții ({nr_poz_rec_active} active + {nr_poz_rec_noi} noi în Planul 2)")

cols_afisare = [
"Tiker", "ISIN", "Instrument / Companie", "Plan XTB / Categorie",
"Alocare Plan", "Investit Real", "Valoare Piață", "Mon.",
"Investit EUR (Real)", "Valoare EUR (Real)", "Profit / Pierdere",
"Preț Ref.", "Zona 1 (-3%)", "Zona 2 (-6%)", "Mod Execuție"
]

st.dataframe(
df_rec_calc[cols_afisare].set_index("Tiker"),
use_container_width=True,
column_config={
"Tiker": st.column_config.TextColumn("Tiker", pinned=True),
"Investit Real": st.column_config.NumberColumn(format="%.2f"),
"Valoare Piață": st.column_config.NumberColumn(format="%.2f"),
"Investit EUR (Real)": st.column_config.NumberColumn(format="%.2f €"),
"Valoare EUR (Real)": st.column_config.NumberColumn(format="%.2f €"),
"Profit / Pierdere": st.column_config.NumberColumn(format="%+.2f")
}
)

elif st.session_state.sectiune_activa == "complet":
@@ -365,4 +435,3 @@
st.subheader("Sumar pe Monede (Fără conversie FX)")
sumar_fx = df_filtrat.groupby("Mon.", as_index=False)[["Valoare investită", "Valoare piață", "Profit / Pierdere"]].sum()
st.dataframe(sumar_fx, hide_index=True)

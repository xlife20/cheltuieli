from datetime import date
import os
import time
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Portofoliu Recomandat", layout="wide", initial_sidebar_state="collapsed")

nav1, nav2, nav3, nav4 = st.columns(4)
with nav1:
    st.page_link("app.py", label="🏠 Acasă (Dashboard)", use_container_width=True)
with nav2:
    st.page_link("pages/2_Bolsa_Dashboard.py", label="📈 Bolsa Dashboard", use_container_width=True)
with nav3:
    st.page_link("pages/3_Portofoliu_Recomandat.py", label="⭐ Portofoliu Recomandat", use_container_width=True)
with nav4:
    st.page_link("pages/XTB.py", label="💼 XTB Extras", use_container_width=True)
st.markdown("<hr>", unsafe_allow_html=True)

st.markdown("""<style>
[data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu { display: none !important; }
.stApp { background: #13161b !important; color: #f1f5f9 !important; }
.block-container { padding: 0.8rem 1.2rem 1rem !important; max-width: 100% !important; }
h1, h2, h3, h4, p, span, label { color: #f1f5f9; }
hr { margin: 0.6rem 0 !important; border-color: #262b34 !important; }
[data-stale="true"], .stApp [data-stale="true"], [data-testid="stAppViewBlockContainer"], div[data-testid="stVerticalBlock"] { opacity: 1 !important; transition: none !important; }
[data-testid="stStatusWidget"] { display: none !important; }

.kpi { border: 1px solid #262b34; border-radius: 10px; padding: 8px 14px; background: #181c23; height: 70px; display: flex; flex-direction: column; justify-content: center; }
.pill { display: inline-flex; align-items: center; justify-content: center; background: rgba(34,197,94,0.14); color: #4ade80 !important; border: 1px solid rgba(34,197,94,0.3); padding: 3px 10px; border-radius: 14px; font-size: 0.8rem; font-weight: 600; width: 100%; margin-top: 2px; white-space: nowrap; }
.timer-pill { display: inline-flex; align-items: center; justify-content: center; background: rgba(37,99,235,0.18); color: #60a5fa !important; border: 1px solid rgba(59,130,246,0.35); padding: 3px 10px; border-radius: 14px; font-size: 0.78rem; font-weight: 600; width: 100%; margin-top: 4px; white-space: nowrap; }

div.stButton > button { background: #181c23 !important; color: #e2e8f0 !important; border: 1px solid #2c323d !important; border-radius: 8px !important; font-weight: 600 !important; padding: 0.35rem 0.75rem !important; }
div.stButton > button:hover { background: #20252f !important; border-color: #3b82f6 !important; color: #fff !important; }
div.stButton > button[kind="primary"] { background: #dc2626 !important; border-color: #ef4444 !important; color: #ffffff !important; }
div[data-testid="stTextInput"] input { background: #181c23 !important; color: #f1f5f9 !important; border: 1px solid #2c323d !important; border-radius: 8px !important; padding: 0.35rem 0.65rem !important; font-size: 0.85rem !important; }

.tbl-box { width: 100%; max-height: 45vh; overflow: auto; border: 1px solid #262b34; border-radius: 10px; background: #181c23; margin-bottom: 0.6rem; }
table.stbl { width: 100%; table-layout: auto; border-collapse: separate; border-spacing: 0; font-size: 0.82rem; }
table.stbl thead th { position: sticky; top: 0; z-index: 4; background: #12151a !important; color: #facc15 !important; font-weight: 700; font-size: 0.70rem; text-transform: uppercase; padding: 8px 8px; border-bottom: 1px solid #2e3440 !important; text-align: center !important; }
table.stbl td { padding: 6px 8px; border-bottom: 1px solid #222730 !important; white-space: nowrap; color: #e2e8f0 !important; }
table.stbl tr:nth-child(even) td { background: #161a20; }
.num { text-align: right !important; font-variant-numeric: tabular-nums; display: block; }
.pos { color: #4ade80 !important; font-weight: 600; }
.neg { color: #f87171 !important; font-weight: 600; }
</style>""", unsafe_allow_html=True)

from pages.XTB import (
    filtreaza_text,
    incarca_date_portofoliu,
    preia_cotatii_live,
    preia_fundamentale_si_tehnice,
    salveaza_csv_pe_github,
    _cauta_sugestii_yf,
    _rezolva_isin_sau_tiker,
)

PONDERI_TINTA = {
    "VWCE": 30.0, "VGWE": 30.0,
    "PLAN 1": 25.0,
    "SXR8": 20.0,
    "SXRV": 5.0,
    "SPYD": 5.0,
    "FGEA": 5.0,
    "NVO": 5.0,
    "RHM": 5.0,
    "INTC": 3.0,
    "BATS": 4.0,
    "ZTS": 2.0,
    "MCD": 2.0,
    "PEP": 2.0,
    "BMY": 1.0,
    "OXY": 1.0,
    "O": 3.0,
    "VICI": 3.0,
    "4GLD": 3.0,
}

def _calc_info_pondere(tiker, val_actuala, val_totala):
    tk_up = str(tiker).strip().upper()
    baza = tk_up if tk_up == "PLAN 1" else tk_up.partition(".")[0]
    tinta_pct = PONDERI_TINTA.get(baza, 0.0)
    pond_act = (val_actuala / val_totala * 100.0) if val_totala > 0 else 0.0
    if tinta_pct <= 0:
        return pond_act, 0.0, 0.0, f"{pond_act:.1f}%"
    val_tinta_eur = val_totala * (tinta_pct / 100.0)
    lipsa_eur = max(0.0, val_tinta_eur - val_actuala)
    if pond_act >= tinta_pct:
        eticheta = f"✅ {pond_act:.1f}% / {tinta_pct:.0f}%"
    else:
        eticheta = f"{pond_act:.1f}% / {tinta_pct:.0f}% (-{lipsa_eur:.0f}€)"
    return pond_act, tinta_pct, lipsa_eur, eticheta

def _fmt_actiuni_txt(v):
    if pd.isna(v) or not isinstance(v, (int, float)):
        return "—"
    val_r = round(float(v), 2)
    return f"{int(val_r)}" if val_r == int(val_r) else f"{val_r:.2f}".rstrip("0").rstrip(".")

def afiseaza_tabel_secundar(df, fmt):
    out = df.copy()
    col_color = {"Sumă Netă (€)"}
    for c in out.columns:
        if c == "Acțiuni deținute":
            out[c] = out[c].apply(lambda v: f"<span class='num'>{_fmt_actiuni_txt(v)}</span>")
        elif c in fmt:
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

def afiseaza_tabel_interactiv(df_in, key_tbl):
    df_disp = df_in.copy().reset_index(drop=True)
    df_disp["Acțiuni deținute"] = df_disp["Acțiuni deținute"].apply(_fmt_actiuni_txt)

    def _style_pos_neg(val):
        if pd.isna(val) or not isinstance(val, (int, float)):
            return ""
        if val > 0:
            return "color: #4ade80; font-weight: 600;"
        if val < 0:
            return "color: #f87171; font-weight: 600;"
        return ""

    def _style_pondere(val):
        if isinstance(val, str) and val.startswith("✅"):
            return "color: #4ade80; font-weight: 700;"
        return "color: #93c5fd;"

    styler = (
        df_disp.style
        .format({
            "Investit EUR (Real)": "{:.2f} €",
            "Valoare EUR (Real)": "{:.2f} €",
            "Profit / Pierdere": "{:+.2f}",
            "RSI (14)": "{:.1f}",
            "vs SMA 200 %": "{:+.2f}%",
            "Preț mediu": "{:.2f}",
            "Preț curent": "{:.2f}",
            "vs Preț Mediu %": "{:+.2f}%",
        }, na_rep="—")
        .map(_style_pos_neg, subset=["Profit / Pierdere", "vs SMA 200 %", "vs Preț Mediu %"])
        .map(_style_pondere, subset=["Pondere %"])
    )

    event = st.dataframe(
        styler,
        key=key_tbl,
        use_container_width=True,
        hide_index=True,
        height=430,
        on_select="rerun",
        selection_mode="single-row",
        column_config={
            "Tiker": st.column_config.TextColumn("TIKER", width="small"),
            "ISIN": st.column_config.TextColumn("ISIN", width="small"),
            "Instrument / Companie": st.column_config.TextColumn("INSTRUMENT / COMPANIE", width="medium"),
            "Acțiuni deținute": st.column_config.TextColumn("ACȚIUNI", width="small"),
            "Mon.": st.column_config.TextColumn("MON.", width="small"),
            "Investit EUR (Real)": st.column_config.NumberColumn("INVESTIT (€)", width="small"),
            "Valoare EUR (Real)": st.column_config.NumberColumn("VALOARE (€)", width="small"),
            "Pondere %": st.column_config.TextColumn("PONDERE (ACT / ȚINTĂ)", width="medium"),
            "Profit / Pierdere": st.column_config.NumberColumn("PROFIT / PIERDERE", width="small"),
            "RSI (14)": st.column_config.NumberColumn("RSI (14)", width="small"),
            "vs SMA 200 %": st.column_config.NumberColumn("VS SMA 200 %", width="small"),
            "Preț mediu": st.column_config.NumberColumn("PREȚ MEDIU", width="small"),
            "Preț curent": st.column_config.NumberColumn("PREȚ CURENT", width="small"),
            "vs Preț Mediu %": st.column_config.NumberColumn("VS MEDIU %", width="small"),
        }
    )
    rows_sel = event.selection.rows if event and event.selection else []
    if rows_sel:
        return str(df_disp.iloc[rows_sel[0]]["Tiker"]).strip()
    return ""

@st.fragment(run_every="60s")
def panou_recomandat():
    df_rec, df_port, data_start, surse_live = incarca_date_portofoliu()
    azi = date.today()
    ani, luni, zile = azi.year - data_start.year, azi.month - data_start.month, azi.day - data_start.day
    if zile < 0:
        luni, zile = luni - 1, zile + 30
    if luni < 0:
        ani, luni = ani - 1, luni + 12

    df_rec["Investit EUR (Real)"] = df_rec["Investit Real"].astype(float)
    df_rec["Valoare EUR (Real)"] = df_rec["Valoare Piață"].astype(float)

    inv_t = float(df_rec["Investit EUR (Real)"].sum())
    val_t = float(df_rec["Valoare EUR (Real)"].sum())
    prof_t = val_t - inv_t
    rand_t = (prof_t / inv_t * 100.0) if inv_t > 0 else 0.0

    nr_yf = sum(1 for s in surse_live.values() if s == "YF")
    nr_tv = sum(1 for s in surse_live.values() if s == "TV")

    c_data, c_timp, c_inv, c_val, c_rand, c_prof = st.columns((1.0, 1.25, 1.15, 1.15, 1.0, 1.05))
    c_data.markdown(f"<div style='font-size:1.55rem;font-weight:700;padding-top:16px;white-space:nowrap;'>{data_start.strftime('%d.%m.%Y')}</div>", unsafe_allow_html=True)
    sec_ramase = 60 - (int(time.time()) % 60)
    with c_timp:
        st.markdown(f"<div class='pill'>&uarr; {ani} {'an' if ani==1 else 'ani'}, {luni} {'lună' if luni==1 else 'luni'}, {zile} {'zi' if zile==1 else 'zile'}</div>", unsafe_allow_html=True)
        st.markdown(f"<div id='live-cd-rec' class='timer-pill'>🔄 Live {sec_ramase}s (YF:{nr_yf} TV:{nr_tv})</div>", unsafe_allow_html=True)
        components.html(f"""<script>
        const el = window.parent.document.getElementById('live-cd-rec');
        if (el) {{
            clearInterval(window._liveTimerRec);
            const upd = () => {{
                const s = 60 - (Math.floor(Date.now() / 1000) % 60);
                el.innerText = '🔄 Live ' + s + 's (YF:{nr_yf} TV:{nr_tv})';
            }};
            upd();
            window._liveTimerRec = setInterval(upd, 1000);
        }}
        </script>""", height=0)

    for col, titlu, val, clr in (
        (c_inv, "Investit (Recomandat)", f"{inv_t:.2f} €", "#f1f5f9"),
        (c_val, "Valoare Actuală", f"{val_t:.2f} €", "#f1f5f9"),
        (c_rand, "Randament", f"{rand_t:+.2f}%", "#4ade80" if rand_t >= 0 else "#f87171"),
        (c_prof, "Profit", f"{prof_t:+.2f} €", "#4ade80" if prof_t >= 0 else "#f87171")
    ):
        col.markdown(f"<div class='kpi'><div style='font-size:0.74rem;color:#94a3b8;text-transform:uppercase;margin-bottom:2px;'>{titlu}</div><div style='font-size:1.45rem;font-weight:700;line-height:1.15;color:{clr};'>{val}</div></div>", unsafe_allow_html=True)

    st.divider()

    if "imp_status_rec" in st.session_state and st.session_state["imp_status_rec"]:
        st_tip, st_txt = st.session_state["imp_status_rec"]
        if st_tip == "success":
            st.success(st_txt)
        else:
            st.error(st_txt)

    cols_std = (
        "Tiker", "ISIN", "Instrument / Companie", "Acțiuni deținute",
        "Mon.", "Investit EUR (Real)", "Valoare EUR (Real)", "Pondere %",
        "Profit / Pierdere", "RSI (14)", "vs SMA 200 %", "Preț mediu",
        "Preț curent", "vs Preț Mediu %"
    )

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
        sel = st.session_state.setdefault("f_rec_univ", list())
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

    mod_rec = st.session_state.setdefault("mod_rec", "unit")

    ext = df_rec.merge(
        df_port[["Tiker", "Acțiuni", "RSI (14)", "vs SMA 200 %", "Preț mediu", "Preț curent"]],
        on="Tiker", how="left"
    ).rename(columns={"Acțiuni": "Acțiuni deținute"})
    ext["vs Preț Mediu %"] = (ext["Preț curent"] - ext["Preț mediu"]) / ext["Preț mediu"] * 100.0
    for idx_r, r_row in ext.iterrows():
        if pd.isna(r_row["RSI (14)"]) or pd.isna(r_row["vs SMA 200 %"]) or pd.isna(r_row["Preț curent"]):
            meta_r = preia_fundamentale_si_tehnice(r_row["Tiker"])
            if pd.isna(r_row["RSI (14)"]) and meta_r["rsi"] is not None:
                ext.at[idx_r, "RSI (14)"] = meta_r["rsi"]
            if pd.isna(r_row["vs SMA 200 %"]) and meta_r["sma200_pct"] is not None:
                ext.at[idx_r, "vs SMA 200 %"] = meta_r["sma200_pct"]
            if pd.isna(r_row["Preț curent"]) and pd.notna(r_row["Preț Ref."]):
                ext.at[idx_r, "Preț curent"] = r_row["Preț Ref."]
        if pd.isna(r_row["Acțiuni deținute"]):
            ext.at[idx_r, "Acțiuni deținute"] = 0.0

    tiker_activ = ""

    if mod_rec == "unit":
        mask_p1 = ext["Plan XTB / Categorie"].str.startswith("Plan 1")
        mask_p2 = ext["Plan XTB / Categorie"].str.startswith("Plan 2")
        randuri_unite = list()
        for idx_p, m in (("PLAN 1", mask_p1), ("PLAN 2", mask_p2)):
            sub_p = ext[m]
            if not sub_p.empty:
                val_plan = round(sub_p["Valoare EUR (Real)"].sum(), 2)
                randuri_unite.append({
                    "Tiker": idx_p,
                    "ISIN": "Plan XTB",
                    "Instrument / Companie": " + ".join(sub_p["Tiker"]),
                    "Acțiuni deținute": round(sub_p["Acțiuni deținute"].fillna(0).sum(), 2),
                    "Mon.": "EUR",
                    "Investit EUR (Real)": round(sub_p["Investit EUR (Real)"].sum(), 2),
                    "Valoare EUR (Real)": val_plan,
                    "Pondere %": "",
                    "Profit / Pierdere": round(sub_p["Profit / Pierdere"].sum(), 2),
                    "RSI (14)": round(sub_p["RSI (14)"].mean(), 1) if sub_p["RSI (14)"].notna().any() else None,
                    "vs SMA 200 %": round(sub_p["vs SMA 200 %"].mean(), 2) if sub_p["vs SMA 200 %"].notna().any() else None,
                    "Preț mediu": None,
                    "Preț curent": None,
                    "vs Preț Mediu %": None,
                })
        ext_unit = pd.concat([pd.DataFrame(randuri_unite), ext[~(mask_p1 | mask_p2)]], ignore_index=True)

        atinse = []
        etichete_pond = []
        for _, r in ext_unit.iterrows():
            p_act, p_tinta, lipsa_e, et = _calc_info_pondere(r["Tiker"], float(r["Valoare EUR (Real)"] or 0.0), val_t)
            etichete_pond.append(et)
            if p_tinta > 0 and p_act >= p_tinta:
                atinse.append(f"**{r['Tiker']}** ({p_act:.1f}% / {p_tinta:.0f}%)")
        ext_unit["Pondere %"] = etichete_pond

        if atinse:
            st.success(f"🎯 Pondere țintă atinsă pentru: {', '.join(atinse)}")
        st.markdown(f"<h4 style='margin:0.4rem 0;'>⭐ Portofoliu Recomandat — {len(ext_unit)} Poziții <small style='color:#94a3b8;font-size:0.78rem;'>(Bifează rândul din stânga pentru detalii instant)</small></h4>", unsafe_allow_html=True)
        ext_unit = aplica_filtre_tehnice(ext_unit, "f_rec")

        c_search, c_plan, c_edit, c_exp = st.columns((1.15, 1.35, 1.25, 1.25))
        with c_search:
            q_rec = st.text_input("Caută", placeholder="🔍 Caută tiker...", label_visibility="collapsed", key="q_rec")
        with c_plan:
            if st.button("📋 Plan XTB Investiții", key="btn_plan_xtb", use_container_width=True):
                st.session_state.mod_rec = "plan"
                st.rerun(scope="fragment")
        with c_edit:
            edit_rec = st.session_state.setdefault("edit_rec", False)
            if st.button("⚙️ Editează Lista", key="btn_edit_rec", use_container_width=True):
                st.session_state.edit_rec = not edit_rec
                st.rerun(scope="fragment")
        with c_exp:
            st.download_button(
                "📥 Exportă CSV Curat",
                data=ext_unit[list(cols_std)].to_csv(index=False).encode("utf-8-sig"),
                file_name=f"portofoliu_recomandat_{azi}.csv",
                mime="text/csv",
                use_container_width=True,
                key="dl_rec_clean"
            )

        if st.session_state.edit_rec:
            with st.container(border=True):
                c_add1, c_add2 = st.columns((3.8, 1.2))
                t_nou_raw = c_add1.text_input(
                    "Tiker sau ISIN",
                    placeholder="Scrie Tiker sau ISIN (ex: MSFT, EUNL.DE, US5949181045)...",
                    label_visibility="collapsed",
                    key="in_tiker_nou"
                ).strip()

                sugestii = _cauta_sugestii_yf(t_nou_raw) if len(t_nou_raw) >= 2 else []
                ales_din_lista = None
                if sugestii:
                    opt_sug = ["— Selectează din sugestii (sau apasă direct Adaugă) —"] + [s["eticheta"] for s in sugestii]
                    sel_sug = c_add1.selectbox("Sugestii găsite", opt_sug, label_visibility="collapsed", key="sel_sug_auto")
                    if sel_sug != opt_sug[0]:
                        ales_din_lista = next((s for s in sugestii if s["eticheta"] == sel_sug), None)

                if c_add2.button("➕ Adaugă", type="primary", use_container_width=True, key="btn_add_rec"):
                    cod_de_adaugat = ales_din_lista["tiker"] if ales_din_lista else t_nou_raw
                    if not cod_de_adaugat:
                        st.warning("Introdu un Tiker sau un ISIN valid.")
                    else:
                        t_rez, nume_rez, isin_rez, mon_auto = _rezolva_isin_sau_tiker(cod_de_adaugat)
                        if ales_din_lista:
                            nume_rez = ales_din_lista["nume"] or nume_rez
                            isin_rez = ales_din_lista["isin"] or isin_rez
                            mon_auto = ales_din_lista["mon"] or mon_auto

                        if t_rez in set(df_rec["Tiker"].str.upper()):
                            st.warning(f"Instrumentul {t_rez} există deja în Portofoliu Recomandat.")
                        else:
                            meta_nou = preia_fundamentale_si_tehnice(t_rez)
                            pret_map, _ = preia_cotatii_live((t_rez,))
                            p_ref = pret_map.get(t_rez)
                            isin_final = isin_rez or meta_nou["isin"] or "—"
                            nume_final = nume_rez or meta_nou["nume"] or t_rez

                            inv_init, val_init, prof_init = 0.0, 0.0, 0.0
                            if t_rez in set(df_port["Tiker"].str.upper()):
                                r_p = df_port[df_port["Tiker"].str.upper() == t_rez].iloc[0]
                                inv_init = float(r_p["Valoare investită"] or 0.0)
                                val_init = float(r_p["Valoare piață"] or 0.0)
                                prof_init = round(val_init - inv_init, 2)

                            rand_nou = pd.DataFrame([{
                                "Tiker": t_rez,
                                "ISIN": isin_final,
                                "Instrument / Companie": nume_final,
                                "Plan XTB / Categorie": "Poziție Recomandată",
                                "Alocare Plan": "Individual",
                                "Investit Real": inv_init,
                                "Valoare Piață": val_init,
                                "Mon.": mon_auto,
                                "Profit / Pierdere": prof_init,
                                "Preț Ref.": p_ref,
                                "Zona 1 (-3%)": None,
                                "Zona 2 (-6%)": None,
                                "Mod Execuție": "Păstrează; monitorizează"
                            }])
                            df_rec_upd = pd.concat([df_rec.drop(columns=["Investit EUR (Real)", "Valoare EUR (Real)"], errors="ignore"), rand_nou], ignore_index=True)
                            ok_gh, msg_gh = salveaza_csv_pe_github("recomandate.csv", df_rec_upd)
                            if ok_gh:
                                st.session_state["imp_status_rec"] = ("success", f"✅ Adăugat **{t_rez}** | ISIN: **{isin_final}** ({mon_auto}) și salvat pe GitHub!")
                            else:
                                st.session_state["imp_status_rec"] = ("error", f"⚠️ Eroare salvare GitHub: {msg_gh}")
                            st.rerun(scope="fragment")

                c_del1, c_del2 = st.columns((3.8, 1.2))
                opt_del = [f"{r['Tiker']} | {r['ISIN']} — {r['Instrument / Companie']}" for _, r in df_rec.iterrows()]
                sel_del = c_del1.selectbox("Selectează tiker de șters", opt_del, label_visibility="collapsed", key="sel_del_rec")
                if c_del2.button("🗑️ Șterge", use_container_width=True, key="btn_del_rec"):
                    t_del = sel_del.split(" | ")[0].strip()
                    df_rec_upd = df_rec[df_rec["Tiker"] != t_del].drop(columns=["Investit EUR (Real)", "Valoare EUR (Real)"], errors="ignore")
                    ok_gh, msg_gh = salveaza_csv_pe_github("recomandate.csv", df_rec_upd)
                    if ok_gh:
                        st.session_state["imp_status_rec"] = ("success", f"🗑️ Tikerul **{t_del}** a fost șters și salvat pe GitHub!")
                    else:
                        st.session_state["imp_status_rec"] = ("error", f"⚠️ Eroare salvare GitHub: {msg_gh}")
                    st.rerun(scope="fragment")

        if q_rec:
            q = q_rec.strip().lower()
            ext_unit = ext_unit[
                ext_unit["Tiker"].str.lower().str.contains(q, na=False)
                | ext_unit["Instrument / Companie"].str.lower().str.contains(q, na=False)
                | ext_unit["ISIN"].str.lower().str.contains(q, na=False)
            ]

        if ext_unit.empty:
            st.info("Nicio poziție nu îndeplinește criteriile selectate.")
        else:
            tiker_activ = afiseaza_tabel_interactiv(ext_unit[list(cols_std)], "tbl_rec_unit")

    else:
        df_planuri = ext[ext["Plan XTB / Categorie"].str.startswith("Plan ")].copy()
        df_planuri["Pondere %"] = [
            _calc_info_pondere(r["Tiker"], float(r["Valoare EUR (Real)"] or 0.0), val_t)[3]
            for _, r in df_planuri.iterrows()
        ]
        st.markdown(f"<h4 style='margin:0.4rem 0;'>📋 Plan XTB Investiții — {len(df_planuri)} Poziții</h4>", unsafe_allow_html=True)
        df_planuri = aplica_filtre_tehnice(df_planuri, "f_plan")

        c_search_p, c_back_p, _ = st.columns((1.15, 1.35, 2.5))
        with c_search_p:
            q_plan = st.text_input("Caută în planuri", placeholder="🔍 Caută tiker...", label_visibility="collapsed", key="q_plan")
        with c_back_p:
            if st.button("✅ Înapoi la Planuri Unite", key="btn_plan_close", use_container_width=True):
                st.session_state.mod_rec = "unit"
                st.rerun(scope="fragment")

        df_planuri = filtreaza_text(df_planuri, q_plan, "Instrument / Companie", "Plan XTB / Categorie")
        if df_planuri.empty:
            st.info("Nicio poziție din planuri nu îndeplinește criteriile selectate.")
        else:
            tiker_activ = afiseaza_tabel_interactiv(df_planuri[list(cols_std)], "tbl_rec_plan")

    if tiker_activ:
        st.divider()
        st.markdown(f"<h4 style='margin:0.2rem 0;'>🔍 Detalii pentru <span style='color:#facc15;'>{tiker_activ}</span></h4>", unsafe_allow_html=True)

        if tiker_activ == "PLAN 1":
            sub_sel = df_rec[df_rec["Plan XTB / Categorie"].str.startswith("Plan 1")]
        elif tiker_activ == "PLAN 2":
            sub_sel = df_rec[df_rec["Plan XTB / Categorie"].str.startswith("Plan 2")]
        else:
            sub_sel = df_rec[df_rec["Tiker"].astype(str).str.strip().str.upper() == tiker_activ.upper()]

        tikere_cautate = sub_sel["Tiker"].astype(str).str.strip().str.upper().tolist() or [tiker_activ.upper()]
        baze_cautate = set(t.partition(".")[0] for t in tikere_cautate)
        nume_cautate = [
            str(n).strip().lower()
            for n in sub_sel["Instrument / Companie"].dropna().tolist()
            if len(str(n).strip()) >= 4
        ]

        col_div_st, col_ach_dr = st.columns(2)

        with col_div_st:
            st.markdown(f"**💵 Dividende încasate (Net) — `{tiker_activ}`**")
            if os.path.exists("cash_operations.csv"):
                dfc = pd.read_csv("cash_operations.csv").fillna("")
                dfc["Suma"] = pd.to_numeric(dfc["Suma"], errors="coerce").fillna(0.0)
                sim_up = dfc["Simbol"].astype(str).str.strip().str.upper()
                sim_baza = sim_up.str.partition(".")[0]
                sim_low = dfc["Simbol"].astype(str).str.strip().str.lower()

                mask_t = sim_up.isin(tikere_cautate) | sim_baza.isin(baze_cautate)
                for nm in nume_cautate:
                    cuvant_cheie = nm.split()[0]
                    if len(cuvant_cheie) >= 4:
                        mask_t = mask_t | sim_low.str.contains(cuvant_cheie, regex=False, na=False)

                tip_up = dfc["Tip"].astype(str).str.upper()
                df_d_tot = dfc[mask_t & tip_up.str.contains("DIVID|WITHHOLDING", na=False)].copy()
                if not df_d_tot.empty:
                    brut_val = float(df_d_tot[df_d_tot["Suma"] > 0]["Suma"].sum())
                    taxa_val = float(df_d_tot[df_d_tot["Suma"] < 0]["Suma"].sum())
                    net_val = brut_val + taxa_val

                    df_d_tot["Zi"] = df_d_tot["Data"].astype(str).str[:10]
                    df_net_zi = (
                        df_d_tot.groupby(["Zi", "Simbol"], as_index=False)["Suma"]
                        .sum()
                        .rename(columns={"Zi": "Data", "Suma": "Sumă Netă (€)"})
                        .sort_values("Data", ascending=False)
                    )
                    df_net_zi = df_net_zi[df_net_zi["Sumă Netă (€)"] != 0]

                    st.caption(f"Brut: **{brut_val:+.2f} €** | Taxă: **{taxa_val:+.2f} €** | **Total Net Încasat: {net_val:+.2f} €**")
                    afiseaza_tabel_secundar(df_net_zi, {"Sumă Netă (€)": "{:+.2f} €"})
                else:
                    st.info(f"Nu există dividende înregistrate în cash_operations.csv pentru {tiker_activ}.")
            else:
                st.info("Fișierul cash_operations.csv nu este disponibil.")

        with col_ach_dr:
            st.markdown(f"**🛒 Istoric achiziții — `{tiker_activ}`**")
            if os.path.exists("tranzactii_xtb.csv"):
                dftr = pd.read_csv("tranzactii_xtb.csv")
                tr_up = dftr["Tiker"].astype(str).str.strip().str.upper()
                tr_baza = tr_up.str.partition(".")[0]
                mask_tr = tr_up.isin(tikere_cautate) | tr_baza.isin(baze_cautate)
                df_tr_t = dftr[mask_tr].copy()
                if not df_tr_t.empty:
                    df_tr_afis = df_tr_t[["Data", "Tiker", "Cantitate", "Pret_Orig", "Moneda", "Pret_EUR", "Total_EUR"]].rename(
                        columns={
                            "Cantitate": "Acțiuni deținute",
                            "Pret_Orig": "Preț Orig.",
                            "Moneda": "Mon.",
                            "Pret_EUR": "Preț EUR",
                            "Total_EUR": "Total EUR"
                        }
                    )
                    tot_inv_tr = df_tr_afis["Total EUR"].sum()
                    st.caption(f"Total investit în aceste tranșe: **{tot_inv_tr:.2f} €**")
                    afiseaza_tabel_secundar(df_tr_afis, {
                        "Preț Orig.": "{:.2f}",
                        "Preț EUR": "{:.2f} €",
                        "Total EUR": "{:.2f} €"
                    })
                else:
                    st.info(f"Nu s-au găsit achiziții pentru {tiker_activ}.")
            else:
                st.info("Fișierul tranzactii_xtb.csv nu este disponibil.")

panou_recomandat()

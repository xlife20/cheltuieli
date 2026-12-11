from datetime import date
import time
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from extras import (
    filtreaza_text,
    incarca_date_portofoliu,
    preia_cotatii_live,
    preia_fundamentale_si_tehnice,
    salveaza_csv_pe_github,
    _cauta_sugestii_yf,
    _rezolva_isin_sau_tiker,
)

def afiseaza_tabel_model2(df, fmt):
    out = df.copy()
    col_color = {"Profit / Pierdere", "vs Preț Mediu %", "vs SMA 200 %"}
    for c in out.columns:
        if c == "Pondere %":
            out[c] = out[c].apply(
                lambda v: "<span class='num'>—</span>"
                if (pd.isna(v) or not isinstance(v, (int, float)))
                else f"<div style='display:flex;align-items:center;justify-content:flex-end;gap:6px;'>"
                     f"<div style='width:48px;height:6px;background:#262b34;border-radius:3px;overflow:hidden;'>"
                     f"<div style='width:{min(100, v*4):.0f}%;height:100%;background:#3b82f6;'></div></div>"
                     f"<span class='num'>{v:.1f}%</span></div>"
            )
        elif c == "Țintă (-3%)":
            out[c] = out[c].apply(
                lambda v: "<span class='num'>—</span>"
                if (pd.isna(v) or not isinstance(v, (int, float)))
                else f"<span class='num' style='color:#facc15;font-weight:700;'>{v:.2f}</span>"
            )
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

    nav1, nav2, _ = st.columns((1.3, 1.3, 2.4))
    nav1.page_link("extras.py", label="📁 Înapoi la Portofoliu Complet")
    nav2.page_link("pages/2_Bolsa_Dashboard.py", label="📊 Deschide Bolsa Dashboard")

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
        "Preț curent", "vs Preț Mediu %", "Țintă (-3%)", "Mod Execuție"
    )
    fmt_std = {
        "Acțiuni deținute": "{:.4f}",
        "Investit EUR (Real)": "{:.2f} €", "Valoare EUR (Real)": "{:.2f} €",
        "Profit / Pierdere": "{:+.2f}", "RSI (14)": "{:.1f}",
        "vs SMA 200 %": "{:+.2f}%", "Preț mediu": "{:.2f}",
        "Preț curent": "{:.2f}", "vs Preț Mediu %": "{:+.2f}%"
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

    ext["Pondere %"] = (ext["Valoare EUR (Real)"] / val_t * 100.0).round(2) if val_t > 0 else 0.0
    ext["Țintă (-3%)"] = (ext["Preț curent"] * 0.97).round(2)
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
                    "Acțiuni deținute": round(sub_p["Acțiuni deținute"].fillna(0).sum(), 4),
                    "Mon.": "EUR",
                    "Investit EUR (Real)": round(sub_p["Investit EUR (Real)"].sum(), 2),
                    "Valoare EUR (Real)": val_plan,
                    "Pondere %": round((val_plan / val_t * 100.0), 2) if val_t > 0 else 0.0,
                    "Profit / Pierdere": round(sub_p["Profit / Pierdere"].sum(), 2),
                    "RSI (14)": round(sub_p["RSI (14)"].mean(), 1) if sub_p["RSI (14)"].notna().any() else None,
                    "vs SMA 200 %": round(sub_p["vs SMA 200 %"].mean(), 2) if sub_p["vs SMA 200 %"].notna().any() else None,
                    "Preț mediu": None,
                    "Preț curent": None,
                    "vs Preț Mediu %": None,
                    "Țintă (-3%)": None,
                    "Mod Execuție": sub_p["Mod Execuție"].iloc[0]
                })
        ext_unit = pd.concat([pd.DataFrame(randuri_unite), ext[~(mask_p1 | mask_p2)]], ignore_index=True)

        st.markdown(f"<h4 style='margin:0.4rem 0;'>⭐ Portofoliu Recomandat — {len(ext_unit)} Poziții (Model Analitic)</h4>", unsafe_allow_html=True)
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
            afiseaza_tabel_model2(ext_unit[list(cols_std)], fmt_std)

    else:
        df_planuri = ext[ext["Plan XTB / Categorie"].str.startswith("Plan ")].copy()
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
            afiseaza_tabel_model2(df_planuri[list(cols_std)], fmt_std)

panou_recomandat()

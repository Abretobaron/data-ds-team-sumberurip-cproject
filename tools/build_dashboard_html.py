# -*- coding: utf-8 -*-
"""Menghasilkan assets/dashboard_sumber_urip.html secara dinamis dari tabel data/analysis/*.csv.
Dijalankan otomatis oleh notebook 05 atau langsung: python tools/build_dashboard_html.py"""
import json
import math
import os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANALYSIS = os.path.join(ROOT, "data", "analysis")
CLEAN = os.path.join(ROOT, "data", "clean")
OUT_HTML = os.path.join(ROOT, "assets", "dashboard_sumber_urip.html")

BL = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
BL_FULL = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]

def fmt_id(n, dec=0):
    s = f"{n:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")

def fmt_tgl(d_str):
    d = pd.Timestamp(d_str)
    return f"{d.day} {BL[d.month - 1]}"

def fmt_rp_singkat(v):
    if v >= 1e9:
        return f"Rp {fmt_id(v / 1e9, 2)} M"
    if v >= 1e6:
        return f"Rp {fmt_id(v / 1e6, 1)} jt"
    return f"Rp {fmt_id(v, 0)}"

def fmt_num_singkat(v):
    if v >= 1e9:
        return f"{fmt_id(v / 1e9, 2)} M"
    if v >= 1e6:
        return f"{fmt_id(v / 1e6, 1)} Jt"
    return fmt_id(v, 0)

def main():
    kpi_df = pd.read_csv(os.path.join(ANALYSIS, "kpi_summary.csv"))
    kpi = dict(zip(kpi_df.metrik, kpi_df.nilai))

    p0 = pd.Timestamp(kpi["periode_awal"])
    p1 = pd.Timestamp(kpi["periode_akhir"])
    per_short = f"{p0.day} {BL[p0.month - 1]} – {p1.day} {BL[p1.month - 1]} {p1.year}"
    per_mon = f"{BL[p0.month - 1]}–{BL[p1.month - 1]} {p1.year}"

    n_tx = int(kpi["jumlah_transaksi"])
    n_units = int(kpi["unit_terjual"])
    omzet_kotor = float(kpi["omzet_kotor"])
    total_diskon = float(kpi["total_diskon"])
    omzet_bersih = float(kpi["omzet_bersih"])
    margin_pct = float(kpi["margin_laba_kotor_pct"])
    disc_eff_pct = float(kpi["diskon_efektif_pct"])
    total_fee = float(kpi["total_fee_rekanan"])
    bersih_pct = round(omzet_bersih / omzet_kotor * 100, 1) if omzet_kotor else 0.0

    # Stok & restock
    ss_df = pd.read_csv(os.path.join(ANALYSIS, "stock_status.csv"))
    n_habis_ss = int((ss_df.status_stok == "habis").sum())
    n_menipis_ss = int((ss_df.status_stok != "aman").sum() - n_habis_ss)
    n_crit_ss = int((ss_df.status_stok != "aman").sum())
    n_total_inv = len(ss_df)
    n_aman_ss = n_total_inv - n_crit_ss
    crit_bar_pct = max(1, round(n_crit_ss / max(n_total_inv, 1) * 100))
    avg_tx_val = float(kpi.get("rata2_nilai_transaksi", omzet_bersih / max(n_tx, 1)))

    rec = pd.read_csv(os.path.join(ANALYSIS, "restock_recommendation.csv"))
    cnt_rec = rec.status_restock.value_counts().to_dict()
    r_habis = int(cnt_rec.get("Habis", 0))
    r_segera = int(cnt_rec.get("Restock segera", 0))
    r_waspada = int(cnt_rec.get("Waspada", 0))
    r_aman = int(cnt_rec.get("Aman", 0))
    urgent = rec[rec.status_restock.isin(["Habis", "Restock segera"])].head(6)
    rs_rows = []
    for r in urgent.itertuples():
        cov = "0" if pd.isna(r.hari_cakupan_stok) or r.stok_sekarang <= 0 else fmt_id(float(r.hari_cakupan_stok), 1)
        code = "H" if r.status_restock == "Habis" else "S"
        next_risk = getattr(r, "prediksi_risiko_periode_depan", "-")
        rs_rows.append([r.product_name, f"{r.category}, {r.branch_name}", int(r.stok_sekarang), cov, int(r.saran_jumlah_pesan), code, str(next_risk)])

    # Weekly demand & forecast
    hist = pd.read_csv(os.path.join(ANALYSIS, "weekly_demand_history.csv"))
    fc = pd.read_csv(os.path.join(ANALYSIS, "demand_forecast.csv"))
    hist_w = hist.groupby("week_start").units.sum().sort_index()
    fc_w = fc.groupby("week_start").forecast_units.sum().sort_index()
    A_vals = [int(round(v)) for v in hist_w.values]
    F_vals = [int(round(v)) for v in fc_w.values]
    w_start0 = pd.Timestamp(hist_w.index[0])
    w_act_end = pd.Timestamp(hist_w.index[-1]) + pd.Timedelta(days=6)
    w_fc_start = pd.Timestamp(fc_w.index[0])
    w_fc_end = pd.Timestamp(fc_w.index[-1]) + pd.Timedelta(days=6)
    all_u = A_vals + F_vals
    mn_u = max(0, int(math.floor((min(all_u) - 100) / 100.0) * 100))
    mx_u = int(math.ceil((max(all_u) + 100) / 100.0) * 100)
    step_u = 100 if (mx_u - mn_u) <= 800 else 200
    fc_by_branch = fc.groupby("branch_name").forecast_units.sum().round(0).astype(int).to_dict()
    fc_tot = int(sum(F_vals))
    fc_note = (
        f"Prediksi 4 minggu ke depan: sekitar {fmt_id(min(F_vals))}–{fmt_id(max(F_vals))} unit/minggu "
        f"(total {fmt_id(fc_tot)} unit: " + ", ".join(f"{k} {fmt_id(v)}" for k, v in sorted(fc_by_branch.items(), key=lambda x: -x[1])) + ")."
    )

    # Model comparison (regresi + klasifikasi risiko stok)
    mcmp = pd.read_csv(os.path.join(ANALYSIS, "model_comparison.csv"))
    reg_models = [[str(r.model), round(float(r.WAPE_pct), 2)] for r in mcmp.itertuples()]
    reg_step = 20
    reg_max = int(math.ceil(max(m[1] for m in reg_models) / float(reg_step)) * reg_step)
    best_reg_model = str(mcmp.iloc[0]["model"])

    ccmp = pd.read_csv(os.path.join(ANALYSIS, "stock_risk_classification_comparison.csv"))
    best_clf = ccmp.iloc[0]
    base_clf_df = ccmp[ccmp.feature_set.str.contains("Base", na=False)]
    base_best_f1 = float(base_clf_df.macro_f1.max()) * 100 if len(base_clf_df) else 0.0
    clf_models = [
        [f"{r.model} ({'FE' if 'Engineering' in str(r.feature_set) else 'Base'})", round(float(r.macro_f1) * 100, 1), round(float(r.accuracy) * 100, 1)]
        for r in ccmp.itertuples()
    ]
    risk_cnt = rec["risiko_stok"].value_counts().to_dict() if "risiko_stok" in rec.columns else {"Kritis": r_habis + r_segera, "Waspada": r_waspada, "Aman": r_aman}

    # Kategori & margin
    sbc = pd.read_csv(os.path.join(ANALYSIS, "sales_by_category.csv"))
    mbc = pd.read_csv(os.path.join(ANALYSIS, "margin_by_category.csv"))
    cat_m = sbc.merge(mbc[["category", "margin_pct"]], on="category")
    CAT = [
        [str(r.category), round(float(r.omzet_bersih) / 1e6, 1), round(float(r.share_omzet_pct), 1), round(float(r.margin_pct), 2)]
        for r in cat_m.itertuples()
    ]
    cat_max_jt = int(math.ceil(max(c[1] for c in CAT) / 200.0) * 200)
    cat_step_jt = max(100, cat_max_jt // 4)
    mar_step = 25 if max(c[3] for c in CAT) > 60 else (20 if max(c[3] for c in CAT) > 40 else 10)
    mar_max = int(math.ceil(max(c[3] for c in CAT) / float(mar_step)) * mar_step)
    top_cat = cat_m.iloc[0]
    sec_cat = cat_m.iloc[1]
    thd_cat = cat_m.iloc[2]
    top3_share = round(float(top_cat.share_omzet_pct) + float(sec_cat.share_omzet_pct) + float(thd_cat.share_omzet_pct), 1)
    best_mar = mbc.iloc[0]
    worst_mar = mbc.iloc[-1]
    worst_share = float(cat_m[cat_m.category == best_mar.category].share_omzet_pct.iloc[0])

    # Margin by customer type
    mbt = pd.read_csv(os.path.join(ANALYSIS, "margin_by_customer_type.csv")).sort_values("margin_pct", ascending=False)
    cust_rows = [[str(r.customer_type).capitalize(), round(float(r.margin_pct), 2)] for r in mbt.itertuples()]
    rek_row = mbt[mbt.customer_type == "rekanan"].iloc[0]
    rek_share = round(float(rek_row.omzet_bersih) / max(omzet_bersih, 1) * 100, 1)

    # Branch x month
    sbm = pd.read_csv(os.path.join(ANALYSIS, "sales_by_branch_month.csv"))
    months_sorted = sorted(sbm.month.unique())
    mon_labels = [BL_FULL[int(m.split("-")[1]) - 1] for m in months_sorted]
    br_names_order = ["Padang Kerta", "Jalan Nenas", "Paye"]
    br_data = []
    max_br_jt = 0
    for bn in br_names_order:
        vals = []
        for ym in months_sorted:
            sub = sbm[(sbm.branch_name == bn) & (sbm.month == ym)]
            v = int(round(float(sub.omzet_bersih.iloc[0]) / 1e6)) if len(sub) else 0
            vals.append(v)
            max_br_jt = max(max_br_jt, v)
        br_data.append([bn, vals])
    br_max = int(math.ceil(max(max_br_jt, 100) / 100.0) * 100)

    # Weekday heatmap
    wk = pd.read_csv(os.path.join(ANALYSIS, "weekday_pattern.csv"))
    hari_ord = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
    hr_rows = []
    for bn in br_names_order:
        sub = wk[wk.branch_name == bn].set_index("hari")
        hr_rows.append([bn, [round(float(sub.loc[h, "rata2_transaksi"]), 1) if h in sub.index else 0.0 for h in hari_ord]])
    wk_tot = wk.groupby("hari").rata2_transaksi.sum()
    peak_day = str(wk_tot.idxmax())
    peak_val = float(wk_tot.max())
    low_day = str(wk_tot.idxmin())
    low_val = float(wk_tot.min())

    # Top products & movement
    pm = pd.read_csv(os.path.join(ANALYSIS, "product_movement.csv"))
    top5 = pm.head(5)
    top5_rows = [
        [str(r.product_name), str(r.category), int(r.unit_terjual), round(float(r.omzet_bersih) / 1e6, 1), str(r.kelas_abc)]
        for r in top5.itertuples()
    ]
    abc_stats = {}
    tot_p_omzet = pm.omzet_bersih.sum()
    for cls in ("A", "B", "C"):
        sub = pm[pm.kelas_abc == cls]
        abc_stats[cls] = (len(sub), round(float(sub.omzet_bersih.sum()) / max(tot_p_omzet, 1) * 100, 1))
    mv_cnt = pm.pergerakan.value_counts().to_dict()
    mv_rows = [
        ["Fast-moving", int(mv_cnt.get("fast-moving", 0))],
        ["Medium", int(mv_cnt.get("medium", 0))],
        ["Slow-moving", int(mv_cnt.get("slow-moving", 0))],
    ]
    mv_max = int(math.ceil(max(x[1] for x in mv_rows) / 50.0) * 50)

    # Assessing & cleaning counts
    n_assess = len(pd.read_csv(os.path.join(ANALYSIS, "assessing_report.csv")))
    n_clean = len(pd.read_csv(os.path.join(ANALYSIS, "cleaning_log.csv")))
    n_prods = len(pd.read_csv(os.path.join(CLEAN, "products.csv")))

    html = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Analitik Penjualan Suku Cadang &amp; Jasa Sumber Urip</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;500;600;700&family=Mulish:wght@600;700;800&family=Spline+Sans+Mono:wght@500&display=swap">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,0,0">
<style>
:root{{--shell:#0F172A;--shell2:#1E293B;--on-shell:#F8FAFC;--on-shell2:#E2E8F0;--shell-mut:#94A3B8;--acc:#3B82F6;--acc-soft:#60A5FA;--on-acc:#FFFFFF;--pri:#004AC6;--pri2:#2563EB;--sec-bg:#DBEAFE;--sec-tx:#1E3A8A;--bg:#F8FAFC;--surf:#FFFFFF;--surf2:#F1F5F9;--tx:#0F172A;--mut:#475569;--line:#E2E8F0;--good:#047857;--good-bg:#ECFDF5;--warn:#B45309;--warn-bg:#FFFBEB;--bad:#BA1A1A;--bad-bg:#FEF2F2;color-scheme:light}}
*{{box-sizing:border-box}}html{{scroll-behavior:smooth}}
body{{margin:0;font-family:"Instrument Sans","Segoe UI",system-ui,sans-serif;color:var(--tx);font-size:14px;line-height:1.5;background:var(--bg);overflow-x:hidden}}
h1,h2,.hero h2{{font-family:"Mulish","Instrument Sans",sans-serif}}
.ms{{font-family:"Material Symbols Rounded";font-weight:400;font-style:normal;line-height:1;display:inline-block;font-feature-settings:"liga";-webkit-font-feature-settings:"liga";vertical-align:middle;font-size:22px}}
.app{{display:grid;grid-template-columns:76px 1fr;gap:20px;max-width:1300px;margin:0 auto;padding:16px 20px}}
.g{{display:grid;grid-template-columns:repeat(12,1fr);gap:16px;margin-bottom:16px}}
nav{{position:sticky;top:20px;z-index:50;align-self:start;height:calc(100vh - 40px);border-radius:22px;display:flex;flex-direction:column;align-items:center;gap:8px;padding:18px 0;background:var(--shell);border:1px solid var(--shell2);box-shadow:0 12px 30px rgba(15,23,42,.18)}}
main{{position:relative;z-index:1;min-width:0}}
nav .lg{{width:42px;height:42px;border-radius:12px;background:linear-gradient(135deg,var(--pri),var(--pri2));display:grid;place-items:center;color:var(--on-acc);margin-bottom:14px;box-shadow:0 6px 16px rgba(37,99,235,.35)}}
nav a{{position:relative;width:44px;height:44px;border-radius:13px;display:grid;place-items:center;color:var(--shell-mut);text-decoration:none;transition:.18s;cursor:pointer}}
nav a:hover,nav a.on{{background:var(--shell2);color:var(--acc-soft);box-shadow:inset 0 0 0 1px rgba(96,165,250,.38)}}
nav a[data-label]::after{{content:attr(data-label);position:absolute;left:56px;top:50%;transform:translateY(-50%) translateX(-4px);background:var(--shell);color:var(--on-shell);border:1px solid #334155;border-radius:10px;padding:5px 11px;font-size:11.5px;font-weight:500;white-space:nowrap;opacity:0;pointer-events:none;transition:.15s;z-index:100;box-shadow:0 10px 24px rgba(15,23,42,.28)}}
nav a[data-label]:hover::after{{opacity:1;transform:translateY(-50%) translateX(0)}}
nav a:focus-visible,.btn:focus-visible{{outline:2px solid var(--pri2);outline-offset:2px}}
section[id]{{scroll-margin-top:16px}}
header{{display:flex;justify-content:space-between;align-items:center;gap:14px;margin:2px 2px 18px}}
h1{{font-size:clamp(22px,3vw,28px);font-weight:800;margin:0;letter-spacing:-.02em;line-height:1.18;color:var(--tx)}}
header p{{margin:4px 0 0;color:var(--mut);font-size:13px}}
.pill{{border:1px solid var(--line);background:var(--surf);border-radius:99px;padding:7px 14px;font-size:12px;font-weight:600;color:var(--tx);white-space:nowrap;display:flex;gap:6px;align-items:center;box-shadow:0 1px 2px rgba(15,23,42,.05)}}
.pill .ms{{font-size:16px;color:var(--pri)}}
.c{{background:var(--surf);border:1px solid var(--line);border-radius:20px;padding:22px;min-width:0;display:flex;flex-direction:column;box-shadow:0 1px 3px rgba(15,23,42,.05),0 6px 20px rgba(15,23,42,.03)}}
.c4{{grid-column:span 4}}.c5{{grid-column:span 5}}.c6{{grid-column:span 6}}.c7{{grid-column:span 7}}.c8{{grid-column:span 8}}.c12{{grid-column:span 12}}
.stack{{grid-column:span 4;display:grid;grid-template-rows:1fr 1fr;gap:16px}}
h2{{font-size:15px;font-weight:700;margin:0 0 3px;line-height:1.35;color:var(--tx)}}
.sub{{color:var(--mut);font-size:12px;margin:0 0 12px}}
.src{{color:var(--mut);font-size:10.5px;margin:auto 0 0;padding-top:10px;opacity:.9}}
.note{{margin:10px 0 0;border-top:1px solid var(--line);padding-top:10px;color:var(--mut);font-size:12px}}.note b{{color:var(--tx);font-weight:600}}
.c>.note:last-child{{margin-top:auto}}
.mini{{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:auto;padding-top:12px}}.mini div{{background:var(--surf2);border:1px solid var(--line);border-radius:10px;padding:8px 10px}}.mini span{{display:block;font-size:10.5px;color:var(--mut)}}.mini b{{font-family:"Spline Sans Mono",monospace;font-size:12.5px;font-weight:500;color:var(--tx)}}
.hero{{display:grid;grid-template-columns:1.05fr 1.05fr;gap:12px;align-items:center;position:relative;overflow:hidden;padding:28px 26px 110px;min-height:430px;background:linear-gradient(135deg,#0F172A 0%,#1E293B 100%);border:1px solid #334155;color:var(--on-shell);box-shadow:0 16px 36px rgba(15,23,42,.18)}}
.hero h2{{font-size:clamp(26px,3.2vw,37px);font-weight:800;line-height:1.12;margin:0 0 12px;letter-spacing:-.02em;color:var(--on-shell)}}
.hero h2 b{{font-weight:800;color:var(--acc-soft)}}
.hero p{{color:var(--shell-mut);max-width:36ch;margin:0 0 22px;font-size:13.5px}}
.btn{{display:inline-flex;align-items:center;gap:8px;background:linear-gradient(135deg,var(--pri),var(--pri2));color:#FFFFFF;border-radius:11px;padding:10px 18px;font-weight:600;font-size:13px;text-decoration:none;box-shadow:0 6px 18px rgba(0,74,198,.32)}}
.btn:hover{{filter:brightness(1.08)}}
.stage{{position:relative;display:grid;place-items:center;min-height:230px;z-index:1}}
.stage .glow{{position:absolute;width:72%;aspect-ratio:1;border-radius:50%;background:radial-gradient(circle,rgba(37,99,235,.22),transparent 70%);filter:blur(16px)}}
.stage svg{{width:100%;max-width:420px;filter:drop-shadow(0 12px 18px rgba(0,0,0,.35))}}
.floor{{position:absolute;bottom:14px;width:66%;height:14px;border-radius:50%;background:radial-gradient(ellipse,rgba(0,0,0,.45),transparent 70%)}}
.kpis{{position:absolute;left:16px;right:16px;bottom:16px;display:grid;grid-template-columns:.9fr .95fr 1.25fr .95fr;gap:10px;border-radius:16px;padding:13px 16px;background:rgba(30,41,59,.94);border:1px solid rgba(255,255,255,.1)}}
.kpis div{{display:flex;gap:10px;align-items:center;min-width:0}}
.kpis .ms{{width:36px;height:36px;border-radius:10px;display:grid;place-items:center;background:rgba(59,130,246,.18);color:var(--acc-soft);font-size:20px;flex:none}}
.kpis b{{display:block;font-family:"Spline Sans Mono",monospace;font-size:clamp(14px,1.55vw,19px);font-weight:500;line-height:1.15;color:var(--on-shell);white-space:nowrap}}.kpis span.l{{font-size:10.5px;color:var(--shell-mut);display:block;white-space:nowrap}}
.big{{font-family:"Spline Sans Mono",monospace;font-size:34px;font-weight:500;line-height:1.1}}
.bar{{height:8px;border-radius:9px;background:var(--surf2);overflow:hidden}}.bar i{{display:block;height:100%;border-radius:9px;background:linear-gradient(90deg,var(--pri),var(--pri2))}}
.hb{{display:grid;grid-template-columns:156px 1fr 74px;gap:10px;align-items:center;font-size:12px;padding:4px 0}}
.hb .t{{position:relative;height:18px;background:repeating-linear-gradient(90deg,var(--line) 0 1px,transparent 1px calc(100% / var(--n))),var(--surf2);border-radius:4px}}
.hb .t i{{position:absolute;left:0;top:3px;height:12px;border-radius:0 7px 7px 0;background:linear-gradient(90deg,var(--pri),var(--pri2))}}
.hb .v{{text-align:right;font-family:"Spline Sans Mono",monospace;font-size:11.5px;font-variant-numeric:tabular-nums;color:var(--tx)}}
.ax{{display:grid;grid-template-columns:156px 1fr 74px;gap:10px;font-size:10.5px;color:var(--mut)}}
.ax>div{{position:relative;height:16px}}.ax>div span{{position:absolute;transform:translateX(-50%);top:2px;white-space:nowrap}}.ax>div span:first-child{{transform:none}}
svg text{{fill:var(--mut);font-size:10px;font-family:inherit}}
.lgd{{display:flex;gap:12px;font-size:11.5px;color:var(--mut);margin-bottom:6px;flex-wrap:wrap}}.lgd i{{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px}}
.dn{{display:grid;grid-template-columns:198px 1fr;gap:16px;align-items:center;margin:auto 0}}
.dn svg{{width:100%;transform:rotate(-90deg)}}.dn circle{{fill:none;stroke-width:24;transition:stroke-dasharray 1.1s cubic-bezier(.2,.7,.2,1)}}
.dl{{display:grid;gap:6px;font-size:11.5px}}.dl div{{display:flex;justify-content:space-between;gap:8px;color:var(--mut)}}.dl i{{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:7px}}
.heat{{display:grid;grid-template-columns:96px repeat(7,1fr);gap:7px;font-size:11px;color:var(--mut);align-items:center;margin:auto 0}}
.heat u{{text-decoration:none;border-radius:9px;height:42px;display:grid;place-items:center;font-family:"Spline Sans Mono",monospace;font-size:11px;font-weight:500}}
.sts{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:14px}}
.sts div{{border:1px solid var(--line);border-radius:14px;padding:12px 14px;background:var(--surf2)}}.sts b{{font-family:"Spline Sans Mono",monospace;font-size:24px;font-weight:500;display:block;line-height:1.1}}.sts span{{font-size:11.5px;color:var(--mut)}}
.tw{{overflow-x:auto}}table{{width:100%;border-collapse:collapse;font-size:12.5px;min-width:560px}}
th{{font-weight:600;color:var(--mut);text-align:left;font-size:11.5px;padding:9px 10px;background:var(--surf2);border-bottom:1px solid var(--line)}}td{{padding:10px;border-bottom:1px solid var(--line)}}td small{{display:block;color:var(--mut);font-size:11px}}
.chip{{border-radius:99px;padding:3px 10px;font-size:11px;font-weight:600;background:var(--surf2);white-space:nowrap;display:inline-block}}
.chip.good{{color:var(--good);background:var(--good-bg);border:1px solid #A7F3D0}}
.chip.warn{{color:var(--warn);background:var(--warn-bg);border:1px solid #FDE68A}}
.chip.bad{{color:var(--bad);background:var(--bad-bg);border:1px solid #FECACA}}
.good{{color:var(--good)}}.warn{{color:var(--warn)}}.bad{{color:var(--bad)}}.pri{{color:var(--pri)}}
.item{{display:grid;grid-template-columns:40px 1fr auto;gap:12px;align-items:center;padding:10px 12px;border-radius:14px;background:var(--surf2);border:1px solid var(--line);margin-bottom:8px}}
.item .ms{{width:40px;height:40px;border-radius:11px;display:grid;place-items:center;background:var(--sec-bg);color:var(--pri);}}.item small{{display:block;color:var(--mut);font-size:11px}}
.abc{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:12px}}.abc div{{border:1px solid var(--line);border-radius:14px;padding:12px;background:var(--surf2)}}.abc b{{font-family:"Spline Sans Mono",monospace;font-size:22px;font-weight:500;display:block;color:var(--tx)}}.abc span{{font-size:11px;color:var(--mut)}}
.flow{{display:grid;grid-template-columns:repeat(5,1fr);gap:12px}}.flow div{{border:1px solid var(--line);border-radius:16px;padding:14px;font-size:12px;color:var(--mut);background:var(--surf2)}}.flow .ms{{color:var(--pri);margin-bottom:6px;display:block}}.flow b{{display:block;color:var(--tx);font-weight:700;font-size:13px;margin-bottom:2px}}
.tip{{position:fixed;pointer-events:none;background:var(--shell);color:var(--on-shell);border:1px solid #334155;border-radius:10px;padding:6px 10px;font-size:12px;opacity:0;transition:opacity .12s;z-index:120;max-width:250px;box-shadow:0 8px 20px rgba(15,23,42,.25)}}
footer{{color:var(--mut);font-size:12px;padding:6px 6px 24px}}
@media(max-width:960px){{.app{{grid-template-columns:1fr;padding:14px 14px 92px}}nav{{position:fixed;top:auto;left:12px;right:12px;bottom:12px;height:auto;flex-direction:row;justify-content:space-around;padding:8px;z-index:50;border-radius:20px}}nav .lg,nav a[data-label]::after{{display:none}}
.c4,.c5,.c6,.c7,.c8,.stack{{grid-column:span 12}}.hero{{grid-template-columns:1fr;padding-bottom:20px}}.kpis{{position:static;grid-template-columns:repeat(2,1fr)}}.flow{{grid-template-columns:repeat(2,1fr)}}.sts{{grid-template-columns:repeat(2,1fr)}}header{{flex-direction:column;align-items:flex-start}}.hb,.ax{{grid-template-columns:104px 1fr 66px}}.dn{{grid-template-columns:1fr}}}}
@media(prefers-reduced-motion:reduce){{*.animation{{animation:none!important}}html{{scroll-behavior:auto}}}}
</style>
</head>
<body>
<div class="app">
<nav aria-label="Navigasi bagian">
<span class="lg"><span class="ms">two_wheeler</span></span>
<a href="#ringkasan" data-target="ringkasan" data-label="Ringkasan" title="Ringkasan" class="on" aria-label="Ringkasan"><span class="ms">dashboard</span></a>
<a href="#prediksi" data-target="prediksi" data-label="Prediksi &amp; Risiko" title="Prediksi dan klasifikasi" aria-label="Prediksi dan klasifikasi"><span class="ms">show_chart</span></a>
<a href="#penjualan" data-target="penjualan" data-label="Penjualan &amp; Margin" title="Penjualan dan margin" aria-label="Penjualan"><span class="ms">bar_chart</span></a>
<a href="#stok" data-target="stok" data-label="Stok &amp; Restock" title="Stok dan restock" aria-label="Stok dan restock"><span class="ms">inventory_2</span></a>
<a href="#produk" data-target="produk" data-label="Produk &amp; ABC" title="Produk dan kelas ABC" aria-label="Produk"><span class="ms">tire_repair</span></a>
<a href="#alur" data-target="alur" data-label="Alur Modul" title="Alur modul analisis" aria-label="Alur modul"><span class="ms">account_tree</span></a>
</nav>
<main>
<header><div><h1>Analitik Penjualan Suku Cadang &amp; Jasa Servis</h1><p>Studi kasus Bengkel Sumber Urip, tiga cabang: Padang Kerta, Jalan Nenas, Paye</p></div>
<span class="pill"><span class="ms">calendar_month</span>{per_short} · Data simulasi</span></header>

<section class="g" id="ringkasan">
<div class="c c8 hero">
<div><h2>Dari nota bengkel ke <b>keputusan stok</b></h2>
<p>Membaca omzet, margin, jasa servis, dan risiko stok habis untuk menentukan barang yang harus dipesan lebih dulu.</p>
<a class="btn" href="#penjualan" data-target="penjualan">Lihat temuan<span class="ms" style="font-size:18px">arrow_forward</span></a></div>
<div class="stage"><span class="glow"></span>
<svg viewBox="0 0 320 190" role="img" aria-label="Ilustrasi sepeda motor">
<defs><linearGradient id="gm" x1="0" x2="1"><stop offset="0" stop-color="#3B82F6"/><stop offset="1" stop-color="#93C5FD"/></linearGradient></defs>
<g fill="none" stroke="url(#gm)" stroke-width="5" stroke-linecap="round" stroke-linejoin="round">
<g><circle cx="64" cy="132" r="36" stroke-width="9"/><circle cx="64" cy="132" r="22" stroke-width="2" stroke="#fff" opacity=".4"/><path d="M64 110v44M42 132h44M48 116l32 32M80 116l-32 32" stroke-width="1.6" stroke="#fff" opacity=".45"/><circle cx="64" cy="132" r="5" fill="#fff" stroke="none"/></g>
<g><circle cx="256" cy="132" r="36" stroke-width="9"/><circle cx="256" cy="132" r="22" stroke-width="2" stroke="#fff" opacity=".4"/><path d="M256 110v44M234 132h44M240 116l32 32M272 116l-32 32" stroke-width="1.6" stroke="#fff" opacity=".45"/><circle cx="256" cy="132" r="5" fill="#fff" stroke="none"/></g>
<path d="M64 132l56-22M120 110l44-6M164 104l92 28"/><path d="M104 92c10-10 34-12 52-2l6 10-12 6-44 2z" fill="rgba(255,255,255,.14)"/>
<path d="M150 84c8-24 44-30 68-8l6 14-70 10z" fill="rgba(59,130,246,.5)"/><path d="M86 92c8-6 22-8 34-4l10 6-6 6-40 2z" fill="rgba(147,197,253,.42)"/>
<path d="M120 108h46v26h-46z" fill="rgba(255,255,255,.2)" stroke="#fff" stroke-width="1.5" opacity=".75"/><path d="M128 114h30M128 122h30" stroke="#fff" stroke-width="1.5" opacity=".5"/>
<path d="M216 74l-6-18 24-4M232 76l26 56"/><path d="M224 60c8-4 18-2 24 6" stroke-width="3.5"/><path d="M118 140c-20 4-38 4-52 6l-12-6" stroke-width="5"/><path d="M20 126q6 6 12 2" stroke-width="3" opacity=".6"/></g>
<circle cx="228" cy="72" r="7.5" fill="#fff" opacity=".95"/></svg>
<span class="floor"></span></div>
<div class="kpis">
<div><span class="ms">receipt_long</span><p style="margin:0"><b>{fmt_id(n_tx)}</b><span class="l">Transaksi</span></p></div>
<div><span class="ms">inventory</span><p style="margin:0"><b>{fmt_id(n_units)}</b><span class="l">Unit &amp; layanan</span></p></div>
<div><span class="ms">payments</span><p style="margin:0"><b>{fmt_rp_singkat(omzet_bersih)}</b><span class="l">Omzet bersih</span></p></div>
<div><span class="ms">percent</span><p style="margin:0"><b>{fmt_id(margin_pct, 2)}%</b><span class="l">Margin laba kotor</span></p></div></div>
</div>
<div class="stack">
<div class="c"><h2>Diskon periode ini</h2><div class="big pri">{fmt_id(disc_eff_pct, 2)}%</div><p class="sub" style="margin:2px 0 12px">dari omzet kotor, total {fmt_rp_singkat(total_diskon)}</p>
<div class="hb" style="grid-template-columns:50px 1fr 62px"><span>Kotor</span><div class="bar"><i style="width:100%"></i></div><span class="v">{fmt_num_singkat(omzet_kotor)}</span></div>
<div class="hb" style="grid-template-columns:50px 1fr 62px"><span>Bersih</span><div class="bar"><i style="width:{bersih_pct}%"></i></div><span class="v">{fmt_num_singkat(omzet_bersih)}</span></div>
<div class="mini"><div><span>Rasio bersih</span><b>{fmt_id(bersih_pct, 1)}%</b></div><div><span>Rata-rata nota</span><b>Rp {fmt_id(avg_tx_val / 1000, 0)} rb</b></div></div></div>
<div class="c"><h2>Stok kritis</h2><div class="big bad">{fmt_id(n_crit_ss)}</div><p class="sub" style="margin:2px 0 10px">kombinasi cabang–produk ≤ stok minimum</p><div class="bar" style="display:flex"><i style="width:{crit_bar_pct}%;background:var(--bad)"></i><i style="width:{100 - crit_bar_pct}%;background:var(--good)"></i></div><p class="sub" style="margin:8px 0 0">{n_habis_ss} habis dan {n_menipis_ss} menipis, dari {fmt_id(n_total_inv)} baris cabang–produk</p>
<div class="mini"><div><span>Stok aman</span><b class="good">{fmt_id(n_aman_ss)} SKU</b></div><div><span>Perlu perhatian</span><b class="bad">{fmt_id(n_crit_ss)} SKU</b></div></div></div>
</div></section>

<section class="g" id="prediksi">
<div class="c c8"><h2>Permintaan Mingguan Seluruh Cabang: Aktual ({fmt_tgl(w_start0)}–{fmt_tgl(w_act_end)}) dan Prediksi ({fmt_tgl(w_fc_start)}–{fmt_tgl(w_fc_end)} {w_fc_end.year})</h2><p class="sub">Jumlah unit suku cadang &amp; jasa terjual per minggu</p>
<div class="lgd"><span><i style="background:#004AC6"></i>Aktual</span><span><i style="background:#0EA5E9"></i>Prediksi ({best_reg_model})</span></div>
<svg viewBox="0 0 600 270" id="line" style="width:100%;margin:auto 0"></svg>
<p class="note"><b>Prediksi:</b> {fc_note}</p></div>
<div class="c c4"><h2>Kesalahan Prediksi per Model Permintaan</h2><p class="sub">Metrik WAPE (%), makin kecil makin baik</p><div id="models"></div><p class="src" style="margin:6px 0 0;padding-top:0">Model terbaik: {best_reg_model}</p>
<p class="note"><b>Klasifikasi Risiko Stok (3 Kelas):</b> {best_clf["model"]} (Feature Engineering) mencapai <b>Macro-F1 {fmt_id(float(best_clf["macro_f1"]) * 100, 1)}%</b> &amp; <b>Akurasi {fmt_id(float(best_clf["accuracy"]) * 100, 1)}%</b> pada unseen test data.</p>
<p class="sub" style="margin:10px 0 4px">Perbandingan Macro-F1 (%) klasifikasi risiko stok (FE)</p>
<div id="clf_models"></div>
<p class="note"><b>Dampak FE:</b> +7 fitur rekayasa menaikkan Macro-F1 dari {fmt_id(base_best_f1, 1)}% (Base) menjadi {fmt_id(float(best_clf["macro_f1"]) * 100, 1)}%.</p></div>
</section>

<section class="g" id="penjualan">
<div class="c c7"><h2>Omzet Bersih per Kategori ({per_short})</h2><p class="sub">Dari tiga cabang (9 kategori termasuk Jasa servis)</p><div id="cat"></div>
<p class="note"><b>{top_cat.category}</b> menyumbang {fmt_id(float(top_cat.share_omzet_pct), 1)}% omzet bersih, disusul {sec_cat.category} {fmt_id(float(sec_cat.share_omzet_pct), 1)}%.</p></div>
<div class="c c5"><h2>Porsi Omzet Bersih per Kategori ({per_short})</h2><p class="sub">Persentase dari omzet bersih {fmt_rp_singkat(omzet_bersih)}</p><div class="dn"><svg viewBox="0 0 200 200" id="donut" role="img" aria-label="Porsi omzet per kategori"></svg><div class="dl" id="leg"></div></div>
<p class="note"><b>Konsentrasi Top 3:</b> {top_cat.category}, {sec_cat.category}, &amp; {thd_cat.category} menyumbang <b>{fmt_id(top3_share, 1)}%</b> omzet bersih.</p></div>
</section>

<section class="g">
<div class="c c7"><h2>Margin Laba Kotor per Kategori ({per_short})</h2><p class="sub">Laba kotor dibagi omzet bersih kategori</p><div id="mar"></div>
<p class="note"><b>{worst_mar.category}</b> bermargin terendah ({fmt_id(float(worst_mar.margin_pct), 2)}%). <b>{best_mar.category}</b> tertinggi ({fmt_id(float(best_mar.margin_pct), 2)}%), dengan porsi omzet {fmt_id(worst_share, 1)}%.</p></div>
<div class="c c5" id="pelanggan"><h2>Margin Laba Kotor per Jenis Pelanggan ({per_short})</h2><p class="sub">Setelah diskon dan fee rekanan</p><div id="cust" style="margin:auto 0"></div>
<p class="note"><b>Rekanan</b> menyumbang {fmt_id(rek_share, 1)}% omzet dengan margin {fmt_id(float(rek_row.margin_pct), 2)}% setelah fee {fmt_rp_singkat(total_fee)}.</p></div>
</section>

<section class="g">
<div class="c c6"><h2>Omzet Bersih Bulanan per Cabang ({per_mon})</h2><p class="sub">Per cabang dan bulan (juta Rupiah)</p><div class="lgd" id="br_lgd"></div><svg viewBox="0 0 580 250" id="br" style="width:100%;margin:auto 0"></svg></div>
<div class="c c6"><h2>Rata-rata Transaksi per Hari menurut Cabang ({per_short})</h2><p class="sub">Jumlah transaksi per hari, makin terang makin ramai</p><div class="heat" id="heat"></div>
<div class="mini"><div><span>Hari tersibuk</span><b>{peak_day} (~{fmt_id(peak_val, 0)} trx/hr)</b></div><div><span>Hari terlandai</span><b>{low_day} (~{fmt_id(low_val, 0)} trx/hr)</b></div></div>
<p class="note">Jumat dan Sabtu paling ramai di semua cabang, Minggu paling sepi. Jadwalkan restock sebelum Jumat.</p></div>
</section>

<section class="g" id="stok"><div class="c c12"><h2>Rekomendasi Restock &amp; Risiko Stok per Produk dan Cabang</h2><p class="sub">Titik pesan dihitung dari rata-rata permintaan 28 hari dan waktu tunggu pemasok 3 hari · Klasifikasi 3 kelas: Kritis ({int(risk_cnt.get("Kritis", 0))}), Waspada ({int(risk_cnt.get("Waspada", 0))}), Aman ({int(risk_cnt.get("Aman", 0))})</p>
<div class="sts"><div><b class="bad">{r_habis}</b><span>Habis</span></div><div><b class="warn">{r_segera}</b><span>Restock segera</span></div><div><b class="pri">{r_waspada}</b><span>Waspada</span></div><div><b class="good">{r_aman}</b><span>Aman</span></div></div>
<div class="tw"><table><thead><tr><th>Produk</th><th>Stok (unit)</th><th>Cakupan (hari)</th><th>Saran pesan (unit)</th><th>Status ROP</th><th>Prediksi Periode Depan</th></tr></thead><tbody id="rs"></tbody></table></div></div></section>

<section class="g" id="produk">
<div class="c c7"><h2>Lima Produk dengan Omzet Bersih Terbesar ({per_short})</h2><p class="sub">Dari {n_prods} produk &amp; jasa servis</p><div id="top" style="margin:auto 0"></div></div>
<div class="c c5"><h2>Kelas ABC dan Pergerakan Produk</h2><p class="sub">Berdasarkan kontribusi omzet bersih</p>
<div class="abc"><div><b>{abc_stats["A"][0]}</b><span>Kelas A, {fmt_id(abc_stats["A"][1], 1)}% omzet</span></div><div><b>{abc_stats["B"][0]}</b><span>Kelas B, {fmt_id(abc_stats["B"][1], 1)}%</span></div><div><b>{abc_stats["C"][0]}</b><span>Kelas C, {fmt_id(abc_stats["C"][1], 1)}%</span></div></div><div id="mv"></div>
<p class="note">Produk kelas A menghasilkan ~80% omzet, sehingga stoknya wajib dijaga paling ketat.</p></div>
</section>

<section class="g" id="alur"><div class="c c12"><h2>Alur Modul Analisis</h2><p class="sub">Lima notebook berurutan, hasilnya diserahkan ke tim lain</p>
<div class="flow"><div><span class="ms">cloud_download</span><b>Gathering dan assessing</b>6 tabel mentah, {n_assess} masalah data dicatat</div><div><span class="ms">cleaning_services</span><b>Cleaning</b>{n_clean} penanganan, lolos 27 pemeriksaan</div><div><span class="ms">query_stats</span><b>Analisis eksploratif</b>Omzet, margin, diskon, jasa servis, pola hari</div><div><span class="ms">trending_up</span><b>Prediksi &amp; Klasifikasi</b>4 model permintaan + 3 classifier risiko stok</div><div><span class="ms">handshake</span><b>Serah terima</b>Dataset untuk tim Full-Stack dan Gen AI</div></div></div></section>
<footer>Kios Sumber Urip · Analitik Penjualan Suku Cadang &amp; Jasa Servis Multi-Cabang.</footer>
</main></div>
<div class="tip" id="tip"></div>
<script>
(function(){{
var $=function(s){{return document.querySelector(s)}},N=function(n,d){{return n.toLocaleString("id-ID",{{maximumFractionDigits:d==null?0:d,minimumFractionDigits:d==null?0:d}})}};
var BL=["Jan","Feb","Mar","Apr","Mei","Jun","Jul","Agu","Sep","Okt","Nov","Des"];
function hbar(el,rows,max,step,tf,vf,w){{var n=max/step,h='<div style="--n:'+n+'">';rows.forEach(function(r){{h+='<div class="hb"'+(w?' style="grid-template-columns:'+w+'"':'')+'><span>'+r[0]+'</span><div class="t" data-t="'+r[0]+': '+vf(r[1])+'" style="--n:'+n+'"><i style="width:'+Math.min(100,r[1]/max*100)+'%"></i></div><span class="v">'+vf(r[1])+'</span></div>'}});
h+='<div class="ax"'+(w?' style="grid-template-columns:'+w+'"':'')+'><span></span><div>';for(var i=0;i<=n;i++)h+='<span style="left:'+i*step/max*100+'%">'+tf(i*step)+'</span>';h+='</div><span></span></div></div>';$(el).innerHTML=h}}
var jt=function(v){{return N(v,0)+" Jt"}},pc=function(v){{return N(v,0)+"%"}};
var CAT={json.dumps(CAT, ensure_ascii=False)};
hbar("#cat",CAT.map(function(c){{return[c[0],c[1]]}}),{cat_max_jt},{cat_step_jt},jt,function(v){{return N(v,1)+" Jt"}});
hbar("#mar",CAT.slice().sort(function(a,b){{return b[3]-a[3]}}).map(function(c){{return[c[0],c[3]]}}),{mar_max},{mar_step},pc,function(v){{return N(v,2)+"%"}});
hbar("#cust",{json.dumps(cust_rows, ensure_ascii=False)},30,10,pc,function(v){{return N(v,2)+"%"}},"88px 1fr 56px");
hbar("#models",{json.dumps(reg_models, ensure_ascii=False)},{reg_max},{reg_step},pc,function(v){{return N(v,2)+"%"}},"148px 1fr 54px");
hbar("#clf_models",{json.dumps(clf_models[:3], ensure_ascii=False)},100,50,pc,function(v){{return N(v,1)+"%"}},"148px 1fr 48px");
/* donut */
var COL=["#004AC6","#2563EB","#F59E0B","#047857","#0EA5E9","#B45309","#6366F1","#14B8A6","#64748B"],r=78,C=2*Math.PI*r,off=0,sg="",lg="";
CAT.forEach(function(c,i){{var l=C*c[2]/100;sg+='<circle cx="100" cy="100" r="'+r+'" stroke="'+COL[i%COL.length]+'" stroke-dasharray="0 '+C+'" stroke-dashoffset="'+(-off)+'" data-l="'+l+'" data-c="'+C+'" data-t="'+c[0]+': '+N(c[2],1)+'% dari omzet"></circle>';off+=l;lg+='<div><span><i style="background:'+COL[i%COL.length]+'"></i>'+c[0]+'</span><b style="color:var(--tx);font-weight:600">'+N(c[2],1)+'%</b></div>'}});
$("#donut").innerHTML=sg;$("#leg").innerHTML=lg;
requestAnimationFrame(function(){{requestAnimationFrame(function(){{document.querySelectorAll("#donut circle").forEach(function(e){{e.setAttribute("stroke-dasharray",Math.max(0,e.dataset.l-2)+" "+e.dataset.c)}})}})}});
/* garis */
var A={json.dumps(A_vals)},F={json.dumps(F_vals)},W=600,H=270,L=62,R=14,T=12,B=50,mn={mn_u},mx={mx_u},totN=A.length+F.length;
var X=function(i){{return L+i*(W-L-R)/Math.max(1,totN-1)}},Y=function(v){{return T+(mx-v)/Math.max(1,mx-mn)*(H-T-B)}};
function sm(p){{var s="M"+p[0][0]+","+p[0][1];for(var i=0;i<p.length-1;i++){{var a=p[i-1]||p[i],b=p[i],c=p[i+1],e=p[i+2]||c;s+="C"+(b[0]+(c[0]-a[0])/6)+","+(b[1]+(c[1]-a[1])/6)+" "+(c[0]-(e[0]-b[0])/6)+","+(c[1]-(e[1]-b[1])/6)+" "+c[0]+","+c[1]}}return s}}
var pa=A.map(function(v,i){{return[X(i),Y(v)]}}),pf=[pa[pa.length-1]].concat(F.map(function(v,i){{return[X(A.length+i),Y(v)]}})),g="";
for(var v=mn;v<=mx;v+={step_u})g+='<line x1="'+L+'" x2="'+(W-R)+'" y1="'+Y(v)+'" y2="'+Y(v)+'" stroke="#E2E8F0"/><text x="'+(L-7)+'" y="'+(Y(v)+3)+'" text-anchor="end">'+N(v)+'</text>';
g+='<path d="'+sm(pa)+'" fill="none" stroke="#004AC6" stroke-width="2.5"/><path d="'+sm(pf)+'" fill="none" stroke="#0EA5E9" stroke-width="2.5" stroke-dasharray="6 5"/>';
var D0=new Date({w_start0.year},{w_start0.month - 1},{w_start0.day}),stepTick=totN>32?4:(totN>18?2:1);
A.concat(F).forEach(function(v,i){{var d=new Date(D0.getTime()+i*6048e5),lb=d.getDate()+" "+BL[d.getMonth()],f=i>=A.length;g+='<circle cx="'+X(i)+'" cy="'+Y(v)+'" r="4" fill="'+(f?"#0EA5E9":"#004AC6")+'" stroke="#FFFFFF" stroke-width="1.8" data-t="Minggu '+lb+': '+N(v)+' unit'+(f?" (prediksi)":"")+'"/>';if(i%stepTick===0||i===totN-1)g+='<text x="'+X(i)+'" y="'+(H-B+16)+'" text-anchor="middle" style="font-size:8px">'+lb+'</text>'}});
g+='<text x="'+(L+(W-L-R)/2)+'" y="'+(H-6)+'" text-anchor="middle">Awal minggu (tanggal, {w_start0.year})</text><text transform="translate(12 '+(T+(H-T-B)/2)+') rotate(-90)" text-anchor="middle">Permintaan (unit per minggu)</text>';
$("#line").innerHTML=g;
/* kolom berkelompok per cabang dan bulan */
var MON={json.dumps(mon_labels)},BR={json.dumps(br_data)},bc=["#0F172A","#1E3A8A","#004AC6","#2563EB","#3B82F6","#0EA5E9","#047857","#D97706","#F59E0B","#BA1A1A"],bh="",bw=580,bH=250,bl=56,bt=10,bb=46,gh=bH-bt-bb,Yb=function(v){{return bt+({br_max}-v)/{br_max}*gh}};
$("#br_lgd").innerHTML=MON.map(function(m,i){{return'<span><i style="background:'+bc[i%bc.length]+'"></i>'+m+'</span>'}}).join("");
for(var t=0;t<={br_max};t+=100)bh+='<line x1="'+bl+'" x2="'+(bw-8)+'" y1="'+Yb(t)+'" y2="'+Yb(t)+'" stroke="#E2E8F0"/><text x="'+(bl-7)+'" y="'+(Yb(t)+3)+'" text-anchor="end">'+(t?t+" Jt":"0")+'</text>';
var gw=(bw-bl-18)/BR.length,gap=MON.length>6?2:3,barW=Math.min(18,Math.max(6,Math.floor((gw-14)/Math.max(1,MON.length))-gap));
BR.forEach(function(b,gi){{var gx=bl+10+gi*gw;b[1].forEach(function(v,i){{bh+='<rect x="'+(gx+i*(barW+gap))+'" y="'+Yb(v)+'" width="'+barW+'" height="'+(bt+gh-Yb(v))+'" rx="3" fill="'+bc[i%bc.length]+'" data-t="'+b[0]+', '+MON[i]+': Rp '+v+' jt"/>'}});bh+='<text x="'+(gx+(MON.length*(barW+gap))/2-1)+'" y="'+(bH-bb+16)+'" text-anchor="middle">'+b[0]+'</text>'}});
bh+='<text x="'+(bl+(bw-bl)/2)+'" y="'+(bH-6)+'" text-anchor="middle">Cabang</text><text transform="translate(12 '+(bt+gh/2)+') rotate(-90)" text-anchor="middle">Omzet bersih (Rp)</text>';
$("#br").innerHTML=bh;
/* heat */
var HR={json.dumps(hr_rows)};
var h="<span></span>"+["Sen","Sel","Rab","Kam","Jum","Sab","Min"].map(function(x){{return"<span style='text-align:center'>"+x+"</span>"}}).join("");
HR.forEach(function(r){{var m=Math.max.apply(null,r[1]);h+="<span>"+r[0]+"</span>"+r[1].map(function(v){{var rat=v/Math.max(1,m),op=(.12+.85*rat).toFixed(2),fg=rat>.52?"#FFFFFF":"#0F172A";return'<u style="background:rgba(0,74,198,'+op+');color:'+fg+'" data-t="'+r[0]+': '+N(v,1)+' transaksi per hari">'+N(v,1)+'</u>'}}).join("")}});$("#heat").innerHTML=h;
/* restock, top, movement */
var ST={{H:["Habis","bad"],S:["Segera","warn"]}};
var RC={{"Kritis":"bad","Waspada":"warn","Aman":"good"}};
$("#rs").innerHTML={json.dumps(rs_rows, ensure_ascii=False)}.map(function(p){{var s=ST[p[5]],rc=RC[p[6]]||"";return"<tr><td>"+p[0]+"<small>"+p[1]+"</small></td><td>"+p[2]+"</td><td>"+p[3]+"</td><td>"+p[4]+"</td><td><span class='chip "+s[1]+"'>"+s[0]+"</span></td><td><span class='chip "+rc+"'>"+p[6]+"</span></td></tr>"}}).join("");
var IC={{"Oli":"oil_barrel","Spare part mobil":"directions_car","Spare part motor":"two_wheeler","Ban mobil":"tire_repair","Ban motor":"tire_repair","Aki":"battery_charging_full","Jasa servis":"build"}};
$("#top").innerHTML={json.dumps(top5_rows, ensure_ascii=False)}.map(function(p){{var ic=IC[p[1]]||"category";return'<div class="item"><span class="ms">'+ic+'</span><div>'+p[0]+'<small>'+p[1]+' · '+N(p[2])+' unit · kelas '+p[4]+'</small></div><b style="font-weight:600">Rp '+N(p[3],1)+' jt</b></div>'}}).join("");
hbar("#mv",{json.dumps(mv_rows)},{mv_max},50,function(v){{return N(v)}},function(v){{return N(v)+" produk"}},"92px 1fr 70px");
/* tooltip + nav */
var tp=$("#tip");document.addEventListener("mousemove",function(e){{var t=e.target.closest&&e.target.closest("[data-t]");if(t){{tp.textContent=t.getAttribute("data-t");tp.style.left=Math.min(e.clientX+14,innerWidth-250)+"px";tp.style.top=(e.clientY+14)+"px";tp.style.opacity=1}}else tp.style.opacity=0}});
var nv=document.querySelectorAll("nav a");
document.querySelectorAll("[data-target]").forEach(function(a){{a.addEventListener("click",function(e){{e.preventDefault();var id=a.getAttribute("data-target"),el=document.getElementById(id);if(el){{el.scrollIntoView({{behavior:"smooth",block:"start"}});nv.forEach(function(x){{x.classList.toggle("on",x.getAttribute("data-target")===id)}})}}}})}});
if("IntersectionObserver"in window){{var io=new IntersectionObserver(function(es){{es.forEach(function(e){{if(e.isIntersecting)nv.forEach(function(a){{a.classList.toggle("on",a.getAttribute("data-target")===e.target.id)}})}})}},{{rootMargin:"-30% 0px -60% 0px"}});document.querySelectorAll("section[id]").forEach(function(s){{io.observe(s)}})}}
}})();
</script>
</body>
</html>"""
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print("Dashboard HTML diperbarui:", OUT_HTML)


if __name__ == "__main__":
    main()

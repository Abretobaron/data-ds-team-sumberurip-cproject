# -*- coding: utf-8 -*-
"""Dashboard Streamlit - Kios Sumber Urip (Data Science)
Jalankan:  streamlit run app.py
Data bawaan dibaca dari data/clean dan data/analysis (hasil pipeline 01-05). Mendukung unggah CSV & PostgreSQL live."""
from pathlib import Path
import os
import sys
import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.ui_theme import apply_theme

CLEAN, ANALYSIS = ROOT / "data" / "clean", ROOT / "data" / "analysis"
try:
    st.set_page_config(page_title="Dashboard Sumber Urip", page_icon=":material/two_wheeler:", layout="wide")
except Exception:
    pass

apply_theme(st, padding_top="3.2rem")

rp = lambda x: "Rp " + f"{x:,.0f}".replace(",", ".")
REQ_TX = ["transaction_id", "transaction_date", "branch_id", "customer_type"]
REQ_DT = ["transaction_id", "product_id", "quantity", "unit_price", "discount", "subtotal", "cost_subtotal", "profit"]


# ------------------------------------------------------------------ pemuatan data
@st.cache_data
def load_default():
    tx = pd.read_csv(CLEAN / "transactions.csv", parse_dates=["transaction_date"])
    dt = pd.read_csv(CLEAN / "transaction_details.csv")
    pr = pd.read_csv(CLEAN / "products.csv")
    br = pd.read_csv(CLEAN / "branches.csv")
    return tx, dt, pr, br


@st.cache_data(ttl=60)
def load_from_postgres(db_url):
    try:
        import psycopg2
    except ImportError as e:
        raise RuntimeError("Driver PostgreSQL (psycopg2-binary) belum terpasang. Tambahkan ke requirements.txt / pip install psycopg2-binary.") from e
    with psycopg2.connect(db_url) as conn:
        tx = pd.read_sql("SELECT * FROM transactions", conn, parse_dates=["transaction_date"])
        dt = pd.read_sql("SELECT * FROM transaction_details", conn)
        pr = pd.read_sql("SELECT * FROM products", conn)
        br = pd.read_sql("SELECT * FROM branches", conn)
    return tx, dt, pr, br


@st.cache_data
def load_analysis(name):
    f = ANALYSIS / f"{name}.csv"
    return pd.read_csv(f) if f.exists() else pd.DataFrame()


def validate_upload(tx, dt):
    """Mengembalikan daftar pesan kesalahan; kosong = lolos."""
    errors = []
    for need, df, nm in ((REQ_TX, tx, "transaksi"), (REQ_DT, dt, "detail transaksi")):
        miss = [c for c in need if c not in df.columns]
        if miss:
            errors.append(f"File {nm} kekurangan kolom: {', '.join(miss)}")
    if errors:
        return errors
    if tx.transaction_id.duplicated().any():
        errors.append("transaction_id pada file transaksi ada yang duplikat.")
    if pd.to_datetime(tx.transaction_date, errors="coerce").isna().any():
        errors.append("Ada transaction_date yang tidak valid (gunakan format YYYY-MM-DD).")
    for c in ["quantity", "unit_price", "discount", "subtotal", "cost_subtotal", "profit"]:
        if pd.to_numeric(dt[c], errors="coerce").isna().any():
            errors.append(f"Kolom {c} pada detail transaksi harus berupa angka (jalankan notebook cleaning dahulu).")
    if not dt.transaction_id.isin(tx.transaction_id).all():
        errors.append("Ada detail transaksi yang transaction_id-nya tidak ada di file transaksi.")
    return errors


def build_fact(tx, dt, pr, br):
    f = dt.merge(tx[["transaction_id", "transaction_date", "branch_id", "customer_type"]], on="transaction_id")
    f = f.merge(pr[["product_id", "product_name", "category", "discount_percentage"]], on="product_id", how="left")
    f = f.merge(br[["branch_id", "branch_name"]], on="branch_id", how="left")
    f["gross_line"] = f.quantity * f.unit_price
    f["week_start"] = f.transaction_date.dt.to_period("W-SUN").dt.start_time
    f["category"] = f.category.fillna("(tidak dikenal)")
    f["branch_name"] = f.branch_name.fillna(f.branch_id)
    return f


# ------------------------------------------------------------------ grafik (aturan sumbu & pelabelan)
_BL = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
_ABBR = ("datum.value >= 1e9 ? replace(format(datum.value/1e9, '.1~f'), '.', ',') + ' M' : datum.value >= 1e6 ? format(datum.value/1e6, '.0f') + ' Jt' : "
         "datum.value >= 1e3 ? format(datum.value/1e3, '.0f') + ' rb' : datum.value")
_RIBU = "replace(format(datum.value, ',.0f'), ',', '.')"
_TGL = "date(datum.value) + ' ' + ['Jan','Feb','Mar','Apr','Mei','Jun','Jul','Agu','Sep','Okt','Nov','Des'][month(datum.value)]"

def tgl(d):
    return f"{d.day} {_BL[d.month - 1]}"

def ch_bar(data, judul, ylabel, persen=False, urut=False):
    """Bar chart: sumbu nilai mulai 0, tick seragam, angka ringkas, label sumbu bersatuan, teks mendatar, tanpa legenda (satu seri)."""
    s_ = data if isinstance(data, pd.Series) else data.iloc[:, 0]
    try:
        import altair as alt
        df = pd.DataFrame({"kategori": s_.index.astype(str), "nilai": s_.values})
        horiz = (len(df) > 5 or df.kategori.str.len().max() > 11) and not urut
        expr = "datum.value + '%'" if persen else _ABBR
        val = alt.Axis(title=ylabel, labelExpr=expr, tickCount=6)
        ttip = [alt.Tooltip("kategori:N", title="Kategori"), alt.Tooltip("nilai:Q", title=ylabel, format=",.2f" if persen else ",.0f")]
        if horiz:
            ch = alt.Chart(df).mark_bar(color="#004AC6", cornerRadiusEnd=4).encode(
                x=alt.X("nilai:Q", scale=alt.Scale(zero=True), axis=val),
                y=alt.Y("kategori:N", sort="-x", title=None, axis=alt.Axis(labelLimit=240, labelOverlap=False)),
                tooltip=ttip,
            )
            ch = ch.properties(height=max(185, 38 * len(df) + 70))
        else:
            order = list(df.kategori) if urut else "-y"
            ch = alt.Chart(df).mark_bar(color="#004AC6", cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
                x=alt.X("kategori:N", sort=order, title=None, axis=alt.Axis(labelAngle=0, labelLimit=120, labelOverlap=False)),
                y=alt.Y("nilai:Q", scale=alt.Scale(zero=True), axis=val),
                tooltip=ttip,
            )
            ch = ch.properties(height=280)
        ch = ch.properties(
            title=alt.TitleParams(judul, anchor="start", fontSize=14, offset=10),
            padding={"top": 14, "left": 4, "right": 8, "bottom": 4},
        )
        st.altair_chart(ch, use_container_width=True)
    except Exception:
        st.bar_chart(s_)

def ch_line(wide, judul, ylabel, zero=True, unit=False):
    """Line chart: Y boleh tidak dari 0 (zero=False) selama rentang wajar; legenda hanya bila seri > 1; tanggal horizontal."""
    try:
        import altair as alt
        d = wide.copy(); d.index = pd.to_datetime(d.index)
        long = d.reset_index(); long.columns = ["tanggal"] + [str(c) for c in d.columns]
        long = long.melt("tanggal", var_name="seri", value_name="nilai").dropna()
        ticks = [int(t.value // 10 ** 6) for t in d.index]
        step = 4 if len(ticks) > 32 else (2 if len(ticks) > 18 else 1)
        ticks_show = ticks[::step]
        if ticks and ticks[-1] not in ticks_show and (len(ticks) - 1) % step >= max(1, step // 2):
            ticks_show.append(ticks[-1])
        enc = dict(x=alt.X("tanggal:T", title="Awal minggu (tanggal)", axis=alt.Axis(values=ticks_show, labelAngle=0, labelOverlap="greedy", labelFlush=True, labelExpr=_TGL)),
                   y=alt.Y("nilai:Q", title=ylabel, scale=alt.Scale(zero=zero), axis=alt.Axis(labelExpr=_RIBU if unit else _ABBR)),
                   tooltip=["tanggal:T", "seri:N", alt.Tooltip("nilai:Q", format=",.0f")])
        if d.shape[1] > 1:
            enc["color"] = alt.Color("seri:N", title=None, scale=alt.Scale(range=["#004AC6", "#F59E0B", "#047857", "#1E293B"]), legend=alt.Legend(orient="top"))
            enc["strokeDash"] = alt.condition(alt.datum.seri == "prediksi", alt.value([6, 4]), alt.value([1, 0]))
            ch = alt.Chart(long).mark_line(point=True, strokeWidth=2.4).encode(**enc)
        else:
            ch = alt.Chart(long).mark_line(point=True, color="#004AC6", strokeWidth=2.4).encode(**enc)
        ch = ch.properties(
            height=320,
            title=alt.TitleParams(judul, anchor="start", fontSize=14, offset=10),
            padding={"top": 14, "left": 4, "right": 8, "bottom": 4},
        )
        st.altair_chart(ch, use_container_width=True)
    except Exception:
        st.line_chart(wide)

# ------------------------------------------------------------------ sidebar: sumber data & filter
st.title("Dashboard Penjualan dan Stok Kios Sumber Urip")
st.sidebar.header("Sumber data")
mode = st.sidebar.radio("Pilih sumber data", ["Data bawaan (hasil pipeline)", "Unggah file CSV", "Live Database (PostgreSQL)"])
tx, dt, pr, br = load_default()
using_upload = False
using_db = False
if mode == "Unggah file CSV":
    st.sidebar.caption("Unggah file hasil cleaning (skema sama dengan data/clean).")
    up_tx = st.sidebar.file_uploader("transactions.csv", type=["csv"])
    up_dt = st.sidebar.file_uploader("transaction_details.csv", type=["csv"])
    st.sidebar.download_button("Unduh contoh format transactions.csv", data=tx.head(20).to_csv(index=False).encode("utf-8"), file_name="contoh_transactions.csv", mime="text/csv")
    if up_tx is not None and up_dt is not None:
        try:
            tx_u, dt_u = pd.read_csv(up_tx), pd.read_csv(up_dt)
            errs = validate_upload(tx_u, dt_u)
        except Exception as e:  # file rusak / bukan CSV
            errs = [f"File tidak dapat dibaca: {e}"]
        if errs:
            for e in errs:
                st.error(e)
            st.warning("Data unggahan tidak dipakai. Menampilkan data bawaan.")
        else:
            tx_u["transaction_date"] = pd.to_datetime(tx_u.transaction_date)
            for c in ["quantity", "unit_price", "discount", "subtotal", "cost_subtotal", "profit"]:
                dt_u[c] = pd.to_numeric(dt_u[c])
            tx, dt, using_upload = tx_u, dt_u, True
            st.success(f"Data unggahan dipakai: {len(tx):,} transaksi, {len(dt):,} baris detail.")
    else:
        st.info("Unggah kedua file untuk memakai data sendiri. Sementara ini ditampilkan data bawaan.")
elif mode == "Live Database (PostgreSQL)":
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        try:
            db_url = st.secrets.get("DATABASE_URL")
        except Exception:
            db_url = None
    if st.sidebar.button("Muat ulang data terbaru"):
        load_from_postgres.clear()
    if not db_url:
        st.warning("DATABASE_URL belum diatur di Streamlit Secrets / environment variable. Menampilkan data bawaan.")
    else:
        try:
            tx_db, dt_db, pr_db, br_db = load_from_postgres(db_url)
            tx_db["transaction_date"] = pd.to_datetime(tx_db.transaction_date)
            tx, dt, pr, br, using_db = tx_db, dt_db, pr_db, br_db, True
            st.success(f"Terhubung ke PostgreSQL (live): {len(tx):,} transaksi, {len(dt):,} baris detail.")
        except Exception as e:
            st.error(f"Gagal membaca PostgreSQL: {e}")
            st.warning("Menampilkan data bawaan sebagai cadangan.")

fact = build_fact(tx, dt, pr, br)
if using_upload:
    st.info("Sumber data: file unggahan.")
elif using_db:
    st.info("Sumber data: PostgreSQL (live).")

st.sidebar.header("Filter")
dmin, dmax = fact.transaction_date.min().date(), fact.transaction_date.max().date()
rng = st.sidebar.date_input("Rentang tanggal", value=(dmin, dmax), min_value=dmin, max_value=dmax)
if isinstance(rng, (list, tuple)) and len(rng) == 2:
    d0, d1 = rng
else:
    d0 = d1 = rng if not isinstance(rng, (list, tuple)) else rng[0]
branches = sorted(fact.branch_name.unique()); cats = sorted(fact.category.unique()); ctypes = sorted(fact.customer_type.dropna().unique())
sel_b = st.sidebar.multiselect("Cabang", branches, default=branches)
sel_c = st.sidebar.multiselect("Kategori", cats, default=cats)
sel_t = st.sidebar.multiselect("Jenis pelanggan", ctypes, default=ctypes)

f = fact[(fact.transaction_date.dt.date >= d0) & (fact.transaction_date.dt.date <= d1) & fact.branch_name.isin(sel_b) & fact.category.isin(sel_c) & fact.customer_type.isin(sel_t)]
if f.empty:
    st.warning("Tidak ada data untuk kombinasi filter ini. Ubah filter di sidebar.")
    st.stop()

PER = f"{tgl(f.transaction_date.min())}–{tgl(f.transaction_date.max())} {f.transaction_date.max().year}"
tab_ring, tab_prod, tab_disk, tab_stok, tab_pred, tab_info = st.tabs(["Ringkasan", "Produk & Kategori", "Diskon & Margin", "Stok & Restock", "Prediksi", "Tentang Data"])

# ------------------------------------------------------------------ tab 1: ringkasan
with tab_ring:
    omzet, gross, disc, laba = f.subtotal.sum(), f.gross_line.sum(), f.discount.sum(), f.profit.sum()
    n_tx = f.transaction_id.nunique()
    c1, c2, c3, c4, c5 = st.columns([1.45, 1.45, 0.85, 0.95, 0.95])
    c1.metric("Omzet bersih", rp(omzet))
    c2.metric("Laba kotor (sebelum fee)", rp(laba))
    c3.metric("Margin", f"{laba / omzet * 100:.1f}%" if omzet else "-")
    c4.metric("Jumlah transaksi", f"{n_tx:,}".replace(",", "."))
    c5.metric("Diskon efektif", f"{disc / gross * 100:.1f}%" if gross else "-")
    st.caption("Laba pada dashboard ini dihitung per baris barang (sebelum fee bengkel rekanan) agar konsisten dengan filter kategori.")
    st.subheader("Omzet bersih mingguan per cabang")
    st.caption("Minggu pertama dan terakhir pada rentang data bisa belum penuh (7 hari), sehingga tampak lebih rendah.")
    wk = f.groupby(["week_start", "branch_name"]).subtotal.sum().unstack(fill_value=0)
    ch_line(wk, f"Omzet Bersih Mingguan per Cabang ({PER})", "Omzet bersih (Rupiah)", zero=True)
    colA, colB = st.columns(2)
    with colA:
        st.subheader("Omzet per cabang")
        ch_bar(f.groupby("branch_name").subtotal.sum(), f"Omzet Bersih per Cabang ({PER})", "Omzet bersih (Rupiah)")
    with colB:
        st.subheader("Rata-rata transaksi per hari dalam seminggu")
        d = f.drop_duplicates("transaction_id").copy() if "transaction_id" in f else f
        daily = d.groupby(d.transaction_date.dt.date).transaction_id.nunique()
        hari = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]   # angka agar urutan hari tidak diacak abjad
        by_dow = daily.groupby(pd.to_datetime(daily.index).dayofweek).mean().reindex(range(7)).fillna(0)
        by_dow.index = hari
        ch_bar(by_dow, f"Rata-rata Transaksi per Hari menurut Hari dalam Seminggu ({PER})", "Transaksi per hari (rata-rata)", urut=True)

# ------------------------------------------------------------------ tab 2: produk & kategori
with tab_prod:
    st.subheader("Omzet bersih per kategori")
    cat = f.groupby("category").agg(omzet_bersih=("subtotal", "sum"), unit=("quantity", "sum")).sort_values("omzet_bersih", ascending=False)
    cat["share_%"] = (cat.omzet_bersih / cat.omzet_bersih.sum() * 100).round(1)
    colA, colB = st.columns([2, 3])
    with colA:
        st.dataframe(cat, use_container_width=True)
    with colB:
        ch_bar(cat.omzet_bersih, f"Omzet Bersih per Kategori ({PER})", "Omzet bersih (Rupiah)")
    st.subheader("Produk teratas")
    col_u1, col_u2 = st.columns([2, 1])
    with col_u1:
        ukuran = st.selectbox("Urutkan berdasarkan", ["omzet_bersih", "unit_terjual"])
    with col_u2:
        n_top = st.selectbox("Jumlah produk teratas", [5, 10, 20, 50], index=1)
    top = f.groupby(["product_id", "product_name", "category"]).agg(unit_terjual=("quantity", "sum"), omzet_bersih=("subtotal", "sum")).reset_index().sort_values(ukuran, ascending=False).head(int(n_top))
    st.dataframe(top, use_container_width=True, hide_index=True)
    mv = load_analysis("product_movement")
    if not mv.empty and not using_upload:
        st.subheader("Fast-moving / slow-moving & kelas ABC (seluruh periode)")
        pick = st.selectbox("Tampilkan pergerakan", ["fast-moving", "slow-moving", "medium"])
        st.dataframe(mv[mv.pergerakan == pick][["product_id", "product_name", "category", "unit_terjual", "omzet_bersih", "kelas_abc"]].head(50), use_container_width=True, hide_index=True)

# ------------------------------------------------------------------ tab 3: diskon & margin
with tab_disk:
    st.subheader("Diskon efektif (%) per jenis pelanggan × kategori")
    g = f.groupby(["customer_type", "category"]).agg(gross=("gross_line", "sum"), diskon=("discount", "sum")).reset_index()
    g["diskon_efektif_%"] = (g.diskon / g.gross.replace(0, np.nan) * 100).fillna(0).round(2)
    st.dataframe(g.pivot(index="category", columns="customer_type", values="diskon_efektif_%"), use_container_width=True)
    colA, colB = st.columns(2)
    with colA:
        st.subheader("Diskon efektif per jenis pelanggan")
        bt = f.groupby("customer_type").agg(gross=("gross_line", "sum"), diskon=("discount", "sum"))
        ch_bar((bt.diskon / bt.gross * 100).round(2), f"Diskon Efektif per Jenis Pelanggan ({PER})", "Diskon efektif (% dari omzet kotor)", persen=True)
    with colB:
        st.subheader("Margin laba kotor per kategori (%)")
        mc = f.groupby("category").agg(omzet=("subtotal", "sum"), laba=("profit", "sum"))
        ch_bar((mc.laba / mc.omzet * 100).round(2), f"Margin Laba Kotor per Kategori ({PER})", "Margin laba kotor (% dari omzet bersih)", persen=True)
    if f.discount_percentage.notna().any():
        over = f[f.discount > f.gross_line * f.discount_percentage / 100 + 100]
        st.metric("Baris dengan diskon melebihi batas standar produk", f"{len(over)}")
        if len(over):
            st.dataframe(over[["transaction_id", "product_name", "customer_type", "gross_line", "discount", "discount_percentage"]].head(100))

# ------------------------------------------------------------------ tab 4: stok & restock
with tab_stok:
    rec = load_analysis("restock_recommendation")
    if rec.empty or using_upload:
        st.info("Rekomendasi restock tersedia untuk data bawaan (hasil notebook 04). Jalankan notebook 04 pada data Anda untuk memperbaruinya.")
    else:
        st.caption(f"Data stok per {rec.tanggal_data_stok.iloc[0]} · asumsi lead time {int(rec.asumsi_lead_time_hari.iloc[0])} hari")
        cnt = rec.status_restock.value_counts()
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Habis", int(cnt.get("Habis", 0))); c2.metric("Restock segera", int(cnt.get("Restock segera", 0)))
        c3.metric("Waspada", int(cnt.get("Waspada", 0))); c4.metric("Aman", int(cnt.get("Aman", 0)))
        b_opts = sorted(rec.branch_name.unique()); s_opts = ["Habis", "Restock segera", "Waspada", "Aman"]
        sb = st.multiselect("Cabang (stok)", b_opts, default=b_opts)
        ss = st.multiselect("Status", s_opts, default=["Habis", "Restock segera"])
        view = rec[rec.branch_name.isin(sb) & rec.status_restock.isin(ss)].copy()
        badge = {"Kritis": "🔴 Kritis", "Waspada": "🟡 Waspada", "Aman": "🟢 Aman"}
        for bcol in ("risiko_stok", "prediksi_risiko_periode_depan"):
            if bcol in view.columns:
                view[bcol] = view[bcol].map(lambda x: badge.get(x, x))
        cols_show = ["branch_name", "product_name", "category", "stok_sekarang", "minimum_stock", "rata2_permintaan_harian", "hari_cakupan_stok", "titik_pesan", "status_restock", "saran_jumlah_pesan"]
        for extra in ["risiko_stok", "prediksi_risiko_periode_depan", "prob_kritis_pct"]:
            if extra in view.columns:
                cols_show.append(extra)
        st.dataframe(view[cols_show], use_container_width=True, hide_index=True)
        st.download_button("Unduh daftar restock (CSV)", data=view.to_csv(index=False).encode("utf-8"), file_name="restock_recommendation.csv", mime="text/csv")
        with st.expander("Cara menghitung rekomendasi"):
            st.write("Titik pesan = permintaan harian × lead time + stok pengaman (1,65 × simpangan baku × √lead time), minimal sama dengan stok minimum. "
                     "Status: Habis (stok 0) → Restock segera (≤ titik pesan) → Waspada (≤ 1,5× titik pesan) → Aman.")

# ------------------------------------------------------------------ tab 5: prediksi
with tab_pred:
    fc, hist, mcmp = load_analysis("demand_forecast"), load_analysis("weekly_demand_history"), load_analysis("model_comparison")
    if fc.empty or hist.empty or using_upload:
        st.info("Prediksi tersedia untuk data bawaan (hasil notebook 04).")
    else:
        st.caption("Prediksi unit terjual per minggu dari riwayat 10 bulan (sekitar 43 minggu). Nilai dibaca sebagai gambaran tren awal.")
        pc = st.selectbox("Kategori", sorted(fc.category.unique()))
        pb = st.selectbox("Cabang", ["Semua cabang"] + sorted(fc.branch_name.unique()))
        h = hist[hist.category == pc]; p = fc[fc.category == pc]
        if pb != "Semua cabang":
            h, p = h[h.branch_name == pb], p[p.branch_name == pb]
        a = h.groupby("week_start").units.sum().rename("aktual"); q = p.groupby("week_start").forecast_units.sum().rename("prediksi")
        both = pd.concat([a, q], axis=1).sort_index()
        if both.empty:
            st.info("Belum ada data histori atau prediksi untuk kombinasi kategori dan cabang ini.")
        else:
            both.index = pd.to_datetime(both.index)
            ch_line(both, f"Permintaan Mingguan {pc}{' di ' + pb if pb != 'Semua cabang' else ' di Semua Cabang'}: Aktual dan Prediksi", "Permintaan (unit per minggu)", zero=False, unit=True)
        st.subheader("Perbandingan model permintaan mingguan (data uji = 3 minggu terakhir)")
        st.dataframe(mcmp, use_container_width=True, hide_index=True)
        st.caption("Model terbaik dipilih berdasarkan MAE terkecil. Jika model sederhana menang, itu wajar untuk data pendek.")
        ccmp = load_analysis("stock_risk_classification_comparison")
        if not ccmp.empty:
            st.subheader("Perbandingan model klasifikasi risiko stok (3 kelas: Aman, Waspada, Kritis)")
            st.dataframe(ccmp, use_container_width=True, hide_index=True)
            st.caption("Dievaluasi pada unseen test period (t → t+1) tanpa data leakage; fitur rekayasa dibandingkan dengan fitur dasar.")

# ------------------------------------------------------------------ tab 6: tentang data
with tab_info:
    st.subheader("Tentang data & proses")
    st.write("Pipeline: **01** gathering & assessing → **02** cleaning → **03** analisis (EDA) → **04** prediksi & restock → **05** serah terima ke tim Full-stack & Gen AI.")
    ar, cl = load_analysis("assessing_report"), load_analysis("cleaning_log")
    if not ar.empty:
        st.markdown("**Masalah data yang ditemukan (assessing)**"); st.dataframe(ar, use_container_width=True, hide_index=True)
    if not cl.empty:
        st.markdown("**Penanganan yang dilakukan (cleaning log)**"); st.dataframe(cl, use_container_width=True, hide_index=True)
    st.markdown("**Keterbatasan & Cakupan Data:** Periode dataset saat ini mencakup 10 bulan (Jan–Okt 2026) berlabel `synthetic` berdasarkan referensi buku kas fisik & pricelist ban IRC Kios Sumber Urip, belum mencakup transaksi pengembalian barang (*retur*), dan waktu tunggu pemasok (*lead time*) menggunakan asumsi simulasi 3 hari. Mode *Live Database (PostgreSQL)* memperbarui analitik transaksi pada Tab 1–3 secara langsung, sedangkan Tab 4–5 menampilkan ringkasan pra-hitung hasil model di `data/analysis/`.")

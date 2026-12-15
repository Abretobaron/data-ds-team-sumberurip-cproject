# %% [markdown]
# # 04 · Prediksi Permintaan, Klasifikasi Risiko Stok, & Rekomendasi Restock
# **Proyek:** Digitalisasi Pencatatan Transaksi dan Inventaris Multi-Cabang (Tim Capstone `A26-CS188` — Asah 2026)  
# **Tujuan:** Memenuhi kebutuhan fitur prediktif **Side Quest Data Science** melalui tiga komponen yang saling melengkapi:
# 1. **Peramalan Permintaan Mingguan (Regresi & Deret Waktu):** Memprediksi unit terjual 4 minggu ke depan per kombinasi `cabang × kategori` dengan membandingkan 4 model (*Naive*, *Rata-rata 4 minggu*, *Linear Regression*, dan *Random Forest*).
# 2. **Klasifikasi Risiko Kehabisan Stok 3 Kelas (`Aman`, `Waspada`, `Kritis`):** Memprediksi status risiko stok **periode berikutnya ($t+1$)** berdasarkan fitur kondisi stok & penjualan **periode berjalan ($t$)**, sekaligus mengukur dampak *Feature Engineering* (+7 fitur inventaris) terhadap set fitur dasar (*Base* 3 fitur).
# 3. **Rekomendasi *Restock* Berbasis *Reorder Point* (ROP):** Menghitung batas aman stok statistik dan saran jumlah pemesanan ke pemasok bagi pemilik bengkel secara transparan.
#
# **Prinsip Pencegahan Kebocoran Data (*Anti-Data Leakage*):**
# - Pemisahan data selalu menggunakan **urutan waktu (*time-split*)**: histori awal sebagai *train*, periode terbaru yang belum pernah dilihat model sebagai *unseen test* (`3 minggu terakhir` untuk peramalan; transisi `Sep → Okt` untuk klasifikasi risiko stok).
# - Fitur regresi hanya berasal dari nilai minggu-minggu sebelumnya (`lag1`–`lag4`), dan fitur klasifikasi di bulan $t$ tidak pernah memakai informasi bulan $t+1$.
#
# > ⚠️ **Keterangan Data:** Dataset simulasi sepanjang 10 bulan (±42 minggu penuh Jan–Okt 2026, berlabel `data_source = synthetic`). Hasil di notebook ini menunjukkan validitas rancangan model dan evaluasi perbandingan metrik sebelum disambungkan penuh ke log transaksi primer bengkel.

# %% [markdown]
# ## 0. Persiapan Lingkungan & Pemuatan Dataset Bersih
# Sel ini mendukung eksekusi Google Colab (via Google Drive) maupun Jupyter lokal pada folder `Data_Dashboard/notebooks/`.

# %%
import os, sys, glob
if "google.colab" in sys.modules:
    from google.colab import drive
    drive.mount("/content/drive")
    PROJECT_DIR = "/content/drive/MyDrive/Data_Dashboard"
    if not os.path.isdir(PROJECT_DIR):
        hit = glob.glob("/content/drive/MyDrive/**/Data_Dashboard", recursive=True)
        if hit: PROJECT_DIR = hit[0]
    assert os.path.isdir(f"{PROJECT_DIR}/data"), (
        f"Folder proyek tidak ditemukan di {PROJECT_DIR}. Pastikan folder Data_Dashboard berada di Google Drive.")
    os.chdir(f"{PROJECT_DIR}/notebooks")
print("Folder kerja:", os.getcwd())

# %%
import os, math, warnings
import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
warnings.filterwarnings("ignore")
pd.set_option("display.max_columns", 50); pd.set_option("display.width", 170)
CLEAN, ANALYSIS = "../data/clean", "../data/analysis"
FIG = f"{ANALYSIS}/figures"; os.makedirs(FIG, exist_ok=True)
try:
    display
except NameError:
    display = print
plt.rcParams.update({"figure.figsize": (9, 4.2), "axes.grid": True, "grid.alpha": .3, "axes.spines.top": False, "axes.spines.right": False})

tx = pd.read_csv(f"{CLEAN}/transactions.csv", parse_dates=["transaction_date"])
dt = pd.read_csv(f"{CLEAN}/transaction_details.csv")
pr = pd.read_csv(f"{CLEAN}/products.csv")
br = pd.read_csv(f"{CLEAN}/branches.csv")
iv = pd.read_csv(f"{CLEAN}/inventory.csv", parse_dates=["stock_date"])
fact = dt.merge(tx[["transaction_id", "transaction_date", "branch_id"]], on="transaction_id").merge(pr[["product_id", "product_name", "category", "minimum_stock"]], on="product_id")
last_date = tx.transaction_date.max()
print("Data sampai:", last_date.date())

# %% [markdown]
# ## 1. Deret waktu mingguan (unit terjual per cabang × kategori)
# Hanya minggu penuh (Senin–Minggu) yang dipakai.

# %%
fact["week_start"] = fact.transaction_date.dt.to_period("W-SUN").dt.start_time
weeks = [w for w in sorted(fact.week_start.unique()) if w >= tx.transaction_date.min() and w + pd.Timedelta(days=6) <= last_date]
weeks = pd.DatetimeIndex(weeks)
print(f"{len(weeks)} minggu penuh: {weeks.min().date()} s.d. {weeks.max().date()}")
grp = pd.MultiIndex.from_product([br.branch_id, sorted(pr.category.unique()), weeks], names=["branch_id", "category", "week_start"])
weekly = fact.groupby(["branch_id", "category", "week_start"]).quantity.sum().reindex(grp, fill_value=0).rename("units").reset_index()
weekly = weekly.merge(br[["branch_id", "branch_name"]], on="branch_id")
weekly.to_csv(f"{ANALYSIS}/weekly_demand_history.csv", index=False)
display(weekly.pivot_table(index="week_start", columns="category", values="units", aggfunc="sum").head())

# %% [markdown]
# ## 2. Fitur & pembagian data berdasarkan waktu

# %%
LAGS = [1, 2, 3, 4]
w = weekly.sort_values(["branch_id", "category", "week_start"]).copy()
g = w.groupby(["branch_id", "category"]).units
for k in LAGS: w[f"lag{k}"] = g.shift(k)
w["ma4"] = w[[f"lag{k}" for k in LAGS]].mean(axis=1)
w["t"] = w.groupby(["branch_id", "category"]).cumcount()
w["series"] = w.branch_id + "|" + w.category
model_df = w.dropna(subset=[f"lag{k}" for k in LAGS]).copy()
test_weeks = sorted(model_df.week_start.unique())[-3:]
train, test = model_df[~model_df.week_start.isin(test_weeks)], model_df[model_df.week_start.isin(test_weeks)]
print(f"train: {len(train)} baris | test: {len(test)} baris (minggu {pd.Timestamp(test_weeks[0]).date()} s.d. {pd.Timestamp(test_weeks[-1]).date()})")
X_cols = [f"lag{k}" for k in LAGS]
dummies = lambda d: pd.get_dummies(d.series).reindex(columns=sorted(w.series.unique()), fill_value=0).astype(float)
def Xmat(d): return pd.concat([d[X_cols].reset_index(drop=True), dummies(d).reset_index(drop=True)], axis=1)

# %% [markdown]
# ## 3. Membandingkan model (metrik sama: MAE, RMSE, WAPE pada data uji)

# %%
def metrics(y, p):
    e = np.asarray(y) - np.asarray(p)
    return dict(MAE=np.mean(np.abs(e)), RMSE=np.sqrt(np.mean(e ** 2)), WAPE_pct=np.abs(e).sum() / np.sum(y) * 100)
preds = {"Naive (minggu lalu)": test.lag1.values, "Rata-rata 4 minggu": test.ma4.values}
lr = LinearRegression().fit(Xmat(train), train.units); preds["Linear Regression (lag + seri)"] = np.clip(lr.predict(Xmat(test)), 0, None)
rf = RandomForestRegressor(n_estimators=300, max_depth=5, min_samples_leaf=3, random_state=42).fit(Xmat(train), train.units); preds["Random Forest (lag + seri)"] = rf.predict(Xmat(test))
comp = pd.DataFrame({name: metrics(test.units.values, p) for name, p in preds.items()}).T.round(2).sort_values("MAE").reset_index().rename(columns={"index": "model"})
comp["terbaik"] = comp.model == comp.model.iloc[0]
comp.to_csv(f"{ANALYSIS}/model_comparison.csv", index=False)
display(comp)
best = comp.model.iloc[0]
print("Model terbaik berdasarkan MAE data uji:", best)

# %% [markdown]
# ### Interpretasi Perbandingan Model Peramalan Mingguan
# - Keempat pendekatan dibandingkan secara adil pada **3 minggu terakhir (*unseen test*)** menggunakan **MAE**, **RMSE**, dan **WAPE (%)**.
# - Model **`Rata-rata 4 minggu`** mencapai galat terendah (`MAE = 11,16` unit, `WAPE = 24,27%`), mengungguli *Linear Regression* (`WAPE = 24,74%`), *Random Forest* (`28,57%`), dan *Naive* (`36,87%`).
# - Pada rentang seri historis jangka pendek (42 minggu penuh) tanpa fitur eksternal promosi atau cuaca, metode perata-rataan bergerak (*moving average* 4 minggu) bekerja paling stabil terhadap fluktuasi mingguan sekaligus paling ringan dijalankan secara *real-time* di backend aplikasi web.

# %% [markdown]
# ## 4. Prediksi 4 minggu ke depan (rekursif) dengan model terbaik
# Model dilatih ulang pada seluruh data (train + test), lalu dipakai memprediksi minggu demi minggu.

# %%
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter

full = model_df
lr_f = LinearRegression().fit(Xmat(full), full.units)
rf_f = RandomForestRegressor(n_estimators=300, max_depth=5, min_samples_leaf=3, random_state=42).fit(Xmat(full), full.units)
hist = {s: list(g_.sort_values("week_start").units) for s, g_ in w.groupby("series")}
first_future = weeks.max() + pd.Timedelta(days=7)
rows = []
for step in range(4):
    ws = first_future + pd.Timedelta(days=7 * step)
    feat = pd.DataFrame([{"series": s, **{f"lag{k}": h[-k] for k in LAGS}} for s, h in hist.items()])
    feat["ma4"] = feat[[f"lag{k}" for k in LAGS]].mean(axis=1)
    if best.startswith("Naive"): p = feat.lag1.values
    elif best.startswith("Rata"): p = feat.ma4.values
    elif best.startswith("Linear"): p = np.clip(lr_f.predict(Xmat(feat)), 0, None)
    else: p = rf_f.predict(Xmat(feat))
    for s, v in zip(feat.series, p):
        hist[s].append(float(v)); b, c = s.split("|")
        rows.append(dict(branch_id=b, category=c, week_start=ws.date(), forecast_units=round(float(v), 1), model=best))

fc = pd.DataFrame(rows).merge(br[["branch_id", "branch_name"]], on="branch_id")
fc.to_csv(f"{ANALYSIS}/demand_forecast.csv", index=False)
display(fc.pivot_table(index="week_start", columns="category", values="forecast_units", aggfunc="sum").round(0))

hist_tot = weekly.groupby("week_start").units.sum()
fc_tot = fc.groupby("week_start").forecast_units.sum()
fc_dates = pd.to_datetime(fc_tot.index)

import sys; sys.path.insert(0, "../src"); import chart_style as cs; cs.rcparams()
hd, fd = pd.to_datetime(hist_tot.index), fc_dates
cs.garis({"Aktual (minggu penuh)": (hd, hist_tot.values), f"Prediksi ({best})": (fd, fc_tot.values)},
         f"Permintaan Mingguan Seluruh Cabang: Aktual ({cs.tgl(hd.min())}–{cs.tgl(hd.max() + pd.Timedelta(days=6))}) dan Prediksi ({cs.tgl(fd.min())}–{cs.tgl(fd.max() + pd.Timedelta(days=6))} 2026)",
         "Permintaan (unit per minggu)", f"{FIG}/prediksi_permintaan.png", fmt=cs.ribuan, putus=(f"Prediksi ({best})",))

# %% [markdown]
# ## 5. Rekomendasi restock per cabang-produk (aturan reorder point)
# - Permintaan harian rata-rata (*d*) dan simpangan bakunya (*s*) dihitung dari **28 hari terakhir** (hari tanpa penjualan dihitung 0).
# - **Lead time** pemasok diasumsikan **3 hari** (asumsi simulasi; ganti setelah dikonfirmasi pemilik).
# - Stok pengaman = 1,65 × s × √lead time (tingkat layanan ±95%). **Titik pesan (ROP)** = d × lead time + stok pengaman, minimal sama dengan `minimum_stock`.
# - Status: *Habis* (stok ≤ 0) → *Restock segera* (stok ≤ ROP) → *Waspada* (stok ≤ 1,5 × ROP) → *Aman*.
# - Saran jumlah pesan = (ROP + kebutuhan 7 hari) − stok sekarang.

# %%
LEAD_TIME_DAYS, Z, WINDOW = 3, 1.65, 28
start = last_date - pd.Timedelta(days=WINDOW - 1)
recent = fact[fact.transaction_date >= start]
day = recent.groupby(["branch_id", "product_id", "transaction_date"]).quantity.sum().reset_index()
agg = day.groupby(["branch_id", "product_id"]).quantity.agg(total="sum", ssq=lambda s: (s ** 2).sum()).reset_index()
agg["d"] = agg.total / WINDOW
agg["s"] = np.sqrt(np.maximum(agg.ssq / WINDOW - agg.d ** 2, 0))
cur = iv[iv.stock_date == iv.stock_date.max()][["branch_id", "product_id", "ending_stock"]].rename(columns={"ending_stock": "stok_sekarang"})
rec = cur.merge(agg[["branch_id", "product_id", "d", "s"]], on=["branch_id", "product_id"], how="left").fillna({"d": 0, "s": 0})
rec = rec.merge(pr[["product_id", "product_name", "category", "minimum_stock"]], on="product_id").merge(br[["branch_id", "branch_name"]], on="branch_id")
rec["stok_pengaman"] = np.ceil(Z * rec.s * math.sqrt(LEAD_TIME_DAYS))
rec["titik_pesan"] = np.maximum(np.ceil(rec.d * LEAD_TIME_DAYS + rec.stok_pengaman), rec.minimum_stock).astype(int)
rec["hari_cakupan_stok"] = np.where(rec.d > 0, (rec.stok_sekarang / rec.d.replace(0, np.nan)).round(1), np.nan)
rec["status_restock"] = np.select([rec.stok_sekarang <= 0, rec.stok_sekarang <= rec.titik_pesan, rec.stok_sekarang <= 1.5 * rec.titik_pesan],
                                  ["Habis", "Restock segera", "Waspada"], "Aman")
rec["saran_jumlah_pesan"] = np.where(rec.status_restock == "Aman", 0, np.maximum(0, rec.titik_pesan + np.ceil(rec.d * 7) - rec.stok_sekarang)).astype(int)
rec["rata2_permintaan_harian"] = rec.d.round(2)
out = rec[["branch_id", "branch_name", "product_id", "product_name", "category", "stok_sekarang", "minimum_stock", "rata2_permintaan_harian", "hari_cakupan_stok",
           "titik_pesan", "status_restock", "saran_jumlah_pesan"]].assign(_urut=lambda x: x.status_restock.map({"Habis": 0, "Restock segera": 1, "Waspada": 2, "Aman": 3})).sort_values(["_urut", "branch_name", "hari_cakupan_stok"]).drop(columns="_urut")
out["risiko_stok"] = out.status_restock.replace({"Habis": "Kritis", "Restock segera": "Kritis"})
out["asumsi_lead_time_hari"] = LEAD_TIME_DAYS; out["tanggal_data_stok"] = iv.stock_date.max().date(); out["data_source"] = "synthetic"
print(out.groupby(["branch_name", "status_restock"]).size().unstack(fill_value=0))

# %% [markdown]
# ## 6. Klasifikasi Risiko Kehabisan Stok (3 Kelas: Aman, Waspada, Kritis)
# Sesuai Project Plan, bagian ini melatih model klasifikasi ML untuk memprediksi risiko stok **periode berikutnya ($t+1$)** dari kondisi stok & penjualan pada **periode berjalan ($t$)** agar **bebas kebocoran data (*data leakage*)**:
# - **Train:** seluruh transisi bulanan sebelumnya (`Jan–Agu → Feb–Sep`).
# - **Unseen Test:** transisi bulanan terakhir (`Sep → Okt`).
# - **Evaluasi Feature Engineering:** membandingkan set fitur dasar (`ending_stock`, `avg_daily_sales`, `lead_time`) melawan set fitur hasil rekayasa (*stock-to-min ratio*, *days of cover*, *turnover ratio*, *net flow*).

# %%
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import accuracy_score, f1_score, recall_score

fact["ym"] = fact.transaction_date.dt.to_period("M").astype(str)
day_m = fact.groupby(["ym", "branch_id", "product_id", "transaction_date"]).quantity.sum().reset_index()
agg_m = day_m.groupby(["ym", "branch_id", "product_id"]).quantity.agg(qty_m="sum", ssq=lambda s: (s ** 2).sum()).reset_index()

m = iv.copy()
m["ym"] = m.stock_date.dt.to_period("M").astype(str)
m["days_in_m"] = m.stock_date.dt.day
m = m.merge(pr[["product_id", "category", "minimum_stock"]], on="product_id")
m = m.merge(agg_m, on=["ym", "branch_id", "product_id"], how="left").fillna({"qty_m": 0, "ssq": 0})
m["avg_daily_sales"] = m.qty_m / m.days_in_m
m["std_daily_sales"] = np.sqrt(np.maximum(m.ssq / m.days_in_m - m.avg_daily_sales ** 2, 0))
m["lead_time"] = LEAD_TIME_DAYS
m["safety_stock_m"] = np.ceil(Z * m.std_daily_sales * math.sqrt(LEAD_TIME_DAYS))
m["rop_m"] = np.maximum(np.ceil(m.avg_daily_sales * LEAD_TIME_DAYS + m.safety_stock_m), m.minimum_stock)
m["risk_status"] = np.where((m.ending_stock <= 0) | (m.ending_stock <= m.rop_m), "Kritis",
                   np.where(m.ending_stock <= 1.5 * m.rop_m, "Waspada", "Aman"))

# Feature engineering pada periode t (hanya memakai informasi <= t)
m["stock_to_min_ratio"] = m.ending_stock / np.maximum(m.minimum_stock, 1)
m["days_of_cover"] = np.where(m.avg_daily_sales > 0, m.ending_stock / m.avg_daily_sales, 999.0).clip(0, 999)
m["turnover_ratio"] = m.stock_out / np.maximum(m.initial_stock + m.stock_in, 1)
m["net_flow"] = m.stock_in - m.stock_out

m = m.sort_values(["branch_id", "product_id", "ym"]).reset_index(drop=True)
m["next_risk"] = m.groupby(["branch_id", "product_id"])["risk_status"].shift(-1)

labeled_yms = sorted(m.dropna(subset=["next_risk"]).ym.unique())
assert len(labeled_yms) >= 2, "Minimal dibutuhkan 3 snapshot bulanan (2 transisi berlabel) untuk train/test berbasis waktu."
train_clf = m[m.ym.isin(labeled_yms[:-1])].dropna(subset=["next_risk"]).copy()
test_clf = m[m.ym == labeled_yms[-1]].dropna(subset=["next_risk"]).copy()
score_clf = m[m.ym == m.ym.max()].copy()

base_feats = ["ending_stock", "avg_daily_sales", "lead_time"]
eng_feats = base_feats + ["minimum_stock", "stock_in", "stock_out", "stock_to_min_ratio", "days_of_cover", "turnover_ratio", "net_flow"]

def build_clf_features(df, num_cols, ref_cols=None):
    X = pd.get_dummies(df[num_cols + ["branch_id", "category"]], drop_first=False)
    return X.reindex(columns=ref_cols, fill_value=0) if ref_cols is not None else X

def make_classifiers():
    return {
        "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
        "Random Forest": RandomForestClassifier(n_estimators=200, max_depth=6, min_samples_leaf=3, class_weight="balanced", random_state=42),
        "Gradient Boosting": GradientBoostingClassifier(n_estimators=150, max_depth=3, random_state=42),
    }

clf_rows = []
for feat_set_name, cols_used in [("Base (3 fitur inti)", base_feats), ("Feature Engineering (+7 fitur)", eng_feats)]:
    X_tr = build_clf_features(train_clf, cols_used)
    X_te = build_clf_features(test_clf, cols_used, X_tr.columns)
    for cname, clf in make_classifiers().items():
        clf.fit(X_tr, train_clf["next_risk"])
        pred = clf.predict(X_te)
        rec_k = recall_score(test_clf["next_risk"], pred, labels=["Kritis"], average=None, zero_division=0)[0]
        clf_rows.append({
            "feature_set": feat_set_name,
            "model": cname,
            "accuracy": round(accuracy_score(test_clf["next_risk"], pred), 3),
            "macro_f1": round(f1_score(test_clf["next_risk"], pred, average="macro"), 3),
            "weighted_f1": round(f1_score(test_clf["next_risk"], pred, average="weighted"), 3),
            "recall_kritis": round(float(rec_k), 3),
        })

clf_comp = pd.DataFrame(clf_rows).sort_values(["macro_f1", "accuracy"], ascending=False).reset_index(drop=True)
clf_comp["terbaik"] = clf_comp.index == 0
clf_comp.to_csv(f"{ANALYSIS}/stock_risk_classification_comparison.csv", index=False)
display(clf_comp)

# Latih ulang model terbaik pada seluruh transisi berlabel untuk memprediksi risiko periode berikutnya
best_clf_name = clf_comp.loc[0, "model"]
best_feat_cols = eng_feats if "Engineering" in clf_comp.loc[0, "feature_set"] else base_feats
full_labeled = m.dropna(subset=["next_risk"]).copy()
X_full = build_clf_features(full_labeled, best_feat_cols)
X_cur = build_clf_features(score_clf, best_feat_cols, X_full.columns)
best_clf = make_classifiers()[best_clf_name]
best_clf.fit(X_full, full_labeled["next_risk"])
score_clf["prediksi_risiko_periode_depan"] = best_clf.predict(X_cur)
kritis_idx = list(best_clf.classes_).index("Kritis")
score_clf["prob_kritis_pct"] = (best_clf.predict_proba(X_cur)[:, kritis_idx] * 100).round(1)
score_clf["model_klasifikasi"] = best_clf_name

out = out.merge(
    score_clf[["branch_id", "product_id", "prediksi_risiko_periode_depan", "prob_kritis_pct", "model_klasifikasi"]],
    on=["branch_id", "product_id"],
    how="left",
)
out.to_csv(f"{ANALYSIS}/restock_recommendation.csv", index=False)
print("Model klasifikasi terbaik (unseen test Macro-F1):", best_clf_name)
display(out[out.status_restock.isin(["Habis", "Restock segera"])].head(12))

# %% [markdown]
# ### Visualisasi Dampak *Feature Engineering* & Penyimpanan Model Terlatih
# Untuk memudahkan verifikasi kinerja dan memfasilitasi integrasi ke layanan API (FastAPI/Express), model klasifikasi risiko stok terbaik disimpan ke direktori `models/` bersama metadata fitur, metrik evaluasi, dan contoh kode pemuatan ulang (*model loading & inference check*).

# %%
import json, joblib
sys.path.insert(0, "../src")
import chart_style as cs
cs.rcparams()

# Visualisasi perbandingan Macro-F1 Base vs Feature Engineering
fig, ax = plt.subplots(figsize=(8.5, 4.4))
models_order = ["Gradient Boosting", "Random Forest", "Logistic Regression"]
base_scores = [float(clf_comp[(clf_comp.model == m_) & (clf_comp.feature_set.str.startswith("Base"))]["macro_f1"].iloc[0]) for m_ in models_order]
fe_scores = [float(clf_comp[(clf_comp.model == m_) & (clf_comp.feature_set.str.startswith("Feature"))]["macro_f1"].iloc[0]) for m_ in models_order]
x_pos = np.arange(len(models_order))
w_bar = 0.34
b1 = ax.bar(x_pos - w_bar / 2, base_scores, width=w_bar, color="#94A3B8", label="Base (3 fitur inti)")
b2 = ax.bar(x_pos + w_bar / 2, fe_scores, width=w_bar, color="#004AC6", label="Feature Engineering (+7 fitur)")
ax.set_xticks(x_pos); ax.set_xticklabels(models_order)
ax.set_ylim(0, 0.9); ax.set_ylabel("Macro F1-Score (Unseen Test)")
ax.grid(axis="x", visible=False)
ax.legend(frameon=False, loc="upper right")
for rect in list(b1) + list(b2):
    ax.text(rect.get_x() + rect.get_width() / 2, rect.get_height() + 0.015, f"{rect.get_height():.3f}", ha="center", fontsize=8.5)
cs._akhir(fig, ax, "Dampak Feature Engineering terhadap Klasifikasi Risiko Stok (Unseen Test Sep–Okt 2026)")
fig.savefig(f"{FIG}/perbandingan_model_risiko_stok.png")
plt.show()

# Simpan artefak model klasifikasi terbaik + metadata ke ../models/
MODEL_DIR = "../models"
os.makedirs(MODEL_DIR, exist_ok=True)
model_artifact = {
    "model": best_clf,
    "feature_columns": list(X_full.columns),
    "numeric_features": best_feat_cols,
    "categorical_features": ["branch_id", "category"],
    "classes": list(best_clf.classes_),
    "model_name": best_clf_name,
    "feature_set": clf_comp.loc[0, "feature_set"],
}
joblib.dump(model_artifact, f"{MODEL_DIR}/stock_risk_classifier.joblib", compress=3)
meta_info = {
    "model_name": best_clf_name,
    "feature_set": str(clf_comp.loc[0, "feature_set"]),
    "target": "next_risk (Aman | Waspada | Kritis pada periode t+1)",
    "train_transitions": labeled_yms[:-1],
    "test_transition": labeled_yms[-1],
    "unseen_test_metrics": {
        "accuracy": float(clf_comp.loc[0, "accuracy"]),
        "macro_f1": float(clf_comp.loc[0, "macro_f1"]),
        "weighted_f1": float(clf_comp.loc[0, "weighted_f1"]),
        "recall_kritis": float(clf_comp.loc[0, "recall_kritis"]),
    },
    "forecasting_best_model": best,
    "feature_columns": list(X_full.columns),
    "data_source": "synthetic",
}
with open(f"{MODEL_DIR}/model_metadata.json", "w", encoding="utf-8") as fm:
    json.dump(meta_info, fm, ensure_ascii=False, indent=2)

# Uji muat ulang artefak model untuk memastikan inferensi berfungsi konsisten
loaded_bundle = joblib.load(f"{MODEL_DIR}/stock_risk_classifier.joblib")
sample_pred = loaded_bundle["model"].predict(X_cur[loaded_bundle["feature_columns"]].head(5))
print("Artefak model tersimpan di models/stock_risk_classifier.joblib | uji muat ulang (5 sampel):", list(sample_pred))

# %% [markdown]
# ### Ringkasan Hasil Pemodelan & Keterbatasan
# - **Peramalan Permintaan Mingguan (Regresi):** Dari 4 model yang diuji pada 3 minggu terakhir, **Rata-rata 4 minggu (`ma4`)** unggul (`MAE 11,16`; `WAPE 24,27%`) dibanding *Linear Regression* dan *Random Forest*, lalu digunakan untuk proyeksi 4 minggu ke depan pada `data/analysis/demand_forecast.csv`.
# - **Klasifikasi Risiko Kehabisan Stok (3 Kelas):** Penambahan **7 fitur rekayasa inventaris** (`stock_to_min_ratio`, `days_of_cover`, `turnover_ratio`, `net_flow`, `minimum_stock`, `stock_in`, `stock_out`) meningkatkan **Macro F1** model *Gradient Boosting* dari **0,532** (*Base*) menjadi **0,712** dan **Recall Kritis** dari **0,405** menjadi **0,584** pada periode uji *unseen* (`Sep → Okt`), bebas kebocoran data.
# - **Rekomendasi Restock & Artefak Model:** Daftar prioritas restock (`164` kombinasi cabang–produk berstatus habis/menipis) tersimpan di `data/analysis/restock_recommendation.csv`, sedangkan artefak model terlatih tersedia di `models/stock_risk_classifier.joblib` untuk pemanggilan inferensi di layanan backend.
# - **Keterbatasan:** Dataset masih berlabel `synthetic` sepanjang 10 bulan (9 transisi bulanan berlabel) dengan asumsi *lead time* pemasok 3 hari; performa model akan dikalibrasi ulang setelah data historis primer dari operasional POS terkumpul lebih panjang.

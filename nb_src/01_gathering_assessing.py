# %% [markdown]
# # 01 · Gathering & Assessing Data — Kios Sumber Urip
# **Proyek:** Digitalisasi Pencatatan Transaksi dan Inventaris Multi-Cabang (Tim Capstone `A26-CS188` — Asah 2026)  
# **Tujuan:** Memuat seluruh tabel data mentah (*raw*) hasil pengumpulan awal, memeriksa tipe data, struktur skema, konsistensi nilai, keutuhan relasi antar-tabel (*foreign key*), dan ketepatan rumus bisnis sebelum memasuki tahap pembersihan (*cleaning*).
#
# Tahap ini menjawab kriteria wajib (**Main Quest**) pada alur *Data Wrangling*:
# 1. **Gathering Data:** Mengumpulkan dan menggabungkan 6 tabel operasional bengkel ke lingkungan analisis secara aman tanpa merusak format asli.
# 2. **Assessing Data:** Mengidentifikasi seluruh anomali data (duplikasi, *missing value*, variasi penulisan cabang/kategori, format tanggal campuran, angka berformat teks, hingga *orphan foreign key*) ke dalam laporan terstruktur `data/analysis/assessing_report.csv`.
#
# > ⚠️ **Keterangan Status Data (`synthetic`):**  
# > Karena arsip nota fisik Kios Sumber Urip (78 halaman) belum seluruhnya terdigitalisasi menjadi log transaksi harian, data pada repositori ini merupakan **data simulasi sintetis** yang dibangun mengikuti katalog *pricelist* ban IRC (15 Juni 2026), catatan item buku kas Kios Sumber Urip, 20 layanan jasa servis bengkel, hari tutup operasional, serta aturan diskon yang dikonfirmasi pemilik. Seluruh temuan angka digunakan sebagai validasi teknis *pipeline* sebelum data primer lengkap tersedia.

# %% [markdown]
# ## 0. Persiapan Lingkungan (Lokal & Google Colab)
# Sel di bawah mendukung eksekusi langsung di Jupyter/VS Code lokal maupun Google Colab.  
# Jika dijalankan di **Google Colab**, pastikan folder `Data_Dashboard/` sudah diunggah ke Google Drive agar jalur relatif (`../data/raw`, `../data/analysis`) terbaca otomatis. Pada lingkungan lokal, sel ini cukup memastikan direktori kerja berada pada `notebooks/`.

# %%
import os, sys, glob
if "google.colab" in sys.modules:
    from google.colab import drive
    drive.mount("/content/drive")
    PROJECT_DIR = "/content/drive/MyDrive/Data_Dashboard"   # Ubah jika nama/lokasi folder di Drive berbeda
    if not os.path.isdir(PROJECT_DIR):
        hit = glob.glob("/content/drive/MyDrive/**/Data_Dashboard", recursive=True)
        if not hit:
            hit = glob.glob("/content/drive/MyDrive/**/ds_pipeline_sumber_urip", recursive=True)
        if hit: PROJECT_DIR = hit[0]
    assert os.path.isdir(f"{PROJECT_DIR}/data"), (
        f"Folder proyek tidak ditemukan di {PROJECT_DIR}. Pastikan folder Data_Dashboard berada di Google Drive.")
    os.chdir(f"{PROJECT_DIR}/notebooks")
print("Folder kerja:", os.getcwd())

# %%
import os, re, warnings
import numpy as np
import pandas as pd
warnings.filterwarnings("ignore")
pd.set_option("display.max_columns", 50); pd.set_option("display.width", 170); pd.set_option("display.max_colwidth", 60)
RAW, CLEAN, ANALYSIS = "../data/raw", "../data/clean", "../data/analysis"
os.makedirs(ANALYSIS, exist_ok=True)
try:
    display
except NameError:
    display = print

# %% [markdown]
# ## 1. Gathering Data (Pengumpulan 6 Tabel Operasional)
# Sistem pencatatan Kios Sumber Urip dimodelkan menjadi 6 tabel relasional utama:
# - `branches`: Master 3 gerai cabang di Karangasem (`BR01` Padang Kerta, `BR02` Jalan Nenas, `BR03` Paye).
# - `products`: Katalog suku cadang fisik & layanan `Jasa servis` lengkap dengan kategori, harga jual daftar, batas diskon, dan stok minimum.
# - `customers`: Segmen pelanggan (`umum`, `rekanan`, `keluarga`, `pemerintah`) beserta persentase komisi rekanan (`partner_fee_pct`).
# - `transactions`: Header transaksi harian (omzet kotor, diskon, omzet bersih, total modal, biaya rekanan, laba kotor).
# - `transaction_details`: Rincian item per nota transaksi (`product_id`, kuantitas, harga satuan, diskon item, subtotal).
# - `inventory`: Catatan saldo stok bulanan per cabang dan SKU fisik (`initial_stock`, `stock_in`, `stock_out`, `ending_stock`).
#
# Seluruh kolom dimuat sebagai **`dtype=str` (teks)** terlebih dahulu agar angka berformat titik ribuan Indonesia (contoh `"192.000"`) atau tanggal berformat lokal tidak salah ditafsirkan otomatis oleh Pandas sebelum diaudit.

# %%
tables = ["branches", "products", "customers", "transactions", "transaction_details", "inventory"]
# PENTING: semua kolom dibaca sebagai TEKS (dtype=str) supaya pandas tidak mengubah nilai diam-diam.
# Contoh jebakan: harga "192.000" (format Indonesia) akan terbaca sebagai 192.0 jika dibiarkan otomatis.
raw = {t: pd.read_csv(f"{RAW}/{t}_raw.csv", dtype=str) for t in tables}
for t, df in raw.items():
    print(f"{t:22s} -> {df.shape[0]:>5} baris x {df.shape[1]:>2} kolom")

# %%
display(raw["transactions"].head(5))

# %%
display(raw["transaction_details"].head(5))

# %% [markdown]
# ## 2. Assessing Data
# Kita memeriksa: (a) struktur & tipe data, (b) nilai kosong, (c) duplikat, (d) format tidak seragam,
# (e) label tidak konsisten, (f) outlier / kesalahan ketik, (g) relasi antar tabel (foreign key), (h) kesesuaian rumus.
# Setiap temuan dicatat ke tabel `findings`.

# %%
findings = []
def add(tabel, kolom, masalah, jumlah, rencana):
    jumlah = int(jumlah)
    if jumlah > 0:
        findings.append(dict(tabel=tabel, kolom=kolom, masalah=masalah, jumlah_baris=jumlah, rencana_penanganan=rencana))
num = lambda s: pd.to_numeric(s, errors="coerce")

def date_fmt(s):
    s = str(s).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s): return "YYYY-MM-DD"
    if re.fullmatch(r"\d{2}/\d{2}/\d{4}", s): return "DD/MM/YYYY"
    if re.fullmatch(r"\d{2}-[A-Za-z]{3}-\d{4}", s): return "DD-Mon-YYYY"
    return "tidak dikenali"

# %% [markdown]
# ### 2a. Tabel `transactions`

# %%
tr = raw["transactions"]
print("Tipe data:"); display(tr.dtypes.to_frame("dtype").T)
print("Nilai kosong per kolom:"); display(tr.isna().sum()[lambda s: s > 0])
print("Baris duplikat persis:", tr.duplicated().sum(), "| transaction_id duplikat:", tr.transaction_id.duplicated().sum())

# %%
print("Format tanggal:"); display(tr.transaction_date.map(date_fmt).value_counts())
print("Variasi penulisan cabang (%d variasi):" % tr.branch.nunique()); display(tr.branch.value_counts())

# %%
print("customer_type:"); display(tr.customer_type.value_counts(dropna=False))
print("transaction_type:"); display(tr.transaction_type.value_counts(dropna=False))

# %%
# Kolom angka yang seharusnya numerik tetapi terbaca sebagai teks
for c in ["total_items", "gross_amount", "discount_amount", "net_amount"]:
    n_text = (tr[c].notna() & num(tr[c]).isna()).sum()
    print(f"{c:16s} dtype={str(tr[c].dtype):8s} teks non-angka={n_text}")
    add("transactions", c, "angka tersimpan sebagai teks (mis. 'Rp 1.234.000', '3 item')", n_text, "ubah ke numerik dengan parser (hapus 'Rp', titik ribuan, satuan)")

# Pemeriksaan silang: gross_amount - net_amount harus sama dengan discount_amount
g, n, d = num(tr.gross_amount), num(tr.net_amount), num(tr.discount_amount)
ok = g.notna() & n.notna() & d.notna()
mismatch = ok & ((g - n) != d)
print("Baris dengan gross - net != discount:", mismatch.sum())
display(tr.loc[mismatch, ["transaction_id", "gross_amount", "discount_amount", "net_amount"]].head())

# %%
add("transactions", "(seluruh baris)", "baris duplikat persis", tr.duplicated().sum(), "hapus duplikat (pertahankan 1)")
add("transactions", "transaction_date", "format tanggal campur (YYYY-MM-DD, DD/MM/YYYY, DD-Mon-YYYY)", (tr.transaction_date.map(date_fmt) != "YYYY-MM-DD").sum(), "parse semua format menjadi tanggal baku YYYY-MM-DD")
add("transactions", "branch", "nama cabang tidak konsisten (%d variasi untuk 3 cabang)" % tr.branch.nunique(), len(tr), "petakan ke branch_id (BR01/BR02/BR03)")
add("transactions", "customer_type", "variasi penulisan jenis pelanggan", len(tr), "normalisasi ke umum/rekanan/keluarga/pemerintah")
add("transactions", "customer_type", "nilai kosong", tr.customer_type.isna().sum(), "isi dari tabel pelanggan berdasarkan customer_id")
add("transactions", "transaction_type", "variasi penulisan jenis transaksi", len(tr), "normalisasi ke retail/rekanan/pemerintah_inaproc")
add("transactions", "discount_amount", "nilai kosong", tr.discount_amount.isna().sum(), "hitung ulang dari jumlah diskon detail transaksi")
add("transactions", "gross_amount", "tidak konsisten dengan net_amount + discount_amount (dugaan salah ketik/outlier)", mismatch.sum(), "hitung ulang dari qty x harga satuan detail transaksi")

# %% [markdown]
# ### 2b. Tabel `transaction_details`

# %%
dt, pr = raw["transaction_details"], raw["products"]
print("Nilai kosong:"); display(dt.isna().sum()[lambda s: s > 0])
print("Baris duplikat persis:", dt.duplicated().sum(), "| detail_id duplikat:", dt.detail_id.duplicated().sum())
q = num(dt.quantity)
print("quantity teks non-angka:", (dt.quantity.notna() & q.isna()).sum(), "| quantity negatif:", (q < 0).sum())
display(dt.loc[q.isna() | (q < 0), ["detail_id", "quantity", "unit_price", "discount", "subtotal"]].head(8))

# %%
# Harga satuan vs harga jual di master produk
master_price = num(pr.drop_duplicates("product_id").set_index("product_id").selling_price.astype(str).str.replace(".", "", regex=False))
chk = dt.assign(master=dt.product_id.map(master_price), up=num(dt.unit_price))
bad_price = chk.master.notna() & (chk.up != chk.master)
print("unit_price != harga master:", bad_price.sum(), "| rasio unit_price/master pada baris tsb:", sorted((chk.up / chk.master)[bad_price].round(2).unique()))

# %%
orphan = ~dt.transaction_id.isin(tr.transaction_id)
print("Foreign key yatim (transaction_id tidak ada di transactions):", orphan.sum())
display(dt.loc[orphan, ["detail_id", "transaction_id", "product_id"]].head())
print("product_id kosong:", dt.product_id.isna().sum(), "| product_id tidak ada di master:", (dt.product_id.notna() & ~dt.product_id.isin(pr.product_id)).sum())

# %%
add("transaction_details", "(seluruh baris)", "baris duplikat persis", dt.duplicated().sum(), "hapus duplikat")
add("transaction_details", "quantity", "angka tersimpan sebagai teks ('2 pcs', '3x')", (dt.quantity.notna() & q.isna()).sum(), "parser angka")
add("transaction_details", "quantity", "bernilai negatif", (q < 0).sum(), "periksa dengan subtotal; jika subtotal positif, ubah ke nilai mutlak")
add("transaction_details", "unit_price", "berbeda dari harga jual master (rasio 10x, dugaan salah ketik)", bad_price.sum(), "ganti dengan harga jual master produk")
add("transaction_details", "subtotal", "nilai kosong", dt.subtotal.isna().sum(), "hitung ulang: qty x harga - diskon")
add("transaction_details", "product_id", "nilai kosong", dt.product_id.isna().sum(), "pulihkan dari product_name_input (pencocokan nama + harga)")
add("transaction_details", "transaction_id", "foreign key yatim", orphan.sum(), "rekonsiliasi dengan baris tetangga (detail_id berurutan) dan total transaksi")

# %% [markdown]
# ### 2c. Tabel `products`

# %%
print("Kategori (%d variasi):" % pr.category.nunique()); display(pr.category.value_counts())
print("Nilai kosong:"); display(pr.isna().sum()[lambda s: s > 0])
dupid = pr.product_id.str.endswith("-DUP")
print("product_id berakhiran '-DUP':", dupid.sum()); display(pr[dupid][["product_id", "product_name", "selling_price"]].head())
sp_text = pr.selling_price.astype(str).str.fullmatch(r"\d{1,3}(\.\d{3})+")   # contoh "192.000" (titik = pemisah ribuan)
dp_text = pr.discount_percentage.astype(str).str.contains("%")
name_issue = pr.product_name.str.contains(r"\s{2,}|^\s|\s$", regex=True) | (pr.product_name == pr.product_name.str.upper()) | (pr.product_name == pr.product_name.str.lower())
print("selling_price teks:", sp_text.sum(), "| discount_percentage teks '%':", dp_text.sum(), "| nama bermasalah (spasi/kapital):", name_issue.sum())

# %%
add("products", "category", "variasi penulisan kategori (%d variasi untuk 9 kategori)" % pr.category.nunique(), len(pr), "normalisasi ke 9 kategori baku")
add("products", "product_id", "near-duplicate produk (id berakhiran -DUP)", dupid.sum(), "hapus baris -DUP setelah dibandingkan dengan produk asli")
add("products", "brand", "nilai kosong", pr.brand.isna().sum(), "pulihkan dari nama produk / daftar merek")
add("products", "cost_price", "nilai kosong", pr.cost_price.isna().sum(), "pulihkan dari cost_subtotal / quantity pada detail transaksi")
add("products", "selling_price", "tersimpan sebagai teks dengan titik ribuan", sp_text.sum(), "parser angka")
add("products", "discount_percentage", "tersimpan sebagai teks ('12%')", dp_text.sum(), "parser angka")
add("products", "product_name", "spasi ganda / huruf besar-kecil / typo", name_issue.sum(), "rapikan spasi, kapitalisasi, koreksi token")

# %% [markdown]
# ### 2d. Tabel `inventory`

# %%
iv = raw["inventory"]
print("Nilai kosong:"); display(iv.isna().sum()[lambda s: s > 0])
print("Baris duplikat persis:", iv.duplicated().sum())
print("Format tanggal:"); display(iv.stock_date.dropna().map(date_fmt).value_counts())
si_text = iv.stock_in.notna() & num(iv.stock_in).isna()
so_neg = num(iv.stock_out) < 0
ending_bad = num(iv.ending_stock) != (num(iv.initial_stock) + num(iv.stock_in).fillna(0) - num(iv.stock_out))
print("stock_in teks:", si_text.sum(), "| stock_out negatif:", so_neg.sum(), "| ending_stock != initial+in-out:", ending_bad.sum())

# %%
add("inventory", "(seluruh baris)", "baris duplikat persis", iv.duplicated().sum(), "hapus duplikat")
add("inventory", "stock_date", "nilai kosong", iv.stock_date.isna().sum(), "isi dari inventory_id (yyyymm) menjadi akhir bulan")
add("inventory", "stock_date", "format tanggal campur", (iv.stock_date.dropna().map(date_fmt) != "YYYY-MM-DD").sum(), "parser tanggal")
add("inventory", "stock_in", "tersimpan sebagai teks ('-' untuk nol)", si_text.sum(), "ubah '-' menjadi 0")
add("inventory", "stock_out", "bernilai negatif", so_neg.sum(), "hitung ulang dari jumlah quantity detail transaksi")
add("inventory", "ending_stock", "tidak sesuai rumus initial + in - out", ending_bad.sum(), "hitung ulang dengan rumus")

# %% [markdown]
# ### 2e. Tabel `customers`

# %%
cu = raw["customers"]
print(cu.isna().sum()[lambda s: s > 0]); print("id berakhiran huruf (near-duplicate):", cu.customer_id.str.contains(r"[A-Z]$").sum())
display(cu[cu.customer_id.str.contains(r"[A-Z]$")])
add("customers", "customer_id", "near-duplicate pelanggan (id berakhiran huruf)", cu.customer_id.str.contains(r"[A-Z]$").sum(), "gabungkan ke id asli")
add("customers", "customer_type", "nilai kosong", cu.customer_type.isna().sum(), "isi dari jenis pelanggan pada transaksi")
add("customers", "customer_name", "variasi penulisan nama", len(cu), "rapikan spasi dan kapitalisasi")

# %% [markdown]
# ## 3. Laporan Assessing
# Tabel berikut adalah ringkasan seluruh temuan dan rencana penanganan. Ini yang menjadi dasar notebook `02_cleaning`.

# %%
report = pd.DataFrame(findings)
report.insert(0, "no", range(1, len(report) + 1))
report.to_csv(f"{ANALYSIS}/assessing_report.csv", index=False)
print(f"{len(report)} jenis masalah data ditemukan.")
display(report)

# %% [markdown]
# ### Ringkasan Kesimpulan Tahap Assessing
# Hasil audit di atas membuktikan bahwa **data mentah belum layak langsung dipakai untuk analisis bisnis, pelatihan model AI, maupun impor ke basis data aplikasi** karena:
# 1. Terdapat **duplikasi baris** pada `transactions`, `transaction_details`, dan `inventory`, serta *near-duplicate* berkode `-DUP` / akhiran huruf pada master `products` dan `customers`.
# 2. Penulisan **format tanggal dan angka tidak seragam** (`YYYY-MM-DD`, `DD/MM/YYYY`, `DD-Mon-YYYY`; nilai uang dengan `"Rp"`/`"."` dan jumlah dengan `"pcs"`/`"-"`) sehingga gagal diproses secara numerik langsung.
# 3. Ditemukan **variasi penamaan cabang (19 varian untuk 3 cabang) dan kategori**, serta **nilai kosong** pada kolom kunci (`customer_type`, `discount_amount`, `cost_price`, `product_id`, `brand`, `stock_date`).
# 4. Ditemukan **anomali integritas & relasi**: harga satuan melenceng 10× dari harga master, kuantitas bertanda negatif padahal subtotal positif, *foreign key yatim* pada `transaction_details`, serta saldo akhir `inventory` yang tidak konsisten dengan `initial + in - out`.
#
# Seluruh temuan pada `assessing_report.csv` di atas diproses secara deterministik dan terdokumentasi di notebook **`02_cleaning.ipynb`**.

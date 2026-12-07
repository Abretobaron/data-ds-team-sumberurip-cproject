# Pipeline Data Science — Kios Sumber Urip (Asah 2026 Capstone)

Repositori ini berisi **seluruh alur kerja Data Science untuk UMKM Bengkel & Toko Suku Cadang Kios Sumber Urip** dari data mentah hingga siap digunakan oleh tim **Full-Stack (FS)** dan **Gen AI / AI Engineer (AE)**:

`gathering → assessing → cleaning (27 validasi) → EDA (6 pertanyaan bisnis) → modeling prediksi & risiko stok → dashboard Streamlit → serah terima (for_fullstack & for_genai)`.

> **Status Data:** seluruh data transaksi dan inventori di paket ini berlabel **`data_source = synthetic`** (simulasi yang disusun mengikuti pola buku transaksi fisik, daftar harga IRC, dan variasi layanan Bengkel Sumber Urip periode **Jan–Okt 2026**). Jangan gunakan angka sintetis ini sebagai laporan operasional nyata sebelum diganti dengan seluruh entri primer terdigitalisasi dari pemilik.

---

## 1. Permasalahan UMKM & Peran Data dalam Solusi
- **Masalah UMKM (Kios Sumber Urip):** bengkel memiliki 3 cabang (`BR01` Padang Kerta, `BR02` Jalan Nenas, `BR03` Paye) dengan ratusan item suku cadang serta layanan servis, tetapi pencatatan masih berbasis buku fisik sehingga penulisan nama barang, cabang, dan kategori tidak seragam; belum ada pemantauan laba bersih setelah diskon dan *fee* rekanan per cabang; serta pemilik kesulitan memantau stok menipis dan memprediksi kebutuhan *restock*.
- **Peran Data Science dalam Solusi Tim:**
  1. **Membakukan & membersihkan data master dan transaksi** (penyeragaman 9 kategori termasuk `Jasa servis`, validasi matematika harga/diskon/laba/stok, dan pemisahan harga modal khusus peran pemilik).
  2. **Menyediakan wawasan bisnis dan rekomendasi keputusan** untuk pemilik berupa analisis omzet, margin, perilaku diskon, *fast/slow-moving*, titik pesan ulang (*Reorder Point* / ROP), prediksi permintaan mingguan, dan prediksi risiko stok periode berikutnya.
  3. **Menyediakan *seed dataset* & endpoint JSON pra-hitung bagi tim Full-Stack** serta **basis pengetahuan RAG, kamus alias produk/cabang, dan dataset intent berlabel dengan *split* anti-kebocoran bagi tim Gen AI / AE**.

---

## 2. Pertanyaan Bisnis yang Dijawab (Notebook `03_eda_analisis`)
1. Bagaimana tren **omzet kotor, omzet bersih, laba kotor, dan margin** selama 10 bulan serta kontribusi masing-masing cabang?
2. Kategori dan produk/jasa apa yang menyumbang **omzet terbesar** dan tergolong ***fast-moving* vs *slow-moving***?
3. Bagaimana efektivitas **diskon terhadap margin** per kategori dan jenis pelanggan (`umum`, `rekanan`, `keluarga`, `pemerintah`), termasuk pelanggaran batas diskon standar?
4. Produk apa saja di setiap cabang yang status stoknya **Habis / Restock segera / Waspada**?
5. Bagaimana **pola hari transaksi** dan **komposisi segmen pelanggan** (termasuk beban *fee* bengkel rekanan)?
6. Bagaimana kualitas keseimbangan kelas, kesiapan entitas, serta akurasi model prediksi yang disiapkan untuk aplikasi?

---

## 3. Cakupan Dataset Final & Hasil Utama

| Aspek | Ringkasan Hasil Terverifikasi | Sumber Output |
|---|---|---|
| **Periode Data** | **10 bulan penuh** (`2026-01-02` s.d. `2026-10-31`, hari tutup Jan–Mar = `0` transaksi) | `data/clean/transactions.csv` |
| **Katalog Produk & Jasa** | **446 item** (**426 SKU fisik** + **20 item `Jasa servis`** `SRV-0001`–`SRV-0020`), **9 kategori baku**, `0` item tanpa penjualan | `data/clean/products.csv` |
| **Volume Transaksi** | **8.569** transaksi bersih · **17.709** baris detail · **12.780** baris inventori (10 bulan × 426 SKU × 3 cabang) | `data/clean/*.csv` |
| **KPI Agregat 10 Bulan** | **38.376** unit terjual · Omzet kotor **Rp 6.395.488.500** · Omzet bersih **Rp 5.967.160.545** · Laba kotor **Rp 1.056.454.045** (margin **17,7%**) | `handoff/for_fullstack/dashboard_data/dashboard_summary.json` |
| **Klasifikasi Risiko Stok (3 Kelas)** | Model terbaik: **Gradient Boosting (+7 fitur rekayasa)** — Accuracy **0,752**, Macro F1 **0,712**, Weighted F1 **0,750**, Recall Kritis **0,584** (naik dari Base Accuracy `0,615`, Macro F1 `0,532`; uji *unseen* `Sep → Okt`) | `data/analysis/stock_risk_classification_comparison.csv` |
| **Prediksi Permintaan Mingguan** | Model terbaik: **Rata-rata 4 minggu** (dibandingkan dengan Linear Regression, Random Forest, dan Naive) — MAE **11,16** unit, RMSE **18,85**, WAPE **24,27%** | `data/analysis/model_comparison.csv` |
| **Paket Gen AI / AE** | **2.878** kalimat berlabel **4 intent** (`tanya_harga`, `tanya_diskon`, `cek_stok`, `lainnya` + `domain = out_of_domain`), **1.892** alias produk mencakup seluruh **446 `product_id`**, **446** dokumen RAG | `handoff/for_genai/` |
| **Validasi & Uji Sistem** | **27/27 pemeriksaan lolos** (`validate_dataset.py`) · **LOLOS** uji dashboard 3 mode (`smoke_test_dashboard.py`) | `src/validate_dataset.py`, `tools/smoke_test_dashboard.py` |

### Keterbatasan yang Perlu Diketahui
- Data transaksi masih **sintetis** (berbasis referensi buku fisik & daftar harga IRC); kesimpulan bisnis final menunggu digitalisasi penuh data primer.
- *Lead time* pemasok diasumsikan **3 hari** dan *safety stock* **7 hari** untuk perhitungan *Reorder Point* (ROP), serta harga modal bersifat estimasi untuk simulasi margin sebelum dikonfirmasi pemilik.
- Pada data bawaan bulan Juni masih terdapat masing-masing `5` (`2026-06-17`) dan `7` (`2026-06-27`) transaksi, sedangkan hari tutup Jan–Mar (`2026-01-01`, `2026-02-07`, `2026-03-18`, `2026-03-19`) sudah `0` transaksi.
- `52` item tercatat di `data/analysis/produk_perlu_cek_manual.csv` sebagai daftar tinjauan QC opsional (penamaan/merek), bukan error integritas data.

---

## 4. Dashboard Streamlit (Online & Lokal)
- **URL Deploy (Streamlit Community Cloud):** https://sumber-urip-umkm-dashboard.streamlit.app/
- Halaman utama (`app.py`) menampilkan ringkasan visual HTML (`assets/dashboard_sumber_urip.html`) dan tautan ke halaman eksplorasi interaktif (`pages/1_Eksplorasi_Interaktif.py`) dengan filter tanggal/cabang/kategori/pelanggan, unggah CSV tervalidasi, unduh rekomendasi restock, serta opsi koneksi PostgreSQL (`DATABASE_URL`).
- Panduan lengkap deploy, penyematan *iframe* untuk web FS, dan pengujian dashboard ada di [`dashboard/README_DASHBOARD.md`](dashboard/README_DASHBOARD.md).

> **Keamanan Harga Modal:** file `handoff/for_fullstack/seed/product_costs_OWNER_ONLY.csv` memuat harga modal (saat ini masih nilai simulasi). Saat mengganti ke data operasional nyata pemilik, **wajib** gunakan repositori **Private** dan pastikan akses `product_costs_OWNER_ONLY.csv` dibatasi hanya untuk peran pemilik.

---

## 5. Struktur Repositori
```text
Data_Dashboard/
├── README.md                        Dokumentasi utama DS & panduan serah terima
├── requirements.txt                 Dependensi minimum untuk dashboard Streamlit Cloud
├── requirements-notebook.txt        Dependensi lengkap untuk notebook & pipeline lokal
├── run_pipeline.py                  Menjalankan notebook 01–05 secara berurutan via Python
├── app.py                           Router utama Streamlit (st.navigation: Dashboard Utama & Eksplorasi Interaktif)
├── pages/
│   ├── 0_Ringkasan_Utama.py         Halaman Dashboard Utama (visual HTML ringkasan eksekutif)
│   └── 1_Eksplorasi_Interaktif.py   Dashboard interaktif 6 tab (bawaan, unggah CSV, PostgreSQL live)
├── dashboard/
│   └── README_DASHBOARD.md          Panduan jalankan lokal, deploy, embed iframe, dan smoke test
├── assets/
│   └── dashboard_sumber_urip.html   Ringkasan visual statis/interaktif hasil pipeline
├── data/
│   ├── raw/                         Data mentah (kotor)                         ← INPUT
│   ├── clean/                       Data bersih hasil notebook 02               ← OUTPUT
│   ├── analysis/                    Tabel analisis, metrik model, grafik .png   ← OUTPUT
│   └── reference/                   Pricelist ban IRC (transkripsi foto)
├── nb_src/                          Sumber notebook format percent (.py)
├── notebooks/                       Notebook Jupyter 01–05 (.ipynb) hasil build_notebooks.py
├── src/
│   ├── validate_dataset.py          27 pemeriksaan integritas skema, FK, matematika, dan periode
│   ├── chart_style.py               Standar visualisasi matplotlib (palet Cobalt/Amber/Emerald FS)
│   └── ui_theme.py                  Tema Hybrid Streamlit (Sidebar Dark Slate #0F172A + Workspace Terang)
├── tools/
│   ├── extend_raw_data.py           Generator data mentah 10 bulan + 36 SKU buku + 20 Jasa servis
│   ├── build_notebooks.py           Kompilasi nb_src/*.py → notebooks/*.ipynb
│   ├── build_dashboard_html.py      Menghasilkan assets/dashboard_sumber_urip.html dari data/analysis/
│   ├── smoke_test_dashboard.py      Uji otomatis dashboard mode default, upload_ok, upload_bad
│   ├── make_docx_data.py            Menyiapkan ringkasan JSON untuk dokumen .docx
│   └── build_docx.js                Menghasilkan dokumentasi Word di docs/
├── handoff/
│   ├── HANDOFF_MANIFEST.csv         Daftar seluruh 36 file serah terima (27 FS + 9 Gen AI)
│   ├── DATA_DICTIONARY_ALL.csv      Kamus data lengkap kolom seluruh file handoff
│   ├── for_fullstack/               PAKET Tim Full-Stack (seed/, dashboard_data/, KONTRAK_*.md)
│   └── for_genai/                   PAKET Tim Gen AI / AE (intent, alias, RAG, aturan, KONTRAK_*.md)
├── verification/                    Skrip cek kunci jawaban lokal (opsional; _kunci_jawaban di-.gitignore)
└── docs/                            Dokumen laporan Word (.docx)
```

---

## 6. Langkah Menjalankan Pipeline Secara Runtut

### Persiapan Lingkungan
```bash
pip install -r requirements-notebook.txt
```

### Opsi A — Menjalankan Seluruh Pipeline via Python (Disarankan untuk Reproduksibilitas)
Jalankan dari folder `Data_Dashboard/`:
```bash
# 1. (Opsional) Bangkitkan ulang data mentah 10 bulan + 36 SKU buku + 20 Jasa servis
python tools/extend_raw_data.py

# 2. (Opsional jika nb_src/*.py diubah) Kompilasi ulang file .ipynb
python tools/build_notebooks.py

# 3. Jalankan seluruh notebook 01 -> 05 secara berurutan
python run_pipeline.py

# 4. Validasi ketat data bersih (harus 27/27 lolos)
python src/validate_dataset.py data/clean

# 5. Uji logika dashboard di semua mode (default, upload_ok, upload_bad)
python tools/smoke_test_dashboard.py

# 6. Jalankan dashboard Streamlit secara lokal
streamlit run app.py
```
*(Untuk menguji mode unggah pada `smoke_test_dashboard.py` di PowerShell: `$env:SMOKE_MODE='upload_ok'; python tools/smoke_test_dashboard.py` dan `$env:SMOKE_MODE='upload_bad'; python tools/smoke_test_dashboard.py`. Skrip `verification/verify_against_ground_truth.py` bersifat opsional untuk latihan internal dan hanya berjalan jika folder `_kunci_jawaban/` tersedia secara lokal.)*

### Opsi B — Menjalankan via Jupyter / Google Colab
Buka folder `notebooks/` lalu jalankan **berurutan** dari `01` hingga `05`:

| Urutan | Notebook | Tugas Utama | Output Utama |
|---|---|---|---|
| 01 | `01_gathering_assessing.ipynb` | Memuat 6 tabel mentah, audit tipe data, format tanggal, inkonsistensi & missing value | `data/analysis/assessing_report.csv` |
| 02 | `02_cleaning.ipynb` | Standarisasi cabang, kategori (9 baku), harga, stok kontinu, log perbaikan, validasi 27 cek | `data/clean/*.csv`, `data/analysis/cleaning_log.csv` |
| 03 | `03_eda_analisis.ipynb` | Menjawab 6 pertanyaan bisnis, KPI, margin, diskon, stok, dan mengekspor grafik | Tabel KPI/analisis & `data/analysis/figures/*.png` |
| 04 | `04_prediksi_permintaan_restock.ipynb` | *Time-split* anti-kebocoran, *feature engineering*, komparasi 4 model regresi & 3 model klasifikasi risiko stok, ROP | `demand_forecast.csv`, `stock_risk_classification_comparison.csv`, `restock_recommendation.csv` |
| 05 | `05_serah_terima_fs_genai.ipynb` | Membentuk paket serah terima FS & Gen AI, kamus data, manifest, kontrak, dan memperbarui HTML dashboard | `handoff/for_fullstack/`, `handoff/for_genai/`, `assets/dashboard_sumber_urip.html` |

---

## 7. Serah Terima ke Tim Full-Stack & Gen AI
- **Tim Full-Stack (FS):** gunakan folder `handoff/for_fullstack/` dan ikuti [`KONTRAK_DATA_DS_KE_FULLSTACK.md`](handoff/for_fullstack/KONTRAK_DATA_DS_KE_FULLSTACK.md) (urutan impor tabel DB di `seed/`, proteksi `product_costs_OWNER_ONLY.csv`, serta JSON/CSV di `dashboard_data/`).
- **Tim Gen AI (AE):** gunakan folder `handoff/for_genai/` dan ikuti [`KONTRAK_DATA_DS_KE_GENAI.md`](handoff/for_genai/KONTRAK_DATA_DS_KE_GENAI.md) (gunakan kolom `split` apa adanya tanpa diacak ulang, latih model klasifikasi 4 intent dengan `test` *unseen template*, manfaatkan `product_alias_dictionary.csv` dan `knowledge_base_products.csv` untuk RAG, serta ambil stok/harga aktual melalui API backend).
- **Referensi Skema Bersama:** [`handoff/HANDOFF_MANIFEST.csv`](handoff/HANDOFF_MANIFEST.csv) (36 file) dan [`handoff/DATA_DICTIONARY_ALL.csv`](handoff/DATA_DICTIONARY_ALL.csv).

---

## 8. Pembaruan ke Data Primer Pemilik (Langkah Mendatang)
1. Digitalkan buku kas/nota Sumber Urip ke 6 tabel mentah dengan skema kolom sesuai `data/raw/*_raw.csv` (`branches`, `products`, `customers`, `inventory`, `transactions`, `transaction_details`).
2. Ganti/hapus penanda `data_source = synthetic` pada data primer nyata dan **anonimkan** identitas pelanggan umum bila tidak memiliki izin.
3. Sesuaikan pemetaan varian penulisan buku di `nb_src/02_cleaning.py` (lalu jalankan `python tools/build_notebooks.py`), perbarui asumsi *lead time* pemasok di `nb_src/04_prediksi_permintaan_restock.py` sesuai konfirmasi pemilik, dan jalankan ulang `python run_pipeline.py`.
4. Pastikan `python src/validate_dataset.py data/clean` kembali lolos **27/27** sebelum paket `handoff/` diperbarui untuk FS & AE.

---

## 9. Ringkasan Pemenuhan Worksheet Capstone (Data Science)

| Tahap Worksheet | Kriteria Penilaian | Bukti Implementasi |
|---|---|---|
| **Main Quest** | Identifikasi masalah UMKM & peran data | Bagian 1 README ini & pendahuluan `01_gathering_assessing` |
| **Main Quest** | Perumusan pertanyaan bisnis & analisis terjawab | 6 pertanyaan bisnis di `03_eda_analisis` & Bagian 2–3 README |
| **Main Quest** | Seluruh tahapan *data wrangling* | `01_gathering_assessing` + `02_cleaning` (`cleaning_log.csv`) |
| **Main Quest** | Temuan, rekomendasi, & format siap pakai tim lain | `03`–`05`, folder `handoff/for_fullstack/`, `handoff/for_genai/`, kontrak & kamus data |
| **Main Quest** | Pemeriksaan ketepatan data & hasil akhir | `src/validate_dataset.py` (**27/27 lolos**), `assert` konsistensi di `03`, `smoke_test_dashboard.py` |
| **Side Quest: Dashboard** | Dasbor interaktif, KPI, filter, unggah CSV / koneksi DB, sumber data & keterbatasan | `app.py`, `pages/1_Eksplorasi_Interaktif.py`, `dashboard/README_DASHBOARD.md` |
| **Side Quest: Data Model AI** | Kesepakatan format Gen AI, pelabelan sintetis + keterbatasan, *feature/alias engineering*, kamus data, *split* anti-kebocoran | `for_genai/` (`intent_dataset.csv`, `product_alias_dictionary.csv`, `knowledge_base_products.csv`), `DATA_DICTIONARY_ALL.csv`, `KONTRAK_DATA_DS_KE_GENAI.md` |
| **Side Quest: Model Prediksi** | Regresi/forecasting & klasifikasi, *feature engineering* (+7 fitur vs baseline), *time-split* tanpa kebocoran, perbandingan model & keterbatasan | `04_prediksi_permintaan_restock` (`stock_risk_classification_comparison.csv`, `model_comparison.csv`, `restock_recommendation.csv`) |

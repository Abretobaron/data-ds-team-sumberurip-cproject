# Pipeline Data Science & Dashboard — Kios Sumber Urip
**Tim Capstone:** `A26-CS188` | **Program:** Asah 2026 led by Dicoding supported by GoTo  
**Mitra UMKM:** Kios Sumber Urip (Kabupaten Karangasem, Bali — 3 Cabang: Padang Kerta `BR01`, Jalan Nenas `BR02`, Paye `BR03`)  
**Dashboard Live:** https://sumber-urip-umkm-dashboard.streamlit.app/

Repositori ini memuat keseluruhan alur kerja jalur **Data Science Specialist** pada sistem **Smart Workshop POS & Multi-Branch Inventory** untuk Kios Sumber Urip, mulai dari pengumpulan data mentah (*gathering*), audit kualitas data (*assessing*), pembersihan dan validasi 27 integritas (*cleaning*), analisis data eksploratif (*EDA*), pemodelan prediksi permintaan dan klasifikasi risiko stok, hingga pembangunan dasbor analitik **Streamlit** serta pengemasan 36 berkas serah terima lintas divisi (**Full-Stack** dan **Gen AI / AE**).

> **Transparansi Sumber Data (`data_source = synthetic`):**  
> Dikarenakan arsip buku transaksi fisik Kios Sumber Urip (78 halaman) belum seluruhnya terdigitalisasi menjadi log harian, seluruh data transaksi dan inventori di repositori ini menggunakan **data simulasi sintetis** periode **10 bulan penuh (2 Januari–31 Oktober 2026)**. Data dikalibrasi secara langsung mengikuti *pricelist* resmi ban IRC (15 Juni 2026), daftar suku cadang buku fisik Kios Sumber Urip, 20 layanan jasa servis bengkel, aturan diskon pemilik, serta hari tutup operasional. Seluruh keluaran tetap mempertahankan penanda `data_source = synthetic` agar tidak diklaim sebagai laporan keuangan operasional nyata sebelum digantikan oleh data primer bengkel.

---

## 1. Tim Pengembang (`A26-CS188`)
| Nama & ID Peserta | Jalur Pembelajaran | Tanggung Jawab dalam Solusi Terpadu |
|---|---|---|
| **I Gusti Ngurah Abre Pramana** (`ds014b6y0751`) | Data Science Specialist | Perluasan dataset 10 bulan & 20 layanan `Jasa servis`, EDA 6 pertanyaan bisnis, pemodelan *forecasting*, klasifikasi risiko stok 3 kelas (+7 fitur), dasbor Streamlit & deployment cloud, serta dokumentasi repositori |
| **Putu Ayu Dinda Pramiswari** (`ds014b6x1449`) | Data Science Specialist | Transkripsi *pricelist* ban IRC & aturan diskon pemilik, perancangan *wrangling* awal (`01`–`02`), 27 pemeriksaan integritas (`validate_dataset.py`), kamus data, dan paket serah terima dasar |
| **Arga Nesha Guntara Waruwu** (`ae014b6y0235`) | Next-Gen AI Engineer | Pipeline RAG (Vector DB & embedding) dan penyajian layanan REST API FastAPI |
| **Cornelius Caesar Hendrik Pasaribu** (`ae014b6y0387`) | Next-Gen AI Engineer | Pelatihan & komparasi model klasifikasi 4 intent, *few-shot prompt*, serta pengujian 10 *guardrails* |
| **I Gede Narendra Yasa** (`fs298b6y0745`) | AI Full-Stack Developer | Antarmuka Frontend React (Vite + Tailwind CSS) untuk halaman Kasir POS, Inventaris 3 Cabang, dan Admin |
| **Raihan** (`fs747b6y1496`) | AI Full-Stack Developer | Backend Express.js (`/api/v1/...`), integrasi PostgreSQL (Neon/Supabase), validasi Joi, RBAC, dan penghubung ke API AI |

---

## 2. Identifikasi Masalah UMKM & Peran Data dalam Solusi
- **Permasalahan Utama Kios Sumber Urip:**
  1. Pencatatan penjualan dan stok di tiga cabang (`Padang Kerta`, `Jalan Nenas`, `Paye`) masih dilakukan manual menggunakan nota kertas dan buku tulis, mengakibatkan variasi penulisan nama barang dan nama cabang yang menyulitkan rekapitulasi omzet.
  2. Ketergantungan pada ingatan pemilik dalam memverifikasi harga jual, batas diskon menurut kategori produk (`5%–25%`), perlakuan segmen pelanggan (`umum`, `rekanan`, `keluarga`, `pemerintah`), serta komisi bengkel rekanan kecil (`5%`).
  3. Ketidakhadiran pemantauan terpusat untuk margin bersih antar-cabang, produk prioritas *fast-moving*, dan deteksi dini suku cadang yang mendekati kehabisan stok.
- **Pengguna Sasaran:**
  - **Pemilik / Admin Kios Sumber Urip:** memantau KPI omzet, margin laba kotor, efektivitas diskon, performa tiap cabang, serta daftar rekomendasi pengadaan stok (*restock*).
  - **Kasir Bengkel & Rekan Tim Pengembang (FS & Gen AI):** menerima katalog standar bebas kebocoran harga modal, aturan diskon yang baku, JSON analitik untuk aplikasi web, serta dataset intent & korpus RAG untuk asisten chatbot kasir.
- **Peran Data Science:**
  1. **Standardisasi & Validasi Data:** menyatukan 6 tabel relasional bengkel, membakukan 9 kategori (termasuk memisahkan item non-stok `Jasa servis`), memproteksi harga modal (`product_costs_OWNER_ONLY.csv`), dan menjamin konsistensi matematis melalui 27 pemeriksaan otomatis.
  2. **Analitik Bisnis & Pemodelan Prediktif:** menjawab 6 pertanyaan bisnis pemilik, membandingkan model peramalan permintaan mingguan serta klasifikasi risiko stok periode berikutnya (*anti-leakage*), dan menghitung *Reorder Point* (ROP).
  3. **Visualisasi & Serah Terima Terstandar:** menyajikan dasbor interaktif **Streamlit** yang dapat disematkan ke web Full-Stack (`?embed=true`), serta menghasilkan **36 berkas serah terima** lengkap dengan kamus kolom dan kontrak integrasi API.

---

## 3. Pertanyaan Bisnis, Ringkasan Hasil EDA, & Rekomendasi
Seluruh analisis pada `notebooks/03_eda_analisis.ipynb` menjawab enam pertanyaan bisnis utama pemilik bengkel:

1. **Performa Omzet & Cabang:** Bagaimana tren omzet kotor, omzet bersih, laba kotor, dan kontribusi masing-masing cabang selama 10 bulan?
2. **Pergerakan Produk & Pareto ABC:** Kategori dan produk apa yang menjadi penyumbang omzet terbesar serta termasuk *fast-moving* vs *slow-moving*?
3. **Efektivitas & Batas Diskon:** Seberapa besar diskon efektif di tiap jenis pelanggan (`umum`, `rekanan`, `keluarga`, `pemerintah`) dan kategori barang, serta apakah terjadi pelanggaran batas standar?
4. **Pola Waktu Penjualan:** Bagaimana pola mingguan, keramaian hari dalam seminggu (*Senin–Minggu*), serta dampak periode gajian?
5. **Profitabilitas (Margin Laba Kotor):** Kategori dan segmen pelanggan mana yang mencatat margin laba kotor tertinggi vs terendah setelah diskon dan biaya komisi rekanan?
6. **Kesehatan Stok Akhir Periode:** Item mana saja di tiap cabang yang berada pada kondisi habis atau di bawah batas `minimum_stock`?

### Ringkasan Metrik & Temuan Terverifikasi (Periode `2026-01-02` s.d. `2026-10-31`)
| Aspek | Hasil Terverifikasi | Sumber Berkas |
|---|---|---|
| **Cakupan Dataset Bersih** | **8.569** transaksi · **17.709** baris detail · **446** item (**426** SKU fisik + **20** `Jasa servis` dalam **9 kategori baku**) · **12.780** baris stok · `0` error validasi (`27/27` lolos) | `data/clean/*.csv` |
| **KPI Keuangan 10 Bulan** | **38.376** unit/jasa terjual · Omzet kotor **Rp 6.395.488.500** · Diskon **Rp 428.327.955** (`6,7%`) · Omzet bersih **Rp 5.967.160.545** · Laba kotor **Rp 1.056.454.045** (margin **17,7%**) · Komisi rekanan **Rp 65.845.000** | `data/analysis/kpi_summary.csv` |
| **Kontributor Kategori & Margin** | Omzet terbesar: **Oli** (`33,9%` omzet bersih), disusul **Ban mobil** (`18,7%`) dan **Ban motor** (`11,3%`). Margin tertinggi: **Jasa servis** (`88,38%`), terendah: **Ban mobil** (`13,38%`) | `sales_by_category.csv`, `margin_by_category.csv` |
| **Pergerakan & Pareto ABC** | **121** *fast-moving*, **209** *medium*, **116** *slow-moving*; item kelas A menyumbang 80% total omzet dan menjadi prioritas utama pengamanan stok | `data/analysis/product_movement.csv` |
| **Pola Hari & Efektivitas Diskon** | Puncak keramaian pada **Jumat & Sabtu**, terendah **Minggu**; `0` pelanggaran batas diskon kategori; segmen `rekanan` menyumbang pangsa omzet besar dengan margin `9,43%` setelah komisi toko 5% | `weekday_pattern.csv`, `discount_analysis.csv`, `margin_by_customer_type.csv` |
| **Status Stok & Prioritas Restock** | **164** kombinasi cabang–produk kritis (**5 habis**, **159 menipis**) pada *snapshot* `2026-10-31` dari 1.278 pasangan cabang–SKU fisik | `data/analysis/restock_recommendation.csv` |

### Rekomendasi Bisnis untuk Kios Sumber Urip
1. **Amankan Stok Kelas A & Fast-Moving Sebelum Jumat:** Jadwalkan pemesanan ulang (*Purchase Order*) ke pemasok (asumsi *lead time* 3 hari) pada awal–pertengahan minggu mengacu pada daftar prioritas `restock_recommendation.csv` agar puncak keramaian Jumat–Sabtu tidak mengalami kekosongan stok.
2. **Otomatisasi Aturan Diskon Kasir & Pantau Beban Komisi Rekanan:** Terapkan tabel `discount_limit_by_category.csv` dan `discount_rules_by_customer_type.csv` di aplikasi POS supaya kasir memproses transaksi tanpa menunggu konfirmasi lisan pemilik, sembari mengevaluasi biaya komisi `5%` bengkel rekanan pada laporan pemilik.
3. **Optimalkan Penawaran Bundling Jasa Servis:** Karena `Jasa servis` memiliki margin tertinggi (`88,38%`) tanpa biaya simpan stok fisik, paket pemasangan langsung saat pembelian oli, ban, atau aki dapat meningkatkan laba kotor keseluruhan bengkel.

---

## 4. Pemodelan Prediktif, Evaluasi Anti-Leakage, & Cara Memuat Model ML
Seluruh pemodelan dibangun di `notebooks/04_prediksi_permintaan_restock.ipynb` menggunakan skema pembagian waktu (**time-split**) untuk memastikan tidak ada informasi masa depan yang bocor ke data pelatihan.

### A. Peramalan Permintaan Mingguan (Regresi & Deret Waktu)
- **Unit Analisis:** Permintaan mingguan per seri `branch_id | category` pada 42 minggu penuh (*Senin–Minggu*). Fitur regresi dibentuk murni dari nilai historis (`lag1`–`lag4`, `ma4`, dan *one-hot encoding* seri), diuji pada **3 minggu terakhir (*unseen test*)**:

| Model | MAE (unit) | RMSE | WAPE (%) | Status |
|---|---|---|---|---|
| **Rata-rata 4 minggu** | **11,16** | **18,85** | **24,27%** | **Terbaik** |
| Linear Regression (lag + seri) | 11,38 | 20,65 | 24,74% | Pembanding |
| Random Forest (lag + seri) | 13,14 | 26,35 | 28,57% | Pembanding |
| Naive (minggu lalu) | 16,95 | 31,18 | 36,87% | Baseline |

- **Alasan Pemilihan Model:** Pada rentang historis 10 bulan tanpa variabel eksternal promosi, `Rata-rata 4 minggu` memberikan galat terendah dan stabilitas terbaik serta mudah dijalankan langsung via query SQL/Python di aplikasi web.

### B. Klasifikasi Risiko Kehabisan Stok 3 Kelas (`Aman`, `Waspada`, `Kritis`)
- **Tugas:** Memprediksi kelas risiko stok **periode bulan berikutnya ($t+1$)** menggunakan kondisi stok & penjualan **periode berjalan ($t$)** (latih: transisi `Jan–Agu → Feb–Sep`, uji *unseen*: transisi terakhir `Sep → Okt`).
- **Dampak *Feature Engineering* (+7 Fitur):** Penambahan 7 fitur inventaris (`minimum_stock`, `stock_in`, `stock_out`, `stock_to_min_ratio`, `days_of_cover`, `turnover_ratio`, `net_flow`) di atas 3 fitur inti (`ending_stock`, `avg_daily_sales`, `lead_time`) meningkatkan performa secara konsisten pada seluruh algoritma:

| Set Fitur | Model | Accuracy | Macro F1 | Weighted F1 | Recall Kritis | Status |
|---|---|---|---|---|---|---|
| **Feature Engineering (+7 fitur)** | **Gradient Boosting** | **0,752** | **0,712** | **0,750** | **0,584** | **Terbaik (+0,180 Macro F1 vs Base)** |
| Feature Engineering (+7 fitur) | Random Forest | 0,730 | 0,703 | 0,735 | 0,611 | Pembanding (*recall* tinggi) |
| Feature Engineering (+7 fitur) | Logistic Regression | 0,609 | 0,544 | 0,625 | 0,622 | Pembanding linear |
| Base (3 fitur inti) | Gradient Boosting | 0,615 | 0,532 | 0,607 | 0,405 | Baseline |
| Base (3 fitur inti) | Random Forest | 0,555 | 0,524 | 0,577 | 0,654 | Baseline |
| Base (3 fitur inti) | Logistic Regression | 0,567 | 0,495 | 0,567 | 0,654 | Baseline |

### C. Perhitungan *Reorder Point* (ROP) & Saran Pemesanan
Menggunakan jendela 28 hari terakhir (permintaan harian rata-rata $d$ dan simpangan baku $s$), asumsi *lead time* `3 hari`, dan *service level* ±95% ($Z = 1,65$):  
`stok_pengaman = ceil(1,65 × s × √3)` dan `titik_pesan = max(ceil(d × 3 + stok_pengaman), minimum_stock)`.

### D. Lokasi Artefak Model ML & Cara Memuatnya
Model klasifikasi terbaik (*Gradient Boosting FE +7 fitur*) telah diekspor bersama daftar kolom fitur dan metriknya di folder `models/`:
- **File Model:** `models/stock_risk_classifier.joblib`
- **Metadata Fitur & Evaluasi:** `models/model_metadata.json`

Contoh cara memuat (*load*) dan menjalankan inferensi dari Python:
```python
import joblib
import pandas as pd

bundle = joblib.load("models/stock_risk_classifier.joblib")
clf = bundle["model"]
feature_cols = bundle["feature_columns"]  # kolom numerik FE + one-hot branch_id & category

# df_baru harus sudah memiliki kolom numerik + one-hot yang direindex ke feature_cols
X_new = pd.get_dummies(df_baru[bundle["numeric_features"] + bundle["categorical_features"]]).reindex(columns=feature_cols, fill_value=0)
pred_kelas = clf.predict(X_new)
prob_kritis = clf.predict_proba(X_new)[:, list(bundle["classes"]).index("Kritis")]
```

---

## 5. Keselarasan & Penyesuaian dari Dokumen *Project Plan* (`A26-CS188`)
Sebagai bagian dari transparansi evaluasi proyek terhadap *Project Plan* awal, penyesuaian berikut diterapkan agar sesuai dengan kondisi nyata mitra UMKM dan kebutuhan integrasi lintas tim:

1. **Skema Batas Diskon Kategori (`5%–25%`) Menggantikan Asumsi Flat `15%`:** Pada dokumen *Project Plan* awal diasumsikan batas diskon maksimum rekanan sebesar `15%`. Berdasarkan penyesuaian katalog dan penjelasan pemilik Kios Sumber Urip, batas diskon ditetapkan berbeda menurut kategori item di `products.discount_percentage` (`5%` aksesori/jasa/lainnya, `8%` aki, `10%` ban mobil, `12%` ban motor/oli, dan `20%–25%` suku cadang), sementara `partner_fee_pct = 5%` dicatat terpisah sebagai biaya toko (`other_cost`).
2. **Katalog Layanan `Jasa servis` & Pemisahan Harga Modal (`product_costs_OWNER_ONLY.csv`):** Sebanyak 20 item `Jasa servis` ditambahkan sebagai layanan non-stok agar histori transaksi bengkel realistis tanpa mencemari perhitungan persediaan gudang, dan kolom `cost_price` dipisahkan ke berkas khusus pemilik untuk menerapkan RBAC antara peran Kasir dan Admin/Pemilik.
3. **Skema Label 4 Intent pada `handoff/for_genai/`:** Dataset awal untuk modul NLP menyediakan 4 kelas (`tanya_harga`, `tanya_diskon`, `cek_stok`, `lainnya`) beserta kolom entitas (`entity_product_id`, `entity_branch_id`, `entity_customer_type`) dan penanda `domain = out_of_domain` untuk pengujian penolakan sopan chatbot (*guardrails*), yang dapat langsung dipetakan ke alur logika asisten bengkel tim Gen AI.
4. **Cakupan Mode Data Dashboard (`Bawaan`, `Unggah CSV`, & `PostgreSQL Live`):** Halaman `Eksplorasi Interaktif` mendukung pembaruan *live* dari PostgreSQL untuk analitik transaksi (Tab 1–3), sedangkan halaman `Dashboard Utama` HTML serta Tab 4–5 menggunakan keluaran pra-hitung pipeline (`data/analysis/*.csv` dan `dashboard_summary.json`) sebagai kontrak data resmi sebelum backend web FS menghitung seluruh agregasi langsung di PostgreSQL.

### Keterbatasan yang Dicatat Secara Terbuka
- Seluruh catatan transaksi dan stok merupakan data simulasi (`synthetic`) sepanjang 10 bulan; kesimpulan bisnis operasional akhir menunggu digitalisasi penuh buku fisik atau berjalannya transaksi POS primer di PostgreSQL.
- Waktu tunggu pemasok (`3 hari`) dan harga modal merupakan parameter simulasi awal; belum tersedia tabel pengembalian barang (*retur*), dan pada data awal bulan Juni masih terdapat masing-masing `5` (`2026-06-17`) dan `7` (`2026-06-27`) transaksi sementara hari tutup Jan–Mar sudah `0` transaksi.
- Sebanyak `52` nama produk bertoken unik/langka dicatat pada `data/analysis/produk_perlu_cek_manual.csv` sebagai daftar verifikasi penamaan dengan pemilik bengkel tanpa memengaruhi keutuhan PK/FK.

---

## 6. Setup Environment & Cara Menjalankan Proyek

### A. Persiapan Environment & Template Kredensial
1. Pasang seluruh pustaka Python yang diperlukan dari direktori `Data_Dashboard/`:
   ```bash
   pip install -r requirements-notebook.txt
   ```
   *(Untuk kebutuhan deployment dashboard saja di Streamlit Cloud, tersedia `requirements.txt` yang ringan berisi `streamlit`, `pandas`, `numpy`, dan `psycopg2-binary`.)*
2. **(Opsional — Khusus Mode PostgreSQL Live):** Salin berkas template environment tanpa kredensial berikut sesuai kebutuhan:
   - `.env.example` → `.env` *(untuk variabel lingkungan sistem)*, atau
   - `.streamlit/secrets.toml.example` → `.streamlit/secrets.toml` *(untuk Streamlit lokal / menu **Secrets** di Streamlit Community Cloud)*.  
   Pastikan `DATABASE_URL` diarahkan ke instans PostgreSQL yang telah di-impor skema tabelnya; berkas `.env` dan `.streamlit/secrets.toml` sudah tercakup dalam `.gitignore`.

### B. Menjalankan Pipeline Data Science Secara Berurutan
Dari folder `Data_Dashboard/`:
```bash
# 1. Kompilasi sumber notebook (.py -> .ipynb) bila mengubah nb_src/*.py
python tools/build_notebooks.py

# 2. Jalankan seluruh notebook 01 -> 05 secara berurutan (tanpa harus membuka Jupyter)
python run_pipeline.py

# 3. Jalankan 27 pemeriksaan validasi integritas dataset bersih
python src/validate_dataset.py data/clean

# 4. Uji logika dashboard pada mode bawaan, unggahan valid, dan unggahan rusak
python tools/smoke_test_dashboard.py
```
Pengujian skenario unggah CSV di PowerShell:
```powershell
$env:SMOKE_MODE='upload_ok'; python tools/smoke_test_dashboard.py
$env:SMOKE_MODE='upload_bad'; python tools/smoke_test_dashboard.py
```
Untuk menjalankan notebook secara interaktif per sel (lokal atau Google Colab), buka berkas di folder `notebooks/` dan eksekusi berurutan `01` → `05`. Seluruh hasil keluaran dan grafik sudah tereksekusi langsung di masing-masing `.ipynb`.

### C. Menjalankan Aplikasi Dashboard Streamlit
```bash
streamlit run app.py
```
- **Dashboard Publik:** https://sumber-urip-umkm-dashboard.streamlit.app/
- **Mode Sematan (*Embed* Web Full-Stack):** tambahkan `?embed=true` pada URL untuk melipat sidebar secara otomatis (`https://sumber-urip-umkm-dashboard.streamlit.app/?embed=true`). Penjelasan rinci antarmuka dan 6 tab analitik tersedia di [`dashboard/README_DASHBOARD.md`](dashboard/README_DASHBOARD.md).

---

## 7. Struktur Repositori & Paket Serah Terima Lintas Tim
```text
Data_Dashboard/
├── README.md                         Dokumentasi utama proyek Data Science (Dokumen ini)
├── .env.example                      Template variabel lingkungan DATABASE_URL
├── .gitignore                        Pengecualian berkas sensitif (.env, secrets.toml, _kunci_jawaban/)
├── requirements.txt                  Dependensi minimum Streamlit Community Cloud
├── requirements-notebook.txt         Dependensi lengkap eksekusi notebook, scikit-learn, & joblib
├── run_pipeline.py                   Eksekutor otomatis notebook 01–05 berurutan via Python
├── app.py                            Router multipage Streamlit (st.navigation)
├── .streamlit/
│   ├── config.toml                   Konfigurasi tema High-Contrast Hybrid (Cobalt Blue & Dark Slate)
│   └── secrets.toml.example          Template kredensial PostgreSQL Streamlit
├── pages/
│   ├── 0_Ringkasan_Utama.py          Halaman Dashboard Utama HTML interaktif (?embed=true)
│   └── 1_Eksplorasi_Interaktif.py    Dasbor eksplorasi 6 tab (Data bawaan, Unggah CSV, Live PostgreSQL)
├── dashboard/
│   └── README_DASHBOARD.md           Dokumentasi arsitektur halaman, filter, & panduan deploy
├── assets/
│   └── dashboard_sumber_urip.html    Ringkasan visual eksekutif hasil pipeline
├── data/
│   ├── raw/                          6 tabel data mentah awal (INPUT)
│   ├── clean/                        6 tabel data bersih tervalidasi 27/27 cek (OUTPUT)
│   ├── analysis/                     Tabel KPI, metrik model, log assessing/cleaning, & figures/*.png
│   └── reference/                    Transkripsi pricelist ban IRC HET 15 Juni 2026
├── models/
│   ├── stock_risk_classifier.joblib  Artefak model terlatih Gradient Boosting (FE +7 fitur)
│   └── model_metadata.json           Metadata fitur, periode train/test, & skor evaluasi model
├── nb_src/ & notebooks/              Sumber .py & notebook Jupyter 01–05 lengkap dengan output eksekusi
├── src/
│   ├── validate_dataset.py           27 skrip pemeriksaan integritas PK/FK, matematika, & stok
│   ├── chart_style.py                Standar visualisasi Matplotlib sesuai palet warna tim FS
│   └── ui_theme.py                   Kustomisasi CSS tema Hybrid Streamlit
├── tools/
│   ├── extend_raw_data.py            Generator dataset simulasi 10 bulan + 36 SKU buku + 20 Jasa servis
│   ├── build_notebooks.py            Konverter nb_src/*.py -> notebooks/*.ipynb
│   ├── build_dashboard_html.py       Pembentuk assets/dashboard_sumber_urip.html dari data/analysis/
│   └── smoke_test_dashboard.py       Uji fungsional logika dashboard 3 skenario
└── handoff/
    ├── HANDOFF_MANIFEST.csv          Daftar 36 berkas serah terima (27 FS + 9 Gen AI)
    ├── DATA_DICTIONARY_ALL.csv       Kamus kolom lengkap seluruh berkas serah terima
    ├── for_fullstack/                Paket seed PostgreSQL, dashboard_data/ (JSON+CSV), & kontrak API
    └── for_genai/                    Paket intent_dataset, kamus 1.892 alias, dokumen RAG, & kontrak
```

- **Panduan Tim Full-Stack:** [`handoff/for_fullstack/KONTRAK_DATA_DS_KE_FULLSTACK.md`](handoff/for_fullstack/KONTRAK_DATA_DS_KE_FULLSTACK.md)
- **Panduan Tim Gen AI:** [`handoff/for_genai/KONTRAK_DATA_DS_KE_GENAI.md`](handoff/for_genai/KONTRAK_DATA_DS_KE_GENAI.md)
- **Kamus Kolom Bersama:** [`handoff/DATA_DICTIONARY_ALL.csv`](handoff/DATA_DICTIONARY_ALL.csv) & [`handoff/HANDOFF_MANIFEST.csv`](handoff/HANDOFF_MANIFEST.csv)

---

## 8. Pengujian, Referensi Sumber, & Kepatuhan Etika Data

### A. Ringkasan Pengujian Terverifikasi
1. **Validasi Skema & Integritas (`src/validate_dataset.py`):** **27/27 pemeriksaan lolos** (`0` duplikat PK, `0` *orphan FK*, `0` selisih kalkulasi subtotal/diskon/laba, stok kontinyu antar-bulan tanpa nilai negatif, serta 9 kategori dan 4 tipe pelanggan baku).
2. **Uji Konsistensi Silang EDA (`notebooks/03_eda_analisis.ipynb`):** seluruh `assert` keselarasan omzet bersih, total diskon, dan laba kotor setelah komisi antar-tabel (`transactions`, `transaction_details`, `branches`) lolos tanpa selisih.
3. **Uji Asap Logika Dashboard (`tools/smoke_test_dashboard.py`):** lulus untuk seluruh 3 skenario (`default`, `upload_ok` dengan verifikasi unggahan sah, dan `upload_bad` dengan penangkapan error validasi kolom).
4. **Uji Render Multipage Streamlit (`streamlit.testing.v1.AppTest`) & Muat Ulang Model:** kedua halaman (`0_Ringkasan_Utama.py` dan `1_Eksplorasi_Interaktif.py`) teruji bebas *exception*, serta artefak `models/stock_risk_classifier.joblib` teruji dimuat ulang untuk inferensi di `notebooks/04_prediksi_permintaan_restock.ipynb`.

### B. Sumber Data & Pustaka Utama
- **Referensi Primer UMKM (dengan izin mitra):** Transkripsi fisik *Pricelist* Ban IRC HET per 15 Juni 2026 (`data/reference/pricelist_ban_irc_het_2026-06-15.csv`), katalog item serta pola catatan transaksi buku kas fisik Kios Sumber Urip, dan wawancara aturan diskon pemilik.
- **Pustaka Open-Source:** `Python 3.11`, `Pandas`, `NumPy`, `Scikit-Learn`, `Joblib`, `Streamlit`, `Altair`, `Matplotlib`, `psycopg2-binary`, dan Google Fonts (`Mulish`, `Instrument Sans`, `Spline Sans Mono`, `Material Symbols Rounded`).

### C. Kepatuhan Checklist Worksheet Capstone (Data Science)
| Kategori | Kriteria Worksheet | Lokasi Bukti Implementasi |
|---|---|---|
| **Main Quest** | Identifikasi masalah UMKM, sasaran pengguna, & peran data | Bagian 2 README & `notebooks/01_gathering_assessing.ipynb` |
| **Main Quest** | Perumusan pertanyaan bisnis & analisis terjawab disertai penjelasan proses/hasil | Bagian 3 README & `notebooks/03_eda_analisis.ipynb` |
| **Main Quest** | Seluruh tahapan *data wrangling* (Gathering, Assessing, Cleaning terdokumentasi) | `notebooks/01_gathering_assessing.ipynb`, `02_cleaning.ipynb`, `assessing_report.csv`, `cleaning_log.csv` |
| **Main Quest** | Temuan, rekomendasi, paket lintas tim + cara pakai, & validasi ketepatan akhir | Bagian 3 & 7–8 README, `handoff/`, `src/validate_dataset.py` (27/27 lolos) |
| **Side Quest** | **Dasbor Pemantauan Bisnis:** interaktif (Streamlit), KPI, filter, unggah CSV / koneksi PostgreSQL, pelabelan sumber data, integrasi web (`?embed=true` & `dashboard_summary.json`) | `app.py`, `pages/0_Ringkasan_Utama.py`, `pages/1_Eksplorasi_Interaktif.py`, `dashboard/README_DASHBOARD.md` |
| **Side Quest** | **Penyediaan Data Model AI:** kesepakatan format, label `synthetic` & keterbatasan, *alias engineering* 1.892 entri, *Data Dictionary*, *split* anti-kebocoran *unseen template* | `handoff/for_genai/`, `DATA_DICTIONARY_ALL.csv`, `KONTRAK_DATA_DS_KE_GENAI.md`, `notebooks/05_serah_terima_fs_genai.ipynb` |
| **Side Quest** | **Model Prediksi Fitur Aplikasi:** peramalan + klasifikasi risiko stok 3 kelas, evaluasi dampak *Feature Engineering* (+7 fitur), uji *unseen test* berbasis waktu, perbandingan model & keterbatasan, artefak `.joblib` & hasil untuk web FS | Bagian 4 README, `notebooks/04_prediksi_permintaan_restock.ipynb`, `models/stock_risk_classifier.joblib`, `restock_recommendation.csv`, `demand_forecast.csv` |

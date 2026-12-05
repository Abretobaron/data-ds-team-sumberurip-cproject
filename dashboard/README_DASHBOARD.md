# Dashboard Streamlit — Kios Sumber Urip

## Menjalankan Lokal & Menguji
Jalankan perintah berikut dari folder `Data_Dashboard/`:
```bash
pip install -r requirements-notebook.txt
python run_pipeline.py                 # pastikan data/clean, data/analysis, dan assets/ terisi
python tools/smoke_test_dashboard.py   # uji logika halaman Eksplorasi Interaktif (default)
streamlit run app.py
```

Untuk menguji validasi unggahan CSV secara otomatis (PowerShell):
```powershell
$env:SMOKE_MODE='upload_ok'; python tools/smoke_test_dashboard.py
$env:SMOKE_MODE='upload_bad'; python tools/smoke_test_dashboard.py
```

Jika hanya mengubah hasil CSV analisis dan ingin membangun ulang HTML halaman depan:
```bash
python tools/build_dashboard_html.py
```

## Arsitektur Halaman & Fitur
Navigasi sidebar diatur lewat `st.navigation` di `app.py` (mendukung `?embed=true` untuk melipat sidebar otomatis saat disematkan di web FS):
1. **Dashboard Utama (`pages/0_Ringkasan_Utama.py`):** menampilkan ringkasan visual interaktif dari [`assets/dashboard_sumber_urip.html`](../assets/dashboard_sumber_urip.html) (periode 10 bulan Jan–Okt 2026, navigasi bagian *smooth scroll* anti-reset di dalam iframe) beserta tombol menuju halaman eksplorasi interaktif.
2. **Eksplorasi Interaktif (`pages/1_Eksplorasi_Interaktif.py`):**
   - **Sumber data:**
     - **Data bawaan (hasil pipeline):** membaca `data/clean/` dan `data/analysis/`.
     - **Unggah file CSV:** menerima `transactions.csv` + `transaction_details.csv` (skema sama dengan `data/clean/`), memvalidasi kolom, duplikasi ID, format tanggal `YYYY-MM-DD`, nilai numerik, dan integritas `transaction_id`, lalu menampilkan pesan error bila format salah.
     - **Live Database (PostgreSQL):** aktif dengan mengatur `DATABASE_URL` di Streamlit Secrets (`.streamlit/secrets.toml`) atau *environment variable*. *(Catatan: mode PostgreSQL live memperbarui analitik transaksi di Tab 1–3, sedangkan Tab 4 Stok & Restock dan Tab 5 Prediksi masih membaca output pra-hitung pipeline di `data/analysis/` sampai integrasi backend FS terhubung penuh.)*
   - **Filter:** rentang tanggal, cabang, kategori (9 kategori termasuk `Jasa servis`), jenis pelanggan.
   - **6 Tab:**
     1. **Ringkasan:** KPI utama, tren omzet & laba mingguan, pola hari transaksi.
     2. **Produk & Kategori:** omzet per kategori, produk teratas, analisis *fast-moving* vs *slow-moving*.
     3. **Diskon & Margin:** diskon efektif per jenis pelanggan, margin per kategori, pelanggaran batas diskon.
     4. **Stok & Restock:** status stok cabang, prioritas restock, serta unduh rekomendasi CSV.
     5. **Prediksi:** aktual vs prediksi permintaan mingguan (4 model regresi) & ringkasan perbandingan model klasifikasi risiko stok.
     6. **Tentang Data:** *assessing report*, *cleaning log*, sumber data (`synthetic`), dan keterbatasan periode 10 bulan (Jan–Okt 2026).

## Deploy Gratis (Streamlit Community Cloud)
1. Push isi folder `Data_Dashboard/` ke GitHub. Pastikan `data/clean/`, `data/analysis/`, dan `assets/dashboard_sumber_urip.html` ikut ter-push (dan `_kunci_jawaban/` tetap di-`.gitignore`).
2. Di [share.streamlit.io](https://share.streamlit.io), pilih repositori Anda, set **Main file path** = `app.py`, dan pastikan `requirements.txt` berada di root repositori (saat ini berisi `streamlit`, `pandas`, `numpy`, `psycopg2-binary`).
3. Salin URL aplikasi, misalnya: `https://datadashboard-nmvwhpttkgbgzm6zza8a4c.streamlit.app/`.

## Menyematkan di Aplikasi Web Tim Full-Stack
Tambahkan `?embed=true` pada URL lalu sematkan menggunakan `iframe` di halaman dasbor pemilik:
```html
<iframe src="https://datadashboard-nmvwhpttkgbgzm6zza8a4c.streamlit.app/?embed=true" style="width:100%;height:900px;border:0"></iframe>
```
Alternatif tanpa *iframe*: backend membaca [`handoff/for_fullstack/dashboard_data/dashboard_summary.json`](../handoff/for_fullstack/dashboard_data/dashboard_summary.json) beserta CSV di `dashboard_data/`, lalu Frontend menampilkan grafiknya sendiri.
> **Catatan layanan gratis:** Streamlit Community Cloud dapat masuk mode *sleep* bila lama tidak dibuka (pemuatan awal sedikit lebih lambat); siapkan indikator *loading* / pesan cadangan yang jelas di aplikasi web.

## Keamanan & Keterbukaan Data
- Dashboard **tidak** menampilkan harga modal per SKU (`product_costs_OWNER_ONLY.csv` terpisah dan tidak dimuat di UI). Margin yang ditampilkan adalah hasil agregat simulasi.
- Jangan menaruh *password*, `DATABASE_URL`, atau API key di repositori GitHub. Gunakan `.streamlit/secrets.toml` secara lokal atau menu **Secrets** pada Streamlit Community Cloud.
- Jika suatu saat diisi data nyata Sumber Urip yang memuat harga modal atau detail transaksi pemilik, **wajib** gunakan repositori **Private**.

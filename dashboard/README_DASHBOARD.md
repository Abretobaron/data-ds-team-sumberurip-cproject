# Panduan Dashboard Streamlit — Kios Sumber Urip (Tim `A26-CS188`)

Dokumen ini menjelaskan arsitektur halaman, fitur eksplorasi, pilihan sumber data, pengujian lokal, serta cara menyematkan (*embed*) dasbor analitik Data Science ke aplikasi web utama tim Full-Stack.

---

## 1. Menjalankan & Menguji di Lingkungan Lokal

Jalankan perintah berikut dari direktori `Data_Dashboard/`:

```bash
# 1. Pasang dependensi lengkap
pip install -r requirements-notebook.txt

# 2. (Opsional) Pastikan artefak data/clean, data/analysis, models, & assets terbaru tersedia
python run_pipeline.py

# 3. Uji logika dashboard secara otomatis tanpa membuka browser
python tools/smoke_test_dashboard.py

# 4. Jalankan aplikasi Streamlit
streamlit run app.py
```

Untuk menguji skenario validasi unggahan CSV pada Windows PowerShell:
```powershell
$env:SMOKE_MODE='upload_ok'; python tools/smoke_test_dashboard.py
$env:SMOKE_MODE='upload_bad'; python tools/smoke_test_dashboard.py
```

Untuk membangun ulang halaman depan HTML saja setelah mengubah CSV di `data/analysis/`:
```bash
python tools/build_dashboard_html.py
```

---

## 2. Arsitektur Halaman & Fitur Utama

Navigasi multipage diatur melalui `st.navigation` pada `app.py` (otomatis melipat sidebar ketika diakses dengan parameter `?embed=true`):

1. **Dashboard Utama (`pages/0_Ringkasan_Utama.py`):**
   - Menyajikan ringkasan eksekutif interaktif berbasis HTML/SVG (`assets/dashboard_sumber_urip.html`) untuk periode 10 bulan (Januari–Oktober 2026) dengan navigasi antar-bagian *smooth-scroll* dan *tooltip* ringkas, dilengkapi tombol pintas ke halaman Eksplorasi Interaktif.
2. **Eksplorasi Interaktif (`pages/1_Eksplorasi_Interaktif.py`):**
   - **Tiga Pilihan Sumber Data:**
     - **Data bawaan (hasil pipeline):** membaca dataset tervalidasi di `data/clean/` dan `data/analysis/`.
     - **Unggah file CSV:** menerima pasangan `transactions.csv` dan `transaction_details.csv` (mengikuti skema `data/clean/`). Sistem otomatis memvalidasi kelengkapan kolom, keunikan `transaction_id`, format tanggal `YYYY-MM-DD`, tipe numerik kolom uang/kuantitas, serta integritas relasi `transaction_id`, disertai pesan kesalahan yang jelas bila format tidak sesuai.
     - **Live Database (PostgreSQL):** membaca langsung tabel `transactions`, `transaction_details`, `products`, dan `branches` via `DATABASE_URL` yang diatur melalui `.streamlit/secrets.toml` atau *environment variable* (`ttl=60 detik` + tombol **Muat ulang data terbaru**). Mode PostgreSQL *live* memperbarui analitik transaksi di **Tab 1–3**, sedangkan **Tab 4–5** menampilkan keluaran pra-hitung model dari `data/analysis/`.
   - **Panel Filter Interaktif:** rentang tanggal, cabang (`BR01` Padang Kerta, `BR02` Jalan Nenas, `BR03` Paye), 9 kategori baku (termasuk `Jasa servis`), dan 4 tipe pelanggan (`umum`, `rekanan`, `keluarga`, `pemerintah`).
   - **Enam Tab Analitik:**
     1. **Ringkasan:** KPI omzet bersih, laba kotor (sebelum *fee* rekanan), margin, jumlah transaksi, diskon efektif, tren mingguan per cabang, serta pola hari dalam seminggu.
     2. **Produk & Kategori:** rincian omzet per kategori, peringkat produk teratas (berdasarkan omzet atau unit terjual), serta daftar *fast-moving*, *medium*, *slow-moving*, dan kelas Pareto ABC.
     3. **Diskon & Margin:** matriks diskon efektif per jenis pelanggan × kategori, perbandingan margin kategori, dan deteksi otomatis baris diskon yang melampaui batas standar produk.
     4. **Stok & Restock:** rekap status stok cabang (*Habis*, *Restock segera*, *Waspada*, *Aman*), prediksi risiko periode berikutnya beserta probabilitas kritis, rumus perhitungan *Reorder Point* (ROP), serta tombol unduh CSV daftar prioritas *restock*.
     5. **Prediksi:** grafik deret waktu aktual vs prediksi permintaan mingguan 4 minggu ke depan per cabang/kategori beserta tabel perbandingan metrik 4 model peramalan dan 3 × 2 konfigurasi klasifikasi risiko stok.
     6. **Tentang Data:** audit riwayat *assessing* dan *cleaning log*, transparansi status data `synthetic`, serta cakupan batasan analisis.

---

## 3. Panduan Deployment (Streamlit Community Cloud)

- **URL Aplikasi Terdeploy:** https://sumber-urip-umkm-dashboard.streamlit.app/
- Pengaturan *deployment* di `share.streamlit.io`:
  - Pastikan berkas `data/clean/`, `data/analysis/`, `models/`, `assets/dashboard_sumber_urip.html`, dan `requirements.txt` tersedia di repositori GitHub.
  - Set **Main file path** = `app.py`.
  - Apabila mengaktifkan koneksi **Live Database (PostgreSQL)**, salin format pada `.streamlit/secrets.toml.example` ke menu **App Settings → Secrets** di Streamlit Cloud.

---

## 4. Integrasi ke Aplikasi Web Tim Full-Stack

### Opsi A — Penyematan Halaman Utama atau Eksplorasi via `iframe`
Gunakan parameter `?embed=true` agar sidebar otomatis tersembunyi di halaman Admin/Pemilik web React:
```html
<iframe
  src="https://sumber-urip-umkm-dashboard.streamlit.app/?embed=true"
  style="width: 100%; height: 900px; border: 0;"
  title="Dashboard Analitik Kios Sumber Urip"
></iframe>
```
> *Catatan operasional:* Instans gratis Streamlit Community Cloud dapat memasuki mode tidur (*sleep*) apabila tidak diakses dalam waktu lama sehingga pemuatan perdana membutuhkan beberapa detik tambahan. Antarmuka web dapat menampilkan indikator *loading* selama proses tersebut.

### Opsi B — Konsumsi Data Langsung untuk Grafik Native (`Recharts`)
Backend Express tim Full-Stack dapat membaca langsung [`handoff/for_fullstack/dashboard_data/dashboard_summary.json`](../handoff/for_fullstack/dashboard_data/dashboard_summary.json) beserta tabel CSV di `dashboard_data/`, atau mengimplementasikan endpoint SQL PostgreSQL dengan struktur JSON yang sama untuk menggambar grafik di Frontend React.

---

## 5. Tata Kelola Keamanan & Privasi Data
- **Proteksi Harga Modal:** Berkas `product_costs_OWNER_ONLY.csv` dipisahkan dari aplikasi kasir dan dashboard; seluruh metrik margin di Streamlit ditampilkan dalam bentuk agregat.
- **Kredensial Aman:** Berkas `.env` dan `.streamlit/secrets.toml` dikecualikan di `.gitignore` (hanya template `.env.example` dan `.streamlit/secrets.toml.example` yang disertakan di repositori). Apabila data transaksi primer bengkel dimasukkan penuh pada tahap produksi, repositori wajib dikelola dengan visibilitas **Private**.

# Kontrak Data: Data Science → Tim Full-Stack (Tim A26-CS188)

**Status Data:** Data simulasi (`data_source = synthetic`, periode **10 bulan Jan–Okt 2026**: 8,569 transaksi bersih, 446 item katalog termasuk 20 layanan `Jasa servis`). Penanda `"Data simulasi (sintetis)"` tetap ditampilkan di antarmuka selama data operasional primer belum menggantikan dataset ini.

## 1. Struktur Paket (`for_fullstack/`)
| Folder | Isi Berkas | Kegunaan Integrasi |
|---|---|---|
| `seed/` (9 CSV + kontrak) | `branches`, `products` (446 item tanpa harga modal), `product_costs_OWNER_ONLY`, `customers`, `inventory_current` (1278 baris = 426 produk fisik × 3 cabang; `Jasa servis` non-stok), `transactions_history`, `transaction_details_history`, `discount_rules_by_customer_type`, `discount_limit_by_category` | Impor ke PostgreSQL secara berurutan sesuai ketergantungan FK: `branches` → `products` → `customers` → `inventory_current` → `transactions` → `transaction_details`. |
| `dashboard_data/` (17 CSV + 1 JSON) | Seluruh tabel analisis (`restock_recommendation.csv`, `stock_risk_classification_comparison.csv`, `demand_forecast.csv`, dll.) + `dashboard_summary.json` | Bahan API Backend Express (`/api/v1/dashboard/...`) atau pembandingan dengan query SQL PostgreSQL langsung saat transaksi POS masuk. |

## 2. Aturan Bisnis & Keamanan Wajib
1. **Proteksi Harga Modal (RBAC Pemilik):** `product_costs_OWNER_ONLY.csv` (`cost_price`) hanya boleh diakses oleh peran Admin/Pemilik dan tidak boleh dikirim ke endpoint peran Kasir maupun antarmuka publik.
2. **Formula Harga & Batas Diskon Dinamis:** Harga akhir per item adalah `unit_price × (1 − diskon%)`, dengan batas `diskon%` tidak melebihi `products.discount_percentage` (`5%–25%` per kategori, diperbarui dari estimasi awal `15%` di Project Plan sesuai aturan bengkel). Komisi bengkel rekanan kecil (`customers.partner_fee_pct = 5%`) dicatat sebagai **biaya toko (`other_cost`)**, bukan potongan harga pelanggan.
3. **Transparansi Sumber Data:** Kolom `data_source` dipertahankan pada tabel transaksi dan inventori; berkas rahasia serta `.env` / kredensial database dilarang masuk ke repositori publik.

## 3. Spesifikasi Endpoint API untuk Aplikasi Web
| Endpoint | Sumber Data / Query Produksi | Akses Peran |
|---|---|---|
| `GET /api/v1/dashboard/summary` | `dashboard_data/dashboard_summary.json` *(atau query agregasi SQL PostgreSQL)* | Pemilik / Admin |
| `GET /api/v1/restock-recommendations?branch_id=` | `dashboard_data/restock_recommendation.csv` *(atau kalkulasi ROP SQL 28 hari)* | Pemilik / Admin |
| `GET /api/v1/demand-forecast` | `dashboard_data/demand_forecast.csv` *(atau rata-rata bergerak 4 minggu SQL)* | Pemilik / Admin |
| `GET /api/v1/products` | `seed/products.csv` / tabel PostgreSQL `products` | Kasir, Pemilik |
| `GET /api/v1/discount-rules` | `seed/discount_rules_by_customer_type.csv`, `seed/discount_limit_by_category.csv` | Kasir, Pemilik |

## 4. Standar Format & Asumsi Simulasi
- Format CSV UTF-8 dengan koma sebagai pemisah, tanggal baku `YYYY-MM-DD`, dan nilai Rupiah berupa bilangan bulat tanpa pemisah ribuan. Rincian seluruh kolom tersedia di `../DATA_DICTIONARY_ALL.csv`.
- Parameter waktu tunggu pemasok (*lead time* 3 hari), perilaku persentase negosiasi per tipe pelanggan, dan harga modal simulasi akan diperbarui mengikuti konfirmasi operasional pemilik Kios Sumber Urip.

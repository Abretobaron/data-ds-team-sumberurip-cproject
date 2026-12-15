# Kontrak Data: Data Science → Tim Gen AI (Tim A26-CS188)

**Status Data:** Data simulasi berbasis templat × katalog resmi Kios Sumber Urip (`source = synthetic_template`). Tidak memuat riwayat percakapan pelanggan nyata.

## 1. Struktur Paket (`for_genai/`)
| Berkas | Deskripsi & Cakupan |
|---|---|
| `intent_dataset.csv` | 2,878 kalimat berlabel 4 intent (`tanya_harga`, `tanya_diskon`, `cek_stok`, `lainnya`) beserta kolom entitas (`entity_product_id`, `entity_branch_id`, `entity_customer_type`), `domain` (`in_domain` / `out_of_domain`), dan pembagian baku `split` (`train` / `val` / `test`). |
| `intent_labels.csv` | Definisi, contoh kalimat, dan jumlah sampel masing-masing kelas intent. |
| `product_alias_dictionary.csv` | 1,892 variasi penulisan / bahasa informal bengkel yang dipetakan ke `product_id` untuk normalisasi entitas (mencakup seluruh 446 item katalog). |
| `branch_aliases.csv` & `customer_type_aliases.csv` | Daftar normalisasi penyebutan 3 cabang (`BR01`–`BR03`) dan 4 segmen pelanggan (`umum`, `rekanan`, `keluarga`, `pemerintah`). |
| `knowledge_base_products.csv` | 446 dokumen teks produk & jasa untuk indeks Vector DB sistem RAG (tanpa angka stok dinamis dan tanpa harga modal). |
| `discount_rules_by_customer_type.csv` & `discount_limit_by_category.csv` | Tabel referensi batas diskon kategori dan aturan tipe pelanggan sebagai konteks aturan bisnis asisten. |
| `inventory_current_for_answers.csv` | Contoh *snapshot* stok terkini; pada aplikasi berjalan, ketersediaan stok diambil langsung dari API Backend PostgreSQL. |

## 2. Panduan Pemakaian untuk Pelatihan Model & RAG
1. **Gunakan Kolom `split` Apa Adanya (Anti-Kebocoran):** Pembagian `train`, `val`, dan `test` sudah dirancang agar `split = test` memuat pola kalimat *unseen template* (termasuk kategori `out_of_domain` pada kelas `lainnya`) yang tidak pernah muncul di `train`/`val`. Pengacakan ulang sebelum evaluasi harus dihindari agar skor generalisasi tetap valid.
2. **Distribusi Kelas & Pelatihan Mandiri:** Jumlah sampel antar 4 intent (`tanya_harga`, `tanya_diskon`, `cek_stok`, `lainnya`) tersedia pada `intent_labels.csv` untuk pemeriksaan keseimbangan kelas saat pelatihan model klasifikasi sendiri (mengukur *Macro F1-Score* dan *Accuracy* per intent pada `split = test`).
3. **Pemetaan Alur Chatbot & Pengujian Guardrails:** Kelas `lainnya` dengan penanda `domain = out_of_domain` berfungsi sebagai himpunan uji penolakan sopan chatbot (*guardrails*) di luar topik bengkel. Kolom `entity_*` mendukung ekstraksi produk/cabang sebelum memanggil query harga dan stok aktual ke Backend Express.
4. **Proteksi Data Sensitif:** Informasi harga modal (`cost_price`) sengaja tidak disertakan dan dilarang dimasukkan ke dalam *prompt* maupun layanan LLM eksternal.

## 3. Contoh Kontrak Endpoint Inferensi (`FastAPI`)
`POST /predict-intent` — Request: `{"text": "stok ban irc 80/90-17 ada di paye?"}` → Response: `{"intent": "cek_stok", "confidence": 0.93}`

# -*- coding: utf-8 -*-
"""Memperluas data mentah (data/raw/) menjadi 10 bulan penuh (Jan-Okt 2026) mengacu
buku rekap bulanan 2026 Kios Sumber Urip, menambahkan 20 layanan Jasa Servis + 36 SKU
merek/ukuran riil dari buku harian (FDR, Maxxis, Indotire, GT Radial niaga, Hankook,
SGO Ecstar, Meditran SC, Prima XP, Evalube, Yuasa NS40/60/70/N70Z/YTX7L, dll.),
melengkapi stok 1.278 kombinasi (426 produk fisik x 3 cabang) x 10 bulan, dan memastikan
0 produk mati.

Bersifat idempoten: aman dijalankan ulang tanpa menduplikasi baris tambahan."""
import calendar
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
CLEAN = os.path.join(ROOT, "data", "clean")

rng = np.random.default_rng(20261202)

# 20 layanan Jasa Servis (buku harian Sumber Urip + standar bengkel Indonesia)
SERVICES = [
    ("SRV-0001", "Jasa Pasang Ban Luar Motor", "pasang ban", 0, 15000, 5),
    ("SRV-0002", "Jasa Pasang Ban Dalam Motor", "pasang ban", 0, 10000, 5),
    ("SRV-0003", "Jasa Tambal Ban Tubeless", "tambal ban", 3000, 15000, 5),
    ("SRV-0004", "Jasa Tambal Ban Biasa Press", "tambal ban", 2000, 15000, 5),
    ("SRV-0005", "Jasa Setrum / Cas Aki", "aki & kelistrikan", 3000, 25000, 5),
    ("SRV-0006", "Jasa Ganti Oli & Filter", "ganti oli", 0, 15000, 5),
    ("SRV-0007", "Jasa Servis Ringan / Tune Up Motor", "servis ringan", 5000, 50000, 5),
    ("SRV-0008", "Jasa Pasang Kampas Rem / Girset", "rem & penggerak", 0, 20000, 5),
    ("SRV-0009", "Jasa Setel Garpu / Sok Motor", "kaki-kaki motor", 10000, 70000, 5),
    ("SRV-0010", "Jasa Kolter & Stes Mesin", "servis mesin", 30000, 150000, 5),
    ("SRV-0011", "Jasa Bersihin Pelek & Cek Nitrogen", "ban & pelek", 2000, 15000, 5),
    ("SRV-0012", "Jasa Pasang Ban Mobil & Potong Dasar", "pasang ban mobil", 5000, 35000, 5),
    ("SRV-0013", "Jasa Balik Ban Luar & Pasang Pentil", "ban & pelek", 2000, 25000, 5),
    ("SRV-0014", "Jasa Pasang Sil Sok, Laher & Karet Tromol", "kaki-kaki motor", 3000, 30000, 5),
    ("SRV-0015", "Jasa Servis CVT / Ganti V-Belt & Roller", "cvt & matic", 5000, 35000, 5),
    ("SRV-0016", "Jasa Pasang Kelistrikan, Kiprok & Lampu", "aki & kelistrikan", 2000, 25000, 5),
    ("SRV-0017", "Jasa Kuras & Ganti Air Radiator", "pendingin mesin", 5000, 25000, 5),
    ("SRV-0018", "Jasa Las Ringan & Perbaikan Rangka", "las & bodi", 5000, 25000, 5),
    ("SRV-0019", "Jasa Cat Pilok Pelek / Bodi Ringan", "cat & bodi", 8000, 30000, 5),
    ("SRV-0020", "Jasa Tambal & Pindah Ban Mobil", "ban mobil", 5000, 40000, 5),
]

# 36 SKU merek & ukuran nyata yang tercatat di buku harian / daftar order Sumber Urip
EXTRA_PRODUCTS = [
    # Ban motor FDR, Maxxis, Indotire (hal. 61, 63, 73)
    ("BNM-0208", "FDR Sport XR Evo 90/80-17 Tubeless", "Ban motor", "ban luar tubeless", "FDR", "90/80-17", 235000, 295000, 12, 3),
    ("BNM-0209", "FDR Sport XR Evo 100/80-17 Tubeless", "Ban motor", "ban luar tubeless", "FDR", "100/80-17", 285000, 355000, 12, 3),
    ("BNM-0210", "FDR Sport XR Evo 110/70-17 Tubeless", "Ban motor", "ban luar tubeless", "FDR", "110/70-17", 315000, 395000, 12, 2),
    ("BNM-0211", "FDR Sport XR Evo 130/70-17 Tubeless", "Ban motor", "ban luar tubeless", "FDR", "130/70-17", 380000, 475000, 12, 2),
    ("BNM-0212", "FDR Genzi Pro 90/80-17 Tubetype", "Ban motor", "ban luar tubetype", "FDR", "90/80-17", 205000, 255000, 12, 3),
    ("BNM-0213", "FDR Sport MP27 90/80-14 Tubeless", "Ban motor", "ban luar tubeless", "FDR", "90/80-14", 225000, 280000, 12, 3),
    ("BNM-0214", "Maxxis Victra S98 110/70-13 Tubeless", "Ban motor", "ban luar tubeless", "Maxxis", "110/70-13", 265000, 330000, 12, 3),
    ("BNM-0215", "Maxxis Victra S98 130/70-13 Tubeless", "Ban motor", "ban luar tubeless", "Maxxis", "130/70-13", 335000, 415000, 12, 3),
    ("BNM-0216", "Maxxis Victra S98 140/70-13 Tubeless", "Ban motor", "ban luar tubeless", "Maxxis", "140/70-13", 370000, 460000, 12, 2),
    ("BNM-0217", "Indotire Ban Dalam Motor 275-17", "Ban motor", "ban dalam", "Indotire", "275-17", 32000, 44000, 12, 6),
    ("BNM-0218", "Indotire Ban Dalam Motor 275-14", "Ban motor", "ban dalam", "Indotire", "275-14", 30000, 41000, 12, 6),
    ("BNM-0219", "Indotire Ban Dalam Motor 300-17", "Ban motor", "ban dalam", "Indotire", "300-17", 36000, 49000, 12, 5),
    # Ban mobil niaga ringan GT Radial & Hankook (hal. 1, 5, 18, 22, 63)
    ("BNC-0034", "GT Radial Maxmiler 165 R13", "Ban mobil", "ban luar mobil", "GT Radial", "165 R13", 560000, 650000, 10, 4),
    ("BNC-0035", "GT Radial Super 88N 550-13", "Ban mobil", "ban luar mobil", "GT Radial", "550-13", 480000, 550000, 10, 4),
    ("BNC-0036", "GT Radial Super 640-13", "Ban mobil", "ban luar mobil", "GT Radial", "640-13", 565000, 655000, 10, 3),
    ("BNC-0037", "GT Radial 155/80R12", "Ban mobil", "ban luar mobil", "GT Radial", "155/80R12", 425000, 495000, 10, 4),
    ("BNC-0038", "Hankook Kinergy Eco2 175/70R13", "Ban mobil", "ban luar mobil", "Hankook", "175/70R13", 590000, 685000, 10, 3),
    ("BNC-0039", "Hankook Kinergy Eco2 185/65R15", "Ban mobil", "ban luar mobil", "Hankook", "185/65R15", 685000, 795000, 10, 3),
    ("BNC-0040", "Hankook Dynapro 215/55R17", "Ban mobil", "ban luar mobil", "Hankook", "215/55R17", 820000, 950000, 10, 2),
    # Oli populer di buku harian & order (hal. 15, 20, 59, 68, 73)
    ("OLI-0046", "SGO Ecstar Matic 0.8 L", "Oli", "oli motor", "SGO Ecstar", "0.8 L", 44000, 54000, 12, 6),
    ("OLI-0047", "SGO Ecstar 1 L", "Oli", "oli motor", "SGO Ecstar", "1 L", 48000, 59000, 12, 5),
    ("OLI-0048", "Pertamina Meditran SC 1 L", "Oli", "oli mobil", "Pertamina Meditran", "1 L", 45000, 56000, 12, 6),
    ("OLI-0049", "Pertamina Prima XP 1 L", "Oli", "oli mobil", "Pertamina Prima", "1 L", 52000, 65000, 12, 6),
    ("OLI-0050", "Evalube Pro Synthetic 0.8 L", "Oli", "oli motor", "Evalube", "0.8 L", 39000, 49000, 12, 6),
    ("OLI-0051", "Evalube 2T Pro 0.7 L", "Oli", "oli motor", "Evalube", "0.7 L", 36000, 46000, 12, 4),
    ("OLI-0052", "Federal Ultratec Matic 0.8 L", "Oli", "oli motor", "Federal Oil", "0.8 L", 38000, 48000, 12, 6),
    # Aki kode spesifik Yuasa & GS Astra di buku (hal. 1, 5, 19, 30, 58)
    ("AKI-0013", "Aki Yuasa NS40 Hybrid 12V 32Ah", "Aki", "aki mobil", "Yuasa", "12V 32Ah", 680000, 795000, 8, 2),
    ("AKI-0014", "Aki Yuasa NS40ZL MF 12V 35Ah", "Aki", "aki mobil", "Yuasa", "12V 35Ah", 715000, 830000, 8, 2),
    ("AKI-0015", "Aki Yuasa NS60 MF 12V 45Ah", "Aki", "aki mobil", "Yuasa", "12V 45Ah", 760000, 890000, 8, 2),
    ("AKI-0016", "Aki Yuasa NS70 Hybrid 12V 65Ah", "Aki", "aki mobil", "Yuasa", "12V 65Ah", 960000, 1130000, 8, 2),
    ("AKI-0017", "Aki Yuasa N70Z MF 12V 75Ah", "Aki", "aki mobil", "Yuasa", "12V 75Ah", 1060000, 1250000, 8, 1),
    ("AKI-0018", "Aki Yuasa YTX7L-BS MF 12V 6Ah", "Aki", "aki motor", "Yuasa", "12V 6Ah", 320000, 385000, 8, 2),
    ("AKI-0019", "Aki GS Astra GTZ6V MF 12V 5Ah", "Aki", "aki motor", "GS Astra", "12V 5Ah", 230000, 280000, 8, 3),
    # Perlengkapan, aksesori & kelistrikan dari buku (hal. 10, 33, 73)
    ("ACC-0016", "Pentil Ban Tubeless Kuningan", "Aksesori kendaraan", "ban & pelek", "Aftermarket", "", 10000, 25000, 5, 10),
    ("LNY-0013", "Lap Kanebo & Kit Pengkilap", "Perlengkapan otomotif lainnya", "perawatan kendaraan", "Aftermarket", "", 22000, 45000, 5, 5),
    ("SPM-0045", "Kiprok & Saklar Lampu Indoparts", "Spare part motor", "kelistrikan motor", "Indoparts", "", 48000, 75000, 20, 4),
]

EXTRA_IDS = {x[0] for x in EXTRA_PRODUCTS}

# 1. Baca data mentah dasar (saring baris tambahan agar idempoten)
pr_raw = pd.read_csv(os.path.join(RAW, "products_raw.csv"), dtype=str)
pr_raw = pr_raw[~pr_raw.product_id.str.startswith("SRV-") & ~pr_raw.product_id.isin(EXTRA_IDS)].copy()

tr_raw = pd.read_csv(os.path.join(RAW, "transactions_raw.csv"), dtype=str)
tr_raw = tr_raw[~tr_raw.transaction_id.str.contains(r"-20260[1-7]\d{2}-|-9\d{2}$", regex=True)].copy()

dt_raw = pd.read_csv(os.path.join(RAW, "transaction_details_raw.csv"), dtype=str)
dt_num = dt_raw.detail_id.str.extract(r"DTL-(\d+)")[0].astype(int)
dt_raw = dt_raw[dt_num <= 5546].copy()

iv_raw = pd.read_csv(os.path.join(RAW, "inventory_raw.csv"), dtype=str)
iv_num = iv_raw.inventory_id.str.extract(r"-(\d+)$")[0].astype(int)
iv_raw = iv_raw[iv_num <= 2394].copy()

# Referensi bersih baseline Agu-Okt
pr_clean = pd.read_csv(os.path.join(CLEAN, "products.csv"))
pr_clean = pr_clean[~pr_clean.product_id.str.startswith("SRV-") & ~pr_clean.product_id.isin(EXTRA_IDS)].copy()
cu_clean = pd.read_csv(os.path.join(CLEAN, "customers.csv"))
tr_clean = pd.read_csv(os.path.join(CLEAN, "transactions.csv"))
tr_clean = tr_clean[~tr_clean.transaction_id.str.contains(r"-20260[1-7]\d{2}-|-9\d{2}$", regex=True)].copy()
dt_clean = pd.read_csv(os.path.join(CLEAN, "transaction_details.csv"))
dt_clean = dt_clean[dt_clean.detail_id.str.extract(r"DTL-(\d+)")[0].astype(int) <= 5546].copy()
iv_clean = pd.read_csv(os.path.join(CLEAN, "inventory.csv"))
iv_clean = iv_clean[iv_clean.inventory_id.str.extract(r"-(\d+)$")[0].astype(int) <= 2394].copy()

# 2. Susun tambahan produk fisik (36 SKU) + layanan jasa servis (20 item)
add_raw_rows, add_clean_rows = [], []
for pid, name, cat, subcat, brand, sz, cost, sell, disc_max, min_s in EXTRA_PRODUCTS:
    row = {
        "product_id": pid, "product_name": name, "category": cat, "subcategory": subcat,
        "brand": brand, "size_spec": sz, "cost_price": str(cost), "selling_price": str(sell),
        "discount_percentage": str(disc_max), "minimum_stock": str(min_s), "is_synthetic": "True",
        "selling_price_source": "buku_kas_sumber_urip (referensi foto & harga pasar)",
        "discount_rule_source": "owner_info" if cat in ("Ban motor", "Ban mobil", "Oli", "Spare part motor") else "simulation_assumption",
        "marked_in_photo": "", "verify_note": "",
    }
    add_raw_rows.append(row)
    add_clean_rows.append({**row, "cost_price": cost, "selling_price": sell, "discount_percentage": disc_max, "minimum_stock": min_s, "is_synthetic": True})

for pid, name, subcat, cost, sell, disc_max in SERVICES:
    row = {
        "product_id": pid, "product_name": name, "category": "Jasa servis", "subcategory": subcat,
        "brand": "Sumber Urip", "size_spec": "", "cost_price": str(cost), "selling_price": str(sell),
        "discount_percentage": str(disc_max), "minimum_stock": "0", "is_synthetic": "True",
        "selling_price_source": "buku_kas_sumber_urip (referensi foto)",
        "discount_rule_source": "simulation_assumption", "marked_in_photo": "", "verify_note": "",
    }
    add_raw_rows.append(row)
    add_clean_rows.append({**row, "cost_price": cost, "selling_price": sell, "discount_percentage": disc_max, "minimum_stock": 0, "is_synthetic": True})

pr_raw_out = pd.concat([pr_raw, pd.DataFrame(add_raw_rows)], ignore_index=True)
pr_all = pd.concat([pr_clean, pd.DataFrame(add_clean_rows)], ignore_index=True)
prod_lookup = pr_all.set_index("product_id").to_dict("index")

phys_pids = pr_all[pr_all.category != "Jasa servis"].product_id.tolist()
extra_phys_pids = [x[0] for x in EXTRA_PRODUCTS]
zero_sale_pids = sorted((set(pr_clean.product_id) - set(dt_clean.product_id)))

# Bobot popularitas produk fisik (SKU baru diberi bobot populer realistis agar sering muncul)
pop_s = dt_clean.groupby("product_id").quantity.sum().reindex(phys_pids, fill_value=0).astype(float)
med_pop = float(pop_s[pop_s > 0].median())
for ep in extra_phys_pids:
    pop_s[ep] = med_pop * 1.4
pop_s[pop_s == 0] = 2.0
pop_probs = pop_s.values / pop_s.values.sum()

srv_pids = [s[0] for s in SERVICES]
srv_probs = np.array([
    0.16, 0.10, 0.12, 0.06, 0.06, 0.08, 0.05, 0.04, 0.02, 0.015,
    0.025, 0.02, 0.03, 0.04, 0.05, 0.04, 0.03, 0.02, 0.02, 0.02,
])
srv_probs = srv_probs / srv_probs.sum()

BR_NAMES = {
    "BR01": ["Padang Kerta", "padang kerta", "Sumber Urip 1", "Pdg Kerta"],
    "BR02": ["Jalan Nenas", "jl nenas", "Sumber Urip 2", "Jln Nenas"],
    "BR03": ["Paye", "paye", "Sumber Urip 3", "Cabang Paye"],
}
MON_ID = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "Mei", 6: "Jun", 7: "Jul", 8: "Agu", 9: "Sep", 10: "Okt"}

cu_by_type = {t: cu_clean[cu_clean.customer_type == t].customer_id.tolist() for t in cu_clean.customer_type.unique()}
cu_fee = cu_clean.set_index("customer_id").partner_fee_pct.to_dict()

# Pengali musiman per bulan mengacu langsung pada buku rekap bulanan 2026 (PDF 2):
# Jan=342.6jt (0.76), Feb=323.5jt (0.72), Mar=376.5jt (0.84), Apr=369.5jt (0.82),
# Mei=424.7jt (0.94), Jun=359.8jt (0.80), Jul=346.9jt (0.77) vs Agu=450.9jt
MONTH_MULT = {1: 0.76, 2: 0.72, 3: 0.84, 4: 0.82, 5: 0.94, 6: 0.80, 7: 0.77}
DOW_MULT = {0: 0.95, 1: 0.95, 2: 0.95, 3: 1.00, 4: 1.15, 5: 1.25, 6: 0.55}
# Hari libur tercatat di buku 2026: 1 Jan, 7 Feb, 18-19 Mar (Kecange & Nyepi), 17 Jun (Galungan), 27 Jun (Kuningan)
HOLIDAY_CLOSED = {"2026-01-01", "2026-02-07", "2026-03-18", "2026-03-19"}
HOLIDAY_QUIET = {"2026-06-17", "2026-06-27"}

new_tx_raw, new_dt_raw = [], []
new_tx_clean_records, new_dt_clean_records = [], []
dt_counter = 5547

def fmt_date_dirty(ts):
    r = rng.random()
    if r < 0.72:
        return ts.strftime("%Y-%m-%d")
    elif r < 0.90:
        return ts.strftime("%d/%m/%Y")
    return f"{ts.day:02d}-{MON_ID[ts.month]}-{ts.year}"

def pick_customer(branch_id):
    r = rng.random()
    if r < 0.71:
        return "umum", "retail", "CUS-0000"
    elif r < 0.92:
        cands = cu_clean[(cu_clean.customer_type == "rekanan") & (cu_clean.preferred_branch_id == branch_id)].customer_id.tolist()
        return "rekanan", "rekanan", str(rng.choice(cands if cands else cu_by_type["rekanan"]))
    elif r < 0.98:
        return "keluarga", "retail", str(rng.choice(cu_by_type["keluarga"]))
    return "pemerintah", "pemerintah_inaproc", str(rng.choice(cu_by_type["pemerintah"]))

def make_detail_line(tid, pid, qty, ctype):
    global dt_counter
    info = prod_lookup[pid]
    up = int(info["selling_price"])
    cp = int(info["cost_price"])
    max_d = float(info["discount_percentage"])
    if ctype in ("rekanan", "keluarga"):
        pct = max_d
    elif ctype == "pemerintah":
        pct = round(max_d * float(rng.uniform(0.65, 0.85)), 1)
    else:
        pct = round(max_d * float(rng.uniform(0.15, 0.60)), 1) if rng.random() < 0.40 else 0.0
    gross_line = qty * up
    disc_raw = gross_line * pct / 100.0
    disc = int(min(np.floor(gross_line * max_d / 100.0), round(disc_raw / 100.0) * 100)) if pct > 0 else 0
    sub = gross_line - disc
    cost_sub = qty * cp
    prof = sub - cost_sub
    did = f"DTL-{dt_counter:06d}"
    dt_counter += 1
    raw_row = {
        "detail_id": did, "transaction_id": tid, "product_id": pid,
        "quantity": str(qty), "unit_price": str(up), "discount": str(disc),
        "discount_percentage_applied": str(pct), "subtotal": str(sub),
        "cost_subtotal": str(cost_sub), "profit": str(prof),
        "product_name_input": info["product_name"].lower(),
    }
    clean_row = {
        "detail_id": did, "transaction_id": tid, "product_id": pid,
        "quantity": qty, "unit_price": up, "discount": disc,
        "discount_percentage_applied": pct, "subtotal": sub,
        "cost_subtotal": cost_sub, "profit": prof,
    }
    return raw_row, clean_row

def add_transaction(date_ts, branch_id, seq, forced_items=None):
    tid = f"TRX-{branch_id}-{date_ts.strftime('%Y%m%d')}-{seq:03d}"
    ctype, ttype, cid = pick_customer(branch_id)
    if forced_items is not None:
        items = forced_items
    else:
        n_lines = int(rng.choice([1, 2, 3, 4], p=[0.42, 0.34, 0.17, 0.07]))
        chosen = list(rng.choice(phys_pids, size=n_lines, replace=False, p=pop_probs))
        items = []
        for pid in chosen:
            cat = prod_lookup[pid]["category"]
            if cat in ("Ban motor", "Ban mobil"):
                q = int(rng.choice([1, 2, 4], p=[0.60, 0.32, 0.08]))
            elif cat == "Oli":
                q = int(rng.choice([1, 2, 3, 6, 12], p=[0.45, 0.25, 0.12, 0.10, 0.08]))
            else:
                q = int(rng.choice([1, 2, 3, 4], p=[0.55, 0.25, 0.12, 0.08]))
            items.append((pid, q))
        if rng.random() < 0.32:
            spid = str(rng.choice(srv_pids, p=srv_probs))
            sq = int(rng.choice([1, 2], p=[0.85, 0.15]))
            items.append((spid, sq))

    d_raws, d_cleans = [], []
    for pid, q in items:
        dr, dc = make_detail_line(tid, pid, q, ctype)
        d_raws.append(dr)
        d_cleans.append(dc)

    gross = sum(x["quantity"] * x["unit_price"] for x in d_cleans)
    disc = sum(x["discount"] for x in d_cleans)
    net = sum(x["subtotal"] for x in d_cleans)
    cost = sum(x["cost_subtotal"] for x in d_cleans)
    titems = sum(x["quantity"] for x in d_cleans)
    fee_pct = float(cu_fee.get(cid, 0.0))
    other = int(round(net * fee_pct / 100.0) * 100) if fee_pct > 0 else 0
    gp = net - cost - other

    b_label = str(rng.choice(BR_NAMES[branch_id])) if rng.random() < 0.35 else BR_NAMES[branch_id][0]
    new_tx_raw.append({
        "transaction_id": tid, "transaction_date": fmt_date_dirty(date_ts),
        "transaction_type": ttype.upper() if rng.random() < 0.15 else ttype,
        "customer_type": ctype.capitalize() if rng.random() < 0.25 else ctype,
        "customer_id": cid, "total_items": str(titems), "gross_amount": str(gross),
        "discount_amount": str(disc), "net_amount": str(net), "total_cost": str(cost),
        "other_cost": str(other), "gross_profit": str(gp), "data_source": "synthetic", "branch": b_label,
    })
    new_tx_clean_records.append({
        "transaction_id": tid, "transaction_date": date_ts.strftime("%Y-%m-%d"),
        "branch_id": branch_id, "transaction_type": ttype, "customer_type": ctype,
        "customer_id": cid, "total_items": titems, "gross_amount": gross,
        "discount_amount": disc, "net_amount": net, "total_cost": cost,
        "other_cost": other, "gross_profit": gp, "data_source": "synthetic",
    })
    new_dt_raw.extend(d_raws)
    new_dt_clean_records.extend(d_cleans)

# 3A. Generate transaksi Januari - Juli 2026 (7 bulan)
BASE_TX_DAY = {"BR01": 14.5, "BR02": 6.4, "BR03": 9.6}
for d in pd.date_range("2026-01-01", "2026-07-31"):
    ds_str = d.strftime("%Y-%m-%d")
    if ds_str in HOLIDAY_CLOSED:
        continue
    mm = MONTH_MULT[d.month]
    dm = DOW_MULT[d.dayofweek] * (0.15 if ds_str in HOLIDAY_QUIET else 1.0)
    for bid, base in BASE_TX_DAY.items():
        n_tx = int(rng.poisson(max(0.5, base * mm * dm)))
        for seq in range(1, n_tx + 1):
            add_transaction(d, bid, seq)

# 3B. Tambahkan transaksi Jasa Servis + 36 SKU baru di periode Agu-Okt 2026
for d in pd.date_range("2026-08-01", "2026-10-31"):
    dm = DOW_MULT[d.dayofweek]
    for bid in ("BR01", "BR02", "BR03"):
        n_tx_extra = int(rng.poisson((4.2 if bid == "BR01" else (2.7 if bid == "BR03" else 1.9)) * dm))
        for k in range(n_tx_extra):
            seq = 900 + k + 1
            items = []
            # Gabungkan item dari 36 SKU baru (~45%) atau jasa servis murni (~55%)
            if rng.random() < 0.45:
                ep = str(rng.choice(extra_phys_pids))
                cat = prod_lookup[ep]["category"]
                q = int(rng.choice([1, 2], p=[0.7, 0.3])) if cat != "Oli" else int(rng.choice([1, 2, 3], p=[0.5, 0.3, 0.2]))
                items.append((ep, q))
                if rng.random() < 0.55:
                    items.append((str(rng.choice(srv_pids, p=srv_probs)), 1))
            else:
                n_s = int(rng.choice([1, 2], p=[0.78, 0.22]))
                for spid in rng.choice(srv_pids, size=n_s, replace=False, p=srv_probs):
                    items.append((str(spid), 1))
            add_transaction(d, bid, seq, forced_items=items)

# 3C. Pastikan seluruh produk yang sebelumnya 0 penjualan aktif terjual
zero_dates = pd.date_range("2026-01-10", "2026-10-25", periods=len(zero_sale_pids))
for idx, (zpid, zd) in enumerate(zip(zero_sale_pids, zero_dates)):
    zd = pd.Timestamp(zd).normalize()
    if zd.strftime("%Y-%m-%d") in HOLIDAY_CLOSED:
        zd += pd.Timedelta(days=2)
    bid = ["BR01", "BR03", "BR02"][idx % 3]
    seq = 960 + (idx % 35)
    qty = int(rng.choice([1, 2], p=[0.75, 0.25]))
    spid = "SRV-0001" if prod_lookup[zpid]["category"] == "Ban motor" else "SRV-0012"
    add_transaction(zd, bid, seq, forced_items=[(zpid, qty), (spid, 1)])

tr_raw_out = pd.concat([tr_raw, pd.DataFrame(new_tx_raw)], ignore_index=True)
dt_raw_out = pd.concat([dt_raw, pd.DataFrame(new_dt_raw)], ignore_index=True)

tr_all_clean = pd.concat([tr_clean, pd.DataFrame(new_tx_clean_records)], ignore_index=True)
dt_all_clean = pd.concat([dt_clean, pd.DataFrame(new_dt_clean_records)], ignore_index=True)

# 4. Bangun inventaris 10 bulan penuh (Jan-Okt 2026) untuk 426 produk fisik x 3 cabang = 1.278 kombinasi/bulan
fact_all = dt_all_clean.merge(tr_all_clean[["transaction_id", "transaction_date", "branch_id"]], on="transaction_id")
fact_all["ym"] = fact_all.transaction_date.str[:7]
sales_ym = fact_all.groupby(["ym", "branch_id", "product_id"]).quantity.sum().to_dict()

MONTHS = [f"2026-{m:02d}" for m in range(1, 11)]
MONTH_END = {ym: f"{ym}-{calendar.monthrange(2026, int(ym[5:]))[1]:02d}" for ym in MONTHS}

iv_existing = iv_clean.set_index(["branch_id", "product_id", iv_clean.stock_date.str[:7]])
existing_pairs = set(zip(iv_clean.branch_id, iv_clean.product_id))

inv_target = {}
for bid in ("BR01", "BR02", "BR03"):
    for pid in phys_pids:
        min_s = int(prod_lookup[pid]["minimum_stock"])
        if (bid, pid) in existing_pairs:
            aug_init = int(iv_existing.loc[(bid, pid, "2026-08"), "initial_stock"])
            outs_pre = [int(sales_ym.get((ym, bid, pid), 0)) for ym in MONTHS[:7]]
            init_jan = max(min_s + 2, aug_init + int(rng.integers(-2, 5)))
            cur = max(0, init_jan)
            ins_pre = []
            for idx_m, out_m in enumerate(outs_pre):
                if idx_m < 6:
                    in_m = max(0, (min_s + out_m + int(rng.integers(1, 5))) - cur) if cur - out_m < min_s else 0
                else:
                    in_m = max(0, aug_init - (cur - out_m))
                ins_pre.append(in_m)
                cur = cur + in_m - out_m
            if cur != aug_init:
                diff = cur - aug_init
                for k_rev in range(5, -1, -1):
                    take = min(diff, ins_pre[k_rev])
                    ins_pre[k_rev] -= take
                    diff -= take
                init_jan = max(0, init_jan - diff)
                cur = init_jan
                for idx_m in range(7):
                    if cur + ins_pre[idx_m] - outs_pre[idx_m] < 0:
                        ins_pre[idx_m] += -(cur + ins_pre[idx_m] - outs_pre[idx_m])
                    cur = cur + ins_pre[idx_m] - outs_pre[idx_m]
                if cur < aug_init:
                    ins_pre[6] += (aug_init - cur)
                    cur = aug_init
                elif cur > aug_init:
                    aug_init = cur

            cur = init_jan
            for ym, in_m, out_m in zip(MONTHS[:7], ins_pre, outs_pre):
                end_m = cur + in_m - out_m
                inv_target[(bid, pid, ym)] = dict(initial=cur, stock_in=in_m, stock_out=out_m, ending=end_m)
                cur = end_m

            for ym in MONTHS[7:]:
                orig_in = int(iv_existing.loc[(bid, pid, ym), "stock_in"])
                out_m = int(sales_ym.get((ym, bid, pid), 0))
                in_m = orig_in if cur + orig_in - out_m >= 0 else (out_m - cur + min_s)
                end_m = cur + in_m - out_m
                inv_target[(bid, pid, ym)] = dict(initial=cur, stock_in=in_m, stock_out=out_m, ending=end_m)
                cur = end_m
        else:
            cur = max(min_s, int(rng.integers(2, 10)))
            for ym in MONTHS:
                out_m = int(sales_ym.get((ym, bid, pid), 0))
                in_m = max(0, min_s + out_m - cur + int(rng.integers(0, 4))) if (cur - out_m < min_s and rng.random() < 0.75) else 0
                if cur + in_m - out_m < 0:
                    in_m = out_m - cur + min_s
                end_m = cur + in_m - out_m
                inv_target[(bid, pid, ym)] = dict(initial=cur, stock_in=in_m, stock_out=out_m, ending=end_m)
                cur = end_m

iv_existing_lookup = iv_clean.set_index(["branch_id", "product_id", iv_clean.stock_date.str[:7]])["inventory_id"].to_dict()
iv_raw_rows = iv_raw.to_dict("records")
for r in iv_raw_rows:
    ym = r["inventory_id"].split("-")[1][:4] + "-" + r["inventory_id"].split("-")[1][4:6]
    key = (r["branch_id"], r["product_id"], ym)
    if key in inv_target:
        tgt = inv_target[key]
        orig_row = iv_existing.loc[(r["branch_id"], r["product_id"], ym)]
        if tgt["initial"] != int(orig_row["initial_stock"]) or tgt["stock_in"] != int(orig_row["stock_in"]):
            r["initial_stock"] = str(tgt["initial"])
            if str(r["stock_in"]).strip() != "-" or tgt["stock_in"] > 0:
                r["stock_in"] = str(tgt["stock_in"])
            r["ending_stock"] = str(tgt["ending"])

inv_seq = 2395
new_inv_rows = []
for ym in MONTHS:
    ym_compact = ym.replace("-", "")
    for bid in ("BR01", "BR02", "BR03"):
        for pid in phys_pids:
            if (bid, pid, ym) in iv_existing_lookup:
                continue
            tgt = inv_target[(bid, pid, ym)]
            new_inv_rows.append({
                "inventory_id": f"INV-{ym_compact}-{inv_seq:05d}",
                "branch_id": bid, "product_id": pid,
                "initial_stock": str(tgt["initial"]), "stock_in": str(tgt["stock_in"]),
                "stock_out": str(tgt["stock_out"]), "ending_stock": str(tgt["ending"]),
                "stock_date": MONTH_END[ym], "data_source": "synthetic",
            })
            inv_seq += 1

iv_raw_out = pd.concat([pd.DataFrame(iv_raw_rows), pd.DataFrame(new_inv_rows)], ignore_index=True)

pr_raw_out.to_csv(os.path.join(RAW, "products_raw.csv"), index=False, encoding="utf-8")
tr_raw_out.to_csv(os.path.join(RAW, "transactions_raw.csv"), index=False, encoding="utf-8")
dt_raw_out.to_csv(os.path.join(RAW, "transaction_details_raw.csv"), index=False, encoding="utf-8")
iv_raw_out.to_csv(os.path.join(RAW, "inventory_raw.csv"), index=False, encoding="utf-8")

print("Selesai memperluas data raw (10 bulan + 36 SKU buku + 20 Jasa Servis):")
print(f"  products_raw.csv            : {len(pr_raw_out):,} baris")
print(f"  transactions_raw.csv        : {len(tr_raw_out):,} baris")
print(f"  transaction_details_raw.csv : {len(dt_raw_out):,} baris")
print(f"  inventory_raw.csv           : {len(iv_raw_out):,} baris")

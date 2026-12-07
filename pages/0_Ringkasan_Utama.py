# -*- coding: utf-8 -*-
"""Halaman Ringkasan Utama: dashboard visual Analitik Penjualan Suku Cadang - Bengkel Sumber Urip."""
from pathlib import Path
import sys
import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.ui_theme import apply_theme

try:
    st.set_page_config(page_title="Dashboard Utama — Sumber Urip", page_icon=":material/two_wheeler:", layout="wide")
except Exception:
    pass

apply_theme(st, padding_top="3.8rem")

HTML = ROOT / "assets" / "dashboard_sumber_urip.html"
if not HTML.exists():
    st.error("File assets/dashboard_sumber_urip.html tidak ditemukan. Jalankan `python tools/build_dashboard_html.py` terlebih dahulu.")
    st.stop()

col_info, col_btn = st.columns([3, 1.3], vertical_alignment="center")
with col_info:
    st.caption("Ringkasan eksekutif (data simulasi referensi Bengkel Sumber Urip, 10 bulan Jan–Okt 2026). Gunakan menu kiri atau tombol di samping untuk filter & unduh data.")
with col_btn:
    st.page_link("pages/1_Eksplorasi_Interaktif.py", label="Buka Eksplorasi Interaktif (Filter & CSV)", icon=":material/bar_chart:", use_container_width=True)

html = HTML.read_text(encoding="utf-8")
components.html(html, height=820, scrolling=True)

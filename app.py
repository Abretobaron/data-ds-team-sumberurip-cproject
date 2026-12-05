# -*- coding: utf-8 -*-
"""Entrypoint utama Streamlit: mengatur navigasi rapi antara Dashboard Utama dan Eksplorasi Interaktif.
Jalankan:  streamlit run app.py"""
import streamlit as st

is_embed = st.query_params.get("embed") == "true"
st.set_page_config(
    page_title="Analitik Suku Cadang Sumber Urip",
    page_icon=":material/two_wheeler:",
    layout="wide",
    initial_sidebar_state="collapsed" if is_embed else "expanded",
)

pg = st.navigation(
    [
        st.Page("pages/0_Ringkasan_Utama.py", title="Dashboard Utama", icon=":material/two_wheeler:", default=True),
        st.Page("pages/1_Eksplorasi_Interaktif.py", title="Eksplorasi Interaktif", icon=":material/bar_chart:"),
    ]
)
pg.run()

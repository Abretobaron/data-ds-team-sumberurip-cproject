# -*- coding: utf-8 -*-
"""Tema Streamlit selaras Design System Kios Sumber Urip (High-Contrast Hybrid: Dark Slate Shell + Light Workspace)."""

THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;500;600;700&family=Mulish:wght@600;700;800&family=Spline+Sans+Mono:wght@500&display=swap');

html, body, [class*="css"] {{
    font-family: "Instrument Sans", "Segoe UI", system-ui, sans-serif;
}}
h1, h2, h3, [data-testid="stHeadingWithActionElements"] {{
    font-family: "Mulish", "Instrument Sans", sans-serif !important;
    color: #0F172A;
    letter-spacing: -0.015em;
}}
[data-testid="stAppViewContainer"], .stApp {{
    background-color: #F8FAFC;
    color: #0F172A;
}}
.block-container {{
    padding-top: {padding_top} !important;
    padding-left: 1.25rem !important;
    padding-right: 1.25rem !important;
    padding-bottom: 1.5rem !important;
    max-width: 1380px;
}}

/* Sidebar Dark Slate Shell (#0F172A) serasi dengan web tim FS */
section[data-testid="stSidebar"] {{
    background-color: #0F172A !important;
    border-right: 1px solid #1E293B;
}}
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {{
    color: #F8FAFC !important;
}}
section[data-testid="stSidebar"] label p,
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] span {{
    color: #E2E8F0 !important;
}}
section[data-testid="stSidebar"] .stCaption,
section[data-testid="stSidebar"] small {{
    color: #94A3B8 !important;
}}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {{
    border-radius: 10px;
    margin: 2px 6px;
}}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover,
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:focus,
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:active {{
    background-color: #1E293B !important;
    color: #FFFFFF !important;
}}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover span,
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:focus span,
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:active span {{
    color: #FFFFFF !important;
}}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {{
    background-color: #1E293B !important;
    border: 1px solid #2563EB;
    box-shadow: inset 3px 0 0 #2563EB;
}}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] span {{
    color: #FFFFFF !important;
    font-weight: 600 !important;
}}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] [data-testid="stIconMaterial"] {{
    color: #60A5FA !important;
}}

/* Kontrol input di dalam sidebar gelap (kompatibel localhost & Streamlit Cloud) */
section[data-testid="stSidebar"] [data-baseweb="select"] > div {{
    background-color: #1E293B !important;
    border-color: #334155 !important;
    color: #F8FAFC !important;
}}
section[data-testid="stSidebar"] [data-baseweb="select"] > div > div:first-child {{
    padding-left: 8px !important;
    gap: 4px !important;
}}
section[data-testid="stSidebar"] [data-baseweb="select"] input {{
    background: transparent !important;
    border: 0 !important;
    box-shadow: none !important;
    color: #F8FAFC !important;
}}
section[data-testid="stSidebar"] [data-baseweb="select"] svg {{
    fill: #94A3B8 !important;
    color: #94A3B8 !important;
}}
section[data-testid="stSidebar"] [data-baseweb="input"],
section[data-testid="stSidebar"] [data-baseweb="base-input"],
section[data-testid="stSidebar"] [data-baseweb="input"] > div,
section[data-testid="stSidebar"] [data-baseweb="input"] input,
section[data-testid="stSidebar"] [data-baseweb="base-input"] input {{
    background-color: #1E293B !important;
    border-color: #334155 !important;
    color: #F8FAFC !important;
    -webkit-text-fill-color: #F8FAFC !important;
}}
section[data-testid="stSidebar"] [data-baseweb="input"] svg {{
    fill: #94A3B8 !important;
    color: #94A3B8 !important;
}}
section[data-testid="stSidebar"] [data-baseweb="tag"] {{
    background-color: #2563EB !important;
    color: #FFFFFF !important;
    margin-left: 0 !important;
}}
section[data-testid="stSidebar"] [data-baseweb="tag"] span,
section[data-testid="stSidebar"] [data-baseweb="tag"] svg {{
    color: #FFFFFF !important;
    fill: #FFFFFF !important;
}}
section[data-testid="stSidebar"] button[kind="secondary"] {{
    background-color: #1E293B !important;
    border: 1px solid #334155 !important;
    color: #F8FAFC !important;
}}

/* Kartu metrik & komponen workspace terang */
[data-testid="stMetric"] {{
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 14px 16px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
}}
[data-testid="stMetricLabel"] p {{
    color: #475569 !important;
    font-weight: 500;
    font-size: 0.85rem !important;
}}
[data-testid="stMetricValue"] {{
    font-family: "Spline Sans Mono", "Instrument Sans", monospace !important;
    color: #0F172A !important;
    font-size: clamp(1.1rem, 1.38vw, 1.5rem) !important;
}}
[data-testid="stMetricValue"] > div {{
    overflow: visible !important;
    text-overflow: clip !important;
    white-space: nowrap !important;
}}

/* Tab & tombol primer Cobalt Blue (#004AC6) */
button[data-baseweb="tab"] {{
    color: #475569 !important;
    font-weight: 600 !important;
}}
button[data-baseweb="tab"][aria-selected="true"] {{
    color: #004AC6 !important;
}}
[data-testid="stPageLink-NavLink"],
.stDownloadButton button,
.stButton button[kind="primary"] {{
    background-color: #004AC6 !important;
    color: #FFFFFF !important;
    border: 0 !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
}}
[data-testid="stPageLink-NavLink"] * {{
    color: #FFFFFF !important;
}}
[data-testid="stPageLink-NavLink"]:hover,
.stDownloadButton button:hover {{
    background-color: #2563EB !important;
}}
iframe {{
    border: 1px solid #E2E8F0 !important;
    border-radius: 16px !important;
    box-shadow: 0 4px 18px rgba(15, 23, 42, 0.06);
}}
</style>
"""


def apply_theme(st_mod, padding_top="3.6rem"):
    """Terapkan Design System Kios Sumber Urip (Dark Slate Sidebar + Light Workspace) ke halaman Streamlit."""
    st_mod.markdown(THEME_CSS.format(padding_top=padding_top), unsafe_allow_html=True)

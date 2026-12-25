from datetime import datetime, timezone, timedelta
import html
import importlib
import os
import re
import textwrap
import streamlit as st
import streamlit.components.v1 as components
import database
import report_utils

# Pastikan modul database ikut ter-reload saat file database.py berubah (anti-cache di Streamlit Cloud)
_db_file = getattr(database, "__file__", None)
if _db_file and os.path.exists(_db_file):
    _db_mtime = os.path.getmtime(_db_file)
    if (
        st.session_state.get("_db_mtime") != _db_mtime
        or not hasattr(database, "get_tutors")
        or not hasattr(database, "get_students")
        or not hasattr(database, "get_billing_summary")
        or not hasattr(database, "publish_bills_for_period")
        or not hasattr(database, "get_dashboard_schedules")
        or not hasattr(database, "inject_dashboard_siswa_kpi_html")
        or not hasattr(database, "get_dashboard_billing_stats")
        or not hasattr(database, "strip_dashboard_kpi_row")
        or not hasattr(database, "set_program_price")
        or not hasattr(database, "get_default_due_date")
        or not hasattr(database, "inject_dashboard_spp_monitoring_html")
        or not hasattr(database, "get_inhal_schedules")
        or not hasattr(database, "add_inhal_schedule")
        or not hasattr(database, "get_indonesian_day_name")
        or not hasattr(database, "next_weekday_date")
    ):
        importlib.reload(database)
        st.session_state["_db_mtime"] = _db_mtime

_rep_file = getattr(report_utils, "__file__", None)
if _rep_file and os.path.exists(_rep_file):
    _rep_mtime = os.path.getmtime(_rep_file)
    if st.session_state.get("_rep_mtime") != _rep_mtime or not hasattr(report_utils, "export_bills_excel"):
        importlib.reload(report_utils)
        st.session_state["_rep_mtime"] = _rep_mtime

# =============================================================================
# 1. KONFIGURASI HALAMAN STREAMLIT
# =============================================================================
st.set_page_config(
    page_title="Optimatika · Bimbel Admin",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS: Presisi 100% sesuai public/program.html & public/css/style.css
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
    @import url('https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css');

    :root {
        color-scheme: light !important;
        --sidebar-bg: #131f38;
        --sidebar-hover: rgba(255, 255, 255, 0.08);
        --sidebar-text: #8ea3c7;
        --sidebar-active-bg: #ffffff;
        --sidebar-active-text: #131f38;
        --primary-blue: #1e50bb;
        --primary-hover: #173fa0;
        --bg-main: #f5f7fb;
        --card-bg: #ffffff;
        --card-border: #f0f4f8;
        --text-dark: #121826;
        --text-muted: #64748b;
        --text-table-head: #8292a8;
        --danger-border: #fecaca;
        --danger-text: #dc2626;
        --danger-bg-hover: #fee2e2;
    }

    html, body, [class*="css"], .stApp, button, input, select, textarea {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
    }

    .stApp,
    [data-testid="stAppViewContainer"],
    section[data-testid="stMain"] {
        background-color: var(--bg-main) !important;
        color: var(--text-dark) !important;
        color-scheme: light !important;
    }

    /* Paksa warna teks semua input & selectbox selalu hitam (#000000) di semua device/dark mode */
    [data-testid="stAppViewContainer"] input,
    [data-testid="stAppViewContainer"] textarea,
    [data-testid="stAppViewContainer"] select,
    div[data-baseweb="input"] input,
    div[data-baseweb="base-input"] input,
    div[data-baseweb="textarea"] textarea,
    div[data-testid="stTextInput"] input,
    div[data-testid="stNumberInput"] input,
    div[data-testid="stDateInput"] input,
    div[data-testid="stTimeInput"] input {
        background-color: #ffffff !important;
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        caret-color: #000000 !important;
        color-scheme: light !important;
    }

    [data-testid="stAppViewContainer"] input:disabled,
    div[data-baseweb="input"] input:disabled {
        background-color: #f8fafc !important;
        color: #334155 !important;
        -webkit-text-fill-color: #334155 !important;
    }

    [data-testid="stAppViewContainer"] input::placeholder,
    [data-testid="stAppViewContainer"] textarea::placeholder,
    div[data-baseweb="input"] input::placeholder {
        color: #94a3b8 !important;
        -webkit-text-fill-color: #94a3b8 !important;
        opacity: 1 !important;
    }

    div[data-testid="stTextInputRootElement"],
    div[data-testid="stNumberInputContainer"],
    div[data-baseweb="input"],
    div[data-baseweb="base-input"] {
        background-color: #ffffff !important;
        color: #000000 !important;
    }

    div[data-testid="stTextInput"]:not(div[data-testid="stForm"] *):not(div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) *) div[data-testid="stTextInputRootElement"],
    div[data-testid="stNumberInput"]:not(div[data-testid="stForm"] *):not(div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) *) div[data-testid="stNumberInputContainer"],
    div[data-testid="stDateInput"] div[data-baseweb="input"] {
        background-color: #ffffff !important;
        border: 1.5px solid #e2e8f0 !important;
        border-radius: 10px !important;
        min-height: 44px !important;
        color: #000000 !important;
    }

    div[data-baseweb="select"] > div {
        background-color: #ffffff !important;
        color: #000000 !important;
        border: 1.5px solid #e2e8f0 !important;
        border-radius: 10px !important;
        min-height: 44px !important;
    }

    div[data-baseweb="select"] span,
    div[data-baseweb="select"] div,
    div[data-baseweb="select"] input {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
    }

    div[data-baseweb="select"] svg {
        fill: #334155 !important;
        color: #334155 !important;
    }

    div[data-baseweb="popover"],
    ul[data-testid="stSelectboxVirtualDropdown"],
    ul[role="listbox"] {
        background-color: #ffffff !important;
        color: #000000 !important;
    }

    ul[role="listbox"] li,
    ul[data-testid="stSelectboxVirtualDropdown"] li {
        color: #000000 !important;
        background-color: #ffffff !important;
    }

    ul[role="listbox"] li:hover,
    ul[data-testid="stSelectboxVirtualDropdown"] li:hover {
        background-color: #eff6ff !important;
        color: #000000 !important;
    }

    /* Sembunyikan chrome bawaan Streamlit agar bersih seperti halaman web asli */
    header[data-testid="stHeader"] {
        background: transparent !important;
        border: none !important;
    }
    #MainMenu,
    footer,
    [data-testid="stDecoration"],
    [data-testid="stToolbarActions"],
    [data-testid="stAppDeployButton"] {
        display: none !important;
    }

    /* Padding area konten utama persis .main-wrapper (36px 44px) */
    [data-testid="stAppViewBlockContainer"],
    [data-testid="stMainBlockContainer"],
    .block-container {
        padding: 36px 44px 48px 44px !important;
        max-width: 100% !important;
    }

    /* ----------------- SIDEBAR DEEP NAVY (260px) ----------------- */
    section[data-testid="stSidebar"] {
        background-color: var(--sidebar-bg) !important;
        width: 260px !important;
        min-width: 260px !important;
        max-width: 260px !important;
        border-right: none !important;
    }

    @media (min-width: 992px) {
        section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] {
            display: none !important;
            height: 0 !important;
            min-height: 0 !important;
            padding: 0 !important;
            margin: 0 !important;
        }
    }

    section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
        padding: 24px 16px !important;
        min-height: 100vh !important;
        display: flex !important;
        flex-direction: column !important;
    }

    section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] > div {
        flex: 1 1 auto !important;
        display: flex !important;
        flex-direction: column !important;
    }

    section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"] {
        flex: 1 1 auto !important;
        display: flex !important;
        flex-direction: column !important;
        gap: 6px !important;
    }

    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        margin: 0 !important;
    }

    .brand-container {
        padding: 8px 12px 26px 12px;
    }

    .brand-title {
        font-size: 19px;
        font-weight: 700;
        color: #ffffff;
        letter-spacing: -0.2px;
        display: flex;
        align-items: center;
        gap: 4px;
    }

    .brand-sub {
        font-weight: 400;
        color: var(--sidebar-text);
    }

    /* Tombol Menu Sidebar tanpa radio dot */
    section[data-testid="stSidebar"] div[data-testid="stButton"] {
        margin: 0 !important;
    }

    section[data-testid="stSidebar"] div[data-testid="stButton"] button {
        display: flex !important;
        align-items: center !important;
        justify-content: flex-start !important;
        text-align: left !important;
        width: 100% !important;
    }

    section[data-testid="stSidebar"] div[data-testid="stButton"] button > div,
    section[data-testid="stSidebar"] div[data-testid="stButton"] button [data-testid="stMarkdownContainer"],
    section[data-testid="stSidebar"] div[data-testid="stButton"] button [data-testid="stMarkdownContainer"] p {
        width: auto !important;
        flex: 0 1 auto !important;
        text-align: left !important;
        justify-content: flex-start !important;
        margin-left: 0 !important;
        margin-right: 0 !important;
    }

    section[data-testid="stSidebar"] button[kind="secondary"],
    section[data-testid="stSidebar"] button[data-testid="baseButton-secondary"],
    section[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] {
        background: transparent !important;
        color: var(--sidebar-text) !important;
        border: none !important;
        border-radius: 12px !important;
        padding: 10px 18px !important;
        min-height: 0 !important;
        height: auto !important;
        width: 100% !important;
        justify-content: flex-start !important;
        text-align: left !important;
        box-shadow: none !important;
        transition: all 0.2s ease !important;
    }

    section[data-testid="stSidebar"] button[kind="secondary"] p,
    section[data-testid="stSidebar"] button[data-testid="baseButton-secondary"] p,
    section[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] p {
        color: var(--sidebar-text) !important;
        font-size: 14.5px !important;
        font-weight: 500 !important;
        line-height: 1.4 !important;
        margin: 0 !important;
    }

    section[data-testid="stSidebar"] button[kind="secondary"]:hover,
    section[data-testid="stSidebar"] button[data-testid="baseButton-secondary"]:hover,
    section[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]:hover {
        background-color: var(--sidebar-hover) !important;
        color: #ffffff !important;
    }

    section[data-testid="stSidebar"] button[kind="secondary"]:hover p,
    section[data-testid="stSidebar"] button[data-testid="baseButton-secondary"]:hover p,
    section[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]:hover p {
        color: #ffffff !important;
    }

    /* Menu Aktif (Pill Putih) */
    section[data-testid="stSidebar"] button[kind="primary"],
    section[data-testid="stSidebar"] button[data-testid="baseButton-primary"],
    section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {
        background-color: var(--sidebar-active-bg) !important;
        color: var(--sidebar-active-text) !important;
        border: none !important;
        border-radius: 12px !important;
        padding: 10px 18px !important;
        min-height: 0 !important;
        height: auto !important;
        width: 100% !important;
        justify-content: flex-start !important;
        text-align: left !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08) !important;
        transition: all 0.2s ease !important;
    }

    section[data-testid="stSidebar"] button[kind="primary"] p,
    section[data-testid="stSidebar"] button[data-testid="baseButton-primary"] p,
    section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] p {
        color: var(--sidebar-active-text) !important;
        font-size: 14.5px !important;
        font-weight: 600 !important;
        line-height: 1.4 !important;
        margin: 0 !important;
    }

    /* Footer Keluar di bagian paling bawah sidebar */
    section[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.sidebar-footer-divider),
    section[data-testid="stSidebar"] [data-testid="element-container"]:has(.sidebar-footer-divider) {
        margin-top: auto !important;
        padding-top: 16px !important;
        border-top: 1px solid rgba(255, 255, 255, 0.06) !important;
    }

    .sidebar-footer-divider {
        height: 0;
        margin: 0;
        padding: 0;
    }

    section[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.sidebar-footer-divider) + [data-testid="stElementContainer"] button,
    section[data-testid="stSidebar"] [data-testid="element-container"]:has(.sidebar-footer-divider) + [data-testid="element-container"] button {
        padding: 8px 12px !important;
        border-radius: 8px !important;
        gap: 10px !important;
    }

    section[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.sidebar-footer-divider) + [data-testid="stElementContainer"] button p,
    section[data-testid="stSidebar"] [data-testid="element-container"]:has(.sidebar-footer-divider) + [data-testid="element-container"] button p {
        font-size: 14px !important;
        font-weight: 500 !important;
    }

    section[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.sidebar-footer-divider) + [data-testid="stElementContainer"] button::before,
    section[data-testid="stSidebar"] [data-testid="element-container"]:has(.sidebar-footer-divider) + [data-testid="element-container"] button::before {
        content: "";
        display: inline-block;
        width: 15px;
        height: 15px;
        flex-shrink: 0;
        background-color: currentColor;
        -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath fill-rule='evenodd' d='M6 12.5a.5.5 0 0 0 .5.5h8a.5.5 0 0 0 .5-.5v-9a.5.5 0 0 0-.5-.5h-8a.5.5 0 0 0-.5.5v2a.5.5 0 0 1-1 0v-2A1.5 1.5 0 0 1 6.5 2h8A1.5 1.5 0 0 1 16 3.5v9a1.5 1.5 0 0 1-1.5 1.5h-8A1.5 1.5 0 0 1 5 12.5v-2a.5.5 0 0 1 1 0z'/%3E%3Cpath fill-rule='evenodd' d='M.146 8.354a.5.5 0 0 1 0-.708l3-3a.5.5 0 1 1 .708.708L1.707 7.5H10.5a.5.5 0 0 1 0 1H1.707l2.147 2.146a.5.5 0 0 1-.708.708z'/%3E%3C/svg%3E") no-repeat center / contain;
        mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath fill-rule='evenodd' d='M6 12.5a.5.5 0 0 0 .5.5h8a.5.5 0 0 0 .5-.5v-9a.5.5 0 0 0-.5-.5h-8a.5.5 0 0 0-.5.5v2a.5.5 0 0 1-1 0v-2A1.5 1.5 0 0 1 6.5 2h8A1.5 1.5 0 0 1 16 3.5v9a1.5 1.5 0 0 1-1.5 1.5h-8A1.5 1.5 0 0 1 5 12.5v-2a.5.5 0 0 1 1 0z'/%3E%3Cpath fill-rule='evenodd' d='M.146 8.354a.5.5 0 0 1 0-.708l3-3a.5.5 0 1 1 .708.708L1.707 7.5H10.5a.5.5 0 0 1 0 1H1.707l2.147 2.146a.5.5 0 0 1-.708.708z'/%3E%3C/svg%3E") no-repeat center / contain;
    }

    section[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.sidebar-footer-divider) + [data-testid="stElementContainer"] button:hover,
    section[data-testid="stSidebar"] [data-testid="element-container"]:has(.sidebar-footer-divider) + [data-testid="element-container"] button:hover {
        color: #f87171 !important;
        background-color: rgba(239, 68, 68, 0.1) !important;
    }

    section[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.sidebar-footer-divider) + [data-testid="stElementContainer"] button:hover p,
    section[data-testid="stSidebar"] [data-testid="element-container"]:has(.sidebar-footer-divider) + [data-testid="element-container"] button:hover p {
        color: #f87171 !important;
    }

    /* ----------------- TOP HEADER ----------------- */
    .page-title {
        font-size: 28px !important;
        font-weight: 700 !important;
        color: var(--text-dark) !important;
        letter-spacing: -0.5px !important;
        margin: 0 0 6px 0 !important;
        padding: 0 !important;
        line-height: 1.25 !important;
    }

    .page-subtitle {
        color: var(--text-muted) !important;
        font-size: 14px !important;
        margin: 0 0 24px 0 !important;
        padding: 0 !important;
        line-height: 1.5 !important;
    }

    /* ----------------- CARD 1: FORM TAMBAH PROGRAM ----------------- */
    div[data-testid="stForm"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) {
        background-color: var(--card-bg) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 16px !important;
        padding: 24px 28px !important;
        margin-bottom: 24px !important;
        box-shadow: 0 2px 8px rgba(18, 24, 38, 0.02) !important;
    }

    [data-testid="stElementContainer"]:has(.form-card-marker),
    [data-testid="element-container"]:has(.form-card-marker) {
        display: none !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    div[data-testid="stForm"] [data-testid="stVerticalBlock"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) [data-testid="stVerticalBlock"] {
        gap: 0.75rem !important;
    }

    .card-heading {
        font-size: 17px;
        font-weight: 700;
        color: #1e293b;
        margin: 0 0 10px 0;
        line-height: 1.4;
    }

    /* Label input */
    div[data-testid="stForm"] [data-testid="stWidgetLabel"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) [data-testid="stWidgetLabel"] {
        min-height: 20px !important;
        margin-bottom: 6px !important;
    }
    div[data-testid="stForm"] [data-testid="stWidgetLabel"] p,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) [data-testid="stWidgetLabel"] p {
        font-size: 13.5px !important;
        font-weight: 600 !important;
        color: #475569 !important;
        margin: 0 !important;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
    }

    /* Sembunyikan hint "Press Enter to submit form" */
    div[data-testid="InputInstructions"] {
        display: none !important;
    }

    /* Text & Number Input putih bersih dengan border #e2e8f0 */
    div[data-testid="stForm"] div[data-testid="stTextInputRootElement"],
    div[data-testid="stForm"] div[data-testid="stNumberInputContainer"],
    div[data-testid="stForm"] div[data-baseweb="input"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) div[data-testid="stTextInputRootElement"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) div[data-testid="stNumberInputContainer"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) div[data-baseweb="input"] {
        background-color: #ffffff !important;
        border: 1.5px solid #e2e8f0 !important;
        border-radius: 10px !important;
        height: 44px !important;
        min-height: 44px !important;
        box-shadow: none !important;
        transition: border-color 0.15s ease-in-out, box-shadow 0.15s ease-in-out !important;
    }

    div[data-testid="stForm"] div[data-testid="stTextInputRootElement"] div[data-baseweb="input"],
    div[data-testid="stForm"] div[data-testid="stNumberInputContainer"] div[data-baseweb="input"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) div[data-testid="stTextInputRootElement"] div[data-baseweb="input"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) div[data-testid="stNumberInputContainer"] div[data-baseweb="input"] {
        border: none !important;
        height: 41px !important;
        min-height: 41px !important;
    }

    div[data-testid="stForm"] div[data-testid="stTextInputRootElement"]:focus-within,
    div[data-testid="stForm"] div[data-testid="stNumberInputContainer"]:focus-within,
    div[data-testid="stForm"] div[data-baseweb="input"]:focus-within,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) div[data-testid="stTextInputRootElement"]:focus-within,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) div[data-testid="stNumberInputContainer"]:focus-within,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) div[data-baseweb="input"]:focus-within {
        border-color: #2563eb !important;
        box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12) !important;
    }

    div[data-testid="stForm"] div[data-testid="stTextInputRootElement"] div[data-baseweb="input"]:focus-within,
    div[data-testid="stForm"] div[data-testid="stNumberInputContainer"] div[data-baseweb="input"]:focus-within,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) div[data-testid="stTextInputRootElement"] div[data-baseweb="input"]:focus-within,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) div[data-testid="stNumberInputContainer"] div[data-baseweb="input"]:focus-within {
        border: none !important;
        box-shadow: none !important;
    }

    div[data-testid="stForm"] div[data-baseweb="base-input"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) div[data-baseweb="base-input"] {
        background-color: #ffffff !important;
        border: none !important;
    }

    div[data-testid="stForm"] div[data-baseweb="input"] input,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) div[data-baseweb="input"] input {
        background-color: #ffffff !important;
        color: #000000 !important;
        font-size: 14.5px !important;
        padding: 8px 14px !important;
        height: 41px !important;
        -webkit-text-fill-color: #000000 !important;
        caret-color: #000000 !important;
    }

    div[data-testid="stForm"] div[data-baseweb="input"] input::placeholder,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) div[data-baseweb="input"] input::placeholder {
        color: #94a3b8 !important;
        -webkit-text-fill-color: #94a3b8 !important;
    }

    /* Sembunyikan tombol stepper - / + pada number input agar sama dengan HTML input */
    div[data-testid="stForm"] div[data-testid="stNumberInput"] button,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) div[data-testid="stNumberInput"] button {
        display: none !important;
    }

    /* Selectbox Jenjang */
    div[data-testid="stForm"] div[data-baseweb="select"] > div,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) div[data-baseweb="select"] > div {
        background-color: #ffffff !important;
        border: 1.5px solid #e2e8f0 !important;
        border-radius: 10px !important;
        height: 44px !important;
        min-height: 44px !important;
        padding-left: 8px !important;
        font-size: 14.5px !important;
        color: #1e293b !important;
        box-shadow: none !important;
    }

    div[data-testid="stForm"] div[data-baseweb="select"] > div:focus-within,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) div[data-baseweb="select"] > div:focus-within {
        border-color: #2563eb !important;
        box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12) !important;
    }

    /* Tombol Simpan (Biru #1e50bb sejajar di bawah input seperti .align-items-end) */
    div[data-testid="stForm"] [data-testid="stHorizontalBlock"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) [data-testid="stHorizontalBlock"] {
        align-items: flex-end !important;
    }

    div[data-testid="stForm"] div[data-testid="stFormSubmitButton"] {
        margin-top: 0 !important;
    }

    div[data-testid="stFormSubmitButton"] button,
    button[kind="primaryFormSubmit"],
    button[data-testid="baseButton-primaryFormSubmit"],
    button[data-testid="stBaseButton-primaryFormSubmit"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) button[kind="primary"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) button[data-testid="baseButton-primary"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) button[data-testid="stBaseButton-primary"] {
        background-color: var(--primary-blue) !important;
        color: #ffffff !important;
        border-radius: 10px !important;
        border: none !important;
        height: 44px !important;
        min-height: 44px !important;
        font-weight: 600 !important;
        font-size: 14.5px !important;
        box-shadow: none !important;
        transition: all 0.2s ease !important;
    }

    div[data-testid="stFormSubmitButton"] button p,
    button[kind="primaryFormSubmit"] p,
    button[data-testid="baseButton-primaryFormSubmit"] p,
    button[data-testid="stBaseButton-primaryFormSubmit"] p,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) button[kind="primary"] p,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) button[data-testid="baseButton-primary"] p,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) button[data-testid="stBaseButton-primary"] p {
        color: #ffffff !important;
        font-weight: 600 !important;
        font-size: 14.5px !important;
        margin: 0 !important;
    }

    div[data-testid="stFormSubmitButton"] button:hover,
    button[kind="primaryFormSubmit"]:hover,
    button[data-testid="baseButton-primaryFormSubmit"]:hover,
    button[data-testid="stBaseButton-primaryFormSubmit"]:hover,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) button[kind="primary"]:hover,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) button[data-testid="baseButton-primary"]:hover,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.form-card-marker) button[data-testid="stBaseButton-primary"]:hover {
        background-color: var(--primary-hover) !important;
        box-shadow: 0 4px 14px rgba(30, 80, 187, 0.28) !important;
    }

    /* ----------------- CARD 2: TABEL DATA PROGRAM ----------------- */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] .table-card-marker),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="element-container"] .table-card-marker),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] .table-card-marker),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> [data-testid="stVerticalBlock"] > [data-testid="element-container"] .table-card-marker) {
        background-color: var(--card-bg) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 16px !important;
        padding: 0 !important;
        overflow: hidden !important;
        box-shadow: 0 2px 8px rgba(18, 24, 38, 0.02) !important;
        margin-bottom: 24px !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker),
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) {
        gap: 0 !important;
        padding: 0 !important;
        background-color: var(--card-bg) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 16px !important;
        overflow: hidden !important;
        box-shadow: 0 2px 8px rgba(18, 24, 38, 0.02) !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker),
    div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) {
        border: none !important;
        box-shadow: none !important;
    }

    [data-testid="stElementContainer"]:has(.table-card-marker),
    [data-testid="element-container"]:has(.table-card-marker) {
        display: none !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    /* Baris Header & Data di dalam Tabel Card */
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) [data-testid="stHorizontalBlock"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) [data-testid="stHorizontalBlock"] {
        padding: 14px 24px 14px 20px !important;
        margin: 0 !important;
        align-items: center !important;
        border-bottom: 1px solid #f1f5f9 !important;
        gap: 0 !important;
        transition: background-color 0.15s ease !important;
    }

    /* Header Tabel */
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) [data-testid="stHorizontalBlock"]:has(.table-header-marker),
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) [data-testid="stHorizontalBlock"]:has(.table-header-marker) {
        border-bottom: 1.5px solid #edf2f7 !important;
        padding: 14px 24px 14px 20px !important;
    }

    /* Hover pada baris data (bukan header) */
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) [data-testid="stHorizontalBlock"]:not(:has(.table-header-marker)):hover,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) [data-testid="stHorizontalBlock"]:not(:has(.table-header-marker)):hover {
        background-color: #fafbfd !important;
    }

    /* Hilangkan border pada baris terakhir */
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) > [data-testid="stHorizontalBlock"]:last-child,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) > [data-testid="stHorizontalBlock"]:last-child,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) > [data-testid="stLayoutWrapper"]:last-child [data-testid="stHorizontalBlock"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) > [data-testid="stLayoutWrapper"]:last-child [data-testid="stHorizontalBlock"] {
        border-bottom: none !important;
    }

    /* Reset spacing internal kolom tabel */
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) [data-testid="stMarkdownContainer"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) [data-testid="stMarkdownContainer"] p {
        margin: 0 !important;
        padding: 0 !important;
    }

    .table-th {
        color: var(--text-table-head);
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.6px;
        text-transform: uppercase;
        line-height: 1.4;
    }

    .table-th-center {
        text-align: center !important;
        width: 100% !important;
        display: block !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) [data-testid="stMarkdownContainer"]:has(.table-th-center),
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) [data-testid="stMarkdownContainer"]:has(.table-th-center) {
        width: 100% !important;
        text-align: center !important;
    }

    .program-name-cell {
        font-size: 14.5px;
        font-weight: 700;
        color: #1e293b;
        line-height: 1.5;
    }

    .badge-level {
        background-color: #e6f0ff;
        color: #2b6cb0;
        font-weight: 700;
        font-size: 12px;
        padding: 4px 14px;
        border-radius: 9999px;
        display: inline-block;
        letter-spacing: 0.2px;
        line-height: 1.4;
        white-space: nowrap;
    }

    .badge-level.badge-pra {
        background-color: #fef3c7;
        color: #b45309;
        border: 1px solid #fde68a;
    }

    .badge-level.badge-sd {
        background-color: #e0f2fe;
        color: #0369a1;
        border: 1px solid #bae6fd;
    }

    .badge-level.badge-smp {
        background-color: #ede9fe;
        color: #6d28d9;
        border: 1px solid #ddd6fe;
    }

    .session-count {
        font-size: 14px;
        color: #334155;
        font-weight: 500;
        line-height: 1.5;
    }

    .table-text-cell {
        font-size: 14.5px;
        color: #1e293b;
        line-height: 1.5;
    }

    .badge-status {
        padding: 4px 14px;
        border-radius: 9999px;
        font-size: 12px;
        font-weight: 600;
        display: inline-block;
        letter-spacing: 0.2px;
        line-height: 1.4;
    }

    .badge-status-aktif {
        background-color: #e6f4ea;
        color: #137333;
    }

    .badge-status-nonaktif {
        background-color: #e8ecf2;
        color: #475569;
    }

    .badge-status-lunas {
        background-color: #e6f4ea;
        color: #137333;
    }

    .badge-status-belum {
        background-color: #fef7e0;
        color: #92400e;
    }

    .badge-status-menunggak {
        background-color: #fce8e6;
        color: #c5221f;
    }

    .badge-inhal-st {
        background-color: #fef3c7;
        color: #92400e;
        border: 1px solid #fde68a;
        font-size: 11px;
        font-weight: 600;
        padding: 2px 7px;
        border-radius: 6px;
        display: inline-block;
        margin-left: 6px;
    }

    /* Card putih untuk kontainer non-form (misal Card Periode Tagihan) */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] .card-box-marker),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="element-container"] .card-box-marker),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] .card-box-marker),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> [data-testid="stVerticalBlock"] > [data-testid="element-container"] .card-box-marker) {
        background-color: var(--card-bg) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 16px !important;
        padding: 24px 28px !important;
        margin-bottom: 24px !important;
        box-shadow: 0 2px 8px rgba(18, 24, 38, 0.02) !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .card-box-marker),
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .card-box-marker) {
        background-color: var(--card-bg) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 16px !important;
        padding: 24px 28px !important;
        margin-bottom: 24px !important;
        box-shadow: 0 2px 8px rgba(18, 24, 38, 0.02) !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .card-box-marker),
    div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .card-box-marker) {
        border: none !important;
        box-shadow: none !important;
        padding: 0 !important;
        margin-bottom: 0 !important;
    }

    [data-testid="stElementContainer"]:has(.card-box-marker),
    [data-testid="element-container"]:has(.card-box-marker) {
        display: none !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .card-box-marker) [data-testid="stHorizontalBlock"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .card-box-marker) [data-testid="stHorizontalBlock"] {
        align-items: flex-end !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .card-box-marker) [data-testid="stWidgetLabel"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .card-box-marker) [data-testid="stWidgetLabel"] p {
        font-size: 13.5px !important;
        font-weight: 600 !important;
        color: #475569 !important;
        margin: 0 !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .card-box-marker) div[data-baseweb="select"] > div,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .card-box-marker) div[data-baseweb="select"] > div {
        background-color: #ffffff !important;
        border: 1.5px solid #e2e8f0 !important;
        border-radius: 10px !important;
        height: 44px !important;
        min-height: 44px !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .card-box-marker) button[kind="primary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .card-box-marker) button[data-testid="baseButton-primary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .card-box-marker) button[data-testid="stBaseButton-primary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .card-box-marker) button[kind="primary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .card-box-marker) button[data-testid="baseButton-primary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .card-box-marker) button[data-testid="stBaseButton-primary"] {
        background-color: var(--primary-blue) !important;
        color: #ffffff !important;
        border-radius: 10px !important;
        border: none !important;
        height: 44px !important;
        min-height: 44px !important;
        padding: 0 24px !important;
        font-weight: 600 !important;
        font-size: 14.5px !important;
        white-space: nowrap !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .card-box-marker) button[kind="primary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .card-box-marker) button[data-testid="baseButton-primary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .card-box-marker) button[data-testid="stBaseButton-primary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .card-box-marker) button[kind="primary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .card-box-marker) button[data-testid="baseButton-primary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .card-box-marker) button[data-testid="stBaseButton-primary"] p {
        color: #ffffff !important;
        font-weight: 600 !important;
        font-size: 14.5px !important;
        margin: 0 !important;
    }

    /* Dashboard Welcome Banner (Native Streamlit container) */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] .welcome-banner-marker),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="element-container"] .welcome-banner-marker),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] .welcome-banner-marker),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> [data-testid="stVerticalBlock"] > [data-testid="element-container"] .welcome-banner-marker) {
        background: linear-gradient(135deg, #131f38 0%, #1e3a6c 100%) !important;
        border: none !important;
        border-radius: 16px !important;
        padding: 22px 28px !important;
        margin-bottom: 18px !important;
        box-shadow: 0 4px 16px rgba(19, 31, 56, 0.08) !important;
    }
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .welcome-banner-marker),
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .welcome-banner-marker) {
        background: linear-gradient(135deg, #131f38 0%, #1e3a6c 100%) !important;
        border: none !important;
        border-radius: 16px !important;
        padding: 22px 28px !important;
        margin-bottom: 18px !important;
        box-shadow: 0 4px 16px rgba(19, 31, 56, 0.08) !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .welcome-banner-marker),
    div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .welcome-banner-marker) {
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        padding: 0 !important;
        margin-bottom: 0 !important;
    }
    [data-testid="stElementContainer"]:has(.welcome-banner-marker),
    [data-testid="element-container"]:has(.welcome-banner-marker) {
        display: none !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .welcome-banner-marker) button[kind="secondary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .welcome-banner-marker) button[data-testid="stBaseButton-secondary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .welcome-banner-marker) button[kind="secondary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .welcome-banner-marker) button[data-testid="stBaseButton-secondary"] {
        background-color: #ffffff !important;
        color: #1e50bb !important;
        border: none !important;
        border-radius: 10px !important;
        height: 38px !important;
        min-height: 38px !important;
        font-weight: 700 !important;
        font-size: 13.5px !important;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.12) !important;
    }
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .welcome-banner-marker) button[kind="secondary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .welcome-banner-marker) button[data-testid="stBaseButton-secondary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .welcome-banner-marker) button[kind="secondary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .welcome-banner-marker) button[data-testid="stBaseButton-secondary"] p {
        color: #1e50bb !important;
        font-weight: 700 !important;
        margin: 0 !important;
    }
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .welcome-banner-marker) button[kind="primary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .welcome-banner-marker) button[data-testid="stBaseButton-primary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .welcome-banner-marker) button[kind="primary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .welcome-banner-marker) button[data-testid="stBaseButton-primary"] {
        background-color: #2563eb !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.25) !important;
        border-radius: 10px !important;
        height: 38px !important;
        min-height: 38px !important;
        font-weight: 600 !important;
        font-size: 13.5px !important;
    }
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .welcome-banner-marker) button[kind="primary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .welcome-banner-marker) button[data-testid="stBaseButton-primary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .welcome-banner-marker) button[kind="primary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .welcome-banner-marker) button[data-testid="stBaseButton-primary"] p {
        color: #ffffff !important;
        font-weight: 600 !important;
        margin: 0 !important;
    }

    /* Dashboard KPI Cards (Native Streamlit 4-column row) */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] .kpi-card-marker),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="element-container"] .kpi-card-marker),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] .kpi-card-marker),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> [data-testid="stVerticalBlock"] > [data-testid="element-container"] .kpi-card-marker) {
        background-color: #ffffff !important;
        border: 1px solid #edf2f7 !important;
        border-radius: 16px !important;
        padding: 18px 20px !important;
        margin-bottom: 18px !important;
        box-shadow: 0 2px 8px rgba(18, 24, 38, 0.02) !important;
    }
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .kpi-card-marker),
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .kpi-card-marker) {
        background-color: #ffffff !important;
        border: 1px solid #edf2f7 !important;
        border-radius: 16px !important;
        padding: 18px 20px !important;
        margin-bottom: 18px !important;
        box-shadow: 0 2px 8px rgba(18, 24, 38, 0.02) !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .kpi-card-marker),
    div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .kpi-card-marker) {
        border: none !important;
        box-shadow: none !important;
        padding: 0 !important;
        margin-bottom: 0 !important;
    }
    [data-testid="stElementContainer"]:has(.kpi-card-marker),
    [data-testid="element-container"]:has(.kpi-card-marker) {
        display: none !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .kpi-card-marker) button,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .kpi-card-marker) button {
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        padding: 0 !important;
        margin: 0 !important;
        height: auto !important;
        min-height: 0 !important;
        width: auto !important;
    }
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .kpi-card-marker) button p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .kpi-card-marker) button p {
        font-size: 12px !important;
        font-weight: 600 !important;
        margin: 0 !important;
    }
    [data-testid="stVerticalBlock"]:has(.kpi-link-blue) button p { color: #1e50bb !important; }
    [data-testid="stVerticalBlock"]:has(.kpi-link-green) button p { color: #059669 !important; }
    [data-testid="stVerticalBlock"]:has(.kpi-link-purple) button p { color: #7c3aed !important; }
    [data-testid="stVerticalBlock"]:has(.kpi-link-amber) button p { color: #d97706 !important; }

    /* Stat Cards Pembayaran */
    .stat-card {
        border-radius: 16px;
        padding: 16px 22px;
        min-height: 100px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        margin-bottom: 18px;
    }
    .stat-label {
        font-size: 11.5px;
        font-weight: 800;
        letter-spacing: 0.6px;
        text-transform: uppercase;
        margin-bottom: 4px;
    }
    .stat-value {
        font-size: 30px;
        font-weight: 800;
        line-height: 1;
    }
    .stat-card-lunas {
        background-color: #eaf7ee;
        color: #137333;
    }
    .stat-card-belum {
        background-color: #fef7e0;
        color: #92400e;
    }
    .stat-card-menunggak {
        background-color: #fce8e6;
        color: #c5221f;
    }

    /* Tombol Hapus rata kanan & gaya outline pill merah */
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) [data-testid="stColumn"]:last-child [data-testid="stButton"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) [data-testid="column"]:last-child [data-testid="stButton"] {
        display: flex !important;
        justify-content: flex-end !important;
        margin: 0 !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) button[kind="secondary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) button[data-testid="baseButton-secondary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) button[data-testid="stBaseButton-secondary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) button[kind="secondary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) button[data-testid="baseButton-secondary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) button[data-testid="stBaseButton-secondary"] {
        background: transparent !important;
        color: var(--danger-text) !important;
        border: 1px solid var(--danger-border) !important;
        border-radius: 8px !important;
        padding: 6px 18px !important;
        min-height: 0 !important;
        height: auto !important;
        width: auto !important;
        white-space: nowrap !important;
        box-shadow: none !important;
        transition: all 0.2s ease !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) button[kind="secondary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) button[data-testid="baseButton-secondary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) button[data-testid="stBaseButton-secondary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) button[kind="secondary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) button[data-testid="baseButton-secondary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) button[data-testid="stBaseButton-secondary"] p {
        color: var(--danger-text) !important;
        font-size: 13.5px !important;
        font-weight: 500 !important;
        line-height: 1.4 !important;
        margin: 0 !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) button[kind="secondary"]:hover,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) button[data-testid="baseButton-secondary"]:hover,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) button[data-testid="stBaseButton-secondary"]:hover,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) button[kind="secondary"]:hover,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) button[data-testid="baseButton-secondary"]:hover,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) button[data-testid="stBaseButton-secondary"]:hover {
        background-color: var(--danger-bg-hover) !important;
        border-color: #f87171 !important;
        color: #b91c1c !important;
    }

    /* Tombol Edit di dalam Tabel (Pill Outline Biru) */
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) button:has(p:contains("Edit")),
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) button:has(p:contains("Edit")) {
        background: transparent !important;
        color: var(--primary-blue) !important;
        border: 1px solid #bfdbfe !important;
        border-radius: 8px !important;
        padding: 6px 14px !important;
        min-height: 0 !important;
        height: auto !important;
        width: 100% !important;
    }
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) button:has(p:contains("Edit")) p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) button:has(p:contains("Edit")) p {
        color: var(--primary-blue) !important;
        font-size: 13.5px !important;
        font-weight: 500 !important;
        line-height: 1.4 !important;
        margin: 0 !important;
    }
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) button:has(p:contains("Edit")):hover,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) button:has(p:contains("Edit")):hover {
        background-color: #eff6ff !important;
        border-color: #93c5fd !important;
        color: #1d4ed8 !important;
    }
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) button:has(p:contains("Edit")):hover p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) button:has(p:contains("Edit")):hover p {
        color: #1d4ed8 !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) button[kind="secondary"]:hover p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) button[data-testid="baseButton-secondary"]:hover p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .table-card-marker) button[data-testid="stBaseButton-secondary"]:hover p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) button[kind="secondary"]:hover p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) button[data-testid="baseButton-secondary"]:hover p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .table-card-marker) button[data-testid="stBaseButton-secondary"]:hover p {
        color: #b91c1c !important;
    }

    /* ----------------- GRID KARTU RUANG BELAJAR ----------------- */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] .room-card-marker),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] > [data-testid="element-container"] .room-card-marker),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] .room-card-marker),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(> [data-testid="stVerticalBlock"] > [data-testid="element-container"] .room-card-marker) {
        background-color: var(--card-bg) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 16px !important;
        padding: 24px 28px !important;
        box-shadow: 0 2px 8px rgba(18, 24, 38, 0.02) !important;
        margin-bottom: 16px !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker),
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) {
        background-color: var(--card-bg) !important;
        border: 1px solid var(--card-border) !important;
        border-radius: 16px !important;
        padding: 24px 28px !important;
        box-shadow: 0 2px 8px rgba(18, 24, 38, 0.02) !important;
        gap: 0 !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker),
    div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) {
        border: none !important;
        box-shadow: none !important;
        padding: 0 !important;
    }

    [data-testid="stElementContainer"]:has(.room-card-marker),
    [data-testid="element-container"]:has(.room-card-marker) {
        display: none !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
    }

    .room-card-title {
        font-size: 20px;
        font-weight: 700;
        color: var(--text-dark);
        margin: 0 0 8px 0;
        line-height: 1.3;
    }

    .room-card-capacity {
        font-size: 14.5px;
        color: var(--text-muted);
        margin: 0 0 18px 0;
        line-height: 1.5;
    }

    .room-card-capacity strong {
        color: #1e293b;
        font-weight: 700;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[kind="secondary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[data-testid="baseButton-secondary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[data-testid="stBaseButton-secondary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[kind="secondary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[data-testid="baseButton-secondary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[data-testid="stBaseButton-secondary"] {
        background: transparent !important;
        color: var(--danger-text) !important;
        border: 1px solid var(--danger-border) !important;
        border-radius: 8px !important;
        padding: 6px 18px !important;
        min-height: 0 !important;
        height: auto !important;
        width: 100% !important;
        justify-content: center !important;
        box-shadow: none !important;
        transition: all 0.2s ease !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[kind="secondary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[data-testid="baseButton-secondary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[data-testid="stBaseButton-secondary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[kind="secondary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[data-testid="baseButton-secondary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[data-testid="stBaseButton-secondary"] p {
        color: var(--danger-text) !important;
        font-size: 13.5px !important;
        font-weight: 500 !important;
        line-height: 1.4 !important;
        margin: 0 !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[kind="secondary"]:hover,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[data-testid="baseButton-secondary"]:hover,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[data-testid="stBaseButton-secondary"]:hover,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[kind="secondary"]:hover,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[data-testid="baseButton-secondary"]:hover,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[data-testid="stBaseButton-secondary"]:hover {
        background-color: var(--danger-bg-hover) !important;
        border-color: #f87171 !important;
        color: #b91c1c !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[kind="secondary"]:hover p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[data-testid="baseButton-secondary"]:hover p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[data-testid="stBaseButton-secondary"]:hover p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[kind="secondary"]:hover p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[data-testid="baseButton-secondary"]:hover p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[data-testid="stBaseButton-secondary"]:hover p {
        color: #b91c1c !important;
    }

    /* Tombol Lihat (Outline Biru) di Kartu Ruang Belajar */
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[kind="primary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[data-testid="baseButton-primary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[data-testid="stBaseButton-primary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[kind="primary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[data-testid="baseButton-primary"],
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[data-testid="stBaseButton-primary"] {
        background: transparent !important;
        color: var(--primary-blue) !important;
        border: 1px solid #bfdbfe !important;
        border-radius: 8px !important;
        padding: 6px 12px !important;
        min-height: 0 !important;
        height: auto !important;
        width: 100% !important;
        justify-content: center !important;
        box-shadow: none !important;
        transition: all 0.2s ease !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[kind="primary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[data-testid="baseButton-primary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[data-testid="stBaseButton-primary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[kind="primary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[data-testid="baseButton-primary"] p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[data-testid="stBaseButton-primary"] p {
        color: var(--primary-blue) !important;
        font-size: 13.5px !important;
        font-weight: 500 !important;
        line-height: 1.4 !important;
        margin: 0 !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[kind="primary"]:hover,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[data-testid="baseButton-primary"]:hover,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[data-testid="stBaseButton-primary"]:hover,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[kind="primary"]:hover,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[data-testid="baseButton-primary"]:hover,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[data-testid="stBaseButton-primary"]:hover {
        background-color: #eff6ff !important;
        border-color: #60a5fa !important;
        color: var(--primary-hover) !important;
    }

    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[kind="primary"]:hover p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[data-testid="baseButton-primary"]:hover p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .room-card-marker) button[data-testid="stBaseButton-primary"]:hover p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[kind="primary"]:hover p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[data-testid="baseButton-primary"]:hover p,
    [data-testid="stVerticalBlock"]:has(> [data-testid="element-container"] .room-card-marker) button[data-testid="stBaseButton-primary"]:hover p {
        color: var(--primary-hover) !important;
    }

    /* Card jadwal ruang (Lihat) */
    .sched-item {
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 14px 16px;
        margin-bottom: 10px;
        background-color: #f8fafc;
    }
    .sched-item.ongoing {
        border-color: #86efac;
        background-color: #f0fdf4;
    }
    .sched-badge-ongoing {
        background-color: #dcfce7;
        color: #15803d;
        font-size: 11.5px;
        font-weight: 700;
        padding: 3px 10px;
        border-radius: 9999px;
    }
    .sched-badge-scheduled {
        background-color: #e0f2fe;
        color: #0369a1;
        font-size: 11.5px;
        font-weight: 700;
        padding: 3px 10px;
        border-radius: 9999px;
    }
</style>
""", unsafe_allow_html=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PUBLIC_DIR = os.path.join(BASE_DIR, 'public')

# =============================================================================
# 1B. KONFIGURASI PENGGUNA & HAK AKSES SISTEM (AUTH & RBAC)
# =============================================================================
TUTOR_ACCOUNT_MAP = {
    "tutor1": "Kak Budi Santoso, S.Pd.",
    "tutor2": "Kak Siti Aminah, M.Si.",
    "tutor3": "Mas Gibran",
    "tutor4": "Mas Kaesang",
    "tutor5": "Ka Cakra",
    "tutor6": "Mis Rika Yunita",
    "tutor7": "Bu Sri Yatun",
    "tutor8": "Ka Erina",
}

DEFAULT_PAGE_SIZE = 10

def _paginate_items(items, state_key, page_size=DEFAULT_PAGE_SIZE, filter_sig=None):
    """Membagi list menjadi halaman berisi maksimal page_size (10) item."""
    items = list(items or [])
    total_items = len(items)
    total_pages = max(1, (total_items + page_size - 1) // page_size)
    page_key = f"_page_{state_key}"
    sig_key = f"_pagesig_{state_key}"

    if filter_sig is not None and st.session_state.get(sig_key) != filter_sig:
        st.session_state[page_key] = 1
        st.session_state[sig_key] = filter_sig

    cur_page = int(st.session_state.get(page_key, 1) or 1)
    if cur_page < 1:
        cur_page = 1
    elif cur_page > total_pages:
        cur_page = total_pages
    st.session_state[page_key] = cur_page

    start = (cur_page - 1) * page_size
    end = start + page_size
    return items[start:end], start + 1, cur_page, total_pages, total_items


def _render_pagination_controls(state_key, cur_page, total_pages, total_items, start_no, shown_count):
    """Menampilkan tombol Before / Next hanya jika jumlah data lebih dari 10 (total_pages > 1)."""
    if total_pages <= 1:
        return
    page_key = f"_page_{state_key}"
    end_no = start_no + shown_count - 1

    def _go_prev():
        st.session_state[page_key] = max(1, cur_page - 1)

    def _go_next():
        st.session_state[page_key] = min(total_pages, cur_page + 1)

    pc_l, pc_m, pc_r = st.columns([1.4, 3.2, 1.4])
    with pc_l:
        st.button(
            "← Before",
            key=f"btn_prev_{state_key}",
            disabled=(cur_page <= 1),
            on_click=_go_prev,
            use_container_width=True,
        )
    with pc_m:
        st.markdown(
            f"<div style='text-align: center; padding-top: 9px; font-size: 13px; color: #475569;'>"
            f"Halaman <strong>{cur_page}</strong> dari <strong>{total_pages}</strong> "
            f"&middot; Menampilkan <strong>{start_no}–{end_no}</strong> dari <strong>{total_items}</strong> data"
            f"</div>",
            unsafe_allow_html=True,
        )
    with pc_r:
        st.button(
            "Next →",
            key=f"btn_next_{state_key}",
            disabled=(cur_page >= total_pages),
            on_click=_go_next,
            use_container_width=True,
        )


def _normalize_tutor_name(name):
    return re.sub(r"\s+", " ", str(name or "").strip().lower())

SESSION_TIME_OPTIONS = [
    f"{h:02d}:{m:02d}"
    for h in range(8, 17)
    for m in (0, 30)
    if (h, m) <= (16, 0)
]

def _time_selectbox(label, default_val="08:00", key=None):
    clean = str(default_val or "").strip().replace(".", ":")
    opts = list(SESSION_TIME_OPTIONS)
    if clean and clean not in opts:
        opts.append(clean)
        opts.sort()
    idx = opts.index(clean) if clean in opts else 0
    return st.selectbox(
        label,
        opts,
        index=idx,
        key=key,
        format_func=lambda t: t.replace(":", "."),
    )

def _render_live_wib_clock(theme="light", align="right"):
    """Menampilkan jam & tanggal Indonesia (WIB / Asia/Jakarta) secara realtime setiap detik."""
    now_wib = datetime.now(timezone(timedelta(hours=7)))
    bulan_id = {
        1: "Januari", 2: "Februari", 3: "Maret", 4: "April",
        5: "Mei", 6: "Juni", 7: "Juli", 8: "Agustus",
        9: "September", 10: "Oktober", 11: "November", 12: "Desember",
    }
    hari_id = database.HARI_ID.get(now_wib.weekday(), "Senin")
    init_date = f"{hari_id}, {now_wib.day} {bulan_id.get(now_wib.month, '')} {now_wib.year}"
    init_time = now_wib.strftime("%H:%M:%S WIB")

    if theme == "dark":
        bg = "rgba(255,255,255,0.12)"
        border = "rgba(255,255,255,0.18)"
        text_color = "#f1f5f9"
        sep_color = "rgba(255,255,255,0.45)"
    else:
        bg = "#f8fafc"
        border = "#e2e8f0"
        text_color = "#1e293b"
        sep_color = "#94a3b8"

    justify = {"left": "flex-start", "center": "center", "right": "flex-end"}.get(align, "flex-end")

    clock_html = f"""
    <!DOCTYPE html>
    <html lang="id">
    <head>
      <meta charset="UTF-8">
      <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700&display=swap');
        html, body {{
          margin: 0;
          padding: 0;
          background: transparent;
          font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
          overflow: hidden;
        }}
        .wrap {{
          display: flex;
          justify-content: {justify};
          align-items: center;
          height: 36px;
        }}
        .pill {{
          display: inline-flex;
          align-items: center;
          gap: 8px;
          padding: 5px 14px;
          border-radius: 9999px;
          font-size: 12.5px;
          font-weight: 500;
          background: {bg};
          border: 1px solid {border};
          color: {text_color};
          white-space: nowrap;
        }}
        .dot {{
          width: 7px;
          height: 7px;
          border-radius: 50%;
          background: #22c55e;
          box-shadow: 0 0 0 3px rgba(34, 197, 94, 0.22);
          animation: pulse 1.8s infinite;
          flex-shrink: 0;
        }}
        .sep {{ color: {sep_color}; }}
        .time {{ font-weight: 700; font-variant-numeric: tabular-nums; }}
        @keyframes pulse {{
          0%, 100% {{ opacity: 1; }}
          50% {{ opacity: 0.45; }}
        }}
      </style>
    </head>
    <body>
      <div class="wrap">
        <span class="pill">
          <span class="dot"></span>
          <span id="liveDate">{html.escape(init_date)}</span>
          <span class="sep">&middot;</span>
          <span class="time" id="liveTime">{html.escape(init_time)}</span>
        </span>
      </div>
      <script>
        const days = ['Minggu', 'Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu'];
        const months = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'];
        function tick() {{
          const now = new Date();
          const parts = new Intl.DateTimeFormat('en-GB', {{
            timeZone: 'Asia/Jakarta',
            weekday: 'short',
            day: '2-digit',
            month: '2-digit',
            year: 'numeric',
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
            hour12: false
          }}).formatToParts(now);
          const get = (t) => (parts.find(p => p.type === t) || {{}}).value || '';
          const mapDay = {{ Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 }};
          const dIdx = mapDay[get('weekday')];
          const dayName = dIdx !== undefined ? days[dIdx] : '';
          const dayNum = parseInt(get('day'), 10);
          const monthNum = parseInt(get('month'), 10);
          const yearNum = get('year');
          const hour = get('hour') === '24' ? '00' : get('hour');
          const min = get('minute');
          const sec = get('second');
          document.getElementById('liveDate').textContent = `${{dayName}}, ${{dayNum}} ${{months[monthNum - 1] || ''}} ${{yearNum}}`;
          document.getElementById('liveTime').textContent = `${{hour}}:${{min}}:${{sec}} WIB`;
        }}
        tick();
        setInterval(tick, 1000);
      </script>
    </body>
    </html>
    """
    components.html(clock_html, height=40, scrolling=False)

USER_ACCOUNTS = {
    "admin": {
        "password": "admin123",
        "role": "admin",
        "display_name": "Administrator",
        "badge": "Admin",
        "allowed_menus": [
            "Dashboard",
            "Siswa dan Wali",
            "Program",
            "Tutor",
            "Ruang Belajar",
            "Kelompok Belajar",
            "Jadwal",
            "Tagihan",
            "Pembayaran",
            "Laporan",
        ],
        "default_menu": "Dashboard",
    },
    "owner": {
        "password": "owner123",
        "role": "pemilik",
        "display_name": "Pemilik (Owner)",
        "badge": "Pemilik",
        "allowed_menus": ["Dashboard", "Laporan"],
        "default_menu": "Dashboard",
    },
    **{
        username: {
            "password": "tutor123",
            "role": "tutor",
            "display_name": tutor_name,
            "tutor_name": tutor_name,
            "badge": "Tutor",
            "allowed_menus": ["Jadwal"],
            "default_menu": "Jadwal",
        }
        for username, tutor_name in TUTOR_ACCOUNT_MAP.items()
    },
}

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user_info" not in st.session_state:
    st.session_state.user_info = None
if "active_menu" not in st.session_state:
    st.session_state.active_menu = "Dashboard"
if "selected_room_detail" not in st.session_state:
    st.session_state.selected_room_detail = None


# =============================================================================
# 1C. GERBANG LOGIN (LOGIN GATE) JIKA BELUM TERAUTENTIKASI
# =============================================================================
if not st.session_state.get("logged_in") or not st.session_state.get("user_info"):
    # Sembunyikan sidebar di halaman login & terapkan CSS persis gambar publik/index.html
    st.markdown("""
        <style>
            @import url('https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css');

            section[data-testid="stSidebar"] { display: none !important; }
            [data-testid="collapsedControl"] { display: none !important; }

            /* Container 2-Kolom Split Card Persis Screenshot */
            [data-testid="stHorizontalBlock"]:has(.login-card-left-marker) {
                max-width: 1020px !important;
                margin: 20px auto 30px auto !important;
                background: #ffffff !important;
                border-radius: 20px !important;
                border: 1px solid #e2e8f0 !important;
                box-shadow: 0 12px 40px rgba(19, 31, 56, 0.08) !important;
                overflow: hidden !important;
                gap: 0 !important;
                align-items: stretch !important;
            }

            [data-testid="stHorizontalBlock"]:has(.login-card-left-marker) > [data-testid="stColumn"]:first-child {
                background: #131f38 !important;
                padding: 44px 38px !important;
                display: flex !important;
                flex-direction: column !important;
                justify-content: space-between !important;
                position: relative !important;
                overflow: hidden !important;
            }

            [data-testid="stHorizontalBlock"]:has(.login-card-left-marker) > [data-testid="stColumn"]:last-child {
                background: #ffffff !important;
                padding: 44px 42px !important;
                display: flex !important;
                flex-direction: column !important;
                justify-content: center !important;
            }

            /* Elemen Hero Panel Kiri */
            .brand-pill-active {
                display: inline-flex;
                align-items: center;
                gap: 8px;
                background: #ffffff;
                color: #131f38;
                font-weight: 700;
                font-size: 13px;
                padding: 7px 18px;
                border-radius: 9999px;
                box-shadow: 0 4px 14px rgba(0, 0, 0, 0.08);
                margin-bottom: 24px;
                width: fit-content;
            }
            .brand-pill-active i {
                color: #1e50bb;
            }

            .feature-card-item {
                background: rgba(255, 255, 255, 0.04);
                border: 1px solid rgba(255, 255, 255, 0.07);
                border-radius: 14px;
                padding: 14px 16px;
                margin-bottom: 12px;
                display: flex;
                align-items: flex-start;
                gap: 14px;
            }
            .feature-icon-box {
                width: 36px;
                height: 36px;
                border-radius: 10px;
                background: rgba(30, 80, 187, 0.25);
                color: #8ea3c7;
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 16px;
                flex-shrink: 0;
            }
            .status-dot-pulse {
                width: 8px;
                height: 8px;
                background-color: #22c55e;
                border-radius: 50%;
                box-shadow: 0 0 0 3px rgba(34, 197, 94, 0.25);
                display: inline-block;
            }

            /* Styling Form Panel Kanan */
            [data-testid="stHorizontalBlock"]:has(.login-card-left-marker) [data-testid="stForm"] {
                border: none !important;
                padding: 0 !important;
            }
            [data-testid="stHorizontalBlock"]:has(.login-card-left-marker) [data-testid="stTextInput"] {
                margin-bottom: 8px !important;
            }
            [data-testid="stHorizontalBlock"]:has(.login-card-left-marker) [data-testid="stTextInput"] label p {
                font-size: 13.5px !important;
                font-weight: 600 !important;
                color: #334155 !important;
                margin-bottom: 4px !important;
            }
            [data-testid="stHorizontalBlock"]:has(.login-card-left-marker) [data-testid="stTextInput"] input {
                height: 48px !important;
                border-radius: 10px !important;
                border: 1px solid #cbd5e1 !important;
                font-size: 14.5px !important;
                color: #000000 !important;
                -webkit-text-fill-color: #000000 !important;
                caret-color: #000000 !important;
                padding: 0 16px !important;
                background: #ffffff !important;
            }
            [data-testid="stHorizontalBlock"]:has(.login-card-left-marker) [data-testid="stTextInput"] input:focus {
                border-color: #1e50bb !important;
                box-shadow: 0 0 0 3px rgba(30, 80, 187, 0.15) !important;
            }
            [data-testid="stHorizontalBlock"]:has(.login-card-left-marker) button[kind="primary"] {
                height: 48px !important;
                background-color: #1e50bb !important;
                color: #ffffff !important;
                font-weight: 600 !important;
                font-size: 15px !important;
                border-radius: 10px !important;
                border: none !important;
                box-shadow: 0 4px 12px rgba(30, 80, 187, 0.22) !important;
                margin-top: 10px !important;
            }
        </style>
    """, unsafe_allow_html=True)

    col_left, col_right = st.columns([5, 7])
    with col_left:
        hero_left_html = textwrap.dedent("""
<div class="login-card-left-marker" style="display:none;"></div>
<div style="display: flex; flex-direction: column; justify-content: space-between; height: 100%;">
<div>
<div class="brand-pill-active">
<i class="bi bi-shield-check"></i>
<span>Portal Masuk Admin</span>
</div>
<div style="margin-bottom: 24px;">
<div style="font-size: 26px; font-weight: 800; color: #ffffff; letter-spacing: -0.5px;">
Optimatika <span style="font-weight: 500; color: #8ea3c7; font-size: 18px;">· Admin</span>
</div>
<p style="color: #8ea3c7; font-size: 13.5px; line-height: 1.6; margin-top: 8px;">
Sistem administrasi bimbingan belajar modern untuk pengelolaan jadwal, peserta didik, tutor, dan tagihan SPP.
</p>
</div>
<div style="display: flex; flex-direction: column; gap: 10px; margin-bottom: 28px;">
<div class="feature-card-item">
<div class="feature-icon-box">
<i class="bi bi-calendar2-week"></i>
</div>
<div>
<div style="font-weight: 700; font-size: 13.5px; color: #ffffff;">Jadwal Anti-Bentrok</div>
<div style="font-size: 12px; color: #8ea3c7; margin-top: 2px; line-height: 1.4;">
Otomatis memeriksa bentrok ruang belajar &amp; tutor di hari yang sama.
</div>
</div>
</div>
<div class="feature-card-item">
<div class="feature-icon-box">
<i class="bi bi-mortarboard"></i>
</div>
<div>
<div style="font-weight: 700; font-size: 13.5px; color: #ffffff;">Program &amp; Kurikulum</div>
<div style="font-size: 12px; color: #8ea3c7; margin-top: 2px; line-height: 1.4;">
Mendukung jenjang SD dan SMP secara terpadu.
</div>
</div>
</div>
<div class="feature-card-item">
<div class="feature-icon-box">
<i class="bi bi-wallet2"></i>
</div>
<div>
<div style="font-weight: 700; font-size: 13.5px; color: #ffffff;">SPP &amp; Keuangan Terdata</div>
<div style="font-size: 12px; color: #8ea3c7; margin-top: 2px; line-height: 1.4;">
Pembuatan invoice tagihan otomatis &amp; kwitansi pembayaran langsung.
</div>
</div>
</div>
</div>
</div>
<div style="padding-top: 20px; border-top: 1px solid rgba(255, 255, 255, 0.08); display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: #8ea3c7;">
<div style="display: flex; align-items: center; gap: 8px;">
<span class="status-dot-pulse"></span>
<span style="color: #8ea3c7; font-weight: 600;">Server v2.4 Online</span>
</div>
<span style="color: #64748b;">PostgreSQL &amp; SQLite</span>
</div>
</div>
""").strip()
        st.markdown(hero_left_html, unsafe_allow_html=True)

    with col_right:
        header_right_html = textwrap.dedent("""
<div>
<h2 style="font-size: 26px; font-weight: 800; color: #121826; margin-bottom: 4px; letter-spacing: -0.5px;">Masuk ke Akun</h2>
<p style="color: #64748b; font-size: 13.5px; margin-bottom: 16px; line-height: 1.5;">
Silakan masukkan username dan kata sandi pengelola untuk melanjutkan.
</p>
</div>
""").strip()
        st.markdown(header_right_html, unsafe_allow_html=True)

        with st.form("form_login_portal"):
            in_username = st.text_input("Username atau Email", placeholder="Masukkan username atau email admin")
            in_password = st.text_input("Kata Sandi", type="password", placeholder="••••••••")
            remember_me = st.checkbox("Ingat sesi masuk di perangkat ini", value=True)
            btn_submit_login = st.form_submit_button("Masuk ke Sistem →", type="primary", use_container_width=True)

            if btn_submit_login:
                user_key = (in_username or "").strip().lower()
                pass_key = (in_password or "").strip()
                if not user_key or not pass_key:
                    st.warning("Username dan kata sandi wajib diisi.")
                elif user_key in USER_ACCOUNTS and USER_ACCOUNTS[user_key]["password"] == pass_key:
                    st.session_state.logged_in = True
                    st.session_state.user_info = USER_ACCOUNTS[user_key]
                    st.session_state.active_menu = USER_ACCOUNTS[user_key]["default_menu"]
                    st.toast(f"✓ Selamat datang, {USER_ACCOUNTS[user_key]['display_name']}!", icon="🎉")
                    st.rerun()
                else:
                    st.error("Username atau kata sandi tidak cocok. Silakan periksa kembali!")

        footer_right_html = textwrap.dedent("""
<div style="margin-top: 18px; padding-top: 12px; border-top: 1px solid #f1f5f9; display: flex; justify-content: space-between; align-items: center; color: #94a3b8; font-size: 12px;">
<span>&copy; 2026 Bimbel Optimatika</span>
<span style="display: inline-flex; align-items: center; gap: 4px;">
<i class="bi bi-lock-fill" style="color: #10b981;"></i> Koneksi Terenkripsi
</span>
</div>
""").strip()
        st.markdown(footer_right_html, unsafe_allow_html=True)

    st.stop()


# =============================================================================
# 2. ROUTE GUARD & SIDEBAR ROLE-BASED ACCESS CONTROL (RBAC)
# =============================================================================
current_user = st.session_state.get("user_info") or USER_ACCOUNTS.get("admin", {})
allowed_menus = current_user.get("allowed_menus", ["Dashboard"]) if current_user else ["Dashboard"]
user_badge = current_user.get("badge", "Admin") if current_user else "Admin"
user_name = current_user.get("display_name", "Pengguna") if current_user else "Pengguna"

# Proteksi Navigasi: Jika menu aktif tidak diizinkan untuk role saat ini, redirect paksa
if current_user and st.session_state.get("active_menu") not in allowed_menus:
    st.session_state.active_menu = current_user.get("default_menu", allowed_menus[0])
    st.rerun()

with st.sidebar:
    st.markdown(f"""
        <div class="brand-container">
            <div class="brand-title">
                Optimatika <span class="brand-sub">· {user_badge}</span>
            </div>
            <div style="font-size: 11.5px; color: #8ea3c7; margin-top: 4px; padding-left: 2px;">
                Masuk: <strong style="color: #ffffff;">{html.escape(str(user_name))}</strong>
            </div>
        </div>
    """, unsafe_allow_html=True)

    for item in allowed_menus:
        is_active = (st.session_state.active_menu == item)
        if st.button(
            item,
            key=f"nav_{item}",
            type="primary" if is_active else "secondary",
            use_container_width=True,
        ):
            st.session_state.active_menu = item
            st.session_state.selected_room_detail = None
            st.rerun()

    st.markdown('<div class="sidebar-footer-divider"></div>', unsafe_allow_html=True)
    if st.button("Keluar", key="btn_logout", type="secondary", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.user_info = None
        st.session_state.active_menu = "Dashboard"
        st.toast("Anda telah keluar dari sesi Optimatika.")
        st.rerun()

menu = st.session_state.active_menu


# =============================================================================
# 3. KONTEN UTAMA: HALAMAN PROGRAM BELAJAR (PERSIS PUBLIC/PROGRAM.HTML)
# =============================================================================
if menu == "Program":
    # TOP HEADER
    st.markdown("""
        <div class="top-header">
            <div>
                <h1 class="page-title">Data Program Belajar</h1>
                <p class="page-subtitle">Daftar program bimbingan belajar yang terdaftar di database Neon PostgreSQL.</p>
            </div>
        </div>
    """, unsafe_allow_html=True)

    # Daftar opsi jenjang sesuai program resmi Optimatika dari client
    PROGRAM_LEVEL_OPTIONS = [
        "Prasekolah - SD I",
        "Prasekolah - SD VI",
        "SD I - VI",
        "SMP I - III",
        "SD",
        "SMP"
    ]

    # Ambil program untuk form edit atau tambah
    programs = []
    try:
        programs = database.get_programs()
    except Exception as e:
        programs = []

    editing_prog_id = st.session_state.get("editing_program_id")
    editing_prog = next((p for p in programs if p["id"] == editing_prog_id), None) if editing_prog_id else None

    if editing_prog:
        # MODE EDIT PROGRAM
        with st.form("form_edit_program"):
            st.markdown(
                f'<div class="card-heading">Edit program: <span style="color: var(--primary-blue);">{html.escape(str(editing_prog["name"]))}</span></div>',
                unsafe_allow_html=True
            )
            col1, col2, col3, col4, col5 = st.columns([3.5, 2.5, 2, 1.5, 1.5])
            with col1:
                edit_nama_prog = st.text_input("Nama program", value=str(editing_prog.get("name") or ""))
            with col2:
                cur_lvl = str(editing_prog.get("level") or "SD I - VI").strip()
                lvl_idx = 2
                for idx, opt in enumerate(PROGRAM_LEVEL_OPTIONS):
                    if opt.lower() == cur_lvl.lower():
                        lvl_idx = idx
                        break
                edit_jenjang_prog = st.selectbox("Jenjang / Tingkatan", PROGRAM_LEVEL_OPTIONS, index=lvl_idx)
            with col3:
                cur_sessions = int(editing_prog.get("sessions_per_month") or 8)
                edit_sesi_prog = st.number_input("Pertemuan per bulan", min_value=1, max_value=31, value=cur_sessions, step=1)
            with col4:
                btn_simpan_edit_prog = st.form_submit_button("Simpan", type="primary", use_container_width=True)
            with col5:
                btn_batal_edit_prog = st.form_submit_button("Batal", use_container_width=True)

            if btn_simpan_edit_prog:
                if not edit_nama_prog.strip():
                    st.warning("Nama program wajib diisi.")
                else:
                    try:
                        database.update_program(editing_prog["id"], edit_nama_prog.strip(), edit_jenjang_prog, int(edit_sesi_prog))
                        try:
                            database.sync_ke_html()
                        except Exception:
                            pass
                        st.session_state["editing_program_id"] = None
                        st.toast(f"✓ Program '{edit_nama_prog.strip()}' berhasil diperbarui di Neon!", icon="🎉")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Gagal memperbarui program: {e}")

            if btn_batal_edit_prog:
                st.session_state["editing_program_id"] = None
                st.rerun()
    else:
        # MODE TAMBAH PROGRAM
        with st.form("form_add_program", clear_on_submit=True):
            st.markdown('<div class="card-heading">Tambah program</div>', unsafe_allow_html=True)
            col1, col2, col3, col4 = st.columns([3.5, 2.5, 2, 2])
            with col1:
                nama_input = st.text_input("Nama program", placeholder="contoh: PANCA (Pandai Membaca)")
            with col2:
                jenjang_input = st.selectbox("Jenjang / Tingkatan", PROGRAM_LEVEL_OPTIONS, index=2)
            with col3:
                sesi_input = st.number_input("Pertemuan per bulan", min_value=1, max_value=31, value=8, step=1)
            with col4:
                btn_simpan = st.form_submit_button("Simpan", type="primary", use_container_width=True)

            if btn_simpan:
                if not nama_input.strip():
                    st.warning("Nama program wajib diisi.")
                else:
                    try:
                        database.add_program(nama_input.strip(), jenjang_input, int(sesi_input))
                        try:
                            database.sync_ke_html()
                        except Exception:
                            pass
                        st.toast(f"✓ Program '{nama_input.strip()}' berhasil ditambahkan ke Neon!", icon="🎉")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Gagal menambahkan program: {e}")

    # CARD 2: TABEL DATA PROGRAM (SATU CARD UTUH)
    with st.container(border=True):
        st.markdown('<div class="table-card-marker"></div>', unsafe_allow_html=True)

        # Header Tabel
        th0, th1, th2, th3, th4 = st.columns([0.55, 3.8, 2.7, 1.55, 1.4])
        with th0:
            st.markdown('<div class="table-th table-header-marker">NO</div>', unsafe_allow_html=True)
        with th1:
            st.markdown('<div class="table-th">PROGRAM</div>', unsafe_allow_html=True)
        with th2:
            st.markdown('<div class="table-th">JENJANG</div>', unsafe_allow_html=True)
        with th3:
            st.markdown('<div class="table-th">PERTEMUAN / BULAN</div>', unsafe_allow_html=True)
        with th4:
            st.markdown('<div class="table-th table-th-center" style="text-align: center; width: 100%; display: block;">AKSI</div>', unsafe_allow_html=True)

        # Baris Data Program dari Neon PostgreSQL
        if not programs:
            st.markdown(
                "<p style='text-align: center; color: #64748b; padding: 28px 20px; margin: 0;'>"
                "Belum ada data program di database Neon.</p>",
                unsafe_allow_html=True,
            )
        else:
            page_programs, p_start_no, p_cur_page, p_total_pages, p_total_items = _paginate_items(programs, "programs")
            for idx_no, p in enumerate(page_programs, start=p_start_no):
                r0, r1, r2, r3, r4 = st.columns([0.55, 3.8, 2.7, 1.55, 1.4])
                with r0:
                    st.markdown(f'<div class="table-text-cell" style="color:#64748b; font-weight:600;">{idx_no}</div>', unsafe_allow_html=True)
                with r1:
                    safe_name = html.escape(str(p['name']))
                    st.markdown(f'<div class="program-name-cell">{safe_name}</div>', unsafe_allow_html=True)
                with r2:
                    lvl_display = str(p.get('level') or 'SD I - VI').strip()
                    lvl_upper = lvl_display.upper()
                    badge_class = "badge-level"
                    if "PRASEKOLAH" in lvl_upper or "PRA" in lvl_upper:
                        badge_class += " badge-pra"
                    elif "SMP" in lvl_upper:
                        badge_class += " badge-smp"
                    else:
                        badge_class += " badge-sd"
                    st.markdown(f'<span class="{badge_class}">{html.escape(lvl_display)}</span>', unsafe_allow_html=True)
                with r3:
                    st.markdown(
                        f'<span class="session-count">{int(p["sessions_per_month"])}×</span>',
                        unsafe_allow_html=True,
                    )
                with r4:
                    btn_c1, btn_c2 = st.columns(2)
                    with btn_c1:
                        if st.button("Edit", key=f"btn_edit_prog_{p['id']}"):
                            st.session_state["editing_program_id"] = p['id']
                            st.rerun()
                    with btn_c2:
                        if st.button("Hapus", key=f"btn_del_prog_{p['id']}", type="secondary"):
                            try:
                                database.delete_program(p['id'])
                                try:
                                    database.sync_ke_html()
                                except Exception:
                                    pass
                                if st.session_state.get("editing_program_id") == p['id']:
                                    st.session_state["editing_program_id"] = None
                                st.toast(f"✓ Program '{p['name']}' berhasil dihapus dari Neon!", icon="🗑️")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Gagal menghapus: {e}")

    if programs:
        _render_pagination_controls("programs", p_cur_page, p_total_pages, p_total_items, p_start_no, len(page_programs))


# =============================================================================
# 3B. KONTEN UTAMA: HALAMAN DATA TUTOR (PERSIS PUBLIC/TUTOR.HTML + NEON CRUD)
# =============================================================================
elif menu == "Tutor":
    tutors = []
    tutor_load_error = None
    try:
        tutors = database.get_tutors()
    except Exception as e:
        tutor_load_error = e

    aktif_count = sum(1 for t in tutors if str(t.get('status', 'Aktif')).strip().lower() == 'aktif')

    # TOP HEADER + EXPORT EXCEL
    tutor_scheds_export = []
    try:
        tutor_scheds_export = database.get_all_schedules()
    except Exception:
        tutor_scheds_export = []

    th_col1, th_col2 = st.columns([3.5, 1.3])
    with th_col1:
        st.markdown(f"""
            <div class="top-header" style="margin-bottom: 6px;">
                <div>
                    <h1 class="page-title">Data Tutor</h1>
                    <p class="page-subtitle">{aktif_count} tutor aktif</p>
                </div>
            </div>
        """, unsafe_allow_html=True)
    with th_col2:
        st.markdown('<div style="height: 14px;"></div>', unsafe_allow_html=True)
        st.download_button(
            "📥 Export Excel (.xlsx)",
            data=report_utils.export_tutors_excel(tutors, schedules=tutor_scheds_export),
            file_name=f"Laporan_Tutor_Optimatika_{datetime.now(timezone(timedelta(hours=7))).strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            key="dl_tutor_xlsx",
        )

    # Ambil daftar program langsung dari tabel programs (program.name)
    programs_for_tutor = []
    try:
        programs_for_tutor = database.get_programs()
    except Exception:
        programs_for_tutor = []

    list_mapel_options = [
        str(p['name']).strip() for p in programs_for_tutor 
        if p.get('name') and str(p.get('name')).strip() != "Matematika SD & SMP"
    ]

    # CARD 1: FORM TAMBAH / FORM EDIT TUTOR
    editing_tutor_id = st.session_state.get("editing_tutor_id")
    editing_tutor = next((t for t in tutors if t["id"] == editing_tutor_id), None) if editing_tutor_id else None

    if editing_tutor:
        # MODE EDIT TUTOR
        with st.form("form_edit_tutor"):
            st.markdown(
                f'<div class="card-heading">Edit tutor: <span style="color: var(--primary-blue);">{html.escape(str(editing_tutor["name"]))}</span></div>',
                unsafe_allow_html=True
            )
            col1, col2, col3, col4, col5 = st.columns([3.5, 3, 2.5, 1.8, 1.5])
            with col1:
                edit_nama_tutor = st.text_input("Nama tutor", value=str(editing_tutor.get("name") or ""))
            with col2:
                cur_mapel = str(editing_tutor.get("specialty") or "").strip()
                # Pilihan mata pelajaran murni hanya dari tabel programs (tanpa menyisipkan teks non-program seperti 'Matematika SD & SMP')
                edit_mapel_opts = [opt for opt in list_mapel_options if opt != "Matematika SD & SMP"]
                if not edit_mapel_opts:
                    edit_mapel_opts = ["Pilih Program..."]

                m_idx = 0
                if cur_mapel in edit_mapel_opts:
                    m_idx = edit_mapel_opts.index(cur_mapel)
                else:
                    # Jika cur_mapel adalah data lama yang tidak ada di tabel program, arahkan ke program yang relevan
                    for idx, opt in enumerate(edit_mapel_opts):
                        if "MATIK SD" in opt or "Matematika SD" in opt or "MATIK" in opt:
                            m_idx = idx
                            break
                edit_mapel_tutor = st.selectbox("Mata pelajaran (Program)", edit_mapel_opts, index=m_idx)
            with col3:
                edit_phone_tutor = st.text_input("No. telepon", value=str(editing_tutor.get("phone") or ""))
            with col4:
                cur_status = str(editing_tutor.get("status") or "Aktif").strip()
                st_idx = 1 if cur_status.lower() == "nonaktif" else 0
                edit_status_tutor = st.selectbox("Status", ["Aktif", "Nonaktif"], index=st_idx)
            with col5:
                st.markdown('<div style="height: 28px;"></div>', unsafe_allow_html=True)
                btn_simpan_edit_tutor = st.form_submit_button("Simpan", type="primary", use_container_width=True)

            c_batal, _ = st.columns([1.5, 8.5])
            with c_batal:
                btn_batal_edit_tutor = st.form_submit_button("Batal", use_container_width=True)

            if btn_simpan_edit_tutor:
                if not edit_nama_tutor.strip() or not edit_mapel_tutor.strip() or not edit_phone_tutor.strip():
                    st.warning("Nama tutor, mata pelajaran, dan no. telepon wajib diisi.")
                else:
                    try:
                        database.update_tutor(
                            editing_tutor["id"],
                            edit_nama_tutor.strip(),
                            edit_mapel_tutor.strip(),
                            edit_phone_tutor.strip(),
                            status=edit_status_tutor
                        )
                        try:
                            database.sync_tutor_ke_html()
                        except Exception:
                            pass
                        st.session_state["editing_tutor_id"] = None
                        st.toast(f"✓ Data tutor '{edit_nama_tutor.strip()}' berhasil diperbarui di Neon!", icon="🎉")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Gagal memperbarui tutor: {e}")

            if btn_batal_edit_tutor:
                st.session_state["editing_tutor_id"] = None
                st.rerun()
    else:
        # MODE TAMBAH TUTOR
        with st.form("form_add_tutor", clear_on_submit=True):
            st.markdown('<div class="card-heading">Tambah tutor</div>', unsafe_allow_html=True)
            col1, col2, col3, col4 = st.columns([4, 3, 3, 2])
            with col1:
                tutor_name = st.text_input("Nama tutor")
            with col2:
                add_opts = [opt for opt in list_mapel_options if opt != "Matematika SD & SMP"]
                if not add_opts:
                    add_opts = ["Pilih Program..."]
                tutor_specialty = st.selectbox("Mata pelajaran (Program)", add_opts)
            with col3:
                tutor_phone = st.text_input("No. telepon", placeholder="08...")
            with col4:
                btn_simpan_tutor = st.form_submit_button("Simpan", type="primary", use_container_width=True)

            if btn_simpan_tutor:
                if not tutor_name.strip() or not str(tutor_specialty or "").strip() or not tutor_phone.strip():
                    st.warning("Nama tutor, mata pelajaran (program), dan no. telepon wajib diisi.")
                else:
                    try:
                        database.add_tutor(
                            tutor_name.strip(),
                            str(tutor_specialty).strip(),
                            tutor_phone.strip(),
                            status="Aktif",
                        )
                        try:
                            database.sync_tutor_ke_html()
                        except Exception:
                            pass
                        st.toast(f"✓ Tutor '{tutor_name.strip()}' berhasil ditambahkan ke Neon!", icon="🎉")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Gagal menambahkan tutor: {e}")

    # CARD 2: TABEL DATA TUTOR
    with st.container(border=True):
        st.markdown('<div class="table-card-marker"></div>', unsafe_allow_html=True)

        # Header Tabel
        th0, th1, th2, th3, th4, th5 = st.columns([0.55, 2.6, 2.2, 2.05, 1.0, 1.6])
        with th0:
            st.markdown('<div class="table-th table-header-marker">NO</div>', unsafe_allow_html=True)
        with th1:
            st.markdown('<div class="table-th">TUTOR</div>', unsafe_allow_html=True)
        with th2:
            st.markdown('<div class="table-th">MATA PELAJARAN</div>', unsafe_allow_html=True)
        with th3:
            st.markdown('<div class="table-th">TELEPON</div>', unsafe_allow_html=True)
        with th4:
            st.markdown('<div class="table-th">STATUS</div>', unsafe_allow_html=True)
        with th5:
            st.markdown('<div class="table-th table-th-center" style="text-align: center; width: 100%; display: block;">AKSI</div>', unsafe_allow_html=True)

        if tutor_load_error is not None:
            st.error(f"Gagal mengambil data tutor dari database Neon: {tutor_load_error}")
        elif not tutors:
            st.markdown(
                "<p style='text-align: center; color: #64748b; padding: 28px 20px; margin: 0;'>"
                "Belum ada data tutor di database Neon.</p>",
                unsafe_allow_html=True,
            )
        else:
            page_tutors, t_start_no, t_cur_page, t_total_pages, t_total_items = _paginate_items(tutors, "tutors")
            for idx_no, t in enumerate(page_tutors, start=t_start_no):
                r0, r1, r2, r3, r4, r5 = st.columns([0.55, 2.6, 2.2, 2.05, 1.0, 1.6])
                with r0:
                    st.markdown(f'<div class="table-text-cell" style="color:#64748b; font-weight:600;">{idx_no}</div>', unsafe_allow_html=True)
                with r1:
                    st.markdown(
                        f'<div class="program-name-cell">{html.escape(str(t["name"]))}</div>',
                        unsafe_allow_html=True,
                    )
                with r2:
                    t_specialty = str(t.get("specialty") or "").strip()
                    if "matematika sd & smp" in t_specialty.lower():
                        t_specialty = next((opt for opt in list_mapel_options if "MATIK SD" in opt or "Matematika SD" in opt or "MATIK" in opt), "MATIK SD")
                    st.markdown(
                        f'<div class="table-text-cell">{html.escape(t_specialty)}</div>',
                        unsafe_allow_html=True,
                    )
                with r3:
                    st.markdown(
                        f'<div class="table-text-cell">{html.escape(str(t["phone"]))}</div>',
                        unsafe_allow_html=True,
                    )
                with r4:
                    status = str(t.get("status") or "Aktif")
                    badge_cls = (
                        "badge-status badge-status-aktif"
                        if status.strip().lower() == "aktif"
                        else "badge-status badge-status-nonaktif"
                    )
                    st.markdown(
                        f'<span class="{badge_cls}">{html.escape(status)}</span>',
                        unsafe_allow_html=True,
                    )
                with r5:
                    btn_c1, btn_c2 = st.columns(2)
                    with btn_c1:
                        if st.button("Edit", key=f"btn_edit_tutor_{t['id']}"):
                            st.session_state["editing_tutor_id"] = t['id']
                            st.rerun()
                    with btn_c2:
                        if st.button("Hapus", key=f"btn_del_tutor_{t['id']}", type="secondary"):
                            try:
                                database.delete_tutor(t['id'])
                                try:
                                    database.sync_tutor_ke_html()
                                except Exception:
                                    pass
                                if st.session_state.get("editing_tutor_id") == t['id']:
                                    st.session_state["editing_tutor_id"] = None
                                st.toast(f"✓ Tutor '{t['name']}' berhasil dihapus dari Neon!", icon="🗑️")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Gagal menghapus tutor: {e}")

    if tutor_load_error is None and tutors:
        _render_pagination_controls("tutors", t_cur_page, t_total_pages, t_total_items, t_start_no, len(page_tutors))


# =============================================================================
# 3C. KONTEN UTAMA: HALAMAN DATA RUANG BELAJAR & DETAIL JADWAL RUANG
# =============================================================================
elif menu == "Ruang Belajar":
    selected_room = st.session_state.get("selected_room_detail")

    # JIKA TOMBOL "LIHAT" DIKLIK -> TAMPILAN FULL PAGE SEPERTI RUANG_BELAJAR_DETAIL.HTML (REFERENSI DATA TUTOR)
    if selected_room is not None:
        room_id = selected_room["id"]
        room_label = selected_room["name"]
        room_cap = selected_room.get("capacity", 0)

        schedules = []
        sched_error = None
        try:
            schedules = database.get_room_schedules(room_id)
        except Exception as e:
            sched_error = e

        # TOP HEADER + TOMBOL KEMBALI
        h_left, h_right = st.columns([8, 2])
        with h_left:
            st.markdown(f"""
                <div class="top-header" style="margin-bottom: 18px;">
                    <div>
                        <h1 class="page-title">Jadwal Kelas · {html.escape(str(room_label))}</h1>
                        <p class="page-subtitle">Kapasitas {int(room_cap)} siswa · {len(schedules)} jadwal kelas terdaftar.</p>
                    </div>
                </div>
            """, unsafe_allow_html=True)
        with h_right:
            st.markdown("<div style='display:flex; justify-content:flex-end; padding-top:8px;'>", unsafe_allow_html=True)
            if st.button("← Kembali", key="btn_back_to_rooms", type="secondary", use_container_width=True):
                st.session_state.selected_room_detail = None
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

        # CARD 1: FORM TAMBAH JADWAL KELAS DI RUANG INI (PERSIS GAYA DATA TUTOR)
        try:
            tutor_opts = database.get_tutors()
            program_opts = database.get_programs()
        except Exception as e:
            tutor_opts, program_opts = [], []
            st.error(f"Gagal memuat daftar tutor/program: {e}")

        with st.form(f"form_room_sched_{room_id}", clear_on_submit=False):
            st.markdown('<div class="card-heading">Tambah jadwal kelas</div>', unsafe_allow_html=True)
            f1, f2, f3, f4, f5, f6 = st.columns([3, 3, 2, 1.5, 1.5, 2])
            with f1:
                if tutor_opts:
                    sel_tutor = st.selectbox(
                        "Tutor",
                        tutor_opts,
                        format_func=lambda t: f"{t['name']} ({t['specialty']})",
                    )
                else:
                    sel_tutor = None
                    st.text_input("Tutor", value="Belum ada data tutor", disabled=True)
            with f2:
                if program_opts:
                    sel_program = st.selectbox(
                        "Mata pelajaran",
                        program_opts,
                        format_func=lambda p: f"{p['name']} ({p['level']})",
                    )
                else:
                    sel_program = None
                    st.text_input("Mata pelajaran", value="Belum ada data program", disabled=True)
            with f3:
                sel_day = st.selectbox(
                    "Hari",
                    list(database.ALLOWED_SCHEDULE_DAYS),
                )
            with f4:
                jam_mulai = _time_selectbox("Jam mulai", default_val="14:30", key=f"room_sched_start_{room_id}")
            with f5:
                jam_selesai = _time_selectbox("Jam berakhir", default_val="16:00", key=f"room_sched_end_{room_id}")
            with f6:
                btn_save_sched = st.form_submit_button("Simpan", type="primary", use_container_width=True)

            if btn_save_sched:
                if not sel_tutor or not sel_program:
                    st.warning("Pastikan data Tutor dan Program sudah ada terlebih dahulu.")
                else:
                    try:
                        database.add_room_schedule(
                            room_id,
                            sel_tutor["id"],
                            sel_program["id"],
                            sel_day,
                            jam_mulai.strip() or "15:00",
                            jam_selesai.strip() or "16:30",
                        )
                        try:
                            database.sync_jadwal_ke_html()
                        except Exception:
                            pass
                        st.toast(f"✓ Jadwal kelas di {room_label} berhasil disimpan!", icon="🎉")
                        st.rerun()
                    except ValueError as ve:
                        st.warning(f"⚠️ {ve}")
                    except Exception as e:
                        st.error(f"Gagal menyimpan jadwal: {e}")

        # CARD 2: TABEL FULL-WIDTH JADWAL KELAS DI RUANG (REFERENSI GAMBAR 2)
        with st.container(border=True):
            st.markdown('<div class="table-card-marker"></div>', unsafe_allow_html=True)

            th0, th1, th2, th3, th4, th5, th6 = st.columns([0.55, 2.25, 2.35, 1.05, 1.5, 1.15, 1.15])
            with th0:
                st.markdown('<div class="table-th table-header-marker">NO</div>', unsafe_allow_html=True)
            with th1:
                st.markdown('<div class="table-th">TUTOR</div>', unsafe_allow_html=True)
            with th2:
                st.markdown('<div class="table-th">MATA PELAJARAN</div>', unsafe_allow_html=True)
            with th3:
                st.markdown('<div class="table-th">HARI</div>', unsafe_allow_html=True)
            with th4:
                st.markdown('<div class="table-th">WAKTU</div>', unsafe_allow_html=True)
            with th5:
                st.markdown('<div class="table-th">STATUS</div>', unsafe_allow_html=True)
            with th6:
                st.markdown('<div class="table-th"></div>', unsafe_allow_html=True)

            if sched_error is not None:
                st.error(f"Gagal mengambil jadwal ruang dari database Neon: {sched_error}")
            elif not schedules:
                st.markdown(
                    "<p style='text-align: center; color: #64748b; padding: 28px 20px; margin: 0;'>"
                    "Belum ada jadwal kelas yang terdaftar di ruang ini.</p>",
                    unsafe_allow_html=True,
                )
            else:
                page_room_scheds, rs_start_no, rs_cur_page, rs_total_pages, rs_total_items = _paginate_items(schedules, f"room_sched_{room_id}")
                for idx_no, s in enumerate(page_room_scheds, start=rs_start_no):
                    r0, r1, r2, r3, r4, r5, r6 = st.columns([0.55, 2.25, 2.35, 1.05, 1.5, 1.15, 1.15])
                    with r0:
                        st.markdown(f'<div class="table-text-cell" style="color:#64748b; font-weight:600;">{idx_no}</div>', unsafe_allow_html=True)
                    with r1:
                        st.markdown(
                            f'<div class="program-name-cell">{html.escape(str(s["tutor_name"]))}</div>',
                            unsafe_allow_html=True,
                        )
                    with r2:
                        prog = str(s.get("program_name") or "-")
                        subj = str(s.get("subject_name") or "-")
                        mapel_txt = f"{prog} ({subj})" if subj and subj != prog else prog
                        st.markdown(
                            f'<div class="table-text-cell">{html.escape(mapel_txt)}</div>',
                            unsafe_allow_html=True,
                        )
                    with r3:
                        st.markdown(
                            f'<div class="table-text-cell">{html.escape(str(s["day"]))}</div>',
                            unsafe_allow_html=True,
                        )
                    with r4:
                        st.markdown(
                            f'<div class="table-text-cell">{html.escape(str(s["start_time"]))} – {html.escape(str(s["end_time"]))}</div>',
                            unsafe_allow_html=True,
                        )
                    with r5:
                        ongoing = bool(s.get("is_ongoing"))
                        if ongoing:
                            st.markdown('<span class="badge-status badge-status-aktif">Berlangsung</span>', unsafe_allow_html=True)
                        else:
                            st.markdown('<span class="badge-level">Terjadwal</span>', unsafe_allow_html=True)
                    with r6:
                        if st.button("Hapus", key=f"btn_del_sched_{room_id}_{s['schedule_id']}", type="secondary"):
                            try:
                                database.delete_room_schedule(s["schedule_id"])
                                try:
                                    database.sync_jadwal_ke_html()
                                except Exception:
                                    pass
                                st.toast("✓ Jadwal ruang dihapus dari Neon!", icon="🗑️")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Gagal menghapus jadwal: {e}")

        if sched_error is None and schedules:
            _render_pagination_controls(f"room_sched_{room_id}", rs_cur_page, rs_total_pages, rs_total_items, rs_start_no, len(page_room_scheds))

    # HALAMAN GRID RUANG BELAJAR (DEFAULT)
    else:
        st.markdown("""
            <div class="top-header">
                <div>
                    <h1 class="page-title">Data Ruang Belajar</h1>
                    <p class="page-subtitle">Kapasitas ruang dipakai untuk memeriksa jadwal dan jumlah anggota kelompok.</p>
                </div>
            </div>
        """, unsafe_allow_html=True)

        # CARD 1: FORM TAMBAH RUANG
        with st.form("form_add_room", clear_on_submit=True):
            st.markdown('<div class="card-heading">Tambah ruang</div>', unsafe_allow_html=True)
            col1, col2, col3 = st.columns([5, 4, 3])
            with col1:
                room_name = st.text_input("Nama ruang", placeholder="contoh: Ruang C")
            with col2:
                room_capacity = st.number_input("Kapasitas (siswa)", min_value=1, max_value=200, value=5, step=1)
            with col3:
                btn_simpan_room = st.form_submit_button("Simpan", type="primary", use_container_width=True)

            if btn_simpan_room:
                if not room_name.strip():
                    st.warning("Nama ruang wajib diisi.")
                else:
                    try:
                        database.add_room(room_name.strip(), int(room_capacity))
                        try:
                            database.sync_ruang_ke_html()
                        except Exception:
                            pass
                        st.toast(f"✓ Ruang '{room_name.strip()}' berhasil ditambahkan ke Neon!", icon="🎉")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Gagal menambahkan ruang: {e}")

        # GRID KARTU DAFTAR RUANG BELAJAR
        try:
            rooms = database.get_rooms()
            if not rooms:
                st.markdown(
                    "<div style='background:#ffffff; border:1px solid #f0f4f8; border-radius:16px; padding:28px 20px; text-align:center; color:#64748b;'>"
                    "Belum ada data ruang belajar di database Neon.</div>",
                    unsafe_allow_html=True,
                )
            else:
                for i in range(0, len(rooms), 4):
                    cols = st.columns(4)
                    for col, room in zip(cols, rooms[i:i + 4]):
                        with col:
                            with st.container(border=True):
                                st.markdown('<div class="room-card-marker"></div>', unsafe_allow_html=True)
                                st.markdown(
                                    f'<div class="room-card-title">{html.escape(str(room["name"]))}</div>'
                                    f'<div class="room-card-capacity">Kapasitas <strong>{int(room["capacity"])}</strong> siswa</div>',
                                    unsafe_allow_html=True,
                                )
                                btn_col1, btn_col2 = st.columns(2, gap="small")
                                with btn_col1:
                                    if st.button(
                                        "Lihat",
                                        key=f"btn_view_room_{room['id']}",
                                        type="primary",
                                        use_container_width=True,
                                    ):
                                        st.session_state.selected_room_detail = {
                                            "id": room["id"],
                                            "name": room["name"],
                                            "capacity": room["capacity"],
                                        }
                                        st.rerun()
                                with btn_col2:
                                    if st.button(
                                        "Hapus",
                                        key=f"btn_del_room_{room['id']}",
                                        type="secondary",
                                        use_container_width=True,
                                    ):
                                        try:
                                            database.delete_room(room['id'])
                                            try:
                                                database.sync_ruang_ke_html()
                                                database.sync_jadwal_ke_html()
                                            except Exception:
                                                pass
                                            st.toast(f"✓ Ruang '{room['name']}' berhasil dihapus dari Neon!", icon="🗑️")
                                            st.rerun()
                                        except Exception as e:
                                            st.error(f"Gagal menghapus ruang: {e}")
        except Exception as e:
            st.error(f"Gagal mengambil data ruang belajar dari database Neon: {e}")


# =============================================================================
# 3D. KONTEN UTAMA: HALAMAN JADWAL BELAJAR (TERHUBUNG KE RUANG & TUTOR DI NEON)
# =============================================================================
elif menu == "Jadwal":
    is_tutor_user = (current_user.get("role") == "tutor")
    try:
        program_opts = database.get_programs()
        tutor_opts = database.get_tutors()
        room_opts = database.get_rooms()
        all_schedules = database.get_all_schedules()
        inhal_list = [] if is_tutor_user else database.get_inhal_schedules()
        student_opts_jadwal = [] if is_tutor_user else database.get_students()
        study_groups_jadwal = [] if is_tutor_user else database.get_study_groups()
    except Exception as e:
        program_opts, tutor_opts, room_opts, all_schedules, inhal_list, student_opts_jadwal, study_groups_jadwal = [], [], [], [], [], [], []
        st.error(f"Gagal memuat data Jadwal dari Neon: {e}")

    # TOP HEADER (+ QUICK EXPORT untuk non-tutor)
    if is_tutor_user:
        tutor_display = str(current_user.get("tutor_name") or current_user.get("display_name") or "").strip()
        target_tutor_norm = _normalize_tutor_name(tutor_display)
        tutor_schedules = [
            s for s in all_schedules
            if _normalize_tutor_name(s.get("tutor_name")) == target_tutor_norm
        ]

        st.markdown(f"""
            <div class="top-header" style="margin-bottom: 14px;">
                <div>
                    <h1 class="page-title">Jadwal Belajar</h1>
                    <p class="page-subtitle">Jadwal mengajar khusus untuk <strong>{html.escape(tutor_display)}</strong> (mode hanya lihat).</p>
                </div>
            </div>
        """, unsafe_allow_html=True)

        # TABEL JADWAL REGULER READ-ONLY KHUSUS TUTOR YANG LOGIN
        with st.container(border=True):
            st.markdown('<div class="table-card-marker"></div>', unsafe_allow_html=True)

            th0, th1, th2, th3, th4, th5 = st.columns([0.6, 1.3, 1.7, 2.55, 2.25, 1.6])
            with th0:
                st.markdown('<div class="table-th table-header-marker">NO</div>', unsafe_allow_html=True)
            with th1:
                st.markdown('<div class="table-th">HARI</div>', unsafe_allow_html=True)
            with th2:
                st.markdown('<div class="table-th">WAKTU</div>', unsafe_allow_html=True)
            with th3:
                st.markdown('<div class="table-th">KELOMPOK</div>', unsafe_allow_html=True)
            with th4:
                st.markdown('<div class="table-th">TUTOR</div>', unsafe_allow_html=True)
            with th5:
                st.markdown('<div class="table-th">RUANG</div>', unsafe_allow_html=True)

            if not tutor_schedules:
                st.markdown(
                    f"<div style='text-align: center; color: #64748b; padding: 28px 20px; font-size: 14px;'>"
                    f"Belum ada jadwal mengajar untuk <strong>{html.escape(tutor_display)}</strong>.</div>",
                    unsafe_allow_html=True,
                )
            else:
                page_tutor_scheds, ts_start_no, ts_cur_page, ts_total_pages, ts_total_items = _paginate_items(tutor_schedules, "tutor_jadwal")
                for idx_no, s in enumerate(page_tutor_scheds, start=ts_start_no):
                    r0, r1, r2, r3, r4, r5 = st.columns([0.6, 1.3, 1.7, 2.55, 2.25, 1.6])
                    with r0:
                        st.markdown(f'<div class="table-text-cell" style="color:#64748b; font-weight:600;">{idx_no}</div>', unsafe_allow_html=True)
                    with r1:
                        st.markdown(
                            f'<div class="program-name-cell">{html.escape(str(s["day"]))}</div>',
                            unsafe_allow_html=True,
                        )
                    with r2:
                        st.markdown(
                            f'<div class="table-text-cell">{html.escape(str(s["start_time"]))}–{html.escape(str(s["end_time"]))}</div>',
                            unsafe_allow_html=True,
                        )
                    with r3:
                        kelompok_txt = str(s.get("program_name") or s.get("group_name") or "-")
                        st.markdown(
                            f'<div class="table-text-cell">{html.escape(kelompok_txt)}</div>',
                            unsafe_allow_html=True,
                        )
                    with r4:
                        st.markdown(
                            f'<div class="table-text-cell">{html.escape(str(s["tutor_name"]))}</div>',
                            unsafe_allow_html=True,
                        )
                    with r5:
                        st.markdown(
                            f'<div class="table-text-cell">{html.escape(str(s["room_name"]))}</div>',
                            unsafe_allow_html=True,
                        )
        if tutor_schedules:
            _render_pagination_controls("tutor_jadwal", ts_cur_page, ts_total_pages, ts_total_items, ts_start_no, len(page_tutor_scheds))
    else:
        jh_col1, jh_col2 = st.columns([3.5, 1.3])
        with jh_col1:
            st.markdown("""
                <div class="top-header" style="margin-bottom: 6px;">
                    <div>
                        <h1 class="page-title">Jadwal Belajar &amp; Jadwal Pengganti</h1>
                        <p class="page-subtitle">Kelola jadwal kelas reguler dan buat jadwal pengganti (inhal) untuk siswa yang berhalangan hadir dengan validasi anti-bentrok.</p>
                    </div>
                </div>
            """, unsafe_allow_html=True)
        with jh_col2:
            st.markdown('<div style="height: 14px;"></div>', unsafe_allow_html=True)
            st.download_button(
                "📥 Export Jadwal (.xlsx)",
                data=report_utils.export_schedules_excel(all_schedules, inhal_schedules=inhal_list, subtitle="Jadwal Reguler & Pengganti"),
                file_name=f"Laporan_Jadwal_Optimatika_{datetime.now(timezone(timedelta(hours=7))).strftime('%Y%m%d')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
                key="dl_jadwal_top_xlsx",
            )

        tab_reguler, tab_pengganti = st.tabs([
            f"📅 Jadwal Reguler ({len(all_schedules)})",
            f"🔄 Jadwal Pengganti / Siswa Berhalangan ({sum(1 for x in inhal_list if x.get('status') == 'Terjadwal')} Aktif)",
        ])

        with tab_reguler:
            # CARD 1: FORM TAMBAH / FORM EDIT JADWAL
            editing_sched_id = st.session_state.get("editing_schedule_id")
            editing_sched = next((s for s in all_schedules if s["schedule_id"] == editing_sched_id), None) if editing_sched_id else None

            if editing_sched:
                # MODE EDIT JADWAL
                with st.container(border=True):
                    st.markdown('<div class="form-card-marker"></div>', unsafe_allow_html=True)
                    st.markdown(
                        f'<div class="card-heading">Edit jadwal: <span style="color: var(--primary-blue);">{html.escape(str(editing_sched.get("day")))} ({html.escape(str(editing_sched.get("program_name") or editing_sched.get("group_name") or "-"))})</span></div>',
                        unsafe_allow_html=True
                    )
                    c1, c2, c3, c4, c5 = st.columns(5)
                    with c1:
                        prog_ids = [p["id"] for p in program_opts]
                        cur_prog_id = editing_sched.get("program_id")
                        p_idx = prog_ids.index(cur_prog_id) if cur_prog_id in prog_ids else 0
                        edit_sel_prog = st.selectbox(
                            "Kelompok / Program",
                            program_opts,
                            index=p_idx if program_opts else 0,
                            key="edit_sched_prog",
                            format_func=lambda p: f"{p['name']} ({p['level']})",
                        ) if program_opts else None
                    with c2:
                        matched_tutors = (
                            [t for t in tutor_opts if database.tutor_matches_program(t.get("specialty"), edit_sel_prog["name"])]
                            if edit_sel_prog else tutor_opts
                        )
                        if matched_tutors:
                            tutor_ids = [t["id"] for t in matched_tutors]
                            cur_tutor_id = editing_sched.get("tutor_id")
                            t_idx = tutor_ids.index(cur_tutor_id) if cur_tutor_id in tutor_ids else 0
                            edit_sel_tutor = st.selectbox(
                                "Tutor",
                                matched_tutors,
                                index=t_idx,
                                key="edit_sched_tutor",
                                format_func=lambda t: t["name"],
                            )
                        else:
                            edit_sel_tutor = None
                            prog_lbl = edit_sel_prog["name"] if edit_sel_prog else "program ini"
                            st.text_input("Tutor", value=f"Belum ada tutor {prog_lbl}", disabled=True, key="edit_sched_no_tutor")
                    with c3:
                        room_ids = [r["id"] for r in room_opts]
                        cur_room_id = editing_sched.get("room_id")
                        r_idx = room_ids.index(cur_room_id) if cur_room_id in room_ids else 0
                        edit_sel_room = st.selectbox(
                            "Ruang",
                            room_opts,
                            index=r_idx if room_opts else 0,
                            key="edit_sched_room",
                            format_func=lambda r: r["name"],
                        ) if room_opts else None
                    with c4:
                        days_list = list(database.ALLOWED_SCHEDULE_DAYS)
                        cur_day = str(editing_sched.get("day") or "Senin")
                        d_idx = days_list.index(cur_day) if cur_day in days_list else 0
                        edit_sel_hari = st.selectbox("Hari", days_list, index=d_idx, key="edit_sched_day")
                    with c5:
                        edit_jam_mulai = _time_selectbox("Mulai", default_val=str(editing_sched.get("start_time") or "14:30"), key="edit_sched_start")

                    s1, s2, _ = st.columns([1.5, 1.5, 4])
                    with s1:
                        edit_jam_selesai = _time_selectbox("Selesai", default_val=str(editing_sched.get("end_time") or "16:00"), key="edit_sched_end")
                    with s2:
                        st.markdown('<div style="height: 28px;"></div>', unsafe_allow_html=True)
                        btn_simpan_edit_jadwal = st.button("Simpan", key="btn_save_edit_sched", type="primary", use_container_width=True)

                    c_batal, _ = st.columns([1.5, 8.5])
                    with c_batal:
                        btn_batal_edit_jadwal = st.button("Batal", key="btn_cancel_edit_sched", use_container_width=True)

                    if btn_simpan_edit_jadwal:
                        if not edit_sel_prog or not edit_sel_tutor or not edit_sel_room:
                            st.warning("Pastikan Program, Tutor yang sesuai bidangnya, dan Ruang Belajar sudah dipilih.")
                        else:
                            try:
                                database.update_schedule(
                                    editing_sched["schedule_id"],
                                    edit_sel_room["id"],
                                    edit_sel_tutor["id"],
                                    edit_sel_prog["id"],
                                    edit_sel_hari,
                                    edit_jam_mulai.strip() or "15:00",
                                    edit_jam_selesai.strip() or "16:30",
                                )
                                try:
                                    database.sync_jadwal_ke_html()
                                except Exception:
                                    pass
                                st.session_state["editing_schedule_id"] = None
                                st.toast(
                                    f"✓ Jadwal {edit_sel_prog['name']} di {edit_sel_room['name']} ({edit_sel_hari}, {edit_jam_mulai.strip()}–{edit_jam_selesai.strip()}) diperbarui!",
                                    icon="🎉",
                                )
                                st.rerun()
                            except ValueError as ve:
                                st.warning(f"⚠️ {ve}")
                            except Exception as e:
                                st.error(f"Gagal memperbarui jadwal: {e}")

                    if btn_batal_edit_jadwal:
                        st.session_state["editing_schedule_id"] = None
                        st.rerun()
            else:
                # MODE TAMBAH JADWAL (PERSIS PUBLIC/JADWAL.HTML)
                with st.container(border=True):
                    st.markdown('<div class="form-card-marker"></div>', unsafe_allow_html=True)
                    st.markdown('<div class="card-heading">Tambah jadwal reguler</div>', unsafe_allow_html=True)
                    c1, c2, c3, c4, c5 = st.columns(5)
                    with c1:
                        if program_opts:
                            sel_prog = st.selectbox(
                                "Kelompok",
                                program_opts,
                                key="add_sched_prog",
                                format_func=lambda p: f"{p['name']} ({p['level']})",
                            )
                        else:
                            sel_prog = None
                            st.text_input("Kelompok", value="Belum ada program", disabled=True, key="add_sched_no_prog")
                    with c2:
                        matched_tutors = (
                            [t for t in tutor_opts if database.tutor_matches_program(t.get("specialty"), sel_prog["name"])]
                            if sel_prog else tutor_opts
                        )
                        if matched_tutors:
                            sel_tutor = st.selectbox(
                                "Tutor",
                                matched_tutors,
                                key="add_sched_tutor",
                                format_func=lambda t: t["name"],
                            )
                        else:
                            sel_tutor = None
                            prog_lbl = sel_prog["name"] if sel_prog else "program ini"
                            st.text_input("Tutor", value=f"Belum ada tutor {prog_lbl}", disabled=True, key="add_sched_no_tutor")
                    with c3:
                        if room_opts:
                            sel_room = st.selectbox(
                                "Ruang",
                                room_opts,
                                key="add_sched_room",
                                format_func=lambda r: r["name"],
                            )
                        else:
                            sel_room = None
                            st.text_input("Ruang", value="Belum ada ruang", disabled=True, key="add_sched_no_room")
                    with c4:
                        sel_hari = st.selectbox(
                            "Hari",
                            list(database.ALLOWED_SCHEDULE_DAYS),
                            key="add_sched_day",
                        )
                    with c5:
                        jam_mulai = _time_selectbox("Mulai", default_val="14:30", key="add_sched_start")

                    s1, _ = st.columns([1, 4])
                    with s1:
                        jam_selesai = _time_selectbox("Selesai", default_val="16:00", key="add_sched_end")

                    btn_simpan_jadwal = st.button("Periksa dan simpan", key="btn_save_add_sched", type="primary")

                    if btn_simpan_jadwal:
                        if not sel_prog or not sel_tutor or not sel_room:
                            st.warning("Pastikan Program, Tutor yang sesuai bidangnya, dan Ruang Belajar sudah tersedia di Neon.")
                        else:
                            try:
                                database.add_schedule(
                                    sel_room["id"],
                                    sel_tutor["id"],
                                    sel_prog["id"],
                                    sel_hari,
                                    jam_mulai.strip() or "15:00",
                                    jam_selesai.strip() or "16:30",
                                )
                                try:
                                    database.sync_jadwal_ke_html()
                                except Exception:
                                    pass
                                st.toast(
                                    f"✓ Jadwal {sel_prog['name']} di {sel_room['name']} ({sel_hari}, {jam_mulai.strip()}–{jam_selesai.strip()}) tersimpan!",
                                    icon="🎉",
                                )
                                st.rerun()
                            except ValueError as ve:
                                st.warning(f"⚠️ {ve}")
                            except Exception as e:
                                st.error(f"Gagal menyimpan jadwal: {e}")

            # CARD 2: TABEL DATA JADWAL (PERSIS PUBLIC/JADWAL.HTML)
            with st.container(border=True):
                st.markdown('<div class="table-card-marker"></div>', unsafe_allow_html=True)

                th0, th1, th2, th3, th4, th5, th6 = st.columns([0.55, 1.15, 1.6, 2.15, 1.8, 1.05, 1.7])
                with th0:
                    st.markdown('<div class="table-th table-header-marker">NO</div>', unsafe_allow_html=True)
                with th1:
                    st.markdown('<div class="table-th">HARI</div>', unsafe_allow_html=True)
                with th2:
                    st.markdown('<div class="table-th">WAKTU</div>', unsafe_allow_html=True)
                with th3:
                    st.markdown('<div class="table-th">KELOMPOK</div>', unsafe_allow_html=True)
                with th4:
                    st.markdown('<div class="table-th">TUTOR</div>', unsafe_allow_html=True)
                with th5:
                    st.markdown('<div class="table-th">RUANG</div>', unsafe_allow_html=True)
                with th6:
                    st.markdown('<div class="table-th table-th-center" style="text-align: center; width: 100%; display: block;">AKSI</div>', unsafe_allow_html=True)

                if not all_schedules:
                    st.markdown(
                        "<p style='text-align: center; color: #64748b; padding: 28px 20px; margin: 0;'>"
                        "Belum ada data jadwal belajar di database Neon.</p>",
                        unsafe_allow_html=True,
                    )
                else:
                    page_all_scheds, js_start_no, js_cur_page, js_total_pages, js_total_items = _paginate_items(all_schedules, "jadwal_reguler")
                    for idx_no, s in enumerate(page_all_scheds, start=js_start_no):
                        r0, r1, r2, r3, r4, r5, r6 = st.columns([0.55, 1.15, 1.6, 2.15, 1.8, 1.05, 1.7])
                        with r0:
                            st.markdown(f'<div class="table-text-cell" style="color:#64748b; font-weight:600;">{idx_no}</div>', unsafe_allow_html=True)
                        with r1:
                            st.markdown(
                                f'<div class="program-name-cell">{html.escape(str(s["day"]))}</div>',
                                unsafe_allow_html=True,
                            )
                        with r2:
                            st.markdown(
                                f'<div class="table-text-cell">{html.escape(str(s["start_time"]))}–{html.escape(str(s["end_time"]))}</div>',
                                unsafe_allow_html=True,
                            )
                        with r3:
                            kelompok_txt = str(s.get("program_name") or s.get("group_name") or "-")
                            st.markdown(
                                f'<div class="table-text-cell">{html.escape(kelompok_txt)}</div>',
                                unsafe_allow_html=True,
                            )
                        with r4:
                            st.markdown(
                                f'<div class="table-text-cell">{html.escape(str(s["tutor_name"]))}</div>',
                                unsafe_allow_html=True,
                            )
                        with r5:
                            st.markdown(
                                f'<div class="table-text-cell">{html.escape(str(s["room_name"]))}</div>',
                                unsafe_allow_html=True,
                            )
                        with r6:
                            btn_c1, btn_c2 = st.columns(2)
                            with btn_c1:
                                if st.button("Edit", key=f"btn_edit_jadwal_{s['schedule_id']}"):
                                    st.session_state["editing_schedule_id"] = s["schedule_id"]
                                    st.rerun()
                            with btn_c2:
                                if st.button("Hapus", key=f"btn_del_jadwal_{s['schedule_id']}", type="secondary"):
                                    try:
                                        database.delete_schedule(s["schedule_id"])
                                        try:
                                            database.sync_jadwal_ke_html()
                                        except Exception:
                                            pass
                                        if st.session_state.get("editing_schedule_id") == s["schedule_id"]:
                                            st.session_state["editing_schedule_id"] = None
                                        st.toast("✓ Jadwal berhasil dihapus dari Neon!", icon="🗑️")
                                        st.rerun()
                                    except Exception as e:
                                        st.error(f"Gagal menghapus jadwal: {e}")

            if all_schedules:
                _render_pagination_controls("jadwal_reguler", js_cur_page, js_total_pages, js_total_items, js_start_no, len(page_all_scheds))

        with tab_pengganti:
            # CARD 1: FORM BUAT JADWAL PENGGANTI (SISWA BERHALANGAN / INHAL)
            with st.container(border=True):
                st.markdown('<div class="form-card-marker"></div>', unsafe_allow_html=True)
                ih_hdr_l, ih_hdr_r = st.columns([3.0, 2.0])
                with ih_hdr_l:
                    st.markdown("""
                        <div class="card-heading" style="margin-bottom: 4px;">🔄 Buat Jadwal Baru untuk Siswa Berhalangan (Inhal)</div>
                        <p style="font-size: 13px; color: #64748b; margin-bottom: 6px;">
                            Pilih siswa yang berhalangan hadir, lalu tentukan apakah ingin <strong>membuat jadwal baru khusus</strong> (jam, ruang &amp; tutor tersendiri) atau <strong>menggabungkan ke kelompok belajar</strong> yang kuotanya masih tersedia.
                        </p>
                    """, unsafe_allow_html=True)
                with ih_hdr_r:
                    _render_live_wib_clock(theme="light", align="right")
                    st.markdown("""
                        <div style="text-align: right; margin-top: 4px;">
                            <span style="background-color: #eff6ff; color: #1d4ed8; font-weight: 600; border: 1px solid #bfdbfe; padding: 3px 11px; border-radius: 20px; font-size: 11.5px;">
                                🛡️ Tersimpan di Neon &amp; Anti-Bentrok
                            </span>
                        </div>
                    """, unsafe_allow_html=True)

                if not student_opts_jadwal or not program_opts:
                    st.warning("Pastikan data Siswa dan Program Belajar sudah tersedia di Neon terlebih dahulu.")
                else:
                    ih_mode = st.radio(
                        "Metode Penjadwalan Pengganti",
                        ["Buat Jadwal Baru Khusus", "Gabung ke Kelompok yang Ada"],
                        horizontal=True,
                        key="jadwal_inhal_mode",
                    )

                    today_wib_d = datetime.now(timezone(timedelta(hours=7))).date()
                    default_abs_d = today_wib_d if today_wib_d.weekday() < 5 else database.next_weekday_date(today_wib_d, min_offset_days=0)
                    today_iso = today_wib_d.isoformat()
                    if st.session_state.get("_last_inhal_today_iso") != today_iso:
                        st.session_state["jadwal_inhal_abs_date"] = default_abs_d
                        st.session_state["jadwal_inhal_repl_date"] = database.next_weekday_date(default_abs_d, min_offset_days=1)
                        st.session_state["_last_inhal_today_iso"] = today_iso

                    ic1, ic2, ic3 = st.columns([3.0, 3.0, 2.2])
                    with ic1:
                        ih_student = st.selectbox(
                            "Siswa yang berhalangan",
                            student_opts_jadwal,
                            key="jadwal_inhal_student",
                            format_func=lambda s: f"{s['name']} ({s.get('level') or '-'})",
                        )
                    with ic2:
                        prog_ids_ih = [p["id"] for p in program_opts]
                        stu_prog_id = ih_student.get("program_id") if ih_student else None
                        def_prog_idx = prog_ids_ih.index(stu_prog_id) if stu_prog_id in prog_ids_ih else 0
                        ih_prog = st.selectbox(
                            "Program / Materi yang terlewat",
                            program_opts,
                            index=def_prog_idx,
                            key="jadwal_inhal_prog",
                            format_func=lambda p: f"{p['name']} ({p['level']})",
                        )
                    with ic3:
                        ih_reason = st.selectbox(
                            "Alasan berhalangan",
                            ["Sakit", "Izin Sekolah", "Keperluan Keluarga", "Bentrok Ujian/Les Lain", "Lainnya"],
                            key="jadwal_inhal_reason",
                        )

                    if ih_mode == "Buat Jadwal Baru Khusus":
                        id1, id2, id3, id4, id5 = st.columns([1.8, 1.4, 1.8, 1.4, 3.2])
                        with id1:
                            ih_absent_date = st.date_input("Tanggal berhalangan", key="jadwal_inhal_abs_date", format="DD/MM/YYYY")
                        ih_absent_day = database.get_indonesian_day_name(ih_absent_date)
                        with id2:
                            abs_day_lbl = ih_absent_day if ih_absent_day in database.ALLOWED_SCHEDULE_DAYS else f"{ih_absent_day} (Libur)"
                            st.text_input("Hari berhalangan", value=abs_day_lbl, disabled=True, key="jadwal_inhal_abs_day_auto")
                        with id3:
                            default_repl_d = database.next_weekday_date(ih_absent_date, min_offset_days=1)
                            if st.session_state.get("_last_inhal_mode") != ih_mode:
                                st.session_state["jadwal_inhal_repl_date"] = default_repl_d
                            ih_repl_date = st.date_input("Tanggal pengganti", key="jadwal_inhal_repl_date", format="DD/MM/YYYY")
                        ih_repl_day = database.get_indonesian_day_name(ih_repl_date)
                        with id4:
                            repl_day_lbl = ih_repl_day if ih_repl_day in database.ALLOWED_SCHEDULE_DAYS else f"{ih_repl_day} (Libur)"
                            st.text_input("Hari pengganti", value=repl_day_lbl, disabled=True, key="jadwal_inhal_repl_day_auto")
                        with id5:
                            ih_notes = st.text_input("Catatan materi / keterangan (opsional)", placeholder="contoh: Ganti pertemuan Bab Aljabar", key="jadwal_inhal_notes")

                        st.session_state["_last_inhal_mode"] = ih_mode

                        if ih_absent_day not in database.ALLOWED_SCHEDULE_DAYS:
                            st.warning(f"⚠️ Tanggal berhalangan ({ih_absent_date.strftime('%d/%m/%Y')}) jatuh pada hari **{ih_absent_day}**. Pilih tanggal di hari Senin s/d Jumat.")
                        if ih_repl_day not in database.ALLOWED_SCHEDULE_DAYS:
                            st.warning(f"⚠️ Tanggal pengganti ({ih_repl_date.strftime('%d/%m/%Y')}) jatuh pada hari **{ih_repl_day}**. Pilih tanggal di hari Senin s/d Jumat.")

                        nb1, nb2, nb3, nb4 = st.columns([1.6, 1.6, 2.8, 3.0])
                        with nb1:
                            ih_start = _time_selectbox("Jam mulai", default_val="14:30", key="jadwal_inhal_start")
                        with nb2:
                            ih_end = _time_selectbox("Jam selesai", default_val="16:00", key="jadwal_inhal_end")
                        with nb3:
                            ih_room = st.selectbox(
                                "Ruang belajar",
                                room_opts,
                                key="jadwal_inhal_room",
                                format_func=lambda r: f"{r['name']} (kap. {r['capacity']})",
                            ) if room_opts else None
                            if not room_opts:
                                st.text_input("Ruang belajar", value="Belum ada ruang", disabled=True, key="jadwal_inhal_no_room")
                        with nb4:
                            matched_ih_tutors = [
                                t for t in tutor_opts
                                if database.tutor_matches_program(t.get("specialty"), ih_prog["name"])
                            ] if ih_prog else tutor_opts
                            if matched_ih_tutors:
                                ih_tutor = st.selectbox(
                                    "Tutor pengajar",
                                    matched_ih_tutors,
                                    key="jadwal_inhal_tutor",
                                    format_func=lambda t: t["name"],
                                )
                            else:
                                ih_tutor = None
                                st.text_input("Tutor pengajar", value=f"Belum ada tutor {ih_prog['name']}", disabled=True, key="jadwal_inhal_no_tutor")

                        if st.button("Periksa Bentrok & Simpan Jadwal Pengganti", key="btn_save_inhal_new", type="primary"):
                            if not ih_room or not ih_tutor:
                                st.warning("Pastikan Ruang Belajar dan Tutor yang sesuai bidang program sudah tersedia.")
                            else:
                                try:
                                    database.add_inhal_schedule(
                                        student_id=ih_student["id"],
                                        program_id=ih_prog["id"],
                                        absent_day=ih_absent_day,
                                        replacement_day=ih_repl_day,
                                        start_time=ih_start,
                                        end_time=ih_end,
                                        room_id=ih_room["id"],
                                        tutor_id=ih_tutor["id"],
                                        absent_date=ih_absent_date,
                                        replacement_date=ih_repl_date,
                                        reason=ih_reason,
                                        mode="Jadwal Baru",
                                        notes=ih_notes,
                                    )
                                    st.toast(
                                        f"✓ Jadwal pengganti baru untuk '{ih_student['name']}' ({ih_repl_day}, {ih_repl_date.strftime('%d/%m/%Y')} {ih_start}–{ih_end} di {ih_room['name']}) tersimpan ke Neon!",
                                        icon="🎉",
                                    )
                                    st.rerun()
                                except ValueError as ve:
                                    st.warning(f"⚠️ {ve}")
                                except Exception as e:
                                    st.error(f"Gagal menyimpan jadwal pengganti: {e}")
                    else:
                        # MODE GABUNG KELOMPOK YANG ADA
                        matching_groups_ih = [
                            g for g in study_groups_jadwal
                            if g.get("program_id") == ih_prog["id"]
                            or database.tutor_matches_program(g.get("program_name"), ih_prog["name"])
                        ]
                        id1, id2, id3 = st.columns([2, 1.5, 4.5])
                        with id1:
                            ih_absent_date = st.date_input("Tanggal berhalangan", key="jadwal_inhal_abs_date", format="DD/MM/YYYY")
                        ih_absent_day = database.get_indonesian_day_name(ih_absent_date)
                        with id2:
                            abs_day_lbl = ih_absent_day if ih_absent_day in database.ALLOWED_SCHEDULE_DAYS else f"{ih_absent_day} (Libur)"
                            st.text_input("Hari berhalangan", value=abs_day_lbl, disabled=True, key="jadwal_inhal_abs_day_auto")
                        with id3:
                            ih_notes = st.text_input("Catatan materi / keterangan (opsional)", placeholder="contoh: Ganti pertemuan Bab Aljabar", key="jadwal_inhal_notes")

                        if ih_absent_day not in database.ALLOWED_SCHEDULE_DAYS:
                            st.warning(f"⚠️ Tanggal berhalangan ({ih_absent_date.strftime('%d/%m/%Y')}) jatuh pada hari **{ih_absent_day}**. Pilih tanggal di hari Senin s/d Jumat.")

                        if not matching_groups_ih:
                            st.session_state["_last_inhal_mode"] = ih_mode
                            st.info(
                                f"Belum ada kelompok belajar untuk program **{ih_prog['name']}**. "
                                "Pilih mode **Buat Jadwal Baru Khusus** di atas untuk langsung membuat jadwal pengganti tersendiri."
                            )
                        else:
                            gk1, gk2, gk3, gk4, gk5 = st.columns([3.0, 1.7, 1.8, 1.2, 1.2])
                            with gk1:
                                ih_target_grp = st.selectbox(
                                    "Pilih kelompok belajar tujuan",
                                    matching_groups_ih,
                                    key="jadwal_inhal_target_grp",
                                    format_func=lambda g: f"{g['name']} · {g['room_name']} · {g['schedule_summary']}",
                                )
                            grp_scheds = ih_target_grp.get("schedules") or []
                            grp_days = [s["day"] for s in grp_scheds if s.get("day") in database.ALLOWED_SCHEDULE_DAYS]
                            with gk2:
                                ih_grp_day = st.selectbox(
                                    "Hari kelompok",
                                    grp_days if grp_days else list(database.ALLOWED_SCHEDULE_DAYS),
                                    key="jadwal_inhal_grp_day",
                                )
                            suggested_grp_date = database.next_weekday_date(ih_absent_date, target_day_name=ih_grp_day, min_offset_days=1)
                            grp_sync_token = f"{ih_target_grp['id']}|{ih_grp_day}"
                            if st.session_state.get("_last_inhal_grp_sync") != grp_sync_token or st.session_state.get("_last_inhal_mode") != ih_mode:
                                st.session_state["jadwal_inhal_repl_date"] = suggested_grp_date
                                st.session_state["_last_inhal_grp_sync"] = grp_sync_token
                            st.session_state["_last_inhal_mode"] = ih_mode

                            with gk3:
                                ih_repl_date = st.date_input("Tanggal pengganti", key="jadwal_inhal_repl_date", format="DD/MM/YYYY")
                            actual_grp_date_day = database.get_indonesian_day_name(ih_repl_date)

                            matched_day_sc = next((s for s in grp_scheds if s["day"] == ih_grp_day), grp_scheds[0] if grp_scheds else None)
                            with gk4:
                                ih_grp_start = _time_selectbox("Jam mulai", default_val=(matched_day_sc["start_time"] if matched_day_sc else "14:30"), key="jadwal_inhal_grp_start")
                            with gk5:
                                ih_grp_end = _time_selectbox("Jam selesai", default_val=(matched_day_sc["end_time"] if matched_day_sc else "16:00"), key="jadwal_inhal_grp_end")

                            if actual_grp_date_day != ih_grp_day:
                                st.warning(
                                    f"⚠️ Tanggal pengganti **{ih_repl_date.strftime('%d/%m/%Y')}** adalah hari **{actual_grp_date_day}**, "
                                    f"sedangkan jadwal kelompok yang dipilih adalah hari **{ih_grp_day}** (disarankan: {suggested_grp_date.strftime('%d/%m/%Y')})."
                                )

                            inhal_cnt_map = database.get_group_inhal_counts(replacement_day=ih_grp_day, replacement_date=ih_repl_date)
                            active_inhal_for_grp = sum(inhal_cnt_map.get(rid, 0) for rid in (ih_target_grp.get("row_ids") or [ih_target_grp["id"]]))
                            reg_count = len(ih_target_grp.get("members") or [])
                            grp_cap = int(ih_target_grp.get("capacity") or 5)
                            sisa_kursi_grp = grp_cap - reg_count - active_inhal_for_grp
                            st.caption(
                                f"Kuota **{ih_target_grp['name']}** ({ih_target_grp['room_name']}, Tutor: {ih_target_grp['tutor_name']}): "
                                f"{reg_count} reguler + {active_inhal_for_grp} inhal / kapasitas {grp_cap} "
                                f"(**sisa {max(0, sisa_kursi_grp)} kursi**)."
                            )

                            if st.button("Simpan Jadwal Pengganti (Gabung Kelompok)", key="btn_save_inhal_join", type="primary"):
                                try:
                                    database.add_inhal_schedule(
                                        student_id=ih_student["id"],
                                        program_id=ih_prog["id"],
                                        absent_day=ih_absent_day,
                                        replacement_day=ih_grp_day,
                                        start_time=ih_grp_start,
                                        end_time=ih_grp_end,
                                        room_id=ih_target_grp.get("room_id"),
                                        tutor_id=ih_target_grp.get("tutor_id"),
                                        target_group_id=ih_target_grp["id"],
                                        absent_date=ih_absent_date,
                                        replacement_date=ih_repl_date,
                                        reason=ih_reason,
                                        mode="Gabung Kelompok",
                                        notes=ih_notes,
                                    )
                                    st.toast(
                                        f"✓ '{ih_student['name']}' dijadwalkan inhal ke '{ih_target_grp['name']}' ({ih_grp_day}, {ih_repl_date.strftime('%d/%m/%Y')} {ih_grp_start}–{ih_grp_end})!",
                                        icon="🎉",
                                    )
                                    st.rerun()
                                except ValueError as ve:
                                    st.warning(f"⚠️ {ve}")
                                except Exception as e:
                                    st.error(f"Gagal menyimpan jadwal pengganti: {e}")

            # CARD 2: TABEL DAFTAR JADWAL PENGGANTI (INHAL) DARI NEON
            with st.container(border=True):
                st.markdown('<div class="table-card-marker"></div>', unsafe_allow_html=True)
                f_left, f_right = st.columns([3.5, 1.5])
                with f_left:
                    st.markdown('<div class="card-heading" style="margin-bottom: 6px;">📋 Daftar Jadwal Pengganti (Siswa Berhalangan)</div>', unsafe_allow_html=True)
                with f_right:
                    filter_ih_status = st.selectbox(
                        "Filter status",
                        ["Semua", "Terjadwal", "Selesai", "Dibatalkan"],
                        label_visibility="collapsed",
                        key="jadwal_inhal_filter_status",
                    )

                shown_inhal = (
                    inhal_list
                    if filter_ih_status == "Semua"
                    else [x for x in inhal_list if str(x.get("status") or "Terjadwal") == filter_ih_status]
                )

                th0, th1, th2, th3, th4, th5, th6 = st.columns([0.55, 2.0, 1.7, 1.8, 2.15, 1.25, 1.75])
                with th0:
                    st.markdown('<div class="table-th table-header-marker">NO</div>', unsafe_allow_html=True)
                with th1:
                    st.markdown('<div class="table-th">SISWA &amp; MATERI</div>', unsafe_allow_html=True)
                with th2:
                    st.markdown('<div class="table-th">BERHALANGAN</div>', unsafe_allow_html=True)
                with th3:
                    st.markdown('<div class="table-th">JADWAL PENGGANTI</div>', unsafe_allow_html=True)
                with th4:
                    st.markdown('<div class="table-th">RUANG, TUTOR &amp; MODE</div>', unsafe_allow_html=True)
                with th5:
                    st.markdown('<div class="table-th">STATUS</div>', unsafe_allow_html=True)
                with th6:
                    st.markdown('<div class="table-th" style="text-align:center;">AKSI</div>', unsafe_allow_html=True)

                if not shown_inhal:
                    st.markdown(
                        "<p style='text-align: center; color: #64748b; padding: 28px 20px; margin: 0;'>"
                        "Belum ada data jadwal pengganti (inhal) pada filter ini.</p>",
                        unsafe_allow_html=True,
                    )
                else:
                    page_inhal, ih_start_no, ih_cur_page, ih_total_pages, ih_total_items = _paginate_items(shown_inhal, "jadwal_inhal", filter_sig=filter_ih_status)
                    for idx_no, ih in enumerate(page_inhal, start=ih_start_no):
                        r0, r1, r2, r3, r4, r5, r6 = st.columns([0.55, 2.0, 1.7, 1.8, 2.15, 1.25, 1.75])
                        with r0:
                            st.markdown(f'<div class="table-text-cell" style="color:#64748b; font-weight:600;">{idx_no}</div>', unsafe_allow_html=True)
                        with r1:
                            st.markdown(
                                f'<div class="program-name-cell">{html.escape(str(ih["student_name"]))}</div>'
                                f'<div style="font-size:12px; color:#64748b;">{html.escape(str(ih["program_name"]))} ({html.escape(str(ih["student_level"]))})</div>',
                                unsafe_allow_html=True,
                            )
                        with r2:
                            abs_dt_txt = ih.get("absent_date_str") or "-"
                            st.markdown(
                                f'<div class="table-text-cell" style="color:#dc2626; font-weight:600;">{html.escape(str(ih["absent_day"]))}</div>'
                                f'<div style="font-size:11.5px; color:#64748b;">{html.escape(abs_dt_txt)} · {html.escape(str(ih["reason"]))}</div>',
                                unsafe_allow_html=True,
                            )
                        with r3:
                            rep_dt_txt = ih.get("replacement_date_str") or "-"
                            st.markdown(
                                f'<div class="table-text-cell"><strong>{html.escape(str(ih["replacement_day"]))}</strong> · {html.escape(str(ih["start_time"]))}–{html.escape(str(ih["end_time"]))}</div>'
                                f'<div style="font-size:11.5px; color:#64748b;">Tgl: {html.escape(rep_dt_txt)}</div>',
                                unsafe_allow_html=True,
                            )
                        with r4:
                            mode_lbl = str(ih.get("mode") or "Jadwal Baru")
                            grp_lbl = f" ({ih['target_group_name']})" if mode_lbl == "Gabung Kelompok" and ih.get("target_group_name") not in (None, "-") else ""
                            st.markdown(
                                f'<div class="table-text-cell">{html.escape(str(ih["room_name"]))} · {html.escape(str(ih["tutor_name"]))}</div>'
                                f'<div style="font-size:11.5px; color:#1e50bb; font-weight:600;">{html.escape(mode_lbl + grp_lbl)}</div>',
                                unsafe_allow_html=True,
                            )
                        with r5:
                            st_ih = str(ih.get("status") or "Terjadwal")
                            if st_ih == "Selesai":
                                b_cls = "badge-status badge-status-lunas"
                            elif st_ih == "Dibatalkan":
                                b_cls = "badge-status badge-status-menunggak"
                            else:
                                b_cls = "badge-status badge-status-belum"
                            st.markdown(f'<span class="{b_cls}" style="font-size:11.5px; padding:3px 10px;">{html.escape(st_ih)}</span>', unsafe_allow_html=True)
                        with r6:
                            ac1, ac2 = st.columns(2)
                            with ac1:
                                if st_ih == "Terjadwal":
                                    if st.button("Selesai", key=f"btn_done_ih_{ih['id']}", type="primary"):
                                        database.update_inhal_status(ih["id"], "Selesai")
                                        st.toast(f"✓ Jadwal inhal '{ih['student_name']}' ditandai selesai.")
                                        st.rerun()
                                elif st_ih != "Dibatalkan":
                                    if st.button("Batal", key=f"btn_canc_ih_{ih['id']}", type="secondary"):
                                        database.update_inhal_status(ih["id"], "Dibatalkan")
                                        st.rerun()
                            with ac2:
                                if st.button("Hapus", key=f"btn_del_ih_{ih['id']}", type="secondary"):
                                    try:
                                        database.delete_inhal_schedule(ih["id"])
                                        st.toast("✓ Data jadwal pengganti dihapus.", icon="🗑️")
                                        st.rerun()
                                    except Exception as e:
                                        st.error(f"Gagal menghapus: {e}")

            if shown_inhal:
                _render_pagination_controls("jadwal_inhal", ih_cur_page, ih_total_pages, ih_total_items, ih_start_no, len(page_inhal))


# =============================================================================
# 3E. KONTEN UTAMA: HALAMAN TERBITKAN TAGIHAN (PERSIS PUBLIC/TAGIHAN.HTML)
# =============================================================================
elif menu == "Tagihan":
    # TOP HEADER (PERSIS GAMBAR REFERENSI)
    st.markdown("""
        <div class="top-header">
            <div>
                <h1 class="page-title">Terbitkan Tagihan</h1>
                <p class="page-subtitle">Tetapkan harga tarif tiap program lalu terbitkan tagihan (jatuh tempo setiap tanggal 5; pendaftar setelah tanggal 5 jatuh tempo ke bulan berikutnya).</p>
            </div>
        </div>
    """, unsafe_allow_html=True)

    programs_tarif = []
    try:
        programs_tarif = database.get_programs()
    except Exception as e:
        st.error(f"Gagal memuat daftar program dari Neon: {e}")

    # CARD 1A: PENGATURAN TARIF / HARGA PROGRAM
    with st.container(border=True):
        st.markdown('<div class="form-card-marker"></div>', unsafe_allow_html=True)
        st.markdown('<div class="card-heading">Tetapkan Tarif / Harga Program</div>', unsafe_allow_html=True)
        if not programs_tarif:
            st.warning("Belum ada program belajar. Tambahkan program di menu Program terlebih dahulu.")
        else:
            t_col1, t_col2, t_col3 = st.columns([4.5, 3.5, 2.5])
            with t_col1:
                sel_tarif_prog = st.selectbox(
                    "Pilih Program",
                    programs_tarif,
                    key="tarif_prog_select",
                    format_func=lambda p: (
                        f"{p['name']} ({p['level']}) — {database.format_rupiah(p['price'])}"
                        if p.get("price") and int(p["price"]) > 0
                        else f"{p['name']} ({p['level']}) — Belum ada tarif"
                    ),
                )
            with t_col2:
                cur_tarif_val = int(sel_tarif_prog.get("price") or 0) if sel_tarif_prog else 0
                if st.session_state.get("_last_tarif_prog_id") != (sel_tarif_prog["id"] if sel_tarif_prog else None):
                    st.session_state["_last_tarif_prog_id"] = sel_tarif_prog["id"] if sel_tarif_prog else None
                    st.session_state["tarif_price_input"] = cur_tarif_val
                input_tarif_rp = st.number_input(
                    "Harga Tarif / Bulan (Rp)",
                    min_value=0,
                    step=10000,
                    key="tarif_price_input",
                )
            with t_col3:
                btn_simpan_tarif = st.button("Simpan Tarif", key="btn_save_tarif", type="primary", use_container_width=True)

            if btn_simpan_tarif and sel_tarif_prog:
                try:
                    database.set_program_price(sel_tarif_prog["id"], int(input_tarif_rp))
                    st.toast(f"✓ Tarif '{sel_tarif_prog['name']}' disimpan: {database.format_rupiah(input_tarif_rp)}!", icon="🎉")
                    st.rerun()
                except ValueError as ve:
                    st.error(f"❌ {ve}")
                except Exception as e:
                    st.error(f"Gagal menyimpan tarif: {e}")

            # Ringkasan status tarif semua program
            tarif_pills = []
            for p in programs_tarif:
                if p.get("price") and int(p["price"]) > 0:
                    tarif_pills.append(
                        f'<span class="badge-status badge-status-lunas" style="margin: 2px 4px 2px 0;">'
                        f'{html.escape(p["name"])}: {database.format_rupiah(p["price"])}</span>'
                    )
                else:
                    tarif_pills.append(
                        f'<span class="badge-status badge-status-menunggak" style="margin: 2px 4px 2px 0;">'
                        f'{html.escape(p["name"])}: Belum ditetapkan</span>'
                    )
            st.markdown(f'<div style="margin-top: 8px; display: flex; flex-wrap: wrap; gap: 4px;">{"".join(tarif_pills)}</div>', unsafe_allow_html=True)

    # CARD 1B: FORM PERIODE, SORTIR, TERBITKAN & EXPORT EXCEL
    all_summary_tagihan = {"bills": []}
    try:
        all_summary_tagihan = database.get_billing_summary()
    except Exception:
        pass
    base_periods = [
        "Oktober 2026", "November 2026", "Desember 2026",
        "Januari 2027", "Februari 2027", "Maret 2027",
        "April 2027", "Mei 2027", "Juni 2027",
    ]
    db_periods = [str(b.get("period") or "").strip() for b in all_summary_tagihan.get("bills", []) if b.get("period")]
    period_options = list(base_periods)
    for dp in db_periods:
        if dp and dp not in period_options:
            period_options.append(dp)

    with st.container(border=True):
        st.markdown('<div class="card-box-marker"></div>', unsafe_allow_html=True)
        c_p1, c_p2, c_p3 = st.columns([4, 4, 3.5])
        with c_p1:
            sel_periode = st.selectbox(
                "Periode tagihan",
                period_options,
                key="tagihan_periode_select",
            )
        with c_p2:
            sel_sort_tagihan = st.selectbox(
                "Urutkan berdasarkan",
                [
                    "Default (No. Tagihan)",
                    "Jatuh Tempo Terdekat",
                    "Jatuh Tempo Terjauh",
                ],
                key="tagihan_sort_select",
            )
        with c_p3:
            st.markdown('<div style="height: 28px;"></div>', unsafe_allow_html=True)
            btn_terbitkan = st.button("Terbitkan untuk semua siswa", key="btn_terbitkan_tagihan", type="primary", use_container_width=True)

        if btn_terbitkan:
            try:
                published = database.publish_bills_for_period(sel_periode)
                try:
                    database.sync_tagihan_ke_html(sel_periode)
                    database.sync_pembayaran_ke_html()
                except Exception:
                    pass
                st.toast(f"✓ Tagihan periode {sel_periode} berhasil diterbitkan untuk {len(published)} siswa!", icon="🎉")
                st.rerun()
            except ValueError as ve:
                st.error(f"❌ {ve}")
            except Exception as e:
                st.error(f"Gagal menerbitkan tagihan: {e}")

    # Ambil data tagihan periode terpilih untuk tabel & export Excel
    period_bills = []
    period_bills_err = None
    try:
        period_bills = database.get_bills_by_period(sel_periode)
        if sel_sort_tagihan == "Jatuh Tempo Terdekat":
            period_bills = sorted(
                period_bills,
                key=lambda b: (str(b.get("due_date") or "9999-12-31"), int(b.get("bill_id") or 0)),
            )
        elif sel_sort_tagihan == "Jatuh Tempo Terjauh":
            period_bills = sorted(
                period_bills,
                key=lambda b: (str(b.get("due_date") or "0000-01-01"), -int(b.get("bill_id") or 0)),
                reverse=True,
            )
    except Exception as e:
        period_bills_err = e

    # Baris tombol Export Laporan Tagihan ke Excel
    ex_t1, ex_t2, _ = st.columns([2.3, 2.5, 4.2])
    with ex_t1:
        st.download_button(
            f"📥 Export Excel ({sel_periode})",
            data=report_utils.export_bills_excel(period_bills, title_period=sel_periode),
            file_name=f"Tagihan_{sel_periode.replace(' ', '_')}_{datetime.now(timezone(timedelta(hours=7))).strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            key="dl_tagihan_period_xlsx",
        )
    with ex_t2:
        st.download_button(
            "📥 Export Semua Periode (.xlsx)",
            data=report_utils.export_bills_excel(all_summary_tagihan.get("bills", []), title_period="Semua Periode"),
            file_name=f"Tagihan_Semua_Periode_{datetime.now(timezone(timedelta(hours=7))).strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            key="dl_tagihan_all_xlsx",
        )

    # CARD 2: TABEL DAFTAR TAGIHAN PERIODE
    with st.container(border=True):
        st.markdown('<div class="table-card-marker"></div>', unsafe_allow_html=True)

        th0, th1, th2, th3, th4, th5, th6, th7 = st.columns([0.55, 1.8, 1.7, 1.9, 1.15, 1.15, 1.25, 1.05])
        with th0:
            st.markdown('<div class="table-th table-header-marker">NO</div>', unsafe_allow_html=True)
        with th1:
            st.markdown('<div class="table-th">NO. TAGIHAN</div>', unsafe_allow_html=True)
        with th2:
            st.markdown('<div class="table-th">SISWA</div>', unsafe_allow_html=True)
        with th3:
            st.markdown('<div class="table-th">PROGRAM</div>', unsafe_allow_html=True)
        with th4:
            st.markdown('<div class="table-th">PERIODE</div>', unsafe_allow_html=True)
        with th5:
            st.markdown('<div class="table-th">JATUH TEMPO</div>', unsafe_allow_html=True)
        with th6:
            st.markdown('<div class="table-th">STATUS</div>', unsafe_allow_html=True)
        with th7:
            st.markdown('<div class="table-th" style="text-align:right;">NOMINAL</div>', unsafe_allow_html=True)

        if period_bills_err is not None:
            st.error(f"Gagal mengambil data tagihan periode dari database Neon: {period_bills_err}")
        elif not period_bills:
            st.markdown(
                "<p style='text-align: center; color: #64748b; padding: 48px 20px; margin: 0; font-size: 14.5px;'>"
                "Belum ada tagihan pada periode ini.</p>",
                unsafe_allow_html=True,
            )
        else:
            page_period_bills, pb_start_no, pb_cur_page, pb_total_pages, pb_total_items = _paginate_items(
                period_bills, "tagihan_periode", filter_sig=f"{sel_periode}|{sel_sort_tagihan}"
            )
            for idx_no, b in enumerate(page_period_bills, start=pb_start_no):
                r0, r1, r2, r3, r4, r5, r6, r7 = st.columns([0.55, 1.8, 1.7, 1.9, 1.15, 1.15, 1.25, 1.05])
                with r0:
                    st.markdown(f'<div class="table-text-cell" style="color:#64748b; font-weight:600;">{idx_no}</div>', unsafe_allow_html=True)
                with r1:
                    st.markdown(
                        f'<code style="font-size:13px; color:#d63384;">{html.escape(b["invoice_no"])}</code>',
                        unsafe_allow_html=True,
                    )
                with r2:
                    st.markdown(
                        f'<div class="program-name-cell">{html.escape(b["student_name"])}</div>',
                        unsafe_allow_html=True,
                    )
                with r3:
                    st.markdown(
                        f'<div class="table-text-cell">{html.escape(b["program_name"])}</div>',
                        unsafe_allow_html=True,
                    )
                with r4:
                    st.markdown(
                        f'<div class="table-text-cell">{html.escape(str(b.get("period") or sel_periode))}</div>',
                        unsafe_allow_html=True,
                    )
                with r5:
                    st.markdown(
                        f'<div class="table-text-cell">{html.escape(str(b.get("due_date_str") or "-"))}</div>',
                        unsafe_allow_html=True,
                    )
                with r6:
                    badge_status = (
                        '<span class="badge-status badge-status-lunas" style="font-size: 11.5px; padding: 3px 10px;">Sudah Bayar</span>'
                        if b.get("is_lunas")
                        else '<span class="badge-status badge-status-belum" style="font-size: 11.5px; padding: 3px 10px;">Belum Bayar</span>'
                    )
                    st.markdown(badge_status, unsafe_allow_html=True)
                with r7:
                    amt = b.get("total_amount") or b.get("amount") or 0
                    st.markdown(
                        f'<div class="program-name-cell" style="text-align:right;">{database.format_rupiah(amt)}</div>',
                        unsafe_allow_html=True,
                    )

    if period_bills_err is None and period_bills:
        _render_pagination_controls("tagihan_periode", pb_cur_page, pb_total_pages, pb_total_items, pb_start_no, len(page_period_bills))


# =============================================================================
# 3F. KONTEN UTAMA: HALAMAN CATAT PEMBAYARAN (CRUD KE NEON POSTGRESQL)
# =============================================================================
elif menu == "Pembayaran":
    summary = {"bills": [], "stats": {"lunas": 0, "belum_lunas": 0, "menunggak": 0}}
    student_opts = []
    pay_load_err = None
    try:
        summary = database.get_billing_summary()
        student_opts = database.get_students()
    except Exception as e:
        pay_load_err = e

    bills = summary["bills"]
    stats = summary["stats"]

    ph1, ph2 = st.columns([3.5, 1.4])
    with ph1:
        st.markdown("""
            <div class="top-header" style="margin-bottom: 6px;">
                <div>
                    <h1 class="page-title">Catat Pembayaran</h1>
                    <p class="page-subtitle">Status dihitung dari total bayar dan jatuh tempo secara real-time di Neon PostgreSQL.</p>
                </div>
            </div>
        """, unsafe_allow_html=True)
    with ph2:
        st.markdown('<div style="height: 14px;"></div>', unsafe_allow_html=True)
        st.download_button(
            "📥 Export Excel (.xlsx)",
            data=report_utils.export_bills_excel(bills, title_period="Semua Periode"),
            file_name=f"Laporan_Tagihan_Pembayaran_{datetime.now(timezone(timedelta(hours=7))).strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            key="dl_pembayaran_xlsx",
        )

    # 3 Kartu Ringkasan
    sc1, sc2, sc3 = st.columns(3)
    with sc1:
        st.markdown(f"""
            <div class="stat-card stat-card-lunas">
                <div class="stat-label">LUNAS</div>
                <div class="stat-value">{stats['lunas']}</div>
            </div>
        """, unsafe_allow_html=True)
    with sc2:
        st.markdown(f"""
            <div class="stat-card stat-card-belum">
                <div class="stat-label">BELUM LUNAS</div>
                <div class="stat-value">{stats['belum_lunas']}</div>
            </div>
        """, unsafe_allow_html=True)
    with sc3:
        st.markdown(f"""
            <div class="stat-card stat-card-menunggak">
                <div class="stat-label">MENUNGGAK</div>
                <div class="stat-value">{stats['menunggak']}</div>
            </div>
        """, unsafe_allow_html=True)

    # CARD 1: FORM CATAT PEMBAYARAN (PEMBAYARAN PENUH TANPA CICILAN)
    unpaid_bills = [b for b in bills if not b.get("is_lunas") and int(b.get("remaining_amount") or 0) > 0]
    with st.container(border=True):
        st.markdown('<div class="form-card-marker"></div>', unsafe_allow_html=True)
        st.markdown('<div class="card-heading">Catat pembayaran</div>', unsafe_allow_html=True)
        p1, p2, p3 = st.columns([5, 4, 3])
        with p1:
            if unpaid_bills:
                sel_bill = st.selectbox(
                    "Tagihan",
                    unpaid_bills,
                    key="pay_select_bill",
                    format_func=lambda b: f"{b['student_name']} ({b.get('period') or 'Oktober 2026'}) · tagihan {database.format_rupiah(b['remaining_amount'])}",
                )
            elif bills:
                sel_bill = None
                st.text_input("Tagihan", value="Semua tagihan sudah lunas", disabled=True, key="pay_all_paid")
            else:
                sel_bill = None
                st.text_input("Tagihan", value="Belum ada tagihan", disabled=True, key="pay_no_bill")
        with p2:
            if sel_bill and st.session_state.get("_last_pay_bill_id") != sel_bill["bill_id"]:
                st.session_state["_last_pay_bill_id"] = sel_bill["bill_id"]
                st.session_state["pay_amount_input"] = int(sel_bill["remaining_amount"])
            elif not sel_bill:
                st.session_state["pay_amount_input"] = 0
            pay_amount = st.number_input("Jumlah dibayar (Rp)", min_value=0, step=10000, key="pay_amount_input")
        with p3:
            btn_catat = st.button("Catat pembayaran", key="btn_catat_pembayaran", type="primary", use_container_width=True)

        if sel_bill and sel_bill["remaining_amount"] > 0:
            st.caption(
                f"Nominal wajib dibayar sesuai tagihan: **{database.format_rupiah(sel_bill['remaining_amount'])}** "
                "(pembayaran penuh, tidak menerima cicilan)."
            )

        if btn_catat:
            if not sel_bill:
                st.warning("Tidak ada tagihan yang dipilih.")
            elif sel_bill["paid_amount"] >= sel_bill["total_amount"] or sel_bill["remaining_amount"] <= 0:
                st.warning("⚠️ Tagihan Sudah di Bayar !!")
                st.toast("Tagihan Sudah di Bayar !!", icon="⚠️")
            elif int(pay_amount) <= 0:
                st.error("❌ Masukkan nominal pembayaran sesuai dengan tagihan.")
            elif int(pay_amount) != int(sel_bill["remaining_amount"]):
                st.error("Pembayaran tidak bisa di cicil !!")
            else:
                try:
                    database.add_payment(sel_bill["bill_id"], int(pay_amount))
                    st.session_state["_last_pay_bill_id"] = None
                    try:
                        database.sync_pembayaran_ke_html()
                        database.sync_tagihan_ke_html()
                    except Exception:
                        pass
                    st.toast(f"✓ Pembayaran untuk {sel_bill['student_name']} berhasil dicatat ke Neon!", icon="🎉")
                    st.rerun()
                except ValueError as ve:
                    st.error(f"❌ {ve}")
                except Exception as e:
                    st.error(f"Gagal mencatat pembayaran: {e}")

    # Tambah Tagihan Siswa Baru (Opsional)
    with st.expander("+ Buat Tagihan Siswa Baru"):
        with st.form("form_add_bill", clear_on_submit=True):
            b1, b2, b3, b4 = st.columns([3, 3, 2, 2])
            with b1:
                if student_opts:
                    sel_new_student = st.selectbox(
                        "Nama siswa",
                        student_opts,
                        format_func=lambda s: f"{s['name']} ({s.get('level') or '-'})",
                    )
                else:
                    sel_new_student = None
                    st.text_input("Nama siswa", value="Belum ada data siswa", disabled=True)
            with b2:
                default_prog = str((sel_new_student or {}).get("program_name") or "")
                new_program = st.text_input("Program", value=default_prog, placeholder="contoh: Matematika SD")
            with b3:
                default_amt = int((sel_new_student or {}).get("program_price") or 250000)
                new_amount = st.number_input("Nominal (Rp)", min_value=1000, value=default_amt, step=10000)
            with b4:
                new_due = st.date_input("Jatuh tempo", value=database.get_default_due_date())
            if st.form_submit_button("Simpan Tagihan", type="primary"):
                if not sel_new_student:
                    st.warning("Data siswa belum tersedia. Tambahkan siswa terlebih dahulu di halaman Siswa dan Wali.")
                else:
                    try:
                        database.add_bill(
                            sel_new_student["name"],
                            new_program.strip(),
                            int(new_amount),
                            due_date=new_due,
                            student_id=sel_new_student["id"],
                        )
                        try:
                            database.sync_pembayaran_ke_html()
                            database.sync_tagihan_ke_html()
                        except Exception:
                            pass
                        st.toast(f"✓ Tagihan baru untuk {sel_new_student['name']} ditambahkan!", icon="🎉")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Gagal menambahkan tagihan: {e}")

    # CARD 2: TABEL DATA PEMBAYARAN
    with st.container(border=True):
        st.markdown('<div class="table-card-marker"></div>', unsafe_allow_html=True)

        th0, th1, th2, th3, th4, th5, th6, th7, th8 = st.columns([0.55, 1.7, 1.25, 1.25, 1.25, 1.25, 1.25, 1.15, 1.05])
        with th0:
            st.markdown('<div class="table-th table-header-marker">NO</div>', unsafe_allow_html=True)
        with th1:
            st.markdown('<div class="table-th">SISWA</div>', unsafe_allow_html=True)
        with th2:
            st.markdown('<div class="table-th">PERIODE</div>', unsafe_allow_html=True)
        with th3:
            st.markdown('<div class="table-th">JATUH TEMPO</div>', unsafe_allow_html=True)
        with th4:
            st.markdown('<div class="table-th">TAGIHAN</div>', unsafe_allow_html=True)
        with th5:
            st.markdown('<div class="table-th">DIBAYAR</div>', unsafe_allow_html=True)
        with th6:
            st.markdown('<div class="table-th">SISA</div>', unsafe_allow_html=True)
        with th7:
            st.markdown('<div class="table-th">STATUS</div>', unsafe_allow_html=True)
        with th8:
            st.markdown('<div class="table-th"></div>', unsafe_allow_html=True)

        if pay_load_err is not None:
            st.error(f"Gagal mengambil data pembayaran dari Neon: {pay_load_err}")
        elif not bills:
            st.markdown(
                "<p style='text-align: center; color: #64748b; padding: 28px 20px; margin: 0;'>"
                "Belum ada data tagihan pembayaran di database Neon.</p>",
                unsafe_allow_html=True,
            )
        else:
            page_bills, b_start_no, b_cur_page, b_total_pages, b_total_items = _paginate_items(bills, "pembayaran")
            for idx_no, b in enumerate(page_bills, start=b_start_no):
                r0, r1, r2, r3, r4, r5, r6, r7, r8 = st.columns([0.55, 1.7, 1.25, 1.25, 1.25, 1.25, 1.25, 1.15, 1.05])
                with r0:
                    st.markdown(f'<div class="table-text-cell" style="color:#64748b; font-weight:600;">{idx_no}</div>', unsafe_allow_html=True)
                with r1:
                    st.markdown(f'<div class="program-name-cell">{html.escape(b["student_name"])}</div>', unsafe_allow_html=True)
                with r2:
                    st.markdown(f'<div class="table-text-cell">{html.escape(b.get("period") or "Oktober 2026")}</div>', unsafe_allow_html=True)
                with r3:
                    st.markdown(f'<div class="table-text-cell">{html.escape(b["due_date_str"])}</div>', unsafe_allow_html=True)
                with r4:
                    st.markdown(f'<div class="table-text-cell">{database.format_rupiah(b["total_amount"])}</div>', unsafe_allow_html=True)
                with r5:
                    st.markdown(f'<div class="table-text-cell">{database.format_rupiah(b["paid_amount"])}</div>', unsafe_allow_html=True)
                with r6:
                    st.markdown(f'<div class="table-text-cell">{database.format_rupiah(b["remaining_amount"])}</div>', unsafe_allow_html=True)
                with r7:
                    st.markdown(f'<span class="{html.escape(b["badge_class"])}">{html.escape(b["status"])}</span>', unsafe_allow_html=True)
                with r8:
                    btn_lbl = "Reset" if b["paid_amount"] > 0 else "Hapus"
                    if st.button(btn_lbl, key=f"btn_del_pay_{b['bill_id']}", type="secondary"):
                        try:
                            database.delete_bill_payment(b["bill_id"])
                            try:
                                database.sync_pembayaran_ke_html()
                                database.sync_tagihan_ke_html()
                            except Exception:
                                pass
                            st.toast(f"✓ Data pembayaran {b['student_name']} diperbarui!", icon="🗑️")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Gagal memproses: {e}")

    if pay_load_err is None and bills:
        _render_pagination_controls("pembayaran", b_cur_page, b_total_pages, b_total_items, b_start_no, len(page_bills))


# =============================================================================
# 3G. KONTEN UTAMA: HALAMAN SISWA DAN WALI (PERSIS PUBLIC/SISWA.HTML + CRUD NEON)
# =============================================================================
elif menu == "Siswa dan Wali":
    students = []
    program_opts = []
    student_load_error = None
    try:
        students = database.get_students()
        program_opts = database.get_programs()
    except Exception as e:
        student_load_error = e

    total_siswa = len(students)

    # TOP HEADER, KOTAK PENCARIAN & EXPORT EXCEL
    siswa_groups_export = []
    try:
        siswa_groups_export = database.get_study_groups()
    except Exception:
        siswa_groups_export = []

    head_col1, head_col2, head_col3 = st.columns([2.7, 1.3, 1.1])
    with head_col1:
        st.markdown(f"""
            <div class="top-header" style="margin-bottom: 0;">
                <div>
                    <h1 class="page-title">Data Siswa dan Orang Tua/Wali</h1>
                    <p class="page-subtitle">{total_siswa} siswa terdaftar</p>
                </div>
            </div>
        """, unsafe_allow_html=True)
    with head_col2:
        st.markdown('<div style="height: 12px;"></div>', unsafe_allow_html=True)
        search_query = st.text_input(
            "Cari siswa",
            placeholder="Cari nama siswa, program, atau wali...",
            label_visibility="collapsed",
            key="search_siswa_input"
        )
    with head_col3:
        st.markdown('<div style="height: 12px;"></div>', unsafe_allow_html=True)
        st.download_button(
            "📥 Export Excel",
            data=report_utils.export_students_excel(students, study_groups=siswa_groups_export),
            file_name=f"Laporan_Siswa_Optimatika_{datetime.now(timezone(timedelta(hours=7))).strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            key="dl_siswa_xlsx",
        )

    # CARD 1: FORM TAMBAH / FORM EDIT SISWA
    editing_id = st.session_state.get("editing_student_id")
    editing_student = next((s for s in students if s["id"] == editing_id), None) if editing_id else None

    if editing_student:
        # MODE EDIT DATA SISWA
        with st.form("form_edit_student"):
            st.markdown(
                f'<div class="card-heading">Edit data siswa: <span style="color: var(--primary-blue);">{html.escape(str(editing_student["name"]))}</span></div>',
                unsafe_allow_html=True
            )
            col1, col2, col3 = st.columns(3)
            with col1:
                edit_nama = st.text_input("Nama siswa", value=str(editing_student.get("name") or ""))
            with col2:
                cur_lvl = str(editing_student.get("level") or "SD").upper()
                lvl_idx = ["SD", "SMP"].index(cur_lvl) if cur_lvl in ["SD", "SMP"] else 0
                edit_jenjang = st.selectbox("Jenjang", ["SD", "SMP"], index=lvl_idx)
            with col3:
                if program_opts:
                    prog_ids = [p["id"] for p in program_opts]
                    cur_prog_id = editing_student.get("program_id")
                    p_idx = prog_ids.index(cur_prog_id) if cur_prog_id in prog_ids else 0
                    edit_program = st.selectbox(
                        "Daftarkan ke program",
                        program_opts,
                        index=p_idx,
                        format_func=lambda p: f"{p['name']} ({p['level']})",
                    )
                else:
                    edit_program = None
                    st.text_input("Daftarkan ke program", value="Belum ada program", disabled=True)

            col4, col5, col6 = st.columns(3)
            with col4:
                edit_wali = st.text_input("Nama orang tua/wali", value=str(editing_student.get("guardian_name") or ""))
            with col5:
                edit_telp = st.text_input("No. telepon wali", value=str(editing_student.get("phone") or ""))
            with col6:
                cur_reg_dt = database._parse_date_only(editing_student.get("registration_date")) or datetime.now(timezone(timedelta(hours=7))).date()
                edit_reg_date = st.date_input("Tanggal daftar", value=cur_reg_dt)

            btn_col1, btn_col2, _ = st.columns([2, 1.5, 4.5])
            with btn_col1:
                btn_simpan_edit = st.form_submit_button("Simpan Perubahan", type="primary", use_container_width=True)
            with btn_col2:
                btn_batal_edit = st.form_submit_button("Batal", use_container_width=True)

            if btn_simpan_edit:
                if not edit_nama.strip() or not edit_wali.strip() or not edit_telp.strip():
                    st.warning("Nama siswa, jenjang, wali, dan no. telepon wajib diisi.")
                elif not edit_program:
                    st.warning("Program belajar wajib dipilih.")
                else:
                    try:
                        database.update_student(
                            editing_student["id"],
                            name=edit_nama.strip(),
                            level=edit_jenjang,
                            guardian_name=edit_wali.strip(),
                            phone=edit_telp.strip(),
                            program_id=edit_program["id"],
                            registration_date=edit_reg_date,
                        )
                        try:
                            database.sync_siswa_ke_html()
                        except Exception:
                            pass
                        st.session_state["editing_student_id"] = None
                        st.toast(f"✓ Data siswa '{edit_nama.strip()}' berhasil diperbarui di Neon!", icon="🎉")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Gagal memperbarui data siswa: {e}")

            if btn_batal_edit:
                st.session_state["editing_student_id"] = None
                st.rerun()
    else:
        # MODE TAMBAH SISWA BARU
        with st.form("form_add_student", clear_on_submit=True):
            st.markdown('<div class="card-heading">Tambah siswa baru (Daftarkan ke Program)</div>', unsafe_allow_html=True)
            col1, col2, col3 = st.columns(3)
            with col1:
                nama_siswa_baru = st.text_input("Nama siswa", placeholder="contoh: Alya Putri")
            with col2:
                jenjang_siswa_baru = st.selectbox("Jenjang", ["SD", "SMP"])
            with col3:
                if program_opts:
                    program_siswa_baru = st.selectbox(
                        "Daftarkan ke program",
                        program_opts,
                        format_func=lambda p: f"{p['name']} ({p['level']})",
                    )
                else:
                    program_siswa_baru = None
                    st.text_input("Daftarkan ke program", value="Belum ada program", disabled=True)

            col4, col5, col6 = st.columns(3)
            with col4:
                wali_siswa_baru = st.text_input("Nama orang tua/wali", placeholder="contoh: Ibu Ratna")
            with col5:
                telp_siswa_baru = st.text_input("No. telepon wali", placeholder="08...")
            with col6:
                reg_date_baru = st.date_input("Tanggal daftar", value=datetime.now(timezone(timedelta(hours=7))).date())

            btn_col, _, _ = st.columns(3)
            with btn_col:
                btn_simpan_siswa = st.form_submit_button("Simpan", type="primary", use_container_width=True)

            if btn_simpan_siswa:
                if not nama_siswa_baru.strip() or not wali_siswa_baru.strip() or not telp_siswa_baru.strip():
                    st.warning("Nama siswa, jenjang, nama orang tua/wali, dan no. telepon wajib diisi.")
                elif not program_siswa_baru:
                    st.warning("Pilih program belajar terlebih dahulu (atau tambahkan program di menu Program).")
                else:
                    try:
                        database.add_student(
                            nama_siswa_baru.strip(),
                            level=jenjang_siswa_baru,
                            guardian_name=wali_siswa_baru.strip(),
                            phone=telp_siswa_baru.strip(),
                            program_id=program_siswa_baru["id"],
                            registration_date=reg_date_baru,
                        )
                        try:
                            database.sync_siswa_ke_html()
                        except Exception:
                            pass
                        st.toast(
                            f"✓ Siswa '{nama_siswa_baru.strip()}' didaftarkan ke program {program_siswa_baru['name']}!",
                            icon="🎉",
                        )
                        st.rerun()
                    except Exception as e:
                        st.error(f"Gagal menambahkan siswa: {e}")

    # FILTER PENCARIAN
    display_students = list(students)
    if search_query and search_query.strip():
        q = search_query.strip().lower()
        display_students = [
            s for s in students
            if q in str(s.get("name", "")).lower()
            or q in str(s.get("guardian_name", "")).lower()
            or q in str(s.get("phone", "")).lower()
            or q in str(s.get("nis", "")).lower()
            or q in str(s.get("level", "")).lower()
            or q in str(s.get("program_name", "")).lower()
        ]

    # TOOLBAR SORTIR DATA SISWA
    SORT_SISWA_OPTIONS = [
        "Default (Urutan ID)",
        "Jenjang (SD → SMP)",
        "Jenjang (SMP → SD)",
        "Nama Siswa (A → Z)",
    ]
    if "sort_siswa_select" not in st.session_state:
        st.session_state["sort_siswa_select"] = SORT_SISWA_OPTIONS[0]

    def _toggle_sort_jenjang():
        if st.session_state.get("sort_siswa_select") == "Jenjang (SD → SMP)":
            st.session_state["sort_siswa_select"] = "Jenjang (SMP → SD)"
        else:
            st.session_state["sort_siswa_select"] = "Jenjang (SD → SMP)"

    sort_col1, sort_col2, sort_col3 = st.columns([2.2, 1.4, 4.4])
    with sort_col1:
        sel_sort_siswa = st.selectbox(
            "Urutkan data",
            SORT_SISWA_OPTIONS,
            key="sort_siswa_select",
            label_visibility="collapsed",
        )
    with sort_col2:
        st.button(
            "⇅ Sortir Jenjang",
            key="btn_toggle_sort_jenjang",
            on_click=_toggle_sort_jenjang,
            use_container_width=True,
        )
    with sort_col3:
        st.markdown(
            f"<div style='padding-top: 10px; font-size: 12.5px; color: #64748b;'>"
            f"Menampilkan <strong>{len(display_students)}</strong> siswa · Urutan: <strong>{html.escape(sel_sort_siswa)}</strong></div>",
            unsafe_allow_html=True,
        )

    def _jenjang_rank(stu_row, reverse=False):
        lvl = str(stu_row.get("level") or "").strip().upper()
        if "SD" in lvl:
            r = 0
        elif "SMP" in lvl:
            r = 1
        else:
            r = 2
        return (-r if (reverse and r < 2) else r, str(stu_row.get("name") or "").strip().lower())

    if sel_sort_siswa == "Jenjang (SD → SMP)":
        display_students = sorted(display_students, key=lambda x: _jenjang_rank(x, reverse=False))
    elif sel_sort_siswa == "Jenjang (SMP → SD)":
        display_students = sorted(display_students, key=lambda x: _jenjang_rank(x, reverse=True))
    elif sel_sort_siswa == "Nama Siswa (A → Z)":
        display_students = sorted(display_students, key=lambda x: str(x.get("name") or "").strip().lower())

    # CARD 2: TABEL DATA SISWA
    with st.container(border=True):
        st.markdown('<div class="table-card-marker"></div>', unsafe_allow_html=True)

        # Header Tabel
        th0, th1, th2, th3, th4, th5, th6 = st.columns([0.55, 2.45, 1.05, 2.2, 2.1, 1.7, 1.65])
        with th0:
            st.markdown('<div class="table-th table-header-marker">NO</div>', unsafe_allow_html=True)
        with th1:
            st.markdown('<div class="table-th">SISWA</div>', unsafe_allow_html=True)
        with th2:
            st.markdown('<div class="table-th">JENJANG</div>', unsafe_allow_html=True)
        with th3:
            st.markdown('<div class="table-th">PROGRAM</div>', unsafe_allow_html=True)
        with th4:
            st.markdown('<div class="table-th">ORANG TUA/WALI</div>', unsafe_allow_html=True)
        with th5:
            st.markdown('<div class="table-th">TELEPON</div>', unsafe_allow_html=True)
        with th6:
            st.markdown('<div class="table-th table-th-center" style="text-align: center; width: 100%; display: block;">AKSI</div>', unsafe_allow_html=True)

        if student_load_error is not None:
            st.error(f"Gagal mengambil data siswa dari database Neon: {student_load_error}")
        elif not display_students:
            msg = "Tidak ada siswa yang cocok dengan pencarian." if search_query else "Belum ada data siswa di database Neon."
            st.markdown(
                f"<p style='text-align: center; color: #64748b; padding: 28px 20px; margin: 0;'>{msg}</p>",
                unsafe_allow_html=True,
            )
        else:
            page_students, st_start_no, st_cur_page, st_total_pages, st_total_items = _paginate_items(
                display_students, "siswa_wali", filter_sig=f"{search_query}|{sel_sort_siswa}"
            )
            for idx_no, s in enumerate(page_students, start=st_start_no):
                r0, r1, r2, r3, r4, r5, r6 = st.columns([0.55, 2.45, 1.05, 2.2, 2.1, 1.7, 1.65])
                with r0:
                    st.markdown(f'<div class="table-text-cell" style="color:#64748b; font-weight:600;">{idx_no}</div>', unsafe_allow_html=True)
                with r1:
                    safe_name = html.escape(str(s["name"]))
                    safe_nis = html.escape(str(s.get("nis") or ""))
                    reg_str = str(s.get("registration_date") or "")
                    nis_html = f' <span style="font-size: 11px; color: #94a3b8; font-weight: normal;">({safe_nis})</span>' if safe_nis else ""
                    reg_html = f'<div style="font-size: 11px; color: #64748b; font-weight: 400;">Daftar: {html.escape(reg_str)}</div>' if reg_str else ""
                    st.markdown(f'<div class="program-name-cell">{safe_name}{nis_html}{reg_html}</div>', unsafe_allow_html=True)
                with r2:
                    lvl = str(s.get("level") or "SD").upper()
                    badge_class = "badge-level"
                    if lvl == "SMP":
                        badge_class += " badge-smp"
                    st.markdown(f'<span class="{badge_class}">{html.escape(lvl)}</span>', unsafe_allow_html=True)
                with r3:
                    prog_nm = s.get("program_name")
                    if prog_nm:
                        st.markdown(f'<span class="badge-level">{html.escape(str(prog_nm))}</span>', unsafe_allow_html=True)
                    else:
                        st.markdown('<span class="badge-status badge-status-belum">Belum terdaftar</span>', unsafe_allow_html=True)
                with r4:
                    st.markdown(
                        f'<div class="table-text-cell">{html.escape(str(s.get("guardian_name") or "-"))}</div>',
                        unsafe_allow_html=True,
                    )
                with r5:
                    st.markdown(
                        f'<div class="table-text-cell">{html.escape(str(s.get("phone") or "-"))}</div>',
                        unsafe_allow_html=True,
                    )
                with r6:
                    btn_c1, btn_c2 = st.columns(2)
                    with btn_c1:
                        if st.button("Edit", key=f"btn_edit_student_{s['id']}"):
                            st.session_state["editing_student_id"] = s["id"]
                            st.rerun()
                    with btn_c2:
                        if st.button("Hapus", key=f"btn_del_student_{s['id']}", type="secondary"):
                            try:
                                database.delete_student(s["id"])
                                try:
                                    database.sync_siswa_ke_html()
                                except Exception:
                                    pass
                                if st.session_state.get("editing_student_id") == s["id"]:
                                    st.session_state["editing_student_id"] = None
                                st.toast(f"✓ Siswa '{s['name']}' berhasil dihapus dari Neon!", icon="🗑️")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Gagal menghapus siswa: {e}")

    if student_load_error is None and display_students:
        _render_pagination_controls("siswa_wali", st_cur_page, st_total_pages, st_total_items, st_start_no, len(page_students))


# =============================================================================
# 3H. KONTEN UTAMA: HALAMAN KELOMPOK BELAJAR & KONSULTASI JADWAL PENGGANTI (INHAL)
# =============================================================================
elif menu == "Kelompok Belajar":
    if "inhal_search_result" not in st.session_state:
        st.session_state["inhal_search_result"] = None
    if "inhal_records" not in st.session_state:
        st.session_state["inhal_records"] = []

    # Ambil data dinamis dari database Neon PostgreSQL
    db_students, db_progs, db_tutors, db_rooms, db_groups, all_schedules, inhal_schedules_db = [], [], [], [], [], [], []
    kelompok_load_err = None
    try:
        db_students = database.get_students()
        db_progs = database.get_programs()
        db_tutors = database.get_tutors()
        db_rooms = database.get_rooms()
        db_groups = database.get_study_groups()
        all_schedules = database.get_all_schedules()
        inhal_schedules_db = database.get_inhal_schedules()
    except Exception as e:
        kelompok_load_err = e

    # TOP HEADER
    st.markdown("""
        <div class="top-header">
            <div>
                <h1 class="page-title">Kelompok Belajar & Konsultasi Jadwal Pengganti</h1>
                <p class="page-subtitle">Kelola kelompok belajar dari database Neon beserta kuota ruangan dan pencocokan jadwal siswa pengganti (inhal).</p>
            </div>
        </div>
    """, unsafe_allow_html=True)

    if kelompok_load_err is not None:
        st.error(f"Gagal memuat data kelompok belajar dari Neon PostgreSQL: {kelompok_load_err}")

    student_group_map = {}
    for grp in db_groups:
        for mem in (grp.get("members") or []):
            student_group_map[mem["student_id"]] = grp["name"]

    # CARD 1: FORM KONSULTASI SISWA & PENCOCOKAN JADWAL PENGGANTI (ANTI-BENTROK)
    with st.container(border=True):
        st.markdown('<div class="card-box-marker"></div>', unsafe_allow_html=True)
        st.markdown("""
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                <div style="font-size: 16px; font-weight: 700; color: #1e50bb;">
                    🔍 Konsultasi Jadwal & Ruang Pengganti (Siswa Inhal)
                </div>
                <span style="background-color: #eff6ff; color: #1d4ed8; font-weight: 600; border: 1px solid #bfdbfe; padding: 4px 12px; border-radius: 20px; font-size: 12px;">
                    🛡️ Sistem Anti-Bentrok & Cek Ruang
                </span>
            </div>
            <p style="font-size: 13.5px; color: #64748b; margin-bottom: 18px;">
                <strong>Studi Kasus:</strong> Siswa berhalangan hadir di hari asalnya. Admin mencocokkan kelompok program yang sama serta ketersediaan ruang &amp; kuota di hari pengganti tanpa bentrok jadwal.
            </p>
        """, unsafe_allow_html=True)

        with st.form("form_konsultasi_inhal"):
            c1, c2, c3, c4 = st.columns([3, 3, 2, 2])
            with c1:
                if db_students:
                    sel_siswa_obj = st.selectbox(
                        "Nama siswa",
                        db_students,
                        format_func=lambda s: f"{s['name']} ({s.get('level') or '-'})",
                    )
                else:
                    sel_siswa_obj = None
                    st.text_input("Nama siswa", value="Belum ada data siswa", disabled=True)
            with c2:
                if db_progs:
                    sel_prog_inhal = st.selectbox(
                        "Materi yang terlewat",
                        db_progs,
                        format_func=lambda p: f"{p['name']} ({p.get('level') or '-'})",
                    )
                else:
                    sel_prog_inhal = None
                    st.text_input("Materi yang terlewat", value="Belum ada data program", disabled=True)
            with c3:
                sel_hari_asal = st.selectbox("Hari absen", ["Senin (Sakit)", "Selasa", "Rabu", "Kamis", "Jumat"], index=0)
            with c4:
                sel_hari_tujuan = st.selectbox("Cari jadwal di hari", ["Selasa", "Rabu", "Kamis", "Jumat", "Senin"], index=0)

            btn_cek_ruang = st.form_submit_button("Cocokkan Ruang & Cek Bentrok", type="primary", use_container_width=True)

            if btn_cek_ruang:
                if not sel_siswa_obj or not sel_prog_inhal:
                    st.warning("Pastikan data siswa dan program sudah tersedia di database Neon.")
                else:
                    st.session_state["inhal_search_result"] = {
                        "student_id": sel_siswa_obj["id"],
                        "siswa": sel_siswa_obj["name"],
                        "program_id": sel_prog_inhal["id"],
                        "program": sel_prog_inhal["name"],
                        "hari_asal": sel_hari_asal.split()[0],
                        "hari_tujuan": sel_hari_tujuan.split()[0],
                    }

        # TAMPILKAN HASIL PENCOCOKAN DINAMIS DARI NEON
        inhal_search = st.session_state.get("inhal_search_result")
        if inhal_search:
            st.markdown(f"""
                <div style="margin-top: 18px; padding-top: 14px; border-top: 1.5px solid #edf2f7;">
                    <div style="font-size: 14.5px; font-weight: 700; color: #1e293b; margin-bottom: 12px;">
                        🎯 Hasil Pengecekan Kelompok &amp; Ruang di Hari <span style="color: #1e50bb;">{html.escape(inhal_search['hari_tujuan'])}</span> untuk Siswa <strong>{html.escape(inhal_search['siswa'])}</strong>:
                    </div>
                </div>
            """, unsafe_allow_html=True)

            matching_groups = [
                g for g in db_groups
                if g.get("program_id") == inhal_search["program_id"]
                or database.tutor_matches_program(g.get("program_name"), inhal_search["program"])
            ]

            if not matching_groups:
                st.info(
                    f"Belum ada kelompok belajar untuk program **{inhal_search['program']}**. "
                    "Gunakan form **Buat Jadwal Pengganti Baru Khusus** di bawah atau buat kelompok baru."
                )
            else:
                inhal_cnt_map = database.get_group_inhal_counts(replacement_day=inhal_search["hari_tujuan"])
                for g in matching_groups:
                    cap = int(g.get("capacity") or 5)
                    mems = g.get("members") or []
                    active_inhal_cnt = sum(inhal_cnt_map.get(rid, 0) for rid in (g.get("row_ids") or [g["id"]]))
                    sisa_kursi = cap - len(mems) - active_inhal_cnt
                    day_scheds = [
                        s for s in (g.get("schedules") or [])
                        if s["day"].strip().lower() == inhal_search["hari_tujuan"].strip().lower()
                    ]
                    first_sched = day_scheds[0] if day_scheds else ((g.get("schedules") or [None])[0])
                    jam_mulai_def = first_sched["start_time"] if first_sched else "15:00"
                    jam_selesai_def = first_sched["end_time"] if first_sched else "16:30"
                    jam_display = (
                        ", ".join(f"{s['start_time']}–{s['end_time']}" for s in day_scheds)
                        if day_scheds else g.get("schedule_summary") or "Belum dijadwalkan"
                    )
                    already_in = any(m["student_id"] == inhal_search["student_id"] for m in mems)
                    enrolled_elsewhere = student_group_map.get(inhal_search["student_id"])
                    reg_badge = (
                        f'<span style="background-color: #fef3c7; color: #92400e; font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 9999px;">Kelompok Reguler: {html.escape(enrolled_elsewhere)}</span>'
                        if enrolled_elsewhere and enrolled_elsewhere != g["name"]
                        else ""
                    )

                    with st.container(border=True):
                        col_info, col_act = st.columns([4, 1.8])
                        with col_info:
                            if already_in:
                                st.markdown(f"""
                                    <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px; flex-wrap: wrap;">
                                        <strong style="font-size: 15px; color: #1e293b;">{html.escape(g['name'])}</strong>
                                        <span style="background-color: #e0f2fe; color: #0369a1; font-size: 11.5px; font-weight: 700; padding: 2px 9px; border-radius: 9999px;">
                                            Kelompok Asal Siswa ({len(mems)}/{cap})
                                        </span>
                                    </div>
                                    <div style="font-size: 13.5px; color: #64748b;">
                                        Siswa merupakan anggota reguler di kelompok ini. Pilih kelompok lain di hari {html.escape(inhal_search['hari_tujuan'])} atau buat jadwal pengganti baru di bawah.
                                    </div>
                                """, unsafe_allow_html=True)
                            elif sisa_kursi > 0:
                                st.markdown(f"""
                                    <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px; flex-wrap: wrap;">
                                        <strong style="font-size: 15px; color: #1e293b;">{html.escape(g['name'])} ({html.escape(inhal_search['hari_tujuan'])})</strong>
                                        <span style="background-color: #dcfce7; color: #15803d; font-size: 11.5px; font-weight: 700; padding: 2px 9px; border-radius: 9999px;">
                                            ✓ Tersedia · {len(mems) + active_inhal_cnt}/{cap} terisi
                                        </span>
                                        {reg_badge}
                                    </div>
                                    <div style="font-size: 13.5px; color: #64748b; margin-bottom: 4px;">
                                        📍 <strong>{html.escape(g['room_name'])}</strong> · ⏰ <strong>{html.escape(jam_display)}</strong> · 👨‍🏫 Tutor: <strong>{html.escape(g['tutor_name'])}</strong>
                                    </div>
                                    <div style="font-size: 13px; color: #15803d;">
                                        Sisa kuota: <strong>{sisa_kursi} kursi</strong> (muat untuk siswa inhal, tanpa mengganggu kelompok reguler).
                                    </div>
                                """, unsafe_allow_html=True)
                            else:
                                st.markdown(f"""
                                    <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px; flex-wrap: wrap;">
                                        <strong style="font-size: 15px; color: #1e293b;">{html.escape(g['name'])}</strong>
                                        <span style="background-color: #fee2e2; color: #dc2626; font-size: 11.5px; font-weight: 700; padding: 2px 9px; border-radius: 9999px;">
                                            ⚠️ Kuota Penuh ({len(mems) + active_inhal_cnt}/{cap})
                                        </span>
                                    </div>
                                    <div style="font-size: 13.5px; color: #dc2626;">
                                        Kelompok ini sudah mencapai kapasitas ruang ({cap}/{cap} siswa). Gunakan form <strong>Buat Jadwal Pengganti Baru Khusus</strong> di bawah.
                                    </div>
                                """, unsafe_allow_html=True)

                        with col_act:
                            if sisa_kursi > 0 and not already_in:
                                if st.button("Daftarkan Inhal", key=f"btn_daftar_inhal_{g['id']}", type="primary", use_container_width=True):
                                    try:
                                        database.add_inhal_schedule(
                                            student_id=inhal_search["student_id"],
                                            program_id=inhal_search["program_id"],
                                            absent_day=inhal_search["hari_asal"],
                                            replacement_day=inhal_search["hari_tujuan"],
                                            start_time=jam_mulai_def,
                                            end_time=jam_selesai_def,
                                            room_id=g.get("room_id"),
                                            tutor_id=g.get("tutor_id"),
                                            target_group_id=g["id"],
                                            reason="Berhalangan",
                                            mode="Gabung Kelompok",
                                        )
                                        st.toast(f"✓ Siswa '{inhal_search['siswa']}' dijadwalkan inhal ke {g['name']}!", icon="🎉")
                                        st.rerun()
                                    except ValueError as ve:
                                        st.warning(f"⚠️ {ve}")
                                    except Exception as e:
                                        st.error(f"Gagal mendaftarkan siswa inhal: {e}")

            # Opsi langsung buat jadwal baru khusus jika tidak gabung kelompok
            with st.expander("➕ Atau Buat Jadwal Pengganti Baru Khusus (Ruang & Jam Tersendiri)"):
                kb_c1, kb_c2, kb_c3, kb_c4 = st.columns([2, 2, 1.5, 1.5])
                with kb_c1:
                    kb_room = st.selectbox(
                        "Ruang belajar",
                        db_rooms,
                        key="kb_custom_inhal_room",
                        format_func=lambda r: f"{r['name']} (kap. {r['capacity']})",
                    ) if db_rooms else None
                with kb_c2:
                    kb_matched_tutors = [
                        t for t in db_tutors
                        if database.tutor_matches_program(t.get("specialty"), inhal_search["program"])
                    ]
                    kb_tutor = st.selectbox(
                        "Tutor pengajar",
                        kb_matched_tutors,
                        key="kb_custom_inhal_tutor",
                        format_func=lambda t: t["name"],
                    ) if kb_matched_tutors else None
                with kb_c3:
                    kb_start = _time_selectbox("Jam mulai", default_val="14:30", key="kb_custom_inhal_start")
                with kb_c4:
                    kb_end = _time_selectbox("Jam selesai", default_val="16:00", key="kb_custom_inhal_end")
                kb_d1, kb_d2 = st.columns([2, 4])
                kb_today_d = datetime.now(timezone(timedelta(hours=7))).date()
                kb_suggested_d = database.next_weekday_date(kb_today_d, target_day_name=inhal_search["hari_tujuan"], min_offset_days=0)
                if st.session_state.get("_last_kb_hari_tujuan") != inhal_search["hari_tujuan"]:
                    st.session_state["kb_custom_inhal_date"] = kb_suggested_d
                    st.session_state["_last_kb_hari_tujuan"] = inhal_search["hari_tujuan"]
                with kb_d1:
                    kb_repl_date = st.date_input(
                        f"Tanggal pengganti ({inhal_search['hari_tujuan']})",
                        value=kb_suggested_d,
                        key="kb_custom_inhal_date",
                    )
                with kb_d2:
                    kb_notes = st.text_input("Keterangan / materi", placeholder="contoh: Pengganti pertemuan sakit", key="kb_custom_inhal_notes")
                kb_actual_day = database.get_indonesian_day_name(kb_repl_date)
                if kb_actual_day != inhal_search["hari_tujuan"]:
                    st.warning(
                        f"⚠️ Tanggal **{kb_repl_date.strftime('%d/%m/%Y')}** adalah hari **{kb_actual_day}**, "
                        f"sedangkan hari tujuan yang dipilih adalah **{inhal_search['hari_tujuan']}**."
                    )
                if st.button("Simpan Jadwal Pengganti Baru", key="btn_kb_save_custom_inhal", type="primary"):
                    if not kb_room or not kb_tutor:
                        st.warning("Pastikan Ruang dan Tutor yang sesuai program tersedia.")
                    else:
                        try:
                            database.add_inhal_schedule(
                                student_id=inhal_search["student_id"],
                                program_id=inhal_search["program_id"],
                                absent_day=inhal_search["hari_asal"],
                                replacement_day=inhal_search["hari_tujuan"],
                                start_time=kb_start,
                                end_time=kb_end,
                                room_id=kb_room["id"],
                                tutor_id=kb_tutor["id"],
                                replacement_date=kb_repl_date,
                                reason="Berhalangan",
                                mode="Jadwal Baru",
                                notes=kb_notes,
                            )
                            st.toast(f"✓ Jadwal pengganti baru untuk '{inhal_search['siswa']}' disimpan ke Neon!", icon="🎉")
                            st.rerun()
                        except ValueError as ve:
                            st.warning(f"⚠️ {ve}")
                        except Exception as e:
                            st.error(f"Gagal membuat jadwal pengganti: {e}")

            # Tampilkan ringkasan jadwal terisi di hari tujuan (cek bentrok riil dari schedules)
            busy_on_day = [
                s for s in all_schedules
                if str(s.get("day") or "").strip().lower() == inhal_search["hari_tujuan"].strip().lower()
            ]
            if busy_on_day:
                busy_desc = " · ".join(
                    f"{s.get('room_name')} ({s.get('start_time')}–{s.get('end_time')}: {s.get('program_name')})"
                    for s in busy_on_day
                )
                st.caption(f"Jadwal aktif di hari {inhal_search['hari_tujuan']}: {busy_desc}")

    # CARD 2A: FORM BUAT KELOMPOK BELAJAR BARU (DINAMIS KE TABEL study_groups)
    with st.container(border=True):
        st.markdown('<div class="form-card-marker"></div>', unsafe_allow_html=True)
        st.markdown('<div class="card-heading">+ Buat Kelompok Belajar Baru</div>', unsafe_allow_html=True)
        g1, g2, g3, g4, g5 = st.columns([2.6, 2.6, 2.4, 2.0, 1.8])
        with g1:
            new_group_name = st.text_input("Nama kelompok", placeholder="contoh: FONKA · Kelompok 1", key="new_grp_name")
        with g2:
            if db_progs:
                new_group_prog = st.selectbox(
                    "Program",
                    db_progs,
                    key="new_grp_prog",
                    format_func=lambda p: f"{p['name']} ({p['level']})",
                )
            else:
                new_group_prog = None
                st.text_input("Program", value="Belum ada program", disabled=True, key="new_grp_no_prog")
        with g3:
            matched_grp_tutors = (
                [t for t in db_tutors if database.tutor_matches_program(t.get("specialty"), new_group_prog["name"])]
                if new_group_prog else db_tutors
            )
            if matched_grp_tutors:
                new_group_tutor = st.selectbox(
                    "Tutor",
                    matched_grp_tutors,
                    key="new_grp_tutor",
                    format_func=lambda t: t["name"],
                )
            else:
                new_group_tutor = None
                prog_lbl = new_group_prog["name"] if new_group_prog else "program ini"
                st.text_input("Tutor", value=f"Belum ada tutor {prog_lbl}", disabled=True, key="new_grp_no_tutor")
        with g4:
            if db_rooms:
                new_group_room = st.selectbox(
                    "Ruang belajar",
                    db_rooms,
                    key="new_grp_room",
                    format_func=lambda r: f"{r['name']} (kap. {r['capacity']})",
                )
            else:
                new_group_room = None
                st.text_input("Ruang belajar", value="Belum ada ruang", disabled=True, key="new_grp_no_room")
        with g5:
            st.markdown('<div style="height: 28px;"></div>', unsafe_allow_html=True)
            btn_buat_kelompok = st.button("Tambah Kelompok", key="btn_add_study_group", type="primary", use_container_width=True)

        if btn_buat_kelompok:
            if not new_group_name.strip():
                st.warning("Nama kelompok wajib diisi.")
            elif not new_group_prog or not new_group_tutor or not new_group_room:
                st.warning("Pastikan Program, Tutor yang sesuai bidangnya, dan Ruang belajar tersedia.")
            else:
                try:
                    database.add_study_group(
                        new_group_name.strip(),
                        new_group_prog["id"],
                        new_group_tutor["id"],
                        new_group_room["id"],
                    )
                    st.toast(f"✓ Kelompok '{new_group_name.strip()}' berhasil disimpan ke Neon!", icon="🎉")
                    st.rerun()
                except ValueError as ve:
                    st.warning(f"⚠️ {ve}")
                except Exception as e:
                    st.error(f"Gagal menambahkan kelompok: {e}")

    # CARD 2B: FORM TAMBAH SISWA REGULER KE KELOMPOK (DINAMIS DARI NEON)
    with st.form("form_add_reguler_member", clear_on_submit=True):
        st.markdown('<div class="card-heading">Tambah siswa ke kelompok reguler</div>', unsafe_allow_html=True)
        col_grp, col_std, col_btn = st.columns([5, 5, 2])
        with col_grp:
            if db_groups:
                sel_target_grp = st.selectbox(
                    "Pilih kelompok",
                    db_groups,
                    format_func=lambda g: f"{g['name']} ({g['tutor_name']}) · {len(g['members'])}/{g['capacity']}",
                )
            else:
                sel_target_grp = None
                st.text_input("Pilih kelompok", value="Belum ada kelompok belajar", disabled=True)
        with col_std:
            if db_students:
                sel_reg_siswa = st.selectbox(
                    "Pilih siswa",
                    db_students,
                    key="sel_reg_siswa",
                    format_func=lambda s: (
                        f"{s['name']} ({s.get('level') or '-'}) · [Sudah di {student_group_map[s['id']]}]"
                        if s["id"] in student_group_map
                        else f"{s['name']} ({s.get('level') or '-'})"
                    ),
                )
            else:
                sel_reg_siswa = None
                st.text_input("Pilih siswa", value="Belum ada data siswa", disabled=True)
        with col_btn:
            btn_tambah_reg = st.form_submit_button("Tambahkan", type="primary", use_container_width=True)

        if btn_tambah_reg:
            if not sel_target_grp or not sel_reg_siswa:
                st.warning("Pastikan kelompok dan siswa sudah tersedia.")
            elif sel_reg_siswa["id"] in student_group_map:
                existing_grp = student_group_map[sel_reg_siswa["id"]]
                st.error(
                    f"❌ Siswa '{sel_reg_siswa['name']}' sudah terdaftar di kelompok '{existing_grp}'! "
                    "Tidak dapat didaftarkan ke kelompok lain sebelum dikeluarkan dari kelompok sebelumnya."
                )
            else:
                try:
                    database.add_study_group_member(sel_target_grp["id"], sel_reg_siswa["id"], is_inhal=False)
                    st.toast(f"✓ Siswa '{sel_reg_siswa['name']}' berhasil ditambahkan ke {sel_target_grp['name']}!", icon="🎉")
                    st.rerun()
                except ValueError as ve:
                    st.error(f"❌ {ve}")
                except Exception as e:
                    st.error(f"Gagal menambahkan anggota: {e}")

    # CARD 3: GRID KARTU KELOMPOK BELAJAR DINAMIS (SESUAI KAPASITAS RUANG)
    if not db_groups:
        with st.container(border=True):
            st.markdown(
                "<p style='text-align: center; color: #64748b; padding: 24px 20px; margin: 0;'>"
                "Belum ada kelompok belajar di tabel study_groups. Buat kelompok baru di atas atau melalui halaman Jadwal.</p>",
                unsafe_allow_html=True,
            )
    else:
        for row_start in range(0, len(db_groups), 3):
            row_groups = db_groups[row_start:row_start + 3]
            cols = st.columns(3)
            for idx_col, g in enumerate(row_groups):
                with cols[idx_col]:
                    with st.container(border=True):
                        mems = g.get("members") or []
                        count = len(mems)
                        cap = int(g.get("capacity") or 5)
                        badge_style = "background-color: #fee2e2; color: #dc2626;" if count >= cap else "background-color: #e0f2fe; color: #0284c7;"
                        badge_text = f"{count}/{cap} (Penuh)" if count >= cap else f"{count}/{cap}"

                        st.markdown(f"""
                            <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 12px;">
                                <div>
                                    <div style="font-weight: 700; font-size: 15.5px; color: #1e293b;">{html.escape(g['name'])}</div>
                                    <div style="font-size: 12.5px; color: #64748b; margin-top: 2px;">
                                        📘 {html.escape(g['program_name'])}<br>
                                        👨‍🏫 {html.escape(g['tutor_name'])}<br>
                                        📍 {html.escape(g['room_name'])}<br>
                                        🕒 {html.escape(g['schedule_summary'])}
                                    </div>
                                </div>
                                <span style="{badge_style} border-radius: 9999px; font-weight: 700; padding: 3px 10px; font-size: 12px; white-space: nowrap;">
                                    {badge_text}
                                </span>
                            </div>
                            <div style="border-top: 1px solid #f1f5f9; padding-top: 8px; margin-bottom: 8px; font-size: 12px; font-weight: 700; color: #8292a8; letter-spacing: 0.5px;">
                                ANGGOTA SISWA
                            </div>
                        """, unsafe_allow_html=True)

                        row_id_set = set(g.get("row_ids") or [g["id"]])
                        grp_inhal_guests = [
                            ih for ih in inhal_schedules_db
                            if ih.get("target_group_id") in row_id_set
                            and str(ih.get("status") or "Terjadwal") == "Terjadwal"
                        ]

                        if not mems and not grp_inhal_guests:
                            st.markdown("<p style='color: #94a3b8; font-size: 13px; text-align: center; margin: 16px 0;'>Belum ada anggota.</p>", unsafe_allow_html=True)
                        else:
                            for m in mems:
                                c_name, c_del = st.columns([3.8, 1.4])
                                with c_name:
                                    st.markdown(f'<div style="font-size: 13.5px; font-weight: 500; color: #1e293b; padding-top: 4px;">{html.escape(m["student_name"])}</div>', unsafe_allow_html=True)
                                with c_del:
                                    if st.button("Keluarkan", key=f"btn_rem_mem_{m['member_id']}", type="secondary"):
                                        try:
                                            database.remove_study_group_member(m["member_id"])
                                            st.toast(f"✓ Siswa '{m['student_name']}' dikeluarkan dari {g['name']}.")
                                            st.rerun()
                                        except Exception as e:
                                            st.error(f"Gagal mengeluarkan siswa: {e}")
                            for ig in grp_inhal_guests:
                                st.markdown(
                                    f'<div style="font-size: 13px; font-weight: 500; color: #1e293b; padding: 4px 0;">'
                                    f'{html.escape(str(ig["student_name"]))} '
                                    f'<span class="badge-inhal-st">Inhal ({html.escape(str(ig["replacement_day"]))} · Ganti {html.escape(str(ig["absent_day"]))})</span>'
                                    f'</div>',
                                    unsafe_allow_html=True,
                                )

                        st.markdown('<div style="border-top: 1px solid #f1f5f9; margin-top: 10px; padding-top: 8px;"></div>', unsafe_allow_html=True)
                        if st.button("Hapus Kelompok", key=f"btn_del_grp_{g['id']}", type="secondary", use_container_width=True):
                            try:
                                row_id_set = set(g.get("row_ids") or [g["id"]])
                                database.delete_study_group(g["id"])
                                st.session_state["inhal_records"] = [
                                    r for r in st.session_state.get("inhal_records", [])
                                    if r.get("member_id") not in row_id_set
                                ]
                                st.toast(f"✓ Kelompok '{g['name']}' dihapus dari Neon.", icon="🗑️")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Gagal menghapus kelompok: {e}")

    # CARD 4: TABEL RIWAYAT PENJADWALAN KELAS PENGGANTI (INHAL) PERSISTEN DI NEON
    inhal_active_recs = [
        r for r in inhal_schedules_db
        if str(r.get("status") or "Terjadwal") != "Dibatalkan"
    ]

    with st.container(border=True):
        h_ih1, h_ih2 = st.columns([3.5, 1.3])
        with h_ih1:
            st.markdown("""
                <div style="margin-bottom: 12px;">
                    <span style="font-weight: 700; font-size: 15px; color: #1e293b;">📋 Daftar Siswa Mengikuti Kelas Pengganti (Inhal)</span>
                    <p style="font-size: 13px; color: #64748b; margin: 2px 0 0 0;">Data tersimpan permanen di Neon PostgreSQL untuk siswa berhalangan yang mendapat jadwal pengganti.</p>
                </div>
            """, unsafe_allow_html=True)
        with h_ih2:
            st.download_button(
                "📥 Export Inhal (.xlsx)",
                data=report_utils.export_inhal_excel(inhal_schedules_db),
                file_name=f"Laporan_Inhal_Optimatika_{datetime.now(timezone(timedelta(hours=7))).strftime('%Y%m%d')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
                key="dl_kb_inhal_xlsx",
            )

        if not inhal_active_recs:
            st.markdown(
                "<p style='text-align: center; color: #64748b; padding: 24px 20px; margin: 0; font-size: 13.5px;'>"
                "Belum ada siswa yang dijadwalkan kelas pengganti. Gunakan form konsultasi di atas atau menu <strong>Jadwal → Jadwal Pengganti</strong>.</p>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown('<div class="table-card-marker"></div>', unsafe_allow_html=True)
            th0, th1, th2, th3, th4, th5, th6 = st.columns([0.55, 2.15, 1.7, 1.45, 2.2, 2.1, 1.85])
            with th0:
                st.markdown('<div class="table-th table-header-marker">NO</div>', unsafe_allow_html=True)
            with th1:
                st.markdown('<div class="table-th">SISWA</div>', unsafe_allow_html=True)
            with th2:
                st.markdown('<div class="table-th">MATERI &amp; MODE</div>', unsafe_allow_html=True)
            with th3:
                st.markdown('<div class="table-th">BERHALANGAN</div>', unsafe_allow_html=True)
            with th4:
                st.markdown('<div class="table-th">JADWAL PENGGANTI</div>', unsafe_allow_html=True)
            with th5:
                st.markdown('<div class="table-th">RUANG &amp; TUTOR</div>', unsafe_allow_html=True)
            with th6:
                st.markdown('<div class="table-th" style="text-align:center;">AKSI</div>', unsafe_allow_html=True)

            page_kb_inhal, kb_ih_start_no, kb_ih_cur_page, kb_ih_total_pages, kb_ih_total_items = _paginate_items(inhal_active_recs, "kb_inhal")
            for idx_no, r in enumerate(page_kb_inhal, start=kb_ih_start_no):
                r0, r1, r2, r3, r4, r5, r6 = st.columns([0.55, 2.15, 1.7, 1.45, 2.2, 2.1, 1.85])
                with r0:
                    st.markdown(f'<div class="table-text-cell" style="color:#64748b; font-weight:600;">{idx_no}</div>', unsafe_allow_html=True)
                with r1:
                    st.markdown(f'<div class="program-name-cell">{html.escape(str(r["student_name"]))}</div>', unsafe_allow_html=True)
                with r2:
                    st.markdown(
                        f'<span class="badge-level">{html.escape(str(r["program_name"]))}</span>'
                        f'<div style="font-size:11px; color:#64748b; margin-top:2px;">{html.escape(str(r["mode"]))} · {html.escape(str(r["status"]))}</div>',
                        unsafe_allow_html=True,
                    )
                with r3:
                    st.markdown(f'<div class="table-text-cell" style="color: #dc2626; font-weight: 600;">{html.escape(str(r["absent_day"]))}</div>', unsafe_allow_html=True)
                with r4:
                    st.markdown(
                        f'<div class="table-text-cell"><strong>{html.escape(str(r["replacement_day"]))}</strong> · {html.escape(str(r["start_time"]))}–{html.escape(str(r["end_time"]))}</div>',
                        unsafe_allow_html=True,
                    )
                with r5:
                    st.markdown(
                        f'<div class="table-text-cell">{html.escape(str(r["room_name"]))}<br><small style="color:#64748b;">{html.escape(str(r["tutor_name"]))}</small></div>',
                        unsafe_allow_html=True,
                    )
                with r6:
                    bc1, bc2 = st.columns(2)
                    with bc1:
                        if r.get("status") == "Terjadwal":
                            if st.button("Selesai", key=f"btn_done_kb_inhal_{r['id']}", type="primary"):
                                database.update_inhal_status(r["id"], "Selesai")
                                st.toast(f"✓ Inhal '{r['student_name']}' selesai.")
                                st.rerun()
                    with bc2:
                        if st.button("Batalkan", key=f"btn_canc_kb_inhal_{r['id']}", type="secondary"):
                            try:
                                database.update_inhal_status(r["id"], "Dibatalkan")
                                st.toast(f"✓ Jadwal inhal untuk '{r['student_name']}' dibatalkan.")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Gagal membatalkan inhal: {e}")

    if inhal_active_recs:
        _render_pagination_controls("kb_inhal", kb_ih_cur_page, kb_ih_total_pages, kb_ih_total_items, kb_ih_start_no, len(page_kb_inhal))


# =============================================================================
# 3I. KONTEN UTAMA: PUSAT LAPORAN & EXPORT EXCEL / CSV (TAGIHAN, SISWA, TUTOR, JADWAL)
# =============================================================================
elif menu == "Laporan":
    rep_students, rep_tutors, rep_programs, rep_groups, rep_schedules, rep_inhal, rep_bills = [], [], [], [], [], [], []
    rep_stats = {"lunas": 0, "belum_lunas": 0, "menunggak": 0}
    rep_err = None
    try:
        rep_students = database.get_students()
        rep_tutors = database.get_tutors()
        rep_programs = database.get_programs()
        rep_groups = database.get_study_groups()
        rep_schedules = database.get_all_schedules()
        rep_inhal = database.get_inhal_schedules()
        bill_sum = database.get_billing_summary()
        rep_bills = bill_sum.get("bills", [])
        rep_stats = bill_sum.get("stats", rep_stats)
    except Exception as e:
        rep_err = e

    today_tag = datetime.now(timezone(timedelta(hours=7))).strftime("%Y%m%d")

    lh1, lh2 = st.columns([3.3, 1.7])
    with lh1:
        st.markdown("""
            <div class="top-header" style="margin-bottom: 6px;">
                <div>
                    <h1 class="page-title">Pusat Laporan &amp; Export Data</h1>
                    <p class="page-subtitle">Tarik laporan Tagihan Siswa, Data Siswa, Data Tutor, serta Jadwal Belajar (Reguler &amp; Pengganti) dalam format Excel (.xlsx) dan CSV.</p>
                </div>
            </div>
        """, unsafe_allow_html=True)
    with lh2:
        st.markdown('<div style="height: 14px;"></div>', unsafe_allow_html=True)
        st.download_button(
            "📦 Download Semua Laporan (.xlsx)",
            data=report_utils.export_all_reports_excel(
                rep_students,
                rep_tutors,
                rep_schedules,
                rep_inhal,
                rep_bills,
                study_groups=rep_groups,
            ),
            file_name=f"Laporan_Lengkap_Optimatika_{today_tag}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
            use_container_width=True,
            key="dl_all_reports_xlsx",
        )

    if rep_err is not None:
        st.error(f"Gagal memuat data laporan dari Neon PostgreSQL: {rep_err}")

    tab_lap_tagihan, tab_lap_siswa, tab_lap_tutor, tab_lap_jadwal = st.tabs([
        f"🧾 Tagihan Siswa ({len(rep_bills)})",
        f"👨‍🎓 Data Siswa ({len(rep_students)})",
        f"👨‍🏫 Data Tutor ({len(rep_tutors)})",
        f"📅 Jadwal Belajar ({len(rep_schedules)} + {len(rep_inhal)} Inhal)",
    ])

    # -------------------------------------------------------------------------
    # TAB 1: LAPORAN TAGIHAN & PEMBAYARAN SISWA
    # -------------------------------------------------------------------------
    with tab_lap_tagihan:
        with st.container(border=True):
            st.markdown('<div class="card-heading">Filter Laporan Tagihan &amp; Pembayaran</div>', unsafe_allow_html=True)
            avail_periods = sorted({str(b.get("period") or "-") for b in rep_bills if b.get("period")})
            avail_bill_progs = sorted({str(b.get("program_name") or "-") for b in rep_bills if b.get("program_name")})

            fc1, fc2, fc3 = st.columns(3)
            with fc1:
                f_bill_period = st.selectbox("Periode", ["Semua Periode"] + avail_periods, key="rep_bill_period")
            with fc2:
                f_bill_status = st.selectbox("Status Pembayaran", ["Semua Status", "Lunas", "Belum lunas", "Menunggak"], key="rep_bill_status")
            with fc3:
                f_bill_prog = st.selectbox("Program", ["Semua Program"] + avail_bill_progs, key="rep_bill_prog")

        filtered_bills = [
            b for b in rep_bills
            if (f_bill_period == "Semua Periode" or str(b.get("period") or "") == f_bill_period)
            and (f_bill_status == "Semua Status" or str(b.get("status") or "").lower() == f_bill_status.lower())
            and (f_bill_prog == "Semua Program" or str(b.get("program_name") or "") == f_bill_prog)
        ]

        tot_bill_amt = sum(int(b.get("total_amount") or 0) for b in filtered_bills)
        tot_bill_paid = sum(int(b.get("paid_amount") or 0) for b in filtered_bills)
        tot_bill_rem = sum(int(b.get("remaining_amount") or 0) for b in filtered_bills)

        bk1, bk2, bk3, bk4 = st.columns(4)
        with bk1:
            st.metric("Jumlah Tagihan", f"{len(filtered_bills)}")
        with bk2:
            st.metric("Total Tagihan", database.format_rupiah(tot_bill_amt))
        with bk3:
            st.metric("Total Masuk", database.format_rupiah(tot_bill_paid))
        with bk4:
            st.metric("Total Sisa", database.format_rupiah(tot_bill_rem))

        dl_b1, dl_b2, _ = st.columns([2, 2, 4])
        with dl_b1:
            st.download_button(
                "📥 Download Excel (.xlsx)",
                data=report_utils.export_bills_excel(filtered_bills, title_period=f_bill_period),
                file_name=f"Laporan_Tagihan_{f_bill_period.replace(' ', '_')}_{today_tag}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                use_container_width=True,
                key="rep_dl_bill_xlsx",
            )
        with dl_b2:
            st.download_button(
                "📄 Download CSV (.csv)",
                data=report_utils.export_bills_csv(filtered_bills),
                file_name=f"Laporan_Tagihan_{f_bill_period.replace(' ', '_')}_{today_tag}.csv",
                mime="text/csv",
                use_container_width=True,
                key="rep_dl_bill_csv",
            )

        with st.container(border=True):
            bill_sheet = report_utils.build_bills_sheet(filtered_bills, title_period=f_bill_period)
            if not bill_sheet["rows"]:
                st.info("Tidak ada data tagihan sesuai filter yang dipilih.")
            else:
                bill_preview = [dict(zip(bill_sheet["headers"], r)) for r in bill_sheet["rows"]]
                page_bill_prev, bp_start_no, bp_cur_page, bp_total_pages, bp_total_items = _paginate_items(
                    bill_preview, "lap_bill", filter_sig=f"{f_bill_period}|{f_bill_status}|{f_bill_prog}"
                )
                st.dataframe(page_bill_prev, use_container_width=True, hide_index=True)
        if bill_sheet["rows"]:
            _render_pagination_controls("lap_bill", bp_cur_page, bp_total_pages, bp_total_items, bp_start_no, len(page_bill_prev))

    # -------------------------------------------------------------------------
    # TAB 2: LAPORAN DATA SISWA
    # -------------------------------------------------------------------------
    with tab_lap_siswa:
        with st.container(border=True):
            st.markdown('<div class="card-heading">Filter Laporan Data Siswa</div>', unsafe_allow_html=True)
            avail_stu_progs = sorted({str(s.get("program_name") or "Belum terdaftar") for s in rep_students})
            sc1, sc2, sc3 = st.columns(3)
            with sc1:
                f_stu_lvl = st.selectbox("Jenjang", ["Semua Jenjang", "SD", "SMP"], key="rep_stu_lvl")
            with sc2:
                f_stu_prog = st.selectbox("Program Belajar", ["Semua Program"] + avail_stu_progs, key="rep_stu_prog")
            with sc3:
                f_stu_status = st.selectbox("Status Siswa", ["Semua Status", "Aktif", "Nonaktif"], key="rep_stu_status")

        filtered_students = [
            s for s in rep_students
            if (f_stu_lvl == "Semua Jenjang" or str(s.get("level") or "").upper() == f_stu_lvl)
            and (f_stu_prog == "Semua Program" or str(s.get("program_name") or "Belum terdaftar") == f_stu_prog)
            and (f_stu_status == "Semua Status" or str(s.get("status") or "Aktif").lower() == f_stu_status.lower())
        ]

        sk1, sk2, sk3 = st.columns(3)
        with sk1:
            st.metric("Total Siswa", len(filtered_students))
        with sk2:
            st.metric("SD", sum(1 for s in filtered_students if str(s.get("level") or "").upper() == "SD"))
        with sk3:
            st.metric("SMP", sum(1 for s in filtered_students if str(s.get("level") or "").upper() == "SMP"))

        stu_sub = f"Filter: {f_stu_lvl} | {f_stu_prog} | {f_stu_status}"
        dl_s1, dl_s2, _ = st.columns([2, 2, 4])
        with dl_s1:
            st.download_button(
                "📥 Download Excel (.xlsx)",
                data=report_utils.export_students_excel(filtered_students, study_groups=rep_groups, subtitle=stu_sub),
                file_name=f"Laporan_Data_Siswa_{today_tag}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                use_container_width=True,
                key="rep_dl_stu_xlsx",
            )
        with dl_s2:
            st.download_button(
                "📄 Download CSV (.csv)",
                data=report_utils.export_students_csv(filtered_students, study_groups=rep_groups),
                file_name=f"Laporan_Data_Siswa_{today_tag}.csv",
                mime="text/csv",
                use_container_width=True,
                key="rep_dl_stu_csv",
            )

        with st.container(border=True):
            stu_sheet = report_utils.build_students_sheet(filtered_students, study_groups=rep_groups, subtitle=stu_sub)
            if not stu_sheet["rows"]:
                st.info("Tidak ada data siswa sesuai filter yang dipilih.")
            else:
                stu_preview = [dict(zip(stu_sheet["headers"], r)) for r in stu_sheet["rows"]]
                page_stu_prev, sp_start_no, sp_cur_page, sp_total_pages, sp_total_items = _paginate_items(
                    stu_preview, "lap_stu", filter_sig=stu_sub
                )
                st.dataframe(page_stu_prev, use_container_width=True, hide_index=True)
        if stu_sheet["rows"]:
            _render_pagination_controls("lap_stu", sp_cur_page, sp_total_pages, sp_total_items, sp_start_no, len(page_stu_prev))

    # -------------------------------------------------------------------------
    # TAB 3: LAPORAN DATA TUTOR
    # -------------------------------------------------------------------------
    with tab_lap_tutor:
        with st.container(border=True):
            st.markdown('<div class="card-heading">Filter Laporan Data Tutor</div>', unsafe_allow_html=True)
            avail_specs = sorted({str(t.get("specialty") or "-") for t in rep_tutors if t.get("specialty")})
            tc1, tc2 = st.columns(2)
            with tc1:
                f_tut_status = st.selectbox("Status Tutor", ["Semua Status", "Aktif", "Nonaktif"], key="rep_tut_status")
            with tc2:
                f_tut_spec = st.selectbox("Mata Pelajaran / Bidang", ["Semua Bidang"] + avail_specs, key="rep_tut_spec")

        filtered_tutors = [
            t for t in rep_tutors
            if (f_tut_status == "Semua Status" or str(t.get("status") or "Aktif").lower() == f_tut_status.lower())
            and (f_tut_spec == "Semua Bidang" or str(t.get("specialty") or "-") == f_tut_spec)
        ]

        tk1, tk2, tk3 = st.columns(3)
        with tk1:
            st.metric("Total Tutor", len(filtered_tutors))
        with tk2:
            st.metric("Tutor Aktif", sum(1 for t in filtered_tutors if str(t.get("status") or "Aktif").lower() == "aktif"))
        with tk3:
            filtered_tid_set = {t["id"] for t in filtered_tutors}
            st.metric("Total Jadwal Mengajar", sum(1 for sc in rep_schedules if sc.get("tutor_id") in filtered_tid_set))

        tut_sub = f"Filter: {f_tut_status} | {f_tut_spec}"
        dl_t1, dl_t2, _ = st.columns([2, 2, 4])
        with dl_t1:
            st.download_button(
                "📥 Download Excel (.xlsx)",
                data=report_utils.export_tutors_excel(filtered_tutors, schedules=rep_schedules, subtitle=tut_sub),
                file_name=f"Laporan_Data_Tutor_{today_tag}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                use_container_width=True,
                key="rep_dl_tut_xlsx",
            )
        with dl_t2:
            st.download_button(
                "📄 Download CSV (.csv)",
                data=report_utils.export_tutors_csv(filtered_tutors, schedules=rep_schedules),
                file_name=f"Laporan_Data_Tutor_{today_tag}.csv",
                mime="text/csv",
                use_container_width=True,
                key="rep_dl_tut_csv",
            )

        with st.container(border=True):
            tut_sheet = report_utils.build_tutors_sheet(filtered_tutors, schedules=rep_schedules, subtitle=tut_sub)
            if not tut_sheet["rows"]:
                st.info("Tidak ada data tutor sesuai filter yang dipilih.")
            else:
                tut_preview = [dict(zip(tut_sheet["headers"], r)) for r in tut_sheet["rows"]]
                page_tut_prev, tp_start_no, tp_cur_page, tp_total_pages, tp_total_items = _paginate_items(
                    tut_preview, "lap_tut", filter_sig=tut_sub
                )
                st.dataframe(page_tut_prev, use_container_width=True, hide_index=True)
        if tut_sheet["rows"]:
            _render_pagination_controls("lap_tut", tp_cur_page, tp_total_pages, tp_total_items, tp_start_no, len(page_tut_prev))

    # -------------------------------------------------------------------------
    # TAB 4: LAPORAN DATA JADWAL (REGULER & PENGGANTI/INHAL)
    # -------------------------------------------------------------------------
    with tab_lap_jadwal:
        with st.container(border=True):
            st.markdown('<div class="card-heading">Filter Laporan Jadwal Belajar</div>', unsafe_allow_html=True)
            avail_sched_tutors = sorted({str(sc.get("tutor_name") or "-") for sc in rep_schedules if sc.get("tutor_name")})
            avail_sched_rooms = sorted({str(sc.get("room_name") or "-") for sc in rep_schedules if sc.get("room_name")})
            jc1, jc2, jc3 = st.columns(3)
            with jc1:
                f_sch_day = st.selectbox("Hari", ["Semua Hari"] + list(database.ALLOWED_SCHEDULE_DAYS), key="rep_sch_day")
            with jc2:
                f_sch_tutor = st.selectbox("Tutor", ["Semua Tutor"] + avail_sched_tutors, key="rep_sch_tutor")
            with jc3:
                f_sch_room = st.selectbox("Ruang Belajar", ["Semua Ruang"] + avail_sched_rooms, key="rep_sch_room")

        filtered_scheds = [
            sc for sc in rep_schedules
            if (f_sch_day == "Semua Hari" or str(sc.get("day") or "").lower() == f_sch_day.lower())
            and (f_sch_tutor == "Semua Tutor" or str(sc.get("tutor_name") or "-") == f_sch_tutor)
            and (f_sch_room == "Semua Ruang" or str(sc.get("room_name") or "-") == f_sch_room)
        ]
        filtered_inhal = [
            ih for ih in rep_inhal
            if (f_sch_day == "Semua Hari" or str(ih.get("replacement_day") or "").lower() == f_sch_day.lower())
            and (f_sch_tutor == "Semua Tutor" or str(ih.get("tutor_name") or "-") == f_sch_tutor)
            and (f_sch_room == "Semua Ruang" or str(ih.get("room_name") or "-") == f_sch_room)
        ]

        jk1, jk2, jk3 = st.columns(3)
        with jk1:
            st.metric("Jadwal Reguler", len(filtered_scheds))
        with jk2:
            st.metric("Jadwal Pengganti (Inhal)", len(filtered_inhal))
        with jk3:
            st.metric("Inhal Aktif (Terjadwal)", sum(1 for ih in filtered_inhal if ih.get("status") == "Terjadwal"))

        sch_sub = f"Filter: {f_sch_day} | {f_sch_tutor} | {f_sch_room}"
        dl_j1, dl_j2, dl_j3 = st.columns([2.2, 2.0, 2.0])
        with dl_j1:
            st.download_button(
                "📥 Download Excel (Reguler + Inhal)",
                data=report_utils.export_schedules_excel(filtered_scheds, inhal_schedules=filtered_inhal, subtitle=sch_sub),
                file_name=f"Laporan_Jadwal_Optimatika_{today_tag}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                use_container_width=True,
                key="rep_dl_sch_xlsx",
            )
        with dl_j2:
            st.download_button(
                "📄 CSV Jadwal Reguler",
                data=report_utils.export_schedules_csv(filtered_scheds),
                file_name=f"Laporan_Jadwal_Reguler_{today_tag}.csv",
                mime="text/csv",
                use_container_width=True,
                key="rep_dl_sch_csv",
            )
        with dl_j3:
            st.download_button(
                "📄 CSV Jadwal Pengganti",
                data=report_utils.export_inhal_csv(filtered_inhal),
                file_name=f"Laporan_Jadwal_Pengganti_{today_tag}.csv",
                mime="text/csv",
                use_container_width=True,
                key="rep_dl_inhal_csv",
            )

        with st.container(border=True):
            st.markdown('<div class="card-heading">Preview Jadwal Reguler</div>', unsafe_allow_html=True)
            sch_sheet = report_utils.build_schedules_sheet(filtered_scheds, subtitle=sch_sub)
            if not sch_sheet["rows"]:
                st.info("Tidak ada jadwal reguler sesuai filter.")
            else:
                sch_preview = [dict(zip(sch_sheet["headers"], r)) for r in sch_sheet["rows"]]
                page_sch_prev, scp_start_no, scp_cur_page, scp_total_pages, scp_total_items = _paginate_items(
                    sch_preview, "lap_sch", filter_sig=sch_sub
                )
                st.dataframe(page_sch_prev, use_container_width=True, hide_index=True)
        if sch_sheet["rows"]:
            _render_pagination_controls("lap_sch", scp_cur_page, scp_total_pages, scp_total_items, scp_start_no, len(page_sch_prev))

        with st.container(border=True):
            st.markdown('<div class="card-heading">Preview Jadwal Pengganti (Siswa Berhalangan / Inhal)</div>', unsafe_allow_html=True)
            ih_sheet = report_utils.build_inhal_sheet(filtered_inhal, subtitle=sch_sub)
            if not ih_sheet["rows"]:
                st.info("Tidak ada jadwal pengganti (inhal) sesuai filter.")
            else:
                ih_preview = [dict(zip(ih_sheet["headers"], r)) for r in ih_sheet["rows"]]
                page_ih_prev, ihp_start_no, ihp_cur_page, ihp_total_pages, ihp_total_items = _paginate_items(
                    ih_preview, "lap_ih", filter_sig=sch_sub
                )
                st.dataframe(page_ih_prev, use_container_width=True, hide_index=True)
        if ih_sheet["rows"]:
            _render_pagination_controls("lap_ih", ihp_cur_page, ihp_total_pages, ihp_total_items, ihp_start_no, len(page_ih_prev))


# =============================================================================
# 4. MENU LAINNYA: TAMPILKAN FILE HTML DARI FOLDER PUBLIC/
# =============================================================================
else:
    file_map = {
        "Dashboard": "dashboard.html",
    }

    target_file = file_map.get(menu, "dashboard.html")
    file_path = os.path.join(PUBLIC_DIR, target_file)

    if os.path.exists(file_path):
        with open(file_path, 'r', encoding='utf-8') as f:
            raw_html = f.read()

        if target_file == "dashboard.html":
            def _render_dash_add_student_form(show_heading=True, show_cancel=False):
                try:
                    dash_progs = database.get_programs()
                except Exception:
                    dash_progs = []
                with st.form("form_dash_add_student", clear_on_submit=True):
                    if show_heading:
                        st.markdown('<div class="card-heading">Tambah siswa baru</div>', unsafe_allow_html=True)
                    c_nama, c_jenjang = st.columns([3, 1.5])
                    with c_nama:
                        d_nama = st.text_input("Nama siswa", placeholder="contoh: Alya Putri", key="dash_pop_nama")
                    with c_jenjang:
                        d_jenjang = st.selectbox("Jenjang", ["SD", "SMP"], key="dash_pop_jenjang")
                    if dash_progs:
                        d_program = st.selectbox(
                            "Daftarkan ke program",
                            dash_progs,
                            key="dash_pop_program",
                            format_func=lambda p: f"{p['name']} ({p['level']})",
                        )
                    else:
                        d_program = None
                        st.text_input("Daftarkan ke program", value="Belum ada program", disabled=True, key="dash_pop_no_program")
                    c_wali, c_telp, c_tgl = st.columns([2, 2, 1.8])
                    with c_wali:
                        d_wali = st.text_input("Nama orang tua/wali", placeholder="contoh: Ibu Ratna", key="dash_pop_wali")
                    with c_telp:
                        d_telp = st.text_input("No. telepon wali", placeholder="08...", key="dash_pop_telp")
                    with c_tgl:
                        d_reg_date = st.date_input("Tanggal daftar", value=datetime.now(timezone(timedelta(hours=7))).date(), key="dash_pop_reg_date")

                    if show_cancel:
                        b1, b2, _ = st.columns([2, 1.5, 4])
                        with b1:
                            btn_save = st.form_submit_button("Simpan", type="primary", use_container_width=True)
                        with b2:
                            btn_cancel = st.form_submit_button("Batal", use_container_width=True)
                    else:
                        btn_save = st.form_submit_button("Simpan", type="primary", use_container_width=True)
                        btn_cancel = False

                    if btn_cancel:
                        st.session_state["dash_show_add_student"] = False
                        st.rerun()

                    if btn_save:
                        if not d_nama.strip() or not d_wali.strip() or not d_telp.strip():
                            st.warning("Nama siswa, jenjang, nama orang tua/wali, dan no. telepon wajib diisi.")
                        elif not d_program:
                            st.warning("Pilih program belajar terlebih dahulu.")
                        else:
                            try:
                                database.add_student(
                                    d_nama.strip(),
                                    level=d_jenjang,
                                    guardian_name=d_wali.strip(),
                                    phone=d_telp.strip(),
                                    program_id=d_program["id"],
                                    registration_date=d_reg_date,
                                )
                                try:
                                    database.sync_siswa_ke_html()
                                except Exception:
                                    pass
                                st.session_state["dash_show_add_student"] = False
                                st.toast(f"✓ Siswa baru '{d_nama.strip()}' didaftarkan ke program {d_program['name']}!", icon="🎉")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Gagal menambahkan siswa: {e}")

            _dialog_decorator = getattr(st, "dialog", None) or getattr(st, "experimental_dialog", None)
            if _dialog_decorator is not None:
                @_dialog_decorator("Tambah siswa baru")
                def _open_dash_student_dialog():
                    _render_dash_add_student_form(show_heading=False, show_cancel=False)
            else:
                def _open_dash_student_dialog():
                    st.session_state["dash_show_add_student"] = True

            now_wib = datetime.now(timezone(timedelta(hours=7)))
            bulan_id = {
                1: "Januari", 2: "Februari", 3: "Maret", 4: "April",
                5: "Mei", 6: "Juni", 7: "Juli", 8: "Agustus",
                9: "September", 10: "Oktober", 11: "November", 12: "Desember",
            }
            hari_wib = database.HARI_ID.get(now_wib.weekday(), "Senin")
            tgl_wib_str = f"{hari_wib}, {now_wib.day} {bulan_id.get(now_wib.month, '')} {now_wib.year}"
            jam_wib_str = now_wib.strftime("%H:%M:%S WIB")

            with st.container(border=True):
                st.markdown('<div class="welcome-banner-marker"></div>', unsafe_allow_html=True)
                wb_left, wb_right = st.columns([2.2, 1.1])
                with wb_left:
                    st.markdown("""
                        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 10px; flex-wrap: wrap;">
                            <span style="display: inline-block; width: 8px; height: 8px; background: #22c55e; border-radius: 50%;"></span>
                            <span style="background: rgba(255,255,255,0.2); color: #ffffff; font-size: 11.5px; font-weight: 600; padding: 4px 12px; border-radius: 9999px;">
                                Semester Ganjil 2026/2027
                            </span>
                            <span style="background: rgba(255,255,255,0.12); color: #f1f5f9; border: 1px solid rgba(255,255,255,0.15); font-size: 12px; font-weight: 500; padding: 4px 12px; border-radius: 9999px;">
                                Database Online
                            </span>
                        </div>
                        <div style="font-size: 25px; font-weight: 800; color: #ffffff; line-height: 1.25; margin-bottom: 6px;">
                            Selamat Datang di Portal Admin Optimatika
                        </div>
                        <div style="font-size: 13.5px; color: rgba(255,255,255,0.68); line-height: 1.5; max-width: 680px;">
                            Pusat monitoring dan pengelolaan operasional bimbel: pantau data siswa, jalannya jadwal bimbingan, evaluasi tugas modul, serta status tagihan &amp; pembayaran SPP secara real-time.
                        </div>
                    """, unsafe_allow_html=True)
                with wb_right:
                    _render_live_wib_clock(theme="dark", align="right")
                    btn_col_a, btn_col_b = st.columns(2)
                    with btn_col_a:
                        if st.button("+ Siswa Baru", key="dash_btn_add_student", type="secondary", use_container_width=True):
                            _open_dash_student_dialog()
                    with btn_col_b:
                        if "Siswa dan Wali" in allowed_menus:
                            if st.button("Data Siswa", key="dash_btn_go_students", type="primary", use_container_width=True):
                                st.session_state.active_menu = "Siswa dan Wali"
                                st.rerun()
                        else:
                            if st.button("Refresh Data", key="dash_btn_refresh", type="primary", use_container_width=True):
                                st.rerun()

            if _dialog_decorator is None and st.session_state.get("dash_show_add_student"):
                _render_dash_add_student_form(show_heading=True, show_cancel=True)

            # ROW 1: 4 KARTU METRIK UTAMA (KPI CARDS) DINAMIS
            try:
                kpi_student = database.get_dashboard_student_stats()
            except Exception as e:
                kpi_student = {"students_count": 0, "pra_count": 0, "sd_count": 0, "smp_count": 0, "active_pct": 0}
                st.warning(f"Gagal memuat KPI data siswa dari Neon: {e}")

            try:
                kpi_billing = database.get_dashboard_billing_stats()
            except Exception as e:
                kpi_billing = {"total_masuk_str": "Rp 0", "total_tagihan_str": "Rp 0", "lunas": 0, "belum": 0, "menunggak": 0}
                st.warning(f"Gagal memuat KPI pembayaran & SPP dari Neon: {e}")

            kc1, kc3, kc4 = st.columns(3)

            with kc1:
                with st.container(border=True):
                    st.markdown('<div class="kpi-card-marker kpi-link-blue"></div>', unsafe_allow_html=True)
                    pra_pill_st = (
                        f'<span style="font-size:11px;font-weight:600;padding:2px 8px;border-radius:6px;background:#f3e8ff;color:#7e22ce;">{kpi_student["pra_count"]} PRA</span>'
                        if kpi_student.get("pra_count", 0) > 0 else ""
                    )
                    kc1_html = textwrap.dedent(f"""
                        <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:6px;">
                            <span style="font-size:12px;font-weight:700;letter-spacing:0.6px;text-transform:uppercase;color:#64748b;">DATA SISWA BIMBEL</span>
                            <span style="width:40px;height:40px;border-radius:12px;background:#eff6ff;color:#1e50bb;display:inline-flex;align-items:center;justify-content:center;font-size:18px;">
                                <i class="bi bi-people-fill"></i>
                            </span>
                        </div>
                        <div style="font-size:25px;font-weight:800;color:#121826;line-height:1.15;margin-bottom:8px;">{kpi_student["students_count"]} Siswa</div>
                        <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px;">{pra_pill_st}<span style="font-size:11px;font-weight:600;padding:2px 8px;border-radius:6px;background:#e6f0ff;color:#1e50bb;">{kpi_student["sd_count"]} SD</span><span style="font-size:11px;font-weight:600;padding:2px 8px;border-radius:6px;background:#ebf4ff;color:#3182ce;">{kpi_student["smp_count"]} SMP</span></div>
                        <div style="border-top:1px solid #f1f5f9;margin-bottom:8px;"></div>
                    """).strip()
                    st.markdown(kc1_html, unsafe_allow_html=True)
                    f1_l, f1_r = st.columns([1.3, 1])
                    with f1_l:
                        st.markdown(f'<span style="font-size:12px;color:#64748b;">Status: {kpi_student["active_pct"]}% Aktif</span>', unsafe_allow_html=True)
                    with f1_r:
                        if st.button("Kelola Data →", key="kpi_btn_kelola_siswa"):
                            if "Siswa dan Wali" in allowed_menus:
                                st.session_state.active_menu = "Siswa dan Wali"
                                st.rerun()
                            else:
                                st.toast("Menu Siswa dan Wali hanya tersedia untuk Administrator.")

            with kc3:
                with st.container(border=True):
                    st.markdown('<div class="kpi-card-marker kpi-link-purple"></div>', unsafe_allow_html=True)
                    kc3_html = textwrap.dedent("""
                        <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:6px;">
                            <span style="font-size:12px;font-weight:700;letter-spacing:0.6px;text-transform:uppercase;color:#64748b;">PENGELOLAAN TUGAS</span>
                            <span style="width:40px;height:40px;border-radius:12px;background:#f5f3ff;color:#7c3aed;display:inline-flex;align-items:center;justify-content:center;font-size:18px;">
                                <i class="bi bi-journal-bookmark-fill"></i>
                            </span>
                        </div>
                        <div style="font-size:25px;font-weight:800;color:#121826;line-height:1.15;margin-bottom:8px;">4 Tugas Aktif</div>
                        <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px;"><span style="font-size:11px;font-weight:600;padding:2px 8px;border-radius:6px;background:#f5f3ff;color:#7c3aed;">82% Terkumpul</span><span style="font-size:11px;font-weight:600;padding:2px 8px;border-radius:6px;background:#fef3c7;color:#b45309;">1 Butuh Koreksi</span></div>
                        <div style="border-top:1px solid #f1f5f9;margin-bottom:8px;"></div>
                    """).strip()
                    st.markdown(kc3_html, unsafe_allow_html=True)
                    f3_l, f3_r = st.columns([1.2, 1])
                    with f3_l:
                        st.markdown('<span style="font-size:12px;color:#64748b;">Semua jenjang</span>', unsafe_allow_html=True)
                    with f3_r:
                        st.markdown('<div style="text-align:right;font-size:12px;font-weight:600;color:#7c3aed;">Modul &amp; Tugas</div>', unsafe_allow_html=True)

            with kc4:
                with st.container(border=True):
                    st.markdown('<div class="kpi-card-marker kpi-link-amber"></div>', unsafe_allow_html=True)
                    kc4_html = textwrap.dedent(f"""
                        <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:6px;">
                            <span style="font-size:12px;font-weight:700;letter-spacing:0.6px;text-transform:uppercase;color:#64748b;">PEMBAYARAN &amp; SPP</span>
                            <span style="width:40px;height:40px;border-radius:12px;background:#fffbeb;color:#d97706;display:inline-flex;align-items:center;justify-content:center;font-size:18px;">
                                <i class="bi bi-wallet2"></i>
                            </span>
                        </div>
                        <div style="font-size:25px;font-weight:800;color:#121826;line-height:1.15;margin-bottom:8px;">{html.escape(kpi_billing["total_masuk_str"])}</div>
                        <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px;"><span style="font-size:11px;font-weight:600;padding:2px 8px;border-radius:6px;background:#eaf7ee;color:#137333;">{kpi_billing["lunas"]} Lunas</span><span style="font-size:11px;font-weight:600;padding:2px 8px;border-radius:6px;background:#fef7e0;color:#92400e;">{kpi_billing["belum"]} Belum</span><span style="font-size:11px;font-weight:600;padding:2px 8px;border-radius:6px;background:#fce8e6;color:#c5221f;">{kpi_billing["menunggak"]} Menunggak</span></div>
                        <div style="border-top:1px solid #f1f5f9;margin-bottom:8px;"></div>
                    """).strip()
                    st.markdown(kc4_html, unsafe_allow_html=True)
                    f4_l, f4_r = st.columns([1.45, 1])
                    with f4_l:
                        st.markdown(f'<span style="font-size:12px;color:#64748b;">Total Tagihan: {html.escape(kpi_billing["total_tagihan_str"])}</span>', unsafe_allow_html=True)
                    with f4_r:
                        if st.button("Kas Masuk →", key="kpi_btn_kas_masuk"):
                            if "Pembayaran" in allowed_menus:
                                st.session_state.active_menu = "Pembayaran"
                                st.rerun()
                            else:
                                st.toast("Menu Pembayaran hanya tersedia untuk Administrator.")

            try:
                dash_sched_payload = database.get_dashboard_schedules()
                raw_html = database.inject_dashboard_jadwal_html(raw_html, payload=dash_sched_payload)
            except Exception as e:
                st.warning(f"Gagal memuat jadwal hari ini dari Neon: {e}")

            try:
                raw_html = database.inject_dashboard_siswa_kpi_html(raw_html)
            except Exception as e:
                st.warning(f"Gagal memuat KPI data siswa dari Neon: {e}")

            try:
                raw_html = database.inject_dashboard_billing_kpi_html(raw_html, billing_stats=kpi_billing)
            except Exception as e:
                st.warning(f"Gagal memuat KPI pembayaran & SPP dari Neon: {e}")

            try:
                raw_html = database.inject_dashboard_spp_monitoring_html(raw_html)
            except Exception as e:
                st.warning(f"Gagal memuat Monitoring SPP & Tagihan Siswa dari Neon: {e}")

            raw_html = database.strip_dashboard_welcome_banner(raw_html)
            raw_html = database.strip_dashboard_kpi_row(raw_html)

        # Sisipkan CSS asli + reset margin-left sidebar agar pas di area konten Streamlit
        css_path = os.path.join(PUBLIC_DIR, 'css', 'style.css')
        if os.path.exists(css_path):
            with open(css_path, 'r', encoding='utf-8') as cf:
                extra_override = "\n.main-wrapper { margin-left: 0 !important; padding: 4px !important; }\n"
                raw_html = raw_html.replace(
                    '<link rel="stylesheet" href="css/style.css">',
                    f'<style>\n{cf.read()}{extra_override}\n</style>'
                )

        components.html(raw_html, height=1100, scrolling=True)
    else:
        st.warning(f"File {target_file} belum ditemukan di folder public/.")

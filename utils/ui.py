"""Shared Streamlit UI components, enterprise CSS theme, and session-state manager."""

from __future__ import annotations

import html
from pathlib import Path
import sys
from typing import Any

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.data_cleaning import clean_dataset
from utils.data_loader import auto_detect_column_mapping, load_default_dataset

HEALTHCARE_CSS = """
<style>
    /* Global layout refinement */
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2.5rem;
        max-width: 1380px;
    }

    /* Sidebar polish */
    section[data-testid="stSidebar"] {
        background-color: #F4F7FB;
        border-right: 1px solid #DCE5F0;
    }

    .mi-brand {
        background: linear-gradient(135deg, #0B3C6F 0%, #1565C0 100%);
        color: #FFFFFF;
        padding: 1rem 1.05rem;
        border-radius: 12px;
        margin-bottom: 0.9rem;
        box-shadow: 0 4px 12px rgba(11, 60, 111, 0.14);
    }
    .mi-brand-title {
        font-size: 1.25rem;
        font-weight: 700;
        letter-spacing: 0.2px;
        margin: 0;
        color: #FFFFFF;
    }
    .mi-brand-sub {
        font-size: 0.78rem;
        opacity: 0.88;
        margin-top: 0.2rem;
        color: #E0EEFF;
    }

    /* Hero / Page Headers */
    .mi-hero {
        background: linear-gradient(125deg, #0B3C6F 0%, #1565C0 70%, #2B82D9 100%);
        color: #FFFFFF;
        padding: 1.9rem 2.2rem;
        border-radius: 14px;
        margin-bottom: 1.35rem;
        box-shadow: 0 6px 20px rgba(11, 60, 111, 0.13);
    }
    .mi-hero h1 {
        color: #FFFFFF !important;
        font-size: 2rem;
        font-weight: 700;
        margin: 0 0 0.45rem 0;
        line-height: 1.2;
    }
    .mi-hero p {
        color: #E6F0FA;
        font-size: 1rem;
        margin: 0;
        max-width: 780px;
    }

    .mi-page-header {
        background: #FFFFFF;
        border: 1px solid #DCE5F0;
        border-left: 5px solid #0B3C6F;
        border-radius: 10px;
        padding: 1.05rem 1.35rem;
        margin-bottom: 1.2rem;
    }
    .mi-page-header h2 {
        color: #0B3C6F !important;
        font-size: 1.48rem;
        font-weight: 700;
        margin: 0 0 0.22rem 0;
    }
    .mi-page-header p {
        color: #475569;
        font-size: 0.92rem;
        margin: 0;
    }

    .mi-badge {
        display: inline-block;
        background: #E8F2FC;
        color: #0B3C6F;
        border: 1px solid #BFDBFE;
        font-size: 0.72rem;
        font-weight: 600;
        padding: 0.18rem 0.6rem;
        border-radius: 999px;
        margin-bottom: 0.45rem;
        letter-spacing: 0.3px;
        text-transform: uppercase;
    }
    .mi-badge-hero {
        display: inline-block;
        background: rgba(255, 255, 255, 0.18);
        color: #FFFFFF;
        border: 1px solid rgba(255, 255, 255, 0.3);
        font-size: 0.72rem;
        font-weight: 600;
        padding: 0.2rem 0.68rem;
        border-radius: 999px;
        margin-bottom: 0.6rem;
        letter-spacing: 0.4px;
        text-transform: uppercase;
    }

    /* KPI Cards */
    .mi-kpi-card {
        background: #FFFFFF;
        border: 1px solid #DCE5F0;
        border-top: 4px solid #1565C0;
        border-radius: 10px;
        padding: 0.95rem 1.05rem;
        margin-bottom: 0.75rem;
        box-shadow: 0 2px 6px rgba(15, 42, 74, 0.04);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .mi-kpi-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 14px rgba(15, 42, 74, 0.08);
    }
    .mi-kpi-label {
        font-size: 0.76rem;
        font-weight: 600;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.45px;
        margin-bottom: 0.28rem;
    }
    .mi-kpi-value {
        font-size: 1.55rem;
        font-weight: 700;
        color: #0B3C6F;
        line-height: 1.15;
    }
    .mi-kpi-sub {
        font-size: 0.76rem;
        color: #64748B;
        margin-top: 0.28rem;
    }

    /* Insight / Feature Cards */
    .mi-insight-card {
        background: #F8FBFF;
        border: 1px solid #D5E4F5;
        border-left: 4px solid #1565C0;
        border-radius: 8px;
        padding: 0.85rem 1rem;
        margin-bottom: 0.65rem;
    }
    .mi-insight-meta {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 0.25rem;
    }
    .mi-insight-cat {
        font-size: 0.7rem;
        font-weight: 700;
        color: #1565C0;
        text-transform: uppercase;
        letter-spacing: 0.4px;
    }
    .mi-insight-metric {
        font-size: 0.76rem;
        font-weight: 700;
        color: #0B3C6F;
        background: #E0EEFF;
        padding: 0.1rem 0.5rem;
        border-radius: 999px;
    }
    .mi-insight-title {
        font-size: 0.94rem;
        font-weight: 700;
        color: #0F2A4A;
        margin-bottom: 0.15rem;
    }
    .mi-insight-detail {
        font-size: 0.86rem;
        color: #334155;
        line-height: 1.45;
    }

    .mi-feature-card {
        background: #FFFFFF;
        border: 1px solid #DCE5F0;
        border-radius: 10px;
        padding: 1rem 1.1rem;
        height: 100%;
        box-shadow: 0 2px 6px rgba(15, 42, 74, 0.03);
    }
    .mi-feature-card h4 {
        color: #0B3C6F !important;
        margin: 0 0 0.3rem 0;
        font-size: 1rem;
    }
    .mi-feature-card p {
        color: #475569;
        font-size: 0.86rem;
        margin: 0;
        line-height: 1.45;
    }

    .mi-note-box {
        background: #F0F6FC;
        border: 1px solid #CBDDF2;
        border-radius: 8px;
        padding: 0.75rem 1rem;
        font-size: 0.84rem;
        color: #1E3A5F;
        margin-top: 0.5rem;
    }

    .mi-sql-chip {
        display: inline-block;
        background: #E8F2FC;
        color: #0B3C6F;
        font-size: 0.73rem;
        font-weight: 600;
        padding: 0.16rem 0.55rem;
        border-radius: 6px;
        margin-right: 0.3rem;
        margin-bottom: 0.3rem;
        border: 1px solid #BFDBFE;
    }
</style>
"""


def setup_page(title: str, icon: str = "🏥") -> None:
    """Configure Streamlit page metadata, inject theme CSS, and initialize data state."""
    st.set_page_config(
        page_title=f"{title} | MediInsights",
        page_icon=icon,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(HEALTHCARE_CSS, unsafe_allow_html=True)
    init_session_state()
    render_sidebar_controls()


def init_session_state() -> None:
    """Load the bundled synthetic dataset on first session start without mutating raw data."""
    if "raw_df" not in st.session_state:
        raw_df = load_default_dataset()
        col_map = auto_detect_column_mapping(raw_df)
        cleaned_df, log, summary = clean_dataset(raw_df, col_map=col_map)
        st.session_state["raw_df"] = raw_df
        st.session_state["raw_col_map"] = col_map
        st.session_state["cleaned_df"] = cleaned_df
        st.session_state["cleaned_col_map"] = summary["column_map"]
        st.session_state["cleaning_log"] = log
        st.session_state["cleaning_summary"] = summary
        st.session_state["dataset_name"] = "synthetic_hospital_data.csv"
        st.session_state["is_synthetic"] = True
        st.session_state["active_mode"] = "Cleaned Data"


def set_uploaded_dataset(df: pd.DataFrame, dataset_name: str, is_synthetic: bool = False) -> None:
    """Store a newly uploaded raw dataset cleanly and reset derived cleaning state."""
    col_map = auto_detect_column_mapping(df)
    st.session_state["raw_df"] = df.copy()
    st.session_state["raw_col_map"] = col_map
    st.session_state["cleaned_df"] = None
    st.session_state["cleaned_col_map"] = None
    st.session_state["cleaning_log"] = []
    st.session_state["cleaning_summary"] = None
    st.session_state["dataset_name"] = dataset_name
    st.session_state["is_synthetic"] = is_synthetic
    st.session_state["active_mode"] = "Raw Data"


def get_active_data() -> tuple[pd.DataFrame, dict[str, str | None], str]:
    """Return (active_df, active_col_map, mode_label) based on user selection."""
    mode = st.session_state.get("active_mode", "Cleaned Data")
    cleaned = st.session_state.get("cleaned_df")
    if mode == "Cleaned Data" and cleaned is not None:
        return cleaned, st.session_state["cleaned_col_map"], "Cleaned Data"
    return st.session_state["raw_df"], st.session_state["raw_col_map"], "Raw Data"


def render_sidebar_controls() -> None:
    """Render shared MediInsights branding, dataset switcher, and status summary in sidebar."""
    with st.sidebar:
        st.markdown(
            """
            <div class="mi-brand">
                <div class="mi-brand-title">MediInsights</div>
                <div class="mi-brand-sub">Healthcare Patient Analytics Platform</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        dataset_name = st.session_state.get("dataset_name", "synthetic_hospital_data.csv")
        is_synth = st.session_state.get("is_synthetic", True)
        badge_text = "SYNTHETIC DEMO" if is_synth else "UPLOADED DATA"
        st.markdown(
            f'<div class="mi-badge">{badge_text}</div><div style="font-size:0.82rem;color:#334155;margin-bottom:0.6rem;"><strong>File:</strong> {html.escape(dataset_name)}</div>',
            unsafe_allow_html=True,
        )

        has_cleaned = st.session_state.get("cleaned_df") is not None
        options = ["Cleaned Data", "Raw Data"] if has_cleaned else ["Raw Data"]
        current_mode = st.session_state.get("active_mode", options[0])
        if current_mode not in options:
            current_mode = options[0]

        selected_mode = st.radio(
            "Dataset Version for Analysis",
            options=options,
            index=options.index(current_mode),
            help="Toggle between your untouched raw dataset and the separate cleaned copy.",
        )
        st.session_state["active_mode"] = selected_mode

        active_df, _, _ = get_active_data()
        total_missing = int(active_df.isna().sum().sum())
        c1, c2 = st.columns(2)
        c1.metric("Rows", f"{len(active_df):,}")
        c2.metric("Missing", f"{total_missing:,}")

        st.divider()
        st.caption(
            "Analytical & educational use only. Does not provide medical diagnoses "
            "or treatment recommendations."
        )


def render_page_header(title: str, subtitle: str, badge: str = "") -> None:
    """Render a consistent enterprise header banner at the top of a page."""
    badge_html = f'<div class="mi-badge">{html.escape(badge)}</div>' if badge else ""
    st.markdown(
        f"""
        <div class="mi-page-header">
            {badge_html}
            <h2>{html.escape(title)}</h2>
            <p>{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str, value: str, subtext: str = "", accent: str = "#1565C0"
) -> None:
    """Render a clean styled HTML KPI card."""
    sub_html = f'<div class="mi-kpi-sub">{html.escape(subtext)}</div>' if subtext else ""
    st.markdown(
        f"""
        <div class="mi-kpi-card" style="border-top-color:{accent};">
            <div class="mi-kpi-label">{html.escape(label)}</div>
            <div class="mi-kpi-value">{html.escape(value)}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_insight_card(category: str, title: str, detail: str, metric: str = "") -> None:
    """Render a styled automated observation card with safe markdown emphasis support."""
    # Convert lightweight **bold** and `code` tokens cleanly after escaping HTML
    safe_detail = html.escape(detail)
    import re
    safe_detail = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", safe_detail)
    safe_detail = re.sub(r"`(.+?)`", r"<code>\1</code>", safe_detail)

    metric_html = f'<span class="mi-insight-metric">{html.escape(metric)}</span>' if metric else ""
    st.markdown(
        f"""
        <div class="mi-insight-card">
            <div class="mi-insight-meta">
                <span class="mi-insight-cat">{html.escape(category)}</span>
                {metric_html}
            </div>
            <div class="mi-insight-title">{html.escape(title)}</div>
            <div class="mi-insight-detail">{safe_detail}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

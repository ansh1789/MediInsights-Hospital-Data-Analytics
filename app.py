"""MediInsights — Hospital Patient Data Analytics & Visualization Platform.

Run locally with:
    streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from utils.analytics import calculate_dashboard_kpis
from utils.ui import get_active_data, render_kpi_card, setup_page

setup_page("Home", icon="🏥")

active_df, active_map, mode_label = get_active_data()
kpis = calculate_dashboard_kpis(active_df, active_map)

st.markdown(
    """
    <div class="mi-hero">
        <div class="mi-badge-hero">Healthcare Data Analytics Portfolio Platform</div>
        <h1>MediInsights</h1>
        <p>
            End-to-end hospital patient data analytics, non-destructive data cleaning,
            exploratory statistical analysis, SQL analytics (MySQL 8.0 &amp; instant demo mode),
            interactive Plotly/Seaborn visualizations, and automated PDF reporting.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Live snapshot KPIs computed directly from the active dataset
c1, c2, c3, c4 = st.columns(4)
with c1:
    render_kpi_card(
        "Active Records",
        f"{kpis['total_records']:,}",
        f"Source view: {mode_label}",
        accent="#0B3C6F",
    )
with c2:
    val = f"{kpis['unique_patients']:,}" if kpis["unique_patients"] is not None else "N/A"
    render_kpi_card("Unique Patients", val, "Distinct Patient IDs", accent="#1565C0")
with c3:
    val = f"{kpis['avg_age']:.1f} yrs" if kpis["avg_age"] is not None else "N/A"
    sub = f"Median: {kpis['median_age']:.1f} yrs" if kpis["median_age"] is not None else ""
    render_kpi_card("Average Patient Age", val, sub, accent="#0E8A96")
with c4:
    val = f"{kpis['num_conditions']:,}" if kpis["num_conditions"] is not None else "N/A"
    render_kpi_card("Medical Conditions", val, "Distinct recorded categories", accent="#4DA3FF")

st.markdown("### Explore Platform Modules")

r1c1, r1c2, r1c3 = st.columns(3)
with r1c1:
    st.markdown(
        """
        <div class="mi-feature-card">
            <h4>📊 Executive Dashboard</h4>
            <p>Dynamic KPIs, cross-filtered visualizations, admission trends, and automated observations.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.page_link("pages/1_Dashboard.py", label="Open Dashboard →", width="stretch")
with r1c2:
    st.markdown(
        """
        <div class="mi-feature-card">
            <h4>📁 Data Upload &amp; Overview</h4>
            <p>Upload CSV or Excel (.xlsx/.xls) files, inspect profiling stats, and map custom column names.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.page_link("pages/2_Data_Overview.py", label="Open Data Overview →", width="stretch")
with r1c3:
    st.markdown(
        """
        <div class="mi-feature-card">
            <h4>🧹 Data Cleaning Studio</h4>
            <p>Non-destructive deduplication, imputation, date parsing, validation checks, and outlier handling.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.page_link("pages/3_Data_Cleaning.py", label="Open Data Cleaning →", width="stretch")

st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

r2c1, r2c2, r2c3 = st.columns(3)
with r2c1:
    st.markdown(
        """
        <div class="mi-feature-card">
            <h4>🔬 Exploratory Data Analysis</h4>
            <p>Descriptive stats, quartiles, skewness, histograms, box plots, scatter plots, and correlation heatmaps.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.page_link("pages/4_Exploratory_Data_Analysis.py", label="Open EDA →", width="stretch")
with r2c2:
    st.markdown(
        """
        <div class="mi-feature-card">
            <h4>👥 Patient &amp; Admission Analytics</h4>
            <p>Age-group cohorts, gender patterns, monthly/yearly trends, seasonality, and admission urgency analysis.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.page_link("pages/5_Patient_Analytics.py", label="Open Patient Analytics →", width="stretch")
with r2c3:
    st.markdown(
        """
        <div class="mi-feature-card">
            <h4>🩺 Medical Conditions</h4>
            <p>Condition frequencies, shares, age/gender cross-tab heatmaps, and stay/billing breakdowns.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.page_link("pages/7_Medical_Conditions.py", label="Open Conditions →", width="stretch")

st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

r3c1, r3c2 = st.columns(2)
with r3c1:
    st.markdown(
        """
        <div class="mi-feature-card">
            <h4>🗄️ SQL Analytics (16 Interview Queries)</h4>
            <p>Normalized MySQL 8.0 schema with JOINs, LEFT JOIN, HAVING, subqueries, CASE WHEN, CTEs, date &amp; window functions — plus instant demo execution.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.page_link("pages/8_SQL_Analytics.py", label="Open SQL Analytics →", width="stretch")
with r3c2:
    st.markdown(
        """
        <div class="mi-feature-card">
            <h4>📄 Reports &amp; Exports</h4>
            <p>Download cleaned CSV datasets, statistical summaries, high-DPI charts, and formatted executive PDF reports.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.page_link("pages/9_Reports.py", label="Open Reports →", width="stretch")

st.markdown(
    """
    <div class="mi-note-box">
        <strong>Synthetic Data Notice &amp; Scope:</strong> MediInsights ships with 1,235 <strong>100% fictional / synthetic</strong>
        hospital patient records (including 35 intentional duplicates and controlled missing/invalid values) so every analytics
        and data-cleaning feature works out of the box. You can upload your own CSV or Excel dataset at any time on the
        <em>Data Overview</em> page. This platform is strictly for educational and analytical purposes and does not provide
        medical diagnoses or treatment recommendations.
    </div>
    """,
    unsafe_allow_html=True,
)

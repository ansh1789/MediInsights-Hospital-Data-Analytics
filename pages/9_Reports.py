"""Page 9: Export datasets, statistical summaries, charts, and executive PDF reports."""

from __future__ import annotations

import streamlit as st

from utils.analytics import (
    analyze_admissions,
    analyze_medical_conditions,
    calculate_all_numeric_stats,
    calculate_correlation_matrix,
)
from utils.report_generator import (
    generate_pdf_report_bytes,
    generate_summary_json_bytes,
    generate_summary_text,
)
from utils.ui import get_active_data, render_page_header, setup_page
from utils.visualizations import (
    fig_to_png_bytes,
    mpl_admission_trend,
    mpl_condition_bar,
    mpl_correlation_heatmap,
)

setup_page("Reports", icon="📄")

df, col_map, mode_label = get_active_data()
dataset_name = st.session_state.get("dataset_name", "synthetic_hospital_data.csv")
is_synthetic = st.session_state.get("is_synthetic", True)
cleaning_log = st.session_state.get("cleaning_log") or []

render_page_header(
    "Reports & Data Exports",
    f"Download cleaned datasets, statistical summaries, publication-ready charts, and formatted executive PDF reports ({mode_label}).",
    badge="Reporting & Exports",
)

# --- Executive PDF Report ---
st.subheader("1. Executive PDF Report")
st.markdown(
    "Generates a multi-page PDF containing dataset metadata, KPI cards, data cleaning log, "
    "automated observations, numeric summary table, embedded charts, and analytical disclaimers."
)

if st.button("Generate Executive PDF Report", type="primary"):
    with st.spinner("Rendering PDF report with embedded charts..."):
        try:
            pdf_bytes = generate_pdf_report_bytes(
                df=df,
                col_map=col_map,
                dataset_name=dataset_name,
                mode_label=mode_label,
                cleaning_log=cleaning_log,
                is_synthetic=is_synthetic,
            )
            st.session_state["generated_pdf_bytes"] = pdf_bytes
            st.success(f"PDF report ready ({len(pdf_bytes) / 1024:.1f} KB). Click Download below.")
        except Exception as exc:
            st.error(f"PDF generation failed: {exc}")

if st.session_state.get("generated_pdf_bytes"):
    st.download_button(
        "Download MediInsights PDF Report",
        data=st.session_state["generated_pdf_bytes"],
        file_name="MediInsights_Analytics_Report.pdf",
        mime="application/pdf",
        width="stretch",
    )

st.divider()

# --- Structured Data & Summary Downloads ---
st.subheader("2. Datasets & Analytical Summaries")
d1, d2, d3, d4 = st.columns(4)

with d1:
    cleaned_df = st.session_state.get("cleaned_df")
    target_export = cleaned_df if cleaned_df is not None else df
    st.download_button(
        "Download Dataset (CSV)",
        data=target_export.to_csv(index=False).encode("utf-8"),
        file_name="mediinsights_cleaned_data.csv",
        mime="text/csv",
        width="stretch",
    )

with d2:
    stats_df = calculate_all_numeric_stats(df)
    st.download_button(
        "Statistical Summary (CSV)",
        data=stats_df.to_csv(index=False).encode("utf-8"),
        file_name="mediinsights_numeric_stats.csv",
        mime="text/csv",
        width="stretch",
    )

with d3:
    summary_txt = generate_summary_text(df, col_map, dataset_name, mode_label, cleaning_log)
    st.download_button(
        "Executive Summary (MD)",
        data=summary_txt.encode("utf-8"),
        file_name="mediinsights_summary.md",
        mime="text/markdown",
        width="stretch",
    )

with d4:
    summary_json = generate_summary_json_bytes(df, col_map, dataset_name, mode_label, cleaning_log)
    st.download_button(
        "Full Summary (JSON)",
        data=summary_json,
        file_name="mediinsights_summary.json",
        mime="application/json",
        width="stretch",
    )

with st.expander("Preview Markdown Executive Summary"):
    st.markdown(summary_txt)

st.divider()

# --- Individual Chart Downloads ---
st.subheader("3. Download High-DPI Charts (PNG)")
adm = analyze_admissions(df, col_map)
cond = analyze_medical_conditions(df, col_map)
corr = calculate_correlation_matrix(df)

cc1, cc2, cc3 = st.columns(3)
with cc1:
    if not cond["condition_df"].empty:
        fig_c = mpl_condition_bar(cond["condition_df"], top_n=10)
        png_c = fig_to_png_bytes(fig_c, close_after=True)
        st.image(png_c, caption="Top Medical Conditions")
        st.download_button(
            "Download PNG",
            data=png_c,
            file_name="medical_conditions_chart.png",
            mime="image/png",
            key="dl_cond_png",
            width="stretch",
        )
with cc2:
    if not adm["monthly_trend"].empty:
        fig_a = mpl_admission_trend(adm["monthly_trend"])
        png_a = fig_to_png_bytes(fig_a, close_after=True)
        st.image(png_a, caption="Monthly Admission Trend")
        st.download_button(
            "Download PNG",
            data=png_a,
            file_name="monthly_admissions_chart.png",
            mime="image/png",
            key="dl_adm_png",
            width="stretch",
        )
with cc3:
    if not corr.empty and corr.shape[0] >= 2:
        fig_h = mpl_correlation_heatmap(corr)
        png_h = fig_to_png_bytes(fig_h, close_after=True)
        st.image(png_h, caption="Correlation Heatmap")
        st.download_button(
            "Download PNG",
            data=png_h,
            file_name="correlation_heatmap.png",
            mime="image/png",
            key="dl_corr_png",
            width="stretch",
        )

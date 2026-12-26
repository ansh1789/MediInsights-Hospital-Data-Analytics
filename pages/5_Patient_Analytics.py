"""Page 5: Patient Demographics Analytics."""

from __future__ import annotations

import streamlit as st

from utils.analytics import analyze_patient_demographics, assign_age_groups, calculate_dashboard_kpis
from utils.data_loader import resolve_column
from utils.ui import get_active_data, render_kpi_card, render_page_header, setup_page
from utils.visualizations import (
    plot_age_group_bar,
    plot_age_histogram,
    plot_box_plotly,
    plot_categorical_bar,
    plot_gender_distribution,
    plot_heatmap_matrix,
)

setup_page("Patient Analytics", icon="👥")

df, col_map, mode_label = get_active_data()
demo = analyze_patient_demographics(df, col_map)
kpis = calculate_dashboard_kpis(df, col_map)

render_page_header(
    "Patient Demographics Analysis",
    f"Age cohorts, gender distribution, and demographic comparisons computed only from available fields ({mode_label}).",
    badge="Demographics",
)

# KPI strip
k1, k2, k3, k4 = st.columns(4)
with k1:
    val = f"{kpis['unique_patients']:,}" if kpis["unique_patients"] is not None else "N/A"
    render_kpi_card("Unique Patients", val, f"Out of {kpis['total_records']:,} records", "#0B3C6F")
with k2:
    val = f"{demo['age_stats']['mean']:.1f} yrs" if demo["age_stats"] and demo["age_stats"]["mean"] is not None else "N/A"
    render_kpi_card("Average Patient Age", val, "Valid ages 1–120", "#1565C0")
with k3:
    val = f"{demo['age_stats']['median']:.1f} yrs" if demo["age_stats"] and demo["age_stats"]["median"] is not None else "N/A"
    render_kpi_card("Median Patient Age", val, "50th percentile", "#0E8A96")
with k4:
    if not demo["age_group_df"].empty:
        top_ag = demo["age_group_df"].sort_values("Count", ascending=False).iloc[0]
        render_kpi_card("Largest Age Group", str(top_ag["Age Group"]).split(" (")[0], f"{top_ag['Percentage (%)']:.1f}% share", "#4DA3FF")
    else:
        render_kpi_card("Largest Age Group", "N/A", "Map an Age column", "#4DA3FF")

age_col = resolve_column(df, col_map, "age")
gender_col = resolve_column(df, col_map, "gender")

c1, c2 = st.columns(2)
with c1:
    if not demo["gender_df"].empty:
        st.plotly_chart(plot_gender_distribution(demo["gender_df"]), width="stretch")
        st.dataframe(demo["gender_df"], width="stretch", hide_index=True)
    else:
        st.info("No Gender column is mapped. Unavailable demographic fields are never inferred.")

with c2:
    if not demo["age_group_df"].empty:
        st.plotly_chart(plot_age_group_bar(demo["age_group_df"]), width="stretch")
        st.dataframe(demo["age_group_df"], width="stretch", hide_index=True)
    else:
        st.info("No Age column is mapped for age-group classification.")

if age_col:
    st.plotly_chart(plot_age_histogram(df, age_col, "Detailed Patient Age Distribution"), width="stretch")

if not demo["age_by_gender_df"].empty:
    st.subheader("Demographic Comparison: Age by Gender")
    g1, g2 = st.columns([1.0, 1.2])
    with g1:
        st.dataframe(demo["age_by_gender_df"], width="stretch", hide_index=True)
    with g2:
        st.plotly_chart(plot_box_plotly(df, age_col, gender_col, "Age Distribution by Gender"), width="stretch")

if not demo["age_group_gender_ct"].empty:
    st.plotly_chart(
        plot_heatmap_matrix(
            demo["age_group_gender_ct"],
            "Age Group × Gender Cross-Tabulation",
            x_title="Gender",
            y_title="Age Group",
        ),
        width="stretch",
    )

if not demo["insurance_df"].empty:
    st.subheader("Insurance Coverage Distribution (Synthetic / Reported)")
    st.plotly_chart(
        plot_categorical_bar(demo["insurance_df"], "Records by Insurance Provider", horizontal=True),
        width="stretch",
    )

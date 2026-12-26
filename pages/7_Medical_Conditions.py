"""Page 7: Medical Conditions Distribution & Cohort Comparisons."""

from __future__ import annotations

import streamlit as st

from utils.analytics import analyze_medical_conditions
from utils.ui import get_active_data, render_kpi_card, render_page_header, setup_page
from utils.visualizations import plot_condition_bar, plot_condition_pie, plot_heatmap_matrix

setup_page("Medical Conditions", icon="🩺")

df, col_map, mode_label = get_active_data()
cond = analyze_medical_conditions(df, col_map)

render_page_header(
    "Medical Conditions Analysis",
    f"Recorded condition frequencies, shares, and demographic cross-tabulations ({mode_label}). Educational analytics only — no diagnoses or predictions.",
    badge="Condition Profiles",
)

if not cond["has_condition"] or cond["condition_df"].empty:
    st.info("Map a **Medical Condition** column on Data Overview to explore condition analytics.")
    st.stop()

top_row = cond["condition_df"].iloc[0]
k1, k2, k3 = st.columns(3)
with k1:
    render_kpi_card("Recorded Conditions", f"{len(cond['condition_df']):,}", "Distinct condition labels", "#0B3C6F")
with k2:
    render_kpi_card("Most Frequent Condition", str(top_row["Category"]), f"{int(top_row['Count']):,} records", "#1565C0")
with k3:
    render_kpi_card("Top Condition Share", f"{top_row['Percentage (%)']:.1f}%", "Of recorded condition entries", "#0E8A96")

c1, c2 = st.columns([1.25, 1.0])
with c1:
    st.plotly_chart(plot_condition_bar(cond["condition_df"], top_n=12), width="stretch")
with c2:
    st.plotly_chart(plot_condition_pie(cond["condition_df"], top_n=7), width="stretch")

st.subheader("Condition Frequency & Utilization Table")
if not cond["condition_metrics_df"].empty:
    st.dataframe(cond["condition_metrics_df"], width="stretch", hide_index=True)
else:
    st.dataframe(cond["condition_df"], width="stretch", hide_index=True)

if not cond["cond_age_ct"].empty:
    st.subheader("Medical Condition × Age Group Comparison")
    st.plotly_chart(
        plot_heatmap_matrix(
            cond["cond_age_ct"],
            "Condition Counts Across Age Groups",
            x_title="Age Group",
            y_title="Medical Condition",
        ),
        width="stretch",
    )

if not cond["cond_gender_ct"].empty or not cond["cond_type_ct"].empty:
    g1, g2 = st.columns(2)
    with g1:
        if not cond["cond_gender_ct"].empty:
            st.plotly_chart(
                plot_heatmap_matrix(
                    cond["cond_gender_ct"],
                    "Condition × Gender Distribution",
                    x_title="Gender",
                    y_title="Medical Condition",
                ),
                width="stretch",
            )
    with g2:
        if not cond["cond_type_ct"].empty:
            st.plotly_chart(
                plot_heatmap_matrix(
                    cond["cond_type_ct"],
                    "Condition × Admission Type",
                    x_title="Admission Type",
                    y_title="Medical Condition",
                ),
                width="stretch",
            )

st.caption(
    "Disclaimer: Condition frequencies describe recorded historical or synthetic counts only. "
    "MediInsights does not make medical predictions, diagnoses, or clinical treatment recommendations."
)

"""Page 1: Main interactive executive healthcare analytics dashboard."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from utils.analytics import (
    AGE_GROUP_ORDER,
    analyze_admissions,
    analyze_medical_conditions,
    analyze_patient_demographics,
    apply_dashboard_filters,
    calculate_dashboard_kpis,
)
from utils.data_cleaning import parse_mixed_dates
from utils.data_loader import resolve_column
from utils.insights import generate_automated_insights
from utils.ui import (
    get_active_data,
    render_insight_card,
    render_kpi_card,
    render_page_header,
    setup_page,
)
from utils.visualizations import (
    plot_admission_trend,
    plot_age_group_bar,
    plot_age_histogram,
    plot_categorical_bar,
    plot_condition_bar,
    plot_gender_distribution,
)

setup_page("Dashboard", icon="📊")

df, col_map, mode_label = get_active_data()

render_page_header(
    "Hospital Analytics Dashboard",
    f"Dynamic KPIs, demographics, admissions, and condition insights calculated from your active dataset ({mode_label}).",
    badge="Interactive Overview",
)

# --- Interactive Filters ---
with st.expander("Filter Dashboard Data", expanded=True):
    f1, f2, f3, f4 = st.columns(4)

    gender_col = resolve_column(df, col_map, "gender")
    age_col = resolve_column(df, col_map, "age")
    cond_col = resolve_column(df, col_map, "medical_condition")
    adm_date_col = resolve_column(df, col_map, "admission_date")

    selected_genders: list[str] | None = None
    if gender_col:
        opts = sorted(df[gender_col].dropna().astype(str).unique().tolist())
        selected_genders = f1.multiselect("Gender", options=opts, default=[])

    selected_age_groups: list[str] | None = None
    if age_col:
        selected_age_groups = f2.multiselect("Age Group", options=AGE_GROUP_ORDER, default=[])

    selected_conditions: list[str] | None = None
    if cond_col:
        opts = sorted(df[cond_col].dropna().astype(str).unique().tolist())
        selected_conditions = f3.multiselect("Medical Condition", options=opts, default=[])

    date_range = None
    if adm_date_col:
        parsed_dates = parse_mixed_dates(df[adm_date_col]).dropna()
        if not parsed_dates.empty:
            min_d = parsed_dates.min().date()
            max_d = parsed_dates.max().date()
            picked = f4.date_input("Admission Date Range", value=(min_d, max_d), min_value=min_d, max_value=max_d)
            if isinstance(picked, (tuple, list)) and len(picked) == 2:
                date_range = (picked[0], picked[1])

    # Optional extra categorical filter
    extra_filters: dict[str, list[str]] = {}
    adm_type_col = resolve_column(df, col_map, "admission_type")
    dept_col = resolve_column(df, col_map, "department")
    extra_cols = [c for c in (adm_type_col, dept_col) if c]
    if extra_cols:
        ec = st.columns(len(extra_cols))
        for idx, col in enumerate(extra_cols):
            opts = sorted(df[col].dropna().astype(str).unique().tolist())
            chosen = ec[idx].multiselect(col.replace("_", " "), options=opts, default=[])
            if chosen:
                extra_filters[col] = chosen

filtered_df = apply_dashboard_filters(
    df,
    col_map,
    genders=selected_genders,
    age_groups=selected_age_groups,
    conditions=selected_conditions,
    date_range=date_range,
    extra_filters=extra_filters,
)

if filtered_df.empty:
    st.warning("No records match the currently selected filters. Clear one or more filters to view insights.")
    st.stop()

st.caption(f"Showing **{len(filtered_df):,}** of **{len(df):,}** total records after active filters.")

# --- Dynamic KPI Strip ---
kpis = calculate_dashboard_kpis(filtered_df, col_map)

k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card("Total Patient Records", f"{kpis['total_records']:,}", "Filtered records", "#0B3C6F")
with k2:
    val = f"{kpis['unique_patients']:,}" if kpis["unique_patients"] is not None else "N/A"
    render_kpi_card("Unique Patients", val, "Distinct Patient IDs", "#1565C0")
with k3:
    render_kpi_card("Total Admissions", f"{kpis['total_admissions']:,}", "Admission records", "#0E8A96")
with k4:
    val = f"{kpis['avg_age']:.1f} yrs" if kpis["avg_age"] is not None else "N/A"
    sub = f"Median: {kpis['median_age']:.1f} yrs" if kpis["median_age"] is not None else ""
    render_kpi_card("Average Patient Age", val, sub, "#4DA3FF")

k5, k6, k7, k8 = st.columns(4)
with k5:
    val = f"{kpis['male_count']:,}" if kpis["male_count"] is not None else "N/A"
    render_kpi_card("Male Patients", val, "Recorded Male entries", "#1E40AF")
with k6:
    val = f"{kpis['female_count']:,}" if kpis["female_count"] is not None else "N/A"
    render_kpi_card("Female Patients", val, "Recorded Female entries", "#0284C7")
with k7:
    val = f"{kpis['num_conditions']:,}" if kpis["num_conditions"] is not None else "N/A"
    render_kpi_card("Medical Conditions", val, "Unique conditions recorded", "#0B3C6F")
with k8:
    val = f"{kpis['avg_los']:.1f} days" if kpis["avg_los"] is not None else "N/A"
    sub = f"30d Readmission: {kpis['readmission_rate']:.1f}%" if kpis["readmission_rate"] is not None else ""
    render_kpi_card("Avg Length of Stay", val, sub, "#0E8A96")

# --- Core Charts ---
demo = analyze_patient_demographics(filtered_df, col_map)
adm = analyze_admissions(filtered_df, col_map)
cond = analyze_medical_conditions(filtered_df, col_map)

c_left, c_right = st.columns(2)
with c_left:
    if not demo["gender_df"].empty:
        st.plotly_chart(plot_gender_distribution(demo["gender_df"]), width="stretch")
    else:
        st.info("Map a Gender column on Data Overview to display gender distribution.")

with c_right:
    if age_col:
        st.plotly_chart(plot_age_histogram(filtered_df, age_col), width="stretch")
    else:
        st.info("Map an Age column on Data Overview to display age distribution.")

c_left2, c_right2 = st.columns(2)
with c_left2:
    if not demo["age_group_df"].empty:
        st.plotly_chart(plot_age_group_bar(demo["age_group_df"]), width="stretch")
    else:
        st.info("Age group breakdown requires a mapped Age column.")

with c_right2:
    if not cond["condition_df"].empty:
        st.plotly_chart(plot_condition_bar(cond["condition_df"], top_n=10), width="stretch")
    else:
        st.info("Map a Medical Condition column to view condition frequencies.")

if not adm["monthly_trend"].empty:
    st.plotly_chart(plot_admission_trend(adm["monthly_trend"]), width="stretch")

if not adm["department_df"].empty:
    st.plotly_chart(
        plot_categorical_bar(
            adm["department_df"],
            "Admissions by Hospital Department",
            x_col="Category",
            y_col="Count",
            horizontal=True,
        ),
        width="stretch",
    )

# --- Automated Insights Snapshot ---
st.markdown("### Automated Data Insights")
insights = generate_automated_insights(filtered_df, col_map)
ic1, ic2 = st.columns(2)
for idx, item in enumerate(insights["observations"][:6]):
    target_col = ic1 if idx % 2 == 0 else ic2
    with target_col:
        render_insight_card(item["category"], item["title"], item["detail"], item["metric"])

with st.expander("View Analytical Considerations & Limitations"):
    for note in insights["considerations"]:
        st.markdown(f"- **{note['title']}** ({note['category']}): {note['detail']}")

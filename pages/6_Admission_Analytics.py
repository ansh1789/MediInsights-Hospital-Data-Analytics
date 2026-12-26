"""Page 6: Hospital Admission Trends & Operational Patterns."""

from __future__ import annotations

import streamlit as st

from utils.analytics import analyze_admissions
from utils.ui import get_active_data, render_kpi_card, render_page_header, setup_page
from utils.visualizations import plot_admission_trend, plot_categorical_bar

setup_page("Admission Analytics", icon="📅")

df, col_map, mode_label = get_active_data()
adm = analyze_admissions(df, col_map)

render_page_header(
    "Hospital Admission Analytics",
    f"Temporal trends, day-of-week & monthly seasonality, admission urgency types, and department caseloads ({mode_label}).",
    badge="Time Series & Operations",
)

k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card("Total Admission Records", f"{adm['total_records']:,}", "Active dataset rows", "#0B3C6F")
with k2:
    render_kpi_card(
        "Valid Dated Records",
        f"{adm['valid_date_count']:,}",
        f"{adm['missing_or_invalid_dates']:,} missing/invalid date(s)",
        "#1565C0",
    )
with k3:
    if not adm["monthly_trend"].empty:
        peak = adm["monthly_trend"].sort_values("Admissions", ascending=False).iloc[0]
        render_kpi_card("Peak Month", str(peak["Month"]), f"{int(peak['Admissions']):,} admissions", "#0E8A96")
    else:
        render_kpi_card("Peak Month", "N/A", "Map Admission Date", "#0E8A96")
with k4:
    if not adm["admission_type_df"].empty:
        top_t = adm["admission_type_df"].iloc[0]
        render_kpi_card("Top Admission Type", str(top_t["Category"]), f"{top_t['Percentage (%)']:.1f}% share", "#4DA3FF")
    else:
        render_kpi_card("Top Admission Type", "N/A", "Map Admission Type", "#4DA3FF")

if adm["has_dates"] and not adm["monthly_trend"].empty:
    if adm["missing_or_invalid_dates"] > 0:
        st.warning(
            f"{adm['missing_or_invalid_dates']:,} record(s) had missing or unparseable admission dates "
            "and were safely excluded from time-series charts."
        )

    st.plotly_chart(plot_admission_trend(adm["monthly_trend"], "Monthly Admission Volume Trend"), width="stretch")

    t1, t2 = st.columns(2)
    with t1:
        st.plotly_chart(
            plot_categorical_bar(
                adm["yearly_trend"], "Yearly Admission Totals", x_col="Year", y_col="Admissions", color="#0B3C6F"
            ),
            width="stretch",
        )
    with t2:
        st.plotly_chart(
            plot_categorical_bar(
                adm["dow_df"], "Admissions by Day of Week", x_col="Day", y_col="Admissions", color="#0E8A96"
            ),
            width="stretch",
        )

    st.plotly_chart(
        plot_categorical_bar(
            adm["month_seasonality"],
            "Seasonality: Admissions Aggregated by Calendar Month",
            x_col="Month",
            y_col="Admissions",
            color="#1565C0",
        ),
        width="stretch",
    )
else:
    st.info("Map an **Admission Date** column on Data Overview to display monthly, yearly, and day-of-week admission trends.")

st.divider()
c1, c2 = st.columns(2)
with c1:
    if not adm["admission_type_df"].empty:
        st.plotly_chart(
            plot_categorical_bar(adm["admission_type_df"], "Admission Type Distribution", color="#1565C0"),
            width="stretch",
        )
    else:
        st.info("No Admission Type column is mapped.")

with c2:
    if not adm["department_df"].empty:
        st.plotly_chart(
            plot_categorical_bar(
                adm["department_df"], "Admissions by Hospital Department", horizontal=True, color="#0B3C6F"
            ),
            width="stretch",
        )
    else:
        st.info("No Hospital Department column is mapped.")

if not adm["los_by_type"].empty:
    st.subheader("Stay Duration & Billing Summary by Admission Type")
    st.dataframe(adm["los_by_type"], width="stretch", hide_index=True)

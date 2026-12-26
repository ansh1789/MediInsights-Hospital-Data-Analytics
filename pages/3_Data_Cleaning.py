"""Page 3: Non-destructive data cleaning, validation, and before-vs-after audit."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from utils.data_cleaning import (
    clean_dataset,
    compare_datasets,
    detect_duplicates,
    detect_inconsistent_categories,
    detect_invalid_values,
    detect_missing_values,
    detect_outliers_iqr,
    validate_dataset,
)
from utils.ui import render_kpi_card, render_page_header, setup_page
from utils.visualizations import plot_missing_values_bar

setup_page("Data Cleaning", icon="🧹")

render_page_header(
    "Data Cleaning & Preprocessing Studio",
    "Audit data quality issues and apply a configurable, non-destructive cleaning pipeline. Your original raw dataset is never overwritten.",
    badge="Pandas & NumPy Pipeline",
)

raw_df = st.session_state["raw_df"]
raw_map = st.session_state["raw_col_map"]

# --- Audit Tabs on Raw Data ---
st.subheader("1. Raw Data Quality Audit")
t_val, t_miss, t_dup, t_cat, t_inv = st.tabs(
    ["Validation Checks", "Missing Values", "Duplicates", "Category Consistency", "Invalid & Outliers"]
)

with t_val:
    val_df = validate_dataset(raw_df, raw_map)
    st.dataframe(val_df, width="stretch", hide_index=True)

with t_miss:
    miss_df = detect_missing_values(raw_df)
    mc1, mc2 = st.columns([1.05, 1.2])
    with mc1:
        st.dataframe(miss_df, width="stretch", hide_index=True)
    with mc2:
        st.plotly_chart(plot_missing_values_bar(miss_df, "Raw Dataset Missing Values (%)"), width="stretch")

with t_dup:
    dup_info = detect_duplicates(raw_df)
    st.metric("Exact Duplicate Rows Found", f"{dup_info['duplicate_count']:,}", f"{dup_info['duplicate_pct']:.2f}% of raw rows")
    if dup_info["duplicate_count"] > 0:
        st.caption("Showing sample duplicate groups (original + copies):")
        st.dataframe(dup_info["sample_duplicates"], width="stretch", height=280)
    else:
        st.success("No exact duplicate rows detected in the raw dataset.")

with t_cat:
    inconsistent = detect_inconsistent_categories(raw_df, raw_map)
    if inconsistent:
        st.warning(f"Found casing, whitespace, or abbreviation inconsistencies in {len(inconsistent)} column(s):")
        st.dataframe(pd.DataFrame(inconsistent), width="stretch", hide_index=True)
    else:
        st.success("All categorical columns look consistently formatted.")

with t_inv:
    invalid = detect_invalid_values(raw_df, raw_map)
    if invalid:
        st.markdown("**Domain Validation Findings**")
        inv_table = pd.DataFrame(
            [{"Check": k.replace("_", " ").title(), "Invalid Records": v} for k, v in invalid.items()]
        )
        st.dataframe(inv_table, width="stretch", hide_index=True)

    num_cols = [c for c in raw_df.columns if pd.api.types.is_numeric_dtype(raw_df[c])]
    if num_cols:
        st.markdown("**IQR Outlier Detection (1.5 × IQR Fence)**")
        out_rows = []
        for col in num_cols:
            info = detect_outliers_iqr(raw_df[col])
            out_rows.append(
                {
                    "Column": col,
                    "Outlier Count": info["count"],
                    "Outlier (%)": info["pct"],
                    "Lower Fence": info["lower_bound"],
                    "Upper Fence": info["upper_bound"],
                }
            )
        st.dataframe(pd.DataFrame(out_rows), width="stretch", hide_index=True)

# --- Interactive Cleaning Pipeline ---
st.divider()
st.subheader("2. Configure & Run Cleaning Pipeline")

num_cols_raw = [c for c in raw_df.columns if pd.api.types.is_numeric_dtype(raw_df[c])]

with st.form("cleaning_options_form"):
    oc1, oc2, oc3 = st.columns(3)
    with oc1:
        remove_duplicates = st.checkbox("Remove exact duplicate rows", value=True)
        standardize_categories = st.checkbox("Standardize categorical text (casing/spaces/M-F)", value=True)
        standardize_columns = st.checkbox("Standardize column names to snake_case", value=False)
        convert_dates = st.checkbox("Parse mixed date formats safely", value=True)
    with oc2:
        convert_numeric = st.checkbox("Convert mapped numeric fields", value=True)
        recalculate_los = st.checkbox("Recalculate missing Length of Stay from dates", value=True)
        drop_invalid_dates = st.checkbox("Drop rows missing valid Admission Date", value=True)
        invalid_strategy = st.selectbox(
            "Invalid value handling",
            options=["set_to_null", "drop_rows", "none"],
            format_func=lambda x: {
                "set_to_null": "Replace invalid values with NaN/NaT",
                "drop_rows": "Drop rows containing invalid values",
                "none": "Leave untouched",
            }[x],
        )
    with oc3:
        num_missing = st.selectbox(
            "Numeric missing value strategy",
            options=["median", "mean", "zero", "drop_rows", "none"],
        )
        cat_missing = st.selectbox(
            "Categorical missing value strategy",
            options=["unknown", "mode", "drop_rows", "none"],
        )
        outlier_strategy = st.selectbox(
            "IQR outlier handling",
            options=["none", "cap", "drop_rows"],
            format_func=lambda x: {
                "none": "Keep outliers (detect only)",
                "cap": "Winsorize / cap at IQR fences",
                "drop_rows": "Remove outlier rows",
            }[x],
        )
        outlier_cols = st.multiselect("Columns for outlier handling", options=num_cols_raw, default=[])

    run_clean = st.form_submit_button("Run Cleaning Pipeline (Create Cleaned Copy)", type="primary")

if run_clean:
    cleaned_df, log, summary = clean_dataset(
        raw_df,
        options={
            "remove_duplicates": remove_duplicates,
            "standardize_columns": standardize_columns,
            "standardize_categories": standardize_categories,
            "convert_dates": convert_dates,
            "convert_numeric": convert_numeric,
            "invalid_value_strategy": invalid_strategy,
            "drop_invalid_dates": drop_invalid_dates,
            "numeric_missing_strategy": num_missing,
            "categorical_missing_strategy": cat_missing,
            "recalculate_los": recalculate_los,
            "outlier_strategy": outlier_strategy,
            "outlier_columns": outlier_cols,
        },
        col_map=raw_map,
    )
    st.session_state["cleaned_df"] = cleaned_df
    st.session_state["cleaned_col_map"] = summary["column_map"]
    st.session_state["cleaning_log"] = log
    st.session_state["cleaning_summary"] = summary
    st.session_state["active_mode"] = "Cleaned Data"
    st.success("Cleaning complete! Raw data remains untouched; active workspace switched to Cleaned Data.")
    st.rerun()

# --- Before vs After Results ---
cleaned_df = st.session_state.get("cleaned_df")
if cleaned_df is not None:
    st.divider()
    st.subheader("3. Before vs. After Cleaning Summary")
    summary = st.session_state.get("cleaning_summary") or {}
    comparison = compare_datasets(raw_df, cleaned_df)

    b1, b2, b3, b4 = st.columns(4)
    with b1:
        render_kpi_card("Rows (After)", f"{len(cleaned_df):,}", f"From {len(raw_df):,} raw rows", "#0B3C6F")
    with b2:
        miss_after = int(cleaned_df.isna().sum().sum())
        miss_before = int(raw_df.isna().sum().sum())
        render_kpi_card("Missing Cells (After)", f"{miss_after:,}", f"Down from {miss_before:,}", "#0E8A96")
    with b3:
        dup_after = int(cleaned_df.duplicated().sum())
        dup_before = int(raw_df.duplicated().sum())
        render_kpi_card("Duplicates (After)", f"{dup_after:,}", f"Down from {dup_before:,}", "#1565C0")
    with b4:
        completeness = 100.0 - (miss_after / max(1, cleaned_df.shape[0] * cleaned_df.shape[1]) * 100)
        render_kpi_card("Completeness", f"{completeness:.1f}%", "Cleaned dataset fill rate", "#4DA3FF")

    st.dataframe(comparison, width="stretch", hide_index=True)

    log = st.session_state.get("cleaning_log") or []
    if log:
        st.markdown("**Cleaning Change Log**")
        for step in log:
            st.markdown(f"- {step}")

    csv_bytes = cleaned_df.to_csv(index=False).encode("utf-8")
    dl1, dl2 = st.columns([1, 2])
    with dl1:
        st.download_button(
            "Download Cleaned Dataset (CSV)",
            data=csv_bytes,
            file_name="mediinsights_cleaned_data.csv",
            mime="text/csv",
            type="primary",
            width="stretch",
        )
    with st.expander("Preview Cleaned Dataset"):
        st.dataframe(cleaned_df.head(40), width="stretch")
else:
    st.info("Configure options above and click **Run Cleaning Pipeline** to create a cleaned copy of your uploaded dataset.")

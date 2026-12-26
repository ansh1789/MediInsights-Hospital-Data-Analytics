"""Page 2: CSV / Excel data upload, dataset profiling, and flexible column mapping."""

from __future__ import annotations

import streamlit as st

from utils.data_cleaning import clean_dataset
from utils.data_loader import (
    CANONICAL_FIELDS,
    get_dataset_profile,
    list_excel_sheets,
    load_default_dataset,
    load_uploaded_file,
)
from utils.ui import (
    get_active_data,
    render_kpi_card,
    render_page_header,
    set_uploaded_dataset,
    setup_page,
)

setup_page("Data Overview", icon="📁")

render_page_header(
    "Data Upload & Overview",
    "Upload CSV or Excel datasets, inspect structural metadata, and map custom column names to MediInsights fields.",
    badge="Ingestion & Profiling",
)

# --- Dataset Source Selection ---
st.subheader("1. Select or Upload Dataset")
source_choice = st.radio(
    "Choose data source",
    options=["Use Active Dataset", "Upload CSV / Excel File", "Reload Default Synthetic Dataset"],
    horizontal=True,
)

if source_choice == "Upload CSV / Excel File":
    uploaded = st.file_uploader(
        "Upload a hospital dataset (.csv, .xlsx, .xls)",
        type=["csv", "xlsx", "xls"],
        help="Your raw file is preserved untouched inside this session. Maximum size: 50 MB.",
    )
    if uploaded is not None:
        selected_sheet: str | int = 0
        if uploaded.name.lower().endswith((".xlsx", ".xls")):
            try:
                sheets = list_excel_sheets(uploaded)
                if len(sheets) > 1:
                    selected_sheet = st.selectbox("Select Excel Sheet", options=sheets)
                else:
                    selected_sheet = sheets[0]
            except ValueError as err:
                st.error(str(err))
                st.stop()

        if st.button("Load Uploaded Dataset", type="primary"):
            try:
                new_df = load_uploaded_file(uploaded, filename=uploaded.name, sheet_name=selected_sheet)
                set_uploaded_dataset(new_df, dataset_name=uploaded.name, is_synthetic=False)
                st.success(
                    f"Loaded **{uploaded.name}** ({len(new_df):,} rows × {new_df.shape[1]} columns). "
                    "Review column mapping below, then visit Data Cleaning to preprocess it."
                )
                st.rerun()
            except ValueError as err:
                st.error(f"Could not load file: {err}")

elif source_choice == "Reload Default Synthetic Dataset":
    if st.button("Reset to Bundled Synthetic Dataset", type="primary"):
        raw = load_default_dataset()
        set_uploaded_dataset(raw, dataset_name="synthetic_hospital_data.csv", is_synthetic=True)
        # Re-run default clean copy so immediate demo stays ready
        cleaned, log, summary = clean_dataset(raw, col_map=st.session_state["raw_col_map"])
        st.session_state["cleaned_df"] = cleaned
        st.session_state["cleaned_col_map"] = summary["column_map"]
        st.session_state["cleaning_log"] = log
        st.session_state["cleaning_summary"] = summary
        st.session_state["active_mode"] = "Cleaned Data"
        st.success("Default synthetic hospital dataset reloaded (1,235 raw / 1,200 deduplicated rows).")
        st.rerun()

# --- Profiling Snapshot ---
df, col_map, mode_label = get_active_data()
profile = get_dataset_profile(df)

st.subheader(f"2. Dataset Profile ({mode_label})")
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    render_kpi_card("Rows", f"{profile['rows']:,}", f"Shape: {profile['shape']}", "#0B3C6F")
with c2:
    render_kpi_card("Columns", f"{profile['columns']:,}", f"{len(profile['numeric_columns'])} numeric", "#1565C0")
with c3:
    render_kpi_card("Missing Cells", f"{profile['total_missing']:,}", f"{profile['missing_pct']:.2f}% of cells", "#DC2626" if profile["total_missing"] > 0 else "#0E8A96")
with c4:
    render_kpi_card("Duplicates", f"{profile['duplicate_rows']:,}", "Exact duplicate rows", "#D97706" if profile["duplicate_rows"] > 0 else "#0E8A96")
with c5:
    render_kpi_card("Memory Usage", f"{profile['memory_kb']:.1f} KB", f"{profile['memory_mb']:.3f} MB", "#4DA3FF")

tab_preview, tab_schema, tab_summary, tab_mapping = st.tabs(
    ["Interactive Preview", "Columns & Data Types", "Statistical Summary", "Column Mapping"]
)

with tab_preview:
    st.caption("Search, sort, and inspect records directly inside the interactive table.")
    preview_rows = st.slider("Number of preview rows", min_value=10, max_value=min(500, max(10, len(df))), value=min(50, len(df)), step=10)
    st.dataframe(df.head(preview_rows), width="stretch", height=400)

with tab_schema:
    st.dataframe(profile["column_overview"], width="stretch", hide_index=True)

with tab_summary:
    if not profile["numeric_summary"].empty:
        st.markdown("**Numeric Column Summary (`df.describe()`)**")
        st.dataframe(profile["numeric_summary"], width="stretch")
    else:
        st.info("No numeric columns detected in the active dataset.")

    if profile["categorical_columns"]:
        st.markdown("**Categorical Unique Counts**")
        cat_info = [
            {
                "Column": c,
                "Unique Values": int(df[c].nunique(dropna=True)),
                "Most Frequent": str(df[c].dropna().mode().iloc[0]) if not df[c].dropna().empty else "—",
                "Missing Count": int(df[c].isna().sum()),
            }
            for c in profile["categorical_columns"]
        ]
        st.dataframe(cat_info, width="stretch", hide_index=True)

with tab_mapping:
    st.markdown(
        "MediInsights works with custom column names. Map your dataset's columns to the logical "
        "healthcare fields below so all dashboards, SQL tables, and insights calculate accurately."
    )
    col_choices = ["(Not Available)"] + [str(c) for c in df.columns]
    raw_map = st.session_state["raw_col_map"]
    active_map_copy = dict(col_map)

    with st.form("column_mapping_form"):
        updated_map: dict[str, str | None] = {}
        grid = st.columns(2)
        for idx, (field_key, meta) in enumerate(CANONICAL_FIELDS.items()):
            current = active_map_copy.get(field_key)
            default_idx = col_choices.index(current) if current in col_choices else 0
            selected = grid[idx % 2].selectbox(
                meta["label"],
                options=col_choices,
                index=default_idx,
                key=f"map_{field_key}",
            )
            updated_map[field_key] = None if selected == "(Not Available)" else selected

        if st.form_submit_button("Save Column Mapping", type="primary"):
            if mode_label == "Cleaned Data" and st.session_state.get("cleaned_df") is not None:
                st.session_state["cleaned_col_map"] = updated_map
            else:
                st.session_state["raw_col_map"] = updated_map
            st.success("Column mapping updated! All dashboard KPIs, charts, and SQL analytics now use your mapping.")
            st.rerun()

    st.caption(f"Auto-detected raw mappings active: {sum(1 for v in raw_map.values() if v)} / {len(CANONICAL_FIELDS)} fields.")

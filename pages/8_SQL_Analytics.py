"""Page 8: SQL Analytics Studio (MySQL 8.0 primary + instant SQLite demo engine)."""

from __future__ import annotations

import streamlit as st

from database.connection import (
    build_sqlite_demo_db,
    execute_readonly_query,
    get_mysql_connection,
    load_dataframe_to_mysql,
    test_mysql_connection,
)
from utils.sql_queries import SQL_QUERY_CATALOG, generate_query_insight
from utils.ui import get_active_data, render_page_header, setup_page
from utils.visualizations import plot_sql_result_chart

setup_page("SQL Analytics", icon="🗄️")

df, col_map, mode_label = get_active_data()

render_page_header(
    "SQL Analytics Studio",
    "16 interview-ready SQL analytical queries over normalized tables (patients, departments, medical_conditions, admissions) with query code, live output, and business insights.",
    badge="MySQL 8.0 & Read-Only SQL",
)

# Check MySQL availability gracefully
mysql_ok, mysql_msg = test_mysql_connection()
if mysql_ok:
    st.success(f"Database Mode: **Live MySQL 8.0** — {mysql_msg}")
else:
    st.info(f"Database Mode: **Instant Demo Engine (SQLite 3)** — {mysql_msg}")

# Optional MySQL setup & sync expander
with st.expander("MySQL 8.0 Setup & Data Sync Instructions"):
    st.markdown(
        """
        1. Open **MySQL Workbench 8.0** (or CLI) and run `database/schema.sql` to create `mediinsights_db`.
        2. Copy `.env.example` to `.env`, set `USE_MYSQL=true`, and enter your local MySQL credentials.
        3. Restart MediInsights or click **Sync Active Dataset to MySQL** below.
        """
    )
    if st.button("Sync Active Dataset to MySQL 8.0", disabled=not mysql_ok):
        ok, msg = load_dataframe_to_mysql(df, col_map)
        if ok:
            st.success(msg)
        else:
            st.error(msg)

# Choose engine
engine_options = ["Instant Demo (SQLite)"]
if mysql_ok:
    engine_options.insert(0, "Live MySQL 8.0")
active_engine = st.radio("Execution Engine", options=engine_options, horizontal=True)

# --- Query Catalog Browser ---
categories = ["All"] + sorted({q["category"] for q in SQL_QUERY_CATALOG})
f1, f2 = st.columns([1.0, 2.0])
selected_cat = f1.selectbox("Filter by SQL Category", options=categories)
filtered_queries = [
    q for q in SQL_QUERY_CATALOG if selected_cat == "All" or q["category"] == selected_cat
]
query_labels = [f"{q['id']} — {q['title']}" for q in filtered_queries]
chosen_label = f2.selectbox("Select Analytical SQL Query", options=query_labels)
selected_q = filtered_queries[query_labels.index(chosen_label)]

# Skill chips
chips_html = "".join(f'<span class="mi-sql-chip">{skill}</span>' for skill in selected_q["skills"])
st.markdown(
    f"<div style='margin:0.35rem 0 0.6rem 0;'><strong>SQL Concepts:</strong> {chips_html}</div>",
    unsafe_allow_html=True,
)
st.markdown(f"**What this query answers:** {selected_q['explanation']}")

# Show both MySQL 8.0 (primary portfolio showcase) and SQLite dialect equivalent
sql_tab_mysql, sql_tab_sqlite = st.tabs(["MySQL 8.0 Query (Primary)", "SQLite Demo Equivalent"])
with sql_tab_mysql:
    st.code(selected_q["mysql_sql"], language="sql")
with sql_tab_sqlite:
    st.code(selected_q["sqlite_sql"], language="sql")

# Execute selected query safely
try:
    if active_engine == "Live MySQL 8.0":
        conn = get_mysql_connection()
        try:
            result_df = execute_readonly_query(conn, selected_q["mysql_sql"])
        finally:
            conn.close()
    else:
        conn = build_sqlite_demo_db(df, col_map)
        try:
            result_df = execute_readonly_query(conn, selected_q["sqlite_sql"])
        finally:
            conn.close()

    insight_text = generate_query_insight(selected_q, result_df)
    st.markdown(
        f"""
        <div class="mi-insight-card">
            <div class="mi-insight-meta"><span class="mi-insight-cat">Dynamic Business Insight</span></div>
            <div class="mi-insight-detail">{insight_text.replace('**', '')}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    rc1, rc2 = st.columns([1.25, 1.0])
    with rc1:
        st.markdown(f"**Query Output ({len(result_df):,} rows)**")
        st.dataframe(result_df, width="stretch", hide_index=True, height=340)
        st.download_button(
            "Download Query Output (CSV)",
            data=result_df.to_csv(index=False).encode("utf-8"),
            file_name=f"mediinsights_{selected_q['id']}.csv",
            mime="text/csv",
        )
    with rc2:
        auto_fig = plot_sql_result_chart(result_df, title=f"{selected_q['id']} Visualization")
        if auto_fig is not None:
            st.plotly_chart(auto_fig, width="stretch")
        else:
            st.caption("Table output shown (no auto-chart fits this result shape).")

except Exception as exc:
    st.error(f"SQL execution error: {exc}")

# --- Safe Read-Only Custom SQL Sandbox ---
st.divider()
st.subheader("Safe Read-Only SQL Explorer")
st.caption(
    "Practice your own read-only `SELECT` or `WITH` queries against `vw_hospital_admissions`, "
    "`patients`, `admissions`, `departments`, or `medical_conditions`. Destructive SQL is strictly blocked."
)
default_custom = (
    "SELECT medical_condition, COUNT(*) AS cases, ROUND(AVG(billing_amount), 2) AS avg_bill\n"
    "FROM vw_hospital_admissions\n"
    "GROUP BY medical_condition\n"
    "ORDER BY cases DESC\n"
    "LIMIT 10;"
)
custom_sql = st.text_area("Write a read-only SELECT query", value=default_custom, height=130)
if st.button("Run Read-Only Query", type="primary"):
    try:
        if active_engine == "Live MySQL 8.0":
            conn = get_mysql_connection()
            try:
                custom_df = execute_readonly_query(conn, custom_sql)
            finally:
                conn.close()
        else:
            conn = build_sqlite_demo_db(df, col_map)
            try:
                custom_df = execute_readonly_query(conn, custom_sql)
            finally:
                conn.close()
        st.success(f"Returned {len(custom_df):,} row(s).")
        st.dataframe(custom_df, width="stretch", hide_index=True)
    except ValueError as sec_err:
        st.error(f"Security validation blocked query: {sec_err}")
    except Exception as sql_err:
        st.error(f"Query failed: {sql_err}")

# --- Complete Query Reference Table ---
with st.expander(f"View Full Catalog of All {len(SQL_QUERY_CATALOG)} SQL Queries"):
    summary_rows = [
        {
            "ID": q["id"],
            "Title": q["title"],
            "Category": q["category"],
            "SQL Skills": ", ".join(q["skills"]),
        }
        for q in SQL_QUERY_CATALOG
    ]
    st.dataframe(summary_rows, width="stretch", hide_index=True)

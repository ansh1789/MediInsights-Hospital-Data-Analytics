"""Page 4: Comprehensive Exploratory Data Analysis (EDA) module."""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from utils.analytics import (
    calculate_all_numeric_stats,
    calculate_correlation_matrix,
    calculate_frequency_distribution,
    calculate_numeric_statistics,
    explain_statistic_summary,
)
from utils.data_cleaning import detect_missing_values
from utils.ui import get_active_data, render_page_header, setup_page
from utils.visualizations import (
    mpl_correlation_heatmap,
    mpl_countplot,
    plot_box_plotly,
    plot_categorical_bar,
    plot_correlation_heatmap,
    plot_histogram_generic,
    plot_missing_values_bar,
    plot_scatter,
)

setup_page("Exploratory Data Analysis", icon="🔬")

df, col_map, mode_label = get_active_data()

render_page_header(
    "Exploratory Data Analysis (EDA)",
    f"Statistical summaries, distributions, outlier inspection, correlations, and frequency patterns ({mode_label}).",
    badge="Pandas · NumPy · Plotly · Seaborn",
)

num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
cat_cols = [
    c
    for c in df.columns
    if c not in num_cols and not pd.api.types.is_datetime64_any_dtype(df[c])
]

tab_stats, tab_dist, tab_corr, tab_freq = st.tabs(
    [
        "Descriptive Statistics",
        "Distributions & Box Plots",
        "Scatter & Correlation",
        "Frequencies & Missingness",
    ]
)

with tab_stats:
    if not num_cols:
        st.info("No numeric columns are available for descriptive statistics.")
    else:
        st.markdown("**Complete Statistical Summary Across Numeric Features**")
        stats_df = calculate_all_numeric_stats(df, num_cols)
        st.dataframe(stats_df, width="stretch", hide_index=True)

        st.markdown("**Plain-English Statistical Interpretation**")
        chosen_stat_col = st.selectbox("Select numeric column to interpret", options=num_cols, key="eda_stat_col")
        s_dict = calculate_numeric_statistics(df[chosen_stat_col])
        for note in explain_statistic_summary(s_dict, chosen_stat_col):
            st.markdown(f"- {note}")

        st.caption(
            "Glossary: **Mean** = arithmetic average · **Median** = middle value (robust to outliers) · "
            "**IQR** = Q3 − Q1 (spread of middle 50%) · **Std Dev** = average distance from mean · "
            "**Skewness** = distribution asymmetry."
        )

with tab_dist:
    if not num_cols:
        st.info("No numeric columns available for distribution charts.")
    else:
        dc1, dc2, dc3 = st.columns([1.2, 1.2, 0.8])
        dist_col = dc1.selectbox("Numeric column", options=num_cols, key="eda_dist_col")
        group_opts = ["(None)"] + [c for c in cat_cols if df[c].nunique(dropna=True) <= 20]
        group_col = dc2.selectbox("Group box plot by", options=group_opts, key="eda_grp_col")
        bins = dc3.slider("Histogram bins", min_value=8, max_value=50, value=24)

        p1, p2 = st.columns(2)
        with p1:
            st.plotly_chart(plot_histogram_generic(df, dist_col, bins=bins), width="stretch")
        with p2:
            grp = None if group_col == "(None)" else group_col
            st.plotly_chart(plot_box_plotly(df, dist_col, group_col=grp), width="stretch")

    if cat_cols:
        st.divider()
        st.markdown("**Seaborn Count Plot (Publication Style)**")
        valid_cat_counts = [c for c in cat_cols if 1 < df[c].nunique(dropna=True) <= 30]
        if valid_cat_counts:
            cp_col = st.selectbox("Categorical column for count plot", options=valid_cat_counts, key="eda_cp_col")
            fig_cp = mpl_countplot(df, cp_col, top_n=12)
            st.pyplot(fig_cp, width="stretch")
            plt.close(fig_cp)

with tab_corr:
    if len(num_cols) < 2:
        st.info("At least two numeric columns are needed to compute correlations and scatter plots.")
    else:
        sc1, sc2, sc3 = st.columns(3)
        x_col = sc1.selectbox("Scatter X-axis", options=num_cols, index=0, key="eda_sc_x")
        y_col = sc2.selectbox("Scatter Y-axis", options=num_cols, index=min(1, len(num_cols) - 1), key="eda_sc_y")
        color_opts = ["(None)"] + [c for c in cat_cols if df[c].nunique(dropna=True) <= 15]
        c_col = sc3.selectbox("Color points by", options=color_opts, key="eda_sc_c")

        st.plotly_chart(
            plot_scatter(df, x_col, y_col, color_col=None if c_col == "(None)" else c_col),
            width="stretch",
        )
        st.caption("Note: Visual associations or correlations reflect co-movement in the data only — not causation.")

        st.divider()
        method = st.radio("Correlation method", options=["pearson", "spearman"], horizontal=True)
        corr_df = calculate_correlation_matrix(df, num_cols, method=method)
        if not corr_df.empty:
            hm1, hm2 = st.columns(2)
            with hm1:
                st.plotly_chart(plot_correlation_heatmap(corr_df, f"{method.title()} Correlation (Plotly)"), width="stretch")
            with hm2:
                fig_hm = mpl_correlation_heatmap(corr_df, f"{method.title()} Correlation (Seaborn)")
                st.pyplot(fig_hm, width="stretch")
                plt.close(fig_hm)
        else:
            st.info("Could not compute a valid correlation matrix (check for constant columns).")

with tab_freq:
    if cat_cols:
        freq_col = st.selectbox("Select categorical column for frequency analysis", options=cat_cols, key="eda_freq_col")
        top_n = st.slider("Max categories shown", min_value=5, max_value=30, value=12)
        freq_df = calculate_frequency_distribution(df[freq_col], top_n=top_n)
        fc1, fc2 = st.columns([1.0, 1.3])
        with fc1:
            st.dataframe(freq_df, width="stretch", hide_index=True)
        with fc2:
            if not freq_df.empty:
                st.plotly_chart(
                    plot_categorical_bar(freq_df, f"Top Values: {freq_col}", horizontal=True),
                    width="stretch",
                )

    st.divider()
    st.markdown("**Missing Value Distribution**")
    miss_df = detect_missing_values(df)
    st.plotly_chart(plot_missing_values_bar(miss_df), width="stretch")

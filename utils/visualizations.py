"""Reusable Plotly, Matplotlib, and Seaborn visualizations for MediInsights."""

from __future__ import annotations

from io import BytesIO
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns

# Cohesive enterprise healthcare palette (White + Navy + Light Blue)
NAVY = "#0B3C6F"
ROYAL_BLUE = "#1565C0"
LIGHT_BLUE = "#4DA3FF"
SKY_BLUE = "#90CAF9"
TEAL = "#0E8A96"
SLATE = "#64748B"
GRID_COLOR = "#E2E8F0"
SOFT_BG = "#F8FAFC"

PALETTE = [NAVY, ROYAL_BLUE, LIGHT_BLUE, TEAL, "#3B82F6", "#0284C7", "#6366F1", "#38BDF8", "#64748B", "#94A3B8"]

sns.set_theme(style="whitegrid")


def _apply_plotly_theme(fig: go.Figure, title: str = "", height: int = 380) -> go.Figure:
    """Apply consistent clean healthcare styling to any Plotly figure."""
    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color=NAVY, family="Inter, Segoe UI, sans-serif"), x=0.01),
        height=height,
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        font=dict(color="#1E293B", family="Inter, Segoe UI, sans-serif", size=12),
        margin=dict(l=40, r=24, t=54, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5),
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID_COLOR, tickfont=dict(color="#334155"))
    fig.update_yaxes(showgrid=True, gridcolor=GRID_COLOR, linecolor=GRID_COLOR, tickfont=dict(color="#334155"))
    return fig


def plot_gender_distribution(gender_df: pd.DataFrame, title: str = "Patient Gender Distribution") -> go.Figure:
    """Interactive donut chart for gender distribution."""
    fig = px.pie(
        gender_df,
        names="Category",
        values="Count",
        hole=0.54,
        color_discrete_sequence=[NAVY, LIGHT_BLUE, TEAL, SLATE],
    )
    fig.update_traces(
        textposition="inside",
        textinfo="percent+label",
        hovertemplate="<b>%{label}</b><br>Count: %{value:,}<br>Share: %{percent}<extra></extra>",
    )
    return _apply_plotly_theme(fig, title, height=360)


def plot_age_histogram(df: pd.DataFrame, age_col: str, title: str = "Patient Age Distribution") -> go.Figure:
    """Interactive histogram with mean and median reference lines."""
    ages = pd.to_numeric(df[age_col], errors="coerce").dropna()
    ages = ages[(ages > 0) & (ages <= 120)]
    fig = px.histogram(
        pd.DataFrame({age_col: ages}),
        x=age_col,
        nbins=22,
        color_discrete_sequence=[ROYAL_BLUE],
        labels={age_col: "Age (Years)"},
    )
    fig.update_traces(marker_line_color="#FFFFFF", marker_line_width=0.8, opacity=0.92)
    if not ages.empty:
        mean_v = float(ages.mean())
        med_v = float(ages.median())
        fig.add_vline(
            x=mean_v,
            line_dash="dash",
            line_color=NAVY,
            annotation_text=f"Mean: {mean_v:.1f}",
            annotation_position="top right",
        )
        fig.add_vline(
            x=med_v,
            line_dash="dot",
            line_color=TEAL,
            annotation_text=f"Median: {med_v:.1f}",
            annotation_position="top left",
        )
    fig.update_yaxes(title_text="Patient Records")
    return _apply_plotly_theme(fig, title, height=360)


def plot_age_group_bar(age_group_df: pd.DataFrame, title: str = "Patients by Age Group") -> go.Figure:
    """Ordered bar chart showing counts across age brackets."""
    fig = px.bar(
        age_group_df,
        x="Age Group",
        y="Count",
        text="Count",
        color="Age Group",
        color_discrete_sequence=[SKY_BLUE, LIGHT_BLUE, ROYAL_BLUE, TEAL, NAVY],
    )
    fig.update_traces(texttemplate="%{text:,}", textposition="outside")
    fig.update_layout(showlegend=False)
    fig.update_yaxes(title_text="Records")
    return _apply_plotly_theme(fig, title, height=360)


def plot_condition_bar(
    cond_df: pd.DataFrame, top_n: int = 12, title: str = "Most Frequent Medical Conditions"
) -> go.Figure:
    """Horizontal bar chart of top recorded medical conditions."""
    top = cond_df.head(top_n).sort_values("Count", ascending=True)
    fig = px.bar(
        top,
        x="Count",
        y="Category",
        orientation="h",
        text="Percentage (%)",
        color="Count",
        color_continuous_scale=[[0.0, SKY_BLUE], [0.5, ROYAL_BLUE], [1.0, NAVY]],
    )
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig.update_layout(coloraxis_showscale=False)
    fig.update_xaxes(showgrid=True, gridcolor=GRID_COLOR, title_text="Patient Records")
    fig.update_yaxes(showgrid=False, title_text="")
    return _apply_plotly_theme(fig, title, height=max(360, len(top) * 32 + 90))


def plot_condition_pie(
    cond_df: pd.DataFrame, top_n: int = 7, title: str = "Medical Condition Share"
) -> go.Figure:
    """Donut chart showing top conditions and grouping remaining into 'Other'."""
    if len(cond_df) > top_n:
        top = cond_df.head(top_n)[["Category", "Count"]].copy()
        other_sum = int(cond_df.iloc[top_n:]["Count"].sum())
        plot_df = pd.concat(
            [top, pd.DataFrame([{"Category": "Other Conditions", "Count": other_sum}])],
            ignore_index=True,
        )
    else:
        plot_df = cond_df[["Category", "Count"]].copy()
    fig = px.pie(
        plot_df,
        names="Category",
        values="Count",
        hole=0.48,
        color_discrete_sequence=PALETTE,
    )
    fig.update_traces(textposition="inside", textinfo="percent")
    return _apply_plotly_theme(fig, title, height=390)


def plot_admission_trend(
    monthly_df: pd.DataFrame, title: str = "Monthly Hospital Admission Trend"
) -> go.Figure:
    """Interactive line/area chart of admissions over time."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=monthly_df["Month"],
            y=monthly_df["Admissions"],
            mode="lines+markers",
            line=dict(color=ROYAL_BLUE, width=2.8),
            marker=dict(size=6, color=NAVY),
            fill="tozeroy",
            fillcolor="rgba(77, 163, 255, 0.16)",
            hovertemplate="<b>%{x}</b><br>Admissions: %{y:,}<extra></extra>",
            name="Admissions",
        )
    )
    fig.update_xaxes(title_text="Month", tickangle=-35)
    fig.update_yaxes(title_text="Admission Records")
    return _apply_plotly_theme(fig, title, height=380)


def plot_categorical_bar(
    freq_df: pd.DataFrame,
    title: str,
    x_col: str = "Category",
    y_col: str = "Count",
    color: str = ROYAL_BLUE,
    horizontal: bool = False,
) -> go.Figure:
    """Generic reusable Plotly bar chart for frequencies and counts."""
    if horizontal:
        ordered = freq_df.sort_values(y_col, ascending=True)
        fig = px.bar(ordered, x=y_col, y=x_col, orientation="h", text=y_col, color_discrete_sequence=[color])
        fig.update_xaxes(showgrid=True, gridcolor=GRID_COLOR)
        fig.update_yaxes(showgrid=False, title_text="")
    else:
        fig = px.bar(freq_df, x=x_col, y=y_col, text=y_col, color_discrete_sequence=[color])
    fig.update_traces(texttemplate="%{text:,}", textposition="outside")
    return _apply_plotly_theme(fig, title, height=360)


def plot_histogram_generic(df: pd.DataFrame, num_col: str, bins: int = 25, title: str | None = None) -> go.Figure:
    """Interactive histogram for any numeric column."""
    vals = pd.to_numeric(df[num_col], errors="coerce").dropna()
    fig = px.histogram(pd.DataFrame({num_col: vals}), x=num_col, nbins=bins, color_discrete_sequence=[ROYAL_BLUE])
    fig.update_traces(marker_line_color="#FFFFFF", marker_line_width=0.6)
    fig.update_yaxes(title_text="Count")
    return _apply_plotly_theme(fig, title or f"Distribution of {num_col}", height=360)


def plot_box_plotly(
    df: pd.DataFrame, num_col: str, group_col: str | None = None, title: str | None = None
) -> go.Figure:
    """Interactive box plot for outlier and distribution comparison."""
    temp = df.copy()
    temp[num_col] = pd.to_numeric(temp[num_col], errors="coerce")
    temp = temp.dropna(subset=[num_col])
    if group_col and group_col in temp.columns:
        fig = px.box(temp, x=group_col, y=num_col, color=group_col, color_discrete_sequence=PALETTE)
        fig.update_layout(showlegend=False)
        fig.update_xaxes(tickangle=-25)
    else:
        fig = px.box(temp, y=num_col, color_discrete_sequence=[ROYAL_BLUE])
    return _apply_plotly_theme(fig, title or f"Box Plot: {num_col}", height=380)


def plot_scatter(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    color_col: str | None = None,
    title: str | None = None,
) -> go.Figure:
    """Interactive scatter plot exploring relationships between two numeric variables."""
    temp = df.copy()
    temp[x_col] = pd.to_numeric(temp[x_col], errors="coerce")
    temp[y_col] = pd.to_numeric(temp[y_col], errors="coerce")
    temp = temp.dropna(subset=[x_col, y_col])
    if color_col and color_col in temp.columns:
        fig = px.scatter(
            temp,
            x=x_col,
            y=y_col,
            color=color_col,
            opacity=0.72,
            color_discrete_sequence=PALETTE,
        )
    else:
        fig = px.scatter(temp, x=x_col, y=y_col, opacity=0.72, color_discrete_sequence=[ROYAL_BLUE])
    fig.update_traces(marker=dict(size=7))
    return _apply_plotly_theme(fig, title or f"{y_col} vs. {x_col}", height=400)


def plot_correlation_heatmap(corr_df: pd.DataFrame, title: str = "Numeric Correlation Heatmap") -> go.Figure:
    """Interactive annotated Plotly correlation heatmap."""
    fig = go.Figure(
        data=go.Heatmap(
            z=corr_df.values,
            x=list(corr_df.columns),
            y=list(corr_df.index),
            zmin=-1,
            zmax=1,
            colorscale=[[0.0, "#B91C1C"], [0.5, "#F8FAFC"], [1.0, NAVY]],
            text=np.round(corr_df.values, 2),
            texttemplate="%{text:.2f}",
            hovertemplate="<b>%{y} × %{x}</b><br>r = %{z:.3f}<extra></extra>",
        )
    )
    fig.update_xaxes(tickangle=-25)
    return _apply_plotly_theme(fig, title, height=max(380, len(corr_df) * 58 + 100))


def plot_heatmap_matrix(
    ct_df: pd.DataFrame, title: str, x_title: str = "", y_title: str = ""
) -> go.Figure:
    """Annotated cross-tab heatmap (e.g., Medical Condition × Age Group)."""
    fig = go.Figure(
        data=go.Heatmap(
            z=ct_df.values,
            x=[str(c) for c in ct_df.columns],
            y=[str(i) for i in ct_df.index],
            colorscale=[[0.0, "#F1F5F9"], [0.5, SKY_BLUE], [1.0, NAVY]],
            text=ct_df.values,
            texttemplate="%{text}",
            hovertemplate="<b>%{y} | %{x}</b><br>Count: %{z:,}<extra></extra>",
        )
    )
    fig.update_xaxes(title_text=x_title, tickangle=-20)
    fig.update_yaxes(title_text=y_title)
    return _apply_plotly_theme(fig, title, height=max(380, len(ct_df) * 34 + 110))


def plot_missing_values_bar(missing_df: pd.DataFrame, title: str = "Missing Values by Column (%)") -> go.Figure:
    """Bar chart showing percentage of missing values per column."""
    filtered = missing_df[missing_df["Missing Count"] > 0].sort_values("Missing (%)", ascending=True)
    if filtered.empty:
        fig = go.Figure()
        fig.add_annotation(text="No missing values found in dataset!", showarrow=False, font=dict(size=14, color=TEAL))
        return _apply_plotly_theme(fig, title, height=260)
    fig = px.bar(
        filtered,
        x="Missing (%)",
        y="Column",
        orientation="h",
        text="Missing (%)",
        color_discrete_sequence=["#DC2626"],
    )
    fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
    fig.update_xaxes(showgrid=True, gridcolor=GRID_COLOR, title_text="Missing (%)")
    fig.update_yaxes(showgrid=False, title_text="")
    return _apply_plotly_theme(fig, title, height=max(300, len(filtered) * 30 + 90))


def plot_sql_result_chart(df: pd.DataFrame, title: str = "Query Result Visualization") -> go.Figure | None:
    """Automatically build a suitable Plotly chart for a SQL result table if plottable."""
    if df.empty or df.shape[1] < 2 or len(df) < 2:
        return None
    num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    cat_cols = [c for c in df.columns if c not in num_cols]
    if not num_cols or not cat_cols:
        return None
    x_col = cat_cols[0]
    y_col = num_cols[0]
    plot_df = df.head(20).copy()
    plot_df[x_col] = plot_df[x_col].astype(str)
    if len(plot_df) >= 8 and any(tok in x_col.lower() for tok in ("month", "year", "date", "period")):
        fig = px.line(plot_df, x=x_col, y=y_col, markers=True, color_discrete_sequence=[ROYAL_BLUE])
    else:
        fig = px.bar(plot_df, x=x_col, y=y_col, text=y_col, color_discrete_sequence=[ROYAL_BLUE])
        fig.update_traces(texttemplate="%{text:,.1f}", textposition="outside")
        fig.update_xaxes(tickangle=-30)
    return _apply_plotly_theme(fig, title, height=340)


# --- Matplotlib & Seaborn publication-style charts (EDA + PDF reports) ---

def mpl_correlation_heatmap(corr_df: pd.DataFrame, title: str = "Correlation Heatmap (Seaborn)") -> plt.Figure:
    """Create a styled Seaborn annotated correlation heatmap."""
    fig, ax = plt.subplots(figsize=(7.2, 4.8), dpi=130)
    fig.patch.set_facecolor("#FFFFFF")
    cmap = sns.diverging_palette(10, 240, as_cmap=True)
    sns.heatmap(
        corr_df,
        annot=True,
        fmt=".2f",
        cmap=cmap,
        vmin=-1,
        vmax=1,
        square=False,
        linewidths=0.6,
        linecolor="#FFFFFF",
        cbar_kws={"shrink": 0.82},
        ax=ax,
    )
    ax.set_title(title, fontsize=12, fontweight="bold", color=NAVY, pad=12)
    plt.xticks(rotation=30, ha="right", fontsize=9)
    plt.yticks(rotation=0, fontsize=9)
    fig.tight_layout()
    return fig


def mpl_countplot(df: pd.DataFrame, col_name: str, top_n: int = 10, title: str | None = None) -> plt.Figure:
    """Create a Seaborn horizontal count plot for a categorical column."""
    order = df[col_name].dropna().astype(str).value_counts().head(top_n).index.tolist()
    fig, ax = plt.subplots(figsize=(7.4, max(3.6, len(order) * 0.42 + 1.1)), dpi=130)
    fig.patch.set_facecolor("#FFFFFF")
    sub = df[df[col_name].astype(str).isin(order)].copy()
    sub[col_name] = sub[col_name].astype(str)
    sns.countplot(data=sub, y=col_name, order=order, color=ROYAL_BLUE, ax=ax)
    ax.set_title(title or f"Count Plot: {col_name}", fontsize=12, fontweight="bold", color=NAVY, pad=10)
    ax.set_xlabel("Count", fontsize=10, color="#334155")
    ax.set_ylabel("")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for container in ax.containers:
        ax.bar_label(container, padding=3, fontsize=8.5, color=NAVY)
    fig.tight_layout()
    return fig


def mpl_condition_bar(cond_df: pd.DataFrame, top_n: int = 10, title: str = "Top Medical Conditions") -> plt.Figure:
    """Clean Matplotlib horizontal bar chart suitable for PDF embedding."""
    top = cond_df.head(top_n).sort_values("Count", ascending=True)
    fig, ax = plt.subplots(figsize=(7.0, 3.8), dpi=140)
    fig.patch.set_facecolor("#FFFFFF")
    bars = ax.barh(top["Category"], top["Count"], color=ROYAL_BLUE, height=0.65)
    ax.set_title(title, fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    ax.set_xlabel("Patient Records", fontsize=9.5, color="#334155")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", color=GRID_COLOR, linestyle="--", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.bar_label(bars, padding=4, fontsize=8.5, color=NAVY)
    fig.tight_layout()
    return fig


def mpl_admission_trend(monthly_df: pd.DataFrame, title: str = "Monthly Admission Trend") -> plt.Figure:
    """Clean Matplotlib line chart suitable for PDF embedding."""
    fig, ax = plt.subplots(figsize=(7.0, 3.3), dpi=140)
    fig.patch.set_facecolor("#FFFFFF")
    x = np.arange(len(monthly_df))
    ax.plot(x, monthly_df["Admissions"], color=ROYAL_BLUE, linewidth=2.2, marker="o", markersize=3.5)
    ax.fill_between(x, monthly_df["Admissions"], alpha=0.14, color=LIGHT_BLUE)
    step = max(1, len(monthly_df) // 9)
    ax.set_xticks(x[::step])
    ax.set_xticklabels(monthly_df["Month"].iloc[::step], rotation=35, ha="right", fontsize=8)
    ax.set_title(title, fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    ax.set_ylabel("Admissions", fontsize=9.5, color="#334155")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color=GRID_COLOR, linestyle="--", linewidth=0.7)
    fig.tight_layout()
    return fig


def fig_to_png_bytes(fig: plt.Figure, close_after: bool = False) -> bytes:
    """Render a Matplotlib figure to PNG bytes for downloads or PDF embedding."""
    buf = BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=150)
    buf.seek(0)
    data = buf.getvalue()
    if close_after:
        plt.close(fig)
    return data

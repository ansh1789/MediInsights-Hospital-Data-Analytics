"""Unit tests for Phase 5: analytics and visualization modules."""

from __future__ import annotations

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.analytics import (
    analyze_admissions,
    analyze_medical_conditions,
    analyze_patient_demographics,
    apply_dashboard_filters,
    assign_age_groups,
    calculate_all_numeric_stats,
    calculate_correlation_matrix,
    calculate_dashboard_kpis,
    calculate_frequency_distribution,
    calculate_numeric_statistics,
    explain_statistic_summary,
)
from utils.data_cleaning import clean_dataset
from utils.data_loader import auto_detect_column_mapping, load_default_dataset
from utils.visualizations import (
    fig_to_png_bytes,
    mpl_admission_trend,
    mpl_condition_bar,
    mpl_correlation_heatmap,
    mpl_countplot,
    plot_admission_trend,
    plot_age_group_bar,
    plot_age_histogram,
    plot_box_plotly,
    plot_condition_bar,
    plot_condition_pie,
    plot_correlation_heatmap,
    plot_gender_distribution,
    plot_heatmap_matrix,
    plot_missing_values_bar,
    plot_scatter,
)


def _get_cleaned_sample():
    raw = load_default_dataset()
    col_map = auto_detect_column_mapping(raw)
    cleaned, _, summary = clean_dataset(raw, col_map=col_map)
    return cleaned, summary["column_map"]


def test_dashboard_kpis_and_filters() -> None:
    df, col_map = _get_cleaned_sample()
    kpis = calculate_dashboard_kpis(df, col_map)
    assert kpis["total_records"] == 1200
    assert kpis["unique_patients"] == 960
    assert kpis["avg_age"] is not None and 20 < kpis["avg_age"] < 80
    assert kpis["male_count"] + kpis["female_count"] > 0
    assert kpis["num_conditions"] >= 8

    filtered = apply_dashboard_filters(df, col_map, genders=["Female"], age_groups=["65+ (Senior)"])
    assert 0 < len(filtered) < len(df)
    assert (filtered["Gender"] == "Female").all()
    assert (filtered["Age"] >= 65).all()


def test_numeric_statistics_accuracy() -> None:
    s = pd.Series([10, 20, 20, 30, 40, 100])
    stats = calculate_numeric_statistics(s)
    assert stats["count"] == 6
    assert stats["min"] == 10.0
    assert stats["max"] == 100.0
    assert stats["median"] == 25.0
    assert stats["mode"] == 20.0
    assert stats["range"] == 90.0
    assert stats["skewness"] > 0.5

    notes = explain_statistic_summary(stats, "Test_Metric")
    assert any("Right-skewed" in n for n in notes)


def test_eda_demographics_admissions_conditions() -> None:
    df, col_map = _get_cleaned_sample()

    stats_df = calculate_all_numeric_stats(df)
    assert not stats_df.empty
    assert "Age" in stats_df["Column"].values

    corr = calculate_correlation_matrix(df)
    assert corr.shape[0] >= 2
    assert corr.loc["Age", "Age"] == 1.0

    freq = calculate_frequency_distribution(df["Medical_Condition"])
    assert abs(freq["Percentage (%)"].sum() - 100.0) < 0.2

    demo = analyze_patient_demographics(df, col_map)
    assert not demo["age_group_df"].empty
    assert not demo["gender_df"].empty
    assert not demo["age_group_gender_ct"].empty

    adm = analyze_admissions(df, col_map)
    assert adm["valid_date_count"] > 1190
    assert not adm["monthly_trend"].empty
    assert not adm["yearly_trend"].empty
    assert len(adm["dow_df"]) == 7

    cond = analyze_medical_conditions(df, col_map)
    assert not cond["condition_df"].empty
    assert not cond["cond_age_ct"].empty
    assert not cond["cond_gender_ct"].empty


def test_plotly_and_matplotlib_visualizations() -> None:
    df, col_map = _get_cleaned_sample()
    demo = analyze_patient_demographics(df, col_map)
    adm = analyze_admissions(df, col_map)
    cond = analyze_medical_conditions(df, col_map)
    corr = calculate_correlation_matrix(df)

    # Plotly figures build without error
    assert len(plot_gender_distribution(demo["gender_df"]).data) > 0
    assert len(plot_age_histogram(df, "Age").data) > 0
    assert len(plot_age_group_bar(demo["age_group_df"]).data) > 0
    assert len(plot_condition_bar(cond["condition_df"]).data) > 0
    assert len(plot_condition_pie(cond["condition_df"]).data) > 0
    assert len(plot_admission_trend(adm["monthly_trend"]).data) > 0
    assert len(plot_box_plotly(df, "Billing_Amount", "Admission_Type").data) > 0
    assert len(plot_scatter(df, "Length_of_Stay_Days", "Billing_Amount", "Admission_Type").data) > 0
    assert len(plot_correlation_heatmap(corr).data) > 0
    assert len(plot_heatmap_matrix(cond["cond_age_ct"], "Condition x Age").data) > 0
    assert len(plot_missing_values_bar(pd.DataFrame({"Column": ["Age"], "Missing Count": [2], "Missing (%)": [0.5]})).data) > 0

    # Matplotlib/Seaborn figures export valid PNG bytes
    for fig in [
        mpl_correlation_heatmap(corr),
        mpl_countplot(df, "Medical_Condition"),
        mpl_condition_bar(cond["condition_df"]),
        mpl_admission_trend(adm["monthly_trend"]),
    ]:
        png = fig_to_png_bytes(fig, close_after=True)
        assert png.startswith(b"\x89PNG")
        assert len(png) > 1000
    plt.close("all")


def test_assign_age_groups_excludes_invalid_values() -> None:
    groups = assign_age_groups(pd.Series([-5, 0, 12, 25, 42, 58, 75, 140]))
    assert pd.isna(groups.iloc[0])
    assert pd.isna(groups.iloc[1])
    assert groups.iloc[2] == "0–17 (Pediatric)"
    assert groups.iloc[6] == "65+ (Senior)"
    assert pd.isna(groups.iloc[7])

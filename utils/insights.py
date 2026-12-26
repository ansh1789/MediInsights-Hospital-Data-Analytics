"""Automated, evidence-based healthcare analytics insights generator for MediInsights.

Important principles:
    - Every number is computed dynamically from the supplied DataFrame.
    - Never fabricates statistics, diagnoses, or treatment recommendations.
    - Clearly separates factual Observations from Analytical Considerations.
    - Explicitly reminds readers that correlation does not imply causation.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from utils.analytics import (
    analyze_admissions,
    analyze_medical_conditions,
    analyze_patient_demographics,
    calculate_correlation_matrix,
    calculate_dashboard_kpis,
)
from utils.data_cleaning import detect_missing_values


def generate_automated_insights(
    df: pd.DataFrame, col_map: dict[str, str | None] | None = None
) -> dict[str, list[dict[str, str]]]:
    """Generate structured factual observations and non-clinical analytical notes.

    Returns:
        dict with keys:
          - 'observations': list of {'category', 'title', 'detail', 'metric'}
          - 'considerations': list of {'category', 'title', 'detail'}
    """
    observations: list[dict[str, str]] = []
    considerations: list[dict[str, str]] = []

    if df.empty:
        observations.append(
            {
                "category": "Dataset",
                "title": "No records available",
                "detail": "The active dataset contains zero rows after filtering. Adjust filters or upload a valid dataset.",
                "metric": "0 rows",
            }
        )
        return {"observations": observations, "considerations": considerations}

    kpis = calculate_dashboard_kpis(df, col_map)
    demo = analyze_patient_demographics(df, col_map)
    adm = analyze_admissions(df, col_map)
    cond = analyze_medical_conditions(df, col_map)
    missing_df = detect_missing_values(df)

    # 1. Patient volume & repeat visits
    if kpis["unique_patients"] is not None and kpis["total_records"] > 0:
        repeat_n = kpis["total_records"] - kpis["unique_patients"]
        if repeat_n > 0:
            observations.append(
                {
                    "category": "Patients",
                    "title": "Repeat admission records detected",
                    "detail": (
                        f"Across {kpis['total_records']:,} records there are {kpis['unique_patients']:,} unique "
                        f"patient identifiers ({repeat_n:,} additional/repeat admission rows)."
                    ),
                    "metric": f"{kpis['unique_patients']:,} unique",
                }
            )
            considerations.append(
                {
                    "category": "Utilization",
                    "title": "Review repeat-visit cohorts separately",
                    "detail": "Distinguish unique-patient demographics from admission-level totals so frequent visitors do not skew patient-level percentages.",
                }
            )

    # 2. Largest age group & central tendency
    if not demo["age_group_df"].empty and demo["age_stats"]:
        top_ag = demo["age_group_df"].sort_values("Count", ascending=False).iloc[0]
        observations.append(
            {
                "category": "Demographics",
                "title": f"Largest age group: {top_ag['Age Group']}",
                "detail": (
                    f"{int(top_ag['Count']):,} records ({top_ag['Percentage (%)']:.1f}%) belong to "
                    f"the **{top_ag['Age Group']}** bracket. Overall age averages "
                    f"{demo['age_stats']['mean']:.1f} years (median {demo['age_stats']['median']:.1f})."
                ),
                "metric": f"{top_ag['Percentage (%)']:.1f}%",
            }
        )

    # 3. Gender distribution leader
    if not demo["gender_df"].empty:
        top_g = demo["gender_df"].iloc[0]
        observations.append(
            {
                "category": "Demographics",
                "title": f"Highest recorded gender group: {top_g['Category']}",
                "detail": (
                    f"**{top_g['Category']}** accounts for {int(top_g['Count']):,} records "
                    f"({top_g['Percentage (%)']:.1f}% of non-missing gender entries)."
                ),
                "metric": f"{int(top_g['Count']):,}",
            }
        )

    # 4. Most common medical condition
    if not cond["condition_df"].empty:
        top_c = cond["condition_df"].iloc[0]
        second_text = ""
        if len(cond["condition_df"]) > 1:
            sec = cond["condition_df"].iloc[1]
            second_text = f", followed by **{sec['Category']}** ({int(sec['Count']):,}, {sec['Percentage (%)']:.1f}%)"
        observations.append(
            {
                "category": "Medical Conditions",
                "title": f"Most frequent condition: {top_c['Category']}",
                "detail": (
                    f"**{top_c['Category']}** appears in {int(top_c['Count']):,} records "
                    f"({top_c['Percentage (%)']:.1f}% of recorded conditions){second_text}."
                ),
                "metric": f"{top_c['Percentage (%)']:.1f}%",
            }
        )

    # 5. Peak admission month & day of week
    if not adm["monthly_trend"].empty:
        peak_m = adm["monthly_trend"].sort_values("Admissions", ascending=False).iloc[0]
        low_m = adm["monthly_trend"].sort_values("Admissions", ascending=True).iloc[0]
        observations.append(
            {
                "category": "Admissions",
                "title": f"Peak admission month: {peak_m['Month']}",
                "detail": (
                    f"**{peak_m['Month']}** logged the highest monthly volume ({int(peak_m['Admissions']):,} admissions), "
                    f"compared with the lowest month **{low_m['Month']}** ({int(low_m['Admissions']):,})."
                ),
                "metric": f"{int(peak_m['Admissions']):,} adm.",
            }
        )
        considerations.append(
            {
                "category": "Capacity Planning",
                "title": "Investigate seasonal volume shifts",
                "detail": "Compare high-volume months against condition categories and admission types to understand whether peaks are seasonal or one-off.",
            }
        )

    if not adm["admission_type_df"].empty:
        top_t = adm["admission_type_df"].iloc[0]
        observations.append(
            {
                "category": "Admissions",
                "title": f"Most common admission type: {top_t['Category']}",
                "detail": (
                    f"**{top_t['Category']}** represents {int(top_t['Count']):,} admissions "
                    f"({top_t['Percentage (%)']:.1f}% of recorded admission types)."
                ),
                "metric": f"{top_t['Percentage (%)']:.1f}%",
            }
        )

    # 6. Readmission & billing summary
    if kpis["readmission_rate"] is not None:
        observations.append(
            {
                "category": "Utilization",
                "title": "Observed 30-day readmission rate",
                "detail": (
                    f"Across records with known readmission flags, **{kpis['readmission_rate']:.1f}%** "
                    "are marked as readmitted within 30 days."
                ),
                "metric": f"{kpis['readmission_rate']:.1f}%",
            }
        )

    if kpis["avg_los"] is not None and kpis["avg_billing"] is not None:
        observations.append(
            {
                "category": "Operations",
                "title": "Average stay duration and billing",
                "detail": (
                    f"Observed stays average **{kpis['avg_los']:.1f} days**, with average recorded "
                    f"billing of **${kpis['avg_billing']:,.2f}** (synthetic/reported values)."
                ),
                "metric": f"{kpis['avg_los']:.1f} days",
            }
        )

    # 7. Data quality (missingness + duplicates)
    top_missing = missing_df[missing_df["Missing Count"] > 0]
    if not top_missing.empty:
        worst = top_missing.iloc[0]
        observations.append(
            {
                "category": "Data Quality",
                "title": f"Highest missingness: {worst['Column']}",
                "detail": (
                    f"**{worst['Column']}** has {int(worst['Missing Count']):,} missing values "
                    f"({worst['Missing (%)']:.2f}%). {len(top_missing)} column(s) currently contain gaps."
                ),
                "metric": f"{worst['Missing (%)']:.2f}% missing",
            }
        )
        considerations.append(
            {
                "category": "Data Quality",
                "title": "Document missing-value handling before reporting",
                "detail": "Review whether missing cells were imputed (median/mode/'Unknown') or excluded so stakeholders understand data completeness.",
            }
        )
    else:
        observations.append(
            {
                "category": "Data Quality",
                "title": "Zero missing values in active view",
                "detail": "All columns in the currently analyzed dataset are fully populated.",
                "metric": "100% complete",
            }
        )

    dup_count = int(df.duplicated().sum())
    if dup_count > 0:
        considerations.append(
            {
                "category": "Data Quality",
                "title": f"{dup_count:,} exact duplicate row(s) present",
                "detail": "Run the Data Cleaning module to deduplicate records before finalizing KPIs or exporting reports.",
            }
        )

    # 8. Strongest numeric correlation (non-causal disclaimer!)
    corr = calculate_correlation_matrix(df)
    if not corr.empty and corr.shape[0] >= 2:
        vals = corr.values.copy()
        np.fill_diagonal(vals, 0.0)
        abs_vals = np.abs(vals)
        flat_idx = int(np.argmax(abs_vals))
        r_idx, c_idx = divmod(flat_idx, corr.shape[1])
        best_r = float(vals[r_idx, c_idx])
        if abs(best_r) >= 0.25:
            col_a = str(corr.index[r_idx])
            col_b = str(corr.columns[c_idx])
            direction = "positive" if best_r > 0 else "negative"
            observations.append(
                {
                    "category": "Statistical Pattern",
                    "title": f"Strongest numeric correlation: {col_a} & {col_b}",
                    "detail": (
                        f"Pearson correlation r = **{best_r:+.2f}** ({direction} linear association) "
                        f"between `{col_a}` and `{col_b}`. Note: correlation indicates association only, **not causation**."
                    ),
                    "metric": f"r = {best_r:+.2f}",
                }
            )
            considerations.append(
                {
                    "category": "Interpretation",
                    "title": "Avoid causal claims from simple correlations",
                    "detail": "Associations observed in hospital records may reflect confounding factors such as age, admission urgency, or condition mix.",
                }
            )

    # Always add educational/non-clinical scope reminder
    considerations.append(
        {
            "category": "Scope & Ethics",
            "title": "Analytical & educational use only",
            "detail": "MediInsights describes historical or synthetic dataset patterns only. It does not generate medical diagnoses or treatment recommendations.",
        }
    )

    return {"observations": observations, "considerations": considerations}

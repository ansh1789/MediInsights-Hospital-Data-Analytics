"""Reusable KPI, EDA, demographic, admission, and medical condition analytics."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from utils.data_cleaning import parse_mixed_dates
from utils.data_loader import resolve_column

AGE_GROUP_ORDER = [
    "0–17 (Pediatric)",
    "18–34 (Young Adult)",
    "35–49 (Adult)",
    "50–64 (Middle-Aged)",
    "65+ (Senior)",
]

DAY_OF_WEEK_ORDER = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

MONTH_NAME_ORDER = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]


def assign_age_groups(age_series: pd.Series) -> pd.Series:
    """Classify numeric ages into standard analytical age brackets."""
    ages = pd.to_numeric(age_series, errors="coerce")
    valid = ages.where((ages > 0) & (ages <= 120), np.nan)
    bins = [0, 17, 34, 49, 64, 120]
    grouped = pd.cut(valid, bins=bins, labels=AGE_GROUP_ORDER, include_lowest=True)
    return grouped.astype("object")


def calculate_dashboard_kpis(
    df: pd.DataFrame, col_map: dict[str, str | None] | None = None
) -> dict[str, Any]:
    """Compute dynamic dashboard KPIs strictly from the supplied DataFrame."""
    total_records = int(len(df))
    pat_col = resolve_column(df, col_map, "patient_id")
    adm_col = resolve_column(df, col_map, "admission_id")
    age_col = resolve_column(df, col_map, "age")
    gender_col = resolve_column(df, col_map, "gender")
    cond_col = resolve_column(df, col_map, "medical_condition")
    los_col = resolve_column(df, col_map, "length_of_stay")
    bill_col = resolve_column(df, col_map, "billing_amount")
    readm_col = resolve_column(df, col_map, "readmission")

    unique_patients = int(df[pat_col].dropna().nunique()) if pat_col else None
    total_admissions = (
        int(df[adm_col].dropna().nunique()) if adm_col else total_records
    )

    avg_age: float | None = None
    median_age: float | None = None
    if age_col:
        ages = pd.to_numeric(df[age_col], errors="coerce")
        ages = ages[(ages > 0) & (ages <= 120)].dropna()
        if not ages.empty:
            avg_age = round(float(ages.mean()), 1)
            median_age = round(float(ages.median()), 1)

    male_count: int | None = None
    female_count: int | None = None
    other_gender_count: int | None = None
    if gender_col:
        g = df[gender_col].dropna().astype(str).str.strip().str.lower()
        male_count = int(g.isin({"male", "m"}).sum())
        female_count = int(g.isin({"female", "f"}).sum())
        other_gender_count = int((~g.isin({"male", "m", "female", "f"})).sum())

    num_conditions: int | None = None
    if cond_col:
        conds = df[cond_col].dropna().astype(str).str.strip()
        conds = conds[~conds.str.lower().isin({"", "unknown", "nan"})]
        num_conditions = int(conds.nunique())

    avg_los: float | None = None
    if los_col:
        los = pd.to_numeric(df[los_col], errors="coerce")
        los = los[los >= 0].dropna()
        if not los.empty:
            avg_los = round(float(los.mean()), 1)

    total_billing: float | None = None
    avg_billing: float | None = None
    if bill_col:
        bills = pd.to_numeric(df[bill_col], errors="coerce")
        bills = bills[bills >= 0].dropna()
        if not bills.empty:
            total_billing = round(float(bills.sum()), 2)
            avg_billing = round(float(bills.mean()), 2)

    readmission_rate: float | None = None
    if readm_col:
        r = df[readm_col].dropna().astype(str).str.strip().str.lower()
        valid_r = r[r.isin({"yes", "no", "y", "n", "1", "0"})]
        if not valid_r.empty:
            yes_n = int(valid_r.isin({"yes", "y", "1"}).sum())
            readmission_rate = round((yes_n / len(valid_r)) * 100, 1)

    return {
        "total_records": total_records,
        "unique_patients": unique_patients,
        "total_admissions": total_admissions,
        "avg_age": avg_age,
        "median_age": median_age,
        "male_count": male_count,
        "female_count": female_count,
        "other_gender_count": other_gender_count,
        "num_conditions": num_conditions,
        "avg_los": avg_los,
        "total_billing": total_billing,
        "avg_billing": avg_billing,
        "readmission_rate": readmission_rate,
    }


def apply_dashboard_filters(
    df: pd.DataFrame,
    col_map: dict[str, str | None] | None,
    genders: list[str] | None = None,
    age_groups: list[str] | None = None,
    conditions: list[str] | None = None,
    date_range: tuple[Any, Any] | None = None,
    extra_filters: dict[str, list[str]] | None = None,
) -> pd.DataFrame:
    """Filter a DataFrame safely using selected dashboard filter values."""
    filtered = df.copy()

    gender_col = resolve_column(filtered, col_map, "gender")
    if gender_col and genders:
        filtered = filtered[filtered[gender_col].astype(str).isin(genders)]

    age_col = resolve_column(filtered, col_map, "age")
    if age_col and age_groups:
        ag = assign_age_groups(filtered[age_col])
        filtered = filtered[ag.isin(age_groups)]

    cond_col = resolve_column(filtered, col_map, "medical_condition")
    if cond_col and conditions:
        filtered = filtered[filtered[cond_col].astype(str).isin(conditions)]

    adm_col = resolve_column(filtered, col_map, "admission_date")
    if adm_col and date_range and len(date_range) == 2:
        start_dt = pd.to_datetime(date_range[0], errors="coerce")
        end_dt = pd.to_datetime(date_range[1], errors="coerce")
        if pd.notna(start_dt) and pd.notna(end_dt):
            parsed = parse_mixed_dates(filtered[adm_col])
            filtered = filtered[(parsed >= start_dt) & (parsed <= end_dt)]

    if extra_filters:
        for col, allowed in extra_filters.items():
            if col in filtered.columns and allowed:
                filtered = filtered[filtered[col].astype(str).isin(allowed)]

    return filtered


def calculate_numeric_statistics(series: pd.Series) -> dict[str, Any]:
    """Compute comprehensive descriptive statistics for a single numeric Series."""
    total_n = int(len(series))
    numeric = pd.to_numeric(series, errors="coerce")
    valid = numeric.dropna()
    missing_n = int(total_n - len(valid))

    if valid.empty:
        return {
            "count": 0,
            "missing": missing_n,
            "mean": None,
            "median": None,
            "mode": None,
            "min": None,
            "max": None,
            "range": None,
            "std": None,
            "variance": None,
            "q1": None,
            "q3": None,
            "iqr": None,
            "p10": None,
            "p90": None,
            "p95": None,
            "skewness": None,
        }

    q1 = float(valid.quantile(0.25))
    q3 = float(valid.quantile(0.75))
    modes = valid.mode()
    mode_val = float(modes.iloc[0]) if not modes.empty else None
    std_val = float(valid.std(ddof=1)) if len(valid) > 1 else 0.0
    var_val = float(valid.var(ddof=1)) if len(valid) > 1 else 0.0
    skew_val = float(valid.skew()) if len(valid) > 2 else 0.0

    return {
        "count": int(len(valid)),
        "missing": missing_n,
        "mean": round(float(valid.mean()), 2),
        "median": round(float(valid.median()), 2),
        "mode": round(mode_val, 2) if mode_val is not None else None,
        "min": round(float(valid.min()), 2),
        "max": round(float(valid.max()), 2),
        "range": round(float(valid.max() - valid.min()), 2),
        "std": round(std_val, 2),
        "variance": round(var_val, 2),
        "q1": round(q1, 2),
        "q3": round(q3, 2),
        "iqr": round(q3 - q1, 2),
        "p10": round(float(valid.quantile(0.10)), 2),
        "p90": round(float(valid.quantile(0.90)), 2),
        "p95": round(float(valid.quantile(0.95)), 2),
        "skewness": round(skew_val, 3),
    }


def calculate_all_numeric_stats(df: pd.DataFrame, cols: list[str] | None = None) -> pd.DataFrame:
    """Build a descriptive statistics table across all (or selected) numeric columns."""
    target_cols = cols if cols else [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    rows = []
    for col in target_cols:
        stats = calculate_numeric_statistics(df[col])
        stats_row = {"Column": str(col), **stats}
        rows.append(stats_row)
    return pd.DataFrame(rows)


def explain_statistic_summary(stats: dict[str, Any], col_name: str) -> list[str]:
    """Generate plain-English explanations for numeric EDA statistics."""
    if not stats or stats.get("count", 0) == 0:
        return [f"No valid numeric values are available to interpret for `{col_name}`."]

    notes: list[str] = []
    mean_v = stats["mean"]
    med_v = stats["median"]
    std_v = stats["std"]
    iqr_v = stats["iqr"]
    skew_v = stats["skewness"]

    if skew_v is not None:
        if skew_v > 0.5:
            notes.append(
                f"**Right-skewed distribution (skewness = {skew_v:.2f})**: The mean ({mean_v:,.2f}) is pulled above the median ({med_v:,.2f}) by higher values in the upper tail."
            )
        elif skew_v < -0.5:
            notes.append(
                f"**Left-skewed distribution (skewness = {skew_v:.2f})**: The mean ({mean_v:,.2f}) sits below the median ({med_v:,.2f}) due to lower values in the lower tail."
            )
        else:
            notes.append(
                f"**Approximately symmetric distribution (skewness = {skew_v:.2f})**: Mean ({mean_v:,.2f}) and median ({med_v:,.2f}) are closely aligned."
            )

    notes.append(
        f"**Typical spread**: The middle 50% of records fall between Q1 = **{stats['q1']:,.2f}** and Q3 = **{stats['q3']:,.2f}** (IQR = {iqr_v:,.2f}; standard deviation = {std_v:,.2f})."
    )
    notes.append(
        f"**Observed range**: Values span from **{stats['min']:,.2f}** to **{stats['max']:,.2f}**, with 90% of values at or below **{stats['p90']:,.2f}**."
    )
    return notes


def calculate_frequency_distribution(
    series: pd.Series, top_n: int | None = None, include_missing: bool = False
) -> pd.DataFrame:
    """Compute counts, percentage share, and cumulative percentage for a categorical Series."""
    s = series.fillna("Missing") if include_missing else series.dropna()
    if s.empty:
        return pd.DataFrame(columns=["Category", "Count", "Percentage (%)", "Cumulative (%)"])

    vc = s.astype(str).value_counts()
    if top_n is not None and top_n > 0:
        vc = vc.head(top_n)

    total = int(s.shape[0])
    pct = (vc / total) * 100
    result = pd.DataFrame(
        {
            "Category": vc.index.astype(str),
            "Count": vc.values.astype(int),
            "Percentage (%)": pct.round(2).values,
            "Cumulative (%)": pct.cumsum().round(2).values,
        }
    )
    return result


def calculate_correlation_matrix(
    df: pd.DataFrame, cols: list[str] | None = None, method: str = "pearson"
) -> pd.DataFrame:
    """Calculate numeric correlation matrix (pearson or spearman)."""
    target_cols = cols if cols else [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    if len(target_cols) < 2:
        return pd.DataFrame()
    numeric_df = df[target_cols].apply(pd.to_numeric, errors="coerce")
    # Drop constant columns to avoid NaN rows/cols
    valid_cols = [c for c in numeric_df.columns if numeric_df[c].nunique(dropna=True) > 1]
    if len(valid_cols) < 2:
        return pd.DataFrame()
    return numeric_df[valid_cols].corr(method=method).round(3)


def analyze_patient_demographics(
    df: pd.DataFrame, col_map: dict[str, str | None] | None = None
) -> dict[str, Any]:
    """Build demographic summary tables strictly from available fields."""
    age_col = resolve_column(df, col_map, "age")
    gender_col = resolve_column(df, col_map, "gender")
    ins_col = resolve_column(df, col_map, "insurance_provider")

    result: dict[str, Any] = {
        "has_age": bool(age_col),
        "has_gender": bool(gender_col),
        "has_insurance": bool(ins_col),
        "age_stats": None,
        "age_group_df": pd.DataFrame(),
        "gender_df": pd.DataFrame(),
        "age_by_gender_df": pd.DataFrame(),
        "age_group_gender_ct": pd.DataFrame(),
        "insurance_df": pd.DataFrame(),
    }

    if age_col:
        valid_ages = pd.to_numeric(df[age_col], errors="coerce")
        valid_ages = valid_ages[(valid_ages > 0) & (valid_ages <= 120)]
        result["age_stats"] = calculate_numeric_statistics(valid_ages)

        groups = assign_age_groups(df[age_col]).dropna()
        if not groups.empty:
            counts = groups.value_counts().reindex(AGE_GROUP_ORDER, fill_value=0)
            total = int(counts.sum())
            result["age_group_df"] = pd.DataFrame(
                {
                    "Age Group": counts.index,
                    "Count": counts.values.astype(int),
                    "Percentage (%)": ((counts / total) * 100).round(2).values if total > 0 else 0.0,
                }
            )

    if gender_col:
        result["gender_df"] = calculate_frequency_distribution(df[gender_col])

    if age_col and gender_col:
        temp = df[[age_col, gender_col]].copy()
        temp[age_col] = pd.to_numeric(temp[age_col], errors="coerce")
        temp = temp[(temp[age_col] > 0) & (temp[age_col] <= 120)].dropna(subset=[age_col, gender_col])
        if not temp.empty:
            summary = (
                temp.groupby(gender_col, as_index=False)[age_col]
                .agg(Count="count", Mean_Age="mean", Median_Age="median", Min_Age="min", Max_Age="max")
                .round(1)
            )
            result["age_by_gender_df"] = summary

            temp["Age Group"] = assign_age_groups(temp[age_col])
            ct = pd.crosstab(temp["Age Group"], temp[gender_col]).reindex(
                index=AGE_GROUP_ORDER, fill_value=0
            )
            result["age_group_gender_ct"] = ct

    if ins_col:
        result["insurance_df"] = calculate_frequency_distribution(df[ins_col])

    return result


def analyze_admissions(
    df: pd.DataFrame, col_map: dict[str, str | None] | None = None
) -> dict[str, Any]:
    """Build temporal and categorical admission analytics from actual date columns."""
    adm_col = resolve_column(df, col_map, "admission_date")
    type_col = resolve_column(df, col_map, "admission_type")
    dept_col = resolve_column(df, col_map, "department")
    los_col = resolve_column(df, col_map, "length_of_stay")
    bill_col = resolve_column(df, col_map, "billing_amount")

    result: dict[str, Any] = {
        "total_records": int(len(df)),
        "has_dates": bool(adm_col),
        "valid_date_count": 0,
        "missing_or_invalid_dates": 0,
        "monthly_trend": pd.DataFrame(),
        "yearly_trend": pd.DataFrame(),
        "dow_df": pd.DataFrame(),
        "month_seasonality": pd.DataFrame(),
        "admission_type_df": pd.DataFrame(),
        "department_df": pd.DataFrame(),
        "los_by_type": pd.DataFrame(),
    }

    if adm_col:
        parsed = parse_mixed_dates(df[adm_col])
        valid_dates = parsed.dropna()
        result["valid_date_count"] = int(len(valid_dates))
        result["missing_or_invalid_dates"] = int(len(df) - len(valid_dates))

        if not valid_dates.empty:
            monthly = (
                valid_dates.dt.to_period("M")
                .value_counts()
                .sort_index()
                .rename_axis("Month_Period")
                .reset_index(name="Admissions")
            )
            monthly["Month"] = monthly["Month_Period"].astype(str)
            result["monthly_trend"] = monthly[["Month", "Admissions"]]

            yearly = (
                valid_dates.dt.year.value_counts()
                .sort_index()
                .rename_axis("Year")
                .reset_index(name="Admissions")
            )
            yearly["Year"] = yearly["Year"].astype(str)
            result["yearly_trend"] = yearly

            dow_counts = valid_dates.dt.day_name().value_counts().reindex(DAY_OF_WEEK_ORDER, fill_value=0)
            result["dow_df"] = pd.DataFrame(
                {"Day": dow_counts.index, "Admissions": dow_counts.values.astype(int)}
            )

            month_counts = (
                valid_dates.dt.strftime("%b")
                .value_counts()
                .reindex(MONTH_NAME_ORDER, fill_value=0)
            )
            result["month_seasonality"] = pd.DataFrame(
                {"Month": month_counts.index, "Admissions": month_counts.values.astype(int)}
            )

    if type_col:
        result["admission_type_df"] = calculate_frequency_distribution(df[type_col])

    if dept_col:
        result["department_df"] = calculate_frequency_distribution(df[dept_col])

    if type_col and (los_col or bill_col):
        temp = df.copy()
        agg_dict: dict[str, tuple[str, str]] = {"Admissions": (type_col, "count")}
        if los_col:
            temp[los_col] = pd.to_numeric(temp[los_col], errors="coerce")
            agg_dict["Avg_LOS_Days"] = (los_col, "mean")
        if bill_col:
            temp[bill_col] = pd.to_numeric(temp[bill_col], errors="coerce")
            agg_dict["Avg_Billing"] = (bill_col, "mean")
        result["los_by_type"] = (
            temp.dropna(subset=[type_col])
            .groupby(type_col, as_index=False)
            .agg(**agg_dict)
            .round(2)
            .sort_values("Admissions", ascending=False)
        )

    return result


def analyze_medical_conditions(
    df: pd.DataFrame, col_map: dict[str, str | None] | None = None
) -> dict[str, Any]:
    """Build medical condition frequency and demographic breakdown tables."""
    cond_col = resolve_column(df, col_map, "medical_condition")
    age_col = resolve_column(df, col_map, "age")
    gender_col = resolve_column(df, col_map, "gender")
    los_col = resolve_column(df, col_map, "length_of_stay")
    bill_col = resolve_column(df, col_map, "billing_amount")
    type_col = resolve_column(df, col_map, "admission_type")

    result: dict[str, Any] = {
        "has_condition": bool(cond_col),
        "condition_df": pd.DataFrame(),
        "condition_metrics_df": pd.DataFrame(),
        "cond_age_ct": pd.DataFrame(),
        "cond_gender_ct": pd.DataFrame(),
        "cond_type_ct": pd.DataFrame(),
    }
    if not cond_col:
        return result

    freq = calculate_frequency_distribution(df[cond_col])
    result["condition_df"] = freq

    temp = df.dropna(subset=[cond_col]).copy()
    if temp.empty:
        return result

    if los_col or bill_col:
        agg_dict: dict[str, tuple[str, str]] = {"Cases": (cond_col, "count")}
        if age_col:
            temp[age_col] = pd.to_numeric(temp[age_col], errors="coerce")
            agg_dict["Avg_Age"] = (age_col, "mean")
        if los_col:
            temp[los_col] = pd.to_numeric(temp[los_col], errors="coerce")
            agg_dict["Avg_LOS_Days"] = (los_col, "mean")
        if bill_col:
            temp[bill_col] = pd.to_numeric(temp[bill_col], errors="coerce")
            agg_dict["Avg_Billing"] = (bill_col, "mean")
            agg_dict["Total_Billing"] = (bill_col, "sum")
        result["condition_metrics_df"] = (
            temp.groupby(cond_col, as_index=False)
            .agg(**agg_dict)
            .round(2)
            .sort_values("Cases", ascending=False)
        )

    if age_col:
        temp["Age Group"] = assign_age_groups(temp[age_col])
        valid_ct = temp.dropna(subset=["Age Group"])
        if not valid_ct.empty:
            result["cond_age_ct"] = pd.crosstab(valid_ct[cond_col], valid_ct["Age Group"]).reindex(
                columns=AGE_GROUP_ORDER, fill_value=0
            )

    if gender_col:
        valid_g = temp.dropna(subset=[gender_col])
        if not valid_g.empty:
            result["cond_gender_ct"] = pd.crosstab(valid_g[cond_col], valid_g[gender_col])

    if type_col:
        valid_t = temp.dropna(subset=[type_col])
        if not valid_t.empty:
            result["cond_type_ct"] = pd.crosstab(valid_t[cond_col], valid_t[type_col])

    return result

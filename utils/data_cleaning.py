"""Non-destructive data cleaning, validation, and outlier detection utilities."""

from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd

from utils.data_loader import resolve_column

GENDER_STANDARD_MAP: dict[str, str] = {
    "m": "Male",
    "male": "Male",
    "man": "Male",
    "boy": "Male",
    "f": "Female",
    "female": "Female",
    "woman": "Female",
    "girl": "Female",
    "other": "Other",
    "non-binary": "Other",
    "nonbinary": "Other",
    "nb": "Other",
    "o": "Other",
}

YES_NO_MAP: dict[str, str] = {
    "y": "Yes",
    "yes": "Yes",
    "true": "Yes",
    "1": "Yes",
    "n": "No",
    "no": "No",
    "false": "No",
    "0": "No",
}


def standardize_column_name(col: str) -> str:
    """Convert a column name into clean snake_case."""
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", str(col).strip().lower())
    return re.sub(r"_+", "_", cleaned).strip("_")


def parse_mixed_dates(series: pd.Series) -> pd.Series:
    """Parse mixed date strings (YYYY-MM-DD, DD/MM/YYYY, etc.) safely to datetime64."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return series.copy()

    # Replace common placeholder strings with NaN before parsing
    cleaned = series.copy()
    if not pd.api.types.is_numeric_dtype(cleaned):
        cleaned = cleaned.astype("object").where(cleaned.notna(), np.nan)
        cleaned = cleaned.replace(
            {
                "": np.nan,
                " ": np.nan,
                "N/A": np.nan,
                "n/a": np.nan,
                "NA": np.nan,
                "null": np.nan,
                "NULL": np.nan,
                "None": np.nan,
                "-": np.nan,
            }
        )

    iso_mask = cleaned.astype(str).str.match(r"^\d{4}-\d{2}-\d{2}")
    result = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")

    if iso_mask.any():
        result.loc[iso_mask] = pd.to_datetime(
            cleaned.loc[iso_mask], format="mixed", dayfirst=False, errors="coerce"
        )
    non_iso = cleaned.notna() & (~iso_mask)
    if non_iso.any():
        result.loc[non_iso] = pd.to_datetime(
            cleaned.loc[non_iso], format="mixed", dayfirst=True, errors="coerce"
        )
    return result


def detect_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    """Return a summary of missing value counts and percentages per column."""
    total = len(df)
    missing_counts = df.isna().sum()
    summary = pd.DataFrame(
        {
            "Column": [str(c) for c in df.columns],
            "Missing Count": [int(missing_counts[c]) for c in df.columns],
            "Missing (%)": [
                round((int(missing_counts[c]) / total) * 100, 2) if total > 0 else 0.0
                for c in df.columns
            ],
            "Data Type": [str(df[c].dtype) for c in df.columns],
        }
    )
    return summary.sort_values(by=["Missing Count", "Column"], ascending=[False, True]).reset_index(
        drop=True
    )


def detect_duplicates(df: pd.DataFrame) -> dict[str, Any]:
    """Identify exact duplicate rows without modifying the input DataFrame."""
    dup_mask = df.duplicated(keep="first")
    dup_all_mask = df.duplicated(keep=False)
    return {
        "duplicate_count": int(dup_mask.sum()),
        "duplicate_pct": round((int(dup_mask.sum()) / len(df)) * 100, 2) if len(df) > 0 else 0.0,
        "sample_duplicates": df.loc[dup_all_mask].head(25).copy(),
    }


def _normalize_text_value(val: Any, is_gender: bool = False, is_yesno: bool = False) -> Any:
    """Trim whitespace, collapse spaces, and harmonize casing/abbreviations."""
    if pd.isna(val):
        return np.nan
    text = re.sub(r"\s+", " ", str(val).strip())
    if text == "" or text.lower() in {"na", "n/a", "null", "none", "nan"}:
        return np.nan
    key = text.lower()
    if is_gender and key in GENDER_STANDARD_MAP:
        return GENDER_STANDARD_MAP[key]
    if is_yesno and key in YES_NO_MAP:
        return YES_NO_MAP[key]
    return text.title()


def detect_inconsistent_categories(
    df: pd.DataFrame, col_map: dict[str, str | None] | None = None
) -> list[dict[str, Any]]:
    """Detect categorical columns with casing, whitespace, or abbreviation inconsistencies."""
    gender_col = resolve_column(df, col_map, "gender")
    readm_col = resolve_column(df, col_map, "readmission")
    id_cols = {
        resolve_column(df, col_map, "admission_id"),
        resolve_column(df, col_map, "patient_id"),
        resolve_column(df, col_map, "admission_date"),
        resolve_column(df, col_map, "discharge_date"),
    }

    findings: list[dict[str, Any]] = []
    for col in df.columns:
        if col in id_cols or pd.api.types.is_numeric_dtype(df[col]) or pd.api.types.is_datetime64_any_dtype(df[col]):
            continue
        series = df[col].dropna()
        if series.empty or series.nunique() > 50:
            continue

        is_gender = col == gender_col
        is_yesno = col == readm_col
        raw_unique = sorted(set(series.astype(str).tolist()))
        norm_series = series.map(lambda v: _normalize_text_value(v, is_gender, is_yesno))
        norm_unique = sorted(set(norm_series.dropna().astype(str).tolist()))

        # Detect any value that changes upon normalization OR reduces unique count
        changed_mask = series.astype(str) != norm_series.astype(str)
        changed_count = int(changed_mask.sum())
        if changed_count > 0 or len(raw_unique) > len(norm_unique):
            findings.append(
                {
                    "Column": str(col),
                    "Raw Unique": len(raw_unique),
                    "Standardized Unique": len(norm_unique),
                    "Affected Rows": changed_count,
                    "Raw Variants": ", ".join(repr(x) for x in raw_unique[:10]),
                }
            )
    return findings


def detect_outliers_iqr(series: pd.Series, factor: float = 1.5) -> dict[str, Any]:
    """Detect statistical outliers in a numeric Series using the IQR fence method."""
    numeric = pd.to_numeric(series, errors="coerce").dropna()
    if len(numeric) < 4:
        return {
            "count": 0,
            "pct": 0.0,
            "q1": None,
            "q3": None,
            "iqr": None,
            "lower_bound": None,
            "upper_bound": None,
            "mask": pd.Series(False, index=series.index),
        }

    q1 = float(numeric.quantile(0.25))
    q3 = float(numeric.quantile(0.75))
    iqr = q3 - q1
    lower = q1 - factor * iqr
    upper = q3 + factor * iqr

    full_num = pd.to_numeric(series, errors="coerce")
    mask = (full_num < lower) | (full_num > upper)
    count = int(mask.sum())
    return {
        "count": count,
        "pct": round((count / len(numeric)) * 100, 2) if len(numeric) > 0 else 0.0,
        "q1": round(q1, 2),
        "q3": round(q3, 2),
        "iqr": round(iqr, 2),
        "lower_bound": round(lower, 2),
        "upper_bound": round(upper, 2),
        "mask": mask.fillna(False),
    }


def detect_invalid_values(
    df: pd.DataFrame, col_map: dict[str, str | None] | None = None
) -> dict[str, int]:
    """Count domain-invalid values across mapped healthcare columns."""
    issues: dict[str, int] = {}

    age_col = resolve_column(df, col_map, "age")
    if age_col:
        ages = pd.to_numeric(df[age_col], errors="coerce")
        issues["invalid_age"] = int(((ages <= 0) | (ages > 120)).sum())

    bill_col = resolve_column(df, col_map, "billing_amount")
    if bill_col:
        bills = pd.to_numeric(df[bill_col], errors="coerce")
        issues["negative_billing"] = int((bills < 0).sum())

    los_col = resolve_column(df, col_map, "length_of_stay")
    if los_col:
        los = pd.to_numeric(df[los_col], errors="coerce")
        issues["negative_los"] = int((los < 0).sum())

    bp_col = resolve_column(df, col_map, "blood_pressure")
    if bp_col:
        bp = pd.to_numeric(df[bp_col], errors="coerce")
        issues["invalid_bp"] = int(((bp < 50) | (bp > 260)).sum())

    adm_col = resolve_column(df, col_map, "admission_date")
    dis_col = resolve_column(df, col_map, "discharge_date")
    if adm_col:
        raw_non_null = df[adm_col].notna()
        parsed_adm = parse_mixed_dates(df[adm_col])
        issues["invalid_admission_date"] = int((raw_non_null & parsed_adm.isna()).sum())
    if dis_col:
        raw_non_null = df[dis_col].notna()
        parsed_dis = parse_mixed_dates(df[dis_col])
        issues["invalid_discharge_date"] = int((raw_non_null & parsed_dis.isna()).sum())
    if adm_col and dis_col:
        parsed_adm = parse_mixed_dates(df[adm_col])
        parsed_dis = parse_mixed_dates(df[dis_col])
        issues["discharge_before_admission"] = int((parsed_dis < parsed_adm).sum())

    return issues


def validate_dataset(
    df: pd.DataFrame, col_map: dict[str, str | None] | None = None
) -> pd.DataFrame:
    """Run structured data-quality validation checks and return a status table."""
    checks: list[dict[str, str]] = []

    def add(check: str, status: str, detail: str) -> None:
        checks.append({"Check": check, "Status": status, "Details": detail})

    add(
        "Non-empty dataset",
        "PASS" if len(df) > 0 and df.shape[1] > 0 else "FAIL",
        f"{len(df):,} rows and {df.shape[1]} columns",
    )

    dup_count = int(df.duplicated().sum())
    add(
        "Duplicate rows",
        "PASS" if dup_count == 0 else "WARN",
        f"{dup_count:,} exact duplicate row(s) detected",
    )

    total_cells = df.shape[0] * df.shape[1]
    total_missing = int(df.isna().sum().sum())
    miss_pct = (total_missing / total_cells) * 100 if total_cells > 0 else 0.0
    add(
        "Missing values",
        "PASS" if total_missing == 0 else ("WARN" if miss_pct < 10 else "FAIL"),
        f"{total_missing:,} missing cells ({miss_pct:.2f}%)",
    )

    invalid = detect_invalid_values(df, col_map)
    for key, label in [
        ("invalid_age", "Age range (1–120)"),
        ("negative_billing", "Non-negative billing"),
        ("negative_los", "Non-negative length of stay"),
        ("invalid_bp", "Systolic BP range (50–260)"),
        ("invalid_admission_date", "Valid admission dates"),
        ("invalid_discharge_date", "Valid discharge dates"),
        ("discharge_before_admission", "Discharge >= Admission date"),
    ]:
        if key in invalid:
            count = invalid[key]
            add(label, "PASS" if count == 0 else "WARN", f"{count:,} invalid record(s)")

    inconsistent = detect_inconsistent_categories(df, col_map)
    add(
        "Categorical consistency",
        "PASS" if not inconsistent else "WARN",
        (
            "All categorical labels look consistent"
            if not inconsistent
            else f"{len(inconsistent)} column(s) have casing/whitespace/abbreviation drift"
        ),
    )

    return pd.DataFrame(checks)


def compare_datasets(before_df: pd.DataFrame, after_df: pd.DataFrame) -> pd.DataFrame:
    """Build a side-by-side before-and-after cleaning metrics comparison table."""
    def stats(frame: pd.DataFrame) -> dict[str, float]:
        cells = frame.shape[0] * frame.shape[1]
        missing = int(frame.isna().sum().sum())
        return {
            "rows": int(frame.shape[0]),
            "cols": int(frame.shape[1]),
            "missing": missing,
            "missing_pct": round((missing / cells) * 100, 2) if cells > 0 else 0.0,
            "duplicates": int(frame.duplicated().sum()),
            "memory_kb": round(float(frame.memory_usage(deep=True).sum()) / 1024, 2),
        }

    b = stats(before_df)
    a = stats(after_df)

    rows = [
        ("Total Rows", int(b["rows"]), int(a["rows"]), int(a["rows"] - b["rows"])),
        ("Total Columns", int(b["cols"]), int(a["cols"]), int(a["cols"] - b["cols"])),
        ("Missing Cells", int(b["missing"]), int(a["missing"]), int(a["missing"] - b["missing"])),
        ("Missing (%)", f"{b['missing_pct']:.2f}%", f"{a['missing_pct']:.2f}%", f"{a['missing_pct'] - b['missing_pct']:+.2f}%"),
        ("Exact Duplicates", int(b["duplicates"]), int(a["duplicates"]), int(a["duplicates"] - b["duplicates"])),
        ("Memory (KB)", f"{b['memory_kb']:.2f}", f"{a['memory_kb']:.2f}", f"{a['memory_kb'] - b['memory_kb']:+.2f}"),
    ]
    return pd.DataFrame(rows, columns=["Metric", "Before Cleaning", "After Cleaning", "Change"])


def clean_dataset(
    raw_df: pd.DataFrame,
    options: dict[str, Any] | None = None,
    col_map: dict[str, str | None] | None = None,
) -> tuple[pd.DataFrame, list[str], dict[str, Any]]:
    """Apply a configurable, non-destructive cleaning pipeline to raw_df.

    Returns:
        cleaned_df: New cleaned DataFrame (raw_df is never modified).
        cleaning_log: Human-readable list describing every change performed.
        updated_col_map: Column map aligned with cleaned_df column names.
    """
    opts = {
        "remove_duplicates": True,
        "standardize_columns": False,
        "standardize_categories": True,
        "convert_dates": True,
        "convert_numeric": True,
        "invalid_value_strategy": "set_to_null",  # 'none' | 'set_to_null' | 'drop_rows'
        "drop_invalid_dates": False,
        "numeric_missing_strategy": "median",  # 'none' | 'median' | 'mean' | 'zero' | 'drop_rows'
        "categorical_missing_strategy": "unknown",  # 'none' | 'mode' | 'unknown' | 'drop_rows'
        "recalculate_los": True,
        "outlier_strategy": "none",  # 'none' | 'cap' | 'drop_rows'
        "outlier_columns": [],
    }
    if options:
        opts.update(options)

    df = raw_df.copy()
    log: list[str] = []
    active_map: dict[str, str | None] = dict(col_map) if col_map else {}

    # 1. Optional column name standardization
    if opts["standardize_columns"]:
        rename_dict: dict[str, str] = {}
        seen: dict[str, int] = {}
        for col in df.columns:
            new_name = standardize_column_name(str(col)) or "column"
            if new_name in seen:
                seen[new_name] += 1
                new_name = f"{new_name}_{seen[new_name]}"
            else:
                seen[new_name] = 0
            rename_dict[col] = new_name
        df = df.rename(columns=rename_dict)
        active_map = {k: (rename_dict.get(v, v) if v else None) for k, v in active_map.items()}
        log.append(f"Standardized {len(rename_dict)} column name(s) to snake_case.")

    # 2. Remove exact duplicates
    if opts["remove_duplicates"]:
        before = len(df)
        df = df.drop_duplicates(keep="first").reset_index(drop=True)
        removed = before - len(df)
        log.append(f"Removed {removed:,} exact duplicate row(s)." if removed else "No exact duplicate rows found.")

    # 3. Standardize categorical strings
    if opts["standardize_categories"]:
        gender_col = resolve_column(df, active_map, "gender")
        readm_col = resolve_column(df, active_map, "readmission")
        skip_cols = {
            resolve_column(df, active_map, "admission_id"),
            resolve_column(df, active_map, "patient_id"),
            resolve_column(df, active_map, "admission_date"),
            resolve_column(df, active_map, "discharge_date"),
            "Data_Source",
            "data_source",
        }
        total_cells_fixed = 0
        cols_touched = 0
        for col in df.columns:
            if col in skip_cols or pd.api.types.is_numeric_dtype(df[col]) or pd.api.types.is_datetime64_any_dtype(df[col]):
                continue
            orig = df[col].copy()
            is_gender = col == gender_col
            is_yesno = col == readm_col
            normalized = orig.map(lambda v: _normalize_text_value(v, is_gender, is_yesno))
            diff_mask = orig.notna() & (orig.astype(str) != normalized.astype(str))
            changed = int(diff_mask.sum())
            if changed > 0:
                df[col] = normalized
                total_cells_fixed += changed
                cols_touched += 1
        log.append(
            f"Standardized {total_cells_fixed:,} categorical value(s) across {cols_touched} column(s)."
            if total_cells_fixed
            else "No inconsistent categorical values required standardization."
        )

    # 4. Safe numeric type conversion for mapped numeric fields
    if opts["convert_numeric"]:
        converted_num: list[str] = []
        for field in ("age", "length_of_stay", "billing_amount", "blood_pressure"):
            col = resolve_column(df, active_map, field)
            if col and not pd.api.types.is_numeric_dtype(df[col]):
                df[col] = pd.to_numeric(df[col], errors="coerce")
                converted_num.append(col)
        if converted_num:
            log.append(f"Converted numeric columns: {', '.join(converted_num)}.")

    # 5. Safe mixed-format date parsing
    adm_col = resolve_column(df, active_map, "admission_date")
    dis_col = resolve_column(df, active_map, "discharge_date")
    if opts["convert_dates"]:
        date_notes: list[str] = []
        for col in (adm_col, dis_col):
            if col:
                before_non_null = int(df[col].notna().sum())
                df[col] = parse_mixed_dates(df[col])
                after_non_null = int(df[col].notna().sum())
                failed = before_non_null - after_non_null
                date_notes.append(f"{col} ({failed} unparseable -> NaT)" if failed else col)
        if date_notes:
            log.append(f"Parsed date columns to datetime64: {', '.join(date_notes)}.")

    # 6. Domain invalid value handling
    inv_strategy = opts["invalid_value_strategy"]
    if inv_strategy in {"set_to_null", "drop_rows"}:
        invalid_mask = pd.Series(False, index=df.index)
        age_col = resolve_column(df, active_map, "age")
        bill_col = resolve_column(df, active_map, "billing_amount")
        los_col = resolve_column(df, active_map, "length_of_stay")
        bp_col = resolve_column(df, active_map, "blood_pressure")

        affected_details: list[str] = []
        if age_col:
            m = (pd.to_numeric(df[age_col], errors="coerce") <= 0) | (pd.to_numeric(df[age_col], errors="coerce") > 120)
            m = m.fillna(False)
            if m.any():
                affected_details.append(f"{age_col}: {int(m.sum())}")
                if inv_strategy == "set_to_null":
                    df.loc[m, age_col] = np.nan
                invalid_mask |= m

        if bill_col:
            m = (pd.to_numeric(df[bill_col], errors="coerce") < 0).fillna(False)
            if m.any():
                affected_details.append(f"{bill_col}: {int(m.sum())}")
                if inv_strategy == "set_to_null":
                    df.loc[m, bill_col] = np.nan
                invalid_mask |= m

        if bp_col:
            m = ((pd.to_numeric(df[bp_col], errors="coerce") < 50) | (pd.to_numeric(df[bp_col], errors="coerce") > 260)).fillna(False)
            if m.any():
                affected_details.append(f"{bp_col}: {int(m.sum())}")
                if inv_strategy == "set_to_null":
                    df.loc[m, bp_col] = np.nan
                invalid_mask |= m

        if adm_col and dis_col and pd.api.types.is_datetime64_any_dtype(df[adm_col]) and pd.api.types.is_datetime64_any_dtype(df[dis_col]):
            m = (df[dis_col] < df[adm_col]).fillna(False)
            if m.any():
                affected_details.append(f"discharge<admission: {int(m.sum())}")
                if inv_strategy == "set_to_null":
                    df.loc[m, dis_col] = pd.NaT
                    if los_col:
                        df.loc[m, los_col] = np.nan
                invalid_mask |= m
        elif los_col:
            m = (pd.to_numeric(df[los_col], errors="coerce") < 0).fillna(False)
            if m.any():
                affected_details.append(f"{los_col}: {int(m.sum())}")
                if inv_strategy == "set_to_null":
                    df.loc[m, los_col] = np.nan
                invalid_mask |= m

        if inv_strategy == "drop_rows" and invalid_mask.any():
            before = len(df)
            df = df.loc[~invalid_mask].reset_index(drop=True)
            log.append(
                f"Dropped {before - len(df):,} row(s) with invalid values ({', '.join(affected_details)})."
            )
        elif affected_details:
            log.append(
                f"Replaced invalid values with missing (NaN/NaT) for: {', '.join(affected_details)}."
            )

    # 7. Optional drop rows with missing admission date
    if opts["drop_invalid_dates"] and adm_col:
        before = len(df)
        df = df.dropna(subset=[adm_col]).reset_index(drop=True)
        dropped = before - len(df)
        if dropped:
            log.append(f"Dropped {dropped:,} row(s) missing valid '{adm_col}'.")

    # 8. Recalculate Length of Stay from valid dates where missing
    los_col = resolve_column(df, active_map, "length_of_stay")
    if (
        opts["recalculate_los"]
        and adm_col
        and dis_col
        and los_col
        and pd.api.types.is_datetime64_any_dtype(df[adm_col])
        and pd.api.types.is_datetime64_any_dtype(df[dis_col])
    ):
        computed = (df[dis_col] - df[adm_col]).dt.days
        fillable = df[los_col].isna() & computed.notna() & (computed >= 0)
        if fillable.any():
            df.loc[fillable, los_col] = computed.loc[fillable]
            log.append(f"Recalculated {int(fillable.sum()):,} missing '{los_col}' value(s) from dates.")

    # 9. Outlier handling (IQR)
    out_strategy = opts["outlier_strategy"]
    target_outlier_cols = opts["outlier_columns"] or []
    if out_strategy in {"cap", "drop_rows"} and target_outlier_cols:
        total_out = 0
        out_cols_done: list[str] = []
        drop_mask = pd.Series(False, index=df.index)
        for col in target_outlier_cols:
            if col not in df.columns or not pd.api.types.is_numeric_dtype(df[col]):
                continue
            info = detect_outliers_iqr(df[col])
            if info["count"] == 0:
                continue
            total_out += info["count"]
            out_cols_done.append(col)
            if out_strategy == "cap":
                df[col] = df[col].clip(lower=info["lower_bound"], upper=info["upper_bound"])
            else:
                drop_mask |= info["mask"]
        if out_strategy == "drop_rows" and drop_mask.any():
            before = len(df)
            df = df.loc[~drop_mask].reset_index(drop=True)
            log.append(f"Dropped {before - len(df):,} IQR outlier row(s) from: {', '.join(out_cols_done)}.")
        elif out_strategy == "cap" and out_cols_done:
            log.append(f"Capped {total_out:,} IQR outlier value(s) in: {', '.join(out_cols_done)}.")

    # 10. Handle missing values
    num_strat = opts["numeric_missing_strategy"]
    cat_strat = opts["categorical_missing_strategy"]

    numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    cat_cols = [
        c
        for c in df.columns
        if c not in numeric_cols and not pd.api.types.is_datetime64_any_dtype(df[c])
    ]

    if num_strat == "drop_rows" and numeric_cols:
        before = len(df)
        df = df.dropna(subset=numeric_cols).reset_index(drop=True)
        removed = before - len(df)
        if removed:
            log.append(f"Dropped {removed:,} row(s) containing missing numeric values.")
    elif num_strat in {"median", "mean", "zero"}:
        filled_num = 0
        for col in numeric_cols:
            miss_n = int(df[col].isna().sum())
            if miss_n == 0:
                continue
            if num_strat == "median":
                fill_val = df[col].median()
            elif num_strat == "mean":
                fill_val = df[col].mean()
            else:
                fill_val = 0.0
            if pd.isna(fill_val):
                continue
            df[col] = df[col].fillna(round(float(fill_val), 2))
            filled_num += miss_n
        if filled_num:
            log.append(f"Imputed {filled_num:,} missing numeric cell(s) using {num_strat}.")

    if cat_strat == "drop_rows" and cat_cols:
        before = len(df)
        df = df.dropna(subset=cat_cols).reset_index(drop=True)
        removed = before - len(df)
        if removed:
            log.append(f"Dropped {removed:,} row(s) containing missing categorical values.")
    elif cat_strat in {"mode", "unknown"}:
        filled_cat = 0
        for col in cat_cols:
            miss_n = int(df[col].isna().sum())
            if miss_n == 0:
                continue
            if cat_strat == "mode":
                mode_vals = df[col].dropna().mode()
                fill_val = str(mode_vals.iloc[0]) if not mode_vals.empty else "Unknown"
            else:
                fill_val = "Unknown"
            df[col] = df[col].fillna(fill_val)
            filled_cat += miss_n
        if filled_cat:
            log.append(f"Imputed {filled_cat:,} missing categorical cell(s) using '{cat_strat}'.")

    # Round Age cleanly if numeric with no nulls
    age_col = resolve_column(df, active_map, "age")
    if age_col and pd.api.types.is_numeric_dtype(df[age_col]) and df[age_col].notna().all():
        df[age_col] = df[age_col].round(0).astype(int)

    comparison = compare_datasets(raw_df, df)
    summary = {
        "rows_before": len(raw_df),
        "rows_after": len(df),
        "missing_before": int(raw_df.isna().sum().sum()),
        "missing_after": int(df.isna().sum().sum()),
        "duplicates_before": int(raw_df.duplicated().sum()),
        "duplicates_after": int(df.duplicated().sum()),
        "comparison_table": comparison,
        "column_map": active_map,
    }
    return df, log, summary

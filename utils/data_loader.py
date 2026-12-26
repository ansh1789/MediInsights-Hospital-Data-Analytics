"""Data loading, profiling, and flexible column-mapping utilities for MediInsights."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import re
from typing import Any, BinaryIO

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATASET_PATH = PROJECT_ROOT / "data" / "synthetic_hospital_data.csv"

# Logical healthcare fields used across analytics pages.
# Keys are canonical internal names; values hold display label + matching hints.
CANONICAL_FIELDS: dict[str, dict[str, Any]] = {
    "admission_id": {
        "label": "Admission ID",
        "hints": ["admission_id", "adm_id", "visit_id", "encounter_id", "record_id"],
    },
    "patient_id": {
        "label": "Patient ID",
        "hints": ["patient_id", "pat_id", "mrn", "subject_id", "patient_code"],
    },
    "age": {
        "label": "Age",
        "hints": ["age", "patient_age", "age_years", "years"],
    },
    "gender": {
        "label": "Gender",
        "hints": ["gender", "sex", "patient_gender", "patient_sex"],
    },
    "admission_date": {
        "label": "Admission Date",
        "hints": [
            "admission_date",
            "admit_date",
            "admit_dt",
            "adm_dt",
            "date_of_admission",
            "admitted_on",
            "adm_date",
            "visit_date",
        ],
    },
    "discharge_date": {
        "label": "Discharge Date",
        "hints": [
            "discharge_date",
            "discharge_dt",
            "disch_date",
            "disch_dt",
            "date_of_discharge",
            "discharged_on",
            "exit_date",
        ],
    },
    "medical_condition": {
        "label": "Medical Condition",
        "hints": [
            "medical_condition",
            "condition",
            "diagnosis",
            "primary_diagnosis",
            "disease",
            "illness",
            "diag",
        ],
    },
    "admission_type": {
        "label": "Admission Type",
        "hints": ["admission_type", "admit_type", "visit_type", "encounter_type", "priority"],
    },
    "department": {
        "label": "Hospital Department",
        "hints": ["hospital_department", "department", "dept", "ward", "unit", "specialty"],
    },
    "length_of_stay": {
        "label": "Length of Stay (Days)",
        "hints": ["length_of_stay_days", "length_of_stay", "los_days", "los", "stay_days", "days_stayed"],
    },
    "billing_amount": {
        "label": "Billing Amount",
        "hints": ["billing_amount", "billing", "cost", "total_cost", "charges", "bill_amount", "revenue", "amount"],
    },
    "blood_pressure": {
        "label": "Blood Pressure (Systolic)",
        "hints": ["blood_pressure_systolic", "systolic_bp", "blood_pressure", "bp_systolic", "bp"],
    },
    "readmission": {
        "label": "30-Day Readmission",
        "hints": ["readmission_30_day", "readmission", "readmitted", "readmit_flag", "revisit_30d"],
    },
    "insurance_provider": {
        "label": "Insurance Provider",
        "hints": ["insurance_provider", "insurance", "payer", "plan", "coverage"],
    },
}


def _normalize_token(name: str) -> str:
    """Normalize a column header for case-insensitive fuzzy matching."""
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", str(name).strip().lower())
    return re.sub(r"_+", "_", cleaned).strip("_")


def load_default_dataset(path: Path | str = DEFAULT_DATASET_PATH) -> pd.DataFrame:
    """Load the bundled synthetic hospital dataset."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(
            f"Default synthetic dataset not found at '{file_path}'. "
            "Run `python data/generate_synthetic_data.py` to generate it."
        )
    df = pd.read_csv(file_path)
    if df.empty:
        raise ValueError("The default synthetic dataset is empty.")
    return df


def list_excel_sheets(file_obj: BinaryIO | BytesIO | Path | str) -> list[str]:
    """Return sheet names available in an uploaded Excel workbook."""
    if hasattr(file_obj, "seek"):
        file_obj.seek(0)
    try:
        excel = pd.ExcelFile(file_obj)
        return list(excel.sheet_names)
    except Exception as exc:
        raise ValueError(f"Could not read Excel workbook sheets: {exc}") from exc


def load_uploaded_file(
    file_obj: BinaryIO | BytesIO | Path | str,
    filename: str | None = None,
    sheet_name: str | int = 0,
) -> pd.DataFrame:
    """Load a CSV or Excel (.xlsx/.xls) file with friendly validation errors."""
    if filename is None:
        if isinstance(file_obj, (str, Path)):
            filename = Path(file_obj).name
        else:
            filename = getattr(file_obj, "name", "")

    ext = Path(filename).suffix.lower()
    if ext not in {".csv", ".xlsx", ".xls"}:
        raise ValueError(
            f"Unsupported file format '{ext or 'unknown'}'. Please upload a .csv, .xlsx, or .xls file."
        )

    if hasattr(file_obj, "seek"):
        file_obj.seek(0)

    try:
        if ext == ".csv":
            raw_bytes = file_obj.read() if hasattr(file_obj, "read") else Path(file_obj).read_bytes()
            if not raw_bytes or not raw_bytes.strip():
                raise ValueError("The uploaded CSV file is empty.")

            last_err: Exception | None = None
            df: pd.DataFrame | None = None
            for encoding in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
                try:
                    df = pd.read_csv(BytesIO(raw_bytes), encoding=encoding)
                    break
                except UnicodeDecodeError as err:
                    last_err = err
            if df is None:
                raise ValueError(f"Could not decode CSV text encoding: {last_err}")
        elif ext == ".xlsx":
            df = pd.read_excel(file_obj, sheet_name=sheet_name, engine="openpyxl")
        else:
            df = pd.read_excel(file_obj, sheet_name=sheet_name, engine="xlrd")
    except ValueError:
        raise
    except pd.errors.EmptyDataError as exc:
        raise ValueError("The uploaded file contains no readable columns or data.") from exc
    except Exception as exc:
        raise ValueError(f"Failed to parse '{filename}': {exc}") from exc

    if df.empty and len(df.columns) == 0:
        raise ValueError("The uploaded dataset has no columns.")
    if df.empty:
        raise ValueError("The uploaded dataset contains column headers but zero data rows.")

    # Drop completely empty unnamed index columns sometimes exported by Excel
    unnamed_empty = [
        col for col in df.columns if str(col).startswith("Unnamed:") and df[col].isna().all()
    ]
    if unnamed_empty:
        df = df.drop(columns=unnamed_empty)

    return df


def auto_detect_column_mapping(df: pd.DataFrame) -> dict[str, str | None]:
    """Automatically suggest mappings from canonical healthcare fields to actual columns."""
    norm_to_col = {_normalize_token(col): str(col) for col in df.columns}
    used_cols: set[str] = set()
    mapping: dict[str, str | None] = {}

    # Pass 1: exact normalized matches against canonical hints
    for field, meta in CANONICAL_FIELDS.items():
        matched: str | None = None
        for hint in meta["hints"]:
            norm_hint = _normalize_token(hint)
            if norm_hint in norm_to_col and norm_to_col[norm_hint] not in used_cols:
                matched = norm_to_col[norm_hint]
                break
        mapping[field] = matched
        if matched:
            used_cols.add(matched)

    # Pass 2: substring containment matches for fields still unmapped
    for field, meta in CANONICAL_FIELDS.items():
        if mapping[field] is not None:
            continue
        for hint in meta["hints"]:
            norm_hint = _normalize_token(hint)
            if len(norm_hint) < 3:
                continue
            for norm_col, raw_col in norm_to_col.items():
                if raw_col in used_cols:
                    continue
                if norm_hint in norm_col:
                    mapping[field] = raw_col
                    used_cols.add(raw_col)
                    break
            if mapping[field] is not None:
                break

    return mapping


def resolve_column(df: pd.DataFrame, col_map: dict[str, str | None] | None, field: str) -> str | None:
    """Return the active DataFrame column name for a canonical field if present."""
    if not col_map:
        return None
    col = col_map.get(field)
    if col and col in df.columns:
        return col
    return None


def get_column_overview_table(df: pd.DataFrame) -> pd.DataFrame:
    """Build a per-column metadata summary table (dtype, missing, unique, sample)."""
    total = len(df)
    rows = []
    for col in df.columns:
        series = df[col]
        missing = int(series.isna().sum())
        missing_pct = round((missing / total) * 100, 2) if total > 0 else 0.0
        non_null = series.dropna()
        sample_val = str(non_null.iloc[0]) if len(non_null) > 0 else "—"
        if len(sample_val) > 40:
            sample_val = sample_val[:37] + "..."
        rows.append(
            {
                "Column": str(col),
                "Data Type": str(series.dtype),
                "Non-Null Count": int(total - missing),
                "Missing Count": missing,
                "Missing (%)": missing_pct,
                "Unique Values": int(series.nunique(dropna=True)),
                "Sample Value": sample_val,
            }
        )
    return pd.DataFrame(rows)


def get_dataset_profile(df: pd.DataFrame) -> dict[str, Any]:
    """Return comprehensive structural metadata and summary stats for a DataFrame."""
    mem_bytes = int(df.memory_usage(deep=True).sum())
    numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    date_cols = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])]
    cat_cols = [c for c in df.columns if c not in numeric_cols and c not in date_cols]

    total_cells = int(df.shape[0] * df.shape[1])
    total_missing = int(df.isna().sum().sum())
    missing_pct = round((total_missing / total_cells) * 100, 2) if total_cells > 0 else 0.0

    numeric_summary = (
        df[numeric_cols].describe().T.round(2) if numeric_cols and len(df) > 0 else pd.DataFrame()
    )

    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "shape": df.shape,
        "column_names": [str(c) for c in df.columns],
        "memory_bytes": mem_bytes,
        "memory_kb": round(mem_bytes / 1024, 2),
        "memory_mb": round(mem_bytes / (1024 * 1024), 4),
        "duplicate_rows": int(df.duplicated().sum()),
        "total_missing": total_missing,
        "missing_pct": missing_pct,
        "numeric_columns": [str(c) for c in numeric_cols],
        "categorical_columns": [str(c) for c in cat_cols],
        "date_columns": [str(c) for c in date_cols],
        "column_overview": get_column_overview_table(df),
        "numeric_summary": numeric_summary,
    }

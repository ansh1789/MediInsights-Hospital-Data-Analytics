"""Unit tests for Phase 4: data_loader and data_cleaning modules."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import sys

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.data_cleaning import (
    clean_dataset,
    detect_duplicates,
    detect_inconsistent_categories,
    detect_invalid_values,
    detect_missing_values,
    detect_outliers_iqr,
    parse_mixed_dates,
    validate_dataset,
)
from utils.data_loader import (
    auto_detect_column_mapping,
    get_dataset_profile,
    list_excel_sheets,
    load_default_dataset,
    load_uploaded_file,
)


def test_load_default_dataset_and_profile() -> None:
    df = load_default_dataset()
    assert len(df) == 1235
    assert df.shape[1] == 15

    profile = get_dataset_profile(df)
    assert profile["rows"] == 1235
    assert profile["columns"] == 15
    assert profile["duplicate_rows"] == 35
    assert profile["total_missing"] > 0
    assert not profile["column_overview"].empty
    assert not profile["numeric_summary"].empty


def test_column_mapping_handles_custom_names() -> None:
    custom = pd.DataFrame(
        {
            "pat_id": ["P1", "P2"],
            "Patient Age": [34, 52],
            "Sex": ["M", "F"],
            "Primary Diagnosis": ["Asthma", "Diabetes"],
            "admit_dt": ["2024-01-01", "2024-02-02"],
            "total_cost": [1200.0, 4500.0],
        }
    )
    mapping = auto_detect_column_mapping(custom)
    assert mapping["patient_id"] == "pat_id"
    assert mapping["age"] == "Patient Age"
    assert mapping["gender"] == "Sex"
    assert mapping["medical_condition"] == "Primary Diagnosis"
    assert mapping["admission_date"] == "admit_dt"
    assert mapping["billing_amount"] == "total_cost"


def test_upload_csv_and_excel_roundtrip() -> None:
    sample = pd.DataFrame({"Patient_ID": ["P1", "P2"], "Age": [29, 64]})

    csv_buf = BytesIO(sample.to_csv(index=False).encode("utf-8"))
    loaded_csv = load_uploaded_file(csv_buf, filename="patients.csv")
    assert loaded_csv.shape == (2, 2)

    xlsx_buf = BytesIO()
    with pd.ExcelWriter(xlsx_buf, engine="openpyxl") as writer:
        sample.to_excel(writer, sheet_name="Admissions", index=False)
    xlsx_buf.seek(0)
    assert list_excel_sheets(xlsx_buf) == ["Admissions"]
    loaded_xlsx = load_uploaded_file(xlsx_buf, filename="patients.xlsx", sheet_name="Admissions")
    assert loaded_xlsx.shape == (2, 2)


def test_upload_rejects_empty_and_invalid_files() -> None:
    with pytest.raises(ValueError, match="Unsupported file format"):
        load_uploaded_file(BytesIO(b"hello"), filename="notes.txt")

    with pytest.raises(ValueError, match="empty"):
        load_uploaded_file(BytesIO(b""), filename="empty.csv")

    with pytest.raises(ValueError, match="zero data rows"):
        load_uploaded_file(BytesIO(b"A,B,C\n"), filename="headers_only.csv")


def test_detection_functions_on_synthetic_data() -> None:
    df = load_default_dataset()
    col_map = auto_detect_column_mapping(df)

    missing_df = detect_missing_values(df)
    assert missing_df["Missing Count"].sum() > 0

    dup_info = detect_duplicates(df)
    assert dup_info["duplicate_count"] == 35

    inconsistent = detect_inconsistent_categories(df, col_map)
    inconsistent_cols = {item["Column"] for item in inconsistent}
    assert "Gender" in inconsistent_cols
    assert "Admission_Type" in inconsistent_cols

    invalid = detect_invalid_values(df, col_map)
    assert invalid["invalid_age"] == 4
    assert invalid["negative_billing"] == 1
    assert invalid["discharge_before_admission"] == 3
    assert invalid["invalid_admission_date"] == 3

    outliers = detect_outliers_iqr(df["Billing_Amount"])
    assert outliers["count"] > 0

    validation = validate_dataset(df, col_map)
    assert not validation.empty
    assert "WARN" in validation["Status"].values


def test_parse_mixed_dates() -> None:
    s = pd.Series(["2024-03-15", "25/12/2024", "invalid_date", None])
    parsed = parse_mixed_dates(s)
    assert parsed.iloc[0] == pd.Timestamp("2024-03-15")
    assert parsed.iloc[1] == pd.Timestamp("2024-12-25")
    assert pd.isna(parsed.iloc[2])
    assert pd.isna(parsed.iloc[3])


def test_clean_dataset_is_non_destructive_and_fixes_issues() -> None:
    raw = load_default_dataset()
    raw_snapshot = raw.copy(deep=True)
    col_map = auto_detect_column_mapping(raw)

    cleaned, log, summary = clean_dataset(
        raw,
        options={
            "remove_duplicates": True,
            "standardize_categories": True,
            "convert_dates": True,
            "convert_numeric": True,
            "invalid_value_strategy": "set_to_null",
            "drop_invalid_dates": True,
            "numeric_missing_strategy": "median",
            "categorical_missing_strategy": "unknown",
            "recalculate_los": True,
            "outlier_strategy": "cap",
            "outlier_columns": ["Billing_Amount"],
        },
        col_map=col_map,
    )

    # Raw dataset must be completely untouched
    pd.testing.assert_frame_equal(raw, raw_snapshot)

    assert cleaned.duplicated().sum() == 0
    assert set(cleaned["Gender"].unique()).issubset({"Male", "Female", "Other", "Unknown"})
    assert set(cleaned["Admission_Type"].unique()).issubset({"Emergency", "Urgent", "Elective", "Unknown"})
    assert (cleaned["Age"] > 0).all() and (cleaned["Age"] <= 120).all()
    assert (cleaned["Billing_Amount"] >= 0).all()
    assert pd.api.types.is_datetime64_any_dtype(cleaned["Admission_Date"])
    assert len(log) >= 5
    assert summary["duplicates_after"] == 0
    assert summary["rows_after"] < summary["rows_before"]

"""Phase 11 tests: edge cases and smoke tests across app.py and all 9 Streamlit pages."""

from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.connection import build_sqlite_demo_db, execute_readonly_query
from utils.analytics import (
    analyze_admissions,
    analyze_medical_conditions,
    analyze_patient_demographics,
    calculate_correlation_matrix,
    calculate_dashboard_kpis,
    calculate_numeric_statistics,
)
from utils.data_cleaning import clean_dataset, validate_dataset
from utils.data_loader import auto_detect_column_mapping
from utils.insights import generate_automated_insights


def test_edge_case_empty_dataframe() -> None:
    empty = pd.DataFrame()
    col_map = auto_detect_column_mapping(empty)
    kpis = calculate_dashboard_kpis(empty, col_map)
    assert kpis["total_records"] == 0
    assert kpis["unique_patients"] is None
    assert calculate_correlation_matrix(empty).empty
    assert generate_automated_insights(empty, col_map)["observations"][0]["metric"] == "0 rows"


def test_edge_case_all_null_numeric_column() -> None:
    df = pd.DataFrame({"Age": [None, None, None], "Condition": ["A", "B", "A"]})
    stats = calculate_numeric_statistics(df["Age"])
    assert stats["count"] == 0
    assert stats["mean"] is None

    col_map = auto_detect_column_mapping(df)
    cleaned, log, _ = clean_dataset(
        df,
        options={"remove_duplicates": False, "numeric_missing_strategy": "median"},
        col_map=col_map,
    )
    assert len(cleaned) == 3
    assert cleaned["Age"].isna().all()
    assert len(log) >= 1


def test_edge_case_minimal_non_standard_dataset() -> None:
    minimal = pd.DataFrame({"patient_code": ["X1"], "diagnosis": ["Flu"], "sex": ["F"]})
    col_map = auto_detect_column_mapping(minimal)
    assert col_map["patient_id"] == "patient_code"
    assert col_map["medical_condition"] == "diagnosis"
    assert col_map["gender"] == "sex"

    val = validate_dataset(minimal, col_map)
    assert not val.empty
    demo = analyze_patient_demographics(minimal, col_map)
    assert demo["has_age"] is False
    adm = analyze_admissions(minimal, col_map)
    assert adm["has_dates"] is False
    cond = analyze_medical_conditions(minimal, col_map)
    assert cond["has_condition"] is True

    conn = build_sqlite_demo_db(minimal, col_map)
    try:
        res = execute_readonly_query(conn, "SELECT COUNT(*) AS cnt FROM admissions")
        assert int(res.iloc[0]["cnt"]) == 1
    finally:
        conn.close()


@pytest.mark.parametrize(
    "script_rel",
    [
        "app.py",
        "pages/1_Dashboard.py",
        "pages/2_Data_Overview.py",
        "pages/3_Data_Cleaning.py",
        "pages/4_Exploratory_Data_Analysis.py",
        "pages/5_Patient_Analytics.py",
        "pages/6_Admission_Analytics.py",
        "pages/7_Medical_Conditions.py",
        "pages/8_SQL_Analytics.py",
        "pages/9_Reports.py",
    ],
)
def test_streamlit_pages_render_without_exceptions(script_rel: str) -> None:
    from streamlit.testing.v1 import AppTest

    script_path = PROJECT_ROOT / script_rel
    assert script_path.exists(), f"Missing page: {script_path}"
    at = AppTest.from_file(str(script_path), default_timeout=20)
    at.run()
    assert not at.exception, f"Runtime exception in {script_rel}: {at.exception}"

"""Unit tests for Phase 10: PDF, JSON, Markdown summary, and CSV report generation."""

from __future__ import annotations

import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.data_cleaning import clean_dataset
from utils.data_loader import auto_detect_column_mapping, load_default_dataset
from utils.report_generator import (
    generate_pdf_report_bytes,
    generate_summary_json_bytes,
    generate_summary_text,
)


def test_report_exports_generate_valid_artifacts() -> None:
    raw = load_default_dataset()
    col_map = auto_detect_column_mapping(raw)
    cleaned, log, summary = clean_dataset(raw, col_map=col_map)

    md_text = generate_summary_text(
        cleaned, summary["column_map"], "synthetic_hospital_data.csv", "Cleaned Data", log
    )
    assert "MediInsights" in md_text
    assert "Total Records: 1,200" in md_text

    json_bytes = generate_summary_json_bytes(
        cleaned, summary["column_map"], "synthetic_hospital_data.csv", "Cleaned Data", log
    )
    parsed = json.loads(json_bytes.decode("utf-8"))
    assert parsed["dataset"]["rows"] == 1200
    assert parsed["kpis"]["unique_patients"] == 960
    assert len(parsed["observations"]) > 0

    pdf_bytes = generate_pdf_report_bytes(
        cleaned,
        summary["column_map"],
        "synthetic_hospital_data.csv",
        "Cleaned Data",
        cleaning_log=log,
        is_synthetic=True,
    )
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 15000

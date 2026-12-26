"""Unit tests for Phase 7: automated data-backed insights engine."""

from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.data_cleaning import clean_dataset
from utils.data_loader import auto_detect_column_mapping, load_default_dataset
from utils.insights import generate_automated_insights


def test_insights_on_raw_and_cleaned_dataset() -> None:
    raw = load_default_dataset()
    col_map = auto_detect_column_mapping(raw)

    raw_insights = generate_automated_insights(raw, col_map)
    raw_titles = " ".join(i["title"] for i in raw_insights["observations"])
    raw_cons = " ".join(i["title"] for i in raw_insights["considerations"])
    assert "Highest missingness" in raw_titles
    assert "duplicate" in raw_cons.lower()

    cleaned, _, summary = clean_dataset(raw, col_map=col_map)
    clean_insights = generate_automated_insights(cleaned, summary["column_map"])
    clean_titles = " ".join(i["title"] for i in clean_insights["observations"])
    clean_details = " ".join(i["detail"] for i in clean_insights["observations"])

    assert "Largest age group" in clean_titles
    assert "Most frequent condition" in clean_titles
    assert "Peak admission month" in clean_titles
    assert "not causation" in clean_details.lower()
    assert len(clean_insights["considerations"]) >= 2


def test_insights_handles_empty_dataframe() -> None:
    empty_df = pd.DataFrame(columns=["Age", "Gender"])
    result = generate_automated_insights(empty_df, {"age": "Age", "gender": "Gender"})
    assert len(result["observations"]) == 1
    assert "No records" in result["observations"][0]["title"]

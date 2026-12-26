"""Unit tests for Phase 6: SQL schema, safety validator, and all 16 analytical queries."""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.connection import (
    build_sqlite_demo_db,
    execute_readonly_query,
    validate_readonly_sql,
)
from utils.data_cleaning import clean_dataset
from utils.data_loader import auto_detect_column_mapping, load_default_dataset
from utils.sql_queries import SQL_QUERY_CATALOG, generate_query_insight


def test_schema_sql_file_exists_and_defines_normalized_tables() -> None:
    schema_path = PROJECT_ROOT / "database" / "schema.sql"
    content = schema_path.read_text(encoding="utf-8")
    for token in (
        "CREATE TABLE patients",
        "CREATE TABLE departments",
        "CREATE TABLE medical_conditions",
        "CREATE TABLE admissions",
        "CREATE VIEW vw_hospital_admissions",
        "FOREIGN KEY",
    ):
        assert token in content


def test_readonly_sql_security_validator() -> None:
    assert validate_readonly_sql("SELECT * FROM admissions LIMIT 5;")[0] is True
    assert validate_readonly_sql("WITH x AS (SELECT 1 AS a) SELECT * FROM x")[0] is True

    for bad_sql in (
        "DROP TABLE admissions;",
        "DELETE FROM patients;",
        "INSERT INTO departments VALUES (99, 'Hack');",
        "UPDATE admissions SET billing_amount = 0;",
        "SELECT 1; DROP TABLE patients;",
        "PRAGMA table_info(patients);",
        "",
    ):
        ok, _ = validate_readonly_sql(bad_sql)
        assert ok is False, f"Expected query to be blocked: {bad_sql}"


def test_all_16_sql_queries_execute_and_produce_insights() -> None:
    assert len(SQL_QUERY_CATALOG) >= 15

    raw = load_default_dataset()
    col_map = auto_detect_column_mapping(raw)
    cleaned, _, summary = clean_dataset(raw, col_map=col_map)

    conn = build_sqlite_demo_db(cleaned, summary["column_map"])
    try:
        for q in SQL_QUERY_CATALOG:
            df = execute_readonly_query(conn, q["sqlite_sql"])
            assert not df.empty, f"Query {q['id']} returned empty DataFrame!"
            insight = generate_query_insight(q, df)
            assert isinstance(insight, str) and len(insight) > 10, f"Empty insight for {q['id']}"
    finally:
        conn.close()


def test_execute_readonly_blocks_destructive_sql() -> None:
    raw = load_default_dataset()
    conn = build_sqlite_demo_db(raw, auto_detect_column_mapping(raw))
    try:
        with pytest.raises(ValueError):
            execute_readonly_query(conn, "DROP TABLE admissions")
    finally:
        conn.close()

"""Database connectivity for MySQL 8.0 (primary) and SQLite (instant demo fallback).

Security notes:
    - Credentials are read strictly from environment variables / `.env`.
    - No database passwords are ever hardcoded or committed to source control.
    - User-facing SQL execution is restricted strictly to read-only SELECT / WITH queries.
"""

from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd
from dotenv import load_dotenv

from utils.data_cleaning import parse_mixed_dates
from utils.data_loader import resolve_column

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

FORBIDDEN_SQL_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|REPLACE|GRANT|REVOKE|"
    r"EXEC|EXECUTE|CALL|MERGE|PRAGMA|ATTACH|DETACH|VACUUM|LOAD_FILE|OUTFILE|DUMPFILE)\b",
    flags=re.IGNORECASE,
)


def get_mysql_config() -> dict[str, Any]:
    """Read MySQL connection configuration from environment variables."""
    return {
        "enabled": os.getenv("USE_MYSQL", "false").strip().lower() in {"true", "1", "yes"},
        "host": os.getenv("DB_HOST", "localhost").strip(),
        "port": int(os.getenv("DB_PORT", "3306").strip() or 3306),
        "database": os.getenv("DB_NAME", "mediinsights_db").strip(),
        "user": os.getenv("DB_USER", "root").strip(),
        "password": os.getenv("DB_PASSWORD", ""),
    }


def test_mysql_connection() -> tuple[bool, str]:
    """Verify whether MySQL 8.0 is reachable using current .env configuration."""
    cfg = get_mysql_config()
    if not cfg["enabled"]:
        return False, "MySQL mode is disabled (USE_MYSQL=false). Running instant SQLite demo engine."
    try:
        import mysql.connector

        conn = mysql.connector.connect(
            host=cfg["host"],
            port=cfg["port"],
            database=cfg["database"],
            user=cfg["user"],
            password=cfg["password"],
            connection_timeout=4,
        )
        conn.close()
        return True, f"Connected to MySQL 8.0 database '{cfg['database']}' at {cfg['host']}:{cfg['port']}."
    except Exception as exc:
        return False, f"MySQL connection unavailable ({exc}). Using instant SQLite demo engine."


def get_mysql_connection():
    """Return a live mysql.connector connection using environment variables."""
    import mysql.connector

    cfg = get_mysql_config()
    return mysql.connector.connect(
        host=cfg["host"],
        port=cfg["port"],
        database=cfg["database"],
        user=cfg["user"],
        password=cfg["password"],
        connection_timeout=5,
    )


def validate_readonly_sql(sql: str) -> tuple[bool, str]:
    """Validate that a SQL query is strictly single-statement and read-only."""
    if not sql or not sql.strip():
        return False, "SQL query is empty."

    # Strip SQL comments before checking keywords
    stripped = re.sub(r"--.*?$", "", sql, flags=re.MULTILINE)
    stripped = re.sub(r"/\*.*?\*/", "", stripped, flags=re.DOTALL).strip()

    # Allow a single optional trailing semicolon, reject multi-statement queries
    if stripped.endswith(";"):
        stripped = stripped[:-1].strip()
    if ";" in stripped:
        return False, "Only a single read-only SQL statement is permitted."

    if not re.match(r"^(SELECT|WITH)\b", stripped, flags=re.IGNORECASE):
        return False, "Only read-only SELECT or WITH (CTE) queries are permitted."

    match = FORBIDDEN_SQL_KEYWORDS.search(stripped)
    if match:
        return False, f"Blocked disallowed keyword '{match.group(1).upper()}' in SQL query."

    return True, "OK"


def _normalize_relational_frames(
    df: pd.DataFrame, col_map: dict[str, str | None] | None = None
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split a flat hospital DataFrame into normalized patients, departments, conditions, and admissions."""
    adm_id_col = resolve_column(df, col_map, "admission_id")
    pat_id_col = resolve_column(df, col_map, "patient_id")
    age_col = resolve_column(df, col_map, "age")
    gender_col = resolve_column(df, col_map, "gender")
    ins_col = resolve_column(df, col_map, "insurance_provider")
    cond_col = resolve_column(df, col_map, "medical_condition")
    dept_col = resolve_column(df, col_map, "department")
    adm_date_col = resolve_column(df, col_map, "admission_date")
    dis_date_col = resolve_column(df, col_map, "discharge_date")
    adm_type_col = resolve_column(df, col_map, "admission_type")
    los_col = resolve_column(df, col_map, "length_of_stay")
    bill_col = resolve_column(df, col_map, "billing_amount")
    bp_col = resolve_column(df, col_map, "blood_pressure")
    readm_col = resolve_column(df, col_map, "readmission")

    work = df.copy().reset_index(drop=True)

    # Ensure unique primary keys even for uploaded datasets without explicit ID columns
    if pat_id_col:
        work["_pat_id"] = work[pat_id_col].fillna("PAT-UNKNOWN").astype(str).str.strip()
    else:
        work["_pat_id"] = [f"PAT-{i + 1:05d}" for i in range(len(work))]

    if adm_id_col:
        raw_adm = work[adm_id_col].fillna("").astype(str).str.strip()
        # Handle blank/duplicate IDs cleanly so PK constraints never crash on raw uploads
        seen_ids: dict[str, int] = {}
        unique_ids = []
        for idx, val in enumerate(raw_adm):
            base = val if val else f"ADM-{idx + 1:05d}"
            count = seen_ids.get(base, 0)
            seen_ids[base] = count + 1
            unique_ids.append(base if count == 0 else f"{base}_{count}")
        work["_adm_id"] = unique_ids
    else:
        work["_adm_id"] = [f"ADM-{i + 1:05d}" for i in range(len(work))]

    work["_age"] = pd.to_numeric(work[age_col], errors="coerce") if age_col else None
    work["_gender"] = work[gender_col].fillna("Unknown").astype(str).str.strip() if gender_col else "Unknown"
    work["_insurance"] = work[ins_col].fillna("Unknown").astype(str).str.strip() if ins_col else "Unknown"
    work["_condition"] = work[cond_col].fillna("Unknown").astype(str).str.strip() if cond_col else "Unknown"
    work["_department"] = work[dept_col].fillna("Unknown").astype(str).str.strip() if dept_col else "Unknown"
    work["_adm_type"] = work[adm_type_col].fillna("Unknown").astype(str).str.strip() if adm_type_col else "Unknown"
    work["_los"] = pd.to_numeric(work[los_col], errors="coerce") if los_col else None
    work["_billing"] = pd.to_numeric(work[bill_col], errors="coerce") if bill_col else None
    work["_bp"] = pd.to_numeric(work[bp_col], errors="coerce") if bp_col else None
    work["_readm"] = work[readm_col].fillna("Unknown").astype(str).str.strip() if readm_col else "Unknown"
    work["_source"] = (
        work["Data_Source"].fillna("SYNTHETIC_DEMO").astype(str)
        if "Data_Source" in work.columns
        else "UPLOADED_DATA"
    )

    if adm_date_col:
        parsed_adm = parse_mixed_dates(work[adm_date_col])
        work["_adm_date"] = parsed_adm.dt.strftime("%Y-%m-%d")
    else:
        work["_adm_date"] = None

    if dis_date_col:
        parsed_dis = parse_mixed_dates(work[dis_date_col])
        work["_dis_date"] = parsed_dis.dt.strftime("%Y-%m-%d")
    else:
        work["_dis_date"] = None

    # Dimension: patients
    patients_df = (
        work[["_pat_id", "_age", "_gender", "_insurance"]]
        .drop_duplicates(subset=["_pat_id"], keep="first")
        .rename(
            columns={
                "_pat_id": "patient_id",
                "_age": "age",
                "_gender": "gender",
                "_insurance": "insurance_provider",
            }
        )
        .reset_index(drop=True)
    )

    # Dimension: departments
    dept_names = sorted(work["_department"].dropna().unique().tolist())
    departments_df = pd.DataFrame(
        {"department_id": range(1, len(dept_names) + 1), "department_name": dept_names}
    )
    dept_lookup = dict(zip(departments_df["department_name"], departments_df["department_id"]))

    # Dimension: medical_conditions
    cond_names = sorted(work["_condition"].dropna().unique().tolist())
    conditions_df = pd.DataFrame(
        {"condition_id": range(1, len(cond_names) + 1), "condition_name": cond_names}
    )
    cond_lookup = dict(zip(conditions_df["condition_name"], conditions_df["condition_id"]))

    # Fact: admissions
    admissions_df = pd.DataFrame(
        {
            "admission_id": work["_adm_id"],
            "patient_id": work["_pat_id"],
            "condition_id": work["_condition"].map(cond_lookup),
            "department_id": work["_department"].map(dept_lookup),
            "admission_date": work["_adm_date"],
            "discharge_date": work["_dis_date"],
            "admission_type": work["_adm_type"],
            "length_of_stay_days": work["_los"],
            "billing_amount": work["_billing"],
            "blood_pressure_systolic": work["_bp"],
            "readmission_30_day": work["_readm"],
            "data_source": work["_source"],
        }
    )
    return patients_df, departments_df, conditions_df, admissions_df


def build_sqlite_demo_db(
    df: pd.DataFrame, col_map: dict[str, str | None] | None = None
) -> sqlite3.Connection:
    """Create an in-memory SQLite relational database mirroring database/schema.sql."""
    patients_df, departments_df, conditions_df, admissions_df = _normalize_relational_frames(df, col_map)
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")

    patients_df.to_sql("patients", conn, index=False, if_exists="replace")
    departments_df.to_sql("departments", conn, index=False, if_exists="replace")
    conditions_df.to_sql("medical_conditions", conn, index=False, if_exists="replace")
    admissions_df.to_sql("admissions", conn, index=False, if_exists="replace")

    conn.execute(
        """
        CREATE VIEW vw_hospital_admissions AS
        SELECT
            a.admission_id,
            a.patient_id,
            p.age,
            p.gender,
            p.insurance_provider,
            mc.condition_name AS medical_condition,
            d.department_name AS hospital_department,
            a.admission_date,
            a.discharge_date,
            a.admission_type,
            a.length_of_stay_days,
            a.billing_amount,
            a.blood_pressure_systolic,
            a.readmission_30_day,
            a.data_source
        FROM admissions a
        INNER JOIN patients p ON a.patient_id = p.patient_id
        LEFT JOIN medical_conditions mc ON a.condition_id = mc.condition_id
        LEFT JOIN departments d ON a.department_id = d.department_id;
        """
    )
    return conn


def load_dataframe_to_mysql(
    df: pd.DataFrame, col_map: dict[str, str | None] | None = None
) -> tuple[bool, str]:
    """Load cleaned DataFrame into the normalized MySQL 8.0 tables safely."""
    patients_df, departments_df, conditions_df, admissions_df = _normalize_relational_frames(df, col_map)
    try:
        conn = get_mysql_connection()
        cur = conn.cursor()
        cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
        for tbl in ("admissions", "medical_conditions", "departments", "patients"):
            cur.execute(f"TRUNCATE TABLE {tbl};")
        cur.execute("SET FOREIGN_KEY_CHECKS = 1;")

        def _val(x: Any) -> Any:
            return None if pd.isna(x) else (x.item() if hasattr(x, "item") else x)

        cur.executemany(
            "INSERT INTO patients (patient_id, age, gender, insurance_provider) VALUES (%s, %s, %s, %s)",
            [tuple(_val(v) for v in row) for row in patients_df[["patient_id", "age", "gender", "insurance_provider"]].itertuples(index=False, name=None)],
        )
        cur.executemany(
            "INSERT INTO departments (department_id, department_name) VALUES (%s, %s)",
            [tuple(_val(v) for v in row) for row in departments_df[["department_id", "department_name"]].itertuples(index=False, name=None)],
        )
        cur.executemany(
            "INSERT INTO medical_conditions (condition_id, condition_name) VALUES (%s, %s)",
            [tuple(_val(v) for v in row) for row in conditions_df[["condition_id", "condition_name"]].itertuples(index=False, name=None)],
        )
        cur.executemany(
            """
            INSERT INTO admissions (
                admission_id, patient_id, condition_id, department_id,
                admission_date, discharge_date, admission_type,
                length_of_stay_days, billing_amount, blood_pressure_systolic,
                readmission_30_day, data_source
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            [tuple(_val(v) for v in row) for row in admissions_df.itertuples(index=False, name=None)],
        )
        conn.commit()
        cur.close()
        conn.close()
        return True, (
            f"Loaded {len(patients_df):,} patients, {len(departments_df):,} departments, "
            f"{len(conditions_df):,} conditions, and {len(admissions_df):,} admissions into MySQL."
        )
    except Exception as exc:
        return False, f"Failed to load data into MySQL: {exc}"


def execute_readonly_query(conn: Any, sql: str) -> pd.DataFrame:
    """Validate and execute a single read-only SQL query returning a DataFrame."""
    is_valid, reason = validate_readonly_sql(sql)
    if not is_valid:
        raise ValueError(reason)
    return pd.read_sql_query(sql, conn)

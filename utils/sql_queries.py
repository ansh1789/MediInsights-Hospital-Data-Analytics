"""Catalog of 16 interview-ready SQL analytical queries for MediInsights.

Every query includes:
  - MySQL 8.0 dialect query (primary showcase SQL)
  - SQLite-compatible equivalent (for zero-setup live demo mode)
  - SQL concepts demonstrated (SELECT, WHERE, GROUP BY, HAVING, JOIN, LEFT JOIN,
    subqueries, CASE WHEN, CTEs, date functions, window functions)
  - Plain-English explanation
  - Dynamic business insight derived strictly from actual query results
"""

from __future__ import annotations

from typing import Any, Callable

import pandas as pd


def _fmt_num(val: Any, decimals: int = 0) -> str:
    if pd.isna(val):
        return "N/A"
    return f"{float(val):,.{decimals}f}"


def _insight_q1(df: pd.DataFrame) -> str:
    if df.empty:
        return "No emergency records matched the filter criteria."
    top = df.iloc[0]
    return (
        f"The highest-billed emergency admission ({top['admission_id']}) recorded "
        f"${_fmt_num(top['billing_amount'], 2)} for {top['medical_condition']}."
    )


def _insight_q2(df: pd.DataFrame) -> str:
    if df.empty:
        return "No condition summary rows available."
    top = df.iloc[0]
    return (
        f"**{top['medical_condition']}** has the highest volume with "
        f"{_fmt_num(top['total_admissions'])} admissions and an average billing of "
        f"${_fmt_num(top['avg_billing'], 2)}."
    )


def _insight_q3(df: pd.DataFrame) -> str:
    if df.empty:
        return "No department rows available."
    top = df.iloc[0]
    return (
        f"**{top['department_name']}** handles the largest caseload "
        f"({_fmt_num(top['total_admissions'])} admissions), generating "
        f"${_fmt_num(top['total_billing'], 2)} in synthetic billing."
    )


def _insight_q4(df: pd.DataFrame) -> str:
    if df.empty:
        return "No condition rows available."
    top = df.sort_values("emergency_cases", ascending=False).iloc[0]
    return (
        f"Using a `LEFT JOIN` ensures all {len(df)} conditions remain visible; "
        f"**{top['condition_name']}** leads with {_fmt_num(top['emergency_cases'])} Emergency admissions."
    )


def _insight_q5(df: pd.DataFrame) -> str:
    if df.empty:
        return "No department currently exceeds both HAVING thresholds (50+ admissions & avg LOS >= 3 days)."
    top = df.iloc[0]
    return (
        f"{len(df)} department(s) met the `HAVING` threshold; **{top['department_name']}** "
        f"averages {_fmt_num(top['avg_los_days'], 2)} days across {_fmt_num(top['total_admissions'])} visits."
    )


def _insight_q6(df: pd.DataFrame) -> str:
    if df.empty:
        return "No age group rows available."
    top = df.sort_values("total_admissions", ascending=False).iloc[0]
    return (
        f"**{top['age_group']}** represents the largest patient bracket with "
        f"{_fmt_num(top['total_admissions'])} admissions (avg billing: ${_fmt_num(top['avg_billing'], 2)})."
    )


def _insight_q7(df: pd.DataFrame) -> str:
    if df.empty:
        return "No admissions exceeded the dataset average billing."
    return (
        f"{len(df):,} above-average admissions were surfaced (showing top rows). "
        f"The highest listed record is ${_fmt_num(df.iloc[0]['billing_amount'], 2)} "
        f"versus an overall mean of ${_fmt_num(df.iloc[0]['overall_avg_billing'], 2)}."
    )


def _insight_q8(df: pd.DataFrame) -> str:
    if df.empty:
        return "No repeat patients (2+ admissions) were found in the current dataset."
    top = df.iloc[0]
    return (
        f"**{top['patient_id']}** recorded the most visits ({_fmt_num(top['visit_count'])} admissions) "
        f"with cumulative fictional billing of ${_fmt_num(top['cumulative_billing'], 2)}."
    )


def _insight_q9(df: pd.DataFrame) -> str:
    if df.empty:
        return "No dated admission records are available for monthly trend analysis."
    peak = df.sort_values("admissions", ascending=False).iloc[0]
    return (
        f"Peak monthly activity occurred in **{peak['admission_month']}** with "
        f"{_fmt_num(peak['admissions'])} admissions (${_fmt_num(peak['monthly_billing'], 2)} total)."
    )


def _insight_q10(df: pd.DataFrame) -> str:
    if df.empty:
        return "No yearly admission records are available."
    peak = df.sort_values("total_admissions", ascending=False).iloc[0]
    return (
        f"**{peak['admission_year']}** had the highest annual volume "
        f"({_fmt_num(peak['total_admissions'])} admissions, avg LOS: {_fmt_num(peak['avg_los_days'], 2)} days)."
    )


def _insight_q11(df: pd.DataFrame) -> str:
    if df.empty:
        return "No ranked condition rows available."
    r1 = df[df["dept_rank"] == 1]
    return (
        f"`RANK()` identified the #1 billing condition inside each of {len(r1)} hospital departments; "
        f"top overall entry is **{df.iloc[0]['condition_name']}** in **{df.iloc[0]['department_name']}**."
    )


def _insight_q12(df: pd.DataFrame) -> str:
    valid = df.dropna(subset=["mom_change_pct"])
    if valid.empty:
        return "At least two months of data are required to compute MoM growth."
    best = valid.sort_values("mom_change_pct", ascending=False).iloc[0]
    return (
        f"Largest month-over-month jump occurred in **{best['admission_month']}** "
        f"(+{_fmt_num(best['mom_change_pct'], 1)}%, from {_fmt_num(best['prev_month_admissions'])} to {_fmt_num(best['admissions'])})."
    )


def _insight_q13(df: pd.DataFrame) -> str:
    if df.empty:
        return "No dated rows available for cumulative running total."
    last = df.iloc[-1]
    return (
        f"Across {len(df)} active months, cumulative admissions reached "
        f"**{_fmt_num(last['running_total_admissions'])}** records."
    )


def _insight_q14(df: pd.DataFrame) -> str:
    if df.empty:
        return "No readmission rate data available."
    top = df.sort_values("readmission_rate_pct", ascending=False).iloc[0]
    return (
        f"**{top['admission_type']}** admissions show the highest observed 30-day readmission rate at "
        f"**{_fmt_num(top['readmission_rate_pct'], 1)}%** ({_fmt_num(top['readmitted_cases'])} of {_fmt_num(top['total_cases'])} cases)."
    )


def _insight_q15(df: pd.DataFrame) -> str:
    if df.empty:
        return "No insurance provider records available."
    top = df.iloc[0]
    return (
        f"**{top['insurance_provider']}** covers the largest share of admissions "
        f"({_fmt_num(top['total_admissions'])} visits, {_fmt_num(top['share_pct'], 1)}% of volume)."
    )


def _insight_q16(df: pd.DataFrame) -> str:
    if df.empty:
        return "No billing quartile rows available."
    q4 = df[df["billing_quartile"] == 4]
    if q4.empty:
        return "Quartile distribution computed successfully."
    row = q4.iloc[0]
    return (
        f"The top 25% billing tier (Quartile 4) averages **${_fmt_num(row['avg_billing'], 2)}** "
        f"with an average stay of {_fmt_num(row['avg_los'], 2)} days."
    )


SQL_QUERY_CATALOG: list[dict[str, Any]] = [
    {
        "id": "Q01",
        "title": "Top 15 High-Value Emergency Admissions",
        "category": "Filtering & Sorting",
        "skills": ["SELECT", "WHERE", "ORDER BY", "LIMIT"],
        "mysql_sql": """SELECT
    admission_id,
    patient_id,
    medical_condition,
    hospital_department,
    admission_date,
    length_of_stay_days,
    billing_amount
FROM vw_hospital_admissions
WHERE admission_type = 'Emergency'
  AND billing_amount IS NOT NULL
ORDER BY billing_amount DESC
LIMIT 15;""",
        "sqlite_sql": """SELECT
    admission_id,
    patient_id,
    medical_condition,
    hospital_department,
    admission_date,
    length_of_stay_days,
    ROUND(billing_amount, 2) AS billing_amount
FROM vw_hospital_admissions
WHERE admission_type = 'Emergency'
  AND billing_amount IS NOT NULL
ORDER BY billing_amount DESC
LIMIT 15;""",
        "explanation": "Filters emergency admissions and orders records from highest to lowest billing amount.",
        "insight_fn": _insight_q1,
    },
    {
        "id": "Q02",
        "title": "Admission Volume & Billing by Medical Condition",
        "category": "Aggregations",
        "skills": ["GROUP BY", "COUNT", "AVG", "SUM", "MIN/MAX"],
        "mysql_sql": """SELECT
    mc.condition_name AS medical_condition,
    COUNT(a.admission_id) AS total_admissions,
    ROUND(AVG(a.length_of_stay_days), 2) AS avg_los_days,
    ROUND(AVG(a.billing_amount), 2) AS avg_billing,
    ROUND(SUM(a.billing_amount), 2) AS total_billing,
    ROUND(MAX(a.billing_amount), 2) AS max_billing
FROM admissions a
INNER JOIN medical_conditions mc
    ON a.condition_id = mc.condition_id
GROUP BY mc.condition_name
ORDER BY total_admissions DESC;""",
        "sqlite_sql": """SELECT
    mc.condition_name AS medical_condition,
    COUNT(a.admission_id) AS total_admissions,
    ROUND(AVG(a.length_of_stay_days), 2) AS avg_los_days,
    ROUND(AVG(a.billing_amount), 2) AS avg_billing,
    ROUND(SUM(a.billing_amount), 2) AS total_billing,
    ROUND(MAX(a.billing_amount), 2) AS max_billing
FROM admissions a
INNER JOIN medical_conditions mc
    ON a.condition_id = mc.condition_id
GROUP BY mc.condition_name
ORDER BY total_admissions DESC;""",
        "explanation": "Aggregates caseload, average stay, and billing statistics for each medical condition.",
        "insight_fn": _insight_q2,
    },
    {
        "id": "Q03",
        "title": "Department Performance Summary (Multi-Table JOIN)",
        "category": "Joins",
        "skills": ["INNER JOIN", "GROUP BY", "COUNT DISTINCT"],
        "mysql_sql": """SELECT
    d.department_name,
    COUNT(a.admission_id) AS total_admissions,
    COUNT(DISTINCT a.patient_id) AS unique_patients,
    ROUND(AVG(p.age), 1) AS avg_patient_age,
    ROUND(AVG(a.length_of_stay_days), 2) AS avg_los_days,
    ROUND(SUM(a.billing_amount), 2) AS total_billing
FROM admissions a
INNER JOIN departments d ON a.department_id = d.department_id
INNER JOIN patients p ON a.patient_id = p.patient_id
GROUP BY d.department_name
ORDER BY total_admissions DESC;""",
        "sqlite_sql": """SELECT
    d.department_name,
    COUNT(a.admission_id) AS total_admissions,
    COUNT(DISTINCT a.patient_id) AS unique_patients,
    ROUND(AVG(p.age), 1) AS avg_patient_age,
    ROUND(AVG(a.length_of_stay_days), 2) AS avg_los_days,
    ROUND(SUM(a.billing_amount), 2) AS total_billing
FROM admissions a
INNER JOIN departments d ON a.department_id = d.department_id
INNER JOIN patients p ON a.patient_id = p.patient_id
GROUP BY d.department_name
ORDER BY total_admissions DESC;""",
        "explanation": "Joins admissions, departments, and patients to compare operational load across departments.",
        "insight_fn": _insight_q3,
    },
    {
        "id": "Q04",
        "title": "All Conditions vs. Emergency Cases (LEFT JOIN)",
        "category": "Joins",
        "skills": ["LEFT JOIN", "COALESCE", "COUNT"],
        "mysql_sql": """SELECT
    mc.condition_name,
    COUNT(a.admission_id) AS emergency_cases,
    ROUND(COALESCE(AVG(a.billing_amount), 0), 2) AS avg_emergency_billing
FROM medical_conditions mc
LEFT JOIN admissions a
    ON mc.condition_id = a.condition_id
    AND a.admission_type = 'Emergency'
GROUP BY mc.condition_name
ORDER BY emergency_cases DESC;""",
        "sqlite_sql": """SELECT
    mc.condition_name,
    COUNT(a.admission_id) AS emergency_cases,
    ROUND(COALESCE(AVG(a.billing_amount), 0), 2) AS avg_emergency_billing
FROM medical_conditions mc
LEFT JOIN admissions a
    ON mc.condition_id = a.condition_id
    AND a.admission_type = 'Emergency'
GROUP BY mc.condition_name
ORDER BY emergency_cases DESC;""",
        "explanation": "Preserves every medical condition in the dimension table even if it has zero Emergency admissions.",
        "insight_fn": _insight_q4,
    },
    {
        "id": "Q05",
        "title": "High-Load Departments with Extended Stays (HAVING)",
        "category": "Filtering Groups",
        "skills": ["GROUP BY", "HAVING", "AVG", "COUNT"],
        "mysql_sql": """SELECT
    d.department_name,
    COUNT(a.admission_id) AS total_admissions,
    ROUND(AVG(a.length_of_stay_days), 2) AS avg_los_days,
    ROUND(AVG(a.billing_amount), 2) AS avg_billing
FROM admissions a
INNER JOIN departments d ON a.department_id = d.department_id
GROUP BY d.department_name
HAVING COUNT(a.admission_id) >= 50
   AND AVG(a.length_of_stay_days) >= 3.0
ORDER BY avg_los_days DESC;""",
        "sqlite_sql": """SELECT
    d.department_name,
    COUNT(a.admission_id) AS total_admissions,
    ROUND(AVG(a.length_of_stay_days), 2) AS avg_los_days,
    ROUND(AVG(a.billing_amount), 2) AS avg_billing
FROM admissions a
INNER JOIN departments d ON a.department_id = d.department_id
GROUP BY d.department_name
HAVING COUNT(a.admission_id) >= 50
   AND AVG(a.length_of_stay_days) >= 3.0
ORDER BY avg_los_days DESC;""",
        "explanation": "Uses HAVING (post-aggregation filtering) to isolate departments with >= 50 admissions and >= 3-day average stays.",
        "insight_fn": _insight_q5,
    },
    {
        "id": "Q06",
        "title": "Patient Segmentation by Age Group (CASE WHEN)",
        "category": "Segmentation",
        "skills": ["CASE WHEN", "GROUP BY", "AVG"],
        "mysql_sql": """SELECT
    CASE
        WHEN p.age <= 17 THEN '0-17 (Pediatric)'
        WHEN p.age BETWEEN 18 AND 34 THEN '18-34 (Young Adult)'
        WHEN p.age BETWEEN 35 AND 49 THEN '35-49 (Adult)'
        WHEN p.age BETWEEN 50 AND 64 THEN '50-64 (Middle-Aged)'
        WHEN p.age >= 65 THEN '65+ (Senior)'
        ELSE 'Unknown'
    END AS age_group,
    COUNT(a.admission_id) AS total_admissions,
    ROUND(AVG(a.length_of_stay_days), 2) AS avg_los_days,
    ROUND(AVG(a.billing_amount), 2) AS avg_billing
FROM admissions a
INNER JOIN patients p ON a.patient_id = p.patient_id
GROUP BY age_group
ORDER BY total_admissions DESC;""",
        "sqlite_sql": """SELECT
    CASE
        WHEN p.age <= 17 THEN '0-17 (Pediatric)'
        WHEN p.age BETWEEN 18 AND 34 THEN '18-34 (Young Adult)'
        WHEN p.age BETWEEN 35 AND 49 THEN '35-49 (Adult)'
        WHEN p.age BETWEEN 50 AND 64 THEN '50-64 (Middle-Aged)'
        WHEN p.age >= 65 THEN '65+ (Senior)'
        ELSE 'Unknown'
    END AS age_group,
    COUNT(a.admission_id) AS total_admissions,
    ROUND(AVG(a.length_of_stay_days), 2) AS avg_los_days,
    ROUND(AVG(a.billing_amount), 2) AS avg_billing
FROM admissions a
INNER JOIN patients p ON a.patient_id = p.patient_id
GROUP BY age_group
ORDER BY total_admissions DESC;""",
        "explanation": "Buckets patient ages into analytical cohorts using CASE WHEN and summarizes utilization metrics.",
        "insight_fn": _insight_q6,
    },
    {
        "id": "Q07",
        "title": "Admissions Above Average Billing (Subquery)",
        "category": "Subqueries",
        "skills": ["Subquery", "WHERE", "AVG", "ORDER BY"],
        "mysql_sql": """SELECT
    admission_id,
    patient_id,
    medical_condition,
    admission_type,
    ROUND(billing_amount, 2) AS billing_amount,
    ROUND((SELECT AVG(billing_amount) FROM admissions), 2) AS overall_avg_billing
FROM vw_hospital_admissions
WHERE billing_amount > (
    SELECT AVG(billing_amount)
    FROM admissions
    WHERE billing_amount IS NOT NULL
)
ORDER BY billing_amount DESC
LIMIT 25;""",
        "sqlite_sql": """SELECT
    admission_id,
    patient_id,
    medical_condition,
    admission_type,
    ROUND(billing_amount, 2) AS billing_amount,
    ROUND((SELECT AVG(billing_amount) FROM admissions), 2) AS overall_avg_billing
FROM vw_hospital_admissions
WHERE billing_amount > (
    SELECT AVG(billing_amount)
    FROM admissions
    WHERE billing_amount IS NOT NULL
)
ORDER BY billing_amount DESC
LIMIT 25;""",
        "explanation": "Compares each admission's billing against the dynamically computed hospital mean via a scalar subquery.",
        "insight_fn": _insight_q7,
    },
    {
        "id": "Q08",
        "title": "Repeat Patients with Multiple Admissions (IN Subquery)",
        "category": "Subqueries",
        "skills": ["IN Subquery", "HAVING", "SUM", "GROUP BY"],
        "mysql_sql": """SELECT
    p.patient_id,
    p.gender,
    p.age,
    COUNT(a.admission_id) AS visit_count,
    ROUND(SUM(a.billing_amount), 2) AS cumulative_billing
FROM patients p
INNER JOIN admissions a ON p.patient_id = a.patient_id
WHERE p.patient_id IN (
    SELECT patient_id
    FROM admissions
    GROUP BY patient_id
    HAVING COUNT(*) >= 2
)
GROUP BY p.patient_id, p.gender, p.age
ORDER BY visit_count DESC, cumulative_billing DESC
LIMIT 20;""",
        "sqlite_sql": """SELECT
    p.patient_id,
    p.gender,
    p.age,
    COUNT(a.admission_id) AS visit_count,
    ROUND(SUM(a.billing_amount), 2) AS cumulative_billing
FROM patients p
INNER JOIN admissions a ON p.patient_id = a.patient_id
WHERE p.patient_id IN (
    SELECT patient_id
    FROM admissions
    GROUP BY patient_id
    HAVING COUNT(*) >= 2
)
GROUP BY p.patient_id, p.gender, p.age
ORDER BY visit_count DESC, cumulative_billing DESC
LIMIT 20;""",
        "explanation": "Uses an IN subquery to identify patients with two or more recorded admissions and ranks their cumulative spend.",
        "insight_fn": _insight_q8,
    },
    {
        "id": "Q09",
        "title": "Monthly Admission & Billing Trend (Date Functions)",
        "category": "Time Series",
        "skills": ["DATE_FORMAT", "GROUP BY", "ORDER BY"],
        "mysql_sql": """SELECT
    DATE_FORMAT(admission_date, '%Y-%m') AS admission_month,
    COUNT(admission_id) AS admissions,
    ROUND(SUM(billing_amount), 2) AS monthly_billing,
    ROUND(AVG(length_of_stay_days), 2) AS avg_los_days
FROM admissions
WHERE admission_date IS NOT NULL
GROUP BY admission_month
ORDER BY admission_month ASC;""",
        "sqlite_sql": """SELECT
    strftime('%Y-%m', admission_date) AS admission_month,
    COUNT(admission_id) AS admissions,
    ROUND(SUM(billing_amount), 2) AS monthly_billing,
    ROUND(AVG(length_of_stay_days), 2) AS avg_los_days
FROM admissions
WHERE admission_date IS NOT NULL
GROUP BY admission_month
ORDER BY admission_month ASC;""",
        "explanation": "Aggregates monthly hospital volume and billing using SQL date-formatting functions.",
        "insight_fn": _insight_q9,
    },
    {
        "id": "Q10",
        "title": "Yearly Admission Comparison (YEAR Function)",
        "category": "Time Series",
        "skills": ["YEAR()", "GROUP BY", "COUNT DISTINCT"],
        "mysql_sql": """SELECT
    YEAR(admission_date) AS admission_year,
    COUNT(admission_id) AS total_admissions,
    COUNT(DISTINCT patient_id) AS unique_patients,
    ROUND(AVG(length_of_stay_days), 2) AS avg_los_days,
    ROUND(SUM(billing_amount), 2) AS annual_billing
FROM admissions
WHERE admission_date IS NOT NULL
GROUP BY admission_year
ORDER BY admission_year ASC;""",
        "sqlite_sql": """SELECT
    strftime('%Y', admission_date) AS admission_year,
    COUNT(admission_id) AS total_admissions,
    COUNT(DISTINCT patient_id) AS unique_patients,
    ROUND(AVG(length_of_stay_days), 2) AS avg_los_days,
    ROUND(SUM(billing_amount), 2) AS annual_billing
FROM admissions
WHERE admission_date IS NOT NULL
GROUP BY admission_year
ORDER BY admission_year ASC;""",
        "explanation": "Compares annual caseload, unique patients, average stay, and billing across years.",
        "insight_fn": _insight_q10,
    },
    {
        "id": "Q11",
        "title": "Rank Conditions by Billing Within Department (RANK)",
        "category": "Window Functions",
        "skills": ["RANK() OVER", "PARTITION BY", "CTE"],
        "mysql_sql": """WITH dept_cond_totals AS (
    SELECT
        d.department_name,
        mc.condition_name,
        COUNT(a.admission_id) AS cases,
        ROUND(SUM(a.billing_amount), 2) AS total_billing
    FROM admissions a
    INNER JOIN departments d ON a.department_id = d.department_id
    INNER JOIN medical_conditions mc ON a.condition_id = mc.condition_id
    GROUP BY d.department_name, mc.condition_name
)
SELECT
    department_name,
    condition_name,
    cases,
    total_billing,
    RANK() OVER (
        PARTITION BY department_name
        ORDER BY total_billing DESC
    ) AS dept_rank
FROM dept_cond_totals
ORDER BY department_name, dept_rank
LIMIT 25;""",
        "sqlite_sql": """WITH dept_cond_totals AS (
    SELECT
        d.department_name,
        mc.condition_name,
        COUNT(a.admission_id) AS cases,
        ROUND(SUM(a.billing_amount), 2) AS total_billing
    FROM admissions a
    INNER JOIN departments d ON a.department_id = d.department_id
    INNER JOIN medical_conditions mc ON a.condition_id = mc.condition_id
    GROUP BY d.department_name, mc.condition_name
)
SELECT
    department_name,
    condition_name,
    cases,
    total_billing,
    RANK() OVER (
        PARTITION BY department_name
        ORDER BY total_billing DESC
    ) AS dept_rank
FROM dept_cond_totals
ORDER BY department_name, dept_rank
LIMIT 25;""",
        "explanation": "Uses a CTE and RANK() window function partitioned by department to rank conditions by billing.",
        "insight_fn": _insight_q11,
    },
    {
        "id": "Q12",
        "title": "Month-over-Month Admission Growth (LAG Window)",
        "category": "Window Functions",
        "skills": ["LAG() OVER", "CTE", "Date Functions"],
        "mysql_sql": """WITH monthly AS (
    SELECT
        DATE_FORMAT(admission_date, '%Y-%m') AS admission_month,
        COUNT(admission_id) AS admissions
    FROM admissions
    WHERE admission_date IS NOT NULL
    GROUP BY admission_month
)
SELECT
    admission_month,
    admissions,
    LAG(admissions) OVER (ORDER BY admission_month) AS prev_month_admissions,
    ROUND(
        (admissions - LAG(admissions) OVER (ORDER BY admission_month)) * 100.0
        / NULLIF(LAG(admissions) OVER (ORDER BY admission_month), 0),
        1
    ) AS mom_change_pct
FROM monthly
ORDER BY admission_month ASC;""",
        "sqlite_sql": """WITH monthly AS (
    SELECT
        strftime('%Y-%m', admission_date) AS admission_month,
        COUNT(admission_id) AS admissions
    FROM admissions
    WHERE admission_date IS NOT NULL
    GROUP BY admission_month
)
SELECT
    admission_month,
    admissions,
    LAG(admissions) OVER (ORDER BY admission_month) AS prev_month_admissions,
    ROUND(
        (admissions - LAG(admissions) OVER (ORDER BY admission_month)) * 100.0
        / NULLIF(LAG(admissions) OVER (ORDER BY admission_month), 0),
        1
    ) AS mom_change_pct
FROM monthly
ORDER BY admission_month ASC;""",
        "explanation": "Calculates month-over-month percentage change in admission volume using LAG() and NULLIF().",
        "insight_fn": _insight_q12,
    },
    {
        "id": "Q13",
        "title": "Cumulative Running Total of Admissions (SUM OVER)",
        "category": "Window Functions",
        "skills": ["SUM() OVER", "Running Total", "CTE"],
        "mysql_sql": """WITH monthly AS (
    SELECT
        DATE_FORMAT(admission_date, '%Y-%m') AS admission_month,
        COUNT(admission_id) AS admissions
    FROM admissions
    WHERE admission_date IS NOT NULL
    GROUP BY admission_month
)
SELECT
    admission_month,
    admissions,
    SUM(admissions) OVER (ORDER BY admission_month) AS running_total_admissions
FROM monthly
ORDER BY admission_month ASC;""",
        "sqlite_sql": """WITH monthly AS (
    SELECT
        strftime('%Y-%m', admission_date) AS admission_month,
        COUNT(admission_id) AS admissions
    FROM admissions
    WHERE admission_date IS NOT NULL
    GROUP BY admission_month
)
SELECT
    admission_month,
    admissions,
    SUM(admissions) OVER (ORDER BY admission_month) AS running_total_admissions
FROM monthly
ORDER BY admission_month ASC;""",
        "explanation": "Tracks cumulative admission growth month by month using a rolling window SUM().",
        "insight_fn": _insight_q13,
    },
    {
        "id": "Q14",
        "title": "30-Day Readmission Rate by Admission Type",
        "category": "Rates & Conditional Aggregation",
        "skills": ["CASE WHEN", "Conditional SUM", "Percentage"],
        "mysql_sql": """SELECT
    admission_type,
    COUNT(*) AS total_cases,
    SUM(CASE WHEN readmission_30_day = 'Yes' THEN 1 ELSE 0 END) AS readmitted_cases,
    ROUND(
        SUM(CASE WHEN readmission_30_day = 'Yes' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(*), 0),
        1
    ) AS readmission_rate_pct
FROM admissions
WHERE readmission_30_day IN ('Yes', 'No')
GROUP BY admission_type
ORDER BY readmission_rate_pct DESC;""",
        "sqlite_sql": """SELECT
    admission_type,
    COUNT(*) AS total_cases,
    SUM(CASE WHEN readmission_30_day = 'Yes' THEN 1 ELSE 0 END) AS readmitted_cases,
    ROUND(
        SUM(CASE WHEN readmission_30_day = 'Yes' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(*), 0),
        1
    ) AS readmission_rate_pct
FROM admissions
WHERE readmission_30_day IN ('Yes', 'No')
GROUP BY admission_type
ORDER BY readmission_rate_pct DESC;""",
        "explanation": "Computes exact 30-day readmission percentages per admission urgency type using conditional aggregation.",
        "insight_fn": _insight_q14,
    },
    {
        "id": "Q15",
        "title": "Insurance Provider Volume & Market Share",
        "category": "Joins & Ratios",
        "skills": ["INNER JOIN", "Subquery", "Share %"],
        "mysql_sql": """SELECT
    p.insurance_provider,
    COUNT(a.admission_id) AS total_admissions,
    ROUND(
        COUNT(a.admission_id) * 100.0 / (SELECT COUNT(*) FROM admissions),
        1
    ) AS share_pct,
    ROUND(AVG(a.billing_amount), 2) AS avg_billing,
    ROUND(SUM(a.billing_amount), 2) AS total_billing
FROM admissions a
INNER JOIN patients p ON a.patient_id = p.patient_id
GROUP BY p.insurance_provider
ORDER BY total_admissions DESC;""",
        "sqlite_sql": """SELECT
    p.insurance_provider,
    COUNT(a.admission_id) AS total_admissions,
    ROUND(
        COUNT(a.admission_id) * 100.0 / (SELECT COUNT(*) FROM admissions),
        1
    ) AS share_pct,
    ROUND(AVG(a.billing_amount), 2) AS avg_billing,
    ROUND(SUM(a.billing_amount), 2) AS total_billing
FROM admissions a
INNER JOIN patients p ON a.patient_id = p.patient_id
GROUP BY p.insurance_provider
ORDER BY total_admissions DESC;""",
        "explanation": "Joins patient insurance metadata with admissions to calculate share of total hospital volume.",
        "insight_fn": _insight_q15,
    },
    {
        "id": "Q16",
        "title": "Billing Quartile Profiling (NTILE Window Function)",
        "category": "Window Functions",
        "skills": ["NTILE(4) OVER", "CTE", "MIN/AVG/MAX"],
        "mysql_sql": """WITH quartiles AS (
    SELECT
        billing_amount,
        length_of_stay_days,
        NTILE(4) OVER (ORDER BY billing_amount) AS billing_quartile
    FROM admissions
    WHERE billing_amount IS NOT NULL
)
SELECT
    billing_quartile,
    COUNT(*) AS records,
    ROUND(MIN(billing_amount), 2) AS min_billing,
    ROUND(AVG(billing_amount), 2) AS avg_billing,
    ROUND(MAX(billing_amount), 2) AS max_billing,
    ROUND(AVG(length_of_stay_days), 2) AS avg_los
FROM quartiles
GROUP BY billing_quartile
ORDER BY billing_quartile;""",
        "sqlite_sql": """WITH quartiles AS (
    SELECT
        billing_amount,
        length_of_stay_days,
        NTILE(4) OVER (ORDER BY billing_amount) AS billing_quartile
    FROM admissions
    WHERE billing_amount IS NOT NULL
)
SELECT
    billing_quartile,
    COUNT(*) AS records,
    ROUND(MIN(billing_amount), 2) AS min_billing,
    ROUND(AVG(billing_amount), 2) AS avg_billing,
    ROUND(MAX(billing_amount), 2) AS max_billing,
    ROUND(AVG(length_of_stay_days), 2) AS avg_los
FROM quartiles
GROUP BY billing_quartile
ORDER BY billing_quartile;""",
        "explanation": "Splits admissions into 4 equal billing tiers using NTILE(4) to compare stay duration across cost brackets.",
        "insight_fn": _insight_q16,
    },
]


def get_query_by_id(query_id: str) -> dict[str, Any]:
    """Look up a SQL query definition by its ID (e.g., 'Q01')."""
    for item in SQL_QUERY_CATALOG:
        if item["id"] == query_id:
            return item
    raise KeyError(f"Unknown query ID: {query_id}")


def generate_query_insight(query_meta: dict[str, Any], result_df: pd.DataFrame) -> str:
    """Run a query's dynamic business-insight function safely."""
    fn: Callable[[pd.DataFrame], str] = query_meta["insight_fn"]
    try:
        return fn(result_df)
    except Exception:
        return f"Query returned {len(result_df):,} row(s) across {result_df.shape[1]} column(s)."

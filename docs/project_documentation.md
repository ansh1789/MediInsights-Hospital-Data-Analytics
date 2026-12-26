# MediInsights — Detailed Project Documentation

## 1. Architecture Overview

MediInsights follows a clean layered Python analytics architecture with **zero unnecessary full-stack backend services**:

```text
[ CSV / Excel / Synthetic CSV ]
              │
              ▼
   utils/data_loader.py         (Encoding fallback, Excel sheets, profiling, column mapping)
              │
              ├── raw_df (preserved read-only in Streamlit session_state)
              ▼
   utils/data_cleaning.py       (Non-destructive cleaning pipeline, validation, IQR outliers)
              │
              ├── cleaned_df (separate DataFrame + change log)
              ▼
   ┌──────────────────────┬─────────────────────────┬────────────────────────┐
   │  utils/analytics.py  │  database/connection.py │  utils/insights.py     │
   │  KPIs, EDA, Cohorts  │  MySQL 8.0 / SQLite 3   │  Factual Observations  │
   └──────────┬───────────┴────────────┬────────────┴───────────┬────────────┘
              ▼                        ▼                        ▼
   utils/visualizations.py     utils/sql_queries.py     utils/report_generator.py
   (Plotly / MPL / Seaborn)    (16 Read-Only Queries)   (PDF / MD / JSON / PNG)
              │                        │                        │
              └────────────────────────┴────────────────────────┘
                                       ▼
                        app.py + pages/1..9_*.py
                        (Enterprise Streamlit UI)
```

---

## 2. Canonical Column Mapping Reference

MediInsights adapts to external datasets via `CANONICAL_FIELDS` in `utils/data_loader.py`. Auto-detection runs two passes: exact normalized match, then substring containment match. Users can override any field interactively on **Page 2 — Data Overview**.

| Canonical Key | Display Label | Example Accepted Headers |
| --- | --- | --- |
| `admission_id` | Admission ID | `admission_id`, `adm_id`, `visit_id`, `encounter_id` |
| `patient_id` | Patient ID | `patient_id`, `pat_id`, `mrn`, `patient_code` |
| `age` | Age | `age`, `patient_age`, `age_years` |
| `gender` | Gender | `gender`, `sex`, `patient_gender` |
| `admission_date` | Admission Date | `admission_date`, `admit_date`, `admit_dt`, `visit_date` |
| `discharge_date` | Discharge Date | `discharge_date`, `disch_date`, `disch_dt` |
| `medical_condition` | Medical Condition | `medical_condition`, `condition`, `diagnosis`, `primary_diagnosis` |
| `admission_type` | Admission Type | `admission_type`, `admit_type`, `visit_type`, `priority` |
| `department` | Hospital Department | `hospital_department`, `department`, `dept`, `ward` |
| `length_of_stay` | Length of Stay (Days) | `length_of_stay_days`, `los`, `stay_days` |
| `billing_amount` | Billing Amount | `billing_amount`, `billing`, `total_cost`, `charges` |
| `blood_pressure` | Blood Pressure (Systolic) | `blood_pressure_systolic`, `systolic_bp`, `bp` |
| `readmission` | 30-Day Readmission | `readmission_30_day`, `readmitted`, `readmit_flag` |
| `insurance_provider` | Insurance Provider | `insurance_provider`, `insurance`, `payer` |

---

## 3. Data Cleaning Rules

- **Non-Destructive Guarantee**: Every cleaning operation operates on `raw_df.copy()`.
- **Domain Checks**:
  - Age must be in `[1, 120]`.
  - Billing Amount must be `>= 0`.
  - Length of Stay must be `>= 0`.
  - Systolic BP (if mapped) must be in `[50, 260]`.
  - Discharge Date must not precede Admission Date.
- **Mixed Date Parsing**: ISO strings (`YYYY-MM-DD`) are parsed with `dayfirst=False`; non-ISO strings (e.g., `DD/MM/YYYY`) are parsed with `dayfirst=True` and invalid strings convert safely to `NaT`.
- **Categorical Normalization**: Trims outer/repeated spaces, maps common Gender abbreviations (`M`/`m`/`male` → `Male`, `F`/`f`/`female` → `Female`, `nb`/`non-binary` → `Other`) and Yes/No flags, and applies consistent title casing.
- **All-Null Guard**: Median/mean imputation gracefully skips columns where every value is null.

---

## 4. SQL Query Catalog (16 Analytical Queries)

| ID | Title | Category | SQL Concepts |
| --- | --- | --- | --- |
| `Q01` | Top 15 High-Value Emergency Admissions | Filtering & Sorting | `SELECT`, `WHERE`, `ORDER BY`, `LIMIT` |
| `Q02` | Admission Volume & Billing by Medical Condition | Aggregations | `GROUP BY`, `COUNT`, `AVG`, `SUM`, `MAX` |
| `Q03` | Department Performance Summary | Joins | `INNER JOIN` (3 tables), `COUNT DISTINCT` |
| `Q04` | All Conditions vs. Emergency Cases | Joins | `LEFT JOIN`, `COALESCE` |
| `Q05` | High-Load Departments with Extended Stays | Filtering Groups | `GROUP BY`, `HAVING` |
| `Q06` | Patient Segmentation by Age Group | Segmentation | `CASE WHEN`, `GROUP BY` |
| `Q07` | Admissions Above Average Billing | Subqueries | Scalar subquery in `WHERE` |
| `Q08` | Repeat Patients with Multiple Admissions | Subqueries | `IN` subquery, `HAVING` |
| `Q09` | Monthly Admission & Billing Trend | Time Series | `DATE_FORMAT` / `strftime` |
| `Q10` | Yearly Admission Comparison | Time Series | `YEAR()` / `strftime('%Y')` |
| `Q11` | Rank Conditions by Billing Within Department | Window Functions | `CTE`, `RANK() OVER PARTITION BY` |
| `Q12` | Month-over-Month Admission Growth | Window Functions | `CTE`, `LAG() OVER`, `NULLIF` |
| `Q13` | Cumulative Running Total of Admissions | Window Functions | `CTE`, `SUM() OVER` |
| `Q14` | 30-Day Readmission Rate by Admission Type | Rates & Aggregation | Conditional `SUM(CASE WHEN ...)` |
| `Q15` | Insurance Provider Volume & Market Share | Joins & Ratios | `INNER JOIN`, subquery denominator |
| `Q16` | Billing Quartile Profiling | Window Functions | `CTE`, `NTILE(4) OVER` |

---

## 5. Security & Safety Controls

- **Secrets Hygiene**: `.env` and `.streamlit/secrets.toml` are listed in `.gitignore`. MySQL credentials are loaded strictly via environment variables.
- **SQL Injection / Destructive Query Prevention**: `validate_readonly_sql()` strips SQL comments, rejects multi-statement semicolons, enforces `SELECT` or `WITH` prefix, and blocks DDL/DML/administrative keywords (`DROP`, `DELETE`, `INSERT`, `UPDATE`, `ALTER`, `TRUNCATE`, `CREATE`, `REPLACE`, `GRANT`, `REVOKE`, `PRAGMA`, `ATTACH`, `DETACH`, `EXEC`, `OUTFILE`, etc.).
- **No Real PII**: Sample data uses synthetic identifiers (`PAT-10001`, `ADM-20001`) labeled `SYNTHETIC_DEMO`.
- **Non-Diagnostic Scope**: All UI pages, automated insights, and exported PDF reports clearly state that MediInsights is strictly analytical and educational.

---

## 6. Verification & Testing Summary

Automated suite: `tests/` (**32 passing tests** via Pytest):
- `test_loader_cleaning.py` — loading, CSV/Excel round-trips, empty/invalid rejection, column mapping, cleaning audit, non-destructive guarantee
- `test_eda_viz.py` — KPIs, filters, numeric stats, skewness explanation, correlations, Plotly/Matplotlib/Seaborn rendering
- `test_sql_module.py` — `schema.sql` integrity, read-only SQL validator security tests, all 16 SQL queries execution & dynamic insights
- `test_insights.py` — raw/cleaned automated observations, non-causal phrasing, empty DataFrame handling
- `test_reports.py` — Markdown, JSON, and valid multi-page `%PDF` generation with embedded charts
- `test_edge_and_app.py` — edge cases + live `streamlit.testing.v1.AppTest` render of `app.py` and all 9 pages

Live server health check verified: `HEALTH: ok | ROOT_HTTP: 200`.

---

## 7. Beginner Troubleshooting FAQ

- **`python` opens Microsoft Store on Windows**: Call the project's virtual environment directly with `.\.venv\Scripts\python.exe` and `.\.venv\Scripts\streamlit.exe`.
- **MySQL connection unavailable message on SQL Analytics**: Expected when `USE_MYSQL=false` or MySQL Server isn't started. All 16 SQL queries continue working automatically via the instant SQLite demo engine.
- **PDF export formatting**: Built-in `fpdf2` Helvetica uses Latin-1 encoding; `_pdf_safe()` in `utils/report_generator.py` automatically normalizes dashes, quotes, and symbols so exports succeed reliably.
- **Excel `.xlsx` or `.xls` fails to load**: Verify the file isn't password-protected or corrupt; `.xlsx` uses `openpyxl` and legacy `.xls` uses `xlrd`.

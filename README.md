# MediInsights — Hospital Patient Data Analytics & Visualization Platform

> **Educational & Portfolio Notice:** MediInsights is a Python/SQL/Streamlit data analytics project built strictly for educational, exploratory, and business-analytics purposes. All bundled patient records are **100% synthetic / fictional** (`Data_Source = SYNTHETIC_DEMO`). The platform does **not** provide medical diagnoses, predictions, or treatment recommendations.

---

## 1. Project Overview

**MediInsights** transforms raw hospital admission datasets (CSV or Excel) into clean, validated tables, statistical insights, interactive visualizations, relational SQL query analyses, and executive PDF reports — all inside a polished, enterprise-style Streamlit dashboard.

This project is designed specifically to demonstrate core **Data Analyst** competencies:
- Data ingestion, profiling, and flexible schema/column mapping
- Non-destructive data cleaning & quality validation with Pandas and NumPy
- Exploratory Data Analysis (EDA), descriptive statistics, outlier detection, and correlations
- Normalized relational database design & **16 interview-ready SQL queries** (MySQL 8.0 + instant zero-setup SQLite demo engine)
- Interactive dashboards with Plotly, Matplotlib, and Seaborn
- Automated, evidence-based business insight generation and PDF/CSV reporting

---

## 2. Problem Statement

Healthcare administrators and analysts frequently work with messy, inconsistent admission logs containing missing fields, duplicate rows, mixed date formats, and non-standardized category labels. Turning those raw files into reliable demographic, operational, and condition-level insights requires a reproducible analytics workflow that preserves raw data integrity while making trends easy to explore.

---

## 3. Project Objectives

1. Ingest and profile both bundled synthetic hospital data and user-uploaded CSV/Excel datasets with flexible column mapping.
2. Clean and validate data non-destructively while reporting clear before-and-after quality metrics.
3. Calculate accurate dynamic KPIs, demographic distributions, admission trends, and medical condition breakdowns.
4. Demonstrate practical SQL proficiency across normalized relational tables (`patients`, `departments`, `medical_conditions`, `admissions`).
5. Generate dynamic, non-causal observations and exportable PDF, CSV, Markdown, JSON, and PNG reports.

---

## 4. Technology Stack

| Layer | Technologies |
| --- | --- |
| Programming | Python (`3.14.0` tested) |
| Data Analysis | Pandas, NumPy |
| Database & SQL | MySQL 8.0 (primary schema & sync) + SQLite 3 (instant demo fallback), `mysql-connector-python`, `python-dotenv` |
| Visualization | Plotly, Matplotlib, Seaborn |
| Web Dashboard | Streamlit |
| Reports & Files | `fpdf2` (PDF), `openpyxl` (`.xlsx`), `xlrd` (`.xls`), CSV, JSON, Markdown |
| Testing | Pytest & Streamlit `AppTest` |
| Version Control | Git & GitHub |

---

## 5. Dataset Description

MediInsights ships with a reproducible synthetic generator ([data/generate_synthetic_data.py](data/generate_synthetic_data.py), `SEED = 42`) producing [data/synthetic_hospital_data.csv](data/synthetic_hospital_data.csv):

- **Size**: `1,235` raw rows × `15` columns (`1,200` base admissions across `960` unique fictional patients + `35` exact duplicates)
- **Date Range**: `2023-01-01` to `2025-12-31` (with gentle seasonal patterns)
- **Fields**: `Admission_ID`, `Patient_ID`, `Age`, `Gender`, `Admission_Date`, `Discharge_Date`, `Medical_Condition`, `Admission_Type`, `Hospital_Department`, `Length_of_Stay_Days`, `Billing_Amount`, `Blood_Pressure_Systolic`, `Readmission_30_Day`, `Insurance_Provider`, `Data_Source`
- **Controlled Quality Issues** (to showcase Data Cleaning):
  - `35` exact duplicate rows
  - `353` missing cells across 11 columns (~2–4% per column)
  - Casing/whitespace/abbreviation drift (e.g., `male`, `MALE `, `F`, `EMERGENCY`, `Urgent `)
  - `4` invalid ages (`-5`, `0`, `138`, `152`), `3` negative lengths of stay (`-3`), `1` negative billing value (`-450.0`), extreme billing outliers, `7` mixed `DD/MM/YYYY` dates, and `3` `invalid_date` strings

No real patient data or personally identifiable information (PII) is used.

---

## 6. Data Cleaning Methodology

 implemented in [utils/data_cleaning.py](utils/data_cleaning.py):
- **Strictly non-destructive**: Always creates a separate `cleaned_df`; the original `raw_df` is never modified.
- **Audit checks**: Missing value counts & percentages, exact duplicate detection, categorical inconsistency detection, domain invalid value checks, IQR (`1.5 × IQR`) outlier detection, and a `PASS / WARN / FAIL` validation table.
- **Configurable pipeline**: Optional snake_case headers, deduplication, categorical normalization (`M`/`F`/`male` → `Male`/`Female`), safe numeric coercion, mixed-format date parsing (`YYYY-MM-DD` & `DD/MM/YYYY`), invalid value handling (`set_to_null` or `drop_rows`), missing value imputation (`median`/`mean`/`zero`/`mode`/`unknown`/`drop_rows`), LOS recalculation from valid dates, and optional IQR outlier capping/removal.
- **Default cleaning outcome on bundled synthetic data**:
  - Raw: `1,235` rows, `35` duplicates, `353` missing cells
  - Cleaned (default settings): `1,200` rows, `0` duplicates, `42` remaining `NaT` date cells (dates are intentionally left blank rather than fabricated!)

---

## 7. EDA Methodology

Implemented in [utils/analytics.py](utils/analytics.py) and [utils/visualizations.py](utils/visualizations.py):
- Descriptive statistics: mean, median, mode, min, max, range, standard deviation, variance, Q1, Q3, IQR, P10, P90, P95, and skewness
- Plain-English statistical interpretation (symmetry vs. skewness, spread, range)
- Distributions & outliers: Plotly histograms (with mean/median lines), grouped box plots, Seaborn count plots
- Relationships: Interactive scatter plots, Pearson & Spearman correlation heatmaps (Plotly & Seaborn)
- Frequency distributions with cumulative percentages and missing-value charts

---

## 8. SQL Analysis (MySQL 8.0 + Instant Demo Engine)

Implemented in [database/schema.sql](database/schema.sql), [database/connection.py](database/connection.py), and [utils/sql_queries.py](utils/sql_queries.py):
- **Normalized MySQL 8.0 schema (`mediinsights_db`)**: `patients`, `departments`, `medical_conditions`, `admissions` (with PKs, FKs, indexes, `CHECK` constraints) plus analytical view `vw_hospital_admissions`.
- **16 interview-ready SQL queries** covering: `SELECT`, `WHERE`, `ORDER BY`, `LIMIT`, `GROUP BY`, `HAVING`, `COUNT/AVG/SUM/MIN/MAX`, `COUNT DISTINCT`, `INNER JOIN`, `LEFT JOIN` + `COALESCE`, scalar & `IN` subqueries, `CASE WHEN`, conditional aggregation rates, `DATE_FORMAT()` / `YEAR()`, CTEs (`WITH`), and window functions (`RANK() OVER`, `LAG() OVER`, `SUM() OVER`, `NTILE(4) OVER`).
- **Dual-mode execution**: Connects to **MySQL 8.0** when configured via `.env`, or automatically falls back to an **in-memory SQLite relational mirror** so all 16 queries work immediately without database setup.
- **Security**: All user-entered queries pass through `validate_readonly_sql()`, permitting only single-statement `SELECT` / `WITH` queries and blocking DDL/DML keywords (`DROP`, `DELETE`, `INSERT`, `UPDATE`, `ALTER`, `TRUNCATE`, etc.).

---

## 9. Key Analytical Findings (Bundled Synthetic Dataset, Default Cleaned View)

> *Computed dynamically from the bundled fictional dataset (`1,200` deduplicated records, `960` unique patients).*

- **Repeat Visits**: `240` repeat admission rows across `960` unique patient IDs.
- **Largest Age Group**: `50–64 (Middle-Aged)` accounts for `378` records (`31.5%`); overall mean age is `53.2` years (median `55.0`).
- **Gender Breakdown**: `Female`: `592` (`49.3%`), `Male`: `560`, `Other/Unknown`: `48`.
- **Top Medical Conditions**: **Hypertension** (`186` records, `15.5%`), followed by **Diabetes** (`173`, `14.4%`).
- **Peak Admission Month**: **2023-12** (`49` admissions); lowest month: **2024-06** (`22` admissions).
- **Admission Type Leader**: **Emergency** accounts for `551` admissions (`45.9%`).
- **Stay & Billing (Synthetic)**: Average stay is `4.2` days, average recorded billing is `$9,589.23`, and observed 30-day readmission rate is `15.6%`.
- **Strongest Linear Association**: `Length_of_Stay_Days` and `Billing_Amount` show Pearson `r = +0.78` (*association only — not causation*).
- **Remaining Gaps**: `Discharge_Date` has `39` missing/invalid entries (`3.25%`) preserved as `NaT` rather than fabricated.

---

## 10. Dashboard Features (9 Interactive Pages)

1. **Home (`app.py`)** — Hero overview, snapshot KPIs, quick module links, synthetic data notice.
2. **Executive Dashboard (`1_Dashboard.py`)** — 8 dynamic KPIs, multi-filters (Gender, Age Group, Condition, Date Range, Admission Type, Department), interactive charts, and automated insights.
3. **Data Upload & Overview (`2_Data_Overview.py`)** — CSV/Excel upload (with sheet picker), data profiling, interactive table preview, `df.describe()`, and flexible **Column Mapping**.
4. **Data Cleaning Studio (`3_Data_Cleaning.py`)** — Quality audit tabs, configurable non-destructive pipeline, before-vs-after metrics, change log, and cleaned CSV download.
5. **Exploratory Data Analysis (`4_Exploratory_Data_Analysis.py`)** — Full stats, skewness interpretations, histograms, box plots, Seaborn count plots, scatter plots, Pearson/Spearman heatmaps, frequency & missingness.
6. **Patient Analytics (`5_Patient_Analytics.py`)** — Age cohorts, gender donut, age-by-gender comparisons, cross-tab heatmap, insurance breakdown.
7. **Admission Analytics (`6_Admission_Analytics.py`)** — Monthly trend, yearly totals, day-of-week, calendar-month seasonality, admission type & department breakdowns.
8. **Medical Conditions (`7_Medical_Conditions.py`)** — Condition bar/donut charts, utilization metrics, Condition × Age / Gender / Admission Type heatmaps.
9. **SQL Analytics Studio (`8_SQL_Analytics.py`)** — MySQL 8.0 / SQLite demo toggle, 16 interview-ready SQL queries with MySQL/SQLite tabs, dynamic insights, auto-charts, CSV export, and safe read-only SQL explorer.
10. **Reports & Exports (`9_Reports.py`)** — One-click multi-page PDF report, cleaned CSV, statistical summary CSV, Markdown & JSON summaries, and high-DPI PNG chart downloads.

---

## 11. Project Structure

```text
MEDI-INSIGHTS/
├── app.py                              # Main Streamlit entry point
├── requirements.txt                    # Python dependencies
├── README.md                           # Project overview & setup guide
├── .gitignore                          # Excludes .venv, .env, secrets, caches
├── .env.example                        # Safe MySQL env var template
├── .streamlit/config.toml              # White/navy/light-blue theme
├── pages/
│   ├── 1_Dashboard.py
│   ├── 2_Data_Overview.py
│   ├── 3_Data_Cleaning.py
│   ├── 4_Exploratory_Data_Analysis.py
│   ├── 5_Patient_Analytics.py
│   ├── 6_Admission_Analytics.py
│   ├── 7_Medical_Conditions.py
│   ├── 8_SQL_Analytics.py
│   └── 9_Reports.py
├── utils/
│   ├── data_loader.py                  # CSV/Excel loading & column mapping
│   ├── data_cleaning.py                # Non-destructive cleaning & validation
│   ├── analytics.py                    # KPIs, EDA stats & domain aggregations
│   ├── visualizations.py               # Plotly, Matplotlib & Seaborn charts
│   ├── sql_queries.py                  # 16 analytical SQL queries + insights
│   ├── insights.py                     # Automated non-causal observations
│   ├── report_generator.py             # PDF, MD, JSON & chart export helpers
│   └── ui.py                           # Shared CSS theme & session state
├── database/
│   ├── schema.sql                      # Normalized MySQL 8.0 schema + view
│   └── connection.py                   # MySQL connector + SQLite demo + validator
├── data/
│   ├── generate_synthetic_data.py      # Reproducible dataset generator
│   └── synthetic_hospital_data.csv     # 1,235 fictional patient records
├── notebooks/
│   └── hospital_data_analysis.ipynb    # Portfolio walkthrough notebook
├── docs/
│   └── project_documentation.md        # Detailed technical documentation
├── reports/                            # Export output directory
└── tests/                              # Automated Pytest suite (32 tests)
```

---

## 12. Installation Instructions (Beginner-Friendly, Windows)

1. Open **PowerShell** inside the `MEDI-INSIGHTS` folder.
2. Create a virtual environment (if `.venv` does not already exist):
   ```powershell
   py -m venv .venv
   ```
   *(If `py` says Python is not found, use the full path, e.g. `C:\Users\<YourName>\AppData\Local\Programs\Python\Python314\python.exe -m venv .venv`.)*
3. Install dependencies:
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
4. *(Optional — Live MySQL 8.0)*:
   - Execute `database\schema.sql` inside **MySQL Workbench 8.0**.
   - Copy `.env.example` to `.env`, set `USE_MYSQL=true`, and add your MySQL password. **Never commit `.env` to GitHub.**

---

## 13. How to Run & Test the Application

**Start the Streamlit web dashboard:**
```powershell
.\.venv\Scripts\streamlit.exe run app.py
```
Your browser will open automatically at `http://localhost:8501`.

**Regenerate the synthetic dataset (optional):**
```powershell
.\.venv\Scripts\python.exe data\generate_synthetic_data.py
```

**Run all 32 automated tests:**
```powershell
.\.venv\Scripts\python.exe -m pytest tests -v
```

---

## 14. Screenshots

To add screenshots for your GitHub portfolio, run the app locally, take screenshots of key pages, save them inside a `docs/screenshots/` folder, and uncomment the links below:

```markdown
<!--
![Home & Overview](docs/screenshots/home.png)
![Executive Dashboard](docs/screenshots/dashboard.png)
![Data Cleaning Studio](docs/screenshots/cleaning.png)
![SQL Analytics Studio](docs/screenshots/sql_analytics.png)
-->
```

---

## 15. Deployment Guide (GitHub + Streamlit Community Cloud)

### Step A — Push to GitHub
```powershell
git init
git add .
git commit -m "Initial commit: MediInsights healthcare analytics platform"
git branch -M main
git remote add origin https://github.com/<your-username>/MediInsights.git
git push -u origin main
```
Verify `.env` and `.venv/` do **not** appear in `git status` (`.gitignore` already excludes them).

### Step B — Deploy on Streamlit Community Cloud (Free)
1. Go to https://share.streamlit.io and sign in with GitHub.
2. Click **New app**.
3. Select repository `MediInsights`, branch `main`, main file path `app.py`.
4. Click **Deploy**.
   - MediInsights automatically runs in **Instant SQLite Demo Mode** on the cloud with zero paid services required!

### Step C — Optional Hosted MySQL Database
If you later connect a hosted MySQL 8.0 database (e.g., Aiven, Railway, PlanetScale/RDS):
1. Run `database/schema.sql` against the hosted instance.
2. In Streamlit Cloud → **App Settings → Secrets**, add:
   ```toml
   USE_MYSQL = "true"
   DB_HOST = "your-db-host"
   DB_PORT = "3306"
   DB_NAME = "mediinsights_db"
   DB_USER = "your-db-user"
   DB_PASSWORD = "your-db-password"
   ```
   (And load those keys or keep `.env` strictly local.)

---

## 16. Future Improvements

- Multi-sheet Excel dashboard export containing KPIs, cleaned data, and pivot-style summaries.
- Additional statistical hypothesis tests (e.g., chi-square independence checks for condition × gender, optional `scipy` add-on).
- Saved custom SQL bookmark history per session.
- Automated GitHub Actions workflow running `pytest tests -v` on every pull request.

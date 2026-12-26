"""Reproducible synthetic hospital patient dataset generator for MediInsights.

IMPORTANT:
    All records produced by this script are 100% FICTIONAL / SYNTHETIC.
    No real patient data or personally identifiable information (PII) is used.
    Controlled missing values, duplicates, casing inconsistencies, and a few
    invalid values are intentionally injected so the Data Cleaning module can
    demonstrate real-world preprocessing workflows.

Usage:
    python data/generate_synthetic_data.py
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
BASE_ADMISSIONS = 1200
NUM_UNIQUE_PATIENTS = 960
NUM_DUPLICATES = 35
START_DATE = pd.Timestamp("2023-01-01")
END_DATE = pd.Timestamp("2025-12-31")
OUTPUT_PATH = Path(__file__).resolve().parent / "synthetic_hospital_data.csv"

# Condition -> (default department, base LOS mean, base daily cost, age range mean, age sd, bp shift)
CONDITIONS = {
    "Hypertension": ("Cardiology", 3.5, 1650.0, 62, 13, 24),
    "Diabetes": ("Endocrinology", 4.2, 1500.0, 58, 14, 10),
    "Asthma": ("Pulmonology", 2.8, 1350.0, 34, 18, 0),
    "Coronary Artery Disease": ("Cardiology", 6.1, 2750.0, 67, 10, 18),
    "Pneumonia": ("Pulmonology", 5.4, 1800.0, 54, 21, 5),
    "Osteoarthritis": ("Orthopedics", 4.0, 2200.0, 65, 11, 6),
    "Migraine": ("Neurology", 1.9, 1250.0, 37, 13, 2),
    "Kidney Disease": ("Nephrology", 5.8, 2400.0, 61, 14, 16),
    "Appendicitis": ("General Surgery", 3.2, 2600.0, 29, 15, 0),
    "Anemia": ("Internal Medicine", 3.0, 1300.0, 46, 19, -6),
}

CONDITION_WEIGHTS = [0.16, 0.14, 0.11, 0.10, 0.11, 0.09, 0.08, 0.07, 0.07, 0.07]
GENDERS = ["Male", "Female", "Other"]
GENDER_WEIGHTS = [0.48, 0.50, 0.02]
ADMISSION_TYPES = ["Emergency", "Urgent", "Elective"]
ADMISSION_WEIGHTS = [0.44, 0.30, 0.26]
INSURANCE_PROVIDERS = [
    "PublicHealth Plan",
    "CareShield",
    "MediPrime",
    "WellGuard",
    "Self-Pay",
]
INSURANCE_WEIGHTS = [0.28, 0.24, 0.22, 0.17, 0.09]


def _seasonal_admission_dates(
    rng: np.random.Generator, conditions: list[str]
) -> list[pd.Timestamp]:
    """Generate dates across 2023-2025 with gentle realistic seasonality."""
    all_days = pd.date_range(START_DATE, END_DATE, freq="D")
    months = all_days.month.to_numpy()

    winter_weights = np.where(np.isin(months, [11, 12, 1, 2]), 1.65, 0.85)
    summer_weights = np.where(np.isin(months, [5, 6, 7, 8]), 1.25, 0.92)
    steady_weights = np.ones(len(all_days))

    winter_p = winter_weights / winter_weights.sum()
    summer_p = summer_weights / summer_weights.sum()
    steady_p = steady_weights / steady_weights.sum()

    dates: list[pd.Timestamp] = []
    for cond in conditions:
        if cond in {"Pneumonia", "Asthma"}:
            idx = int(rng.choice(len(all_days), p=winter_p))
        elif cond in {"Osteoarthritis", "Appendicitis"}:
            idx = int(rng.choice(len(all_days), p=summer_p))
        else:
            idx = int(rng.choice(len(all_days), p=steady_p))
        dates.append(pd.Timestamp(all_days[idx]))
    return dates


def generate_synthetic_hospital_data(
    seed: int = SEED,
    base_admissions: int = BASE_ADMISSIONS,
    num_unique_patients: int = NUM_UNIQUE_PATIENTS,
    num_duplicates: int = NUM_DUPLICATES,
) -> pd.DataFrame:
    """Create a reproducible synthetic hospital dataset with controlled quality issues."""
    rng = np.random.default_rng(seed)

    # Create fictional patient master pool so some patients have repeat admissions
    patient_ids = [f"PAT-{10001 + i}" for i in range(num_unique_patients)]
    patient_genders = rng.choice(GENDERS, size=num_unique_patients, p=GENDER_WEIGHTS)
    patient_insurances = rng.choice(
        INSURANCE_PROVIDERS, size=num_unique_patients, p=INSURANCE_WEIGHTS
    )
    # Assign each unique patient a stable base age offset around their first admission
    patient_base_age = rng.integers(1, 90, size=num_unique_patients)

    # Ensure every patient appears at least once, then sample repeat visits
    remaining = max(0, base_admissions - num_unique_patients)
    assigned_idx = np.concatenate(
        [
            np.arange(num_unique_patients),
            rng.integers(0, num_unique_patients, size=remaining),
        ]
    )
    rng.shuffle(assigned_idx)

    condition_names = list(CONDITIONS.keys())
    selected_conditions = rng.choice(
        condition_names, size=base_admissions, p=CONDITION_WEIGHTS
    ).tolist()
    admission_dates = _seasonal_admission_dates(rng, selected_conditions)

    rows = []
    for i in range(base_admissions):
        p_idx = int(assigned_idx[i])
        cond = selected_conditions[i]
        dept, los_mean, daily_cost, age_mean, age_sd, bp_shift = CONDITIONS[cond]

        # Blend patient base age slightly with condition-typical age for realistic profiles
        if i < num_unique_patients or rng.random() < 0.35:
            age = int(np.clip(round(rng.normal(age_mean, age_sd)), 1, 95))
            patient_base_age[p_idx] = age
        else:
            age = int(np.clip(patient_base_age[p_idx] + rng.integers(0, 2), 1, 96))

        adm_type = str(rng.choice(ADMISSION_TYPES, p=ADMISSION_WEIGHTS))
        if adm_type == "Emergency" and rng.random() < 0.25:
            assigned_dept = "Emergency Medicine"
        else:
            assigned_dept = dept

        # Length of stay influenced by condition & admission type
        type_los_factor = {"Emergency": 1.18, "Urgent": 1.02, "Elective": 0.82}[adm_type]
        los_days = int(np.clip(round(rng.gamma(shape=3.0, scale=(los_mean * type_los_factor) / 3.0)), 1, 28))

        adm_date = admission_dates[i]
        # Avoid dates past 2026-01-31 for discharge realism
        dis_date = adm_date + pd.Timedelta(days=los_days)

        # Fictional billing correlated with LOS, department daily cost, and admission type
        type_cost_factor = {"Emergency": 1.28, "Urgent": 1.05, "Elective": 0.92}[adm_type]
        noise = rng.normal(1.0, 0.14)
        billing = round(max(650.0, los_days * daily_cost * type_cost_factor * noise), 2)

        # Fictional systolic blood pressure gently correlated with age and condition
        bp_sys = int(np.clip(round(104 + 0.38 * age + bp_shift + rng.normal(0, 11)), 85, 205))

        # 30-day readmission probability higher for Emergency, older patients, and chronic conditions
        readm_prob = 0.08
        if adm_type == "Emergency":
            readm_prob += 0.06
        if cond in {"Coronary Artery Disease", "Kidney Disease", "Pneumonia", "Diabetes"}:
            readm_prob += 0.05
        if age >= 65:
            readm_prob += 0.04
        readmitted = "Yes" if rng.random() < readm_prob else "No"

        rows.append(
            {
                "Admission_ID": f"ADM-{20001 + i}",
                "Patient_ID": patient_ids[p_idx],
                "Age": age,
                "Gender": str(patient_genders[p_idx]),
                "Admission_Date": adm_date.strftime("%Y-%m-%d"),
                "Discharge_Date": dis_date.strftime("%Y-%m-%d"),
                "Medical_Condition": cond,
                "Admission_Type": adm_type,
                "Hospital_Department": assigned_dept,
                "Length_of_Stay_Days": los_days,
                "Billing_Amount": billing,
                "Blood_Pressure_Systolic": bp_sys,
                "Readmission_30_Day": readmitted,
                "Insurance_Provider": str(patient_insurances[p_idx]),
                "Data_Source": "SYNTHETIC_DEMO",
            }
        )

    df = pd.DataFrame(rows)

    # Sort chronologically before injecting controlled issues & duplicates
    df = df.sort_values(["Admission_Date", "Admission_ID"]).reset_index(drop=True)

    # --- Controlled data quality issues (for Data Cleaning demonstration) ---
    # 1. Missing values (~2% to ~5% in selected columns)
    missing_specs = {
        "Age": 30,
        "Gender": 24,
        "Discharge_Date": 36,
        "Medical_Condition": 22,
        "Admission_Type": 18,
        "Hospital_Department": 20,
        "Billing_Amount": 44,
        "Blood_Pressure_Systolic": 38,
        "Readmission_30_Day": 28,
        "Insurance_Provider": 40,
    }
    for col, count in missing_specs.items():
        idxs = rng.choice(len(df), size=count, replace=False)
        df.loc[idxs, col] = np.nan
        if col == "Discharge_Date":
            df.loc[idxs, "Length_of_Stay_Days"] = np.nan

    # 2. Inconsistent categorical formatting (casing / whitespace / abbreviations)
    gender_variants = {"Male": ["male", "MALE ", "M"], "Female": ["female", "FEMALE", "F"]}
    valid_gender_idx = df[df["Gender"].isin(["Male", "Female"])].index.to_numpy()
    for idx in rng.choice(valid_gender_idx, size=24, replace=False):
        current = df.at[idx, "Gender"]
        df.at[idx, "Gender"] = str(rng.choice(gender_variants[current]))

    cond_idx = df[df["Medical_Condition"].notna()].index.to_numpy()
    for idx in rng.choice(cond_idx, size=18, replace=False):
        val = str(df.at[idx, "Medical_Condition"])
        df.at[idx, "Medical_Condition"] = str(
            rng.choice([val.lower(), val.upper(), f" {val} "])
        )

    adm_type_idx = df[df["Admission_Type"].notna()].index.to_numpy()
    for idx in rng.choice(adm_type_idx, size=16, replace=False):
        val = str(df.at[idx, "Admission_Type"])
        df.at[idx, "Admission_Type"] = str(rng.choice([val.lower(), val.upper(), f"{val} "]))

    # 3. Controlled invalid values & extreme outliers
    age_valid = df[df["Age"].notna()].index.to_numpy()
    invalid_age_idxs = rng.choice(age_valid, size=4, replace=False)
    for idx, bad_age in zip(invalid_age_idxs, [-5, 0, 138, 152]):
        df.at[idx, "Age"] = bad_age

    # Extreme billing outliers (kept numeric to show IQR/Z-score detection)
    bill_valid = df[df["Billing_Amount"].notna()].index.to_numpy()
    outlier_bill_idxs = rng.choice(bill_valid, size=5, replace=False)
    for idx, bad_bill in zip(outlier_bill_idxs, [88500.0, 96200.0, 112400.0, -450.0, 79900.0]):
        df.at[idx, "Billing_Amount"] = bad_bill

    # Mixed/invalid date strings (kept minimal so trends remain reliable)
    date_candidates = rng.choice(df.index.to_numpy(), size=10, replace=False)
    for idx in date_candidates[:7]:
        parsed = pd.to_datetime(df.at[idx, "Admission_Date"])
        df.at[idx, "Admission_Date"] = parsed.strftime("%d/%m/%Y")
    for idx in date_candidates[7:]:
        df.at[idx, "Admission_Date"] = "invalid_date"

    # Controlled discharge before admission (3 records)
    dis_valid = df[df["Discharge_Date"].notna() & (df["Admission_Date"].str.match(r"^\d{4}-\d{2}-\d{2}$"))].index.to_numpy()
    for idx in rng.choice(dis_valid, size=3, replace=False):
        adm = pd.to_datetime(df.at[idx, "Admission_Date"])
        df.at[idx, "Discharge_Date"] = (adm - pd.Timedelta(days=3)).strftime("%Y-%m-%d")
        df.at[idx, "Length_of_Stay_Days"] = -3

    # 4. Controlled exact duplicate rows
    dup_rows = df.sample(n=num_duplicates, random_state=seed)
    df = pd.concat([df, dup_rows], ignore_index=True)

    return df


def main() -> None:
    df = generate_synthetic_hospital_data()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_PATH, index=False)

    print(f"Generated synthetic dataset: {OUTPUT_PATH}")
    print(f"Total rows (incl. duplicates): {len(df)}")
    print(f"Total columns: {df.shape[1]}")
    print(f"Exact duplicate rows: {df.duplicated().sum()}")
    print(f"Unique Patient_IDs: {df['Patient_ID'].nunique()}")
    print("\nMissing values per column:")
    missing = df.isna().sum()
    print(missing[missing > 0].to_string())


if __name__ == "__main__":
    main()

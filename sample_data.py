"""
Synthetic clinical trial data generator and eCRF validation logic.

Simulates the data quality checks performed by a Clinical Data Coordinator:
- eCRF completeness validation
- Data reconciliation (EDC vs source)
- Query management
- Edit check execution
- CRF completion metrics
"""
from __future__ import annotations

import random
import pandas as pd
from datetime import datetime, timedelta


SITES = ["Site 01 - Edinburgh", "Site 02 - Glasgow", "Site 03 - Leeds", "Site 04 - London", "Site 05 - Manchester"]
EDIT_CHECK_TYPES = ["Range Check", "Cross-Field Check", "Consistency Check", "Completeness Check", "Format Check"]
QUERY_STATUS = ["Open", "Answered", "Closed"]
DATA_SOURCES = ["EDC", "Central Lab", "ECG", "Pharmacy", "Local Lab"]


def generate_crf_data(n: int = 80, seed: int = 42) -> pd.DataFrame:
    """Generate synthetic CRF record data with completeness and validation issues."""
    random.seed(seed)
    records = []
    base_date = datetime(2025, 9, 1)

    for i in range(1, n + 1):
        site = random.choice(SITES)
        has_completeness_issue = random.random() < 0.20
        has_range_violation = random.random() < 0.15
        has_consistency_issue = random.random() < 0.12

        visit_date = base_date + timedelta(days=random.randint(0, 120))
        age = random.randint(18, 75) if not has_range_violation else random.choice([15, 80, 90])

        records.append({
            "subject_id": f"SUB-{i:04d}",
            "site": site,
            "visit": random.choice(["Screening", "Day 1", "Week 4", "Week 8", "Week 12", "End of Study"]),
            "visit_date": visit_date.strftime("%Y-%m-%d"),
            "age": age,
            "gender": random.choice(["M", "F"]),
            "weight_kg": round(random.uniform(50, 110), 1),
            "height_cm": random.randint(155, 195) if not has_completeness_issue else None,
            "systolic_bp": random.randint(100, 160) if not has_completeness_issue else None,
            "diastolic_bp": random.randint(60, 100),
            "adverse_event_reported": random.choice([True, False]),
            "concomitant_medication": random.choice(["None", "Aspirin", "Metformin", "Lisinopril"]),
            "has_completeness_issue": has_completeness_issue,
            "has_range_violation": has_range_violation,
            "has_consistency_issue": has_consistency_issue,
        })

    return pd.DataFrame(records)


def run_edit_checks(df: pd.DataFrame) -> pd.DataFrame:
    """Execute edit checks and return a queries DataFrame."""
    queries = []

    for _, row in df.iterrows():
        # Completeness checks
        if pd.isna(row["height_cm"]):
            queries.append({
                "query_id": f"QRY-{len(queries)+1:04d}",
                "subject_id": row["subject_id"],
                "site": row["site"],
                "field": "height_cm",
                "edit_check_type": "Completeness Check",
                "description": "Height (cm) is missing — required field",
                "status": random.choice(QUERY_STATUS),
                "raised_date": (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d"),
            })

        if pd.isna(row["systolic_bp"]):
            queries.append({
                "query_id": f"QRY-{len(queries)+1:04d}",
                "subject_id": row["subject_id"],
                "site": row["site"],
                "field": "systolic_bp",
                "edit_check_type": "Completeness Check",
                "description": "Systolic BP is missing — required at each visit",
                "status": random.choice(QUERY_STATUS),
                "raised_date": (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d"),
            })

        # Range checks
        if not pd.isna(row["age"]) and (row["age"] < 18 or row["age"] > 75):
            queries.append({
                "query_id": f"QRY-{len(queries)+1:04d}",
                "subject_id": row["subject_id"],
                "site": row["site"],
                "field": "age",
                "edit_check_type": "Range Check",
                "description": f"Age {row['age']} is outside protocol eligibility range (18–75 years)",
                "status": random.choice(QUERY_STATUS),
                "raised_date": (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d"),
            })

        # Consistency checks
        if row["has_consistency_issue"]:
            queries.append({
                "query_id": f"QRY-{len(queries)+1:04d}",
                "subject_id": row["subject_id"],
                "site": row["site"],
                "field": "concomitant_medication",
                "edit_check_type": "Cross-Field Check",
                "description": "Adverse event reported but no concomitant medication recorded — please review",
                "status": random.choice(QUERY_STATUS),
                "raised_date": (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d"),
            })

    return pd.DataFrame(queries) if queries else pd.DataFrame(
        columns=["query_id", "subject_id", "site", "field", "edit_check_type", "description", "status", "raised_date"]
    )


def generate_reconciliation_data(n: int = 60, seed: int = 99) -> pd.DataFrame:
    """Generate third-party data reconciliation summary (EDC vs central lab)."""
    random.seed(seed)
    records = []

    for i in range(1, n + 1):
        edc_value = round(random.uniform(3.5, 6.5), 2)
        has_discrepancy = random.random() < 0.18
        lab_value = round(edc_value + random.uniform(-0.5, 0.5), 2) if has_discrepancy else edc_value

        records.append({
            "subject_id": f"SUB-{i:04d}",
            "data_source": random.choice(DATA_SOURCES),
            "parameter": random.choice(["Glucose", "HbA1c", "ALT", "Creatinine", "Haemoglobin"]),
            "edc_value": edc_value,
            "external_value": lab_value,
            "discrepancy": has_discrepancy,
            "discrepancy_magnitude": round(abs(edc_value - lab_value), 3),
            "reconciled": random.choice([True, False]) if has_discrepancy else True,
        })

    return pd.DataFrame(records)


def compute_crf_completion_metrics(df: pd.DataFrame) -> dict:
    """Compute CRF completion rate metrics by site."""
    total = len(df)
    complete = df[~df["has_completeness_issue"]].shape[0]
    rate = round(100 * complete / total, 1) if total > 0 else 0

    by_site = (
        df.groupby("site")
        .apply(lambda g: round(100 * (1 - g["has_completeness_issue"].mean()), 1))
        .reset_index()
        .rename(columns={0: "completion_pct"})
    )

    return {
        "overall_completion_pct": rate,
        "total_records": total,
        "complete_records": complete,
        "by_site": by_site,
    }

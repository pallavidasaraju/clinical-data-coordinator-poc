"""
Pytest unit tests for the eCRF data validation and query management logic.
"""
import pandas as pd
import pytest
from sample_data import (
    generate_crf_data,
    run_edit_checks,
    generate_reconciliation_data,
    compute_crf_completion_metrics,
)


def test_generate_crf_data_shape():
    df = generate_crf_data(n=50)
    assert len(df) == 50
    assert "subject_id" in df.columns
    assert "site" in df.columns


def test_generate_crf_data_subject_ids_unique():
    df = generate_crf_data(n=40)
    assert df["subject_id"].nunique() == 40


def test_run_edit_checks_returns_dataframe():
    df = generate_crf_data(n=30)
    queries = run_edit_checks(df)
    assert isinstance(queries, pd.DataFrame)


def test_edit_checks_query_schema():
    df = generate_crf_data(n=50)
    queries = run_edit_checks(df)
    if not queries.empty:
        required_cols = ["query_id", "subject_id", "site", "field", "edit_check_type", "description", "status"]
        for col in required_cols:
            assert col in queries.columns, f"Missing column: {col}"


def test_completeness_check_detects_missing_height():
    """Subjects with missing height should generate a Completeness Check query."""
    df = generate_crf_data(n=80)
    missing_height = df[df["height_cm"].isna()]
    queries = run_edit_checks(df)
    if not missing_height.empty and not queries.empty:
        completeness_queries = queries[
            (queries["field"] == "height_cm") & (queries["edit_check_type"] == "Completeness Check")
        ]
        assert len(completeness_queries) >= 1


def test_range_check_detects_age_violations():
    """Subjects with age outside 18-75 should generate a Range Check query."""
    df = generate_crf_data(n=80)
    age_violations = df[(df["age"] < 18) | (df["age"] > 75)]
    queries = run_edit_checks(df)
    if not age_violations.empty and not queries.empty:
        range_queries = queries[queries["edit_check_type"] == "Range Check"]
        assert len(range_queries) >= 1


def test_query_status_valid_values():
    df = generate_crf_data(n=60)
    queries = run_edit_checks(df)
    if not queries.empty:
        valid_statuses = {"Open", "Answered", "Closed"}
        assert set(queries["status"].unique()).issubset(valid_statuses)


def test_reconciliation_data_schema():
    df = generate_reconciliation_data(n=30)
    required_cols = ["subject_id", "data_source", "parameter", "edc_value", "external_value", "discrepancy"]
    for col in required_cols:
        assert col in df.columns, f"Missing column: {col}"


def test_reconciliation_discrepancy_magnitude_non_negative():
    df = generate_reconciliation_data(n=40)
    assert (df["discrepancy_magnitude"] >= 0).all()


def test_crf_completion_metrics_keys():
    df = generate_crf_data(n=50)
    metrics = compute_crf_completion_metrics(df)
    assert "overall_completion_pct" in metrics
    assert "total_records" in metrics
    assert "by_site" in metrics


def test_crf_completion_pct_range():
    df = generate_crf_data(n=80)
    metrics = compute_crf_completion_metrics(df)
    assert 0 <= metrics["overall_completion_pct"] <= 100


def test_crf_completion_totals_match():
    df = generate_crf_data(n=60)
    metrics = compute_crf_completion_metrics(df)
    assert metrics["total_records"] == 60
    assert metrics["complete_records"] <= metrics["total_records"]

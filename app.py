"""
Clinical Data Coordinator POC — Streamlit Dashboard

Simulates the data quality monitoring and query management workflows
performed by a Clinical Data Coordinator at a CRO such as ICON Strategic Solutions.
"""
import streamlit as st
import pandas as pd
import altair as alt
from sample_data import (
    generate_crf_data,
    run_edit_checks,
    generate_reconciliation_data,
    compute_crf_completion_metrics,
)

st.set_page_config(
    page_title="Clinical Data Coordinator — Quality Monitor",
    page_icon="🔬",
    layout="wide",
)

st.title("🔬 Clinical Data Quality Monitor")
st.caption(
    "Proof-of-concept simulating eCRF validation, query management, and data reconciliation "
    "for clinical trial data coordinators — demonstrating ICH-GCP-aligned data quality practices."
)

# --- Sidebar ---
st.sidebar.header("Study Parameters")
n_subjects = st.sidebar.slider("Number of subjects", 40, 200, 80, 20)
show_closed = st.sidebar.checkbox("Include closed queries", value=True)
site_filter = st.sidebar.multiselect(
    "Filter by site",
    ["Site 01 - Edinburgh", "Site 02 - Glasgow", "Site 03 - Leeds", "Site 04 - London", "Site 05 - Manchester"],
    default=[],
)

# --- Generate data ---
crf_df = generate_crf_data(n=n_subjects)
queries_df = run_edit_checks(crf_df)
recon_df = generate_reconciliation_data(n=min(n_subjects, 60))
metrics = compute_crf_completion_metrics(crf_df)

if site_filter:
    crf_df = crf_df[crf_df["site"].isin(site_filter)]
    queries_df = queries_df[queries_df["site"].isin(site_filter)] if not queries_df.empty else queries_df

if not show_closed and not queries_df.empty:
    queries_df = queries_df[queries_df["status"] != "Closed"]

# --- KPI Row ---
col1, col2, col3, col4 = st.columns(4)
col1.metric("CRF Completion Rate", f"{metrics['overall_completion_pct']}%")
col2.metric("Total Subjects", metrics["total_records"])
open_q = len(queries_df[queries_df["status"] == "Open"]) if not queries_df.empty else 0
col3.metric("Open Queries", open_q)
discrepancies = recon_df["discrepancy"].sum() if not recon_df.empty else 0
col4.metric("Reconciliation Discrepancies", int(discrepancies))

st.divider()

# --- Tab layout ---
tab1, tab2, tab3, tab4 = st.tabs(
    ["📋 CRF Completion", "⚠️ Query Management", "🔄 Data Reconciliation", "📊 Site Metrics"]
)

with tab1:
    st.subheader("CRF Completion by Site")
    site_metrics = metrics["by_site"]
    chart = (
        alt.Chart(site_metrics)
        .mark_bar()
        .encode(
            x=alt.X("completion_pct:Q", title="Completion %", scale=alt.Scale(domain=[0, 100])),
            y=alt.Y("site:N", title="Site", sort="-x"),
            color=alt.condition(
                alt.datum.completion_pct < 80,
                alt.value("#e53e3e"),
                alt.value("#38a169"),
            ),
            tooltip=["site", "completion_pct"],
        )
        .properties(height=200)
    )
    st.altair_chart(chart, use_container_width=True)

    st.subheader("Subject Records with Issues")
    flagged = crf_df[crf_df["has_completeness_issue"] | crf_df["has_range_violation"] | crf_df["has_consistency_issue"]]
    st.dataframe(
        flagged[["subject_id", "site", "visit", "age", "height_cm", "systolic_bp", "has_completeness_issue", "has_range_violation"]].reset_index(drop=True),
        use_container_width=True,
    )

with tab2:
    st.subheader("Query Management Dashboard")
    if queries_df.empty:
        st.info("No queries for current selection.")
    else:
        # Query status breakdown
        status_counts = queries_df["status"].value_counts().reset_index()
        status_counts.columns = ["status", "count"]
        pie = (
            alt.Chart(status_counts)
            .mark_arc(innerRadius=40)
            .encode(
                theta="count:Q",
                color=alt.Color(
                    "status:N",
                    scale=alt.Scale(
                        domain=["Open", "Answered", "Closed"],
                        range=["#e53e3e", "#ed8936", "#38a169"],
                    ),
                ),
                tooltip=["status", "count"],
            )
            .properties(height=200, title="Query Status Distribution")
        )
        st.altair_chart(pie, use_container_width=True)

        # Edit check type breakdown
        ec_counts = queries_df["edit_check_type"].value_counts().reset_index()
        ec_counts.columns = ["edit_check_type", "count"]
        bar = (
            alt.Chart(ec_counts)
            .mark_bar(color="#4299e1")
            .encode(
                x="count:Q",
                y=alt.Y("edit_check_type:N", sort="-x"),
                tooltip=["edit_check_type", "count"],
            )
            .properties(height=160, title="Queries by Edit Check Type")
        )
        st.altair_chart(bar, use_container_width=True)

        st.dataframe(
            queries_df[["query_id", "subject_id", "site", "field", "edit_check_type", "description", "status", "raised_date"]].reset_index(drop=True),
            use_container_width=True,
        )

        csv = queries_df.to_csv(index=False).encode("utf-8")
        st.download_button("📥 Export Query Log (CSV)", csv, "query_log.csv", "text/csv")

with tab3:
    st.subheader("Third-Party Data Reconciliation")
    st.caption("Compares EDC-entered values against external data sources (central lab, ECG, pharmacy).")
    discrepant = recon_df[recon_df["discrepancy"]]
    reconciled_pct = round(100 * recon_df["reconciled"].mean(), 1) if not recon_df.empty else 0

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Records", len(recon_df))
    c2.metric("Discrepancies Found", int(recon_df["discrepancy"].sum()))
    c3.metric("Reconciled", f"{reconciled_pct}%")

    if not discrepant.empty:
        st.subheader("Discrepant Records")
        st.dataframe(
            discrepant[["subject_id", "data_source", "parameter", "edc_value", "external_value", "discrepancy_magnitude", "reconciled"]].reset_index(drop=True),
            use_container_width=True,
        )

with tab4:
    st.subheader("Site-Level Data Quality Summary")
    site_summary = (
        crf_df.groupby("site")
        .agg(
            total_subjects=("subject_id", "count"),
            completeness_issues=("has_completeness_issue", "sum"),
            range_violations=("has_range_violation", "sum"),
            consistency_issues=("has_consistency_issue", "sum"),
        )
        .reset_index()
    )
    site_summary["total_issues"] = (
        site_summary["completeness_issues"]
        + site_summary["range_violations"]
        + site_summary["consistency_issues"]
    )
    st.dataframe(site_summary, use_container_width=True)

    issues_long = site_summary.melt(
        id_vars="site",
        value_vars=["completeness_issues", "range_violations", "consistency_issues"],
        var_name="issue_type",
        value_name="count",
    )
    bar2 = (
        alt.Chart(issues_long)
        .mark_bar()
        .encode(
            x="site:N",
            y="count:Q",
            color="issue_type:N",
            tooltip=["site", "issue_type", "count"],
        )
        .properties(height=280, title="Data Issues by Site and Type")
    )
    st.altair_chart(bar2, use_container_width=True)

st.sidebar.markdown("---")
st.sidebar.caption("Built by Pallavi Dasaraju as a proof of concept for the Clinical Data Coordinator role at ICON Strategic Solutions.")

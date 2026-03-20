# Clinical Data Coordinator — eCRF Quality Monitor

A Python/Streamlit proof-of-concept demonstrating clinical data management quality monitoring — simulating the eCRF validation, query management, and data reconciliation workflows performed by Clinical Data Coordinators in pharmaceutical and CRO settings.

## What It Does

- **eCRF completeness validation** — flags records with missing required fields (height, BP, age violations)
- **Edit check execution** — applies Completeness, Range, Cross-Field, and Consistency checks to CRF data
- **Query management dashboard** — tracks Open/Answered/Closed queries by edit check type and site
- **Third-party data reconciliation** — compares EDC values against external data sources (central lab, ECG, pharmacy)
- **CRF completion metrics** — site-level completion rates and data quality KPIs
- **Query export** — CSV download of all open/answered queries for data management review

## Architecture

```
clinical-data-coordinator-poc/
├── app.py              # Streamlit dashboard (main entry point)
├── sample_data.py      # Synthetic CRF generator + validation/reconciliation logic
├── tests/
│   └── test_validation.py  # Pytest unit tests
├── requirements.txt
└── README.md
```

## Quick Start

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Running Tests

```bash
pytest tests/ -v
```

## Relevance to the Role

This POC demonstrates:
- **Clinical data management thinking** — eCRF validation, edit check logic, completeness scoring
- **ICH-GCP awareness** — documentation discipline and regulatory-aligned data quality practices
- **Query management** — structured tracking of data discrepancies from open to closed
- **Data reconciliation** — EDC vs external data source comparison workflows
- **CRO domain understanding** — site-level metrics, cross-functional data management workflows

Built by Pallavi Dasaraju as a proof of concept for the Clinical Data Coordinator role at ICON Strategic Solutions.

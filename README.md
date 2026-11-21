# CommerceFlow: E-commerce Analytics Platform on Real Olist Data

[![CI](https://github.com/Rasika1200/CommerceFlow/actions/workflows/ci.yml/badge.svg)](https://github.com/Rasika1200/CommerceFlow/actions/workflows/ci.yml)
![Python 3.11](https://img.shields.io/badge/python-3.11-blue)
![dbt](https://img.shields.io/badge/dbt-1.8%2B-orange)
![DuckDB](https://img.shields.io/badge/DuckDB-warehouse-yellow)
![Airflow 3](https://img.shields.io/badge/Airflow-3.1-017CEE)

An end-to-end analytics engineering project on the **Brazilian E-Commerce Public Dataset by Olist**: about 100k real marketplace orders (Sep 2016 to Oct 2018) ingested, validated, modeled into a tested star schema with dbt, orchestrated with Airflow, and served in a Streamlit dashboard.

**Business question:** what drives customer satisfaction and repeat purchases on a two-sided marketplace?

## Headline findings

| Metric | Value |
| :--- | ---: |
| Orders / delivered orders | 99,441 / 96,478 |
| Delivered revenue (payments) | R$ 15.4M |
| Average order value | R$ 159.85 |
| On-time delivery rate | 93.2% (median delivery: 10 days) |
| Repeat-customer rate | 3.1% of 96,096 customers |
| **Avg review: on-time vs late delivery** | **4.28 vs 2.26 stars** |

Late deliveries are the strongest single signal in the data: they nearly halve the average review score, and only about 3% of customers ever buy again. Phase 2 (below) models both outcomes.

## Architecture

```mermaid
flowchart LR
    A[Olist CSVs<br/>8 tables, 551k rows] --> B[Validate<br/>schema, keys, amounts, timestamps]
    B -- bad rows --> Q[(Quarantine<br/>with reason)]
    B --> L[(Parquet lake<br/>Hive-partitioned, ZSTD,<br/>SHA-256 manifests)]
    B --> R[(DuckDB raw)]
    R --> S[dbt staging<br/>8 views]
    S --> I[dbt intermediate<br/>3 models]
    I --> M[dbt marts<br/>4 facts, 4 dims, 2 aggs]
    M --> N[SCD2 snapshot]
    M --> T{51 dbt tests +<br/>reconciliation}
    T --> D[Streamlit dashboard]
    subgraph Airflow 3 DAG
      B
      S
      I
      M
      N
      T
    end
```

## What's in it

- **Ingestion and data quality (Python, pandas):** schema and key validation, quarantine of bad rows with a reason column, watermark-based incremental filtering, retries with backoff, structured JSON logs with run IDs.
- **Data lake:** validated data lands as ZSTD Parquet, partitioned by `source` and `ingest_date`, with a manifest per file (row count, size, SHA-256).
- **dbt modeling:** 21 models (staging, intermediate, marts) in a star schema, plus a dbt snapshot for **SCD Type 2** customer location history.
- **Testing:** 51 dbt tests (unique and not-null keys, fact-to-dimension relationships, accepted values, custom business rules) and 18 pytest tests (validation edge cases, end-to-end pipeline, layer reconciliation, every dashboard page). Raw-to-mart row counts and payment totals (R$ 16,008,872.12) reconcile exactly.
- **Orchestration:** Apache Airflow 3 DAG with six tasks (`ingest_and_validate >> dbt_staging >> dbt_marts >> dbt_snapshot >> dbt_test >> reconcile`), retries, and a daily schedule. A single-process runner handles local use and CI.
- **Dashboard (Streamlit, Plotly):** executive KPIs, revenue, customers, products and delivery, and pipeline monitoring.
- **CI (GitHub Actions):** lint, download the real dataset, run the full pipeline and dbt tests, pytest with coverage, benchmarks.
- **Cloud-ready:** the same dbt project targets **BigQuery** with `DBT_TARGET=bigquery`.

See [docs/design_decisions.md](docs/design_decisions.md) for the data issues the real dataset surfaced and how each is handled, and [docs/data_dictionary.md](docs/data_dictionary.md) for every table and grain.

## Performance (real data, laptop-class VM)

| Benchmark | Result |
| :--- | ---: |
| Full pipeline: ingest, validate, land, 21 models, snapshot, 51 tests | ~10 s for 551,535 rows (~55k rows/s) |
| Monthly revenue: staging joins vs marts | 18.2 ms vs 3.6 ms (5x) |
| Repeat-customer rate: staging joins vs marts | 21.8 ms vs 0.4 ms (55x) |
| Units by category: staging joins vs marts | 8.6 ms vs 0.4 ms (22x) |

Each query pair is asserted to return identical results before it is timed. Reproduce with `python benchmarks/benchmark_pipeline.py`.

## Quickstart

```bash
git clone https://github.com/Rasika1200/CommerceFlow.git && cd CommerceFlow
python3.11 -m venv .venv && source .venv/bin/activate
pip install ".[dev]"

python scripts/download_olist.py          # real Olist CSVs, row counts verified
PYTHONPATH=. python orchestration/runner.py  # ingest -> dbt -> snapshot -> tests
PYTHONPATH=. pytest                          # 18 tests
streamlit run dashboard/app.py               # http://localhost:8501
```

**Airflow:** `docker compose up` starts the dashboard and Airflow 3 standalone (http://localhost:8080) with the DAG mounted. To run the DAG without Docker: `airflow dags test commerceflow_pipeline`.

**BigQuery:** `pip install ".[bigquery]"`, run `gcloud auth application-default login`, then `DBT_TARGET=bigquery GCP_PROJECT=<project> dbt build --project-dir transformations --profiles-dir transformations`.

## Project layout

```
ingestion/        extract, validate (quarantine), incremental watermarks, load (lake + DuckDB)
transformations/  dbt project: staging / intermediate / marts, snapshot, tests, macros
orchestration/    runner.py (local/CI) and dags/commerceflow_pipeline.py (Airflow 3)
dashboard/        Streamlit app and pages
tests/            unit, integration, reconciliation, dashboard smoke tests
benchmarks/       pipeline throughput and query latency
scripts/          dataset download with row-count verification
```

## Roadmap

- **Phase 2: data science on the marts.** Repeat-purchase prediction (XGBoost + SHAP), customer segmentation and CLV (RFM, K-Means, BG/NBD), category demand forecasting with time-series cross-validation, sentiment on the Portuguese review text, MLflow tracking, and a FastAPI scoring endpoint.
- **Phase 3:** hosted live demo.

## Data and license

The data is the Olist public dataset ([Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0). It is downloaded at run time and not committed. Code is MIT licensed.

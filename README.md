# CommerceFlow: E-commerce Analytics and ML Platform on Real Olist Data

[![CI](https://github.com/Rasika1200/CommerceFlow/actions/workflows/ci.yml/badge.svg)](https://github.com/Rasika1200/CommerceFlow/actions/workflows/ci.yml)
![Python 3.11](https://img.shields.io/badge/python-3.11-blue)
![dbt](https://img.shields.io/badge/dbt-1.8%2B-orange)
![DuckDB](https://img.shields.io/badge/DuckDB-warehouse-yellow)
![Airflow 3](https://img.shields.io/badge/Airflow-3.1-017CEE)
![XGBoost](https://img.shields.io/badge/XGBoost-SHAP-green)
![MLflow](https://img.shields.io/badge/MLflow-tracking%20%26%20registry-0194E2)
![FastAPI](https://img.shields.io/badge/FastAPI-serving-009688)
![Snowflake](https://img.shields.io/badge/Snowflake-verified-29B5E8)

An end-to-end analytics engineering and data science project on the **Brazilian E-Commerce Public Dataset by Olist**: about 100k real marketplace orders (Sep 2016 to Oct 2018) ingested, validated and modeled into a tested star schema with dbt, orchestrated with Airflow, then used to train a **late-delivery risk model** and **customer segmentation and lifetime value models**, tracked in MLflow, served with FastAPI and shown in Streamlit.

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

Late deliveries are the strongest single signal in the data: they nearly halve the average review score, and only about 3% of customers ever buy again. The ML layer models both.

## ML results

Full model card, protocol and caveats: [docs/ml_results.md](docs/ml_results.md).

**Late-delivery risk (scored at order approval).** XGBoost on 32 features known at approval time, built in a dbt feature mart, including *promise slack* (promised days minus the route's historical delivery time), seller and route history, and recent network delay. It was selected by rolling-origin cross-validation over 11 candidates and evaluated once on a later hold-out period.

| | ROC-AUC | Riskiest 10% of orders hold | Lift |
| :--- | ---: | ---: | ---: |
| Cross-validation (Oct 2017 to Mar 2018) | 0.65 / 0.70 | | 2.0x / 2.4x |
| Hold-out test (Apr to Aug 2018, 32,552 orders) | 0.64 | 22.8% of late deliveries | 2.3x |

A leakage test recomputes the history features by brute force for random orders and requires an exact match. Delays here are driven by network-wide shocks, so ranking quality is moderate. The model's advantage is stability: a one-feature rule swings from 1.1x to 2.4x lift across periods, while the model holds 2.0x to 2.4x.

**Customer value.** RFM plus K-Means (k = 3 by silhouette) and BG/NBD plus Gamma-Gamma CLV. Validated out of time, the model predicted 813 repeat purchases over 6 months vs 700 actual, and its top-decile customers returned at 2.3x the rate of everyone else.

| Segment | Customers | Avg 12-month CLV |
| :--- | ---: | ---: |
| Repeat buyers | 2,015 | R$ 21.84 |
| Recent one-time buyers | 21,176 | R$ 3.66 |
| Lapsed one-time buyers | 70,166 | R$ 1.83 |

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
    M --> F[dbt ML feature mart<br/>point-in-time features]
    T --> D[Streamlit dashboard]
    F --> X[XGBoost late-delivery model<br/>rolling-origin CV, SHAP]
    M --> C[RFM + K-Means,<br/>BG/NBD + Gamma-Gamma CLV]
    X --> MF[(MLflow tracking<br/>+ model registry)]
    C --> MF
    X --> API[FastAPI scoring API]
    C --> API
    X --> D
    C --> D
    subgraph Airflow 3 DAG
      B
      S
      I
      M
      N
      T
      X
      C
    end
```

## What's in it

- **Ingestion and data quality (Python, pandas):** schema and key validation, quarantine of bad rows with a reason column, watermark-based incremental filtering, retries with backoff, structured JSON logs with run IDs.
- **Data lake:** validated data lands as ZSTD Parquet, partitioned by `source` and `ingest_date`, with a manifest per file (row count, size, SHA-256).
- **dbt modeling:** 21 models (staging, intermediate, marts) in a star schema, plus a dbt snapshot for **SCD Type 2** customer location history.
- **Testing:** 57 dbt tests (unique and not-null keys, fact-to-dimension relationships, accepted values, custom business rules) and 24 pytest tests (validation edge cases, end-to-end pipeline, layer reconciliation, feature-leakage guard, API, every dashboard page). Raw-to-mart row counts and payment totals (R$ 16,008,872.12) reconcile exactly.
- **Orchestration:** Apache Airflow 3 DAG with eight tasks (`ingest_and_validate >> dbt_staging >> dbt_marts >> dbt_snapshot >> dbt_test >> reconcile >> [train_late_delivery_model, score_customer_value]`), retries, and a daily schedule. A single-process runner handles local use and CI.
- **Machine learning:** a dbt feature mart with point-in-time seller, route and network history; XGBoost vs logistic regression vs rule baselines under rolling-origin CV; SHAP explanations; RFM + K-Means segmentation; BG/NBD + Gamma-Gamma CLV with out-of-time validation; MLflow experiment tracking and model registry.
- **Model serving (FastAPI):** score an order from its features or by ID, and look up a customer's segment and CLV. Pydantic input validation, OpenAPI docs at `/docs`.
- **Dashboard (Streamlit, Plotly):** executive KPIs, revenue, customers, products and delivery, pipeline monitoring, and an ML page with model metrics, SHAP drivers and customer segments.
- **CI (GitHub Actions):** lint, download the real dataset, run the full pipeline and dbt tests, train and score the models, pytest with coverage, benchmarks.
- **Snowflake:** the same dbt models run on Snowflake through adapter-dispatched cross-database macros. Raw tables are loaded as Parquet through an internal stage with `INFER_SCHEMA` and `COPY INTO`, using key-pair auth, a least-privilege role and a resource monitor. Verified on a Snowflake account: all 51 tests pass and every mart matches DuckDB exactly. See [docs/snowflake.md](docs/snowflake.md) for the runbook and screenshots.

See [docs/design_decisions.md](docs/design_decisions.md) for the data issues the real dataset surfaced and how each is handled, and [docs/data_dictionary.md](docs/data_dictionary.md) for every table and grain.

## Performance (real data, laptop-class VM)

| Benchmark | Result |
| :--- | ---: |
| Full pipeline: ingest, validate, land, dbt models, snapshot, tests | ~10 s for 551,535 rows (~55k rows/s) |
| Monthly revenue: staging joins vs marts | 18.2 ms vs 3.6 ms (5x) |
| Repeat-customer rate: staging joins vs marts | 21.8 ms vs 0.4 ms (55x) |
| Units by category: staging joins vs marts | 8.6 ms vs 0.4 ms (22x) |

Each query pair is asserted to return identical results before it is timed. Reproduce with `python benchmarks/benchmark_pipeline.py`.

## Quickstart

```bash
git clone https://github.com/Rasika1200/CommerceFlow.git && cd CommerceFlow
python3.11 -m venv .venv && source .venv/bin/activate
pip install ".[dev,ml]"
export PYTHONPATH=.

python scripts/download_olist.py      # real Olist CSVs, row counts verified
python orchestration/runner.py        # ingest -> dbt -> snapshot -> tests
python ml/train_late_delivery.py      # CV model selection, test eval, SHAP, MLflow
python ml/customer_value.py           # segments + CLV -> ml_outputs.customer_segments
pytest                                # 24 tests
streamlit run dashboard/app.py        # http://localhost:8501
uvicorn api.main:app                  # http://localhost:8000/docs
mlflow ui --backend-store-uri sqlite:///mlflow.db   # experiments and registry
```

**Docker / Airflow:** `docker compose up` starts the dashboard, the API and Airflow 3 standalone (http://localhost:8080) with the DAG mounted. To run the DAG without Docker: `airflow dags test commerceflow_pipeline`.

**Snowflake:** see [docs/snowflake.md](docs/snowflake.md).

**BigQuery:** `pip install ".[bigquery]"`, run `gcloud auth application-default login`, then `DBT_TARGET=bigquery GCP_PROJECT=<project> dbt build --project-dir transformations --profiles-dir transformations`.

## Project layout

```
ingestion/        extract, validate (quarantine), incremental watermarks, load (lake + DuckDB)
transformations/  dbt project: staging / intermediate / marts, snapshot, tests, macros
transformations/models/ml/  point-in-time feature mart for the late-delivery model
orchestration/    runner.py (local/CI) and dags/commerceflow_pipeline.py (Airflow 3)
ml/               feature prep, late-delivery training, segmentation + CLV
api/              FastAPI scoring service
dashboard/        Streamlit app and pages
tests/            unit, integration, reconciliation, leakage, API, dashboard smoke tests
benchmarks/       pipeline throughput and query latency
scripts/          dataset download with row-count verification
```

## Roadmap

- Category demand forecasting with time-series cross-validation.
- Sentiment on the Portuguese review text, linked to delivery performance.
- Hosted live demo.

## Data and license

The data is the Olist public dataset ([Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0). It is downloaded at run time and not committed. Code is MIT licensed.

# CommerceFlow: Bring-Your-Own-Data E-commerce Analytics and ML

[![CI](https://github.com/Rasika1200/CommerceFlow/actions/workflows/ci.yml/badge.svg)](https://github.com/Rasika1200/CommerceFlow/actions/workflows/ci.yml)
![Python 3.11](https://img.shields.io/badge/python-3.11-blue)
![dbt](https://img.shields.io/badge/dbt-1.8%2B-orange)
![DuckDB](https://img.shields.io/badge/DuckDB-warehouse-yellow)
![Airflow 3](https://img.shields.io/badge/Airflow-3.1-017CEE)
![XGBoost](https://img.shields.io/badge/XGBoost-SHAP-green)
![MLflow](https://img.shields.io/badge/MLflow-tracking%20%26%20registry-0194E2)
![FastAPI](https://img.shields.io/badge/FastAPI-serving-009688)
![Snowflake](https://img.shields.io/badge/Snowflake-verified-29B5E8)

### [Live site: rasika1200.github.io/CommerceFlow](https://rasika1200.github.io/CommerceFlow/)

**A late delivery makes a 1-star review eight times more likely (54.1% vs 6.8%). Which orders should operations save first, and is it worth it?** The site answers that on 32,552 held-out orders: the late-delivery model reaches 22% of late orders at 10% daily capacity (vs 19% for a one-feature rule and 10% untargeted), and an interactive cost model shows the break-even cost per intervention (about R$0.87 at default assumptions), so the recommendation is to trigger near-free actions such as proactive delay messages, not carrier upgrades. Effects the data does not support (lost repeat purchases) are reported and not monetized.

[![CommerceFlow site](docs/screenshots/site_home.png)](https://rasika1200.github.io/CommerceFlow/)

A reusable e-commerce analytics accelerator: point it at a store's exports, write one SQL mapping file, and get a validated warehouse, a tested dbt star schema, a dashboard, and the ML models the data can support, plus a report of what is wrong with the data and which features it enables.

It is built and proven on two real datasets with very different shapes, using the same code and the same 57 dbt tests: **Olist**, about 100k orders from a Brazilian marketplace (9 files, delivery dates, reviews), and **UCI Online Retail II**, 1M invoice lines from a UK retailer (1 file, no delivery data, cancellations). A Shopify adapter is included and tested against Shopify's real export format.

**Business question (Olist):** what drives customer satisfaction and repeat purchases on a two-sided marketplace?

## Bring your own data

```bash
python -m commerceflow init  --source path/to/exports --name "My Store"   # starter config + adapter
python -m commerceflow check --config configs/my_store.yml                # mapping + data-quality report
python -m commerceflow run   --config configs/my_store.yml                # warehouse, tests, models
```

- **Data contract** (`contract/contract.yml`): eight canonical tables. Only orders and order lines are required. Customers, products, sellers and payments are derived when missing, and reviews are optional.
- **Adapters are SQL**: one DuckDB `SELECT` per table over the export files (`adapters/olist.yml`, `adapters/online_retail_ii.yml`, `adapters/shopify_orders_export.yml`). `pii_hash()` keeps emails out of the warehouse.
- **Type checks and quarantine with reasons**, then a **capability report**: which features the store's data supports, and why the others are off.
- **Models refuse instead of guessing**: the late-delivery model needs delivery dates and enough late orders, and CLV needs enough repeat customers; when either is missing, the dashboard and API say why.

| Same pipeline, two real stores | Olist (Brazil) | Online Retail II (UK) |
| :-- | --: | --: |
| Orders / lines | 99,441 / 112,650 | 44,876 / 803,411 |
| Quarantined | 0 | 18,332 cancellation lines |
| Repeat customers | 3.0% | 72.4% |
| dbt tests | 57 pass | 57 pass |
| Late-delivery model | trained, 2.3x lift | refused: no delivery dates |
| CLV check (predicted vs actual repeat purchases) | 813 vs 700 | 6,863 vs 7,150 |

Guide: [docs/bring_your_own_data.md](docs/bring_your_own_data.md).

## Headline findings (Olist)

| Metric | Value |
| :--- | ---: |
| Orders / delivered orders | 99,441 / 96,478 |
| Delivered revenue (payments) | R$ 15.4M |
| Average order value | R$ 159.85 |
| On-time delivery rate | 93.2% (median delivery: 10 days) |
| Repeat-customer rate (2+ completed orders) | 3.0% of 93,358 buyers |
| **Avg review: on-time vs late delivery** | **4.28 vs 2.26 stars** |

Late deliveries are the strongest single signal in the data: they nearly halve the average review score, and only about 3% of customers ever buy again. The ML layer models both.

## ML results (Olist)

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

- **Ingestion and data quality:** SQL adapters onto a data contract, typed with per-column conversion-failure counts; key, amount, quantity, vocabulary and timestamp validation with quarantine and reasons; a per-run data-quality and capability report; structured JSON logs with run IDs.
- **Data lake:** validated data lands as ZSTD Parquet, partitioned by `source` and `ingest_date`, with a manifest per file (row count, size, SHA-256).
- **dbt modeling:** 21 models (staging, intermediate, marts) in a star schema, plus a dbt snapshot for **SCD Type 2** customer location history.
- **Testing:** 57 dbt tests (unique and not-null keys, fact-to-dimension relationships, accepted values, custom business rules) and 54 pytest tests: adapter engine and Shopify adapter, validation edge cases, end-to-end pipeline, layer reconciliation, a feature-leakage guard, the API, a second-store test suite, and every dashboard page for every built store. Raw-to-mart row counts and payment totals (R$ 16,008,872.12 for Olist) reconcile exactly.
- **Orchestration:** Apache Airflow 3 DAG with eight tasks (`ingest_and_validate >> dbt_staging >> dbt_marts >> dbt_snapshot >> dbt_test >> reconcile >> [train_late_delivery_model, score_customer_value]`), retries, and a daily schedule. A single-process runner handles local use and CI.
- **Machine learning:** a dbt feature mart with point-in-time seller, route and network history; XGBoost vs logistic regression vs rule baselines under rolling-origin CV; SHAP explanations; RFM + K-Means segmentation; BG/NBD + Gamma-Gamma CLV with out-of-time validation; MLflow experiment tracking and model registry.
- **Model serving (FastAPI):** score an order from its features or by ID, and look up a customer's segment and CLV. Pydantic input validation, OpenAPI docs at `/docs`.
- **Dashboard (Streamlit, Plotly):** executive KPIs, revenue, customers, products and delivery, pipeline monitoring, and an ML page with model metrics, SHAP drivers and customer segments.
- **CI (GitHub Actions):** lint, download both real datasets, build all three stores (Olist, Online Retail II, Shopify fixture) with dbt tests and models, pytest with coverage, benchmarks.
- **Snowflake:** the same dbt models run on Snowflake through adapter-dispatched cross-database macros. Raw tables are loaded as Parquet through an internal stage with `INFER_SCHEMA` and `COPY INTO`, using key-pair auth, a least-privilege role and a resource monitor. Verified on a Snowflake account (December 2026, before the data-contract refactor): all 51 tests passed and every mart matched DuckDB exactly. See [docs/snowflake.md](docs/snowflake.md) for the runbook and screenshots.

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
pip install ".[dev,ml,datasets]"
export PYTHONPATH=.

python scripts/download_olist.py                       # real Olist CSVs, row counts verified
python -m commerceflow run --config configs/olist.yml  # ingest -> dbt -> snapshot -> tests -> models
python scripts/download_online_retail.py               # optional second store
python -m commerceflow run --config configs/online_retail_ii.yml
pytest                                                 # 54 tests
streamlit run dashboard/app.py         # http://localhost:8501 (COMMERCEFLOW_CONFIG picks the store)
uvicorn api.main:app                   # http://localhost:8000/docs
mlflow ui --backend-store-uri sqlite:///mlflow.db   # experiments and registry
```

**Docker / Airflow:** `docker compose up` starts the dashboard, the API and Airflow 3 standalone (http://localhost:8080) with the DAG mounted. To run the DAG without Docker: `airflow dags test commerceflow_pipeline`.

**Snowflake:** see [docs/snowflake.md](docs/snowflake.md).

**BigQuery:** `pip install ".[bigquery]"`, run `gcloud auth application-default login`, then `DBT_TARGET=bigquery GCP_PROJECT=<project> dbt build --project-dir transformations --profiles-dir transformations`.

## Project layout

```
contract/         the data contract every store maps onto
adapters/         SQL mappings: Olist, Online Retail II, Shopify order export
configs/          one file per store: name, currency, adapter, export folder, warehouse
commerceflow/     CLI (init / check / run), store config, data-quality report
ingestion/        adapter engine, validation (quarantine), load (lake + DuckDB)
transformations/  dbt project: staging / intermediate / marts, snapshot, tests, macros
transformations/models/ml/  point-in-time feature mart for the late-delivery model
orchestration/    runner.py (local/CI) and dags/commerceflow_pipeline.py (Airflow 3)
ml/               feature prep, late-delivery training, segmentation + CLV
api/              FastAPI scoring service
dashboard/        Streamlit app and pages
tests/            unit, adapters, integration, second store, reconciliation, leakage, API, dashboard
benchmarks/       pipeline throughput and query latency
scripts/          dataset download with row-count verification
```

## Roadmap

- Category demand forecasting with time-series cross-validation.
- Sentiment on the Portuguese review text, linked to delivery performance.
- More adapters (WooCommerce, BigCommerce), and Parquet or warehouse tables as sources.
- Hosted live demo.

## Data and license

Datasets are downloaded at run time and not committed: Olist ([Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0) and Online Retail II (Chen, 2019, UCI Machine Learning Repository, [doi:10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D), non-commercial use). The Shopify fixture is a small hand-made file in Shopify's export format, used only for tests. Code is MIT licensed.

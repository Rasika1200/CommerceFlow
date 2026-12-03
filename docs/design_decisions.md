# Design decisions and data findings

## Data findings that shaped the model

These came from running the pipeline on the real Olist data; each one is enforced by a test.

| Finding | Impact | How it is handled |
| :--- | :--- | :--- |
| `customer_id` is issued per order; `customer_unique_id` identifies the person (99,441 ids vs 96,096 people) | Keying customers on `customer_id` double-counted repeat buyers (6,342 vs the true 2,997) | `dim_customers` is built at `customer_unique_id` grain; location comes from the customer's latest order; a reconciliation test checks the mart against distinct people in raw |
| 827 `review_id`s are reused across different orders | A `review_id` primary key quarantined 827 valid reviews | Grain is (`review_id`, `order_id`); surrogate key and validator use the composite key; unit test covers it |
| 9 payments have value 0 (6 `voucher`, 3 `not_defined`) | A "payment > 0" test failed on legitimate rows | Rule is "non-negative, and zero only for voucher / not_defined" |
| One delivered order has no payment record | Inner joins silently drop that month from revenue trends | Facts coalesce to 0; benchmark queries use left joins so both paths agree |
| Orders span Sep 2016 to Oct 2018 | A hard-coded calendar dropped every real date from date joins | `dim_date` is derived from the min/max order and estimated-delivery dates |

| Pandas read Olist zip prefixes as numbers | Leading zeros were dropped (`01151` became `1151`) | The adapter engine reads every column as text and casts to the contract type, so codes keep their zeros |
| Delivered orders with no delivery date | They were counted as late | `is_on_time_delivery` is NULL (unknown) when either date is missing |

## Bring your own data: contract + adapters

**A canonical data contract instead of source-specific models.** Everything downstream reads
eight contract tables (`contract/contract.yml`). Supporting a new store means writing an
adapter, not changing models, tests, dashboard or ML.

**Adapters are SQL, not Python.** Each contract table is one DuckDB `SELECT` over the export
files. SQL is what analytics engineers already write and review, it handles reshaping such
as Shopify's one-row-per-line-item export with blanks on later rows, and it keeps mapping
logic declarative and diffable.

**Type checks with counts, not silent coercion.** Columns are cast with `TRY_CAST`; every
value that does not convert is counted per column in the data-quality report.

**Derive what can be derived, switch off what cannot.** Customers, products, sellers and
payments are built from orders and order lines when a store does not export them. Reviews
and delivery dates cannot be invented, so the features that need them are switched off and
the reason is shown. The late-delivery model and CLV refuse to train on data that cannot
support them instead of producing a misleading number.

**Privacy by default where it matters.** `pii_hash()` lets an adapter replace emails with
salted hashes before anything is stored; the Shopify adapter does this.

**Proven on data it was not built for.** The same pipeline was run on a second real dataset
(UCI Online Retail II) with a different shape: one file of invoice lines, quantities,
cancellations, no delivery dates or reviews. All 57 dbt tests passed unchanged.

## Architecture choices

**ELT with an immutable landing zone.** Raw CSVs are validated, written unchanged to a Hive-partitioned Parquet lake (`source=<table>/ingest_date=<date>`, ZSTD, SHA-256 manifest per file) and loaded to a DuckDB `raw` schema. All business logic lives in dbt, so it can be rebuilt from raw at any time.

**Validation before the warehouse.** Rows with null keys, duplicate keys, negative amounts or delivery-before-purchase timestamps go to `data/quarantine/` with a reason column instead of failing the run or reaching the marts. A batch missing a required column is quarantined whole.

**Three dbt layers.** Staging (typed, renamed views, one per source), intermediate (order- and customer-level rollups) and marts (star schema: 4 facts, 4 dimensions, 2 aggregates). Mart tests cover unique and not-null keys, fact-to-dimension relationships and accepted values.

**SCD Type 2 via dbt snapshot.** `dim_customers_snapshot` tracks zip, city and state per customer with the `check` strategy, so dbt closes the old row and opens a new one when a location changes.

**DuckDB locally, BigQuery optional.** DuckDB runs the whole warehouse in-process with no credentials, which keeps CI fast and the project reproducible. The same dbt project can target BigQuery (`DBT_TARGET=bigquery`) for a cloud run.

**Orchestration.** `orchestration/runner.py` runs the pipeline as one process for local use and CI. The Airflow 3 DAG splits it into six tasks (ingest, staging, marts, snapshot, test, reconcile) so failures stop downstream work and can be retried per task.

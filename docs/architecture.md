# CommerceFlow System Architecture & Design

## System Architecture Diagram

```mermaid
flowchart TD
    subgraph DATA_SOURCES["Data Sources"]
        O1["olist_orders_dataset.csv"]
        O2["olist_order_items_dataset.csv"]
        O3["olist_customers_dataset.csv"]
        O4["olist_products_dataset.csv"]
        O5["olist_payments_dataset.csv"]
        O6["olist_reviews_dataset.csv"]
        O7["olist_sellers_dataset.csv"]
        O8["product_category_name_translation.csv"]
        API["Simulated REST APIs / Marketing & Inventory"]
    end

    subgraph INGESTION["Python Ingestion Engine"]
        EXT["Extract (extract.py)"]
        VAL["Validate & Profile (validate.py)"]
        INC["Watermark Manager (incremental.py)"]
        QUAR["Data Quarantine (data/quarantine)"]
    end

    subgraph DATA_LAKE["AWS S3 Data Lake / Local Parquet Lake"]
        RAW_LAKE["raw/{table}/{year}/{month}/{day}/{table}.parquet"]
        MANIFESTS["data/processed/manifests/manifest.json"]
    end

    subgraph WAREHOUSE["Cloud Data Warehouse (Snowflake / DuckDB)"]
        RAW_SCHEMA["RAW Landing Schema"]
        STG_SCHEMA["dbt STAGING (Views / Cleaned)"]
        INT_SCHEMA["dbt INTERMEDIATE (Enriched Views)"]
        MARTS_SCHEMA["dbt MARTS (Dimensional Facts & Dims)"]
    end

    subgraph MARTS["Business Marts Models"]
        FO["fact_orders"]
        FOI["fact_order_items"]
        FP["fact_payments"]
        FR["fact_reviews"]
        DC["dim_customers (SCD Type 2)"]
        DP["dim_products"]
        DS["dim_sellers"]
        DD["dim_date"]
        AR["agg_daily_revenue"]
        ACM["agg_customer_metrics"]
    end

    subgraph OBSERVABILITY["Data Quality & Monitoring"]
        DBT_TESTS["dbt Core Assertion Tests"]
        METRICS_DB["Pipeline Metrics History"]
    end

    subgraph DASHBOARD["Streamlit Analytics Dashboard"]
        P1["Executive Overview"]
        P2["Revenue Analytics"]
        P3["Customer Analytics"]
        P4["Product Analytics"]
        P5["Pipeline Health & Telemetry"]
    end

    DATA_SOURCES --> EXT
    EXT --> VAL
    VAL -->|Valid Records| INC
    VAL -->|Bad Records| QUAR
    INC --> RAW_LAKE
    INC --> MANIFESTS
    INC --> RAW_SCHEMA

    RAW_SCHEMA --> STG_SCHEMA
    STG_SCHEMA --> INT_SCHEMA
    INT_SCHEMA --> MARTS_SCHEMA
    MARTS_SCHEMA --> MARTS

    MARTS --> DBT_TESTS
    DBT_TESTS --> METRICS_DB
    MARTS --> DASHBOARD
    METRICS_DB --> P5
```

## Architectural Highlights

1. **Ingestion Layer:** Reusable Python engine with batch chunking, schema validation, watermark CDC filtering, and quarantine handling.
2. **Data Lake Storage:** Raw immutable landing zone organized in AWS S3 partitioned as `raw/{table}/{year}/{month}/{day}/{table}.parquet`.
3. **Data Warehouse:** 3-layer architecture (RAW -> STAGING -> INTERMEDIATE -> MARTS). Compatible with Snowflake for cloud production and DuckDB for local dev.
4. **dbt Transformation Engine:** 21 SQL models, 15 automated data quality assertions, and SCD Type 2 customer snapshots.
5. **Observability & Health:** Structured JSON logs, execution history persistence, idempotency verification, and real-time Streamlit pipeline monitoring dashboard.

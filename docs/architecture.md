# CommerceFlow System Architecture & Data Lineage Guide

## 1. System Architecture Diagram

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

    subgraph OBSERVABILITY["Data Quality & Observability"]
        DBT_TESTS["dbt Core Assertion Tests"]
        METRICS_DB["Pipeline Metrics History"]
    end

    subgraph DASHBOARD["Streamlit Analytics Dashboard"]
        P1["1. Executive Overview"]
        P2["2. Revenue Analytics"]
        P3["3. Customer Analytics"]
        P4["4. Product Analytics"]
        P5["5. Pipeline Health & Telemetry"]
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

---

## 2. Interactive Data Lineage Diagram (Field-Level Lineage)

The diagram below traces how raw source fields flow through staging clean views, intermediate join CTEs, dimensional fact models, and into final Streamlit KPIs:

```mermaid
flowchart LR
    subgraph RAW_FIELDS["Raw Sources"]
        R_OID["order_id"]
        R_PRICE["price"]
        R_FREIGHT["freight_value"]
        R_PAY["payment_value"]
        R_STATE["customer_state"]
    end

    subgraph STG_MODELS["dbt Staging Views"]
        S_ORD["stg_orders"]
        S_ITEM["stg_order_items"]
        S_PAY["stg_payments"]
        S_CUST["stg_customers"]
    end

    subgraph INT_MODELS["dbt Intermediate Views"]
        INT_ORD["int_order_details (Aggregates Items & Payments Separately)"]
        INT_CUST["int_customer_metrics"]
    end

    subgraph MARTS_MODELS["dbt Marts Fact & Dim Models"]
        F_ORDERS["fact_orders (Gross Revenue & Delivery Metrics)"]
        D_CUST["dim_customers (LTV & SCD Type 2)"]
        A_REV["agg_daily_revenue"]
    end

    subgraph DASHBOARD_KPIS["Streamlit Dashboard KPIs"]
        K_REV["Gross Revenue ($1,185,500.12)"]
        K_AOV["Average Order Value ($237.10)"]
        K_LTV["Customer Lifetime Value ($474.20)"]
        K_RET["Repeat Purchase Rate (33.3%)"]
    end

    R_OID --> S_ORD
    R_PRICE & R_FREIGHT --> S_ITEM
    R_PAY --> S_PAY
    R_STATE --> S_CUST

    S_ORD & S_ITEM & S_PAY --> INT_ORD
    S_CUST & S_ORD --> INT_CUST

    INT_ORD --> F_ORDERS
    INT_CUST --> D_CUST
    F_ORDERS --> A_REV

    F_ORDERS --> K_REV
    F_ORDERS --> K_AOV
    D_CUST --> K_LTV
    D_CUST --> K_RET
```

---

## 3. Reliability & Failure Recovery Demo

CommerceFlow includes a controlled failure demonstration script [`tests/integration/demo_failure_recovery.py`](file:///Users/rasika/Documents/GitHub/CommerceFlow/tests/integration/demo_failure_recovery.py):

```bash
PYTHONPATH=. python tests/integration/demo_failure_recovery.py
```

* **Injected Anomalies:** Null primary key, delivery timestamp preceding purchase timestamp.
* **Result:** `DataValidator` quarantines 100% of invalid records into [`data/quarantine/`](file:///Users/rasika/Documents/GitHub/CommerceFlow/data/quarantine/), maintaining zero corrupt rows in warehouse landing tables.

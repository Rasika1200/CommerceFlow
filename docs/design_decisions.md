# CommerceFlow Design Decisions & Architectural Tradeoffs

## 1. Dual-Warehouse Architecture: Snowflake (Cloud) vs DuckDB (Local)
* **Decision:** Support Snowflake as the primary production cloud data warehouse while embedding DuckDB as the zero-dependency local adapter.
* **Rationale:** Cloud data platforms incur compute and storage costs during development. DuckDB provides fast in-process columnar SQL processing that mirrors Snowflake DDL and dbt dialect, allowing 100% offline local development without paid cloud credentials.

## 2. ELT over ETL Pattern
* **Decision:** Extract raw CSV/API feeds, preserve raw data in S3/DuckDB `RAW` landing schema without aggressive schema mutation, and perform transformations using dbt Core.
* **Rationale:** Preserving immutable raw data allows backfilling, auditability, and re-processing whenever business transformation logic evolves.

## 3. SCD Type 2 Customer History Tracking
* **Decision:** Implement dbt snapshots (`dim_customers_snapshot.sql`) on customer geographic attributes (`zip_code_prefix`, `customer_city`, `customer_state`) with `effective_at`, `expiration_at`, and `is_current` flags.
* **Rationale:** E-commerce customers relocate over time. SCD Type 2 ensures historical order revenue is correctly attributed to the customer's location at the exact time of purchase.

## 4. Idempotent Ingestion & Deduplication Strategy
* **Decision:** Use SHA256 deterministic idempotency keys generated from primary key fields during extraction and enforce primary key deduplication during dbt staging models.
* **Rationale:** In real-world data pipelines, network retries or DAG backfills cause duplicate file deliveries. Idempotency guarantees zero duplicate records downstream regardless of run frequency.

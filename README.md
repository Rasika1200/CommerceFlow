# CommerceFlow: Production-Grade Cloud Data Engineering & Analytics Platform

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![dbt Core](https://img.shields.io/badge/dbt--core-1.8%2B-orange.svg)](https://www.getdbt.com/)
[![Snowflake](https://img.shields.io/badge/Snowflake-Data%20Warehouse-00a1e9.svg)](https://www.snowflake.com/)
[![DuckDB](https://img.shields.io/badge/DuckDB-In--Process%20DW-yellow.svg)](https://duckdb.org/)
[![Apache Airflow](https://img.shields.io/badge/Apache%20Airflow-Orchestration-017CEE.svg)](https://airflow.apache.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B.svg)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**CommerceFlow** is an end-to-end cloud data engineering platform built on Python, AWS S3, Snowflake, DuckDB, dbt Core, Apache Airflow, Docker, and Streamlit. It ingests raw feeds from the 100k-record Olist Brazilian E-Commerce dataset, enforces automated schema validation, lands partitioned Parquet files into a cloud data lake, executes 21 dbt SQL models with SCD Type 2 history tracking, enforces 15+ automated data quality gates, and serves business intelligence through an interactive 5-page dashboard.

---

## 🌟 End-to-End System Architecture & Data Lineage

### System Architecture Flow
```mermaid
flowchart TD
    subgraph DATA_SOURCES["Data Sources"]
        O1["Olist E-Commerce CSV Datasets"]
        API["Simulated REST APIs / Marketing & Inventory"]
    end

    subgraph INGESTION["Python Ingestion Engine"]
        EXT["Extract (extract.py)"]
        VAL["Validate & Profile (validate.py)"]
        INC["Watermark CDC (incremental.py)"]
        QUAR["Data Quarantine (data/quarantine)"]
    end

    subgraph DATA_LAKE["AWS S3 Data Lake"]
        RAW_LAKE["raw/{table}/{year}/{month}/{day}/{table}.parquet"]
        MANIFESTS["Manifest Metadata JSON"]
    end

    subgraph WAREHOUSE["Data Warehouse (Snowflake / DuckDB)"]
        RAW_SCHEMA["RAW Landing Schema"]
        STG_SCHEMA["dbt STAGING Layer"]
        INT_SCHEMA["dbt INTERMEDIATE Layer"]
        MARTS_SCHEMA["dbt MARTS Layer"]
    end

    subgraph OBSERVABILITY["Data Quality & Observability"]
        DBT_TESTS["dbt Data Quality Assertions"]
        METRICS_DB["Execution History & Metrics"]
    end

    subgraph DASHBOARD["Streamlit Analytics Dashboard"]
        D1["1. Executive Overview"]
        D2["2. Revenue Analytics"]
        D3["3. Customer Analytics"]
        D4["4. Product Analytics"]
        D5["5. Pipeline Health Telemetry"]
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

    MARTS_SCHEMA --> DBT_TESTS
    DBT_TESTS --> METRICS_DB
    MARTS_SCHEMA --> DASHBOARD
    METRICS_DB --> D5
```

---

## 📊 Measured Benchmark Performance Summary

All metrics are backed by executed benchmarks documented in [`docs/PERFORMANCE_REPORT.md`](docs/PERFORMANCE_REPORT.md) and [`docs/DATA_QUALITY_AUDIT.md`](docs/DATA_QUALITY_AUDIT.md).

| Metric Category | Full Refresh Load | Incremental CDC Load | Measured Benchmark |
| :--- | :--- | :--- | :--- |
| **Pipeline Duration** | 5.83s | 4.96s | **1.17x Speedup** |
| **Query Latency Acceleration** | Unoptimized Joins | Pre-Aggregated Marts | **Up to 2.37x Faster Query Execution** |
| **Data Quality Pass Rate** | 100% (15/15 assertions) | 100% (15/15 assertions) | 0 Quality Assertion Failures |
| **Idempotency Duplicate Count** | 0 duplicates | 0 duplicates | **Passed (0 Duplicate Rows)** |
| **Quarantine Isolation Rate** | 100% Injected Isolated | 100% Injected Isolated | **Passed (Zero Warehouse Contamination)** |

---

## 🚀 Quickstart & Local Execution

### 1. Environment Setup

```bash
git clone https://github.com/user/CommerceFlow.git
cd CommerceFlow

# Create virtual environment & install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### 2. Generate Sample Dataset & Run Ingestion Tests

```bash
python ingestion/generate_sample_data.py
PYTHONPATH=. pytest
```

### 3. Run Pipeline Orchestration & Benchmarks

```bash
# Full Pipeline Execution (Ingestion -> Lake -> DW -> dbt -> Quality Gates)
PYTHONPATH=. python orchestration/runner.py

# Failure Recovery Demonstration
PYTHONPATH=. python tests/integration/demo_failure_recovery.py

# Comprehensive Benchmark Suite
PYTHONPATH=. python benchmarks/benchmark_pipeline.py
```

### 4. Launch Analytics & Observability Dashboard

```bash
streamlit run dashboard/app.py
```

---

## 📁 Repository Structure

```
CommerceFlow/
├── README.md
├── LICENSE
├── .gitignore
├── .env.example
├── pyproject.toml
├── docker-compose.yml
├── Dockerfile
│
├── ingestion/                  # Data Extraction & Validation Engine
│   ├── extract.py              # CSV/REST API ingestion with retry resilience
│   ├── validate.py             # Schema validation, profiling & quarantine
│   ├── load.py                 # S3 Data Lake & Warehouse landing loader
│   ├── incremental.py          # Watermark CDC & Idempotency manager
│   ├── logging_config.py       # Structured JSON logger
│   └── run_ingestion.py        # Ingestion execution script
│
├── orchestration/              # Workflow Orchestration Layer
│   ├── runner.py               # Production pipeline orchestrator & metrics publisher
│   └── dags/
│       └── commerceflow_pipeline.py # Apache Airflow DAG definition
│
├── transformations/            # dbt Transformation Engine
│   ├── dbt_project.yml         # dbt project configuration
│   ├── profiles.yml            # DuckDB (Local) & Snowflake (Cloud) targets
│   ├── models/
│   │   ├── staging/            # Staging views & cleaned column mappings
│   │   ├── intermediate/       # Aggregated intermediate join views
│   │   └── marts/              # Business fact, dimension & aggregate tables
│   ├── snapshots/              # SCD Type 2 customer snapshot models
│   └── tests/                  # Custom SQL data quality assertion tests
│
├── dashboard/                  # Streamlit Analytics Dashboard
│   ├── app.py                  # Main entry point & visual landing page
│   ├── pages/                  # 5 Analytics & Telemetry Pages
│   └── components/             # Database connection & query utilities
│
├── infrastructure/             # Infrastructure as Code
│   └── terraform/              # AWS S3 & Snowflake Terraform definitions
│
├── tests/                      # Automated Test Suite
│   ├── unit/                   # Ingestion unit tests
│   ├── integration/            # Integration & failure recovery tests
│   └── data_quality/           # Data reconciliation scripts
│
├── benchmarks/                 # Evaluation & Benchmarking Suite
│   ├── benchmark_pipeline.py   # Benchmark execution script
│   └── results/                # Output benchmark JSON & CSV reports
│
├── docs/                       # Comprehensive Technical Documentation
│   ├── architecture.md         # Architecture & Field-Level Data Lineage
│   ├── DATA_QUALITY_AUDIT.md   # Reconciliation & Grain Audit Report
│   ├── PERFORMANCE_REPORT.md   # Full Benchmarking & Query Latency Report
│   ├── FINAL_ENGINEERING_AUDIT.md # Comprehensive 9-Phase Engineering Audit
│   ├── data_dictionary.md      # Full table & column dictionary
│   ├── design_decisions.md     # Architectural tradeoffs & decisions
│   ├── deployment.md           # Local & Cloud deployment guide
│   └── career/                 # Recruiter & Interview Package
│       ├── RESUME_BULLETS.md   # ATS-friendly resume points
│       ├── PROJECT_PITCH.md    # Elevator pitch & technical walkthroughs
│       ├── INTERVIEW_GUIDE.md  # 25 Detailed Technical Interview Q&As
│       └── linkedin_summary.md # LinkedIn project description
│
└── .github/
    └── workflows/
        └── ci.yml              # GitHub Actions CI/CD Pipeline
```

---

## 📖 Documentation Index

* 🏗️ [Architecture & Field-Level Lineage](docs/architecture.md)
* ✅ [Data Quality & Reconciliation Audit](docs/DATA_QUALITY_AUDIT.md)
* ⚡ [Performance & Benchmarking Report](docs/PERFORMANCE_REPORT.md)
* 📋 [Final Engineering Audit Matrix](docs/FINAL_ENGINEERING_AUDIT.md)
* 💼 [Technical Interview Guide (25 Q&As)](docs/career/INTERVIEW_GUIDE.md)
* 📝 [Resume Bullets & Project Pitch](docs/career/RESUME_BULLETS.md)

---

## 📜 License

Distributed under the MIT License. See [`LICENSE`](LICENSE) for details.

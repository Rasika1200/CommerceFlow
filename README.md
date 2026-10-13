# CommerceFlow 3.0: Commercial Self-Service Data Analytics SaaS

> **"Your data. Beautifully understood."**  
> *Upload your spreadsheets, discover meaningful insights, and create beautiful dashboards without writing code.*

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![DuckDB](https://img.shields.io/badge/DuckDB-Vectorized%20OLAP-yellow.svg)](https://duckdb.org/)
[![dbt Core](https://img.shields.io/badge/dbt--core-1.8%2B-orange.svg)](https://www.getdbt.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-SaaS%20Portal-FF4B4B.svg)](https://streamlit.io/)
[![Multi-Tenant](https://img.shields.io/badge/Multi--Tenant-Isolated%20Workspaces-indigo.svg)](docs/COMMERCEFLOW_3_PRODUCT_OVERVIEW.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**CommerceFlow 3.0** is a commercial-grade, multi-tenant self-service data engineering and visual analytics SaaS platform. Designed for small business owners, operators, entrepreneurs, and analysts, CommerceFlow replaces fragile spreadsheets and complex developer dashboards with a unified, no-code workflow.

---

## ⚡ Core SaaS Features at a Glance

- **Public Landing Page & Instant Demo:** Modern high-conversion landing page with a zero-barrier interactive Demo Mode exploring preloaded retail datasets without registration.
- **Dedicated Authentication:** Secure login and registration with salted PBKDF2-HMAC-SHA256 password hashing and JWT token handling.
- **Personalized Home:** High-level executive scorecards (My Datasets, My Dashboards, Recent Activity, Storage Used) with quick actions and zero-state onboarding.
- **4-Step Guided Spreadsheet Uploader:** Seamless drag-and-drop CSV and Excel (.xlsx, .xls) uploads with automated schema inference and visual 0–100 Data Quality Health Check.
- **My Data Library:** Searchable, sortable dataset repository with preview, renaming, CSV export, and confirmed deletion.
- **No-Code Chart Builder:** Friendly exploration controls (*Compare By*, *Measure*, *Calculation*) with smart chart recommendations (Bar, Line, Area, Donut, Scatter, Table) and date grouping.
- **Interactive Dashboards:** Compose KPI summary cards and dynamic charts into saved, reusable visual dashboards.
- **Automated Insights:** Verified mathematical findings detailing volume distributions, leading category drivers, and benchmark averages without external AI data leaks.
- **Activity Feed:** Plain-English audit history tracking uploads and quality verifications.
- **Multi-Tenant Security:** Strict database workspace scoping and physical Parquet partition isolation.

---

## 📚 Product & Engineering Documentation

- [Product Overview & Architecture](docs/COMMERCEFLOW_3_PRODUCT_OVERVIEW.md)
- [UI/UX Design System Specification](docs/UI_UX_DESIGN.md)
- [User Guide & Walkthrough](docs/USER_GUIDE.md)
- [SaaS Test & User Acceptance Report](docs/SAAS_TEST_REPORT.md)
- [Production Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
- [Product Launch Checklist](docs/PRODUCT_LAUNCH_CHECKLIST.md)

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

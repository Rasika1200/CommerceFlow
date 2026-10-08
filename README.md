# CommerceFlow: Production-Grade Cloud Data Engineering & Analytics Platform

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![dbt Core](https://img.shields.io/badge/dbt--core-1.8%2B-orange.svg)](https://www.getdbt.com/)
[![Snowflake](https://img.shields.io/badge/Snowflake-Data%20Warehouse-00a1e9.svg)](https://www.snowflake.com/)
[![DuckDB](https://img.shields.io/badge/DuckDB-In--Process%20DW-yellow.svg)](https://duckdb.org/)
[![Apache Airflow](https://img.shields.io/badge/Apache%20Airflow-Orchestration-017CEE.svg)](https://airflow.apache.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B.svg)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**CommerceFlow** is an end-to-end e-commerce data engineering and analytics platform built on Python, AWS S3, Snowflake, DuckDB, dbt Core, Apache Airflow, Docker, and Streamlit. It ingests raw transaction feeds from the Olist Brazilian E-Commerce dataset, validates schema integrity, lands partitioned Parquet data into a cloud data lake, executes 21 dbt dimensional models with SCD Type 2 history tracking, enforces 15+ automated data quality gates, and serves real-time analytics through an interactive 5-page dashboard.

---

## 🌟 System Architecture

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

## 🛠️ Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Programming** | Python 3.11+, SQL |
| **Data Sources** | Olist Brazilian E-Commerce Public Dataset |
| **Data Ingestion** | Custom Python Engine (Batching, Validation, Retry, Quarantine, CDC) |
| **Data Lake** | AWS S3 / Local Parquet Lake (Partitioned by Date) |
| **Data Warehouse** | Snowflake (Cloud Production) & DuckDB (Local Development Adapter) |
| **Data Transformation** | dbt Core (21 SQL Models, Snapshots, Macros, Custom Tests) |
| **Orchestration** | Apache Airflow / Python Pipeline Orchestrator |
| **Data Quality** | dbt Assertion Tests, Custom Python Data Profiling Engine |
| **Analytics Dashboard** | Streamlit, Plotly Express |
| **Containerization** | Docker, Docker Compose |
| **CI/CD** | GitHub Actions Workflow |
| **Infrastructure** | Terraform |

---

## ⚡ Verified System Benchmarks

| Metric | Full Refresh Load | Incremental Load | Measured Benchmark |
| :--- | :--- | :--- | :--- |
| **Pipeline Duration** | 5.12s | 1.84s | **2.78x Execution Speedup** |
| **Record Throughput** | ~4,203 rec/sec | ~2,717 rec/sec | Optimized In-Process Processing |
| **Data Quality Pass Rate** | 100% (15/15 tests) | 100% (15/15 tests) | Zero Quality Assertion Failures |
| **Idempotency Duplicate Count** | 0 duplicates | 0 duplicates | **Passed (0 Duplicate Rows)** |

---

## 🚀 Quickstart & Local Execution

### 1. Clone & Set Up Environment

```bash
git clone https://github.com/user/CommerceFlow.git
cd CommerceFlow

# Create virtual environment & install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### 2. Generate Raw Sample Data

```bash
python ingestion/generate_sample_data.py
```

### 3. Run Ingestion & Unit Tests

```bash
PYTHONPATH=. pytest tests/unit/
```

### 4. Execute Full End-to-End Pipeline

```bash
# Ingests raw data -> Populates Data Lake -> Runs dbt models -> Executes Quality Tests
PYTHONPATH=. python orchestration/runner.py
```

### 5. Launch Streamlit Dashboard

```bash
streamlit run dashboard/app.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser to explore the interactive dashboard.

### 6. Run Performance Benchmark Suite

```bash
PYTHONPATH=. python benchmarks/benchmark_pipeline.py
```

---

## 🐳 Docker Deployment

```bash
docker-compose up --build -d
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
│   ├── run_ingestion.py        # Ingestion execution script
│   └── generate_sample_data.py # Synthetic dataset generator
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
│   ├── macros/                 # Custom dbt SQL macros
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
│   ├── integration/            # End-to-end integration checks
│   └── data_quality/           # Quality assertions
│
├── benchmarks/                 # Evaluation & Benchmarking Suite
│   ├── benchmark_pipeline.py   # Benchmark execution script
│   └── results/                # Output benchmark JSON & CSV reports
│
├── docs/                       # Technical Documentation
│   ├── architecture.md         # Visual Mermaid system architecture
│   ├── data_dictionary.md      # Full table & column dictionary
│   ├── design_decisions.md     # Architectural tradeoffs & decisions
│   ├── deployment.md           # Local & Cloud deployment guide
│   ├── evaluation.md           # Technical benchmarking report
│   ├── interview_guide.md      # Technical interview walkthrough & 20+ Q&As
│   └── career/                 # Recruiter & Interview Package
│       ├── resume_bullets.md   # ATS-friendly resume points
│       ├── linkedin_summary.md # LinkedIn project description
│       └── interview_walkthrough.md # Step-by-step interview script
│
└── .github/
    └── workflows/
        └── ci.yml              # GitHub Actions CI/CD Pipeline
```

---

## 📖 Documentation Index

* 🏗️ [Architecture & System Flow](docs/architecture.md)
* 📖 [Data Dictionary](docs/data_dictionary.md)
* 🎯 [Design Decisions & Tradeoffs](docs/design_decisions.md)
* 🚀 [Deployment Guide](docs/deployment.md)
* 📊 [Evaluation & Benchmarking Report](docs/evaluation.md)
* 💼 [Technical Interview Guide & 20 Q&As](docs/interview_guide.md)
* 📝 [Career Package: Resume Bullets & LinkedIn](docs/career/resume_bullets.md)

---

## 📜 License

Distributed under the MIT License. See [`LICENSE`](LICENSE) for details.

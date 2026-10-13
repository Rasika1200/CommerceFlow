# CommerceFlow 3.0: Commercial Self-Service Data Analytics SaaS

> **"Your data. Beautifully understood."**  
> *Upload spreadsheets, discover meaningful insights, and create beautiful dashboards without writing code.*

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![DuckDB](https://img.shields.io/badge/DuckDB-Vectorized%20OLAP-yellow.svg)](https://duckdb.org/)
[![dbt Core](https://img.shields.io/badge/dbt--core-1.8%2B-orange.svg)](https://www.getdbt.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-SaaS%20Portal-FF4B4B.svg)](https://streamlit.io/)
[![Multi-Tenant](https://img.shields.io/badge/Multi--Tenant-Isolated%20Workspaces-indigo.svg)](docs/COMMERCEFLOW_3_PRODUCT_OVERVIEW.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## 1. Project Overview

**CommerceFlow 3.0** is an open-source, commercial-grade self-service data analytics and visualization SaaS platform built for small business owners, operators, entrepreneurs, marketing professionals, and analysts.

Traditional business intelligence platforms require complex data engineering setups, expensive cloud warehouses, and technical query languages. Spreadsheets, while universal, frequently break under large data volumes, lack automated quality validation, and require tedious manual pivot tables.

CommerceFlow bridges this gap:
- **For Non-Technical Users:** Upload any CSV or Excel file, receive an instant **Data Quality Health Score (0–100)**, create interactive charts with plain-English controls (*Compare By*, *Measure*, *Calculation*), assemble executive dashboards, and explore automated statistical insights in under 3 minutes.
- **For Engineers & Recruiters:** Built upon a production-grade data engineering foundation—featuring automated schema validation, quarantine isolation, partitioned Apache Parquet data lake landing, dbt Core dimensional models (facts/dims/SCD Type 2), vectorized DuckDB/Snowflake OLAP queries, and multi-tenant workspace isolation.

---

## 2. Key Features

- **🚀 Public Landing Page & Instant Demo:** Modern high-conversion landing page with an interactive, zero-barrier Demo Mode exploring preloaded retail datasets without registration.
- **🔐 Dedicated Authentication:** Secure login and registration with salted PBKDF2-HMAC-SHA256 password hashing and signed JWT session management.
- **🏠 Personalized User Home:** High-level executive scorecards (My Datasets, My Dashboards, Recent Activity, Storage Used) with quick actions and zero-state onboarding.
- **📥 4-Step Guided Dataset Uploader:** Drag-and-drop CSV and Excel (.xlsx, .xls) uploads with automated schema inference and visual 0–100 Data Quality Health Checks.
- **📁 My Data Library:** Searchable, sortable dataset repository with 20-row preview, dataset renaming, clean CSV export, and confirmed deletion.
- **📈 No-Code Chart Builder:** Intuitive visual query interface replacing SQL with smart chart recommendations (Bar, Line, Area, Donut, Scatter, Table) and date grouping (Day, Week, Month, Quarter, Year).
- **📊 Saved Dashboard Builder:** Compose KPI summary cards and dynamic charts into saved, reusable visual dashboards with JSON export.
- **💡 Automated Insights & Ask Your Data:** Deterministic mathematical findings detailing volume distributions, leading category drivers, and benchmark averages without external AI data leaks.
- **⚡ Plain-English Activity Feed:** Human-readable audit history tracking uploads, quality checks, and dashboard updates with real-time status badges.
- **🛡️ Multi-Tenant Security & Isolation:** Strict database workspace scoping and physical Parquet partition isolation (`./data/saas_workspaces/{ws_id}/`).

---

## 3. Application Screenshots

### Public Landing Page
> *Modern SaaS landing page presenting value proposition, interactive preview mockup, 3-step workflow, and instant Demo Mode access.*
![Landing Page](docs/screenshots/01_landing_page.png)

### Personalized User Dashboard
> *Personalized home screen showing high-level metric cards, quick actions, recent datasets, and persistent dashboards.*
![User Dashboard](docs/screenshots/02_user_dashboard.png)

### 4-Step Dataset Upload & Quality Profiling
> *Drag-and-drop file upload with automated schema inference and visual 0–100 Data Quality Health Score.*
![Dataset Upload](docs/screenshots/03_dataset_upload.png)

### No-Code Analytics Builder
> *Select categories and measures with smart chart recommendations and interactive Plotly visualization.*
![Analytics Builder](docs/screenshots/04_analytics_builder.png)

### Interactive Saved Dashboards
> *Multi-KPI scorecards and responsive visual chart grids saved persistently across sessions.*
![Saved Dashboards](docs/screenshots/05_saved_dashboards.png)

### Automated Data Insights
> *Deterministic mathematical observations and instant calculated answers calculated directly in DuckDB.*
![Automated Insights](docs/screenshots/06_automated_insights.png)

---

## 4. Technology Stack

| Domain | Technologies | Purpose in CommerceFlow |
| :--- | :--- | :--- |
| **Frontend** | Streamlit, Custom SaaS CSS, Plotly Express | Modern SaaS interface, responsive grid layouts, and interactive visualizations |
| **Backend Core** | Python 3.11+, FastAPI (API Router) | Application business logic, dataset profiling, and REST endpoints |
| **Metadata DB** | SQLite (WAL Mode, Dict Row Factory) | User authentication, workspaces, dataset registry, dashboards, activities |
| **OLAP Engine** | DuckDB (Embedded Vectorized OLAP) | Instant columnar queries executed read-only directly on Parquet files |
| **Tenant Storage** | Apache Parquet (ZSTD Compressed) | Isolated tenant data partitions (`data/saas_workspaces/{ws_id}/`) |
| **Data Modeling** | dbt Core 1.8+ | 21 dimensional models (Staging, Intermediate, Marts, SCD Type 2) |
| **Orchestration** | Apache Airflow, ThreadPoolExecutor | Asynchronous background workers and scheduled batch pipelines |
| **Security & Auth** | PBKDF2-HMAC-SHA256, PyJWT (stdlib fallback) | Cryptographic password hashing and signed JWT access tokens |
| **Testing** | Pytest, Pytest-Cov | Unit, integration, and SaaS multi-tenant test suites |

---

## 5. System Architecture

```mermaid
flowchart TD
    subgraph CLIENT["Client & Presentation Layer"]
        LANDING["Public Landing Page / Demo Mode"]
        AUTH_UI["Dedicated Login / Sign Up"]
        APP_UI["CommerceFlow 3.0 SaaS Dashboard\n(Home, Upload, My Data, Charts, Dashboards, Insights)"]
    end

    subgraph SAAS_BACKEND["SaaS Application Core"]
        AUTH_SVC["Auth Service (PBKDF2 / JWT)"]
        WS_SVC["Workspace Isolation Engine"]
        INGEST_SVC["Generalized Ingestion Engine (CSV / Excel)"]
        VAL_SVC["Data Quality Profiling Engine"]
        ANALYTICS_SVC["DuckDB Analytics Engine (Vectorized OLAP)"]
        WORKER_SVC["Background Task Manager (ThreadPool)"]
    end

    subgraph STORAGE["Storage & Partitioning Layer"]
        SQLITE_DB[("SQLite Metadata DB\nsaas_metadata.db")]
        PARQUET_STORE[("Tenant Storage Partitions\ndata/saas_workspaces/{ws_id}/")]
        QUARANTINE_STORE[("Quarantine Storage\ndata/quarantine/")]
    end

    CLIENT --> AUTH_SVC
    AUTH_SVC --> SQLITE_DB
    CLIENT --> WS_SVC
    WS_SVC --> SQLITE_DB

    APP_UI --> INGEST_SVC
    INGEST_SVC --> VAL_SVC
    VAL_SVC -->|Invalid Rows| QUARANTINE_STORE
    VAL_SVC -->|Clean Datasets| PARQUET_STORE
    INGEST_SVC --> SQLITE_DB
    INGEST_SVC --> WORKER_SVC

    APP_UI --> ANALYTICS_SVC
    ANALYTICS_SVC --> PARQUET_STORE
    ANALYTICS_SVC --> SQLITE_DB
```

For detailed specifications, see [docs/architecture.md](docs/architecture.md).

---

## 6. Getting Started

### Prerequisites
- **Python:** Version 3.11 or higher (Python 3.11, 3.12, 3.13, 3.14 supported).
- **Git:** Version 2.20+.
- **OS:** macOS, Linux, or Windows (WSL recommended).

---

## 7. Installation

```bash
# 1. Clone the repository
git clone https://github.com/your-username/CommerceFlow.git
cd CommerceFlow

# 2. Create and activate a Python virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 3. Install dependencies in editable mode
pip install --upgrade pip
pip install -e .
```

---

## 8. Environment Configuration

Copy the example environment configuration file:
```bash
cp .env.example .env
```

Review and adjust settings in `.env` as needed:
```bash
# Core Settings
ENVIRONMENT=local
JWT_SECRET_KEY=your_jwt_secret_key_change_in_production_min_32_chars
SAAS_DB_PATH=./data/saas_metadata.db
MAX_FILE_SIZE_MB=50

# Web Application
STREAMLIT_SERVER_PORT=8501
STREAMLIT_SERVER_HEADLESS=true
```

---

## 9. Running Locally

### Launch the CommerceFlow 3.0 SaaS Application
```bash
# Start Streamlit application
streamlit run dashboard/app.py
```
Open **`http://localhost:8501`** in your browser.
- Click **"✨ Try Interactive Demo"** to explore the application with preloaded retail sample data.
- Or click **"Get Started Free"** to register a new account and upload your own spreadsheets.

### Run Background Pipelines & Benchmark Runs (Optional)
```bash
# Execute end-to-end data engineering pipeline
python orchestration/runner.py --full-refresh

# Run performance benchmarking suite
python benchmarks/run_benchmarks.py
```

---

## 10. Testing

Execute the comprehensive automated test suite with `pytest`:

```bash
# Run all automated tests
PATH="$PWD/.venv/bin:$PATH" PYTHONPATH=. pytest tests/ -v
```

### Verified Test Suite Summary (11 / 11 Passed - 100%)
- `tests/integration/test_pipeline_integration.py`: End-to-end extraction, validation, Parquet landing, and dbt transformation.
- `tests/saas/test_dashboard_activity.py`: Saved dashboard CRUD, multi-tenant isolation, activity logging, and sample data generation.
- `tests/saas/test_saas_platform.py`: User registration, salted password hashing, JWT authentication, and tenant workspace isolation.
- `tests/unit/test_ingestion.py`: Data validator profiling, quarantine duplicate isolation, and idempotency key hashing.

---

## 11. Project Structure

```text
CommerceFlow/
├── .env.example                          # Environment template with safe defaults
├── .gitignore                            # Comprehensive ignore rules
├── pyproject.toml                        # Project metadata & Python dependencies
├── README.md                             # Repository documentation
├── dashboard/                            # Presentation Tier (Streamlit Web App)
│   ├── app.py                            # Main application entry point & router
│   ├── ui_styles.py                      # SaaS design system tokens & CSS
│   ├── landing.py                        # Public landing page & demo launcher
│   ├── auth_views.py                     # Dedicated login & sign-up screens
│   └── pages_saas/                       # Modular SaaS feature views
│       ├── home_view.py                  # Personalized user home
│       ├── upload_view.py                # 4-step guided spreadsheet uploader
│       ├── my_data_view.py               # Dataset library management
│       ├── chart_builder_view.py         # No-code chart builder
│       ├── dashboard_builder_view.py     # Interactive dashboard builder
│       ├── insights_view.py              # Automated data insights
│       ├── activity_view.py              # Human activity & history feed
│       └── settings_help_view.py         # Settings & Help Center
├── saas/                                 # Multi-Tenant Backend Engine
│   ├── auth.py                           # PBKDF2 hashing & JWT tokens
│   ├── db.py                             # SQLite metadata DB & migrations
│   ├── workspace.py                      # Workspace authorization & tenant isolation
│   ├── ingest.py                         # CSV/Excel parsing & Parquet converter
│   ├── analytics.py                      # Dynamic DuckDB vectorized queries
│   ├── worker.py                         # Asynchronous background job worker
│   ├── sample_data.py                    # Synthetic retail sample generator
│   └── api/                              # FastAPI REST endpoints
├── ingestion/                            # Pipeline Data Ingestion Engine
│   ├── extract.py                        # Raw extractors & retry logic
│   ├── validate.py                       # Schema validator & quarantine
│   ├── incremental.py                    # CDC watermark tracking
│   └── load.py                           # Parquet lake writer & DuckDB loader
├── transformations/                      # dbt Core Dimensional Modeling
│   ├── dbt_project.yml                   # dbt project configuration
│   └── models/                           # 21 Staging, Intermediate & Marts models
├── orchestration/                        # Pipeline Orchestration
│   ├── runner.py                         # Standalone pipeline runner
│   └── airflow_dag.py                    # Apache Airflow DAG definition
├── tests/                                # Automated Test Suites
│   ├── unit/                             # Unit tests
│   ├── integration/                      # Pipeline integration tests
│   └── saas/                             # SaaS platform & isolation tests
└── docs/                                 # Project & Architecture Documentation
    ├── architecture.md                   # Full system architecture guide
    ├── COMMERCEFLOW_3_PRODUCT_OVERVIEW.md# Product overview & user flows
    ├── UI_UX_DESIGN.md                   # UI/UX design specification
    ├── USER_GUIDE.md                     # Non-technical user guide
    ├── SAAS_TEST_REPORT.md               # User acceptance & test report
    ├── DEPLOYMENT_GUIDE.md               # Production deployment instructions
    ├── PRODUCT_LAUNCH_CHECKLIST.md       # Pre-launch release checklist
    └── screenshots/                      # Real application screenshots
```

---

## 12. Roadmap

- [x] **CommerceFlow 1.0:** Production cloud data engineering pipeline (Olist 100k records, DuckDB, dbt, Airflow).
- [x] **CommerceFlow 2.0:** Multi-tenant workspace engine, FastAPI API, Parquet storage, and background workers.
- [x] **CommerceFlow 3.0:** Unified commercial SaaS redesign, landing page, dedicated auth, no-code chart builder, saved dashboards, automated insights, and activity feed.
- [ ] **CommerceFlow 3.1:** PDF report export generator and scheduled email dashboard summaries.
- [ ] **CommerceFlow 3.2:** Direct cloud warehouse connectors (Google BigQuery, PostgreSQL, Snowflake direct sync).
- [ ] **CommerceFlow 3.3:** Real-time team collaboration and shared workspace invite links.

---

## 13. Known Limitations

- **File Upload Ceiling:** Default maximum spreadsheet upload size is configured to 50 MB to prevent client browser timeouts during single-threaded parsing. Large files should be split or loaded directly via Parquet.
- **Single-Host Workers:** The default asynchronous task engine runs using an in-memory `ThreadPoolExecutor`. For clustered multi-node deployments, configure a Redis Celery queue.
- **Embedded Database:** The default metadata store is SQLite in WAL mode, ideal for single-node deployments up to 50,000 active workspaces. For high-availability multi-region deployments, migrate SQLite to managed PostgreSQL.

---

## 14. License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 15. Author & Contact

**Rasika**  
*Data Platform Engineer & Full-Stack Developer*  
- **GitHub:** [@your-github-username](https://github.com/)  
- **LinkedIn:** [linkedin.com/in/your-profile](https://www.linkedin.com/)  
- **Portfolio:** [your-portfolio-website.com](https://your-portfolio-website.com/)

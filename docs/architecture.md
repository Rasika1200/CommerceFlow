# CommerceFlow System Architecture & Technical Specifications

> **"Your data. Beautifully understood."**  
> *CommerceFlow 3.0: Unified Self-Service Analytics SaaS & Production Data Engineering Platform.*

---

## 1. High-Level System Architecture

CommerceFlow integrates two complementary architectural layers:
1. **Self-Service Commercial SaaS Layer:** A multi-tenant analytics platform where users upload CSV/Excel spreadsheets, inspect automated data health scores, generate dynamic Plotly visualizations without SQL, assemble persistent dashboards, and view deterministic statistical insights.
2. **Cloud Data Engineering Engine:** An enterprise-grade pipeline foundation featuring automated schema validation, quarantine isolation, partitioned Parquet lake landing, dbt dimensional modeling (facts/dims/SCD Type 2), and vectorized DuckDB/Snowflake OLAP execution.

```mermaid
flowchart TD
    subgraph CLIENT_TIER["Client & Presentation Tier"]
        LP["Public Landing Page & Demo Mode"]
        AUTH["Dedicated Auth (Login / Sign Up)"]
        HOME["Personalized User Home"]
        UP["4-Step Guided Dataset Uploader"]
        DATA["My Data Library Management"]
        CB["No-Code Chart Builder & Recommender"]
        DASH["Saved Dashboard Builder"]
        INS["Automated Insights & Ask Your Data"]
        ACT["Human-Friendly Activity Feed"]
    end

    subgraph SAAS_BACKEND["SaaS Application & Multi-Tenant Core"]
        AUTH_SVC["Auth Service (PBKDF2 / JWT)"]
        WS_MGR["Workspace Manager (Tenant Isolation)"]
        INGEST_ENG["Generalized Ingestion Engine"]
        VAL_ENG["Data Quality & Profiling Engine"]
        BG_WORKER["Background Task Manager (ThreadPool)"]
        ANALYTICS_ENG["Vectorized Analytics Engine (DuckDB)"]
        API_ROUTER["FastAPI Endpoints (Optional REST API)"]
    end

    subgraph STORAGE_TIER["Storage & Data Persistence Tier"]
        SQLITE_DB[("SQLite Metadata DB (saas_metadata.db)\nUsers, Workspaces, Datasets, Dashboards, Activities")]
        PARQUET_LAKE[("Tenant Storage Partitions\ndata/saas_workspaces/{ws_id}/datasets/{id}.parquet")]
        QUARANTINE_DIR[("Quarantine Storage\ndata/quarantine/ & data/saas_workspaces/{ws_id}/quarantine/")]
    end

    subgraph DATA_ENG_TIER["Cloud Data Engineering Pipeline (Benchmark Engine)"]
        RAW_EXT["Raw Extractors (CSV / REST feeds)"]
        WATERMARK["CDC Watermark Manager"]
        DBT_MODELS["dbt Core Models (Staging, Intermediate, Marts)"]
        SNOWFLAKE_DW[("Snowflake / DuckDB Analytical Warehouse")]
        AIRFLOW["Apache Airflow Orchestration DAGs"]
    end

    %% User Interactions
    CLIENT_TIER --> AUTH_SVC
    AUTH_SVC --> SQLITE_DB
    CLIENT_TIER --> WS_MGR
    WS_MGR --> SQLITE_DB

    UP --> INGEST_ENG
    INGEST_ENG --> VAL_ENG
    VAL_ENG -->|Corrupt Rows| QUARANTINE_DIR
    VAL_ENG -->|Clean Datasets| PARQUET_LAKE
    INGEST_ENG --> SQLITE_DB
    INGEST_ENG --> BG_WORKER

    CB --> ANALYTICS_ENG
    INS --> ANALYTICS_ENG
    ANALYTICS_ENG --> PARQUET_LAKE
    ANALYTICS_ENG --> SQLITE_DB

    DASH --> SQLITE_DB
    ACT --> SQLITE_DB

    %% Pipeline Flow
    RAW_EXT --> WATERMARK
    WATERMARK --> PARQUET_LAKE
    PARQUET_LAKE --> DBT_MODELS
    DBT_MODELS --> SNOWFLAKE_DW
    AIRFLOW -.-> RAW_EXT
    AIRFLOW -.-> DBT_MODELS
```

---

## 2. Component Specifications

### 2.1 Presentation Tier (Frontend)
- **Framework:** Streamlit (`dashboard/app.py`), wrapped in a custom commercial SaaS CSS design system (`dashboard/ui_styles.py`).
- **Design Tokens:**
  - Primary Accent: Indigo (`#4F46E5`, `#4338CA`)
  - Secondary Accent: Soft Purple (`#8B5CF6`)
  - Background: Crisp Slate (`#F8FAFC`) with full Dark Mode support (`#0B0F19`).
  - Cards: White (`#FFFFFF`) with subtle borders (`#E2E8F0`) and smooth drop shadows.
  - Typography: Google Inter font with high-contrast text hierarchy.
- **Pages & Views:**
  - [dashboard/landing.py](file:///Users/rasika/Documents/GitHub/CommerceFlow/dashboard/landing.py): Public hero section, application mockup preview, 3-step workflow, 8 feature cards, benefits, CTA, and draft legal footers.
  - [dashboard/auth_views.py](file:///Users/rasika/Documents/GitHub/CommerceFlow/dashboard/auth_views.py): Dedicated login and sign-up card views.
  - [dashboard/pages_saas/home_view.py](file:///Users/rasika/Documents/GitHub/CommerceFlow/dashboard/pages_saas/home_view.py): Personalized home dashboard with 4 summary metric scorecards and zero-state onboarding.
  - [dashboard/pages_saas/upload_view.py](file:///Users/rasika/Documents/GitHub/CommerceFlow/dashboard/pages_saas/upload_view.py): Guided 4-step dataset uploader with visual quality scorecards.
  - [dashboard/pages_saas/my_data_view.py](file:///Users/rasika/Documents/GitHub/CommerceFlow/dashboard/pages_saas/my_data_view.py): Searchable, sortable dataset repository with preview, download, and deletion.
  - [dashboard/pages_saas/chart_builder_view.py](file:///Users/rasika/Documents/GitHub/CommerceFlow/dashboard/pages_saas/chart_builder_view.py): No-code visualization engine with smart chart recommendations.
  - [dashboard/pages_saas/dashboard_builder_view.py](file:///Users/rasika/Documents/GitHub/CommerceFlow/dashboard/pages_saas/dashboard_builder_view.py): Multi-KPI scorecard assembly and persistent dashboard layout grid.
  - [dashboard/pages_saas/insights_view.py](file:///Users/rasika/Documents/GitHub/CommerceFlow/dashboard/pages_saas/insights_view.py): Deterministic mathematical observations and *"Ask Your Data"* instant query answers.
  - [dashboard/pages_saas/activity_view.py](file:///Users/rasika/Documents/GitHub/CommerceFlow/dashboard/pages_saas/activity_view.py): Plain-English audit history with status badges.
  - [dashboard/pages_saas/settings_help_view.py](file:///Users/rasika/Documents/GitHub/CommerceFlow/dashboard/pages_saas/settings_help_view.py): Workspace preferences, appearance theme switcher, and Help Center.

---

### 2.2 Backend Application Tier
- **Authentication & Security (`saas/auth.py`):**
  - Password Hashing: PBKDF2-HMAC-SHA256 with 100,000 rounds and random 16-byte salt per user.
  - JWT Tokens: Signed HS256 JWT access tokens with zero-dependency native standard library fallback (`hmac`, `hashlib`, `base64`).
- **Multi-Tenant Workspace Isolation (`saas/workspace.py`):**
  - Workspace scoping: Every dataset, job, dashboard, and activity log is strictly scoped to `workspace_id`.
  - Membership authorization checks enforce that User A cannot read, query, edit, or delete User B's assets.
- **Metadata Management (`saas/db.py`):**
  - SQLite database in WAL (Write-Ahead Logging) mode with dictionary row factories.
  - Schemas: `users`, `workspaces`, `workspace_members`, `datasets`, `jobs`, `dashboards`, `activities`.
- **Generalized Ingestion & Profiling Engine (`saas/ingest.py`):**
  - Handles CSV, XLSX, and XLS uploads up to 50 MB.
  - Automatic schema inference (numeric, dates, categories).
  - Calculates missing value percentages, duplicate row counts, and 0–100 Quality Health Scores.
  - Converts tabular files to ZSTD-compressed Apache Parquet format.
- **Asynchronous Background Processing (`saas/worker.py`):**
  - Multi-threaded job execution using Python `ThreadPoolExecutor` (Redis task queue ready).
  - Handles non-blocking analytical indexing and background transformations.
- **Vectorized OLAP Analytics (`saas/analytics.py`):**
  - Vectorized analytical execution in DuckDB read-only mode directly against tenant Parquet files.
  - Supports dynamic aggregation (`SUM`, `AVG`, `COUNT`, `MIN`, `MAX`), date grouping (`Day`, `Week`, `Month`, `Quarter`, `Year`), filtering, and category sorting.

---

### 2.3 Storage Tier & Partitioning Strategy

```text
data/
├── saas_metadata.db                      # SQLite metadata (Auth, Workspaces, Dashboards)
├── saas_workspaces/                      # Multi-tenant physical data directory
│   └── {workspace_id}/                   # Tenant-isolated storage sandbox
│       ├── datasets/                     # Tenant Parquet datasets
│       │   └── {dataset_id}.parquet
│       └── quarantine/                   # Corrupt or malformed records
├── raw/                                  # Benchmark baseline CSV datasets (.gitkeep)
├── processed/                            # Partitioned Parquet data lake (.gitkeep)
│   └── s3_lake/raw/{table}/{YYYY}/{MM}/{DD}/{table}.parquet
└── quarantine/                           # Benchmark pipeline quarantine (.gitkeep)
```

---

## 3. Security Architecture & Threat Mitigations

| Threat Category | Mitigation Architecture in CommerceFlow |
| :--- | :--- |
| **Credential Compromise** | Salted PBKDF2-HMAC-SHA256 password hashing. Passwords are never stored in plaintext. |
| **Cross-Tenant Data Leakage** | Database workspace scoping (`WHERE workspace_id = ?`) and physical directory segregation. |
| **SQL Injection** | Parameterized SQL execution in SQLite; sanitized table/column identifier quoting (`"{col}"`) in DuckDB. |
| **Denial of Service (Large Uploads)** | Enforced 50 MB file size limit and file extension validation whitelist (`.csv`, `.xlsx`, `.xls`). |
| **Corrupt Data Warehouse Contamination** | Automated schema validation and quarantine isolation before storage. |
| **Data Privacy & Compliance** | Read-only analytics executed locally in tenant memory. Zero third-party telemetry or external AI sharing. |
| **Permanent Deletion** | Dataset deletion immediately removes both SQLite metadata records and physical Parquet files from disk. |

---

## 4. Benchmark Performance & Data Lineage

For detailed benchmark metrics and dbt dimensional lineage documentation, refer to:
- [Performance Report](file:///Users/rasika/Documents/GitHub/CommerceFlow/docs/PERFORMANCE_REPORT.md)
- [Data Quality Audit](file:///Users/rasika/Documents/GitHub/CommerceFlow/docs/DATA_QUALITY_AUDIT.md)
- [SaaS Architecture Specification](file:///Users/rasika/Documents/GitHub/CommerceFlow/docs/SAAS_ARCHITECTURE.md)

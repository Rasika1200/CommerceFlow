# CommerceFlow 2.0: Multi-Tenant SaaS Architecture Specification

## 1. Executive Summary & Evolution Overview

CommerceFlow 2.0 evolves the single-tenant Olist benchmark project into a production-grade, multi-tenant SaaS data platform. Users can create accounts, set up isolated workspaces, upload custom CSV/Excel datasets, configure quality validation rules, monitor background ingestion jobs, and generate interactive analytical dashboards.

```mermaid
flowchart TD
    subgraph CLIENT_LAYER["Client & UI Layer"]
        ST["Streamlit Self-Service SaaS Portal"]
        API_DOCS["FastAPI OpenAPI Docs (/docs)"]
    end

    subgraph API_GATEWAY["FastAPI Application Gateway (Port 8000)"]
        AUTH_ROUTER["/api/v1/auth (JWT Login & Registration)"]
        WS_ROUTER["/api/v1/workspaces (Workspace Management)"]
        DS_ROUTER["/api/v1/datasets (CSV/Excel Upload & Profile)"]
        JOB_ROUTER["/api/v1/jobs (Background Worker Telemetry)"]
        ANALYTICS_ROUTER["/api/v1/analytics (Dynamic Aggregation Engine)"]
    end

    subgraph WORKER_LAYER["Background Processing Layer"]
        WORKER["Task Worker (Redis / Async Worker)"]
        INGEST["Generalized Ingestion Engine"]
        PROFILER["Data Quality & Profiling Engine"]
    end

    subgraph STORAGE_LAYER["Isolated Storage & Database Layer"]
        META_DB["Metadata Warehouse (DuckDB / SQLite / Postgres)"]
        TENANT_STORAGE["./data/saas_workspaces/{workspace_id}/"]
        QUARANTINE_STORAGE["./data/saas_workspaces/{workspace_id}/quarantine/"]
    end

    ST --> API_GATEWAY
    API_DOCS --> API_GATEWAY
    API_GATEWAY --> AUTH_ROUTER
    API_GATEWAY --> WS_ROUTER
    API_GATEWAY --> DS_ROUTER
    API_GATEWAY --> JOB_ROUTER
    API_GATEWAY --> ANALYTICS_ROUTER

    DS_ROUTER --> WORKER
    WORKER --> INGEST
    INGEST --> PROFILER
    PROFILER --> TENANT_STORAGE
    PROFILER --> QUARANTINE_STORAGE
    WORKER --> META_DB
```

---

## 2. Multi-Tenant Database & Storage Isolation Schema

### Workspace Isolation Strategy
1. **Metadata Level:** All SQL tables (`users`, `workspaces`, `workspace_members`, `datasets`, `jobs`, `quality_rules`) include a mandatory `workspace_id` foreign key.
2. **Storage Level:** Uploaded files and processed Parquet data lake files are isolated under tenant-specific directories:
   `./data/saas_workspaces/{workspace_id}/datasets/{dataset_id}/data.parquet`
3. **API Access Control:** Every API request validates JWT bearer tokens, resolving `user_id` and confirming active membership in `workspace_id`. Cross-workspace data access attempts return `403 Forbidden`.

### Core Data Models DDL (SQL)
- `users`: `id` (PK), `email` (UNIQUE), `hashed_password`, `full_name`, `created_at`
- `workspaces`: `id` (PK), `name`, `owner_id` (FK -> users.id), `created_at`
- `datasets`: `id` (PK), `workspace_id` (FK), `filename`, `file_format`, `record_count`, `column_count`, `schema_json`, `storage_path`, `uploaded_at`
- `jobs`: `id` (PK), `workspace_id` (FK), `dataset_id` (FK), `status` ('PENDING','RUNNING','COMPLETED','FAILED'), `records_processed`, `error_message`, `duration_sec`, `created_at`

---

## 3. Security, Authentication & Authorization

* **Authentication:** Passwords hashed using `PBKDF2-HMAC-SHA256` or `bcrypt` with salt. Access tokens issued as `JWT (HMAC-SHA256)` with configurable expiry (24h).
* **Role-Based Access Control (RBAC):** `OWNER`, `ADMIN`, `MEMBER`.
* **File Upload Security:** File size ceiling (default 50MB), extension whitelisting (`.csv`, `.xlsx`, `.xls`), mime-type validation, filename sanitization to prevent path traversal attacks (`../`).
* **Rate Limiting:** IP and user-level throttling using FastAPI rate-limiting middleware (100 req/min).

---

## 4. Deployment Approach & Estimated Operating Costs

### Infrastructure Blueprint
* **App Server:** FastAPI Uvicorn ASGI Server (Containerized)
* **Background Worker:** Worker process consuming tasks from Redis or internal TaskQueue.
* **Database:** Embedded DuckDB / PostgreSQL for metadata & tenant queries.
* **Web UI:** Streamlit / React containerized application.

### Estimated Monthly SaaS Operating Costs (Public Beta)

| Component | Provider / Specs | Monthly Cost (USD) |
| :--- | :--- | :--- |
| **Compute Server** | Hetzner / AWS t4g.medium (2 vCPU, 4GB RAM) | $12.00 |
| **Object Storage** | AWS S3 / Cloudflare R2 (100GB Storage + Egress) | $3.00 |
| **Domain & SSL** | Cloudflare SSL + Custom Domain | $1.00 |
| **Monitoring & Telemetry** | Sentry Free Tier + Prometheus/Grafana | $0.00 |
| **Total Estimated Operating Cost** | **Small Public Beta (100 active users)** | **~$16.00 / month** |

---

## 5. Migration Strategy & Compatibility Plan

* **Existing Olist Pipeline:** Retained 100% untouched under `ingestion/extract.py`, `transformations/`, and `orchestration/runner.py`.
* **SaaS Module:** Housed in `saas/` namespace (`saas/auth.py`, `saas/db.py`, `saas/ingest.py`, `saas/analytics.py`, `saas/api/`).

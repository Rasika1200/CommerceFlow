# CommerceFlow 3.0: Product Overview & SaaS Architecture

> **"Your data. Beautifully understood."**  
> *Upload your spreadsheets, discover meaningful insights, and create beautiful dashboards without writing code.*

---

## 1. Executive Summary

**CommerceFlow 3.0** is a commercial-grade, multi-tenant self-service data analytics and visualization SaaS platform. Built specifically for non-technical professionals—including small business owners, marketing managers, founders, and analysts—CommerceFlow transforms raw, unorganized CSV and Excel files into interactive dashboards, KPI scorecards, and automated statistical observations in under 3 minutes.

### Target Audiences
- **Small Business Owners & Operators:** Track revenue, order volumes, average basket sizes, and product margins.
- **Founders & Entrepreneurs:** Understand growth, cashflow, and customer segmentation without hiring a data team.
- **Marketing Professionals:** Measure conversion rates, regional reach, and campaign results.
- **Financial & Business Analysts:** Rapidly validate data hygiene, spot outliers, and generate executive reports.
- **Spreadsheet Power Users:** Replace fragile Excel formulas and pivot tables with modern, responsive dashboards.

---

## 2. Core User Experience Journey

CommerceFlow 3.0 replaces developer dashboards and raw SQL consoles with a frictionless, human-first workflow:

```mermaid
flowchart LR
    A["Public Landing Page / Demo"] --> B["Dedicated Login & Signup"]
    B --> C["Personalized User Home"]
    C --> D["4-Step Guided Upload"]
    D --> E["Automated Data Quality"]
    E --> F["No-Code Chart Builder"]
    F --> G["Interactive Dashboards"]
    G --> H["Automated Insights & Export"]
```

1. **Discover & Try Demo:** Public visitors can immediately explore preloaded retail datasets in an isolated demo sandbox without registration.
2. **Dedicated Authentication:** Secure login and registration screens with salted PBKDF2-HMAC-SHA256 password security and JWT session handling.
3. **Personalized Home:** A clean user dashboard presenting high-level summaries (My Datasets, My Dashboards, Recent Activity, Storage Used) and immediate quick actions.
4. **Guided 4-Step Uploader:**
   - **Step 1 (Select File):** Drag-and-drop CSV, XLSX, or XLS files up to 50 MB.
   - **Step 2 (Preview Data):** Inspect first 10 rows and detected types; customize dataset naming.
   - **Step 3 (Data Quality):** Automated health check with a visual 0–100 Quality Score, completeness rate, and duplicate detection.
   - **Step 4 (Start Exploring):** Ingest and index dataset with automatic background processing.
5. **No-Code Chart Builder:** Dynamic, friendly terminology (*Compare By*, *Measure*, *Calculation*) with smart chart recommendations (Bar, Line, Area, Donut, Scatter, Table).
6. **Interactive Dashboard Builder:** Compose KPI summary cards and visual charts into cohesive, persistent dashboards.
7. **Automated Insights:** Deterministic mathematical findings detailing category drivers, averages, and volume patterns.
8. **Activity Feed:** Plain-English history replacing technical background jobs.

---

## 3. Technology Stack & Multi-Tenant Architecture

CommerceFlow 3.0 combines modern lightweight application design with cloud-native data processing:

| Layer | Technology | Commercial Function |
| :--- | :--- | :--- |
| **User Interface** | Streamlit + Custom SaaS CSS System | Responsive, modern, clean SaaS design with Indigo/Purple theme tokens and theme toggle |
| **Analytical Engine** | DuckDB (Embedded Vectorized OLAP) | Instant columnar queries executed read-only directly on Parquet files |
| **Tenant Storage** | Apache Parquet (ZSTD Compressed) | Isolated per-workspace storage partitions (`./data/saas_workspaces/{ws_id}/`) |
| **Metadata Database** | SQLite (WAL Mode, Dict Row Factory) | User accounts, workspaces, datasets, dashboard configurations, and activity logs |
| **Background Processing** | ThreadPoolExecutor (Redis Queue ready) | Asynchronous indexing, schema profiling, and background transformations |
| **Security & Auth** | PBKDF2-HMAC-SHA256 + Signed JWT | Zero-dependency JWT fallback with strict workspace role-based authorization |

---

## 4. Multi-Tenant Workspace Security

Data isolation is guaranteed at both the database and file system layers:
1. **Workspace Scoping:** Every user belongs to one or more isolated workspaces. All database queries enforce `workspace_id = ?`.
2. **Physical Storage Isolation:** Datasets are stored strictly inside `./data/saas_workspaces/{workspace_id}/datasets/{dataset_id}.parquet`.
3. **Zero Cross-Tenant Leakage:** User A cannot view, query, modify, or delete datasets, dashboards, or activity logs belonging to User B.
4. **Complete Data Deletion:** Deleting a dataset removes both SQLite metadata and physical Parquet files from disk immediately.

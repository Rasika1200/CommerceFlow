# CommerceFlow 3.0: Public Beta Product Launch Checklist

This checklist confirms the readiness of CommerceFlow 3.0 for controlled public beta release.

---

## 1. Product & Architecture Acceptance Criteria

- [x] **Unified Platform:** Old Olist Benchmark platform and mode selector removed from user navigation; opens directly into unified CommerceFlow 3.0.
- [x] **Commercial Visual Polish:** Clean Indigo/Purple design system, Inter typography, white elevation cards, responsive layout, light & dark theme support.
- [x] **Public Landing Page:** High-converting hero section (*"Your data. Beautifully understood."*), interactive mockup preview, 3-step workflow, 8 feature cards, benefits, CTA, and draft legal footers.
- [x] **Dedicated Authentication:** Dedicated login and signup views (no sidebar forms), PBKDF2-HMAC-SHA256 password security, JWT session handling, account preservation.
- [x] **Zero-Barrier Demo Experience:** Public visitors can click *"Try Demo"* to immediately enter a sandboxed session with preloaded retail data without registration.
- [x] **Personalized User Home:** Greeting header, 4 summary metric scorecards (Datasets, Dashboards, Activity, Storage), Quick Action buttons, recent datasets/dashboards, and welcoming empty-state onboarding.
- [x] **4-Step Guided Dataset Uploader:** Drag-and-drop CSV/Excel uploader, dataset renaming, 10-row preview, detected types, and automated 0–100 Quality Score with plain-English health advice.
- [x] **My Data Management:** Searchable, sortable dataset library with preview, rename, CSV download, and confirmed deletion.
- [x] **No-Code Chart Builder:** Friendly terminology (*Compare By*, *Measure*, *Calculation*), smart recommendations, date grouping, currency formatting, and dashboard saving.
- [x] **Saved Dashboard Builder:** Multi-KPI scorecard assembly, dynamic chart grids, quick-start templates, persistence across sessions, and JSON export.
- [x] **Automated Insights:** Verified mathematical calculations detailing volume, completeness, primary category drivers, and benchmark averages with *"Ask Your Data"* instant calculated queries.
- [x] **Human Activity Feed:** Plain-English audit history replacing technical background jobs.
- [x] **Telemetry Isolation:** Developer metrics and public platform counters removed from regular user views.
- [x] **Settings & Help Center:** Workspace renaming, profile details, theme switcher, getting-started guides, and FAQs.

---

## 2. Security & Multi-Tenant Isolation

- [x] **Password Protection:** PBKDF2-HMAC-SHA256 with 100,000 rounds and unique 16-byte random salt per user.
- [x] **JWT Fallback Security:** HS256 algorithm with cryptographic validation.
- [x] **Strict Tenant Partitioning:** Database queries enforce `workspace_id = ?`; physical Parquet storage strictly segregated into `./data/saas_workspaces/{ws_id}/`.
- [x] **Cross-Tenant Access Verification:** User A is blocked from querying, reading, editing, or deleting User B's datasets and dashboards.
- [x] **Input Validation:** File extension whitelist (`.csv`, `.xlsx`, `.xls`) and 50 MB size limitation enforced.
- [x] **Read-Only Analytics:** DuckDB analytical queries restricted to tenant Parquet files; SQL injection mitigation via parameterized identifiers and sanitized input.
- [x] **Permanent Data Deletion:** Deleting a dataset removes metadata and physical files immediately.

---

## 3. Reliability & Testing Sign-Off

- [x] **Automated Pytest Suite:** 11 / 11 tests passing (100% green).
- [x] **Integration Testing:** Core pipeline transformations and dbt integration remain intact and operational.
- [x] **Browser Acceptance Verification:** End-to-end user journeys (Landing $\rightarrow$ Demo $\rightarrow$ Home $\rightarrow$ Chart Builder $\rightarrow$ Insights $\rightarrow$ Activity $\rightarrow$ Sign Out) validated with browser agent recordings and screenshots.
- [x] **Zero Raw Technical Leakage:** No raw SQL, raw DuckDB tracebacks, or unformatted JSON displayed to normal users.

---

## 4. Pre-Launch Go-Live Steps

1. [ ] Set production `JWT_SECRET_KEY` in environment variables.
2. [ ] Configure persistent storage volume mount on cloud host.
3. [ ] Verify SSL certificate and domain DNS records (`app.commerceflow.io`).
4. [ ] Run smoke test with test spreadsheet upload in production environment.
5. [ ] Open public beta access for initial cohort of business users!

# System Architecture — GrievanceIQ MP

## 1. High-Level Design

GrievanceIQ MP is structured as a single deployable web service where FastAPI serves both the REST JSON API (`/api/*`) and the production-built React + TypeScript + Vite SPA (`frontend/dist`).

```
+-------------------------------------------------------------+
|                   React + TypeScript SPA                    |
|   Tailwind CSS · Recharts · Interactive MP District SVG     |
+------------------------------+------------------------------+
                               | HTTP/JSON (/api/*)
+------------------------------v------------------------------+
|                       FastAPI Backend                       |
|  Routers: analytics | datasets | interventions | warnings   |
|  Security: Pydantic v2 | PII Redaction | Security Headers   |
+------------------------------+------------------------------+
                               |
+------------------------------v------------------------------+
|                 Intelligence & Service Layer                |
|  - text_normalizer.py (Hindi/English + PII Redaction)       |
|  - similarity_engine.py (Scikit-learn TF-IDF + Cosine)      |
|  - root_cause_engine.py (Evidence-backed Hypotheses)        |
|  - geo_engine.py (District & Ward/Zone Aggregation)         |
|  - recommendation_engine.py (Preventive Actions + KPIs)     |
|  - intervention_service.py (Before/After Trend Analysis)    |
|  - warning_engine.py (Spike & Unresolved Recurrence Alerts) |
|  - csv_service.py (Validation, Safe Export, MD Reports)     |
|  - audit_service.py (Sanitized Officer Action Audit Log)    |
+------------------------------+------------------------------+
                               | SQLAlchemy 2.x
+------------------------------v------------------------------+
|                 SQLite Prototype Database                   |
|  datasets · grievances · recommendation_feedback            |
|  interventions · alert_feedback · audit_logs                |
+-------------------------------------------------------------+
```

## 2. Security & Privacy Architecture

- **No Complainant Identity Storage:** Schema omits citizen names, mobile numbers, emails, Aadhaar IDs, and house addresses.
- **Ingestion PII Redaction:** Both synthetic seed records and uploaded CSV narratives pass through `redact_pii()` to scrub phone numbers, email addresses, 12-digit ID numbers, and house/plot numbers before persistence.
- **CSV Formula Neutralization:** Exported CSV cells starting with `=`, `+`, `-`, `@`, tab, or CR are prefixed with `'` to prevent spreadsheet formula execution.
- **Safe Error Handling:** Internal unhandled exceptions return generic 500 responses without stack traces or database strings.
- **Audit Logging:** Officer decisions (`accepted`, `rejected`, `modified`), intervention updates, alert acknowledgments, and dataset switches are recorded in `audit_logs` with PII-scrubbed summaries.

## 3. Cloud Run Deployment & Database Upgrade Path

For hackathon prototyping, SQLite runs inside the container at `/app/data/grievanceiq.db` (configured via `DATABASE_URL`).

**Why SQLite is not suitable for multi-instance Cloud Run production:**
1. Cloud Run container filesystems are ephemeral; scaling to zero discards local `.db` changes.
2. Multiple concurrent container revisions/instances each maintain isolated local disks, causing split-brain state.

**Recommended Production Upgrade:**
- **Database:** Google Cloud SQL for PostgreSQL (with Private IP / Cloud SQL Auth Proxy connector on Cloud Run).
- **Blob Storage:** Google Cloud Storage (GCS) bucket for archived raw CSV uploads after PII redaction.
- **Auth & RBAC:** Integrate Google Identity Platform / Madhya Pradesh SSO (Parichay) with role-scoped officer access.

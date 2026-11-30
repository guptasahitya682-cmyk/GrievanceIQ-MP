# GrievanceIQ MP

> **"Don't Just Resolve Complaints. Prevent Their Return."**

An intelligent Grievance Root-Cause & Repeat-Complaint Prevention decision-support platform designed for the Madhya Pradesh public grievance ecosystem, with future schema compatibility for CM Helpline 181.

> **IMPORTANT DATA NOTICE:** All pre-loaded records in this prototype are **SYNTHETIC DEMO DATA** generated for hackathon demonstration and testing. They are **not** official CM Helpline 181 records or Madhya Pradesh government statistics.

---

## Core Intelligence Modules

1. **Repeat Pattern Radar** — Bilingual (Devanagari Hindi, Hinglish, and English) text normalization combined with Scikit-learn TF-IDF (1–2 n-grams) and cosine similarity to detect exact/near-duplicates and group recurring grievance clusters beyond simple category matching.
2. **Root Cause Explorer** — Generates transparent, evidence-backed service-delivery root-cause hypotheses with confidence scores, supporting complaints, and explicit analytical limitations. Unverified hypotheses are never presented as proven facts.
3. **Geographic Intelligence** — Aggregated district and ward/zone hotspot analysis across 5 Madhya Pradesh districts (*Bhopal, Indore, Jabalpur, Gwalior, Ujjain*) with interactive MP schematic mapping. Never stores or exposes personal addresses.
4. **Prevention Recommendation Engine** — Maps recurring root causes to preventive interventions with responsible departments, priority rationale, expected outcomes, and measurable KPIs. Officers can accept, reject, or modify recommendations with audit trails.
5. **Intervention Impact Tracker** — Tracks preventive actions, target dates, statuses, and recorded before-and-after complaint volume trends with explicit non-causal caveats.
6. **Explainable Early Warning Centre** — Detects sudden volume spikes, unresolved recurrence clusters, and emerging service patterns with supporting evidence and persistent officer feedback.

## Application Pages

1. Executive Dashboard
2. Repeat Pattern Radar
3. Root Cause Explorer
4. Geographic Intelligence
5. Prevention Recommendations
6. Intervention Tracker
7. Early Warning Centre
8. Dataset Management (CSV upload, validation, PII redaction, filtering, CSV export)
9. Reports & Analytics (downloadable Markdown analytical report + CSV export)
10. Methodology & Audit Log

## Local Development & Verification

### 1. Backend & Tests (Python 3.11)
```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate

pip install -r requirements.txt
pytest backend/tests -v
```

### 2. Frontend Build (Node 20+)
```bash
npm install --prefix frontend
npm run build --prefix frontend
```

### 3. Run Locally

**Option A — Unified Single Service (FastAPI serving API + `frontend/dist` on port 8000):**
```powershell
.\.venv\Scripts\python.exe run_backend.py
```
Open `http://127.0.0.1:8000`.

**Option B — Development Mode (Backend on `:8000` + Vite HMR Frontend on `:5173`):**
Run **both** in separate terminals:
```powershell
# Terminal 1 (Backend API — required!)
.\.venv\Scripts\python.exe run_backend.py

# Terminal 2 (Frontend Vite dev server)
npm run dev --prefix frontend
```
Open `http://localhost:5173`. (Note: If the backend on `:8000` is not running, the Vite proxy cannot forward `/api/*` requests.)

## Google Cloud Run Deployment & SQLite Persistence Notice

The `Dockerfile` packages the compiled React SPA and FastAPI backend into a single container listening on `$PORT` (default `8080`).

> **Persistence Limitation on Cloud Run:** This hackathon prototype uses SQLite (`sqlite:///./data/grievanceiq.db`) for zero-dependency local setup. On Google Cloud Run, container filesystems are **ephemeral**—container restarts, idle scale-to-zero, or horizontal scaling across instances will reset SQLite state or split writes across instances.
>
> **Production Upgrade Path:** For production deployment on Cloud Run, provision **Cloud SQL for PostgreSQL**, set `DATABASE_URL=postgresql+psycopg://...` via Cloud Run Secret Manager / environment variables, and run `--min-instances 1` with managed migrations (Alembic).

## Documentation

- [Architecture Documentation](docs/ARCHITECTURE.md)
- [Dataset Documentation](docs/DATASET.md)
- [Methodology & Limitations](docs/METHODOLOGY_AND_LIMITATIONS.md)
- [API Documentation](docs/API.md)

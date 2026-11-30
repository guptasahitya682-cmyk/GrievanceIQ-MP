# API Documentation — GrievanceIQ MP

Base URL: `/api` (OpenAPI interactive docs available at `/docs` when running locally).

## System & Dashboard
- `GET /api/health` — Returns service health and active synthetic data notice.
- `GET /api/dashboard?department=&district=&date_from=&date_to=` — Returns KPI metrics, weekly total/repeat/reopened trend, department breakdown, top clusters, top hypotheses, and top warnings.

## Intelligence Modules
- `GET /api/radar?department=&district=&similarity_threshold=0.32&min_cluster_size=3` — Returns recurring issue clusters and ranked near-duplicate pairs.
- `GET /api/root-causes?department=&district=` — Returns evidence-backed root-cause hypotheses with confidence scores and limitations.
- `GET /api/geography?department=&district=` — Returns district hotspot summaries and aggregated ward/zone breakdowns.
- `GET /api/warnings?department=&district=` — Returns early warning alerts (Sudden Volume Spike, Unresolved Recurrence, Emerging Service Pattern).
- `POST /api/warnings/{alert_key}/feedback` — Persists officer status (`active`, `acknowledged`, `resolved`, `dismissed`) and feedback notes.

## Prevention & Interventions
- `GET /api/recommendations?department=&district=` — Returns preventive recommendations merged with officer decisions.
- `POST /api/recommendations/{cluster_key}/decision` — Records `accepted`, `rejected`, or `modified` decision + modified text/notes.
- `GET /api/interventions?department=&district=` — Returns tracked interventions with real before/after dataset counts and 6-bucket trend series.
- `POST /api/interventions` — Creates a new preventive intervention record.
- `PATCH /api/interventions/{intervention_id}` — Updates intervention status, target date, completion notes, or officer feedback.

## Dataset Management, Reports & Audit
- `GET /api/datasets` — Lists available datasets.
- `POST /api/datasets/upload` — Multipart CSV upload (`file`, `dataset_name`, `description`) with strict validation and PII redaction.
- `POST /api/datasets/{dataset_id}/activate` — Switches active dataset and recalculates all modules.
- `POST /api/datasets/reset-demo` — Restores the pre-seeded SYNTHETIC DEMO DATA dataset.
- `GET /api/datasets/grievances` — Filterable/searchable grievance table (`department`, `district`, `status`, `language`, `repeat_only`, `date_from`, `date_to`, `search`, `limit`, `offset`).
- `GET /api/datasets/export-csv` — Downloads formula-safe filtered CSV.
- `GET /api/reports/summary` — Returns summary metrics, district table, and Markdown report preview.
- `GET /api/reports/download` — Downloads `.md` analytical report.
- `GET /api/audit-logs?limit=100` — Returns sanitized officer/system audit log records.

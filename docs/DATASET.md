# Dataset Documentation — GrievanceIQ MP

> **DISCLAIMER:** The default pre-loaded dataset is **100% SYNTHETIC DEMO DATA** created specifically to test and demonstrate recurring pattern discovery, root-cause hypothesis generation, and intervention tracking. It is **not** real CM Helpline 181 data.

## 1. Synthetic Demo Dataset Summary

- **Records:** 162 anonymized bilingual grievances (`en` and `hi`).
- **Districts (5):** Bhopal, Indore, Jabalpur, Gwalior, Ujjain.
- **Departments (5):** Water Supply, Electricity, Road Maintenance, Public Service Certificates, Municipal Services.
- **Embedded Recurring Patterns:**
  1. **Bhopal — Water Supply:** Morning low pressure & turbid water in Kolar Zone-3 / Arera Sector-B (45% reopened).
  2. **Indore — Electricity:** Evening voltage drops & overloaded DTR tripping in Vijay Nagar Zone-2 / Rau corridor.
  3. **Jabalpur — Road Maintenance:** Cold-mix pothole washouts caused by blocked stormwater drains (includes a simulated post-intervention reduction for before/after verification).
  4. **Gwalior — Public Service Certificates:** Portal OTP timeouts, Tehsil e-sign queues, and opaque caste certificate rejections.
  5. **Ujjain — Municipal Services:** Skipped tipper garbage collection in inner lanes and superficial ticket closures.
  6. **Indore — Water Supply (Recent Spike):** Acute 14-day surge in sewer cross-contamination reports in Bhawarkua / Sudama Nagar for Early Warning detection.
  7. Additional recurring clusters across Bhopal Streetlights, Gwalior Billing/Smart Meters, Jabalpur Land Record Copies, and Ujjain Utility Trench Subsidence.

## 2. CSV Upload Schema

Uploaded CSV files (UTF-8, max 5 MB, max 5,000 rows) must contain the following required columns:

| Column | Required | Description |
|---|---|---|
| `complaint_text` | Yes | Narrative text (Hindi, English, or mixed). Min 6 characters. PII is redacted on import. |
| `department` | Yes | Department name (e.g., `Water Supply`). |
| `service_category` | Yes | Service subtype (e.g., `Piped Water Supply & Pressure`). |
| `district` | Yes | District name (e.g., `Bhopal`). |
| `created_at` | Yes | ISO-8601 timestamp or `YYYY-MM-DD`. |
| `complaint_id` | No | Anonymized ticket reference (auto-generated if omitted). |
| `language` | No | `en`, `hi`, or `mixed` (auto-detected if omitted). |
| `aggregated_location` | No | Ward or Zone label only (defaults to `<district> Zone (Aggregated)`). |
| `status` | No | `Open`, `In Progress`, `Resolved`, or `Reopened` (defaults to `Open`). |
| `reopened` | No | Boolean (`true`/`false`). |
| `repeat_indicator` | No | Boolean (`true`/`false`). |
| `resolution_info` | No | Summary of prior closure/resolution notes. |

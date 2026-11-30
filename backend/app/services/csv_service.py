"""Safe CSV validation, ingestion (with PII redaction), export, and analytical reporting."""

import csv
import io
from datetime import datetime, timezone
from typing import Dict, List, Tuple

from app.schemas import ClusterOut, DistrictSummary, EarlyWarningAlertOut, RecommendationOut, RootCauseHypothesisOut
from app.services.text_normalizer import redact_pii


REQUIRED_COLUMNS = {"complaint_text", "department", "service_category", "district", "created_at"}
ALLOWED_STATUSES = {"Open", "In Progress", "Resolved", "Reopened"}
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


class CSVValidationError(ValueError):
    """Raised when uploaded CSV fails structural, size, or content validation."""


def _parse_bool(raw: str, default: bool = False) -> bool:
    if raw is None or str(raw).strip() == "":
        return default
    val = str(raw).strip().lower()
    if val in ("1", "true", "yes", "y", "हाँ", "ha"):
        return True
    if val in ("0", "false", "no", "n", "नहीं", "nahi"):
        return False
    raise CSVValidationError(f"Invalid boolean value '{raw}'. Expected true/false or yes/no.")


def _parse_datetime(raw: str) -> datetime:
    text = (raw or "").strip()
    if not text:
        raise CSVValidationError("Missing created_at timestamp.")

    # Normalize Z suffix for Python 3.11 fromisoformat
    normalized = text.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(normalized)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        pass

    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%d-%m-%Y %H:%M", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue

    raise CSVValidationError(f"Unrecognized created_at date format: '{text}'. Use ISO format (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS).")


def _detect_language(text: str, raw_lang: str) -> str:
    if raw_lang and raw_lang.strip().lower() in ("en", "hi", "mixed"):
        return raw_lang.strip().lower()
    has_devanagari = any("\u0900" <= ch <= "\u097F" for ch in text)
    has_ascii_alpha = any("a" <= ch.lower() <= "z" for ch in text)
    if has_devanagari and has_ascii_alpha:
        return "mixed"
    return "hi" if has_devanagari else "en"


def sanitize_csv_cell(value: object) -> str:
    """Prevent CSV formula injection in exported spreadsheets."""
    text = "" if value is None else str(value)
    if text.startswith(_FORMULA_PREFIXES):
        return "'" + text
    return text


def parse_and_validate_csv(
    raw_bytes: bytes,
    *,
    max_bytes: int,
    max_rows: int,
) -> Tuple[List[Dict], int]:
    """Validate uploaded CSV bytes and return sanitized, PII-redacted grievance dicts + total PII redactions."""
    if not raw_bytes:
        raise CSVValidationError("Uploaded CSV file is empty.")
    if len(raw_bytes) > max_bytes:
        raise CSVValidationError(f"File exceeds maximum allowed size ({max_bytes // (1024 * 1024)} MB).")

    try:
        decoded = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CSVValidationError("CSV must be UTF-8 encoded text.") from exc

    reader = csv.DictReader(io.StringIO(decoded))
    if not reader.fieldnames:
        raise CSVValidationError("CSV header row is missing.")

    headers = {h.strip().lower() for h in reader.fieldnames if h}
    missing = sorted(REQUIRED_COLUMNS - headers)
    if missing:
        raise CSVValidationError(
            f"Missing required CSV column(s): {', '.join(missing)}. "
            f"Required columns: {', '.join(sorted(REQUIRED_COLUMNS))}."
        )

    records: List[Dict] = []
    total_redactions = 0

    for row_num, raw_row in enumerate(reader, start=2):
        if len(records) >= max_rows:
            raise CSVValidationError(f"CSV exceeds maximum allowed row limit ({max_rows} rows).")

        row = {(k.strip().lower() if k else ""): (v.strip() if isinstance(v, str) else "") for k, v in raw_row.items()}
        text = row.get("complaint_text", "")
        dept = row.get("department", "")
        service = row.get("service_category", "")
        district = row.get("district", "")

        if not text or len(text) < 6:
            raise CSVValidationError(f"Row {row_num}: complaint_text is missing or too short (min 6 chars).")
        if not dept or not service or not district:
            raise CSVValidationError(f"Row {row_num}: department, service_category, and district are required.")

        created_at = _parse_datetime(row.get("created_at", ""))
        raw_status = row.get("status", "") or "Open"
        status = raw_status if raw_status in ALLOWED_STATUSES else "Open"
        reopened = _parse_bool(row.get("reopened", ""), default=(status == "Reopened"))
        repeat_indicator = _parse_bool(row.get("repeat_indicator", ""), default=reopened)

        redacted_text, red_cnt = redact_pii(text)
        total_redactions += red_cnt

        raw_res = row.get("resolution_info", "")
        redacted_res, res_red_cnt = redact_pii(raw_res) if raw_res else ("", 0)
        total_redactions += res_red_cnt

        agg_loc = row.get("aggregated_location", "") or f"{district} Zone (Aggregated)"
        # Never preserve explicit house numbers in aggregated_location
        agg_loc, loc_red_cnt = redact_pii(agg_loc)
        total_redactions += loc_red_cnt

        complaint_id = row.get("complaint_id", "") or f"CSV-MP-{row_num:04d}"

        records.append(
            {
                "complaint_id": complaint_id[:64],
                "complaint_text": redacted_text,
                "language": _detect_language(redacted_text, row.get("language", "")),
                "department": dept[:120],
                "service_category": service[:160],
                "district": district[:80],
                "aggregated_location": agg_loc[:160],
                "created_at": created_at,
                "status": status,
                "reopened": reopened,
                "repeat_indicator": repeat_indicator,
                "resolution_info": redacted_res or None,
                "pii_redacted_count": red_cnt + res_red_cnt + loc_red_cnt,
            }
        )

    if not records:
        raise CSVValidationError("CSV contains a header row but no grievance records.")

    return records, total_redactions


def export_grievances_csv(grievances: List) -> str:
    """Serialize grievances to safe, formula-sanitized CSV string."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "complaint_id",
            "complaint_text",
            "language",
            "department",
            "service_category",
            "district",
            "aggregated_location",
            "created_at",
            "status",
            "reopened",
            "repeat_indicator",
            "resolution_info",
        ]
    )
    for g in grievances:
        writer.writerow(
            [
                sanitize_csv_cell(g.complaint_id),
                sanitize_csv_cell(g.complaint_text),
                sanitize_csv_cell(g.language),
                sanitize_csv_cell(g.department),
                sanitize_csv_cell(g.service_category),
                sanitize_csv_cell(g.district),
                sanitize_csv_cell(g.aggregated_location),
                g.created_at.isoformat() if g.created_at else "",
                sanitize_csv_cell(g.status),
                str(bool(g.reopened)).lower(),
                str(bool(g.repeat_indicator)).lower(),
                sanitize_csv_cell(g.resolution_info or ""),
            ]
        )
    return output.getvalue()


def build_analytical_report_markdown(
    *,
    dataset_name: str,
    total_count: int,
    repeat_count: int,
    reopened_count: int,
    unresolved_count: int,
    clusters: List[ClusterOut],
    hypotheses: List[RootCauseHypothesisOut],
    districts: List[DistrictSummary],
    recommendations: List[RecommendationOut],
    warnings: List[EarlyWarningAlertOut],
) -> str:
    """Generate a structured, officer-ready analytical report in Markdown."""
    repeat_pct = round((repeat_count / max(1, total_count)) * 100.0, 1)
    reopen_pct = round((reopened_count / max(1, total_count)) * 100.0, 1)
    cluster_by_key = {c.cluster_key: c for c in clusters}

    lines = [
        "# GrievanceIQ MP — Analytical Root-Cause & Prevention Report",
        "",
        "> **DATA NOTICE:** SYNTHETIC DEMO DATA / Uploaded Prototype Dataset — Decision-support analysis only. "
        "Not official CM Helpline 181 statistics. Unverified root-cause hypotheses require field validation.",
        "",
        f"- **Active Dataset:** {dataset_name}",
        f"- **Total Records Analyzed:** {total_count}",
        f"- **Repeat Complaints:** {repeat_count} ({repeat_pct}%)",
        f"- **Reopened Complaints:** {reopened_count} ({reopen_pct}%)",
        f"- **Unresolved Complaints:** {unresolved_count}",
        f"- **Recurring Issue Clusters Detected:** {len(clusters)}",
        f"- **Active/Detected Early Warnings:** {len(warnings)}",
        "",
        "## 1. District Hotspot Summary (Aggregated)",
        "| District | Total | Repeat Rate | Reopened | Unresolved | Hotspot Score | Top Department |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for d in districts:
        lines.append(
            f"| {d.district} | {d.total_complaints} | {d.repeat_rate_pct}% | {d.reopened_complaints} | "
            f"{d.unresolved_complaints} | {d.hotspot_score} | {d.top_department} |"
        )

    lines.extend(["", "## 2. Top Recurring Clusters & Root-Cause Hypotheses"])
    for hyp in hypotheses[:6]:
        cl = cluster_by_key.get(hyp.cluster_key)
        unresolved_str = f" | **Unresolved:** {cl.unresolved_count} | **Reopened:** {cl.reopened_count}" if cl else ""
        lines.extend(
            [
                f"### {hyp.cluster_title} (`{hyp.cluster_key}`)",
                f"- **Department / Service:** {hyp.department} — {hyp.service_category} | **Districts:** {', '.join(hyp.affected_districts)}",
                f"- **Complaints:** {hyp.related_complaint_count}{unresolved_str} | **Confidence:** {hyp.confidence_level} ({hyp.confidence_score:.2f})",
                f"- **Hypothesis (Unverified):** {hyp.hypothesis_summary}",
                f"- **Limitations:** {'; '.join(hyp.limitations)}",
                "",
            ]
        )

    lines.extend(["## 3. Preventive Recommendations"])
    for rec in recommendations[:6]:
        lines.extend(
            [
                f"- **[{rec.priority}] {rec.recurring_problem}** (`{rec.decision}`): {rec.modified_intervention or rec.suggested_intervention}",
                f"  - *Success Indicator:* {rec.measurable_success_indicator}",
            ]
        )

    lines.extend(["", "## 4. Early Warning Highlights"])
    for alert in warnings[:5]:
        lines.append(
            f"- **[{alert.severity}] {alert.title}** ({alert.status}): {alert.explanation}"
        )

    return "\n".join(lines)

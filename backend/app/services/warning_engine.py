"""Explainable Early Warning Centre: detects volume spikes, unresolved recurrence, and emerging patterns."""

import hashlib
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Dict, List

from sqlalchemy.orm import Session

from app.models import AlertFeedback, Grievance
from app.schemas import ClusterOut, EarlyWarningAlertOut, SupportingExample


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _alert_key(kind: str, department: str, district: str, service: str) -> str:
    seed = f"{kind}|{department}|{district}|{service}".lower()
    return f"ALT-{hashlib.sha1(seed.encode('utf-8')).hexdigest()[:10].upper()}"


def _to_example(g: Grievance) -> SupportingExample:
    return SupportingExample(
        complaint_id=g.complaint_id,
        complaint_text=g.complaint_text,
        language=g.language,
        district=g.district,
        aggregated_location=g.aggregated_location,
        created_at=_as_utc(g.created_at),
        status=g.status,
        reopened=g.reopened,
        similarity_to_centroid=1.0,
    )


def generate_early_warnings(
    db: Session,
    dataset_id: int,
    grievances: List[Grievance],
    clusters: List[ClusterOut],
) -> List[EarlyWarningAlertOut]:
    """Generate transparent, evidence-backed early warning alerts merged with officer feedback."""
    if not grievances:
        return []

    feedback_rows = (
        db.query(AlertFeedback)
        .filter(AlertFeedback.dataset_id == dataset_id)
        .all()
    )
    fb_map = {row.alert_key: row for row in feedback_rows}

    max_dt = max(_as_utc(g.created_at) for g in grievances)
    min_dt = min(_as_utc(g.created_at) for g in grievances)
    recent_cutoff = max_dt - timedelta(days=14)
    total_days = max(15.0, (max_dt - min_dt).total_seconds() / 86400.0)
    prior_days = max(14.0, total_days - 14.0)

    grouped: Dict[tuple, List[Grievance]] = defaultdict(list)
    for g in grievances:
        grouped[(g.department, g.district, g.service_category)].append(g)

    alerts: List[EarlyWarningAlertOut] = []
    seen_buckets = set()

    # 1. Sudden Volume Spike & Emerging Service Pattern detection
    for (dept, dist, service), items in grouped.items():
        recent_items = [g for g in items if _as_utc(g.created_at) >= recent_cutoff]
        prior_items = [g for g in items if _as_utc(g.created_at) < recent_cutoff]
        recent_cnt = len(recent_items)
        prior_14d_rate = (len(prior_items) / prior_days) * 14.0
        unresolved_cnt = sum(1 for g in items if g.status in ("Open", "In Progress", "Reopened"))

        if recent_cnt >= 4 and (prior_14d_rate == 0 or recent_cnt / max(1.0, prior_14d_rate) >= 1.65):
            spike_ratio = round(recent_cnt / max(0.8, prior_14d_rate), 2)
            alert_type = "Emerging Service Pattern" if len(prior_items) <= 2 else "Sudden Volume Spike"
            severity = "Critical" if (recent_cnt >= 8 or spike_ratio >= 3.0) else "High"
            key = _alert_key(alert_type, dept, dist, service)
            seen_buckets.add((dept, dist, service))
            fb = fb_map.get(key)

            explanation = (
                f"{recent_cnt} complaints recorded in the most recent 14-day window (vs. {prior_14d_rate:.1f} per 14 days earlier) "
                f"for {service} in {dist} ({len(items)} total in period, {unresolved_cnt} currently unresolved), "
                f"a {spike_ratio:.1f}x recent rate."
            )
            alerts.append(
                EarlyWarningAlertOut(
                    alert_key=key,
                    title=f"{dist}: {service} ({alert_type})",
                    severity=severity,
                    alert_type=alert_type,
                    department=dept,
                    service_category=service,
                    district=dist,
                    recent_count=recent_cnt,
                    baseline_avg=round(prior_14d_rate, 1),
                    spike_ratio=spike_ratio,
                    unresolved_count=unresolved_cnt,
                    explanation=explanation,
                    evidence_examples=[_to_example(g) for g in sorted(recent_items, key=lambda x: x.created_at, reverse=True)[:4]],
                    recommended_action=(
                        f"Dispatch rapid field verification team in {dist} ({dept}) and review open/reopened tickets "
                        "before backlog compounds."
                    ),
                    status=fb.status if fb else "active",
                    officer_feedback=fb.officer_feedback if fb else None,
                    updated_by=fb.updated_by if fb else None,
                    updated_at=fb.updated_at if fb else None,
                )
            )

    # 2. Unresolved Recurrence alerts computed from exact matching district/department/service records
    for cluster in clusters:
        reopen_ratio = cluster.reopened_count / max(1, cluster.complaint_count)
        if cluster.unresolved_count >= 7 and (reopen_ratio >= 0.30 or cluster.repeat_count >= 10):
            dist_label = (
                cluster.primary_district
                if len(cluster.districts) == 1
                else ", ".join(cluster.districts[:3])
            )
            bucket = (cluster.department, dist_label, cluster.service_category)
            if bucket in seen_buckets:
                continue
            seen_buckets.add(bucket)

            # Use exact recent 14-day vs prior 14-day counts from matching dataset rows
            matching_items = [
                g for g in grievances
                if g.department == cluster.department
                and g.service_category == cluster.service_category
                and g.district in cluster.districts
            ]
            recent_items = [g for g in matching_items if _as_utc(g.created_at) >= recent_cutoff]
            prior_items = [g for g in matching_items if _as_utc(g.created_at) < recent_cutoff]
            recent_cnt = len(recent_items)
            prior_14d_rate = (len(prior_items) / prior_days) * 14.0

            key = _alert_key("Unresolved Recurrence", cluster.department, dist_label, cluster.service_category)
            fb = fb_map.get(key)
            severity = "Critical" if cluster.unresolved_count >= 12 else "High"

            alerts.append(
                EarlyWarningAlertOut(
                    alert_key=key,
                    title=f"{dist_label}: Persistent Unresolved {cluster.service_category}",
                    severity=severity,
                    alert_type="Unresolved Recurrence",
                    department=cluster.department,
                    service_category=cluster.service_category,
                    district=dist_label,
                    recent_count=recent_cnt,
                    baseline_avg=round(prior_14d_rate, 1),
                    spike_ratio=round(1.0 + reopen_ratio, 2),
                    unresolved_count=cluster.unresolved_count,
                    explanation=(
                        f"Recurring cluster {cluster.cluster_key} ({cluster.complaint_count} complaints in {dist_label}) "
                        f"has {cluster.unresolved_count} unresolved tickets and {cluster.reopened_count} reopened complaints "
                        f"({round(reopen_ratio * 100)}% reopen rate) across {', '.join(cluster.aggregated_locations[:2])}."
                    ),
                    evidence_examples=cluster.examples[:4],
                    recommended_action=(
                        f"Escalate to {cluster.department} district nodal officer to audit closure quality and "
                        "implement preventive SOP intervention."
                    ),
                    status=fb.status if fb else "active",
                    officer_feedback=fb.officer_feedback if fb else None,
                    updated_by=fb.updated_by if fb else None,
                    updated_at=fb.updated_at if fb else None,
                )
            )

    severity_rank = {"Critical": 0, "High": 1, "Moderate": 2}
    alerts.sort(key=lambda a: (severity_rank.get(a.severity, 3), -a.unresolved_count, -a.recent_count))
    return alerts

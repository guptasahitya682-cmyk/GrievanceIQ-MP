"""Prevention Recommendation Engine: maps root-cause hypotheses to preventive actions."""

from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.models import RecommendationFeedback
from app.schemas import ClusterOut, RecommendationOut, RootCauseHypothesisOut


_INTERVENTION_TEMPLATES: Dict[str, Dict[str, str]] = {
    "Distribution Network Pressure & Valve Scheduling": {
        "intervention": (
            "Deploy pressure data loggers at tail-end zones, recalibrate morning booster valve timings, "
            "and mandate post-repair pipeline flushing before ticket closure."
        ),
        "outcome": "Stabilized morning supply pressure and fewer repeat closures within 30 days.",
        "kpi": ">= 45% reduction in repeat/reopened low-pressure complaints in affected zones over 4 weeks",
    },
    "Cross-Contamination & Leaking Valve Chambers": {
        "intervention": (
            "Conduct immediate pressure-drop leak detection along valve chambers, isolate cross-connections "
            "near sewer lines, and publish daily ward chlorine/turbidity checks."
        ),
        "outcome": "Eliminate sewage-water mixing incidents and restore safe potable water supply.",
        "kpi": "Zero new contamination complaints for 21 consecutive days & >= 95% tap chlorine compliance",
    },
    "Peak-Load Distribution Transformer (DTR) Overload": {
        "intervention": (
            "Perform evening peak-hour phase load balancing on overloaded DTRs, inspect LT feeder joints, "
            "and schedule capacity augmentation where load exceeds 85%."
        ),
        "outcome": "Prevent recurring evening transformer tripping and voltage drops below 190V.",
        "kpi": ">= 60% drop in evening outage/voltage complaints per feeder over 30 days",
    },
    "Meter-Reading Sync & Billing Master Configuration Error": {
        "intervention": (
            "Audit consumer billing master multiplying factors after meter swaps and enable automated "
            "exception flags whenever estimated bills repeat across 2 consecutive cycles."
        ),
        "outcome": "Accurate cycle billing without repeated citizen visits or re-opened disputes.",
        "kpi": ">= 70% reduction in repeat estimated-bill grievances within 2 billing cycles",
    },
    "Drainage Failure Causing Premature Road Patch Washout": {
        "intervention": (
            "Desilt roadside stormwater drains and culverts prior to hot-mix asphalt resurfacing; "
            "restrict cold-mix patching to temporary 72-hour emergency holds."
        ),
        "outcome": "Durable carriageway repairs that withstand rain and runoff.",
        "kpi": "Patch survival > 90 days and >= 50% reduction in reopened pothole tickets",
    },
    "Uncompacted Utility Trench Restoration": {
        "intervention": (
            "Enforce joint trench-restoration inspection sign-off and mechanical compaction checks "
            "before releasing road-cutting restoration clearance."
        ),
        "outcome": "Stop recurring trench subsidence along newly dug corridors.",
        "kpi": "< 2 repeat subsidence tickets per corridor over 60 days post-restoration",
    },
    "Digital Workflow Bottleneck & Opaque Rejection Codes": {
        "intervention": (
            "Add plain-language Hindi/English rejection reason codes, retry failed OTP/SMS gateways, "
            "and route >10-day Tehsil verification queues to escalation dashboards."
        ),
        "outcome": "Cut duplicate re-applications and speed up first-time-right certificate issuance.",
        "kpi": ">= 40% reduction in duplicate certificate grievances & improved SLA adherence",
    },
    "Route Schedule Irregularity & Superficial Ticket Closure": {
        "intervention": (
            "Require GPS route-completion verification for inner ward lanes and geo-tagged before/after "
            "clearance proof at secondary bin points before ticket closure."
        ),
        "outcome": "Consistent door-to-door collection in inner lanes and fewer reopened sanitation tickets.",
        "kpi": ">= 50% drop in repeat ward-level garbage complaints over 30 days",
    },
    "Feeder Timer Panel Fault Masquerading as Bulb Failures": {
        "intervention": (
            "Replace moisture-prone streetlight feeder timer relays and weatherproof pillar boxes "
            "instead of dispatching crews solely for individual lamp checks."
        ),
        "outcome": "Eliminate simultaneous multi-pole dark stretches after rain or humidity.",
        "kpi": ">= 65% reduction in corridor-wide streetlight outage complaints",
    },
}


def _derive_priority(hyp: RootCauseHypothesisOut, cluster: Optional[ClusterOut] = None) -> tuple[str, str]:
    unresolved = cluster.unresolved_count if cluster else None
    reopen_pct = round(100.0 * cluster.reopened_count / max(1, cluster.complaint_count), 1) if cluster else None
    extra = (
        f" ({unresolved} unresolved, {reopen_pct}% reopened)"
        if unresolved is not None and reopen_pct is not None
        else ""
    )

    if hyp.related_complaint_count >= 16 and hyp.confidence_level in ("High", "Moderate"):
        return (
            "Critical",
            f"High recurrence volume ({hyp.related_complaint_count} related complaints{extra}) with {hyp.confidence_level.lower()} "
            "evidence strength across affected zones.",
        )
    if hyp.related_complaint_count >= 12 or hyp.confidence_level == "High" or (unresolved is not None and unresolved >= 10):
        return (
            "High",
            f"Sustained recurring cluster ({hyp.related_complaint_count} complaints{extra}) requiring preventive workflow or infrastructure action.",
        )
    if hyp.related_complaint_count >= 6:
        return (
            "Medium",
            f"Moderate cluster size ({hyp.related_complaint_count} complaints{extra}); suitable for targeted departmental audit.",
        )
    return (
        "Low",
        f"Early/smaller pattern ({hyp.related_complaint_count} complaints{extra}); monitor and verify locally.",
    )


def build_recommendations(
    db: Session,
    dataset_id: int,
    hypotheses: List[RootCauseHypothesisOut],
    clusters: Optional[List[ClusterOut]] = None,
) -> List[RecommendationOut]:
    """Generate preventive recommendations merged with officer accept/reject/modify feedback."""
    feedback_rows = (
        db.query(RecommendationFeedback)
        .filter(RecommendationFeedback.dataset_id == dataset_id)
        .all()
    )
    fb_by_key = {row.cluster_key: row for row in feedback_rows}
    cluster_by_key = {c.cluster_key: c for c in (clusters or [])}

    recommendations: List[RecommendationOut] = []
    for hyp in hypotheses:
        cluster = cluster_by_key.get(hyp.cluster_key)
        template = _INTERVENTION_TEMPLATES.get(
            hyp.root_cause_category,
            {
                "intervention": (
                    f"Conduct root-cause audit of repeat closures in {hyp.department} ({hyp.service_category}) "
                    "and require supervisory sign-off with citizen confirmation before closing repeat tickets."
                ),
                "outcome": "Fewer premature closures and lower repeat complaint rate.",
                "kpi": ">= 30% reduction in reopened complaints over 30 days",
            },
        )
        zone_hint = (
            f" Priority target zones in {', '.join(hyp.affected_districts)}: "
            f"{', '.join(cluster.aggregated_locations[:2])}."
            if cluster and cluster.aggregated_locations
            else ""
        )
        priority, priority_explanation = _derive_priority(hyp, cluster)
        rec_id = f"REC-{hyp.cluster_key}"
        fb = fb_by_key.get(hyp.cluster_key)

        recommendations.append(
            RecommendationOut(
                recommendation_id=rec_id,
                cluster_key=hyp.cluster_key,
                recurring_problem=hyp.cluster_title,
                likely_root_cause=hyp.hypothesis_summary,
                suggested_intervention=f"{template['intervention']}{zone_hint}",
                responsible_department=hyp.department,
                affected_districts=hyp.affected_districts,
                priority=priority,
                priority_explanation=priority_explanation,
                expected_outcome=template["outcome"],
                measurable_success_indicator=template["kpi"],
                confidence_level=hyp.confidence_level,
                decision=fb.decision if fb else "pending",
                modified_intervention=fb.modified_intervention if fb else None,
                officer_notes=fb.officer_notes if fb else None,
                updated_by=fb.updated_by if fb else None,
                updated_at=fb.updated_at if fb else None,
            )
        )

    return recommendations

"""Intervention Impact Tracker: before/after complaint comparisons with non-causal safeguards."""

from datetime import datetime, timedelta, timezone
from typing import List, Optional

from app.models import Grievance, Intervention
from app.schemas import InterventionOut, TrendPoint


def _as_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def enrich_intervention_metrics(
    intervention: Intervention,
    grievances: List[Grievance],
) -> InterventionOut:
    """Compute recorded before/after complaint trends for an intervention without claiming causation."""
    base_start = _as_utc(intervention.baseline_start)
    base_end = _as_utc(intervention.baseline_end)
    eval_start = _as_utc(intervention.evaluation_start) or base_end
    eval_end = _as_utc(intervention.evaluation_end) or (eval_start + timedelta(days=30))

    matching = [
        g for g in grievances
        if g.department == intervention.department
        and g.district == intervention.district
        and (
            not intervention.service_category
            or intervention.service_category.lower() in g.service_category.lower()
            or g.service_category.lower() in intervention.service_category.lower()
        )
    ]

    before_items = [
        g for g in matching
        if base_start <= _as_utc(g.created_at) <= base_end
    ]
    after_items = [
        g for g in matching
        if eval_start < _as_utc(g.created_at) <= eval_end
    ]

    before_count = len(before_items)
    after_count = len(after_items)

    observed_change_pct: Optional[float] = None
    if before_count > 0:
        observed_change_pct = round(((after_count - before_count) / before_count) * 100.0, 1)

    # Build 4 evenly spaced buckets across [base_start .. eval_end] for visual trend clarity
    span_start = min(base_start, eval_start)
    span_end = max(base_end, eval_end)
    total_seconds = max(86400.0, (span_end - span_start).total_seconds())
    bucket_count = 6
    step = total_seconds / bucket_count

    trend_series: List[TrendPoint] = []
    for idx in range(bucket_count):
        b_start = span_start + timedelta(seconds=idx * step)
        b_end = span_start + timedelta(seconds=(idx + 1) * step)
        count = sum(
            1 for g in matching
            if b_start <= _as_utc(g.created_at) <= b_end
        )
        midpoint = b_start + timedelta(seconds=step / 2)
        if midpoint <= base_end:
            phase = "before"
        elif midpoint <= eval_start:
            phase = "during"
        else:
            phase = "after"

        trend_series.append(
            TrendPoint(
                period=f"{b_start.strftime('%d %b')}–{b_end.strftime('%d %b')}",
                count=count,
                phase=phase,
            )
        )

    comparison_note = (
        f"Recorded dataset counts for {intervention.department} in {intervention.district}: "
        f"{before_count} complaints in baseline window vs. {after_count} in follow-up window. "
        "Observed correlation does not establish causation without field verification and seasonal controls."
    )

    return InterventionOut(
        id=intervention.id,
        dataset_id=intervention.dataset_id,
        cluster_key=intervention.cluster_key,
        title=intervention.title,
        recurring_problem=intervention.recurring_problem,
        department=intervention.department,
        service_category=intervention.service_category,
        district=intervention.district,
        target_date=intervention.target_date,
        status=intervention.status,
        action_details=intervention.action_details,
        expected_outcome=intervention.expected_outcome,
        success_indicator=intervention.success_indicator,
        baseline_start=base_start,
        baseline_end=base_end,
        evaluation_start=eval_start,
        evaluation_end=eval_end,
        completion_notes=intervention.completion_notes,
        officer_feedback=intervention.officer_feedback,
        created_at=_as_utc(intervention.created_at),
        updated_at=_as_utc(intervention.updated_at),
        before_count=before_count,
        after_count=after_count,
        observed_change_pct=observed_change_pct,
        trend_series=trend_series,
        comparison_note=comparison_note,
    )

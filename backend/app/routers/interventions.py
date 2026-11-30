"""Prevention Recommendations & Intervention Impact Tracker API routes."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Dataset, Grievance, Intervention, RecommendationFeedback
from app.schemas import (
    InterventionCreateIn,
    InterventionUpdateIn,
    RecommendationDecisionIn,
)
from app.services.audit_service import record_audit_log
from app.services.intervention_service import enrich_intervention_metrics
from app.services.recommendation_engine import build_recommendations
from app.services.root_cause_engine import generate_root_cause_hypotheses
from app.services.similarity_engine import analyze_repeat_patterns
from app.services.synthetic_data import ensure_seed_data

router = APIRouter(prefix="/api", tags=["Prevention & Interventions"])


def _get_active_dataset(db: Session) -> Dataset:
    ds = db.query(Dataset).filter(Dataset.is_active.is_(True)).first()
    if not ds:
        ds = ensure_seed_data(db)
    return ds


@router.get("/recommendations")
def list_recommendations(
    department: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    ds = _get_active_dataset(db)
    rows = db.query(Grievance).filter(Grievance.dataset_id == ds.id).all()
    clusters, _ = analyze_repeat_patterns(
        rows,
        similarity_threshold=settings.similarity_threshold,
        department=department,
        district=district,
    )
    hypotheses = generate_root_cause_hypotheses(clusters)
    recs = build_recommendations(db, ds.id, hypotheses)
    return {
        "dataset_id": ds.id,
        "dataset_name": ds.name,
        "recommendations": recs,
        "available_departments": sorted({r.department for r in rows}),
        "available_districts": sorted({r.district for r in rows}),
    }


@router.post("/recommendations/{cluster_key}/decision")
def update_recommendation_decision(
    cluster_key: str,
    payload: RecommendationDecisionIn,
    db: Session = Depends(get_db),
):
    ds = _get_active_dataset(db)
    existing = (
        db.query(RecommendationFeedback)
        .filter(
            RecommendationFeedback.dataset_id == ds.id,
            RecommendationFeedback.cluster_key == cluster_key,
        )
        .first()
    )
    now = datetime.now(timezone.utc)

    if existing:
        existing.decision = payload.decision
        existing.modified_intervention = payload.modified_intervention
        existing.officer_notes = payload.officer_notes
        existing.updated_by = payload.officer_name
        existing.updated_at = now
        fb = existing
    else:
        fb = RecommendationFeedback(
            dataset_id=ds.id,
            cluster_key=cluster_key,
            recommendation_id=f"REC-{cluster_key}",
            decision=payload.decision,
            modified_intervention=payload.modified_intervention,
            officer_notes=payload.officer_notes,
            updated_by=payload.officer_name,
            updated_at=now,
        )
        db.add(fb)

    record_audit_log(
        db,
        dataset_id=ds.id,
        action_type="RECOMMENDATION_DECISION",
        entity_type="Recommendation",
        entity_id=f"REC-{cluster_key}",
        actor=payload.officer_name,
        summary=f"Officer marked recommendation REC-{cluster_key} as '{payload.decision}'.",
        details={
            "decision": payload.decision,
            "modified_intervention": payload.modified_intervention,
            "officer_notes": payload.officer_notes,
        },
    )
    db.commit()
    db.refresh(fb)
    return {
        "cluster_key": cluster_key,
        "decision": fb.decision,
        "modified_intervention": fb.modified_intervention,
        "officer_notes": fb.officer_notes,
        "updated_by": fb.updated_by,
        "updated_at": fb.updated_at,
    }


@router.get("/interventions")
def list_interventions(
    department: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    ds = _get_active_dataset(db)
    grievances = db.query(Grievance).filter(Grievance.dataset_id == ds.id).all()
    q = db.query(Intervention).filter(Intervention.dataset_id == ds.id)
    if department:
        q = q.filter(Intervention.department == department)
    if district:
        q = q.filter(Intervention.district == district)

    records = q.order_by(Intervention.created_at.desc()).all()
    enriched = [enrich_intervention_metrics(item, grievances) for item in records]
    return {
        "dataset_id": ds.id,
        "dataset_name": ds.name,
        "methodology_note": (
            "Before-and-after metrics compare recorded complaints in the baseline vs. follow-up window "
            "for the selected department and district. Observed reductions indicate correlation, not proven causation."
        ),
        "interventions": enriched,
        "available_departments": sorted({g.department for g in grievances}),
        "available_districts": sorted({g.district for g in grievances}),
    }


@router.post("/interventions", status_code=201)
def create_intervention(payload: InterventionCreateIn, db: Session = Depends(get_db)):
    ds = _get_active_dataset(db)
    if payload.baseline_end < payload.baseline_start:
        raise HTTPException(status_code=400, detail="baseline_end must be on or after baseline_start.")
    if payload.evaluation_start and payload.evaluation_end and payload.evaluation_end < payload.evaluation_start:
        raise HTTPException(status_code=400, detail="evaluation_end must be on or after evaluation_start.")

    entry = Intervention(
        dataset_id=ds.id,
        cluster_key=payload.cluster_key,
        title=payload.title.strip(),
        recurring_problem=payload.recurring_problem.strip(),
        department=payload.department.strip(),
        service_category=payload.service_category.strip(),
        district=payload.district.strip(),
        target_date=payload.target_date.strip(),
        status=payload.status,
        action_details=payload.action_details.strip(),
        expected_outcome=payload.expected_outcome.strip(),
        success_indicator=payload.success_indicator.strip(),
        baseline_start=payload.baseline_start,
        baseline_end=payload.baseline_end,
        evaluation_start=payload.evaluation_start,
        evaluation_end=payload.evaluation_end,
    )
    db.add(entry)
    db.flush()

    record_audit_log(
        db,
        dataset_id=ds.id,
        action_type="INTERVENTION_CREATED",
        entity_type="Intervention",
        entity_id=str(entry.id),
        actor=payload.officer_name,
        summary=f"Created preventive intervention '{entry.title}' for {entry.department} ({entry.district}).",
        details={"status": entry.status, "target_date": entry.target_date},
    )
    db.commit()
    db.refresh(entry)

    grievances = db.query(Grievance).filter(Grievance.dataset_id == ds.id).all()
    return enrich_intervention_metrics(entry, grievances)


@router.patch("/interventions/{intervention_id}")
def update_intervention(
    intervention_id: int,
    payload: InterventionUpdateIn,
    db: Session = Depends(get_db),
):
    ds = _get_active_dataset(db)
    entry = (
        db.query(Intervention)
        .filter(Intervention.id == intervention_id, Intervention.dataset_id == ds.id)
        .first()
    )
    if not entry:
        raise HTTPException(status_code=404, detail="Intervention not found in active dataset.")

    if payload.status is not None:
        entry.status = payload.status
    if payload.department is not None:
        entry.department = payload.department.strip()
    if payload.target_date is not None:
        entry.target_date = payload.target_date.strip()
    if payload.completion_notes is not None:
        entry.completion_notes = payload.completion_notes.strip()
    if payload.officer_feedback is not None:
        entry.officer_feedback = payload.officer_feedback.strip()
    if payload.evaluation_start is not None:
        entry.evaluation_start = payload.evaluation_start
    if payload.evaluation_end is not None:
        entry.evaluation_end = payload.evaluation_end
    entry.updated_at = datetime.now(timezone.utc)

    record_audit_log(
        db,
        dataset_id=ds.id,
        action_type="INTERVENTION_UPDATED",
        entity_type="Intervention",
        entity_id=str(entry.id),
        actor=payload.officer_name,
        summary=f"Updated intervention #{entry.id} status to '{entry.status}'.",
        details={"status": entry.status, "completion_notes": entry.completion_notes},
    )
    db.commit()
    db.refresh(entry)

    grievances = db.query(Grievance).filter(Grievance.dataset_id == ds.id).all()
    return enrich_intervention_metrics(entry, grievances)

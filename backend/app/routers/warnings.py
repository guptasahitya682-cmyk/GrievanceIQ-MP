"""Early Warning Centre & Methodology Audit Log API routes."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import AlertFeedback, AuditLog, Dataset, Grievance
from app.schemas import AlertFeedbackIn, AuditLogOut
from app.services.audit_service import record_audit_log
from app.services.similarity_engine import analyze_repeat_patterns
from app.services.synthetic_data import ensure_seed_data
from app.services.warning_engine import generate_early_warnings

router = APIRouter(prefix="/api", tags=["Early Warnings & Audit"])


def _get_active_dataset(db: Session) -> Dataset:
    ds = db.query(Dataset).filter(Dataset.is_active.is_(True)).first()
    if not ds:
        ds = ensure_seed_data(db)
    return ds


@router.get("/warnings")
def list_early_warnings(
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
    filtered_rows = [
        r for r in rows
        if (not department or r.department == department)
        and (not district or r.district == district)
    ]
    alerts = generate_early_warnings(db, ds.id, filtered_rows, clusters)
    return {
        "dataset_id": ds.id,
        "dataset_name": ds.name,
        "alerts": alerts,
        "available_departments": sorted({r.department for r in rows}),
        "available_districts": sorted({r.district for r in rows}),
    }


@router.post("/warnings/{alert_key}/feedback")
def update_warning_feedback(
    alert_key: str,
    payload: AlertFeedbackIn,
    db: Session = Depends(get_db),
):
    ds = _get_active_dataset(db)
    existing = (
        db.query(AlertFeedback)
        .filter(AlertFeedback.dataset_id == ds.id, AlertFeedback.alert_key == alert_key)
        .first()
    )
    now = datetime.now(timezone.utc)

    if existing:
        existing.status = payload.status
        existing.officer_feedback = payload.officer_feedback
        existing.updated_by = payload.officer_name
        existing.updated_at = now
        fb = existing
    else:
        fb = AlertFeedback(
            dataset_id=ds.id,
            alert_key=alert_key,
            status=payload.status,
            officer_feedback=payload.officer_feedback,
            updated_by=payload.officer_name,
            updated_at=now,
        )
        db.add(fb)

    record_audit_log(
        db,
        dataset_id=ds.id,
        action_type="WARNING_FEEDBACK",
        entity_type="EarlyWarningAlert",
        entity_id=alert_key,
        actor=payload.officer_name,
        summary=f"Officer marked early warning {alert_key} as '{payload.status}'.",
        details={"status": payload.status, "officer_feedback": payload.officer_feedback},
    )
    db.commit()
    db.refresh(fb)
    return {
        "alert_key": alert_key,
        "status": fb.status,
        "officer_feedback": fb.officer_feedback,
        "updated_by": fb.updated_by,
        "updated_at": fb.updated_at,
    }


@router.get("/audit-logs")
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=300),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit).all()
    return {
        "logs": [AuditLogOut.model_validate(item) for item in logs],
    }

"""Dataset Management API routes: list, upload CSV, validate, filter, export, and reset demo."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import PlainTextResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Dataset, Grievance
from app.schemas import DatasetOut, GrievanceOut
from app.services.audit_service import record_audit_log
from app.services.csv_service import CSVValidationError, export_grievances_csv, parse_and_validate_csv
from app.services.synthetic_data import ensure_seed_data, generate_synthetic_records

router = APIRouter(prefix="/api/datasets", tags=["Datasets"])


def _to_dataset_out(ds: Dataset, disclaimer: str) -> DatasetOut:
    return DatasetOut(
        id=ds.id,
        name=ds.name,
        description=ds.description,
        source_type=ds.source_type,
        is_active=ds.is_active,
        row_count=ds.row_count,
        created_at=ds.created_at,
        synthetic_disclaimer=disclaimer,
    )


@router.get("")
def list_datasets(db: Session = Depends(get_db)):
    settings = get_settings()
    if not db.query(Dataset).filter(Dataset.is_active.is_(True)).first():
        ensure_seed_data(db)
    datasets = db.query(Dataset).order_by(Dataset.created_at.desc()).all()
    return [_to_dataset_out(ds, settings.synthetic_label) for ds in datasets]


@router.post("/upload")
async def upload_csv_dataset(
    file: UploadFile = File(...),
    dataset_name: str = Form(default="Uploaded MP Grievance CSV"),
    description: str = Form(default="User-uploaded anonymized grievance dataset"),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    filename = (file.filename or "").lower()
    if not filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are accepted.")

    raw_bytes = await file.read(settings.max_csv_size_bytes + 1)
    if len(raw_bytes) > settings.max_csv_size_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"CSV file exceeds maximum size limit of {settings.max_csv_size_bytes // (1024 * 1024)} MB.",
        )

    try:
        records, total_redactions = parse_and_validate_csv(
            raw_bytes,
            max_bytes=settings.max_csv_size_bytes,
            max_rows=settings.max_csv_rows,
        )
    except CSVValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # Deactivate existing datasets and activate newly uploaded one
    db.query(Dataset).update({Dataset.is_active: False})

    safe_name = dataset_name.strip()[:150] or "Uploaded Grievance Dataset"
    safe_desc = description.strip()[:480]
    new_ds = Dataset(
        name=safe_name,
        description=safe_desc,
        source_type="csv_upload",
        is_active=True,
        row_count=len(records),
    )
    db.add(new_ds)
    db.flush()

    for rec in records:
        db.add(Grievance(dataset_id=new_ds.id, **rec))

    record_audit_log(
        db,
        dataset_id=new_ds.id,
        action_type="CSV_DATASET_UPLOADED",
        entity_type="Dataset",
        entity_id=str(new_ds.id),
        actor="Department Officer",
        summary=f"Uploaded CSV dataset '{safe_name}' with {len(records)} rows ({total_redactions} PII items redacted).",
        details={"row_count": len(records), "pii_redacted_count": total_redactions},
    )
    db.commit()
    db.refresh(new_ds)

    return {
        "dataset": _to_dataset_out(new_ds, settings.synthetic_label),
        "pii_redacted_count": total_redactions,
        "message": f"Uploaded {len(records)} records successfully ({total_redactions} PII tokens redacted).",
    }


@router.post("/{dataset_id}/activate")
def activate_dataset(dataset_id: int, db: Session = Depends(get_db)):
    settings = get_settings()
    target = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    db.query(Dataset).update({Dataset.is_active: False})
    target.is_active = True

    record_audit_log(
        db,
        dataset_id=target.id,
        action_type="DATASET_ACTIVATED",
        entity_type="Dataset",
        entity_id=str(target.id),
        actor="Department Officer",
        summary=f"Switched active analytics dataset to '{target.name}' ({target.row_count} rows).",
    )
    db.commit()
    db.refresh(target)
    return _to_dataset_out(target, settings.synthetic_label)


@router.post("/reset-demo")
def reset_to_demo_dataset(db: Session = Depends(get_db)):
    settings = get_settings()
    demo = db.query(Dataset).filter(Dataset.source_type == "synthetic_demo").first()
    if not demo:
        demo = ensure_seed_data(db)
    else:
        db.query(Dataset).update({Dataset.is_active: False})
        demo.is_active = True
        if demo.row_count == 0:
            for rec in generate_synthetic_records():
                db.add(Grievance(dataset_id=demo.id, **rec))
            demo.row_count = db.query(Grievance).filter(Grievance.dataset_id == demo.id).count()

        record_audit_log(
            db,
            dataset_id=demo.id,
            action_type="DEMO_DATASET_ACTIVATED",
            entity_type="Dataset",
            entity_id=str(demo.id),
            actor="Department Officer",
            summary=f"Restored active dataset to SYNTHETIC DEMO DATA '{demo.name}'.",
        )
        db.commit()
        db.refresh(demo)

    return _to_dataset_out(demo, settings.synthetic_label)


def _query_filtered_grievances(
    db: Session,
    dataset_id: int,
    *,
    department: Optional[str],
    district: Optional[str],
    status: Optional[str],
    language: Optional[str],
    repeat_only: bool,
    date_from: Optional[str],
    date_to: Optional[str],
    search: Optional[str],
):
    q = db.query(Grievance).filter(Grievance.dataset_id == dataset_id)
    if department:
        q = q.filter(Grievance.department == department)
    if district:
        q = q.filter(Grievance.district == district)
    if status:
        q = q.filter(Grievance.status == status)
    if language:
        q = q.filter(Grievance.language == language)
    if repeat_only:
        q = q.filter(Grievance.repeat_indicator.is_(True))
    if date_from:
        try:
            start_dt = datetime.fromisoformat(date_from).replace(tzinfo=timezone.utc)
            q = q.filter(Grievance.created_at >= start_dt)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid date_from format.") from exc
    if date_to:
        try:
            end_dt = datetime.fromisoformat(date_to).replace(hour=23, minute=59, second=59, tzinfo=timezone.utc)
            q = q.filter(Grievance.created_at <= end_dt)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid date_to format.") from exc
    if search and search.strip():
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Grievance.complaint_id.ilike(term),
                Grievance.complaint_text.ilike(term),
                Grievance.service_category.ilike(term),
                Grievance.aggregated_location.ilike(term),
            )
        )
    return q


@router.get("/grievances")
def get_grievances(
    department: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    language: Optional[str] = Query(default=None),
    repeat_only: bool = Query(default=False),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    ds = db.query(Dataset).filter(Dataset.is_active.is_(True)).first()
    if not ds:
        ds = ensure_seed_data(db)

    q = _query_filtered_grievances(
        db,
        ds.id,
        department=department,
        district=district,
        status=status,
        language=language,
        repeat_only=repeat_only,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )
    total = q.count()
    items = q.order_by(Grievance.created_at.desc()).offset(offset).limit(limit).all()

    all_ds_rows = db.query(Grievance.department, Grievance.district).filter(Grievance.dataset_id == ds.id).all()
    return {
        "dataset_id": ds.id,
        "dataset_name": ds.name,
        "total": total,
        "items": [GrievanceOut.model_validate(item) for item in items],
        "available_departments": sorted({r[0] for r in all_ds_rows}),
        "available_districts": sorted({r[1] for r in all_ds_rows}),
    }


@router.get("/export-csv")
def export_filtered_csv(
    department: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    language: Optional[str] = Query(default=None),
    repeat_only: bool = Query(default=False),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    ds = db.query(Dataset).filter(Dataset.is_active.is_(True)).first()
    if not ds:
        ds = ensure_seed_data(db)

    rows = (
        _query_filtered_grievances(
            db,
            ds.id,
            department=department,
            district=district,
            status=status,
            language=language,
            repeat_only=repeat_only,
            date_from=date_from,
            date_to=date_to,
            search=search,
        )
        .order_by(Grievance.created_at.desc())
        .all()
    )
    csv_body = export_grievances_csv(rows)
    return PlainTextResponse(
        content=csv_body,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="grievanceiq_mp_export.csv"'},
    )

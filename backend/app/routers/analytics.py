"""Analytics API routes: Dashboard, Repeat Pattern Radar, Root Cause Explorer, Geography, and Reports."""

from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Dataset, Grievance, Intervention
from app.services.csv_service import build_analytical_report_markdown
from app.services.geo_engine import build_geographic_summary
from app.services.recommendation_engine import build_recommendations
from app.services.root_cause_engine import generate_root_cause_hypotheses
from app.services.similarity_engine import analyze_repeat_patterns
from app.services.synthetic_data import ensure_seed_data
from app.services.warning_engine import generate_early_warnings

router = APIRouter(prefix="/api", tags=["Analytics"])


def _get_active_dataset(db: Session) -> Dataset:
    ds = db.query(Dataset).filter(Dataset.is_active.is_(True)).first()
    if not ds:
        ds = ensure_seed_data(db)
    return ds


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _filter_grievances(
    grievances: List[Grievance],
    *,
    department: Optional[str] = None,
    district: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> List[Grievance]:
    results = grievances
    if department:
        results = [g for g in results if g.department == department]
    if district:
        results = [g for g in results if g.district == district]
    if date_from:
        try:
            start_dt = datetime.fromisoformat(date_from).replace(tzinfo=timezone.utc)
            results = [g for g in results if _as_utc(g.created_at) >= start_dt]
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid date_from format; expected YYYY-MM-DD.") from exc
    if date_to:
        try:
            end_dt = datetime.fromisoformat(date_to).replace(hour=23, minute=59, second=59, tzinfo=timezone.utc)
            results = [g for g in results if _as_utc(g.created_at) <= end_dt]
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid date_to format; expected YYYY-MM-DD.") from exc
    return results


@router.get("/dashboard")
def get_executive_dashboard(
    department: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    ds = _get_active_dataset(db)
    all_rows = db.query(Grievance).filter(Grievance.dataset_id == ds.id).order_by(Grievance.created_at.asc()).all()
    filtered = _filter_grievances(all_rows, department=department, district=district, date_from=date_from, date_to=date_to)

    clusters, near_dups = analyze_repeat_patterns(filtered, similarity_threshold=settings.similarity_threshold)
    hypotheses = generate_root_cause_hypotheses(clusters)
    warnings = generate_early_warnings(db, ds.id, filtered, clusters)
    interventions_count = db.query(Intervention).filter(Intervention.dataset_id == ds.id).count()

    total = len(filtered)
    repeat_cnt = sum(1 for g in filtered if g.repeat_indicator)
    reopened_cnt = sum(1 for g in filtered if g.reopened)
    unresolved_cnt = sum(1 for g in filtered if g.status in ("Open", "In Progress", "Reopened"))

    # Weekly trend buckets
    weekly_map = defaultdict(lambda: {"total": 0, "repeat": 0, "reopened": 0})
    for g in filtered:
        dt = _as_utc(g.created_at)
        week_label = dt.strftime("%Y-W%W")
        weekly_map[week_label]["total"] += 1
        if g.repeat_indicator:
            weekly_map[week_label]["repeat"] += 1
        if g.reopened:
            weekly_map[week_label]["reopened"] += 1

    trend_data = [
        {"week": wk, **vals} for wk, vals in sorted(weekly_map.items())
    ]

    # Department breakdown
    dept_map = defaultdict(lambda: {"total": 0, "repeat": 0, "reopened": 0, "unresolved": 0})
    for g in filtered:
        dept_map[g.department]["total"] += 1
        if g.repeat_indicator:
            dept_map[g.department]["repeat"] += 1
        if g.reopened:
            dept_map[g.department]["reopened"] += 1
        if g.status in ("Open", "In Progress", "Reopened"):
            dept_map[g.department]["unresolved"] += 1

    department_breakdown = [
        {
            "department": dept,
            **vals,
            "repeat_rate_pct": round((vals["repeat"] / max(1, vals["total"])) * 100.0, 1),
        }
        for dept, vals in sorted(dept_map.items(), key=lambda kv: kv[1]["total"], reverse=True)
    ]

    # Language & status distribution
    lang_counts = Counter(g.language for g in filtered)
    status_counts = Counter(g.status for g in filtered)

    return {
        "dataset": {
            "id": ds.id,
            "name": ds.name,
            "source_type": ds.source_type,
            "row_count": ds.row_count,
            "synthetic_disclaimer": settings.synthetic_label,
        },
        "filters_available": {
            "departments": sorted({g.department for g in all_rows}),
            "districts": sorted({g.district for g in all_rows}),
        },
        "kpis": {
            "total_complaints": total,
            "repeat_complaints": repeat_cnt,
            "repeat_rate_pct": round((repeat_cnt / max(1, total)) * 100.0, 1),
            "reopened_complaints": reopened_cnt,
            "reopen_rate_pct": round((reopened_cnt / max(1, total)) * 100.0, 1),
            "unresolved_complaints": unresolved_cnt,
            "recurring_clusters": len(clusters),
            "near_duplicate_pairs": len(near_dups),
            "active_warnings": sum(1 for w in warnings if w.status == "active"),
            "interventions_tracked": interventions_count,
        },
        "weekly_trend": trend_data,
        "department_breakdown": department_breakdown,
        "language_distribution": [{"language": k, "count": v} for k, v in lang_counts.items()],
        "status_distribution": [{"status": k, "count": v} for k, v in status_counts.items()],
        "top_clusters": clusters[:5],
        "top_hypotheses": hypotheses[:3],
        "top_warnings": warnings[:4],
    }


@router.get("/radar")
def get_repeat_pattern_radar(
    department: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    similarity_threshold: float = Query(default=0.32, ge=0.15, le=0.85),
    min_cluster_size: int = Query(default=3, ge=2, le=20),
    db: Session = Depends(get_db),
):
    ds = _get_active_dataset(db)
    rows = db.query(Grievance).filter(Grievance.dataset_id == ds.id).all()
    clusters, near_dups = analyze_repeat_patterns(
        rows,
        similarity_threshold=similarity_threshold,
        min_cluster_size=min_cluster_size,
        department=department,
        district=district,
    )
    return {
        "dataset_id": ds.id,
        "dataset_name": ds.name,
        "similarity_threshold": similarity_threshold,
        "cluster_count": len(clusters),
        "clusters": clusters,
        "near_duplicate_pairs": near_dups,
        "available_departments": sorted({r.department for r in rows}),
        "available_districts": sorted({r.district for r in rows}),
    }


@router.get("/root-causes")
def get_root_cause_explorer(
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
    return {
        "dataset_id": ds.id,
        "dataset_name": ds.name,
        "governance_notice": (
            "All root causes below are analytical hypotheses generated from text clustering and repeat patterns. "
            "They are not verified facts and require officer/field inspection."
        ),
        "hypotheses": hypotheses,
        "available_departments": sorted({r.department for r in rows}),
        "available_districts": sorted({r.district for r in rows}),
    }


@router.get("/geography")
def get_geographic_intelligence(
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
    districts = build_geographic_summary(rows, clusters, department=department, district=district)
    return {
        "dataset_id": ds.id,
        "dataset_name": ds.name,
        "privacy_notice": "Geographic view is strictly aggregated by district and ward/zone. No personal addresses or GPS coordinates are stored.",
        "districts": districts,
        "available_departments": sorted({r.department for r in rows}),
        "available_districts": sorted({r.district for r in rows}),
    }


@router.get("/reports/summary")
def get_reports_summary(
    department: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    ds = _get_active_dataset(db)
    all_rows = db.query(Grievance).filter(Grievance.dataset_id == ds.id).all()
    rows = _filter_grievances(all_rows, department=department, district=district)
    clusters, _ = analyze_repeat_patterns(rows, similarity_threshold=settings.similarity_threshold)
    hypotheses = generate_root_cause_hypotheses(clusters)
    districts = build_geographic_summary(rows, clusters)
    recommendations = build_recommendations(db, ds.id, hypotheses)
    warnings = generate_early_warnings(db, ds.id, rows, clusters)

    unresolved_cnt = sum(1 for r in rows if r.status in ("Open", "In Progress", "Reopened"))
    markdown = build_analytical_report_markdown(
        dataset_name=ds.name,
        total_count=len(rows),
        repeat_count=sum(1 for r in rows if r.repeat_indicator),
        reopened_count=sum(1 for r in rows if r.reopened),
        unresolved_count=unresolved_cnt,
        clusters=clusters,
        hypotheses=hypotheses,
        districts=districts,
        recommendations=recommendations,
        warnings=warnings,
    )
    return {
        "dataset_name": ds.name,
        "synthetic_disclaimer": settings.synthetic_label,
        "available_departments": sorted({r.department for r in all_rows}),
        "available_districts": sorted({r.district for r in all_rows}),
        "metrics": {
            "total_records": len(rows),
            "repeat_complaints": sum(1 for r in rows if r.repeat_indicator),
            "reopened_complaints": sum(1 for r in rows if r.reopened),
            "unresolved_complaints": unresolved_cnt,
            "clusters_detected": len(clusters),
            "hypotheses_generated": len(hypotheses),
            "recommendations_count": len(recommendations),
            "warnings_count": len(warnings),
        },
        "district_summary": districts,
        "markdown_preview": markdown,
    }


@router.get("/reports/download")
def download_analytical_report(
    department: Optional[str] = Query(default=None),
    district: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    summary = get_reports_summary(department=department, district=district, db=db)
    return PlainTextResponse(
        content=summary["markdown_preview"],
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="grievanceiq_mp_analytical_report.md"'},
    )

"""Shared backend utilities for timezone normalization, date filtering, and active dataset lookup."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Dataset
from app.services.synthetic_data import ensure_seed_data


def as_utc(dt: Optional[datetime]) -> Optional[datetime]:
    """Normalize naive or offset-aware datetimes to UTC."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def parse_iso_date_bound(raw: str, *, end_of_day: bool = False, field_name: str = "date") -> datetime:
    """Parse YYYY-MM-DD or ISO-8601 date strings into a UTC datetime with safe 400 validation."""
    try:
        dt = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid {field_name} format; expected YYYY-MM-DD.",
        ) from exc

    dt_utc = as_utc(dt)
    if end_of_day and len(raw.strip()) <= 10:
        dt_utc = dt_utc.replace(hour=23, minute=59, second=59, microsecond=999999)
    return dt_utc


def get_active_dataset(db: Session) -> Dataset:
    """Return the active dataset, auto-seeding the synthetic demo corpus if none is active."""
    ds = db.query(Dataset).filter(Dataset.is_active.is_(True)).first()
    if not ds:
        ds = ensure_seed_data(db)
    return ds

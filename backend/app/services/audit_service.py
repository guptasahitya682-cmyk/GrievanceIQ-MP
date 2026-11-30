"""Audit logging service for governance and officer action accountability."""

import json
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.models import AuditLog
from app.services.text_normalizer import sanitize_for_log


def record_audit_log(
    db: Session,
    *,
    dataset_id: Optional[int],
    action_type: str,
    entity_type: str,
    entity_id: str,
    actor: str,
    summary: str,
    details: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    """Persist a sanitized audit record without sensitive PII."""
    safe_actor = sanitize_for_log(actor or "Department Officer", max_len=80)
    safe_summary = sanitize_for_log(summary, max_len=380)
    safe_details = {}
    if details:
        for k, v in details.items():
            if isinstance(v, str):
                safe_details[k] = sanitize_for_log(v, max_len=240)
            else:
                safe_details[k] = v

    entry = AuditLog(
        dataset_id=dataset_id,
        action_type=action_type,
        entity_type=entity_type,
        entity_id=str(entity_id),
        actor=safe_actor,
        summary=safe_summary,
        details_json=json.dumps(safe_details, ensure_ascii=False),
    )
    db.add(entry)
    db.flush()
    return entry

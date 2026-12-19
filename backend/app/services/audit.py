"""
Module: app.services.audit
Purpose: Append events to the audit trail.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import AuditEvent


def write_audit(
    db: Session,
    *,
    action: str,
    submission_id: str | None = None,
    detail: str | None = None,
    actor: str = "system",
) -> AuditEvent:
    event = AuditEvent(submission_id=submission_id, action=action, detail=detail, actor=actor)
    db.add(event)
    db.commit()
    return event

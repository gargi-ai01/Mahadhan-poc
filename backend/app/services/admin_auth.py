"""
Module: app.services.admin_auth
Purpose: Admin sign-in with a per-client failure limit, recorded in the audit trail.
"""
from __future__ import annotations

import logging
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.clock import utcnow
from app.core.config import Settings
from app.core.errors import AuthError, RateLimitError
from app.core.security import issue_session_token, verify_admin_password
from app.models import AuditEvent
from app.services.audit import write_audit

logger = logging.getLogger(__name__)

LOGIN_FAILED = "ADMIN_LOGIN_FAILED"
LOGIN_OK = "ADMIN_LOGIN"


def _recent_failures(db: Session, client_key: str, settings: Settings) -> int:
    since = utcnow() - timedelta(minutes=settings.admin_login_window_minutes)
    return (
        db.query(AuditEvent)
        .filter(
            AuditEvent.action == LOGIN_FAILED,
            AuditEvent.detail == client_key,
            AuditEvent.created_at > since,
        )
        .count()
    )


def login(db: Session, password: str, *, client_key: str, settings: Settings) -> str:
    """Return a session token, or raise. `client_key` identifies the caller (its IP).
    shortcut: keyed by the direct peer IP; behind a proxy every admin shares one
    key, so read the forwarded client IP from a trusted proxy before deploying."""
    detail = f"ip={client_key}"
    if _recent_failures(db, detail, settings) >= settings.admin_login_max_failures:
        logger.warning("Admin login locked for %s", detail)
        raise RateLimitError("Too many failed sign-ins. Try again in a few minutes.")
    if not verify_admin_password(password, settings):
        write_audit(db, action=LOGIN_FAILED, detail=detail, actor="anonymous")
        raise AuthError("Incorrect password.")
    write_audit(db, action=LOGIN_OK, detail=detail, actor="admin")
    return issue_session_token(settings)

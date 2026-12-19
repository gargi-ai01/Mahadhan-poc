"""
Module: app.core.security
Purpose: Admin password check, signed session tokens, and safe redirect targets.
"""
from __future__ import annotations

import hmac
import time
from hashlib import sha256
from urllib.parse import urlsplit

from starlette.responses import Response

from app.core.config import Settings

ADMIN_COOKIE = "mahadhan_admin"
DEFAULT_ADMIN_PATH = "/admin"


def _sign(value: str, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), value.encode("utf-8"), sha256).hexdigest()


def verify_admin_password(password: str, settings: Settings) -> bool:
    return hmac.compare_digest(
        password.encode("utf-8"), settings.admin_password.encode("utf-8")
    )


def issue_session_token(settings: Settings) -> str:
    issued_at = str(int(time.time()))
    return f"{issued_at}.{_sign(issued_at, settings.admin_session_secret)}"


def is_valid_session_token(token: str | None, settings: Settings) -> bool:
    if not token:
        return False
    issued_at, _, signature = token.partition(".")
    if not issued_at.isdigit() or not signature:
        return False
    if not hmac.compare_digest(signature, _sign(issued_at, settings.admin_session_secret)):
        return False
    age_seconds = int(time.time()) - int(issued_at)
    return 0 <= age_seconds < settings.admin_session_hours * 3600


def set_admin_cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        ADMIN_COOKIE,
        token,
        httponly=True,
        samesite="lax",
        secure=settings.is_production,
        path="/",
        max_age=settings.admin_session_hours * 3600,
    )


def clear_admin_cookie(response: Response) -> None:
    response.delete_cookie(ADMIN_COOKIE, path="/")


def safe_admin_path(candidate: str | None) -> str:
    """Return a same-site admin path, or the dashboard. Blocks open redirects
    such as ``//evil.com``, ``/\\evil.com`` and absolute URLs."""
    if not candidate or "\\" in candidate:
        return DEFAULT_ADMIN_PATH
    parts = urlsplit(candidate)
    if parts.scheme or parts.netloc or not parts.path.startswith(DEFAULT_ADMIN_PATH):
        return DEFAULT_ADMIN_PATH
    if parts.path.startswith("//"):
        return DEFAULT_ADMIN_PATH
    return parts.path

import hmac
import time
from hashlib import sha256

from fastapi import Request, Response

from app.config import get_settings

COOKIE = "mahadhan_admin"
SESSION_MAX_AGE_MS = 60 * 60 * 12 * 1000


def _sign(value: str) -> str:
    secret = get_settings().admin_session_secret.encode("utf-8")
    return hmac.new(secret, value.encode("utf-8"), sha256).hexdigest()


def verify_admin_password(password: str) -> bool:
    expected = get_settings().admin_password.encode("utf-8")
    provided = password.encode("utf-8")
    if len(provided) != len(expected):
        return False
    return hmac.compare_digest(provided, expected)


def create_admin_session(response: Response) -> None:
    issued_at = str(int(time.time() * 1000))
    token = f"{issued_at}.{_sign(issued_at)}"
    settings = get_settings()
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        samesite="lax",
        secure=settings.is_production,
        path="/",
        max_age=60 * 60 * 12,
    )


def clear_admin_session(response: Response) -> None:
    response.delete_cookie(COOKIE, path="/")


def is_admin_authenticated(request: Request) -> bool:
    raw = request.cookies.get(COOKIE)
    if not raw:
        return False
    parts = raw.split(".", 1)
    if len(parts) != 2:
        return False
    issued_at, signature = parts
    if not issued_at or not signature:
        return False
    expected = _sign(issued_at)
    if not hmac.compare_digest(signature, expected):
        return False
    try:
        age_ms = int(time.time() * 1000) - int(issued_at)
    except ValueError:
        return False
    return 0 <= age_ms < SESSION_MAX_AGE_MS

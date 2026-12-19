"""
Module: app.api.deps
Purpose: Injected dependencies: settings, database session, clients, admin guards.
"""
from __future__ import annotations

from fastapi import Depends, Request

from app.clients.gemini import GeminiClient
from app.clients.mahadhan import MahadhanClient
from app.clients.sms import SmsClient
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import AuthError, LoginRequired
from app.core.security import ADMIN_COOKIE, is_valid_session_token
from app.services.claims import ClaimDependencies

__all__ = [
    "get_claim_dependencies",
    "get_db",
    "get_gemini_client",
    "get_mahadhan_client",
    "get_settings",
    "get_sms_client",
    "require_admin_api",
    "require_admin_page",
]


def get_sms_client(settings: Settings = Depends(get_settings)) -> SmsClient:
    return SmsClient(settings)


def get_gemini_client(settings: Settings = Depends(get_settings)) -> GeminiClient | None:
    """None means no API key: the stub reader is used."""
    return GeminiClient(settings) if settings.gemini_api_key else None


def get_mahadhan_client(settings: Settings = Depends(get_settings)) -> MahadhanClient:
    return MahadhanClient(settings)


def get_claim_dependencies(
    settings: Settings = Depends(get_settings),
    sms: SmsClient = Depends(get_sms_client),
    gemini: GeminiClient | None = Depends(get_gemini_client),
    mahadhan: MahadhanClient = Depends(get_mahadhan_client),
) -> ClaimDependencies:
    return ClaimDependencies(settings=settings, sms=sms, gemini=gemini, mahadhan=mahadhan)


def _is_admin(request: Request, settings: Settings) -> bool:
    return is_valid_session_token(request.cookies.get(ADMIN_COOKIE), settings)


def require_admin_api(request: Request, settings: Settings = Depends(get_settings)) -> None:
    if not _is_admin(request, settings):
        raise AuthError()


def require_admin_page(request: Request, settings: Settings = Depends(get_settings)) -> None:
    if not _is_admin(request, settings):
        raise LoginRequired(request.url.path)


def client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"

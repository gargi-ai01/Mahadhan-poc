"""
Module: app.clients.sms
Purpose: Send OTP SMS through a generic HTTP provider, or do nothing in dev mode.
"""
from __future__ import annotations

import logging
import time

import httpx

from app.core.config import Settings
from app.core.errors import UpstreamError

logger = logging.getLogger(__name__)

_TIMEOUT_SECONDS = 15.0


class SmsClient:
    def __init__(self, settings: Settings) -> None:
        self._dev_mode = settings.otp_dev_mode
        self._url = settings.sms_provider_url
        self._token = settings.sms_provider_token

    def send_otp(self, *, mobile: str, code: str) -> str:
        """Send the code and return the provider reference."""
        if self._dev_mode:
            return "dev-local"
        if not self._url:
            raise UpstreamError(
                "Could not send the OTP right now.", code="otp_send_failed", detail="SMS_PROVIDER_URL is not configured"
            )

        headers = {"Content-Type": "application/json"}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        payload = {
            "mobile": mobile,
            "code": code,
            "message": f"Your Mahadhan verification code is {code}. Valid for 10 minutes.",
        }
        try:
            response = httpx.post(self._url, headers=headers, json=payload, timeout=_TIMEOUT_SECONDS)
        except httpx.TransportError as error:
            raise UpstreamError(
                "Could not send the OTP right now.", code="otp_send_failed", detail=f"SMS transport error: {error!r}"
            ) from error
        if response.status_code >= 400:
            raise UpstreamError(
                "Could not send the OTP right now.", code="otp_send_failed",
                detail=f"SMS provider returned {response.status_code}",
            )
        try:
            data = response.json()
        except ValueError:
            data = {}
        reference = data.get("id") if isinstance(data, dict) else None
        return str(reference or f"http-{int(time.time() * 1000)}")

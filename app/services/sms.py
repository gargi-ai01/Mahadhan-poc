import time
from typing import Any, Literal, TypedDict

import httpx

from app.config import get_settings


class SmsSendResult(TypedDict, total=False):
    ok: bool
    provider: Literal["dev", "http"]
    providerRef: str
    error: str


async def send_otp_sms(*, mobile: str, code: str) -> SmsSendResult:
    settings = get_settings()
    if settings.otp_dev_mode:
        return {"ok": True, "provider": "dev", "providerRef": "dev-local"}

    if not settings.sms_provider_url:
        return {
            "ok": False,
            "provider": "http",
            "error": "SMS_PROVIDER_URL is not configured.",
        }

    headers = {"Content-Type": "application/json"}
    if settings.sms_provider_token:
        headers["Authorization"] = f"Bearer {settings.sms_provider_token}"

    payload = {
        "mobile": mobile,
        "code": code,
        "message": f"Your Mahadhan verification code is {code}. Valid for 10 minutes.",
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                settings.sms_provider_url, headers=headers, json=payload
            )
        if response.status_code >= 400:
            return {
                "ok": False,
                "provider": "http",
                "error": f"SMS provider returned {response.status_code}",
            }
        data: dict[str, Any] = {}
        try:
            data = response.json()
        except ValueError:
            data = {}
        return {
            "ok": True,
            "provider": "http",
            "providerRef": str(data.get("id") or f"http-{int(time.time() * 1000)}"),
        }
    except Exception as error:  # noqa: BLE001 — provider errors are returned to the caller
        return {"ok": False, "provider": "http", "error": str(error) or "SMS send failed."}

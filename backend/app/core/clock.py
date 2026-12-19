"""
Module: app.core.clock
Purpose: Time helpers. The database stores naive UTC; the UI shows India time.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

# India has no daylight saving, so a fixed offset is exact and needs no tz database
# (Windows Python ships without one).
IST = timezone(timedelta(hours=5, minutes=30), name="IST")


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def to_ist(value: datetime) -> datetime:
    aware = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return aware.astimezone(IST)

"""
Module: app.clients.mahadhan
Purpose: Credit reward points to a farmer's Mahadhan account, and take them back.
"""
from __future__ import annotations

import secrets
import string
import time
from dataclasses import dataclass

from app.core.config import Settings
from app.core.errors import UpstreamError

_TXN_ALPHABET = string.ascii_uppercase + string.digits


@dataclass(frozen=True)
class CreditReceipt:
    transaction_id: str
    points: int


class MahadhanClient:
    def __init__(self, settings: Settings) -> None:
        self._mock = settings.mahadhan_api_mock

    def credit_points(self, *, mobile: str, points: int, submission_id: str) -> CreditReceipt:
        del mobile, submission_id  # used by the real API once it is available
        if not self._mock:
            # The production API (account lookup + credit) is not available yet.
            raise UpstreamError(detail="Mahadhan API is not configured")
        time.sleep(0.15)  # mimic network latency
        txn = "".join(secrets.choice(_TXN_ALPHABET) for _ in range(10))
        return CreditReceipt(transaction_id=f"MDH-{txn}", points=points)

    def reverse_points(self, *, mobile: str, points: int, transaction_id: str) -> None:
        """Take back the points of an earlier credit."""
        del mobile, points, transaction_id  # used by the real API once it is available
        if not self._mock:
            raise UpstreamError(detail="Mahadhan API is not configured")
        time.sleep(0.15)  # mimic network latency

"""Admin login and review bodies."""
from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.schemas.common import ApiModel


class AdminLoginRequest(ApiModel):
    password: str = Field(min_length=1, max_length=200)


class ReviewRequest(ApiModel):
    decision: Literal["approve", "reject"]
    note: str | None = Field(default=None, max_length=500)


class ReviewResult(ApiModel):
    id: str
    status: str
    review_note: str | None = None
    transaction_id: str | None = None


class ReviewResponse(ApiModel):
    ok: Literal[True] = True
    submission: ReviewResult

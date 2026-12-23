"""Admin login and review bodies."""
from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from app.schemas.claims import NAME_MAX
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


MONEY_MAX = 100_000_000

PersonName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=NAME_MAX)
]


class CorrectionLine(ApiModel):
    product_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    sku: str = Field(default="", max_length=30)  # empty: not one of our products
    quantity: float = Field(gt=0, le=100_000)
    amount: float = Field(ge=0, le=MONEY_MAX)


class CorrectionRequest(ApiModel):
    invoice_number: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)
    ]
    invoice_date: date
    dealer_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    amount: float = Field(gt=0, le=MONEY_MAX)
    tax_amount: float = Field(default=0, ge=0, le=MONEY_MAX)
    discount_amount: float = Field(default=0, ge=0, le=MONEY_MAX)
    lines: list[CorrectionLine] = Field(min_length=1, max_length=50)


ProductName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
Keywords = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
PointsPerUnit = Annotated[int, Field(ge=1, le=10_000)]


class ProductCreateRequest(ApiModel):
    sku: Annotated[
        str,
        StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z0-9-]{3,30}$"),
    ]
    name: ProductName
    keywords: Keywords
    points_per_unit: PointsPerUnit


class ProductUpdateRequest(ApiModel):
    name: ProductName | None = None
    keywords: Keywords | None = None
    points_per_unit: PointsPerUnit | None = None
    active: bool | None = None


class InfluencerCreateRequest(ApiModel):
    name: PersonName


class InfluencerUpdateRequest(ApiModel):
    name: PersonName | None = None
    active: bool | None = None


class InfluencerItem(ApiModel):
    referral_id: str
    name: str
    link: str


class InfluencerResponse(ApiModel):
    ok: Literal[True] = True
    influencer: InfluencerItem

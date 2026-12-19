"""SQLAlchemy ORM entities. Importing this package registers every table."""
from app.models.audit import AuditEvent
from app.models.farmer import Farmer, OtpChallenge
from app.models.influencer import Influencer, LinkClick
from app.models.messaging import OutboundMessage
from app.models.product import Product
from app.models.submission import (
    Invoice,
    InvoiceLine,
    Reward,
    RewardStatus,
    Submission,
    SubmissionStatus,
)

__all__ = [
    "AuditEvent",
    "Farmer",
    "Influencer",
    "Invoice",
    "InvoiceLine",
    "LinkClick",
    "OtpChallenge",
    "OutboundMessage",
    "Product",
    "Reward",
    "RewardStatus",
    "Submission",
    "SubmissionStatus",
]

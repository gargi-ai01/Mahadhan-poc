"""
Module: app.services.reports
Purpose: Filter claims for the report page and export them to Excel.
"""
from __future__ import annotations

import io
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE, Cell
from openpyxl.styles import Font
from sqlalchemy import func
from sqlalchemy.orm import Query, Session, joinedload

from app.core.clock import IST, to_ist
from app.core.errors import InputError
from app.core.templating import channel_label, status_label
from app.core.wording import plain_text
from app.models import Influencer, Invoice, Reward, RewardStatus, Submission, SubmissionStatus
from app.services.audit import write_audit

PREVIEW_ROWS = 50


@dataclass(frozen=True)
class ReportFilters:
    date_from: date | None = None
    date_to: date | None = None
    pin: str = ""
    campaign: str = ""
    source: str = ""
    influencer: str = ""
    status: str = ""


@dataclass(frozen=True)
class ReportSummary:
    claims: int
    farmers: int
    invoice_value: float
    points_credited: int


def _parse_date(value: str, label: str) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise InputError(f"{label} is not a valid date.") from error


def parse_filters(
    *, date_from: str, date_to: str, pin: str, campaign: str, source: str,
    influencer: str, status: str,
) -> ReportFilters:
    """Blank form fields arrive as empty strings and mean "any"."""
    start, end = _parse_date(date_from, "From date"), _parse_date(date_to, "To date")
    if start and end and start > end:
        raise InputError("The From date must not be after the To date.")
    if pin and not (pin.isascii() and pin.isdigit() and len(pin) <= 6):
        raise InputError("PIN code must be 1 to 6 digits, for example 411.")
    if status and status not in set(SubmissionStatus):
        raise InputError("Choose a status from the list.")
    return ReportFilters(start, end, pin, campaign.strip(), source, influencer, status)


def _start_of_day_utc(day: date) -> datetime:
    """Midnight in India as the naive UTC the database stores."""
    return datetime.combine(day, time.min, IST).astimezone(timezone.utc).replace(tzinfo=None)


def _filtered(db: Session, filters: ReportFilters) -> Query:
    query = db.query(Submission).filter(Submission.deleted_at.is_(None))
    if filters.date_from:
        query = query.filter(Submission.created_at >= _start_of_day_utc(filters.date_from))
    if filters.date_to:
        end = _start_of_day_utc(filters.date_to) + timedelta(days=1)
        query = query.filter(Submission.created_at < end)
    if filters.pin:
        query = query.filter(Submission.pin_code.startswith(filters.pin))
    if filters.campaign:
        query = query.filter(func.lower(Submission.campaign_id) == filters.campaign.lower())
    if filters.source:
        query = query.filter(Submission.channel == filters.source)
    if filters.influencer:
        query = query.filter(
            Submission.influencer.has(Influencer.referral_id == filters.influencer)
        )
    if filters.status:
        query = query.filter(Submission.status == filters.status)
    return query


def _rows(db: Session, filters: ReportFilters) -> Query:
    return (
        _filtered(db, filters)
        .options(
            joinedload(Submission.invoice).selectinload(Invoice.lines),
            joinedload(Submission.reward),
            joinedload(Submission.influencer),
        )
        .order_by(Submission.created_at.desc())
    )


def summarise(db: Session, filters: ReportFilters) -> ReportSummary:
    claims, farmers, value, points = (
        _filtered(db, filters)
        .outerjoin(Invoice, Invoice.submission_id == Submission.id)
        .outerjoin(
            Reward,
            (Reward.submission_id == Submission.id) & (Reward.status == RewardStatus.CREDITED),
        )
        .with_entities(
            func.count(Submission.id),
            func.count(func.distinct(Submission.mobile)),
            func.coalesce(func.sum(Invoice.amount), 0),
            func.coalesce(func.sum(Reward.points), 0),
        )
        .one()
    )
    return ReportSummary(claims, farmers, float(value), int(points))


def preview(db: Session, filters: ReportFilters) -> list[Submission]:
    return _rows(db, filters).limit(PREVIEW_ROWS).all()


def filter_choices(db: Session) -> dict[str, list]:
    def values(column) -> list[str]:  # noqa: ANN001
        rows = db.query(column).filter(column.isnot(None), Submission.deleted_at.is_(None))
        return sorted({row[0] for row in rows.distinct()})

    return {
        "campaigns": values(Submission.campaign_id),
        "sources": values(Submission.channel),
        "influencers": db.query(Influencer).order_by(Influencer.referral_id).all(),
        "statuses": list(SubmissionStatus),
    }


_COLUMNS = [
    ("Reference", 12), ("Submitted (IST)", 18), ("Status", 14), ("Farmer", 24), ("Mobile", 13),
    ("PIN code", 10), ("Source", 12), ("Campaign", 16), ("Referral code", 13), ("Influencer", 20),
    ("Invoice number", 18), ("Invoice date", 13), ("Dealer", 26), ("Products", 40), ("Quantity", 10),
    ("Invoice amount (INR)", 19), ("Points calculated", 16), ("Points credited", 15),
    ("Transaction ID", 18), ("Reason", 50),
]


def _write(cell: Cell, value: object) -> None:
    if isinstance(value, str):
        # Typed by farmers or read from bills: always text, never a formula.
        cell.value = ILLEGAL_CHARACTERS_RE.sub("", value)
        cell.data_type = "s"
    else:
        cell.value = value


def _row_values(item: Submission) -> list[object]:
    invoice, reward = item.invoice, item.reward
    lines = invoice.lines if invoice else []
    credited = reward if reward and reward.status == RewardStatus.CREDITED else None
    return [
        item.id[:8].upper(),
        to_ist(item.created_at).replace(tzinfo=None),
        status_label(item.status),
        item.farmer_name,
        item.mobile,
        item.pin_code,
        channel_label(item.channel),
        item.campaign_id,
        item.referral_id,
        item.influencer.name if item.influencer else None,
        invoice.invoice_number if invoice else None,
        invoice.invoice_date if invoice else None,
        plain_text(invoice.dealer_name) if invoice else None,
        ", ".join(line.product_name for line in lines),
        sum(line.quantity or 0 for line in lines),
        invoice.amount if invoice else None,
        item.points_calculated,
        credited.points if credited else 0,
        credited.transaction_id if credited else None,
        plain_text(item.rejection_reason),
    ]


def export_xlsx(db: Session, filters: ReportFilters, *, actor: str) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Claims"
    for index, (title, width) in enumerate(_COLUMNS, start=1):
        cell = sheet.cell(row=1, column=index, value=title)
        cell.font = Font(bold=True)
        sheet.column_dimensions[cell.column_letter].width = width
    count = 0
    for count, item in enumerate(_rows(db, filters).all(), start=1):
        for index, value in enumerate(_row_values(item), start=1):
            _write(sheet.cell(row=count + 1, column=index), value)
        sheet.cell(row=count + 1, column=2).number_format = "dd/mm/yyyy hh:mm"
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    buffer = io.BytesIO()
    workbook.save(buffer)
    # The file holds farmers' names and numbers, so each export is on record.
    write_audit(db, action="REPORT_EXPORTED", actor=actor, detail=f"rows={count}; {filters}")
    return buffer.getvalue()

"""
Regression tests for the claim pipeline, admin review, and security fixes.
Runs in-process against a throwaway database with the stub OCR reader.

    cd backend
    python -m unittest discover -s tests -v
"""
from __future__ import annotations

import hashlib
import hmac
import itertools
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

# Configure before the app (and its cached settings and engine) is imported.
_TMP = Path(tempfile.mkdtemp(prefix="mahadhan-test-"))
os.environ.update(
    {
        "APP_ENV": "development",
        "DATABASE_URL": f"sqlite:///{(_TMP / 'test.db').as_posix()}",
        "UPLOADS_DIR": str(_TMP / "uploads"),
        "GEMINI_API_KEY": "",
        "OTP_DEV_MODE": "true",
        "MAHADHAN_API_MOCK": "true",
        "ADMIN_PASSWORD": "test-admin-password",
        "ADMIN_SESSION_SECRET": "t" * 40,
        "WHATSAPP_APP_SECRET": "",
    }
)

from fastapi.testclient import TestClient  # noqa: E402
from pydantic import ValidationError  # noqa: E402

from app.api.deps import get_mahadhan_client  # noqa: E402
from app.core.config import Settings, get_settings  # noqa: E402
from app.core.database import SessionLocal  # noqa: E402
from app.core.errors import UpstreamError  # noqa: E402
from app.core.templating import format_datetime  # noqa: E402
from app.main import app  # noqa: E402
from app.models import AuditEvent, Invoice, Reward  # noqa: E402
from app.schemas.ocr import UNREADABLE_MAX_CONFIDENCE, ExtractedInvoice, InvoiceFields  # noqa: E402
from app.services import fraud, whatsapp  # noqa: E402
from app.services.admin_auth import LOGIN_FAILED  # noqa: E402
from app.services.fraud import FraudSignal  # noqa: E402
from app.services.validation import validate_extracted_invoice  # noqa: E402

PASSWORD = "test-admin-password"
_mobiles = itertools.count(1)
_files = itertools.count(1)


def new_mobile() -> str:
    return f"98{next(_mobiles):08d}"


class FailingMahadhanClient:
    def credit_points(self, **_: object) -> None:
        raise UpstreamError(detail="simulated outage")


class ClaimApiTests(unittest.TestCase):
    client: TestClient

    @classmethod
    def setUpClass(cls) -> None:
        cls._ctx = TestClient(app)
        cls.client = cls._ctx.__enter__()  # runs the lifespan: schema + seed

    @classmethod
    def tearDownClass(cls) -> None:
        cls._ctx.__exit__(None, None, None)

    def setUp(self) -> None:
        self.client.cookies.clear()
        app.dependency_overrides.clear()

    # helpers ---------------------------------------------------------------

    def claim(
        self, *, name: str = "urea-invoice", size: int = 1200, mobile: str | None = None,
        pin: str = "411001", ext: str = ".jpg",
    ) -> dict:
        file_name = f"{name}-{next(_files)}{ext}"
        response = self.client.post(
            "/api/v1/claims",
            data={"farmerName": "Test Farmer", "pinCode": pin, "mobile": mobile or new_mobile()},
            files={"invoice": (file_name, b"x" * size, "image/jpeg")},
        )
        return {"status_code": response.status_code, **response.json()}

    def login(self) -> None:
        response = self.client.post("/api/v1/admin/login", json={"password": PASSWORD})
        self.assertEqual(response.status_code, 200, response.text)

    def review(self, submission_id: str, decision: str) -> dict:
        response = self.client.post(
            f"/api/v1/admin/submissions/{submission_id}/review", json={"decision": decision}
        )
        return {"status_code": response.status_code, **response.json()}

    # fraud routing (the original bug) --------------------------------------

    def test_clean_claim_is_auto_credited(self) -> None:
        result = self.claim()
        self.assertEqual(result["submission"]["status"], "CREDITED")
        self.assertTrue(result["submission"]["transactionId"].startswith("MDH-"))

    def test_small_file_signal_holds_claim_for_review(self) -> None:
        result = self.claim(size=500)  # FILE_TOO_SMALL is a review signal
        self.assertEqual(result["submission"]["status"], "MANUAL_REVIEW")
        self.assertIsNone(result["submission"]["transactionId"])
        self.assertIn("unusually small", result["submission"]["rejectionReason"])

    def test_unknown_region_pin_holds_claim_for_review(self) -> None:
        result = self.claim(pin="990001")
        self.assertEqual(result["submission"]["status"], "MANUAL_REVIEW")

    def test_repeated_digit_pin_is_rejected(self) -> None:
        result = self.claim(pin="111111")
        self.assertEqual(result["submission"]["status"], "REJECTED")
        self.assertIsNone(result["submission"]["transactionId"])

    def test_rapid_resubmits_hold_third_claim(self) -> None:
        mobile = new_mobile()
        statuses = [self.claim(mobile=mobile)["submission"]["status"] for _ in range(3)]
        self.assertEqual(statuses, ["CREDITED", "CREDITED", "MANUAL_REVIEW"])

    def test_decide_precedence(self) -> None:
        review = FraudSignal("X", "review", "check me")
        reject = FraudSignal("Y", "reject", "no")
        self.assertEqual(fraud.decide(confidence=0.9, threshold=0.7, signals=[]).status, "APPROVED")
        self.assertEqual(
            fraud.decide(confidence=0.9, threshold=0.7, signals=[review]).status, "MANUAL_REVIEW"
        )
        self.assertEqual(
            fraud.decide(confidence=0.9, threshold=0.7, signals=[review, reject]).status,
            "REJECTED",
        )

    def test_mixed_invoice_total_is_not_a_mismatch(self) -> None:
        extracted = ExtractedInvoice(
            invoiceNumber="MIXED-1", invoiceDate="2026-12-01", dealerName="Dealer",
            amount=2900, confidence=0.95, provider="stub",
            lines=[
                {"productName": "Mahadhan Urea 45kg", "quantity": 4, "amount": 2400},
                {"productName": "Other Brand Potash", "quantity": 1, "amount": 500},
            ],
        )
        with SessionLocal() as db:
            outcome = validate_extracted_invoice(
                db, extracted, submission_id="none", mobile=new_mobile(), pin_code="411001",
                file_size=5000, settings=get_settings(),
            )
        self.assertEqual([s.code for s in outcome.fraud_signals], [])
        self.assertEqual(outcome.decision.status, "APPROVED")
        self.assertEqual(outcome.points, 100)

    def test_blank_and_unreadable_invoices_go_to_manual_review_with_low_confidence(self) -> None:
        first = self.claim(name="blank-invoice")["submission"]
        second = self.claim(name="unreadable-invoice")["submission"]
        self.assertIn("Image is blank.", first["rejectionReason"])
        self.assertIn("Invoice is unreadable.", second["rejectionReason"])
        for case in (first, second):
            self.assertEqual(case["status"], "MANUAL_REVIEW")
            self.assertEqual(case["points"], 0)
            self.assertLessEqual(case["confidence"], UNREADABLE_MAX_CONFIDENCE)
            self.assertIsNone(case["transactionId"])

    def test_unreadable_schema_caps_confidence(self) -> None:
        fields = InvoiceFields.model_validate({"readable": False, "confidence": 0.95})
        self.assertFalse(fields.readable)
        self.assertLessEqual(fields.confidence, UNREADABLE_MAX_CONFIDENCE)

    def test_low_confidence_no_eligible_lines_goes_to_manual_review(self) -> None:
        extracted = ExtractedInvoice(
            invoiceNumber="BLUR-1", invoiceDate="2026-12-01", dealerName="Dealer",
            amount=500, confidence=0.45, provider="gemini", readable=True,
            lines=[{"productName": "Unclear Text", "quantity": 1, "amount": 500}],
        )
        with SessionLocal() as db:
            outcome = validate_extracted_invoice(
                db, extracted, submission_id="none", mobile=new_mobile(), pin_code="411001",
                file_size=5000, settings=get_settings(),
            )
        self.assertEqual(outcome.decision.status, "MANUAL_REVIEW")

    def test_high_confidence_invoice_without_sku_match_is_approved(self) -> None:
        extracted = ExtractedInvoice(
            invoiceNumber="OTHER-1", invoiceDate="2026-12-01", dealerName="Dealer",
            amount=500, confidence=0.92, provider="gemini", readable=True,
            lines=[{"productName": "Other Brand Potash", "quantity": 1, "amount": 500}],
        )
        with SessionLocal() as db:
            outcome = validate_extracted_invoice(
                db, extracted, submission_id="none", mobile=new_mobile(), pin_code="411001",
                file_size=5000, settings=get_settings(),
            )
        self.assertEqual(outcome.decision.status, "APPROVED")
        self.assertEqual(outcome.points, 20)

    def test_gst_tax_plus_line_taxable_values_not_a_mismatch(self) -> None:
        extracted = ExtractedInvoice(
            invoiceNumber="GST-3425-26", invoiceDate="2025-07-23",
            dealerName="Gujarat Freight Tools", amount=4490.0, taxAmount=684.90,
            confidence=0.95, provider="gemini", readable=True,
            lines=[
                {"productName": "Bosch Tool Kit", "quantity": 1, "amount": 2535.0},
                {"productName": "Taparia Tool Kit", "quantity": 1, "amount": 1270.0},
            ],
        )
        with SessionLocal() as db:
            outcome = validate_extracted_invoice(
                db, extracted, submission_id="none", mobile=new_mobile(), pin_code="411001",
                file_size=5000, settings=get_settings(),
            )
        self.assertEqual([s.code for s in outcome.fraud_signals], [])
        self.assertEqual(outcome.decision.status, "APPROVED")

    def test_discount_and_tax_with_roundoff_not_a_mismatch(self) -> None:
        extracted = ExtractedInvoice(
            invoiceNumber="0000054", invoiceDate="2022-01-22",
            dealerName="MARG ERP LTD", amount=282.0, taxAmount=30.24, discountAmount=28.0,
            confidence=0.90, provider="gemini", readable=True,
            lines=[
                {"productName": "4 ALL CAP", "quantity": 1, "amount": 140.0},
                {"productName": "4 ALL CAP", "quantity": 1, "amount": 140.0},
            ],
        )
        with SessionLocal() as db:
            outcome = validate_extracted_invoice(
                db, extracted, submission_id="none", mobile=new_mobile(), pin_code="411001",
                file_size=5000, settings=get_settings(),
            )
        self.assertEqual([s.code for s in outcome.fraud_signals], [])
        self.assertEqual(outcome.decision.status, "APPROVED")

    def test_duplicate_invoice_goes_to_manual_review_with_reason(self) -> None:
        first = self.claim(name="dup-check", size=1234)["submission"]
        self.assertEqual(first["status"], "CREDITED")

        # Same invoice number (same stub seed from identical name/size) goes to MANUAL_REVIEW
        response = self.client.post(
            "/api/v1/claims",
            data={"farmerName": "Test Farmer", "pinCode": "411001", "mobile": new_mobile()},
            files={"invoice": ("dup-check-same.jpg", b"x" * 1234, "image/jpeg")},
        )
        # Force identical invoice number via validate_extracted_invoice
        extracted = ExtractedInvoice(
            invoiceNumber=first["invoiceNumber"], invoiceDate="2026-12-01",
            dealerName="Dealer", amount=2400, confidence=0.95, provider="stub",
            lines=[{"productName": "Mahadhan Urea 45kg", "quantity": 4, "amount": 2400}],
        )
        with SessionLocal() as db:
            outcome = validate_extracted_invoice(
                db, extracted, submission_id="second-sub", mobile=new_mobile(), pin_code="411001",
                file_size=5000, settings=get_settings(),
            )
        self.assertEqual(outcome.decision.status, "MANUAL_REVIEW")
        self.assertIn("Duplicate invoice", outcome.decision.reason)
        self.assertIn(first["id"], outcome.decision.reason)
        self.assertIsNotNone(outcome.duplicate_of_id)
        self.assertEqual(response.status_code, 200)

    def test_check_claim_status_requires_otp_and_returns_claims(self) -> None:
        mobile = new_mobile()
        created = self.claim(name="blank-invoice", mobile=mobile)["submission"]
        self.assertEqual(created["status"], "MANUAL_REVIEW")

        # Without sending OTP first
        no_otp = self.client.post("/api/v1/claims/status", json={"mobile": mobile, "code": "123456"})
        self.assertEqual(no_otp.status_code, 422)

        # Send OTP, wrong code fails, right code returns claims
        self.client.post("/api/v1/otp/send", json={"mobile": mobile})
        wrong = self.client.post("/api/v1/claims/status", json={"mobile": mobile, "code": "000000"})
        self.assertEqual(wrong.status_code, 422)

        ok = self.client.post("/api/v1/claims/status", json={"mobile": mobile, "code": "123456"})
        self.assertEqual(ok.status_code, 200, ok.text)
        body = ok.json()
        self.assertTrue(body["ok"])
        self.assertEqual(len(body["claims"]), 1)
        self.assertEqual(body["claims"][0]["id"], created["id"])
        self.assertEqual(body["claims"][0]["status"], "MANUAL_REVIEW")
        self.assertEqual(self.client.get("/status").status_code, 200)

    # admin review ----------------------------------------------------------

    def test_second_decision_conflicts(self) -> None:
        case = self.claim(name="blurry")["submission"]
        self.assertEqual(case["status"], "MANUAL_REVIEW")
        self.login()
        first = self.review(case["id"], "approve")
        self.assertEqual(first["submission"]["status"], "CREDITED")
        second = self.review(case["id"], "approve")
        self.assertEqual(second["status_code"], 409)

    def test_credit_failure_is_recorded_and_retryable(self) -> None:
        app.dependency_overrides[get_mahadhan_client] = FailingMahadhanClient
        failed = self.claim()["submission"]
        self.assertEqual(failed["status"], "CREDIT_FAILED")
        with SessionLocal() as db:
            reward = db.query(Reward).filter_by(submission_id=failed["id"]).one()
            self.assertEqual(reward.status, "FAILED")

        app.dependency_overrides.clear()
        self.login()
        retried = self.review(failed["id"], "approve")
        self.assertEqual(retried["submission"]["status"], "CREDITED")
        self.assertTrue(retried["submission"]["transactionId"])

    def test_review_requires_admin(self) -> None:
        response = self.client.post(
            "/api/v1/admin/submissions/anything/review", json={"decision": "approve"}
        )
        self.assertEqual(response.status_code, 401)

    # security --------------------------------------------------------------

    def test_uploads_require_admin(self) -> None:
        case = self.claim()["submission"]
        with SessionLocal() as db:
            stored = db.query(Invoice).filter_by(submission_id=case["id"]).one().file_path
        url = f"/api/v1/uploads/{stored}"
        self.assertEqual(self.client.get(url).status_code, 401)
        self.login()
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.get("/api/v1/uploads/..%2F.env").status_code, 404)

    def test_disallowed_file_type_is_rejected(self) -> None:
        result = self.claim(ext=".exe")
        self.assertEqual(result["status_code"], 422)

    def test_login_redirect_stays_on_site(self) -> None:
        for target in ("//evil.example", "https://evil.example/admin", "/\\evil.example"):
            response = self.client.post(
                "/admin/login",
                data={"password": PASSWORD, "next": target},
                follow_redirects=False,
            )
            self.assertEqual(response.headers["location"], "/admin", target)

    def test_admin_login_is_rate_limited(self) -> None:
        try:
            limit = get_settings().admin_login_max_failures
            for _ in range(limit):
                wrong = self.client.post("/api/v1/admin/login", json={"password": "nope"})
                self.assertEqual(wrong.status_code, 401)
            locked = self.client.post("/api/v1/admin/login", json={"password": PASSWORD})
            self.assertEqual(locked.status_code, 429)
        finally:
            with SessionLocal() as db:
                db.query(AuditEvent).filter_by(action=LOGIN_FAILED).delete()
                db.commit()

    def test_wrong_otp_attempts_burn_the_code(self) -> None:
        mobile = new_mobile()
        self.client.post("/api/v1/otp/send", json={"mobile": mobile})
        limit = get_settings().otp_max_wrong_attempts
        codes = [
            self.client.post("/api/v1/otp/verify", json={"mobile": mobile, "code": "000000"})
            .status_code
            for _ in range(limit)
        ]
        self.assertEqual(codes, [422] * (limit - 1) + [429])
        right = self.client.post("/api/v1/otp/verify", json={"mobile": mobile, "code": "123456"})
        self.assertEqual(right.status_code, 429)

    def test_production_refuses_dev_defaults(self) -> None:
        with self.assertRaises(ValidationError):
            Settings(_env_file=None, app_env="production", admin_password="mahadhan-admin")

    def test_whatsapp_signature_check(self) -> None:
        body = b'{"entry": []}'
        good = "sha256=" + hmac.new(b"secret", body, hashlib.sha256).hexdigest()
        self.assertTrue(whatsapp.is_valid_signature(body, good, "secret"))
        self.assertFalse(whatsapp.is_valid_signature(body, "sha256=bad", "secret"))
        self.assertFalse(whatsapp.is_valid_signature(body, None, "secret"))

    # small fixes -----------------------------------------------------------

    def test_times_are_shown_in_ist(self) -> None:
        self.assertEqual(format_datetime(datetime(2026, 1, 1, 0, 0)), "01/01/2026, 05:30 AM IST")

    def test_health(self) -> None:
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})


if __name__ == "__main__":
    unittest.main()

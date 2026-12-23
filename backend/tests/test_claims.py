"""
Regression tests for the claim pipeline, admin review, and security fixes.
Runs in-process against a throwaway database with the stub OCR reader.

    cd backend
    python -m unittest discover -s tests -v
"""
from __future__ import annotations

import hashlib
import hmac
import unittest
from datetime import datetime

from tests.support import PASSWORD, ApiTestCase, FailingMahadhanClient, new_mobile

from pydantic import ValidationError

from app.api.deps import get_mahadhan_client
from app.core.config import Settings, get_settings
from app.core.database import SessionLocal
from app.core.templating import format_datetime
from app.main import app
from app.models import AuditEvent, Invoice, Reward
from app.schemas.ocr import UNREADABLE_MAX_CONFIDENCE, ExtractedInvoice, InvoiceFields
from app.services import fraud, whatsapp
from app.services.admin_auth import LOGIN_FAILED
from app.services.fraud import FraudSignal
from app.services.validation import validate_extracted_invoice


class ClaimApiTests(ApiTestCase):
    # fraud routing (the original bug) --------------------------------------

    def test_clean_claim_is_auto_credited(self) -> None:
        result = self.claim()
        self.assertEqual(result["submission"]["status"], "CREDITED")
        self.assertTrue(result["submission"]["transactionId"].startswith("MDH-"))

    def test_small_file_signal_holds_claim_for_review(self) -> None:
        result = self.claim(size=500)  # FILE_TOO_SMALL is a review signal
        self.assertEqual(result["submission"]["status"], "MANUAL_REVIEW")
        self.assertIsNone(result["submission"]["transactionId"])
        self.assertEqual(result["submission"]["reason"], "being_checked")
        stored = self.stored(result["submission"]["id"])
        self.assertIn("unusually small", stored.rejection_reason)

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
        self.assertIn("Image is blank.", self.stored(first["id"]).rejection_reason)
        self.assertIn("Invoice is unreadable.", self.stored(second["id"]).rejection_reason)
        for case in (first, second):
            self.assertEqual(case["status"], "MANUAL_REVIEW")
            self.assertEqual(case["reason"], "unclear_photo")
            self.assertEqual(self.stored(case["id"]).points_calculated, 0)
            self.assertLessEqual(
                self.stored(case["id"]).invoice.confidence, UNREADABLE_MAX_CONFIDENCE
            )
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

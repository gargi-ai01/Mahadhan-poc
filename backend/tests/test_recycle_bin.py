"""Deleting, restoring and purging claims, and what happens to the points."""
from __future__ import annotations

import unittest
from concurrent.futures import ThreadPoolExecutor

from tests.support import ApiTestCase, FailingMahadhanClient, new_mobile

from app.api.deps import get_mahadhan_client
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.main import app
from app.models import AuditEvent, Invoice, Reward, Submission
from app.services.dashboard import build_dashboard


class CountingClient:
    """Stands in for the Mahadhan API and records every movement of points."""

    def __init__(self) -> None:
        self.moves: list[tuple[str, int]] = []

    def credit_points(self, *, mobile: str, points: int, submission_id: str):  # noqa: ANN201
        from app.clients.mahadhan import CreditReceipt

        self.moves.append(("credit", points))
        return CreditReceipt(transaction_id=f"TXN-{len(self.moves)}", points=points)

    def reverse_points(self, *, mobile: str, points: int, transaction_id: str) -> None:
        self.moves.append(("reverse", points))


class RecycleBinTests(ApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.api = CountingClient()
        app.dependency_overrides[get_mahadhan_client] = lambda: self.api
        self.login()

    def url(self, case: dict, tail: str = "") -> str:
        return f"/api/v1/admin/submissions/{case['id']}{tail}"

    def figures(self):  # noqa: ANN201
        with SessionLocal() as db:
            return build_dashboard(db, get_settings())

    def set_number(self, case: dict, number: str) -> None:
        with SessionLocal() as db:
            db.query(Invoice).filter_by(submission_id=case["id"]).one().invoice_number = number
            db.commit()

    def test_delete_takes_points_back_and_restore_credits_once(self) -> None:
        before = self.figures()
        case = self.claim()["submission"]
        points = case["points"]
        self.assertEqual(self.client.delete(self.url(case)).status_code, 200)
        self.assertEqual(self.stored(case["id"]).reward.status, "REVERSED")
        self.assertEqual(self.client.delete(self.url(case)).status_code, 404)

        restored = self.client.post(self.url(case, "/restore"))
        self.assertEqual(restored.json()["submission"]["status"], "CREDITED")
        self.assertNotEqual(
            restored.json()["submission"]["transactionId"], case["transactionId"]
        )
        self.assertEqual(self.client.post(self.url(case, "/restore")).status_code, 404)
        self.assertEqual(
            self.api.moves, [("credit", points), ("reverse", points), ("credit", points)]
        )
        after = self.figures()
        self.assertEqual(
            after.points_by_reward_status["CREDITED"],
            before.points_by_reward_status["CREDITED"] + points,
        )

    def test_deleted_claim_leaves_every_list_and_figure(self) -> None:
        before = self.figures()
        credited = self.claim()["submission"]
        waiting = self.claim(name="blurry", pin="990001")["submission"]
        for case in (credited, waiting):
            self.client.delete(self.url(case))
        after = self.figures()
        for name in (
            "status_counts", "total", "unique_farmers", "repeat_farmers", "top_pin_codes",
            "credited_invoice_value", "product_mix", "points_by_reward_status", "duplicates",
            "low_confidence", "fraud_flagged", "avg_confidence", "queue_invoice_value",
            "leaderboard",
        ):
            self.assertEqual(getattr(after, name), getattr(before, name), name)
        shown = {item.id for item in [*after.queue, *after.submissions]}
        self.assertFalse(shown & {credited["id"], waiting["id"]})
        page = self.client.get(f"/admin/submissions/{waiting['id']}")
        self.assertEqual(page.status_code, 404)
        self.assertEqual(self.review(waiting["id"], "approve")["status_code"], 404)

    def test_farmer_does_not_see_a_deleted_claim(self) -> None:
        mobile = new_mobile()
        case = self.claim(mobile=mobile)["submission"]
        self.client.delete(self.url(case))
        self.client.post("/api/v1/otp/send", json={"mobile": mobile})
        status = self.client.post(
            "/api/v1/claims/status", json={"mobile": mobile, "code": "123456"}
        )
        self.assertEqual(status.json()["claims"], [])

    def test_failed_reversal_leaves_the_claim_in_place(self) -> None:
        case = self.claim()["submission"]
        app.dependency_overrides[get_mahadhan_client] = FailingMahadhanClient
        failed = self.client.delete(self.url(case))
        self.assertEqual(failed.status_code, 503)
        self.assertIn("not deleted", failed.json()["message"])
        kept = self.stored(case["id"])
        self.assertIsNone(kept.deleted_at)
        self.assertEqual((kept.status, kept.reward.status), ("CREDITED", "CREDITED"))

    def test_failed_recredit_can_be_retried(self) -> None:
        case = self.claim()["submission"]
        self.client.delete(self.url(case))
        app.dependency_overrides[get_mahadhan_client] = FailingMahadhanClient
        restored = self.client.post(self.url(case, "/restore")).json()["submission"]
        self.assertEqual(restored["status"], "CREDIT_FAILED")
        app.dependency_overrides[get_mahadhan_client] = lambda: self.api
        self.assertEqual(self.review(case["id"], "approve")["submission"]["status"], "CREDITED")

    def test_restore_is_refused_when_the_bill_was_claimed_again(self) -> None:
        first, second = self.claim()["submission"], None
        self.set_number(first, "SAME-1")
        self.client.delete(self.url(first))
        second = self.claim()["submission"]
        self.set_number(second, "SAME-1")
        refused = self.client.post(self.url(first, "/restore"))
        self.assertEqual(refused.status_code, 409)
        self.assertIn("SAME-1", refused.json()["message"])
        self.assertIsNotNone(self.stored(first["id"]).deleted_at)

        # Once the other claim is gone, this one may come back.
        self.client.delete(self.url(second))
        self.assertEqual(self.client.post(self.url(first, "/restore")).status_code, 200)

    def test_restore_flags_a_waiting_claim_for_the_same_bill(self) -> None:
        first = self.claim()["submission"]
        self.set_number(first, "SAME-2")
        self.client.delete(self.url(first))
        waiting = self.claim(pin="990001")["submission"]
        self.set_number(waiting, "SAME-2")
        self.assertEqual(self.client.post(self.url(first, "/restore")).status_code, 200)
        self.assertIsNotNone(self.stored(waiting["id"]).invoice.duplicate_of_id)

    def test_waiting_claim_returns_to_review_without_credit(self) -> None:
        case = self.claim(name="blurry")["submission"]
        self.client.delete(self.url(case))
        restored = self.client.post(self.url(case, "/restore")).json()["submission"]
        self.assertEqual(restored["status"], "MANUAL_REVIEW")
        self.assertEqual(self.api.moves, [])

    def test_simultaneous_deletes_reverse_once(self) -> None:
        case = self.claim()["submission"]
        with ThreadPoolExecutor(6) as pool:
            codes = list(pool.map(lambda _: self.client.delete(self.url(case)).status_code, range(6)))
        self.assertEqual(codes.count(200), 1, codes)
        self.assertEqual([move for move, _ in self.api.moves].count("reverse"), 1)

    def test_simultaneous_restores_credit_once(self) -> None:
        case = self.claim()["submission"]
        self.client.delete(self.url(case))
        with ThreadPoolExecutor(6) as pool:
            codes = list(
                pool.map(
                    lambda _: self.client.post(self.url(case, "/restore")).status_code, range(6)
                )
            )
        self.assertEqual(codes.count(200), 1, codes)
        self.assertEqual([move for move, _ in self.api.moves].count("credit"), 2)

    def test_purge_only_from_the_bin_and_keeps_the_audit(self) -> None:
        case = self.claim()["submission"]
        bill = get_settings().uploads_dir / self.stored(case["id"]).invoice.file_path
        self.assertEqual(self.client.delete(self.url(case, "/permanent")).status_code, 404)
        self.client.delete(self.url(case))
        self.assertTrue(bill.is_file())
        self.assertEqual(self.client.delete(self.url(case, "/permanent")).status_code, 200)
        self.assertFalse(bill.exists())
        with SessionLocal() as db:
            for model, column in ((Submission, "id"), (Invoice, "submission_id"), (Reward, "submission_id")):
                self.assertEqual(db.query(model).filter_by(**{column: case["id"]}).count(), 0)
            kept = db.query(AuditEvent).filter(AuditEvent.detail.contains(case["id"])).all()
        self.assertLessEqual(
            {"SUBMITTED", "CREDITED", "CLAIM_DELETED", "CLAIM_PURGED"}, {e.action for e in kept}
        )

    def test_claim_being_processed_cannot_be_deleted(self) -> None:
        case = self.claim()["submission"]
        with SessionLocal() as db:
            db.get(Submission, case["id"]).status = "APPROVED"
            db.commit()
        self.assertEqual(self.client.delete(self.url(case)).status_code, 409)

    def test_everything_needs_an_admin(self) -> None:
        case = self.claim()["submission"]
        self.client.cookies.clear()
        self.assertEqual(self.client.delete(self.url(case)).status_code, 401)
        self.assertEqual(self.client.post(self.url(case, "/restore")).status_code, 401)
        self.assertEqual(self.client.delete(self.url(case, "/permanent")).status_code, 401)


if __name__ == "__main__":
    unittest.main()

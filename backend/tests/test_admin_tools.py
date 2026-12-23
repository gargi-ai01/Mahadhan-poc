"""Correcting AI readings, products and points, and Excel reports."""
from __future__ import annotations

import io
import unittest
from datetime import datetime

from openpyxl import load_workbook
from tests.support import ApiTestCase, new_mobile

from app.core.database import SessionLocal
from app.models import AuditEvent, Product, Submission


class CorrectionTests(ApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.login()

    def body(self, **changes: object) -> dict:
        return {
            "invoiceNumber": "FIX-1", "invoiceDate": "2026-12-01", "dealerName": "Shree Agro",
            "amount": 5000, "taxAmount": 0, "discountAmount": 0,
            "lines": [
                {"productName": "Urea", "sku": "MAH-UREA-45", "quantity": 4, "amount": 2400},
                {"productName": "Other", "sku": "", "quantity": 1, "amount": 2600},
            ],
            **changes,
        }

    def correct(self, case: dict, **changes: object):  # noqa: ANN201
        return self.client.put(
            f"/api/v1/admin/submissions/{case['id']}/invoice", json=self.body(**changes)
        )

    def test_correction_recalculates_and_waits_for_approval(self) -> None:
        case = self.claim(name="blank")["submission"]
        original = self.stored(case["id"]).invoice.extracted_json
        self.assertEqual(self.correct(case).status_code, 200)
        saved = self.stored(case["id"])
        self.assertEqual((saved.status, saved.points_calculated), ("MANUAL_REVIEW", 100))
        self.assertIn("Ready for a decision", saved.rejection_reason)
        self.assertEqual(saved.invoice.extracted_json, original)
        self.assertEqual(saved.reward.points, 100)
        with SessionLocal() as db:
            event = db.query(AuditEvent).filter_by(
                submission_id=case["id"], action="INVOICE_CORRECTED"
            ).one()
        self.assertIn("Before:", event.detail)
        self.assertIn("Corrected by an admin", self.client.get(f"/admin/submissions/{case['id']}").text)

        approved = self.review(case["id"], "approve")["submission"]
        self.assertEqual(approved["status"], "CREDITED")
        self.assertEqual(self.stored(case["id"]).reward.points, 100)
        self.assertEqual(self.correct(case).status_code, 409)

    def test_correction_flags_wrong_totals_and_duplicates(self) -> None:
        first = self.claim()["submission"]
        case = self.claim(name="blurry")["submission"]
        self.correct(case, amount=9999, invoiceNumber=first["invoiceNumber"])
        saved = self.stored(case["id"])
        self.assertIn("do not match", saved.rejection_reason)
        self.assertIn("Duplicate invoice", saved.rejection_reason)
        self.assertIsNotNone(saved.invoice.duplicate_of_id)
        # Separate tax makes the same lines add up.
        self.correct(case, amount=5250, taxAmount=250, invoiceNumber="FIX-UNIQUE")
        self.assertIn("Ready for a decision", self.stored(case["id"]).rejection_reason)
        self.assertIsNone(self.stored(case["id"]).invoice.duplicate_of_id)

    def test_unmatched_products_keep_the_interim_points(self) -> None:
        case = self.claim(name="blurry")["submission"]
        line = {"productName": "Other", "sku": "", "quantity": 3, "amount": 5000}
        self.correct(case, lines=[line], invoiceNumber="FIX-3")
        self.assertEqual(self.stored(case["id"]).points_calculated, 60)

    def test_correction_limits(self) -> None:
        case = self.claim(name="blurry")["submission"]
        line = self.body()["lines"][0]
        for changes in (
            {"lines": []}, {"amount": 0}, {"invoiceDate": "soon"}, {"invoiceNumber": " "},
            {"lines": [{**line, "quantity": -1}]}, {"lines": [{**line, "sku": "NOPE"}]},
        ):
            self.assertEqual(self.correct(case, **changes).status_code, 422, changes)
        self.client.cookies.clear()
        self.assertEqual(self.correct(case).status_code, 401)


class ProductTests(ApiTestCase):
    URL = "/api/v1/admin/products"

    def setUp(self) -> None:
        super().setUp()
        self.login()

    def test_add_edit_and_switch_off(self) -> None:
        new = {"sku": "mah-potash-50", "name": "Mahadhan Potash", "keywords": "Mahadhan Potash, MOP 50", "pointsPerUnit": 30}
        self.assertEqual(self.client.post(self.URL, json=new).status_code, 201)
        self.assertEqual(self.client.post(self.URL, json=new).status_code, 409)
        with SessionLocal() as db:
            product = db.query(Product).filter_by(sku="MAH-POTASH-50").one()
        self.assertEqual(product.keywords, "mahadhan potash,mop 50")
        url = f"{self.URL}/{product.id}"
        self.assertEqual(self.client.patch(url, json={"pointsPerUnit": 45}).status_code, 200)
        self.assertEqual(self.client.patch(url, json={"active": False}).status_code, 200)
        with SessionLocal() as db:
            saved = db.get(Product, product.id)
            self.assertEqual((saved.points_per_unit, saved.active, saved.name), (45, False, "Mahadhan Potash"))

    def test_new_points_apply_to_new_claims_only(self) -> None:
        with SessionLocal() as db:
            products = {p.id: p.points_per_unit for p in db.query(Product).all()}
        first = self.claim()["submission"]
        for product_id, points in products.items():
            self.client.patch(f"{self.URL}/{product_id}", json={"pointsPerUnit": points * 2})
        try:
            self.assertEqual(self.stored(first["id"]).points_calculated, first["points"])
            quantity_points = {100: 200, 70: 140, 120: 240}
            self.assertIn(self.claim()["submission"]["points"], quantity_points.values())
        finally:
            for product_id, points in products.items():
                self.client.patch(f"{self.URL}/{product_id}", json={"pointsPerUnit": points})

    def test_limits(self) -> None:
        good = {"sku": "MAH-X-1", "name": "X", "keywords": "brand x", "pointsPerUnit": 5}
        for changes, code in (
            ({"keywords": "ab"}, 422), ({"keywords": " , "}, 422), ({"pointsPerUnit": 0}, 422),
            ({"sku": "a b"}, 422), ({"name": ""}, 422), ({"keywords": "Mahadhan Urea"}, 409),
        ):
            self.assertEqual(self.client.post(self.URL, json={**good, **changes}).status_code, code, changes)
        self.client.cookies.clear()
        self.assertEqual(self.client.post(self.URL, json=good).status_code, 401)
        self.assertEqual(self.client.patch(f"{self.URL}/x", json={"active": True}).status_code, 401)


class ReportTests(ApiTestCase):
    FILE = "/api/v1/admin/reports/claims.xlsx"

    def setUp(self) -> None:
        super().setUp()
        self.login()

    def submit(self, **data: str) -> str:
        fields = {"farmerName": "Farmer", "pinCode": "411001", "mobile": new_mobile(), **data}
        response = self.client.post(
            "/api/v1/claims", data=fields,
            files={"invoice": (f"urea-{fields['mobile']}.jpg", b"x" * 1200, "image/jpeg")},
        )
        return response.json()["submission"]["id"]

    def rows(self, **params: str) -> list[dict]:
        response = self.client.get(self.FILE, params=params)
        self.assertEqual(response.status_code, 200, response.text[:200])
        sheet = load_workbook(io.BytesIO(response.content)).active
        header, *rows = sheet.iter_rows(values_only=True)
        return [dict(zip(header, row, strict=True)) for row in rows]

    def move(self, submission_id: str, when: datetime) -> None:
        with SessionLocal() as db:
            db.get(Submission, submission_id).created_at = when
            db.commit()

    def test_filters(self) -> None:
        a = self.submit(campaign="Kharif", source="qr", pinCode="422001")
        b = self.submit(ref="INF003", pinCode="560001")
        refs = {a[:8].upper(), b[:8].upper()}
        self.assertLessEqual(refs, {r["Reference"] for r in self.rows()})
        for params, expected in (
            ({"campaign": "kharif"}, a), ({"pin": "422"}, a), ({"source": "qr"}, a),
            ({"influencer": "INF003"}, b), ({"pin": "56", "status": "CREDITED"}, b),
        ):
            self.assertEqual([r["Reference"] for r in self.rows(**params)], [expected[:8].upper()], params)
        page = self.client.get("/admin/reports", params={"campaign": "Kharif", "from": "", "pin": ""})
        self.assertIn("1 claim", page.text)
        self.client.delete(f"/api/v1/admin/submissions/{a}")
        self.assertEqual(self.rows(campaign="Kharif"), [])

    def test_dates_are_indian_days(self) -> None:
        # 18:29 UTC is still 1 March in India; 18:30 UTC is already 2 March.
        late, early = self.submit(campaign="days"), self.submit(campaign="days")
        self.move(late, datetime(2026, 3, 1, 18, 29))
        self.move(early, datetime(2026, 3, 1, 18, 30))
        for day, expected in (("2026-03-01", late), ("2026-03-02", early)):
            found = self.rows(**{"campaign": "days", "from": day, "to": day})
            self.assertEqual([r["Reference"] for r in found], [expected[:8].upper()])

    def test_farmer_text_cannot_become_a_formula(self) -> None:
        self.submit(farmerName="=HYPERLINK(1)\x07", campaign="formula")
        response = self.client.get(self.FILE, params={"campaign": "formula"})
        cell = load_workbook(io.BytesIO(response.content)).active["D2"]
        self.assertEqual((cell.value, cell.data_type), ("=HYPERLINK(1)", "s"))

    def test_bad_filters_and_sign_in(self) -> None:
        for params in ({"from": "bad"}, {"pin": "4a"}, {"status": "X"}, {"from": "2026-02-02", "to": "2026-01-01"}):
            self.assertEqual(self.client.get("/admin/reports", params=params).status_code, 422, params)
            self.assertEqual(self.client.get(self.FILE, params=params).status_code, 422, params)
        self.client.cookies.clear()
        self.assertEqual(self.client.get(self.FILE).status_code, 401)
        self.assertEqual(
            self.client.get("/admin/reports", follow_redirects=False).status_code, 302
        )


if __name__ == "__main__":
    unittest.main()

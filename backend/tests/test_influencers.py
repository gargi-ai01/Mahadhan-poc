"""Influencer management, QR codes, and admin edits surviving a restart."""
from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

from tests.support import ApiTestCase, new_mobile

from app.core.config import BACKEND_DIR
from app.core.database import SessionLocal
from app.models import Influencer, Product
from app.seed import seed_database

URL = "/api/v1/admin/influencers"


class InfluencerTests(ApiTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.login()

    def add(self, name: str) -> tuple[str, dict]:
        response = self.client.post(URL, json={"name": name})
        self.assertEqual(response.status_code, 201, response.text)
        added = response.json()["influencer"]
        with SessionLocal() as db:
            row = db.query(Influencer).filter_by(referral_id=added["referralId"]).one()
        return f"{URL}/{row.id}", added

    def claimed_by(self, code: str) -> str | None:
        """Submit a claim through this code's link; return the influencer it counted for."""
        case = self.client.post(
            "/api/v1/claims",
            data={"farmerName": "F", "pinCode": "411001", "mobile": new_mobile(), "ref": code},
            files={"invoice": (f"urea-{uuid.uuid4().hex}.jpg", b"x" * 1200, "image/jpeg")},
        ).json()["submission"]
        return self.stored(case["id"]).influencer_id

    def test_new_influencer_gets_a_working_link(self) -> None:
        _, added = self.add("  Asha   Jadhav ")
        self.assertEqual(added["name"], "Asha Jadhav")
        self.assertRegex(added["referralId"], r"^INF\d{3}$")
        self.assertTrue(added["link"].endswith(f"/claim?ref={added['referralId']}"))
        page = self.client.get(f"/claim?ref={added['referralId']}")
        self.assertIn("Shared by Asha Jadhav", page.text)
        self.assertEqual(self.client.post(URL, json={"name": "asha jadhav"}).status_code, 409)

    def test_rename(self) -> None:
        url, added = self.add("Old Name")
        self.assertEqual(self.client.patch(url, json={"name": "New Name"}).status_code, 200)
        self.assertIn("Shared by New Name", self.client.get(f"/claim?ref={added['referralId']}").text)
        self.assertEqual(self.client.patch(url, json={"name": "Influencer A"}).status_code, 409)
        self.assertEqual(self.client.patch(url, json={"name": "new name"}).status_code, 200)

    def test_paused_and_deleted_links_do_not_attribute(self) -> None:
        url, added = self.add("Pause Me")
        code = added["referralId"]
        self.assertIsNotNone(self.claimed_by(code))
        self.client.patch(url, json={"active": False})
        self.assertIsNone(self.claimed_by(code))
        self.assertIn("Paused", self.client.get("/admin").text)
        self.client.patch(url, json={"active": True})
        self.assertIsNotNone(self.claimed_by(code))

        self.assertEqual(self.client.delete(url).status_code, 200)
        self.assertEqual(self.client.delete(url).status_code, 404)
        self.assertEqual(self.client.patch(url, json={"name": "X"}).status_code, 404)
        self.assertIsNone(self.claimed_by(code))
        self.assertEqual(self.client.post(f"{url}/restore").status_code, 200)
        self.assertIsNotNone(self.claimed_by(code))

    def test_a_deleted_code_is_never_reused(self) -> None:
        url, added = self.add("Short Stay")
        self.client.delete(url)
        _, other = self.add("Next Person")
        self.assertNotEqual(other["referralId"], added["referralId"])

    def test_qr_code_is_a_png_of_the_link(self) -> None:
        url, added = self.add("Poster Person")
        response = self.client.get(f"{url}/qr.png")
        self.assertEqual(response.headers["content-type"], "image/png")
        self.assertTrue(response.content.startswith(b"\x89PNG"))
        self.assertIn(f"{added['referralId']}-qr.png", response.headers["content-disposition"])

    def test_restart_keeps_admin_edits(self) -> None:
        with SessionLocal() as db:
            influencer = db.query(Influencer).filter_by(referral_id="INF005").one()
            influencer.name, influencer.active = "Real Person", False
            product = db.query(Product).filter_by(sku="MAH-SSP-50").one()
            product.points_per_unit, product.active = 77, False
            db.commit()
            seed_database(db)
            db.expire_all()
            self.assertEqual((influencer.name, influencer.active), ("Real Person", False))
            self.assertEqual((product.points_per_unit, product.active), (77, False))

    def test_a_database_from_before_this_release_is_upgraded(self) -> None:
        path = Path(tempfile.mkdtemp()) / "old.db"
        added = {
            "submissions": ("deleted_at", "reason_code"),
            "influencers": ("deleted_at",), "invoices": ("corrected_json",),
        }
        run = [sys.executable, "-m", "app.seed"]
        env = {**os.environ, "DATABASE_URL": f"sqlite:///{path.as_posix()}"}
        subprocess.run(run, cwd=BACKEND_DIR, env=env, check=True, capture_output=True)
        with sqlite3.connect(path) as db:
            for table, columns in added.items():
                for column in columns:
                    db.execute(f"ALTER TABLE {table} DROP COLUMN {column}")
        db.close()
        subprocess.run(run, cwd=BACKEND_DIR, env=env, check=True, capture_output=True)
        with sqlite3.connect(path) as db:
            for table, columns in added.items():
                names = {row[1] for row in db.execute(f"PRAGMA table_info({table})")}
                self.assertLessEqual(set(columns), names)
        db.close()

    def test_input_limits_and_sign_in(self) -> None:
        url, _ = self.add("Locked")
        for name in ("   ", "x" * 101):
            self.assertEqual(self.client.post(URL, json={"name": name}).status_code, 422)
        self.client.cookies.clear()
        self.assertEqual(self.client.post(URL, json={"name": "Nobody"}).status_code, 401)
        self.assertEqual(self.client.patch(url, json={"active": False}).status_code, 401)
        self.assertEqual(self.client.delete(url).status_code, 401)
        self.assertEqual(self.client.post(f"{url}/restore").status_code, 401)
        self.assertEqual(self.client.get(f"{url}/qr.png").status_code, 401)


if __name__ == "__main__":
    unittest.main()

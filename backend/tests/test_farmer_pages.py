"""Languages, translated errors, and what a farmer is (and is not) told."""
from __future__ import annotations

import json
import re
import unittest
from typing import get_args

from tests.support import ApiTestCase, new_mobile

from app.core.config import PROJECT_DIR
from app.core.database import SessionLocal
from app.models import LinkClick
from app.schemas.claims import PublicReason

FRONTEND = PROJECT_DIR / "frontend"
TEXTS = {
    code: json.loads((FRONTEND / "i18n" / f"{code}.json").read_text(encoding="utf-8"))
    for code in ("en", "mr", "hi")
}


class LanguageTests(ApiTestCase):
    def test_every_language_has_the_same_text(self) -> None:
        for code in ("mr", "hi"):
            self.assertEqual(TEXTS[code].keys(), TEXTS["en"].keys())
            for key, text in TEXTS[code].items():
                self.assertTrue(text.strip(), key)
                for pattern in (r"\{\w+\}", r"</?\w+>"):
                    self.assertCountEqual(
                        re.findall(pattern, text), re.findall(pattern, TEXTS["en"][key]), key
                    )

    def test_every_key_used_exists(self) -> None:
        used: set[str] = set()
        for path in FRONTEND.glob("templates/*.html"):
            used |= set(re.findall(r"\bt(?:\.html)?\('([\w.]+)'", path.read_text(encoding="utf-8")))
        for name in ("i18n.js", "claim.js", "status.js"):
            source = (FRONTEND / "static" / name).read_text(encoding="utf-8")
            used |= set(re.findall(r"\bt\(\s*\"([\w.]+)\"", source))
        self.assertGreater(len(used), 90)
        self.assertEqual(used - TEXTS["en"].keys(), set())

    def test_every_farmer_error_and_reason_has_text(self) -> None:
        codes: set[str] = set()
        for path in (PROJECT_DIR / "backend" / "app").rglob("*.py"):
            codes |= set(re.findall(r'\bcode="([a-z_]+)"', path.read_text(encoding="utf-8")))
        self.assertIn("otp_wrong", codes)
        for code in {*codes, "generic", "file_too_large"}:
            self.assertIn(f"error.{code}", TEXTS["en"])
        for reason in get_args(PublicReason):
            self.assertIn(f"reason.{reason}", TEXTS["en"])

    def test_switching_is_remembered_and_starts_in_english(self) -> None:
        self.assertIn('<html lang="en">', self.client.get("/").text)
        for code in ("mr", "hi", "en"):
            moved = self.client.get(
                "/language", params={"to": code, "next": "/claim?ref=INF001"}, follow_redirects=False
            )
            self.assertEqual(moved.headers["location"], "/claim?ref=INF001")
            for path in ("/", "/claim", "/status"):
                page = self.client.get(path).text
                self.assertIn(f'<html lang="{code}">', page)
                self.assertIn(TEXTS[code]["language"], page)
        self.login()
        self.client.get("/language", params={"to": "mr"})
        self.assertIn('<html lang="en">', self.client.get("/admin").text)

    def test_switcher_cannot_leave_the_site(self) -> None:
        for target in ("//evil.example/claim", "https://evil.example/", "/\\evil.example", "/admin"):
            moved = self.client.get(
                "/language", params={"to": "mr", "next": target}, follow_redirects=False
            )
            self.assertEqual(moved.headers["location"], "/", target)
        unknown = self.client.get("/language", params={"to": "xx"}, follow_redirects=False)
        self.assertNotIn("set-cookie", unknown.headers)

    def test_switching_does_not_count_as_a_link_open(self) -> None:
        def opens() -> int:
            with SessionLocal() as db:
                return db.query(LinkClick).filter_by(referral_id="INF009").count()

        self.client.get("/claim?ref=INF009")
        self.client.get("/language", params={"to": "hi", "next": "/claim?ref=INF009"})
        self.assertEqual(opens(), 1)
        self.client.get("/claim?ref=INF009")
        self.assertEqual(opens(), 2)


class FarmerAnswerTests(ApiTestCase):
    def test_answers_hold_nothing_internal(self) -> None:
        mobile = new_mobile()
        waiting = self.claim(name="blurry", mobile=mobile)["submission"]
        credited = self.claim(mobile=mobile)["submission"]
        self.login()
        self.client.post(
            f"/api/v1/admin/submissions/{waiting['id']}/review",
            json={"decision": "reject", "note": "PRIVATE NOTE"},
        )
        self.client.post("/api/v1/otp/send", json={"mobile": mobile})
        listed = self.client.post(
            "/api/v1/claims/status", json={"mobile": mobile, "code": "123456"}
        )
        self.assertNotIn("PRIVATE NOTE", listed.text)
        for answer in (waiting, credited, *listed.json()["claims"]):
            self.assertFalse({"confidence", "rejectionReason"} & answer.keys())
        self.assertIsNone(waiting["points"])
        self.assertEqual(waiting["reason"], "unclear_photo")
        rejected = next(c for c in listed.json()["claims"] if c["id"] == waiting["id"])
        self.assertEqual(rejected["reason"], "not_accepted")

    def test_duplicate_answer_does_not_name_the_other_claim(self) -> None:
        file = {"invoice": ("same-bill.jpg", b"x" * 1200, "image/jpeg")}
        data = {"farmerName": "F", "pinCode": "411001"}
        first, second = (
            self.client.post("/api/v1/claims", data={**data, "mobile": new_mobile()}, files=file)
            for _ in range(2)
        )
        self.assertEqual(second.json()["submission"]["reason"], "already_claimed")
        self.assertNotIn(first.json()["submission"]["id"], second.text)

    def test_errors_carry_a_code(self) -> None:
        self.assertEqual(self.claim(pin="12")["code"], "pin_invalid")
        self.assertEqual(self.claim(ext=".exe")["code"], "file_type")
        self.assertEqual(self.claim(mobile="12345")["code"], "mobile_invalid")


if __name__ == "__main__":
    unittest.main()

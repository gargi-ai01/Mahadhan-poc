"""No page names the technology behind it."""
from __future__ import annotations

import html
import io
import re
import unittest

from openpyxl import load_workbook

from tests.support import ApiTestCase

from app.core.database import SessionLocal
from app.models import AuditEvent, Submission

TECHNICAL = re.compile(
    r"\b(gemini|google|openai|claude|gpt|AI|OCR|LLM|python|fastapi|sqlite|webhook|stub|localhost|"
    r"provider|API|APP_BASE_URL|123456|mahadhan-admin)\b",
    re.IGNORECASE,
)


def visible_text(page: str) -> str:
    """What a person can read: text, plus the attributes that are shown or read aloud."""
    page = re.sub(r"<(script|style)\b.*?</\1>|<!--.*?-->", " ", page, flags=re.DOTALL)
    shown = re.findall(r'\b(?:title|placeholder|aria-label|alt|value|data-confirm|data-sub-\w+)="([^"]*)"', page)
    return html.unescape(re.sub(r"<[^>]+>", " ", page) + " ".join(shown))


class WordingTests(ApiTestCase):
    def assert_plain(self, text: str, where: str) -> None:
        self.assertIsNone(TECHNICAL.search(text), f"{where}: {TECHNICAL.search(text)}")

    def test_pages_do_not_name_technology(self) -> None:
        for language in ("en", "mr", "hi"):
            self.client.cookies.set("lang", language)
            for path in ("/", "/claim", "/status", "/admin/login"):
                self.assert_plain(visible_text(self.client.get(path).text), f"{language} {path}")

    def test_admin_pages_and_export_clean_older_saved_text(self) -> None:
        claim_id = self.claim(name="blurry")["submission"]["id"]
        with SessionLocal() as db:
            claim = db.get(Submission, claim_id)
            claim.rejection_reason = "AI confidence is below the approval threshold (0.7)."
            claim.invoice.dealer_name = "Shree Agro (OCR fallback)"
            db.add(AuditEvent(
                submission_id=claim_id, action="EXTRACTED", actor="system",
                detail="provider=gemini; invoice=INV-1; confidence=0.5",
            ))
            db.commit()
        self.login()
        for path in ("/admin", "/admin/reports", f"/admin/submissions/{claim_id}"):
            self.assert_plain(visible_text(self.client.get(path).text), path)
        page = self.client.get(f"/admin/submissions/{claim_id}").text
        self.assertIn("Reading confidence is below", page)
        self.assertIn("invoice=INV-1; confidence=0.5", page)

        book = load_workbook(io.BytesIO(self.client.get("/api/v1/admin/reports/claims.xlsx").content))
        cells = [str(c) for sheet in book for row in sheet.iter_rows(values_only=True) for c in row if c]
        self.assertIn("Shree Agro", cells)
        self.assert_plain(" ".join(cells), "Excel report")


if __name__ == "__main__":
    unittest.main()

"""
Shared setup for the API tests: a throwaway database per test process, the stub
invoice reader, and helpers. Import this before anything from `app`.
"""
from __future__ import annotations

import itertools
import os
import tempfile
import unittest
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
from sqlalchemy.orm import joinedload  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.core.errors import UpstreamError  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Submission  # noqa: E402

PASSWORD = "test-admin-password"
_mobiles = itertools.count(1)
_files = itertools.count(1)


def new_mobile() -> str:
    return f"98{next(_mobiles):08d}"


class FailingMahadhanClient:
    def credit_points(self, **_: object) -> None:
        raise UpstreamError(detail="simulated outage")

    reverse_points = credit_points


class ApiTestCase(unittest.TestCase):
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

    def stored(self, submission_id: str) -> Submission:
        """The saved claim, including what the farmer is not told."""
        with SessionLocal() as db:
            return (
                db.query(Submission)
                .options(joinedload(Submission.invoice), joinedload(Submission.reward))
                .filter_by(id=submission_id)
                .one()
            )

    def login(self) -> None:
        response = self.client.post("/api/v1/admin/login", json={"password": PASSWORD})
        self.assertEqual(response.status_code, 200, response.text)

    def review(self, submission_id: str, decision: str) -> dict:
        response = self.client.post(
            f"/api/v1/admin/submissions/{submission_id}/review", json={"decision": decision}
        )
        return {"status_code": response.status_code, **response.json()}

"""
End-to-end smoke checks against a running local server (`python run.py`).
Each run uses fresh file names and mobile numbers, so it can be repeated on
the same database. Usage, from the backend folder:

    python scripts/smoke_test.py [admin-password]
"""
from __future__ import annotations

import io
import logging
import secrets
import sys

import httpx

BASE = "http://127.0.0.1:8000"
RUN = secrets.token_hex(3)
logger = logging.getLogger("smoke")


def fail(message: str) -> None:
    logger.error("FAIL: %s", message)
    sys.exit(1)


def mobile(suffix: int) -> str:
    return f"9{secrets.randbelow(10**7):07d}{suffix:02d}"


def dummy_file(name: str, size: int = 1200) -> tuple[str, io.BytesIO, str]:
    stem, _, ext = name.rpartition(".")
    return f"{stem}-{RUN}.{ext}", io.BytesIO(b"x" * size), "image/jpeg"


def main() -> None:
    password = sys.argv[1] if len(sys.argv) > 1 else "mahadhan-admin"
    client = httpx.Client(base_url=BASE, follow_redirects=False, timeout=20.0)

    home = client.get("/")
    if home.status_code != 200 or "Earn" not in home.text or "fertilizer purchases" not in home.text:
        fail(f"home page {home.status_code}")

    claim = client.get("/claim?ref=INF001")
    if claim.status_code != 200 or "Shared by Influencer A" not in claim.text:
        fail("claim page did not attribute influencer")

    farmer_mobile = mobile(10)
    invoice = dummy_file("urea-invoice.jpg")
    credited = client.post(
        "/api/v1/claims",
        data={
            "farmerName": "Ramesh Patil",
            "pinCode": "411001",
            "mobile": farmer_mobile,
            "ref": "INF001",
            "typedReferral": "INF001",
        },
        files={"invoice": invoice},
    )
    payload = credited.json()
    if credited.status_code != 200 or not payload.get("ok"):
        fail(f"claim failed: {credited.text}")
    submission = payload["submission"]
    if submission["status"] != "CREDITED" or not submission.get("transactionId"):
        fail(f"expected credited submission, got {submission}")
    logger.info("credited %s %s %s", submission["id"], submission["transactionId"], submission["invoiceNumber"])

    duplicate = client.post(
        "/api/v1/claims",
        data={
            "farmerName": "Ramesh Patil",
            "pinCode": "411001",
            "mobile": farmer_mobile,
            "ref": "INF001",
        },
        files={"invoice": (invoice[0], io.BytesIO(b"x" * 1200), "image/jpeg")},
    )
    dup_payload = duplicate.json()
    if not dup_payload.get("ok") or dup_payload["submission"]["status"] != "MANUAL_REVIEW":
        fail(f"duplicate was not held for review: {duplicate.text}")
    if dup_payload["submission"].get("reason") != "already_claimed":
        fail("duplicate reason missing")

    # Interim rule: a clear bill with no matching product is credited at default points.
    unmatched = client.post(
        "/api/v1/claims",
        data={
            "farmerName": "Sita Devi",
            "pinCode": "411002",
            "mobile": mobile(11),
        },
        files={"invoice": dummy_file("reject-invoice.jpg")},
    )
    unmatched_payload = unmatched.json()
    if unmatched_payload["submission"]["status"] != "CREDITED":
        fail(f"unmatched-product claim was not credited: {unmatched.text}")

    review = client.post(
        "/api/v1/claims",
        data={
            "farmerName": "Anita More",
            "pinCode": "411003",
            "mobile": mobile(12),
            "source": "whatsapp",
        },
        files={"invoice": dummy_file("blurry-invoice.jpg")},
    )
    review_payload = review.json()
    if review_payload["submission"]["status"] != "MANUAL_REVIEW":
        fail(f"review stub failed: {review.text}")
    review_id = review_payload["submission"]["id"]

    admin_unauth = client.get("/admin")
    if admin_unauth.status_code not in {302, 303}:
        fail(f"admin should redirect when logged out, got {admin_unauth.status_code}")

    login = client.post("/api/v1/admin/login", json={"password": password})
    if login.status_code != 200 or not login.json().get("ok"):
        fail(f"admin login failed: {login.text}")

    dashboard = client.get("/admin")
    if dashboard.status_code != 200 or "Reviews" not in dashboard.text:
        fail("admin dashboard failed")
    if "Influencer A" not in dashboard.text:
        fail("leaderboard missing influencer")

    detail = client.get(f"/admin/submissions/{review_id}")
    if detail.status_code != 200 or "Your decision" not in detail.text:
        fail("review detail page missing")

    approved = client.post(
        f"/api/v1/admin/submissions/{review_id}/review",
        json={"decision": "approve", "note": "Looks genuine"},
    )
    if approved.status_code != 200 or approved.json()["submission"]["status"] != "CREDITED":
        fail(f"admin approve failed: {approved.text}")

    if client.delete(f"/api/v1/admin/submissions/{review_id}").status_code != 200:
        fail("delete to recycle bin failed")
    restored = client.post(f"/api/v1/admin/submissions/{review_id}/restore")
    if restored.status_code != 200 or restored.json()["submission"]["status"] != "CREDITED":
        fail(f"restore failed: {restored.text}")

    report = client.get("/api/v1/admin/reports/claims.xlsx")
    if report.status_code != 200 or not report.content.startswith(b"PK"):
        fail("excel report failed")

    client.get("/language", params={"to": "mr"})
    if '<html lang="mr">' not in client.get("/claim").text:
        fail("marathi claim page missing")

    webhook_verify = client.get(
        "/api/v1/whatsapp/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "mahadhan-dev-verify",
            "hub.challenge": "12345",
        },
    )
    if webhook_verify.status_code != 200 or webhook_verify.text != "12345":
        fail("whatsapp verify failed")

    webhook = client.post(
        "/api/v1/whatsapp/webhook",
        json={
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "messages": [
                                    {"from": "919876543210", "text": {"body": "Hi"}}
                                ]
                            }
                        }
                    ]
                }
            ]
        },
    )
    webhook_payload = webhook.json()
    if not webhook_payload.get("replies"):
        fail("whatsapp hi reply missing")
    if "source=whatsapp" not in webhook_payload["replies"][0]["link"]:
        fail("whatsapp claim link missing source")

    health = client.get("/health")
    if health.status_code != 200:
        fail("health check failed")

    logger.info("PASS")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    main()

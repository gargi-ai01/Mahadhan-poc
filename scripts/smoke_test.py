"""End-to-end smoke checks against a running local server."""

from __future__ import annotations

import io
import sys

import httpx

BASE = "http://127.0.0.1:8000"


def fail(message: str) -> None:
    print(f"FAIL: {message}")
    sys.exit(1)


def dummy_file(name: str, size: int = 1200) -> tuple[str, io.BytesIO, str]:
    return name, io.BytesIO(b"x" * size), "image/jpeg"


def main() -> None:
    client = httpx.Client(base_url=BASE, follow_redirects=False, timeout=20.0)

    home = client.get("/")
    if home.status_code != 200 or "Invoice rewards for farmers" not in home.text:
        fail(f"home page {home.status_code}")

    claim = client.get("/claim?ref=INF001")
    if claim.status_code != 200 or "Influencer: Influencer A" not in claim.text:
        fail("claim page did not attribute influencer")

    invoice = dummy_file("urea-invoice.jpg")
    credited = client.post(
        "/api/claim",
        data={
            "farmerName": "Ramesh Patil",
            "pinCode": "411001",
            "mobile": "9876543210",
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
    print("credited", submission["id"], submission["transactionId"], submission["invoiceNumber"])

    duplicate = client.post(
        "/api/claim",
        data={
            "farmerName": "Ramesh Patil",
            "pinCode": "411001",
            "mobile": "9876543210",
            "ref": "INF001",
        },
        files={"invoice": dummy_file("urea-invoice.jpg")},
    )
    dup_payload = duplicate.json()
    if not dup_payload.get("ok") or dup_payload["submission"]["status"] != "REJECTED":
        fail(f"duplicate was not rejected: {duplicate.text}")
    if "Duplicate invoice" not in (dup_payload["submission"].get("rejectionReason") or ""):
        fail("duplicate reason missing")

    rejected = client.post(
        "/api/claim",
        data={
            "farmerName": "Sita Devi",
            "pinCode": "411002",
            "mobile": "9876543211",
        },
        files={"invoice": dummy_file("reject-invoice.jpg")},
    )
    reject_payload = rejected.json()
    if reject_payload["submission"]["status"] != "REJECTED":
        fail(f"reject stub failed: {rejected.text}")

    review = client.post(
        "/api/claim",
        data={
            "farmerName": "Anita More",
            "pinCode": "411003",
            "mobile": "9876543212",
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

    login = client.post("/api/admin/login", json={"password": "mahadhan-admin"})
    if login.status_code != 200 or not login.json().get("ok"):
        fail(f"admin login failed: {login.text}")

    dashboard = client.get("/admin")
    if dashboard.status_code != 200 or "Invoice pipeline" not in dashboard.text:
        fail("admin dashboard failed")
    if "Influencer A" not in dashboard.text:
        fail("leaderboard missing influencer")

    detail = client.get(f"/admin/submissions/{review_id}")
    if detail.status_code != 200 or "Manual review" not in detail.text:
        fail("review detail page missing")

    approved = client.post(
        f"/api/admin/submissions/{review_id}/review",
        json={"decision": "approve", "note": "Looks genuine"},
    )
    if approved.status_code != 200 or approved.json()["submission"]["status"] != "CREDITED":
        fail(f"admin approve failed: {approved.text}")

    webhook_verify = client.get(
        "/api/whatsapp/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "mahadhan-dev-verify",
            "hub.challenge": "12345",
        },
    )
    if webhook_verify.status_code != 200 or webhook_verify.text != "12345":
        fail("whatsapp verify failed")

    webhook = client.post(
        "/api/whatsapp/webhook",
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

    print("PASS")


if __name__ == "__main__":
    main()

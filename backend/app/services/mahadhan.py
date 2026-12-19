import asyncio
import secrets
import string

from app.config import get_settings


def _nanoid(length: int = 10) -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


async def credit_reward_points(*, mobile: str, points: int, submission_id: str) -> dict:
    del submission_id
    settings = get_settings()
    if not settings.mahadhan_api_mock:
        raise RuntimeError("Mahadhan API is not configured yet.")

    await asyncio.sleep(0.15)
    return {
        "ok": True,
        "transactionId": f"MDH-{_nanoid(10)}",
        "mobile": mobile,
        "points": points,
        "message": "Points credited to the registered Mahadhan account.",
    }

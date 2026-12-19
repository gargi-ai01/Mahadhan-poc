def status_badge_class(status: str) -> str:
    if status in {"CREDITED", "APPROVED"}:
        return "badge badge-success"
    if status == "MANUAL_REVIEW":
        return "badge badge-warning"
    if status in {"REJECTED", "CREDIT_FAILED"}:
        return "badge badge-danger"
    return "badge badge-neutral"


def status_label(status: str) -> str:
    return status.replace("_", " ")

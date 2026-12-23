"""
Module: app.core.errors
Purpose: Domain exception hierarchy. Each error carries an HTTP status and a
message that is safe to show the user; internal detail goes to the log only.
"""
from __future__ import annotations


class AppError(Exception):
    """Base for all domain errors in this project."""

    status_code = 500
    default_message = "Something went wrong. Please try again."

    default_code = "generic"

    def __init__(
        self, message: str | None = None, *, detail: str | None = None, code: str | None = None
    ) -> None:
        self.message = message or self.default_message
        # Stable name the farmer pages translate; `message` stays English for admins and logs.
        self.code = code or self.default_code
        self.detail = detail
        super().__init__(detail or self.message)


class InputError(AppError):
    """Input failed a domain invariant."""

    status_code = 422
    default_message = "Some details are missing or invalid."


class PayloadTooLargeError(AppError):
    status_code = 413
    default_message = "The uploaded file is too large."
    default_code = "file_too_large"


class AuthError(AppError):
    """Caller is not authenticated."""

    status_code = 401
    default_message = "Unauthorized."


class NotFoundError(AppError):
    status_code = 404
    default_message = "Not found."


class ConflictError(AppError):
    """The resource is not in a state that allows this action."""

    status_code = 409
    default_message = "This action conflicts with the current state."


class RateLimitError(AppError):
    status_code = 429
    default_message = "Too many attempts. Wait a few minutes and try again."


class UpstreamError(AppError):
    """An external service (OCR, SMS, Mahadhan) failed or is not configured."""

    status_code = 503
    default_message = "A partner service is unavailable. Please try again later."


class OutputParseError(UpstreamError):
    """A model returned output that does not fit the expected schema."""


class LoginRequired(Exception):
    """Raised by page dependencies; the app redirects to the admin login page."""

    def __init__(self, next_path: str) -> None:
        self.next_path = next_path
        super().__init__(next_path)

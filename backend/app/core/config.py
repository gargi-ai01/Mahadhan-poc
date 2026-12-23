"""
Module: app.core.config
Purpose: Typed application settings and the project's filesystem layout.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent

# Development-only credentials. Production start-up refuses them (see validator below).
DEV_ADMIN_PASSWORD = "mahadhan-admin"
DEV_SESSION_SECRET = "mahadhan-dev-session-secret-change-me"
MIN_ADMIN_PASSWORD_LENGTH = 12
MIN_SESSION_SECRET_LENGTH = 32


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_base_url: str = "http://localhost:8000"
    database_url: str = "sqlite:///./dev.db"
    uploads_dir: Path = BACKEND_DIR / "uploads"
    frontend_dir: Path = PROJECT_DIR / "frontend"
    max_upload_bytes: int = 12 * 1024 * 1024

    whatsapp_verify_token: str = "mahadhan-dev-verify"
    # Meta app secret; when set, webhook POSTs must carry a valid X-Hub-Signature-256.
    whatsapp_app_secret: str = ""
    whatsapp_send_enabled: bool = False

    otp_dev_mode: bool = True
    otp_ttl_minutes: int = 10
    otp_max_wrong_attempts: int = 5
    otp_max_sends_per_window: int = 5
    sms_provider_url: str = ""
    sms_provider_token: str = ""

    ai_confidence_threshold: float = 0.7
    # Working days promised to farmers whose bill needs a manual check.
    review_days: int = Field(default=2, ge=1, le=30)
    mahadhan_api_mock: bool = True

    gemini_api_key: str = ""
    # Model identifier is configuration, never a literal in code (ai-applications H2).
    gemini_model: str = "gemini-3.8-flash"
    gemini_timeout_seconds: float = 60.0
    gemini_max_attempts: int = 3
    gemini_repair_retries: int = 2

    admin_password: str = DEV_ADMIN_PASSWORD
    admin_session_secret: str = DEV_SESSION_SECRET
    admin_session_hours: int = 12
    admin_login_max_failures: int = 5
    admin_login_window_minutes: int = 15

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"

    @property
    def sqlalchemy_url(self) -> str:
        """Resolve a relative SQLite path against the backend folder, not the cwd."""
        prefix = "sqlite:///./"
        if self.database_url.startswith(prefix):
            relative = self.database_url.removeprefix(prefix)
            return f"sqlite:///{(BACKEND_DIR / relative).as_posix()}"
        return self.database_url

    @model_validator(mode="after")
    def _refuse_unsafe_production(self) -> Settings:
        if not self.is_production:
            return self
        problems: list[str] = []
        if (
            self.admin_password == DEV_ADMIN_PASSWORD
            or len(self.admin_password) < MIN_ADMIN_PASSWORD_LENGTH
        ):
            problems.append(
                f"ADMIN_PASSWORD must be changed and at least {MIN_ADMIN_PASSWORD_LENGTH} characters"
            )
        if (
            self.admin_session_secret == DEV_SESSION_SECRET
            or len(self.admin_session_secret) < MIN_SESSION_SECRET_LENGTH
        ):
            problems.append(
                f"ADMIN_SESSION_SECRET must be changed and at least {MIN_SESSION_SECRET_LENGTH} characters"
            )
        if self.otp_dev_mode:
            problems.append("OTP_DEV_MODE must be false (it accepts a fixed code)")
        if self.mahadhan_api_mock:
            problems.append("MAHADHAN_API_MOCK must be false (it credits fake points)")
        if not self.whatsapp_app_secret:
            problems.append("WHATSAPP_APP_SECRET must be set (webhook signature check)")
        if problems:
            raise ValueError("Unsafe production settings: " + "; ".join(problems))
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

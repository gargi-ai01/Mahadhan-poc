from functools import lru_cache
from pathlib import Path
from urllib.parse import urlencode, urljoin

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "sqlite:///./dev.db"
    app_base_url: str = "http://localhost:8000"
    whatsapp_verify_token: str = "mahadhan-dev-verify"
    whatsapp_send_enabled: bool = False
    otp_dev_mode: bool = True
    sms_provider_url: str = ""
    sms_provider_token: str = ""
    ai_confidence_threshold: float = 0.7
    mahadhan_api_mock: bool = True
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    admin_password: str = "mahadhan-admin"
    admin_session_secret: str = "mahadhan-dev-session-secret-change-me"
    app_env: str = "development"

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()


def claim_url(
    *,
    source: str | None = None,
    ref: str | None = None,
    campaign: str | None = None,
) -> str:
    settings = get_settings()
    params: dict[str, str] = {}
    if source:
        params["source"] = source
    if ref:
        params["ref"] = ref
    if campaign:
        params["campaign"] = campaign
    url = urljoin(settings.app_base_url.rstrip("/") + "/", "claim")
    if params:
        return f"{url}?{urlencode(params)}"
    return url

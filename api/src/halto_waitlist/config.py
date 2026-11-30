"""Settings, read from environment variables or a local .env file."""

from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # postgresql+asyncpg://user:password@host:5432/db (secret: it holds the password)
    database_url: SecretStr
    # Signs the confirm and unsubscribe links, so no token has to be stored.
    waitlist_secret: SecretStr
    # Where the links in emails point (the site; Caddy sends /api/ here).
    public_url: str = "https://usehalto.com"
    resend_api_key: SecretStr | None = None
    mail_from: str = "Halto <oi@usehalto.com>"
    # Sign-ups per IP per hour before answering 429.
    rate_limit_per_hour: int = 10
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]

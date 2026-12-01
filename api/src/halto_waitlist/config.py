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
    # Owner's panel at /painel (HTTP basic auth). Unset hash: the panel answers 404.
    # Make the hash with `halto-waitlist hash-password` (format scrypt:n:r:p:salt:hash).
    panel_user: str = "halto"
    panel_password_hash: SecretStr | None = None
    # The public Caddy's access log for usehalto.com, mounted read-only.
    access_log_dir: str = "/logs"
    timezone: str = "America/Sao_Paulo"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]

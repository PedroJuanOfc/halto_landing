"""The waitlist table. One table, created at startup; no migration tool needed yet."""

from datetime import UTC, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    MetaData,
    String,
    Table,
    func,
)
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

metadata = MetaData()

# Consent wording shown under the form; bump the version when the text changes.
CONSENT_VERSION = "2026-11-30"

signups = Table(
    "waitlist_signups",
    metadata,
    Column("id", BigInteger, primary_key=True),
    Column("email", String(254), nullable=False, unique=True),
    Column("platform", String(16)),  # ios | android | null (hero form doesn't ask)
    Column("has_trainer", Boolean),
    Column("locale", String(8), nullable=False),
    Column("consent_version", String(16), nullable=False),
    Column("source", String(32)),
    Column("utm_source", String(64)),
    Column("utm_campaign", String(64)),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("confirmation_sent_at", DateTime(timezone=True)),
    Column("confirmed_at", DateTime(timezone=True)),
    Column("unsubscribed_at", DateTime(timezone=True)),
)


def make_engine(url: str) -> AsyncEngine:
    return create_async_engine(url, pool_size=5, pool_pre_ping=True)


async def create_tables(engine: AsyncEngine) -> None:
    async with engine.begin() as conn:
        await conn.run_sync(metadata.create_all)


def now() -> datetime:
    return datetime.now(UTC)

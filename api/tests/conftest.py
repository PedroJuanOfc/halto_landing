"""Shared fixtures: a real Postgres (the formwise dev container, its own test database)."""

import os

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from halto_waitlist.app import create_app
from halto_waitlist.config import Settings
from halto_waitlist.db import create_tables, metadata
from halto_waitlist.mail import Message, NullMailer

ADMIN_URL = os.environ.get(
    "TEST_ADMIN_DATABASE_URL", "postgresql+asyncpg://formwise:formwise@127.0.0.1:5433/postgres"
)
TEST_DB = "halto_landing_test"
TEST_URL = ADMIN_URL.rsplit("/", 1)[0] + f"/{TEST_DB}"
SECRET = "test-secret"


class SpyMailer(NullMailer):
    enabled = True

    async def send(self, to: str, message: Message, unsubscribe_url: str) -> None:
        self.sent.append((to, message))


@pytest.fixture(autouse=True)
async def database():
    admin = create_async_engine(ADMIN_URL, isolation_level="AUTOCOMMIT")
    async with admin.connect() as conn:
        exists = await conn.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": TEST_DB}
        )
        if not exists:
            await conn.execute(text(f'CREATE DATABASE "{TEST_DB}"'))
    await admin.dispose()


@pytest.fixture
async def engine():
    engine = create_async_engine(TEST_URL)
    async with engine.begin() as conn:
        await conn.run_sync(metadata.drop_all)
    await create_tables(engine)
    yield engine
    await engine.dispose()


def settings(**overrides) -> Settings:
    values = {
        "database_url": TEST_URL,
        "waitlist_secret": SECRET,
        "public_url": "https://usehalto.com",
        "rate_limit_per_hour": 10,
    } | overrides
    return Settings(_env_file=None, **values)  # type: ignore[call-arg]


@pytest.fixture
def mailer():
    return SpyMailer()


@pytest.fixture
async def client(engine, mailer):
    app = create_app(settings(), engine=engine, mailer=mailer)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c

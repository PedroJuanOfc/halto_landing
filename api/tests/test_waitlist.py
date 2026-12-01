"""The waitlist API against a real Postgres (the formwise dev container, its own database)."""

import os
from datetime import timedelta

import httpx
import pytest
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import create_async_engine

from halto_waitlist.app import create_app
from halto_waitlist.config import Settings
from halto_waitlist.db import create_tables, metadata, now, signups
from halto_waitlist.mail import Message, NullMailer, confirmation_message, link, sign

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


async def rows(engine):
    async with engine.connect() as conn:
        return (await conn.execute(select(signups))).all()


async def test_sign_up_stores_and_sends_confirmation(client, engine, mailer):
    r = await client.post(
        "/api/waitlist",
        json={
            "email": " Pedro@Example.com ",
            "platform": "ios",
            "has_trainer": True,
            "locale": "pt",
        },
    )
    assert r.status_code == 202
    assert r.json() == {"ok": True, "confirm_email": True}
    [row] = await rows(engine)
    assert row.email == "pedro@example.com"
    assert row.platform == "ios"
    assert row.has_trainer is True
    assert row.consent_version
    assert row.confirmed_at is None
    [(to, message)] = mailer.sent
    assert to == "pedro@example.com"
    assert "Confirme" in message.subject
    url = f"/api/waitlist/confirm?id={row.id}&t={sign(SECRET, 'confirm', row.id)}"
    assert url in message.text
    assert url.replace("&", "&amp;") in message.html
    [row] = await rows(engine)
    assert row.confirmation_sent_at is not None


async def test_same_answer_for_known_email_and_no_second_email_right_away(client, engine, mailer):
    first = await client.post("/api/waitlist", json={"email": "a@example.com", "locale": "en"})
    again = await client.post(
        "/api/waitlist", json={"email": "a@example.com", "platform": "android", "locale": "en"}
    )
    assert first.status_code == again.status_code == 202
    assert first.json() == again.json()
    [row] = await rows(engine)
    assert row.platform == "android"  # the second form filled in what the first didn't ask
    assert len(mailer.sent) == 1


async def test_second_sign_up_keeps_answers_it_doesnt_repeat(client, engine):
    await client.post(
        "/api/waitlist", json={"email": "b@example.com", "platform": "ios", "has_trainer": False}
    )
    await client.post("/api/waitlist", json={"email": "b@example.com"})
    [row] = await rows(engine)
    assert row.platform == "ios"
    assert row.has_trainer is False


async def test_honeypot_is_accepted_but_not_stored(client, engine, mailer):
    r = await client.post("/api/waitlist", json={"email": "bot@example.com", "website": "x"})
    assert r.status_code == 202
    assert await rows(engine) == []
    assert mailer.sent == []


async def test_bad_email_is_rejected(client, engine):
    r = await client.post("/api/waitlist", json={"email": "not-an-email"})
    assert r.status_code == 422
    assert await rows(engine) == []


async def test_rate_limit_per_ip(engine, mailer):
    app = create_app(settings(rate_limit_per_hour=2), engine=engine, mailer=mailer)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        headers = {"X-Forwarded-For": "203.0.113.9"}
        codes = [
            (
                await c.post("/api/waitlist", json={"email": f"r{i}@example.com"}, headers=headers)
            ).status_code
            for i in range(3)
        ]
        other = await c.post(
            "/api/waitlist",
            json={"email": "z@example.com"},
            headers={"X-Forwarded-For": "198.51.100.1"},
        )
    assert codes == [202, 202, 429]
    assert other.status_code == 202


async def test_confirm_link(client, engine):
    await client.post("/api/waitlist", json={"email": "c@example.com", "locale": "en"})
    [row] = await rows(engine)
    url = link("http://test", SECRET, "confirm", row.id)
    r = await client.get(url.removeprefix("http://test"))
    assert r.status_code == 303
    assert r.headers["location"] == "/en/lista/confirmado/"
    [row] = await rows(engine)
    assert row.confirmed_at is not None


async def test_confirm_with_wrong_token(client, engine):
    await client.post("/api/waitlist", json={"email": "d@example.com"})
    [row] = await rows(engine)
    r = await client.get(f"/api/waitlist/confirm?id={row.id}&t=deadbeef")
    assert r.status_code == 303
    assert r.headers["location"] == "/lista/link-invalido/"
    [row] = await rows(engine)
    assert row.confirmed_at is None


async def test_unsubscribe_and_rejoin(client, engine):
    await client.post("/api/waitlist", json={"email": "e@example.com"})
    [row] = await rows(engine)
    path = link("http://test", SECRET, "unsubscribe", row.id).removeprefix("http://test")
    r = await client.post(path)
    assert r.status_code == 303
    assert r.headers["location"] == "/lista/saiu/"
    [row] = await rows(engine)
    assert row.unsubscribed_at is not None
    await client.post("/api/waitlist", json={"email": "e@example.com"})
    [row] = await rows(engine)
    assert row.unsubscribed_at is None


async def test_no_email_without_a_provider(engine):
    quiet = NullMailer()
    app = create_app(settings(), engine=engine, mailer=quiet)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        r = await c.post("/api/waitlist", json={"email": "f@example.com"})
    assert r.status_code == 202
    assert r.json() == {"ok": True, "confirm_email": False}
    assert quiet.sent == []
    [row] = await rows(engine)
    assert row.confirmation_sent_at is None


async def test_confirmation_is_sent_again_after_an_hour(client, engine, mailer):
    await client.post("/api/waitlist", json={"email": "g@example.com"})
    async with engine.begin() as conn:
        await conn.execute(update(signups).values(confirmation_sent_at=now() - timedelta(hours=2)))
    await client.post("/api/waitlist", json={"email": "g@example.com"})
    assert len(mailer.sent) == 2


async def test_region_tagged_locale_is_accepted(client, engine):
    # The site once sent "pt-BR", and the API answered 422 to every sign-up from the page.
    r = await client.post("/api/waitlist", json={"email": "h@example.com", "locale": "pt-BR"})
    assert r.status_code == 202
    r = await client.post("/api/waitlist", json={"email": "i@example.com", "locale": "en-US"})
    assert r.status_code == 202
    locales = {row.email: row.locale for row in await rows(engine)}
    assert locales == {"h@example.com": "pt", "i@example.com": "en"}


def test_confirmation_email_in_english_escapes_links():
    message = confirmation_message(
        "en", "https://x.test/confirm?id=1&t=a", "https://x.test/unsub?id=1&t=b", "https://x.test"
    )
    assert message.subject.startswith("Confirm")
    assert 'href="https://x.test/confirm?id=1&amp;t=a"' in message.html
    assert "https://x.test/email/logo.png" in message.html
    assert "Leave the list" in message.html
    assert "https://x.test/unsub?id=1&t=b" in message.text

"""HTTP API: POST /api/waitlist, and the confirm and unsubscribe links from the email.

The answer to a sign-up is always 202 with the same body, so the page can't be used to find
out whether an address is already on the list.
"""

import logging
import re
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from typing import Literal

import uvicorn
from fastapi import BackgroundTasks, FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncEngine

from .config import Settings, get_settings
from .db import CONSENT_VERSION, create_tables, make_engine, now, signups
from .mail import Mailer, NullMailer, ResendMailer, confirmation_message, link, verify
from .panel import panel_router

log = logging.getLogger(__name__)

EMAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
# Don't send a second confirmation to the same address sooner than this.
RESEND_AFTER_SECONDS = 3600


class SignUp(BaseModel):
    email: str = Field(max_length=254)
    platform: Literal["ios", "android"] | None = None
    has_trainer: bool | None = None
    # "pt" or "en"; region tags like "pt-BR" or "en-US" are accepted and shortened.
    locale: str = Field(default="pt", max_length=16)
    source: str | None = Field(default=None, max_length=32)
    utm_source: str | None = Field(default=None, max_length=64)
    utm_campaign: str | None = Field(default=None, max_length=64)
    # Honeypot: hidden from people, filled in by bots.
    website: str | None = None

    @field_validator("locale")
    @classmethod
    def short_locale(cls, value: str) -> str:
        return "en" if value.lower().startswith("en") else "pt"


class RateLimiter:
    """Sliding window per client IP, in memory (one API process)."""

    def __init__(self, per_hour: int) -> None:
        self.per_hour = per_hour
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        stamp = time.monotonic()
        hits = self._hits[key]
        while hits and stamp - hits[0] > 3600:
            hits.popleft()
        if len(hits) >= self.per_hour:
            return False
        hits.append(stamp)
        return True


def client_ip(request: Request) -> str:
    # Only Caddy can reach the API, and it sets X-Forwarded-For to the real client first.
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def create_app(
    settings: Settings | None = None,
    engine: AsyncEngine | None = None,
    mailer: Mailer | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    engine = engine or make_engine(settings.database_url.get_secret_value())
    if mailer is None:
        key = settings.resend_api_key
        mailer = ResendMailer(key.get_secret_value(), settings.mail_from) if key else NullMailer()
    secret = settings.waitlist_secret.get_secret_value()
    limiter = RateLimiter(settings.rate_limit_per_hour)
    # Same body for every address; it only says whether a confirmation email goes out at all,
    # so the page doesn't tell people to check an inbox when nothing is sent.
    accepted = {"ok": True, "confirm_email": mailer.enabled}

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        await create_tables(engine)
        if not mailer.enabled:
            log.warning("No RESEND_API_KEY: sign-ups are stored unconfirmed, nothing is emailed")
        yield
        await engine.dispose()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.engine = engine
    app.state.mailer = mailer

    async def send_confirmation(signup_id: int, email: str, locale: str) -> None:
        confirm = link(settings.public_url, secret, "confirm", signup_id)
        leave = link(settings.public_url, secret, "unsubscribe", signup_id)
        message = confirmation_message(locale, confirm, leave, settings.public_url)
        try:
            await mailer.send(email, message, leave)
        except Exception:
            log.exception("Confirmation email for sign-up %s failed", signup_id)
            return
        async with engine.begin() as conn:
            await conn.execute(
                update(signups).where(signups.c.id == signup_id).values(confirmation_sent_at=now())
            )

    @app.post("/api/waitlist", status_code=202)
    async def sign_up(body: SignUp, request: Request, tasks: BackgroundTasks):
        if not limiter.allow(client_ip(request)):
            return JSONResponse({"ok": False}, status_code=429)
        email = body.email.strip().lower()
        if body.website or not EMAIL.match(email):
            # Bots get the same answer as people; a typo is caught by the page first.
            return accepted if body.website else JSONResponse({"ok": False}, status_code=422)

        values = {
            "email": email,
            "platform": body.platform,
            "has_trainer": body.has_trainer,
            "locale": body.locale,
            "consent_version": CONSENT_VERSION,
            "source": body.source,
            "utm_source": body.utm_source,
            "utm_campaign": body.utm_campaign,
        }
        stmt = insert(signups).values(**values)
        # Signing up again fills in what the first form didn't ask and rejoins the list.
        stmt = stmt.on_conflict_do_update(
            index_elements=[signups.c.email],
            set_={
                "platform": func.coalesce(stmt.excluded.platform, signups.c.platform),
                "has_trainer": func.coalesce(stmt.excluded.has_trainer, signups.c.has_trainer),
                "unsubscribed_at": None,
            },
        ).returning(
            signups.c.id,
            signups.c.locale,
            signups.c.confirmed_at,
            signups.c.confirmation_sent_at,
        )
        async with engine.begin() as conn:
            row = (await conn.execute(stmt)).one()

        recently_sent = (
            row.confirmation_sent_at is not None
            and (now() - row.confirmation_sent_at).total_seconds() < RESEND_AFTER_SECONDS
        )
        if mailer.enabled and row.confirmed_at is None and not recently_sent:
            tasks.add_task(send_confirmation, row.id, email, row.locale)
        return accepted

    def landing(locale: str, page: str) -> str:
        prefix = "/en" if locale == "en" else ""
        return f"{prefix}/lista/{page}/"

    @app.get("/api/waitlist/confirm")
    async def confirm(id: int, t: str):
        if not verify(secret, "confirm", id, t):
            return RedirectResponse("/lista/link-invalido/", status_code=303)
        async with engine.begin() as conn:
            row = (
                await conn.execute(select(signups.c.locale).where(signups.c.id == id))
            ).one_or_none()
            if row is None:
                return RedirectResponse("/lista/link-invalido/", status_code=303)
            await conn.execute(
                update(signups)
                .where(signups.c.id == id, signups.c.confirmed_at.is_(None))
                .values(confirmed_at=now())
            )
        return RedirectResponse(landing(row.locale, "confirmado"), status_code=303)

    @app.get("/api/waitlist/unsubscribe")
    @app.post("/api/waitlist/unsubscribe")
    async def unsubscribe(id: int, t: str):
        # POST is for one-click unsubscribe from mail clients (RFC 8058).
        if not verify(secret, "unsubscribe", id, t):
            return RedirectResponse("/lista/link-invalido/", status_code=303)
        async with engine.begin() as conn:
            row = (
                await conn.execute(select(signups.c.locale).where(signups.c.id == id))
            ).one_or_none()
            if row is None:
                return RedirectResponse("/lista/link-invalido/", status_code=303)
            await conn.execute(
                update(signups)
                .where(signups.c.id == id, signups.c.unsubscribed_at.is_(None))
                .values(unsubscribed_at=now())
            )
        return RedirectResponse(landing(row.locale, "saiu"), status_code=303)

    app.include_router(panel_router(settings, engine, client_ip))

    @app.get("/api/health")
    async def health():
        return {"ok": True}

    return app


def main() -> None:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level, format="%(levelname)s %(name)s: %(message)s")
    uvicorn.run(
        create_app(settings),
        host="0.0.0.0",
        port=8000,
        proxy_headers=True,
        forwarded_allow_ips="*",
        access_log=False,
    )

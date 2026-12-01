"""halto-waitlist: counts, CSV export, and confirmation emails for sign-ups made before Resend.

halto-waitlist stats
halto-waitlist export > list.csv
halto-waitlist send-pending
halto-waitlist resend someone@example.com   # the confirmation email again, to one sign-up
halto-waitlist hash-password   # reads a password (hidden, or from stdin), prints its hash
"""

import argparse
import asyncio
import csv
import getpass
import sys

from sqlalchemy import func, select, update

from .config import get_settings
from .db import create_tables, make_engine, now, signups
from .mail import ResendMailer, confirmation_message, link
from .panel import hash_password

active = signups.c.unsubscribed_at.is_(None)


async def stats() -> None:
    engine = make_engine(get_settings().database_url.get_secret_value())
    await create_tables(engine)
    async with engine.connect() as conn:
        total = await conn.scalar(select(func.count()).where(active))
        confirmed = await conn.scalar(
            select(func.count()).where(active, signups.c.confirmed_at.is_not(None))
        )
        left = await conn.scalar(select(func.count()).where(~active))
        print(f"On the list: {total} ({confirmed} confirmed), left: {left}")
        for column, label in (
            (signups.c.platform, "Phone"),
            (signups.c.has_trainer, "Trains with a personal trainer"),
            (signups.c.locale, "Language"),
            (signups.c.source, "Form"),
            (signups.c.utm_source, "utm_source"),
        ):
            rows = await conn.execute(
                select(column, func.count()).where(active).group_by(column).order_by(column)
            )
            parts = ", ".join(f"{value if value is not None else '-'}: {n}" for value, n in rows)
            print(f"{label}: {parts or '-'}")
    await engine.dispose()


async def export() -> None:
    engine = make_engine(get_settings().database_url.get_secret_value())
    writer = csv.writer(sys.stdout)
    writer.writerow(["email", "platform", "has_trainer", "locale", "created_at", "confirmed_at"])
    async with engine.connect() as conn:
        rows = await conn.execute(
            select(
                signups.c.email,
                signups.c.platform,
                signups.c.has_trainer,
                signups.c.locale,
                signups.c.created_at,
                signups.c.confirmed_at,
            )
            .where(active, signups.c.confirmed_at.is_not(None))
            .order_by(signups.c.created_at)
        )
        for row in rows:
            writer.writerow(row)
    await engine.dispose()


async def send_pending() -> None:
    settings = get_settings()
    if not settings.resend_api_key:
        print("RESEND_API_KEY isn't set; nothing to send with.", file=sys.stderr)
        raise SystemExit(1)
    mailer = ResendMailer(settings.resend_api_key.get_secret_value(), settings.mail_from)
    secret = settings.waitlist_secret.get_secret_value()
    engine = make_engine(settings.database_url.get_secret_value())
    async with engine.connect() as conn:
        rows = (
            await conn.execute(
                select(signups.c.id, signups.c.email, signups.c.locale).where(
                    active,
                    signups.c.confirmed_at.is_(None),
                    signups.c.confirmation_sent_at.is_(None),
                )
            )
        ).all()
    sent = 0
    for row in rows:
        confirm = link(settings.public_url, secret, "confirm", row.id)
        leave = link(settings.public_url, secret, "unsubscribe", row.id)
        message = confirmation_message(row.locale, confirm, leave, settings.public_url)
        await mailer.send(row.email, message, leave)
        async with engine.begin() as conn:
            await conn.execute(
                update(signups).where(signups.c.id == row.id).values(confirmation_sent_at=now())
            )
        sent += 1
        await asyncio.sleep(0.6)  # Resend allows 2 requests per second
    print(f"Sent {sent} confirmation emails.")
    await engine.dispose()


async def resend(email: str) -> None:
    settings = get_settings()
    if not settings.resend_api_key:
        print("RESEND_API_KEY isn't set; nothing to send with.", file=sys.stderr)
        raise SystemExit(1)
    engine = make_engine(settings.database_url.get_secret_value())
    async with engine.connect() as conn:
        row = (
            await conn.execute(
                select(signups.c.id, signups.c.email, signups.c.locale).where(
                    signups.c.email == email.strip().lower()
                )
            )
        ).one_or_none()
    await engine.dispose()
    if row is None:
        print("Not on the list.", file=sys.stderr)
        raise SystemExit(1)
    secret = settings.waitlist_secret.get_secret_value()
    confirm = link(settings.public_url, secret, "confirm", row.id)
    leave = link(settings.public_url, secret, "unsubscribe", row.id)
    mailer = ResendMailer(settings.resend_api_key.get_secret_value(), settings.mail_from)
    message = confirmation_message(row.locale, confirm, leave, settings.public_url)
    await mailer.send(row.email, message, leave)
    print("Sent.")


def hash_password_command() -> None:
    """For PANEL_PASSWORD_HASH. Piped input is read as is, so a script can pass it along."""
    if sys.stdin.isatty():
        password = getpass.getpass("Panel password: ")
        if password != getpass.getpass("Again: "):
            print("The passwords don't match.", file=sys.stderr)
            raise SystemExit(1)
    else:
        password = sys.stdin.read().rstrip("\n")
    if len(password) < 12:
        print("Use at least 12 characters.", file=sys.stderr)
        raise SystemExit(1)
    print(hash_password(password))


def main() -> None:
    parser = argparse.ArgumentParser(prog="halto-waitlist")
    parser.add_argument(
        "command", choices=["stats", "export", "send-pending", "resend", "hash-password"]
    )
    parser.add_argument("email", nargs="?")
    args = parser.parse_args()
    if args.command == "hash-password":
        hash_password_command()
        return
    if args.command == "resend":
        if not args.email:
            parser.error("resend needs an email")
        asyncio.run(resend(args.email))
        return
    command = {"stats": stats, "export": export, "send-pending": send_pending}[args.command]
    asyncio.run(command())

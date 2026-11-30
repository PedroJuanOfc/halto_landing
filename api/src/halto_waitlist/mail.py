"""Signed links and the confirmation email (Resend in production, nothing in development)."""

import hashlib
import hmac
import logging
from typing import Protocol

import httpx

log = logging.getLogger(__name__)

RESEND_URL = "https://api.resend.com/emails"


def sign(secret: str, purpose: str, signup_id: int) -> str:
    """A token for one purpose ("confirm", "unsubscribe") and one sign-up."""
    message = f"{purpose}:{signup_id}".encode()
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()[:32]


def verify(secret: str, purpose: str, signup_id: int, token: str) -> bool:
    return hmac.compare_digest(sign(secret, purpose, signup_id), token)


def link(base: str, secret: str, purpose: str, signup_id: int) -> str:
    token = sign(secret, purpose, signup_id)
    return f"{base.rstrip('/')}/api/waitlist/{purpose}?id={signup_id}&t={token}"


def confirmation_message(locale: str, confirm_url: str, unsubscribe_url: str) -> tuple[str, str]:
    """(subject, plain text body) in the visitor's language."""
    if locale.startswith("pt"):
        return (
            "Confirme seu e-mail na lista do Halto",
            "Oi! Falta um clique para entrar na lista de espera do Halto:\n\n"
            f"{confirm_url}\n\n"
            "Quando o app sair, eu te aviso por aqui, com o seu mês grátis. "
            "Nada além disso.\n\n"
            "Se não foi você, ignore este e-mail ou saia da lista:\n"
            f"{unsubscribe_url}\n\n"
            "Halto · usehalto.com",
        )
    return (
        "Confirm your email for the Halto waitlist",
        "Hi! One click left to join the Halto waitlist:\n\n"
        f"{confirm_url}\n\n"
        "When the app comes out I'll let you know here, with your free month. Nothing else.\n\n"
        "If this wasn't you, ignore this email or leave the list:\n"
        f"{unsubscribe_url}\n\n"
        "Halto · usehalto.com",
    )


class Mailer(Protocol):
    enabled: bool

    async def send(self, to: str, subject: str, text: str, unsubscribe_url: str) -> None: ...


class NullMailer:
    """No email provider yet: sign-ups wait unconfirmed until `halto-waitlist send-pending`."""

    enabled = False

    def __init__(self) -> None:
        self.sent: list[tuple[str, str, str]] = []

    async def send(self, to: str, subject: str, text: str, unsubscribe_url: str) -> None:
        self.sent.append((to, subject, text))


class ResendMailer:
    """Sends through Resend's HTTP API (https://resend.com/docs/api-reference/emails)."""

    enabled = True

    def __init__(self, api_key: str, sender: str, client: httpx.AsyncClient | None = None) -> None:
        self._api_key = api_key
        self._sender = sender
        self._client = client or httpx.AsyncClient(timeout=10)

    async def send(self, to: str, subject: str, text: str, unsubscribe_url: str) -> None:
        response = await self._client.post(
            RESEND_URL,
            headers={"Authorization": f"Bearer {self._api_key}"},
            json={
                "from": self._sender,
                "to": [to],
                "subject": subject,
                "text": text,
                "headers": {"List-Unsubscribe": f"<{unsubscribe_url}>"},
            },
        )
        if response.status_code >= 300:
            log.error("Resend answered %s", response.status_code)
            response.raise_for_status()

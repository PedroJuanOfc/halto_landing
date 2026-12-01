"""Signed links and the confirmation email (Resend in production, nothing in development)."""

import hashlib
import hmac
import logging
from dataclasses import dataclass
from html import escape
from importlib.resources import files
from string import Template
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


@dataclass(frozen=True)
class Message:
    subject: str
    text: str
    html: str


_COPY = {
    "pt": {
        "subject": "Confirme seu e-mail na lista do Halto",
        "preheader": "Falta um clique para entrar na lista de espera.",
        "title": "Falta um clique.",
        "lead": "Confirme seu e-mail para entrar na lista de espera do Halto, o app para "
        "registrar o treino falando.",
        "button": "Confirmar meu e-mail",
        "promise": "Quando o Halto sair, eu te aviso por aqui, com o seu mês grátis. "
        "Nada além disso.",
        "fallback": "Se o botão não abrir, copie este link no navegador:",
        "why": "Você recebeu este e-mail porque este endereço entrou na lista de espera em "
        "usehalto.com. Não foi você?",
        "leave": "Sair da lista",
        "text_hello": "Oi! Falta um clique para entrar na lista de espera do Halto:",
        "text_leave": "Se não foi você, ignore este e-mail ou saia da lista:",
    },
    "en": {
        "subject": "Confirm your email for the Halto waitlist",
        "preheader": "One click left to join the waitlist.",
        "title": "One click left.",
        "lead": "Confirm your email to join the waitlist for Halto, the app that logs your "
        "workout by voice.",
        "button": "Confirm my email",
        "promise": "When Halto comes out I'll let you know here, with your free month. "
        "Nothing else.",
        "fallback": "If the button doesn't open, copy this link into your browser:",
        "why": "You got this email because this address joined the waitlist at usehalto.com. "
        "Wasn't you?",
        "leave": "Leave the list",
        "text_hello": "Hi! One click left to join the Halto waitlist:",
        "text_leave": "If this wasn't you, ignore this email or leave the list:",
    },
}

_TEMPLATE = Template(
    files("halto_waitlist").joinpath("templates/confirmation.html").read_text(encoding="utf-8")
)


def confirmation_message(
    locale: str, confirm_url: str, unsubscribe_url: str, assets_url: str = "https://usehalto.com"
) -> Message:
    """The confirmation email in the visitor's language: HTML plus a plain-text fallback."""
    c = _COPY["en" if locale.startswith("en") else "pt"]
    text = (
        f"{c['text_hello']}\n\n{confirm_url}\n\n{c['promise']}\n\n"
        f"{c['text_leave']}\n{unsubscribe_url}\n\nHalto · usehalto.com"
    )
    e = {k: escape(v) for k, v in c.items()}
    confirm, leave = escape(confirm_url), escape(unsubscribe_url)
    assets = escape(assets_url.rstrip("/"))
    html = _TEMPLATE.substitute(
        lang="en" if locale.startswith("en") else "pt-BR",
        subject=e["subject"],
        preheader=e["preheader"],
        title=e["title"],
        lead=e["lead"],
        button=e["button"],
        promise=e["promise"],
        fallback=e["fallback"],
        why=e["why"],
        leave_label=e["leave"],
        confirm=confirm,
        leave=leave,
        assets=assets,
    )
    return Message(c["subject"], text, html)


class Mailer(Protocol):
    enabled: bool

    async def send(self, to: str, message: Message, unsubscribe_url: str) -> None: ...


class NullMailer:
    """No email provider yet: sign-ups wait unconfirmed until `halto-waitlist send-pending`."""

    enabled = False

    def __init__(self) -> None:
        self.sent: list[tuple[str, Message]] = []

    async def send(self, to: str, message: Message, unsubscribe_url: str) -> None:
        self.sent.append((to, message))


class ResendMailer:
    """Sends through Resend's HTTP API (https://resend.com/docs/api-reference/emails)."""

    enabled = True

    def __init__(self, api_key: str, sender: str, client: httpx.AsyncClient | None = None) -> None:
        self._api_key = api_key
        self._sender = sender
        self._client = client or httpx.AsyncClient(timeout=10)

    async def send(self, to: str, message: Message, unsubscribe_url: str) -> None:
        response = await self._client.post(
            RESEND_URL,
            headers={"Authorization": f"Bearer {self._api_key}"},
            json={
                "from": self._sender,
                "to": [to],
                "subject": message.subject,
                "text": message.text,
                "html": message.html,
                "headers": {"List-Unsubscribe": f"<{unsubscribe_url}>"},
            },
        )
        if response.status_code >= 300:
            log.error("Resend answered %s", response.status_code)
            response.raise_for_status()

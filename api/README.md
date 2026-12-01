# Halto waitlist API

A small FastAPI service behind `usehalto.com/api/`: sign-ups with double opt-in, confirmation
and unsubscribe links, and a command to count and export the list.

```bash
uv run pytest && uv run ruff check . && uv run ruff format --check .
uv run halto-waitlist stats          # counts: iOS vs Android, trains with a personal trainer
uv run halto-waitlist export > list.csv   # confirmed, not unsubscribed
uv run halto-waitlist send-pending   # confirmation emails for sign-ups made before Resend
uv run halto-waitlist hash-password  # hash for PANEL_PASSWORD_HASH (owner's panel)
```

The owner's panel lives at `/painel` (`panel.py`): the waitlist and visit counts read from the
public Caddy's access log (`visits.py`), behind HTTP basic auth. See `../infra/README.md`.

Settings come from the environment (see `.env.example`). Without `RESEND_API_KEY` sign-ups are
stored unconfirmed and no email is sent; run `send-pending` once Resend is set up.

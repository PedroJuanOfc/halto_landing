"""The owner's panel at /painel: waitlist and site visits on one page, behind HTTP basic auth.

The page copy is Portuguese (the owner reads it); it is server-rendered HTML with no scripts.
"""

import asyncio
import base64
import csv
import hashlib
import hmac
import io
import secrets
import time
from collections import Counter, defaultdict, deque
from datetime import date, datetime, timedelta
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine

from . import visits
from .config import Settings
from .db import signups

SCRYPT_N, SCRYPT_R, SCRYPT_P = 2**14, 8, 1
# Wrong passwords per IP per 15 minutes before answering 429.
MAX_FAILURES = 10
FAILURE_WINDOW = 900
VISITS_CACHE_SECONDS = 60
NO_STORE = {
    "Cache-Control": "no-store",
    "X-Robots-Tag": "noindex, nofollow",
    "Referrer-Policy": "no-referrer",
}


def hash_password(password: str) -> str:
    """scrypt:n:r:p:salt:hash, with no `$` so it survives a docker compose .env file."""
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode(), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=32
    )
    return f"scrypt:{SCRYPT_N}:{SCRYPT_R}:{SCRYPT_P}:{salt.hex()}:{digest.hex()}"


def check_password(password: str, stored: str) -> bool:
    try:
        kind, n, r, p, salt, digest = stored.split(":")
        if kind != "scrypt":
            return False
        computed = hashlib.scrypt(
            password.encode(),
            salt=bytes.fromhex(salt),
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(digest) // 2,
        )
    except ValueError:
        return False
    return hmac.compare_digest(computed.hex(), digest)


class FailureLimiter:
    """Wrong passwords per client IP, in memory (one API process)."""

    def __init__(self, limit: int = MAX_FAILURES, window: float = FAILURE_WINDOW) -> None:
        self.limit = limit
        self.window = window
        self._fails: dict[str, deque[float]] = defaultdict(deque)

    def blocked(self, key: str) -> bool:
        fails = self._fails[key]
        stamp = time.monotonic()
        while fails and stamp - fails[0] > self.window:
            fails.popleft()
        return len(fails) >= self.limit

    def fail(self, key: str) -> None:
        self._fails[key].append(time.monotonic())


def basic_credentials(request: Request) -> tuple[str, str] | None:
    header = request.headers.get("authorization", "")
    scheme, _, value = header.partition(" ")
    if scheme.lower() != "basic" or not value:
        return None
    try:
        user, sep, password = base64.b64decode(value).decode().partition(":")
    except (ValueError, UnicodeDecodeError):
        return None
    return (user, password) if sep else None


# ---------------------------------------------------------------------------------------------
# Page


PLATFORM = {"ios": "iPhone", "android": "Android"}
MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

STYLE = """
:root { color-scheme: dark; --ground:#03301a; --raised:#0a4227; --raised-high:#135233;
  --cream:#fbf5e9; --soft:#a9bfa9; --lime:#ccfc4f; --teal:#33a6a0; --line:rgb(251 245 233/.1); }
* { box-sizing: border-box; }
body { margin:0; background:var(--ground); color:var(--cream);
  font:15px/1.45 -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif; }
main { max-width:1100px; margin:0 auto; padding:24px 16px 64px; }
header { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:baseline;
  gap:8px; margin-bottom:24px; }
h1 { font-size:28px; font-weight:800; letter-spacing:-.02em; margin:0; }
h1 span { color:var(--lime); }
h2 { font-size:13px; font-weight:700; letter-spacing:.08em; text-transform:uppercase;
  color:var(--soft); margin:40px 0 12px; }
.muted { color:var(--soft); font-size:13px; }
.tiles { display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:10px; }
.tile { background:var(--raised); border-radius:16px; padding:14px 16px; }
.tile b { display:block; font-size:30px; font-weight:800; font-variant-numeric:tabular-nums;
  letter-spacing:-.02em; }
.tile small { color:var(--soft); font-size:13px; }
.card { background:var(--raised); border-radius:16px; padding:16px; }
.grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(240px, 1fr)); gap:10px; }
.bars { position:relative; display:flex; align-items:flex-end; gap:2px; height:140px;
  padding-top:18px; border-bottom:1px solid var(--line); }
.bars .col { flex:1; height:100%; display:flex; align-items:flex-end; }
.bars .col:hover .bar { opacity:.75; }
.bars .bar { width:100%; background:var(--lime); border-radius:3px 3px 0 0; }
.bars .bar.signup { background:var(--teal); }
.bars .peak { position:absolute; top:0; right:0; font-size:12px; color:var(--soft);
  border-bottom:1px dashed var(--line); width:100%; text-align:right; }
.axis { display:flex; justify-content:space-between; font-size:12px; color:var(--soft);
  margin-top:6px; }
table { width:100%; border-collapse:collapse; font-variant-numeric:tabular-nums; }
th, td { text-align:left; padding:8px 10px; border-bottom:1px solid var(--line);
  white-space:nowrap; }
th { color:var(--soft); font-weight:600; font-size:12px; text-transform:uppercase;
  letter-spacing:.06em; }
td.num, th.num { text-align:right; }
.scroll { overflow-x:auto; }
.pill { display:inline-block; padding:2px 8px; border-radius:999px; font-size:12px;
  font-weight:600; background:var(--raised-high); }
.pill.ok { background:var(--lime); color:var(--ground); }
.pill.left { background:transparent; border:1px solid var(--line); color:var(--soft); }
details summary { cursor:pointer; color:var(--soft); font-size:13px; margin-top:10px; }
a { color:var(--lime); }
.note { border-left:3px solid var(--lime); padding:8px 12px; background:var(--raised);
  border-radius:0 12px 12px 0; margin-bottom:16px; }
"""


def day_label(d: date) -> str:
    return f"{d.day} {MONTHS[d.month - 1]}"


def fmt_dt(value: datetime | None, tz: ZoneInfo) -> str:
    if value is None:
        return "—"
    local = value.astimezone(tz)
    return f"{local:%d/%m %H:%M}"


def plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def bar_chart(days: list[date], values: dict[date, int], label: str, css: str) -> str:
    """One series, one hue, as HTML columns so labels keep their size on any screen.

    Each day has a tooltip (title) and the table under the first chart repeats the numbers.
    """
    peak = max(values.values(), default=0)
    scale_max = max(peak, 1)
    columns = "".join(
        f'<div class="col" title="{day_label(d)}: {values.get(d, 0)} {escape(label)}">'
        f'<div class="bar {css}" style="height:{100 * values.get(d, 0) / scale_max:.1f}%">'
        "</div></div>"
        for d in days
    )
    middle = days[len(days) // 2]
    return (
        f'<div class="bars" role="img" aria-label="{escape(label)} por dia, máximo {peak}">'
        f'<span class="peak">{peak}</span>{columns}</div>'
        f'<div class="axis"><span>{day_label(days[0])}</span><span>{day_label(middle)}</span>'
        f"<span>{day_label(days[-1])}</span></div>"
    )


def counter_table(counts: Counter[str], heading: str, empty: str = "Nada ainda") -> str:
    if not counts:
        return f'<p class="muted">{empty}</p>'
    rows = "".join(
        f'<tr><td>{escape(str(k))}</td><td class="num">{n}</td></tr>'
        for k, n in counts.most_common(10)
    )
    return (
        f'<table><thead><tr><th>{escape(heading)}</th><th class="num">Qtd.</th></tr></thead>'
        f"<tbody>{rows}</tbody></table>"
    )


def status_of(row) -> tuple[str, str]:
    if row.unsubscribed_at is not None:
        return "saiu", "left"
    if row.confirmed_at is not None:
        return "confirmado", "ok"
    return "pendente", ""


def render(rows: list, stats: visits.VisitStats, tz: ZoneInfo, now: datetime) -> str:
    today = now.date()
    active = [r for r in rows if r.unsubscribed_at is None]
    confirmed = [r for r in active if r.confirmed_at is not None]
    left = len(rows) - len(active)
    week_start = today - timedelta(days=6)
    new_week = [r for r in active if r.created_at.astimezone(tz).date() >= week_start]
    people_week = stats.total_visitors(7)
    conversion = (
        f"{100 * len(new_week) / people_week:.1f}%".replace(".", ",") if people_week else "—"
    )

    signups_per_day: Counter[date] = Counter(r.created_at.astimezone(tz).date() for r in rows)

    tiles = [
        (stats.total_visitors(1), "pessoas no site hoje"),
        (people_week, "pessoas em 7 dias"),
        (stats.total_visitors(30), "pessoas em 30 dias"),
        (len(active), "na lista de espera"),
        (len(confirmed), "confirmaram o email"),
        (conversion, "visitantes que entraram na lista (7 dias)"),
    ]
    tiles_html = "".join(f"<div class='tile'><b>{v}</b><small>{t}</small></div>" for v, t in tiles)

    day_rows = "".join(
        f"<tr><td>{day_label(d)}</td><td class='num'>{stats.visitors_per_day[d]}</td>"
        f"<td class='num'>{stats.views_per_day[d]}</td>"
        f"<td class='num'>{signups_per_day.get(d, 0)}</td></tr>"
        for d in reversed(stats.days)
    )

    note = ""
    if not stats.log_found:
        note = (
            "<p class='note'>O registro de acessos do servidor não está disponível, então as "
            "visitas aparecem zeradas.</p>"
        )

    breakdowns = [
        ("Celular", Counter(PLATFORM.get(r.platform, "Não disse") for r in active)),
        (
            "Treina com personal",
            Counter({True: "Sim", False: "Não"}.get(r.has_trainer, "Não disse") for r in active),
        ),
        (
            "Idioma",
            Counter({"en": "Inglês", "pt": "Português"}.get(r.locale, r.locale) for r in active),
        ),
        ("Formulário", Counter(r.source or "—" for r in active)),
        ("utm_source", Counter(r.utm_source or "—" for r in active)),
    ]
    breakdown_html = "".join(
        f"<div class='card'>{counter_table(c, title, 'Ninguém ainda')}</div>"
        for title, c in breakdowns
    )

    signup_rows = "".join(
        "<tr>"
        f"<td>{escape(r.email)}</td>"
        f"<td><span class='pill {status_of(r)[1]}'>{status_of(r)[0]}</span></td>"
        f"<td>{PLATFORM.get(r.platform, '—')}</td>"
        f"<td>{ {True: 'Sim', False: 'Não'}.get(r.has_trainer, '—') }</td>"
        f"<td>{escape(r.locale)}</td>"
        f"<td>{escape(r.source or '—')}</td>"
        f"<td>{escape(r.utm_source or '—')}</td>"
        f"<td>{fmt_dt(r.created_at, tz)}</td>"
        f"<td>{fmt_dt(r.confirmed_at, tz)}</td>"
        "</tr>"
        for r in rows
    )
    signups_table = (
        "<div class='card scroll'><table><thead><tr><th>Email</th><th>Situação</th>"
        "<th>Celular</th><th>Personal</th><th>Idioma</th><th>Formulário</th><th>utm</th>"
        "<th>Entrou</th><th>Confirmou</th></tr></thead>"
        f"<tbody>{signup_rows}</tbody></table></div>"
        if rows
        else "<p class='muted'>Ninguém se inscreveu ainda.</p>"
    )

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>Painel Halto</title>
<style>{STYLE}</style>
</head>
<body>
<main>
<header>
  <h1>Halto <span>·</span> painel</h1>
  <span class="muted">Atualizado {now:%d/%m %H:%M} (horário de Brasília)</span>
</header>
{note}
<div class="tiles">{tiles_html}</div>

<h2>Pessoas no site por dia (30 dias)</h2>
<div class="card chart">
  {bar_chart(stats.days, stats.visitors_per_day, "pessoas", "")}
  <details><summary>Ver por dia em tabela</summary>
    <div class="scroll"><table><thead><tr><th>Dia</th><th class="num">Pessoas</th>
    <th class="num">Páginas vistas</th><th class="num">Inscrições</th></tr></thead>
    <tbody>{day_rows}</tbody></table></div>
  </details>
</div>

<h2>Inscrições na lista por dia (30 dias)</h2>
<div class="card chart">
  {
        bar_chart(
            stats.days, {d: signups_per_day.get(d, 0) for d in stats.days}, "inscrições", "signup"
        )
    }
</div>

<h2>De onde vieram</h2>
<div class="grid">
  <div class="card"><p class="muted">Últimos 7 dias</p>
    {counter_table(stats.sources.get(7, Counter()), "Origem")}</div>
  <div class="card"><p class="muted">Últimos 30 dias</p>
    {counter_table(stats.sources.get(30, Counter()), "Origem")}</div>
  <div class="card"><p class="muted">Páginas mais vistas (30 dias)</p>
    {counter_table(stats.pages.get(30, Counter()), "Página")}</div>
</div>
<p class="muted">Conta só páginas abertas por navegadores de verdade (robôs ficam de fora) e
não conta acessos do IP de quem abriu este painel. "Direto" é quem digitou o endereço ou veio
de um app que não diz a origem. Links com <code>?utm_source=...</code> aparecem pelo nome.</p>

<h2>Lista de espera</h2>
<div class="tiles">
  <div class="tile"><b>{len(active)}</b><small>na lista</small></div>
  <div class="tile"><b>{len(confirmed)}</b><small>confirmaram</small></div>
  <div class="tile"><b>{len(active) - len(confirmed)}</b><small>falta confirmar</small></div>
  <div class="tile"><b>{left}</b><small>saíram</small></div>
</div>
<div class="grid" style="margin-top:10px">{breakdown_html}</div>

<h2>Inscritos ({plural(len(rows), "pessoa", "pessoas")})</h2>
{signups_table}
<p class="muted"><a href="/painel/lista.csv">Baixar a lista em CSV</a> (todos, com a situação
de cada um).</p>
</main>
</body>
</html>"""


def to_csv(rows: list, tz: ZoneInfo) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(
        [
            "email",
            "status",
            "platform",
            "has_trainer",
            "locale",
            "source",
            "utm_source",
            "utm_campaign",
            "created_at",
            "confirmed_at",
            "unsubscribed_at",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r.email,
                {"saiu": "left", "confirmado": "confirmed", "pendente": "pending"}[status_of(r)[0]],
                r.platform or "",
                "" if r.has_trainer is None else str(r.has_trainer).lower(),
                r.locale,
                r.source or "",
                r.utm_source or "",
                r.utm_campaign or "",
                *(
                    v.astimezone(tz).isoformat(timespec="seconds") if v else ""
                    for v in (r.created_at, r.confirmed_at, r.unsubscribed_at)
                ),
            ]
        )
    return out.getvalue()


# ---------------------------------------------------------------------------------------------
# Routes


def panel_router(settings: Settings, engine: AsyncEngine, client_ip) -> APIRouter:
    router = APIRouter()
    limiter = FailureLimiter()
    tz = ZoneInfo(settings.timezone)
    log_dir = Path(settings.access_log_dir)
    cache: dict[str, tuple[float, visits.VisitStats]] = {}

    def authorized(request: Request) -> Response | None:
        """None when the request may see the panel, else the response to send."""
        stored = settings.panel_password_hash
        if stored is None or not stored.get_secret_value():
            return Response(status_code=404)
        ip = client_ip(request)
        if limiter.blocked(ip):
            return Response("Muitas tentativas. Tente de novo em 15 minutos.", 429, NO_STORE)
        creds = basic_credentials(request)
        if creds is not None:
            user, password = creds
            user_ok = hmac.compare_digest(user.encode(), settings.panel_user.encode())
            password_ok = check_password(password, stored.get_secret_value())
            if user_ok and password_ok:
                return None
            limiter.fail(ip)
        return Response(
            "Login necessário.",
            401,
            NO_STORE | {"WWW-Authenticate": 'Basic realm="Painel Halto", charset="UTF-8"'},
        )

    async def all_signups() -> list:
        async with engine.connect() as conn:
            result = await conn.execute(select(signups).order_by(signups.c.created_at.desc()))
            return list(result.all())

    async def visit_stats(today: date) -> visits.VisitStats:
        cached = cache.get("visits")
        if cached and time.monotonic() - cached[0] < VISITS_CACHE_SECONDS:
            return cached[1]
        stats = await asyncio.to_thread(visits.load, log_dir, today, tz)
        cache["visits"] = (time.monotonic(), stats)
        return stats

    @router.get("/painel")
    @router.get("/painel/")
    async def panel(request: Request):
        denied = authorized(request)
        if denied is not None:
            return denied
        now = datetime.now(tz)
        rows, stats = await asyncio.gather(all_signups(), visit_stats(now.date()))
        return HTMLResponse(render(rows, stats, tz, now), headers=NO_STORE)

    @router.get("/painel/lista.csv")
    async def panel_csv(request: Request):
        denied = authorized(request)
        if denied is not None:
            return denied
        rows = await all_signups()
        return Response(
            to_csv(list(reversed(rows)), tz),
            media_type="text/csv; charset=utf-8",
            headers=NO_STORE | {"Content-Disposition": 'attachment; filename="lista-halto.csv"'},
        )

    return router

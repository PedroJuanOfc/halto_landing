"""The owner's panel: basic auth, the page, the CSV, and visit counting from the access log."""

import base64
import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

import httpx
import pytest
from conftest import settings
from sqlalchemy import update

from halto_waitlist import visits
from halto_waitlist.app import create_app
from halto_waitlist.db import now, signups
from halto_waitlist.panel import check_password, hash_password

TZ = ZoneInfo("America/Sao_Paulo")
PASSWORD = "correct horse battery"
BROWSER = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 Safari"


def auth(user: str = "halto", password: str = PASSWORD) -> dict[str, str]:
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    return {"Authorization": f"Basic {token}"}


@pytest.fixture
def panel_hash():
    return hash_password(PASSWORD)


@pytest.fixture
async def panel_client(engine, mailer, panel_hash, tmp_path):
    app = create_app(
        settings(panel_password_hash=panel_hash, access_log_dir=str(tmp_path)),
        engine=engine,
        mailer=mailer,
    )
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


def test_password_hash_round_trip():
    stored = hash_password("abc def ghi jkl")
    assert "$" not in stored
    assert check_password("abc def ghi jkl", stored)
    assert not check_password("abc def ghi jkm", stored)
    assert not check_password("anything", "not-a-hash")


async def test_panel_is_off_without_a_password(client):
    assert (await client.get("/painel")).status_code == 404
    assert (await client.get("/painel/lista.csv")).status_code == 404


async def test_empty_hash_from_compose_keeps_the_panel_off(engine, mailer):
    app = create_app(settings(panel_password_hash=""), engine=engine, mailer=mailer)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        assert (await c.get("/painel", headers=auth())).status_code == 404


async def test_panel_asks_for_a_login(panel_client):
    response = await panel_client.get("/painel")
    assert response.status_code == 401
    assert response.headers["www-authenticate"].startswith("Basic")
    assert response.headers["cache-control"] == "no-store"
    assert (await panel_client.get("/painel", headers=auth(password="wrong"))).status_code == 401
    assert (await panel_client.get("/painel", headers=auth(user="other"))).status_code == 401


async def test_too_many_wrong_passwords_are_blocked(panel_client):
    for _ in range(10):
        await panel_client.get("/painel", headers=auth(password="wrong"))
    assert (await panel_client.get("/painel", headers=auth())).status_code == 429


async def test_panel_shows_the_list(panel_client, engine):
    for email in ("ana@example.com", "bia@example.com", "caio@example.com"):
        await panel_client.post("/api/waitlist", json={"email": email, "platform": "android"})
    async with engine.begin() as conn:
        await conn.execute(
            update(signups).where(signups.c.email == "bia@example.com").values(confirmed_at=now())
        )
        await conn.execute(
            update(signups)
            .where(signups.c.email == "caio@example.com")
            .values(unsubscribed_at=now())
        )
    response = await panel_client.get("/painel", headers=auth())
    assert response.status_code == 200
    assert response.headers["x-robots-tag"] == "noindex, nofollow"
    page = response.text
    assert "ana@example.com" in page and "bia@example.com" in page
    assert "confirmado" in page and "pendente" in page and "saiu" in page
    assert "O registro de acessos" not in page  # tmp_path exists, it's just empty


async def test_panel_escapes_what_people_typed(panel_client):
    await panel_client.post(
        "/api/waitlist", json={"email": "<b>x</b>@example.com", "source": "<script>"}
    )
    page = (await panel_client.get("/painel", headers=auth())).text
    assert "<script>" not in page
    assert "&lt;script&gt;" in page


async def test_csv_has_everyone_with_a_status(panel_client, engine):
    await panel_client.post("/api/waitlist", json={"email": "ana@example.com"})
    await panel_client.post("/api/waitlist", json={"email": "bia@example.com"})
    async with engine.begin() as conn:
        await conn.execute(
            update(signups).where(signups.c.email == "bia@example.com").values(confirmed_at=now())
        )
    response = await panel_client.get("/painel/lista.csv", headers=auth())
    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    lines = response.text.strip().splitlines()
    assert lines[0].startswith("email,status,")
    assert lines[1].startswith("ana@example.com,pending,")
    assert lines[2].startswith("bia@example.com,confirmed,")


# ---------------------------------------------------------------------------------------------
# Visits


def log_line(
    when: datetime,
    path: str = "/",
    ip: str = "198.51.100.1",
    ua: str = BROWSER,
    referer: str | None = None,
    dest: str | None = "document",
    status: int = 200,
    method: str = "GET",
) -> str:
    headers = {"User-Agent": [ua]}
    if referer:
        headers["Referer"] = [referer]
    if dest:
        headers["Sec-Fetch-Dest"] = [dest]
    return json.dumps(
        {
            "ts": when.timestamp(),
            "request": {"client_ip": ip, "method": method, "uri": path, "headers": headers},
            "status": status,
        }
    )


def at(day: int, hour: int = 12) -> datetime:
    return datetime(2026, 12, day, hour, tzinfo=TZ)


def stats_for(lines: list[str], today: date = date(2026, 12, 10)) -> visits.VisitStats:
    return visits.compute(visits.parse(lines, TZ), today)


def test_only_real_page_views_count():
    stats = stats_for(
        [
            log_line(at(10)),
            log_line(at(10), path="/en/", ip="198.51.100.2"),
            # Not visits: assets, API, a scanner, a missing page, a link preview, a HEAD.
            log_line(at(10), path="/_astro/app.js", dest="script"),
            log_line(at(10), path="/og.png", dest="image"),
            log_line(at(10), path="/api/waitlist", method="POST", status=202, dest="empty"),
            log_line(at(10), ip="203.0.113.9", ua="curl/8.7.1", dest=None),
            log_line(at(10), path="/wp-login.php", ip="203.0.113.9"),
            log_line(at(10), path="/nada/", status=404),
            log_line(at(10), ua="facebookexternalhit/1.1"),
            log_line(at(10), method="HEAD"),
            "not json",
        ]
    )
    assert stats.views_per_day[date(2026, 12, 10)] == 2
    assert stats.visitors_per_day[date(2026, 12, 10)] == 2
    assert stats.pages[30] == {"/": 1, "/en/": 1}


def test_people_count_once_per_window():
    stats = stats_for([log_line(at(8)), log_line(at(9)), log_line(at(10)), log_line(at(10))])
    assert stats.visitors_per_day[date(2026, 12, 10)] == 1
    assert stats.views_per_day[date(2026, 12, 10)] == 2
    assert stats.total_visitors(1) == 1
    assert stats.total_visitors(7) == 1


def test_owner_ip_is_left_out():
    owner = "192.0.2.50"
    stats = stats_for(
        [
            log_line(at(10), ip=owner),
            log_line(at(10), path="/painel", ip=owner, status=200),
            log_line(at(10), ip="198.51.100.1"),
            # A wrong password from someone else doesn't hide their visits.
            log_line(at(10), path="/painel", ip="198.51.100.1", status=401),
        ]
    )
    assert stats.total_visitors(1) == 1


def test_sources():
    stats = stats_for(
        [
            log_line(at(10), ip="1.1.1.1", referer="https://www.linkedin.com/"),
            log_line(at(10), ip="1.1.1.2", referer="https://lnkd.in/abc"),
            log_line(at(10), ip="1.1.1.3", ua=BROWSER + " LinkedInApp"),
            log_line(at(10), ip="1.1.1.4", referer="https://l.instagram.com/"),
            log_line(at(10), ip="1.1.1.5", path="/?utm_source=Newsletter"),
            log_line(at(10), ip="1.1.1.10", path="/?utm_source=LINKEDIN"),
            log_line(at(10), ip="1.1.1.6", referer="https://www.google.com.br/"),
            log_line(at(10), ip="1.1.1.7"),
            log_line(at(10), ip="1.1.1.8", referer="https://example.org/post"),
            # A click inside the site keeps the visitor's outside source.
            log_line(at(10, 11), ip="1.1.1.9", referer="https://m.facebook.com/"),
            log_line(at(10, 12), ip="1.1.1.9", path="/en/", referer="https://usehalto.com/"),
        ]
    )
    assert stats.sources[1] == {
        "LinkedIn": 4,
        "Instagram": 1,
        "newsletter": 1,
        "Google": 1,
        "Direto": 1,
        "example.org": 1,
        "Facebook": 1,
    }


def test_rolled_gzip_logs_are_read(tmp_path):
    import gzip

    with gzip.open(tmp_path / "usehalto-access-2026-12-09T00-00-00.000.log.gz", "wt") as f:
        f.write(log_line(at(9), ip="198.51.100.7") + "\n")
    (tmp_path / "usehalto-access.log").write_text(log_line(at(10)) + "\n")
    stats = visits.load(tmp_path, date(2026, 12, 10), TZ)
    assert stats.total_visitors(7) == 2


def test_missing_log_dir_is_reported(tmp_path):
    stats = visits.load(tmp_path / "nope", date(2026, 12, 10), TZ)
    assert not stats.log_found
    assert stats.total_visitors(30) == 0

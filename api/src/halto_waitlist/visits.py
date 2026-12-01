"""Visit counts from the public Caddy's JSON access log (no cookies, no third-party analytics).

A visit is a page a real browser navigated to: GET, 200/304, a page path (no file extension,
not /api or /.well-known), `Sec-Fetch-Dest: document`, and a user agent that isn't a known
bot. Scanners and link-preview fetchers rarely send `Sec-Fetch-Dest`, so that header does most
of the filtering. A visitor is a hash of IP and user agent, per day. IPs that opened the owner's
panel are left out, so the owner's own visits don't count.
"""

import gzip
import hashlib
import json
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

BOT = re.compile(
    r"bot|crawl|spider|slurp|preview|externalhit|headless|lighthouse|curl|wget|python|httpx|"
    r"go-http|java/|okhttp|axios|node-fetch|scan|check|research|monitor",
    re.IGNORECASE,
)
OWN_HOSTS = {"usehalto.com", "www.usehalto.com", "usehalto.com.br", "www.usehalto.com.br"}
PANEL_PREFIX = "/painel"

# Referrer host -> source name. In-app browsers often send no referrer, so the user agent is
# checked too (USER_AGENT_SOURCES).
REFERRER_SOURCES = tuple(
    (re.compile(pattern), name)
    for pattern, name in (
        (r"(^|\.)(linkedin\.com|lnkd\.in)$", "LinkedIn"),
        (r"(^|\.)instagram\.com$", "Instagram"),
        (r"(^|\.)(facebook\.com|fb\.com)$", "Facebook"),
        (r"(^|\.)google\.", "Google"),
        (r"(^|\.)bing\.com$", "Bing"),
        (r"(^|\.)duckduckgo\.com$", "DuckDuckGo"),
        (r"(^|\.)(t\.co|x\.com|twitter\.com)$", "X"),
        (r"(^|\.)whatsapp\.(com|net)$", "WhatsApp"),
        (r"(^|\.)reddit\.com$", "Reddit"),
        (r"(^|\.)youtube\.com$", "YouTube"),
        (r"(^|\.)tiktok\.com$", "TikTok"),
        (r"(^|\.)github\.com$", "GitHub"),
    )
)
USER_AGENT_SOURCES = (
    ("LinkedInApp", "LinkedIn"),
    ("Instagram", "Instagram"),
    ("FBAN", "Facebook"),
    ("FBAV", "Facebook"),
    ("WhatsApp", "WhatsApp"),
    ("musical_ly", "TikTok"),
)
DIRECT = "Direto"
# utm_source=linkedin and a linkedin.com referrer count as the same source.
KNOWN_NAMES = {name.lower(): name for _, name in REFERRER_SOURCES + USER_AGENT_SOURCES}


@dataclass(frozen=True)
class Hit:
    when: datetime
    ip: str
    path: str
    user_agent: str
    referrer: str
    utm_source: str | None
    status: int
    method: str
    dest: str


@dataclass
class VisitStats:
    days: list[date]
    visitors_per_day: dict[date, int]
    views_per_day: dict[date, int]
    sources: dict[int, Counter[str]] = field(default_factory=dict)  # window in days -> counts
    pages: dict[int, Counter[str]] = field(default_factory=dict)
    visitors: dict[int, int] = field(default_factory=dict)
    log_found: bool = True

    def total_visitors(self, window: int) -> int:
        return self.visitors.get(window, 0)


def read_lines(log_dir: Path, name: str = "usehalto-access") -> Iterator[str]:
    """The current log and the rolled ones (Caddy gzips them), oldest first."""
    files = sorted(log_dir.glob(f"{name}*.log*"), key=lambda p: p.stat().st_mtime)
    for path in files:
        try:
            opener = gzip.open if path.suffix == ".gz" else open
            with opener(path, "rt", encoding="utf-8", errors="replace") as handle:
                yield from handle
        except OSError:
            continue


def parse(lines: Iterable[str], tz: ZoneInfo) -> Iterator[Hit]:
    for line in lines:
        try:
            entry = json.loads(line)
            request = entry["request"]
            headers = request.get("headers") or {}
            uri = urlsplit(request["uri"])
            query = parse_qs(uri.query)
            yield Hit(
                when=datetime.fromtimestamp(float(entry["ts"]), tz),
                ip=request.get("client_ip") or request.get("remote_ip") or "",
                path=uri.path or "/",
                user_agent=(headers.get("User-Agent") or [""])[0],
                referrer=(headers.get("Referer") or [""])[0],
                utm_source=(query.get("utm_source") or [None])[0],
                status=int(entry.get("status", 0)),
                method=request.get("method", ""),
                dest=(headers.get("Sec-Fetch-Dest") or [""])[0],
            )
        except (ValueError, KeyError, TypeError, AttributeError):
            continue


def is_page(path: str) -> bool:
    if path.startswith(("/api/", "/.well-known/", "/_astro/", PANEL_PREFIX)):
        return False
    return "." not in path.rsplit("/", 1)[-1]


def is_visit(hit: Hit) -> bool:
    return (
        hit.method == "GET"
        and hit.status in (200, 304)
        and hit.dest == "document"
        and is_page(hit.path)
        and not BOT.search(hit.user_agent)
    )


def source_of(hit: Hit) -> str | None:
    """Where a visit came from, or None when it's a click inside the site."""
    if hit.utm_source:
        utm = hit.utm_source.strip().lower()[:32]
        return KNOWN_NAMES.get(utm, utm) or DIRECT
    host = urlsplit(hit.referrer).hostname or ""
    if host in OWN_HOSTS:
        return None
    for pattern, name in REFERRER_SOURCES:
        if pattern.search(host):
            return name
    for marker, name in USER_AGENT_SOURCES:
        if marker in hit.user_agent:
            return name
    return host.removeprefix("www.") if host else DIRECT


def visitor_key(hit: Hit) -> str:
    return hashlib.sha256(f"{hit.ip}|{hit.user_agent}".encode()).hexdigest()[:16]


def compute(
    hits: Iterable[Hit], today: date, days: int = 30, windows: tuple[int, ...] = (1, 7, 30)
) -> VisitStats:
    hits = list(hits)
    owner_ips = {h.ip for h in hits if h.path.startswith(PANEL_PREFIX) and h.status == 200 and h.ip}
    first_day = today - timedelta(days=days - 1)
    day_list = [first_day + timedelta(days=i) for i in range(days)]

    views_per_day: Counter[date] = Counter()
    visitors_by_day: dict[date, set[str]] = defaultdict(set)
    # Source of each visitor-day: the first visit of the day that came from outside.
    source_by_visit: dict[tuple[date, str], str] = {}
    page_hits: list[tuple[date, str]] = []

    for hit in hits:
        day = hit.when.date()
        if day < first_day or day > today or hit.ip in owner_ips or not is_visit(hit):
            continue
        key = visitor_key(hit)
        views_per_day[day] += 1
        visitors_by_day[day].add(key)
        page_hits.append((day, hit.path))
        source = source_of(hit)
        if source is not None and (day, key) not in source_by_visit:
            source_by_visit[(day, key)] = source

    stats = VisitStats(
        days=day_list,
        visitors_per_day={d: len(visitors_by_day.get(d, ())) for d in day_list},
        views_per_day={d: views_per_day.get(d, 0) for d in day_list},
    )
    for window in windows:
        start = today - timedelta(days=window - 1)
        in_window = [d for d in day_list if d >= start]
        # A person counts once per window; their source is the first outside one seen.
        first_source: dict[str, str] = {}
        for d in in_window:
            for key in visitors_by_day.get(d, ()):
                source = source_by_visit.get((d, key))
                if key not in first_source or (first_source[key] == DIRECT and source):
                    first_source[key] = source or DIRECT
        stats.visitors[window] = len(first_source)
        stats.sources[window] = Counter(first_source.values())
        stats.pages[window] = Counter(path for d, path in page_hits if d >= start)
    return stats


def load(log_dir: Path, today: date, tz: ZoneInfo, days: int = 30) -> VisitStats:
    if not log_dir.is_dir():
        empty = compute([], today, days)
        empty.log_found = False
        return empty
    return compute(parse(read_lines(log_dir), tz), today, days)

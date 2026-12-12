"""Parse Apache / Nginx access logs (Common and Combined Log Format).

Both formats look like::

    66.249.66.1 - - [10/Dec/2026:04:12:31 +0330] "GET /blog/post/ HTTP/1.1" 200 5312 "-" "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"

The Combined format appends the referer and user-agent fields; the Common
format stops after the byte count.  Plain ``.log`` files and gzip-rotated
``.log.gz`` files are both supported.  Lines that do not match are counted
as unparsed by the caller instead of raising, because real logs always
contain a few odd lines (health checks, truncated writes, port scans).
"""

from __future__ import annotations

import gzip
import os
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Iterable, Iterator
from urllib.parse import unquote, urlsplit

# ip ident user [time] "request" status bytes ["referer" "user-agent"]
_LINE_RE = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] '
    r'"(?P<request>[^"]*)" (?P<status>\d{3}) (?P<bytes>\S+)'
    r'(?: "(?P<referer>[^"]*)" "(?P<ua>[^"]*)")?\s*$'
)

_MONTHS = {
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
    "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
}
_TIME_RE = re.compile(
    r"^(\d{1,2})/([A-Za-z]{3})/(\d{4}):(\d{2}):(\d{2}):(\d{2}) ([+-])(\d{2})(\d{2})$"
)


@dataclass(frozen=True)
class LogEntry:
    ip: str
    timestamp: datetime | None
    method: str
    raw_path: str          # as requested, including any query string
    path: str              # path only, query string removed
    query: str             # query string without "?", "" when absent
    protocol: str
    status: int
    bytes_sent: int | None
    referer: str
    user_agent: str


def parse_timestamp(value: str) -> datetime | None:
    """Parse ``10/Dec/2026:04:12:31 +0330`` without depending on locale."""
    match = _TIME_RE.match(value.strip())
    if not match:
        return None
    day, mon, year, hh, mm, ss, sign, oh, om = match.groups()
    month = _MONTHS.get(mon.title())
    if month is None:
        return None
    offset = timedelta(hours=int(oh), minutes=int(om))
    if sign == "-":
        offset = -offset
    try:
        return datetime(
            int(year), month, int(day), int(hh), int(mm), int(ss),
            tzinfo=timezone(offset),
        )
    except ValueError:
        return None


def split_path(raw_path: str) -> tuple[str, str]:
    """Split a requested path into (path, query). Absolute URLs are handled."""
    if not raw_path:
        return "", ""
    parts = urlsplit(raw_path)
    path = parts.path or "/"
    return path, parts.query


def parse_line(line: str) -> LogEntry | None:
    """Parse one log line, or return None when it is not a log line."""
    match = _LINE_RE.match(line.rstrip("\n"))
    if not match:
        return None
    request = match.group("request").strip()
    method = raw_path = protocol = ""
    if request and request != "-":
        pieces = request.split(" ")
        method = pieces[0]
        if len(pieces) >= 2:
            raw_path = pieces[1]
        if len(pieces) >= 3:
            protocol = pieces[2]
    path, query = split_path(raw_path)
    raw_bytes = match.group("bytes")
    return LogEntry(
        ip=match.group("ip"),
        timestamp=parse_timestamp(match.group("time")),
        method=method,
        raw_path=raw_path,
        path=path,
        query=query,
        protocol=protocol,
        status=int(match.group("status")),
        bytes_sent=int(raw_bytes) if raw_bytes.isdigit() else None,
        referer=match.group("referer") or "",
        user_agent=match.group("ua") or "",
    )


def parse_lines(lines: Iterable[str]) -> tuple[list[LogEntry], int]:
    """Parse an iterable of lines; returns (entries, unparsed_count)."""
    entries: list[LogEntry] = []
    unparsed = 0
    for line in lines:
        if not line.strip():
            continue
        entry = parse_line(line)
        if entry is None:
            unparsed += 1
        else:
            entries.append(entry)
    return entries, unparsed


def iter_log_lines(path: str) -> Iterator[str]:
    """Yield lines from a plain or gzip-compressed log file."""
    if path.endswith(".gz"):
        with gzip.open(path, "rt", encoding="utf-8", errors="replace") as fh:
            yield from fh
    else:
        with open(path, encoding="utf-8", errors="replace") as fh:
            yield from fh


def read_logs(paths: Iterable[str]) -> tuple[list[LogEntry], int]:
    """Read one or more log files (rotated logs included)."""
    entries: list[LogEntry] = []
    unparsed = 0
    for path in paths:
        if not os.path.isfile(path):
            raise FileNotFoundError(path)
        file_entries, file_unparsed = parse_lines(iter_log_lines(path))
        entries.extend(file_entries)
        unparsed += file_unparsed
    return entries, unparsed


def normalize_path(url_or_path: str) -> str:
    """Normalize a URL or path for sitemap-vs-log comparison.

    Scheme/host and query string are dropped, percent-encoding is decoded
    (sitemaps often carry UTF-8 paths while logs carry %XX), and a trailing
    slash is removed except for the root.  Comparison is case-sensitive,
    because URL paths are.
    """
    path, _query = split_path(url_or_path.strip())
    path = unquote(path)
    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/") or "/"
    return path

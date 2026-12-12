"""Aggregate parsed log entries into a crawl report (plain dict, JSON-safe)."""

from __future__ import annotations

from collections import Counter, defaultdict

from .bots import classify, is_ai_crawler, is_bot, is_google_search_crawler, is_static_asset, section_of
from .parser import LogEntry, normalize_path


def _pct(part: int, whole: int) -> float:
    return round(100.0 * part / whole, 1) if whole else 0.0


def _top(counter: Counter, limit: int) -> list[dict]:
    return [
        {"path": path, "hits": hits}
        for path, hits in counter.most_common(limit)
    ]


def _status_classes(entries: list[LogEntry]) -> dict[str, int]:
    classes = Counter()
    for entry in entries:
        classes[f"{entry.status // 100}xx"] += 1
    return {key: classes.get(key, 0) for key in ("2xx", "3xx", "4xx", "5xx")}


def analyze(
    entries: list[LogEntry],
    unparsed: int = 0,
    sitemap_urls: list[str] | None = None,
    top: int = 10,
) -> dict:
    total = len(entries)
    names = [classify(entry.user_agent) for entry in entries]
    visitors = Counter(names)
    bot_hits = sum(hits for name, hits in visitors.items() if is_bot(name))

    google = [
        entry for entry, name in zip(entries, names)
        if is_google_search_crawler(name)
    ]
    google_hits = len(google)
    google_paths = Counter(entry.path for entry in google)

    timestamps = [e.timestamp for e in entries if e.timestamp is not None]
    per_day = Counter(
        e.timestamp.date().isoformat() for e in google if e.timestamp is not None
    )

    # Crawl-budget waste: Googlebot hits that cannot lead to an indexed page.
    waste = {
        "non_200": sum(1 for e in google if e.status != 200),
        "redirects_3xx": sum(1 for e in google if 300 <= e.status < 400),
        "client_errors_4xx": sum(1 for e in google if 400 <= e.status < 500),
        "server_errors_5xx": sum(1 for e in google if e.status >= 500),
        "query_string_urls": sum(1 for e in google if e.query),
        "static_assets": sum(1 for e in google if is_static_asset(e.path)),
        "robots_or_sitemap": sum(
            1 for e in google
            if e.path in ("/robots.txt",) or "sitemap" in e.path.lower()
        ),
    }
    waste = {
        key: {"hits": hits, "share_of_googlebot_pct": _pct(hits, google_hits)}
        for key, hits in waste.items()
    }

    # Frequent error URLs across all visitors, with their status breakdown.
    error_hits: Counter = Counter()
    error_statuses: dict[str, Counter] = defaultdict(Counter)
    for entry in entries:
        if entry.status >= 400:
            error_hits[entry.path] += 1
            error_statuses[entry.path][str(entry.status)] += 1
    top_errors = [
        {
            "path": path,
            "hits": hits,
            "statuses": dict(sorted(error_statuses[path].items())),
        }
        for path, hits in error_hits.most_common(top)
    ]

    report: dict = {
        "total_requests": total,
        "unparsed_lines": unparsed,
        "date_range": {
            "first": min(timestamps).isoformat() if timestamps else None,
            "last": max(timestamps).isoformat() if timestamps else None,
        },
        "unique_ips": len({e.ip for e in entries}),
        "unique_paths": len({e.path for e in entries}),
        "bytes_sent": sum(e.bytes_sent or 0 for e in entries),
        "status_classes": _status_classes(entries),
        "status_codes": dict(sorted(Counter(str(e.status) for e in entries).items())),
        "visitors": [
            {"name": name, "hits": hits, "share_pct": _pct(hits, total)}
            for name, hits in visitors.most_common()
        ],
        "bot_share_pct": _pct(bot_hits, total),
        "ai_crawler_hits": sum(
            hits for name, hits in visitors.items() if is_ai_crawler(name)
        ),
        "googlebot": {
            "hits": google_hits,
            "share_of_all_pct": _pct(google_hits, total),
            "unique_urls": len(google_paths),
            "unique_ips": len({e.ip for e in google}),
            "hits_per_crawled_url": (
                round(google_hits / len(google_paths), 2) if google_paths else 0.0
            ),
            "bytes_sent": sum(e.bytes_sent or 0 for e in google),
            "status_classes": _status_classes(google),
            "hits_per_day": dict(sorted(per_day.items())),
            "hits_per_section": [
                {"section": section, "hits": hits}
                for section, hits in Counter(
                    section_of(e.path) for e in google
                ).most_common(top)
            ],
            "crawl_waste": waste,
            "top_urls": _top(google_paths, top),
        },
        "top_urls": _top(Counter(e.path for e in entries), top),
        "top_error_urls": top_errors,
    }

    if sitemap_urls is not None:
        sitemap_paths = {normalize_path(url) for url in sitemap_urls}
        google_normalized = {normalize_path(p) for p in google_paths}
        requested_normalized = {normalize_path(e.path) for e in entries}
        uncrawled = sorted(sitemap_paths - google_normalized)
        never_requested = sorted(sitemap_paths - requested_normalized)
        crawled_not_in_sitemap = sorted(google_normalized - sitemap_paths)
        report["sitemap"] = {
            "urls_in_sitemap": len(sitemap_paths),
            "crawled_by_googlebot": len(sitemap_paths & google_normalized),
            "uncrawled_by_googlebot": uncrawled,
            "never_requested_by_anyone": never_requested,
            "crawled_but_not_in_sitemap": crawled_not_in_sitemap,
        }

    return report

#!/usr/bin/env python3
"""sla — SEO log analyzer: crawl budget, Googlebot hits, error URLs,
and sitemap URLs Googlebot never crawls.

Usage:
    python3 sla.py access.log
    python3 sla.py access.log access.log.1.gz --sitemap sitemap.xml
    python3 sla.py access.log --sitemap sitemap.xml --json > report.json

Reads Apache/Nginx Common and Combined log formats, plain or gzipped.
Python 3.10+ standard library only — nothing to install.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from seo_log_analyzer import analyze, read_logs, read_sitemap, render_text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sla.py",
        description="Analyze server access logs for SEO crawl budget: "
                    "Googlebot hits, crawl waste, frequent 4xx/5xx, and "
                    "sitemap URLs that never get crawled.",
    )
    parser.add_argument(
        "logs", nargs="+",
        help="access log file(s), plain or .gz (rotated logs welcome)",
    )
    parser.add_argument(
        "--sitemap",
        help="sitemap.xml (or .xml.gz, or a text file with one URL per line) "
             "to compare against what Googlebot actually crawled",
    )
    parser.add_argument(
        "--json", action="store_true",
        help="print the full report as JSON instead of text",
    )
    parser.add_argument(
        "--top", type=int, default=10,
        help="rows per top-list in the report (default: 10)",
    )
    args = parser.parse_args(argv)

    try:
        entries, unparsed = read_logs(args.logs)
        sitemap_urls = read_sitemap(args.sitemap) if args.sitemap else None
    except FileNotFoundError as exc:
        print(f"error: no such file: {exc.filename}", file=sys.stderr)
        return 2
    except Exception as exc:  # malformed sitemap XML, bad gzip, ...
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if not entries:
        print(
            f"error: no parseable log lines in {', '.join(args.logs)} "
            f"({unparsed} unparsed) — is this an Apache/Nginx access log?",
            file=sys.stderr,
        )
        return 2

    report = analyze(entries, unparsed=unparsed,
                     sitemap_urls=sitemap_urls, top=max(1, args.top))
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_text(report, top=max(1, args.top)), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Render an analysis dict as a plain-text report (JSON is just json.dumps)."""

from __future__ import annotations


def _human_bytes(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / (1024 * 1024):.1f} MB"


def render_text(report: dict, top: int = 10) -> str:
    lines: list[str] = []
    add = lines.append

    add("SEO log analysis")
    add("================")
    date_range = report["date_range"]
    if date_range["first"]:
        add(f"Period: {date_range['first']} → {date_range['last']}")
    add(
        f"Requests: {report['total_requests']} parsed, "
        f"{report['unparsed_lines']} unparsed lines skipped"
    )
    add(
        f"Unique IPs: {report['unique_ips']} · "
        f"unique paths: {report['unique_paths']} · "
        f"sent: {_human_bytes(report['bytes_sent'])}"
    )
    classes = report["status_classes"]
    codes = ", ".join(f"{code}×{n}" for code, n in report["status_codes"].items())
    add(
        "Status: " + " · ".join(f"{k} {v}" for k, v in classes.items())
        + f"  ({codes})"
    )
    add("")
    add(f"Visitors (bots = {report['bot_share_pct']}% of requests)")
    for visitor in report["visitors"]:
        add(f"  {visitor['name']:<24} {visitor['hits']:>6}  {visitor['share_pct']}%")
    if report["ai_crawler_hits"]:
        add(f"  AI crawlers total: {report['ai_crawler_hits']} hits")

    google = report["googlebot"]
    add("")
    add("Googlebot (search crawlers, by user-agent)")
    add(
        f"  Hits: {google['hits']} ({google['share_of_all_pct']}% of all) · "
        f"unique URLs: {google['unique_urls']} · "
        f"IPs: {google['unique_ips']} · "
        f"{google['hits_per_crawled_url']} hits per crawled URL"
    )
    g_classes = google["status_classes"]
    add("  Status: " + " · ".join(f"{k} {v}" for k, v in g_classes.items()))
    if google["hits_per_day"]:
        add("  Hits per day: " + ", ".join(
            f"{day}={hits}" for day, hits in google["hits_per_day"].items()
        ))
    if google["hits_per_section"]:
        add("  Hits per section: " + ", ".join(
            f"{row['section']}={row['hits']}" for row in google["hits_per_section"]
        ))
    add("  Crawl-budget waste (share of Googlebot hits):")
    labels = {
        "non_200": "non-200 responses",
        "redirects_3xx": "redirects (3xx)",
        "client_errors_4xx": "client errors (4xx)",
        "server_errors_5xx": "server errors (5xx)",
        "query_string_urls": "query-string URLs",
        "static_assets": "static assets (css/js/images/fonts)",
        "robots_or_sitemap": "robots.txt / sitemap fetches",
    }
    for key, label in labels.items():
        row = google["crawl_waste"][key]
        add(f"    {label:<38} {row['hits']:>6}  {row['share_of_googlebot_pct']}%")
    if google["top_urls"]:
        add("  Most-crawled URLs:")
        for row in google["top_urls"]:
            add(f"    {row['hits']:>6}  {row['path']}")

    if report["top_error_urls"]:
        add("")
        add("Most frequent error URLs (4xx/5xx, all visitors)")
        for row in report["top_error_urls"]:
            statuses = ", ".join(f"{code}×{n}" for code, n in row["statuses"].items())
            add(f"  {row['hits']:>6}  {row['path']}  ({statuses})")

    if "sitemap" in report:
        sitemap = report["sitemap"]
        add("")
        add("Sitemap vs. crawl")
        add(
            f"  URLs in sitemap: {sitemap['urls_in_sitemap']} · "
            f"crawled by Googlebot: {sitemap['crawled_by_googlebot']} · "
            f"uncrawled: {len(sitemap['uncrawled_by_googlebot'])}"
        )
        if sitemap["uncrawled_by_googlebot"]:
            add("  In sitemap but never crawled by Googlebot "
                "(uncrawled — check internal links / orphan risk):")
            for path in sitemap["uncrawled_by_googlebot"][:top]:
                add(f"    {path}")
            extra = len(sitemap["uncrawled_by_googlebot"]) - top
            if extra > 0:
                add(f"    … and {extra} more (use --json for the full list)")
        if sitemap["crawled_but_not_in_sitemap"]:
            add(
                f"  Crawled by Googlebot but not in sitemap: "
                f"{len(sitemap['crawled_but_not_in_sitemap'])} URLs"
            )
            for path in sitemap["crawled_but_not_in_sitemap"][:top]:
                add(f"    {path}")
            extra = len(sitemap["crawled_but_not_in_sitemap"]) - top
            if extra > 0:
                add(f"    … and {extra} more (use --json for the full list)")

    add("")
    add("Note: bot identity is by user-agent string and can be spoofed;")
    add("verify Googlebot IPs by reverse DNS before acting on small numbers.")
    return "\n".join(lines) + "\n"

"""User-agent classification for crawl analysis.

Classification is by user-agent string only.  That is how log analysis is
normally done, but it can be spoofed: anyone can send a Googlebot
user-agent.  For decisions that matter, verify Googlebot IPs by reverse
DNS (the hostname must end in googlebot.com / google.com and forward-resolve
back to the same IP) — this tool reports what the log claims, and says so.
"""

from __future__ import annotations

import re

# Ordered: first match wins, so specific names come before generic ones.
# (substring in the lower-cased UA, display name)
_KNOWN_BOTS: list[tuple[str, str]] = [
    ("googlebot-image", "Googlebot-Image"),
    ("googlebot-video", "Googlebot-Video"),
    ("googlebot-news", "Googlebot-News"),
    ("google-inspectiontool", "Google-InspectionTool"),
    ("storebot-google", "Storebot-Google"),
    ("adsbot-google", "AdsBot-Google"),
    ("mediapartners-google", "Mediapartners-Google"),
    ("googlebot", "Googlebot"),
    ("bingbot", "Bingbot"),
    ("duckduckbot", "DuckDuckBot"),
    ("yandexbot", "YandexBot"),
    ("baiduspider", "Baiduspider"),
    ("applebot-extended", "Applebot-Extended"),
    ("applebot", "Applebot"),
    # AI crawlers / fetchers — worth separating from search crawlers,
    # because they spend crawl budget without sending search traffic.
    ("gptbot", "GPTBot"),
    ("oai-searchbot", "OAI-SearchBot"),
    ("chatgpt-user", "ChatGPT-User"),
    ("claudebot", "ClaudeBot"),
    ("claude-user", "Claude-User"),
    ("perplexitybot", "PerplexityBot"),
    ("ccbot", "CCBot"),
    ("bytespider", "Bytespider"),
    ("amazonbot", "Amazonbot"),
    ("meta-externalagent", "Meta-ExternalAgent"),
    ("ahrefsbot", "AhrefsBot"),
    ("semrushbot", "SemrushBot"),
    ("mj12bot", "MJ12bot"),
    ("dotbot", "DotBot"),
]

_GENERIC_BOT_RE = re.compile(
    r"bot|crawler|spider|slurp|headless|scrapy|httpclient|curl/|wget/",
    re.IGNORECASE,
)

# The Google crawlers that matter for organic crawl budget.  AdsBot and
# Mediapartners are deliberately excluded: they crawl for ads, not search.
GOOGLE_SEARCH_CRAWLERS = {
    "Googlebot",
    "Googlebot-Image",
    "Googlebot-Video",
    "Googlebot-News",
    "Google-InspectionTool",
    "Storebot-Google",
}

AI_CRAWLERS = {
    "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-User",
    "PerplexityBot", "CCBot", "Bytespider", "Amazonbot",
    "Meta-ExternalAgent", "Applebot-Extended",
}

HUMAN = "Human / browser"
OTHER_BOT = "Other bot / script"


def classify(user_agent: str) -> str:
    """Return a display name for the visitor behind a user-agent string."""
    if not user_agent or user_agent == "-":
        return OTHER_BOT
    lowered = user_agent.lower()
    for needle, name in _KNOWN_BOTS:
        if needle in lowered:
            return name
    if _GENERIC_BOT_RE.search(user_agent):
        return OTHER_BOT
    return HUMAN


def is_google_search_crawler(name: str) -> bool:
    return name in GOOGLE_SEARCH_CRAWLERS


def is_ai_crawler(name: str) -> bool:
    return name in AI_CRAWLERS


def is_bot(name: str) -> bool:
    return name != HUMAN


_STATIC_EXTENSIONS = {
    ".css", ".js", ".mjs", ".png", ".jpg", ".jpeg", ".gif", ".svg",
    ".webp", ".avif", ".ico", ".woff", ".woff2", ".ttf", ".otf", ".eot",
    ".mp4", ".webm", ".mp3", ".wav", ".map",
}


def is_static_asset(path: str) -> bool:
    """True for assets a search crawler rarely needs to re-fetch.

    PDFs are deliberately not static assets here: they are indexable
    content, so Googlebot fetching them is not crawl waste.
    """
    lowered = path.lower()
    dot = lowered.rfind(".")
    if dot == -1:
        return False
    return lowered[dot:] in _STATIC_EXTENSIONS


def section_of(path: str) -> str:
    """First path segment, e.g. ``/blog/post/`` -> ``/blog/``; root -> ``/``.

    Root-level files (``/robots.txt``, ``/sitemap.xml``) belong to ``/``,
    not to a section of their own.
    """
    stripped = path.strip("/")
    if not stripped or "/" not in stripped and "." in stripped:
        return "/"
    return "/" + stripped.split("/")[0] + "/"

"""seo-log-analyzer — crawl-budget analysis of Apache/Nginx access logs."""

from .analyze import analyze
from .bots import classify
from .parser import LogEntry, parse_line, read_logs
from .report import render_text
from .sitemap import read_sitemap

__all__ = [
    "LogEntry",
    "analyze",
    "classify",
    "parse_line",
    "read_logs",
    "read_sitemap",
    "render_text",
]

__version__ = "0.1.0"

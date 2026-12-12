"""Read a sitemap (XML urlset / sitemap index, or a plain URL list).

Comparing the sitemap against the log answers the question log analysis
exists for: which URLs you *want* crawled never get a Googlebot hit?
Those are uncrawled (and often orphaned — no internal links point to
them), while URLs Googlebot crawls that are not in the sitemap show
where crawl budget actually goes.
"""

from __future__ import annotations

import gzip
import os
import xml.etree.ElementTree as ET


def _localname(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def read_sitemap(path: str) -> list[str]:
    """Return the URLs listed in a sitemap file.

    Supports ``.xml`` (urlset or sitemap index — for an index the child
    sitemap URLs are returned, fetch those separately), ``.xml.gz``, and
    plain-text lists with one URL per line.
    """
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    if path.endswith(".gz"):
        with gzip.open(path, "rb") as fh:
            raw = fh.read()
    else:
        with open(path, "rb") as fh:
            raw = fh.read()

    text = raw.decode("utf-8", errors="replace").strip()
    if not text.startswith("<"):
        return [
            line.strip()
            for line in text.splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]

    root = ET.fromstring(raw)
    urls = []
    for element in root.iter():
        if _localname(element.tag) == "loc" and element.text:
            urls.append(element.text.strip())
    return urls

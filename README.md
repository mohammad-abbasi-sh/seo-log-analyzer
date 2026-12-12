# seo-log-analyzer

[🇮🇷 توضیحات فارسی](README-fa.md)

**Where does Googlebot actually spend its crawl on your site? Read the
server log and find out — zero dependencies.**

```bash
python3 sla.py access.log --sitemap sitemap.xml
python3 sla.py access.log access.log.1.gz --json > report.json
```

No `pip install`, no API key, no log-upload service. Python 3.10+
standard library only. Your logs never leave your machine.

## What it does

Search Console tells you what Google *indexed*. The access log tells you
what Googlebot *actually requested* — including the faceted URLs, the
deleted posts it still crawls every day, and the sitemap pages it never
touches. This tool parses Apache/Nginx logs (Common and Combined
formats, plain or `.gz`, several rotated files at once) and reports:

1. **Who visited** — Googlebot (desktop/mobile/image/news variants),
   Bingbot, AI crawlers (GPTBot, ClaudeBot, PerplexityBot, CCBot, …)
   counted separately from search crawlers, other bots, and humans.
2. **Googlebot crawl** — hits per day, per section, unique URLs, hits
   per crawled URL, status breakdown.
3. **Crawl-budget waste** — the share of Googlebot hits spent on
   non-200 responses, redirects, 4xx/5xx, query-string URLs, and static
   assets (CSS/JS/images/fonts). PDFs count as content, not waste.
4. **Frequent error URLs** — the 4xx/5xx paths hit most often, with
   their status breakdown. A deleted page Googlebot still requests
   daily is crawl budget you can reclaim with a redirect or a 410.
5. **Sitemap vs. crawl** (with `--sitemap`) — sitemap URLs Googlebot
   never crawled (uncrawled; often orphaned, with no internal links
   pointing at them), URLs never requested by anyone, and URLs
   Googlebot crawls that are not in your sitemap at all.

Output is a readable text report, or the full data as JSON with
`--json` for spreadsheets and scripts. `--top N` sizes the top-lists.

## Example — real run on the bundled sample

`examples/sample-access.log` is a synthetic 3-day log I wrote for this
demo (54 requests + 1 deliberately unparseable line, like real logs
have), and `examples/sitemap.xml` lists 10 URLs. Real output, abridged
(full version in [`examples/demo-output.md`](examples/demo-output.md)):

```text
$ python3 sla.py examples/sample-access.log --sitemap examples/sitemap.xml
SEO log analysis
================
Period: 2026-12-08T03:12:04+03:30 → 2026-12-10T13:53:41+03:30
Requests: 54 parsed, 1 unparsed lines skipped
...
Visitors (bots = 75.9% of requests)
  Googlebot                    31  57.4%
  Human / browser              13  24.1%
  Bingbot                       3  5.6%
  GPTBot                        2  3.7%
  ...
Googlebot (search crawlers, by user-agent)
  Hits: 31 (57.4% of all) · unique URLs: 16 · IPs: 3 · 1.94 hits per crawled URL
  Crawl-budget waste (share of Googlebot hits):
    non-200 responses                           6  19.4%
    query-string URLs                           5  16.1%
    static assets (css/js/images/fonts)         4  12.9%
  ...
Most frequent error URLs (4xx/5xx, all visitors)
       3  /blog/deleted-post/  (404×3)
Sitemap vs. crawl
  URLs in sitemap: 10 · crawled by Googlebot: 7 · uncrawled: 3
    /about
    /blog/uncrawled-guide
    /products/new-arrival
```

The sample is built to surface the usual findings: faceted
query-string URLs (`?sort=price`, `?color=black`, …) eating 5 of 31
Googlebot hits, a deleted post still crawled every day, and 3 sitemap
URLs Googlebot never touches.

## Getting your log

- **Nginx:** `/var/log/nginx/access.log` (plus rotated `.gz` files) —
  pass them all: `python3 sla.py access.log access.log.1.gz`.
- **Apache:** `access_log` / `other_vhosts_access.log`, same idea.
- **Shared hosting:** download the raw access log from your panel
  (cPanel: *Metrics → Raw Access*).
- **Sitemap:** your `sitemap.xml` (`.xml.gz` and plain URL lists work
  too). For a sitemap index, pass each child sitemap separately.

A week or more of log gives a stable picture; a single day is noisy.

## How to read the findings

- **Query-string share high?** Faceted navigation / sorting parameters
  are being crawled. Canonicals, `robots.txt` parameter rules, or
  `noindex` on facet pages usually fix it.
- **Same 404 crawled daily?** Something still links to it (internally
  or externally), or it sits in a sitemap. Redirect it to the closest
  live page, or answer 410 to get it dropped faster.
- **Sitemap URL never crawled?** Check that internal links actually
  point to it — a page only in the sitemap is effectively orphaned.
- **AI crawlers heavy, search crawlers light?** GPTBot/ClaudeBot hits
  spend server resources without search traffic; decide deliberately
  in `robots.txt` whether you want them.

## Limitations

- **Bot identity is by user-agent string, which can be spoofed.** The
  report says so on every run. Before acting on small numbers, verify
  Googlebot IPs by reverse DNS (hostname ends in `googlebot.com` /
  `google.com` and forward-resolves back to the same IP). AdsBot and
  Mediapartners-Google are counted separately from organic Googlebot.
- "Uncrawled" is what a log can prove; a true orphan check also needs
  your internal-link graph. Uncrawled sitemap URLs are the shortlist
  to check first.
- Sitemap comparison normalizes trailing slashes and percent-encoding
  (UTF-8 paths in the sitemap match `%XX` paths in the log); paths stay
  case-sensitive, because URLs are.
- JSON access logs (custom `log_format`) are not parsed yet — Common
  and Combined formats only.

## Tests

```bash
python3 -m unittest discover -s tests
# 23 tests — parsing, bot classification, waste math, sitemap diff, CLI
```

The bundled sample's headline numbers (54 requests, 31 Googlebot hits,
7 of 10 sitemap URLs crawled) are asserted by the test suite, so the
README cannot drift from the code.

## How it fits the 12-week series

Week 8 of 12 — *seo-log-analyzer*. Advanced technical SEO: the crawl
side of the same work as week 1's
[seo-audit-cli](https://github.com/mohammad-abbasi-sh/seo-audit-cli)
(what a page looks like) and week 5's
[internal-link-suggester](https://github.com/mohammad-abbasi-sh/internal-link-suggester)
(where links point). This one answers what the crawler actually did.

## License

MIT — see [LICENSE](LICENSE).

---

*Week 8 of 12 — one real SEO × AI project every Saturday.*
*Part of [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh)'s 12-week
build-in-public series. Built for [Almanibama](https://almanibama.ir) —
German learning for Persian speakers.*

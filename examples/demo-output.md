# Demo output — real run on the bundled sample

The sample log (`sample-access.log`, 54 requests + 1 deliberately
unparseable line) and `sitemap.xml` (10 URLs) are synthetic, written
for this demo — no real site data. Output below is the unedited
stdout of:

```bash
python3 sla.py examples/sample-access.log --sitemap examples/sitemap.xml
```

```text
SEO log analysis
================
Period: 2026-12-08T03:12:04+03:30 → 2026-12-10T13:53:41+03:30
Requests: 54 parsed, 1 unparsed lines skipped
Unique IPs: 13 · unique paths: 21 · sent: 1011.9 KB
Status: 2xx 44 · 3xx 3 · 4xx 6 · 5xx 1  (200×44, 301×2, 302×1, 404×6, 500×1)

Visitors (bots = 75.9% of requests)
  Googlebot                    31  57.4%
  Human / browser              13  24.1%
  Bingbot                       3  5.6%
  Other bot / script            2  3.7%
  GPTBot                        2  3.7%
  AhrefsBot                     2  3.7%
  ClaudeBot                     1  1.9%
  AI crawlers total: 3 hits

Googlebot (search crawlers, by user-agent)
  Hits: 31 (57.4% of all) · unique URLs: 16 · IPs: 3 · 1.94 hits per crawled URL
  Status: 2xx 25 · 3xx 2 · 4xx 3 · 5xx 1
  Hits per day: 2026-12-08=13, 2026-12-09=9, 2026-12-10=9
  Hits per section: /blog/=9, /=7, /category/=5, /products/=3, /assets/=3, /old-blog/=2, /checkout/=1, /images/=1
  Crawl-budget waste (share of Googlebot hits):
    non-200 responses                           6  19.4%
    redirects (3xx)                             2  6.5%
    client errors (4xx)                         3  9.7%
    server errors (5xx)                         1  3.2%
    query-string URLs                           5  16.1%
    static assets (css/js/images/fonts)         4  12.9%
    robots.txt / sitemap fetches                4  12.9%
  Most-crawled URLs:
         5  /category/coffee-beans/
         3  /robots.txt
         3  /
         3  /blog/espresso-guide/
         3  /blog/deleted-post/
         2  /blog/grinder-guide/
         2  /products/espresso-machine-x1/
         2  /assets/app.css
         1  /sitemap.xml
         1  /old-blog/espresso-guide/

Most frequent error URLs (4xx/5xx, all visitors)
       3  /blog/deleted-post/  (404×3)
       1  /favicon.ico  (404×1)
       1  /wp-login.php  (404×1)
       1  /.env  (404×1)
       1  /checkout/  (500×1)

Sitemap vs. crawl
  URLs in sitemap: 10 · crawled by Googlebot: 7 · uncrawled: 3
  In sitemap but never crawled by Googlebot (uncrawled — check internal links / orphan risk):
    /about
    /blog/uncrawled-guide
    /products/new-arrival
  Crawled by Googlebot but not in sitemap: 9 URLs
    /assets/app.css
    /assets/app.js
    /blog/deleted-post
    /checkout
    /images/hero.webp
    /old-blog/espresso-guide
    /old-blog/grinder-guide
    /robots.txt
    /sitemap.xml

Note: bot identity is by user-agent string and can be spoofed;
verify Googlebot IPs by reverse DNS before acting on small numbers.
```

What the sample is designed to show: faceted query-string URLs eating
5 of 31 Googlebot hits, a deleted post still crawled daily (404 x3),
3 sitemap URLs Googlebot never touches, and AI crawlers (GPTBot,
ClaudeBot) separated from search crawlers.

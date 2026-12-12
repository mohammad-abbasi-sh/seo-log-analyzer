"""Tests for seo-log-analyzer. Run: python3 -m unittest discover -s tests"""

import gzip
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seo_log_analyzer import analyze, classify, parse_line, read_logs, read_sitemap
from seo_log_analyzer.bots import is_static_asset, section_of
from seo_log_analyzer.parser import normalize_path, parse_lines, parse_timestamp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOOGLEBOT = (
    '66.249.66.1 - - [10/Dec/2026:03:12:04 +0330] '
    '"GET /blog/post/?utm_source=x HTTP/1.1" 200 5312 "-" '
    '"Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"'
)
HUMAN = (
    '203.0.113.14 - - [10/Dec/2026:09:31:22 +0330] '
    '"GET / HTTP/1.1" 200 18432 "-" '
    '"Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/137.0.0.0 Safari/537.36"'
)


class TestParser(unittest.TestCase):
    def test_combined_format(self):
        entry = parse_line(GOOGLEBOT)
        self.assertIsNotNone(entry)
        self.assertEqual(entry.ip, "66.249.66.1")
        self.assertEqual(entry.method, "GET")
        self.assertEqual(entry.path, "/blog/post/")
        self.assertEqual(entry.query, "utm_source=x")
        self.assertEqual(entry.status, 200)
        self.assertEqual(entry.bytes_sent, 5312)
        self.assertIn("Googlebot", entry.user_agent)

    def test_common_format_without_user_agent(self):
        line = '203.0.113.14 - - [10/Dec/2026:09:31:22 +0330] "GET / HTTP/1.0" 200 1234'
        entry = parse_line(line)
        self.assertIsNotNone(entry)
        self.assertEqual(entry.user_agent, "")
        self.assertEqual(entry.bytes_sent, 1234)

    def test_dash_bytes_and_dash_request(self):
        line = '203.0.113.14 - - [10/Dec/2026:09:31:22 +0330] "-" 400 -'
        entry = parse_line(line)
        self.assertIsNotNone(entry)
        self.assertEqual(entry.status, 400)
        self.assertIsNone(entry.bytes_sent)

    def test_unparseable_line_returns_none(self):
        self.assertIsNone(parse_line("this is not a log line"))
        self.assertIsNone(parse_line(""))

    def test_timestamp_with_timezone(self):
        ts = parse_timestamp("10/Dec/2026:03:12:04 +0330")
        self.assertIsNotNone(ts)
        self.assertEqual(ts.utcoffset().total_seconds(), 3.5 * 3600)
        self.assertEqual(ts.date().isoformat(), "2026-12-10")

    def test_bad_timestamp_returns_none(self):
        self.assertIsNone(parse_timestamp("10/Foo/2026:03:12:04 +0330"))
        self.assertIsNone(parse_timestamp("garbage"))

    def test_parse_lines_counts_unparsed_and_skips_blank(self):
        entries, unparsed = parse_lines([GOOGLEBOT, "", "junk", HUMAN])
        self.assertEqual(len(entries), 2)
        self.assertEqual(unparsed, 1)

    def test_read_gzipped_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "access.log.gz")
            with gzip.open(path, "wt") as fh:
                fh.write(GOOGLEBOT + "\n" + HUMAN + "\n")
            entries, unparsed = read_logs([path])
        self.assertEqual(len(entries), 2)
        self.assertEqual(unparsed, 0)

    def test_normalize_path(self):
        self.assertEqual(
            normalize_path("https://example.com/blog/post/?x=1"), "/blog/post"
        )
        self.assertEqual(normalize_path("/"), "/")
        self.assertEqual(normalize_path("/blog/%D8%B3%D9%84%D8%A7%D9%85/"), "/blog/سلام")


class TestBots(unittest.TestCase):
    def test_googlebot_variants(self):
        self.assertEqual(classify("Mozilla/5.0 (compatible; Googlebot/2.1)"), "Googlebot")
        self.assertEqual(classify("Googlebot-Image/1.0"), "Googlebot-Image")
        self.assertEqual(classify("AdsBot-Google (+http://www.google.com/adsbot.html)"), "AdsBot-Google")

    def test_ai_crawlers(self):
        self.assertEqual(classify("compatible; GPTBot/1.2"), "GPTBot")
        self.assertEqual(classify("compatible; ClaudeBot/1.0"), "ClaudeBot")
        self.assertEqual(classify("PerplexityBot/1.0"), "PerplexityBot")

    def test_human_and_generic_bot(self):
        self.assertEqual(classify("Mozilla/5.0 Chrome/137.0 Safari/537.36"), "Human / browser")
        self.assertEqual(classify("SomeRandomBot/2.0"), "Other bot / script")
        self.assertEqual(classify("curl/8.5.0"), "Other bot / script")
        self.assertEqual(classify(""), "Other bot / script")

    def test_static_assets(self):
        self.assertTrue(is_static_asset("/assets/app.css"))
        self.assertTrue(is_static_asset("/images/hero.WEBP"))
        self.assertFalse(is_static_asset("/blog/post/"))
        self.assertFalse(is_static_asset("/files/guide.pdf"))  # indexable content

    def test_section_of(self):
        self.assertEqual(section_of("/blog/post/"), "/blog/")
        self.assertEqual(section_of("/"), "/")
        self.assertEqual(section_of("/robots.txt"), "/")


class TestAnalyze(unittest.TestCase):
    def setUp(self):
        lines = [
            GOOGLEBOT,
            GOOGLEBOT.replace("/blog/post/?utm_source=x", "/missing/").replace(" 200 ", " 404 "),
            GOOGLEBOT.replace("/blog/post/?utm_source=x", "/assets/app.css"),
            HUMAN,
        ]
        self.entries, self.unparsed = parse_lines(lines)

    def test_counts_and_waste(self):
        report = analyze(self.entries, unparsed=self.unparsed)
        self.assertEqual(report["total_requests"], 4)
        self.assertEqual(report["googlebot"]["hits"], 3)
        self.assertEqual(report["googlebot"]["unique_urls"], 3)
        waste = report["googlebot"]["crawl_waste"]
        self.assertEqual(waste["client_errors_4xx"]["hits"], 1)
        self.assertEqual(waste["query_string_urls"]["hits"], 1)
        self.assertEqual(waste["static_assets"]["hits"], 1)
        self.assertEqual(report["status_classes"]["4xx"], 1)

    def test_top_error_urls(self):
        report = analyze(self.entries)
        self.assertEqual(report["top_error_urls"][0]["path"], "/missing/")
        self.assertEqual(report["top_error_urls"][0]["statuses"], {"404": 1})

    def test_sitemap_uncrawled(self):
        report = analyze(
            self.entries,
            sitemap_urls=[
                "https://example.com/blog/post/",
                "https://example.com/never-crawled/",
                "https://example.com/",
            ],
        )
        sitemap = report["sitemap"]
        self.assertEqual(sitemap["urls_in_sitemap"], 3)
        self.assertEqual(sitemap["crawled_by_googlebot"], 1)
        self.assertIn("/never-crawled", sitemap["uncrawled_by_googlebot"])
        # "/" was requested by a human, so it is uncrawled but not unrequested
        self.assertIn("/", sitemap["uncrawled_by_googlebot"])
        self.assertNotIn("/", sitemap["never_requested_by_anyone"])
        self.assertIn("/missing", sitemap["crawled_but_not_in_sitemap"])

    def test_report_is_json_serializable(self):
        report = analyze(self.entries, sitemap_urls=["https://example.com/"])
        json.dumps(report)  # must not raise


class TestSitemap(unittest.TestCase):
    def test_xml_urlset(self):
        urls = read_sitemap(os.path.join(ROOT, "examples", "sitemap.xml"))
        self.assertEqual(len(urls), 10)
        self.assertIn("https://example.com/blog/uncrawled-guide/", urls)

    def test_plain_text_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "urls.txt")
            with open(path, "w") as fh:
                fh.write("https://example.com/a/\n# comment\nhttps://example.com/b/\n")
            self.assertEqual(
                read_sitemap(path),
                ["https://example.com/a/", "https://example.com/b/"],
            )


class TestSampleAndCli(unittest.TestCase):
    def test_bundled_sample_numbers(self):
        entries, unparsed = read_logs(
            [os.path.join(ROOT, "examples", "sample-access.log")]
        )
        urls = read_sitemap(os.path.join(ROOT, "examples", "sitemap.xml"))
        report = analyze(entries, unparsed=unparsed, sitemap_urls=urls)
        self.assertEqual(report["total_requests"], 54)
        self.assertEqual(report["unparsed_lines"], 1)
        self.assertEqual(report["googlebot"]["hits"], 31)
        self.assertEqual(report["sitemap"]["crawled_by_googlebot"], 7)
        self.assertEqual(len(report["sitemap"]["uncrawled_by_googlebot"]), 3)
        self.assertEqual(report["top_error_urls"][0]["path"], "/blog/deleted-post/")
        self.assertEqual(report["top_error_urls"][0]["hits"], 3)

    def test_cli_json(self):
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "sla.py"),
             os.path.join(ROOT, "examples", "sample-access.log"),
             "--sitemap", os.path.join(ROOT, "examples", "sitemap.xml"),
             "--json"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["googlebot"]["hits"], 31)

    def test_cli_missing_file(self):
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "sla.py"), "/no/such/access.log"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("no such file", proc.stderr)


if __name__ == "__main__":
    unittest.main()

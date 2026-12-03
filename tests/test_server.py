"""Unit tests for geo-seo-readiness-mcp-lite (zero external dependencies)."""
from __future__ import annotations

import http.server
import pathlib
import sys
import threading
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import server  # noqa: E402


class _RedirectHandler(http.server.BaseHTTPRequestHandler):
    routes: dict[str, tuple[int, dict[str, str], bytes]] = {}

    def do_GET(self) -> None:  # noqa: N802
        spec = self.routes.get(self.path)
        if spec is None:
            self.send_response(404)
            self.end_headers()
            return
        code, headers, body = spec
        self.send_response(code)
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return


class RobotsTests(unittest.TestCase):
    def test_disallow_query_string_does_not_block_root(self) -> None:
        robots = (
            "User-agent: CCBot\n"
            "Disallow: /\n\n"
            "User-agent: *\n"
            "Disallow: /users/\n"
            "Disallow: /?\n"
            "Disallow: *?s=\n"
        )
        groups = server._parse_robots_groups(robots)
        self.assertTrue(server._robots_allowed(groups, "OAI-SearchBot", "https://example.com/"))
        self.assertTrue(server._robots_allowed(groups, "Googlebot", "https://example.com/"))
        self.assertFalse(server._robots_allowed(groups, "CCBot", "https://example.com/"))
        self.assertFalse(server._robots_allowed(groups, "OAI-SearchBot", "https://example.com/?"))
        self.assertFalse(server._robots_allowed(groups, "Googlebot", "https://example.com/blog?s=test"))

    def test_longest_match_and_specific_agent_precedence(self) -> None:
        robots = (
            "User-agent: *\n"
            "Disallow: /private/\n"
            "Allow: /private/public-page\n\n"
            "User-agent: GPTBot\n"
            "Disallow: /\n"
            "Allow: /docs/$\n"
        )
        groups = server._parse_robots_groups(robots)
        self.assertFalse(server._robots_allowed(groups, "OAI-SearchBot", "https://example.com/private/secret"))
        self.assertTrue(server._robots_allowed(groups, "OAI-SearchBot", "https://example.com/private/public-page"))
        self.assertFalse(server._robots_allowed(groups, "GPTBot", "https://example.com/"))
        self.assertTrue(server._robots_allowed(groups, "GPTBot", "https://example.com/docs/"))
        self.assertFalse(server._robots_allowed(groups, "GPTBot", "https://example.com/docs/sub"))


class FetchRedirectAndSsrfTests(unittest.TestCase):
    def setUp(self) -> None:
        class LocalHandler(_RedirectHandler):
            routes = {
                "/": (308, {"Location": "/dest"}, b""),
                "/dest": (200, {"Content-Type": "text/html"}, b"<html><title>OK</title></html>"),
                "/loop": (308, {"Location": "/loop"}, b""),
                "/ssrf-local": (308, {"Location": "http://127.0.0.1/admin"}, b""),
                "/ssrf-scheme": (302, {"Location": "file:///etc/passwd"}, b""),
            }

        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), LocalHandler)
        self.port = self.srv.server_address[1]
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.srv.shutdown()
        self.srv.server_close()

    def test_follows_http_308_and_records_final_url(self) -> None:
        with mock.patch.object(server, "_assert_public", return_value=None):
            res = server._fetch(f"http://127.0.0.1:{self.port}/")
        self.assertEqual(res["status"], 200)
        self.assertEqual(res["final_url"], f"http://127.0.0.1:{self.port}/dest")
        self.assertIsNone(res["error"])

    def test_excessive_redirects_return_unmeasured_error(self) -> None:
        with mock.patch.object(server, "_assert_public", return_value=None):
            res = server._fetch(f"http://127.0.0.1:{self.port}/loop")
        self.assertIsNone(res["status"])
        self.assertIn("Too many redirects", res["error"])

    def test_redirect_to_private_address_is_blocked_per_hop(self) -> None:
        real_assert = server._assert_public
        calls: list[str] = []

        def guard_only_after_initial(host: str) -> None:
            calls.append(host)
            if len(calls) > 1:
                real_assert(host)

        with mock.patch.object(server, "_assert_public", side_effect=guard_only_after_initial):
            with self.assertRaises(ValueError):
                server._fetch(f"http://127.0.0.1:{self.port}/ssrf-local")
        self.assertEqual(len(calls), 2)

    def test_redirect_to_non_http_scheme_is_blocked(self) -> None:
        with mock.patch.object(server, "_assert_public", return_value=None):
            with self.assertRaises(ValueError):
                server._fetch(f"http://127.0.0.1:{self.port}/ssrf-scheme")


class UnmeasuredStatusTests(unittest.TestCase):
    def test_transport_error_is_unmeasured_not_fail(self) -> None:
        err_resp = {
            "url": "https://example.com/x",
            "final_url": "https://example.com/x",
            "status": None,
            "content_type": "",
            "truncated": False,
            "body": b"",
            "ttfb_ms": None,
            "error": "<urlopen error TLS handshake timed out>",
        }
        with mock.patch.object(server, "_fetch", return_value=err_resp):
            report = server.quick_readiness_report("https://example.com/")
        self.assertEqual(report["summary"]["FAIL"], 0)
        self.assertEqual(report["summary"]["UNMEASURED"], 4)
        self.assertTrue(report["sections"]["llms_txt"]["findings"][0].startswith("UNMEASURED:"))
        self.assertTrue(report["sections"]["sitemap"]["findings"][0].startswith("UNMEASURED:"))

    def test_waf_202_challenge_is_unmeasured_not_fail(self) -> None:
        challenge = {
            "url": "https://example.com/x",
            "final_url": "https://example.com/x",
            "status": 202,
            "content_type": "text/html",
            "truncated": False,
            "body": b"",
            "ttfb_ms": 50,
            "error": None,
        }
        with mock.patch.object(server, "_fetch", return_value=challenge):
            llms = server.check_llms_txt("https://example.com/")
            sm = server.check_sitemap("https://example.com/")
        self.assertTrue(llms["findings"][0].startswith("UNMEASURED:"))
        self.assertTrue(sm["findings"][0].startswith("UNMEASURED:"))

    def test_404_still_fails_for_llms_and_sitemap(self) -> None:
        not_found = {
            "url": "https://example.com/x",
            "final_url": "https://example.com/x",
            "status": 404,
            "content_type": "text/plain",
            "truncated": False,
            "body": b"",
            "ttfb_ms": 20,
            "error": "HTTP 404",
        }
        with mock.patch.object(server, "_fetch", return_value=not_found):
            llms = server.check_llms_txt("https://example.com/")
            sm = server.check_sitemap("https://example.com/")
        self.assertTrue(llms["findings"][0].startswith("FAIL:"))
        self.assertTrue(sm["findings"][0].startswith("FAIL:"))


if __name__ == "__main__":
    unittest.main()

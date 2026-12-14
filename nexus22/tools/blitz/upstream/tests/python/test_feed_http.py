"""HTTP transport regressions using a local server; no external network is required."""
import gzip
import os
import ssl
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from unittest.mock import patch

import feeds
from feeds import FeedStore, FeedChallenge, FeedRateLimited, fetch_feed, MAX_BYTES
from requests.exceptions import SSLError as RequestsSSLError
from tests.python.test_rss_fixtures import RSS, fake_parse

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36'


class StubResponse:
    def __init__(self, status, body, headers):
        self.status_code = status
        self.headers = headers
        self.body = body

    def iter_content(self, chunk_size=None):
        yield self.body

    def close(self):
        pass


class StubSession:
    def close(self):
        pass


def setUpModule():
    global _parser_patch
    _parser_patch = patch('feeds._rss_parse', side_effect=fake_parse)
    _parser_patch.start()


def tearDownModule():
    _parser_patch.stop()


class FeedHandler(BaseHTTPRequestHandler):
    server_version = 'feed-test'
    sys_version = ''

    def do_GET(self):
        self.server.calls.append((self.path, dict(self.headers)))
        path = urlsplit(self.path).path
        count = sum(1 for item, _ in self.server.calls if item == self.path)
        if path == '/redirect':
            return self.send_body(302, b'', {'Location': '/feed'})
        if path == '/private-redirect':
            return self.send_body(302, b'', {'Location': f'http://127.0.0.1:{self.server.server_port}/feed'})
        if path == '/gzip':
            return self.send_body(200, gzip.compress(RSS), {'Content-Type': 'application/rss+xml', 'Content-Encoding': 'gzip'})
        if path == '/bad-gzip':
            return self.send_body(200, b'not-gzip', {'Content-Type': 'application/rss+xml', 'Content-Encoding': 'gzip'})
        if path == '/large-gzip':
            return self.send_body(200, gzip.compress(b'x' * (MAX_BYTES + 1)), {'Content-Type': 'application/rss+xml', 'Content-Encoding': 'gzip'})
        if path == '/mislabelled':
            return self.send_body(200, RSS, {'Content-Type': 'text/html; charset=utf-8'})
        if path == '/html':
            return self.send_body(200, b'<html><title>Access denied</title></html>', {'Content-Type': 'text/html'})
        if path == '/429':
            return self.send_body(429, b'rate limited', {'Content-Type': 'text/plain', 'cf-mitigated': 'challenge'})
        if path == '/retry-after':
            return self.send_body(503, b'try later', {'Retry-After': '60'})
        if path == '/challenge':
            return self.send_body(503, b'challenge', {'cf-mitigated': 'challenge', 'Content-Type': 'text/html'})
        if path == '/cloudflare-forbidden':
            self.server_version = 'cloudflare'
            return self.send_body(403, b'forbidden', {'Server': 'cloudflare'})
        if path == '/cf-once':
            if count == 1:
                self.server_version = 'cloudflare'
                return self.send_body(403, b'forbidden', {'Server': 'cloudflare'})
            return self.send_body(200, RSS, {'Content-Type': 'application/rss+xml'})
        if path == '/retry':
            if count == 1:
                return self.send_body(502, b'gateway error')
            return self.send_body(200, RSS, {'Content-Type': 'application/rss+xml'})
        if path == '/always-502':
            return self.send_body(502, b'gateway error')
        return self.send_body(200, RSS, {'Content-Type': 'application/rss+xml'})

    def send_body(self, status, body, headers=None):
        self.send_response(status)
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def log_message(self, *args):
        pass


class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), FeedHandler)
        cls.server.calls = []
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def setUp(self):
        self.server.calls.clear()
        original_web_url = feeds.web_url
        original_public_addresses = feeds.public_addresses

        def allow_test_url(value):
            parsed = urlsplit(value)
            if parsed.hostname == 'feed.example' and parsed.port == self.port:
                return value
            return original_web_url(value)

        def resolve_test_host(host, port):
            if host == 'feed.example':
                return ['127.0.0.1']
            return original_public_addresses(host, port)

        self.web_patch = patch('feeds.web_url', side_effect=allow_test_url)
        self.dns_patch = patch('feeds.public_addresses', side_effect=resolve_test_host)
        self.sleep_patch = patch('feeds.time.sleep')
        self.web_patch.start(); self.dns_patch.start(); self.sleep_patch.start()

    def tearDown(self):
        self.web_patch.stop(); self.dns_patch.stop(); self.sleep_patch.stop()

    def fetch(self, path='/feed'):
        return fetch_feed(f'http://feed.example:{self.port}{path}')

    def test_exact_ua_host_and_gzip(self):
        self.assertEqual(self.fetch('/gzip')[0], RSS)
        _, headers = self.server.calls[0]
        self.assertEqual(headers['User-Agent'], UA)
        self.assertEqual(headers['Host'], f'feed.example:{self.port}')
        self.assertIn('gzip', headers['Accept-Encoding'])

    def test_mislabeled_xml(self):
        self.assertEqual(self.fetch('/mislabelled')[0], RSS)

    def test_invalid_gzip(self):
        with self.assertRaises(Exception):
            self.fetch('/bad-gzip')

    def test_gzip_size_bound(self):
        with self.assertRaisesRegex(ValueError, '2 MB'):
            self.fetch('/large-gzip')

    def test_transient_gateway_retry(self):
        self.assertEqual(self.fetch('/retry')[0], RSS)
        self.assertEqual(len(self.server.calls), 2)

    def test_retry_is_bounded(self):
        with self.assertRaisesRegex(ValueError, 'HTTP 502'):
            self.fetch('/always-502')
        self.assertEqual(len(self.server.calls), 2)

    def test_retry_after_stops(self):
        with self.assertRaises(FeedRateLimited):
            self.fetch('/retry-after')
        self.assertEqual(len(self.server.calls), 1)

    def test_rate_limit_takes_precedence(self):
        with self.assertRaises(FeedRateLimited):
            self.fetch('/429')
        self.assertEqual(len(self.server.calls), 1)

    def test_challenge_not_retried(self):
        with self.assertRaises(FeedChallenge):
            self.fetch('/challenge')
        # One standard request, plus at most one browser-TLS escalation.
        self.assertEqual(len(self.server.calls), 2 if feeds.HAS_CURL_CFFI else 1)

    def test_cloudflare_403_falls_back_to_browser_tls(self):
        calls = []

        def cffi_hop(url, parsed, ip, port, remaining):
            calls.append((url, parsed.hostname, ip, port))
            return StubSession(), StubResponse(200, RSS, {'Content-Type': 'application/rss+xml'})

        with patch('feeds._fetch_cffi_hop', side_effect=cffi_hop):
            self.assertEqual(self.fetch('/cloudflare-forbidden')[0], RSS)
        self.assertEqual(calls, [(f'http://feed.example:{self.port}/cloudflare-forbidden', 'feed.example', '127.0.0.1', self.port)])

    @unittest.skipUnless(feeds.HAS_CURL_CFFI, 'curl-cffi tidak terpasang')
    def test_real_browser_tls_fallback_is_pinned(self):
        self.assertEqual(self.fetch('/cf-once')[0], RSS)
        self.assertEqual(len(self.server.calls), 2)
        self.assertEqual(self.server.calls[1][1]['Host'], f'feed.example:{self.port}')

    def test_cf_clearance_is_scoped_to_hackread(self):
        with patch.dict(os.environ, {'BLITZ_HACKREAD_CF_CLEARANCE': 'clearance-token'}):
            self.assertEqual(feeds._optional_cf_clearance_headers('example.org'), ({}, {}))
            _, cookies = feeds._optional_cf_clearance_headers('www.hackread.com')
            self.assertEqual(cookies, {'cf_clearance': 'clearance-token'})

    def test_html_challenge_rejected(self):
        with self.assertRaisesRegex(ValueError, 'HTML'):
            self.fetch('/html')

    def test_redirect_preserves_user_agent(self):
        self.assertEqual(self.fetch('/redirect')[0], RSS)
        self.assertEqual(len(self.server.calls), 2)
        self.assertTrue(all(headers['User-Agent'] == UA for _, headers in self.server.calls))

    def test_redirect_target_is_revalidated(self):
        with self.assertRaises(ValueError):
            self.fetch('/private-redirect')
        self.assertEqual(len(self.server.calls), 1)

    def test_tls_diagnostic(self):
        error = RequestsSSLError(ssl.SSLCertVerificationError('certificate verify failed'))
        self.assertIn('TLS', FeedStore.error_message(error))

    def test_dns_diagnostic(self):
        from requests.exceptions import ConnectionError
        self.assertIn('DNS', FeedStore.error_message(ConnectionError("Failed to resolve 'feed.example'")))

    def test_proxy_environment_is_not_used(self):
        with patch.dict(os.environ, {'HTTP_PROXY': 'http://127.0.0.1:9', 'HTTPS_PROXY': 'http://127.0.0.1:9'}):
            self.assertEqual(self.fetch('/feed')[0], RSS)


if __name__ == '__main__':
    unittest.main()

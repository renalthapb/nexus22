"""HTTP transport regressions using a local server; no external network is required."""
import gzip
import os
import ssl
import threading
import time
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


FIREFOX_UA = 'Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0'


class ByparrTests(unittest.TestCase):
    """Byparr hanya dipakai sebagai pemberi cookie; feed tetap diunduh sendiri."""

    def test_endpoint_validation(self):
        for bad in ('', 'ftp://127.0.0.1:8191/v1', 'http://user:pw@127.0.0.1:8191/v1',
                    'http://127.0.0.1:8191/other', 'http://127.0.0.1:8191/v1?x=1'):
            with patch.dict(os.environ, {'BLITZ_BYPARR_URL': bad}):
                self.assertIsNone(feeds._byparr_endpoint(), bad)
        with patch.dict(os.environ, {'BLITZ_BYPARR_URL': 'http://127.0.0.1:8191'}):
            self.assertEqual(feeds._byparr_endpoint(), 'http://127.0.0.1:8191/v1')
        with patch.dict(os.environ, {'BLITZ_BYPARR_URL': 'http://127.0.0.1:8191/v1/'}):
            self.assertEqual(feeds._byparr_endpoint(), 'http://127.0.0.1:8191/v1')

    def test_cookie_domain_scoping(self):
        solutions = [
            {'cookies': [
                {'name': 'cf_clearance', 'value': 'ok', 'domain': '.hackread.com'},
                {'name': 'other', 'value': 'x', 'domain': '.evil.example'},
                {'name': 'ua', 'value': 'z', 'domain': 'hackread.com'},
                {'name': 'bad', 'value': 'ctrl\x01'},
                {'name': '', 'value': 'y'},
            ]},
            'not-a-dict',
        ]
        self.assertEqual(feeds._parse_byparr_cookies(solutions, 'www.hackread.com'),
                         {'cf_clearance': 'ok', 'ua': 'z'})
        self.assertEqual(feeds._parse_byparr_cookies(solutions, 'evil.example'), {'other': 'x'})
        self.assertEqual(feeds._parse_byparr_cookies(solutions, 'evil-hackread.com'), {})

    def test_solver_is_disabled_by_default(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop('BLITZ_BYPARR_URL', None)
            self.assertIsNone(feeds._solve_with_byparr('https://www.hackread.com/feed/', time.monotonic() + 5))

    def test_solver_rejects_non_allowlisted_host(self):
        with patch.dict(os.environ, {'BLITZ_BYPARR_URL': 'http://127.0.0.1:8191/v1'}):
            self.assertIsNone(feeds._solve_with_byparr('https://evil.example/feed', time.monotonic() + 5))

    def test_byparr_cookie_is_used_for_pinned_redownload(self):
        """Challenge -> Byparr memberi cookie -> unduhan ulang dengan cookie sukses."""
        import json as _json

        class FakeResponse:
            status_code = 200
            headers = {'Content-Type': 'application/json'}

            def __init__(self, body):
                self.body = body

            def iter_content(self, chunk_size=None):
                yield self.body

            def close(self):
                pass

        class FakeSession:
            def __init__(self):
                self.trust_env = True
                self.posted = None

            def post(self, url, data=None, headers=None, stream=None, timeout=None, verify=None):
                self.posted = (url, _json.loads(data.decode()), headers)
                return FakeResponse(_json.dumps({
                    'status': 'ok',
                    'message': 'Challenge solved!',
                    'solution': {'userAgent': FIREFOX_UA,
                                 'cookies': [{'name': 'cf_clearance', 'value': 'tok', 'domain': '.hackread.com'}]},
                }).encode())

            def close(self):
                pass

        session = FakeSession()
        hop_calls, agents, budgets = [], [], []
        clock = [1000.0]
        original_post = session.post

        def slow_post(*args, **kwargs):
            clock[0] += 60  # lebih lama daripada FETCH_DEADLINE
            return original_post(*args, **kwargs)
        session.post = slow_post

        def cffi_hop(url, parsed, ip, port, remaining, cookies=None, headers_extra=None):
            hop_calls.append((url, ip, dict(cookies or {})))
            agents.append((headers_extra or {}).get('User-Agent'))
            budgets.append(remaining)
            if cookies and url == 'https://www.hackread.com/feed/':
                return StubSession(), StubResponse(301, b'', {'Location': 'https://hackread.com/feed/'})
            if cookies:
                return StubSession(), StubResponse(200, RSS, {'Content-Type': 'application/rss+xml'})
            return StubSession(), StubResponse(503, b'challenge',
                                               {'Server': 'cloudflare', 'cf-mitigated': 'challenge'})

        with patch.dict(os.environ, {'BLITZ_BYPARR_URL': 'http://127.0.0.1:8191/v1'}), \
             patch('feeds._byparr_session', return_value=session), \
             patch('feeds.time.monotonic', side_effect=lambda: clock[0]), \
             patch('feeds._new_pinned_session') as pinned_factory, \
             patch('feeds.public_addresses', return_value=['93.184.216.34']), \
             patch('feeds._fetch_cffi_hop', side_effect=cffi_hop):
            pinned_factory.return_value.get.return_value = StubResponse(
                503, b'challenge', {'Server': 'cloudflare', 'cf-mitigated': 'challenge'})
            raw, base = feeds.fetch_feed('https://www.hackread.com/feed/')

        self.assertEqual(raw, RSS)
        self.assertEqual(base, 'https://hackread.com/feed/')
        # Byparr menerima permintaan returnOnlyCookies untuk URL feed asli.
        endpoint, payload, headers = session.posted
        self.assertEqual(endpoint, 'http://127.0.0.1:8191/v1')
        self.assertEqual(payload['cmd'], 'request.get')
        self.assertEqual(payload['url'], 'https://www.hackread.com/feed/')
        self.assertTrue(payload['returnOnlyCookies'])
        self.assertEqual(headers['Content-Type'], 'application/json')
        # Tanpa cookie (ditolak), dengan cookie (redirect), lalu tetap dengan cookie (lolos).
        self.assertEqual([ip for _, ip, _ in hop_calls], ['93.184.216.34'] * 3)
        self.assertEqual(hop_calls[0][2], {})
        self.assertEqual([c for _, _, c in hop_calls[1:]], [{'cf_clearance': 'tok'}] * 2)
        self.assertEqual(agents, [None, FIREFOX_UA, FIREFOX_UA])
        self.assertEqual(budgets, [feeds.FETCH_DEADLINE] * 3)
        self.assertEqual(feeds._byparr_request_args({'userAgent': FIREFOX_UA, 'cookies': []}, 'evil.example'), {})

    def test_impersonation_follows_user_agent(self):
        for agent, expected in ((FIREFOX_UA, 'firefox'), (None, feeds.BROWSER_IMPERSONATE)):
            with patch('feeds.cffi_requests.Session') as factory:
                feeds._fetch_cffi_hop('https://www.hackread.com/feed/', feeds.urlsplit('https://www.hackread.com/feed/'),
                                      '93.184.216.34', 443, 5, headers_extra={'User-Agent': agent} if agent else None)
            self.assertEqual(factory.call_args.kwargs['impersonate'], expected)

    def test_byparr_not_attempted_for_other_hosts(self):
        with patch.dict(os.environ, {'BLITZ_BYPARR_URL': 'http://127.0.0.1:8191/v1'}), \
             patch('feeds._byparr_session') as byparr_session, \
             patch('feeds._new_pinned_session') as pinned_factory, \
             patch('feeds._fetch_cffi_hop') as cffi_hop:
            pinned_factory.return_value.get.return_value = StubResponse(
                503, b'challenge', {'Server': 'cloudflare', 'cf-mitigated': 'challenge'})
            cffi_hop.return_value = (StubSession(), StubResponse(
                503, b'challenge', {'Server': 'cloudflare', 'cf-mitigated': 'challenge'}))
            with self.assertRaises(FeedChallenge):
                feeds.fetch_feed('https://example.org/feed')
        byparr_session.assert_not_called()

    def test_byparr_failure_still_raises_challenge(self):
        with patch.dict(os.environ, {'BLITZ_BYPARR_URL': 'http://127.0.0.1:8191/v1'}), \
             patch('feeds.public_addresses', return_value=['93.184.216.34']), \
             patch('feeds._new_pinned_session') as pinned_factory, \
             patch('feeds._fetch_cffi_hop') as cffi_hop, \
             patch('feeds._byparr_session') as byparr_session:
            pinned_factory.return_value.get.return_value = StubResponse(
                503, b'challenge', {'Server': 'cloudflare', 'cf-mitigated': 'challenge'})
            cffi_hop.return_value = (StubSession(), StubResponse(
                503, b'challenge', {'Server': 'cloudflare', 'cf-mitigated': 'challenge'}))
            byparr_session.return_value.post.side_effect = feeds.RequestsConnectionError('no byparr')
            with self.assertRaisesRegex(FeedChallenge, 'Byparr tidak dapat dihubungi'):
                feeds.fetch_feed('https://www.hackread.com/feed')
            self.assertEqual(byparr_session.return_value.post.call_count, 1)


if __name__ == '__main__':
    unittest.main()

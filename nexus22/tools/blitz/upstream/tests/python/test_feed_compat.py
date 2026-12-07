"""Compatibility tests for sequential fetching, parser normalization and diagnostics."""
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from feeds import FeedStore, FeedRateLimited, fetch_feed, parse_feed, SOCKET_TIMEOUT
from diagnose_feeds import check, configured_feeds
from tests.python.test_rss_fixtures import RSS, fake_parse
from requests.exceptions import ConnectionError as RequestsConnectionError


def setUpModule():
    global _parser_patch
    _parser_patch = patch('feeds._rss_parse', side_effect=fake_parse)
    _parser_patch.start()


def tearDownModule():
    _parser_patch.stop()


class FakeResponse:
    status_code = 200
    headers = {'Content-Type': 'application/rss+xml', 'Content-Length': str(len(RSS)), 'Content-Encoding': 'identity'}

    def iter_content(self, chunk_size=65536):
        yield RSS

    def close(self):
        pass


class FakeSession:
    def get(self, *args, **kwargs):
        return FakeResponse()

    def close(self):
        pass


class CompatibilityTests(unittest.TestCase):
    def test_sequential_and_continue(self):
        with tempfile.TemporaryDirectory() as directory:
            store = FeedStore(Path(directory) / 'feeds.sqlite3')
            expected = [feed['url'] for feed in store.state()['feeds']]
            calls = []
            active = 0
            lock = threading.Lock()

            def fetch(url):
                nonlocal active
                with lock:
                    active += 1
                    calls.append((url, active))
                try:
                    time.sleep(.005)
                    if url == expected[0]:
                        raise OSError(104, 'reset')
                    return RSS, url
                finally:
                    with lock:
                        active -= 1

            result = store.refresh(fetch)
            self.assertEqual(calls, [(url, 1) for url in expected])
            self.assertEqual(len(result['refresh']['results']), 8)
            self.assertIn('104', result['refresh']['results'][0]['error'])
            self.assertTrue(all(item['error'] is None for item in result['refresh']['results'][1:]))

    def test_timeout_and_dns_order(self):
        with patch('feeds.public_addresses', return_value=['2001:4860:4860::8888', '8.8.8.8']), patch('feeds._new_pinned_session', return_value=FakeSession()) as factory:
            self.assertEqual(fetch_feed('https://example.org/feed'), (RSS, 'https://example.org/feed'))
        self.assertEqual(factory.call_args.args[1], '2001:4860:4860::8888')
        self.assertEqual(factory.call_args.args[-1], 'https')
        self.assertEqual(SOCKET_TIMEOUT, 10)

    def test_relative_xml_base_and_dates(self):
        raw = b'''<feed xmlns="http://www.w3.org/2005/Atom" xml:base="https://example.org/news/"><entry xml:base="2026/"><title>Story</title><link xml:base="dec/" href="a"/><published>invalid</published><updated>2026-12-01T10:00:00+07:00</updated></entry></feed>'''
        article = parse_feed(raw, 'https://example.org/feed')[0]
        self.assertEqual(article['url'], 'https://example.org/news/2026/dec/a')
        self.assertEqual(article['published'], '2026-12-01T03:00:00+00:00')

    def test_xml_base_unsafe(self):
        raw = b'<rss xml:base="http://127.0.0.1/"><channel><item><title>Test</title><link>secret</link></item></channel></rss>'
        with patch('feeds._rss_parse', return_value=type('Root', (), {'model_extra': {'@xml:base': 'http://127.0.0.1/'}, 'channel': type('ChannelTag', (), {'content': type('Channel', (), {'items': [type('ItemTag', (), {'content': type('Item', (), {'title': type('TextTag', (), {'content': 'Test'})(), 'links': [type('LinkTag', (), {'content': 'secret'})()]})()})()]})()})()})):
            self.assertEqual(parse_feed(raw, 'https://example.org/feed'), [])

    def test_diagnostics(self):
        self.assertIn('DNS', FeedStore.error_message(socket.gaierror(-2, 'not found')))
        self.assertIn('HTTP', FeedStore.error_message(RequestsConnectionError('HTTP response failed')))
        with self.assertRaises(ValueError) as error:
            parse_feed(b'<rss>', 'https://example.org')
        self.assertIn('XML', FeedStore.error_message(error.exception))

    def test_diagnostic_read_only(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'feeds.sqlite3'
            self.assertEqual(len(configured_feeds(directory)), 8)
            self.assertFalse(path.exists())
            store = FeedStore(path)
            before = path.read_bytes()
            feeds = configured_feeds(directory)
            log = []
            self.assertEqual(check(feeds, fetch=lambda url: (RSS, url), emit=log.append), 0)
            self.assertEqual(path.read_bytes(), before)
            self.assertIn('8/8', log[-1])

    def test_diagnostic_rate_limit(self):
        calls = []

        def fail(url):
            calls.append(url)
            raise FeedRateLimited('HTTP 429')

        self.assertEqual(check([{'source': 'Test', 'url': 'https://example.org/feed', 'fallback_url': 'https://example.org/alt'}], fetch=fail, emit=lambda message: None), 1)
        self.assertEqual(calls, ['https://example.org/feed'])


if __name__ == '__main__':
    unittest.main()

"""Regression tests for Cloudflare diagnostics, official fallback and manual RSS import."""
import base64
import contextlib
import sqlite3
import tempfile
import unittest
import uuid
import urllib.error
from pathlib import Path
from unittest.mock import patch

from feeds import FeedStore, FeedChallenge, FeedRateLimited, MAX_BYTES
from tests.python.test_rss_fixtures import RSS, ATOM, fake_parse
from tests.python.test_feeds import FeedAPITests


def setUpModule():
    global _parser_patch
    _parser_patch = patch('feeds._rss_parse', side_effect=fake_parse)
    _parser_patch.start()


def tearDownModule():
    _parser_patch.stop()


class RecoveryStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'feeds.sqlite3'
        self.store = FeedStore(self.path)
        for feed in self.store.state()['feeds'][1:]:
            self.store.delete(feed['id'])
        self.feed = self.store.state()['feeds'][0]
        self.alternative = 'https://example.org/official-rss'
        self.store.save({**self.feed, 'fallback_url': self.alternative})

    def tearDown(self):
        self.tmp.cleanup()

    def test_fallback_and_persistence(self):
        calls = []

        def fetch(url):
            calls.append(url)
            if url == self.feed['url']:
                raise FeedChallenge('Cloudflare Challenge')
            return ATOM, url

        result = self.store.refresh(fetch)
        self.assertEqual(calls, [self.feed['url'], self.alternative])
        self.assertEqual(result['refresh']['added'], 1)
        saved = FeedStore(self.path).state()['feeds'][0]
        self.assertEqual(saved['last_method'], 'fallback')
        self.assertIsNone(saved['error'])
        self.assertIn('Cloudflare', saved['primary_error'])
        self.assertEqual(saved['fallback_url'], self.alternative)
        self.assertEqual(result['articles'][0]['url'], 'https://example.org/story')

    def test_primary_and_rate_limit(self):
        with patch('feeds.fetch_feed', return_value=(RSS, self.feed['url'])) as fetch:
            result = self.store.refresh()
            fetch.assert_called_once_with(self.feed['url'])
            self.assertEqual(result['feeds'][0]['last_method'], 'primary')
        with patch('feeds.fetch_feed', side_effect=FeedRateLimited('HTTP 429')) as fetch:
            result = self.store.refresh()
            fetch.assert_called_once_with(self.feed['url'])
            self.assertIn('429', result['feeds'][0]['error'])
            self.assertEqual(len(result['articles']), 2)

    def test_double_failure_and_cache(self):
        self.store.refresh(lambda url: (RSS, url))
        result = self.store.refresh(lambda url: (_ for _ in ()).throw(FeedChallenge('Cloudflare Challenge')))
        self.assertEqual(len(result['articles']), 2)
        self.assertIn('Alternatif:', result['feeds'][0]['error'])

    def test_import_and_history(self):
        self.store.refresh(lambda url: (RSS, url))
        article_id = self.store.state()['articles'][0]['id']
        self.store.record([article_id], str(uuid.uuid4()))
        result = self.store.import_xml(self.feed['id'], base64.b64encode(RSS).decode())
        self.assertEqual(result['import']['added'], 0)
        self.assertEqual(result['feeds'][0]['last_method'], 'manual')
        self.assertEqual(result['articles'][0]['selected_count'], 1)
        result = self.store.import_xml(self.feed['id'], base64.b64encode(ATOM).decode(), self.alternative)
        self.assertEqual(result['import']['added'], 1)
        self.assertEqual(len(FeedStore(self.path).state()['articles']), 3)

    def test_import_rejects_invalid(self):
        invalid = (b'', b'<html/>', b'<!DOCTYPE rss [<!ENTITY x SYSTEM "file:///etc/passwd">]><rss>&x;</rss>', b'x' * (MAX_BYTES + 1))
        for raw in invalid:
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                self.store.import_xml(self.feed['id'], base64.b64encode(raw).decode())
        with self.assertRaises(ValueError):
            self.store.import_xml(self.feed['id'], 'invalid!')
        with self.assertRaises(ValueError):
            self.store.import_xml(self.feed['id'], base64.b64encode(ATOM).decode(), 'http://127.0.0.1')
        self.assertEqual(self.store.state()['articles'], [])

    def test_fallback_url_validation(self):
        for url in (self.feed['url'], 'http://127.0.0.1/', 'file:///tmp/a'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                self.store.save({**self.feed, 'fallback_url': url})
        self.store.save({**self.feed, 'is_active': False, 'fallback_url': self.alternative})
        self.assertEqual(self.store.state()['feeds'][0]['fallback_url'], self.alternative)
        with self.assertRaises(ValueError):
            self.store.import_xml(self.feed['id'], base64.b64encode(ATOM).decode())

    def test_migrate_v13(self):
        self.store.refresh(lambda url: (RSS, url))
        article_id = self.store.state()['articles'][0]['id']
        self.store.record([article_id], str(uuid.uuid4()))
        with contextlib.closing(sqlite3.connect(self.path)) as db, db:
            for column in ('fallback_url', 'last_method', 'primary_error'):
                db.execute('ALTER TABLE feeds DROP COLUMN ' + column)
        result = FeedStore(self.path).state()
        self.assertEqual(len(result['feeds']), 1)
        self.assertEqual(result['articles'][0]['selected_count'], 1)
        self.assertIsNone(result['feeds'][0]['fallback_url'])


class RecoveryAPITests(unittest.TestCase):
    setUp = FeedAPITests.setUp
    tearDown = FeedAPITests.tearDown
    post = FeedAPITests.post

    def test_import_route(self):
        feed_id = self.server.feed_store.state()['feeds'][0]['id']
        payload = {'id': feed_id, 'xml_base64': base64.b64encode(RSS).decode()}
        result = self.post('/api/feeds/import', payload)
        self.assertEqual(result['import']['added'], 2)
        self.assertEqual(result['feeds'][0]['last_method'], 'manual')
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.post('/api/feeds/import', payload, {'Origin': 'https://evil.example'})
        self.assertEqual(error.exception.code, 403)
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.post('/api/feeds/import', {'id': feed_id, 'xml_base64': base64.b64encode(b'<html/>').decode()})
        self.assertEqual(error.exception.code, 400)


del FeedAPITests

if __name__ == '__main__':
    unittest.main()

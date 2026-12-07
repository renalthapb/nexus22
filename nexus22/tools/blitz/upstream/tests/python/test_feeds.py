import json
import tempfile
import threading
import unittest
import urllib.request
import urllib.error
import uuid
from pathlib import Path
from http.server import ThreadingHTTPServer
from unittest.mock import patch

from app import Handler
from feeds import FeedStore, parse_feed, canonical, web_url, public_addresses
from tests.python.test_rss_fixtures import RSS, ATOM, RDF, fake_parse


def setUpModule():
    global _parser_patch
    _parser_patch = patch('feeds._rss_parse', side_effect=fake_parse)
    _parser_patch.start()


def tearDownModule():
    _parser_patch.stop()


def fixture(url):
    return RSS, url


class ParserTests(unittest.TestCase):
    def test_rss(self):
        items = parse_feed(RSS, 'https://news.example.org/feed')
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]['url'], 'https://news.example.org/update?id=2')
        self.assertEqual(items[0]['title'], 'Security update & test')
        self.assertEqual(items[0]['published'], '2026-11-30T12:00:00+00:00')
        self.assertIsNone(items[1]['published'])

    def test_atom(self):
        article = parse_feed(ATOM, 'https://news.example.org/feed')[0]
        self.assertEqual(article['url'], 'https://news.example.org/story')
        self.assertEqual(article['published'], '2026-11-30T05:00:00+00:00')

    def test_rdf(self):
        article = parse_feed(RDF, 'https://news.example.org/feed')[0]
        self.assertEqual(article['title'], 'RDF item')
        self.assertEqual(article['url'], 'https://news.example.org/rdf')
        self.assertEqual(article['published'], '2026-11-30T12:00:00+00:00')

    def test_invalid_xml_and_entity(self):
        for raw in (b'<!DOCTYPE rss [<!ENTITY x SYSTEM "file:///etc/passwd">]><rss>&x;</rss>', b'<html/>', b'<rss>'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_feed(raw, 'https://example.org')

    def test_public_url(self):
        for url in ['file:///tmp/a', 'http://127.0.0.1/', 'http://169.254.169.254/', 'http://[::1]/', 'http://localhost/', 'https://user:pass@example.org/', 'https://example.org:444/', 'https://example.org\\@evil.org/']:
            with self.subTest(url=url), self.assertRaises(ValueError):
                web_url(url)
        self.assertEqual(canonical('https://EXAMPLE.org/story?x=1&utm_source=a#top'), 'https://example.org/story?x=1')

    def test_dns_private(self):
        with patch('feeds.socket.getaddrinfo', return_value=[(2, 1, 6, '', ('10.0.0.1', 80))]):
            with self.assertRaises(ValueError):
                public_addresses('example.org', 80)


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'feeds.sqlite3'
        self.store = FeedStore(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_seed_and_config_persistent(self):
        self.assertEqual(len(self.store.state()['feeds']), 8)
        feed = self.store.state()['feeds'][0]
        self.store.save({**feed, 'is_active': False})
        self.store.delete(feed['id'])
        self.store.save({'source': 'Custom', 'url': 'https://example.org/feed', 'is_active': True})
        feeds = FeedStore(self.path).state()['feeds']
        self.assertEqual(len(feeds), 8)
        self.assertNotIn(feed['source'], [item['source'] for item in feeds])
        self.assertIn('Custom', [item['source'] for item in feeds])

    def test_dedup_refresh_and_history(self):
        first = self.store.refresh(fixture)
        self.assertEqual(first['refresh']['added'], 2)
        self.assertEqual(len(first['articles'][0]['active_feed_ids']), 8)
        self.assertEqual(self.store.refresh(fixture)['refresh']['added'], 0)
        article_id = first['articles'][0]['id']
        request_id = str(uuid.uuid4())
        self.store.record([article_id], request_id)
        self.store.record([article_id], request_id)
        self.assertEqual(self.store.state()['articles'][0]['selected_count'], 1)
        self.store.record([article_id], str(uuid.uuid4()))
        for feed in self.store.state()['feeds']:
            self.store.delete(feed['id'])
        records = FeedStore(self.path).state()['articles']
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]['selected_count'], 2)
        self.assertTrue(records[0]['first_selected'])
        self.assertEqual(records[0]['active_feed_ids'], [])

    def test_failed_refresh_keeps_cache(self):
        self.store.refresh(fixture)
        def fail(url):
            raise OSError('network')
        result = self.store.refresh(fail)
        self.assertEqual(len(result['articles']), 2)
        self.assertTrue(all(feed['error'] for feed in result['feeds']))
        self.assertTrue(all(feed['last_success'] for feed in result['feeds']))

    def test_atomic_record(self):
        article_id = self.store.refresh(fixture)['articles'][0]['id']
        request_id = str(uuid.uuid4())
        with self.assertRaises(ValueError):
            self.store.record([article_id, 9999], request_id)
        self.assertEqual(self.store.state()['articles'][0]['selected_count'], 0)
        self.store.record([article_id], request_id)
        for ids in [[], [article_id, article_id], [True], [0]]:
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                self.store.record(ids, str(uuid.uuid4()))

    def test_record_accepts_more_than_six_unique_articles(self):
        stamp = '2026-12-01T00:00:00+00:00'
        ids = []
        with self.store.db() as db:
            for index in range(8):
                cursor = db.execute(
                    'INSERT INTO articles(url,title,first_seen,source) VALUES(?,?,?,?)',
                    (f'https://news.example.org/issue-{index}', f'Issue {index}', stamp, 'Fixture'),
                )
                ids.append(cursor.lastrowid)
        self.store.record(ids[:7], str(uuid.uuid4()))
        state = self.store.state()['articles']
        self.assertEqual(len(state), 7)
        self.assertEqual(sum(article['selected_count'] for article in state), 7)
        self.assertTrue(all(article['selected_count'] == 1 for article in state))

    def test_edit_feed_url_and_inactive(self):
        self.store.refresh(fixture)
        feed = self.store.state()['feeds'][0]
        self.store.save({**feed, 'url': 'https://example.org/changed', 'is_active': False})
        self.assertNotIn(feed['id'], self.store.state()['articles'][0]['active_feed_ids'])
        self.assertIsNone(self.store.state()['feeds'][0]['last_success'])

    def test_duplicate_feed(self):
        feed = self.store.state()['feeds'][0]
        with self.assertRaises(ValueError):
            self.store.save({'source': 'Duplicate', 'url': feed['url'], 'is_active': True})


class FeedAPITests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.server.feed_store = FeedStore(Path(self.tmp.name) / 'db.sqlite3')
        self.server.allowed_hosts = set()
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.tmp.cleanup()

    def post(self, path, data, headers=None):
        request = urllib.request.Request(
            self.base + path,
            data=json.dumps(data).encode(),
            headers={'Content-Type': 'application/json', **(headers or {})},
        )
        with urllib.request.urlopen(request) as response:
            return json.load(response)

    def test_flow(self):
        with urllib.request.urlopen(self.base + '/api/feeds') as response:
            self.assertEqual(len(json.load(response)['feeds']), 8)
        with urllib.request.urlopen(self.base + '/feeds.js') as response:
            self.assertIn(b'copySelectedPrompt', response.read())
        with patch('feeds.fetch_feed', side_effect=fixture):
            data = self.post('/api/feeds/refresh', {})
        article_id = data['articles'][0]['id']
        data = self.post('/api/feeds/record', {'ids': [article_id], 'request_id': str(uuid.uuid4())})
        self.assertEqual(data['articles'][0]['selected_count'], 1)
        feed = data['feeds'][0]
        self.post('/api/feeds/save', {**feed, 'is_active': False})
        self.post('/api/feeds/delete', {'id': feed['id']})

    def test_record_api_accepts_more_than_six_articles(self):
        stamp = '2026-12-01T00:00:00+00:00'
        ids = []
        with self.server.feed_store.db() as db:
            for index in range(8):
                cursor = db.execute(
                    'INSERT INTO articles(url,title,first_seen,source) VALUES(?,?,?,?)',
                    (f'https://api.example.org/issue-{index}', f'API issue {index}', stamp, 'API fixture'),
                )
                ids.append(cursor.lastrowid)
        result = self.post('/api/feeds/record', {'ids': ids[:7], 'request_id': str(uuid.uuid4())})
        self.assertEqual(len(result['articles']), 7)
        self.assertEqual(sum(article['selected_count'] for article in result['articles']), 7)

    def test_bad_requests(self):
        cases = [
            ('/api/feeds/save', {'source': 'bad', 'url': 'http://127.0.0.1/', 'is_active': True}, {}, 400),
            ('/api/feeds/record', {'ids': []}, {}, 400),
            ('/api/feeds/refresh', {}, {'Origin': 'https://evil.example'}, 403),
            ('/api/feeds/refresh', {}, {'Host': 'evil.example'}, 403),
        ]
        for path, data, headers, code in cases:
            with self.subTest(path=path), self.assertRaises(urllib.error.HTTPError) as error:
                self.post(path, data, headers)
            self.assertEqual(error.exception.code, code)


if __name__ == '__main__':
    unittest.main()

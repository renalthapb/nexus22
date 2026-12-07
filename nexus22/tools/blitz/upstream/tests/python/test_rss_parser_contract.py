"""Real rss-parser 4.x integration tests; skipped only in offline environments without it."""
import unittest
from unittest.mock import patch

from feeds import parse_feed
from tests.python.test_rss_fixtures import RSS, ATOM, RDF

try:
    from rss_parser import parse as real_rss_parse
except ImportError:
    real_rss_parse = None


@unittest.skipIf(real_rss_parse is None, 'rss-parser belum terpasang pada lingkungan pengujian ini')
class RealRSSParserTests(unittest.TestCase):
    def setUp(self):
        self.parser_patch = patch('feeds._rss_parse', side_effect=real_rss_parse)
        self.parser_patch.start()

    def tearDown(self):
        self.parser_patch.stop()

    def test_rss_20(self):
        items = parse_feed(RSS, 'https://news.example.org/feed')
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]['title'], 'Security update & test')
        self.assertEqual(items[0]['url'], 'https://news.example.org/update?id=2')

    def test_atom_10(self):
        items = parse_feed(ATOM, 'https://news.example.org/feed')
        self.assertEqual(items[0]['title'], 'Atom update')
        self.assertEqual(items[0]['url'], 'https://news.example.org/story')

    def test_rdf_10(self):
        items = parse_feed(RDF, 'https://news.example.org/feed')
        self.assertEqual(items[0]['title'], 'RDF item')
        self.assertEqual(items[0]['url'], 'https://news.example.org/rdf')
        self.assertEqual(items[0]['published'], '2026-11-30T12:00:00+00:00')

    def test_dtd_entities_rejected(self):
        raw = b'<!DOCTYPE rss [<!ENTITY x SYSTEM "file:///etc/passwd">]><rss>&x;</rss>'
        with self.assertRaises(ValueError):
            parse_feed(raw, 'https://news.example.org/feed')


if __name__ == '__main__':
    unittest.main()

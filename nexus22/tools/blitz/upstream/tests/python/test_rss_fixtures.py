"""Small parser-model fixtures used when rss-parser is unavailable in offline test runners."""
from datetime import datetime, timezone, timedelta

RSS = b'''<rss version="2.0"><channel><title>Fixture</title><link>https://news.example.org/</link><description>Fixture feed</description><item><title>Security update &amp; test</title><link>https://news.example.org/update?utm_source=rss&amp;id=2</link><pubDate>Mon, 30 Nov 2026 12:00:00 GMT</pubDate></item><item><title>Duplicate</title><link>https://news.example.org/update?id=2#fragment</link></item><item><title>Unsafe</title><link>javascript:alert(1)</link></item><item><title>Other update</title><link>https://news.example.org/other</link></item></channel></rss>'''
ATOM = b'''<feed xmlns="http://www.w3.org/2005/Atom"><id>https://news.example.org/feed</id><title>Fixture</title><updated>2026-11-30T12:00:00Z</updated><entry><id>tag:news.example.org,2026:story</id><title>Atom update</title><link rel="self" href="/feed"/><link href="/story"/><published>2026-11-30T12:00:00+07:00</published></entry></feed>'''
RDF = b'''<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns="http://purl.org/rss/1.0/" xmlns:dc="http://purl.org/dc/elements/1.1/"><channel><title>Fixture RDF</title><link>https://news.example.org/</link><description>RDF fixture</description></channel><item rdf:about="https://news.example.org/rdf"><title>RDF item</title><link>https://news.example.org/rdf</link><dc:date>2026-11-30T12:00:00Z</dc:date></item></rdf:RDF>'''


class Tag:
    def __init__(self, content=None, attributes=None):
        self.content = content
        self.attributes = attributes or {}

    def __str__(self):
        return "" if self.content is None else str(self.content)


class Model:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)
        self.model_extra = kwargs.pop("model_extra", {}) if "model_extra" in kwargs else {}


def rss_model():
    entries = [
        Tag(Model(title=Tag("Security update & test"), links=[Tag("https://news.example.org/update?utm_source=rss&id=2")], pub_date=Tag(datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)))),
        Tag(Model(title=Tag("Duplicate"), links=[Tag("https://news.example.org/update?id=2#fragment")])),
        Tag(Model(title=Tag("Unsafe"), links=[Tag("javascript:alert(1)")])),
        Tag(Model(title=Tag("Other update"), links=[Tag("https://news.example.org/other")])),
    ]
    return Model(channel=Tag(Model(items=entries)))


def atom_model(with_base=False):
    if with_base:
        entry = Model(
            title=Tag("Story"),
            links=[Tag(None, {"href": "a", "rel": "alternate", "xml_base": "dec/"})],
            published=Tag("invalid"),
            updated=Tag(datetime(2026, 12, 1, 10, 0, tzinfo=timezone(timedelta(hours=7)))),
        )
        return Model(feed=Tag(Model(entries=[Tag(entry, {"xml_base": "2026/"})]), {"xml_base": "https://example.org/news/"}))
    entry = Model(
        title=Tag("Atom update"),
        links=[Tag(None, {"rel": "self", "href": "/feed"}), Tag(None, {"href": "/story"})],
        published=Tag(datetime(2026, 11, 30, 12, 0, tzinfo=timezone(timedelta(hours=7)))),
        updated=None,
    )
    return Model(feed=Tag(Model(entries=[Tag(entry)])))


def rdf_model():
    item = Model(
        title=Tag("RDF item"),
        link=Tag("https://news.example.org/rdf"),
        model_extra={"dc:date": "2026-11-30T12:00:00Z"},
    )
    channel = Model(title=Tag("Fixture RDF"), link=Tag("https://news.example.org/"), description=Tag("RDF fixture"))
    return Model(channel=Tag(channel), items=[Tag(item)])


def fake_parse(data):
    raw = data.encode() if isinstance(data, str) else bytes(data)
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("entities are disabled")
    if b"xml:base=\"https://example.org/news/\"" in raw:
        return atom_model(with_base=True)
    if b"<rdf:RDF" in raw or b":RDF" in raw:
        return rdf_model()
    if b"<feed" in raw:
        return atom_model()
    if b"<rss" in raw and b"<channel" in raw:
        return rss_model()
    raise ValueError("InvalidXMLError: invalid or unknown feed XML")

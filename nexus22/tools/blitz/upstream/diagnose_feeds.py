"""Read-only live feed diagnostic using the same transport as the generator."""
import argparse
import contextlib
import sqlite3
import time
from pathlib import Path
from feeds import DEFAULT_FEEDS, FeedStore, FeedRateLimited, fetch_feed, parse_feed


def configured_feeds(data_dir):
    path = Path(data_dir) / 'feeds.sqlite3'
    if not path.exists():
        return [{'source': name, 'url': url, 'fallback_url': None} for name, url in DEFAULT_FEEDS]
    with contextlib.closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        return [dict(r) for r in db.execute('SELECT * FROM feeds WHERE is_active=1 ORDER BY id')]


def check(feeds, fetch=fetch_feed, emit=print):
    failed = 0
    for feed in feeds:
        started = time.monotonic()
        try:
            raw, base = fetch(feed['url'])
            items = parse_feed(raw, base)
            msg = f'OK | utama | {len(items)} artikel | {len(raw)} byte'
        except Exception as e:
            primary = FeedStore.error_message(e)
            if feed.get('fallback_url') and not isinstance(e, FeedRateLimited):
                try:
                    raw, base = fetch(feed['fallback_url'])
                    items = parse_feed(raw, base)
                    msg = f'OK | alternatif | {len(items)} artikel | {len(raw)} byte | utama: {primary}'
                except Exception as alt:
                    failed += 1
                    msg = f'GAGAL | utama: {primary} | alternatif: {FeedStore.error_message(alt)}'
            else:
                failed += 1
                msg = f'GAGAL | {primary}'
        emit(f"{feed['source']} | {msg} | {time.monotonic()-started:.1f}s")
    emit(f'{len(feeds)-failed}/{len(feeds)} feed berhasil. Database tidak diubah.')
    return failed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data-dir', type=Path, default=Path(__file__).resolve().parent/'data')
    p.add_argument('--source', help='Nama sumber, persis atau sebagian (case-insensitive)')
    args = p.parse_args()
    feeds = configured_feeds(args.data_dir)
    if args.source:
        feeds = [f for f in feeds if args.source.casefold() in f['source'].casefold()]
    if not feeds:
        p.error('Tidak ada sumber aktif yang cocok.')
    return int(bool(check(feeds, emit=lambda line: print(line, flush=True))))

if __name__ == '__main__':
    raise SystemExit(main())

"""Public RSS/Atom retrieval and persistent local issue selection."""
import base64
import binascii
import contextlib
import datetime as dt
import email.utils
import ipaddress
import json
import os
import socket
import sqlite3
import ssl
import threading
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, urljoin, quote

import requests
from requests.adapters import HTTPAdapter
from requests.exceptions import (
    ConnectionError as RequestsConnectionError,
    InvalidURL as RequestsInvalidURL,
    InvalidProxyURL,
    RequestException,
    SSLError as RequestsSSLError,
    Timeout as RequestsTimeout,
)
from urllib3 import HTTPConnectionPool, HTTPSConnectionPool
from urllib3.exceptions import HTTPError as Urllib3HTTPError

try:
    from curl_cffi import requests as cffi_requests
    from curl_cffi.const import CurlOpt
    from curl_cffi.curl import CurlError as CffiCurlError
    from curl_cffi.requests.errors import RequestsError as CffiRequestsError
    CffiError = (CffiRequestsError, CffiCurlError)
    HAS_CURL_CFFI = True
except ImportError:
    cffi_requests = None
    CurlOpt = None
    CffiCurlError = None
    CffiRequestsError = None
    CffiError = (Exception,)
    HAS_CURL_CFFI = False

DEFAULT_FEEDS = [
    ('The Hacker News', 'https://feeds.feedburner.com/TheHackersNews'),
    ('Bleeping Computer', 'https://www.bleepingcomputer.com/feed/'),
    ('HackRead', 'https://www.hackread.com/feed/'),
    ('Security Affairs', 'https://securityaffairs.com/feed'),
    ('The Record', 'https://therecord.media/feed'),
    ('Dark Reading', 'https://www.darkreading.com/rss.xml'),
    ('Cyber Security News', 'https://cybersecuritynews.com/feed/'),
    ('Security Week', 'https://www.securityweek.com/feed/'),
]
MAX_BYTES = 2 * 1024 * 1024
MAX_FEEDS = 30
MAX_ITEMS = 100
SOCKET_TIMEOUT = 10
FETCH_DEADLINE = 30
UTC = dt.timezone.utc
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36'
FEED_HEADERS = {
    'User-Agent': USER_AGENT,
    'Accept': 'application/rss+xml, application/atom+xml, application/xml, text/xml, */*;q=0.1',
    'Accept-Encoding': 'gzip, identity',
    'Connection': 'close',
}

# Header untuk jalur browser TLS impersonation (HTTP/2 native, tanpa Connection: close).
# Gunakan alias "chrome" (target Chrome terbaru yang didukung curl-cffi) agar fingerprint
# tidak cepat usang; target versi lama seperti chrome136 sudah ditolak Cloudflare.
BROWSER_IMPERSONATE = 'chrome'
BROWSER_FEED_HEADERS = {
    'Accept': 'application/rss+xml, application/atom+xml, application/xml, text/xml;q=0.9, */*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
}

# Byparr (atau FlareSolverr) opsional: hanya dipakai sebagai pemberi cookie cf_clearance,
# bukan pengambil feed. Diaktifkan hanya jika BLITZ_BYPARR_URL diisi, dan hanya untuk host
# yang lolos validasi alamat publik oleh fetch_feed itu sendiri.
BYPARR_URL = 'BLITZ_BYPARR_URL'
BYPARR_TIMEOUT = 75
BYPARR_MAX_BYTES = 256 * 1024
BYPARR_ALLOWED_HOSTS = ('hackread.com', 'www.hackread.com')


def now():
    return dt.datetime.now(UTC).isoformat(timespec='seconds')

def web_url(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 2048 or any(c.isspace() or ord(c)<32 for c in value):
        raise ValueError('URL tidak valid.')
    try:
        p = urlsplit(value)
        if p.scheme not in ('http', 'https') or not p.hostname or p.username is not None or p.password is not None or '\\' in value:
            raise ValueError()
        port = p.port
        if port is not None and port != (443 if p.scheme == 'https' else 80):
            raise ValueError()
        host = p.hostname.encode('idna').decode('ascii').lower()
        if '%' in host or host.rstrip('.').endswith('.local') or host.rstrip('.') == 'localhost':
            raise ValueError()
        try:
            if not ipaddress.ip_address(host).is_global: raise ValueError('Alamat nonpublik tidak diizinkan.')
        except ValueError as e:
            if str(e) == 'Alamat nonpublik tidak diizinkan.': raise
        netloc = f'[{host}]' if ':' in host else host
        return urlunsplit((p.scheme, netloc, quote(p.path or '/', safe="/%:@!$&'()*+,;=-._~"), quote(p.query, safe="%/?@!$&'()*+,;=:-._~"), ''))
    except (ValueError, UnicodeError):
        raise ValueError('Gunakan URL HTTP/HTTPS publik tanpa kredensial atau port khusus.') from None

def canonical(value):
    p = urlsplit(web_url(value))
    tracking = {'fbclid','gclid','mc_cid','mc_eid','igshid','mkt_tok','ref_src'}
    # Keep non-tracking query segments verbatim; order/encoding may be significant.
    from urllib.parse import unquote_plus
    query = '&'.join(s for s in p.query.split('&') if s and not (unquote_plus(s.split('=',1)[0]).lower().startswith('utm_') or unquote_plus(s.split('=',1)[0]).lower() in tracking))
    return urlunsplit((p.scheme,p.netloc,p.path,query,''))

def public_addresses(host, port):
    info = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    if not info: raise ValueError('DNS tidak menghasilkan alamat.')
    ips = list(dict.fromkeys(x[4][0] for x in info))
    if any(not ipaddress.ip_address(ip).is_global or ipaddress.ip_address(ip).is_multicast for ip in ips):
        raise ValueError('DNS mengarah ke alamat nonpublik atau multicast.')
    return ips

class FeedChallenge(ValueError):
    """A publisher returned a Cloudflare challenge instead of a feed."""

class FeedRateLimited(ValueError):
    """The publisher requests that this client stop and retry later."""

class FeedNotFound(ValueError):
    """The requested feed does not exist or is not active."""


class PinnedRequestsAdapter(HTTPAdapter):
    """Requests adapter that connects to a previously validated IP address.

    The URL hostname is retained for the HTTP Host header, TLS SNI and certificate
    hostname verification. Environment proxies are disabled by the caller.
    """
    def __init__(self, hostname, ip, port, scheme):
        super().__init__(max_retries=0, pool_connections=1, pool_maxsize=1)
        self.hostname = hostname
        self.ip = ip
        self.port = port
        self.scheme = scheme
        self._pinned_pool = None

    def get_connection_with_tls_context(self, request, verify, proxies=None, cert=None):
        if proxies:
            raise InvalidProxyURL('Proxy lingkungan tidak digunakan untuk pengambilan feed.')
        parsed = urlsplit(request.url)
        if parsed.hostname != self.hostname or parsed.scheme != self.scheme or parsed.port not in (None, self.port):
            raise RequestsInvalidURL('Host berubah sebelum koneksi dibuat.')
        if self.scheme == 'https':
            self._pinned_pool = HTTPSConnectionPool(
                self.ip,
                port=self.port,
                maxsize=1,
                block=True,
                server_hostname=self.hostname,
                assert_hostname=self.hostname,
            )
        else:
            self._pinned_pool = HTTPConnectionPool(
                self.ip,
                port=self.port,
                maxsize=1,
                block=True,
            )
        return self._pinned_pool

    def close(self):
        if self._pinned_pool is not None:
            self._pinned_pool.close()
            self._pinned_pool = None
        super().close()


def _new_pinned_session(hostname, ip, port, scheme):
    session = requests.Session()
    session.trust_env = False
    adapter = PinnedRequestsAdapter(hostname, ip, port, scheme)
    session.mount(f'{scheme}://', adapter)
    return session


def _is_cloudflare_block(status, headers):
    server_header = headers.get('Server', '').lower()
    cf_mitigated = headers.get('cf-mitigated', '').strip().lower()
    if cf_mitigated == 'challenge':
        return True
    if status in (403, 503) and 'cloudflare' in server_header:
        return True
    return False


def _optional_cf_clearance_headers(hostname):
    """Baca cookie cf_clearance opsional dari environment jika host adalah HackRead.

    Cookie hanya dikirim ke domain yang cocok agar tidak bocor ke origin lain saat redirect.
    """
    if hostname not in ('hackread.com', 'www.hackread.com'):
        return {}, {}
    clearance = os.environ.get('BLITZ_HACKREAD_CF_CLEARANCE', '').strip()
    custom_ua = os.environ.get('BLITZ_HACKREAD_USER_AGENT', '').strip()
    if not clearance:
        return {}, {}
    headers = {'User-Agent': custom_ua} if custom_ua else {}
    cookies = {'cf_clearance': clearance}
    return headers, cookies


def _byparr_endpoint():
    """Kembalikan URL endpoint /v1 Byparr yang valid, atau None jika nonaktif."""
    raw = os.environ.get(BYPARR_URL, '').strip()
    if not raw:
        return None
    try:
        parsed = urlsplit(raw)
        if parsed.scheme not in ('http', 'https') or not parsed.hostname:
            return None
        if parsed.username is not None or parsed.password is not None:
            return None
        if parsed.query or parsed.fragment:
            return None
        port = parsed.port
        path = (parsed.path or '').rstrip('/')
        if not path:
            path = '/v1'
        elif path != '/v1':
            return None
        netloc = parsed.hostname.lower()
        if ':' in netloc:
            netloc = f'[{netloc}]'
        if port is not None:
            netloc = f'{netloc}:{port}'
        return urlunsplit((parsed.scheme, netloc, path, '', ''))
    except ValueError:
        return None


def _parse_byparr_cookies(solutions, hostname):
    """Ambil hanya cookie yang sah untuk hostname target dari solusi Byparr.

    ``solution`` pada respons Byparr berupa objek; nilai list juga diterima untuk
    kompatibilitas dengan beberapa variasi respons FlareSolverr.
    """
    if isinstance(solutions, dict):
        solutions = [solutions]
    elif not isinstance(solutions, list):
        return {}
    cookies = {}
    for solution in solutions[:5]:
        if not isinstance(solution, dict):
            continue
        for cookie in solution.get('cookies') or []:
            if not isinstance(cookie, dict):
                continue
            name = cookie.get('name')
            value = cookie.get('value')
            if not isinstance(name, str) or not name or not isinstance(value, str):
                continue
            if len(name) > 128 or len(value) > 4096:
                continue
            if any(ord(c) < 32 for c in name + value):
                continue
            domain = cookie.get('domain')
            if isinstance(domain, str) and domain:
                domain = domain.lstrip('.').lower()
                if not (hostname == domain or hostname.endswith('.' + domain)):
                    continue
            cookies[name] = value
    return cookies


def _byparr_session():
    """Sesi HTTP khusus ke service Byparr; proxy environment tidak dipakai."""
    session = requests.Session()
    session.trust_env = False
    return session


def _solve_with_byparr(page_url, deadline):
    """Minta Byparr menyelesaikan challenge lalu kembalikan ``solution`` (cookie dan User-Agent).

    Mengembalikan None jika Byparr nonaktif atau host tidak diizinkan; kegagalan Byparr
    dilaporkan sebagai FeedChallenge yang menyebut penyebabnya.

    Flagship: Byparr tidak pernah dipakai untuk mengambil isi feed. Respons HTML hasil
    render browser tidak dipakai; hanya cookie dan User-Agent yang dipakai, dengan
    ``returnOnlyCookies`` supaya payload dan waktu proses tetap kecil.
        """
    endpoint = _byparr_endpoint()
    if endpoint is None:
        return None
    try:
        parsed = urlsplit(page_url)
        if not parsed.hostname or parsed.hostname.lower() not in BYPARR_ALLOWED_HOSTS:
            return None
    except ValueError:
        return None

    remaining = deadline - time.monotonic()
    timeout = min(BYPARR_TIMEOUT, max(1, remaining))
    payload = json.dumps({
        'cmd': 'request.get',
        'url': page_url,
        'maxTimeout': int(max(1, timeout - 5) * 1000),  # Byparr menyerah lebih dulu agar penyebabnya terbaca
        'returnOnlyCookies': True,
    }).encode('ascii')

    # Koneksi ke Byparr umumnya localhost / jaringan internal. Proxy lingkungan dinonaktifkan
    # agar request tidak bergantung pada konfigurasi proxy mesin.
    session = _byparr_session()
    try:
        response = session.post(
            endpoint,
            data=payload,
            headers={'Content-Type': 'application/json', 'Accept': 'application/json'},
            stream=True,
            timeout=(min(5, timeout), timeout),
            verify=True,
        )
        try:
            if response.status_code != 200:
                raise FeedChallenge(f'Cloudflare Challenge: Byparr gagal menyelesaikan verifikasi (HTTP {response.status_code}).')
            buf = bytearray()
            for chunk in response.iter_content(chunk_size=16384):
                if time.monotonic() > deadline:
                    raise FeedChallenge('Cloudflare Challenge: waktu tunggu Byparr habis.')
                buf.extend(chunk)
                if len(buf) > BYPARR_MAX_BYTES:
                    raise FeedChallenge('Cloudflare Challenge: respons Byparr terlalu besar.')
        finally:
            response.close()
    except RequestsTimeout:
        raise FeedChallenge('Cloudflare Challenge: waktu tunggu Byparr habis.') from None
    except RequestException:
        raise FeedChallenge('Cloudflare Challenge: Byparr tidak dapat dihubungi; periksa BLITZ_BYPARR_URL dan layanannya.') from None
    finally:
        session.close()

    try:
        body = json.loads(bytes(buf).decode('utf-8', 'replace'))
    except (ValueError, UnicodeError):
        body = None
    if not isinstance(body, dict) or body.get('status') not in ('ok', 'success'):
        raise FeedChallenge('Cloudflare Challenge: respons Byparr tidak valid.')
    solution = body.get('solution')
    if not _parse_byparr_cookies(solution, parsed.hostname.lower()):
        raise FeedChallenge('Cloudflare Challenge: Byparr tidak memberikan cookie.')
    return solution


def _byparr_request_args(solution, hostname):
    """Cookie dan User-Agent Byparr untuk satu hop; kosong jika host tidak diizinkan.

    cf_clearance terikat pada User-Agent browser yang memperolehnya.
    """
    if not solution or hostname not in BYPARR_ALLOWED_HOSTS:
        return {}
    first = solution[0] if isinstance(solution, list) else solution
    agent = first.get('userAgent') if isinstance(first, dict) else None
    valid = isinstance(agent, str) and 0 < len(agent) <= 512 and agent.isascii() and agent.isprintable()
    return {
        'cookies': _parse_byparr_cookies(solution, hostname),
        'headers_extra': {'User-Agent': agent} if valid else None,
    }


def _fetch_cffi_hop(url, parsed, ip, port, remaining, cookies=None, headers_extra=None):
    """Ambil satu hop menggunakan curl_cffi dengan DNS pinning (CURLOPT_RESOLVE)."""
    if not HAS_CURL_CFFI:
        raise FeedChallenge(
            'Cloudflare Challenge: sumber memblokir client standar. '
            'Pasang curl-cffi (pip install curl-cffi) untuk mengaktifkan browser TLS impersonation.'
        )

    formatted_ip = f'[{ip}]' if ':' in ip else ip
    resolve_rule = [f'{parsed.hostname}:{port}:{formatted_ip}']
    inherited_headers, inherited_cookies = _optional_cf_clearance_headers(parsed.hostname)
    headers = {
        **BROWSER_FEED_HEADERS,
        'Referer': f'{parsed.scheme}://{parsed.hostname}/',
        **inherited_headers,
        **(headers_extra or {}),
    }
    merged_cookies = {**inherited_cookies, **(cookies or {})}

    # Fingerprint TLS harus sejenis dengan User-Agent pemilik cookie.
    impersonate = 'firefox' if 'Firefox/' in headers.get('User-Agent', '') else BROWSER_IMPERSONATE
    session = cffi_requests.Session(
        impersonate=impersonate,
        curl_options={CurlOpt.RESOLVE: resolve_rule},
    )
    session.trust_env = False
    try:
        response = session.get(
            url,
            headers=headers,
            cookies=merged_cookies or None,
            allow_redirects=False,
            stream=True,
            timeout=min(SOCKET_TIMEOUT, remaining),
            verify=True,
        )
        return session, response
    except Exception:
        session.close()
        raise


def _read_bounded_payload(response, deadline, url, is_cffi=False):
    """Validasi header & baca body respons dengan batas ketat MAX_BYTES dan deadline."""
    response_headers = response.headers
    content_type = response_headers.get('Content-Type', '').split(';', 1)[0].strip().lower()
    content_encoding = response_headers.get('Content-Encoding', 'identity').strip().lower()
    allowed_encodings = ('identity', 'gzip', 'br', 'zstd', '') if is_cffi else ('identity', 'gzip', '')
    if content_encoding not in allowed_encodings:
        raise ValueError('Encoding respons tidak didukung: ' + content_encoding)

    length = response_headers.get('Content-Length')
    if length:
        try:
            if int(length) > MAX_BYTES:
                raise ValueError('Feed melebihi 2 MB.')
        except ValueError as exc:
            if str(exc) == 'Feed melebihi 2 MB.':
                raise
            raise ValueError('Content-Length respons tidak valid.') from exc

    data = bytearray()
    chunks = response.iter_content() if is_cffi else response.iter_content(chunk_size=65536)
    for chunk in chunks:
        if time.monotonic() > deadline:
            raise TimeoutError('Waktu unduh habis.')
        if not chunk:
            continue
        data.extend(chunk)
        if len(data) > MAX_BYTES:
            raise ValueError('Feed setelah dekompresi melebihi 2 MB.')

    raw = bytes(data)
    if content_type == 'text/html':
        try:
            parse_feed(raw, url)
        except Exception as exc:
            raise ValueError('Sumber mengembalikan HTML atau XML tidak valid, bukan RSS/Atom.') from exc
    return raw


def fetch_feed(url):
    """Fetch one public feed using Requests while pinning validated DNS results.

    Falls back to curl_cffi browser TLS impersonation (still pinned to the
    validated IP) when Cloudflare blocks the standard Python TLS fingerprint.
    """
    deadline = time.monotonic() + FETCH_DEADLINE
    retries = 0
    redirects = 0
    force_browser_tls = False
    byparr_attempted = False
    byparr_solution = None

    while True:
        url = web_url(url)
        parsed = urlsplit(url)
        port = parsed.port or (443 if parsed.scheme == 'https' else 80)
        ips = public_addresses(parsed.hostname, port)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('Waktu unduh habis.')

        host_header = f'[{parsed.hostname}]' if ':' in parsed.hostname else parsed.hostname
        if parsed.port is not None:
            host_header += f':{parsed.port}'
        headers = {**FEED_HEADERS, 'Host': host_header}

        response = None
        session = None
        used_cffi = False
        last_error = None
        pinned_ip = None

        # Try each public address returned by the system resolver, preserving its order.
        for ip in ips:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError('Waktu unduh habis.')

            if force_browser_tls:
                try:
                    session, response = _fetch_cffi_hop(
                        url, parsed, ip, port, remaining,
                        **_byparr_request_args(byparr_solution, parsed.hostname),
                    )
                    used_cffi = True
                    pinned_ip = ip
                    break
                except CffiError as exc:
                    last_error = exc
                    continue

            candidate = _new_pinned_session(parsed.hostname, ip, port, parsed.scheme)
            try:
                response = candidate.get(
                    url,
                    headers=headers,
                    allow_redirects=False,
                    stream=True,
                    timeout=(min(SOCKET_TIMEOUT, remaining), min(SOCKET_TIMEOUT, remaining)),
                    verify=True,
                )
                session = candidate
                pinned_ip = ip
                break
            except RequestException as exc:
                last_error = exc
                candidate.close()

        if response is None:
            raise last_error or RequestsConnectionError('Tidak dapat terhubung ke feed.')

        try:
            status = response.status_code
            response_headers = response.headers
            retry_after = response_headers.get('Retry-After')
            server_header = response_headers.get('Server', '').lower()

            if status == 429:
                raise FeedRateLimited('HTTP 429: sumber membatasi laju akses. Tunggu sebelum memperbarui kembali.')
            if status in (502, 503, 504) and retry_after:
                raise FeedRateLimited(f'HTTP {status}: sumber meminta penundaan akses (Retry-After).')

            # Jika jalur standar terkena Cloudflare challenge/403, eskalasi hop ini ke browser TLS
            if not used_cffi and _is_cloudflare_block(status, response_headers):
                response.close()
                session.close()
                response = None
                session = None

                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError('Waktu unduh habis.')

                try:
                    session, response = _fetch_cffi_hop(url, parsed, pinned_ip, port, remaining)
                except CffiError as exc:
                    raise FeedChallenge(
                        'Cloudflare Challenge: browser TLS impersonation gagal terhubung ke sumber.'
                    ) from exc
                used_cffi = True
                force_browser_tls = True  # Pertahankan browser TLS untuk hop redirect berikutnya
                status = response.status_code
                response_headers = response.headers
                retry_after = response_headers.get('Retry-After')
                server_header = response_headers.get('Server', '').lower()

            # Byparr opsional dan hanya untuk host allowlist: Byparr tidak mengambil feed,
            # ia hanya menyelesaikan challenge lalu cookie-nya dipakai untuk unduhan terpisah
            # yang tetap di-pin ke IP tervalidasi. Maksimal satu percobaan per fetch_feed.
            if status != 200 and not byparr_attempted and parsed.hostname in BYPARR_ALLOWED_HOSTS:
                is_cloudflare = _is_cloudflare_block(status, response_headers)
                if is_cloudflare:
                    byparr_attempted = True
                    solve_start = time.monotonic()
                    byparr_solution = _solve_with_byparr(url, solve_start + BYPARR_TIMEOUT)
                    # Waktu tunggu browser Byparr tidak mengurangi batas waktu unduhan feed.
                    deadline += time.monotonic() - solve_start
                    if byparr_solution:
                        response.close()
                        session.close()
                        response = None
                        session = None
                        remaining = deadline - time.monotonic()
                        if remaining <= 0:
                            raise TimeoutError('Waktu unduh habis.')
                        try:
                            session, response = _fetch_cffi_hop(
                                url, parsed, pinned_ip, port, remaining,
                                **_byparr_request_args(byparr_solution, parsed.hostname),
                            )
                        except CffiError as exc:
                            raise FeedChallenge(
                                'Cloudflare Challenge: cookie Byparr diterima tetapi feed masih ditolak.'
                            ) from exc
                        used_cffi = True
                        force_browser_tls = True
                        status = response.status_code
                        response_headers = response.headers
                        retry_after = response_headers.get('Retry-After')
                        server_header = response_headers.get('Server', '').lower()

            if byparr_solution and _is_cloudflare_block(status, response_headers):
                raise FeedChallenge('Cloudflare Challenge: cookie Byparr diterima tetapi feed masih ditolak.')
            if response_headers.get('cf-mitigated', '').strip().lower() == 'challenge':
                raise FeedChallenge(
                    'Cloudflare Challenge: sumber mengembalikan halaman verifikasi JS/Turnstile, bukan RSS/Atom.'
                )

            if status in (301, 302, 303, 307, 308):
                location = response_headers.get('Location')
                if not location:
                    raise ValueError('Redirect tidak valid.')
                redirects += 1
                if redirects > 4:
                    raise ValueError('Terlalu banyak redirect.')
                url = urljoin(url, location)
                continue

            if status in (502, 503, 504) and 'cloudflare' not in server_header and retries == 0 and time.monotonic() + 1 < deadline:
                retries += 1
                time.sleep(0.5)
                continue

            if status != 200:
                if status in (403, 503) and 'cloudflare' in server_header:
                    raise FeedChallenge(
                        f'HTTP {status} melalui Cloudflare; akses feed ditolak atau dibatasi (challenge).'
                    )
                raise ValueError(f'HTTP {status}')

            raw = _read_bounded_payload(response, deadline, url, is_cffi=used_cffi)
            return raw, url
        finally:
            if response is not None:
                response.close()
            if session is not None:
                session.close()


def _rss_parse(data):
    """Import lazily so non-feed generator functions remain importable without network deps."""
    try:
        from rss_parser import parse
    except ImportError as exc:
        raise RuntimeError('Dependensi rss-parser belum terpasang. Jalankan: uv pip install -r requirements.txt') from exc
    return parse(data)


def _unwrap(value):
    return getattr(value, 'content', value)


def _attributes(value):
    attrs = getattr(value, 'attributes', None)
    return attrs if isinstance(attrs, dict) else {}


def _model_extra(value):
    extra = getattr(value, 'model_extra', None)
    return extra if isinstance(extra, dict) else {}


def _xml_base(value):
    attrs = _attributes(value)
    extra = _model_extra(value)
    for mapping in (attrs, extra):
        for key in ('xml_base', 'xml:base', '@xml:base', 'base', '@base'):
            candidate = mapping.get(key)
            if isinstance(candidate, str) and candidate.strip():
                return candidate.strip()
    return ''


def _plain_text(value):
    value = _unwrap(value)
    if value is None:
        return ''
    if isinstance(value, str):
        return ' '.join(value.split())
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, dict):
        # Atom XHTML text constructs are represented as ordered mappings. Flatten their
        # text nodes without trying to serialize/reorder markup.
        parts = []
        for key, child in value.items():
            if isinstance(key, str) and key.startswith('@'):
                continue
            if key == '#text':
                parts.append(_plain_text(child))
            else:
                parts.append(_plain_text(child))
        return ' '.join(part for part in parts if part)
    if isinstance(value, (list, tuple)):
        return ' '.join(part for part in (_plain_text(item) for item in value) if part)
    return ''


def parsed_date(value):
    value = _unwrap(value)
    if isinstance(value, (dict, list, tuple)):
        value = _plain_text(value)
    if isinstance(value, dt.datetime):
        if value.tzinfo is None:
            return None
        return value.astimezone(UTC).isoformat(timespec='seconds')
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        try:
            parsed = email.utils.parsedate_to_datetime(value)
        except (ValueError, TypeError):
            parsed = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
        if parsed.tzinfo is None:
            return None
        return parsed.astimezone(UTC).isoformat(timespec='seconds')
    except (ValueError, TypeError, OverflowError):
        return None


def _entry_link(item):
    for link_tag in (getattr(item, 'links', None) or []):
        attrs = _attributes(link_tag)
        href = attrs.get('href')
        rel = attrs.get('rel', 'alternate')
        if isinstance(href, str) and href.strip() and rel in (None, '', 'alternate'):
            return href.strip(), link_tag
        text = _plain_text(link_tag)
        if text:
            return text, link_tag
    link_tag = getattr(item, 'link', None)
    text = _plain_text(link_tag)
    if text:
        return text, link_tag
    return '', None


def _entry_date(item, names):
    for name in names:
        result = parsed_date(getattr(item, name, None))
        if result:
            return result
    extra = _model_extra(item)
    for name in ('dc:date', 'dcterms:issued', 'date'):
        result = parsed_date(extra.get(name))
        if result:
            return result
    return None


def parse_feed(data, base):
    """Parse RSS 2.0, RSS 0.9x, Atom 1.0 and RDF using rss-parser 4.x."""
    if not isinstance(data, (bytes, bytearray, str)):
        raise ValueError('Konten feed harus berupa bytes atau teks XML.')
    if len(data) > MAX_BYTES:
        raise ValueError('Feed melebihi 2 MB.')
    parsed = _rss_parse(bytes(data) if isinstance(data, bytearray) else data)

    atom_tag = getattr(parsed, 'feed', None)
    if atom_tag is not None:
        feed_model = _unwrap(atom_tag)
        root_base = urljoin(base, _xml_base(atom_tag) or _xml_base(parsed))
        entries = getattr(feed_model, 'entries', None) or []
        date_fields = ('published', 'updated')
        kind = 'atom'
    else:
        channel_tag = getattr(parsed, 'channel', None)
        channel = _unwrap(channel_tag) if channel_tag is not None else None
        rdf_items = getattr(parsed, 'items', None)
        if rdf_items is not None and not hasattr(channel, 'items'):
            root_base = urljoin(base, _xml_base(parsed) or _xml_base(channel_tag))
            entries = rdf_items
            date_fields = ()
            kind = 'rdf'
        else:
            if channel is None:
                raise ValueError('RSS/RDF tidak memiliki channel.')
            root_base = urljoin(base, _xml_base(parsed) or _xml_base(channel_tag))
            entries = getattr(channel, 'items', None) or []
            date_fields = ('pub_date',)
            kind = 'rss'

    output = []
    seen = set()
    for entry_tag in entries[:MAX_ITEMS]:
        item_base = urljoin(root_base, _xml_base(entry_tag))
        item = _unwrap(entry_tag)
        title = _plain_text(getattr(item, 'title', None))[:500]
        link, link_tag = _entry_link(item)
        if not title or not link:
            continue
        link_base = urljoin(item_base, _xml_base(link_tag))
        try:
            article_url = canonical(urljoin(link_base, link))
        except ValueError:
            continue
        if article_url in seen:
            continue
        seen.add(article_url)
        if kind == 'atom':
            published = _entry_date(item, date_fields)
        elif kind == 'rss':
            published = _entry_date(item, date_fields)
        else:
            published = _entry_date(item, date_fields)
        output.append({'title': title, 'url': article_url, 'published': published})
    return output

class FeedStore:
    def __init__(self, path):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
        self.refresh_lock=threading.Lock()
        with self.db() as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS feeds (id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT NOT NULL, url TEXT NOT NULL UNIQUE, is_active INTEGER NOT NULL, last_checked TEXT, last_success TEXT, error TEXT);
            CREATE TABLE IF NOT EXISTS articles (id INTEGER PRIMARY KEY, url TEXT NOT NULL UNIQUE, title TEXT NOT NULL, published TEXT, first_seen TEXT NOT NULL, source TEXT NOT NULL, first_selected TEXT, last_selected TEXT, selected_count INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS article_feeds (article_id INTEGER NOT NULL REFERENCES articles(id) ON DELETE CASCADE, feed_id INTEGER NOT NULL REFERENCES feeds(id) ON DELETE CASCADE, PRIMARY KEY(article_id,feed_id));
            CREATE INDEX IF NOT EXISTS idx_article_feeds_feed ON article_feeds(feed_id);
            CREATE TABLE IF NOT EXISTS selection_events (id INTEGER PRIMARY KEY, article_id INTEGER NOT NULL REFERENCES articles(id), selected_at TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS idx_selection_events_article ON selection_events(article_id);
            CREATE TABLE IF NOT EXISTS selection_requests (request_id TEXT PRIMARY KEY, ids TEXT NOT NULL);
            ''')
            db.execute('BEGIN IMMEDIATE')
            columns={r['name'] for r in db.execute('PRAGMA table_info(feeds)')}
            for column in ('fallback_url','last_method','primary_error'):
                if column not in columns: db.execute(f'ALTER TABLE feeds ADD COLUMN {column} TEXT')
            if not db.execute("SELECT 1 FROM settings WHERE key='seeded'").fetchone():
                db.executemany('INSERT INTO feeds(source,url,is_active) VALUES(?,?,1)', DEFAULT_FEEDS)
                db.execute("INSERT INTO settings VALUES('seeded','1')")
    @contextlib.contextmanager
    def db(self):
        db=sqlite3.connect(self.path,timeout=10)
        db.row_factory=sqlite3.Row; db.execute('PRAGMA foreign_keys=ON')
        try:
            with db: yield db
        finally: db.close()
    def state(self):
        with self.db() as db:
            feeds=[dict(r) for r in db.execute('SELECT * FROM feeds ORDER BY id')]
            for f in feeds: f['is_active']=bool(f['is_active'])
            articles=[dict(r) for r in db.execute('''SELECT a.*, COALESCE((SELECT group_concat(f.id) FROM article_feeds af JOIN feeds f ON f.id=af.feed_id WHERE af.article_id=a.id AND f.is_active=1),'') AS active_feed_ids FROM articles a WHERE a.selected_count>0 OR EXISTS (SELECT 1 FROM article_feeds af JOIN feeds f ON f.id=af.feed_id WHERE af.article_id=a.id AND f.is_active=1) ORDER BY COALESCE(a.published,a.first_seen) DESC,a.id DESC''')]
            for a in articles: a['active_feed_ids']=[int(i) for i in a['active_feed_ids'].split(',') if i]
        return {'feeds':feeds,'articles':articles}
    def save(self, data):
        source=data.get('source'); active=data.get('is_active'); fid=data.get('id')
        if not isinstance(source,str) or not source.strip() or len(source.strip())>100 or type(active) is not bool or (fid is not None and (type(fid) is not int or fid<1)):
            raise ValueError('Nama sumber (1-100 karakter), URL dan status diperlukan.')
        url=web_url(data.get('url'))
        fallback=data.get('fallback_url')
        if fallback not in (None,''): fallback=web_url(fallback)
        else: fallback=None
        if fallback==url: raise ValueError('URL alternatif harus berbeda dari URL utama.')
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                if fid is None:
                    if db.execute('SELECT count(*) FROM feeds').fetchone()[0]>=MAX_FEEDS: raise ValueError('Maksimal 30 feed.')
                    db.execute('INSERT INTO feeds(source,url,is_active,fallback_url) VALUES(?,?,?,?)',(source.strip(),url,active,fallback))
                else:
                    old=db.execute('SELECT url,fallback_url FROM feeds WHERE id=?',(fid,)).fetchone()
                    if not old: raise ValueError('Feed tidak ditemukan.')
                    if 'fallback_url' not in data: fallback=old['fallback_url']
                    if fallback==url: raise ValueError('URL alternatif harus berbeda dari URL utama.')
                    if old['url']!=url:
                        db.execute('DELETE FROM article_feeds WHERE feed_id=?',(fid,))
                        db.execute('UPDATE feeds SET last_checked=NULL,last_success=NULL,error=NULL,last_method=NULL,primary_error=NULL WHERE id=?',(fid,))
                    elif old['fallback_url']!=fallback:
                        db.execute('UPDATE feeds SET error=NULL,primary_error=NULL WHERE id=?',(fid,))
                    db.execute('UPDATE feeds SET source=?,url=?,is_active=?,fallback_url=? WHERE id=?',(source.strip(),url,active,fallback,fid))
            except sqlite3.IntegrityError: raise ValueError('URL feed sudah terdaftar.') from None
        return self.state()
    def delete(self, fid):
        if type(fid) is not int or fid<1: raise ValueError('ID feed tidak valid.')
        with self.db() as db:
            if db.execute('DELETE FROM feeds WHERE id=?',(fid,)).rowcount!=1: raise ValueError('Feed tidak ditemukan.')
        return self.state()
    def record(self, ids, request_id):
        if not isinstance(ids,list) or len(ids)<1 or any(type(i) is not int or i<1 for i in ids) or len(set(ids))!=len(ids): raise ValueError('Pilih minimal 1 isu dengan ID yang berbeda dan valid.')
        try:
            request_id=str(uuid.UUID(request_id))
        except (ValueError,TypeError,AttributeError): raise ValueError('ID penyalinan tidak valid.') from None
        key=','.join(str(i) for i in sorted(ids))
        stamp=now()
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            existing=db.execute('SELECT ids FROM selection_requests WHERE request_id=?',(request_id,)).fetchone()
            if existing:
                if existing['ids']!=key: raise ValueError('ID penyalinan sudah digunakan untuk isu lain.')
                return self.state()
            db.execute('INSERT INTO selection_requests VALUES(?,?)',(request_id,key))
            for aid in ids:
                if db.execute('UPDATE articles SET first_selected=COALESCE(first_selected,?),last_selected=?,selected_count=selected_count+1 WHERE id=?',(stamp,stamp,aid)).rowcount!=1: raise ValueError('Isu tidak ditemukan.')
                db.execute('INSERT INTO selection_events(article_id,selected_at) VALUES(?,?)',(aid,stamp))
        return self.state()
    @staticmethod
    def error_message(e):
        chain = []
        pending = [e]
        seen = set()
        while pending:
            current = pending.pop(0)
            if id(current) in seen:
                continue
            seen.add(id(current))
            chain.append(current)
            for attr in ('__cause__', '__context__', 'reason'):
                nested = getattr(current, attr, None)
                if isinstance(nested, BaseException):
                    pending.append(nested)
            for arg in getattr(current, 'args', ()):
                if isinstance(arg, BaseException):
                    pending.append(arg)

        message = ' '.join(str(item) for item in chain).lower()
        if any(isinstance(item, socket.gaierror) for item in chain) or any(
            token in message for token in ('name resolution', 'failed to resolve', 'getaddrinfo failed', 'name or service not known', 'nodename nor servname')
        ):
            return 'Resolusi DNS gagal; periksa DNS dan konektivitas jaringan.'
        if any(isinstance(item, RequestsTimeout) for item in chain) or isinstance(e, TimeoutError):
            return 'Waktu koneksi atau pengambilan habis.'
        if any(isinstance(item, (RequestsSSLError, ssl.SSLError)) for item in chain):
            return 'Negosiasi atau verifikasi sertifikat TLS gagal.'
        if isinstance(e, RequestsConnectionError):
            return f'Koneksi ke sumber gagal ({type(e).__name__}): {str(e)[:140]}'
        if isinstance(e, Urllib3HTTPError):
            return f'Koneksi HTTP gagal ({type(e).__name__}): {str(e)[:140]}'
        if isinstance(e, RequestException):
            return f'Permintaan HTTP gagal ({type(e).__name__}): {str(e)[:140]}'
        if isinstance(e, ValueError):
            return str(e)[:220] or 'Feed gagal dibaca.'
        return f'Feed gagal diproses ({type(e).__name__}): {str(e)[:140]}'

    @staticmethod
    def ingest(db, current, items, stamp):
        added=0
        for a in items:
            cur=db.execute('INSERT OR IGNORE INTO articles(url,title,published,first_seen,source) VALUES(?,?,?,?,?)',(a['url'],a['title'],a['published'],stamp,current['source']))
            added+=cur.rowcount
            db.execute('UPDATE articles SET title=?,published=COALESCE(?,published) WHERE url=? AND selected_count=0',(a['title'],a['published'],a['url']))
            aid=db.execute('SELECT id FROM articles WHERE url=?',(a['url'],)).fetchone()[0]
            db.execute('INSERT OR IGNORE INTO article_feeds VALUES(?,?)',(aid,current['id']))
        return added

    def import_xml(self, fid, encoded, base=None):
        """Import a local file deliberately saved by the user, without network access."""
        if type(fid) is not int or fid<1: raise ValueError('ID feed tidak valid.')
        if not isinstance(encoded,str) or len(encoded)>4*((MAX_BYTES+2)//3): raise ValueError('File XML melebihi 2 MB atau tidak valid.')
        try: raw=base64.b64decode(encoded,validate=True)
        except (ValueError,binascii.Error): raise ValueError('Data file XML tidak valid.') from None
        if not raw or len(raw)>MAX_BYTES: raise ValueError('File XML kosong atau melebihi 2 MB.')
        if not self.refresh_lock.acquire(blocking=False): raise ValueError('Pembaruan feed sedang berlangsung.')
        try:
            with self.db() as db:
                db.execute('BEGIN IMMEDIATE')
                current=db.execute('SELECT * FROM feeds WHERE id=? AND is_active=1',(fid,)).fetchone()
                if not current: raise ValueError('Feed tidak ditemukan atau nonaktif.')
                base=web_url(base) if base else current['url']
                try: items=parse_feed(raw,base)
                except Exception as e: raise ValueError('File bukan RSS/Atom XML yang valid dan aman.') from e
                stamp=now(); added=self.ingest(db,current,items,stamp)
                db.execute("UPDATE feeds SET last_success=?,last_method='manual' WHERE id=?",(stamp,fid))
            return {**self.state(),'import':{'added':added,'count':len(items)}}
        finally: self.refresh_lock.release()

    def refresh(self, fetch=None, progress=None, feed_id=None):
        if not self.refresh_lock.acquire(blocking=False): raise ValueError('Pembaruan feed sedang berlangsung.')
        fetch=fetch or fetch_feed
        try:
            with self.db() as db:
                if feed_id is None:
                    feeds=[dict(r) for r in db.execute('SELECT * FROM feeds WHERE is_active=1 ORDER BY id')]
                else:
                    if type(feed_id) is not int or feed_id<1: raise ValueError('ID feed tidak valid.')
                    feeds=[dict(r) for r in db.execute('SELECT * FROM feeds WHERE id=? AND is_active=1',(feed_id,))]
                    if not feeds: raise FeedNotFound('Feed tidak ditemukan atau nonaktif.')
            def load(feed):
                try:
                    data,base=fetch(feed['url']); return feed,parse_feed(data,base),None,'primary',None
                except Exception as e:
                    primary=self.error_message(e)
                    if isinstance(e,FeedRateLimited) or not feed['fallback_url']: return feed,[],primary,None,primary
                    # Only an explicitly configured publisher-approved alternative is attempted.
                    try:
                        data,base=fetch(feed['fallback_url']); return feed,parse_feed(data,base),None,'fallback',primary
                    except Exception as err:
                        return feed,[], 'Utama: '+primary+' | Alternatif: '+self.error_message(err),None,primary
            added=0; results=[]
            # Fetch sequentially, as in cyber-blitz-tools. Preserve per-source errors.
            for index, source_feed in enumerate(feeds):
                if progress: progress(index, len(feeds))
                feed,items,error,method,primary_error = load(source_feed)
                stamp=now()
                with self.db() as db:
                    db.execute('BEGIN IMMEDIATE')
                    current=db.execute('SELECT * FROM feeds WHERE id=? AND url=? AND fallback_url IS ? AND is_active=1',(feed['id'],feed['url'],feed['fallback_url'])).fetchone()
                    if not current: continue
                    db.execute('UPDATE feeds SET last_checked=?,error=?,primary_error=? WHERE id=?',(stamp,error,primary_error,feed['id']))
                    if error is None:
                        db.execute('UPDATE feeds SET last_success=?,last_method=? WHERE id=?',(stamp,method,feed['id']))
                        added+=self.ingest(db,current,items,stamp)
                    results.append({'source':current['source'],'count':len(items),'error':error,'method':method,'primary_error':primary_error})
            if progress: progress(len(feeds), len(feeds))
            return {**self.state(),'refresh':{'added':added,'results':results}}
        finally: self.refresh_lock.release()

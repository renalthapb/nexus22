"""Local Cyber Blitz web application; no external web framework needed."""
import argparse, base64, hashlib, ipaddress, json, os, re, sys, threading
from datetime import date
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
if __package__:
    from .feeds import FeedStore
    from .engine.generate import parse_markdown, priority
    from .engine.gemini import GeminiServiceError, generate_markdown as generate_with_gemini, get_gemini_config
    from .engine.render_html import assets, render_body, render_page
    from .engine.settings import SettingsError, SettingsStore
else:
    from feeds import FeedStore
    from engine.generate import parse_markdown, priority
    from engine.gemini import GeminiServiceError, generate_markdown as generate_with_gemini, get_gemini_config
    from engine.render_html import assets, render_body, render_page
    from engine.settings import SettingsError, SettingsStore

ROOT = Path(__file__).resolve().parent


def load_env_file(path, environ=None):
    """Load simple KEY=VALUE entries without overriding process environment values."""
    target = os.environ if environ is None else environ
    path = Path(path)
    if not path.is_file():
        return target
    for raw_line in path.read_text(encoding='utf-8-sig').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('export '):
            line = line[7:].lstrip()
        key, separator, value = line.partition('=')
        key = key.strip()
        if not separator or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', key) or key in target:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]
        elif ' #' in value:
            value = value.split(' #', 1)[0].rstrip()
        target[key] = value
    return target


if not __package__:
    load_env_file(ROOT / '.env')
LIMIT = 512 * 1024
REFRESH_PROGRESS = {}
REFRESH_PROGRESS_LOCK = threading.Lock()
PROGRESS_ID = re.compile(r'^[0-9a-fA-F-]{36}$')

class Handler(BaseHTTPRequestHandler):
    def valid_host(self):
        # Accept loopback/LAN/public IP literals for 0.0.0.0 hosting, while
        # requiring explicit allowlisting for DNS hostnames to reduce DNS rebinding.
        raw = self.headers.get('Host', '')
        try:
            parsed = urlsplit('//' + raw)
            hostname = parsed.hostname
            port = parsed.port
        except ValueError:
            return False
        if not hostname:
            return False
        try:
            host = hostname.rstrip('.').encode('idna').decode('ascii').lower()
        except UnicodeError:
            return False
        allowed = getattr(self.server, 'allowed_hosts', set())
        if host in allowed:
            return True
        if host == 'localhost':
            return port in (None, self.server.server_port)
        try:
            ipaddress.ip_address(host)
        except ValueError:
            return False
        return port in (None, self.server.server_port)
    def feed_store(self):
        # main() injects a store; tests may inject a temporary database instead.
        return self.server.feed_store

    def settings_store(self):
        return self.server.settings_store

    def settings_payload(self):
        config = get_gemini_config()
        return {'settings': self.settings_store().get(), 'runtime': {
            'model': config['model'], 'configured': config['configured'], 'preview_date': date.today().isoformat(),
        }}

    @staticmethod
    def response_headers(body, mime, extra=None):
        return {
            'Content-Type': mime,
            'Content-Length': str(len(body)),
            'Cache-Control': 'no-store',
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY',
            'Referrer-Policy': 'no-referrer',
            'Permissions-Policy': 'clipboard-read=(self), clipboard-write=(self)',
            'Content-Security-Policy': "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; connect-src 'self'; worker-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
            **(extra or {}),
        }

    def respond(self, status, body, mime, extra=None):
        self.send_response(status)
        for name, value in self.response_headers(body, mime, extra).items():
            self.send_header(name, value)
        self.end_headers(); self.wfile.write(body)
    def json(self, status, data):
        return self.respond(status, json.dumps(data, ensure_ascii=False).encode('utf-8'), 'application/json; charset=utf-8')
    def do_GET(self):
        if not self.valid_host(): return self.json(403, {'error':'Host lokal diperlukan.'})
        path = urlsplit(self.path).path
        if path == '/api/feeds/progress':
            token = parse_qs(urlsplit(self.path).query).get('id', [''])[0]
            with REFRESH_PROGRESS_LOCK:
                info = REFRESH_PROGRESS.get((id(self.server), token))
            return self.json(200, info or {'active': False})
        if path == '/api/feeds':
            try: return self.json(200, self.feed_store().state())
            except Exception: return self.json(500, {'error':'Penyimpanan feed tidak tersedia.'})
        if path == '/api/ai-config':
            try:
                return self.json(200, get_gemini_config())
            except GeminiServiceError as error:
                return self.json(error.status_code, {'error': str(error)})
        if path == '/api/settings':
            try:
                return self.json(200, self.settings_payload())
            except (GeminiServiceError, SettingsError) as error:
                return self.json(getattr(error, 'status_code', 500), {'error': str(error)})
        if path == '/buletin':
            # Halaman editor memakai gaya dan skrip tertanam agar dapat diunduh sebagai satu berkas.
            style, script = ("'sha256-" + base64.b64encode(hashlib.sha256(text.encode('utf-8')).digest()).decode() + "'" for text in assets())
            policy = f"default-src 'none'; script-src {script}; style-src {style}; img-src data:; font-src data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
            return self.respond(200, render_page().encode('utf-8'), 'text/html; charset=utf-8', {'Content-Security-Policy': policy})
        if path in ('/api/template', '/api/example', '/api/prompt'):
            try: return self.respond(200, self.settings_store().document(path.rsplit('/',1)[-1]).encode('utf-8'), 'text/plain; charset=utf-8')
            except SettingsError as error: return self.json(400, {'error': str(error)})
        routes = {'/nexus22.svg': ('static/nexus22.svg','image/svg+xml'), '/': ('static/index.html','text/html; charset=utf-8'), '/style.css': ('static/style.css','text/css; charset=utf-8'), '/clipboard.js': ('static/clipboard.js','application/javascript; charset=utf-8'), '/app.js': ('static/app.js','application/javascript; charset=utf-8'), '/ai-generator.js': ('static/ai-generator.js','application/javascript; charset=utf-8'), '/settings.js': ('static/settings.js','application/javascript; charset=utf-8'), '/progress.js': ('static/progress.js','application/javascript; charset=utf-8'), '/feeds.js': ('static/feeds.js','application/javascript; charset=utf-8'), '/api/template': ('engine/template.md','text/plain; charset=utf-8'), '/api/example': ('engine/contoh.md','text/plain; charset=utf-8'), '/api/prompt': ('engine/prompt_ai.md','text/plain; charset=utf-8'), '/api/guide': ('docs/guides/Panduan.md','text/plain; charset=utf-8')}
        if path not in routes: return self.json(404, {'error':'Halaman tidak ditemukan.'})
        file,mime=routes[path]; return self.respond(200,(ROOT/file).read_bytes(),mime)
    def do_POST(self):
        if not self.valid_host(): return self.json(403, {'error':'Host lokal diperlukan.'})
        path=urlsplit(self.path).path
        if path not in ('/api/validate','/api/generate','/api/generate-markdown','/api/feeds/save','/api/feeds/delete','/api/feeds/refresh','/api/feeds/record','/api/feeds/import','/api/settings/save','/api/settings/reset','/api/settings/document'): return self.json(404,{'error':'Endpoint tidak ditemukan.'})
        # Do not accept cross-origin browser requests or arbitrary file paths.
        origin=self.headers.get('Origin')
        if origin and origin not in (f"http://{self.headers.get('Host')}",f"https://{self.headers.get('Host')}"):
            return self.json(403,{'error':'Permintaan lintas situs tidak diizinkan.'})
        if self.headers.get_content_type()!='application/json': return self.json(415,{'error':'Gunakan JSON.'})
        try:
            length=int(self.headers.get('Content-Length','0'))
            limit=3*1024*1024 if path=='/api/feeds/import' else LIMIT
            if not 0<length<=limit: return self.json(413,{'error':'Ukuran permintaan melebihi batas atau kosong.'})
            data=json.loads(self.rfile.read(length).decode('utf-8'))
            if not isinstance(data,dict): raise ValueError('JSON harus berupa objek.')
            if path == '/api/settings/document':
                content = self.settings_store().save_document(data.get('name'), data.get('content'))
                return self.json(200, {'name': data['name'], 'content': content})
            if path == '/api/settings/save':
                saved = self.settings_store().save(data)
                config = get_gemini_config()
                return self.json(200, {'settings': saved, 'runtime': {'model': config['model'], 'configured': config['configured'], 'preview_date': date.today().isoformat()}})
            if path == '/api/settings/reset':
                reset = self.settings_store().reset()
                config = get_gemini_config()
                return self.json(200, {'settings': reset, 'runtime': {'model': config['model'], 'configured': config['configured'], 'preview_date': date.today().isoformat()}})
            if path.startswith('/api/feeds/'):
                store=self.feed_store()
                if path.endswith('/save'): return self.json(200,store.save(data))
                if path.endswith('/delete'): return self.json(200,store.delete(data.get('id')))
                if path.endswith('/refresh'):
                    feed_id = data.get('id')
                    token = data.get('progress_id')
                    if token is None: return self.json(200, store.refresh(feed_id=feed_id))
                    if not isinstance(token, str) or not PROGRESS_ID.fullmatch(token): raise ValueError('ID progres tidak valid.')
                    key = (id(self.server), token)
                    with REFRESH_PROGRESS_LOCK:
                        if any(k[0] == id(self.server) for k in REFRESH_PROGRESS): raise ValueError('Pembaruan feed sedang berlangsung.')
                        REFRESH_PROGRESS[key] = {'active': True, 'done': 0, 'total': 0}
                    def progress(done, total):
                        with REFRESH_PROGRESS_LOCK:
                            REFRESH_PROGRESS[key] = {'active': True, 'done': done, 'total': total}
                    try: return self.json(200, store.refresh(progress=progress, feed_id=feed_id))
                    finally:
                        with REFRESH_PROGRESS_LOCK: REFRESH_PROGRESS.pop(key, None)
                if path.endswith('/import'): return self.json(200,store.import_xml(data.get('id'),data.get('xml_base64'),data.get('base_url')))
                if path.endswith('/record'): return self.json(200,store.record(data.get('ids'),data.get('request_id')))
            if path == '/api/generate-markdown':
                if not isinstance(data.get('prompt'), str):
                    raise ValueError('Kolom prompt harus berupa teks.')
                metadata = data.get('metadata') or {}
                if not isinstance(metadata, dict):
                    raise ValueError('Metadata dokumen harus berupa objek.')
                settings = self.settings_store()
                generated = generate_with_gemini(data['prompt'], generation_config=settings.generation_config())
                filename = settings.filename('markdown', metadata.get('edisi'), metadata.get('tanggal'))
                return self.json(200, {**generated, 'filename': filename})
            if not isinstance(data.get('markdown'),str): raise ValueError('Kolom markdown harus berupa teks.')
            text=data['markdown']; meta,issues=parse_markdown(text)
            if path=='/api/validate':
                for item in issues: item['priority']=priority(item['total'])
                return self.json(200,{'edition':meta['Edisi'],'date':meta['Tanggal'].isoformat(),'issues':issues})
            name=self.settings_store().filename('html',meta['Edisi'],meta['Tanggal'])
            return self.json(200,{'key':f"cb-buletin:{meta['Edisi']}:{meta['Tanggal'].isoformat()}",'title':name.removesuffix('.html'),'body':render_body(meta,issues)})
        except GeminiServiceError as e: return self.json(e.status_code, {'error': str(e)})
        except SettingsError as e: return self.json(400, {'error': str(e)})
        except (ValueError, UnicodeError) as e: return self.json(400,{'error':str(e)})
        except Exception as e:
            print(f'Generator error: {type(e).__name__}',file=sys.stderr)
            return self.json(500,{'error':'Operasi feed gagal. Periksa penyimpanan lokal.' if path.startswith('/api/feeds/') else 'Pembuatan buletin gagal. Periksa berkas pada folder engine.'})
    def log_message(self, fmt, *args):
        # Do not log Markdown or query strings.
        pass

def build_argument_parser():
    p = argparse.ArgumentParser(description='Cyber Blitz Generator')
    p.add_argument('--host', default='0.0.0.0', help='Alamat bind server (default: 0.0.0.0).')
    p.add_argument('--port', type=int, default=9000, help='Port HTTP (default: 9000).')
    p.add_argument('--data-dir', type=Path, default=ROOT/'data', help='Direktori database dan data persisten.')
    p.add_argument(
        '--allowed-hosts',
        default=os.environ.get('CB_ALLOWED_HOSTS', ''),
        help='Hostname DNS yang diizinkan, dipisahkan koma (atau env CB_ALLOWED_HOSTS).',
    )
    return p


def main(argv=None):
    args = build_argument_parser().parse_args(argv)
    if not 1 <= args.port <= 65535:
        raise SystemExit('--port harus berada pada rentang 1-65535.')
    allowed_hosts = set()
    for value in args.allowed_hosts.split(','):
        value = value.strip().rstrip('.').lower()
        if value:
            try:
                value = value.encode('idna').decode('ascii')
            except UnicodeError:
                raise SystemExit(f'Hostname tidak valid pada --allowed-hosts: {value}') from None
            allowed_hosts.add(value)
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.allowed_hosts = allowed_hosts
    database = args.data_dir/'feeds.sqlite3'
    server.feed_store = FeedStore(database)
    server.settings_store = SettingsStore(database)
    if args.host in ('0.0.0.0', '::'):
        print(f'Cyber Blitz Generator listening on {args.host}:{server.server_port}', flush=True)
        print(f'Akses lokal: http://127.0.0.1:{server.server_port}', flush=True)
        print(f'Akses jaringan: http://<IP-komputer>:{server.server_port}', flush=True)
    else:
        print(f'Cyber Blitz Generator: http://{args.host}:{server.server_port}', flush=True)
    if allowed_hosts:
        print('Hostname diizinkan: ' + ', '.join(sorted(allowed_hosts)), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
if __name__=='__main__': main()

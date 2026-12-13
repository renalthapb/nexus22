"""Serve the v2.3.0 application through the Nexus22 ASGI server."""
import io
import ipaddress
import os
from dataclasses import dataclass
from email.message import Message
from functools import lru_cache
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from ...core import Tool, theme_assets
from .upstream.app import LIMIT, Handler
from .upstream.engine.settings import SettingsStore
from .upstream.feeds import FeedStore

router = APIRouter()
tool = Tool("cyber-blitz", "Cyber Blitz Generator",
            "Pilih isu dari feed, periksa Markdown, dan ekspor buletin ke Word.",
            router, None, "news", 10)
store_lock = Lock()


@dataclass(frozen=True)
class Runtime:
    server_port: int
    allowed_hosts: set[str]
    feed_store: FeedStore
    settings_store: SettingsStore


@lru_cache(maxsize=8)
def runtime(directory: Path, port: int, hostnames: str) -> Runtime:
    database = directory / "feeds.sqlite3"
    hosts = {name.strip().rstrip(".").encode("idna").decode().lower()
             for name in hostnames.split(",") if name.strip()}
    return Runtime(port, hosts, FeedStore(database), SettingsStore(database))


class HubHandler(Handler):
    """Reuse the original endpoint handlers and policies without a second listener."""

    def __init__(self, request: Request, path: str, body: bytes):
        address = request.scope.get("server")
        port = (address and address[1]) or (443 if request.url.scheme == "https" else 80)
        directory = Path(os.getenv("CB_DATA_DIR", "data/cyber-blitz")).resolve()
        with store_lock:
            self.server = runtime(directory, port, os.getenv("CB_ALLOWED_HOSTS", ""))
        self.path = "/" + path
        if request.url.query:
            self.path += "?" + request.url.query
        self.headers = Message()
        for name, value in request.headers.items():
            if name.lower() != "content-length":
                self.headers[name] = value
        self.headers["Content-Length"] = str(len(body))
        self.rfile = io.BytesIO(body)

    def respond(self, status, body, mime, extra=None):
        # Apply Nexus22 theme only to the integrated HTML response.
        if mime.split(";", 1)[0].strip().lower() == "text/html" and b"</head>" in body:
            body = body.replace(b"</head>", theme_assets().encode("utf-8") + b"</head>", 1)
        return Response(content=body, status_code=status, headers=self.response_headers(body, mime, extra))

    def json(self, status, data):
        # Use FastAPI's JSON encoder so Host/Origin rejection stays equivalent to upstream.
        return JSONResponse(content=data, status_code=status)

    def empty(self, status=403):
        return Response(status_code=status)


def host_allowed(request: Request) -> bool:
    """Apply the upstream Host policy to FastAPI requests before dispatch.

    The upstream ``valid_host`` guard checks ``self.server.server_port`` and
    ``allowed_hosts``, which are only populated when Cyber Blitz runs as a
    standalone HTTP server. In the integrated Nexus22 host we have to perform
    the same check explicitly, otherwise the only remaining protection is the
    Origin check on POST.
    """

    scope_server = request.scope.get("server")
    scope_port = scope_server[1] if scope_server and len(scope_server) > 1 else None
    header = request.headers.get("host", "")
    try:
        parsed = urlsplit("//" + header)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        return False
    if not hostname:
        return False
    try:
        host = hostname.rstrip(".").encode("idna").decode("ascii").lower()
    except UnicodeError:
        return False
    try:
        expected = request.url.port
    except ValueError:
        expected = None
    if expected is None:
        expected = scope_port
    effective_port = port if port is not None else expected
    directory = Path(os.getenv("CB_DATA_DIR", "data/cyber-blitz")).resolve()
    with store_lock:
        allowed = runtime(directory, expected or 80, os.getenv("CB_ALLOWED_HOSTS", "")).allowed_hosts
    if host in allowed:
        return True
    if host == "localhost":
        return effective_port in (None, expected)
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return False
    return effective_port in (None, expected)


def dispatch(request: Request, path: str, body: bytes) -> Response:
    if not host_allowed(request):
        return JSONResponse(content={"error": "Host lokal diperlukan."}, status_code=403)
    handler = HubHandler(request, path, body)
    return handler.do_GET() if request.method == "GET" else handler.do_POST()


@router.get("/")
def home(request: Request):
    return dispatch(request, "", b"")


@router.get("/{path:path}")
def get_resource(request: Request, path: str):
    return dispatch(request, path, b"")


@router.post("/{path:path}")
async def post_resource(request: Request, path: str):
    if not host_allowed(request):
        return JSONResponse(content={"error": "Host lokal diperlukan."}, status_code=403)
    limit = 3 * 1024 * 1024 if path == "api/feeds/import" else LIMIT
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > limit:
            return JSONResponse(content={"error": "Ukuran permintaan melebihi batas."}, status_code=413)
        body.extend(chunk)
    return await run_in_threadpool(dispatch, request, path, bytes(body))

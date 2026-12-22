"""Serve the v2.3.0 application through the Nexus22 ASGI server."""
import io
import os
from dataclasses import dataclass
from email.message import Message
from functools import lru_cache
from pathlib import Path
from threading import Lock

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from ...core import Tool, theme_assets
from .upstream.app import LIMIT, Handler
from .upstream.engine.settings import SettingsStore
from .upstream.feeds import FeedStore

router = APIRouter()
tool = Tool("cyber-blitz", "Cyber Blitz Generator",
            "Pilih isu dari feed, periksa Markdown, dan sunting buletin HTML sebelum diekspor ke PDF.",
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
        # Apply Nexus22 theme only to the integrated HTML response, not to the bulletin itself.
        if self.path.split("?", 1)[0] != "/buletin" and mime.split(";", 1)[0].strip().lower() == "text/html" and b"</head>" in body:
            body = body.replace(b"</head>", theme_assets().encode("utf-8") + b"</head>", 1)
        return Response(content=body, status_code=status, headers=self.response_headers(body, mime, extra))


def dispatch(request: Request, path: str, body: bytes) -> Response:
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
    limit = 3 * 1024 * 1024 if path == "api/feeds/import" else LIMIT
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > limit:
            return JSONResponse({"error": "Ukuran permintaan melebihi batas."}, status_code=413)
        body.extend(chunk)
    return await run_in_threadpool(dispatch, request, path, bytes(body))

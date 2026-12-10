from dataclasses import dataclass
from html import escape
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse


@dataclass(frozen=True)
class Tool:
    slug: str
    title: str
    description: str
    router: APIRouter
    web: Path | None
    icon: str = "file"
    order: int = 100



# Nexus22 theme assets (shared by the native workspace and integrated Cyber Blitz).
def theme_assets():
    from hashlib import sha256
    static = Path(__file__).parent / "static"
    css = sha256((static / "theme.css").read_bytes()).hexdigest()[:12]
    js = sha256((static / "theme.js").read_bytes()).hexdigest()[:12]
    return (f'<link rel="stylesheet" href="/static/theme.css?v={css}">'
            f'<script src="/static/theme.js?v={js}"></script>')

def page(title: str, body: str, script: str = "") -> HTMLResponse:
    scripts = f'<script type="module" src="{escape(script)}"></script>' if script else ""
    return HTMLResponse(f"""<!doctype html><html lang="id"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · Nexus22</title><link rel="icon" href="/static/mark.svg">
<link rel="stylesheet" href="/static/base.css">{theme_assets()}</head>
<body><header class="masthead"><div class="mast-inner"><a class="brand" href="/" aria-label="Nexus22">
<img src="/static/nexus22.svg" alt="Nexus22"></a>
<nav aria-label="Navigasi utama"><a href="/" {'aria-current="page"' if title == 'Ruang kerja' else ''}>Beranda</a><a href="/#aplikasi">Aplikasi</a></nav>
</div></header><main>{body}</main>{scripts}</body></html>""")

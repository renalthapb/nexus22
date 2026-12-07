from html import escape
from importlib import import_module
from pathlib import Path
from pkgutil import iter_modules
import re

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import tools
from .core import Tool, page
from .config import load_env_file


def discover():
    found = []
    seen = set()
    for entry in iter_modules(tools.__path__):
        if not entry.ispkg or entry.name.startswith("_"):
            continue
        module = import_module(f"{tools.__name__}.{entry.name}")
        tool = getattr(module, "tool", None)
        if tool is None:
            continue
        if not isinstance(tool, Tool) or not re.fullmatch(r"[a-z][a-z0-9-]*", tool.slug):
            raise ValueError(f"Manifest alat tidak valid: {entry.name}")
        if tool.slug in seen:
            raise ValueError(f"Slug alat terduplikasi: {tool.slug}")
        seen.add(tool.slug)
        found.append(tool)
    return sorted(found, key=lambda tool: (tool.order, tool.title))


load_env_file(Path.cwd() / ".env")
app = FastAPI(title="Nexus22")
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
catalog = discover()
for item in catalog:
    prefix = "/alat/" + item.slug
    app.include_router(item.router, prefix=prefix)
    if item.web is not None:
        app.mount(prefix + "/assets", StaticFiles(directory=item.web), name=item.slug + "-assets")


@app.get("/", include_in_schema=False)
def home():
    rows = []
    for item in catalog:
        rows.append(f"""<a class="tool-card" aria-label="Buka {escape(item.title)}" href="/alat/{item.slug}/">
<div class="tool-icon {escape(item.icon)}"><svg aria-hidden="true"><use href="/static/icons.svg#{escape(item.icon)}"/></svg></div>
<h3>{escape(item.title)}</h3><p>{escape(item.description)}</p><span class="open">Buka aplikasi
<svg aria-hidden="true"><use href="/static/icons.svg#arrow"/></svg></span></a>""")
    return page("Ruang kerja", """<section class="hero"><div><h1>Ruang kerja<br><span>sekretariat</span></h1>
<p>Susun buletin keamanan siber dan olah dokumen dalam satu ruang kerja.</p></div></section>
<section class="catalog" id="aplikasi"><h2>Aplikasi</h2><div class="tools">""" + "".join(rows) + "</div></section>")

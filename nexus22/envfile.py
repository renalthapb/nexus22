"""Single source of truth for reading ``KEY=VALUE`` project environment files.

All Nexus22 entry points (launcher, converter worker, Cyber Blitz standalone
mode) previously carried slightly different copies of this parser, which
silently diverged on quoting and ``export`` handling. Keep the behaviour here
and import it everywhere.
"""
from __future__ import annotations

import re
from collections.abc import MutableMapping
from pathlib import Path

_KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_EXPORT_PREFIX = "export "


def parse_line(raw_line: str) -> tuple[str, str] | None:
    """Return ``(key, value)`` for one line, or ``None`` when it is not an assignment."""
    line = raw_line.strip()
    if not line or line.startswith("#"):
        return None
    if line.startswith(_EXPORT_PREFIX):
        line = line[len(_EXPORT_PREFIX):].lstrip()
    key, separator, value = line.partition("=")
    key = key.strip()
    if not separator or not _KEY.fullmatch(key):
        return None
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        value = value[1:-1]
    elif " #" in value:
        value = value.split(" #", 1)[0].rstrip()
    return key, value


def read_env_file(path) -> dict[str, str]:
    """Parse a ``.env`` file into a dict. Missing files yield an empty dict."""
    path = Path(path)
    if not path.is_file():
        return {}
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8-sig").splitlines():
        parsed = parse_line(raw_line)
        if parsed is not None:
            values[parsed[0]] = parsed[1]
    return values


def load_env_file(
    path,
    environ: MutableMapping[str, str] | None = None,
    *,
    override: bool = False,
) -> MutableMapping[str, str]:
    """Load a ``.env`` file into ``environ`` (``os.environ`` by default).

    Process environment values win by default (``override=False``), matching
    the documented contract: "Nilai environment proses memiliki prioritas atas
    nilai di berkas .env".
    """
    import os

    target = os.environ if environ is None else environ
    for key, value in read_env_file(path).items():
        if override or key not in target:
            target[key] = value
    return target

"""Environment settings shared by the Nexus22 launcher and tools."""
import os
import re
from pathlib import Path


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

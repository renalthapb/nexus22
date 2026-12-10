"""Start Nexus22 with the bind address from the project .env."""
import os

import uvicorn

from .app import app


def main():
    host = os.getenv("NEXUS_HOST", os.getenv("SEKRE_HOST", "127.0.0.1")).strip()
    if not host:
        raise SystemExit("NEXUS_HOST perlu diisi, misalnya 127.0.0.1 atau 0.0.0.0.")
    try:
        port = int(os.getenv("NEXUS_PORT", os.getenv("SEKRE_PORT", "8000")))
    except ValueError:
        port = 0
    if not 1 <= port <= 65535:
        raise SystemExit("NEXUS_PORT harus berupa angka antara 1 dan 65535.")
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()

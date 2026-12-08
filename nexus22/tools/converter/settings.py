"""Allowlisted, persistent converter preferences; never edits the server .env."""
import json
import os
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .extract import ConversionError, ConverterSettings, project_root, read_config


# This schema also drives the form. Paths, secrets, debug output and arbitrary CLI
# arguments deliberately have no representation in this API.
FIELDS = {
    "DOCLING_PIPELINE": dict(label="Pipeline PDF", group="Umum", choices=["standard", "vlm"]),
    "DOCLING_DEVICE": dict(label="Perangkat pemrosesan", group="Umum", choices=["cpu", "auto", "cuda", "mps"]),
    "DOCLING_CPU_THREADS": dict(label="Thread CPU", group="Umum", type="integer", min=1, max=128),
    "NEXUS22_CONVERTER_TIMEOUT": dict(label="Batas waktu (detik)", group="Umum", type="integer", min=30, max=7200),
    "NEXUS22_ALLOW_LIGHT": dict(label="Izinkan mode ringan untuk PDF/DOCX", group="Umum", type="boolean"),
    "DOCLING_VLM_MODEL": dict(label="Preset model VLM lokal", group="VLM", type="string"),
    "DOCLING_OCR_ENABLED": dict(label="Aktifkan OCR", group="OCR dan tabel", type="boolean"),
    "DOCLING_FULL_PAGE_OCR": dict(label="OCR seluruh halaman", group="OCR dan tabel", type="boolean"),
    "DOCLING_TABLE_STRUCTURE": dict(label="Kenali struktur tabel", group="OCR dan tabel", type="boolean"),
    "DOCLING_TABLE_MODEL": dict(label="Model tabel", group="OCR dan tabel", choices=["v1", "v2"]),
    "DOCLING_TABLE_MODE": dict(label="Mode tabel V1", group="OCR dan tabel", choices=["accurate", "fast"]),
    "DOCLING_CELL_MATCHING": dict(label="Cocokkan sel dengan teks PDF", group="OCR dan tabel", type="boolean"),
}


def validate(values):
    if not isinstance(values, dict) or set(values) - FIELDS.keys():
        raise ConversionError("Hanya parameter konverter yang tersedia di formulir yang dapat diubah.")
    for key, value in values.items():
        field = FIELDS[key]
        valid = False
        if "choices" in field:
            valid = type(value) is str and value in field["choices"]
        elif field["type"] == "boolean":
            valid = type(value) is bool
        elif field["type"] == "integer":
            valid = type(value) is int and field["min"] <= value <= field["max"]
        elif field["type"] == "string":
            valid = type(value) is str and bool(re.fullmatch(r"[a-z][a-z0-9_]{0,99}", value))
        if not valid:
            raise ConversionError(f"Nilai {key} tidak valid.")
    return values


def baseline(root):
    raw = read_config(root)
    values = {}
    for key, field in FIELDS.items():
        value = raw[key].strip()
        try:
            if field.get("type") == "boolean":
                if value.lower() not in {"true", "false", "1", "0", "yes", "no", "on", "off"}:
                    raise ValueError
                value = value.lower() in {"true", "1", "yes", "on"}
            elif field.get("type") == "integer":
                value = int(value)
        except ValueError as exc:
            raise ConversionError(f"Nilai {key} pada konfigurasi server tidak valid.") from exc
        values[key] = value
    return validate(values)


def environment(values):
    return {key: str(value).lower() if type(value) is bool else str(value)
            for key, value in values.items()}


class SettingsStore:
    def __init__(self, root=None):
        self.root = Path(root) if root is not None else project_root()
        directory = Path(os.getenv("NEXUS22_CONVERTER_DATA_DIR", str(self.root / "data/converter")))
        self.database = directory / "settings.sqlite3"

    @contextmanager
    def connect(self):
        self.database.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.database, timeout=10)
        try:
            with db:
                db.execute("CREATE TABLE IF NOT EXISTS preferences (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
                yield db
        finally:
            db.close()

    def get(self):
        with self.connect() as db:
            overrides = {key: json.loads(value) for key, value in db.execute("SELECT key, value FROM preferences") if key in FIELDS}
        defaults = baseline(self.root)
        return {"settings": validate({**defaults, **overrides}), "defaults": defaults,
                "overrides": sorted(overrides), "fields": FIELDS}

    def save(self, values):
        validate(values)
        with self.connect() as db:
            db.executemany("INSERT INTO preferences VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                           [(key, json.dumps(value)) for key, value in values.items()])
        return self.get()

    def reset(self):
        with self.connect() as db:
            db.execute("DELETE FROM preferences")
        return self.get()

    def snapshot(self):
        # One request gets one immutable configuration, including its timeout.
        raw = read_config(self.root)
        raw.update(environment(self.get()["settings"]))
        return ConverterSettings.load(self.root, values=raw), raw

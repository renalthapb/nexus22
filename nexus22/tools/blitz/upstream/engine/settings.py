"""Persistent global application settings and safe output filename formatting."""
from __future__ import annotations

import re
import sqlite3
import contextlib
import string
from datetime import date, datetime
from pathlib import Path
from typing import Any

DEFAULT_SETTINGS = {
    'html_filename_template': 'Cyber-Blitz_{date}_{edition}.html',
    'markdown_filename_template': 'Cyber-Blitz_Edisi-{edition}_{date}.md',
    'date_format': 'yyyy-MM-dd',
    'gemini_temperature': 0.2,
    'gemini_top_p': 0.9,
}

DATE_TOKEN = re.compile(r'yyyy|MM|mm|dd')
DATE_SEPARATORS = re.compile(r'[-_. ]*\Z')
INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
EDITION_UNSAFE = re.compile(r'[^A-Za-z0-9_-]+')
ALLOWED_FIELDS = {'date', 'yyyy', 'mm', 'dd', 'edition'}


class SettingsError(ValueError):
    """Raised when an application setting is invalid."""


def validate_date_format(pattern: Any) -> str:
    if not isinstance(pattern, str):
        raise SettingsError('Format tanggal harus berupa teks.')
    value = pattern.strip()
    tokens = DATE_TOKEN.findall(value)
    normalized = ['mm' if token in {'MM', 'mm'} else token for token in tokens]
    if sorted(normalized) != ['dd', 'mm', 'yyyy']:
        raise SettingsError('Format tanggal harus memuat yyyy, MM/mm, dan dd masing-masing satu kali.')
    remainder = DATE_TOKEN.sub('', value)
    if not DATE_SEPARATORS.fullmatch(remainder):
        raise SettingsError('Pemisah format tanggal hanya boleh berupa -, _, titik, atau spasi.')
    if len(value) > 32:
        raise SettingsError('Format tanggal terlalu panjang.')
    return value


def format_date(value: date, pattern: str) -> str:
    if isinstance(value, datetime):
        value = value.date()
    if not isinstance(value, date):
        raise SettingsError('Tanggal dokumen tidak valid.')
    pattern = validate_date_format(pattern)
    replacements = {
        'yyyy': f'{value.year:04d}',
        'MM': f'{value.month:02d}',
        'mm': f'{value.month:02d}',
        'dd': f'{value.day:02d}',
    }
    return DATE_TOKEN.sub(lambda match: replacements[match.group(0)], pattern)


def _validate_filename_template(template: Any, kind: str) -> str:
    if not isinstance(template, str):
        raise SettingsError('Template nama berkas harus berupa teks.')
    value = template.strip()
    if not value or len(value) > 160:
        raise SettingsError('Template nama berkas harus berisi 1–160 karakter.')
    expected_extension = '.html' if kind == 'html' else '.md'
    if not value.lower().endswith(expected_extension):
        raise SettingsError(f'Template {kind.upper()} harus diakhiri dengan {expected_extension}.')
    if INVALID_FILENAME_CHARS.search(value) or value.endswith(('.', ' ')):
        raise SettingsError('Nama berkas tidak boleh memuat karakter terlarang atau diakhiri titik/spasi.')
    try:
        parsed = list(string.Formatter().parse(value))
        if any(field is not None and (format_spec or conversion) for _, field, format_spec, conversion in parsed):
            raise SettingsError('Format spesifikasi dan konversi placeholder tidak didukung.')
        fields = [field for _, field, _, _ in parsed if field is not None]
    except ValueError:
        raise SettingsError('Kurung placeholder pada template nama berkas tidak valid.') from None
    unknown = sorted(set(fields) - ALLOWED_FIELDS)
    if unknown:
        raise SettingsError('Placeholder tidak dikenal: ' + ', '.join(unknown) + '.')
    has_date = 'date' in fields or {'yyyy', 'mm', 'dd'}.issubset(fields)
    if not has_date:
        raise SettingsError('Template nama berkas harus menggunakan {date} atau seluruh placeholder {yyyy}, {mm}, dan {dd}.')
    return value


def _safe_edition(edition: Any) -> str:
    value = EDITION_UNSAFE.sub('-', str(edition or '').strip()).strip('-_')[:40]
    return value or 'Draft'


def render_filename(template: str, kind: str, edition: str | None, document_date: date | str | None, date_format: str) -> str:
    kind = 'md' if kind == 'markdown' else kind
    if kind not in {'html', 'md'}:
        raise SettingsError('Jenis keluaran harus html atau md.')
    value = date.fromisoformat(document_date) if isinstance(document_date, str) else document_date
    if value is None:
        value = date.today()
    if not isinstance(value, date):
        raise SettingsError('Tanggal dokumen tidak valid.')
    template = _validate_filename_template(template, kind)
    date_text = format_date(value, date_format)
    fields = {
        'date': date_text,
        'yyyy': f'{value.year:04d}',
        'mm': f'{value.month:02d}',
        'dd': f'{value.day:02d}',
        'edition': _safe_edition(edition),
    }
    try:
        filename = template.format_map(fields)
    except (KeyError, ValueError):
        raise SettingsError('Template nama berkas tidak dapat diproses.') from None
    filename = INVALID_FILENAME_CHARS.sub('-', filename).strip().rstrip('. ')
    extension = '.html' if kind == 'html' else '.md'
    if not filename.lower().endswith(extension):
        raise SettingsError('Ekstensi nama berkas tidak sesuai.')
    stem = filename[:-len(extension)].rstrip(' .')
    if stem.upper() in {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(1, 10)), *(f'LPT{i}' for i in range(1, 10))}:
        filename = '_' + filename
    if len(filename) > 180:
        filename = filename[:180 - len(extension)].rstrip('. ') + extension
    if not filename or filename in {'.', '..'}:
        raise SettingsError('Hasil nama berkas tidak valid.')
    return filename


class SettingsStore:
    """SQLite-backed global settings stored in the application's existing database."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
            # Pertahankan pola nama berkas kustom dari versi yang masih mengekspor DOCX.
            db.execute("UPDATE OR IGNORE settings SET key='html_filename_template', value=substr(value,1,length(value)-5)||'.html' WHERE key='docx_filename_template'")

    @contextlib.contextmanager
    def _db(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _validate(values: dict) -> dict:
        if not isinstance(values, dict):
            raise SettingsError('Pengaturan harus berupa objek.')
        unknown = set(values) - set(DEFAULT_SETTINGS)
        if unknown:
            raise SettingsError('Pengaturan tidak dikenal: ' + ', '.join(sorted(unknown)) + '.')
        validated = {}
        for key, value in values.items():
            if key == 'date_format':
                validated[key] = validate_date_format(value)
            elif key == 'html_filename_template':
                validated[key] = _validate_filename_template(value, 'html')
            elif key == 'markdown_filename_template':
                validated[key] = _validate_filename_template(value, 'md')
            elif key in {'gemini_temperature', 'gemini_top_p'}:
                if isinstance(value, bool):
                    raise SettingsError(f'{key} harus berupa angka antara 0 dan 1.')
                try:
                    number = float(value)
                except (TypeError, ValueError):
                    raise SettingsError(f'{key} harus berupa angka antara 0 dan 1.') from None
                if not 0 <= number <= 1:
                    raise SettingsError(f'{key} harus berada pada rentang 0 sampai 1.')
                validated[key] = number
        return validated

    def get(self) -> dict:
        with self._db() as db:
            rows = db.execute(
                'SELECT key, value FROM settings WHERE key IN (?, ?, ?, ?, ?)',
                tuple(DEFAULT_SETTINGS),
            ).fetchall()
        values = dict(DEFAULT_SETTINGS)
        for row in rows:
            key, raw = row['key'], row['value']
            try:
                values[key] = float(raw) if key in {'gemini_temperature', 'gemini_top_p'} else raw
            except (TypeError, ValueError):
                raise SettingsError(f'Nilai pengaturan {key} di database tidak valid.') from None
        return self._validate(values)

    def save(self, values: dict) -> dict:
        validated = self._validate(values)
        current = self.get()
        current.update(validated)
        current = self._validate(current)
        with self._db() as db:
            db.execute('BEGIN IMMEDIATE')
            for key, value in current.items():
                db.execute(
                    'INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',
                    (key, str(value)),
                )
        return current

    def reset(self) -> dict:
        with self._db() as db:
            db.execute('BEGIN IMMEDIATE')
            db.executemany('DELETE FROM settings WHERE key=?', ((key,) for key in DEFAULT_SETTINGS))
        return dict(DEFAULT_SETTINGS)

    def filename(self, kind: str, edition: str | None, document_date: date | str | None) -> str:
        settings = self.get()
        normalized_kind = 'md' if kind == 'markdown' else kind
        key = 'html_filename_template' if normalized_kind == 'html' else 'markdown_filename_template'
        return render_filename(settings[key], normalized_kind, edition, document_date, settings['date_format'])

    def generation_config(self) -> dict:
        settings = self.get()
        return {
            'temperature': settings['gemini_temperature'],
            'topP': settings['gemini_top_p'],
        }

    # Document overrides are separate from scalar settings and survive reset.
    DOCUMENTS = {'template': 'template.md', 'prompt': 'prompt_ai.md', 'example': 'contoh.md'}

    def document(self, name: str) -> str:
        if not isinstance(name, str) or name not in self.DOCUMENTS:
            raise SettingsError('Template tidak dikenal.')
        with self._db() as db:
            row = db.execute('SELECT value FROM settings WHERE key=?', ('document:' + name,)).fetchone()
        return row['value'] if row is not None else (Path(__file__).resolve().parent / self.DOCUMENTS[name]).read_text(encoding='utf-8')

    def save_document(self, name: str, content: str) -> str:
        if not isinstance(name, str) or name not in self.DOCUMENTS:
            raise SettingsError('Template tidak dikenal.')
        if not isinstance(content, str) or not content.strip() or len(content.encode('utf-8')) > 200_000 or '\x00' in content:
            raise SettingsError('Isi template wajib diisi, maksimal 200 KB, tanpa karakter NUL.')
        if name == 'example':
            from .generate import parse_markdown
            parse_markdown(content)
        if name == 'template':
            from .generate import SECTIONS
            required_fields = ['Edisi', 'Tanggal', 'Judul singkat', 'Arahan', 'Cakupan', 'Sorotan', 'Dampak', 'Eksploitasi', 'Kaitan Indonesia', 'Sorotan media', 'Kebaruan']
            if any(not re.search(r'^- '+re.escape(field)+r':\s*\S', content, re.M) for field in required_fields):
                raise SettingsError('Template harus mempertahankan seluruh kolom metadata wajib skema 2.')
            if not content.lstrip().startswith('# Cyber Blitz') or not re.search(r'^## +\S', content, re.M) or any(not re.search(r'^### +'+re.escape(section)+r' *$', content, re.M) for section in SECTIONS if section != 'Rincian kerentanan'):
                raise SettingsError('Template harus mempertahankan heading Cyber Blitz, blok isu dan subjudul wajib skema 2.')
        with self._db() as db:
            db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', ('document:' + name, content))
        return content

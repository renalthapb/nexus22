import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore
from typing import Literal

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from ...core import Tool, page
from .extract import (
    OUTPUT_FORMATS,
    PRESETS,
    ConversionError,
    ConversionTimeout,
    conversion_slots,
    default_outputs,
    default_preset,
    has_docling,
)
from .extract import convert as extract

router = APIRouter()
web = Path(__file__).parent / 'web'
tool = Tool('markdown', 'Document Converter',
            'Konversi PDF, DOCX, atau TXT ke berbagai format dengan Docling.',
            router, web, 'markdown', 20)
limit = 20 * 1024**2
slots = BoundedSemaphore(conversion_slots())
logger = logging.getLogger(__name__)

@router.get('/')
def editor():
    version = (web / 'editor.js').stat().st_mtime_ns

    response = page(
        tool.title,
        (web / 'editor.html').read_text(encoding='utf-8'),
        f'/alat/markdown/assets/editor.js?v={version}'
    )

    response.headers['Cache-Control'] = 'no-cache'
    return response

@router.get('/config')
def config():
    try:
        return {'docling': has_docling(), 'default_preset': default_preset(),
                'default_outputs': default_outputs(),
                'presets': [{'id': key, 'label': val[0], 'description': val[1]} for key, val in PRESETS.items()],
                'outputs': [{'id': key, 'label': val[0], 'extension': val[1]} for key, val in OUTPUT_FORMATS.items()]}
    except ConversionError as exc:
        raise HTTPException(500, str(exc)) from exc

@router.post('/convert')
def convert(file: UploadFile = File(...), engine: Literal['auto', 'light', 'docling'] = Form('auto'),
            preset: str | None = Form(None), outputs: list[str] | None = Form(None)):
    name = Path((file.filename or '').replace('\\', '/')).name
    suffix = Path(name).suffix.lower()
    if suffix not in {'.pdf', '.docx', '.txt'}:
        raise HTTPException(415, 'Pilih berkas PDF, DOCX, atau TXT.')
    if file.size and file.size > limit:
        raise HTTPException(413, 'Ukuran maksimum 20 MB.')
    if not slots.acquire(blocking=False):
        raise HTTPException(429, f'{conversion_slots()} konversi sedang berjalan. Coba lagi setelah salah satunya selesai.')
    try:
        with TemporaryDirectory(prefix='nexus22-') as temp:
            # Preserve safe source stem so archive links and names stay consistent.
            import re
            stem = re.sub(r'[^\w. -]', '_', Path(name).stem).strip(' .')[:100] or 'document'
            source = Path(temp) / (stem + suffix)
            with source.open('wb') as handle:
                total = 0
                while chunk := file.file.read(1024 * 1024):
                    total += len(chunk)
                    if total > limit:
                        raise HTTPException(413, 'Ukuran maksimum 20 MB.')
                    handle.write(chunk)
            if not total:
                raise HTTPException(422, 'Berkas kosong.')
            try:
                selected = default_outputs() if outputs is None else outputs
                if suffix == '.txt' and outputs is None:
                    selected = tuple(fmt for fmt in selected if fmt in ('md', 'text')) or ('md',)
                result = extract(source, engine, preset=preset or default_preset(),
                                 outputs=selected)
            except ConversionTimeout as exc:
                raise HTTPException(504, str(exc)) from exc
            except ConversionError as exc:
                raise HTTPException(422, str(exc)) from exc
            except Exception as exc:
                logger.exception('Conversion failed')
                raise HTTPException(500, 'Konversi gagal. Periksa log server.') from exc
            return {**result, 'filename': Path(name).stem + '.md',
                    'engine': 'Pembacaan TXT' if suffix == '.txt' else 'Docling CLI'}
    finally:
        slots.release()

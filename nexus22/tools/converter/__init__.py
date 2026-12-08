import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore
from typing import Literal

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from ...core import Tool, page
from .extract import ConversionError, ConversionTimeout, convert as extract, has_docling

router = APIRouter()
web = Path(__file__).parent / 'web'
tool = Tool('markdown', 'Konverter Markdown',
            'Ubah PDF, DOCX, atau TXT menjadi Markdown yang bisa disunting.',
            router, web, 'markdown', 20)
limit = 20 * 1024**2
slots = BoundedSemaphore(2)
logger = logging.getLogger(__name__)

@router.get('/')
def editor():
    return page(tool.title, (web / 'editor.html').read_text(encoding='utf-8'),
                '/alat/markdown/assets/editor.js')

@router.get('/config')
def config():
    return {'docling': has_docling()}

@router.post('/convert')
def convert(file: UploadFile = File(...), engine: Literal['auto', 'light', 'docling'] = Form('auto')):
    name = Path((file.filename or '').replace('\\', '/')).name
    suffix = Path(name).suffix.lower()
    if suffix not in {'.pdf', '.docx', '.txt'}:
        raise HTTPException(415, 'Pilih berkas PDF, DOCX, atau TXT.')
    if file.size and file.size > limit:
        raise HTTPException(413, 'Ukuran maksimum 20 MB.')
    if not slots.acquire(blocking=False):
        raise HTTPException(429, 'Dua konversi sedang berjalan. Coba lagi setelah salah satunya selesai.')
    try:
        with TemporaryDirectory(prefix='nexus22-') as temp:
            source = Path(temp) / ('input' + suffix)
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
                result = extract(source, engine)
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

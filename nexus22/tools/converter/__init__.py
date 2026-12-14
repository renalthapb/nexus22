import json
import logging
import re
from pathlib import Path
from queue import Queue
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore, Thread
from typing import Literal

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from starlette.background import BackgroundTask

from ...core import Tool, page
from .extract import (
    OUTPUT_FORMATS,
    PRESETS,
    ConversionError,
    ConversionTimeout,
    conversion_slots,
    default_outputs,
    default_preset,
    docling_progress_supported,
    has_docling,
    pdf_page_count,
    validate_outputs,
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
            stem = _safe_stem(name)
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


def _safe_stem(name):
    # Preserve safe source stem so archive links and names stay consistent.
    return re.sub(r'[^\w. -]', '_', Path(name).stem).strip(' .')[:100] or 'document'


def _stream_events(source, stem, suffix, engine, preset, selected, worker):
    events = Queue()
    outcome = {}

    def report(percent, completed=None, total=None, stage=None, kind=None, label=None):
        event = {'type': 'progress', 'percent': round(float(percent), 1)}
        if kind:
            event['kind'] = kind
        if stage:
            event['stage'] = stage
        if completed is not None:
            event['completed'] = completed
        if total:
            event['total'] = total
        if label:
            event['label'] = label
        events.put(event)

    pages = pdf_page_count(source)
    start = {'type': 'start', 'filename': stem + '.md',
             'progress': suffix != '.txt' and has_docling() and docling_progress_supported()}
    if pages:
        start['pages'] = pages
    yield json.dumps(start) + '\n'

    def work():
        try:
            outcome['result'] = extract(source, engine, preset=preset, outputs=selected,
                                        progress=report)
        except ConversionTimeout as exc:
            outcome['error'] = (504, str(exc))
        except ConversionError as exc:
            outcome['error'] = (422, str(exc))
        except Exception:
            logger.exception('Conversion failed')
            outcome['error'] = (500, 'Konversi gagal. Periksa log server.')
        finally:
            events.put(None)

    worker['thread'] = Thread(target=work, daemon=True)
    worker['thread'].start()
    while True:
        event = events.get()
        if event is None:
            break
        yield json.dumps(event, ensure_ascii=False) + '\n'

    if 'error' in outcome:
        status, message = outcome['error']
        yield json.dumps({'type': 'error', 'status': status, 'message': message},
                         ensure_ascii=False) + '\n'
        return
    result = outcome['result']
    payload = {**result, 'filename': stem + '.md',
               'engine': 'Pembacaan TXT' if suffix == '.txt' else 'Docling CLI'}
    yield json.dumps({'type': 'result', 'result': payload}, ensure_ascii=False) + '\n'


@router.post('/convert/stream')
def convert_stream(file: UploadFile = File(...),
                   engine: Literal['auto', 'light', 'docling'] = Form('auto'),
                   preset: str | None = Form(None), outputs: list[str] | None = Form(None)):
    name = Path((file.filename or '').replace('\\', '/')).name
    suffix = Path(name).suffix.lower()
    if suffix not in {'.pdf', '.docx', '.txt'}:
        raise HTTPException(415, 'Pilih berkas PDF, DOCX, atau TXT.')
    if file.size and file.size > limit:
        raise HTTPException(413, 'Ukuran maksimum 20 MB.')
    if not slots.acquire(blocking=False):
        raise HTTPException(429, f'{conversion_slots()} konversi sedang berjalan. '
                                 'Coba lagi setelah salah satunya selesai.')
    try:
        temp = TemporaryDirectory(prefix='nexus22-')
    except BaseException:
        slots.release()
        raise
    worker = {}
    try:
        stem = _safe_stem(name)
        source = Path(temp.name) / (stem + suffix)
        with source.open('wb') as handle:
            total = 0
            while chunk := file.file.read(1024 * 1024):
                total += len(chunk)
                if total > limit:
                    raise HTTPException(413, 'Ukuran maksimum 20 MB.')
                handle.write(chunk)
        if not total:
            raise HTTPException(422, 'Berkas kosong.')
        selected = default_outputs() if outputs is None else outputs
        if suffix == '.txt':
            if outputs is None:
                selected = tuple(fmt for fmt in selected if fmt in ('md', 'text')) or ('md',)
            elif any(fmt not in ('md', 'text') for fmt in selected):
                raise HTTPException(422, 'TXT hanya mendukung Markdown dan Plain Text.')
        selected = validate_outputs(selected)
        chosen_preset = preset or default_preset()
        if chosen_preset not in PRESETS:
            raise HTTPException(422, 'Preset konversi tidak dikenal.')
    except ConversionError as exc:
        temp.cleanup()
        slots.release()
        raise HTTPException(422, str(exc)) from exc
    except BaseException:
        temp.cleanup()
        slots.release()
        raise

    def finish():
        # The worker owns the subprocess; wait for it before releasing the slot
        # and deleting the temporary source, even when the client disconnects.
        if worker.get('thread'):
            worker['thread'].join()
        slots.release()
        temp.cleanup()

    return StreamingResponse(
        _stream_events(source, stem, suffix, engine, chosen_preset, selected, worker),
        media_type='application/x-ndjson',
        headers={'Cache-Control': 'no-store', 'X-Accel-Buffering': 'no'},
        background=BackgroundTask(finish),
    )

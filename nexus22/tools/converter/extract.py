"""Local document conversion using the Docling executable in this environment."""
import base64
import codecs
import io
import json
import logging
import os
import re
import subprocess
import sys
from dataclasses import dataclass, replace
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile

LOGGER = logging.getLogger(__name__)
ROOT = next((parent for parent in Path(__file__).resolve().parents
             if (parent / 'pyproject.toml').is_file()), Path.cwd())

PROGRESS_RUNNER = Path(__file__).with_name('progress_cli.py')
PROGRESS_MARKER = '@@nexus22-progress@@'
PROGRESS_MIN_VERSION = (2, 139, 0)
ANSI_ESCAPE = re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]')
PAGE_BAR = re.compile(r'pages?:?\s*(\d+)%\s*\|[^|\r\n]*\|\s*(\d+)\s*/\s*(\d+)', re.IGNORECASE)
PAGE_COUNT = re.compile(r'pages\s+(\d+)\s*/\s*(\d+)\s*$', re.IGNORECASE)
# Stage checkpoints are real pipeline events. Page-based formats report exact
# pages; formats without pages (DOCX) fall back to these stage milestones.
PHASE_PROGRESS = {'initialize': 0, 'build': 10, 'assemble': 60, 'enrich': 85}

class ConversionError(ValueError):
    pass

class ConversionTimeout(ConversionError):
    pass


def docling_executable():
    return Path(sys.executable).parent / ('docling.exe' if os.name == 'nt' else 'docling')


def has_docling():
    return docling_executable().is_file()


def docling_progress_supported():
    """Whether the installed Docling CLI supports ``--progress`` events."""
    for package in ('docling', 'docling-slim'):
        try:
            raw = version(package)
        except PackageNotFoundError:
            continue
        match = re.match(r'(\d+)\.(\d+)\.(\d+)', raw)
        if match and tuple(int(part) for part in match.groups()) >= PROGRESS_MIN_VERSION:
            return True
    return False


def parse_page_progress(text):
    """Return ``(percent, completed, total)`` from a Docling progress segment."""
    cleaned = ANSI_ESCAPE.sub('', text).strip()
    match = PAGE_BAR.search(cleaned) or PAGE_COUNT.search(cleaned)
    if not match:
        return None
    if match.re is PAGE_BAR:
        percent, completed, total = (int(value) for value in match.groups())
    else:
        completed, total = (int(value) for value in match.groups())
        percent = round(completed * 100 / total) if total else 0
    if total <= 0:
        return None
    return min(100, max(0, percent)), completed, total


def parse_progress_event(text):
    """Parse one Docling progress line into a structured event.

    ``progress_cli.py`` writes JSON marker lines through Docling's own
    ``ProgressPrinter``. The plain page-bar patterns remain as a fallback for
    Docling versions where the printer could not be patched.
    """
    cleaned = ANSI_ESCAPE.sub('', text).strip()
    marker = cleaned.find(PROGRESS_MARKER)
    if marker >= 0:
        try:
            event = json.loads(cleaned[marker + len(PROGRESS_MARKER):].strip())
        except ValueError:
            return None
        return event if isinstance(event, dict) and event.get('event') else None
    parsed = parse_page_progress(cleaned)
    if not parsed:
        return None
    _, completed, total = parsed
    return {'event': 'page_completed', 'completed_pages': completed,
            'total_pages': total}


def _integer(value):
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return 0


class ProgressTracker:
    """Turn Docling events into a monotonic 0-100 processing percentage.

    Pages own the 0-90 range, enrichment owns 90-99, and the result message
    completes the scale. Page-based pipelines therefore show exact page
    progress. DOCX goes through ``SimplePipeline``, which has no page events;
    for it the visible milestones are the real pipeline phases.
    """

    def __init__(self, callback):
        self.callback = callback
        self.percent = 0.0
        self.last = None

    def __call__(self, event):
        key = (event.get('event'), event.get('phase'), event.get('completed_pages'),
               event.get('total_pages'), event.get('completed_items'),
               event.get('total_items'))
        if key == self.last:
            return
        self.last = key
        kind = event.get('event')
        if kind == 'phase_started':
            phase = event.get('phase')
            self._emit(PHASE_PROGRESS.get(phase, 0), stage=phase)
        elif kind == 'page_completed':
            total = _integer(event.get('total_pages'))
            done = _integer(event.get('completed_pages'))
            if total:
                self._emit(90 * done / total, kind='pages', completed=done, total=total)
        elif kind == 'enrichment_progress':
            total = _integer(event.get('total_items'))
            done = _integer(event.get('completed_items'))
            if total:
                self._emit(90 + 9 * done / total, kind='enrichment',
                           completed=done, total=total,
                           label=event.get('label') or 'enrichment')
        elif kind == 'document_completed':
            self._emit(100)

    def _emit(self, percent, **fields):
        percent = max(self.percent, min(100.0, float(percent)))
        self.percent = percent
        self.callback(percent, **fields)


def pdf_page_count(path):
    """Best-effort page count for the initial progress event."""
    if Path(path).suffix.lower() != '.pdf':
        return None
    try:
        import pymupdf
    except ImportError:
        try:
            import fitz as pymupdf
        except ImportError:
            return None
    try:
        with pymupdf.open(path) as document:
            return document.page_count
    except Exception:
        LOGGER.debug('Unable to read PDF page count', exc_info=True)
        return None


def _pump(stream, chunks, parser=None):
    """Read one pipe incrementally without waiting for it to fill up.

    ``BufferedReader.read(n)`` may wait for ``n`` bytes on a pipe, which would
    delay progress until the conversion ends. ``read1`` returns whatever a
    single raw read produced, so tqdm redraws arrive while Docling works.
    """
    decoder = codecs.getincrementaldecoder('utf-8')('replace')
    buffer = ''
    while True:
        try:
            chunk = stream.read1(4096)
        except AttributeError:
            chunk = stream.read(4096)
        if not chunk:
            break
        text = decoder.decode(chunk)
        if not text:
            continue
        chunks.append(text)
        if parser is None:
            continue
        buffer += text
        # tqdm redraws bars with carriage returns; treat both endings as lines.
        parts = re.split(r'[\r\n]+', buffer)
        buffer = parts.pop()
        for part in parts:
            parser(part)
    tail = decoder.decode(b'', final=True)
    buffer += tail
    if parser and buffer:
        parser(buffer)


def run_docling_with_progress(cmd, env, cwd, timeout, on_event):
    """Run the Docling CLI through the progress shim and forward its events."""
    if not PROGRESS_RUNNER.is_file():
        raise OSError('Docling progress runner tidak ditemukan.')
    process = subprocess.Popen(
        [sys.executable, str(PROGRESS_RUNNER), *cmd[1:]], env=env, cwd=cwd,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    stdout, stderr = [], []

    def report(text):
        event = parse_progress_event(text)
        if event:
            on_event(event)

    readers = [Thread(target=_pump, args=(process.stdout, stdout), daemon=True),
               Thread(target=_pump, args=(process.stderr, stderr, report), daemon=True)]
    for reader in readers:
        reader.start()
    try:
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        process.kill()
        process.wait()
        for reader in readers:
            reader.join(timeout=5)
        for stream in (process.stdout, process.stderr):
            try:
                stream.close()
            except OSError:
                pass
        raise ConversionTimeout(f'Konversi melebihi {timeout} detik.') from exc
    for reader in readers:
        reader.join(timeout=30)
    process.stdout.close()
    process.stderr.close()
    captured_stderr = ''.join(stderr)
    captured_stderr = '\n'.join(line for line in captured_stderr.splitlines()
                                if PROGRESS_MARKER not in line)
    return subprocess.CompletedProcess(cmd, process.returncode,
                                       ''.join(stdout), captured_stderr)


def conversion_slots():
    """Maximum simultaneous Docling subprocesses (default 2)."""
    return positive_int('NEXUS22_CONVERTER_SLOTS', 2)


def thread_budget(cpu_threads=None):
    """Split the configured CPU threads across concurrent conversion slots.

    ``DOCLING_CPU_THREADS`` describes the total CPU budget for the converter,
    not the per-process allowance. Running two subprocesses with the full
    value oversubscribes the host and slows both conversions down.
    """
    total = positive_int('DOCLING_CPU_THREADS', 4) if cpu_threads is None else cpu_threads
    return max(1, total // conversion_slots())


def choice(key, default, allowed):
    value = os.getenv(key, default).strip().lower()
    if value not in allowed:
        raise ConversionError(f'{key} harus salah satu dari: {", ".join(allowed)}.')
    return value


def boolean(key, default):
    value = os.getenv(key, str(default)).strip().lower()
    if value in ('true', '1', 'yes', 'on'):
        return True
    if value in ('false', '0', 'no', 'off'):
        return False
    raise ConversionError(f'{key} harus true atau false.')


def positive_int(key, default):
    try:
        value = int(os.getenv(key, str(default)))
        if value > 0:
            return value
    except ValueError:
        pass
    raise ConversionError(f'{key} harus bilangan bulat positif.')


PRESETS = {
    'fast': ('Fast', 'PDF digital; ekstraksi tanpa model layout.'),
    'balanced': ('Balanced', 'OCR otomatis, tabel akurat dan hierarki judul.'),
    'scanned': ('Scanned Document', 'OCR seluruh halaman; cocok untuk dokumen pindai.'),
    'accurate': ('High Accuracy', 'OCR berbasis layout, tabel akurat dan hierarki judul.'),
    'vision': ('AI Vision', 'Vision Language Model; dapat lambat pada CPU.'),
    'custom': ('Custom / Server defaults', 'Mengikuti pengaturan manual di .env.'),
}
OUTPUT_FORMATS = {
    'md': ('Markdown', '.md'), 'json': ('JSON', '.json'),
    'yaml': ('YAML', '.yaml'), 'html': ('HTML', '.html'),
    'html_split_page': ('HTML Split Page', '.html'), 'text': ('Plain Text', '.txt'),
    'doctags': ('DocTags', '.doctags'), 'doclang': ('DocLang', '.dclg.xml'),
    'dclx': ('DocLang Archive', '.dclx'), 'chunks': ('Chunks', '.chunks.jsonl'),
    'latex': ('LaTeX', '.tex'),
}


def default_preset():
    # Existing deployments without the new setting retain their manual options.
    return choice('DOCLING_DEFAULT_PRESET', 'custom', tuple(PRESETS))


def validate_outputs(values):
    values = tuple(dict.fromkeys(values))
    if not values or any(value not in OUTPUT_FORMATS for value in values):
        raise ConversionError('Pilih minimal satu format output yang valid.')
    if 'html' in values and 'html_split_page' in values:
        raise ConversionError('HTML dan HTML Split Page tidak dapat dipilih bersamaan (nama file sama).')
    return values


def default_outputs():
    return validate_outputs(x.strip().lower() for x in os.getenv('DOCLING_DEFAULT_OUTPUTS', 'md').split(',') if x.strip())


def preset_settings(settings, preset):
    if preset not in PRESETS:
        raise ConversionError('Preset konversi tidak dikenal.')
    if preset == 'custom':
        return settings
    if preset == 'fast':
        return replace(settings, pipeline='native', ocr=False, tables=False,
                       heading_hierarchy=False, image_mode='placeholder')
    if preset == 'vision':
        return replace(settings, pipeline='vlm', ocr=False, tables=False,
                       heading_hierarchy=False, image_mode='referenced')
    return replace(settings, pipeline='standard', ocr=True, tables=True,
                   table_model='v1', table_mode='accurate', cell_matching=True,
                   full_page_ocr=preset == 'scanned', heading_hierarchy=True,
                   ocr_mode={'balanced': 'default', 'scanned': 'full_page',
                             'accurate': 'pdf_aware_layout_regions'}[preset],
                   image_mode='placeholder' if preset == 'balanced' else 'referenced')


@dataclass(frozen=True)
class ConverterSettings:
    pipeline: str
    vlm_model: str
    table_model: str
    table_mode: str
    cell_matching: bool
    tables: bool
    ocr: bool
    full_page_ocr: bool
    device: str
    threads: int
    artifacts_path: Path | None
    timeout: int
    log_level: str
    debug_errors: bool
    auto_download: bool = True
    ocr_mode: str = 'default'
    ocr_language: str = ''
    heading_hierarchy: bool = False
    image_mode: str = 'placeholder'
    chunks_type: str = 'hierarchical'
    max_output_mb: int = 50

    @classmethod
    def load(cls):
        raw = os.getenv('DOCLING_ARTIFACTS_PATH', '').strip()
        artifacts = None
        auto_download = boolean('DOCLING_AUTO_DOWNLOAD', True)
        if raw and not auto_download:
            path = Path(raw).expanduser()
            artifacts = (path if path.is_absolute() else ROOT / path).resolve()
        return cls(
            pipeline=choice('DOCLING_PIPELINE', 'standard', ('standard', 'native', 'legacy', 'vlm')),
            vlm_model=os.getenv('DOCLING_VLM_MODEL', 'granite_docling_v2_500m').strip(),
            table_model=choice('DOCLING_TABLE_MODEL', 'v1', ('v1', 'v2')),
            table_mode=choice('DOCLING_TABLE_MODE', 'accurate', ('accurate', 'fast')),
            cell_matching=boolean('DOCLING_CELL_MATCHING', True),
            tables=boolean('DOCLING_TABLE_STRUCTURE', True),
            ocr=boolean('DOCLING_OCR_ENABLED', True),
            full_page_ocr=boolean('DOCLING_FULL_PAGE_OCR', False),
            device=choice('DOCLING_DEVICE', 'cpu', ('auto', 'cpu', 'cuda', 'mps', 'xpu')),
            threads=thread_budget(),
            artifacts_path=artifacts,
            timeout=positive_int('NEXUS22_CONVERTER_TIMEOUT', 1800),
            log_level=choice('NEXUS22_CONVERTER_LOG_LEVEL', 'info', ('debug', 'info', 'warning', 'error')).upper(),
            debug_errors=boolean('NEXUS22_CONVERTER_DEBUG_ERRORS', False),
            auto_download=auto_download,
            ocr_mode=choice('DOCLING_OCR_MODE', 'default', ('default', 'full_page', 'layout_regions', 'pdf_aware_layout_regions')),
            ocr_language=os.getenv('DOCLING_OCR_LANGUAGE', '').strip(),
            heading_hierarchy=boolean('DOCLING_HEADING_HIERARCHY', False),
            image_mode=choice('DOCLING_IMAGE_EXPORT_MODE', 'placeholder', ('placeholder', 'embedded', 'referenced')),
            chunks_type=choice('DOCLING_CHUNKS_TYPE', 'hierarchical', ('hierarchical', 'hybrid')),
            max_output_mb=positive_int('NEXUS22_CONVERTER_MAX_OUTPUT_MB', 50),
        )


def build_command(executable, source, output, settings, outputs=('md',), progress=False):
    outputs = validate_outputs(outputs)
    # A batch passes several sources; Docling converts them in one run.
    sources = list(source) if isinstance(source, (list, tuple)) else [source]
    cmd = [str(executable), 'convert', *(str(path.resolve()) for path in sources),
           '--output', str(output.resolve()), '--device', settings.device,
           '--num-threads', str(settings.threads), '--no-enable-remote-services',
           '--no-allow-external-plugins', '--image-export-mode', settings.image_mode]
    if progress:
        cmd += ['--progress']
    for fmt in outputs:
        cmd += ['--to', fmt]
    if 'chunks' in outputs:
        cmd += ['--chunks-type', settings.chunks_type]
    if not settings.auto_download:
        if settings.artifacts_path is None:
            raise ConversionError('Isi DOCLING_ARTIFACTS_PATH saat DOCLING_AUTO_DOWNLOAD=false.')
        if not settings.artifacts_path.is_dir():
            raise ConversionError('DOCLING_ARTIFACTS_PATH bukan direktori model yang tersedia.')
        cmd += ['--artifacts-path', str(settings.artifacts_path)]
    # PDF-specific flags are not used for DOCX's native backend.
    if any(path.suffix.lower() == '.pdf' for path in sources):
        cmd += ['--pipeline', settings.pipeline]
        if settings.pipeline == 'vlm':
            if not settings.vlm_model:
                raise ConversionError('DOCLING_VLM_MODEL wajib diisi untuk pipeline VLM.')
            cmd += ['--vlm-model', settings.vlm_model]
        elif settings.pipeline in ('standard', 'legacy'):
            if settings.heading_hierarchy:
                cmd += ['--heading-hierarchy']
            cmd += ['--ocr' if settings.ocr else '--no-ocr', '--tables' if settings.tables else '--no-tables']
            if settings.ocr:
                cmd += ['--ocr-engine', 'rapidocr', '--ocr-option', 'backend=onnxruntime']
                cmd += ['--ocr-mode', 'full_page' if settings.full_page_ocr else settings.ocr_mode]
                if settings.ocr_language:
                    cmd += ['--ocr-lang', settings.ocr_language]
            if settings.tables:
                engine = 'docling_tableformer_v2' if settings.table_model == 'v2' else 'docling_tableformer'
                cmd += ['--table-structure-engine', engine, '--table-structure-option',
                        'do_cell_matching=' + str(settings.cell_matching).lower()]
                if settings.table_model == 'v1':
                    cmd += ['--table-mode', settings.table_mode]
    if settings.log_level == 'DEBUG':
        cmd += ['-vv']
    elif settings.log_level == 'INFO':
        cmd += ['-v']
    else:
        cmd += ['--quiet']
    return cmd


def model_environment(settings):
    """Keep cache resolution under Docling's control in automatic mode."""
    env = os.environ.copy()
    # Never let a blank or stale artifact directory leak into Docling settings.
    env.pop('DOCLING_ARTIFACTS_PATH', None)
    env['HF_HUB_OFFLINE'] = '0' if settings.auto_download else '1'
    env['TRANSFORMERS_OFFLINE'] = '0' if settings.auto_download else '1'
    # CLI runs in a temporary directory; make configured relative caches absolute.
    for key in ('HF_HOME', 'HF_HUB_CACHE', 'XDG_CACHE_HOME', 'TRANSFORMERS_CACHE'):
        raw = env.get(key, '').strip()
        if not raw:
            env.pop(key, None)
            continue
        path = Path(raw).expanduser()
        env[key] = str((path if path.is_absolute() else ROOT / path).resolve())
    return env


def _docling_environment(settings, progress):
    """Return the subprocess environment and whether progress events are used."""
    if not docling_executable().is_file():
        raise ConversionError('Docling CLI tidak ditemukan. Jalankan uv sync --extra docling.')
    env = model_environment(settings)
    LOGGER.info('Docling model mode: %s; HF_HOME=%s',
                'auto-download/cache' if settings.auto_download else 'local artifacts',
                env.get('HF_HOME', '(default cache)'))
    LOGGER.setLevel(settings.log_level)
    use_progress = progress is not None and docling_progress_supported()
    if use_progress:
        env = {**env, 'NO_COLOR': '1', 'PYTHONUNBUFFERED': '1',
               'PYTHONIOENCODING': 'utf-8'}
    return env, use_progress


def _run_docling(cmd, env, cwd, settings, on_event=None):
    LOGGER.info('Docling CLI: %s', cmd)
    try:
        if on_event:
            result = run_docling_with_progress(cmd, env, cwd, settings.timeout, on_event)
        else:
            result = subprocess.run(cmd, env=env, cwd=cwd, capture_output=True, text=True,
                                    encoding='utf-8', errors='replace', timeout=settings.timeout)
    except ConversionTimeout:
        raise
    except subprocess.TimeoutExpired as exc:
        raise ConversionTimeout(f'Konversi melebihi {settings.timeout} detik.') from exc
    except OSError as exc:
        LOGGER.exception('Unable to start Docling CLI')
        raise ConversionError('Docling CLI tidak dapat dijalankan. Periksa log server.') from exc
    if result.stderr:
        LOGGER.log(logging.WARNING if result.returncode else logging.INFO, '%s', result.stderr[-12000:])
    return result


def _failure_message(result, settings):
    diagnostic = (result.stderr + '\n' + result.stdout).strip()
    if 'artifacts not found or incomplete' in diagnostic.lower():
        message = ('Model RapidOCR belum lengkap. Periksa akses internet, cache dan log server.'
                   if settings.auto_download else
                   'Model RapidOCR belum lengkap. Periksa DOCLING_ARTIFACTS_PATH dan unduh model sesuai log server.')
    elif any(token in diagnostic.lower() for token in ('model.safetensors', 'pytorch_model.bin', 'localentrynotfounderror', 'offlinemodeisenabled')):
        message = ('Bobot model Docling tidak tersedia. Periksa akses internet dan cache model.'
                   if settings.auto_download else
                   'Bobot model Docling tidak tersedia di direktori lokal. Periksa artifacts path atau aktifkan DOCLING_AUTO_DOWNLOAD.')
    else:
        message = f'Docling CLI gagal (exit code {result.returncode}). Periksa log server.'
    if settings.debug_errors:
        message += '\n' + diagnostic[-4000:]
    return message


def convert_with_docling_cli(path, settings=None, outputs=None, progress=None, sink=None):
    # Preserve legacy callers returning a Markdown string when outputs is omitted.
    legacy = outputs is None
    outputs = validate_outputs(('md',) if legacy else outputs)
    path = Path(path).resolve()
    settings = settings or ConverterSettings.load()
    env, use_progress = _docling_environment(settings, progress)
    with TemporaryDirectory(prefix='docling-output-') as temp:
        output = Path(temp)
        cmd = build_command(docling_executable(), path, output, settings, outputs, progress=use_progress)
        result = _run_docling(cmd, env, output, settings,
                              ProgressTracker(progress) if use_progress else None)
        if result.returncode != 0:
            raise ConversionError(_failure_message(result, settings))
        if legacy:
            md = output / f'{path.stem}.md'
            if not md.is_file():
                raise ConversionError('Docling CLI tidak menghasilkan berkas Markdown.')
            return md.read_text(encoding='utf-8')
        return collect_outputs(output, path.stem, outputs, settings, sink)


def encoded_file(name, data, fmt):
    return {'filename': name, 'format': fmt,
            'base64': base64.b64encode(data).decode('ascii')}


def collect_outputs(output, stem, outputs, settings, sink=None):
    files = [p for p in output.rglob('*') if p.is_file() and not p.is_symlink()]
    if sum(p.stat().st_size for p in files) > settings.max_output_mb * 1024**2:
        raise ConversionError(f'Hasil ekspor melebihi batas {settings.max_output_mb} MiB.')
    primary = []
    for fmt in outputs:
        p = output / (stem + OUTPUT_FORMATS[fmt][1])
        if not p.is_file() or p.is_symlink():
            raise ConversionError(f'Docling tidak menghasilkan output {fmt}. Periksa log dan versi CLI.')
        primary.append((fmt, p))
    markdown = next((p.read_text(encoding='utf-8') for fmt, p in primary if fmt == 'md'), None)
    if markdown is not None and not markdown.strip():
        raise ConversionError('Tidak ada teks yang dapat diekspor ke Markdown.')
    result = {'markdown': markdown, 'notes': [], 'files': [], 'archive': None}
    if sink:
        # The caller copies the files itself (batch ZIP); skip the base64 copies.
        sink(output, files)
        return result
    # Referenced assets must be downloaded alongside their documents. Keep paths intact.
    has_assets = any(p not in [item[1] for item in primary] for p in files)
    if has_assets:
        result['notes'].append('Gambar/aset tersedia dalam ZIP. Unduh ZIP agar referensi tetap berfungsi.')
    if len(primary) > 1 or has_assets or settings.image_mode == 'referenced':
        stream = io.BytesIO()
        with ZipFile(stream, 'w', ZIP_DEFLATED) as archive:
            for p in files:
                archive.write(p, p.relative_to(output).as_posix())
        result['archive'] = encoded_file(stem + '.zip', stream.getvalue(), 'zip')
    result['files'] = [encoded_file(p.name, p.read_bytes(), fmt) for fmt, p in primary]
    return result


def check_docx(path):
    try:
        with ZipFile(path) as archive:
            if 'word/document.xml' not in archive.namelist():
                raise ConversionError('Berkas bukan dokumen DOCX yang valid.')
            if sum(item.file_size for item in archive.infolist()) > 150 * 1024**2:
                raise ConversionError('Isi DOCX setelah diekstrak melebihi 150 MB.')
    except BadZipFile as exc:
        raise ConversionError('Paket DOCX rusak atau formatnya tidak sesuai.') from exc


def convert(path, engine='auto', settings=None, *, preset=None, outputs=None, progress=None,
            sink=None):
    path = Path(path)
    suffix = path.suffix.lower()
    multi = outputs is not None or preset is not None
    if multi:
        outputs = validate_outputs(default_outputs() if outputs is None else outputs)
        settings = settings or ConverterSettings.load()
        # The processing preset is PDF-specific; DOCX uses its native backend.
        if suffix == '.pdf':
            settings = preset_settings(settings, preset or default_preset())
        elif preset is not None and preset not in PRESETS:
            raise ConversionError('Preset konversi tidak dikenal.')
    if engine not in ('auto', 'light', 'docling'):
        raise ConversionError('Engine konversi tidak dikenal.')
    if suffix not in ('.pdf', '.docx', '.txt'):
        raise ConversionError('Pilih berkas PDF, DOCX, atau TXT.')
    if suffix == '.txt':
        if engine == 'docling':
            raise ConversionError('TXT dibaca langsung. Gunakan engine auto.')
        try:
            content = path.read_text(encoding='utf-8-sig')
        except UnicodeDecodeError as exc:
            raise ConversionError('Gunakan berkas teks UTF-8.') from exc
        if '\x00' in content:
            raise ConversionError('Berkas bukan teks UTF-8 yang valid.')
        if multi:
            if any(fmt not in ('md', 'text') for fmt in outputs):
                raise ConversionError('TXT hanya mendukung Markdown dan Plain Text.')
            if not content.strip():
                raise ConversionError('Tidak ada teks yang dapat diekspor.')
            with TemporaryDirectory(prefix='text-output-') as temp:
                directory = Path(temp)
                for fmt in outputs:
                    (directory / (path.stem + OUTPUT_FORMATS[fmt][1])).write_text(content, encoding='utf-8')
                return collect_outputs(directory, path.stem, outputs,
                                       replace(settings, image_mode='placeholder'), sink)
    else:
        if engine == 'light':
            raise ConversionError('PDF dan DOCX wajib menggunakan Docling CLI.')
        if suffix == '.docx':
            check_docx(path)
        if multi:
            return convert_with_docling_cli(path, settings, outputs, progress=progress, sink=sink)
        content = convert_with_docling_cli(path, settings or ConverterSettings.load())
    if not content.strip():
        raise ConversionError('Tidak ada teks yang dapat diekspor.')
    return {'markdown': content.rstrip() + '\n', 'notes': []}


def _output_owner(name, stems):
    """Index of the document an output entry belongs to (longest matching stem)."""
    owner = None
    for index, stem in enumerate(stems):
        # Docling names outputs ``<stem>.<ext>`` and assets ``<stem>_artifacts``.
        if name.startswith(stem) and name[len(stem):][:1] in ('.', '_') and (
                owner is None or len(stem) > len(stems[owner])):
            owner = index
    return owner


def convert_many_with_docling_cli(paths, settings, outputs, sinks, progress=None):
    """Convert several documents in one Docling CLI run.

    Starting Docling and loading its models takes about 20 s, often more than a
    short document itself, so a batch pays it once instead of per document.
    Stems must be unique: Docling writes every document into one folder. Each
    converted document goes to its sink; the result is one error message per
    path, ``None`` when it succeeded. ``progress`` receives the path index first.
    """
    outputs = validate_outputs(outputs)
    paths = [Path(path).resolve() for path in paths]
    stems = [path.stem for path in paths]
    env, use_progress = _docling_environment(settings, progress)
    trackers = [ProgressTracker(lambda *args, index=index, **fields: progress(index, *args, **fields))
                for index in range(len(paths))] if use_progress else []
    statuses = {}

    def on_event(event):
        # Docling numbers documents from 1, in the order they were passed.
        index = _integer(event.get('document_index')) - 1
        if 0 <= index < len(paths):
            if event.get('event') == 'document_completed':
                statuses[index] = event.get('status')
            trackers[index](event)

    with TemporaryDirectory(prefix='docling-output-') as temp:
        output = Path(temp) / 'output'
        output.mkdir()
        # The per-document timeout applies to each document in the run.
        run_settings = replace(settings, timeout=settings.timeout * len(paths))
        cmd = build_command(docling_executable(), paths, output, settings, outputs,
                            progress=use_progress)
        result = _run_docling(cmd, env, output, run_settings, on_event if use_progress else None)
        # A failed document makes the exit code non-zero while the others still
        # convert, so judge every document by its own status and outputs.
        failure = _failure_message(result, settings) if result.returncode else None
        folders = [Path(temp) / str(index) for index in range(len(paths))]
        for folder in folders:
            folder.mkdir()
        for entry in list(output.iterdir()):
            owner = _output_owner(entry.name, stems)
            if owner is not None:
                entry.rename(folders[owner] / entry.name)
        errors = []
        for index, folder in enumerate(folders):
            if statuses.get(index) == 'failure':
                errors.append('Docling gagal mengonversi dokumen ini. Periksa log server.')
                continue
            try:
                collect_outputs(folder, stems[index], outputs, settings, sinks[index])
                errors.append(None)
            except ConversionError as exc:
                errors.append(failure if failure and not any(folder.iterdir()) else str(exc))
        return errors


def convert_batch(paths, engine='auto', *, preset=None, outputs=None, sinks, progress=None):
    """Convert a batch: TXT directly, PDF and DOCX in one Docling run per kind.

    PDF and DOCX run separately because the preset only applies to PDF, the
    same as single conversions. Returns one error message per path, ``None``
    on success; ``progress`` receives the path index first.
    """
    paths = [Path(path) for path in paths]
    outputs = validate_outputs(default_outputs() if outputs is None else outputs)
    preset = preset or default_preset()
    if preset not in PRESETS:
        raise ConversionError('Preset konversi tidak dikenal.')
    errors = [None] * len(paths)
    groups = {'.pdf': [], '.docx': []}
    for index, path in enumerate(paths):
        suffix = path.suffix.lower()
        try:
            if suffix == '.txt':
                # TXT only supports Markdown and Plain Text; keep the rest of the batch.
                text = tuple(fmt for fmt in outputs if fmt in ('md', 'text')) or ('md',)
                convert(path, engine, preset=preset, outputs=text, sink=sinks[index])
                if progress:
                    progress(index, 100)
                continue
            if suffix not in groups:
                raise ConversionError('Pilih berkas PDF, DOCX, atau TXT.')
            if engine == 'light':
                raise ConversionError('PDF dan DOCX wajib menggunakan Docling CLI.')
            if suffix == '.docx':
                check_docx(path)
            groups[suffix].append(index)
        except ConversionError as exc:
            errors[index] = str(exc)
    if not any(groups.values()):
        return errors
    settings = ConverterSettings.load()
    for suffix, indexes in groups.items():
        if not indexes:
            continue
        report = progress and (lambda local, *args, indexes=indexes, **fields:
                               progress(indexes[local], *args, **fields))
        try:
            results = convert_many_with_docling_cli(
                [paths[index] for index in indexes],
                preset_settings(settings, preset) if suffix == '.pdf' else settings,
                outputs, [sinks[index] for index in indexes], report)
        except ConversionError as exc:
            results = [str(exc)] * len(indexes)
        for index, error in zip(indexes, results):
            errors[index] = error
    return errors


def load_project_env():
    """Standalone worker compatibility; process environment takes precedence."""
    import re
    env_file = ROOT / '.env'
    if not env_file.is_file():
        return
    for raw in env_file.read_text(encoding='utf-8-sig').splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('export '):
            line = line[7:].lstrip()
        key, sep, value = line.partition('=')
        key = key.strip()
        if not sep or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', key):
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        elif ' #' in value:
            value = value.split(' #', 1)[0].rstrip()
        os.environ.setdefault(key, value)


def main(argv=None):
    """Support older Nexus22 routers invoking extract.py INPUT ENGINE OUTPUT_JSON."""
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 3:
        print('Usage: converter.py INPUT ENGINE OUTPUT_JSON', file=sys.stderr)
        return 2
    source, engine, output = argv
    destination = Path(output)
    settings = None
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    try:
        load_project_env()
        settings = ConverterSettings.load()
        logging.getLogger().setLevel(settings.log_level)
        result = convert(source, engine, settings)
        LOGGER.info('Conversion completed')
    except ConversionError as exc:
        LOGGER.error('Conversion rejected: %s', exc)
        result = {'error': str(exc)}
    except Exception as exc:
        LOGGER.exception('Conversion worker failed')
        result = {'error': (f'{type(exc).__name__}: {exc}' if settings and settings.debug_errors
                            else 'Konversi gagal. Periksa log server.')}
    try:
        staging = destination.with_name(destination.name + '.tmp')
        staging.write_text(json.dumps(result, ensure_ascii=False), encoding='utf-8')
        staging.replace(destination)
        LOGGER.info('Worker result written (success=%s)', 'error' not in result)
    except OSError:
        LOGGER.exception('Failed to write result JSON')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())

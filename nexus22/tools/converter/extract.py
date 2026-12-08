"""Local document conversion using the Docling executable in this environment."""
import logging
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

LOGGER = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[3]

class ConversionError(ValueError):
    pass

class ConversionTimeout(ConversionError):
    pass


def docling_executable():
    return Path(sys.executable).parent / ('docling.exe' if os.name == 'nt' else 'docling')


def has_docling():
    return docling_executable().is_file()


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

    @classmethod
    def load(cls):
        raw = os.getenv('DOCLING_ARTIFACTS_PATH', '').strip()
        artifacts = None
        if raw:
            path = Path(raw).expanduser()
            artifacts = (path if path.is_absolute() else ROOT / path).resolve()
        return cls(
            pipeline=choice('DOCLING_PIPELINE', 'standard', ('standard', 'vlm')),
            vlm_model=os.getenv('DOCLING_VLM_MODEL', 'granite_docling_v2_500m').strip(),
            table_model=choice('DOCLING_TABLE_MODEL', 'v1', ('v1', 'v2')),
            table_mode=choice('DOCLING_TABLE_MODE', 'accurate', ('accurate', 'fast')),
            cell_matching=boolean('DOCLING_CELL_MATCHING', True),
            tables=boolean('DOCLING_TABLE_STRUCTURE', True),
            ocr=boolean('DOCLING_OCR_ENABLED', True),
            full_page_ocr=boolean('DOCLING_FULL_PAGE_OCR', False),
            device=choice('DOCLING_DEVICE', 'cpu', ('auto', 'cpu', 'cuda', 'mps', 'xpu')),
            threads=positive_int('DOCLING_CPU_THREADS', 4),
            artifacts_path=artifacts,
            timeout=positive_int('NEXUS22_CONVERTER_TIMEOUT', 1800),
            log_level=choice('NEXUS22_CONVERTER_LOG_LEVEL', 'info', ('debug', 'info', 'warning', 'error')).upper(),
            debug_errors=boolean('NEXUS22_CONVERTER_DEBUG_ERRORS', False),
        )


def build_command(executable, source, output, settings):
    cmd = [str(executable), 'convert', str(source.resolve()), '--to', 'md',
           '--output', str(output.resolve()), '--device', settings.device,
           '--num-threads', str(settings.threads), '--no-enable-remote-services',
           '--no-allow-external-plugins']
    if settings.artifacts_path is not None:
        if not settings.artifacts_path.is_dir():
            raise ConversionError('DOCLING_ARTIFACTS_PATH bukan direktori model yang tersedia.')
        cmd += ['--artifacts-path', str(settings.artifacts_path)]
    # PDF-specific flags are not used for DOCX's native backend.
    if source.suffix.lower() == '.pdf':
        cmd += ['--pipeline', settings.pipeline]
        if settings.pipeline == 'vlm':
            if not settings.vlm_model:
                raise ConversionError('DOCLING_VLM_MODEL wajib diisi untuk pipeline VLM.')
            cmd += ['--vlm-model', settings.vlm_model]
        else:
            cmd += ['--ocr' if settings.ocr else '--no-ocr', '--tables' if settings.tables else '--no-tables']
            if settings.ocr:
                cmd += ['--ocr-engine', 'rapidocr', '--ocr-option', 'backend=onnxruntime']
                if settings.full_page_ocr:
                    cmd += ['--ocr-mode', 'full_page']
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


def convert_with_docling_cli(path, settings):
    executable = docling_executable()
    if not executable.is_file():
        raise ConversionError('Docling CLI tidak ditemukan. Jalankan uv sync --extra docling.')
    env = os.environ.copy()
    # Nexus22 handles this variable itself. Never forward a blank value as Path('.').
    env.pop('DOCLING_ARTIFACTS_PATH', None)
    LOGGER.setLevel(settings.log_level)
    with TemporaryDirectory(prefix='docling-output-') as temp:
        output = Path(temp)
        cmd = build_command(executable, path, output, settings)
        LOGGER.info('Docling CLI: %s', cmd)
        try:
            result = subprocess.run(cmd, env=env, capture_output=True, text=True,
                                    encoding='utf-8', errors='replace', timeout=settings.timeout)
        except subprocess.TimeoutExpired as exc:
            raise ConversionTimeout(f'Konversi melebihi {settings.timeout} detik.') from exc
        except OSError as exc:
            LOGGER.exception('Unable to start Docling CLI')
            raise ConversionError('Docling CLI tidak dapat dijalankan. Periksa log server.') from exc
        if result.stderr:
            LOGGER.log(logging.WARNING if result.returncode else logging.INFO, '%s', result.stderr[-12000:])
        if result.returncode != 0:
            diagnostic = (result.stderr + '\n' + result.stdout).strip()
            if 'artifacts not found or incomplete' in diagnostic.lower():
                message = 'Model RapidOCR belum lengkap. Periksa DOCLING_ARTIFACTS_PATH dan unduh model sesuai log server.'
            else:
                message = f'Docling CLI gagal (exit code {result.returncode}). Periksa log server.'
            if settings.debug_errors:
                message += '\n' + diagnostic[-4000:]
            raise ConversionError(message)
        md = output / f'{path.stem}.md'
        if not md.is_file():
            raise ConversionError('Docling CLI tidak menghasilkan berkas Markdown.')
        return md.read_text(encoding='utf-8')


def check_docx(path):
    try:
        with ZipFile(path) as archive:
            if 'word/document.xml' not in archive.namelist():
                raise ConversionError('Berkas bukan dokumen DOCX yang valid.')
            if sum(item.file_size for item in archive.infolist()) > 150 * 1024**2:
                raise ConversionError('Isi DOCX setelah diekstrak melebihi 150 MB.')
    except BadZipFile as exc:
        raise ConversionError('Paket DOCX rusak atau formatnya tidak sesuai.') from exc


def convert(path, engine='auto', settings=None):
    path = Path(path)
    suffix = path.suffix.lower()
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
    else:
        if engine == 'light':
            raise ConversionError('PDF dan DOCX wajib menggunakan Docling CLI.')
        if suffix == '.docx':
            check_docx(path)
        content = convert_with_docling_cli(path, settings or ConverterSettings.load())
    if not content.strip():
        raise ConversionError('Tidak ada teks yang dapat diekspor.')
    return {'markdown': content.rstrip() + '\n', 'notes': []}

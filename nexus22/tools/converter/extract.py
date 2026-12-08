"""Convert local documents. The web handler runs this module in a separate process."""
import json
import logging
import os
import re
import shlex
import sys
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path
from zipfile import BadZipFile, ZipFile
import subprocess
from tempfile import TemporaryDirectory


def docling_executable():
    return Path(sys.executable).parent / (
        "docling.exe" if sys.platform == "win32"
        else "docling"
    )


def docling_command(path, output_dir, settings):
    command = [str(docling_executable()), str(path.resolve()), "--to", "md",
               "--output", str(output_dir), "--device", settings.device,
               "--num-threads", str(settings.cpu_threads)]
    # PDF pipelines do not configure Docling's DOCX backend.
    if path.suffix.lower() == ".pdf":
        command += ["--pipeline", settings.pipeline]
        if settings.pipeline == "vlm":
            command += ["--vlm-model", settings.vlm_model]
        else:
            command += ["--ocr" if settings.ocr_enabled else "--no-ocr",
                        "--tables" if settings.table_structure else "--no-tables"]
            if settings.ocr_enabled:
                command += ["--ocr-engine", "rapidocr", "--ocr-mode",
                            "full_page" if settings.full_page_ocr else "default"]
            if settings.table_structure:
                model = "docling_tableformer" + ("_v2" if settings.table_model == "v2" else "")
                command += ["--table-structure-engine", model,
                            "--table-structure-option", f"do_cell_matching={str(settings.cell_matching).lower()}"]
                if settings.table_model == "v1":
                    command += ["--table-mode", settings.table_mode]
    if settings.artifacts_path is not None:
        command += ["--artifacts-path", str(settings.artifacts_path)]
    return command


def convert_with_docling_cli(path: Path, settings=None):
    settings = settings or ConverterSettings.load()
    path = path.resolve()
    if not docling_executable().is_file():
        raise ConversionError(
            "Docling CLI tidak ditemukan pada environment Nexus22."
        )

    with TemporaryDirectory(prefix="docling-output-") as temp:
        output_dir = Path(temp)

        command = docling_command(path, output_dir, settings)

        LOGGER.info("Running Docling CLI: %s", command)

        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

        if process.returncode != 0:
            # CLI errors may be written to either stream. Keep the actual
            # diagnostic on the server, even when INFO logging is disabled.
            LOGGER.error("Docling CLI failed (exit=%s). Command: %s\nSTDOUT:\n%s\nSTDERR:\n%s",
                         process.returncode, command, process.stdout, process.stderr)
            raise ConversionError(
                f"Docling CLI gagal (exit={process.returncode}). "
                "Detail penyebab tersedia pada log ERROR server bertanda 'Docling CLI failed'."
            )
        if process.stderr:
            LOGGER.info(process.stderr)

        output_file = output_dir / f"{path.stem}.md"

        if not output_file.is_file():
            raise ConversionError(
                "Docling CLI tidak menghasilkan Markdown."
            )

        return output_file.read_text(encoding="utf-8")


class ConversionError(ValueError):
    pass


def table_markdown(rows):
    width = max((len(row) for row in rows), default=0)
    if not width:
        return ""

    def format_row(row):
        cells = [" ".join((cell or "").split()).replace("\\", "\\\\").replace("|", r"\|") for cell in row]
        cells.extend([""] * (width - len(cells)))
        return "| " + " | ".join(cells) + " |"

    return "\n".join([format_row(rows[0]), format_row(["---"] * width),
                      *(format_row(row) for row in rows[1:])])


def extract_docx(path):
    from docx import Document
    from docx.table import Table

    blocks = []
    for item in Document(path).iter_inner_content():
        if isinstance(item, Table):
            rows = [[cell.text for cell in row.cells] for row in item.rows]
            blocks.append(table_markdown(rows))
            continue
        value = item.text.strip()
        if not value:
            continue
        style = item.style.name if item.style else ""
        heading = re.fullmatch(r"Heading ([1-9])", style)
        if heading:
            value = "#" * min(int(heading[1]), 6) + " " + value
        elif style == "Title":
            value = "# " + value
        elif style.startswith("List Bullet"):
            value = "- " + value
        elif style.startswith("List Number"):
            value = "1. " + value
        blocks.append(value)
    return "\n\n".join(blocks), []


OCR_SETUP = (
    "RapidOCR atau ONNX Runtime gagal dimuat. Dari folder Nexus22, jalankan "
    "uv sync --extra docling, lalu mulai ulang dengan uv run --extra docling python -m nexus22."
)


def load_rapidocr():
    try:
        import_module("onnxruntime")
        return import_module("rapidocr").RapidOCR
    except (ImportError, OSError) as exc:
        raise ConversionError(OCR_SETUP) from exc


# Configuration: process environment overrides the project's .env file.
# No additional dependency is required to read these simple KEY=VALUE settings.
LOGGER = logging.getLogger("nexus22.converter")
DEFAULTS = {
    "DOCLING_TABLE_MODEL": "v1",
    "DOCLING_TABLE_MODE": "accurate",
    "DOCLING_CELL_MATCHING": "false",
    "DOCLING_TABLE_STRUCTURE": "true",
    "DOCLING_OCR_ENABLED": "true",
    "DOCLING_FULL_PAGE_OCR": "false",
    "DOCLING_DEVICE": "cpu",
    "DOCLING_CPU_THREADS": "4",
    "DOCLING_ARTIFACTS_PATH": "",
    "NEXUS22_ALLOW_LIGHT": "false",
    "NEXUS22_CONVERTER_LOG_LEVEL": "INFO",
    "NEXUS22_CONVERTER_DEBUG_ERRORS": "false",
    "DOCLING_PIPELINE": "standard",
    "DOCLING_VLM_MODEL": "granite_docling_v2_500m",
    "DOCLING_VLM_DETAIL": "auto",
    "NEXUS22_CONVERTER_TIMEOUT": "1800",
}


def project_root():
    module = Path(__file__).resolve()
    if len(module.parents) > 3 and module.parents[2].name == "nexus22":
        return module.parents[3]
    return Path.cwd()


def read_config(root):
    values = dict(DEFAULTS)
    env_file = root / ".env"
    if env_file.is_file():
        for number, raw in enumerate(env_file.read_text(encoding="utf-8-sig").splitlines(), 1):
            line = raw.strip()
            if line.startswith("export "):
                line = line[7:].lstrip()
            key, sep, value = line.partition("=")
            key = key.strip()
            if not sep or key not in DEFAULTS:
                continue
            try:
                values[key] = " ".join(shlex.split(value, comments=True, posix=True))
            except ValueError as exc:
                raise ConversionError(f"Konfigurasi {key} tidak valid pada .env baris {number}.") from exc
    for key in DEFAULTS:
        if key in os.environ:
            values[key] = os.environ[key]
    return values


def get_bool(values, key):
    value = values[key].strip().lower()
    if value in {"true", "1", "yes", "on"}:
        return True
    if value in {"false", "0", "no", "off"}:
        return False
    raise ConversionError(f"{key} harus true atau false.")


def get_choice(values, key, choices):
    value = values[key].strip().lower()
    if value not in choices:
        raise ConversionError(f"{key} harus salah satu dari: {', '.join(choices)}.")
    return value


@dataclass(frozen=True)
class ConverterSettings:
    table_model: str
    table_mode: str
    cell_matching: bool
    table_structure: bool
    ocr_enabled: bool
    full_page_ocr: bool
    device: str
    cpu_threads: int
    artifacts_path: Path | None
    allow_light: bool
    log_level: str
    debug_errors: bool
    pipeline: str = "standard"
    vlm_model: str = "granite_docling_v2_500m"
    vlm_detail: str = "auto"
    timeout: int = 1800

    @classmethod
    def load(cls, root=None, values=None):
        root = Path(root) if root is not None else project_root()
        v = read_config(root) if values is None else values
        try:
            threads = int(v["DOCLING_CPU_THREADS"])
            if threads < 1:
                raise ValueError
        except ValueError as exc:
            raise ConversionError("DOCLING_CPU_THREADS harus bilangan bulat positif.") from exc
        try:
            timeout = int(v["NEXUS22_CONVERTER_TIMEOUT"])
            if not 30 <= timeout <= 7200:
                raise ValueError
        except ValueError as exc:
            raise ConversionError("NEXUS22_CONVERTER_TIMEOUT harus 30–7200 detik.") from exc
        raw_path = v["DOCLING_ARTIFACTS_PATH"].strip()
        artifacts = None
        if raw_path:
            artifacts = Path(raw_path).expanduser()
            if not artifacts.is_absolute():
                artifacts = root / artifacts
            artifacts = artifacts.resolve()
        return cls(
            table_model=get_choice(v, "DOCLING_TABLE_MODEL", ("v1", "v2")),
            table_mode=get_choice(v, "DOCLING_TABLE_MODE", ("accurate", "fast")),
            cell_matching=get_bool(v, "DOCLING_CELL_MATCHING"),
            table_structure=get_bool(v, "DOCLING_TABLE_STRUCTURE"),
            ocr_enabled=get_bool(v, "DOCLING_OCR_ENABLED"),
            full_page_ocr=get_bool(v, "DOCLING_FULL_PAGE_OCR"),
            device=get_choice(v, "DOCLING_DEVICE", ("cpu", "auto", "cuda", "mps")),
            cpu_threads=threads,
            artifacts_path=artifacts,
            allow_light=get_bool(v, "NEXUS22_ALLOW_LIGHT"),
            log_level=get_choice(v, "NEXUS22_CONVERTER_LOG_LEVEL", ("debug", "info", "warning", "error")).upper(),
            debug_errors=get_bool(v, "NEXUS22_CONVERTER_DEBUG_ERRORS"),
            pipeline=get_choice(
                v,
                "DOCLING_PIPELINE",
                ("standard", "vlm"),
            ),
            vlm_model=v["DOCLING_VLM_MODEL"].strip(),
            vlm_detail=get_choice(
                v,
                "DOCLING_VLM_DETAIL",
                ("coarse", "fine", "auto"),
            ),
            timeout=timeout,
        )


def create_vlm_converter(settings):
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.accelerator_options import (
        AcceleratorDevice,
        AcceleratorOptions,
    )
    from docling.datamodel.pipeline_options import (
        VlmConvertOptions,
        VlmPipelineOptions,
    )
    from docling.datamodel.vlm_engine_options import (
        TransformersVlmEngineOptions,
    )
    from docling.document_converter import (
        DocumentConverter,
        PdfFormatOption,
    )
    from docling.pipeline.vlm_pipeline import VlmPipeline

    # Load model berdasarkan preset
    vlm_options = VlmConvertOptions.from_preset(
        settings.vlm_model,
        engine_options=TransformersVlmEngineOptions(),
    )

    # Konfigurasi detail visual Granite Docling v2 500M
    if settings.vlm_model == "granite_docling_v2_500m":
        fine_route = {
            "coarse": False,
            "fine": True,
            "auto": "auto",
        }[settings.vlm_detail]

        vlm_options.model_spec.extra_generation_config.setdefault(
            "extra_processor_kwargs", {}
        )["fine_route"] = fine_route

    # Konfigurasi perangkat pemrosesan
    options = VlmPipelineOptions(
        vlm_options=vlm_options,
        accelerator_options=AcceleratorOptions(
            device=AcceleratorDevice(settings.device),
            num_threads=settings.cpu_threads,
        ),
        enable_remote_services=False,
    )

    # Direktori model lokal (opsional)
    if settings.artifacts_path is not None:
        if not settings.artifacts_path.is_dir():
            raise ConversionError(
                "DOCLING_ARTIFACTS_PATH tidak valid."
            )

        options.artifacts_path = settings.artifacts_path

    LOGGER.info(
        "Docling VLM: model=%s device=%s threads=%s detail=%s",
        settings.vlm_model,
        settings.device,
        settings.cpu_threads,
        settings.vlm_detail,
    )

    return DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(
                pipeline_cls=VlmPipeline,
                pipeline_options=options,
            )
        }
    )

def docling_converter(path, settings=None):
    from docling.document_converter import DocumentConverter, PdfFormatOption

    settings = settings or ConverterSettings.load()
    if path.suffix.lower() != ".pdf":
        return DocumentConverter()

    # Gunakan VLM jika diaktifkan melalui .env
    if settings.pipeline == "vlm":
        return create_vlm_converter(settings)

    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
    from docling.datamodel.pipeline_options import (
        PdfPipelineOptions, RapidOcrOptions, TableFormerMode,
    )

    options = PdfPipelineOptions()
    options.accelerator_options = AcceleratorOptions(
        device=AcceleratorDevice(settings.device),
        num_threads=settings.cpu_threads,
    )
    options.do_ocr = settings.ocr_enabled
    options.do_table_structure = settings.table_structure
    options.do_code_enrichment = False
    options.do_formula_enrichment = False
    if settings.artifacts_path is not None:
        if not settings.artifacts_path.is_dir():
            raise ConversionError("DOCLING_ARTIFACTS_PATH tidak mengarah ke direktori model yang tersedia.")
        options.artifacts_path = settings.artifacts_path

    if settings.ocr_enabled:
        load_rapidocr()
        options.ocr_options = RapidOcrOptions(
            backend="onnxruntime",
            force_full_page_ocr=settings.full_page_ocr,
        )

    if settings.table_structure:
        if settings.table_model == "v2":
            try:
                from docling.datamodel.pipeline_options import TableStructureV2Options
            except ImportError as exc:
                raise ConversionError(
                    "Versi Docling ini belum menyediakan TableFormer V2. "
                    "Gunakan DOCLING_TABLE_MODEL=v1 atau perbarui Docling secara terencana."
                ) from exc
            options.table_structure_options = TableStructureV2Options(
                do_cell_matching=settings.cell_matching,
            )
        else:
            options.table_structure_options.mode = TableFormerMode(settings.table_mode)
            options.table_structure_options.do_cell_matching = settings.cell_matching

    LOGGER.info(
        "Docling PDF: device=%s threads=%s OCR=%s full_page=%s table=%s model=%s mode=%s matching=%s",
        settings.device, settings.cpu_threads, settings.ocr_enabled,
        settings.full_page_ocr, settings.table_structure, settings.table_model,
        settings.table_mode if settings.table_model == "v1" else "n/a",
        settings.cell_matching,
    )
    return DocumentConverter(format_options={
        InputFormat.PDF: PdfFormatOption(pipeline_options=options)
    })


def extract_pdf(path):
    import pymupdf

    pages = []
    empty = []
    recognized = []
    reader = None
    ocr_available = True
    with pymupdf.open(path) as document:
        if document.needs_pass:
            raise ConversionError("PDF dilindungi kata sandi. Unggah salinan yang dapat dibuka.")
        for number, page in enumerate(document, 1):
            tables = page.find_tables().tables
            boxes = [pymupdf.Rect(t.bbox) for t in tables]
            items = [(t.bbox[1], t.bbox[0], table_markdown(t.extract())) for t in tables]
            for block in page.get_text("dict", flags=pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES)["blocks"]:
                if block["type"] != 0:
                    continue
                group = []
                for line in block["lines"]:
                    rect = pymupdf.Rect(line["bbox"])
                    center = (rect.tl + rect.br) / 2
                    if any(center in box for box in boxes):
                        continue
                    group.append("".join(span["text"] for span in line["spans"]).strip())
                value = " ".join(part for part in group if part)
                if value:
                    items.append((block["bbox"][1], block["bbox"][0], value))
            text = "\n\n".join(value for _, _, value in sorted(items) if value)
            if not text.strip() and ocr_available:
                if reader is None:
                    try:
                        factory = load_rapidocr()
                    except ConversionError:
                        ocr_available = False
                    else:
                        reader = factory()
                if reader is not None:
                    scale = min(3.0, 3000 / max(page.rect.width, page.rect.height, 1))
                    image = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), colorspace=pymupdf.csRGB)
                    result = reader(image.tobytes("png"))
                    text = "\n".join(result.txts or ()).strip()
                    if text:
                        recognized.append(str(number))
            if not text.strip():
                empty.append(str(number))
            pages.append(text)
    notes = ["Teks tidak terbaca pada halaman " + ", ".join(empty) + ". Coba Docling dengan OCR."] if empty else []
    if recognized:
        notes.append("OCR mode ringan membaca halaman " + ", ".join(recognized) +
                     ". Periksa urutan teks dan susunan tabel pada halaman tersebut.")
    if empty and not ocr_available:
        if not any(page.strip() for page in pages):
            raise ConversionError(OCR_SETUP)
        notes.append(OCR_SETUP)
    return "\n\n".join(pages), notes


def check_docx(path):
    try:
        with ZipFile(path) as archive:
            if "word/document.xml" not in archive.namelist():
                raise ConversionError("Berkas bukan dokumen DOCX yang valid.")
            if sum(item.file_size for item in archive.infolist()) > 150 * 1024**2:
                raise ConversionError("Isi DOCX setelah diekstrak melebihi 150 MB.")
    except BadZipFile as exc:
        raise ConversionError("Paket DOCX rusak atau formatnya tidak sesuai.") from exc


def convert(path, engine, settings=None):
    settings = settings or ConverterSettings.load()
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix not in {".pdf", ".docx", ".txt"}:
        raise ConversionError("Pilih berkas PDF, DOCX, atau TXT.")
    if engine not in {"auto", "light", "docling"}:
        raise ConversionError("Engine konversi tidak dikenal.")
    if engine == "auto":
        engine = "light" if suffix == ".txt" else "docling"
    if suffix in {".pdf", ".docx"} and engine == "light" and not settings.allow_light:
        raise ConversionError("PDF dan DOCX wajib menggunakan Docling. Pilih engine Docling.")
    if suffix == ".txt" and engine == "docling":
        raise ConversionError("TXT dapat dibaca langsung tanpa Docling. Pilih engine auto atau light.")
    if suffix == ".docx":
        check_docx(path)
    if engine == "docling":
        content = convert_with_docling_cli(path, settings)
        notes = []
        if suffix == ".docx":
            notes.append("DOCX menggunakan pembaca dokumen Docling; opsi pipeline PDF, OCR, dan tabel PDF tidak diterapkan.")
        elif settings.pipeline == "vlm":
            notes.append("Pipeline VLM memakai preset model; pengaturan OCR dan tabel standard tidak diterapkan.")
            if settings.vlm_detail != "auto":
                notes.append("DOCLING_VLM_DETAIL tidak tersedia pada Docling CLI dan tidak diterapkan.")
    elif suffix == ".pdf":
        content, notes = extract_pdf(path)
    elif suffix == ".docx":
        content, notes = extract_docx(path)
    else:
        try:
            content = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ConversionError("Gunakan berkas teks berpengodean UTF-8.") from exc
        if "\x00" in content:
            raise ConversionError("Berkas bukan teks UTF-8 yang valid.")
        notes = []
    if not content.strip():
        raise ConversionError("Tidak ada teks yang dapat diekspor. Untuk PDF pindai, gunakan Docling dengan model OCR.")
    return {"markdown": content.rstrip() + "\n", "notes": notes}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 3:
        print("Usage: extract.py INPUT ENGINE OUTPUT_JSON", file=sys.stderr)
        return 2
    source, engine, output = argv
    destination = Path(output)
    settings = None
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        settings = ConverterSettings.load()
        logging.getLogger().setLevel(settings.log_level)
        LOGGER.info("Worker started: engine=%s suffix=%s", engine, Path(source).suffix)
        result = convert(Path(source), engine, settings)
        LOGGER.info("Conversion completed")
    except ConversionError as exc:
        LOGGER.exception("Conversion rejected")
        result = {"error": str(exc)}
    except (Exception, SystemExit) as exc:
        LOGGER.exception("Conversion worker failed")
        if settings is not None and settings.debug_errors:
            result = {"error": f"{type(exc).__name__}: {exc}"}
        else:
            result = {"error": "Konversi gagal. Periksa log server untuk mengetahui penyebabnya."}
    try:
        # Publish only complete JSON; the parent process still uses the same protocol.
        staging = destination.with_name(destination.name + ".tmp")
        staging.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        staging.replace(destination)
        LOGGER.info("Worker result written")
    except Exception:
        LOGGER.exception("Failed to write result JSON")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Convert local documents. The web handler runs this module in a separate process."""
import json
import re
import sys
from importlib import import_module
from pathlib import Path
from zipfile import BadZipFile, ZipFile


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


def docling_converter(path):
    from docling.document_converter import DocumentConverter, PdfFormatOption

    if path.suffix != ".pdf":
        return DocumentConverter()
    load_rapidocr()
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions, RapidOcrOptions

    options = PdfPipelineOptions(do_ocr=True, ocr_options=RapidOcrOptions(backend="onnxruntime"))
    return DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)})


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


def convert(path, engine):
    if path.suffix == ".docx":
        check_docx(path)
    if engine == "docling":
        try:
            converter = docling_converter(path)
        except ImportError as exc:
            raise ConversionError("Docling gagal dimuat. Periksa instalasi ekstra docling dan pastikan proyek tidak memiliki file docling.py.") from exc
        result = converter.convert(path)
        state = result.status.value
        if state not in {"success", "partial_success"}:
            raise ConversionError("Docling gagal membaca dokumen.")
        content = result.document.export_to_markdown()
        notes = ["Docling hanya berhasil memproses sebagian dokumen. Periksa hasilnya."] if state == "partial_success" else []
    elif path.suffix == ".pdf":
        content, notes = extract_pdf(path)
    elif path.suffix == ".docx":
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


if __name__ == "__main__":
    source, engine, output = sys.argv[1:]
    try:
        result = convert(Path(source), engine)
    except ConversionError as exc:
        result = {"error": str(exc)}
    except Exception:
        result = {"error": "Konversi gagal. Periksa integritas berkas dan ketersediaan model jika menggunakan Docling."}
    Path(output).write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")

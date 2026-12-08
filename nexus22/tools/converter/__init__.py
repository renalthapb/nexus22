import json
import subprocess
import sys
import os
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore
from typing import Literal

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from ...core import Tool, page

router = APIRouter()
web = Path(__file__).parent / "web"
tool = Tool("markdown", "Konverter Markdown",
            "Ubah PDF, DOCX, atau TXT menjadi Markdown yang bisa disunting.",
            router, web, "markdown", 20)
limit = 20 * 1024**2
slots = BoundedSemaphore(2)


@router.get("/")
def editor():
    return page(tool.title, (web / "editor.html").read_text(encoding="utf-8"),
                "/alat/markdown/assets/editor.js")


def has_docling():
    spec = find_spec("docling")
    return bool(spec and spec.submodule_search_locations)


@router.get("/config")
def config():
    return {"docling": has_docling()}


@router.post("/convert")
def convert(file: UploadFile = File(...), engine: Literal["auto", "light", "docling"] = Form("auto")):
    name = Path((file.filename or "").replace("\\", "/")).name
    suffix = Path(name).suffix.lower()
    if suffix not in {".pdf", ".docx", ".txt"}:
        raise HTTPException(415, "Pilih berkas PDF, DOCX, atau TXT.")
    if file.size and file.size > limit:
        raise HTTPException(413, "Ukuran maksimum 20 MB.")
    if engine == "auto":
        engine = "docling" if suffix != ".txt" and has_docling() else "light"
    if engine == "docling" and (suffix == ".txt" or not has_docling()):
        raise HTTPException(422, "Docling memerlukan instalasi tambahan dan berkas PDF atau DOCX.")
    if not slots.acquire(blocking=False):
        raise HTTPException(429, "Dua konversi sedang berjalan. Coba lagi setelah salah satunya selesai.")
    try:
        with TemporaryDirectory(prefix="nexus22-") as temp:
            root = Path(temp)
            source = root / ("input" + suffix)
            output = root / "result.json"
            with source.open("wb") as handle:
                total = 0
                while chunk := file.file.read(1024 * 1024):
                    total += len(chunk)
                    if total > limit:
                        raise HTTPException(413, "Ukuran maksimum 20 MB.")
                    handle.write(chunk)
            if not total:
                raise HTTPException(422, "Berkas kosong.")
            try:
                process = subprocess.run(
                    [
                        sys.executable,
                        str(Path(__file__).with_name("extract.py")),
                        str(source),
                        engine,
                        str(output),
                    ],
                    capture_output=True,
                    text=True,
                    check=True,
                    timeout=int(
                        os.getenv("NEXUS22_CONVERTER_TIMEOUT", "1800")
                    ),
                )

                print("=== CONVERTER DEBUG ===")
                print("Engine:", engine)
                print("Return Code:", process.returncode)
                print("STDOUT:", process.stdout)
                print("STDERR:", process.stderr)
                print("Output Path:", output)
                print("Output Exists:", output.exists())
                print("Directory Contents:", list(root.iterdir()))

            except subprocess.TimeoutExpired as exc:
                raise HTTPException(
                    504,
                    "Konversi melebihi 10 menit."
                ) from exc

            except subprocess.CalledProcessError as exc:
                print("Return Code:", exc.returncode)
                print("STDOUT:", exc.stdout)
                print("STDERR:", exc.stderr)

                raise HTTPException(
                    500,
                    "Proses konversi gagal. Periksa log server."
                ) from exc

            if not output.is_file():
                raise HTTPException(
                    500,
                    "Subprocess selesai tetapi tidak menghasilkan result.json."
                )

            result = json.loads(
                output.read_text(encoding="utf-8")
            )

            if "error" in result:
                raise HTTPException(422, result["error"])
#            try:
#                subprocess.run([sys.executable, str(Path(__file__).with_name("extract.py")),
#                                str(source), engine, str(output)], check=True, timeout=600)
#            except subprocess.TimeoutExpired as exc:
#                raise HTTPException(504, "Konversi melebihi 10 menit. Coba dokumen yang lebih kecil.") from exc
#            except subprocess.CalledProcessError as exc:
#                raise HTTPException(422, "Proses konversi terhenti. Periksa berkas dan memori yang tersedia.") from exc
#            result = json.loads(output.read_text(encoding="utf-8"))
#            if "error" in result:
#                raise HTTPException(422, result["error"])
            return {**result, "filename": Path(name).stem + ".md",
                    "engine": "Docling" if engine == "docling" else "Mode ringan"}
    finally:
        slots.release()

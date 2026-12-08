import json
import logging
import os
import sqlite3
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore
from typing import Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile

from ...core import Tool, page
from .extract import ConversionError, docling_executable
from .process import run_worker
from .settings import SettingsStore

router = APIRouter()
web = Path(__file__).parent / "web"
tool = Tool("markdown", "Konverter Markdown",
            "Ubah PDF, DOCX, atau TXT menjadi Markdown yang bisa disunting.",
            router, web, "markdown", 20)
limit = 20 * 1024**2
slots = BoundedSemaphore(2)
logger = logging.getLogger("nexus22.converter")


@router.get("/")
def editor():
    return page(tool.title, (web / "editor.html").read_text(encoding="utf-8"),
                "/alat/markdown/assets/editor.js")


def has_docling():
    return docling_executable().is_file()


def settings_response(action):
    try:
        return {"docling": has_docling(), **action()}
    except ConversionError as exc:
        raise HTTPException(422, str(exc)) from exc
    except (OSError, sqlite3.Error, json.JSONDecodeError) as exc:
        logger.exception("Cannot access converter settings")
        raise HTTPException(503, "Pengaturan konverter tidak dapat dibaca atau disimpan. Periksa log server.") from exc


@router.get("/config")
def config():
    return settings_response(SettingsStore().get)


async def settings_body(request):
    # The custom header cannot be sent by a cross-origin HTML form. No CORS is
    # enabled here; Origin/Referer checks also reject cross-origin script calls.
    if request.headers.get("X-Nexus22-Settings") != "1":
        raise HTTPException(403, "Simpan pengaturan melalui halaman Nexus22.")
    if request.headers.get("sec-fetch-site") == "cross-site":
        raise HTTPException(403, "Permintaan lintas situs ditolak.")
    origin = request.headers.get("origin") or request.headers.get("referer")
    if origin:
        parsed = urlsplit(origin)
        if (parsed.scheme, parsed.netloc) != (request.url.scheme, request.url.netloc):
            raise HTTPException(403, "Permintaan lintas situs ditolak.")
    if request.headers.get("content-type", "").split(";", 1)[0].strip() != "application/json":
        raise HTTPException(415, "Gunakan JSON untuk pengaturan.")
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > 8192:
            raise HTTPException(413, "Pengaturan melebihi batas ukuran.")
    try:
        data = json.loads(body)
    except (ValueError, UnicodeDecodeError) as exc:
        raise HTTPException(422, "JSON pengaturan tidak valid.") from exc
    if not isinstance(data, dict):
        raise HTTPException(422, "Pengaturan harus berupa objek JSON.")
    return data


@router.post("/settings")
async def save_settings(request: Request):
    values = await settings_body(request)
    return settings_response(lambda: SettingsStore().save(values))


@router.post("/settings/reset")
async def reset_settings(request: Request):
    if await settings_body(request):
        raise HTTPException(422, "Reset tidak menerima parameter.")
    return settings_response(SettingsStore().reset)


@router.post("/convert")
def convert(file: UploadFile = File(...), engine: Literal["auto", "light", "docling"] = Form("auto")):
    name = Path((file.filename or "").replace("\\", "/")).name
    suffix = Path(name).suffix.lower()
    if suffix not in {".pdf", ".docx", ".txt"}:
        raise HTTPException(415, "Pilih berkas PDF, DOCX, atau TXT.")
    if file.size and file.size > limit:
        raise HTTPException(413, "Ukuran maksimum 20 MB.")
    try:
        settings, values = SettingsStore().snapshot()
    except (ConversionError, OSError, sqlite3.Error, json.JSONDecodeError) as exc:
        logger.exception("Cannot load converter settings")
        raise HTTPException(503, "Konfigurasi konverter tidak valid. Periksa pengaturan atau log server.") from exc
    if engine == "auto":
        engine = "light" if suffix == ".txt" else "docling"
        if engine == "docling" and not has_docling() and settings.allow_light:
            engine = "light"
    if engine == "docling" and (suffix == ".txt" or not has_docling()):
        raise HTTPException(422, "Docling CLI memerlukan instalasi tambahan dan berkas PDF atau DOCX.")
    if engine == "light" and suffix != ".txt" and not settings.allow_light:
        raise HTTPException(422, "Mode ringan untuk PDF/DOCX belum diizinkan pada pengaturan.")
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
                # Pass a request-local snapshot. Never mutate os.environ: other
                # requests and server workers must keep independent settings.
                process = run_worker(
                    [sys.executable, str(Path(__file__).with_name("extract.py")),
                     str(source), engine, str(output)],
                    env={**os.environ, **values}, timeout=settings.timeout,
                )
            except subprocess.TimeoutExpired as exc:
                raise HTTPException(504, f"Konversi melebihi {settings.timeout} detik. Coba dokumen yang lebih kecil atau sesuaikan batas waktu.") from exc
            except subprocess.CalledProcessError as exc:
                logger.error("Converter worker failed: %s", exc.stderr)
                raise HTTPException(500, "Proses konversi gagal. Periksa log server.") from exc
            try:
                result = json.loads(output.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                logger.exception("Invalid converter result")
                raise HTTPException(500, "Proses konversi tidak menghasilkan keluaran yang valid.") from exc
            if "error" in result:
                # A handled conversion failure produces result.json and worker
                # exit 0. Its diagnostics must still reach the server ERROR log.
                logger.error("Converter rejected input: %s\nSTDOUT:\n%s\nSTDERR:\n%s",
                             result["error"], process.stdout, process.stderr)
                raise HTTPException(422, result["error"])
            if process.stderr:
                logger.log(getattr(logging, settings.log_level), "Converter worker: %s", process.stderr)
            return {**result, "filename": Path(name).stem + ".md",
                    "engine": "Docling CLI" if engine == "docling" else "Mode ringan"}
    finally:
        slots.release()

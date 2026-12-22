import base64
import json
import os
import tempfile
import unittest
from unittest.mock import patch
from io import BytesIO
from zipfile import ZipFile

from docx import Document
from fastapi.testclient import TestClient

from nexus22.app import app
from nexus22.tools import converter



class Workflows(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CB_DATA_DIR": directory}))
        self.client = self.enterContext(TestClient(app, base_url="http://localhost"))

    def test_bulletin_round_trip(self):
        base = "/alat/cyber-blitz/"
        self.assertIn('href="' + base + '"', self.client.get("/").text)
        html = self.client.get(base).text
        self.assertIn("v2.3.0", html)
        self.assertIn("./app.js", html)
        self.assertEqual(self.client.get(base + "app.js").status_code, 200)
        sample = self.client.get(base + "api/example").text
        data = {"markdown": sample}
        checked = self.client.post(base + "api/validate", json=data)
        self.assertEqual([i["total"] for i in checked.json()["issues"]], [13, 11, 8])
        output = self.client.post(base + "api/generate", json=data)
        self.assertEqual(output.status_code, 200)
        self.assertEqual(output.json()["body"].count('class="kartu"'), 3)
        # Tema Nexus22 tidak boleh ikut masuk ke buletin.
        self.assertNotIn("theme.css", self.client.get(base + "buletin").text)

    def test_feed_settings_and_request_boundaries(self):
        base = "/alat/cyber-blitz/api/"
        self.assertTrue(self.client.get(base + "feeds").json()["feeds"])
        self.assertFalse(self.client.get(base + "feeds/progress?id=unused").json()["active"])
        saved = self.client.post(base + "settings/document", json={"name":"prompt","content":"Uji lokal"})
        self.assertEqual(saved.status_code, 200)
        self.assertEqual(self.client.get(base + "prompt").text, "Uji lokal")
        other = self.client.post(base + "validate", json={"markdown":"x"}, headers={"Origin":"https://other.example"})
        self.assertEqual(other.status_code, 403)
        oversized = self.client.post(base + "validate", content=b"x"*524289)
        self.assertEqual(oversized.status_code, 413)
        self.assertEqual(self.client.get("/api/example").status_code, 404)

    def test_docx_table_order_and_wrap(self):
        document = Document()
        document.add_paragraph("Awal")
        table = document.add_table(rows=2, cols=2)
        for row, values in zip(table.rows, [("Nama", "Bagian"), ("Dua\nbaris", "A|B")]):
            for cell, value in zip(row.cells, values):
                cell.text = value
        document.add_paragraph("Akhir")
        source = BytesIO()
        document.save(source)
        result = self.client.post("/alat/markdown/convert", data={"engine":"light"},
                                  files={"file":("uji.docx", source.getvalue())})
        self.assertEqual(result.status_code, 200)
        md = result.json()["markdown"]
        self.assertIn(r"| Dua baris | A\|B |", md)
        self.assertLess(md.index("Awal"), md.index("| Nama"))
        self.assertLess(md.index("| Nama"), md.index("Akhir"))

    def test_converter_errors(self):
        for name, data, status in [("empty.txt", b"", 422), ("bad.docx", b"x", 422), ("bad.exe", b"x", 415)]:
            with self.subTest(name=name):
                response = self.client.post("/alat/markdown/convert", files={"file":(name,data)})
                self.assertEqual(response.status_code, status)

    def test_stream_conversion_reports_progress(self):
        def fake(source, engine='auto', settings=None, *, preset=None, outputs=None, progress=None):
            progress(50, 1, 2)
            return {"markdown": "isi", "notes": [], "files": [], "archive": None}

        with patch.object(converter, "extract", side_effect=fake):
            response = self.client.post("/alat/markdown/convert/stream",
                                        data={"outputs": "md"},
                                        files={"file": ("uji.pdf", b"%PDF-1.4")})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "application/x-ndjson")
        events = [json.loads(line) for line in response.text.splitlines() if line]
        self.assertEqual(events[0]["type"], "start")
        self.assertIn({"type": "progress", "percent": 50, "completed": 1, "total": 2}, events)
        self.assertEqual(events[-1]["type"], "result")
        self.assertEqual(events[-1]["result"]["markdown"], "isi")

    def test_stream_txt_round_trip(self):
        response = self.client.post("/alat/markdown/convert/stream",
                                    data={"outputs": "md"},
                                    files={"file": ("uji.txt", b"# Halo\n")})
        self.assertEqual(response.status_code, 200)
        events = [json.loads(line) for line in response.text.splitlines() if line]
        self.assertEqual(events[0]["type"], "start")
        self.assertEqual(events[-1]["type"], "result")
        self.assertEqual(events[-1]["result"]["markdown"], "# Halo\n")

    def test_stream_conversion_reports_error(self):
        with patch.object(converter, "extract", side_effect=converter.ConversionError("gagal")):
            response = self.client.post("/alat/markdown/convert/stream",
                                        data={"outputs": "md"},
                                        files={"file": ("uji.pdf", b"%PDF-1.4")})
        self.assertEqual(response.status_code, 200)
        events = [json.loads(line) for line in response.text.splitlines() if line]
        self.assertEqual(events[-1], {"type": "error", "status": 422, "message": "gagal"})

    def batch(self, files, outputs="md"):
        response = self.client.post("/alat/markdown/convert/batch/stream", data={"outputs": outputs},
                                    files=[("files", item) for item in files])
        self.assertEqual(response.status_code, 200)
        return [json.loads(line) for line in response.text.splitlines() if line]

    def test_batch_zips_each_document_and_reports_failures(self):
        def fake(paths, engine='auto', *, preset=None, outputs=None, sinks, progress=None):
            errors = []
            for index, (source, sink) in enumerate(zip(paths, sinks)):
                if source.name == "rusak.pdf":
                    errors.append("gagal")
                    continue
                progress(index, 50, 1, 2)
                output = source.parent / "out"
                (output / "gambar").mkdir(parents=True)
                files = [output / (source.stem + ".md"), output / "gambar" / "1.png"]
                files[0].write_bytes(source.read_bytes())
                files[1].write_bytes(b"png")
                sink(output, files)
                errors.append(None)
            return errors

        with patch.object(converter, "convert_batch", side_effect=fake):
            events = self.batch([("a.pdf", b"satu"), ("sub/a.pdf", b"dua"), ("rusak.pdf", b"x")])
        self.assertEqual(events[0], {"type": "start", "batch": True, "count": 3,
                                     "progress": events[0]["progress"]})
        self.assertIn({"type": "file", "index": 1, "name": "a.pdf"}, events)
        self.assertIn({"type": "progress", "percent": 50, "completed": 1, "total": 2, "index": 1}, events)
        self.assertIn({"type": "file_error", "index": 2, "name": "rusak.pdf", "message": "gagal"}, events)
        result = events[-1]["result"]
        self.assertEqual((result["count"], result["converted"], result["failed"]), (3, 2, 1))
        self.assertEqual(result["notes"], ["rusak.pdf: gagal"])
        with ZipFile(BytesIO(base64.b64decode(result["archive"]["base64"]))) as archive:
            # Same-named documents get unique stems, which Docling needs in one run.
            self.assertEqual(sorted(archive.namelist()),
                             ["a (2)/a (2).md", "a (2)/gambar/1.png", "a/a.md", "a/gambar/1.png"])
            self.assertEqual(archive.read("a (2)/a (2).md"), b"dua")

    def test_batch_txt_round_trip_limits_outputs(self):
        events = self.batch([("satu.txt", b"# Satu\n"), ("dua.txt", b"# Dua\n")], outputs=["md", "json"])
        result = events[-1]["result"]
        self.assertEqual(result["engine"], "Pembacaan TXT")
        with ZipFile(BytesIO(base64.b64decode(result["archive"]["base64"]))) as archive:
            self.assertEqual(sorted(archive.namelist()), ["dua/dua.md", "satu/satu.md"])

    def test_batch_reports_error_when_every_document_fails(self):
        with patch.object(converter, "convert_batch", return_value=["gagal", "gagal"]):
            events = self.batch([("a.pdf", b"x"), ("b.pdf", b"y")])
        self.assertEqual(events[-1], {"type": "error", "status": 422,
                                      "message": "Semua dokumen gagal dikonversi.\na.pdf: gagal\nb.pdf: gagal"})

    def test_batch_rejects_invalid_requests(self):
        url = "/alat/markdown/convert/batch/stream"
        for files, status in [([("a.exe", b"x"), ("b.pdf", b"x")], 415),
                              ([("a.pdf", b"x"), ("b.pdf", b"")], 422),
                              ([(f"{i}.pdf", b"x") for i in range(11)], 422)]:
            with self.subTest(status=status, count=len(files)):
                response = self.client.post(url, data={"outputs": "md"},
                                            files=[("files", item) for item in files])
                self.assertEqual(response.status_code, status)
        self.assertTrue(converter.slots.acquire(blocking=False))
        converter.slots.release()

import os
import tempfile
import unittest
from unittest.mock import patch
from io import BytesIO

from docx import Document
from fastapi.testclient import TestClient

from nexus22.app import app



class Workflows(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CB_DATA_DIR": directory,
            "NEXUS22_CONVERTER_DATA_DIR": directory + "/converter", "NEXUS22_ALLOW_LIGHT": "true"}))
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
        self.assertIn(".docx", output.headers["content-disposition"])
        document = Document(BytesIO(output.content))
        self.assertEqual(len(document.tables[1].rows), 4)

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

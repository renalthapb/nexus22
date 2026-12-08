"""Update the single obsolete light-mode integration test, preserving all other tests."""
from pathlib import Path
p = Path(__file__).resolve().parent / 'tests/test_workflows.py'
s = p.read_text(encoding='utf-8')
start = s.find('    def test_docx_table_order_and_wrap(self):')
if start < 0:
    print('Legacy test not found; no change.')
else:
    end = s.index('    def test_converter_errors(self):', start)
    s = s[:start] + '''    def test_docx_uses_cli_and_rejects_light(self):
        document = Document()
        document.add_paragraph("Awal")
        source = BytesIO()
        document.save(source)
        files = {"file": ("uji.docx", source.getvalue())}
        rejected = self.client.post("/alat/markdown/convert", data={"engine": "light"}, files=files)
        self.assertEqual(rejected.status_code, 422)
        with patch("nexus22.tools.converter.extract.convert_with_docling_cli", return_value="Awal") as cli:
            result = self.client.post("/alat/markdown/convert", files=files)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["engine"], "Docling CLI")
        self.assertEqual(result.json()["markdown"], "Awal\\n")
        cli.assert_called_once()

''' + s[end:]
    p.write_text(s, encoding='utf-8')
    print('Updated tests/test_workflows.py')

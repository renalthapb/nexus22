import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

path = Path(__file__).resolve().parents[1] / 'nexus22/tools/converter/extract.py'
spec = importlib.util.spec_from_file_location('nexus22_cli_test_module', path)
extract = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = extract
spec.loader.exec_module(extract)

class DoclingCliTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.exe = self.root / 'docling'
        self.exe.touch()
        self.source = self.root / 'input.pdf'
        self.source.touch()
        self.enterContext(patch.object(extract, 'docling_executable', return_value=self.exe))
        # Default to a single slot so per-process threads equal the CPU budget.
        self.enterContext(patch.dict(os.environ, {'NEXUS22_CONVERTER_SLOTS': '1'}))

    def command(self):
        return extract.build_command(self.exe, self.source, self.root, extract.ConverterSettings.load())

    def test_standard_and_empty_artifacts(self):
        os.environ.update(DOCLING_ARTIFACTS_PATH='', DOCLING_CPU_THREADS='8')
        cmd = self.command()
        self.assertEqual(cmd[1], 'convert')
        self.assertNotIn('--artifacts-path', cmd)
        self.assertIn('rapidocr', cmd)
        self.assertIn('backend=onnxruntime', cmd)
        self.assertEqual(cmd[cmd.index('--num-threads')+1], '8')

    def test_explicit_artifacts(self):
        os.environ.update(DOCLING_ARTIFACTS_PATH=str(self.root), DOCLING_AUTO_DOWNLOAD='false')
        cmd = self.command()
        self.assertEqual(Path(cmd[cmd.index('--artifacts-path')+1]), self.root.resolve())

    def test_vlm_separate_from_standard(self):
        os.environ['DOCLING_PIPELINE'] = 'vlm'
        cmd = self.command()
        self.assertIn('granite_docling_v2_500m', cmd)
        self.assertNotIn('--ocr-engine', cmd)
        self.assertNotIn('--table-mode', cmd)

    def test_v2_and_ocr_disabled(self):
        os.environ.update(DOCLING_TABLE_MODEL='v2', DOCLING_OCR_ENABLED='false', DOCLING_CELL_MATCHING='false')
        cmd = self.command()
        self.assertIn('docling_tableformer_v2', cmd)
        self.assertIn('--no-ocr', cmd)
        self.assertIn('do_cell_matching=false', cmd)
        self.assertNotIn('--table-mode', cmd)

    def test_presets_and_multi_output(self):
        base = extract.ConverterSettings.load()
        for preset, pipeline in [('fast', 'native'), ('balanced', 'standard'),
                                 ('scanned', 'standard'), ('accurate', 'standard'), ('vision', 'vlm')]:
            settings = extract.preset_settings(base, preset)
            cmd = extract.build_command(self.exe, self.source, self.root, settings, ('md', 'json'))
            self.assertEqual(cmd[cmd.index('--pipeline') + 1], pipeline)
            self.assertEqual([cmd[i+1] for i, value in enumerate(cmd) if value == '--to'], ['md', 'json'])
            if preset in ('fast', 'vision'):
                self.assertNotIn('--ocr-engine', cmd)
            if preset == 'scanned':
                self.assertIn('full_page', cmd)
            if preset == 'accurate':
                self.assertIn('pdf_aware_layout_regions', cmd)

    def test_collect_outputs(self):
        import base64
        import io
        from zipfile import ZipFile
        output = self.root / 'export'
        output.mkdir()
        (output / 'input.md').write_text('# Test', encoding='utf-8')
        (output / 'input.json').write_text('{}', encoding='utf-8')
        (output / 'assets').mkdir()
        (output / 'assets' / 'image.png').write_bytes(b'png')
        settings = extract.preset_settings(extract.ConverterSettings.load(), 'scanned')
        result = extract.collect_outputs(output, 'input', ('md', 'json'), settings)
        self.assertEqual(result['markdown'], '# Test')
        self.assertEqual(len(result['files']), 2)
        with ZipFile(io.BytesIO(base64.b64decode(result['archive']['base64']))) as archive:
            self.assertIn('assets/image.png', archive.namelist())
        with self.assertRaises(extract.ConversionError):
            extract.validate_outputs(('html', 'html_split_page'))

    def test_docx_flags(self):
        self.source = self.root / 'input.docx'
        cmd = self.command()
        self.assertNotIn('--pipeline', cmd)
        self.assertNotIn('--ocr-engine', cmd)

    def test_subprocess_success(self):
        os.environ['DOCLING_ARTIFACTS_PATH'] = ''
        def run(cmd, **kwargs):
            self.assertNotIn('DOCLING_ARTIFACTS_PATH', kwargs['env'])
            self.assertEqual(kwargs['timeout'], 1800)
            (Path(cmd[cmd.index('--output')+1]) / 'input.md').write_text('hasil', encoding='utf-8')
            return subprocess.CompletedProcess(cmd, 0, '', '')
        with patch.object(extract.subprocess, 'run', side_effect=run):
            self.assertEqual(extract.convert(self.source)['markdown'], 'hasil\n')

    def test_timeout(self):
        os.environ['NEXUS22_CONVERTER_TIMEOUT'] = '23'
        with patch.object(extract.subprocess, 'run', side_effect=subprocess.TimeoutExpired('docling', 23)):
            with self.assertRaisesRegex(extract.ConversionTimeout, '23 detik'):
                extract.convert(self.source)

    def test_missing_artifacts_diagnostic(self):
        result = subprocess.CompletedProcess([], 1, '', 'RapidOCR artifacts not found or incomplete')
        with patch.object(extract.subprocess, 'run', return_value=result):
            with self.assertRaisesRegex(extract.ConversionError, 'RapidOCR belum lengkap'):
                extract.convert(self.source)

    def test_txt_and_light_rejected(self):
        txt = self.root / 'input.txt'
        txt.write_text('abc', encoding='utf-8')
        self.assertEqual(extract.convert(txt)['markdown'], 'abc\n')
        with self.assertRaisesRegex(extract.ConversionError, 'wajib'):
            extract.convert(self.source, 'light')

    def test_thread_budget_divides_by_slots(self):
        os.environ.update(DOCLING_CPU_THREADS='8', NEXUS22_CONVERTER_SLOTS='2')
        self.assertEqual(extract.thread_budget(), 4)
        os.environ['NEXUS22_CONVERTER_SLOTS'] = '3'
        self.assertEqual(extract.thread_budget(), 2)
        os.environ['NEXUS22_CONVERTER_SLOTS'] = '4'
        self.assertEqual(extract.thread_budget(), 2)
        os.environ['DOCLING_CPU_THREADS'] = '2'
        self.assertEqual(extract.thread_budget(), 1)
        os.environ['NEXUS22_CONVERTER_SLOTS'] = '0'
        with self.assertRaisesRegex(extract.ConversionError, 'positif'):
            extract.thread_budget()

    def test_build_command_uses_budgeted_threads(self):
        os.environ.update(DOCLING_CPU_THREADS='8', NEXUS22_CONVERTER_SLOTS='2')
        cmd = self.command()
        self.assertEqual(cmd[cmd.index('--num-threads') + 1], '4')

if __name__ == '__main__':
    unittest.main()

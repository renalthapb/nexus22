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
        os.environ['NEXUS22_CONVERTER_SLOTS'] = '1'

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
        self.assertEqual(cmd[cmd.index('--artifacts-path')+1], str(self.root))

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
        import base64, io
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

    def test_progress_parsing(self):
        self.assertEqual(
            extract.parse_page_progress('  pages:  25%|███       | 3/12 [00:05<00:15,  1.5s/page]'),
            (25, 3, 12))
        self.assertEqual(extract.parse_page_progress('\x1b[33m  pages: 100%|██| 12/12\x1b[0m'),
                         (100, 12, 12))
        self.assertEqual(extract.parse_page_progress('  pages 4/8'), (50, 4, 8))
        self.assertIsNone(extract.parse_page_progress('Finished input.pdf: success'))
        self.assertEqual(extract.parse_progress_event(
            '@@nexus22-progress@@ {"event": "page_completed", "completed_pages": 2, "total_pages": 4}'),
            {'event': 'page_completed', 'completed_pages': 2, 'total_pages': 4})
        self.assertEqual(extract.parse_progress_event('  pages 1/8'),
                         {'event': 'page_completed', 'completed_pages': 1, 'total_pages': 8})

    def test_progress_command_and_runner(self):
        runner = self.root / 'runner.py'
        runner.write_text(
            "import pathlib, sys\n"
            "output = pathlib.Path(sys.argv[sys.argv.index('--output') + 1])\n"
            "print('@@nexus22-progress@@ {\"event\": \"phase_started\", \"phase\": \"build\"}', file=sys.stderr, flush=True)\n"
            "print('@@nexus22-progress@@ {\"event\": \"page_completed\", \"completed_pages\": 1, \"total_pages\": 2}', file=sys.stderr, flush=True)\n"
            "print('@@nexus22-progress@@ {\"event\": \"document_completed\", \"status\": \"success\"}', file=sys.stderr, flush=True)\n"
            "(output / 'input.md').write_text('hasil', encoding='utf-8')\n",
            encoding='utf-8')
        seen = []
        with patch.object(extract, 'docling_progress_supported', return_value=True), \
                patch.object(extract, 'PROGRESS_RUNNER', runner):
            result = extract.convert_with_docling_cli(
                self.source, outputs=('md',),
                progress=lambda percent, **fields: seen.append((percent, fields)))
        self.assertEqual(seen, [
            (10.0, {'stage': 'build'}),
            (45.0, {'kind': 'pages', 'completed': 1, 'total': 2}),
            (100.0, {}),
        ])
        self.assertEqual(result['markdown'], 'hasil')
        cmd = extract.build_command(self.exe, self.source, self.root,
                                    extract.ConverterSettings.load(), ('md',), progress=True)
        self.assertIn('--progress', cmd)

    def test_many_documents_share_one_run(self):
        runner = self.root / 'runner.py'
        runner.write_text(
            "import json, pathlib, sys\n"
            "args = sys.argv[1:]\n"
            "output = pathlib.Path(args[args.index('--output') + 1])\n"
            "sources = [pathlib.Path(a) for a in args[1:args.index('--output')]]\n"
            "def say(n, src, **event):\n"
            "    event.update(document_index=n, document_name=src.name)\n"
            "    print('@@nexus22-progress@@ ' + json.dumps(event), file=sys.stderr, flush=True)\n"
            "for n, src in enumerate(sources, 1):\n"
            "    if src.stem == 'rusak':\n"
            "        say(n, src, event='document_completed', status='failure')\n"
            "        continue\n"
            "    say(n, src, event='page_completed', completed_pages=1, total_pages=1)\n"
            "    (output / (src.stem + '.md')).write_text('isi ' + src.stem, encoding='utf-8')\n"
            "    (output / (src.stem + '_artifacts')).mkdir()\n"
            "    (output / (src.stem + '_artifacts') / 'gambar.png').write_bytes(b'png')\n"
            "    say(n, src, event='document_completed', status='success')\n"
            "sys.exit(1)\n",
            encoding='utf-8')
        paths = [self.root / name for name in ('a.pdf', 'a (2).pdf', 'rusak.pdf')]
        for path in paths:
            path.touch()
        received = [{} for _ in paths]

        def sink(index):
            def collect(output, files):
                received[index].update({p.relative_to(output).as_posix(): p.read_bytes() for p in files})
            return collect

        seen = []
        with patch.object(extract, 'docling_progress_supported', return_value=True), \
                patch.object(extract, 'PROGRESS_RUNNER', runner):
            errors = extract.convert_many_with_docling_cli(
                paths, extract.ConverterSettings.load(), ('md',), [sink(i) for i in range(3)],
                lambda index, percent, **fields: seen.append((index, percent)))
        self.assertEqual(errors[:2], [None, None])
        self.assertIn('gagal', errors[2])
        # Each document keeps only its own outputs, even when one stem prefixes another.
        self.assertEqual(received[0], {'a.md': b'isi a', 'a_artifacts/gambar.png': b'png'})
        self.assertEqual(received[1], {'a (2).md': b'isi a (2)', 'a (2)_artifacts/gambar.png': b'png'})
        self.assertEqual(received[2], {})
        self.assertEqual(seen, [(0, 90.0), (0, 100.0), (1, 90.0), (1, 100.0), (2, 100.0)])

    def test_build_command_accepts_several_sources(self):
        docx = self.root / 'input.docx'
        docx.touch()
        cmd = extract.build_command(self.exe, [docx, self.source], self.root,
                                    extract.ConverterSettings.load())
        self.assertEqual(cmd[2:4], [str(docx.resolve()), str(self.source.resolve())])
        self.assertIn('--pipeline', cmd)
        self.assertNotIn('--pipeline', extract.build_command(
            self.exe, [docx], self.root, extract.ConverterSettings.load()))

    def test_progress_tracker_never_regresses(self):
        seen = []
        tracker = extract.ProgressTracker(lambda percent, **fields: seen.append(percent))
        tracker({'event': 'phase_started', 'phase': 'build'})
        tracker({'event': 'page_completed', 'completed_pages': 9, 'total_pages': 10})
        tracker({'event': 'phase_started', 'phase': 'assemble'})
        tracker({'event': 'phase_started', 'phase': 'enrich'})
        tracker({'event': 'document_completed'})
        self.assertEqual(seen, [10.0, 81.0, 81.0, 85.0, 100.0])
        self.assertEqual(seen, sorted(seen))

    def test_progress_runner_emits_markers(self):
        package = self.root / 'fake-docling'
        for folder in ('docling', 'docling/utils', 'docling/cli'):
            (package / folder).mkdir(parents=True, exist_ok=True)
            (package / folder / '__init__.py').write_text('', encoding='utf-8')
        (package / 'docling/utils/progress.py').write_text(
            "import sys, threading\n"
            "class ProgressPrinter:\n"
            "    def __init__(self, stream=None):\n"
            "        self._stream = stream\n"
            "        self._lock = threading.Lock()\n"
            "    @property\n"
            "    def stream(self):\n"
            "        return self._stream if self._stream is not None else sys.stderr\n"
            "    @staticmethod\n"
            "    def is_terminal(stream):\n"
            "        return stream is not None and stream.isatty()\n"
            "    def __call__(self, event):\n"
            "        raise AssertionError('printer was not patched')\n",
            encoding='utf-8')
        (package / 'docling/cli/main.py').write_text(
            "from types import SimpleNamespace\n"
            "from docling.utils.progress import ProgressPrinter\n"
            "def app():\n"
            "    printer = ProgressPrinter()\n"
            "    printer(SimpleNamespace(kind='phase_started', phase='build'))\n"
            "    printer(SimpleNamespace(kind='page_completed', completed_pages=2, total_pages=5))\n"
            "    printer(SimpleNamespace(kind='document_completed', status='success'))\n",
            encoding='utf-8')
        env = {**os.environ, 'PYTHONPATH': str(package)}
        result = subprocess.run(
            [sys.executable, str(extract.PROGRESS_RUNNER), 'convert'],
            env=env, text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        events = [extract.parse_progress_event(line) for line in result.stderr.splitlines()
                  if line.startswith(extract.PROGRESS_MARKER)]
        self.assertEqual(events, [
            {'event': 'phase_started', 'phase': 'build'},
            {'event': 'page_completed', 'completed_pages': 2, 'total_pages': 5},
            {'event': 'document_completed', 'status': 'success'},
        ])

if __name__ == '__main__':
    unittest.main()

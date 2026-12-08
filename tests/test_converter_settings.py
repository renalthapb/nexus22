import json
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from nexus22.app import app
from nexus22.tools.converter.extract import (
    ConversionError, ConverterSettings, DEFAULTS, docling_command, convert_with_docling_cli,
)
from nexus22.tools.converter.process import run_worker
from nexus22.tools.converter.settings import SettingsStore

BASE = "/alat/markdown/"
HEADERS = {"X-Nexus22-Settings": "1", "Origin": "http://localhost"}


class ConverterSettingsTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {**DEFAULTS,
            "NEXUS22_CONVERTER_DATA_DIR": str(self.root / "data"),
            "GEMINI_API_KEY": "private-test-key",
            "DOCLING_ARTIFACTS_PATH": str(self.root / "private-models"),
        }))
        self.store = SettingsStore(self.root)
        self.client = self.enterContext(TestClient(app, base_url="http://localhost"))

    def save(self, values):
        return self.client.post(BASE + "settings", json=values, headers=HEADERS)

    def test_persistence_environment_precedence_and_reset(self):
        self.assertEqual(self.store.get()["settings"]["DOCLING_CPU_THREADS"], 4)
        self.assertEqual(self.save({"DOCLING_CPU_THREADS": 9}).status_code, 200)
        with patch.dict(os.environ, {"DOCLING_CPU_THREADS": "2"}):
            other = SettingsStore(self.root)
            self.assertEqual(other.get()["settings"]["DOCLING_CPU_THREADS"], 9)
            self.assertEqual(other.get()["defaults"]["DOCLING_CPU_THREADS"], 2)
            reset = self.client.post(BASE + "settings/reset", json={}, headers=HEADERS)
            self.assertEqual(reset.json()["settings"]["DOCLING_CPU_THREADS"], 2)
            self.assertEqual(reset.json()["overrides"], [])

    def test_env_file_fallback_and_no_env_write(self):
        env_file = self.root / ".env"
        content = "DOCLING_CPU_THREADS=7\nGEMINI_API_KEY=keep-this\n"
        env_file.write_text(content)
        with patch.dict(os.environ):
            del os.environ["DOCLING_CPU_THREADS"]
            self.assertEqual(self.store.get()["settings"]["DOCLING_CPU_THREADS"], 7)
            self.store.save({"DOCLING_CPU_THREADS": 6})
            self.store.reset()
        self.assertEqual(env_file.read_text(), content)

    def test_only_allowlisted_fields_returned(self):
        result = self.client.get(BASE + "config")
        self.assertEqual(result.status_code, 200)
        for secret in ("private-test-key", "private-models", "GEMINI_API_KEY", "DOCLING_ARTIFACTS_PATH", "NEXUS22_CONVERTER_DEBUG_ERRORS"):
            self.assertNotIn(secret, result.text)

    def test_invalid_or_sensitive_values_rejected_atomically(self):
        for values in ({"GEMINI_API_KEY": "no"}, {"DOCLING_ARTIFACTS_PATH": "/tmp"},
                       {"DOCLING_CPU_THREADS": 0}, {"DOCLING_CPU_THREADS": True},
                       {"DOCLING_CPU_THREADS": "4"}, {"DOCLING_CPU_THREADS": 129},
                       {"DOCLING_OCR_ENABLED": "false"}, {"DOCLING_PIPELINE": "bad"},
                       {"NEXUS22_CONVERTER_TIMEOUT": 29}, {"NEXUS22_CONVERTER_TIMEOUT": 7201},
                       {"DOCLING_VLM_MODEL": "--bad"}, {"DOCLING_VLM_MODEL": "https://example.org/model"}):
            with self.subTest(values=values):
                result = self.save({"DOCLING_TABLE_MODE": "fast", **values})
                self.assertEqual(result.status_code, 422)
                self.assertEqual(self.store.get()["overrides"], [])

    def test_request_boundaries(self):
        for endpoint in ("settings", "settings/reset"):
            self.assertEqual(self.client.post(BASE + endpoint, json={}).status_code, 403)
            self.assertEqual(self.client.post(BASE + endpoint, json={}, headers={**HEADERS, "Origin": "https://other.example"}).status_code, 403)
            self.assertEqual(self.client.post(BASE + endpoint, json={}, headers={**HEADERS, "Origin": "null"}).status_code, 403)
            self.assertEqual(self.client.post(BASE + endpoint, content="x" * 8193, headers={**HEADERS, "Content-Type": "application/json"}).status_code, 413)
            self.assertEqual(self.client.post(BASE + endpoint, content="{", headers={**HEADERS, "Content-Type": "application/json"}).status_code, 422)
            self.assertEqual(self.client.post(BASE + endpoint, json=[], headers=HEADERS).status_code, 422)
        self.assertEqual(self.client.post(BASE + "settings/reset", json={"unexpected": 1}, headers=HEADERS).status_code, 422)

    def test_partial_updates_preserve_other_fields(self):
        self.save({"DOCLING_CPU_THREADS": 9})
        self.save({"DOCLING_TABLE_MODE": "fast"})
        values = self.store.get()["settings"]
        self.assertEqual((values["DOCLING_CPU_THREADS"], values["DOCLING_TABLE_MODE"]), (9, "fast"))

    def test_worker_receives_snapshot_without_mutating_environment(self):
        self.save({"DOCLING_CPU_THREADS": 9, "NEXUS22_CONVERTER_TIMEOUT": 60})
        snapshots = []
        def run(command, *, env, timeout):
            snapshots.append((dict(env), timeout))
            # A concurrent save must not change this already-started worker.
            self.store.save({"DOCLING_CPU_THREADS": 2})
            Path(command[-1]).write_text(json.dumps({"markdown": "ok\n", "notes": []}))
            return subprocess.CompletedProcess(command, 0, "", "")
        with patch("nexus22.tools.converter.run_worker", side_effect=run):
            result = self.client.post(BASE + "convert", files={"file": ("input.txt", b"ok")})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(snapshots[0][0]["DOCLING_CPU_THREADS"], "9")
        self.assertEqual(snapshots[0][1], 60)
        self.assertEqual(os.environ["DOCLING_CPU_THREADS"], "4")
        self.assertEqual(self.store.get()["settings"]["DOCLING_CPU_THREADS"], 2)

    def test_real_text_worker_and_missing_docling(self):
        result = self.client.post(BASE + "convert", files={"file": ("input.txt", b"hello")})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["markdown"], "hello\n")
        with patch("nexus22.tools.converter.has_docling", return_value=False):
            result = self.client.post(BASE + "convert", files={"file": ("input.pdf", b"pdf")})
        self.assertEqual(result.status_code, 422)
        self.assertIn("CLI", result.json()["detail"])

    def test_timeout_uses_setting_and_releases_slot(self):
        self.save({"NEXUS22_CONVERTER_TIMEOUT": 45})
        with patch("nexus22.tools.converter.run_worker", side_effect=subprocess.TimeoutExpired("worker", 45)):
            for _ in range(3):
                result = self.client.post(BASE + "convert", files={"file": ("input.txt", b"hi")})
                self.assertEqual(result.status_code, 504)
                self.assertIn("45 detik", result.json()["detail"])

    def test_standard_cli_flags_and_v2(self):
        settings = ConverterSettings.load(self.root)
        args = docling_command(self.root / "input.pdf", self.root, settings)
        self.assertIn("--ocr", args)
        self.assertIn("rapidocr", args)
        self.assertIn("docling_tableformer", args)
        self.assertIn("do_cell_matching=false", args)
        self.assertIn("--artifacts-path", args)
        v2 = docling_command(self.root / "input.pdf", self.root,
                             replace(settings, table_model="v2", cell_matching=True, full_page_ocr=True))
        self.assertIn("docling_tableformer_v2", v2)
        self.assertIn("full_page", v2)
        self.assertIn("do_cell_matching=true", v2)
        self.assertNotIn("--table-mode", v2)
        off = docling_command(self.root / "input.pdf", self.root,
                              replace(settings, ocr_enabled=False, table_structure=False))
        self.assertIn("--no-ocr", off)
        self.assertIn("--no-tables", off)
        self.assertNotIn("--ocr-mode", off)
        self.assertNotIn("--table-structure-option", off)

    def test_vlm_and_docx_use_only_applicable_options(self):
        settings = replace(ConverterSettings.load(self.root), pipeline="vlm")
        args = docling_command(self.root / "input.pdf", self.root, settings)
        self.assertIn("--vlm-model", args)
        self.assertNotIn("--table-mode", args)
        self.assertNotIn("--ocr", args)
        args = docling_command(self.root / "input.docx", self.root, settings)
        self.assertNotIn("--pipeline", args)
        self.assertNotIn("--vlm-model", args)

    def test_cli_errors_do_not_expose_stderr(self):
        with patch("nexus22.tools.converter.extract.docling_executable", return_value=Path(sys.executable)), \
             patch("nexus22.tools.converter.extract.subprocess.run", return_value=subprocess.CompletedProcess([], 1, "", "private-path-and-token")):
            with self.assertRaises(ConversionError) as error:
                convert_with_docling_cli(self.root / "input.pdf", ConverterSettings.load(self.root))
            self.assertNotIn("private-path-and-token", str(error.exception))

    def test_cli_failure_logs_both_streams_at_error_level(self):
        with patch("nexus22.tools.converter.extract.docling_executable", return_value=Path(sys.executable)), \
             patch("nexus22.tools.converter.extract.subprocess.run", return_value=subprocess.CompletedProcess([], 2, "CLI stdout diagnostic", "CLI stderr diagnostic")):
            with self.assertLogs("nexus22.converter", level="ERROR") as captured:
                with self.assertRaises(ConversionError) as error:
                    convert_with_docling_cli(self.root / "input.pdf", ConverterSettings.load(self.root))
            logs = "\n".join(captured.output)
            self.assertIn("CLI stdout diagnostic", logs)
            self.assertIn("CLI stderr diagnostic", logs)
            self.assertIn("exit=2", str(error.exception))
            self.assertNotIn("CLI stdout diagnostic", str(error.exception))
            self.assertNotIn("CLI stderr diagnostic", str(error.exception))

    def test_handled_worker_error_is_visible_in_server_error_log(self):
        def run(command, **kwargs):
            Path(command[-1]).write_text(json.dumps({"error": "Docling CLI gagal (exit=2)."}))
            return subprocess.CompletedProcess(command, 0, "worker stdout diagnostic", "worker stderr diagnostic")
        with patch("nexus22.tools.converter.run_worker", side_effect=run):
            with self.assertLogs("nexus22.converter", level="ERROR") as captured:
                response = self.client.post(BASE + "convert", files={"file": ("input.txt", b"ok")})
        self.assertEqual(response.status_code, 422)
        logs = "\n".join(captured.output)
        self.assertIn("worker stdout diagnostic", logs)
        self.assertIn("worker stderr diagnostic", logs)
        self.assertNotIn("worker stdout diagnostic", response.text)
        self.assertNotIn("worker stderr diagnostic", response.text)

    @unittest.skipIf(os.name == "nt", "POSIX process-group assertion")
    def test_timeout_stops_child_process(self):
        marker = self.root / "child-completed"
        script = "import time; from pathlib import Path; time.sleep(1); Path(" + repr(str(marker)) + ").write_text('orphan')"
        command = [sys.executable, "-c", "import subprocess,sys; subprocess.run([sys.executable, '-c', " + repr(script) + "])"]
        with self.assertRaises(subprocess.TimeoutExpired):
            run_worker(command, env=dict(os.environ), timeout=0.2)
        import time
        time.sleep(1.1)
        self.assertFalse(marker.exists())


if __name__ == "__main__":
    unittest.main()

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
import requests
from engine.gemini import generate_markdown, GeminiServiceError
from engine.settings import SettingsStore

ROOT=Path(__file__).resolve().parents[2]
class V23Tests(unittest.TestCase):
    def test_template_override_persists_without_changing_defaults(self):
        with tempfile.TemporaryDirectory() as d:
            store=SettingsStore(Path(d)/'test.db')
            original=store.document('prompt')
            store.save_document('prompt', original+'\nNew instructions\n')
            self.assertEqual(SettingsStore(store.path).document('prompt'),original+'\nNew instructions\n')
            store.reset()
            self.assertIn('New instructions',store.document('prompt'))
            with self.assertRaises(ValueError): store.save_document('../.env','secret')
            with self.assertRaises(ValueError): store.save_document('prompt',' ')
    def test_timeout_is_configurable_and_not_retried(self):
        post=Mock(side_effect=requests.exceptions.ReadTimeout('slow'))
        with self.assertRaises(GeminiServiceError) as err:
            generate_markdown('prompt',environ={'GEMINI_API_KEY':'secret','GEMINI_READ_TIMEOUT':'480'},post=post)
        self.assertEqual(err.exception.status_code,504)
        self.assertIn('480',str(err.exception))
        self.assertEqual(post.call_args.kwargs['timeout'],(15,480))
        self.assertEqual(post.call_count,1)
    def test_invalid_timeout_is_rejected_before_request(self):
        post=Mock()
        with self.assertRaises(GeminiServiceError):
            generate_markdown('prompt',environ={'GEMINI_API_KEY':'secret','GEMINI_READ_TIMEOUT':'0'},post=post)
        post.assert_not_called()

import os
import unittest
from pathlib import Path
from unittest.mock import Mock

from engine.gemini import (
    GeminiServiceError,
    generate_markdown,
    get_gemini_config,
    normalize_gemini_markdown,
)

ROOT = Path(__file__).resolve().parents[2]
VALID_MARKDOWN = (ROOT / 'engine' / 'contoh.md').read_text(encoding='utf-8')


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code
        self.ok = 200 <= status_code < 400
        self.text = str(payload)

    def json(self):
        return self._payload


class GeminiConfigTests(unittest.TestCase):
    def test_default_model_is_gemini_3_8_flash_without_exposing_api_key(self):
        config = get_gemini_config({})
        self.assertEqual(config, {
            'model': 'gemini-3.8-flash',
            'model_alias': 'gemini-3.8-flash',
            'configured': False,
        })

    def test_model_and_key_are_read_from_environment(self):
        config = get_gemini_config({
            'GEMINI_API_KEY': 'secret-key-value',
            'GEMINI_MODEL': 'gemini-3.5-flash',
        })
        self.assertEqual(config['model'], 'gemini-3.5-flash')
        self.assertTrue(config['configured'])
        self.assertNotIn('secret-key-value', repr(config))
        self.assertNotIn('api_key', config)

    def test_model_environment_alias_matches_reference_summarizer(self):
        config = get_gemini_config({'MODEL': 'gemini-3.5-flash'})
        self.assertEqual(config['model'], 'gemini-3.5-flash')

    def test_invalid_model_identifier_is_rejected(self):
        with self.assertRaises(GeminiServiceError):
            get_gemini_config({'GEMINI_MODEL': 'gemini model?x=1'})


class GeminiRequestTests(unittest.TestCase):
    def test_generate_uses_generate_content_with_api_key_header(self):
        post = Mock(return_value=FakeResponse({
            'candidates': [{
                'finishReason': 'STOP',
                'content': {'parts': [{'text': VALID_MARKDOWN}]},
            }],
        }))
        result = generate_markdown(
            'full cyber blitz prompt',
            environ={'GEMINI_API_KEY': 'secret-key', 'GEMINI_MODEL': 'gemini-3.8-flash'},
            post=post,
        )
        args, kwargs = post.call_args
        self.assertEqual(args[0], 'https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent')
        self.assertEqual(kwargs['headers']['x-goog-api-key'], 'secret-key')
        self.assertNotIn('secret-key', args[0])
        self.assertEqual(kwargs['json']['contents'], [{'parts': [{'text': 'full cyber blitz prompt'}]}])
        self.assertEqual(kwargs['json']['generationConfig'], {'temperature': 0.2, 'topP': 0.9})
        self.assertEqual(result['model'], 'gemini-3.8-flash')
        self.assertEqual(result['markdown'], VALID_MARKDOWN)

    def test_missing_api_key_returns_configuration_error_without_http_call(self):
        post = Mock()
        with self.assertRaisesRegex(GeminiServiceError, 'GEMINI_API_KEY') as error:
            generate_markdown('prompt', environ={}, post=post)
        self.assertEqual(error.exception.status_code, 503)
        post.assert_not_called()

    def test_empty_prompt_is_rejected(self):
        with self.assertRaisesRegex(GeminiServiceError, 'Instruksi Gemini kosong'):
            generate_markdown('  ', environ={'GEMINI_API_KEY': 'key'}, post=Mock())

    def test_gemini_http_error_includes_provider_message_but_not_key(self):
        post = Mock(return_value=FakeResponse({
            'error': {'code': 429, 'status': 'RESOURCE_EXHAUSTED', 'message': 'Quota exceeded for request secret-key'},
        }, status_code=429))
        with self.assertRaises(GeminiServiceError) as error:
            generate_markdown('prompt', environ={'GEMINI_API_KEY': 'secret-key'}, post=post)
        self.assertIn('429', str(error.exception))
        self.assertIn('RESOURCE_EXHAUSTED', str(error.exception))
        self.assertIn('[REDACTED]', str(error.exception))
        self.assertNotIn('secret-key', str(error.exception))

    def test_blocked_prompt_is_reported(self):
        post = Mock(return_value=FakeResponse({'promptFeedback': {'blockReason': 'SAFETY'}, 'candidates': []}))
        with self.assertRaisesRegex(GeminiServiceError, 'SAFETY'):
            generate_markdown('prompt', environ={'GEMINI_API_KEY': 'key'}, post=post)

    def test_max_tokens_response_is_rejected_as_truncated(self):
        post = Mock(return_value=FakeResponse({
            'candidates': [{'finishReason': 'MAX_TOKENS', 'content': {'parts': [{'text': VALID_MARKDOWN}]}}],
        }))
        with self.assertRaisesRegex(GeminiServiceError, 'batas token'):
            generate_markdown('prompt', environ={'GEMINI_API_KEY': 'key'}, post=post)

    def test_thought_parts_are_not_included_in_markdown(self):
        visible = VALID_MARKDOWN
        post = Mock(return_value=FakeResponse({
            'candidates': [{'finishReason': 'STOP', 'content': {'parts': [
                {'text': 'internal thought', 'thought': True},
                {'text': visible},
            ]}}],
        }))
        result = generate_markdown('prompt', environ={'GEMINI_API_KEY': 'key'}, post=post)
        self.assertNotIn('internal thought', result['markdown'])
        self.assertEqual(result['markdown'], visible)

    def test_invalid_markdown_is_rejected_before_download(self):
        post = Mock(return_value=FakeResponse({
            'candidates': [{'finishReason': 'STOP', 'content': {'parts': [{'text': '# Cyber Blitz\nTidak ada isu.'}]}}],
        }))
        with self.assertRaisesRegex(GeminiServiceError, 'validasi'):
            generate_markdown('prompt', environ={'GEMINI_API_KEY': 'key'}, post=post)


    def test_generation_config_uses_settings_values(self):
        post = Mock(return_value=FakeResponse({
            'candidates': [{'finishReason': 'STOP', 'content': {'parts': [{'text': VALID_MARKDOWN}]}}],
        }))
        generate_markdown(
            'prompt',
            environ={'GEMINI_API_KEY': 'key', 'GEMINI_MODEL': 'gemini-3.8-flash'},
            generation_config={'temperature': 0.45, 'topP': 0.8},
            post=post,
        )
        body = post.call_args.kwargs['json']
        self.assertEqual(body['generationConfig'], {'temperature': 0.45, 'topP': 0.8})

    def test_generation_config_rejects_out_of_range_values(self):
        with self.assertRaisesRegex(GeminiServiceError, 'temperature'):
            generate_markdown('prompt', environ={'GEMINI_API_KEY': 'key'}, generation_config={'temperature': 2, 'topP': 0.9}, post=Mock())

    def test_normalize_markdown_removes_only_outer_fence(self):
        result = normalize_gemini_markdown('```markdown\n' + VALID_MARKDOWN + '\n```')
        self.assertEqual(result, VALID_MARKDOWN.rstrip() + '\n')


if __name__ == '__main__':
    unittest.main()

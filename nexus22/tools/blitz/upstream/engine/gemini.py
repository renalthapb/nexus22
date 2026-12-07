"""Server-side Google Gemini API integration for Cyber Blitz Markdown generation."""
from __future__ import annotations

import math
import os
import re
from typing import Callable, Mapping

import requests

from .generate import parse_markdown

DEFAULT_MODEL = 'gemini-3.8-flash'
GEMINI_ENDPOINT = 'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
MAX_PROMPT_CHARS = 500_000
REQUEST_TIMEOUT = (15, 600)
VALID_MODEL = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$')
FENCED_MARKDOWN = re.compile(r'^```(?:markdown|md)?\s*\r?\n([\s\S]*?)\r?\n```\s*$', re.IGNORECASE)


class GeminiServiceError(RuntimeError):
    """A safe, user-facing Gemini configuration, transport, or response error."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


def get_gemini_config(environ: Mapping[str, str] | None = None) -> dict:
    """Expose non-secret Gemini configuration for the UI."""
    source = os.environ if environ is None else environ
    model = str(source.get('GEMINI_MODEL') or source.get('MODEL') or DEFAULT_MODEL).strip()
    if not VALID_MODEL.fullmatch(model):
        raise GeminiServiceError('GEMINI_MODEL harus berupa ID model Gemini yang valid.', 500)
    api_key = str(source.get('GEMINI_API_KEY') or '').strip()
    return {
        'model': model,
        'model_alias': model,
        'configured': bool(api_key),
    }


def normalize_gemini_markdown(raw: str) -> str:
    """Remove an optional outer fence and validate the generated Cyber Blitz document."""
    if not isinstance(raw, str):
        raise GeminiServiceError('Gemini tidak mengembalikan teks Markdown.')
    markdown = raw.replace('\ufeff', '', 1).strip()
    fenced = FENCED_MARKDOWN.fullmatch(markdown)
    if fenced:
        markdown = fenced.group(1).strip()
    heading = re.search(r'^# Cyber Blitz(?:\s|$)', markdown, flags=re.MULTILINE)
    if heading and heading.start() > 0:
        markdown = markdown[heading.start():].strip()
    if not re.match(r'^# Cyber Blitz(?:\s|$)', markdown):
        raise GeminiServiceError('Respons Gemini tidak dimulai dengan # Cyber Blitz.')
    try:
        _, issues = parse_markdown(markdown)
    except (ValueError, TypeError) as error:
        raise GeminiServiceError(f'Hasil Gemini tidak lolos validasi dokumen Cyber Blitz: {error}') from None
    if not issues:
        raise GeminiServiceError('Dokumen Gemini harus memuat minimal satu isu.')
    return markdown.rstrip() + '\n'


def _provider_error(response, api_key: str) -> GeminiServiceError:
    status = getattr(response, 'status_code', 502)
    try:
        payload = response.json()
    except (ValueError, TypeError, AttributeError):
        payload = {}
    detail = payload.get('error') if isinstance(payload, dict) else None
    if isinstance(detail, dict):
        message = str(detail.get('message') or 'Permintaan ditolak oleh Gemini API.')
        provider_status = str(detail.get('status') or '').strip()
        provider_code = detail.get('code')
    else:
        message, provider_status, provider_code = 'Permintaan ditolak oleh Gemini API.', '', None
    if api_key:
        message = message.replace(api_key, '[REDACTED]')
    message = re.sub(r'(?i)(key=)[^&\s]+', r'\1[REDACTED]', message)[:600]
    labels = [f'HTTP {status}']
    if provider_status:
        labels.append(provider_status)
    elif provider_code is not None:
        labels.append(f'code={provider_code}')
    return GeminiServiceError(f"Gemini API {' '.join(labels)}: {message}", 502)


def generate_markdown(
    prompt: str,
    *,
    environ: Mapping[str, str] | None = None,
    post: Callable | None = None,
    generation_config: Mapping[str, float] | None = None,
) -> dict:
    """Call Gemini generateContent and return a validated Markdown document."""
    if not isinstance(prompt, str) or not prompt.strip():
        raise GeminiServiceError('Instruksi Gemini kosong.', 400)
    if len(prompt) > MAX_PROMPT_CHARS:
        raise GeminiServiceError('Instruksi terlalu besar untuk dikirim ke Gemini.', 413)

    source = os.environ if environ is None else environ
    config = get_gemini_config(source)
    api_key = str(source.get('GEMINI_API_KEY') or '').strip()
    if not api_key:
        raise GeminiServiceError('GEMINI_API_KEY belum dikonfigurasi pada file .env.', 503)

    sender = post or requests.post
    url = GEMINI_ENDPOINT.format(model=config['model'])
    headers = {
        'Content-Type': 'application/json',
        'x-goog-api-key': api_key,
    }
    generation = {'temperature': 0.2, 'topP': 0.9}
    if generation_config is not None:
        if not isinstance(generation_config, Mapping) or set(generation_config) - {'temperature', 'topP'}:
            raise GeminiServiceError('Konfigurasi Gemini hanya menerima temperature dan topP.', 400)
        for key, value in generation_config.items():
            if isinstance(value, bool):
                raise GeminiServiceError(f'Gemini {key} harus berupa angka antara 0 dan 1.', 400)
            try:
                number = float(value)
            except (TypeError, ValueError):
                raise GeminiServiceError(f'Gemini {key} harus berupa angka antara 0 dan 1.', 400) from None
            if not math.isfinite(number) or not 0 <= number <= 1:
                raise GeminiServiceError(f'Gemini {key} harus berada pada rentang 0 sampai 1.', 400)
            generation[key] = number
    body = {
        'contents': [{'parts': [{'text': prompt}]}],
        'generationConfig': generation,
    }
    try:
        read_timeout = int(source.get("GEMINI_READ_TIMEOUT", REQUEST_TIMEOUT[1]))
        if not 30 <= read_timeout <= 1800:
            raise ValueError
    except (ValueError, TypeError):
        raise GeminiServiceError("GEMINI_READ_TIMEOUT harus berupa detik (30-1800).", 500) from None
    try:
        response = sender(url, headers=headers, json=body, timeout=(REQUEST_TIMEOUT[0], read_timeout))
    except requests.exceptions.ReadTimeout:
        raise GeminiServiceError(f"Gemini tidak mengirim data selama {read_timeout} detik (ReadTimeout). Coba kurangi isu, periksa koneksi, atau atur GEMINI_READ_TIMEOUT di .env. Tidak ada retry otomatis.", 504) from None
    except requests.RequestException as error:
        message = str(error).replace(api_key, '[REDACTED]')[:300]
        raise GeminiServiceError(f'Tidak dapat menghubungi Gemini API ({type(error).__name__}): {message}') from None

    if getattr(response, 'status_code', 500) >= 400:
        raise _provider_error(response, api_key)
    try:
        payload = response.json()
    except (ValueError, TypeError, AttributeError):
        raise GeminiServiceError('Gemini API mengembalikan JSON yang tidak valid.') from None
    if not isinstance(payload, dict):
        raise GeminiServiceError('Struktur respons Gemini API tidak valid.')

    feedback = payload.get('promptFeedback') or {}
    if isinstance(feedback, dict) and feedback.get('blockReason'):
        reason = str(feedback['blockReason'])[:80]
        raise GeminiServiceError(f'Prompt diblokir oleh filter keamanan Gemini (blockReason={reason}).')

    candidates = payload.get('candidates')
    if not isinstance(candidates, list) or not candidates or not isinstance(candidates[0], dict):
        raise GeminiServiceError('Gemini tidak mengembalikan kandidat dokumen. Periksa filter keamanan atau konfigurasi model.')
    candidate = candidates[0]
    finish_reason = str(candidate.get('finishReason') or '').upper()
    if finish_reason == 'MAX_TOKENS':
        raise GeminiServiceError('Output Gemini terpotong karena mencapai batas token. Kurangi jumlah bahan atau gunakan model dengan batas output lebih besar.')
    if finish_reason in {'SAFETY', 'RECITATION', 'BLOCKLIST', 'PROHIBITED_CONTENT', 'SPII'}:
        raise GeminiServiceError(f'Output Gemini dihentikan oleh filter keamanan (finishReason={finish_reason}).')

    content = candidate.get('content') or {}
    parts = content.get('parts') if isinstance(content, dict) else None
    if not isinstance(parts, list):
        raise GeminiServiceError('Gemini tidak mengembalikan bagian teks dokumen.')
    visible_text = ''.join(
        part.get('text', '')
        for part in parts
        if isinstance(part, dict) and part.get('thought') is not True and isinstance(part.get('text'), str)
    ).strip()
    if not visible_text:
        raise GeminiServiceError('Gemini tidak mengembalikan teks dokumen.')

    markdown = normalize_gemini_markdown(visible_text)
    return {'markdown': markdown, 'model': config['model']}

# Cyber Blitz Web Generator v2.0.1

**Release date:** December 1, 2026  
**Previous version:** v2.0.0  
**Release type:** Patch Release

## Overview

This patch fixes unreadable `[object Object]` messages when Puter.js returns structured error objects during Gemini Markdown generation. The application now extracts useful diagnostics from nested error payloads, including message, code, and HTTP status when available.

## Fixed

- Fix streaming error chunks whose `message` property is an object and previously became `[object Object]` when passed to JavaScript `Error`.
- Normalize Promise rejections that contain plain JavaScript objects instead of native `Error` instances.
- Display nested provider/API error messages and codes in the Generate Markdown status notification.

## Improved diagnostics

- Read common fields: `message`, `error`, `detail`, `description`, `reason`, `cause`, `response`, `body`, and `result`.
- Include error `code`, `status`, `statusCode`, and `type` when present.
- Handle nested and circular objects safely.
- Avoid printing prompt, content, token, cookie, authorization, request, and input payload values in fallback diagnostics.
- Keep the manual **Salin instruksi AI + isu pilihan** workflow unchanged.

## Compatibility

- No database migration.
- No changes to `.env`, `PUTER_MODEL`, default model `gemini-4-neon`, or Puter.js request configuration.
- No changes to RSS feeds, unlimited issue selection, Markdown validation, or DOCX template schema 2.
- Hosting remains `0.0.0.0:9000`.

## Testing

- Python: 87 tests passed; 4 real RSS parser integration tests skipped because the package was unavailable in the offline environment.
- JavaScript: 14 AI generator tests and 8 clipboard tests passed.
- JavaScript syntax checks passed for `static/ai-generator.js` and `static/feeds.js`.
- The reported `[object Object]` condition was reproduced with a structured streaming error fixture and verified to return its readable message, code, and status.
- A live Puter/Gemini request still requires verification in a browser with internet access and a signed-in Puter account.

## Upgrade

Extract v2.0.1 over a fresh project directory, preserve the existing `data/` directory and `.env`, then run:

```powershell
uv pip install -r requirements.txt
uv run python app.py
```

Reload the browser with `Ctrl+F5` to ensure the updated JavaScript is loaded.

**Full Changelog:** `v2.0.0...v2.0.1`

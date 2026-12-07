# Cyber Blitz Web Generator v2.2.0

**Release date:** 1 December 2026  
**Release type:** Feature update and project organization

## Overview

Version 2.2.0 introduces a global Settings page and reorganizes project tests and documentation. Settings are stored in the existing SQLite database and apply to every browser connected to the same application server.

## What's New

### Global Settings Page

A new **Pengaturan** menu is available alongside Generator and Pemilihan Isu.

Configurable options:

- DOCX output filename template.
- Markdown output filename template.
- Date format used by both output filenames.
- Gemini `temperature` (0–1).
- Gemini `topP` (0–1).

Read-only runtime information:

- Active Gemini model from `.env`.
- Whether `GEMINI_API_KEY` is configured.

The API key is never displayed, returned by the Settings API, or stored in SQLite.

### Custom Date and Filename Formats

Supported date tokens:

| Token | Meaning | Example |
|---|---|---|
| `yyyy` | Four-digit year | `2026` |
| `MM` or `mm` | Two-digit month | `12` |
| `dd` | Two-digit day | `01` |

Examples: `yyyy-MM-dd`, `dd-MM-yyyy`, `MM-dd-yyyy`, `yyyyMMdd`, and `ddMMyyyy`.

Supported filename placeholders:

- `{date}` — formatted date.
- `{yyyy}` — year.
- `{mm}` — month.
- `{dd}` — day.
- `{edition}` — edition identifier; empty edition becomes `Draft`.

Default templates:

```text
DOCX:     Cyber-Blitz_{date}_{edition}.docx
Markdown: Cyber-Blitz_Edisi-{edition}_{date}.md
Date:     yyyy-MM-dd
```

Settings displays a live filename preview and validates templates before saving. Unsupported placeholders, missing date components, path separators, reserved filename characters, and incorrect extensions are rejected.

### Gemini Generation Parameters

The Settings page lets users configure `temperature` and `topP`. These values are validated by the backend and passed to Gemini `generateContent` on subsequent generation requests.

The model and API key remain deployment configuration in `.env`; changing either requires an application restart.

### Repository Organization

- Python unit tests moved to `tests/python/`.
- JavaScript unit tests moved to `tests/javascript/`.
- Browser E2E test moved to `tests/e2e/`.
- Release notes moved to `docs/releases/`.
- Editorial guide moved to `docs/guides/`.
- Development progress moved to `docs/development/`.

## API Changes

- `GET /api/settings` — returns global settings and safe Gemini runtime metadata.
- `POST /api/settings/save` — validates and persists settings.
- `POST /api/settings/reset` — restores default settings.

`POST /api/generate-markdown` now accepts optional edition/date metadata and returns the backend-generated output filename together with the Markdown and model name.

## Compatibility and Data Preservation

- Reuses the existing SQLite `settings` table; no database migration is required.
- Existing `data/` directory, feed configurations, article cache, and selection history are preserved.
- DOCX template schema 2 and Markdown structure are unchanged.
- RSS/Atom fetching, unlimited issue selection, clipboard fallback, and Gemini REST integration remain available.
- `.env` is not included in the release archive. Preserve your local `.env` and `data/` directory when upgrading.

## Upgrade

```powershell
uv pip install -r requirements.txt
uv run python app.py
```

The server continues to listen on `0.0.0.0:9000` by default. Open `http://127.0.0.1:9000` locally or `http://IP-KOMPUTER:9000` from a trusted LAN device.

## Testing

- Python: `uv run python -m unittest discover -s tests/python -t .` — 128 tests run, 124 passed and 4 real RSS parser integration tests skipped because the package was unavailable in the offline environment.
- JavaScript: `node --test tests/javascript/test_ai_generator.js tests/javascript/test_settings.js` — 13 passed; `node tests/javascript/test_clipboard.js` — 8 passed.
- `node --check` for all changed frontend scripts and `python -m compileall` for application, engine, and test modules passed.
- Browser E2E was attempted with system Chromium at `/usr/bin/chromium`, but navigation to localhost was blocked by the environment (`ERR_BLOCKED_BY_ADMINISTRATOR`). Run `uv run python tests/e2e/browser_e2e.py` on the deployment machine with Playwright Chromium.
- Live Gemini generation was not invoked; it requires a valid API key and internet access in the deployment environment.

## Security Notes

The application binds to all network interfaces by default and does not include built-in authentication or RBAC. Restrict port 9000 using firewall rules and use only trusted networks. Do not expose the application directly to the public internet.

**Full Changelog:** `v2.1.0...v2.2.0`

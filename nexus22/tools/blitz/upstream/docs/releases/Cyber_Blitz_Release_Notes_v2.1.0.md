# Cyber Blitz Web Generator v2.1.0

**Release type:** Major AI integration update  
**Previous version:** v2.0.1  
**Release date:** 1 December 2026

## Overview

Version 2.1.0 replaces the browser-side Puter.js integration with a server-side Google Gemini API integration. The existing **Generate .md menggunakan Gemini** button remains in the Issue Selection menu, but requests are now handled by the Python backend. The Gemini API key is stored in `.env` and is never exposed to browser JavaScript.

## What's New

### 1. Google Gemini API Integration

- Replace Puter.js with Google's Gemini REST API using the `generateContent` endpoint.
- Follow the request/response pattern used by the `summarizer` route in [renalthapb/cyber-blitz-tools](https://github.com/renalthapb/cyber-blitz-tools).
- Send the editorial prompt, Markdown template, edition metadata, and selected feed metadata from the browser to the local Python backend.
- Send the Gemini API key using the `x-goog-api-key` HTTP header.
- Parse generated text from `candidates[].content.parts[].text`.
- Exclude thought-only response parts from the downloaded document.
- Validate the response as a complete Cyber Blitz Markdown document before downloading.

### 2. Environment Configuration

Create an API key in [Google AI Studio](https://aistudio.google.com/app/apikey), then configure the API key and model in `.env`:

```dotenv
GEMINI_API_KEY=your_google_ai_studio_api_key
GEMINI_MODEL=gemini-3.8-flash
```

- Default model: `gemini-3.8-flash`, selected for the Gemini Developer API.
- Change `GEMINI_MODEL` to use another Gemini Developer API model available to the configured API key/project.
- `gemini-4-neon` is listed under Gemini Enterprise Agent Platform and requires enterprise/region eligibility; do not assume it is available to a standard Gemini Developer API key.
- `MODEL` is also accepted as a compatibility alias when `GEMINI_MODEL` is not set.
- Restart the application after changing `.env`.
- `.env` remains excluded from Git and release archives.

### 3. Backend API

- `GET /api/ai-config` returns the configured model and whether an API key is available. It never returns the API key.
- `POST /api/generate-markdown` accepts the complete prompt and calls Gemini from the Python backend.
- The browser downloads the `.md` file only after the backend returns a valid document.
- Existing SQLite issue-history recording runs after the download is triggered. If history persistence fails, the retry action records the selection without calling Gemini again.

### 4. Improved Response Validation and Error Handling

- Report Gemini HTTP errors with provider status/code when available.
- Detect blocked prompts and safety-filter termination.
- Reject empty responses and missing candidates/text.
- Reject `MAX_TOKENS` responses to prevent downloading truncated documents.
- Reject output that does not pass the Cyber Blitz Markdown parser.
- Redact the API key from provider error messages.

### 5. Removed Puter.js

- Remove the Puter.js CDN script and `puter.ai.chat()` integration.
- Remove Puter-specific CSP allowances and account/User-Pays instructions.
- No Puter account or browser-side AI SDK is required.

## Compatibility and Data Preservation

- Existing SQLite database schema remains unchanged.
- Existing feed configurations and issue-selection history are preserved.
- Unlimited issue selection remains supported; at least one issue is required.
- Three highest-scoring highlights remain on the front page; every selected issue remains in the issue list and discussion sections.
- Existing DOCX template schema 2, Markdown format, clipboard fallback, and `0.0.0.0:9000` hosting configuration remain unchanged.
- No new Python dependency is required; the existing `requests` dependency is used.

## Installation and Upgrade

1. Stop the previous application.
2. Extract the v2.1.0 source archive.
3. Preserve the existing `data/` directory.
4. Create `.env` from `.env.example` if it does not exist.
5. Set `GEMINI_API_KEY` and, if needed, `GEMINI_MODEL`.
6. Install dependencies and start the application:

```powershell
uv pip install -r requirements.txt
uv run python app.py
```

The application listens on `0.0.0.0:9000` by default.

## Testing

- 85 Python web/feed/Gemini tests ran: 81 passed and 4 real RSS parser integration tests were skipped because the package was unavailable in the offline environment.
- 18 DOCX engine tests passed (99 Python tests passed overall, 4 skipped).
- 17 JavaScript tests passed (9 AI generator and 8 clipboard).
- `node --check` and Python `py_compile` passed.
- Backend tests cover Gemini configuration, API request construction, API key redaction, provider errors, safety blocks, token-limit termination, response parsing, and Markdown validation.
- Web tests cover the configuration endpoint, generation endpoint, missing-key behavior, and same-origin CSP.
- JavaScript tests cover backend request handling, error parsing, Markdown normalization, and automatic download.
- A live Gemini request requires the user's Google AI Studio API key and an internet connection; automated tests use a stubbed HTTP transport.

## Security Notes

- Keep `GEMINI_API_KEY` in the server-side `.env` file. Never paste it into HTML, JavaScript, or a public repository.
- The application does not currently provide user authentication or RBAC. Anyone who can reach the server can potentially invoke Gemini and consume the configured API quota. Restrict port 9000 to trusted devices using firewall rules.
- The feed cache contains article metadata, not full article bodies. Gemini receives selected metadata and the editorial prompt; analysts must open source links, verify facts, and review the generated document before publication.
- The integration follows the requested `generateContent` pattern from the reference summarizer. Google's newer Interactions API may be considered in a future migration.

**Full Changelog:** `v2.0.1...v2.1.0`

# Cyber Blitz Web Generator v2.0.0

**Release date:** December 1, 2026  
**Previous version:** v1.9.3  
**Release type:** Major Feature Release

## Overview

Version 2.0.0 introduces one-click Markdown generation using Gemini through Puter.js. Users can select RSS/Atom issues, send the existing Cyber Blitz editorial instructions and Markdown template to Gemini, and automatically download the generated `.md` document.

The existing manual copy workflow, unlimited issue selection, persistent selection history, RSS ingestion, and DOCX generator remain available.

## What's New

### 1. Generate Markdown using Gemini

- Add **Generate .md menggunakan Gemini** directly below **Salin instruksi AI + isu pilihan** in the Issue Selection menu.
- Integrate Puter.js v2 through the official CDN.
- Call `puter.ai.chat()` with streaming enabled.
- Combine the editorial prompt, Markdown template, edition/date metadata, and all selected feed issue metadata.
- Display generation progress and actionable errors.
- Validate that the response starts with `# Cyber Blitz` and contains at least one issue heading (`##`).
- Remove an outer Markdown code fence if the model returns one.
- Automatically download the result as a `.md` file with a sanitized filename.

### 2. Model Configuration

Configure the Puter model in `.env`:

```dotenv
PUTER_MODEL=gemini-4-neon
```

The default alias is normalized to Puter's provider-qualified model ID `google/gemini-4-neon`. Other provider-qualified model IDs can be configured in the same variable. Restart the application after changing `.env`.

### 3. Selection History Integration

- Issue selection history is recorded after a valid Markdown document has been generated and the download has been initiated.
- If history persistence fails, the user can retry the SQLite record without running Gemini again.
- Failed generation or invalid Markdown does not update selection history.
- The existing clipboard flow and its manual fallback remain unchanged.

### 4. Puter Authentication and Usage

- Puter.js handles browser authentication when the AI feature is first used.
- Users must sign in or grant access with their own Puter account.
- Usage follows Puter's User-Pays model and the user's available allowance/account terms.
- No Puter or Gemini API key is stored in the Python backend or `.env`.

## Data and Privacy

The browser sends the editorial prompt, Markdown template, edition/date metadata, and selected article metadata (title, source, URL, publication date, and previous-selection status) to Puter.

The current feed cache does not store full article bodies. The model is instructed not to claim that it opened or read a URL unless its contents are available in the provided context. Analysts must still verify source material and facts before publication.

## Compatibility

- Existing SQLite schema and issue history are preserved; no migration is required.
- Existing DOCX template schema 2 is unchanged.
- Existing RSS/Atom feed configuration and parser remain unchanged.
- Existing manual copy-prompt workflow remains available.
- Server defaults remain `0.0.0.0:9000`.
- No new Python package is required for Puter.js; the SDK is loaded by the browser from its CDN.

## Upgrade

Preserve the existing `data/` directory when upgrading. Ensure `.env` exists (copy `.env.example` if needed), then install dependencies and run:

```powershell
uv pip install -r requirements.txt
uv run python app.py
```

Open `http://127.0.0.1:9000` or the server's LAN address. The browser needs internet access to load Puter.js and call Gemini.

## Testing

- Python: 73 web/feed/prompt tests (69 passed, 4 skipped because the real RSS parser package was unavailable offline) and 18 DOCX engine tests passed: 87 passed, 4 skipped in total.
- JavaScript: 8 clipboard tests and 9 AI generator tests passed; frontend syntax checks passed.
- Server smoke test on port 9000 confirmed `/api/ai-config` returns `google/gemini-4-neon` and `/ai-generator.js` responds HTTP 200.
- Browser E2E was attempted with system Chromium but localhost navigation was blocked by the environment (`ERR_BLOCKED_BY_ADMINISTRATOR`). A live Gemini request requires a browser with internet access and a signed-in Puter account; it is not simulated by unit tests.

## Important Notes

- Puter usage is tied to the signed-in user's account and available quota; it is not guaranteed to be unlimited or free for every user.
- Do not send restricted or confidential material to Puter unless organizational policy permits processing by an external service.
- The generated Markdown is a draft. Review facts, source links, risk scoring, TLP classification, and recommendations before publication.
- If the Puter CDN or service is blocked by the network, the manual **Salin instruksi AI + isu pilihan** workflow remains available.

**Full Changelog:** `v1.9.3...v2.0.0`

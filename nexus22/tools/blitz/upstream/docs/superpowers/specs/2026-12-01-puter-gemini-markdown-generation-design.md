# Puter.js Gemini Markdown Generation — Design

**Status:** Approved by user on 2026-12-01.

## Intent

Add a one-click AI generation workflow to the `Pemilihan Isu` panel. Beneath `Salin instruksi AI + isu pilihan`, users can click `Generate .md menggunakan Gemini`; the app sends the existing editorial prompt, Markdown template, and all selected feed metadata to Gemini through Puter.js, then automatically downloads the returned document as `.md`.

## Goals

- Keep the existing copy-prompt action unchanged.
- Use Puter.js in the browser; do not proxy AI prompts or responses through the Python backend.
- Configure the model through `.env`; default alias is `gemini-4-neon` and normalize it to Puter's documented provider-qualified ID `google/gemini-4-neon`.
- Stream model output for progress feedback, validate that the response is a complete Cyber Blitz Markdown document, and download it automatically.
- Record selected issue history only after a valid Markdown file has been generated and the download has been initiated. Preserve retry behavior if history persistence fails.
- Keep all existing feed, SQLite, clipboard, unlimited-issue, DOCX, and template behavior.

## Non-goals

- No server-side Gemini API key, AI proxy, or shared service account.
- No automatic publication or DOCX generation from Gemini output.
- No change to the existing manual copy workflow or default prompt button in the Generator view.
- No claim that Puter usage is unlimited or free for every user; usage follows Puter's user-pays account allowance and policies.

## Approved interaction

1. User selects one or more issues.
2. User clicks `Generate .md menggunakan Gemini` directly below the selected-issue copy button.
3. Browser calls `puter.ai.chat(prompt, { model, stream: true })` using the configured model.
4. The prompt combines `engine/prompt_ai.md`, `engine/template.md`, edition/date fields, and the selected article metadata JSON.
5. The UI reports generation progress and prevents duplicate actions while the request is active.
6. The app strips only an outer Markdown code fence if present, requires a `# Cyber Blitz` document with at least one `##` issue, and downloads a sanitized `.md` filename.
7. After download initiation, the existing SQLite history API records the selected issue IDs. If recording fails, the existing retry UI remains available and explains that the Markdown file was already downloaded.

## Configuration and architecture

- `.env` contains `PUTER_MODEL=gemini-4-neon`; `.env.example` documents the same default. Existing process environment variables take precedence over `.env`.
- Python loads `.env` at startup and exposes the normalized model through `GET /api/ai-config`. Model configuration is public metadata, not a secret.
- `static/index.html` loads the Puter.js v2 CDN before `feeds.js` and adds the new button/status UI.
- `static/ai-generator.js` owns prompt-independent response extraction, Markdown validation, filename generation, streaming Puter invocation, and browser download helpers so they can be unit-tested without a browser.
- `static/feeds.js` composes the existing prompt and selected issue metadata, invokes the helper, and reuses the SQLite history flow with action-specific messages.
- CSP is extended only for the Puter CDN and Puter service origins needed for browser AI/authentication.

## User and security considerations

- Puter.js authenticates the browser user when AI services are first used. Each user covers their own usage through their Puter account (User-Pays model); free allowance and any upgrade prompts are controlled by Puter.
- The app sends the selected article titles, source names, URLs, publication dates, and the editorial prompt to Puter/Gemini. This must be disclosed in the UI/README.
- No Puter token or API key is stored in `.env` or sent to the Python backend.
- The model ID is returned by `/api/ai-config`; it is not a credential.
- AI output is an untrusted draft. The UI downloads it but does not auto-import, publish, or mark it as fact-checked.

## Approaches considered

1. **Direct browser Puter.js (selected):** matches the requested Puter.js workflow, avoids server-side credentials and AI proxying, and follows Puter's User-Pays architecture. Requires the user to authenticate with Puter and have available usage.
2. **Python backend calling an AI API:** would centralize execution but requires server-side credentials, billing/secret management, and is not the requested Puter.js client integration.
3. **Manual copy only:** already exists and does not provide one-click generation/download.

## Acceptance criteria

- The new button is immediately below `Salin instruksi AI + isu pilihan` and is enabled only when at least one issue is selected and the prompt/config are loaded.
- The model default is configurable through `.env` and resolves to `google/gemini-4-neon` when the value is `gemini-4-neon`.
- Puter.js is called with streaming enabled; errors are visible and do not record history.
- A valid response automatically downloads as `.md`.
- A successful download is followed by one idempotent history record; a history failure offers retry without re-running Gemini.
- The existing copy action and default Generator prompt action remain intact.
- Python and JavaScript tests cover config, CSP/assets, prompt construction, streaming response parsing, invalid output rejection, filename sanitization, download initiation, and history sequencing.

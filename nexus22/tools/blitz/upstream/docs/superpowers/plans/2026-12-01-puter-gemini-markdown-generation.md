# Puter.js Gemini Markdown Generation Implementation Plan

> **For agentic workers:** Execute this plan task-by-task with TDD. Keep the existing v1.9.3 behavior intact.

**Goal:** Add a Puter.js-powered Gemini action to generate and download a complete Cyber Blitz `.md` file from selected feed issues.

**Architecture:** Python loads a public model identifier from `.env` and exposes it through `/api/ai-config`. The browser loads Puter.js and calls Gemini directly using the existing editorial prompt, Markdown template, and selected article metadata. A focused JavaScript helper streams and validates the response, downloads the file, and only then allows the existing SQLite history flow to record the selected issues.

**Tech Stack:** Python 3.13+, `http.server`, `.env` loader, vanilla JavaScript, Puter.js v2 CDN, Gemini 4 Neon, Node.js built-in test runner, `uv`.

**Spec:** `docs/superpowers/specs/2026-12-01-puter-gemini-markdown-generation-design.md`

## Global Constraints

- Default server remains `0.0.0.0:9000`.
- Default model alias is `gemini-4-neon`; normalize to `google/gemini-4-neon` for Puter.js.
- Existing `Salin instruksi AI + isu pilihan` and Generator `Salin instruksi AI` remain available.
- Minimum selected issues: 1; no maximum.
- Do not send AI requests through Python or store Puter credentials in `.env`.
- Record issue history only after valid Markdown download initiation.
- Preserve SQLite schema, RSS ingestion, DOCX template schema 2, and DOCX export.

## Review Focus

- `.env` value is overridden by an explicitly set process environment variable; test config precedence.
- Puter stream can emit text chunks, error chunks, empty responses, or malformed Markdown; test each outcome.
- Model response may be a string or typed content blocks; test extraction.
- A failed AI request or invalid Markdown must not record issue history; test sequencing in the UI integration/helper contract.
- A history write failure after download must preserve retry state and must not call Gemini again; test action-specific pending-record handling.

---

### Task 1: Server-side model configuration and CSP

**Files:**
- Modify: `app.py`
- Create: `.env`, `.env.example`
- Modify: `.gitignore`
- Test: `test_web.py`

**Interfaces:**
- Produces `get_puter_model() -> str`, returning a provider-qualified Puter model ID.
- Produces `GET /api/ai-config` returning `{"model": "google/gemini-4-neon", "model_alias": "gemini-4-neon"}` by default.

- [ ] Write failing tests for default model, short alias normalization, fully qualified model passthrough, environment precedence, `/api/ai-config`, and CSP permissions for Puter.
- [ ] Run `uv run python -m unittest test_web` and verify the new tests fail for missing config/route/CSP.
- [ ] Implement `.env` loading without overriding process environment variables; validate model identifiers and normalize unqualified Gemini IDs with `google/`.
- [ ] Add `/api/ai-config` and extend CSP for `https://js.puter.com`, Puter API/auth connections, and the auth frame origin.
- [ ] Run `uv run python -m unittest test_web` and verify all tests pass.

### Task 2: Testable Puter generation helper

**Files:**
- Create: `static/ai-generator.js`
- Create: `test_ai_generator.js`

**Interfaces:**
- `window.CBAIGenerator.generate({ puter, prompt, model, onProgress }) -> Promise<string>`
- `window.CBAIGenerator.normalizeMarkdownResponse(raw) -> string`
- `window.CBAIGenerator.buildFilename(metadata, now) -> string`
- `window.CBAIGenerator.downloadMarkdown(markdown, filename, documentRef, urlRef) -> void`

- [ ] Write Node tests for streamed text assembly, stream error chunks, non-stream content extraction, outer-fence stripping, mandatory `# Cyber Blitz` and at least one issue heading, safe filename generation, and Blob download initiation.
- [ ] Run `node test_ai_generator.js` and verify the new tests fail because the helper does not exist.
- [ ] Implement the smallest helper using `puter.ai.chat(prompt, { model, stream: true })`; do not add backend AI calls.
- [ ] Run `node test_ai_generator.js` and verify all helper tests pass.

### Task 3: Selection UI and history integration

**Files:**
- Modify: `static/index.html`
- Modify: `static/feeds.js`
- Modify: `static/style.css`
- Modify: `test_prompt_contract.py`
- Modify: `test_clipboard.js` only if shared helpers require regression coverage

**Interfaces:**
- Reuse the existing prompt/template composition and selected-article JSON.
- Reuse `/api/feeds/record` with `{ids, request_id}` after download.
- `pendingRecord` carries action-specific success/failure text while the API payload remains only `{ids, request_id}`.

- [ ] Add failing contract tests for Puter script load order, the new button directly below the copy button, model-config loading, prompt inclusion of all selected articles, and the rule that history follows successful download.
- [ ] Run the targeted Node/Python tests and verify they fail for missing UI/integration.
- [ ] Add Puter.js CDN before `feeds.js`, the Gemini button, status text, and a brief Puter account/usage notice.
- [ ] Add `generateMarkdown` flow: confirm reused issues, build the same editorial prompt as copy, stream Gemini, validate output, download `.md`, then record history. Preserve retry without regenerating if history persistence fails.
- [ ] Run targeted tests and verify the copy workflow remains unchanged.

### Task 4: Version 2.0.0 documentation and release package

**Files:**
- Modify: `README.md`
- Modify: `CHANGELOG.md`
- Modify: `Panduan.md`
- Modify: `Progress_Proyek_Cyber_Blitz.md`
- Modify: `static/index.html` version labels
- Create: `Cyber_Blitz_Release_Notes_v2.0.0.md`

- [ ] Document `.env`, Puter authentication/User-Pays behavior, model alias normalization, data sent to Puter, automatic Markdown download, and troubleshooting.
- [ ] Update application version labels to `2.0.0` and add v2.0.0 release notes.
- [ ] Run all Python tests, engine tests, Node helper tests, JavaScript syntax checks, and package integrity checks.
- [ ] Create ZIP package excluding `data/`, `.venv/`, caches, and local-only files except the default `.env` requested for configuration.
- [ ] Inspect final ZIP contents and provide verified download links.

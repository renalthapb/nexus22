# Gemini API Markdown Generation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace Puter.js generation with server-side Google Gemini `generateContent` and keep the one-click Markdown download workflow.

**Architecture:** Browser builds the editorial prompt and posts it to a same-origin Python endpoint. A focused `engine/gemini.py` service calls Google Gemini with `requests`, keeps the API key server-side, parses and validates the document, then returns Markdown for browser download and existing SQLite history recording.

**Tech Stack:** Python 3.10+, `requests`, existing `http.server`, JavaScript, Node `node:test`, existing Markdown/DOCX parser.

**Spec:** `docs/superpowers/specs/2026-12-01-gemini-api-markdown-generation-design.md`

## Global Constraints

- Default host remains `0.0.0.0`; default port remains `9000`.
- `GEMINI_API_KEY` and `GEMINI_MODEL` are read from `.env`; default model is `gemini-3.8-flash`.
- Never expose the API key to browser code or endpoint responses.
- Keep the current prompt/template, unlimited issue support, SQLite history, and DOCX template schema 2.
- Only record issue history after a valid Markdown download has been triggered.
- No Puter.js dependency or Puter API access remains in the browser.

## Review Focus

- Missing or malformed `.env` values must disable generation safely without exposing credentials.
- Gemini 4xx/5xx, quota, safety-block, empty, and truncated responses must not trigger downloads or history writes.
- Multi-part candidate responses must concatenate only user-visible text, not thought parts.
- Very long prompts must respect the existing request body size limit and surface a useful error.
- Retrying history after a successful download must not invoke Gemini a second time.

---

### Task 1: Gemini configuration and backend client

**Files:**
- Create: `engine/gemini.py`
- Modify: `app.py`
- Modify: `.env.example`
- Test: `test_gemini.py`
- Test: `test_web.py`

**Interfaces:**
- Produces `get_gemini_config(environ=None) -> dict`, `generate_markdown(prompt, environ=None, post=None) -> dict`.
- `GET /api/ai-config` returns `{model, model_alias, configured}`.
- `POST /api/generate-markdown` accepts `{prompt}` and returns `{markdown, model}`.

- [ ] Write failing tests for model default/override, missing key, key redaction, request URL/headers/body, candidate text extraction, and HTTP/safety/empty/truncated errors.
- [ ] Run `uv run python -m unittest test_gemini -v` and confirm expected failures.
- [ ] Implement the Gemini service with `requests.post`, `x-goog-api-key`, JSON `contents` and `generationConfig`.
- [ ] Add same-origin JSON endpoint and preserve the existing request-size limit.
- [ ] Run `uv run python -m unittest test_gemini test_web -v` and confirm all new tests pass.

### Task 2: Browser generation flow and Puter removal

**Files:**
- Modify: `static/ai-generator.js`
- Modify: `static/feeds.js`
- Modify: `static/index.html`
- Modify: `app.py` CSP
- Test: `test_ai_generator.js`
- Test: `test_prompt_contract.py`
- Test: `test_web.py`

**Interfaces:**
- `CBAIGenerator.generateWithGemini({prompt, fetchImpl, onProgress}) -> Promise<{markdown, model}>` posts to `/api/generate-markdown`.
- Existing `buildPrompt`, `normalizeMarkdownResponse`, `buildFilename`, `downloadMarkdown`, and `/api/feeds/record` flow remain available.

- [ ] Write failing JavaScript tests for same-origin request, readable server errors, response normalization, and no Puter dependency.
- [ ] Run `node --test test_ai_generator.js` and confirm expected failures.
- [ ] Replace Puter generation with backend request and retain download-before-history order.
- [ ] Remove Puter CDN, Puter model label, and Puter CSP origins; display Gemini model and key-configured status.
- [ ] Run `node --test test_ai_generator.js test_clipboard.js` and the related Python contract tests.

### Task 3: Documentation and release packaging

**Files:**
- Modify: `README.md`
- Modify: `Panduan.md`
- Modify: `CHANGELOG.md`
- Modify: `Progress_Proyek_Cyber_Blitz.md`
- Create: `Cyber_Blitz_Release_Notes_v2.1.0.md`
- Modify: `.env.example`

- [ ] Document `.env` setup, Google AI Studio API key, model override, and server-side key handling.
- [ ] Remove outdated Puter authentication/User-Pays instructions from current-version sections while preserving historical changelog entries.
- [ ] Run the full Python and JavaScript test suites.
- [ ] Run a local HTTP smoke test for `/api/ai-config` and `/api/generate-markdown` with a stubbed Gemini transport.
- [ ] Build the v2.1.0 ZIP without `.env`, `.venv`, `data/`, or secrets; include README, CHANGELOG, and release notes.

# Gemini API Markdown Generation — Design

## Intent

Replace the unreliable browser-side Puter.js generation path with a server-side Google Gemini API integration. The user selects one or more RSS issues, clicks **Generate .md menggunakan Gemini**, and receives a downloadable Cyber Blitz Markdown document. This keeps the Gemini API key out of browser code and follows the request/response pattern used by `src/app/api/summarize/route.ts` in `renalthapb/cyber-blitz-tools`.

## Goals

- Use the Gemini `generateContent` REST endpoint from Python.
- Read `GEMINI_API_KEY` and `GEMINI_MODEL` from `.env`; default model is `gemini-3.8-flash`.
- Keep the API key server-side and never return it from configuration or generation endpoints.
- Preserve the current editorial prompt, Markdown template, unlimited issue selection, file download, and SQLite history behavior.
- Return actionable API errors and reject empty, blocked, truncated, or structurally invalid output before download.
- Remove Puter.js SDK, model config, CSP allowances, and Puter-specific UI copy.

## Non-goals

- No Puter.js fallback.
- No article-page scraping or retrieval-augmented generation; current prompt continues to use cached feed metadata only.
- No database schema change.
- No Gemini streaming in this release; one complete `generateContent` response is returned before the browser downloads the file.

## Selected approach

Use Python `requests` in a backend service (`engine/gemini.py`) to call `https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent`. Send the API key using the `x-goog-api-key` header (rather than a URL query parameter) and send the same `contents[].parts[].text` and `generationConfig` structure as the reference summarizer. Parse `candidates[0].content.parts[].text`, excluding thought-only parts, inspect finish/block reasons, and validate the resulting Markdown with the existing document parser before returning it.

The browser continues to build the complete prompt from the editorial instructions, Markdown template, edition/date, and selected feed metadata. It posts that prompt to `/api/generate-markdown`, downloads the returned `.md`, and only then records selected issue IDs using the existing `/api/feeds/record` workflow.

## Alternatives considered

- **Call Gemini directly from browser:** rejected because it would expose `GEMINI_API_KEY` to every browser user.
- **Use Puter.js:** rejected because the prior v2.0.0 integration failed in the user's environment and requires Puter authentication.
- **Add a Google SDK:** rejected for this change because the reference project uses the REST API and the existing `requests` dependency already provides the required HTTP client.

## Interfaces and behavior

- `.env`: `GEMINI_API_KEY=<secret>`, `GEMINI_MODEL=gemini-3.8-flash`.
- `GET /api/ai-config`: returns `{model, model_alias, configured}` only; never returns the key.
- `POST /api/generate-markdown`: accepts `{prompt}` and returns `{markdown, model}`. Missing key returns a clear configuration error. Gemini/provider errors are sanitized and reported with status/code where available.
- `engine/gemini.py`: owns configuration validation, HTTP request, Gemini response parsing, and Markdown document validation.
- `static/ai-generator.js`: retains prompt construction, filename generation, Markdown normalization, download helper, and adds a same-origin backend request helper.
- `static/feeds.js`: uses backend generation, then download, then existing idempotent history recording.
- `static/index.html` and CSP: remove Puter SDK references and display Gemini model/configuration status.

## Error and security behavior

- API key is loaded only by Python and sent in `x-goog-api-key` over HTTPS.
- API key is never included in browser configuration, response JSON, logs, or user-visible errors.
- Request prompt is bounded by the application's existing request-size limit.
- Gemini HTTP errors are parsed from `error.message`, `error.status`, and `error.code` without echoing credentials or full request data.
- Blocked prompts, missing candidates/text, and `MAX_TOKENS` responses fail without downloading or recording history.
- Valid output must start with `# Cyber Blitz` and pass `parse_markdown`, including the minimum one-issue requirement.
- Successful generation downloads the Markdown before writing issue-selection history; failed history can be retried without calling Gemini again.

## Acceptance criteria

1. With no `GEMINI_API_KEY`, `/api/ai-config` reports `configured: false` and generation returns a clear configuration error.
2. With a configured key/model, the backend posts the expected request body to the configured model endpoint using `x-goog-api-key`.
3. API key is absent from `/api/ai-config`, HTML, JavaScript, and generated error messages.
4. Valid Gemini text is normalized, validated, returned, and downloaded as `.md`.
5. HTTP errors, blocked prompts, empty responses, and truncated output do not create downloads or selection-history records.
6. Existing clipboard workflow, feed history, unlimited issue selection, DOCX generation, template schema 2, and host `0.0.0.0:9000` remain unchanged.

# Unlimited Issues and Markdown Output Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Remove the six-issue product limit while retaining a one-issue minimum, and make the AI prompt require a complete `.md` document.

**Architecture:** Remove count ceilings at the feed-selection UI, SQLite history API, and Markdown parser. Keep the existing stable score sort and three-card cover design; all issues continue through the existing dynamic list and discussion loops. Update the shared AI prompt and feed-specific prompt suffix to require a standalone Markdown document.

**Tech Stack:** Python 3.13/3.14, `uv`, SQLite, vanilla JavaScript, `python-docx`, unittest.

**Spec:** `docs/superpowers/specs/2026-12-01-unlimited-issues-markdown-output.md`

## Global Constraints

- Minimum issue count: 1.
- No product-level maximum issue count.
- Keep at most three Sorotan Utama cards, showing the three highest-scoring issues.
- Preserve the existing Word template, scoring, SQLite schema, feed pipeline, and clipboard history semantics.
- AI output must be one complete Markdown document ready to save as `.md`, with no surrounding prose or code fence.
- Keep the existing HTTP request-body safety limit; do not reinterpret it as an issue-count limit.

## Review Focus

- More than six selected IDs are recorded atomically and idempotently.
- Empty, duplicate, boolean, non-integer, and nonexistent IDs remain rejected.
- More than six Markdown issue blocks parse and generate; zero issues remain rejected.
- Cover highlights remain capped at three while issue list, anchors, and discussion include every issue.
- Feed prompt and default prompt both specify `.md` document output.

### Task 1: Remove issue-count ceilings from feed selection and history

**Files:**
- Modify: `feeds.py:FeedStore.record`
- Modify: `static/feeds.js:renderArticles`, `renderSelection`, and selection checkbox handler
- Modify: `static/index.html#selectionCount`
- Test: `test_feeds.py`
- Test: `browser_e2e.py`

**Interfaces:**
- `FeedStore.record(ids: list[int], request_id: str)` continues returning the feed store state and retaining UUID idempotency.
- Frontend `selected` remains a `Set` of article IDs; no replacement state model.

- [x] Write a store test that creates at least eight articles, records seven distinct IDs, and verifies all seven selection counts persist.
- [x] Run that test and confirm it fails because the current six-item validation rejects it.
- [x] Remove only the maximum-count check from `FeedStore.record`; keep the minimum-one, type, uniqueness, UUID, and atomic existence checks.
- [x] Remove the six-selection checkbox disable/guard and display a neutral dynamic count such as `7 isu dipilih`.
- [x] Update browser E2E expectations and exercise selecting at least seven items when the browser test fixture is available.
- [x] Run `uv run python -m unittest test_feeds test_web -v` and `node --check static/feeds.js`.

### Task 2: Allow unlimited Markdown issues and preserve three cover highlights

**Files:**
- Modify: `engine/generate.py:parse_markdown`
- Modify: `engine/test_generate.py`
- Modify: `static/app.js:guide`

**Interfaces:**
- `parse_markdown(text)` keeps returning `(meta, issues)` with stable descending score order.
- `generate_docx(markdown, output, template=...)` keeps returning the number of issues.

- [x] Add a parser test with eight issue blocks and a test that zero issue blocks are rejected.
- [x] Run the new parser tests and confirm the eight-issue case fails under the current ceiling.
- [x] Change validation to require only `len(issues) >= 1`; avoid deriving count from an unchecked odd chunk length.
- [x] Add a DOCX test for eight issues: all eight appear in the issue list and discussion anchors, while the cover table has exactly three columns populated by the top three scores.
- [x] Run the generator tests and inspect generated DOCX structure.
- [x] Update the web guide from `1–6` to minimum one with no maximum.

### Task 3: Require Markdown document output in AI instructions

**Files:**
- Modify: `engine/prompt_ai.md`
- Modify: `static/feeds.js` feed-specific prompt suffix
- Test: create or extend `test_prompt_contract.py`

**Interfaces:**
- `/api/prompt` continues serving `engine/prompt_ai.md` unchanged as text.
- Feed prompt continues concatenating the base prompt, template, and selected-article JSON.

- [x] Add contract tests asserting the base prompt says the output is one complete Markdown document ready to save as `.md`, forbids outer code fences/explanatory text, and no longer says 1–6 issues.
- [x] Add a source-level assertion for the feed prompt suffix so it no longer states 1–6 and reiterates Markdown document output.
- [x] Run the tests and confirm the contract tests fail against the old wording.
- [x] Update the base prompt and feed-specific prompt suffix with the exact output requirement and unlimited issue count.
- [x] Run the prompt contract tests and JavaScript syntax check.

### Task 4: Documentation and release packaging

**Files:**
- Modify: `README.md`
- Modify: `Panduan.md`
- Modify: `engine/README.md`
- Modify: `CHANGELOG.md`
- Modify: `Progress_Proyek_Cyber_Blitz.md`

- [x] Replace active 1–6 issue guidance with minimum one and no maximum; preserve historical changelog/progress statements as historical records, adding a v1.9.3 entry.
- [x] Document that the cover retains up to three highest-priority highlights while all issues appear in the body.
- [x] Document Markdown `.md` output requirement in the AI usage section.
- [x] Run the complete Python test suite, JavaScript syntax checks, and prompt contract tests.
- [x] Build `Cyber_Blitz_Web_Generator_v1.9.3.zip` from the isolated project copy, excluding `data/`, `__pycache__/`, and local virtual environments.

## Verification Commands

```powershell
uv run python -m unittest test_web test_feeds test_feed_recovery test_feed_http test_feed_compat test_rss_fixtures test_rss_parser_contract test_prompt_contract
cd engine
uv run python -m unittest test_generate test_template_schema
cd ..
node --check static/app.js
node --check static/feeds.js
node --check static/clipboard.js
node test_clipboard.js
```

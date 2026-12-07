# Settings Page and Project Organization Implementation Plan

> **For agentic workers:** Execute tasks in order using TDD. Each task has a test-first cycle and an independent verification step.

**Goal:** Add persistent global application settings and reorganize tests and documentation without changing existing feed, Gemini, or DOCX behavior beyond configured parameters and filenames.

**Architecture:** Add a SQLite-backed `SettingsStore` over the existing `settings` table. Expose validated same-origin settings endpoints, consume settings in DOCX/Gemini generation, add a dedicated Settings page, then move tests and documentation with import/path updates.

**Tech Stack:** Python 3.13+, SQLite, standard-library `unittest`, vanilla JavaScript, existing HTTP server, python-docx, requests.

**Spec:** `docs/development/specs/2026-12-01-settings-and-project-organization.md`

## Global Constraints

- Server defaults remain `0.0.0.0:9000`.
- `.env` remains the only source for `GEMINI_API_KEY` and `GEMINI_MODEL`.
- API keys must never be returned to the browser or stored in SQLite.
- Settings are global and stored in the existing SQLite `settings` table.
- Filename output must be a safe basename with `.docx` or `.md` extension.
- Date format tokens: `yyyy`, `MM`/`mm`, and `dd`; separators: `-`, `_`, `.`, or space.
- Filename placeholders: `{date}`, `{yyyy}`, `{mm}`, `{dd}`, `{edition}`.
- Gemini `temperature` and `topP` must be in range 0–1.
- Existing SQLite history, unlimited issue selection, Markdown schema, and DOCX template schema 2 remain compatible.

## Review Focus

1. Invalid filename patterns must not allow path traversal or invalid Windows filenames — Task 1 tests.
2. Settings must persist globally and survive store re-instantiation — Task 1 tests.
3. Gemini key/model secrets must not leak through Settings API — Task 2 tests.
4. Date formatting must be consistent across DOCX and Markdown output — Tasks 1–3 tests.
5. Moving tests must not break fixture imports or documented commands — Task 4 tests.

---

### Task 1: Settings Store and Filename Formatting

**Files:**
- Create: `engine/settings.py`
- Create: `tests/python/test_settings.py`
- Test: `tests/python/test_settings.py`

**Interfaces:**
- Produces `SettingsStore(path)` with `get() -> dict`, `save(values: dict) -> dict`, `reset() -> dict`, and `filename(kind: str, edition: str | None, document_date: date | str | None) -> str`.
- Produces `format_date(value: date, pattern: str) -> str` and `render_filename(template: str, kind: str, edition: str | None, document_date: date, date_format: str) -> str`.

- [x] Write failing tests for defaults, persistence across instances, reset, supported date patterns, placeholder rendering, and safe filenames.
- [x] Run `python -m unittest test_settings -v`; expected failures identify missing SettingsStore and filename helpers.
- [x] Implement SQLite persistence and strict validation in `engine/settings.py`.
- [x] Run `python -m unittest test_settings -v`; expected all settings tests pass.

### Task 2: API, DOCX Filename, and Gemini Configuration Integration

**Files:**
- Modify: `app.py`
- Modify: `engine/gemini.py`
- Modify: `tests/python/test_web.py`
- Modify: `tests/python/test_gemini.py`
- Test: `tests/python/test_web.py`, `tests/python/test_gemini.py`

**Interfaces:**
- Consumes Task 1 `SettingsStore` methods.
- GET `/api/settings` returns `{settings, runtime}` with model and configured boolean only.
- POST `/api/settings/save` accepts editable settings only.
- POST `/api/settings/reset` restores defaults.
- Gemini generation accepts a `generation_config` mapping and uses validated `temperature` and `topP`.

- [x] Write failing tests for settings endpoints, key redaction, DOCX configured filename, Markdown filename in generate response, and Gemini generationConfig values.
- [x] Run focused tests; expected failures show missing endpoints and ignored generation configuration.
- [x] Integrate SettingsStore into the server and generation routes.
- [x] Run `python -m unittest test_settings test_web test_gemini -v`; expected all focused tests pass.

### Task 3: Settings UI and Client Integration

**Files:**
- Modify: `static/index.html`
- Modify: `static/style.css`
- Modify: `static/feeds.js`
- Modify: `static/ai-generator.js`
- Create: `static/settings.js`
- Create: `tests/javascript/test_settings.js`
- Test: `tests/javascript/test_settings.js`, `tests/javascript/test_ai_generator.js`

**Interfaces:**
- Settings page exposes controls for DOCX template, Markdown template, date format, Gemini temperature, and Gemini topP.
- Gemini model and API-key configured status are read-only.
- Client loads `/api/settings`, previews both filenames, saves to `/api/settings/save`, and resets via `/api/settings/reset`.
- Markdown generation sends issue metadata to the backend and uses the returned safe filename.

- [x] Write failing JS tests for date/filename preview formatting, invalid date pattern handling, and configured filename consumption.
- [x] Run `node --test test_settings.js test_ai_generator.js`; expected new settings helper tests fail.
- [x] Implement Settings page, navigation, live preview, save/reset behavior, and backend-provided Markdown filename use.
- [x] Run `node --test test_settings.js test_ai_generator.js` and `node --check` for changed scripts; expected pass.

### Task 4: Repository Organization and Documentation

**Files:**
- Move: root `test_*.py` and `engine/test_*.py` to `tests/python/`
- Move: root `test_*.js` to `tests/javascript/`
- Move: `Cyber_Blitz_Release_Notes_*.md` to `docs/releases/`
- Move: `Panduan.md` to `docs/guides/Panduan.md`
- Move: `Progress_Proyek_Cyber_Blitz.md` to `docs/development/Progress_Proyek_Cyber_Blitz.md`
- Modify: test imports, `app.py` guide route, `README.md`, `CHANGELOG.md`, `engine/README.md`
- Test: full Python and JavaScript suites from the new locations

- [x] Move tests and docs, update imports and paths.
- [x] Run `python -m unittest discover -s tests/python -t .`; expected all Python tests pass, with only the known optional parser integration skips.
- [x] Run `node --test tests/javascript/test_ai_generator.js` and `node tests/javascript/test_clipboard.js`; expected all JavaScript tests pass.
- [x] Update README commands and project tree; verify every linked documentation path exists.

### Task 5: Version and Release Artifacts

**Files:**
- Modify: `static/index.html`
- Modify: `CHANGELOG.md`
- Create: `docs/releases/Cyber_Blitz_Release_Notes_v2.2.0.md`
- Modify: `README.md`, `Panduan.md` (after move), `docs/development/Progress_Proyek_Cyber_Blitz.md`

- [x] Set visible application version to v2.2.0.
- [x] Document settings, placeholders, date tokens, API behavior, and folder layout.
- [x] Run complete Python and JavaScript suites after all moves.
- [x] Create a clean ZIP excluding `.env`, runtime SQLite database, `__pycache__`, and temporary files.


## Execution result

**Completed in the isolated working copy.** The baseline v2.1.0 suite passed before changes. After implementation and file moves, `python -m unittest discover -s tests/python -t .` ran 128 tests: 124 passed and 4 optional real-parser integration tests were skipped because the package was unavailable offline. JavaScript: 13 AI/settings tests passed and 8 clipboard tests passed. Browser E2E was attempted with system Chromium but navigation to localhost was blocked (`ERR_BLOCKED_BY_ADMINISTRATOR`); live Gemini API calls were not run in this environment.

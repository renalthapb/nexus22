# Design: Settings Page and Project Organization

## Intent

Add a global Settings page to Cyber Blitz Web Generator and organize project documentation and tests so future maintenance is easier. Settings must be shared by all browsers using the same server and persist across restarts.

## Goals

- Add a third navigation page named **Pengaturan**.
- Store configurable application settings in the existing SQLite `settings` table.
- Allow users to configure DOCX and Markdown output filename templates.
- Allow users to configure the date format used in both filenames.
- Allow users to configure Gemini `temperature` and `topP` values.
- Display the active Gemini model and whether an API key is configured, without exposing the key.
- Provide live filename previews, validation, save, and reset-to-default actions.
- Move Python and JavaScript tests into `tests/`.
- Move release notes into `docs/releases/`, the editorial guide into `docs/guides/`, and progress notes into `docs/development/`.
- Update documentation and test commands after moving files.

## Non-goals

- Do not expose or edit the Gemini API key through the browser or SQLite.
- Do not allow the Settings page to change the Gemini model; model selection remains in `.env` and requires restart.
- Do not add per-user settings or authentication. Settings are global to this server instance.
- Do not change RSS ingestion, issue selection, SQLite history schema, Markdown content schema, or DOCX template schema 2.
- Do not add arbitrary output directories or user-controlled filesystem paths to filename templates.

## Settings

Defaults:

- `docx_filename_template`: `Cyber-Blitz_{date}_{edition}.docx`
- `markdown_filename_template`: `Cyber-Blitz_Edisi-{edition}_{date}.md`
- `date_format`: `yyyy-MM-dd`
- `gemini_temperature`: `0.2`
- `gemini_top_p`: `0.9`

Supported filename placeholders:

- `{date}`: date formatted with `date_format`
- `{yyyy}`: four-digit year
- `{mm}`: two-digit month
- `{dd}`: two-digit day
- `{edition}`: sanitized edition identifier; an empty edition becomes `Draft`

Date format accepts exactly one each of `yyyy`, `MM` or `mm`, and `dd`, with `-`, `_`, `.`, or space separators. Both `MM` and `mm` mean numeric month. Example: `yyyyMMdd`, `dd-MM-yyyy`, `MM-dd-yyyy`.

Filename templates must end in their expected extension (`.docx` or `.md`), contain only supported placeholders, and cannot contain path separators or filesystem-reserved characters. Generated names are sanitized again before download.

Gemini `temperature` and `topP` are numeric values from 0 through 1. The model and API-key configured status are read-only runtime metadata from `.env`.

## Approaches

1. **SQLite global settings (selected):** reuse the existing `settings` table. All clients share one configuration; settings survive application restarts. This matches the existing single-server deployment and the user's confirmed preference.
2. Browser LocalStorage: easy to implement but settings differ by browser/device and are lost when browser storage is cleared. Rejected because the app is shared over LAN.
3. Environment-only settings: appropriate for secrets and deployment configuration, but not for frequently changed output templates and generation parameters. Keep only API key/model in `.env`.

## Architecture

- Add `engine/settings.py` with defaults, validation, date formatting, safe filename rendering, and a small SQLite-backed `SettingsStore`.
- Reuse the existing SQLite database file and `settings` table; no schema migration is needed.
- Add same-origin `/api/settings` GET, `/api/settings/save` POST, and `/api/settings/reset` POST endpoints.
- Use SettingsStore values for DOCX response filenames, Markdown download filenames, and Gemini `generationConfig`.
- Add `static/settings.js` and a third page in `static/index.html`; the page shows a live preview and runtime Gemini status.
- Move test files to `tests/python/` and `tests/javascript/`; move release notes and user/development docs into `docs/` subfolders.

## Data and security constraints

- Never return `GEMINI_API_KEY` from any API endpoint.
- Only accept known setting keys and validate all values server-side.
- Filename rendering must return a basename only; reject path traversal and unsupported placeholders.
- Keep existing same-origin request checks and JSON body size limits.
- Settings writes must use SQLite transactions.

## Acceptance criteria

- Settings persist across SettingsStore instances and application restarts.
- Valid custom date formats produce expected names for both DOCX and Markdown.
- Invalid templates, duplicate/missing date tokens, path separators, unknown placeholders, and out-of-range Gemini parameters are rejected.
- DOCX download uses the configured template.
- Gemini receives configured temperature and topP, and Markdown download uses configured filename template.
- The UI shows current model and API-key configured status without exposing the secret.
- Settings are global across clients.
- Tests and release notes live in the agreed folders and all documented commands work.
- Existing feed, Gemini, clipboard, unlimited-issue, and DOCX template tests continue to pass.

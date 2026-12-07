# Cyber Blitz Web Generator v2.3.0

## Changes

- Configurable Gemini read timeout (`GEMINI_READ_TIMEOUT=600`, valid range 30–1800 seconds). Connect timeout remains 15 seconds. Read timeout returns HTTP 504 and actionable details, without automatic retry or exposing API keys.
- Global Markdown template editor in Settings: edit `template.md`, `prompt_ai.md`, and `contoh.md` in a modal with Save and Cancel. Overrides are stored in the existing SQLite settings table; bundled files remain intact. Resetting scalar settings does not delete custom documents. The template must preserve required schema-2 metadata and sections; example documents are checked by the parser. Output validation remains unchanged.
- Template and prompt endpoints read overrides, and the browser reloads prompt caches on navigation and after local edits.
- Circular progress dock at the bottom-right for RSS refresh, Gemini generation, XML import, Markdown validation, and DOCX export. Feed progress counts processed sources; other operations show completed stages, not a time or token estimate. Failed tasks do not reach 100%. Successful downloads indicate that browser download has started, not that the OS finished writing the file.
- Preserves the synced v2.2.0 editorial prompt and AI-generator changes, Word schema 2, existing database and feed history.

## Upgrade

Preserve `data/` and `.env`. Optionally add `GEMINI_READ_TIMEOUT=600` to `.env` and restart. No database migration or additional runtime dependencies. Reload browser with Ctrl+F5. Template overrides are shared by all users of the server. Restrict network access to trusted users because there is no built-in authentication.

## Verification and limitations

- 133 Python tests run: 129 passed, 4 skipped (optional RSS parser integration unavailable).
- Node test runner: 16 passing entries, including a clipboard script which runs 8 assertions/tests internally.
- Browser modal E2E attempted but Chromium navigation to localhost blocked (`ERR_BLOCKED_BY_ADMINISTRATOR`). Live Gemini request not verified with a real key. Longer timeout mitigates slow responses but does not prove or fix the external root cause. No automatic retries; Google Search grounding and streaming remain unchanged.

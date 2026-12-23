# Cyber Blitz Web Generator v2.4.0

## Changes

- Replaced the DOCX export with an editable, self-contained HTML bulletin (Format CB 2027); export to PDF through the browser print dialog. `POST /api/generate` now returns JSON (`key`, `title`, `body`) instead of a DOCX file. Edits are saved in the browser per edition and can be downloaded as HTML. Setting `docx_filename_template` was renamed to `html_filename_template`; stored custom values are migrated automatically.
- Priority scores in the bulletin are now clickable (cycling 1 → 2 → 3); the total, priority label, issue order, and Sorotan Utama recalculate automatically.
- Added per-box text sizing controls (A−/A+) in the bulletin editor; the chosen size is kept with the browser-saved edit.
- Each issue now auto-fits one A4 page: text and box sizes scale down first, then overflow content moves to a continuation page. A warning banner lists any issue that still exceeds one page so it can be shortened.
- Vulnerability details show a severity badge (Kritis/Tinggi/Sedang/Rendah) derived automatically from the CVSS score in that field, separate from the Penilaian Prioritas score.
- Tightened `prompt_ai.md` with explicit per-section length limits so AI-generated issues fit one page, and raised the Sorotan field limit from 150 to 250 characters.
- Fixed the optional Byparr/FlareSolverr fallback: it now reuses Byparr's own User-Agent and cookies across allowed-host redirects, uses a time budget separate from the normal feed download, and reports a more specific failure reason.

## Upgrade

Preserve `data/` and `.env`; no database migration is required. The `docx_filename_template` setting value, if customized, carries over as `html_filename_template`. Reload the browser with `Ctrl+F5` so the new editor JavaScript loads. Browser-saved drafts from v2.3.0 and earlier are DOCX-era and are not compatible with the new HTML editor; regenerate the bulletin from the Markdown source if needed.

## Verification and limitations

- Python and JavaScript unit tests pass for the bulletin generator, settings migration, Byparr fallback, and clipboard/AI-generator scripts.
- Browser E2E exercises the page-fit, overflow-warning, score-click, and text-size paths against fixture data; it does not call Gemini or external feeds.
- Automatic page fitting assumes the bundled fonts (`Nunito Sans`, `Anton Angka`) are loaded; measuring with a substitute font before they load can misjudge where content overflows, which the editor avoids by waiting on `document.fonts.load()`.
- CVSS severity parsing is a best-effort text heuristic over the "CVSS" field and is not a full CVSS vector parser; unusual formatting may fail to produce a badge.

# Test Suite

Run all Python unit tests from the project root:

```bash
uv run python -m unittest discover -s tests/python -t .
```

Run JavaScript tests:

```bash
node --test tests/javascript/test_ai_generator.js tests/javascript/test_settings.js tests/javascript/test_buletin.js
node tests/javascript/test_clipboard.js
```

Optional browser E2E (requires Playwright and Chromium):

```bash
uv run python tests/e2e/browser_e2e.py
```

The RSS parser contract suite skips its real-package integration checks when `rss-parser` is not installed in an offline environment. Feed HTTP tests use local fixture servers and do not fetch external feeds.

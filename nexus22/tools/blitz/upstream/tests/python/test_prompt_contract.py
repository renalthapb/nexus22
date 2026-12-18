import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class PromptContractTests(unittest.TestCase):
    def test_default_prompt_requires_standalone_markdown_file(self):
        prompt = (ROOT / "engine" / "prompt_ai.md").read_text(encoding="utf-8")
        lowered = prompt.lower()
        self.assertIn("dokumen markdown lengkap", lowered)
        self.assertIn(".md", lowered)
        self.assertIn("siap disimpan", lowered)
        self.assertIn("lampirkan berkas `.md`", lowered)
        self.assertRegex(lowered, r"tanpa.{0,80}(pagar kode|blok kode)")
        self.assertNotRegex(lowered, r"1\s*[–-]\s*6\s+isu")
        self.assertIn("tidak ada batas maksimal", lowered)

    def test_feed_prompt_has_no_six_issue_limit_and_requires_markdown(self):
        script = (ROOT / "static" / "ai-generator.js").read_text(encoding="utf-8")
        self.assertNotIn("1–6 isu", script)
        self.assertNotIn("1-6 isu", script)
        self.assertIn("dokumen Markdown lengkap", script)
        self.assertIn(".md", script)
        self.assertIn("siap diunduh", script)

    def test_selection_ui_has_no_six_issue_limit(self):
        script = (ROOT / "static" / "feeds.js").read_text(encoding="utf-8")
        html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        guide = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("selected.size>=6", script)
        self.assertNotIn("selected.size < 6", script)
        self.assertNotIn("/ 6 isu", script)
        self.assertNotIn("/ 6 isu", html)
        self.assertNotIn("Maksimal 6 per edisi", html)
        self.assertIn("Minimal 1 isu", html)
        self.assertIn("Isi minimal 1 isu; tidak ada batas maksimal", guide)
        self.assertNotIn("Isi 1–6 isu", guide)


    def test_cve_and_flow_template_contract(self):
        prompt = (ROOT / 'engine' / 'prompt_ai.md').read_text(encoding='utf-8')
        template = (ROOT / 'engine' / 'template.md').read_text(encoding='utf-8')
        sample = (ROOT / 'engine' / 'contoh.md').read_text(encoding='utf-8')
        guide = (ROOT / 'static' / 'app.js').read_text(encoding='utf-8')
        self.assertIn('Penilaian CVE', prompt)
        self.assertIn('nilai CVE atau CVSS', prompt)
        self.assertIn('CVSS', prompt)
        self.assertIn('### Penilaian CVE', template)
        self.assertNotIn('### Rincian kerentanan', template)
        self.assertIn('### Penilaian CVE', sample)
        self.assertIn('Penilaian CVE', guide)
        self.assertIn('Rincian kerentanan', guide)

    def test_gemini_api_generation_ui_and_flow_contract(self):
        html = (ROOT / 'static' / 'index.html').read_text(encoding='utf-8')
        script = (ROOT / 'static' / 'feeds.js').read_text(encoding='utf-8')
        helper = (ROOT / 'static' / 'ai-generator.js').read_text(encoding='utf-8')
        app = (ROOT / 'app.py').read_text(encoding='utf-8')
        env = (ROOT / '.env.example').read_text(encoding='utf-8')
        self.assertLess(html.index('id="copySelectedPrompt"'), html.index('id="generateMarkdown"'))
        self.assertIn('Generate .md menggunakan Gemini', html)
        self.assertIn('/api/ai-config', script)
        self.assertIn('CBAIGenerator.generateWithGemini', script)
        self.assertIn('/api/generate-markdown', helper)
        self.assertIn('GEMINI_API_KEY=', env)
        self.assertIn('GEMINI_MODEL=gemini-3.8-flash', env)
        self.assertNotIn('js.puter.com', html)
        self.assertNotIn('puter.ai.chat', helper)
        self.assertNotIn('GEMINI_API_KEY', html)
        self.assertNotIn('GEMINI_API_KEY', helper)
        self.assertIn("'/api/generate-markdown'", app)
        handler = script[script.index("$('generateMarkdown').onclick"):script.index("$('retryRecord').onclick")]
        self.assertLess(handler.index('CBAIGenerator.downloadMarkdown'), handler.index('pendingRecord=request'))
        self.assertLess(handler.index('pendingRecord=request'), handler.index('await record()'))



if __name__ == "__main__":
    unittest.main()

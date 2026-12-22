import re, unittest
from engine.generate import parse_markdown, priority, ROOT
from engine.render_html import generate_html, render_body

SAMPLE=(ROOT/'contoh.md').read_text(encoding='utf-8')
BLOCKS=SAMPLE.split('\n## ')
class TestGenerator(unittest.TestCase):
    def test_parse(self):
        meta,issues=parse_markdown(SAMPLE)
        self.assertEqual([i['total'] for i in issues],[13,11,8])
        self.assertEqual(priority(13),'SANGAT TINGGI')
        self.assertEqual(priority(10),'TINGGI')
        self.assertEqual(priority(5),'SEDANG')
    def test_sort(self):
        _,issues=parse_markdown(BLOCKS[0]+'\n## '+'\n## '.join(reversed(BLOCKS[1:])))
        self.assertEqual([i['total'] for i in issues],[13,11,8])
    def test_invalid(self):
        empty_edition = '\n'.join(BLOCKS[0].splitlines())
        incomplete_issue = SAMPLE + '\n## Incomplete trailing issue'
        for text in [SAMPLE.replace('- Dampak: 3','- Dampak: 4',1),SAMPLE.replace('TANGANI SEGERA','SEGERA',1), (ROOT/'template.md').read_text(encoding='utf-8'), empty_edition, incomplete_issue]:
            with self.assertRaises(ValueError): parse_markdown(text)
        with self.assertRaisesRegex(ValueError, 'minimal satu blok isu'):
            parse_markdown(empty_edition)
    def test_parse_accepts_more_than_six_issues(self):
        blocks = [BLOCKS[1 + (index % 3)] for index in range(8)]
        text = BLOCKS[0] + '\n## ' + '\n## '.join(blocks)
        _, issues = parse_markdown(text)
        self.assertEqual(len(issues), 8)
    def body(self, text): return render_body(*parse_markdown(text))
    def edition(self, n): return BLOCKS[0]+'\n## '+'\n## '.join(BLOCKS[1 + (index % 3)] for index in range(n))
    def test_unlimited_issues_with_at_most_three_highlights(self):
        for n in (1,2,3,6,12):
            html=self.body(self.edition(n))
            self.assertEqual(html.count('class="kartu"'),n)
            self.assertEqual(html.count('<tr data-isu='),n)
            self.assertEqual(re.findall(r'id="isu-(\d+)"',html),[str(k) for k in range(1,n+1)])
            self.assertEqual(html.count('href="#isu-'),2*n)
            self.assertEqual(html.count('class="page '),n+2)
    def test_highlights_are_the_highest_scores(self):
        low=BLOCKS[3]; high=BLOCKS[1].replace('Pembaruan keamanan layanan web','Isu tertinggi')
        html=self.body(BLOCKS[0]+'\n## '+'\n## '.join([low,low,low,high]))
        self.assertIn('Isu tertinggi',html[html.index('class="kartu"'):html.index('</article>')])
    def test_scores_priority_and_direction(self):
        html=self.body(SAMPLE)
        self.assertIn('<dt>DAMPAK</dt><dd><button data-skor title="Klik untuk mengubah skor">3 / 3</button></dd>',html); self.assertIn('<dt>TOTAL</dt><dd data-total>13 / 15</dd>',html)
        for text in ('SANGAT TINGGI - 13','TINGGI - 11','SEDANG - 8','a-tangani-segera','a-tindak-lanjut','a-pantau','EDISI CONTOH | Senin, 30 November 2026'):
            self.assertIn(text,html)
    def test_cve_block_is_optional(self):
        html=self.body(SAMPLE)
        self.assertEqual(html.count('Penilaian CVE</h2>'),1)
        for name in ('CVE','CVSS','CISA KEV','EPSS','Status eksploitasi','Versi perbaikan','Paparan di Indonesia'): self.assertIn(f'<dt>{name}</dt>',html)
    def test_content_is_escaped(self):
        html=self.body(SAMPLE.replace('Contoh ilustratif, bukan','<script>alert(1)</script> **tebal** & bukan').replace('](https://www.cisa.gov/','](https://www.cisa.gov/"onclick="x/'))
        self.assertNotIn('<script',html); self.assertNotIn('"onclick',html)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt; <b>tebal</b> &amp;',html)
    def test_document_is_self_contained(self):
        html=generate_html(SAMPLE,'Judul <uji>')
        self.assertIn('<title>Judul &lt;uji&gt;</title>',html)
        self.assertNotIn('url(assets/',html)
        self.assertNotRegex(html,r'<(?:script|img|link)[^>]+(?:src|href)=')
if __name__=='__main__': unittest.main()

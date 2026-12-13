import unittest, tempfile
from pathlib import Path
from docx import Document
from engine.generate import parse_markdown, generate_docx, priority, ROOT
from engine.template_schema import resolve

SAMPLE=(ROOT/'contoh.md').read_text(encoding='utf-8')
BLOCKS=SAMPLE.split('\n## ')
class TestGenerator(unittest.TestCase):
    def test_parse(self):
        meta,issues=parse_markdown(SAMPLE)
        self.assertEqual([i['total'] for i in issues],[13,11,8])
        self.assertEqual(priority(13)[0],'SANGAT TINGGI')
        self.assertEqual(priority(10)[0],'TINGGI')
        self.assertEqual(priority(5)[0],'SEDANG')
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
    def test_generate_counts(self):
        for n in (1,2,3,6,8):
            blocks=[BLOCKS[1 + (index % 3)] for index in range(n)]; text=BLOCKS[0]+'\n## '+'\n## '.join(blocks)
            with tempfile.TemporaryDirectory() as temp:
                path=Path(temp)/'out.docx'; self.assertEqual(generate_docx(text,path),n)
                d=Document(path)
                self.assertEqual(len(d.tables[0].columns),min(n,3)); self.assertEqual(len(d.tables[1].rows),n+1)
                self.assertEqual(len(d.element.body.xpath('.//w:bookmarkStart')),n)
                self.assertEqual(len(d.element.body.xpath('.//w:hyperlink[@w:anchor]')),n+min(n,3))
                self.assertFalse(d.element.body.xpath('.//w:commentReference'))
                self.assertNotIn('{{',d.element.body.xml)
    def test_unlimited_generation_keeps_three_top_highlights(self):
        from io import BytesIO
        blocks=[]
        for index in range(8):
            block=BLOCKS[1]
            block=block.replace('Contoh: pemberitahuan pembaruan keamanan layanan web', f'Issue {index + 1}')
            block=block.replace('Pembaruan keamanan layanan web', f'Issue short {index + 1}')
            score=3 if index in {1, 4, 7} else 1
            block=block.replace('- Dampak: 3', f'- Dampak: {score}', 1)
            block=block.replace('- Eksploitasi: 3', f'- Eksploitasi: {score}', 1)
            block=block.replace('- Kaitan Indonesia: 2', f'- Kaitan Indonesia: {score}', 1)
            block=block.replace('- Sorotan media: 2', f'- Sorotan media: {score}', 1)
            block=block.replace('- Kebaruan: 3', f'- Kebaruan: {score}', 1)
            blocks.append(block)
        markdown=BLOCKS[0]+'\n## '+'\n## '.join(blocks)
        out=BytesIO(); self.assertEqual(generate_docx(markdown,out),8); out.seek(0)
        document=Document(out)
        self.assertEqual(len(document.tables[0].columns),3)
        self.assertEqual(len(document.tables[1].rows),9)
        highlights=[cell.text for cell in document.tables[0].rows[0].cells]
        for expected in ('Issue short 2','Issue short 5','Issue short 8'):
            self.assertTrue(any(expected in cell for cell in highlights))
        self.assertFalse(any('Issue short 1' in cell for cell in highlights))
        self.assertEqual(len(document.element.body.xpath('.//w:bookmarkStart')),8)
        self.assertEqual(len(document.element.body.xpath('.//w:hyperlink[@w:anchor]')),11)

    def test_preview_design(self):
        from io import BytesIO
        from docx.oxml.ns import qn
        out=BytesIO(); generate_docx(SAMPLE,out); out.seek(0); d=Document(out)
        self.assertEqual(len(d.tables[0].rows),1)
        xml=d.element.body.xml
        for fill in ('F9E4E7','FCECD9','E5F3EA','E1EDF9','EDF3FA'):
            self.assertIn(f'w:fill="{fill}"',xml)
        self.assertEqual(len(d.element.body.xpath('.//w:hyperlink[@r:id]')),3)
        self.assertIn('GLOBAL',xml); self.assertIn('INDONESIA',xml)
        self.assertEqual(len(d.tables[0].columns),3)
        self.assertEqual(len(Document(ROOT/'template.docx').sections),2)
    def test_classic_data_tables(self):
        from io import BytesIO
        from docx.oxml.ns import qn
        from docx.table import Table
        master=Document(ROOT/'template.docx')
        _, positions=resolve(master)
        for t in [Table(master.element.body[positions[i]],master) for i in (4,17,21)] + master.tables[-2:]:
            borders=t._tbl.tblPr.find(qn('w:tblBorders'))
            for edge in ('top','left','bottom','right','insideH','insideV'):
                self.assertEqual(borders.find(qn('w:'+edge)).get(qn('w:val')),'single')
        out=BytesIO(); generate_docx(SAMPLE,out); out.seek(0); d=Document(out)
        for t in d.tables:
            if len(t.columns)==6:
                self.assertEqual(t.cell(0,5).text,'Total')
                self.assertEqual(t.cell(0,5)._tc.tcPr.find(qn('w:shd')).get(qn('w:fill')),'0B4F9C')
                self.assertEqual(t.cell(1,5).paragraphs[0].runs[0].font.size.pt,9.5)
        self.assertIn('w:fill="C00000"',d.tables[1]._tbl.xml)
        self.assertIn('w:fill="F9E4E7"',d.tables[0]._tbl.xml)
    def test_long_content_and_ties(self):
        from io import BytesIO
        block=BLOCKS[1].replace('Pembaruan keamanan layanan web','A'*85).replace('Pengelola layanan perlu memeriksa versi perangkat lunak dan mengikuti panduan perbaikan vendor.','B'*150)
        text=BLOCKS[0]+'\n## '+block+'\n## '+block.replace('Contoh: pemberitahuan pembaruan keamanan layanan web','Isu kedua')
        meta,issues=parse_markdown(text)
        self.assertEqual(issues[1]['title'],'Isu kedua')
        out=BytesIO(); self.assertEqual(generate_docx(text,out),2)
        out.seek(0); self.assertEqual(len(Document(out).tables[0].columns),2)
    def test_source_links_reject_unsafe_targets(self):
        # Only plain public HTTP(S) sources may become DOCX hyperlink relationships.
        unsafe=['http://user:pass@example.com/x','http://localhost/x','http://printer.local/x','http://127.0.0.1/x','http://exa mple.com/x']
        for url in unsafe:
            with self.subTest(url=url):
                bad=BLOCKS[1].replace('https://www.cisa.gov/known-exploited-vulnerabilities-catalog',url)
                with self.assertRaises(ValueError): parse_markdown(BLOCKS[0]+'\n## '+bad)
        _,issues=parse_markdown(BLOCKS[0]+'\n## '+BLOCKS[1])
        self.assertTrue(all(u.startswith(('http://','https://')) for _,u in issues[0]['sections']['Sumber rujukan']))
if __name__=='__main__': unittest.main()

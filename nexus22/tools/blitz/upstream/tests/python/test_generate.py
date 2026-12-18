import tempfile
import unittest
from pathlib import Path
from io import BytesIO
from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from engine.generate import (
    parse_markdown,
    generate_docx,
    priority,
    parse_cvss,
    parse_epss,
    cve_severity,
    ROOT,
)
from engine.template_schema import resolve, TemplateV3

SAMPLE=(ROOT/'contoh.md').read_text(encoding='utf-8')
BLOCKS=SAMPLE.split('\n## ')


def unknown_cve_sample():
    return (SAMPLE
            .replace('CVE-2026-0001 (contoh ilustratif)', 'Belum tersedia', 1)
            .replace('9.8 (CVSS 3.1, contoh)', 'Belum tersedia', 1)
            .replace('0.42 (contoh data)', 'Belum tersedia', 1))


def cve_tables(document):
    return [
        table for table in document.tables
        if len(table.rows) == 7 and len(table.columns) == 4
        and table.cell(0, 0).text.strip() == 'CVE'
    ]


class TestGenerator(unittest.TestCase):
    def test_parse(self):
        meta,issues=parse_markdown(SAMPLE)
        self.assertEqual([i['total'] for i in issues],[13,11,8])
        self.assertEqual(priority(13)[0],'SANGAT TINGGI')
        self.assertEqual(priority(10)[0],'TINGGI')
        self.assertEqual(priority(5)[0],'SEDANG')
        self.assertEqual(issues[0]['cve']['cvss'],9.8)
        self.assertEqual(issues[0]['cve']['cvss_version'],'3.1')
        self.assertEqual(issues[0]['cve']['severity'],'KRITIS')
        self.assertAlmostEqual(issues[0]['cve']['epss'],0.42)
        self.assertIsNone(issues[1]['cve'])

    def test_cve_helpers(self):
        for raw, expected in (
            ('9.8 (CVSS 3.1)', (9.8, '3.1')),
            ('7,5 v4.0', (7.5, '4.0')),
            ('5.3', (5.3, None)),
            ('6.1 (CVSS 2.0)', (6.1, '2.0')),
            ('Belum tersedia (contoh)', (None, None)),
        ):
            with self.subTest(raw=raw):
                self.assertEqual(parse_cvss(raw), expected)
        for raw, expected in (
            ('0.42 (42%)', 0.42),
            ('42%', 0.42),
            ('0,07', 0.07),
            ('Belum tersedia', None),
        ):
            with self.subTest(raw=raw):
                self.assertAlmostEqual(parse_epss(raw), expected)
        for raw in ('tinggi', '11.0', '7.5 v9.9'):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    parse_cvss(raw)
        for raw in ('tinggi', '150%'):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    parse_epss(raw)
        for score, label in (
            (10.0, 'KRITIS'), (9.0, 'KRITIS'),
            (8.9, 'TINGGI'), (7.0, 'TINGGI'),
            (6.9, 'SEDANG'), (4.0, 'SEDANG'),
            (3.9, 'RENDAH'), (0.1, 'RENDAH'),
            (0.0, 'TIDAK ADA'), (None, 'BELUM TERSEDIA'),
        ):
            with self.subTest(score=score):
                self.assertEqual(cve_severity(score)[0], label)

    def test_old_cve_alias_and_unknown_omission(self):
        aliased = SAMPLE.replace('### Penilaian CVE', '### Rincian kerentanan', 1)
        _, issues = parse_markdown(aliased)
        self.assertEqual(issues[0]['cve']['severity'], 'KRITIS')
        self.assertIn('Rincian kerentanan', issues[0]['sections'])
        _, issues = parse_markdown(unknown_cve_sample())
        self.assertIsNone(issues[0]['cve'])
        self.assertIsNone(issues[0]['sections']['Penilaian CVE'])

    def test_sort(self):
        _,issues=parse_markdown(BLOCKS[0]+'\n## '+'\n## '.join(reversed(BLOCKS[1:])))
        self.assertEqual([i['total'] for i in issues],[13,11,8])

    def test_invalid(self):
        empty_edition = '\n'.join(BLOCKS[0].splitlines())
        incomplete_issue = SAMPLE + '\n## Incomplete trailing issue'
        duplicate_cve = BLOCKS[0] + '\n## ' + BLOCKS[1] + '\n### Penilaian CVE\n' + '\n'.join(
            '- '+line.split(': ', 1)[0]+': Belum tersedia'
            for line in BLOCKS[1].split('### Penilaian CVE\n', 1)[1].split('\n### ', 1)[0].splitlines()
        ) + '\n### Rekomendasi tindakan\n- Tes\n### Sumber rujukan\n- [A](https://example.org)\n'
        for text in [
            SAMPLE.replace('- Dampak: 3','- Dampak: 4',1),
            SAMPLE.replace('TANGANI SEGERA','SEGERA',1),
            (ROOT/'template.md').read_text(encoding='utf-8'),
            empty_edition,
            incomplete_issue,
            SAMPLE.replace('9.8 (CVSS 3.1, contoh)', 'tinggi', 1),
            SAMPLE.replace('0.42 (contoh data)', 'tinggi', 1),
            duplicate_cve,
        ]:
            with self.subTest(text=text[:60]):
                with self.assertRaises(ValueError):
                    parse_markdown(text)
        with self.assertRaisesRegex(ValueError, 'minimal satu blok isu'):
            parse_markdown(empty_edition)

    def test_parse_accepts_more_than_six_issues(self):
        blocks = [BLOCKS[1 + (index % 3)] for index in range(8)]
        text = BLOCKS[0] + '\n## ' + '\n## '.join(blocks)
        _, issues = parse_markdown(text)
        self.assertEqual(len(issues), 8)

    def test_generate_counts(self):
        expected_cve={1:1,2:1,3:1,6:2,8:3}
        for n in (1,2,3,6,8):
            blocks=[BLOCKS[1 + (index % 3)] for index in range(n)]
            text=BLOCKS[0]+'\n## '+'\n## '.join(blocks)
            with self.subTest(n=n), tempfile.TemporaryDirectory() as temp:
                path=Path(temp)/'out.docx'; self.assertEqual(generate_docx(text,path),n)
                d=Document(path)
                self.assertEqual(len(d.tables[0].columns),min(n,3))
                self.assertEqual(len(d.tables[1].rows),n+1)
                self.assertEqual(len(d.element.body.xpath('.//w:bookmarkStart')),n)
                self.assertEqual(len(d.element.body.xpath('.//w:hyperlink[@w:anchor]')),n+min(n,3))
                self.assertEqual(len(d.element.body.xpath('.//w:pageBreakBefore')),n-1)
                self.assertEqual(len(d.sections),4)
                self.assertEqual(len(cve_tables(d)),expected_cve[n])
                self.assertFalse(d.element.body.xpath('.//w:commentReference'))
                self.assertFalse(d.element.body.xpath('.//w:txbxContent'))
                self.assertFalse(d.element.body.xpath('.//wp:anchor'))
                self.assertNotIn('{{',d.element.body.xml)

    def test_unlimited_generation_keeps_three_top_highlights(self):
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
        self.assertEqual(len(cve_tables(document)),8)

    def test_cve_rendering_and_omission(self):
        out=BytesIO(); generate_docx(SAMPLE,out); out.seek(0); d=Document(out)
        tables=cve_tables(d)
        self.assertEqual(len(tables),1)
        text='\n'.join(cell.text for row in tables[0].rows for cell in row.cells)
        for expected in ('CVE-2026-0001 (contoh ilustratif)', '9.8', 'KRITIS', 'EPSS: 0.42 (contoh data)'):
            self.assertIn(expected, text)
        self.assertTrue(tables[0]._tbl.xpath('./w:tr/w:trPr/w:cantSplit'))
        self.assertTrue(tables[0]._tbl.xpath('./w:tr/w:tc//w:keepNext'))
        old_alias = SAMPLE.replace('### Penilaian CVE', '### Rincian kerentanan', 1)
        out=BytesIO(); generate_docx(old_alias,out); out.seek(0)
        self.assertEqual(len(cve_tables(Document(out))),1)
        out=BytesIO(); generate_docx(unknown_cve_sample(),out); out.seek(0)
        self.assertEqual(len(cve_tables(Document(out))),0)

    def test_preview_design(self):
        out=BytesIO(); generate_docx(SAMPLE,out); out.seek(0); d=Document(out)
        self.assertEqual(len(d.tables[0].rows),1)
        self.assertEqual(len(d.tables[0].columns),3)
        self.assertEqual(len(d.sections),4)
        xml=d.element.body.xml
        for fill in ('D6ECF7','56ACD9','C00000','E36C09','2878B5'):
            self.assertIn(f'w:fill="{fill}"',xml)
        self.assertEqual(len(d.element.body.xpath('.//w:hyperlink[@r:id]')),3)
        self.assertIn('GLOBAL',xml); self.assertIn('INDONESIA',xml)
        self.assertTrue(any('EDISI CONTOH | Senin, 30 November 2026' in p.text for p in d.paragraphs))
        footer_xml=d.sections[1].footer._element.xml
        self.assertIn('PAGE',footer_xml); self.assertIn('NUMPAGES',footer_xml)

    def test_classic_data_tables(self):
        master=Document(ROOT/'template.docx')
        resolved=resolve(master)
        self.assertIsInstance(resolved,TemplateV3)
        self.assertEqual(resolved.highlights_table._tbl.tblPr.find(qn('w:tblBorders')).find(qn('w:top')).get(qn('w:val')),'nil')
        self.assertEqual(resolved.issue_list_table._tbl.tblPr.find(qn('w:tblBorders')).find(qn('w:top')).get(qn('w:val')),'single')
        out=BytesIO(); generate_docx(SAMPLE,out); out.seek(0); d=Document(out)
        self.assertEqual(d.tables[1]._tbl.tblPr.find(qn('w:tblBorders')).find(qn('w:top')).get(qn('w:val')),'single')
        cve=cve_tables(d)[0]
        self.assertEqual(cve._tbl.tblPr.find(qn('w:tblBorders')).find(qn('w:top')).get(qn('w:val')),'single')
        nested=[Table(tbl,d) for tbl in d.element.body.xpath('.//w:tbl') if len(tbl.xpath('./w:tr'))==6 and len(tbl.xpath('./w:tr[1]/w:tc'))==2]
        self.assertEqual(len(nested),3)
        self.assertEqual([[row.cells[1].text for row in t.rows] for t in nested],[['3','3','2','2','3','13'],['3','2','2','2','2','11'],['2','1','2','1','2','8']])
        self.assertEqual(nested[0].cell(0,0).text,'DAMPAK')
        self.assertIn('w:fill="B9DDF1"',d.element.body.xml)

    def test_long_content_and_ties(self):
        long_block=BLOCKS[1].replace(
            'Pembaruan keamanan layanan web','A'*85
        ).replace(
            'Pengelola layanan perlu memeriksa versi perangkat lunak dan mengikuti panduan perbaikan vendor.','B'*150
        ).replace(
            '### Ringkasan\nContoh ilustratif, bukan laporan insiden aktual. Pengelola layanan web perlu meninjau pembaruan keamanan terbaru dan memprioritaskan perangkat yang terbuka ke internet.',
            '### Ringkasan\n' + '\n\n'.join(f'Paragraf panjang {i} ' + ('isi naratif yang harus mengalir lintas halaman. ' * 10) for i in range(1, 9))
        )
        text=BLOCKS[0]+'\n## '+long_block+'\n## '+long_block.replace('Contoh: pemberitahuan pembaruan keamanan layanan web','Isu kedua')
        meta,issues=parse_markdown(text)
        self.assertEqual(issues[1]['title'],'Isu kedua')
        out=BytesIO(); self.assertEqual(generate_docx(text,out),2)
        out.seek(0); d=Document(out)
        self.assertEqual(len(d.tables[0].columns),2)
        xml=d.element.body.xml
        self.assertIn('B'*150,xml)
        self.assertIn('Paragraf panjang 8',xml)
        self.assertFalse(d.element.body.xpath('.//w:txbxContent'))
        self.assertNotIn('{{',xml)


if __name__=='__main__':
    unittest.main()

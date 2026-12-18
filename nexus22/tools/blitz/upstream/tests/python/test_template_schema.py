import tempfile
import unittest
from pathlib import Path
from io import BytesIO
from copy import deepcopy
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from engine.generate import generate_docx, ROOT
from engine.template_schema import resolve, TemplateV3

SAMPLE=(ROOT/'contoh.md').read_text(encoding='utf-8')


def node_text(node):
    return ''.join(node.xpath('.//w:t/text()'))


def find_paragraph(root, marker):
    for p in root.xpath('.//w:p'):
        if marker in node_text(p):
            return p
    raise AssertionError(f'Marker {marker} tidak ditemukan')


def split_text_run(p_el, marker):
    for r in p_el.xpath('./w:r'):
        text = ''.join(t.text or '' for t in r.xpath('./w:t'))
        if marker not in text:
            continue
        before, after = text.split(marker, 1)
        rpr = r.find(qn('w:rPr'))
        parts = [before + marker[:len(marker)//2], marker[len(marker)//2:] + after]
        parent = r.getparent()
        index = list(parent).index(r)
        parent.remove(r)
        for offset, part in enumerate(parts):
            nr = OxmlElement('w:r')
            if rpr is not None:
                nr.append(deepcopy(rpr))
            t = OxmlElement('w:t')
            t.set(qn('xml:space'), 'preserve')
            t.text = part
            nr.append(t)
            parent.insert(index + offset, nr)
        return
    raise AssertionError(f'Marker {marker} tidak ditemukan dalam satu run')


class TestTemplateSchema(unittest.TestCase):
    def render(self, template, text=SAMPLE):
        out=BytesIO(); generate_docx(text,out,template); out.seek(0)
        return Document(out)

    def modified(self, edit):
        with tempfile.TemporaryDirectory() as tmp:
            d=Document(ROOT/'template.docx'); tpl=resolve(d)
            edit(d,tpl); path=Path(tmp)/'modified.docx'; d.save(path)
            return self.render(path)

    def test_master_v3_is_flow_based(self):
        master=Document(ROOT/'template.docx')
        tpl=resolve(master)
        self.assertIsInstance(tpl,TemplateV3)
        self.assertEqual(tpl.schema_version,3)
        self.assertEqual(len(master.sections),4)
        self.assertFalse(master.element.body.xpath('.//w:txbxContent'))
        self.assertFalse(master.element.body.xpath('.//wp:anchor'))
        self.assertEqual(len(tpl.highlights_table.columns),3)
        self.assertEqual(len(tpl.issue_list_table.rows),2)

    def test_render_preserves_sections_and_static_guide(self):
        master=Document(ROOT/'template.docx'); out=self.render(ROOT/'template.docx')
        self.assertEqual(len(out.sections),4)
        for a,b in zip(master.sections,out.sections):
            self.assertEqual(a._sectPr.xml,b._sectPr.xml)
        guide_pages=[s for s in out.inline_shapes
                     if round(s.width.inches,2)==8.27 and round(s.height.inches,2)==11.69]
        self.assertEqual(len(guide_pages),1)
        self.assertFalse(out.element.body.xpath('.//w:txbxContent'))
        self.assertNotIn('{{',out.element.body.xml)

    def test_v2_master_fallback(self):
        master=Document(ROOT/'template_v2.docx')
        resolved=resolve(master)
        self.assertNotIsInstance(resolved,TemplateV3)
        out=self.render(ROOT/'template_v2.docx')
        self.assertEqual(len(out.sections),2)
        self.assertNotIn('{{',out.element.body.xml)
        self.assertEqual(len(out.element.body.xpath('.//w:bookmarkStart')),3)

    def test_legacy(self):
        out=self.render(ROOT/'template_legacy.docx')
        self.assertEqual(len(out.sections),1)
        self.assertTrue(next(p for p in out.paragraphs if p.text.strip()=='PEMBAHASAN ISU').paragraph_format.page_break_before)
        self.assertNotIn('{{',out.element.body.xml)
        self.assertEqual(len(out.element.body.xpath('.//w:bookmarkStart')),3)

    def test_insert_static_nodes(self):
        def edit(d,tpl):
            p=d.add_paragraph('Dekorasi depan'); tpl.nodes[tpl.issue_start].addprevious(p._p)
            p=d.add_paragraph('Dekorasi isu'); tpl.nodes[tpl.issue_start].addnext(p._p)
            p=d.add_paragraph('Dekorasi akhir'); tpl.nodes[tpl.issue_end].addnext(p._p)
        out=self.modified(edit); texts=[p.text for p in out.paragraphs]
        self.assertEqual(texts.count('Dekorasi depan'),1)
        self.assertEqual(texts.count('Dekorasi isu'),3)
        self.assertEqual(texts.count('Dekorasi akhir'),1)
        self.assertEqual(len(out.sections),4)

    def test_missing_marker(self):
        def edit(d,tpl):
            body=tpl.nodes[0].getparent()
            p=find_paragraph(body, '{{judul}}')
            for t in p.xpath('.//w:t'): t.text=''
            p.xpath('.//w:t')[0].text='Judul'
        with self.assertRaisesRegex(ValueError,'judul'): self.modified(edit)

    def test_duplicate_marker(self):
        def edit(d,tpl):
            body=tpl.nodes[0].getparent()
            p=find_paragraph(body, '{{issue_start}}')
            p.addnext(deepcopy(p))
        with self.assertRaisesRegex(ValueError,'issue_start'): self.modified(edit)

    def test_invalid_table_shape(self):
        def edit(d,tpl):
            tbl=tpl.issue_list_table._tbl
            tbl.remove(tbl.tr_lst[-1])
        with self.assertRaisesRegex(ValueError,'daftar isu'): self.modified(edit)

    def test_split_runs(self):
        def edit(d,tpl):
            body=tpl.nodes[0].getparent()
            for marker in ('{{nomor}}','{{judul}}','{{skor}}'):
                split_text_run(find_paragraph(body,marker), marker)
        out=self.modified(edit)
        self.assertNotIn('{{',out.element.body.xml)
        self.assertEqual(len(out.element.body.xpath('.//w:bookmarkStart')),3)
        self.assertIn('13',out.element.body.xml)

    def test_invalid_cve_range(self):
        def remove_end(d,tpl):
            body=tpl.nodes[0].getparent()
            p=find_paragraph(body, '{{cve_end}}')
            p.getparent().remove(p)
        with self.assertRaisesRegex(ValueError,'cve_end'):
            self.modified(remove_end)

        def reorder(d,tpl):
            body=tpl.nodes[0].getparent()
            start=find_paragraph(body, '{{cve_start}}')
            end=find_paragraph(body, '{{cve_end}}')
            start.addprevious(end)
        with self.assertRaisesRegex(ValueError,'urutan penanda'):
            self.modified(reorder)

    def test_section_break_in_repeat_block_rejected(self):
        def edit(d,tpl):
            sect=deepcopy(tpl.nodes[tpl.issue_end+1])
            tpl.nodes[tpl.issue_start].addnext(sect)
        with self.assertRaisesRegex(ValueError,'section break'): self.modified(edit)

    def test_unmarked_placeholder(self):
        def edit(d,tpl):
            p=d.add_paragraph('{{custom}}'); tpl.nodes[tpl.issue_start].addprevious(p._p)
        with self.assertRaisesRegex(ValueError,'placeholder'): self.modified(edit)


if __name__=='__main__':
    unittest.main()

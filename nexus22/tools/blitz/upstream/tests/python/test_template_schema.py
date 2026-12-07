import tempfile, unittest
from pathlib import Path
from io import BytesIO
from copy import deepcopy
from zipfile import ZipFile
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from engine.generate import generate_docx, ROOT
from engine.template_schema import resolve

SAMPLE=(ROOT/'contoh.md').read_text(encoding='utf-8')

class TestTemplateSchema(unittest.TestCase):
    def render(self, template, text=SAMPLE):
        out=BytesIO(); generate_docx(text,out,template); out.seek(0)
        return Document(out)

    def modified(self, edit):
        with tempfile.TemporaryDirectory() as tmp:
            d=Document(ROOT/'template.docx'); nodes,pos=resolve(d)
            edit(d,nodes,pos); path=Path(tmp)/'modified.docx'; d.save(path)
            return self.render(path)

    def test_new_section_preserved(self):
        master=Document(ROOT/'template.docx'); out=self.render(ROOT/'template.docx')
        self.assertEqual(len(out.sections),2)
        for a,b in zip(master.sections,out.sections):
            self.assertEqual(a._sectPr.xml,b._sectPr.xml)
        self.assertEqual(sum(len(n.xpath('.//w:drawing')) for n in master.element.body),sum(len(n.xpath('.//w:drawing')) for n in out.element.body))
        self.assertFalse(next(p for p in out.paragraphs if p.text.strip()=='PEMBAHASAN ISU').paragraph_format.page_break_before)

    def test_legacy(self):
        out=self.render(ROOT/'template_legacy.docx')
        self.assertEqual(len(out.sections),1)
        self.assertTrue(next(p for p in out.paragraphs if p.text.strip()=='PEMBAHASAN ISU').paragraph_format.page_break_before)
        self.assertNotIn('{{',out.element.body.xml)
        self.assertEqual(len(out.element.body.xpath('.//w:bookmarkStart')),3)

    def test_insert_static_nodes(self):
        def edit(d,nodes,pos):
            for idx,text in [(1,'Dekorasi depan'),(10,'Dekorasi isu'),(24,'Dekorasi akhir')]:
                p=d.add_paragraph(text); nodes[pos[idx]].addprevious(p._p)
        out=self.modified(edit); texts=[p.text for p in out.paragraphs]
        self.assertEqual(texts.count('Dekorasi depan'),1)
        self.assertEqual(texts.count('Dekorasi isu'),3)
        self.assertEqual(texts.count('Dekorasi akhir'),1)
        self.assertEqual(len(out.sections),2)

    def test_missing_marker(self):
        def edit(d,nodes,pos): nodes[pos[8]].getparent().remove(nodes[pos[8]])
        with self.assertRaisesRegex(ValueError,'issue_title'): self.modified(edit)

    def test_duplicate_marker(self):
        def edit(d,nodes,pos): nodes[pos[8]].addnext(deepcopy(nodes[pos[8]]))
        with self.assertRaisesRegex(ValueError,'issue_title'): self.modified(edit)

    def test_invalid_table_shape(self):
        def edit(d,nodes,pos): nodes[pos[21]].remove(nodes[pos[21]].tr_lst[-1])
        with self.assertRaisesRegex(ValueError,'priority'): self.modified(edit)

    def test_split_runs(self):
        from docx.text.paragraph import Paragraph
        def edit(d,nodes,pos):
            p=Paragraph(nodes[pos[8]],d); p.clear(); p.add_run('{{ju'); p.add_run('dul}}')
        out=self.modified(edit); self.assertNotIn('{{',out.element.body.xml)

    def test_section_break_in_repeat_block_rejected(self):
        def edit(d,nodes,pos): nodes[pos[8]].addnext(deepcopy(nodes[pos[6]-1]))
        with self.assertRaisesRegex(ValueError,'section break'): self.modified(edit)

    def test_unmarked_placeholder(self):
        def edit(d,nodes,pos):
            p=d.add_paragraph('{{custom}}'); nodes[pos[1]].addprevious(p._p)
        with self.assertRaisesRegex(ValueError,'placeholder'): self.modified(edit)

if __name__=='__main__': unittest.main()

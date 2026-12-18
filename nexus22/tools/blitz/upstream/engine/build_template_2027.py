"""Bangun master alir Cyber Blitz 2027 dari aset visual template yang diunggah.

Master ini menggantikan kanvas floating text box dengan paragraf/tabel Word
normal agar isi dapat mengalir lintas halaman. Gambar dekoratif, banner judul,
logo, dan footer tetap dipertahankan sebagai aset.
"""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'assets' / '2027'
OUT = ROOT / 'template.docx'

NAVY = '102B49'
BLUE = '1761AD'
BANNER = '56ACD9'
PANEL = 'D6ECF7'
LINE = '9CCBE8'
MUTED = '607286'
INK = '384E65'
PALE = 'F3F6FA'


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn('w:shd'))
    if old is not None:
        tcPr.remove(old)
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill)
    tcPr.append(shd)


def cell_margins(cell, top=80, left=120, bottom=80, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn('w:tcMar'))
    if old is not None:
        tcPr.remove(old)
    mar = OxmlElement('w:tcMar')
    for edge, value in zip(('top', 'left', 'bottom', 'right'), (top, left, bottom, right)):
        el = OxmlElement('w:' + edge)
        el.set(qn('w:w'), str(value))
        el.set(qn('w:type'), 'dxa')
        mar.append(el)
    tcPr.append(mar)


def cell_border(cell, color=LINE, sz=8):
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn('w:tcBorders'))
    if old is not None:
        tcPr.remove(old)
    borders = OxmlElement('w:tcBorders')
    for edge in ('top', 'left', 'bottom', 'right'):
        el = OxmlElement('w:' + edge)
        el.set(qn('w:val'), 'single')
        el.set(qn('w:sz'), str(sz))
        el.set(qn('w:space'), '0')
        el.set(qn('w:color'), color)
        borders.append(el)
    tcPr.append(borders)


def no_table_borders(table):
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn('w:tblBorders'))
    if old is not None:
        tblPr.remove(old)
    borders = OxmlElement('w:tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        el = OxmlElement('w:' + edge)
        el.set(qn('w:val'), 'nil')
        borders.append(el)
    tblPr.append(borders)


def table_borders(table, color='D9E2EC', sz=6):
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn('w:tblBorders'))
    if old is not None:
        tblPr.remove(old)
    borders = OxmlElement('w:tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        el = OxmlElement('w:' + edge)
        el.set(qn('w:val'), 'single')
        el.set(qn('w:sz'), str(sz))
        el.set(qn('w:space'), '0')
        el.set(qn('w:color'), color)
        borders.append(el)
    tblPr.append(borders)


def fixed_table(table, widths):
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    tblPr = table._tbl.tblPr
    layout = OxmlElement('w:tblLayout')
    layout.set(qn('w:type'), 'fixed')
    tblPr.append(layout)
    grid = table._tbl.tblGrid
    for g, width in zip(grid.gridCol_lst, widths):
        g.set(qn('w:w'), str(int(width.inches * 1440)))
    for row in table.rows:
        for cell, width in zip(row.cells, widths):
            cell.width = width


def row_repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement('w:tblHeader')
    el.set(qn('w:val'), 'true')
    trPr.append(el)


def para(cell_or_doc, text='', *, size=10, bold=False, color=INK, align=None, before=0, after=0, line=1.08):
    p = cell_or_doc.add_paragraph()
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = line
    if align is not None:
        p.alignment = align
    if text:
        r = p.add_run(text)
        r.font.name = 'Calibri'
        r.font.size = Pt(size)
        r.bold = bold
        r.font.color.rgb = RGBColor.from_string(color)
    return p


def first_para(cell, text='', *, size=10, bold=False, color=INK, align=None, before=0, after=0, line=1.08):
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = line
    if align is not None:
        p.alignment = align
    if text:
        r = p.add_run(text)
        r.font.name = 'Calibri'
        r.font.size = Pt(size)
        r.bold = bold
        r.font.color.rgb = RGBColor.from_string(color)
    return p


def add_picture(container, name, width, *, keep=False):
    p = container.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1
    if keep:
        p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(ASSETS / name), width=width)
    return p


def add_picture_cell(cell, name, width, align=WD_ALIGN_PARAGRAPH.LEFT, *, keep=False):
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1
    if keep:
        p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(ASSETS / name), width=width)
    return p


def add_field(paragraph, instr):
    run = paragraph.add_run()
    fld_begin = OxmlElement('w:fldChar')
    fld_begin.set(qn('w:fldCharType'), 'begin')
    instr_el = OxmlElement('w:instrText')
    instr_el.set(qn('xml:space'), 'preserve')
    instr_el.text = f' {instr} '
    fld_sep = OxmlElement('w:fldChar')
    fld_sep.set(qn('w:fldCharType'), 'separate')
    txt = OxmlElement('w:t')
    txt.text = '1'
    fld_end = OxmlElement('w:fldChar')
    fld_end.set(qn('w:fldCharType'), 'end')
    run._r.append(fld_begin)
    run._r.append(instr_el)
    run._r.append(fld_sep)
    run._r.append(txt)
    run._r.append(fld_end)
    run.font.name = 'Calibri'
    run.font.size = Pt(8)
    run.font.color.rgb = RGBColor.from_string(MUTED)
    return run


def add_tlp_footer(section, image_name, *, page_number=False):
    footer = section.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1
    p.add_run().add_picture(str(ASSETS / image_name), width=Inches(7.27))
    if page_number:
        p2 = footer.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p2.paragraph_format.space_before = Pt(0)
        p2.paragraph_format.space_after = Pt(0)
        add_field(p2, 'PAGE')
        r = p2.add_run(' / ')
        r.font.name = 'Calibri'
        r.font.size = Pt(8)
        r.font.color.rgb = RGBColor.from_string(MUTED)
        add_field(p2, 'NUMPAGES')


def setup_section(section, *, margin=0.45):
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.left_margin = Inches(0.5)
    section.right_margin = Inches(0.5)
    section.top_margin = Inches(margin)
    section.bottom_margin = Inches(margin)
    section.header_distance = Inches(0.2)
    section.footer_distance = Inches(0.2)


def build():
    doc = Document()
    # Default text style.
    normal = doc.styles['Normal']
    normal.font.name = 'Calibri'
    normal.font.size = Pt(10)
    normal.paragraph_format.space_after = Pt(0)

    sec0 = doc.sections[0]
    setup_section(sec0)
    add_tlp_footer(sec0, 'footer_tlp.png')

    # ---------------- COVER ----------------
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.tab_stops.add_tab_stop(Inches(7.27), alignment=2)  # right
    r = p.add_run('EDISI {{edisi}} | {{tanggal}}')
    r.font.name = 'Calibri'
    r.font.size = Pt(9)
    r.bold = True
    r.font.color.rgb = RGBColor.from_string(MUTED)
    r = p.add_run('\thttps://idsirtii.bssn.go.id')
    r.font.name = 'Calibri'
    r.font.size = Pt(8)
    r.font.color.rgb = RGBColor.from_string(BLUE)

    add_picture(doc, 'logo_cyberblitz.png', Inches(7.27))

    add_picture(doc, 'banner_sorotan.png', Inches(3.25), keep=True)

    highlights = doc.add_table(rows=1, cols=3)
    fixed_table(highlights, [Inches(2.38), Inches(2.38), Inches(2.38)])
    no_table_borders(highlights)
    for idx, cell in enumerate(highlights.rows[0].cells):
        shade(cell, PANEL)
        cell_margins(cell, top=110, left=140, bottom=110, right=140)
        first_para(cell, f'#{idx + 1}', size=25, bold=True, color='7CC4E8', after=4, line=1)
        para(cell, '{{arahan}}', size=9, bold=True, color='2466A2', after=4)
        para(cell, '{{judul_singkat}}', size=11, bold=True, color=NAVY, after=5, line=1.08)
        para(cell, '{{ringkasan}}', size=9.2, color=INK, after=4, line=1.08)

    add_picture(doc, 'banner_daftar.png', Inches(3.1), keep=True)

    issue_list = doc.add_table(rows=2, cols=4)
    fixed_table(issue_list, [Inches(0.65), Inches(3.55), Inches(1.55), Inches(1.52)])
    table_borders(issue_list, color='D9E2EC', sz=6)
    headers = ('NO', 'ISU', 'ARAHAN', 'PRIORITAS')
    for cell, text in zip(issue_list.rows[0].cells, headers):
        shade(cell, BANNER)
        cell_margins(cell, top=90, left=100, bottom=90, right=100)
        first_para(cell, text, size=9.5, bold=True, color='FFFFFF', align=WD_ALIGN_PARAGRAPH.CENTER)
    row_repeat_header(issue_list.rows[0])
    for cell, marker in zip(issue_list.rows[1].cells, ('{{no}}', '{{judul_singkat}}', '{{arahan}}', '{{prioritas}}')):
        shade(cell, 'FFFFFF')
        cell_margins(cell, top=95, left=100, bottom=95, right=100)
        first_para(cell, marker, size=9.5, color=INK)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run('Cara membaca: prioritas menunjukkan tingkat kepentingan isu, sedangkan arahan menunjukkan tindakan yang disarankan. Rincian penilaian tersedia pada Panduan Membaca di akhir buletin.')
    r.font.name = 'Calibri'
    r.font.size = Pt(8)
    r.font.color.rgb = RGBColor.from_string(MUTED)

    # ---------------- ISSUES ----------------
    sec1 = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_section(sec1)
    add_tlp_footer(sec1, 'footer_tlp_issue.png', page_number=True)

    # Range markers for the repeated issue prototype.
    para(doc, '{{issue_start}}', size=1, color='FFFFFF')

    header = doc.add_table(rows=1, cols=2)
    fixed_table(header, [Inches(5.1), Inches(2.17)])
    no_table_borders(header)
    left = header.cell(0, 0)
    cell_margins(left, top=0, left=0, bottom=0, right=0)
    p = left.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1
    p.add_run().add_picture(str(ASSETS / 'hash.png'), width=Inches(0.33))
    r = p.add_run('{{nomor}}')
    r.font.name = 'Calibri'
    r.font.size = Pt(26)
    r.bold = True
    r.font.color.rgb = RGBColor.from_string('7CC4E8')
    para(left, '{{judul}}', size=16, bold=True, color=NAVY, after=2, line=1.05)
    right = header.cell(0, 1)
    cell_margins(right, top=0, left=0, bottom=0, right=0)
    add_picture_cell(right, 'issue_logo.png', Inches(2.05), WD_ALIGN_PARAGRAPH.RIGHT)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run('{{arahan}} | {{prioritas}} | {{cakupan}}')
    r.font.name = 'Calibri'
    r.font.size = Pt(9)
    r.bold = True
    r.font.color.rgb = RGBColor.from_string(INK)

    # Ringkasan + Perkembangan
    top = doc.add_table(rows=2, cols=2)
    fixed_table(top, [Inches(3.56), Inches(3.71)])
    no_table_borders(top)
    for cell, image in zip(top.rows[0].cells, ('banner_ringkasan.png', 'banner_perkembangan.png')):
        cell_margins(cell, top=0, left=0, bottom=0, right=0)
        add_picture_cell(cell, image, Inches(2.85), keep=True)
    c = top.cell(1, 0)
    shade(c, PANEL)
    cell_margins(c, top=110, left=140, bottom=110, right=140)
    first_para(c, '{{ringkasan}}', size=10, color=INK, line=1.1)
    c = top.cell(1, 1)
    shade(c, 'FFFFFF')
    cell_border(c)
    cell_margins(c, top=110, left=140, bottom=110, right=140)
    first_para(c, '{{perkembangan}}', size=10, color=INK, line=1.1)

    # Kaitan
    add_picture(doc, 'banner_kaitan.png', Inches(4.25), keep=True)
    t = doc.add_table(rows=1, cols=1)
    fixed_table(t, [Inches(7.27)])
    no_table_borders(t)
    c = t.cell(0, 0)
    shade(c, 'FFFFFF')
    cell_border(c)
    cell_margins(c, top=100, left=140, bottom=100, right=140)
    first_para(c, '{{kaitan_indonesia}}', size=10, color=INK, line=1.1)

    # Analisis
    add_picture(doc, 'banner_analisis.png', Inches(4.25), keep=True)
    t = doc.add_table(rows=1, cols=1)
    fixed_table(t, [Inches(7.27)])
    no_table_borders(t)
    c = t.cell(0, 0)
    shade(c, 'FFFFFF')
    cell_border(c)
    cell_margins(c, top=100, left=140, bottom=100, right=140)
    first_para(c, '{{analisis}}', size=10, color=INK, line=1.1)

    # CVE block: optional range.
    para(doc, '{{cve_start}}', size=1, color='FFFFFF')
    add_picture(doc, 'banner_cve.png', Inches(3.1), keep=True)
    para(doc, '{{cve}}', size=10, color=INK)
    para(doc, '{{cve_end}}', size=1, color='FFFFFF')

    # Rekomendasi + Penilaian Prioritas
    bottom = doc.add_table(rows=2, cols=2)
    fixed_table(bottom, [Inches(3.56), Inches(3.71)])
    no_table_borders(bottom)
    for cell, image in zip(bottom.rows[0].cells, ('banner_rekomendasi.png', 'banner_prioritas.png')):
        cell_margins(cell, top=0, left=0, bottom=0, right=0)
        add_picture_cell(cell, image, Inches(2.85), keep=True)
    c = bottom.cell(1, 0)
    shade(c, PANEL)
    cell_margins(c, top=110, left=140, bottom=110, right=140)
    first_para(c, '{{rekomendasi}}', size=10, color=INK, line=1.1)
    c = bottom.cell(1, 1)
    shade(c, 'FFFFFF')
    cell_border(c)
    cell_margins(c, top=80, left=100, bottom=80, right=100)
    # Replace the default paragraph with the priority nested table.
    c._tc.remove(c.paragraphs[0]._p)
    prio = c.add_table(rows=6, cols=2)
    fixed_table(prio, [Inches(2.42), Inches(0.95)])
    table_borders(prio, color='FFFFFF', sz=4)
    labels = ('DAMPAK', 'EKSPLOITASI', 'KAITAN INDONESIA', 'SOROTAN MEDIA', 'KEBARUAN', 'TOTAL')
    for idx, (label, row) in enumerate(zip(labels, prio.rows)):
        lc, sc = row.cells
        shade(lc, PANEL if idx < 5 else 'B9DDF1')
        cell_margins(lc, top=55, left=90, bottom=55, right=70)
        first_para(lc, label, size=8.5, bold=True, color=NAVY)
        shade(sc, 'FFFFFF' if idx < 5 else 'B9DDF1')
        cell_margins(sc, top=55, left=70, bottom=55, right=70)
        first_para(sc, '{{skor}}', size=9, bold=True, color='0B4F9C', align=WD_ALIGN_PARAGRAPH.RIGHT)

    # Sumber
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement('w:pBdr')
    bottom_border = OxmlElement('w:bottom')
    bottom_border.set(qn('w:val'), 'single')
    bottom_border.set(qn('w:sz'), '6')
    bottom_border.set(qn('w:space'), '2')
    bottom_border.set(qn('w:color'), '9CCBE8')
    bdr.append(bottom_border)
    pPr.append(bdr)
    r = p.add_run('Sumber Rujukan')
    r.font.name = 'Calibri'
    r.font.size = Pt(9.5)
    r.bold = True
    r.font.color.rgb = RGBColor.from_string(BLUE)

    para(doc, '{{sumber}}', size=9, color=INK)
    para(doc, '{{issue_end}}', size=1, color='FFFFFF')

    # ---------------- GUIDE IMAGE ----------------
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_section(sec2)
    sec2.left_margin = sec2.right_margin = sec2.top_margin = sec2.bottom_margin = Inches(0)
    sec2.header_distance = sec2.footer_distance = Inches(0)
    sec2.footer.is_linked_to_previous = False
    # Clear footer.
    for p in list(sec2.footer.paragraphs):
        p._p.getparent().remove(p._p)
    sec2.footer.add_paragraph()
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1
    p.add_run().add_picture(str(ASSETS / 'guide_page.png'), width=Inches(8.27), height=Inches(11.69))

    # ---------------- CVE GUIDE ----------------
    sec3 = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_section(sec3)
    add_tlp_footer(sec3, 'footer_tlp_issue.png')

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run('Panduan Penilaian CVE')
    r.font.name = 'Calibri'
    r.font.size = Pt(18)
    r.bold = True
    r.font.color.rgb = RGBColor.from_string(NAVY)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.1
    r = p.add_run(
        'Penilaian CVE menunjukkan tingkat keparahan teknis kerentanan berdasarkan skor CVSS. '
        'Penilaian ini terpisah dari Penilaian Prioritas lima aspek yang menggambarkan kepentingan isu '
        'dalam konteks pembaca buletin. Status eksploitasi pada CISA KEV dan EPSS ditampilkan sebagai '
        'konteks tambahan, bukan pengganti skor CVSS.'
    )
    r.font.name = 'Calibri'
    r.font.size = Pt(10)
    r.font.color.rgb = RGBColor.from_string(INK)

    table = doc.add_table(rows=6, cols=3)
    fixed_table(table, [Inches(1.35), Inches(1.45), Inches(4.47)])
    table_borders(table, color='D9E2EC', sz=6)
    for cell, text in zip(table.rows[0].cells, ('SKOR CVSS', 'LABEL', 'MAKNA')):
        shade(cell, BANNER)
        cell_margins(cell, top=80, left=100, bottom=80, right=100)
        first_para(cell, text, size=9.5, bold=True, color='FFFFFF', align=WD_ALIGN_PARAGRAPH.CENTER)
    rows = (
        ('9.0 - 10.0', 'KRITIS', 'Dampak tinggi dan dapat dieksploitasi; prioritaskan penanganan segera.'),
        ('7.0 - 8.9', 'TINGGI', 'Dampak signifikan; perlu tindakan prioritas tinggi.'),
        ('4.0 - 6.9', 'SEDANG', 'Dampak terbatas atau memerlukan kondisi tertentu.'),
        ('0.1 - 3.9', 'RENDAH', 'Dampak kecil dan eksploitasi terbatas.'),
        ('0.0', 'TIDAK ADA', 'Tidak ada dampak kerentanan yang terukur.'),
    )
    for row, values in zip(table.rows[1:], rows):
        for idx, (cell, text) in enumerate(zip(row.cells, values)):
            cell_margins(cell, top=70, left=100, bottom=70, right=100)
            shade(cell, PALE if idx == 0 else 'FFFFFF')
            first_para(cell, text, size=9.5, bold=(idx < 2), color=NAVY if idx < 2 else INK)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.line_spacing = 1.1
    r = p.add_run(
        'CISA KEV: tulis "Ya" beserta tanggal bila CVE tercatat dalam katalog eksploitasi yang diketahui. '
        'EPSS: tuliskan probabilitas eksploitasi beserta tanggal pengambilan data. Jika data belum tersedia, '
        'gunakan "Belum tersedia" atau "Belum diverifikasi" dan jangan mengarang angka.'
    )
    r.font.name = 'Calibri'
    r.font.size = Pt(10)
    r.font.color.rgb = RGBColor.from_string(INK)

    doc.save(OUT)
    print(f'Master ditulis: {OUT} ({OUT.stat().st_size} bytes)')


if __name__ == '__main__':
    build()

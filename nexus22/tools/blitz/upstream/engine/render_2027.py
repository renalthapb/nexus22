"""Renderer skema 3 (2027) berbasis aliran paragraf/tabel Word."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import re

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.text.paragraph import Paragraph
from docx.opc.constants import RELATIONSHIP_TYPE as RT

try:
    from . import design as ui
    from .template_schema import node_text
except ImportError:
    import design as ui
    from template_schema import node_text

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'assets' / '2027'
ACTIONS = {'TANGANI SEGERA': 'C00000', 'TINDAK LANJUT': 'E36C09', 'PANTAU': '2878B5'}
DAYS = 'Senin Selasa Rabu Kamis Jumat Sabtu Minggu'.split()
MONTHS = 'Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember'.split()
VULN = ['CVE', 'CVSS', 'CISA KEV', 'EPSS', 'Status eksploitasi', 'Versi perbaikan', 'Paparan di Indonesia']


def priority(total):
    return ('SANGAT TINGGI', 'C00000') if total >= 13 else ('TINGGI', 'E36C09') if total >= 10 else ('SEDANG', '00A050')


def clean_ids(e):
    for el in e.iter():
        for key in list(el.attrib):
            if key.endswith('}paraId') or key.endswith('}textId'):
                del el.attrib[key]
    return e


# ---------------------------------------------------------------------------
# Basic formatting helpers
# ---------------------------------------------------------------------------
def font(run, size=10, bold=False, color=ui.INK, italic=False):
    run.font.name = 'Calibri'
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor.from_string(color)
    return run


def inline(p, text, size=10, bold=False, color=ui.INK):
    for token in re.split(r'(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)', text):
        if not token:
            continue
        if token.startswith('**'):
            font(p.add_run(token[2:-2]), size, True, color)
        elif token.startswith('*'):
            font(p.add_run(token[1:-1]), size, bold, color, True)
        elif token.startswith('`'):
            r = font(p.add_run(token[1:-1]), size, bold, color)
            r.font.name = 'Consolas'
        else:
            font(p.add_run(token), size, bold, color)


def chip(p, text, color, size=9, *, classic=False):
    bg, fg = (color, 'FFFFFF') if classic else ui.BADGES[color]
    r = font(p.add_run(text if classic else ' ' + text.strip() + ' '), size, True, fg)
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:fill'), bg)
    r._r.get_or_add_rPr().append(shd)


def link(p, label, *, anchor=None, url=None, size=10, bold=False, color=ui.NAVY):
    h = OxmlElement('w:hyperlink')
    if anchor:
        h.set(qn('w:anchor'), anchor)
    else:
        h.set(qn('r:id'), p.part.relate_to(url, RT.HYPERLINK, is_external=True))
    r = font(p.add_run(label), size, bold, color)
    r.underline = bool(url)
    h.append(r._r)
    p._p.append(h)


def bookmark(p, num):
    a = OxmlElement('w:bookmarkStart')
    a.set(qn('w:id'), str(num))
    a.set(qn('w:name'), f'Isu{num}')
    b = OxmlElement('w:bookmarkEnd')
    b.set(qn('w:id'), str(num))
    p._p.insert(1 if p._p.pPr is not None else 0, a)
    p._p.append(b)


def clear_paragraph(p):
    p.clear()
    return p


def clear_tc(tc):
    for child in list(tc):
        if child.tag in (qn('w:p'), qn('w:tbl')):
            tc.remove(child)


def tc_add_p(tc, doc):
    p = OxmlElement('w:p')
    tc.append(p)
    return Paragraph(p, doc)


def cell_add_p(cell, doc):
    return tc_add_p(cell._tc, doc)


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


def cell_border(cell, color='9CCBE8', sz=8):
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
    old = tblPr.find(qn('w:tblLayout'))
    if old is not None:
        tblPr.remove(old)
    layout = OxmlElement('w:tblLayout')
    layout.set(qn('w:type'), 'fixed')
    tblPr.append(layout)
    grid = table._tbl.tblGrid
    for g, width in zip(grid.gridCol_lst, widths):
        g.set(qn('w:w'), str(int(width.inches * 1440)))
    for row in table.rows:
        for cell, width in zip(row.cells, widths):
            cell.width = width


def set_cell_text(cell, text, size=9.5, bold=False, color=ui.INK, align=None, doc=None):
    clear_tc(cell._tc)
    p = cell_add_p(cell, doc or cell)
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.05
    font(p.add_run(text), size, bold, color)
    return p


def add_bullets(tc, doc, lines, size=10, color=ui.INK):
    for line in lines:
        p = tc_add_p(tc, doc)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.08
        p.paragraph_format.left_indent = Pt(11)
        p.paragraph_format.first_line_indent = Pt(-11)
        font(p.add_run('•  '), size, False, ui.BLUE)
        inline(p, line, size, color=color)


def add_text_blocks(tc, doc, blocks, size=10, color=ui.INK):
    for block in blocks:
        p = tc_add_p(tc, doc)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.1
        inline(p, block, size, color=color)


def find_marker_paragraph(root, marker):
    for p_el in root.iter(qn('w:p')):
        if marker in ''.join(p_el.xpath('.//w:t/text()')):
            return p_el
    return None


def find_marker_tc(root, marker):
    p_el = find_marker_paragraph(root, marker)
    if p_el is None:
        return None
    node = p_el.getparent()
    while node is not None and node.tag != qn('w:tc'):
        node = node.getparent()
    return node


def replace_marker_in_runs(p_el, marker, value):
    """Ganti penanda yang mungkin terpecah ke beberapa run/t node."""
    nodes = [t for t in p_el.xpath('.//w:t')]
    full = ''.join(t.text or '' for t in nodes)
    start = full.find(marker)
    if start < 0:
        return False
    end = start + len(marker)
    spans = []
    pos = 0
    for t in nodes:
        text = t.text or ''
        spans.append((t, pos, pos + len(text), text))
        pos += len(text)
    affected = [(t, a, b, text) for t, a, b, text in spans if a < end and b > start]
    if not affected:
        return False
    first_t, first_a, _, first_text = affected[0]
    _, last_a, last_b, last_text = affected[-1]
    prefix = first_text[:max(start, first_a) - first_a]
    suffix = last_text[min(end, last_b) - last_a:]
    first_t.text = prefix + value + suffix
    for t, *_ in affected[1:]:
        t.text = ''
    return True


def token_for_issue(num):
    return f'Isu{num}'


# ---------------------------------------------------------------------------
# Cover
# ---------------------------------------------------------------------------
def fill_metadata(doc, meta):
    dt = meta['Tanggal']
    for p in doc.paragraphs:
        if '{{edisi}}' in p.text:
            p.clear()
            r = font(p.add_run(f"EDISI {meta['Edisi']} | {DAYS[dt.weekday()]}, {dt.day} {MONTHS[dt.month - 1]} {dt.year}"), 9, True, ui.MUTED)
            r = font(p.add_run('\thttps://idsirtii.bssn.go.id'), 8, False, ui.BLUE)
            break


def trim_highlight_columns(table, n):
    full = sum(int(g.get(qn('w:w'))) for g in table._tbl.tblGrid.gridCol_lst)
    for row in table.rows:
        for tc in list(row._tr.tc_lst)[n:]:
            row._tr.remove(tc)
    grid = table._tbl.tblGrid
    for g in list(grid.gridCol_lst)[n:]:
        grid.remove(g)
    width = full // n
    for g in grid.gridCol_lst:
        g.set(qn('w:w'), str(width))
    for row in table.rows:
        for c in row.cells:
            c._tc.get_or_add_tcPr().get_or_add_tcW().set(qn('w:w'), str(width))


def fill_highlights(table, issues, doc):
    n = min(3, len(issues))
    trim_highlight_columns(table, n)
    for k, item in enumerate(issues[:n], 1):
        cell = table.cell(0, k - 1)
        clear_tc(cell._tc)
        shade(cell, 'D6ECF7')
        cell_margins(cell, top=110, left=140, bottom=110, right=140)
        p = tc_add_p(cell._tc, doc)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1
        font(p.add_run(f'#{k}'), 25, True, '7CC4E8')
        p = tc_add_p(cell._tc, doc)
        p.paragraph_format.space_after = Pt(4)
        chip(p, item['meta']['Arahan'], ACTIONS[item['meta']['Arahan']], 9)
        p = tc_add_p(cell._tc, doc)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.line_spacing = 1.08
        link(p, item['meta']['Judul singkat'], anchor=token_for_issue(k), size=11, bold=True, color=ui.NAVY)
        p = tc_add_p(cell._tc, doc)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.08
        inline(p, item['meta']['Sorotan'], 9.2, color=ui.INK)
        p = tc_add_p(cell._tc, doc)
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.space_after = Pt(0)
        p.add_run().add_picture(str(ASSETS / 'deco_corner.png'), width=Inches(0.28))


def fill_issue_list(table, issues, doc):
    base = clean_ids(deepcopy(table.rows[1]._tr))
    table._tbl.remove(table.rows[1]._tr)
    for k, item in enumerate(issues, 1):
        table._tbl.append(clean_ids(deepcopy(base)))
        row = table.rows[-1]
        m = item['meta']
        pr, pc = priority(item['total'])
        set_cell_text(row.cells[0], str(k), 9.5, True, '222222', WD_ALIGN_PARAGRAPH.CENTER, doc)
        c = row.cells[1]
        clear_tc(c._tc)
        p = cell_add_p(c, doc)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        link(p, m['Judul singkat'], anchor=token_for_issue(k), size=9.5, color='20365C')
        for c, text, color in ((row.cells[2], m['Arahan'], ACTIONS[m['Arahan']]), (row.cells[3], f'{pr} - {item["total"]}', pc)):
            clear_tc(c._tc)
            p = cell_add_p(c, doc)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            chip(p, text, color, 8.5, classic=True)


# ---------------------------------------------------------------------------
# CVE
# ---------------------------------------------------------------------------
def keep_tbl_element_together(tbl):
    """Cegah tabel kecil terpotong antar halaman atau barisnya terpisah."""
    rows = tbl.xpath('./w:tr')
    for idx, row in enumerate(rows):
        trPr = row.get_or_add_trPr()
        if trPr.find(qn('w:cantSplit')) is None:
            el = OxmlElement('w:cantSplit')
            trPr.append(el)
        if idx < len(rows) - 1:
            for p in row.xpath('.//w:p'):
                p.get_or_add_pPr().get_or_add_keepNext()


def keep_table_together(table):
    keep_tbl_element_together(table._tbl)


def build_cve_table(doc, cve):
    table = doc.add_table(rows=7, cols=4)
    tbl = table._tbl
    tbl.getparent().remove(tbl)
    fixed_table(table, [Inches(1.2), Inches(3.2), Inches(1.4), Inches(1.47)])
    table_borders(table, color='D9E2EC', sz=6)
    for row, label in zip(table.rows, VULN):
        lc, vc = row.cells[0], row.cells[1]
        shade(lc, 'EDF3FA')
        cell_margins(lc, top=55, left=80, bottom=55, right=70)
        first = lc.paragraphs[0]
        first.paragraph_format.space_before = Pt(0)
        first.paragraph_format.space_after = Pt(0)
        font(first.add_run(label), 8.5, True, '20365C')
        shade(vc, 'FFFFFF')
        cell_margins(vc, top=55, left=80, bottom=55, right=70)
        p = vc.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        font(p.add_run(cve['fields'][label]), 8.5, False, '222222')
    merged = table.cell(0, 2).merge(table.cell(6, 3))
    shade(merged, cve['severity_color'])
    cell_margins(merged, top=90, left=130, bottom=90, right=130)
    clear_tc(merged._tc)
    p = cell_add_p(merged, doc)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    score_text = '—' if cve['cvss'] is None else f"{cve['cvss']:.1f}"
    font(p.add_run(score_text), 24, True, 'FFFFFF')
    p = cell_add_p(merged, doc)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(8)
    font(p.add_run(cve['severity']), 10, True, 'FFFFFF')
    p = cell_add_p(merged, doc)
    p.paragraph_format.space_after = Pt(2)
    font(p.add_run('CISA KEV: ' + cve['fields']['CISA KEV']), 8, False, 'FFFFFF')
    p = cell_add_p(merged, doc)
    p.paragraph_format.space_after = Pt(2)
    font(p.add_run('EPSS: ' + cve['fields']['EPSS']), 8, False, 'FFFFFF')
    keep_table_together(table)
    return tbl


# ---------------------------------------------------------------------------
# Issue block
# ---------------------------------------------------------------------------
def insert_paragraph_after(p, doc):
    new_p = OxmlElement('w:p')
    p._p.addnext(new_p)
    return Paragraph(new_p, doc)


def fill_sources(p_el, sources, doc):
    p = Paragraph(p_el, doc)
    p.clear()
    current = p
    for idx, (label, url) in enumerate(sources):
        if idx:
            current = insert_paragraph_after(current, doc)
        current.paragraph_format.space_before = Pt(0)
        current.paragraph_format.space_after = Pt(2)
        current.paragraph_format.line_spacing = 1.05
        current.paragraph_format.left_indent = Pt(10)
        current.paragraph_format.first_line_indent = Pt(-10)
        font(current.add_run('•  '), 9, False, ui.BLUE)
        link(current, label, url=url, size=9, color=ui.NAVY)


def render_issue_nodes(proto, k, item, doc):
    nodes = [clean_ids(deepcopy(n)) for n in proto]
    # CVE range is optional; keep banner only when data exists and replace marker with a table.
    cve_start = next((n for n in nodes if n.tag == qn('w:p') and node_text(n) == '{{cve_start}}'), None)
    cve_end = next((n for n in nodes if n.tag == qn('w:p') and node_text(n) == '{{cve_end}}'), None)
    cve_marker = next((n for n in nodes if n.tag == qn('w:p') and '{{cve}}' in node_text(n)), None)
    if cve_start is not None and cve_end is not None:
        if item.get('cve'):
            tbl = build_cve_table(doc, item['cve']) if cve_marker is not None else None
            result_nodes = []
            for n in nodes:
                if n is cve_start or n is cve_end:
                    continue
                if n is cve_marker and tbl is not None:
                    result_nodes.append(tbl)
                else:
                    result_nodes.append(n)
            nodes = result_nodes
        else:
            drop = False
            kept = []
            for n in nodes:
                if n is cve_start:
                    drop = True
                    continue
                if n is cve_end:
                    drop = False
                    continue
                if not drop:
                    kept.append(n)
            nodes = kept

    root = OxmlElement('w:body')
    for n in nodes:
        root.append(n)

    # Nomor isu.
    p_el = find_marker_paragraph(root, '{{nomor}}')
    if p_el is not None:
        replace_marker_in_runs(p_el, '{{nomor}}', str(k))

    # Judul + bookmark.
    p_el = find_marker_paragraph(root, '{{judul}}')
    if p_el is not None:
        p = Paragraph(p_el, doc)
        p.clear()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.05
        font(p.add_run(item['title']), 16, True, ui.NAVY)
        bookmark(p, k)

    # Meta badges.
    p_el = find_marker_paragraph(root, '{{arahan}}')
    if p_el is not None and '{{prioritas}}' in node_text(p_el):
        p = Paragraph(p_el, doc)
        p.clear()
        m = item['meta']
        pr, pc = priority(item['total'])
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(6)
        chip(p, m['Arahan'], ACTIONS[m['Arahan']], 9)
        font(p.add_run('   '), 9, False, ui.MUTED)
        chip(p, f'{pr} - {item["total"]}/15', pc, 9)
        font(p.add_run('   '), 9, False, ui.MUTED)
        chip(p, m['Cakupan'], '2878B5', 9)

    # Section text cells.
    tc = find_marker_tc(root, '{{ringkasan}}')
    if tc is not None:
        clear_tc(tc)
        add_text_blocks(tc, doc, item['sections']['Ringkasan'])
    tc = find_marker_tc(root, '{{perkembangan}}')
    if tc is not None:
        clear_tc(tc)
        add_bullets(tc, doc, item['sections']['Perkembangan terkini'])
    tc = find_marker_tc(root, '{{kaitan_indonesia}}')
    if tc is not None:
        clear_tc(tc)
        add_text_blocks(tc, doc, item['sections']['Kaitan dengan Indonesia'])
    tc = find_marker_tc(root, '{{analisis}}')
    if tc is not None:
        clear_tc(tc)
        add_text_blocks(tc, doc, item['sections']['Analisis'])
    tc = find_marker_tc(root, '{{rekomendasi}}')
    if tc is not None:
        clear_tc(tc)
        add_bullets(tc, doc, item['sections']['Rekomendasi tindakan'])

    # Scores (6 cells: 5 aspects + total).
    for tbl_el in root.xpath('.//w:tbl'):
        if '{{skor}}' in node_text(tbl_el):
            keep_tbl_element_together(tbl_el)
    values = [str(v) for v in item['scores']] + [str(item['total'])]
    score_paras = [p_el for p_el in root.iter(qn('w:p')) if '{{skor}}' in node_text(p_el)]
    for p_el, value in zip(score_paras, values):
        replace_marker_in_runs(p_el, '{{skor}}', value)
        if '{{skor}}' in node_text(p_el):
            p = Paragraph(p_el, doc)
            p.clear()
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            font(p.add_run(value), 9, True, '0B4F9C')

    # Sources.
    p_el = find_marker_paragraph(root, '{{sumber}}')
    if p_el is not None:
        fill_sources(p_el, item['sections']['Sumber rujukan'], doc)

    # Return all children in order, including extra source paragraphs.
    result = list(root)
    for n in result:
        root.remove(n)
    return result


def render_v3(doc, tpl, meta, issues):
    body = doc.element.body

    fill_metadata(doc, meta)
    fill_highlights(tpl.highlights_table, issues, doc)
    fill_issue_list(tpl.issue_list_table, issues, doc)

    proto = [deepcopy(n) for n in tpl.prototype_nodes]
    # Remove the marker/prototype range from the body. The element now at issue_start
    # is the section-break paragraph before the guide section.
    for node in tpl.nodes[tpl.issue_start:tpl.issue_end + 1]:
        body.remove(node)
    anchor = body[tpl.issue_start]

    for k, item in enumerate(issues, 1):
        # Page break before every issue except the first (the section break starts the first page).
        if k > 1:
            br = OxmlElement('w:p')
            pPr = OxmlElement('w:pPr')
            pb = OxmlElement('w:pageBreakBefore')
            pPr.append(pb)
            spacing = OxmlElement('w:spacing')
            spacing.set(qn('w:before'), '0')
            spacing.set(qn('w:after'), '0')
            spacing.set(qn('w:line'), '240')
            spacing.set(qn('w:lineRule'), 'auto')
            pPr.append(spacing)
            rPr = OxmlElement('w:rPr')
            sz = OxmlElement('w:sz')
            sz.set(qn('w:val'), '2')
            rPr.append(sz)
            pPr.append(rPr)
            br.append(pPr)
            anchor.addprevious(br)
        rendered = render_issue_nodes(proto, k, item, doc)
        for el in rendered:
            anchor.addprevious(el)

    # Ensure unique drawing IDs.
    for i, node in enumerate(body.xpath('.//wp:docPr'), 1):
        node.set('id', str(i))
    return len(issues)

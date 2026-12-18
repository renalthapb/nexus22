"""Resolusi template Word Cyber Blitz.

Skema 2 (lama): penanda berada di elemen body tetap dan tabel prototipe.
Skema 3 (2027): satu rentang prototipe isu yang dapat dikloning tanpa batas;
konten berada di paragraf/tabel alir, bukan floating text box.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from docx.oxml.ns import qn
from docx.table import Table

# ---------------------------------------------------------------------------
# Skema 2 (dipertahankan untuk template_v2.docx / template_legacy.docx)
# ---------------------------------------------------------------------------
ROLES_V2 = (
    ('edition', 'p', ('{{edisi}}', '{{tanggal}}')),
    ('highlights_heading', 'p', 'SOROTAN UTAMA'),
    ('highlights', 'tbl', ('{{judul_singkat}}',)),
    ('issue_list_heading', 'p', 'DAFTAR ISU'),
    ('issue_list', 'tbl', ('{{no}}', '{{judul_singkat}}', '{{arahan}}', '{{prioritas}}')),
    ('reading_note', 'p', ('Cara membaca:',)),
    ('discussion_heading', 'p', 'PEMBAHASAN ISU'),
    ('issue_labels', 'p', ('{{nomor}}', '{{arahan}}', '{{prioritas}}')),
    ('issue_title', 'p', '{{judul}}'),
    ('summary', 'tbl', ('{{ringkasan}}',)),
    ('developments_heading', 'p', 'Perkembangan terkini'),
    ('developments', 'p', ('{{perkembangan}}',)),
    ('indonesia_heading', 'p', 'Kaitan dengan Indonesia'),
    ('indonesia', 'p', '{{kaitan_indonesia}}'),
    ('analysis_heading', 'p', 'Analisis'),
    ('analysis', 'p', '{{analisis}}'),
    ('vulnerability_heading', 'p', 'Rincian kerentanan'),
    ('vulnerability', 'tbl', ('{{nilai}}', 'CVE', 'CVSS', 'CISA KEV', 'EPSS')),
    ('recommendations_heading', 'p', 'Rekomendasi tindakan'),
    ('recommendations', 'p', ('{{rekomendasi}}',)),
    ('priority_heading', 'p', 'Penilaian prioritas'),
    ('priority', 'tbl', ('{{skor}}', 'Total')),
    ('sources_heading', 'p', 'Sumber rujukan'),
    ('sources', 'p', ('{{sumber}}',)),
    ('guide_heading', 'p', 'PANDUAN MEMBACA'),
)
SCHEMA_VERSION_V2 = 2


def node_text(node):
    return ''.join(node.xpath('.//w:t/text()')).strip()


def resolve_v2(document):
    nodes = list(document.element.body)
    if not nodes or nodes[-1].tag != qn('w:sectPr'):
        raise ValueError('Template DOCX: properti section akhir tidak ditemukan.')
    positions = []
    texts = [node_text(n) for n in nodes[:-1]]
    for role, tag, marker in ROLES_V2:
        matches = [i for i, t in enumerate(texts)
                   if nodes[i].tag == qn('w:' + tag)
                   and (t == marker if isinstance(marker, str) else all(m in t for m in marker))]
        if role == 'highlights':
            matches = [i for i in matches if '{{no}}' not in texts[i]]
        if len(matches) != 1:
            raise ValueError(f'Template DOCX: penanda {role} ({marker}) harus muncul tepat satu kali; ditemukan {len(matches)}.')
        positions.append(matches[0])
    if positions != sorted(set(positions)):
        raise ValueError('Template DOCX: urutan penanda pembahasan berubah; pertahankan urutan bagian Cyber Blitz.')

    def table(role, rows, cols):
        i = [r[0] for r in ROLES_V2].index(role)
        t = Table(nodes[positions[i]], document)
        if len(t.rows) != rows or len(t.columns) != cols or any(len(r.cells) != cols or len({c._tc for c in r.cells}) != cols for r in t.rows):
            raise ValueError(f'Template DOCX: tabel {role} harus {rows} baris x {cols} kolom tanpa penggabungan sel.')
        return t

    def check_cell(cell, marker, role):
        if marker not in node_text(cell._tc):
            raise ValueError(f'Template DOCX: penanda {marker} hilang atau berpindah pada tabel {role}.')

    t = table('highlights', 2, 3)
    for row in t.rows:
        for c in row.cells:
            check_cell(c, '{{judul_singkat}}', 'highlights')
    t = table('issue_list', 2, 4)
    for c, m in zip(t.rows[1].cells, ('{{no}}', '{{judul_singkat}}', '{{arahan}}', '{{prioritas}}')):
        check_cell(c, m, 'issue_list')
    check_cell(table('summary', 1, 1).cell(0, 0), '{{ringkasan}}', 'summary')
    for c in table('vulnerability', 7, 2).columns[1].cells:
        check_cell(c, '{{nilai}}', 'vulnerability')
    for c in table('priority', 2, 6).rows[1].cells:
        check_cell(c, '{{skor}}', 'priority')
    if any(n.xpath('.//w:sectPr') for n in nodes[positions[6]:positions[23] + 1]):
        raise ValueError('Template DOCX: section break di dalam prototipe isu tidak didukung; tempatkan sebelum PEMBAHASAN ISU atau sesudah Sumber rujukan.')
    if any('{{' in t for i, t in enumerate(texts) if i not in positions):
        raise ValueError('Template DOCX: ada placeholder di luar prototipe yang dikenali.')
    return nodes, positions


# ---------------------------------------------------------------------------
# Skema 3 (2027): prototipe isu berbasis rentang marker
# ---------------------------------------------------------------------------
SCHEMA_VERSION_V3 = 3
ALLOWED_V3 = {
    'edisi', 'tanggal', 'judul_singkat', 'arahan', 'ringkasan', 'no', 'prioritas',
    'issue_start', 'issue_end', 'cve_start', 'cve_end', 'cve',
    'nomor', 'judul', 'cakupan', 'perkembangan', 'kaitan_indonesia',
    'analisis', 'rekomendasi', 'skor', 'sumber',
}
PLACEHOLDER_RE = re.compile(r'\{\{\s*([^{}]+?)\s*\}\}')


@dataclass
class TemplateV3:
    nodes: list
    issue_start: int
    issue_end: int
    cve_start: int
    cve_end: int
    highlights_table: Table
    issue_list_table: Table

    @property
    def schema_version(self):
        return SCHEMA_VERSION_V3

    @property
    def prototype_nodes(self):
        return self.nodes[self.issue_start + 1:self.issue_end]


def _top_level_marker(nodes, marker):
    matches = [i for i, n in enumerate(nodes)
               if n.tag == qn('w:p') and node_text(n) == marker]
    if len(matches) != 1:
        raise ValueError(f'Template DOCX: penanda {marker} harus muncul tepat satu kali di body utama; ditemukan {len(matches)}.')
    return matches[0]


def resolve_v3(document):
    nodes = list(document.element.body)
    if not nodes or nodes[-1].tag != qn('w:sectPr'):
        raise ValueError('Template DOCX: properti section akhir tidak ditemukan.')
    issue_start = _top_level_marker(nodes, '{{issue_start}}')
    issue_end = _top_level_marker(nodes, '{{issue_end}}')
    cve_start = _top_level_marker(nodes, '{{cve_start}}')
    cve_end = _top_level_marker(nodes, '{{cve_end}}')
    if not (issue_start < cve_start < cve_end < issue_end):
        raise ValueError('Template DOCX: urutan penanda prototipe isu/CVE tidak valid.')
    if any(n.xpath('.//w:sectPr') for n in nodes[issue_start:issue_end + 1]):
        raise ValueError('Template DOCX: section break di dalam prototipe isu tidak didukung; tempatkan sebelum prototipe atau sesudah {{issue_end}}.')

    tables = [(i, Table(n, document)) for i, n in enumerate(nodes) if n.tag == qn('w:tbl')]
    highlight_candidates = [
        (i, t) for i, t in tables
        if i < issue_start and '{{ringkasan}}' in node_text(nodes[i]) and '{{judul_singkat}}' in node_text(nodes[i])
    ]
    if len(highlight_candidates) != 1:
        raise ValueError('Template DOCX: tabel sorotan utama harus muncul tepat satu kali sebelum prototipe isu.')
    _, highlights = highlight_candidates[0]
    if len(highlights.rows) != 1 or len(highlights.columns) != 3 or any(len(r.cells) != 3 for r in highlights.rows):
        raise ValueError('Template DOCX: tabel sorotan utama harus 1 baris x 3 kolom.')
    for c in highlights.rows[0].cells:
        for marker in ('{{judul_singkat}}', '{{arahan}}', '{{ringkasan}}'):
            if marker not in node_text(c._tc):
                raise ValueError(f'Template DOCX: penanda {marker} hilang pada kartu sorotan utama.')

    issue_candidates = [
        (i, t) for i, t in tables
        if i < issue_start and '{{no}}' in node_text(nodes[i]) and '{{prioritas}}' in node_text(nodes[i])
    ]
    if len(issue_candidates) != 1:
        raise ValueError('Template DOCX: tabel daftar isu harus muncul tepat satu kali sebelum prototipe isu.')
    _, issue_list = issue_candidates[0]
    if len(issue_list.rows) != 2 or len(issue_list.columns) != 4 or any(len(r.cells) != 4 for r in issue_list.rows):
        raise ValueError('Template DOCX: tabel daftar isu harus 2 baris x 4 kolom (header + prototipe).')
    for c, marker in zip(issue_list.rows[1].cells, ('{{no}}', '{{judul_singkat}}', '{{arahan}}', '{{prioritas}}')):
        if marker not in node_text(c._tc):
            raise ValueError(f'Template DOCX: penanda {marker} hilang pada baris prototipe daftar isu.')

    # Validate placeholders across body including table cells.
    body_text = '\n'.join(node_text(n) for n in nodes)
    found = {m.strip() for m in PLACEHOLDER_RE.findall(body_text)}
    unknown = found - ALLOWED_V3
    if unknown:
        raise ValueError(f'Template DOCX: placeholder tidak dikenal: {", ".join(sorted(unknown))}')
    # Ensure required issue markers are present in the prototype range.
    proto_text = '\n'.join(node_text(n) for n in nodes[issue_start + 1:issue_end])
    required = {'nomor', 'judul', 'arahan', 'prioritas', 'cakupan', 'ringkasan', 'perkembangan',
                'kaitan_indonesia', 'analisis', 'rekomendasi', 'skor', 'sumber', 'cve'}
    missing = {m for m in required if '{{' + m + '}}' not in proto_text}
    if missing:
        raise ValueError(f'Template DOCX: penanda prototipe isu hilang: {", ".join(sorted(missing))}')
    return TemplateV3(nodes, issue_start, issue_end, cve_start, cve_end, highlights, issue_list)


def is_v3(document):
    body = document.element.body
    return any(node.tag == qn('w:p') and node_text(node) == '{{issue_start}}' for node in body)


def resolve(document):
    """Resolve skema 3 bila terdeteksi, selain itu skema 2."""
    if is_v3(document):
        return resolve_v3(document)
    return resolve_v2(document)


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    from docx import Document
    from docx.opc.exceptions import PackageNotFoundError
    parser = argparse.ArgumentParser(description='Validasi skema master Word Cyber Blitz tanpa membuat buletin.')
    parser.add_argument('template', type=Path, nargs='?', default=Path(__file__).with_name('template.docx'))
    args = parser.parse_args()
    try:
        doc = Document(args.template)
        resolved = resolve(doc)
        if isinstance(resolved, TemplateV3):
            print(f'Valid: skema {SCHEMA_VERSION_V3}, prototipe isu {len(resolved.prototype_nodes)} elemen, '
                  f'{len(doc.sections)} section, {len(resolved.nodes)} elemen body.')
        else:
            nodes, positions = resolved
            print(f'Valid: skema {SCHEMA_VERSION_V2}, {len(positions)} penanda, {len(doc.sections)} section, {len(nodes)} elemen body.')
    except (ValueError, OSError, PackageNotFoundError) as e:
        parser.exit(1, f'Template tidak valid: {e}\n')

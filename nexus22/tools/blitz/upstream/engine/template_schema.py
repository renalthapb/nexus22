"""Resolve Word prototypes from visible markers, not absolute body positions.

Schema 2 supports the legacy single-section master and a distinct cover section.
Static nodes between markers are preserved. Required roles stay in editorial order.
"""
from docx.oxml.ns import qn
from docx.table import Table

# Each role is unique at the top-level body (placeholder runs may be split by Word).
ROLES = (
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
SCHEMA_VERSION = 2

def node_text(node):
    return ''.join(node.xpath('.//w:t/text()')).strip()

def resolve(document):
    nodes = list(document.element.body)
    if not nodes or nodes[-1].tag != qn('w:sectPr'):
        raise ValueError('Template DOCX: properti section akhir tidak ditemukan.')
    positions = []
    texts = [node_text(n) for n in nodes[:-1]]
    for role, tag, marker in ROLES:
        matches = [i for i, t in enumerate(texts)
                   if nodes[i].tag == qn('w:'+tag)
                   and (t == marker if isinstance(marker, str) else all(m in t for m in marker))]
        # The issue-list table also contains the short-title marker.
        if role == 'highlights':
            matches = [i for i in matches if '{{no}}' not in texts[i]]
        if len(matches) != 1:
            raise ValueError(f'Template DOCX: penanda {role} ({marker}) harus muncul tepat satu kali; ditemukan {len(matches)}.')
        positions.append(matches[0])
    if positions != sorted(set(positions)):
        raise ValueError('Template DOCX: urutan penanda pembahasan berubah; pertahankan urutan bagian Cyber Blitz.')
    # Validate shapes and cell marker placement before accessing rows/cells.
    def table(role, rows, cols):
        i = [r[0] for r in ROLES].index(role)
        t = Table(nodes[positions[i]], document)
        if len(t.rows) != rows or len(t.columns) != cols or any(len(r.cells) != cols or len({c._tc for c in r.cells}) != cols for r in t.rows):
            raise ValueError(f'Template DOCX: tabel {role} harus {rows} baris x {cols} kolom tanpa penggabungan sel.')
        return t
    def check_cell(cell, marker, role):
        if marker not in node_text(cell._tc):
            raise ValueError(f'Template DOCX: penanda {marker} hilang atau berpindah pada tabel {role}.')
    t = table('highlights',2,3)
    for row in t.rows:
        for c in row.cells: check_cell(c,'{{judul_singkat}}','highlights')
    t = table('issue_list',2,4)
    for c,m in zip(t.rows[1].cells, ('{{no}}','{{judul_singkat}}','{{arahan}}','{{prioritas}}')): check_cell(c,m,'issue_list')
    check_cell(table('summary',1,1).cell(0,0),'{{ringkasan}}','summary')
    for c in table('vulnerability',7,2).columns[1].cells: check_cell(c,'{{nilai}}','vulnerability')
    for c in table('priority',2,6).rows[1].cells: check_cell(c,'{{skor}}','priority')
    if any(n.xpath('.//w:sectPr') for n in nodes[positions[6]:positions[23]+1]):
        raise ValueError('Template DOCX: section break di dalam prototipe isu tidak didukung; tempatkan sebelum PEMBAHASAN ISU atau sesudah Sumber rujukan.')
    if any('{{' in t for i,t in enumerate(texts) if i not in positions):
        raise ValueError('Template DOCX: ada placeholder di luar prototipe yang dikenali.')
    return nodes, positions

if __name__ == '__main__':
    import argparse
    from pathlib import Path
    from docx import Document
    from docx.opc.exceptions import PackageNotFoundError
    parser=argparse.ArgumentParser(description='Validasi skema master Word Cyber Blitz tanpa membuat buletin.')
    parser.add_argument('template',type=Path,nargs='?',default=Path(__file__).with_name('template.docx'))
    args=parser.parse_args()
    try:
        doc=Document(args.template); nodes, positions=resolve(doc)
    except (ValueError,OSError,PackageNotFoundError) as e:
        parser.exit(1,f'Template tidak valid: {e}\n')
    print(f'Valid: skema {SCHEMA_VERSION}, {len(positions)} penanda, {len(doc.sections)} section, {len(nodes)} elemen body.')

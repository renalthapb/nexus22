from __future__ import annotations
import argparse, re, sys
from pathlib import Path
from copy import deepcopy
from datetime import date
from urllib.parse import urlsplit
from docx import Document
from docx.text.paragraph import Paragraph
from docx.table import Table
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
try:
    from . import design as ui
    from .template_schema import resolve, TemplateV3
except ImportError:  # standalone CLI
    import design as ui
    from template_schema import resolve, TemplateV3

ROOT=Path(__file__).resolve().parent
ACTIONS={'TANGANI SEGERA':'C00000','TINDAK LANJUT':'E36C09','PANTAU':'2878B5'}
SECTIONS=['Ringkasan','Perkembangan terkini','Kaitan dengan Indonesia','Analisis','Penilaian CVE','Rincian kerentanan','Rekomendasi tindakan','Sumber rujukan']
CVE_SECTIONS={'Penilaian CVE','Rincian kerentanan'}
REQUIRED_SECTIONS={'Ringkasan','Perkembangan terkini','Kaitan dengan Indonesia','Analisis','Rekomendasi tindakan','Sumber rujukan'}
VULN=['CVE','CVSS','CISA KEV','EPSS','Status eksploitasi','Versi perbaikan','Paparan di Indonesia']
UNKNOWN_VALUES={'', '-', 'belum tersedia', 'belum diverifikasi', 'tidak berlaku', 'tidak ada'}
SEVERITY={'KRITIS':'C00000','TINGGI':'E36C09','SEDANG':'2878B5','RENDAH':'00A050','TIDAK ADA':'607286','BELUM TERSEDIA':'607286'}

def is_unknown(value):
    raw=(value or '').strip().lower()
    if raw in UNKNOWN_VALUES:
        return True
    return any(raw.startswith(prefix) for prefix in ('belum tersedia','belum diverifikasi','tidak tersedia','tidak diketahui'))
DAYS='Senin Selasa Rabu Kamis Jumat Sabtu Minggu'.split()
MONTHS='Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember'.split()

def require(ok,msg):
    if not ok: raise ValueError(msg)

def field_map(lines, allowed, context):
    out={}
    for line in lines:
        if not line.strip(): continue
        m=re.fullmatch(r'- ([^:]+):\s*(.+)',line.strip())
        require(m, f'{context}: format metadata harus - Nama: nilai: {line}')
        key,val=m.groups(); require(key in allowed and key not in out,f'{context}: kolom asing atau duplikat: {key}')
        out[key]=val.strip()
    require(set(out)==set(allowed), f'{context}: kurang kolom {", ".join(set(allowed)-set(out))}')
    return out

def text_blocks(lines,context):
    require(all(not x.strip().startswith(('#','- ','|','```')) for x in lines),f'{context}: gunakan paragraf biasa')
    s='\n'.join(lines).strip(); require(s, f'{context}: tidak boleh kosong')
    return [' '.join(p.split()) for p in re.split(r'\n\s*\n',s)]

def bullet_blocks(lines,context):
    out=[]
    for line in lines:
        if not line.strip(): continue
        if line.startswith('- '): out.append(line[2:].strip())
        elif line.startswith('  ') and out: out[-1]+=' '+line.strip()
        else: raise ValueError(f'{context}: gunakan daftar dengan awalan - ')
    require(out and all(out), f'{context}: daftar kosong'); return out

def parse_cvss(value):
    raw = value.strip()
    if is_unknown(raw):
        return None, None
    m = re.match(r'^\s*(\d+(?:[.,]\d+)?)', raw)
    if not m:
        raise ValueError(f'Nilai CVSS tidak valid: {value}')
    score = float(m.group(1).replace(',', '.'))
    require(0 <= score <= 10, f'Skor CVSS harus 0-10: {value}')
    vm = re.search(r'v?\s*(\d+(?:\.\d+)?)', raw[m.end():], re.I)
    version = vm.group(1) if vm else None
    if version is not None:
        require(version in ('2.0', '3.0', '3.1', '4.0'), f'Versi CVSS tidak didukung: {version}')
    return score, version


def parse_epss(value):
    raw = value.strip()
    if is_unknown(raw):
        return None
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*(%?)', raw)
    if not m:
        raise ValueError(f'Nilai EPSS tidak valid: {value}')
    num = float(m.group(1).replace(',', '.'))
    if m.group(2) == '%' or num > 1:
        num = num / 100
    require(0 <= num <= 1, f'Nilai EPSS harus 0-1 atau 0-100%: {value}')
    return num


def cve_severity(score):
    if score is None:
        return 'BELUM TERSEDIA', SEVERITY['BELUM TERSEDIA']
    if score >= 9.0:
        label = 'KRITIS'
    elif score >= 7.0:
        label = 'TINGGI'
    elif score >= 4.0:
        label = 'SEDANG'
    elif score > 0:
        label = 'RENDAH'
    else:
        label = 'TIDAK ADA'
    return label, SEVERITY[label]


def parse_cve(lines, context):
    fields = field_map(lines, VULN, context)
    score, version = parse_cvss(fields['CVSS'])
    epss = parse_epss(fields['EPSS'])
    # Tampilkan blok CVE hanya bila sumber menyediakan identitas CVE atau skor CVSS.
    if is_unknown(fields['CVE']) and score is None:
        return None
    label, color = cve_severity(score)
    return {
        'fields': fields,
        'cvss': score,
        'cvss_version': version,
        'epss': epss,
        'severity': label,
        'severity_color': color,
    }


def parse_markdown(text):
    text=text.replace('\r\n','\n').strip().lstrip('\ufeff')
    require(not re.search(r"\{\{.*?\}\}",text),"Masih ada placeholder {{...}} yang belum diisi.")
    chunks=re.split(r'^## (.+)$',text,flags=re.M)
    meta_lines=chunks[0].strip().splitlines()
    require(meta_lines and meta_lines[0]=='# Cyber Blitz','Baris pertama harus # Cyber Blitz')
    meta=field_map(meta_lines[1:],['Edisi','Tanggal'],'Dokumen')
    require(re.fullmatch(r'\d{4}-\d{2}-\d{2}',meta['Tanggal']),'Tanggal harus YYYY-MM-DD')
    meta['Tanggal']=date.fromisoformat(meta['Tanggal'])
    require(len(meta['Edisi'])<=20,'Edisi maksimal 20 karakter')
    issues=[]
    require(len(chunks)>=3 and len(chunks)%2==1,'Dokumen harus memuat minimal satu blok isu ## yang lengkap.')
    for title,body in zip(chunks[1::2],chunks[2::2]):
        title=title.strip(); ctx=f'Isu {len(issues)+1}: {title}'
        require(0<len(title)<=180,ctx+': judul maksimal 180 karakter')
        parts=re.split(r'^### (.+)$',body,flags=re.M)
        m=field_map(parts[0].splitlines(),['Judul singkat','Arahan','Cakupan','Sorotan','Dampak','Eksploitasi','Kaitan Indonesia','Sorotan media','Kebaruan'],ctx)
        require(m['Arahan'] in ACTIONS,ctx+': arahan tidak valid')
        require(m['Cakupan'] in ['INDONESIA','ASIA','GLOBAL'],ctx+': cakupan tidak valid')
        require(len(m['Judul singkat'])<=85 and len(m['Sorotan'])<=150,ctx+': judul singkat maksimal 85 karakter, sorotan maksimal 150')
        scores=[]
        for key in ['Dampak','Eksploitasi','Kaitan Indonesia','Sorotan media','Kebaruan']:
            require(m[key] in ['1','2','3'],ctx+f': {key} harus 1, 2, atau 3'); scores.append(int(m[key]))
        data={}
        cve=None
        seen_cve=False
        for name,content in zip(parts[1::2],parts[2::2]):
            name=name.strip(); require(name in SECTIONS and name not in data,ctx+': subjudul asing atau duplikat '+name)
            lines=content.splitlines()
            if name in ['Perkembangan terkini','Rekomendasi tindakan']: data[name]=bullet_blocks(lines,ctx+' / '+name)
            elif name=='Sumber rujukan':
                sources=[]
                for item in bullet_blocks(lines,ctx+' / '+name):
                    mm=re.fullmatch(r'\[(.+?)\]\((https?://[^\s]+)\)',item)
                    require(mm,ctx+': sumber harus [Judul](https://...)'); label,url=mm.groups()
                    require(urlsplit(url).hostname,ctx+': URL sumber tidak valid'); sources.append((label,url))
                data[name]=sources
            elif name in CVE_SECTIONS:
                require(not seen_cve, ctx+': bagian CVE/kerentanan duplikat')
                seen_cve=True
                cve=parse_cve(lines,ctx+' / '+name)
                data[name]=cve
            else: data[name]=text_blocks(lines,ctx+' / '+name)
        require(REQUIRED_SECTIONS<=set(data),ctx+': bagian wajib belum lengkap')
        issues.append(dict(title=title,meta=m,scores=scores,total=sum(scores),sections=data,cve=cve))
    issues.sort(key=lambda x:-x['total']) # stable: preserve input order on ties
    return meta,issues

def priority(total):
    return ('SANGAT TINGGI','C00000') if total>=13 else ('TINGGI','E36C09') if total>=10 else ('SEDANG','00A050')

def clean_ids(e):
    for el in e.iter():
        for key in list(el.attrib):
            if key.endswith('}paraId') or key.endswith('}textId'): del el.attrib[key]
    return e

def font(run,size=10.5,bold=False,color=ui.INK,italic=False):
    run.font.name='Calibri'; run.font.size=Pt(size); run.bold=bold; run.italic=italic; run.font.color.rgb=RGBColor.from_string(color)
    return run

def inline(p,text,size=10.5,bold=False,color=ui.INK):
    # Deliberately limited inline Markdown: bold, italic, inline code.
    for token in re.split(r'(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)',text):
        if not token: continue
        if token.startswith('**'): font(p.add_run(token[2:-2]),size,True,color)
        elif token.startswith('*'): font(p.add_run(token[1:-1]),size,bold,color,True)
        elif token.startswith('`'):
            r=font(p.add_run(token[1:-1]),size,bold,color); r.font.name='Consolas'
        else: font(p.add_run(token),size,bold,color)

def plain(p,text,size=10.5,bold=False,color=ui.INK):
    p.clear(); inline(p,text,size,bold,color); return p

def chip(p,text,color,size=9,*,classic=False):
    bg,fg=(color,'FFFFFF') if classic else ui.BADGES[color]
    r=font(p.add_run(text if classic else ' '+text.strip()+' '),size,True,fg); sh=OxmlElement('w:shd'); sh.set(qn('w:val'),'clear'); sh.set(qn('w:fill'),bg); r._r.get_or_add_rPr().append(sh)

def link(p,label,*,anchor=None,url=None,size=10.5,bold=False,color=ui.NAVY):
    h=OxmlElement('w:hyperlink')
    if anchor: h.set(qn('w:anchor'),anchor)
    else: h.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
    r=font(p.add_run(label),size,bold,color); r.underline=bool(url); h.append(r._r); p._p.append(h)

def bookmark(p,num):
    a=OxmlElement('w:bookmarkStart'); a.set(qn('w:id'),str(num)); a.set(qn('w:name'),f'Isu{num}'); b=OxmlElement('w:bookmarkEnd'); b.set(qn('w:id'),str(num)); p._p.insert(1 if p._p.pPr is not None else 0,a); p._p.append(b)

def cellp(cell):
    p=cell.paragraphs[0]
    for other in cell.paragraphs[1:]: other._p.getparent().remove(other._p)
    p.clear(); return p

def generate_docx(markdown,output,template=ROOT/'template.docx'):
    meta,issues=parse_markdown(markdown)
    d=Document(template); body=d.element.body
    resolved=resolve(d)
    if isinstance(resolved, TemplateV3):
        try:
            from .render_2027 import render_v3
        except ImportError:
            from render_2027 import render_v3
        count=render_v3(d,resolved,meta,issues)
        d.core_properties.title=f"Cyber Blitz Edisi {meta['Edisi']}"; d.core_properties.subject='Buletin keamanan siber'; d.core_properties.comments=''; d.core_properties.author=''; d.core_properties.last_modified_by=''
        d.save(output); return count
    originals, positions=resolved
    proto=[deepcopy(e) for e in originals[:-1]]
    for e in originals[:-1]: body.remove(e)
    emitted=set()
    def append(e):
        e=clean_ids(deepcopy(e)); body.insert(len(body)-1,e); return e
    def clone(i):
        # Preserve unmarked decoration, empty paragraphs and section breaks.
        if i not in emitted:
            start=positions[i-1]+1 if i else 0
            for extra in proto[start:positions[i]]: append(extra)
            emitted.add(i)
        return append(proto[positions[i]])
    def para(i):
        p=Paragraph(clone(i),d)
        return p
    def table(i): return Table(clone(i),d)
    dt=meta['Tanggal']; plain(para(0),f"EDISI {meta['Edisi']} | {DAYS[dt.weekday()]}, {dt.day} {MONTHS[dt.month-1]} {dt.year}".upper(),10,True,ui.MUTED)
    para(1); t=table(2)
    # Remove unused columns on editions with fewer than three issues; retain table width.
    n=min(3,len(issues)); full=sum(int(g.get(qn('w:w'))) for g in t._tbl.tblGrid.gridCol_lst)
    for row in t.rows:
        for tc in list(row._tr.tc_lst)[n:]: row._tr.remove(tc)
    grid=t._tbl.tblGrid
    for g in list(grid.gridCol_lst)[n:]: grid.remove(g)
    for g in grid.gridCol_lst: g.set(qn('w:w'),str(full//n))
    for row in t.rows:
        for c in row.cells: c._tc.get_or_add_tcPr().get_or_add_tcW().set(qn('w:w'),str(full//n))
    # Each highlight is one uninterrupted card; no horizontal divider in the middle.
    t._tbl.remove(t.rows[1]._tr)
    for k,item in enumerate(issues[:n]):
        m=item['meta']; pr,pc=priority(item['total']); c=t.cell(0,k); p=cellp(c)
        p.alignment=WD_ALIGN_PARAGRAPH.LEFT; ui.style_para(p,0,5,1.05)
        font(p.add_run(f'#{k+1}'),16,True,ui.BLUE)
        p=c.add_paragraph(); ui.style_para(p,0,5,1.05); chip(p,m['Arahan'],ACTIONS[m['Arahan']],9)
        p=c.add_paragraph(); ui.style_para(p,0,5,1.1); link(p,m['Judul singkat'],anchor=f'Isu{k+1}',bold=True,size=12)
        p=c.add_paragraph(); ui.style_para(p,0,7,1.15); inline(p,m['Sorotan'],10.5,color=ui.MUTED)
        p=c.add_paragraph(); ui.style_para(p,0,2,1.1); chip(p,f"{pr} · {item['total']}",pc,9)
        p=c.add_paragraph(); ui.style_para(p,0,0,1.05); chip(p,m['Cakupan'],'2878B5',8.5)
    para(3); t=table(4); base=deepcopy(t.rows[1]._tr)
    for row in list(t.rows)[1:]: t._tbl.remove(row._tr)
    for k,item in enumerate(issues,1):
        t._tbl.append(clean_ids(deepcopy(base))); row=t.rows[-1]; m=item['meta']; pr,pc=priority(item['total'])
        plain(cellp(row.cells[0]),str(k),10.5,True,'222222'); link(cellp(row.cells[1]),m['Judul singkat'],anchor=f'Isu{k}',color='20365C')
        chip(cellp(row.cells[2]),m['Arahan'],ACTIONS[m['Arahan']],classic=True); chip(cellp(row.cells[3]),f"{pr} · {item['total']}",pc,classic=True)
    para(5); heading=para(6)
    # A new-page section break already starts the discussion on a new page.
    cover_gap=proto[positions[5]+1:positions[6]]
    if any(n.xpath('.//w:sectPr[not(w:type) or w:type[@w:val="nextPage"]]') for n in cover_gap):
        heading.paragraph_format.page_break_before=False
    for k,item in enumerate(issues,1):
        emitted.difference_update(range(7,24))
        m=item['meta']; s=item['sections']; pr,pc=priority(item['total'])
        p=para(7); p.clear(); font(p.add_run(f'{k:02d}   '),16,True,ui.BLUE)
        chip(p,m['Arahan'],ACTIONS[m['Arahan']],9); p.add_run('  ')
        chip(p,f"{pr} · {item['total']}/15",pc,9); p.add_run('  ')
        chip(p,m['Cakupan'],'2878B5',9); bookmark(p,k)
        p.paragraph_format.page_break_before=k>1
        plain(para(8),item['title'],17,True,ui.NAVY)
        t=table(9); c=t.cell(0,0); p=cellp(c); ui.style_para(p,0,2,1.05,True); font(p.add_run('Ringkasan'),11,True,ui.NAVY)
        for line in s['Ringkasan']:
            p=c.add_paragraph(); ui.style_para(p,0,0,1.05); inline(p,line,10.5)
        for name,heading,typ in [('Perkembangan terkini',10,'bullet'),('Kaitan dengan Indonesia',12,'text'),('Analisis',14,'text')]:
            para(heading)
            for line in s[name]: plain(para(heading+1),('•  ' if typ=='bullet' else '')+line)
        if item.get('cve'):
            para(16); t=table(17)
            fields=item['cve']['fields']
            for row,label in zip(t.rows,VULN):
                plain(cellp(row.cells[0]),label,9.5,True,'20365C'); p=plain(cellp(row.cells[1]),fields[label],9.5,color='222222'); p.paragraph_format.keep_with_next=False
                row.cells[0].paragraphs[0].paragraph_format.keep_with_next=False
                for c in row.cells: c.paragraphs[0].paragraph_format.space_after=Pt(0)
        para(18)
        for line in s['Rekomendasi tindakan']: plain(para(19),'•  '+line)
        para(20); t=table(21)
        for j,val in enumerate(item['scores']+[item['total']]):
            plain(cellp(t.cell(1,j)),f'{val} / {3 if j<5 else 15}',9.5,True,'262626' if j<5 else '0B4F9C')
        para(22)
        for label,url in s['Sumber rujukan']:
            p=para(23); p.clear(); link(p,'• '+label,url=url,size=9,color=ui.NAVY)
    # The guide and contact/signature artwork are static; preserve the entire tail.
    clone(24)
    for extra in proto[positions[24]+1:]: append(extra)
    # Ensure drawing IDs remain unique even when a static issue graphic repeats.
    for i, node in enumerate(body.xpath('.//wp:docPr'), 1): node.set('id',str(i))
    # update document properties and preserve TLP:CLEAR footer from approved base
    d.core_properties.title=f"Cyber Blitz Edisi {meta['Edisi']}"; d.core_properties.subject='Buletin keamanan siber'; d.core_properties.comments=''; d.core_properties.author=''; d.core_properties.last_modified_by=''
    d.save(output); return len(issues)

def main():
    ap=argparse.ArgumentParser(description='Konversi Markdown Cyber Blitz menjadi DOCX.'); ap.add_argument('input',type=Path); ap.add_argument('-o','--output',type=Path); ap.add_argument('--template',type=Path,default=ROOT/'template.docx'); ap.add_argument('--validate',action='store_true',help='Validasi Markdown tanpa menghasilkan Word'); args=ap.parse_args()
    out=args.output or args.input.with_suffix('.docx')
    try:
        text=args.input.read_text(encoding='utf-8-sig')
        if args.validate:
            _,issues=parse_markdown(text); print(f'Valid: {len(issues)} isu'); return 0
        count=generate_docx(text,out,args.template); print(f'Berhasil: {out} ({count} isu)')
    except (ValueError,OSError) as e: print(f'Gagal: {e}',file=sys.stderr); return 1
    return 0
if __name__=='__main__': raise SystemExit(main())

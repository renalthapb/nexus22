from __future__ import annotations
import argparse, re, sys
from pathlib import Path
from datetime import date
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parent
ACTIONS=['TANGANI SEGERA','TINDAK LANJUT','PANTAU']
SECTIONS=['Ringkasan','Perkembangan terkini','Kaitan dengan Indonesia','Analisis','Rincian kerentanan','Rekomendasi tindakan','Sumber rujukan']
SCORES=['Dampak','Eksploitasi','Kaitan Indonesia','Sorotan media','Kebaruan']
VULN=['CVE','CVSS','CISA KEV','EPSS','Status eksploitasi','Versi perbaikan','Paparan di Indonesia']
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
        m=field_map(parts[0].splitlines(),['Judul singkat','Arahan','Cakupan','Sorotan',*SCORES],ctx)
        require(m['Arahan'] in ACTIONS,ctx+': arahan tidak valid')
        require(m['Cakupan'] in ['INDONESIA','ASIA','GLOBAL'],ctx+': cakupan tidak valid')
        require(len(m['Judul singkat'])<=85 and len(m['Sorotan'])<=150,ctx+': judul singkat maksimal 85 karakter, sorotan maksimal 150')
        scores=[]
        for key in SCORES:
            require(m[key] in ['1','2','3'],ctx+f': {key} harus 1, 2, atau 3'); scores.append(int(m[key]))
        data={}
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
            elif name=='Rincian kerentanan': data[name]=field_map(lines,VULN,ctx+' / '+name)
            else: data[name]=text_blocks(lines,ctx+' / '+name)
        require(set(SECTIONS)-{'Rincian kerentanan'}<=set(data),ctx+': bagian wajib belum lengkap')
        issues.append(dict(title=title,meta=m,scores=scores,total=sum(scores),sections=data))
    issues.sort(key=lambda x:-x['total']) # stable: preserve input order on ties
    return meta,issues

def priority(total):
    return 'SANGAT TINGGI' if total>=13 else 'TINGGI' if total>=10 else 'SEDANG'

def main():
    try: from .render_html import generate_html
    except ImportError: from render_html import generate_html  # standalone CLI
    ap=argparse.ArgumentParser(description='Konversi Markdown Cyber Blitz menjadi buletin HTML.'); ap.add_argument('input',type=Path); ap.add_argument('-o','--output',type=Path); ap.add_argument('--validate',action='store_true',help='Validasi Markdown tanpa menghasilkan HTML'); args=ap.parse_args()
    out=args.output or args.input.with_suffix('.html')
    try:
        text=args.input.read_text(encoding='utf-8-sig'); _,issues=parse_markdown(text)
        if args.validate: print(f'Valid: {len(issues)} isu'); return 0
        out.write_text(generate_html(text,out.stem),encoding='utf-8'); print(f'Berhasil: {out} ({len(issues)} isu)')
    except (ValueError,OSError) as e: print(f'Gagal: {e}',file=sys.stderr); return 1
    return 0
if __name__=='__main__': raise SystemExit(main())

"""Susun buletin HTML mandiri (gaya, skrip, gambar dan font tertanam) dari Markdown."""
import base64, re
from functools import lru_cache
from html import escape
from pathlib import Path
try:
    from .generate import DAYS, MONTHS, SCORES, VULN, parse_markdown, priority
except ImportError:  # standalone CLI
    from generate import DAYS, MONTHS, SCORES, VULN, parse_markdown, priority

ROOT = Path(__file__).resolve().parent
MIME = {'.webp': 'image/webp', '.woff2': 'font/woff2'}
EDIT = 'contenteditable="true" spellcheck="false"'


def slug(text):
    return text.lower().replace(' ', '-')


def inline(text):
    # Deliberately limited inline Markdown: bold, italic, inline code.
    text = re.sub(r'`([^`]+)`', r'<code>\1</code>', escape(text))
    text = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', text)
    return re.sub(r'\*([^*]+)\*', r'<i>\1</i>', text)


def image(cls, label, tag='div'):
    return f'<{tag} class="g {cls}" role="img" aria-label="{escape(label)}"></{tag}>'


def banner(cls, label):
    return f'<h2 class="g judul {cls}" aria-label="{label}"></h2>'


def action(item):
    return image('arahan a-' + slug(item['meta']['Arahan']), item['meta']['Arahan'])


def number(k):
    return f'<div class="g nomor n-{k}">#{k}</div>'


def short_title(item, k):
    # data-sync: sorotan dan daftar isu memuat judul yang sama.
    return f'<a href="#isu-{k}" data-sync="judul-{k}" {EDIT}>{inline(item["meta"]["Judul singkat"])}</a>'


def flow(tag, cls, items, name):
    # data-flow: anak elemen boleh dipindah ke halaman lanjutan oleh buletin.js.
    child = 'li' if tag == 'ul' else 'p'
    return f'<{tag} class="{cls}" data-flow="{name}" {EDIT}>' + ''.join(f'<{child}>{i}</{child}>' for i in items) + f'</{tag}>'


def page(cls, edition, content, footer=True):
    return (f'<section class="page {cls}"><header><span data-sync="edisi" {EDIT}>{edition}</span>'
            + (image('url', 'https://idsirtii.bssn.go.id') if footer else '') + '</header>'
            + f'<div class="isi">{content}</div>' + (image('footer', 'TLP:CLEAR') if footer else '') + '</section>')


def cover(edition, issues):
    # Semua isu dibuatkan kartu; CSS hanya menampilkan tiga teratas agar peringkat bisa berubah saat skor diedit.
    cards = ''.join(f'<article class="kartu" data-isu="{k}"><div>{number(k)}{action(i)}</div><h3>{short_title(i, k)}</h3>'
                    f'<p {EDIT}>{inline(i["meta"]["Sorotan"])}</p></article>' for k, i in enumerate(issues, 1))
    rows = ''
    for k, i in enumerate(issues, 1):
        label = priority(i['total'])
        rows += (f'<tr data-isu="{k}"><td>{k}.</td><td>{short_title(i, k)}</td><td>{action(i)}</td>'
                 f'<td><span class="chip {slug(label)}">{label} - {i["total"]}</span></td></tr>')
    return page('sampul', edition,
                f'<div class="blok kepala">{image("logo", "Cyber Blitz")}</div>'
                f'<div class="blok sorotan">{banner("", "Sorotan Utama")}<div class="kartu-kartu">{cards}</div></div>'
                f'<div class="blok daftar" data-split>{banner("", "Daftar Isu")}<table><thead><tr><th>NO</th><th>ISU</th>'
                f'<th>ARAHAN</th><th>PRIORITAS</th></tr></thead><tbody data-flow="daftar">{rows}</tbody></table></div>')


def cve(fields):
    cells = ''.join(f'<div><dt>{name}</dt><dd{" data-cvss" if name == "CVSS" else ""} {EDIT}>{inline(fields[name])}</dd></div>' for name in VULN)
    return (f'<div class="blok cve"><h2 class="g judul j-cve">Penilaian CVE</h2><dl>{cells}</dl>'
            '<small>Keparahan CVSS: Kritis 9,0–10,0 · Tinggi 7,0–8,9 · Sedang 4,0–6,9 · Rendah 0,1–3,9. Terpisah dari Penilaian Prioritas.</small></div>')


def issue(edition, item, k):
    s = {name: [inline(x) for x in value] for name, value in item['sections'].items() if name not in ('Sumber rujukan', 'Rincian kerentanan')}
    sources = [f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>' for label, url in item['sections']['Sumber rujukan']]
    scores = ''.join(f'<dt>{name.upper()}</dt><dd><button data-skor title="Klik untuk mengubah skor">{value} / 3</button></dd>' for name, value in zip(SCORES, item['scores']))
    return page('isu', edition,
                f'<div class="blok identitas" data-isu="{k}" id="isu-{k}"><div>{number(k)}{action(item)}{image("logo-kecil", "Cyber Blitz")}</div><h1 {EDIT}>{inline(item["title"])}</h1></div>'
                f'<div class="blok baris lentur"><div class="kolom">{banner("j-ringkasan", "Ringkasan")}{flow("div", "kotak warna hias", s["Ringkasan"], "ringkasan")}</div>'
                f'<div class="kolom">{banner("j-perkembangan", "Perkembangan Terkini")}{flow("ul", "kotak garis hias", s["Perkembangan terkini"], "perkembangan")}</div></div>'
                f'<div class="blok lentur">{banner("j-kaitan", "Kaitan dengan Indonesia")}{flow("div", "kotak garis", s["Kaitan dengan Indonesia"], "kaitan")}</div>'
                f'<div class="blok lentur">{banner("j-analisis", "Analisis")}{flow("div", "kotak garis", s["Analisis"], "analisis")}</div>'
                + (cve(item['sections']['Rincian kerentanan']) if 'Rincian kerentanan' in item['sections'] else '') +
                f'<div class="blok baris lentur"><div class="kolom">{banner("j-rekomendasi", "Rekomendasi Tindakan")}{flow("ul", "kotak warna", s["Rekomendasi tindakan"], "rekomendasi")}</div>'
                f'<div class="kolom">{banner("j-prioritas", "Penilaian Prioritas")}<dl class="skor">{scores}<dt>TOTAL</dt><dd data-total>{item["total"]} / 15</dd></dl></div></div>'
                f'<div class="blok sumber" data-split>{image("j-sumber", "Sumber Rujukan", "h2")}{flow("ul", "", sources, "sumber")}</div>')


def render_body(meta, issues):
    d = meta['Tanggal']
    edition = f"EDISI {escape(meta['Edisi'])} | {DAYS[d.weekday()]}, {d.day} {MONTHS[d.month-1]} {d.year}"
    return (cover(edition, issues) + ''.join(issue(edition, item, k) for k, item in enumerate(issues, 1))
            + page('panduan', edition, '', footer=False))


@lru_cache(maxsize=1)
def assets():
    def embed(match):
        path = ROOT / match.group(1)
        return f'url(data:{MIME[path.suffix]};base64,{base64.b64encode(path.read_bytes()).decode()})'
    css = re.sub(r'url\((assets/[\w.-]+)\)', embed, (ROOT / 'buletin.css').read_text(encoding='utf-8'))
    return css, (ROOT / 'buletin.js').read_text(encoding='utf-8')


def render_page(body='', title='Cyber Blitz'):
    css, js = assets()
    return (f'<!doctype html>\n<html lang="id"><head><meta charset="utf-8"><title>{escape(title)}</title><style>{css}</style></head><body>'
            '<div class="alat"><span id="status" role="status">Klik teks untuk mengedit.</span><span id="peringatan" role="alert"></span><button id="kecil" title="Perkecil teks pada kotak yang dipilih">A−</button><button id="besar" title="Perbesar teks pada kotak yang dipilih">A+</button><button id="unduh">Unduh HTML</button>'
            f'<button id="cetak" class="utama">Ekspor PDF</button></div><main>{body}</main><script>{js}</script></body></html>')


def generate_html(markdown, title='Cyber Blitz'):
    return render_page(render_body(*parse_markdown(markdown)), title)

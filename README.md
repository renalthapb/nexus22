# Nexus22

**Modular workspace for digital productivity and cyber operations.**

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![uv](https://img.shields.io/badge/Package%20manager-uv-6248F5)

Nexus22 adalah aplikasi web modular berbasis Python untuk mendukung pekerjaan sekretariat, penyusunan buletin keamanan siber, dan pengolahan dokumen. Seluruh modul tersedia melalui satu antarmuka web dan satu port aplikasi, tanpa memerlukan Node.js atau proses build frontend terpisah.

## Daftar isi

- [Fitur](#fitur)
- [Persyaratan](#persyaratan)
- [Instalasi](#instalasi)
- [Konfigurasi](#konfigurasi)
- [Cyber Blitz Generator](#cyber-blitz-generator)
- [Konverter Markdown](#konverter-markdown)
- [Penyimpanan data](#penyimpanan-data)
- [Struktur proyek](#struktur-proyek)
- [Pengembangan modul](#pengembangan-modul)
- [Pengujian](#pengujian)
- [Pemecahan masalah](#pemecahan-masalah)
- [Keamanan dan privasi](#keamanan-dan-privasi)

## Fitur

| Modul | Fungsi utama | Endpoint |
| --- | --- | --- |
| Cyber Blitz Generator | Penyusunan buletin, agregasi RSS/Atom, pemilihan isu, validasi Markdown, integrasi Gemini, dan ekspor DOCX | `/alat/cyber-blitz/` |
| Konverter Markdown | Konversi PDF, DOCX, dan TXT dengan preset dan multi-output | `/alat/markdown/` |

Nexus22 menggunakan arsitektur modular. Modul baru dapat ditambahkan tanpa mengubah daftar menu utama secara manual.

## Persyaratan

- Python 3.11 atau lebih baru sesuai kompatibilitas dependensi (3.11 atau 3.12 disarankan).
- [uv](https://docs.astral.sh/uv/) sebagai pengelola paket dan virtual environment (disarankan).
- Git untuk mengambil kode sumber.
- Ruang penyimpanan yang memadai untuk dependensi dan model Docling jika digunakan.
- Koneksi internet untuk instalasi, pengunduhan model, pengambilan feed daring, dan akses Gemini apabila diaktifkan.

GPU tidak wajib untuk menjalankan aplikasi atau pipeline standar Docling dengan OCR berbasis CPU. Kebutuhan RAM dan waktu pemrosesan bergantung pada model dan kompleksitas dokumen.

## Instalasi

### Menggunakan uv (disarankan)

```bash
git clone https://github.com/renalthapb/nexus22.git
cd nexus22
uv sync --extra docling
```

Salin berkas konfigurasi contoh:

**Linux/macOS**

```bash
cp .env.example .env
```

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

Jalankan aplikasi dari direktori yang berisi `.env` dan `pyproject.toml`:

```bash
uv run --extra docling python -m nexus22
```

Buka <http://127.0.0.1:8000> di browser pada komputer server. Untuk akses dari perangkat lain di jaringan yang diizinkan, gunakan alamat IP atau hostname server dan port yang dikonfigurasi.

Instalasi minimal tanpa Docling juga tersedia:

```bash
uv sync
uv run python -m nexus22
```

Pada instalasi minimal, Cyber Blitz tetap dapat digunakan. Konversi PDF dan DOCX memerlukan Docling CLI; TXT UTF-8 dapat dibaca langsung.

### Alternatif menggunakan pip

```bash
python -m venv .venv
```

Aktifkan virtual environment:

```bash
# Linux/macOS
source .venv/bin/activate
```

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
python -m pip install -e ".[docling]"
python -m nexus22
```

### Memperbarui instalasi

Cadangkan `.env` dan direktori data, hentikan aplikasi, lalu jalankan:

```bash
git pull --ff-only
uv sync --extra docling
uv run --extra docling python -m nexus22
```

Jangan menimpa `.env` yang telah dikonfigurasi. Bandingkan isinya dengan `.env.example` setelah pembaruan. Jika sebelumnya menggunakan launcher `sekrehub`, ubah perintah startup atau service menjadi `python -m nexus22` atau `nexus22.app:app` untuk Uvicorn.

## Konfigurasi

Konfigurasi aplikasi disimpan dalam `.env` di root proyek. Nilai environment proses memiliki prioritas atas nilai di berkas `.env`. Mulai ulang aplikasi setelah mengubah konfigurasi.

### Server

```dotenv
NEXUS_HOST=127.0.0.1
NEXUS_PORT=8000
```

| Variabel | Keterangan |
| --- | --- |
| `NEXUS_HOST` | Alamat bind HTTP. Gunakan `127.0.0.1` untuk akses lokal atau `0.0.0.0` untuk seluruh antarmuka IPv4. |
| `NEXUS_PORT` | Port HTTP, antara 1 dan 65535. Default `8000`. |

Gunakan `NEXUS_HOST` dan `NEXUS_PORT`. Nama lama `SEKRE_HOST` dan `SEKRE_PORT` masih diterima sebagai fallback untuk migrasi; nama baru memiliki prioritas.

Untuk penggunaan pada server jaringan internal, ubah `NEXUS_HOST` menjadi `0.0.0.0` dan batasi akses menggunakan firewall atau reverse proxy. Nexus22 belum menyediakan autentikasi pengguna bawaan.

Sebagai alternatif, jalankan Uvicorn langsung dengan parameter bind eksplisit:

```bash
uv run --extra docling uvicorn nexus22.app:app --host 127.0.0.1 --port 8000
```

### Gemini dan Cyber Blitz

| Variabel | Keterangan |
| --- | --- |
| `GEMINI_API_KEY` | API key Gemini; diperlukan hanya untuk generasi Markdown melalui Gemini. |
| `GEMINI_MODEL` | ID model Gemini yang tersedia bagi akun pengguna. Lihat `.env.example` dan sesuaikan bila diperlukan. |
| `GEMINI_READ_TIMEOUT` | Timeout pembacaan respons Gemini dalam detik (30–1800; contoh 600). |
| `MODEL` | Alias kompatibilitas apabila `GEMINI_MODEL` tidak diisi. |
| `CB_DATA_DIR` | Opsional; lokasi direktori penyimpanan Cyber Blitz. |
| `CB_ALLOWED_HOSTS` | Hostname tambahan yang diizinkan, dipisahkan koma. |

API key dapat diperoleh melalui [Google AI Studio](https://aistudio.google.com/). Jangan memasukkannya ke source code atau repository.

### Konfigurasi konverter

```dotenv
DOCLING_DEFAULT_PRESET=balanced
DOCLING_DEFAULT_OUTPUTS=md,json
DOCLING_OCR_MODE=default
DOCLING_OCR_LANGUAGE=
DOCLING_HEADING_HIERARCHY=true
DOCLING_IMAGE_EXPORT_MODE=placeholder
DOCLING_CHUNKS_TYPE=hierarchical
NEXUS22_CONVERTER_MAX_OUTPUT_MB=50
DOCLING_PIPELINE=standard
DOCLING_VLM_MODEL=granite_docling_v2_500m

# Standard PDF pipeline only
DOCLING_TABLE_MODEL=v1
DOCLING_TABLE_MODE=accurate
DOCLING_TABLE_STRUCTURE=true
DOCLING_CELL_MATCHING=true
DOCLING_OCR_ENABLED=true
DOCLING_FULL_PAGE_OCR=false

# Leave blank for automatic model resolution; otherwise use the model root.
DOCLING_ARTIFACTS_PATH=
DOCLING_DEVICE=cpu
DOCLING_CPU_THREADS=4
NEXUS22_CONVERTER_SLOTS=2
NEXUS22_CONVERTER_TIMEOUT=1800
NEXUS22_CONVERTER_LOG_LEVEL=INFO
NEXUS22_CONVERTER_DEBUG_ERRORS=false
```

| Variabel | Penggunaan |
| --- | --- |
| `DOCLING_DEFAULT_PRESET` | `fast`, `balanced`, `scanned`, `accurate`, `vision`, `custom`. Tanpa variabel ini, instalasi lama memakai `custom`. |
| `DOCLING_DEFAULT_OUTPUTS` | Daftar format dipisah koma, misalnya `md,json`. |
| `DOCLING_OCR_MODE` | `default`, `full_page`, `layout_regions`, `pdf_aware_layout_regions` untuk preset custom. |
| `DOCLING_OCR_LANGUAGE` | Bahasa OCR opsional sesuai engine RapidOCR; kosong mengikuti default engine. |
| `DOCLING_HEADING_HIERARCHY` | Hierarki heading pada preset custom. |
| `DOCLING_IMAGE_EXPORT_MODE` | `placeholder`, `embedded`, `referenced` pada preset custom. |
| `DOCLING_CHUNKS_TYPE` | `hierarchical` atau `hybrid`; hybrid mungkin membutuhkan model tokenizer. |
| `NEXUS22_CONVERTER_MAX_OUTPUT_MB` | Batas ukuran total hasil ekspor sebelum encoding (MiB), default 50. |
| `DOCLING_PIPELINE` | `standard`, `native`, `legacy`, atau `vlm` untuk preset custom PDF. |
| `DOCLING_VLM_MODEL` | Preset model untuk pipeline VLM. |
| `DOCLING_TABLE_MODEL` | `v1` atau `v2`, pipeline standard. |
| `DOCLING_TABLE_MODE` | `accurate` atau `fast`, TableFormer V1. |
| `DOCLING_TABLE_STRUCTURE` | Mengaktifkan pengenalan struktur tabel pada pipeline standard. |
| `DOCLING_CELL_MATCHING` | Mengaktifkan pencocokan sel pada pipeline standard. |
| `DOCLING_OCR_ENABLED` | Mengaktifkan RapidOCR dengan ONNX Runtime pada pipeline standard. |
| `DOCLING_FULL_PAGE_OCR` | Memaksa OCR satu halaman penuh bila OCR aktif. |
| `DOCLING_ARTIFACTS_PATH` | Direktori induk model; kosong untuk resolusi model otomatis. |
| `DOCLING_DEVICE` | `cpu`, `auto`, `cuda`, `mps`, atau `xpu`. |
| `DOCLING_CPU_THREADS` | Total anggaran thread CPU untuk konverter, default 4. Dibagi otomatis ke setiap konversi bersamaan (lihat `NEXUS22_CONVERTER_SLOTS`); nilai per proses minimal 1. |
| `NEXUS22_CONVERTER_SLOTS` | Jumlah konversi bersamaan, default 2. Naikkan hanya jika CPU/RAM mencukupi. |
| `NEXUS22_CONVERTER_TIMEOUT` | Batas waktu subprocess CLI, detik; default 1800. |
| `NEXUS22_CONVERTER_LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING`, `ERROR`; dua terakhir menggunakan mode CLI quiet. |
| `NEXUS22_CONVERTER_DEBUG_ERRORS` | Menampilkan potongan diagnostik CLI pada respons error bila diaktifkan. |

Konfigurasi PDF standard (OCR dan tabel) tidak diterapkan pada pipeline VLM atau backend DOCX. Variabel lama `DOCLING_VLM_DETAIL` dan `NEXUS22_ALLOW_LIGHT` tidak digunakan lagi. Hapus keduanya dari `.env` jika masih ada. Jalankan dari root proyek agar aplikasi memuat `.env`; restart setelah mengubah konfigurasi. Variabel lingkungan proses memiliki prioritas.

## Cyber Blitz Generator

Modul ini mengintegrasikan Cyber Blitz Web Generator v2.3.0 ke dalam Nexus22.

### Generator

- Membuat, mengimpor, dan menyunting naskah buletin dalam format Markdown.
- Memvalidasi format dan mengurutkan isu berdasarkan skor prioritas.
- Menyimpan naskah `.md` dan mengekspor dokumen `.docx` menggunakan master buletin.

### Pemilihan isu dan news feed

- Menambahkan dan mengelola sumber berita RSS/Atom.
- Memperbarui feed, menyeleksi artikel, dan melihat riwayat pemilihan.
- Menghasilkan instruksi AI dari berita pilihan atau membuat Markdown melalui Gemini.
- Menggunakan URL feed alternatif yang dikonfigurasi secara eksplisit apabila sumber utama gagal.
- Mengimpor RSS/Atom XML secara manual apabila pengambilan langsung tidak tersedia.

Fetcher memvalidasi URL dan alamat IP publik, menggunakan DNS pinning serta verifikasi TLS, membatasi redirect dan ukuran respons, serta mendeteksi Cloudflare Challenge dan pembatasan laju akses. Mekanisme ini mengurangi risiko SSRF dan respons berlebihan. Aplikasi tidak mengotomatisasi penyelesaian Cloudflare Challenge.

### Pengaturan

Mengelola pola nama berkas, parameter Gemini, template buletin, contoh edisi, dan instruksi AI. Tanpa Gemini, editor, pemilihan isu, validasi, dan ekspor DOCX tetap dapat digunakan.

Kode dan aset bawaan modul tersedia di `nexus22/tools/blitz/upstream/`.

## Konverter Markdown

Document Converter tetap menggunakan endpoint `/alat/markdown/` untuk kompatibilitas. PDF dan DOCX diproses oleh executable Docling CLI dari virtual environment aplikasi. TXT UTF-8 dibaca langsung. Hasil Markdown dapat disunting di browser.

| Preset PDF | Pipeline | OCR | Tabel | Gambar |
| --- | --- | --- | --- | --- |
| Fast | native | Tidak | Tidak | placeholder |
| Balanced | standard | default | accurate (v1) | placeholder |
| Scanned Document | standard | full_page | accurate (v1) | referenced |
| High Accuracy | standard | pdf_aware_layout_regions | accurate (v1) | referenced |
| AI Vision | vlm | Oleh VLM | Oleh VLM | referenced |
| Custom | .env | .env | .env | .env |

Pilih satu atau beberapa output: Markdown, JSON, YAML, HTML, HTML Split Page, Plain Text, DocTags, DocLang, DCLX, Chunks, LaTeX. HTML dan HTML Split Page saling eksklusif karena Docling menulis keduanya ke nama yang sama. TXT hanya mendukung Markdown dan Plain Text. WebVTT tidak ditawarkan karena konverter tidak menerima audio/video.

Satu pemanggilan CLI memakai `--to` berulang. Unduh setiap format secara terpisah atau ZIP berisi semua hasil asli dan aset. Jika gambar referenced digunakan, gunakan ZIP agar path gambar tetap valid. Suntingan Markdown dapat diunduh terpisah; ZIP tidak diubah oleh editor. HTML tidak dipreview langsung untuk menghindari eksekusi konten dokumen.

Preset mengatur opsi pipeline PDF, tetapi model VLM, bahasa OCR, device, threads, cache, logging dan timeout tetap berasal dari server. DOCX memakai backend native tanpa opsi pipeline PDF. Model untuk VLM mungkin perlu diunduh terlebih dahulu. Cek dukungan CLI pada versi terpasang.

| Format | Pemrosesan |
| --- | --- |
| PDF | Pipeline native, standard, legacy, atau VLM sesuai preset. |
| DOCX | Backend DOCX bawaan Docling CLI. |
| TXT | Pembacaan UTF-8 langsung, tanpa model. |

Batas: 20 MiB per berkas, dua konversi bersamaan per proses server, dan timeout CLI 1800 detik (dapat diubah). Berkas diproses dalam direktori sementara dan tidak dimasukkan ke database Cyber Blitz. Periksa kembali hasil untuk tabel gabungan, PDF pindai dan tata letak multikolom.

### Persiapan model Docling

```bash
uv sync --extra docling
uv run --extra docling docling convert --help
uv run --extra docling docling-tools models download --help
```

Untuk pipeline standard pada CPU dengan koneksi internet, biarkan `DOCLING_ARTIFACTS_PATH` kosong. Jika menggunakan penyimpanan lokal, siapkan seluruh model pada direktori yang sama:

```bash
mkdir -p models/docling
uv run --extra docling docling-tools models download -o models/docling
uv run --extra docling docling-tools models download rapidocr --rapidocr-backend-lang onnxruntime:ch -o models/docling
```

Sesuaikan backend, bahasa, dan ukuran model dengan pesan error Docling serta opsi `--help`. Setelah lengkap, atur `DOCLING_ARTIFACTS_PATH=./models/docling`. Jangan mengarahkannya ke subfolder `RapidOcr`. Untuk VLM, pilih preset AI Vision atau `DOCLING_PIPELINE=vlm` pada preset custom, siapkan preset model yang dipilih dan perhatikan kebutuhan perangkat keras. GPU disarankan untuk VLM; standard adalah default pada CPU.

### Uji Docling secara mandiri

```bash
uv run --extra docling docling convert /path/to/document.pdf --pipeline standard --device cpu --num-threads 4 --ocr --ocr-engine rapidocr --ocr-option backend=onnxruntime --tables --table-mode accurate --to md --output ./docling-test
```

Jika menggunakan model lokal, tambahkan `--artifacts-path ./models/docling`. Uji dengan akun serta environment yang sama dengan server. Opsi CLI mengikuti versi Docling terpasang; lihat [referensi CLI](https://docling-project.github.io/docling/reference/cli/).

## Penyimpanan data

Secara default, data Cyber Blitz disimpan di:

```text
data/cyber-blitz/feeds.sqlite3
```

Database SQLite menampung konfigurasi feed, cache artikel, riwayat pemilihan, pengaturan, dan perubahan template. Cadangkan direktori data dan `.env` secara berkala; hentikan aplikasi sebelum menyalin database untuk menghindari snapshot yang tidak konsisten.

Untuk menggunakan data dari instalasi lama, salin direktori yang berisi `feeds.sqlite3`, kemudian atur `CB_DATA_DIR` ke lokasi salinan tersebut, misalnya:

```dotenv
CB_DATA_DIR=/srv/nexus22/data/cyber-blitz
```

Jangan menghapus direktori data ketika membersihkan kode lama atau memperbarui dependensi.

## Struktur proyek

```text
nexus22/                         # Root repository
├── nexus22/                     # Package utama Python
│   ├── __main__.py              # Launcher aplikasi
│   ├── app.py                   # FastAPI dan discovery modul
│   ├── config.py                # Pembacaan konfigurasi .env
│   ├── core.py                  # Manifest Tool dan kerangka halaman
│   ├── static/                  # Aset frontend bersama
│   └── tools/
│       ├── blitz/               # Cyber Blitz Generator
│       │   └── upstream/        # Engine, feed, aset, dan panduan
│       └── converter/           # Konverter Markdown
│           ├── __init__.py      # Router dan batas pemrosesan
│           ├── extract.py       # Konfigurasi dan subprocess Docling CLI
│           └── web/             # Antarmuka konverter
├── tests/                       # Pengujian utama
├── .env.example                 # Contoh konfigurasi
├── .gitignore
├── pyproject.toml               # Metadata dan dependensi proyek
├── uv.lock                      # Lockfile dependensi
└── README.md
```

Direktori `data/` dan `.venv/` dibuat atau digunakan pada instalasi lokal dan tidak termasuk dalam struktur source utama di atas. Package `nexus22` adalah satu-satunya entry point aplikasi.

## Pengembangan modul

Setiap subpaket `nexus22/tools/` dapat mengekspor objek `Tool`. Nexus22 mendeteksi modul saat startup, memasang router dan aset, kemudian menampilkan menu menurut `order`. Gunakan slug unik.

Contoh struktur modul:

```text
nexus22/tools/notulen/
├── __init__.py
└── web/
    └── editor.html
```

`__init__.py`:

```python
from pathlib import Path

from fastapi import APIRouter
from ...core import Tool, page

router = APIRouter()
web = Path(__file__).parent / "web"
tool = Tool("notulen", "Notulen", "Susun notulen rapat.", router, web, order=30)


@router.get("/")
def editor():
    return page(tool.title, (web / "editor.html").read_text(encoding="utf-8"))
```

`web/editor.html`:

```html
<section class="workspace">
    <h1>Notulen</h1>
</section>
```

Mulai ulang aplikasi, lalu buka `/alat/notulen/`. Aset publik modul tersedia di `/alat/notulen/assets/`. Simpan konfigurasi privat dan logika backend di luar direktori `web/`.

## Pengujian

Jalankan dari root proyek:

```bash
uv run --extra docling python -m unittest discover -s tests -v
```

Pengujian modul Cyber Blitz:

```bash
cd nexus22/tools/blitz/upstream
uv run python -m unittest discover -s tests/python -t .
```

### Lint dan pre-commit

Pasang tooling pengembangan sekali:

```bash
uv sync --extra dev
uv run pre-commit install
```

Periksa seluruh kode Nexus22 (kode bawaan `tools/blitz/upstream/` dikecualikan):

```bash
uv run ruff check nexus22 tests
```

Format opsional: `uv run ruff format nexus22 tests`. Aturan lint didefinisikan pada `[tool.ruff]` di `pyproject.toml`.

## Pemecahan masalah

### No OCR engine found

Pastikan Docling dan RapidOCR terpasang pada environment aplikasi:

```bash
uv sync --extra docling
uv run --extra docling python -c "import rapidocr, onnxruntime; print(onnxruntime.get_available_providers())"
```

`CPUExecutionProvider` menunjukkan bahwa backend ONNX Runtime mendukung eksekusi CPU. Unduh model yang diperlukan jika belum tersedia.

### RapidOCR artifacts not found or incomplete

Pesan ini menunjukkan bahwa model OCR tidak ditemukan pada lokasi artifacts yang digunakan engine. Pastikan direktori model sesuai dengan struktur yang diminta pada log, termasuk subdirektori `RapidOcr` apabila diperlukan.

- Periksa `docling-tools models download rapidocr --help` pada environment yang sama.
- Unduh model dengan backend, bahasa, dan ukuran yang sesuai dengan pesan error.
- Jika menggunakan penyimpanan model lokal, pastikan CLI benar-benar menerima path tersebut dan semua file dapat dibaca oleh akun yang menjalankan aplikasi.
- Jangan mengarahkan path artifacts ke subdirektori `RapidOcr` jika engine mengharapkan direktori induknya.
- Jika pengunduhan otomatis diizinkan, uji CLI tanpa konfigurasi path artifacts khusus.

Tidak adanya GPU bukan penyebab langsung error file model yang hilang.

### HTTP 422 saat konversi

Status ini dapat muncul ketika Docling tidak tersedia, jenis dokumen tidak sesuai dengan engine, berkas kosong, atau Docling CLI gagal memproses dokumen. Periksa log aplikasi dan uji dokumen melalui Docling CLI secara mandiri. Hindari nama file lokal `docling.py` yang dapat menutupi package Docling.

### HTTP 504 atau konversi terlalu lama

Periksa beban CPU, RAM, ukuran dokumen, dan konfigurasi `NEXUS22_CONVERTER_TIMEOUT`. Nilai default adalah 1800 detik. Pesan timeout menampilkan batas aktual dalam detik.

### Feed gagal karena Cloudflare Challenge

Gunakan feed alternatif resmi yang disediakan atau diizinkan penerbit, impor XML yang diperoleh secara sah, atau gunakan sumber berita lain. Untuk HTTP 429, tunggu sesuai pembatasan yang diberikan sumber dan jangan terus-menerus memicu refresh. Periksa juga DNS, konektivitas, dan sertifikat TLS jika feed gagal.

### Aplikasi tidak dapat diakses dari perangkat lain

Pastikan alamat bind, port, firewall, routing jaringan, dan konfigurasi hostname sudah sesuai. `127.0.0.1` hanya dapat diakses secara lokal; `0.0.0.0` mendengarkan pada seluruh antarmuka IPv4. Gunakan alamat IP server yang sebenarnya untuk mengakses aplikasi.

## Keamanan dan privasi

- Nexus22 belum memiliki autentikasi pengguna bawaan. Jangan membuka aplikasi langsung ke internet tanpa kontrol akses yang sesuai.
- Gunakan jaringan internal yang dibatasi atau reverse proxy dengan autentikasi dan TLS jika akses jaringan diperlukan.
- Simpan API key pada `.env` atau secret store, bukan di repository. Batasi akses ke database, dokumen, dan log.
- Generasi melalui Gemini mengirim prompt serta berita terpilih ke layanan eksternal saat fitur digunakan. Jangan memasukkan informasi yang tidak diizinkan untuk diproses oleh layanan tersebut.
- Pemrosesan dokumen menggunakan Docling secara lokal; pengunduhan model dan akses layanan daring tetap dapat membutuhkan konektivitas eksternal.
- Pertahankan validasi TLS, DNS pinning, pembatasan ukuran respons, dan validasi input pada modul news feed.
- Tinjau log diagnostik sebelum membagikannya, terutama karena CLI dapat mencatat informasi teknis terkait konversi.

---

**Nexus22** — Ruang kerja digital modular untuk produktivitas dan pengolahan informasi.

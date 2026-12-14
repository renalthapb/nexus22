# Nexus22 Document Converter — Development Progress & AI Handover

> Catatan pengembangan, keputusan arsitektur, kontrak antarmuka, troubleshooting, dan panduan kelanjutan pengembangan modul Document Converter. Dokumen ini merupakan konteks kerja untuk pengembang manusia maupun AI; bukan pengganti pemeriksaan source code aktual.

| Metadata | Keterangan |
| --- | --- |
| Proyek | Nexus22 (sebelumnya Sekre Hub) |
| Modul | Document Converter, package `nexus22.tools.converter` |
| Repository | https://github.com/renalthapb/nexus22 |
| Lokasi dokumen | `nexus22/tools/converter/docs/DEVELOPMENT_PROGRESS.md` |
| Periode pengembangan yang dirangkum | 7–14 Desember 2026 |
| Pembaruan dokumen | 14 Desember 2026 |
| Endpoint tetap | `/alat/markdown/` |
| Bahasa dokumentasi | Bahasa Indonesia; istilah teknis dipertahankan |

## 1. Ringkasan dan status terakhir

Document Converter merupakan salah satu modul Nexus22, aplikasi web modular berbasis Python/FastAPI yang mengintegrasikan alat produktivitas dalam satu workspace. Tujuan modul ini adalah mengekstraksi konten dokumen secara lokal dengan mempertahankan struktur paragraf, heading, tabel, dan gambar sebaik mungkin; menyediakan hasil yang dapat digunakan sebagai dokumentasi, masukan AI/LLM, atau data terstruktur; serta memudahkan pengguna nonteknis melalui preset dan ekspor multi-format.

Keputusan utama: PDF dan DOCX menggunakan **Docling CLI** dari virtual environment aplikasi, bukan Docling Python API, MarkItDown, atau fallback konverter ringan. TXT UTF-8 dibaca langsung. GPU tidak wajib untuk pipeline standard; lingkungan CPU-only tetap didukung. Pengiriman dokumen ke layanan remote tidak menjadi bagian dari desain konversi.

### 1.1 Status implementasi dan tingkat verifikasi

| Area | Status per 14 Desember 2026 | Bukti / batas verifikasi |
| --- | --- | --- |
| Docling CLI, RapidOCR, konfigurasi model | Baseline ada di `main` | Source GitHub diperiksa; masalah model OCR sebelumnya teridentifikasi. |
| Preset dan output multi-format | Backend lokal terkonfirmasi | Pengguna mengirim respons `/config` dengan 6 preset, 11 format, default `balanced` dan `md,json`. Tidak membuktikan semua ekspor berhasil secara aktual. |
| Pilihan preset/output di frontend | Terkonfirmasi muncul | Pengguna menyatakan penambahan cache busting memperbaiki masalah. |
| UI refresh modern | Installer disediakan | `apply_ui_refresh.py`; sintaks telah dilaporkan lolos, penerapan di server belum dikonfirmasi. |
| Light/Dark/System global | Installer disediakan | `apply_theme.py`; simulasi dan uji installer telah dilaporkan, belum ada konfirmasi produksi. |
| `NEXUS_HOST` / `NEXUS_PORT` | Perubahan disediakan | Termasuk `apply_update.py`, fallback nama lama; status `.env`/launcher server belum dikonfirmasi. |
| OCR language | Disediakan pada konfigurasi custom | `DOCLING_OCR_LANGUAGE`; bukan berarti model untuk seluruh bahasa sudah tersedia. |
| Page range, max pages, antrean job, progress per halaman, log ke file | Backlog / perlu verifikasi | Pernah diminta; baseline dan patch yang diperiksa tidak membuktikan seluruh fitur ini sudah tersedia. |
| Progress bar konversi | Upload dan pemrosesan terukur | Upload memakai byte `XMLHttpRequest`; pemrosesan memakai stream NDJSON dari event `--progress` Docling. Halaman nyata untuk PDF, milestone tahap untuk DOCX. Uji browser dan unit test lulus; konversi Docling aktual belum diuji. |

**Penting:** Branch `main` yang dapat dibaca pada 10 Desember 2026 masih menunjukkan baseline lama (judul `Konverter Markdown`, API `/config` hanya mengembalikan `docling`, dan ekspor MD saja). Jangan menganggap perubahan lokal server sudah di-commit atau di-push. Akses GitHub dalam sesi penyusunan dokumen ini hanya baca. Gunakan working tree aktual sebagai sumber kebenaran untuk pengembangan berikutnya.

## 2. Riwayat pengembangan

### 2.1 Awal kebutuhan — 7 Desember 2026

- MarkItDown dicoba untuk PDF, tetapi pemenggalan baris dan teks sel tabel tidak selalu dikenali sebagai satu paragraf atau satu sel. Tujuan berubah dari sekadar ekstraksi teks menjadi ekstraksi struktur dokumen.
- Docling diperkenalkan untuk mendeteksi layout dan tabel. Eksperimen awal menggunakan Python API karena CLI pada saat itu belum berhasil dijalankan. Error `ModuleNotFoundError: No module named 'docling.datamodel'; 'docling' is not a package` juga muncul; perlu memeriksa kemungkinan shadowing oleh file lokal bernama `docling.py`, instalasi, dan interpreter yang aktif.
- Saat workspace Sekre Hub dibangun, pendekatan awal sempat mempertimbangkan LibreOffice serta mode ekstraksi ringan. Nama proyek kemudian ditetapkan menjadi Nexus22. Konverter Markdown menjadi modul terpisah dari Cyber Blitz.
- Pendekatan light/auto fallback sempat digunakan atau diusulkan. Pengguna kemudian menegaskan bahwa PDF dan DOCX harus menggunakan Docling saja agar kualitas struktur tidak diam-diam berubah saat terjadi kegagalan.

### 2.2 Stabilisasi Docling — 7–8 Desember 2026

- Muncul error `No OCR engine found`, kegagalan konversi generik, dan HTTP `422 Unprocessable Content`. HTTP 422 sendiri bukan akar masalah: dapat berasal dari validasi upload atau exception konversi yang diterjemahkan oleh router.
- RapidOCR dengan ONNX Runtime dipilih sebagai OCR CPU. Ketiadaan GPU bukan penyebab langsung model OCR tidak ditemukan.
- Penggunaan Docling Python API digantikan dengan CLI dari virtual environment aplikasi. Tujuannya mengisolasi proses, memanfaatkan konfigurasi CLI yang tersedia, menerapkan timeout, dan menyederhanakan troubleshooting.
- Pada 8 Desember muncul traceback `RapidOCR artifacts not found or incomplete in artifacts_path` yang menyebut tiga model ONNX belum tersedia di direktori `RapidOcr`. Model yang diminta saat itu adalah PP-OCRv6 det/rec dan model classifier PP-OCRv2; lihat bagian troubleshooting.
- Model dapat dikelola melalui mode auto-download/cache atau mode artifacts lokal; jangan menggabungkan keduanya secara ambigu. Cache relatif perlu diubah menjadi path absolut karena CLI berjalan di temporary working directory.
- Baseline repository menggunakan `ConverterSettings`, `build_command`, `model_environment`, dan `convert_with_docling_cli`, serta tetap menyediakan pembacaan TXT UTF-8 langsung.

### 2.3 Preset, multi-output, dan konfigurasi — 10 Desember 2026

- Dibuat installer `apply_update.py` untuk menambahkan preset, konfigurasi default, ekspor beberapa format dalam satu pemanggilan CLI, unduhan individual/ZIP, dan perubahan nama variabel bind server.
- Default instalasi baru dirancang `balanced` dan `md,json`. Instalasi lama tanpa variabel default baru tetap memiliki fallback `custom` dan `md` agar perilaku sebelumnya tidak berubah tanpa persetujuan.
- Endpoint `/config` menjadi kontrak metadata dinamis untuk frontend. Pilihan format tidak boleh di-hardcode terpisah dari backend.
- Nama tampilan modul menjadi `Document Converter`, tetapi slug `markdown` tetap dipertahankan untuk kompatibilitas URL.
- Pengguna mengonfirmasi respons API yang berisi semua preset dan format. Ini merupakan bukti bahwa backend patch telah diterapkan pada instance yang diperiksa.

### 2.4 Masalah pilihan tidak muncul pada web — 10 Desember 2026

- Gejala: backend `/config` sudah benar, tetapi preset dan output tidak terlihat di web.
- Penyebab yang terkonfirmasi melalui perbaikan pengguna: JavaScript lama masih dilayani/digunakan dari cache browser.
- Solusi: cache busting pada URL `editor.js`, dengan versi berdasarkan `st_mtime_ns` dan `Cache-Control: no-cache` untuk respons HTML halaman converter.
- Pengguna menyatakan **“Penambahan cache busting fixed the problem”**. Pertahankan solusi ini pada setiap refactor frontend.

### 2.5 Modernisasi antarmuka dan tema — 10 Desember 2026

- Installer `apply_ui_refresh.py` disediakan untuk mengganti `web/editor.html` dan `web/editor.js` dengan antarmuka modern: upload area, selectable preset cards, multi-output tiles, counter, summary, processing state, hasil unduhan, dan Markdown editor.
- Tampilan dirancang responsif dan dapat dioperasikan dengan keyboard; tetap menggunakan HTML/CSS/vanilla JavaScript tanpa React, Tailwind, Node.js, atau build frontend tambahan.
- Installer `apply_theme.py` disediakan untuk tema global Light/Dark/System. Preferensi disimpan di `localStorage`, default System, dan sinkronisasi antartab. Tema terpusat dipakai dashboard, converter, dan Cyber Blitz yang memiliki stylesheet terpisah.
- Tema tidak mengubah pipeline Docling, `.env`, data Cyber Blitz, atau kontrak API. Header navy tetap menjadi identitas visual.
- Penerapan UI refresh dan tema global di server aktual belum dikonfirmasi saat dokumen ini dibuat.

### 2.6 Progress bar konversi — 14 Desember 2026

- Kebutuhan: pengguna ingin melihat garis progres yang terisi dari kiri ke kanan beserta persentase selama upload dan konversi, bukan hanya teks status.
- Upload: `XMLHttpRequest.upload.onprogress` memberi persentase byte yang terukur dan memetakan tahap upload ke 0–10% dari bar.
- Pemrosesan: endpoint baru `POST /convert/stream` mengirim NDJSON bertahap (`start`, `progress`, `error`, `result`). Frontend membaca `xhr.responseText` secara inkremental, sehingga bar dapat bergerak selama konversi berlangsung.
- Sumber progres Docling: `progress_cli.py` menjalankan CLI Docling dengan `--progress`, lalu mengganti `ProgressPrinter` milik Docling agar setiap event (`phase_started`, `page_completed`, `enrichment_progress`, `document_completed`) ditulis sebagai satu baris JSON bertanda. Konversi tetap dilakukan oleh CLI Docling dengan argumen yang sama. Jika patch printer gagal pada versi Docling lain, shim fallback membuat `stderr` tampak seperti terminal agar bar tqdm tetap dapat di-parse.
- Persentase pemrosesan: `ProgressTracker` memetakan halaman 0–90%, enrichment 90–99%, dan hasil akhir 100%; nilainya monoton sehingga tahap berikutnya tidak menurunkan bar. PDF memakai jumlah halaman Docling yang nyata. DOCX memakai `SimplePipeline` yang tidak mengirim event halaman, sehingga yang ditampilkan adalah milestone tahap pipeline yang nyata (`build` 10%, `assemble` 60%, `enrich` 85%), bukan persentase dari waktu berjalan.
- Fallback: event `start` membawa flag `progress`. Jika Docling tidak mendukung progress atau input adalah TXT, UI menampilkan bar indeterminate dengan penghitung waktu, bukan persentase palsu.
- File yang diubah/ditambah: `nexus22/tools/converter/progress_cli.py`, `extract.py` (`ProgressTracker`, parser marker, pembacaan pipe inkremental), `__init__.py` (endpoint stream, event NDJSON), `web/editor.html` (panel progress), dan `web/editor.js` (XHR upload, pembacaan NDJSON, label tahap/halaman).
- Perubahan API: `POST /convert` tetap tersedia dan tidak berubah untuk klien lama; `POST /convert/stream` bersifat tambahan. Tidak ada job queue persisten; stream terikat pada satu request dan slot konversi.
- Pengujian: `node --check`, `ruff check`, dan 33 unit test backend lulus. Uji browser lokal dengan konversi TXT berhasil: upload 0→10%, tahap proses, lalu hasil 100% tanpa error console. Uji browser dengan respons NDJSON simulasi menunjukkan bar 10% → 19% → 48% → 87% → 91% → 100% dan label halaman 5/10 serta 10/10. Konversi Docling aktual belum diuji end-to-end karena Docling tidak terpasang di environment pengembangan ini; perilaku `ProgressPrinter` diverifikasi dari source Docling 2.139–2.157 dan diuji dengan paket Docling tiruan.
- Risiko dan tindak lanjut: patch `ProgressPrinter` bergantung pada API internal Docling dan dibatasi oleh `PROGRESS_MIN_VERSION`; uji dengan Docling terpasang sebelum rilis. Untuk job queue, cancel, dan progress lintas request, endpoint stream perlu diganti atau dilengkapi job ID/status. Jangan menambahkan persentase berbasis waktu.

## 3. Arsitektur dan struktur proyek

```text
nexus22/                              # Root repository
├── .env                              # Konfigurasi lokal; jangan commit
├── .env.example                      # Template konfigurasi
├── pyproject.toml                    # Dependensi dan package data
├── uv.lock                           # Lockfile
├── README.md
├── nexus22/
│   ├── __main__.py                   # Launcher Uvicorn dan bind server
│   ├── app.py                        # FastAPI, discovery Tool, mount static
│   ├── config.py                     # Pemuat .env; process env diprioritaskan
│   ├── core.py                       # Tool manifest, page(), theme_assets()*
│   ├── static/
│   │   ├── base.css                  # CSS workspace
│   │   ├── shared.js                 # readResponse, downloadLink, showStatus
│   │   ├── theme.css                 # Token dan override tema global*
│   │   └── theme.js                  # Pengelolaan preferensi tema*
│   └── tools/
│       ├── converter/
│       │   ├── __init__.py           # Router, upload, validasi, Tool manifest
│       │   ├── extract.py            # Settings, preset, CLI, koleksi output
│       │   ├── web/
│       │   │   ├── editor.html       # UI converter
│       │   │   └── editor.js         # Interaksi, fetch API, unduhan
│       │   └── docs/
│       │       └── DEVELOPMENT_PROGRESS.md
│       └── blitz/                    # Modul lain; jangan ubah tanpa alasan
└── tests/
    ├── test_docling_cli.py           # Unit test CLI (mock subprocess)
    └── test_workflows.py             # Integrasi FastAPI dan modul
```

`*` = tersedia melalui patch tema, bukan berarti sudah ada di branch `main` atau server.

### 3.1 Alur pemrosesan

```mermaid
flowchart TD
    A[Browser: pilih dokumen, preset, output] --> B[POST /alat/markdown/convert/stream]
    B --> C[Validasi upload, ekstensi, ukuran dan concurrency]
    C --> D[Temporary directory dan nama file aman]
    D --> E{Jenis dokumen}
    E -->|TXT| F[Baca UTF-8 langsung]
    E -->|PDF| G[Load settings dan terapkan preset]
    E -->|DOCX| H[Validasi ZIP DOCX dan backend native DOCX]
    G --> I[Bangun argumen Docling CLI]
    H --> I
    I --> J[Subprocess lokal melalui progress shim; timeout dan logging]
    J --> K[Kumpulkan hasil dan aset]
    F --> K
    K --> L[Validasi format dan batas ukuran hasil]
    L --> M[NDJSON: start, progress, error, result]
    M --> N[Browser: progress bar, unduh individual/ZIP, edit Markdown]
```

### 3.2 Komponen dan prinsip implementasi

| Komponen | Tanggung jawab |
| --- | --- |
| `ConverterSettings.load()` | Memuat konfigurasi tervalidasi dari environment; nilai proses menang atas `.env`. |
| `PRESETS`, `OUTPUT_FORMATS` | Registry backend untuk metadata UI, validasi preset dan output. |
| `default_preset()`, `default_outputs()` | Membaca default server dan mempertahankan fallback kompatibilitas. |
| `preset_settings(settings, preset)` | Menghasilkan settings efektif untuk PDF tanpa mengubah settings global. |
| `build_command()` | Membentuk daftar argumen CLI, tanpa shell; flag PDF tidak diterapkan ke DOCX. |
| `model_environment()` | Menyiapkan cache absolut, mode offline, dan artifact resolution. |
| `progress_cli.py` | Menjalankan Docling CLI dengan `--progress` dan mengubah event `ProgressPrinter` menjadi baris JSON. |
| `ProgressTracker` | Memetakan event halaman/tahap/enrichment menjadi persentase pemrosesan monoton. |
| `convert_with_docling_cli()` | Menjalankan subprocess, timeout, diagnostik model dan pengumpulan hasil. |
| `collect_outputs()` | Memeriksa file hasil, membatasi ukuran, mengemas aset, menghasilkan payload unduhan. |
| `convert()` | Routing jenis input, validasi TXT/DOCX, kompatibilitas caller lama. |
| Router converter | Validasi request, temporary file, semaphore dan status HTTP. |
| `editor.js` | Render pilihan dari `/config`, validasi pilihan, FormData, blob download dan editor Markdown. |

## 4. Kontrak API

### 4.1 Daftar endpoint

| Method | Endpoint | Fungsi |
| --- | --- | --- |
| GET | `/alat/markdown/` | Halaman Document Converter |
| GET | `/alat/markdown/config` | Status Docling, daftar preset, format, default |
| POST | `/alat/markdown/convert` | Upload dokumen dan konversi; respons JSON tunggal (kompatibilitas) |
| POST | `/alat/markdown/convert/stream` | Upload dokumen dan konversi; event progres NDJSON bertahap |
| GET | `/alat/markdown/assets/editor.js` | JavaScript converter |

### 4.2 Konfigurasi frontend

Contoh respons `/config` (diringkas; produksi berisi semua preset dan format):

```json
{
  "docling": true,
  "default_preset": "balanced",
  "default_outputs": ["md", "json"],
  "presets": [
    {"id": "balanced", "label": "Balanced", "description": "OCR otomatis, tabel akurat dan hierarki judul."}
  ],
  "outputs": [
    {"id": "md", "label": "Markdown", "extension": ".md"},
    {"id": "json", "label": "JSON", "extension": ".json"}
  ]
}
```

Frontend membaca metadata tersebut secara dinamis. Jangan menghapus `id`, `label`, `description`, `extension`, `default_preset`, atau `default_outputs` tanpa migrasi frontend.

### 4.3 Request konversi

Gunakan `multipart/form-data`:

| Field | Tipe | Keterangan |
| --- | --- | --- |
| `file` | file | PDF, DOCX, atau TXT; wajib |
| `engine` | string | `auto` default; `docling` untuk PDF/DOCX. Nilai `light` lama tidak boleh dipakai sebagai fallback PDF/DOCX. |
| `preset` | string | Salah satu ID preset; efektif untuk PDF |
| `outputs` | field berulang | Satu atau lebih ID output yang valid |

```bash
curl -sS -X POST http://127.0.0.1:8000/alat/markdown/convert \
  -F 'file=@document.pdf' \
  -F 'engine=auto' \
  -F 'preset=balanced' \
  -F 'outputs=md' \
  -F 'outputs=json' > result.json
```

Jangan mengirim `outputs` sebagai satu string `md,json` pada request multipart. Bentuk tersebut dipakai untuk `.env`, bukan field berulang API.

`POST /alat/markdown/convert/stream` menerima field yang sama dan mengembalikan `application/x-ndjson`; setiap baris adalah satu objek JSON. Gunakan `curl -N` agar tidak dibuffer:

```bash
curl -N -X POST http://127.0.0.1:8000/alat/markdown/convert/stream \
  -F 'file=@document.pdf' -F 'preset=balanced' -F 'outputs=md'
```

```text
{"type":"start","filename":"document.md","pages":10,"progress":true}
{"type":"progress","percent":10.0,"stage":"build"}
{"type":"progress","percent":45.0,"kind":"pages","completed":5,"total":10}
{"type":"error","status":422,"message":"..."}
{"type":"result","result":{...}}
```

`percent` adalah persentase pemrosesan 0–100; frontend memetakan upload ke 0–10% dan pemrosesan ke 10–95%, lalu 100% saat hasil diterima. `kind` bernilai `pages` atau `enrichment`; `stage` berisi nama tahap pipeline. Jika `progress` bernilai `false`, klien menampilkan indikator indeterminate dan tidak mengarang persentase.

### 4.4 Response konversi

```json
{
  "markdown": "# Contoh\n",
  "notes": [],
  "files": [
    {"filename": "document.md", "format": "md", "base64": "IyBDb250b2gK"}
  ],
  "archive": null,
  "filename": "document.md",
  "engine": "Docling CLI"
}
```

- `markdown`: string jika MD dipilih, `null` jika tidak. Editor Markdown hanya ditampilkan jika tersedia.
- `files`: hasil primer yang dipilih, dengan nama, ID format, dan isi base64.
- `archive`: objek file ZIP berformat sama atau `null`. ZIP dibuat ketika terdapat beberapa output, aset, atau mode gambar referenced; path aset dipertahankan.
- `notes`: catatan tambahan, misalnya anjuran mengunduh ZIP supaya referensi gambar tidak putus.
- `filename`: field kompatibilitas lama; UI baru sebaiknya mengikuti `files[].filename`.
- `engine`: label metode pemrosesan; bukan pilihan engine baru.

Payload base64 menambah penggunaan memori dan ukuran transfer. Untuk dokumen besar, streaming download atau job storage merupakan arah pengembangan, bukan fitur yang sudah ada.

### 4.5 Status dan batasan request

| HTTP | Makna |
| --- | --- |
| 200 | Konversi berhasil |
| 413 | File upload melebihi batas 20 MiB |
| 415 | Ekstensi input tidak didukung |
| 422 | File kosong/rusak, format/preset tidak valid, atau Docling gagal menghasilkan hasil |
| 429 | Kuota konversi bersamaan (`NEXUS22_CONVERTER_SLOTS`, default 2) sudah terpakai |
| 500 | Kegagalan internal atau konfigurasi default tidak valid |
| 504 | Timeout subprocess |

Batas output patch adalah 50 MiB secara default untuk total file hasil sebelum encoding/ZIP, bukan batas penggunaan RAM aktual. Semaphore dua slot berlaku per proses server; bukan job queue global.

## 5. Preset konversi

| ID | Label | Pipeline | OCR | Tabel | Heading | Image export |
| --- | --- | --- | --- | --- | --- | --- |
| `fast` | Fast | `native` | Off | Off | Off | `placeholder` |
| `balanced` | Balanced | `standard` | `default` | TableFormer v1, accurate | On | `placeholder` |
| `scanned` | Scanned Document | `standard` | `full_page` | TableFormer v1, accurate | On | `referenced` |
| `accurate` | High Accuracy | `standard` | `pdf_aware_layout_regions` | TableFormer v1, accurate | On | `referenced` |
| `vision` | AI Vision | `vlm` | Oleh VLM | Oleh VLM | Sesuai VLM | `referenced` |
| `custom` | Custom / Server defaults | `.env` | `.env` | `.env` | `.env` | `.env` |

`balanced`, `scanned`, dan `accurate` menggunakan pencocokan sel tabel. Pengaturan perangkat, thread, model VLM, OCR language, artifact path, timeout, dan batas output tetap berasal dari server. Preset berlaku untuk PDF saja; DOCX menggunakan backend native DOCX bawaan CLI, TXT dibaca langsung. AI Vision dapat memerlukan waktu dan memori lebih tinggi pada CPU. Nama mode dan opsi CLI harus divalidasi terhadap versi Docling yang terpasang sebelum menambah fitur.

## 6. Input dan output

Input yang diterima oleh Nexus22 saat ini: PDF, DOCX, TXT. Dukungan format lain di Docling upstream tidak otomatis berarti router Nexus22 menerima format tersebut.

| ID | Label | Ekstensi yang diharapkan oleh patch |
| --- | --- | --- |
| `md` | Markdown | `.md` |
| `json` | JSON | `.json` |
| `yaml` | YAML | `.yaml` |
| `html` | HTML | `.html` |
| `html_split_page` | HTML Split Page | `.html` |
| `text` | Plain Text | `.txt` |
| `doctags` | DocTags | `.doctags` |
| `doclang` | DocLang | `.dclg.xml` |
| `dclx` | DocLang Archive | `.dclx` |
| `chunks` | Chunks | `.chunks.jsonl` |
| `latex` | LaTeX | `.tex` |

Ekstensi di atas berasal dari registry patch. Validasi hasil aktual dengan versi CLI terpasang; khususnya format baru dan hasil ekspor yang namanya dapat berubah. `vtt` bukan bagian dari registry Nexus22 karena belum mendukung input audio/video.

Aturan penting:

- Minimal satu format dipilih. Output di-deduplicate dan divalidasi di backend.
- `html` dan `html_split_page` saling eksklusif karena target nama file sama.
- TXT hanya mendukung `md` dan `text`. Default output difilter saat request TXT tidak menyertakan pilihan eksplisit; pilihan eksplisit yang tidak didukung harus ditolak.
- Untuk PDF/DOCX, satu subprocess menerima beberapa `--to`, sehingga tidak perlu mengulang ekstraksi untuk setiap format.
- Gambar `placeholder`: penanda; `embedded`: data gambar di dalam output yang mendukung; `referenced`: aset terpisah, unduh ZIP untuk menjaga path relatif.
- Output PDF/DOCX/XLSX/PPTX bukan pilihan ekspor pada kontrak ini. Jangan menambahkan dengan sekadar mengganti ekstensi.

## 7. Konfigurasi environment

`.env` berada di root proyek. Jangan commit `.env`, API key, data, atau path privat. Perbarui `.env.example` ketika menambah pengaturan baru. Jangan menimpa `.env` pengguna ketika memasang patch. Restart server setelah perubahan konfigurasi.

Contoh konfigurasi target setelah patch preset:

```dotenv
# Server
NEXUS_HOST=0.0.0.0
NEXUS_PORT=8000

# Default untuk pengguna
DOCLING_DEFAULT_PRESET=balanced
DOCLING_DEFAULT_OUTPUTS=md,json

# Custom preset (PDF)
DOCLING_PIPELINE=standard
DOCLING_VLM_MODEL=granite_docling_v2_500m
DOCLING_TABLE_MODEL=v1
DOCLING_TABLE_MODE=accurate
DOCLING_TABLE_STRUCTURE=true
DOCLING_CELL_MATCHING=true
DOCLING_OCR_ENABLED=true
DOCLING_FULL_PAGE_OCR=false
DOCLING_OCR_MODE=default
DOCLING_OCR_LANGUAGE=
DOCLING_HEADING_HIERARCHY=true
DOCLING_IMAGE_EXPORT_MODE=placeholder
DOCLING_CHUNKS_TYPE=hierarchical

# Model dan cache; contoh auto-download
DOCLING_AUTO_DOWNLOAD=true
DOCLING_ARTIFACTS_PATH=
HF_HOME=./models/huggingface
HF_HUB_OFFLINE=0

# Hardware dan batas pemrosesan
DOCLING_DEVICE=cpu
DOCLING_CPU_THREADS=8
NEXUS22_CONVERTER_MAX_OUTPUT_MB=50
NEXUS22_CONVERTER_TIMEOUT=3600
NEXUS22_CONVERTER_LOG_LEVEL=INFO
NEXUS22_CONVERTER_DEBUG_ERRORS=false
```

| Variabel | Catatan |
| --- | --- |
| `NEXUS_HOST`, `NEXUS_PORT` | Nama baru; default launcher 127.0.0.1:8000 jika tidak dikonfigurasi. Nama lama `SEKRE_HOST`, `SEKRE_PORT` sebagai fallback pada patch. |
| `DOCLING_DEFAULT_PRESET` | `fast`, `balanced`, `scanned`, `accurate`, `vision`, `custom`; fallback kode patch `custom` bila tidak ada. |
| `DOCLING_DEFAULT_OUTPUTS` | Daftar dipisahkan koma; fallback kode patch `md`. |
| `DOCLING_PIPELINE` | `standard`, `native`, `legacy`, `vlm` pada custom patch; cocokkan dengan CLI. |
| `DOCLING_VLM_MODEL` | Model lokal untuk VLM; perlu cache dan model yang kompatibel. |
| `DOCLING_TABLE_MODEL` | `v1` atau `v2`; TableFormer mode fast/accurate diterapkan untuk v1. |
| `DOCLING_TABLE_MODE`, `DOCLING_TABLE_STRUCTURE`, `DOCLING_CELL_MATCHING` | Pengaturan struktur tabel custom. |
| `DOCLING_OCR_ENABLED` | RapidOCR dengan ONNX Runtime pada standard. |
| `DOCLING_FULL_PAGE_OCR`, `DOCLING_OCR_MODE` | Flag lama full page memiliki prioritas ketika true; mode default/full_page/layout_regions/pdf_aware_layout_regions. |
| `DOCLING_OCR_LANGUAGE` | Kosong untuk default; bahasa harus didukung engine/model yang tersedia. |
| `DOCLING_HEADING_HIERARCHY`, `DOCLING_IMAGE_EXPORT_MODE` | Struktur heading dan strategi aset. |
| `DOCLING_CHUNKS_TYPE` | `hierarchical` atau `hybrid` untuk output chunks. |
| `DOCLING_AUTO_DOWNLOAD`, `DOCLING_ARTIFACTS_PATH` | Auto mode menghapus path artifact dari environment subprocess; offline mode membutuhkan direktori model lengkap. |
| `HF_HOME`, `HF_HUB_CACHE`, `XDG_CACHE_HOME`, `TRANSFORMERS_CACHE` | Cache relatif di-resolve terhadap root proyek. Subprocess mengatur HF/Transformers offline sesuai auto-download. |
| `DOCLING_DEVICE`, `DOCLING_CPU_THREADS` | `cpu`, `auto`, `cuda`, `mps`, `xpu`; default kode thread 4, contoh konfigurasi 8. |
| `NEXUS22_CONVERTER_MAX_OUTPUT_MB` | Default 50 MiB. |
| `NEXUS22_CONVERTER_TIMEOUT` | Default kode 1800 detik; contoh 3600. |
| `NEXUS22_CONVERTER_LOG_LEVEL`, `NEXUS22_CONVERTER_DEBUG_ERRORS` | Level log dan detail error CLI opsional. Jangan tampilkan diagnostik sensitif ke pengguna tanpa kebutuhan. |

Pengaturan Gemini/Cyber Blitz tetap berada di `.env` yang sama, tetapi bukan bagian dari konfigurasi converter. Bind `0.0.0.0` hanya untuk akses jaringan yang diizinkan; Nexus22 baseline tidak memiliki autentikasi bawaan.

## 8. Instalasi dan penggunaan

Baseline `pyproject.toml` yang diperiksa menggunakan Python >=3.11, FastAPI, Uvicorn, RapidOCR 3.9.2, OpenCV, ONNX Runtime, serta extra `docling[rapidocr,vlm]>=2.156.0,<3` dan `transformers>=5.23.0,<6`. Versi terpasang harus diperiksa dari lockfile dan environment aktual, bukan diasumsikan dari angka minimum dependency.

```bash
cd ~/nexus22
uv sync --extra docling
uv run --extra docling docling --version
uv run --extra docling docling convert --help
uv run --extra docling python -m nexus22
```

Uji CLI mandiri dengan PDF yang tidak sensitif:

```bash
uv run --extra docling docling convert /path/to/sample.pdf \
  --pipeline standard --device cpu --num-threads 4 \
  --ocr --ocr-engine rapidocr --ocr-option backend=onnxruntime \
  --tables --table-mode accurate \
  --to md --to json --output ./docling-test
```

Jalankan dari root proyek, dengan akun server yang sama dan konfigurasi cache/artifact yang sama. Perintah CLI mandiri tidak otomatis memuat `.env` Nexus22 seperti launcher aplikasi; ekspor variabel yang diperlukan atau berikan flag eksplisit ketika menguji.

## 9. Frontend, cache busting, dan tema global

### 9.1 UI converter

Desain modern membagi workflow menjadi Source Document, Conversion Preset, Output Formats, Conversion Summary, dan Conversion Results. Pertahankan card/tile yang responsif, radio untuk preset, checkbox untuk output, indikator checked/disabled/focus, output count, dan status pemrosesan. File input tetap diperlukan untuk akses keyboard dan validasi native browser.

Elemen kontrak DOM yang digunakan JavaScript antara lain `form`, `file`, `preset-field`, `presets`, `outputs`, `info`, `convert`, `status`, `result`, `downloads`, `markdown-editor`, `content`, dan `download`. UI refresh juga menggunakan `upload-zone`, `file-name`, `file-meta`, `output-count`, `summary`. Progress bar menggunakan `conversion-progress`, `progress-stage`, `progress-label`, `progress-value`, `progress-elapsed`, `progress-bar`, `progress-fill`, dan `progress-note`.

- Preset dinonaktifkan pada DOCX/TXT; output TXT dibatasi.
- Progress bar menampilkan persentase upload dari `XMLHttpRequest.upload`, lalu persentase pemrosesan dari stream NDJSON `convert/stream`. PDF memakai progress halaman Docling; DOCX memakai milestone tahap pipeline karena `SimplePipeline` tidak mengirim event halaman. Jangan menampilkan persentase berbasis waktu.
- Gunakan `textContent` saat menampilkan label/nama file yang berasal dari API, bukan memasukkan HTML mentah.
- Hasil lama dibersihkan saat input berubah; Blob URL dicabut dengan `URL.revokeObjectURL`; revision guard mencegah hasil request lama menimpa pilihan yang sudah berubah.
- Gunakan `FormData`, pertahankan field `outputs` berulang, dan jangan memecah operasi menjadi request konversi terpisah untuk masing-masing format.
- Editor Markdown hanya aktif apabila hasil MD ada. Unduh edited Markdown berbeda dari arsip asli; jangan mengklaim ZIP otomatis memuat suntingan editor.

### 9.2 Perbaikan cache busting yang sudah terbukti

Pada `nexus22/tools/converter/__init__.py`:

```python
@router.get('/')
def editor():
    version = (web / 'editor.js').stat().st_mtime_ns
    response = page(
        tool.title,
        (web / 'editor.html').read_text(encoding='utf-8'),
        f'/alat/markdown/assets/editor.js?v={version}'
    )
    response.headers['Cache-Control'] = 'no-cache'
    return response
```

Alternatif refactor: hash isi file untuk URL versi. Pertahankan invalidasi cache setiap kali aset berubah. Jangan kembali ke URL statis tanpa versi.

### 9.3 Global theme system

Patch tema menggunakan `nexus22/static/theme.css` dan `theme.js`, dengan helper `theme_assets()` di `core.py` yang memasukkan CSS/JS versi hash konten. Cyber Blitz memiliki HTML/CSS tersendiri; integrasi patch memasukkan aset tema same-origin ke respons HTML di `nexus22/tools/blitz/__init__.py`, tanpa mengubah CSP atau mengizinkan inline script baru.

Kontrak tema:

- Preferensi `light`, `dark`, atau `system`, key `localStorage` = `nexus22.theme`.
- `document.documentElement.dataset.nexusTheme` menyimpan tema efektif (`light`/`dark`); `dataset.nexusPreference` menyimpan preferensi.
- System menggunakan `matchMedia('(prefers-color-scheme: dark)')` dan mendengarkan perubahan.
- Preferensi berlaku per browser dan origin (scheme/host/port); bukan akun atau database server.
- Selector tersedia pada header; pembaruan antar tab melalui storage event. Jika localStorage gagal, tema tetap bekerja untuk sesi halaman.
- Gunakan token CSS `--nx-*` untuk warna global dan `--dc-*` untuk converter. Hindari warna hardcoded yang mengurangi kontras di salah satu tema.

## 10. Troubleshooting

### 10.1 `No OCR engine found`

```bash
uv sync --extra docling
uv run --extra docling python -c 'import rapidocr, onnxruntime; print(onnxruntime.get_available_providers())'
```

Pastikan paket tersedia di interpreter yang dipakai Uvicorn, bukan hanya interpreter global. `CPUExecutionProvider` cukup untuk menjalankan OCR berbasis CPU. Periksa cache dan konfigurasi model.

### 10.2 RapidOCR artifacts tidak lengkap

Contoh error yang tercatat pada 8 Desember 2026:

```text
FileNotFoundError: RapidOCR artifacts not found or incomplete in artifacts_path.
Expected under: RapidOcr
Resolved: backend=onnxruntime ppocr_version=PP-OCRv6 rec_code=ch model_size=small
Missing files:
  - RapidOcr/PP-OCRv6_det_small.onnx
  - RapidOcr/ch_ppocr_mobile_v2.0_cls_mobile.onnx
  - RapidOcr/PP-OCRv6_rec_small.onnx
```

Pilih salah satu strategi sesuai kebijakan konektivitas:

1. Auto-download/cache: `DOCLING_AUTO_DOWNLOAD=true`, kosongkan artifact path untuk menghindari konfigurasi yang membingungkan. Pastikan cache dapat ditulis dan model download diizinkan.
2. Offline/artifacts lokal: unduh seluruh model sesuai versi dan pesan error, simpan dalam satu root artifacts, lalu `DOCLING_AUTO_DOWNLOAD=false` dan `DOCLING_ARTIFACTS_PATH=./models/docling`. Jangan mengarahkannya langsung ke subfolder `RapidOcr`.

```bash
mkdir -p models/docling
uv run --extra docling docling-tools models download -o models/docling
uv run --extra docling docling-tools models download rapidocr \
  --rapidocr-backend-lang onnxruntime:ch -o models/docling
```

`ch` adalah kode model yang diminta pada error historis, bukan rekomendasi universal untuk semua dokumen Indonesia. Ikuti opsi CLI terpasang, bahasa, backend, dan ukuran model yang diminta. Jangan mengganti nama file model secara manual untuk menyamarkan model yang hilang.

### 10.3 HTTP 422 atau konversi gagal

Periksa response detail, log server, versi CLI, ukuran/jenis file, dan model. Jalankan CLI mandiri di environment server. Pastikan output benar-benar tercipta dengan nama yang diharapkan. Jika perlu, aktifkan `NEXUS22_CONVERTER_DEBUG_ERRORS=true` sementara pada lingkungan terbatas, kemudian nonaktifkan setelah diagnosis. Jangan menambahkan fallback ekstraksi ringan untuk menutupi error.

### 10.4 Preset/output tidak muncul

```bash
curl -s http://127.0.0.1:8000/alat/markdown/config | python3 -m json.tool
curl -s http://127.0.0.1:8000/alat/markdown/ | grep -E 'Conversion preset|Output formats|editor.js'
curl -s http://127.0.0.1:8000/alat/markdown/assets/editor.js | head -30
```

- Jika `/config` hanya mengembalikan `{"docling":true}`, backend masih baseline lama atau server menjalankan source yang berbeda.
- Jika API lengkap tetapi UI kosong, periksa Console/Network browser, URL versi `editor.js`, dan kompatibilitas ID DOM. Restart server jika backend berubah, lalu hard refresh (`Ctrl+Shift+R`). Perbaikan cache busting telah terbukti pada instance pengguna.
- Pastikan direktori kerja dan interpreter server menunjuk repository/virtualenv yang benar.

### 10.5 Timeout atau resource tinggi

Periksa CPU, RAM, ukuran PDF, jumlah halaman, tipe scan, OCR, dan jumlah konversi bersamaan. Gunakan Fast untuk PDF digital jika struktur tidak diperlukan, Balanced sebagai default, Scanned/High Accuracy ketika dibutuhkan, serta VLM hanya jika resource memadai. Timeout bukan solusi untuk OOM. Batas output diperiksa setelah hasil dibuat, sehingga tidak membatasi puncak RAM atau disk subprocess.

### 10.6 Tema tidak berubah atau tidak konsisten

Periksa apakah halaman memuat `/static/theme.css?v=...` dan `/static/theme.js?v=...`, atribut `data-nexus-theme` pada elemen HTML, serta nilai `localStorage` untuk origin yang sama. Pastikan integrasi Cyber Blitz memakai stylesheet yang dimuat setelah CSS upstream. Jangan menonaktifkan CSP untuk membuat tema berjalan. Lakukan pemeriksaan visual pada kedua tema, bukan hanya mengandalkan simulasi.

## 11. Pengujian dan quality gate

```bash
uv run --extra docling python -m unittest discover -s tests -p 'test_docling_cli.py' -v
uv run --extra docling python -m unittest discover -s tests -v
```

Unit test baseline menggunakan mock subprocess dan tidak membuktikan model Docling aktual tersedia. Patch preset menambahkan pengujian pembentukan command, multi-output, validasi dan ZIP. Pengujian yang dilaporkan sebelumnya menggunakan komponen yang dapat diakses, bukan seluruh repository produksi. Ada test baseline yang perlu direkonsiliasi: `test_docx_table_order_and_wrap` pada `tests/test_workflows.py` masih mengharapkan `engine=light` berhasil, padahal kebijakan converter sudah Docling-only; test artifacts lokal lama juga perlu menetapkan `DOCLING_AUTO_DOWNLOAD=false` bila menguji flag artifacts. Jangan menghidupkan kembali fallback hanya demi test lama lulus.

### 11.1 Matriks regression yang perlu dijalankan

| Skenario | Ekspektasi | Status verifikasi produksi |
| --- | --- | --- |
| PDF digital + Fast | Hasil teks, tanpa OCR/table model | Belum dikonfirmasi |
| PDF digital + Balanced + MD/JSON | Satu CLI, kedua file tersedia | API config terkonfirmasi; hasil aktual belum |
| PDF scan + Scanned | OCR seluruh halaman, tabel dan aset bila ada | Belum dikonfirmasi |
| PDF kompleks + High Accuracy | Layout dan tabel dapat dievaluasi | Belum dikonfirmasi |
| PDF + AI Vision | Model tersedia, output valid, resource terukur | Belum dikonfirmasi |
| DOCX dengan tabel/merged cells | Backend DOCX, urutan konten terjaga | Belum dikonfirmasi |
| TXT UTF-8 + MD/Text | Dua hasil tanpa CLI | Unit test simulasi dilaporkan |
| TXT + JSON eksplisit | Ditolak dengan 422 | Perlu uji aktual |
| HTML + HTML Split Page | Ditolak dengan 422 | Unit test simulasi dilaporkan |
| Output tanpa MD | Editor tersembunyi, unduhan tetap berjalan | Perlu uji aktual |
| Referenced image | ZIP menjaga path relatif | Unit test simulasi dilaporkan |
| File kosong/rusak/oversize | Status HTTP sesuai kontrak | Perlu regression |
| Timeout/concurrency | 504/429, slot selalu dilepas | Perlu regression |
| Update JS setelah deploy | Pilihan muncul, URL versi berubah | Perbaikan cache busting terkonfirmasi |
| Light/Dark/System lintas modul | Tema konsisten, tersimpan, kontras baik | Simulasi dilaporkan; produksi belum |

Tambahkan fixture publik atau sintetis yang tidak sensitif. Ukur kualitas teks, ketepatan tabel, urutan baca, heading, dan kelengkapan output, bukan hanya apakah HTTP 200. Uji seluruh format karena registry/ekstensi CLI dapat berbeda antar versi.

## 12. Backlog dan rencana pengembangan

Prioritas berikut merupakan rekomendasi handover, bukan komitmen jadwal atau klaim fitur sudah tersedia.

| Prioritas | Pekerjaan | Acceptance criteria |
| --- | --- | --- |
| P0 | Sinkronisasi working tree dengan GitHub | Review diff, pastikan patch lokal dan cache busting sudah tercatat, commit pada branch yang tepat. |
| P0 | Uji real Docling dan seluruh format | Smoke test CPU pada PDF digital, scan, DOCX; cocokkan extension aktual dengan registry. |
| P0 | Perbaiki regression test usang | Test menegakkan Docling-only, membedakan auto-download/offline, dan tidak mengandalkan model eksternal untuk unit test. |
| P1 | Validasi UI refresh dan tema global | Semua pilihan dan download berfungsi pada Light/Dark/System, desktop/mobile, tanpa merusak CSP atau Cyber Blitz. |
| P1 | Advanced settings terkontrol | Opsi bahasa OCR, page range, max pages, dan parameter relevan; whitelist backend, bukan argumen CLI bebas. Validasi support flag versi terpasang. |
| P1 | Job queue dan status | Job ID, queued/running/completed/failed/canceled, timeout/cancel, ownership dan cleanup. Persentase hanya boleh diklaim jika job/CLI memberi progress terukur; stream saat ini terikat pada satu request dan belum mendukung reconnect/cancel. |
| P1 | Logging file yang terstruktur | File log dengan rotasi, correlation/job ID, waktu proses, error yang aman, tanpa isi dokumen/kredensial. |
| P2 | Streaming download dan resource limit | Kurangi base64/ZIP in-memory, batasi disk/RAM/concurrency secara nyata, cleanup aman. |
| P2 | Evaluasi kualitas konversi | Fixture dan metrik untuk tabel, paragraf, heading, reading order, OCR dan gambar. |
| P2 | RAG/document intelligence | Chunking, metadata dan integrasi LLM lokal berdasarkan kebutuhan; tidak mengirim dokumen ke remote secara default. |

## 13. Panduan untuk AI yang melanjutkan pengembangan

### 13.1 Aturan kerja

1. Baca dokumen ini, lalu periksa `git status --short`, branch, commit, `README.md`, `.env.example`, `pyproject.toml`, `uv.lock`, source converter dan tests. Jangan mengasumsikan versi GitHub sama dengan server pengguna.
2. Gunakan source code aktual sebagai otoritas; dokumen ini mencatat sejarah dan target patch. Jika berbeda, jelaskan selisih dan perbarui dokumentasi setelah perubahan.
3. Pertahankan Docling CLI untuk PDF/DOCX dan pembacaan langsung UTF-8 untuk TXT. Jangan mengganti dengan Python API atau fallback ringan tanpa keputusan eksplisit pengguna.
4. Pertahankan arsitektur modular, satu server FastAPI, endpoint `/alat/markdown/`, metadata dinamis `/config`, kompatibilitas nama field, dan frontend vanilla JavaScript/CSS.
5. Validasi versi Docling dengan `docling convert --help`; jangan mengarang flag, pilihan model, format output, atau ekstensi. Jika menambah format, perbarui registry, validasi, test, dokumentasi, dan UI bila diperlukan.
6. Pertahankan cache busting, pilihan tema global, dan kompatibilitas UI yang telah dibuat. Jangan mengubah Cyber Blitz kecuali dibutuhkan untuk fitur global yang disetujui.
7. Jangan menimpa `.env` pengguna, mengubah secret, menghapus data/model, menambahkan remote services/plugin eksternal, atau mengubah bind jaringan tanpa kebutuhan dan persetujuan. Pertahankan subprocess tanpa shell dan validasi input/size.
8. Tambahkan test untuk perilaku baru. Bedakan hasil mock, smoke test CLI aktual, dan uji browser. Laporkan secara jujur fitur yang belum diuji atau belum diterapkan.
9. Jika akses GitHub hanya read-only, buat patch/installer yang dapat direview dengan `--check`, jangan mengklaim commit/push berhasil. Hindari menimpa perubahan lokal dan simpan backup bila diperlukan.
10. Perbarui bagian status, riwayat, kontrak API, konfigurasi, troubleshooting dan backlog jika relevan. Dokumentasi harus menjadi catatan hidup, bukan snapshot yang dibiarkan usang.

### 13.2 Prompt handover yang dapat dipakai ulang

```text
Anda adalah pengembang yang melanjutkan Nexus22 Document Converter.
Baca nexus22/tools/converter/docs/DEVELOPMENT_PROGRESS.md, README.md,
.env.example, pyproject.toml, uv.lock, source converter, serta tests.

Periksa working tree dan versi Docling aktual terlebih dahulu. Dokumen
handover dapat mencatat perubahan lokal yang belum masuk GitHub.
Pertahankan Docling CLI untuk PDF/DOCX, TXT UTF-8 langsung, endpoint
/alat/markdown/, preset backend-driven, multi-output dalam satu CLI,
cache busting dan tema global. Jangan menambahkan fallback ringan,
remote processing, atau dependensi frontend baru tanpa alasan yang jelas.

Implementasikan kebutuhan berikut: [ISI KEBUTUHAN PENGEMBANGAN].
Buat perubahan minimal dan kompatibel, validasi flag CLI, tambahkan
regression test, jalankan pengujian yang tersedia, dan perbarui dokumen
handover. Nyatakan mana yang sudah diterapkan, diuji, dan belum diuji.
Jangan menimpa .env atau data pengguna. Jangan mengklaim commit/push
berhasil apabila akses repository tidak mengizinkan.
```

### 13.3 Definition of done

- Perubahan source dan konfigurasi contoh konsisten serta tidak merusak modul lain.
- Kontrak API, UI, dan kompatibilitas CLI diperiksa; tidak ada regression pada preset, multi-output, cache busting, atau tema.
- Test relevan dijalankan dan hasilnya dicatat, termasuk batas pengujian.
- Tidak ada secret, dokumen sensitif, data lokal, model besar, atau backup installer yang ikut commit.
- Dokumentasi progress diperbarui dengan tanggal, keputusan, file yang diubah, test, risiko dan pekerjaan lanjutan.

## 14. Catatan rilis dan referensi

Installer historis yang disediakan dalam percakapan pengembangan (bukan file yang dipastikan ada di GitHub):

| Installer | Ruang lingkup | Urutan |
| --- | --- | --- |
| `apply_update.py` | Preset, multi-output, API, `.env.example`, launcher, tests | 1 |
| Perbaikan manual cache busting | `editor()` pada router converter | 2 |
| `apply_ui_refresh.py` | `web/editor.html` dan `web/editor.js` | 3 |
| `apply_theme.py` | Shared theme assets, `core.py`, integrasi Cyber Blitz | 4 |

Jangan menjalankan installer lama secara membabi buta pada source yang telah dimodifikasi. Periksa kompatibilitas (`--check` jika tersedia), review diff, dan gunakan Git untuk rollback. Status installer tidak sama dengan status deployment.

Referensi teknis untuk verifikasi lanjutan:

- [Nexus22 repository](https://github.com/renalthapb/nexus22)
- [Docling CLI reference](https://docling-project.github.io/docling/reference/cli/)
- [Docling supported formats](https://docling-project.github.io/docling/usage/supported_formats/)
- [Docling source repository](https://github.com/docling-project/docling)
- [uv documentation](https://docs.astral.sh/uv/)

### Format entri progress berikutnya

```markdown
### YYYY-MM-DD — Judul perubahan

- Kebutuhan/masalah:
- Keputusan teknis dan alasan:
- File yang diubah:
- Perubahan API, konfigurasi, atau UI:
- Pengujian (mock/aktual/browser):
- Status deployment/commit:
- Risiko, batasan, dan tindak lanjut:
```

---

**Prinsip utama:** pertahankan kualitas ekstraksi berbasis Docling, pemrosesan lokal, pengalaman pengguna yang sederhana, serta dokumentasi yang jujur terhadap kondisi implementasi dan verifikasi aktual.

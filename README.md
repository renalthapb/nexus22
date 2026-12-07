# Nexus22

Aplikasi web Python untuk menyusun buletin Cyber Blitz dan mengonversi dokumen ke Markdown. Backend menggunakan FastAPI. Antarmuka disajikan oleh aplikasi yang sama dan tidak memerlukan Node.js.

Untuk memperbarui instalasi Sekre Hub, gunakan kembali konfigurasi `.env` dan salinan folder `data/` lama. Nama variabel `SEKRE_HOST`, `SEKRE_PORT`, dan `CB_DATA_DIR` tetap didukung. Perintah lama `python -m sekrehub` juga tetap berfungsi.

## Menjalankan Nexus22

Ekstrak ZIP, lalu buka terminal di folder yang berisi `pyproject.toml`. Gunakan Python 3.11 atau 3.12 dan uv.

Untuk instalasi baru, salin `.env.example` menjadi `.env` di folder proyek. Untuk instalasi lama, tambahkan dua baris berikut ke `.env` yang sudah berisi konfigurasi Gemini dan feed.

```dotenv
SEKRE_HOST=0.0.0.0
SEKRE_PORT=8000
```

Jalankan dari folder yang berisi `.env` dan `pyproject.toml`:

```bash
uv run python -m nexus22
```

Di komputer server, buka **http://127.0.0.1:8000**. Dari perangkat lain di jaringan yang sama, ganti alamat tersebut dengan IP LAN server dan port yang dipilih, misalnya **http://192.168.1.20:8000**. Host `0.0.0.0` membuka listener pada semua antarmuka IPv4. Aplikasi ini belum memiliki autentikasi pengguna.

Untuk akses hanya dari komputer sendiri, gunakan `SEKRE_HOST=127.0.0.1`. Port dapat diisi angka 1–65535. Tanpa kedua variabel itu, aplikasi menggunakan `127.0.0.1:8000`. Variabel lingkungan proses memiliki prioritas atas nilai di `.env`. Setelah mengubah host atau port, hentikan server dengan Ctrl+C, lalu jalankan kembali perintah yang sama.

Untuk menyertakan **Docling**, gunakan:

```bash
uv run --extra docling docling-tools models download granite_docling_v2_500m
uv run --extra docling python -m nexus22
```

Tanpa uv, aktifkan virtual environment, jalankan `python -m pip install -e .` atau `python -m pip install -e ".[docling]"`, lalu `python -m nexus22`. Jika menjalankan Uvicorn secara langsung, tentukan alamat dan port lewat opsi Uvicorn.

## Cyber Blitz Generator v2.3.0

Buka **Cyber Blitz Generator** dari beranda atau kunjungi `http://127.0.0.1:8000/alat/cyber-blitz/`. Seluruh menu proyek berjalan melalui port Nexus22.

- **Generator** membuka editor Markdown asli. Klik **Contoh edisi** untuk memuat dan memvalidasi contoh, atau klik **Impor .md** untuk menggunakan naskah sendiri. **Periksa format** memvalidasi isi dan menyusun isu menurut skor prioritas. Periksa ringkasan serta pembahasan, lalu gunakan **Unduh DOCX** untuk membuat dokumen Word dengan master proyek. **Simpan .md** mengunduh isi editor.
- **Pemilihan Isu** menampilkan berita RSS/Atom, filter, sumber, serta riwayat pemilihan. Klik **Perbarui feed** untuk mengambil berita atau gunakan **Kelola feed** untuk mengimpor XML. Pilih berita, kemudian salin instruksi AI atau buat Markdown dengan Gemini.
- **Pengaturan** menyimpan pola nama berkas, parameter Gemini, serta perubahan template, contoh, dan instruksi AI.
- **← Nexus22** mengembalikan pengguna ke daftar alat. Kode dan panduan bawaan v2.3.0 ada di `nexus22/tools/blitz/upstream/`.

### Konfigurasi Gemini

Di `.env` proyek, isi `GEMINI_API_KEY` dan sesuaikan `GEMINI_MODEL` dengan model yang tersedia untuk akun Anda. Mulai ulang server dari folder proyek. Tanpa konfigurasi ini, editor Markdown, pemeriksaan format, ekspor DOCX, dan pemilihan isu tetap bisa digunakan. Pembuatan Markdown lewat Gemini mengirim prompt dan berita pilihan ke API Gemini saat tombolnya ditekan.

### Menggunakan data Cyber Blitz lama

Nexus22 menyimpan data generator di `data/cyber-blitz/feeds.sqlite3`. SQLite menampung feed, cache artikel, riwayat pemilihan, pengaturan, dan dokumen template yang disunting. Proyek lampiran hanya berisi kode dan aset bawaan.

Jika sudah memiliki basis data dari instalasi sebelumnya, hentikan aplikasi lama, cadangkan folder datanya, lalu isi `CB_DATA_DIR` di `.env` dengan path absolut ke **salinan folder** yang berisi `feeds.sqlite3`. Contoh di Windows: `CB_DATA_DIR=D:/SekreHubData/CyberBlitz`. Mulai Nexus22 dan periksa riwayat melalui **Pemilihan Isu**. Salin nilai konfigurasi Gemini dari instalasi lama bila diperlukan. Untuk akses dengan nama DNS khusus, gunakan `CB_ALLOWED_HOSTS` berisi hostname yang diizinkan, dipisahkan koma.

## Konverter Markdown

Pilih berkas, tentukan mesin, lalu klik **Konversi ke Markdown**. Hasil dapat disunting di browser dan diunduh dengan nama dokumen asal berekstensi `.md`. Berkas unggahan dan hasil kerja konverter berada di direktori sementara selama permintaan.

| Format | Mode ringan | Docling |
| --- | --- | --- |
| PDF | Mengekstrak blok teks, menyatukan baris dalam blok, dan menyusun tabel yang terdeteksi | Analisis tata letak, tabel, dan OCR sesuai model yang tersedia |
| DOCX | Membaca judul, paragraf, dan tabel sesuai urutan dokumen | Mengekspor struktur dokumen ke Markdown |
| TXT UTF-8 | Mempertahankan isi teks dan pergantian baris | Menggunakan mode ringan melalui pilihan Otomatis |

Mode **Otomatis** memilih Docling untuk PDF dan DOCX jika paket terpasang. Jika konversi Docling gagal, pesan kegagalan ditampilkan dan pengguna dapat memilih mode ringan. Untuk PDF hasil pindai gunakan Docling dengan RapidOCR dan ONNX Runtime. Mode ringan juga dapat memakai RapidOCR pada halaman tanpa teks jika ekstra tersebut terpasang. Mode ringan mengekspor teks OCR per baris dan tidak merekonstruksi tabel hasil pindai. Pergantian baris, urutan baca multikolom, dan tabel dengan sel gabungan perlu ditinjau pada pratinjau. Pemrosesan PDF pertama dengan Docling dapat memerlukan unduhan model. Siapkan model terlebih dahulu untuk penggunaan tanpa internet. Hindari nama file lokal `docling.py` karena dapat menutupi paket Docling.

Batas aplikasi adalah 20 MB per berkas, dua konversi bersamaan per proses server, dan 10 menit per konversi. Konverter ditujukan untuk penggunaan lokal. Dokumen yang dikonversi tidak masuk ke riwayat feed Cyber Blitz.

### Jika muncul “No OCR engine found”

Dari folder proyek yang berisi `pyproject.toml` dan `uv.lock` terbaru, jalankan:

```bash
uv sync --extra docling
uv run --extra docling python -m nexus22
```

Pemeriksaan instalasi: `uv run --extra docling python -c "import rapidocr, onnxruntime; print(onnxruntime.get_available_providers())"`. Untuk instalasi pip, gunakan `python -m pip install -e ".[docling]"` pada environment aplikasi. Untuk PDF dengan lapisan teks, mode ringan dapat berjalan tanpa OCR.

## Menambahkan alat

Setiap subpaket di `nexus22/tools/` dapat mengekspor sebuah objek `Tool`. Pada startup, aplikasi membaca manifest, memasang router dan aset, lalu mengisi daftar alat menurut `order`. Slug harus unik. Modul lain dan daftar menu tidak perlu diedit.

Contoh struktur:

```text
nexus22/tools/notulen/
    __init__.py
    web/
        editor.html
```

Isi `__init__.py`:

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

Isi `web/editor.html` dengan tampilan alat, misalnya `<section class="workspace"><h1>Notulen</h1></section>`. Setelah server dimulai ulang, modul muncul di beranda dan dapat dibuka di `/alat/notulen/`. Daftarkan endpoint proses pada router yang sama. Aset publik modul tersedia di `/alat/notulen/assets/`. Simpan logika konversi, pemanggilan model, dan konfigurasi privat di luar folder `web/`.

## Pengujian

```bash
uv run python -m unittest discover -s tests
```

Struktur utama: `nexus22/app.py` untuk penemuan dan pemasangan modul, `nexus22/core.py` untuk manifest dan kerangka halaman, `nexus22/tools/blitz/` untuk buletin, serta `nexus22/tools/converter/` untuk konversi.

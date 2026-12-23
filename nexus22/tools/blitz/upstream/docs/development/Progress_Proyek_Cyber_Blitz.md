# Cyber Blitz Generator — Catatan Progres & Handover

**Pembaruan:** 1 Desember 2026  
**Versi terakhir:** Web Generator v2.2.0 (skema template 2; Settings global SQLite; Google Gemini API server-side)
**Status:** v2.2.0; 128 tes Python dijalankan (124 lulus, 4 dilewati), 13 tes JavaScript AI/Settings lulus, dan 8 tes clipboard lulus. Browser E2E diperbarui namun localhost diblokir kebijakan lingkungan. Integrasi Gemini dipindahkan dari Puter.js ke Google Gemini REST API pada backend Python. API key dibaca dari `.env` dan tidak diekspos ke browser. Panggilan Gemini aktual tetap memerlukan API key dan koneksi internet; pengujian unit menggunakan transport HTTP tiruan. Browser E2E pada lingkungan ini belum dijalankan karena kendala navigasi localhost.

> Dokumen ini merupakan konteks kelanjutan proyek, bukan laporan Cyber Blitz yang akan dipublikasikan. Gunakan bersama source code terakhir agar pengembangan tidak dimulai ulang dari nol.

## 1. Latar belakang dan tujuan

Cyber Blitz merupakan buletin Direktorat Penanganan Insiden Siber yang menyajikan perkembangan isu keamanan siber, kaitannya dengan Indonesia, analisis, rekomendasi, dan sumber rujukan. Penyusunan dokumen Word secara manual menyebabkan pekerjaan format dan tata letak berulang pada setiap edisi.

Tujuan proyek adalah memisahkan penyusunan substansi dari desain publikasi. Pengguna atau AI cukup menyediakan Markdown terstruktur; generator memvalidasi, mengurutkan, dan membentuk dokumen DOCX secara otomatis berdasarkan master Cyber Blitz. Aplikasi web menjadi antarmuka yang memudahkan proses tersebut.

Alur yang disepakati:

```mermaid
flowchart TD
    A[Analis atau AI] --> B[Markdown terstruktur]
    B --> C[Editor web dan validasi]
    C --> D[Generator Python]
    E[Master DOCX] --> D
    D --> F[Dokumen Cyber Blitz]
    F --> G[Peninjauan analis sebelum publikasi]
```

## 2. Riwayat diskusi dan hasil

| Tahap | Pekerjaan | Hasil |
|---|---|---|
| 1 | Optimalisasi draf Cyber Blitz edisi 30 November 2026 | Dokumen revisi 9 halaman dari draf 13 halaman; desain halaman dipertahankan, tipografi, alur, bahasa dan navigasi diperbaiki. |
| 2 | Pembuatan template yang dapat digunakan berulang | Master Word, format Markdown baku, generator Python, prompt AI, contoh, dokumentasi, dan pengujian. |
| 3 | Pembuatan panduan generate | Panduan berformat Markdown dan Word (4 halaman). |
| 4 | Pembahasan nama proyek Sanskerta | EKARATRA direkomendasikan, dengan makna satu malam dan inspirasi legenda seribu candi. Belum ditetapkan sebagai nama resmi aplikasi. |
| 5 | Pembuatan aplikasi web | Cyber Blitz Web Generator v1.0; editor, validasi, pratinjau konten, dan ekspor Word menggunakan mesin sebelumnya. |
| 6 | Dokumentasi handover | Catatan ini disusun untuk melanjutkan pengembangan pada percakapan atau lingkungan lain. |

## 3. Keputusan editorial dan desain

- Pertahankan identitas visual Cyber Blitz: header, footer, warna, logo, kontak, dan desain dasar master Word. Jangan membuat ulang desain tanpa permintaan pengguna.
- Gunakan bahasa Indonesia yang formal, natural, dan mudah dipahami; hindari terjemahan harfiah dan gaya bahasa yang terasa seperti keluaran AI.
- Gunakan Calibri dan hierarki ukuran huruf yang konsisten; utamakan keterbacaan dan tata letak yang tidak padat.
- Susunan setiap isu: judul dan label, ringkasan, perkembangan terkini, kaitan dengan Indonesia, analisis, rincian kerentanan jika relevan, rekomendasi tindakan, penilaian prioritas, sumber rujukan.
- Judul ringkas pada halaman depan menjadi tautan internal ke pembahasan. Sumber berita berupa hyperlink.
- Catatan verifikasi internal pada draf awal dipindahkan ke komentar Word dalam dokumen revisi. Pada generator v1.0 belum ada kolom catatan internal atau fitur komentar khusus; jangan memasukkan catatan internal dalam konten publik.
- TLP:CLEAR merupakan label dalam master yang ada, bukan hasil klasifikasi otomatis generator. Pastikan kesesuaian TLP dan hapus catatan internal sebelum distribusi publik.
- Pisahkan fakta, klaim, dugaan, dan penilaian analis. Jangan menyatakan klaim sebagai fakta terkonfirmasi. Validasi generator tidak memverifikasi kebenaran informasi atau isi URL.

### 3.1 Istilah yang dipakai

| Istilah lama | Istilah yang digunakan |
|---|---|
| Top Highlight | Sorotan Utama |
| TL;DR | Ringkasan |
| Poin Utama | Perkembangan Terkini |
| Penilaian | Analisis |
| Relevansi untuk Indonesia | Kaitan dengan Indonesia |
| Atensi | Sorotan Media |
| Eksposur Indonesia | Paparan di Indonesia |
| Patch | Versi Perbaikan |
| Skor Prioritas | Penilaian Prioritas |

### 3.2 Arahan tindakan

| Nilai input yang sah | Makna |
|---|---|
| `TANGANI SEGERA` | Memerlukan tindakan segera; warna merah. |
| `TINDAK LANJUT` | Memerlukan pemeriksaan atau perbaikan terencana; warna oranye. |
| `PANTAU` | Ikuti perkembangan dan pastikan kontrol rutin berjalan; warna biru. |

Arahan tindakan merupakan keputusan analis, tidak diturunkan otomatis dari tingkat prioritas.

### 3.3 Penilaian prioritas

Lima aspek diberi skor masing-masing 1–3: Dampak, Eksploitasi, Kaitan Indonesia, Sorotan media, dan Kebaruan. Total dihitung otomatis (5–15).

| Total | Label prioritas | Warna |
|---|---|---|
| 13–15 | SANGAT TINGGI | Merah |
| 10–12 | TINGGI | Oranye |
| 5–9 | SEDANG | Hijau |

Gunakan rubrik penilaian pada `engine/prompt_ai.md`, `Panduan.md`, dan master Word sebagai acuan. Isu diurutkan dari skor tertinggi; jika sama, urutan input dipertahankan. Maksimal tiga isu masuk Sorotan Utama (atau seluruh isu apabila kurang dari tiga).

## 4. Artefak yang telah dihasilkan

| Nama berkas | Fungsi |
|---|---|
| `CB_2026-11-30_Cyber-Blitz_DRAF.docx` | Dokumen awal dari pengguna. |
| `CB_2026-11-30_Cyber-Blitz_REVISI.docx` | Revisi editorial dan tipografi; referensi desain. |
| `Cyber_Blitz_Markdown_to_DOCX.zip` | Paket generator CLI v1.0. |
| `Panduan_Generate_Cyber_Blitz.md` | Panduan generate dalam Markdown. |
| `Panduan_Generate_Cyber_Blitz.docx` | Panduan generate dalam Word. |
| **`Cyber_Blitz_Web_Generator.zip`** | **Source code terakhir untuk kelanjutan pengembangan aplikasi web.** |
| `Progress_Proyek_Cyber_Blitz.md` | Catatan progres dan konteks proyek ini. |

Simpan ZIP aplikasi web bersama dokumen ini. Nama file di atas merupakan referensi artefak, bukan tautan permanen. Jika melanjutkan di percakapan baru, unggah kembali minimal ZIP aplikasi web dan catatan progres ini.

## 5. Arsitektur dan struktur source code saat ini

Teknologi: Python 3.10+ (rekomendasi), `python-docx==1.2.0`, `http.server.ThreadingHTTPServer` dan `BaseHTTPRequestHandler` dari pustaka standar Python, HTML, CSS, dan JavaScript murni. Tidak menggunakan Flask, FastAPI, React, Next.js, Node.js runtime, atau database. Node hanya dipakai untuk pemeriksaan sintaks JavaScript selama pengujian.

```text
cyber-blitz-web/
├── app.py                    # Server lokal dan HTTP API
├── requirements.txt          # python-docx==1.2.0
├── start-windows.bat         # Peluncur Windows
├── README.md                 # Panduan aplikasi
├── Panduan.md                # Panduan format dan konversi
├── test_web.py               # Pengujian API
├── static/
│   ├── index.html
│   ├── style.css
│   └── app.js
└── engine/
    ├── generate.py           # Parser, validasi, rendering DOCX
    ├── template.docx         # Master desain
    ├── template.md           # Kontrak Markdown
    ├── contoh.md             # Contoh input yang valid
    ├── prompt_ai.md          # Instruksi penyusunan konten AI
    ├── README.md
    ├── requirements.txt
    └── test_generate.py
```

Generator memakai `python-docx`. Hingga v1.6 pemetaan berdasarkan 33 elemen body tetap. Sejak v1.7, resolusi berdasarkan penanda dan validasi bentuk tabel; section break halaman depan dan dekorasi statis dipertahankan. Lihat `engine/PANDUAN_TEMPLATE.md`.

Fungsi utama:

- `parse_markdown(text)` → `(meta, issues)` yang sudah divalidasi dan diurutkan.
- `priority(total)` → pasangan label prioritas dan warna.
- `generate_docx(markdown, output, template=...)` → menulis DOCX ke path atau stream. Secara default memakai master di direktori engine.

## 6. Kontrak input Markdown v1.0

Format berikut merupakan kontrak parser, bukan Markdown bebas. Nama metadata, heading, dan nilai enum harus dipertahankan. Contoh berikut bersifat ilustratif; URL dan isi wajib diganti dengan sumber dan temuan yang benar sebelum publikasi.

```markdown
# Cyber Blitz
- Edisi: XXX
- Tanggal: 2026-11-30

## Judul lengkap isu
- Judul singkat: Judul singkat isu
- Arahan: TINDAK LANJUT
- Cakupan: INDONESIA
- Sorotan: Ringkasan singkat dan tindakan utama.
- Dampak: 2
- Eksploitasi: 2
- Kaitan Indonesia: 3
- Sorotan media: 2
- Kebaruan: 3

### Ringkasan
Jelaskan peristiwa dan status konfirmasi.

### Perkembangan terkini
- Fakta pertama beserta sumber dan waktu.
- Fakta kedua.

### Kaitan dengan Indonesia
Jelaskan kaitan atau potensi dampak pada Indonesia.

### Analisis
Jelaskan penilaian dan ketidakpastian.

### Rekomendasi tindakan
- Lakukan pemeriksaan sesuai kewenangan.

### Sumber rujukan
- [Nama sumber – Judul (tanggal)](https://example.com)
```

Untuk isu kerentanan, sisipkan bagian opsional ini sebelum rekomendasi:

```markdown
### Rincian kerentanan
- CVE: Belum tersedia
- CVSS: Belum tersedia
- CISA KEV: Belum diverifikasi
- EPSS: Belum tersedia
- Status eksploitasi: Belum diketahui
- Versi perbaikan: Mengacu pada advisori vendor
- Paparan di Indonesia: Belum tersedia
```

Ketentuan parser yang sudah diimplementasikan:

| Elemen | Aturan |
|---|---|
| Judul utama | `# Cyber Blitz` |
| Edisi | Maksimal 20 karakter |
| Tanggal | `YYYY-MM-DD`, tanggal kalender valid |
| Jumlah isu | 1–6 per edisi |
| Judul lengkap | Maksimal 180 karakter |
| Judul singkat | Maksimal 85 karakter |
| Sorotan | Maksimal 150 karakter |
| Arahan | Salah satu dari tiga nilai pada bagian 3.2 |
| Cakupan | `INDONESIA`, `ASIA`, atau `GLOBAL` |
| Lima skor | Bilangan bulat 1, 2, atau 3 |
| Bagian pembahasan | Wajib lengkap kecuali Rincian kerentanan; jika bagian opsional dipakai, seluruh tujuh kolomnya wajib diisi |
| Perkembangan dan rekomendasi | Daftar `- `, minimal satu butir |
| Ringkasan, kaitan Indonesia, analisis | Paragraf biasa, tidak kosong |
| Sumber rujukan | Minimal satu tautan Markdown dengan URL HTTP/HTTPS |
| Pemformatan inline | Bold, italic, dan inline code terbatas |
| Placeholder | `{{...}}` harus diganti seluruhnya |

Gandakan blok `## Judul lengkap isu` untuk isu berikutnya, tanpa mengulang metadata edisi. Jangan menempelkan pagar kode Markdown terluar ke editor. Gunakan `engine/template.md` sebagai sumber format resmi.

## 7. Fitur aplikasi web yang sudah tersedia

- Editor Markdown, impor berkas `.md`, simpan Markdown, muat template kosong, dan contoh edisi.
- Salin instruksi AI beserta template.
- Validasi format dan tampilan pesan kesalahan.
- Dashboard metadata edisi, jumlah isu, tingkat prioritas, dan status validasi.
- Pratinjau Ringkasan, Pembahasan, dan Panduan.
- Ekspor DOCX menggunakan engine asli; nama file dibentuk dari tanggal dan edisi.
- Penyimpanan draf opsional menggunakan `localStorage` pada browser; tidak ada penyimpanan draf otomatis di disk server.
- Tidak perlu internet saat digunakan setelah dependensi dipasang; tidak ada koneksi langsung ke API AI atau sumber berita.

Pratinjau web merupakan representasi isi, bukan render Word yang identik. Jumlah halaman DOCX bersifat dinamis; setiap isu dimulai pada halaman baru.

## 8. Menjalankan aplikasi

Ekstrak `Cyber_Blitz_Web_Generator.zip`, lalu buka terminal pada folder `cyber-blitz-web`.

### Windows (PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Alternatif: klik dua kali `start-windows.bat`.

### Linux/macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Buka `http://127.0.0.1:8000`. Jika port digunakan proses lain, jalankan `python app.py --port 8080` menggunakan Python di virtual environment. Hentikan dengan Ctrl+C.

Alur operasional: muat template/contoh → isi atau tempel Markdown dari AI → Periksa format → tinjau pratinjau → Unduh DOCX → periksa hasil Word dan sumber sebelum publikasi.

## 9. API dan integrasi aplikasi

| Metode | Endpoint | Fungsi |
|---|---|---|
| GET | `/` | Antarmuka web |
| GET | `/api/template` | Template Markdown |
| GET | `/api/example` | Contoh edisi |
| GET | `/api/prompt` | Instruksi AI |
| GET | `/api/guide` | Panduan penggunaan |
| POST | `/api/validate` | Validasi dan hasil pengolahan metadata/isu |
| POST | `/api/generate` | Ekspor DOCX sebagai respons biner |

POST menerima `Content-Type: application/json` dengan body `{"markdown":"# Cyber Blitz\n..."}`. Batas body 512 KB. Respons validasi 200 memuat `edition`, `date` (ISO), `issues` (terurut, dengan skor dan prioritas). Format invalid menghasilkan 400 dengan `error`. Respons generate memakai MIME DOCX dan `Content-Disposition: attachment`. Lihat `app.py` untuk detail kode status lainnya.

Integrasi tanpa HTTP:

```python
from pathlib import Path
from engine.generate import generate_docx

markdown = Path('edisi.md').read_text(encoding='utf-8')
generate_docx(markdown, 'Cyber-Blitz.docx')
```

CLI generator mandiri dari folder `engine`:

```bash
python generate.py edisi.md --validate
python generate.py edisi.md -o Cyber-Blitz.docx
```

## 10. Status pengujian dan kendala

Pengujian dijalankan kembali saat menyusun handover pada 30 November 2026:

| Pemeriksaan | Hasil |
|---|---|
| `python -m unittest test_web.py` | 5 tes lulus |
| `cd engine` lalu `python -m unittest test_generate.py` | 4 tes lulus |
| `node --check static/app.js` | Lulus pemeriksaan sintaks |
| Konversi DOCX | Berfungsi, diuji melalui unit test dan API |
| Jumlah isu 1, 2, 3, 6 | Telah diuji pada pengembangan generator sebelumnya |
| Pemeriksaan visual hasil generator | Telah dilakukan pada contoh saat pengembangan template sebelumnya |
| Pengujian browser end-to-end dan visual aplikasi | **Belum terverifikasi** karena kendala lingkungan browser pada pengembangan sebelumnya |
| Verifikasi fakta pemberitaan | Di luar cakupan generator; menjadi tugas analis |

Belum ada bukti aplikasi telah dipasang atau dijalankan pada komputer pengguna, deployment produksi, atau repositori Git yang ditetapkan.

## 11. Keamanan dan batas penggunaan

Server v1.0 hanya mendengarkan `127.0.0.1`. API membatasi ukuran permintaan, menerima JSON, melakukan pemeriksaan Origin apabila header tersedia, memakai header keamanan browser (termasuk CSP), dan tidak mencatat isi Markdown. Ini bukan jaminan keamanan produksi.

- Tidak ada autentikasi, RBAC, audit log, manajemen pengguna, penyimpanan edisi terpusat, atau persetujuan publikasi berjenjang.
- Jangan membuka akses aplikasi ke internet atau jaringan bersama sebelum kontrol keamanan ditambahkan dan diuji.
- Jangan aktifkan simpan draf pada perangkat bersama atau jika kebijakan instansi melarangnya; draf tersimpan pada localStorage apabila diaktifkan.
- Hindari mengirim informasi internal/sensitif ke layanan AI yang belum disetujui instansi.
- Dokumen output wajib ditinjau sebelum dibagikan. Periksa klasifikasi, kebenaran sumber, validitas klaim, skor, dan tata letak.

## 12. Usulan tahap pengembangan selanjutnya (belum disepakati)

| Tahap | Pekerjaan usulan | Kriteria selesai |
|---|---|---|
| P0 | Jalankan MVP di Windows pengguna dan uji browser | Editor, impor/simpan, validasi, navigasi, pratinjau, dan download berfungsi dalam browser nyata. |
| P0 | Uji beberapa edisi nyata dan kasus batas | Isi panjang, 1–6 isu, skor seri, karakter Indonesia, tautan, tabel opsional, dan pagination tidak bermasalah. |
| P1 | Perbaiki UX berdasarkan hasil uji | Pesan error menunjuk isu/kolom, tata letak responsif, dan alur pengisian mudah digunakan. |
| P1 | Pisahkan desain master dan pemetaan elemen secara lebih robust | Perubahan master terkontrol dan tervalidasi; tidak bergantung pada indeks tanpa pemeriksaan. |
| P2 | Riwayat edisi, draf, dan alur review | Hanya jika kebutuhan penggunaan tim disepakati. |
| P2 | Integrasi AI melalui layanan yang disetujui | Penyusunan Markdown dengan validasi dan tinjauan manusia; kebijakan data dipenuhi. |
| P2 | Deployment internal multiuser | Autentikasi, RBAC, audit log, pengelolaan data, hardening, dan pengujian keamanan. |
| Opsional | Pratinjau dokumen Word/PDF aktual | Evaluasi LibreOffice atau mekanisme render lain; bukan fitur yang sudah tersedia. |

Usulan di atas bukan keputusan implementasi. Jangan menambahkan framework, database, atau layanan eksternal tanpa kebutuhan yang jelas. Nama proyek `EKARATRA` juga masih kandidat, bukan perubahan branding yang sudah disetujui.

## 13. Prompt untuk melanjutkan di percakapan baru

Salin prompt berikut dan lampirkan file ini serta ZIP source code terakhir:

> Lanjutkan pengembangan Cyber Blitz Web Generator berdasarkan `Progress_Proyek_Cyber_Blitz.md` dan `Cyber_Blitz_Web_Generator.zip` yang saya lampirkan. Pelajari source code aktual terlebih dahulu. Pertahankan desain master DOCX, format Markdown, istilah bahasa Indonesia, aturan prioritas, dan fitur yang sudah berjalan. Jangan membangun ulang aplikasi dari nol atau mengganti stack tanpa persetujuan saya. Jalankan pengujian baseline sebelum perubahan, fokus pada pekerjaan yang saya minta berikutnya, lalu laporkan file yang berubah, hasil pengujian, kendala, dan perbarui catatan progres. Jangan menganggap fitur usulan sebagai fitur yang telah selesai.

## 14. Ketentuan pencatatan progres selanjutnya

Setiap tahap pengembangan berikutnya sebaiknya memperbarui file ini dengan tanggal, versi, tujuan perubahan, keputusan pengguna, perubahan file, hasil tes, masalah yang belum selesai, dan langkah berikutnya. Bedakan pekerjaan yang telah diuji dari pekerjaan yang baru direncanakan.


## 15. Pembaruan v1.1 — 30 November 2026

Permintaan pengguna: hasil template/ekspor Word dibuat sebagus pratinjau konten web; gunakan uv untuk workflow Python lokal.

Perubahan aktual:
- `engine/template.docx`: gaya isi diselaraskan dengan CSS pratinjau (palet navy/biru, aksen emas, tabel bergaris horizontal, ringkasan biru lembut, panduan membaca). Struktur 33 elemen body dipertahankan. Seluruh sembilan bagian header/footer/media identik secara byte dengan master awal.
- `engine/design.py`: token desain dan fungsi format Word terpisah; tidak ada dependensi tambahan.
- `engine/generate.py`: kartu sorotan satu baris, badge lembut dan cakupan pada pembahasan, kotak ringkasan dengan aksen kiri, total skor berwarna semantik, pemeriksaan tipe elemen tabel master. Parser, urutan isu, rubrik, tautan internal/eksternal, dan kontrak Markdown tidak diubah.
- `engine/test_generate.py`: dua pengujian tambahan untuk desain, tautan, cakupan, batas panjang judul/sorotan dan skor seri.
- `README.md`, `engine/README.md`, `Panduan.md`, `static/index.html`: dokumentasi versi dan cara menjalankan dengan uv. Pratinjau web tidak didesain ulang.

Hasil pengujian: baseline 9 tes lulus; setelah perubahan, 5 tes API dan 6 tes generator lulus melalui `uv run`, pemeriksaan sintaks JS lulus. Contoh tiga isu dirender melalui LibreOffice dan kelima halaman diperiksa. Iterasi pertama menghasilkan satu halaman limpahan; penyesuaian jarak dan padding mengembalikan contoh ke lima halaman. Pengujian struktur 1, 2, 3, 6 isu lulus; pengujian visual semua kombinasi tersebut belum dilakukan. Chromium memblokir navigasi localhost dengan ERR_BLOCKED_BY_ADMINISTRATOR, sehingga browser E2E belum terverifikasi. Word desktop pengguna belum diuji; elemen Word menggunakan sudut persegi, bukan badge CSS melengkung, dan pagination bergantung konten. Contoh tetap ilustratif.

Menjalankan dari root: `uv venv` (lewati jika sudah ada), `uv pip install -r requirements.txt`, `uv run python app.py`. Tes: `uv run python -m unittest test_web.py` dan `uv run python -m unittest discover -s engine -p test_generate.py`.

Artefak terbaru: `Cyber_Blitz_Web_Generator_v1.1.zip`, `Cyber_Blitz_Contoh_v1.1.docx`, `Progress_Proyek_Cyber_Blitz_v1.1.md`. Bagian 1–14 di atas adalah catatan historis v1.0; pembaruan pada bagian ini berlaku jika ada perbedaan.


## 16. Pembaruan v1.2 — 30 November 2026

Permintaan pengguna: gunakan kembali gaya tabel versi lama karena lebih mudah dibaca.

- `engine/template.docx`: lima prototipe tabel data dikembalikan dari master v1.0 (Daftar Isu, Rincian Kerentanan, Penilaian Prioritas, Arahan Tindakan, dan Rubrik Penilaian). Garis horizontal/vertikal, warna header, kolom label dan total mengikuti versi lama. Padding vertikal tabel kerentanan dan skor sedikit dikurangi agar contoh tidak melimpah ke halaman tambahan; header tabel panjang tetap dapat berulang. Struktur 33 elemen master dipertahankan.
- `engine/generate.py`: label solid hanya pada tabel daftar isu; skor dan tipografi tabel kembali ke gaya v1.0. Kartu Sorotan Utama, ringkasan, label pembahasan, dan judul v1.1 dipertahankan.
- `engine/design.py`: fungsi styling tidak lagi menimpa lima tabel data.
- `engine/test_generate.py`: regresi gaya tabel lama dan kartu baru.
- `README.md`, `engine/README.md`, `Panduan.md`, `static/index.html`: versi 1.2. Pratinjau web, parser, API, aturan skor, dan dependensi tetap.

Pengujian: baseline v1.1 11 tes lulus. Setelah perubahan 5 tes API dan 7 tes generator lulus dengan uv. Contoh tiga isu dirender ulang menggunakan LibreOffice; lima halaman diperiksa. Word desktop dan browser E2E belum diuji.

Artefak terbaru: `Cyber_Blitz_Web_Generator_v1.2.zip`, `Cyber_Blitz_Contoh_v1.2.docx`, `Progress_Proyek_Cyber_Blitz_v1.2.md`.


## 17. Pembaruan v1.3 — 1 Desember 2026

Permintaan pengguna: menu baru memilih isu dari feed yang dapat dikustomisasi; salin instruksi AI dengan isu terpilih; riwayat pemilihan persisten untuk mengurangi redundansi; prompt default tetap tersedia. Delapan URL feed awal persis mengikuti daftar pengguna.

Implementasi:
- `feeds.py`: parser RSS 2.0/RDF dan Atom, normalisasi URL, cache, daftar feed kustom, refresh paralel, SQLite dengan riwayat waktu pertama/terakhir dan hitungan pemilihan, pencatatan transaksi dan token idempotensi. Database `data/feeds.sqlite3` otomatis dibuat, tidak dikemas; `--data-dir` memungkinkan direktori stabil saat upgrade. Seed hanya sekali, sehingga penghapusan/nonaktif feed dipertahankan saat restart.
- `app.py`: API GET state dan POST save/delete/refresh/record; validasi Host loopback ditambahkan, Origin/JSON/body limit dipertahankan. API lama dan generator tetap.
- `static/index.html`, `static/style.css`, `static/feeds.js`: menu baru, ringkasan, pencarian dan filter, daftar berpaginasi, pilihan maksimal 6, konfigurasi feed, prompt gabungan, penanda pernah dipilih, konfirmasi penggunaan ulang, metadata edisi/tanggal opsional. Prompt standar di editor tidak berubah.
- `requirements.txt`: tambahan `defusedxml==0.7.1` untuk menolak DTD/entity eksternal; SQLite bawaan Python. Tidak ada framework atau server database baru. URL publik saja, DNS/IP pinning dan validasi ulang redirect, verifikasi TLS, batas respons 2 MB dan timeout koneksi/baca.
- `test_feeds.py`: 14 tes parser, SSRF/XXE dasar, dedup, CRUD, transaksi, idempotensi, persistensi, cache dan API. `browser_e2e.py`: tes browser opsional dengan fixture; tidak menjadi dependensi runtime.
- `.gitignore`, `README.md`, `Panduan.md`: dokumentasi dan pengecualian data lokal. Engine/master Word v1.2 dipertahankan byte-for-byte.

Keputusan implementasi: pencatatan terjadi setelah penyalinan clipboard berhasil, bukan sekadar centang. Default filter Belum dipilih; artikel lama tetap bisa digunakan untuk perkembangan baru. Riwayat tetap ada jika sumber dihapus/nonaktif. Deduplikasi berbasis URL normalisasi, bukan kesamaan topik atau semantik. Cache/riwayat tidak dipangkas otomatis. Refresh manual; internet diperlukan untuk feed, bukan generator. Pilihan sementara hanya selama halaman aktif. Judul/URL/tanggal feed bukan fakta terverifikasi; tidak ada scraping artikel atau pemanggilan AI.

Hasil pengujian: baseline v1.2 5 API + 7 generator lulus. v1.3 5 API lama + 14 feed/parser/API + 7 generator = 26 lulus melalui uv; sintaks JavaScript lulus. Percobaan refresh langsung kedelapan feed gagal karena DNS di lingkungan uji, tidak membuktikan sumber bermasalah. Chromium berhasil diluncurkan tetapi navigasi localhost diblokir ERR_BLOCKED_BY_ADMINISTRATOR; browser E2E belum terverifikasi. Tes browser disertakan untuk komputer lokal. Belum diuji di Windows pengguna; bukan deployment produksi.

Langkah berikut: pasang dependensi melalui uv, jalankan aplikasi, uji Perbarui feed dan clipboard pada browser lokal, cek riwayat setelah restart. Cadangkan folder data saat upgrade.

Artefak terbaru: `Cyber_Blitz_Web_Generator_v1.3.zip`, `Progress_Proyek_Cyber_Blitz_v1.3.md`.


## 18. Pembaruan v1.4 — 1 Desember 2026

Permintaan pengguna: tambahkan README dan changelog, serta kemampuan menghadapi feed yang gagal akibat Cloudflare.

- README root diperbarui dengan instruksi uv, upgrade dan migrasi, penjelasan opsi pemulihan, API, keamanan, pengujian; CHANGELOG.md baru mencatat v1.0–v1.4.
- feeds.py mengenali header cf-mitigated: challenge, membedakan status HTTP Cloudflare yang belum terkonfirmasi, menolak HTML, dan mengenali 429 tanpa fallback otomatis. Setiap sumber bisa memiliki satu URL alternatif resmi yang ditetapkan pengguna. Kegagalan utama dan metode sukses terakhir dicatat.
- Migrasi SQLite aditif (fallback_url, last_method, primary_error); konfigurasi, cache, artikel dan riwayat dipertahankan. Tidak ada reseed. API impor XML lokal memakai Base64, maksimal 2 MB decoded, 3 MB JSON; parsing aman dan deduplikasi yang sama. Impor manual memperbarui cache, bukan riwayat pemilihan.
- Kelola feed memiliki kolom URL alternatif, tombol Buka feed dan Impor XML, status metode sukses, pesan kegagalan utama, ringkasan fallback. Browser digunakan oleh pengguna untuk menjalani verifikasi normal; aplikasi tidak memecahkan challenge/CAPTCHA otomatis atau menyalin cookie. Tidak menonaktifkan TLS dan tidak menyamarkan fingerprint. Tidak ada alternatif resmi yang ditebak untuk delapan feed default.
- Dependensi dan engine Word v1.2 tidak berubah. Pengujian regresi baru: test_feed_recovery.py (12 tes). Browser E2E ditambah skenario konfigurasi alternatif dan impor lokal.

Hasil pengujian: baseline 26 tes lulus; v1.4 31 tes API/feed/pemulihan + 7 generator = 38 lulus via uv; JavaScript syntax check lulus. Browser E2E tidak dapat berjalan karena Chromium memblokir localhost (ERR_BLOCKED_BY_ADMINISTRATOR). Challenge/fallback diuji dengan respons HTTP simulasi, bukan akses nyata ke feed penerbit. Tidak menjamin bypass semua Cloudflare. Uji feed pada komputer pengguna dan periksa URL alternatif yang benar jika dibutuhkan. Cadangkan data/ sebelum upgrade.

Artefak terbaru: `Cyber_Blitz_Web_Generator_v1.4.zip`, `Progress_Proyek_Cyber_Blitz_v1.4.md`. README.md dan CHANGELOG.md ada dalam ZIP.


## 19. Pembaruan v1.5 — 1 Desember 2026

Permintaan pengguna: gunakan User-Agent Chrome/159 Windows yang diberikan, perbaiki feed yang dapat dibuka manual namun gagal melalui generator, dan otomatisasikan pengambilan sebisa mungkin.

- `feeds.py`: header User-Agent identik dengan permintaan pengguna untuk semua sumber, gzip terbatas, validasi RSS/Atom aman jika MIME keliru, retry sekali untuk gateway sementara non-Cloudflare, penghormatan Retry-After, diagnostik TLS. Alur satu klik Perbarui feed dan fallback resmi tetap. Tidak menyalin cookie atau mengotomatisasi challenge. Tidak ada dependensi atau migrasi tambahan.
- `test_feed_http.py`: 12 tes tambahan (header, redirect, gzip, ukuran, MIME, retry, rate limit, challenge, TLS). `test_feed_recovery.py`: fixture HTML disesuaikan. Baseline 38 dan total 50 tes lulus melalui uv.
- README, CHANGELOG, Panduan, label versi dan handover diperbarui. Engine Word v1.2 dan data persisten tidak diubah.

Keterbatasan: percobaan akses langsung kedelapan feed gagal karena DNS lingkungan uji. Pengujian transport dengan fixture tidak membuktikan keberhasilan terhadap Cloudflare nyata. Browser E2E tidak diuji ulang; aplikasi bukan browser dan User-Agent tidak menjamin semua feed dapat diakses. Uji lokal dengan Perbarui feed dan lihat pesan per sumber.

Artefak: `Cyber_Blitz_Web_Generator_v1.5.zip`, `Progress_Proyek_Cyber_Blitz_v1.5.md`.

## 20. Pembaruan v1.6 — 1 Desember 2026

- Tujuan: mengadaptasi pola pengambilan RSS dari repositori pengguna `renalthapb/cyber-blitz-tools`, branch `master`, `src/app/api/feeds/route.ts` (blob `1560d93d1be2cc4a096f553a35f50de3fa1cf8c1`), bukan mengganti stack Python.
- Sumber referensi memakai `rss-parser` dengan timeout 10 detik, loop berurutan, cache memori 5 menit dan filter tanggal; `catch { continue; }` menyembunyikan kegagalan tiap feed. Daftar awal sama persis. Tidak terlihat mekanisme bypass Cloudflare khusus pada route feed.
- `feeds.py`: pengambilan berurutan, timeout socket 10 detik dan anggaran nominal 30 detik per URL, urutan DNS sistem, diagnostik spesifik, parsing xml:base dan alternatif tanggal. Tidak menyalin filter lima hari atau cache memori karena fungsi riwayat persisten dan refresh eksplisit tetap dipertahankan.
- `diagnose_feeds.py` dan `test_feed_compat.py`: baru. Diagnostik read-only menggunakan sumber aktif dari database; bila belum ada database, gunakan feed awal. `--source` dan `--data-dir` tersedia.
- UI: versi dan pesan proses berurutan diperbarui. README, Panduan, CHANGELOG dan handover diperbarui. Engine DOCX, prompt, struktur database, dependensi, konfigurasi feed dan riwayat tidak berubah.
- Tes uv: baseline 50 lulus; 7 tambahan lulus; total 57. Sintaks JavaScript lulus. Diagnostik langsung 0/8 karena resolusi DNS kode -3. Tidak ada kesimpulan mengenai status akses penerbit nyata. Browser E2E belum diuji ulang. Uji lokal pada jaringan pengguna diperlukan; pengambilan berurutan dapat lebih lambat saat banyak sumber gagal.
- Artefak: `Cyber_Blitz_Web_Generator_v1.6.zip`, `Progress_Proyek_Cyber_Blitz_v1.6.md`.

## 21. Pembaruan v1.7 — 1 Desember 2026

- Penyebab error: master pengguna memiliki 34 elemen body karena section break tambahan, bukan 33. Dua section memberi margin/header berbeda untuk halaman depan dan pembahasan.
- Master `engine/template.docx` adalah file pengguna tanpa perubahan byte. Master lama disimpan sebagai `engine/template_legacy.docx`.
- Pemetaan berdasarkan 25 peran penanda yang sudah ada, bukan indeks absolut; penanda dan urutan serta bentuk tabel dinamis tetap wajib. Section break di dalam blok isu yang berulang ditolak. Desain dinamis generator sebelumnya tetap.
- Perubahan `engine/generate.py`, `engine/template_schema.py`, tes dan dokumentasi. Tidak ada perubahan feed, API, database, kontrak Markdown, atau dependensi.
- Baseline 57/57, regresi 66/66, sintaks JS lulus. Contoh tiga isu lima halaman dirender dan diperiksa dengan LibreOffice; 10/10 media master baru identik. Word desktop dan browser E2E belum diuji ulang. Gambar blok tanda tangan disalin dari master, bukan penandatanganan kriptografis.
- Artefak: `Cyber_Blitz_Web_Generator_v1.7.zip`, `Cyber_Blitz_Contoh_v1.7.docx`, `Progress_Proyek_Cyber_Blitz_v1.7.md`.


## 22. Pembaruan v1.8 — 1 Desember 2026

Permintaan pengguna: ubah server agar dapat bind ke `0.0.0.0` dan port `9000`; tanyakan apakah error RSS dapat ditangani dengan modul Python `rss-parser`.

Implementasi:
- `app.py`: default host `0.0.0.0`, port `9000`; CLI `--host`, `--port`, `--allowed-hosts`; dukungan environment `CB_ALLOWED_HOSTS`.
- Validasi Host menerima IP literal dan localhost. Hostname DNS hanya diterima bila tercantum pada allowlist, sehingga reverse proxy/domain harus dikonfigurasi eksplisit. Port IP harus sesuai dengan port server (atau tidak dicantumkan); hostname allowlist menerima Host header proxy.
- `start-windows.bat`, label versi UI, README dan Panduan diperbarui. README menjelaskan akses lokal/LAN, konfigurasi domain, firewall, serta peringatan bahwa aplikasi belum memiliki autentikasi/RBAC/audit log.
- Empat tes baru: default host/port, akses IP LAN, penolakan domain tak diizinkan, penerimaan domain allowlist, dan penolakan port IP salah (empat tes baru; test case allowlist termasuk satu test method).
- Tidak ada perubahan feed transport, parser XML, SQLite, template Word, kontrak Markdown, atau dependensi.

Penjelasan parser: `rss-parser` adalah paket npm JavaScript pada proyek referensi, bukan modul Python. Alternatif Python yang umum adalah `feedparser`. Parser memproses bytes RSS/Atom yang sudah diterima dan dapat membantu variasi/malformed feed; tidak menyelesaikan DNS, TLS, timeout, HTTP 403/429, atau Cloudflare Challenge. Generator tetap memakai `defusedxml` karena aman dan saat ini error feed perlu dibedakan dari lapisan transport. Evaluasi `feedparser` dapat dilakukan terpisah jika diagnostik menunjukkan error parsing/XML.

Hasil pengujian: baseline v1.7 66 tes lulus (50 web/feed + 16 engine). Setelah perubahan, 54 tes web/feed dan 16 tes engine lulus, total 70. `node --check static/app.js` dan `node --check static/feeds.js` lulus. Pengujian server dilakukan dengan test HTTP lokal; deployment pada jaringan pengguna dan reverse proxy belum diverifikasi.

Catatan keamanan: bind `0.0.0.0` menerima koneksi pada semua interface. Jangan mengekspos langsung ke internet. Gunakan firewall, jaringan tepercaya, dan reverse proxy TLS/autentikasi untuk hosting publik.

Artefak: `Cyber_Blitz_Web_Generator_v1.8.zip`, `Progress_Proyek_Cyber_Blitz_v1.8.md`.


## 23. Pembaruan v1.9 — 1 Desember 2026

Permintaan pengguna: terapkan rencana penggunaan Python `rss-parser` bersama `requests`, pertahankan keamanan pengambilan feed, dan tetapkan hosting default `0.0.0.0:9000`.

### Implementasi
- `requirements.txt`: `requests==2.32.5`, `urllib3>=2.2,<3`, `rss-parser==4.4.1`; `defusedxml` dihapus dari jalur feed. `python-docx==1.2.0` tetap. `rss-parser` diimpor sebagai `rss_parser` dan fungsi `parse(data)` menerima bytes.
- `feeds.py`: `requests.Session` menjadi HTTP client. `PinnedRequestsAdapter` menghubungkan ke IP publik yang sudah divalidasi sambil mempertahankan hostname asli untuk Host header, TLS SNI, dan verifikasi sertifikat. Proxy environment dinonaktifkan; redirect divalidasi ulang; gzip diproses oleh `requests.iter_content`; batas 2 MB setelah dekompresi dan timeout tetap.
- Parser menormalkan RSS 2.0/0.9x (`channel.items`), Atom 1.0 (`feed.entries`), dan RDF (`root.items`), termasuk Tag/content/attributes, tautan Atom alternate, tanggal RSS/Atom/RDF, `xml:base`, serta URL canonical. XML bytes diberikan langsung tanpa decode manual. DTD/entity eksternal ditolak oleh `rss-parser`.
- `app.py`: default host `0.0.0.0`, port `9000` dipertahankan; `start-windows.bat` sekarang menggunakan uv dan menjalankan `.venv\Scripts\python.exe app.py --host 0.0.0.0 --port 9000`. README/Panduan/CHANGELOG/UI diperbarui.
- `test_feed_http.py` menggunakan HTTP server lokal nyata, menguji User-Agent/Host, gzip, redirect, private redirect, retry, 429, Cloudflare challenge, proxy environment, dan diagnostik TLS/DNS. `test_rss_parser_contract.py` menjalankan empat tes terhadap package `rss-parser` asli jika terpasang.

### Lisensi dan batas pengujian
- `rss-parser==4.4.1` berlisensi GPL-3.0; README dan CHANGELOG menandai kebutuhan meninjau kewajiban lisensi sebelum redistribusi. `requests` Apache-2.0.
- Lingkungan pengembangan tidak dapat mengunduh package PyPI karena kegagalan resolusi DNS. Karena itu empat tes parser asli dilewati; adapter parser diuji memakai model fixture yang mengikuti kontrak package. Pada komputer lokal, `uv pip install -r requirements.txt` akan memasang package dan mengaktifkan tes integrasi sebenarnya.
- Tes web/feed: 58 ditemukan, 54 lulus dan 4 dilewati; tes engine DOCX: 16 lulus. Total 70 lulus dan 4 dilewati. `node --check static/app.js`, `node --check static/feeds.js`, dan `compileall` lulus.
- Pengambilan feed eksternal aktual belum diverifikasi karena kendala DNS lingkungan. Hosting dari perangkat LAN/reverse proxy belum diuji; server default sudah diuji melalui argument parser dan HTTP server test. Bind `0.0.0.0` membuka seluruh interface, sehingga firewall/jaringan tepercaya wajib. Aplikasi belum memiliki autentikasi/RBAC/audit log.

### File utama berubah
- `feeds.py`, `requirements.txt`, `start-windows.bat`, `static/index.html`, `test_feeds.py`, `test_feed_http.py`, `test_feed_compat.py`, `test_feed_recovery.py`, `test_rss_fixtures.py`, `test_rss_parser_contract.py`, `README.md`, `Panduan.md`, `CHANGELOG.md`, dan dokumen progres.
- Database SQLite, riwayat pemilihan, konfigurasi feed, API, master Word skema 2, engine DOCX, dan kontrak Markdown dipertahankan. Tidak ada migrasi database.

Artefak: `Cyber_Blitz_Web_Generator_v1.9.zip`, `Progress_Proyek_Cyber_Blitz_v1.9.md`.


## v1.9.1 — Perbaikan clipboard HTTP/LAN (2026-12-01)

Masalah: Clipboard API browser modern (`navigator.clipboard`) memerlukan secure context. Saat aplikasi diakses dari perangkat lain melalui `http://IP-KOMPUTER:9000`, properti ini dapat tidak tersedia. Tombol salin standar sebelumnya juga mengambil prompt/template melalui fetch setelah klik sehingga dapat kehilangan transient user activation sebelum pemanggilan Clipboard API.

Perubahan:
- Menambahkan `static/clipboard.js`, dimuat sebelum `app.js` dan `feeds.js`.
- Penyalinan pertama dilakukan sinkron melalui `document.execCommand('copy')` saat masih dalam event klik; jika gagal, coba Clipboard API.
- Jika kedua jalur gagal, tampilkan dialog salin manual dengan teks terpilih, tombol pilih semua, retry, tutup, dan konfirmasi.
- Instruksi standar dipreload saat halaman dibuka agar tidak ada fetch setelah klik.
- Pemilihan isu hanya dicatat setelah copy otomatis berhasil atau pengguna mengonfirmasi penyalinan manual.
- Menambahkan fallback request ID ketika `crypto.randomUUID()` tidak tersedia di origin non-secure.
- Menambahkan `Permissions-Policy: clipboard-read=(self), clipboard-write=(self)` dan dokumentasi secure context/HTTPS.

Pengujian tambahan: asset clipboard disajikan oleh server; Permissions-Policy dan urutan pemuatan script diperiksa; 3 tes Node memverifikasi jalur execCommand, kegagalan clipboard, dialog manual, dan callback konfirmasi. Skrip browser E2E ditambah untuk memaksa Clipboard API dan `execCommand` gagal, tetapi eksekusi Chromium di lingkungan ini diblokir (`ERR_BLOCKED_BY_ADMINISTRATOR` saat navigasi localhost); browser E2E aktual belum terverifikasi.

Hasil v1.9.1: 60 tes web/feed ditemukan (56 lulus, 4 tes parser nyata dilewati karena package tidak tersedia di lingkungan offline), 16 tes engine DOCX lulus, sehingga 72 lulus dan 4 dilewati. `node --check` untuk `clipboard.js`, `app.js`, dan `feeds.js` lulus; `node test_clipboard.js` lulus 3 tes.


## v1.9.2 — Perbaikan ID riwayat penyalinan (2026-12-01)

### Temuan
- Pengguna melaporkan pesan: instruksi berhasil disalin, tetapi riwayat gagal disimpan dengan error `ID penyalinan tidak valid`.
- Akar masalah berada di `static/feeds.js`: ketika `crypto.randomUUID()` tidak tersedia pada origin HTTP/LAN, fallback menghasilkan string `cb-<timestamp>-...`.
- Backend `FeedStore.record()` di `feeds.py` secara benar memvalidasi `request_id` dengan `uuid.UUID()`. Karena fallback frontend bukan UUID, endpoint menolak pencatatan walaupun clipboard telah berhasil.

### Perbaikan
- Menambahkan `requestId()` ke `static/clipboard.js` dan mengekspornya melalui `window.CBClipboard`.
- Prioritas generator ID: `crypto.randomUUID()`; kemudian UUID v4 dari `crypto.getRandomValues()` dengan bit version 4 dan RFC 4122 variant; terakhir fallback `Math.random()` yang tetap menghasilkan format UUID v4 untuk kompatibilitas browser lama.
- `static/feeds.js` kini menggunakan `window.CBClipboard.requestId()` sehingga semua jalur (clipboard otomatis maupun konfirmasi salin manual) mengirim format yang diterima backend.
- Tidak melonggarkan validasi backend, tidak mengubah format tabel SQLite, tidak mengubah mekanisme idempotensi `selection_requests`, dan tidak mengubah riwayat yang sudah ada.
- Label UI, README, Panduan, dan CHANGELOG diperbarui menjadi v1.9.2.

### Pengujian
- `node test_clipboard.js`: 8 tes lulus, termasuk native randomUUID, getRandomValues, browser tanpa Web Crypto, serta API Web Crypto yang melempar error; semua ID fallback cocok dengan pola UUID v4. Smoke test lintas-runtime memastikan ID yang dihasilkan frontend diterima `FeedStore.record()` dan riwayat tercatat (`selected_count=1`).
- Menjalankan regresi Python web/feed dan engine DOCX, pemeriksaan sintaks JS, serta pemeriksaan bahwa tidak ada lagi fallback `cb-...` di frontend.
- Pengujian browser aktual melalui jaringan LAN masih perlu dilakukan pada komputer pengguna. Setelah v1.9.2, riwayat tetap hanya dicatat setelah copy otomatis berhasil atau pengguna mengonfirmasi copy manual.



## v1.9.3 — Isu tanpa batas maksimal dan keluaran AI Markdown (2026-12-01)

### Perubahan
- Batas maksimal enam isu dihapus dari `FeedStore.record()` (`feeds.py`), pemilihan checkbox dan ringkasan jumlah pilihan (`static/feeds.js`), serta validasi `parse_markdown()` (`engine/generate.py`). Minimum satu isu tetap wajib; ID kosong, duplikat, tipe salah, dan ID artikel yang tidak ditemukan tetap ditolak.
- Generator Word menggunakan loop dinamis yang sudah ada: seluruh isu masuk ke Daftar Isu dan Pembahasan. Sampul mempertahankan maksimal tiga kartu Sorotan Utama, yang mengambil tiga isu dengan skor tertinggi karena parser mengurutkan isu secara stabil berdasarkan skor menurun.
- Instruksi AI (`engine/prompt_ai.md`) dan prompt khusus isu pilihan meminta satu dokumen Markdown lengkap, siap disimpan sebagai `.md`, dimulai dari `# Cyber Blitz`, tanpa pagar kode atau teks penjelasan di luar dokumen.
- Panduan, README, panduan engine, dan CHANGELOG diperbarui. Skema SQLite, template Word skema 2, penilaian, dan batas ukuran HTTP tidak berubah.

### Pengujian
- Baseline v1.9.2: 56 tes web/feed lulus dan 4 tes integrasi parser dilewati karena package tidak tersedia pada lingkungan offline; 16 tes engine lulus.
- Tes regresi baru membuktikan `FeedStore.record()` menerima tujuh ID unik; parser menerima delapan isu dan tetap menolak edisi kosong; generator DOCX memuat delapan isu pada daftar/pembahasan dan mempertahankan tiga kartu sorotan. Kontrak prompt memeriksa instruksi `.md` dan penghapusan batas enam isu.
- Browser E2E diperbarui untuk memilih tujuh isu. Percobaan menjalankan `uv run python browser_e2e.py` gagal sebelum membuka aplikasi karena executable Chromium Playwright tidak terpasang pada lingkungan pengembangan; jalankan pada komputer lokal yang memiliki Chromium Playwright.


Pengujian akhir v1.9.3: 65 tes web/feed/prompt ditemukan (61 lulus, 4 dilewati), 18 tes engine lulus; total 79 lulus dan 4 dilewati. Pemeriksaan sintaks JS dan 8 tes clipboard lulus. Contoh DOCX delapan isu dirender menjadi 10 halaman dan diperiksa secara visual dengan LibreOffice.


## v2.0.0 — Generate Markdown dengan Gemini melalui Puter.js (2026-12-01)

### Tujuan
Menambahkan pembuatan dokumen Markdown otomatis dari isu terpilih menggunakan Gemini melalui Puter.js. Tombol **Generate .md menggunakan Gemini** berada tepat di bawah tombol **Salin instruksi AI + isu pilihan** pada menu Pemilihan Isu.

### Implementasi
- `app.py`: memuat `.env` tanpa menimpa environment proses, memvalidasi `PUTER_MODEL`, menormalisasi alias Gemini ke namespace `google/`, menyediakan `GET /api/ai-config`, serta memperluas CSP untuk SDK/API/auth Puter.
- `.env` dan `.env.example`: model default `PUTER_MODEL=gemini-4-neon`.
- `static/index.html`: memuat Puter.js v2 CDN dan `ai-generator.js` sebelum `feeds.js`; menambahkan tombol, label model, dan catatan akun Puter.
- `static/ai-generator.js`: merangkai prompt dari instruksi, template, dan metadata isu; memanggil `puter.ai.chat()` dengan `stream: true`; menggabungkan stream; menolak respons yang tidak dimulai `# Cyber Blitz` atau tidak memuat heading isu `##`; membersihkan pagar kode terluar; membuat nama berkas dan mengunduh Blob `text/markdown`.
- `static/feeds.js`: memuat konfigurasi model, menghubungkan tombol Gemini, menampilkan status/error, dan mencatat riwayat setelah unduhan dimulai. Jika pencatatan gagal, retry hanya mengulang endpoint riwayat tanpa mengulang Gemini. Alur salin manual/otomatis tetap dipertahankan.
- README, Panduan, CHANGELOG, dan release notes diperbarui. Tidak ada perubahan skema SQLite atau dependensi Python.

### Model dan penggunaan
Default `.env` memakai alias `gemini-4-neon`, yang diteruskan ke Puter sebagai `google/gemini-4-neon`. Pengguna dapat mengubah `PUTER_MODEL` lalu restart server. Puter.js mengautentikasi pengguna saat fitur AI pertama kali dipanggil; penggunaan mengikuti User-Pays dan kuota akun Puter masing-masing. Tidak ada API key di backend.

### Data yang dikirim
Prompt editorial, template Markdown, edisi/tanggal, serta metadata artikel terpilih (judul, sumber, URL, tanggal publikasi, status pernah dipilih) dikirim dari browser ke Puter. Cache feed saat ini tidak menyimpan isi artikel penuh; model tidak boleh mengklaim telah membaca URL jika konten tidak tersedia. Analis tetap wajib memeriksa sumber dan memvalidasi fakta sebelum publikasi.

### Hasil pengujian
- Baseline v1.9.3: 65 tes web/feed/prompt (61 lulus, 4 dilewati) dan 18 tes engine lulus.
- Tes baru: 7 tes server/config/UI contract lulus; 8 tes Node untuk prompt, stream, error, normalisasi Markdown, filename, dan unduhan lulus.
- Hasil akhir v2.0.0: suite web/feed/prompt 73 tes (69 lulus, 4 dilewati); engine DOCX 18 tes lulus; total Python 87 lulus dan 4 dilewati. JavaScript: 8 tes clipboard dan 9 tes AI generator lulus; `node --check` untuk seluruh skrip frontend lulus; `py_compile` untuk app, feed engine, DOCX engine, dan browser E2E lulus.
- Smoke test server pada port 9000: `/api/ai-config` mengembalikan `google/gemini-4-neon`; HTML memuat Puter CDN sebelum helper dan `feeds.js`; `/ai-generator.js` merespons HTTP 200.
- Browser E2E dicoba dengan `/usr/bin/chromium`, tetapi semua navigasi localhost diblokir kebijakan lingkungan (`ERR_BLOCKED_BY_ADMINISTRATOR`). Panggilan Puter/Gemini aktual belum diuji; memerlukan browser berinternet dan akun Puter. Empat tes parser RSS nyata tetap dilewati karena dependensi tidak tersedia pada lingkungan offline.


## v2.0.1 — Perbaikan diagnostik error Puter.js (2026-12-01)

### Temuan
- Pengguna melaporkan pesan `Generate .md gagal: [object Object]`.
- Reproduksi unit test menunjukkan bahwa chunk streaming Puter dengan `message` berupa objek diteruskan ke `new Error(object)`, sehingga JavaScript mengubahnya menjadi `[object Object]`. Penolakan Promise berbentuk objek juga sebelumnya tidak dinormalisasi sebelum ditampilkan.

### Perubahan
- `static/ai-generator.js`: menambahkan `formatError()` untuk mengekstrak pesan, kode, status HTTP, dan detail dari objek Puter yang bersarang; menangani circular reference; tidak menampilkan payload sensitif pada fallback.
- Error chunk streaming dan Promise rejection kini dinormalisasi menjadi `Error` dengan pesan yang dapat dibaca.
- `static/feeds.js`: menampilkan hasil `formatError()` pada notifikasi kegagalan Generate Markdown.
- `test_ai_generator.js`: menambahkan lima regresi untuk objek error bertingkat, objek circular, stream error, Promise rejection, dan payload tanpa pesan yang dikenali.

### Pengujian
- Web/feed/prompt: 73 tes dijalankan; 69 lulus dan 4 dilewati karena package parser nyata tidak tersedia offline.
- Engine DOCX: 18 tes lulus. Total Python: 87 lulus, 4 dilewati.
- JavaScript: 14 tes AI generator dan 8 tes clipboard lulus. Pemeriksaan sintaks `ai-generator.js` dan `feeds.js` lulus.
- Panggilan Gemini aktual belum dapat diuji tanpa browser berinternet dan akun Puter.


## v2.1.0 — Integrasi Google Gemini API (2026-12-01)

### Keputusan dan alur
- Mengganti Puter.js karena autentikasi/eksekusi Puter pada v2.0.0–v2.0.1 tidak berhasil pada lingkungan pengguna. Implementasi mengikuti pola `generateContent` pada `src/app/api/summarize/route.ts` di repositori `renalthapb/cyber-blitz-tools`.
- Browser tetap membangun prompt dari instruksi editorial, `template.md`, edisi/tanggal, dan metadata seluruh isu pilihan. Browser mengirim prompt ke `POST /api/generate-markdown`; Python memanggil Google Gemini API.
- API key tidak dikirim ke browser. Backend mengirim `x-goog-api-key` header ke `https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent`. Request body memakai `contents: [{ parts: [{ text: prompt }] }]` dan `generationConfig: { temperature: 0.2, topP: 0.9 }`.
- Default `.env`: `GEMINI_MODEL=gemini-3.8-flash`; key di `GEMINI_API_KEY`. `MODEL` diterima sebagai alias bila `GEMINI_MODEL` tidak ditetapkan. Default dipilih untuk Gemini Developer API; `gemini-4-neon` tercantum pada Gemini Enterprise Agent Platform dan memerlukan kelayakan enterprise/region tertentu.

### Implementasi
- `engine/gemini.py`: konfigurasi model/key, validasi model, HTTP request, ekstraksi `candidates[].content.parts[].text`, filter `thought` parts, deteksi prompt block, finishReason `MAX_TOKENS`, sanitasi error provider, normalisasi dan validasi dokumen dengan `parse_markdown()`.
- `app.py`: `GET /api/ai-config` mengembalikan `{model, model_alias, configured}` tanpa key; `POST /api/generate-markdown` menerima `{prompt}` dan mengembalikan `{markdown, model}`. Batas request mengikuti 512 KB yang sudah ada. CSP hanya mengizinkan script/koneksi same-origin karena tidak ada SDK AI eksternal di browser.
- `static/ai-generator.js`: menambahkan `generateWithGemini()` yang memanggil endpoint same-origin, membaca error backend, memvalidasi respons, dan mempertahankan helper nama file serta download `.md`.
- `static/feeds.js`: tombol Generate memakai backend, mengunduh dokumen setelah validasi, lalu mencatat riwayat dengan endpoint SQLite yang sama. Retry riwayat tidak memanggil Gemini ulang.
- `static/index.html`: menghapus Puter CDN, mengganti label konfigurasi menjadi Gemini API, dan memperbarui versi UI.
- `.env.example`: `GEMINI_API_KEY=` dan `GEMINI_MODEL=gemini-3.8-flash`. Tidak memasukkan `.env` yang berisi secret ke paket.

### Batasan dan keamanan
- Implementasi memakai REST `generateContent` agar mengikuti summarizer referensi. Dokumentasi Google terkini menandai Interactions API sebagai antarmuka utama untuk proyek baru; `generateContent` dipakai di sini karena merupakan pola yang diminta dan masih didukung.
- API key hanya berada di server `.env` dan dikirim melalui header `x-goog-api-key`; tidak muncul di query URL, respons konfigurasi, HTML, JavaScript, atau pesan error.
- Feed lokal tidak menyimpan isi lengkap artikel; Gemini menerima instruksi, template, dan metadata isu (judul, sumber, URL, tanggal, status pernah dipilih), bukan konten artikel yang telah di-fetch. Analis tetap harus membuka dan memverifikasi sumber.
- Server tidak memiliki autentikasi/RBAC. Setiap perangkat yang dapat mengakses port 9000 dapat memanggil endpoint generasi dan berpotensi menggunakan kuota API key. Firewall harus membatasi akses ke jaringan tepercaya.
- Respons diblokir, kosong, output `MAX_TOKENS`, atau Markdown yang tidak lolos parser tidak diunduh dan tidak dicatat ke riwayat.

### Pengujian
- Ditambahkan `test_gemini.py` untuk model default/override, key hilang, header API key, request body, HTTP error, safety block, output terpotong, filter thought, dan validasi Markdown.
- Hasil akhir: `uv run python -m unittest -q` — 85 tes dijalankan (81 lulus, 4 dilewati); `uv run python -m unittest discover -s engine -p 'test_*.py' -q` — 18 tes lulus; `node --test test_ai_generator.js test_clipboard.js` — 17 tes lulus. `node --check` untuk app/feeds/clipboard/AI scripts dan `py_compile` lulus.
- `test_web.py` diperbarui untuk endpoint konfigurasi tanpa kebocoran key, endpoint generate, error konfigurasi, dan CSP same-origin.
- `test_ai_generator.js` diperbarui untuk request backend, parsing error, validasi dokumen, dan unduhan.
- Panggilan Gemini aktual belum dilakukan karena memerlukan API key dan koneksi internet pada project pengguna; pengujian lokal menggunakan transport HTTP tiruan.


## v2.2.0 — Settings global dan perapian struktur proyek (1 Desember 2026)

### Keputusan
- Menambahkan menu Pengaturan sebagai menu ketiga setelah Generator dan Pemilihan Isu.
- Pengaturan bersifat global untuk seluruh browser yang mengakses satu server dan disimpan pada tabel SQLite `settings` yang telah ada. Tidak ada migrasi skema.
- API key dan model Gemini tetap dikelola melalui `.env`; Settings hanya menampilkan nama model aktif dan status ketersediaan key tanpa menampilkan secret.
- Pengaturan yang dapat diubah: template nama file DOCX, template nama file Markdown, format tanggal, Gemini `temperature`, dan `topP`.
- Format tanggal menerima token `yyyy`, `MM`/`mm`, dan `dd`; contoh `yyyyMMdd`, `dd-MM-yyyy`, `MM-dd-yyyy`, `yyyy-MM-dd`. Placeholder nama file: `{date}`, `{yyyy}`, `{mm}`, `{dd}`, `{edition}`.

### Implementasi
- `engine/settings.py`: `SettingsStore`, validasi, format tanggal, placeholder, sanitasi nama file, dan parameter Gemini. Memakai SQLite yang sama dengan feed store dan menutup koneksi secara eksplisit.
- `app.py`: menambahkan `GET /api/settings`, `POST /api/settings/save`, `POST /api/settings/reset`; endpoint DOCX dan Markdown memakai filename template; endpoint Markdown meneruskan parameter Gemini dari SQLite.
- `engine/gemini.py`: menerima `generation_config` yang divalidasi pada rentang 0–1.
- `static/settings.js`, `static/index.html`, `static/style.css`: halaman Settings, preview live nama file, status model/API key, penyimpanan, dan reset default.
- `static/feeds.js` dan `static/ai-generator.js`: navigasi Settings dan nama file Markdown dari backend agar preview dan hasil unduhan konsisten.
- Tes Python dan JavaScript dipindah ke `tests/python/` dan `tests/javascript/`; browser E2E ke `tests/e2e/`. Release notes ke `docs/releases/`, panduan ke `docs/guides/`, progress ke `docs/development/`.

### Validasi
- Baseline v2.1.0 sebelum perubahan: 85 tes web/feed/Gemini (81 lulus, 4 dilewati), 18 tes engine, dan 17 tes JavaScript.
- SettingsStore: tes default, persistensi lintas instance, reset, format tanggal, custom filename, sanitasi edition, path traversal, placeholder tidak dikenal, ekstensi, dan batas parameter Gemini.
- API: tes redaksi API key, penyimpanan global, reset, penolakan format invalid, filename DOCX, filename Markdown, serta parameter `generationConfig`.
- Frontend: tes format tanggal, preview DOCX/Markdown, sanitasi edition, serta integrasi filename backend.
- Tes lengkap setelah pemindahan folder: `uv run python -m unittest discover -s tests/python -t .` — 128 tes dijalankan, 124 lulus dan 4 dilewati (integrasi parser RSS nyata tidak tersedia pada lingkungan offline). JavaScript: 13 tes AI/settings lulus dan 8 tes clipboard lulus.
- Browser E2E belum dijalankan; membutuhkan Playwright Chromium pada komputer lokal. Panggilan Gemini aktual tidak dilakukan dalam pengujian otomatis.

### Struktur terkini
```text
cyber-blitz-web/
├── app.py
├── feeds.py
├── engine/
│   ├── settings.py
│   ├── gemini.py
│   ├── generate.py
│   └── template.docx
├── static/
│   ├── settings.js
│   ├── feeds.js
│   └── ai-generator.js
├── tests/
│   ├── python/
│   ├── javascript/
│   └── e2e/
└── docs/
    ├── releases/
    ├── guides/
    ├── development/
    └── superpowers/
```

### Cara uji
```powershell
uv run python -m unittest discover -s tests/python -t .
node --test tests/javascript/test_ai_generator.js tests/javascript/test_settings.js
node tests/javascript/test_clipboard.js
```

### Catatan upgrade
- Pertahankan `data/` dan `.env` saat upgrade dari v2.1.0.
- Tidak ada migrasi database. Nilai default Settings digunakan otomatis bila key belum pernah disimpan.
- Server tetap bind ke `0.0.0.0:9000`.


## v2.3.0

See [Release Notes](../releases/Cyber_Blitz_Release_Notes_v2.3.0.md). Baseline: v2.2.0 synced; no Git push.


## v2.4.0

See [Release Notes](../releases/Cyber_Blitz_Release_Notes_v2.4.0.md). Replaces the DOCX export with an editable HTML bulletin (clickable priority scores, per-box text sizing, A4 auto-fit with an overflow warning, CVSS-derived severity badges) and fixes the Byparr fallback's User-Agent/cookie handling.

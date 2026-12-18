# Panduan Generate Cyber Blitz

**Markdown ke DOCX | Web Generator v2.3.0, Skema template 3 (alir)**

Panduan untuk pengguna, analis, dan pengembang aplikasi.

## 1. Persiapan dan cara menjalankan

Generator mengubah konten Markdown terstruktur menjadi dokumen Word dengan desain Cyber Blitz. Nomor isu, sorotan utama, daftar isu, skor prioritas, tabel Penilaian CVE, navigasi, header, footer, dan panduan membaca dibentuk otomatis. Teks mengalir pada paragraf dan tabel Word normal sehingga isu panjang dapat berpindah halaman tanpa terpotong. Jumlah isu minimal satu dan tidak dibatasi. Konversi dilakukan secara lokal tanpa API AI, internet, Microsoft Word, atau LibreOffice.

### Persiapan
- Ekstrak `Cyber_Blitz_Markdown_to_DOCX.zip` dan buka terminal pada folder `cyber_blitz_template`.
- Pastikan Python 3.10 atau lebih baru tersedia. Pada Windows, jika `python` tidak dikenali, gunakan `py` apabila Python Launcher terpasang; pada Linux, gunakan `python3` bila diperlukan.
- Pasang dependensi `python-docx==1.2.0`. Instalasi awal mungkin memerlukan internet.

```bash
python --version
python -m pip install -r requirements.txt
```

### Uji konversi pertama
```bash
python generate.py contoh.md --validate
python generate.py contoh.md -o contoh-hasil.docx
```

Jika berhasil, terminal menampilkan `Valid: 3 isu` dan `Berhasil: contoh-hasil.docx (3 isu)`. Contoh berisi isu ilustratif, bukan berita aktual.

### Generate edisi baru
1. Salin `template.md` menjadi `edisi.md`, lalu isi konten sesuai format pada bagian 2.
2. Simpan berkas sebagai UTF-8. Jalankan validasi sebelum konversi.

```bash
python generate.py edisi.md --validate
python generate.py edisi.md -o Cyber-Blitz.docx
```

3. Buka hasil Word dan lakukan pemeriksaan pada bagian 4 sebelum publikasi.

**Perhatian:** Jika `-o` tidak digunakan, nama keluaran mengikuti nama berkas input dengan ekstensi `.docx`. Berkas keluaran yang telah ada akan ditimpa. Simpan `template.docx` asli dan gunakan nama keluaran yang berbeda.

## 2. Format Markdown yang wajib diikuti

Salin struktur berikut dari `template.md`. Isi seluruh placeholder `{{...}}`; hapus seluruh bagian `### Penilaian CVE` bila isu tidak membahas kerentanan atau data CVE/CVSS tidak tersedia. Untuk isu berikutnya, gandakan blok mulai dari `##` hingga Sumber rujukan. Metadata edisi hanya ditulis sekali. Alias lama `### Rincian kerentanan` masih diterima, tetapi template memakai `### Penilaian CVE`.

```markdown
# Cyber Blitz
- Edisi: {{nomor edisi}}
- Tanggal: {{YYYY-MM-DD}}

## {{judul isu lengkap}}
- Judul singkat: {{maksimal 85 karakter}}
- Arahan: {{TANGANI SEGERA / TINDAK LANJUT / PANTAU}}
- Cakupan: {{INDONESIA / ASIA / GLOBAL}}
- Sorotan: {{ringkasan singkat dan tindakan utama, maksimal 150 karakter}}
- Dampak: {{1-3}}
- Eksploitasi: {{1-3}}
- Kaitan Indonesia: {{1-3}}
- Sorotan media: {{1-3}}
- Kebaruan: {{1-3}}

### Ringkasan
{{Ringkas apa yang terjadi, status konfirmasi, dan hal penting yang perlu diketahui.}}

### Perkembangan terkini
- {{Fakta atau perkembangan 1 beserta waktu dan sumber jika relevan.}}
- {{Fakta atau perkembangan 2.}}
- {{Fakta atau perkembangan 3.}}

### Kaitan dengan Indonesia
{{Jelaskan dampak atau potensi dampak bagi Indonesia. Bedakan fakta, dugaan, dan data yang belum tersedia.}}

### Analisis
{{Jelaskan penilaian terhadap perkembangan isu, alasan, dan ketidakpastian.}}

### Penilaian CVE
- CVE: {{CVE atau belum tersedia}}
- CVSS: {{skor, versi, atau belum tersedia}}
- CISA KEV: {{status dan tanggal atau belum diverifikasi}}
- EPSS: {{skor, tanggal, atau belum tersedia}}
- Status eksploitasi: {{status yang didukung sumber}}
- Versi perbaikan: {{versi yang direkomendasikan vendor}}
- Paparan di Indonesia: {{data yang diketahui atau belum tersedia}}

### Rekomendasi tindakan
- {{Tindakan 1 yang spesifik dan dapat dilakukan.}}
- {{Tindakan 2.}}
- {{Tindakan 3.}}

### Sumber rujukan
- [{{Nama sumber – Judul (tanggal)}}]({{https://alamat-sumber}})
```

## 3. Aturan pengisian dan penilaian

### Format dan batas pengisian
| Elemen | Ketentuan |
|---|---|
| Edisi dan tanggal | Edisi maksimal 20 karakter; tanggal YYYY-MM-DD. |
| Jumlah isu | Minimal 1 isu; tidak ada batas maksimal jumlah isu. Judul lengkap maksimal 180 karakter. |
| Judul singkat dan sorotan | Maksimal 85 dan 150 karakter. |
| Cakupan | INDONESIA, ASIA, atau GLOBAL. |
| Bagian naratif | Paragraf biasa; saran 1–2 paragraf per bagian. |
| Daftar dan rujukan | Awalan `- `; sumber `[Judul](https://alamat)`. |
| Penilaian CVE | Opsional; jika ada dan membahas kerentanan dengan data CVE/CVSS, ketujuh kolom wajib diisi dan bagian dirender. Jika data CVE/CVSS belum tersedia, bagian dihapus dari DOCX. |

Dukungan format inline: `**tebal**`, `*miring*`, dan backtick untuk kode. Gambar, HTML, tabel bebas, daftar bertingkat, dan sintaks Markdown lain tidak didukung. Jangan mengubah nama kolom atau subjudul. Gunakan “Belum tersedia” atau “Belum diverifikasi” untuk informasi yang belum diketahui.

### Arahan tindakan
| Label | Makna |
|---|---|
| TANGANI SEGERA | Tangani dalam 24–48 jam atau lebih cepat bila diperlukan. |
| TINDAK LANJUT | Jadwalkan pemeriksaan atau perbaikan. |
| PANTAU | Ikuti perkembangan dan lakukan pengamanan rutin. |

### Rubrik penilaian prioritas
Isi masing-masing aspek dengan angka 1, 2, atau 3 sesuai bukti.
| Aspek | 1 – Rendah | 2 – Sedang | 3 – Tinggi |
|---|---|---|---|
| Dampak | Terbatas; akses lokal/kondisi khusus | Data atau akses penting sebagian korban | Pengambilalihan sistem/akun atau kebocoran besar |
| Eksploitasi | Teoretis; belum ada bukti konsep | Bukti konsep atau demonstrasi | Eksploitasi aktif atau CISA KEV |
| Kaitan Indonesia | Jarang digunakan di Indonesia | Digunakan; belum ada korban diketahui | Banyak digunakan, sektor/kawasan disasar, atau korban lokal |
| Sorotan media | Media siber khusus | Media internasional luas | Media nasional atau media sosial Indonesia |
| Kebaruan | Pengulangan isu lama | Perkembangan isu sebelumnya | Informasi baru dalam 48 jam |

**Total otomatis:** 13-15 SANGAT TINGGI; 10-12 TINGGI; 5-9 SEDANG. Isu diurutkan dari skor terbesar; skor sama mengikuti urutan input. Hingga tiga isu teratas menjadi Sorotan Utama; seluruh isu tetap dimuat dalam Daftar Isu dan Pembahasan. Arahan tindakan ditentukan analis secara terpisah dari skor.

### Penilaian CVE
Penilaian CVE terpisah dari lima aspek prioritas. Blok hanya ditampilkan bila isu membahas kerentanan dan sumber menyediakan identitas CVE atau skor CVSS. Label keparahan diturunkan dari skor CVSS: 9.0-10.0 KRITIS, 7.0-8.9 TINGGI, 4.0-6.9 SEDANG, 0.1-3.9 RENDAH, dan 0.0 TIDAK ADA. Versi CVSS yang didukung: 2.0, 3.0, 3.1, dan 4.0. CISA KEV dan EPSS ditampilkan sebagai konteks tambahan, bukan pengganti skor prioritas. Jangan mengarang CVE, CVSS, status KEV, atau EPSS; gunakan "Belum tersedia"/"Belum diverifikasi" bila belum diketahui, dan hapus bagian bila tidak ada data CVE/CVSS sama sekali.

## 4. Penggunaan AI, aplikasi, dan pemeriksaan hasil

### Menggunakan AI untuk menyusun konten
Berikan `prompt_ai.md`, `template.md`, nomor dan tanggal edisi, serta bahan berita atau analisis yang telah disetujui kepada AI. Instruksi meminta satu dokumen Markdown lengkap yang siap disimpan sebagai berkas `.md`; tanpa pagar kode dan tanpa penjelasan tambahan. Simpan sebagai `edisi.md`, validasi, lalu generate DOCX seperti bagian 1. Pastikan AI tidak mengarang data, angka, CVE, atribusi, atau tautan sumber.

### Integrasi aplikasi Python
Gunakan fungsi generator secara langsung dari folder paket. `parse_markdown()` memvalidasi dan mengembalikan metadata serta daftar isu yang sudah diurutkan. `generate_docx()` menghasilkan dokumen dan mengembalikan jumlah isu. Tangani `ValueError` untuk input tidak valid.

```python
from pathlib import Path
from generate import parse_markdown, generate_docx

markdown = Path("edisi.md").read_text(encoding="utf-8")
metadata, issues = parse_markdown(markdown)
jumlah_isu = generate_docx(markdown, "Cyber-Blitz.docx")
```

Pada aplikasi web, gunakan nama file yang dibuat server dan direktori sementara terpisah untuk tiap permintaan; batasi ukuran input dan terapkan autentikasi sesuai kebutuhan. Generator tidak mengakses URL sumber dan tidak menjalankan kode dari Markdown.

### Kendala umum
| Kendala | Tindakan |
|---|---|
| Python atau modul docx tidak ditemukan | Periksa Python dan jalankan instalasi dependensi. |
| Masih ada placeholder / kolom kurang | Isi semua placeholder; gunakan nama kolom baku. |
| Arahan, cakupan, atau skor tidak valid | Cocokkan dengan pilihan dan nilai pada bagian 3. |
| Sumber tidak valid | Gunakan format tautan Markdown dengan HTTP/HTTPS. |
| Template tidak sesuai atau tidak ditemukan | Jalankan `uv run python engine/template_schema.py engine/template.docx` dan perbaiki penanda yang dilaporkan. |
| File gagal ditulis | Tutup Word bila file sedang terbuka; periksa lokasi dan izin. |

### Pemeriksaan sebelum publikasi
- Pastikan fakta, tanggal, sumber, status konfirmasi, analisis, dan skor telah ditinjau analis.
- Periksa susunan halaman, tabel, tautan, dan keterbacaan hasil Word. Tiap isu dimulai pada halaman baru; panjang konten dapat menambah halaman.
- Pastikan tidak ada catatan internal, data sensitif, atau klasifikasi yang lebih ketat daripada TLP:CLEAR. Header, footer, kontak, serta TLP:CLEAR mengikuti master.
- Dapatkan persetujuan publikasi. Validasi generator hanya memeriksa struktur dan format, bukan kebenaran fakta atau keterjangkauan URL.

**Uji generator (opsional):** `uv run python -m unittest tests.python.test_generate`

## Pemilihan isu dari feed (Web Generator v1.9)

Pada aplikasi web, gunakan menu Pemilihan Isu untuk memuat RSS/Atom publik. Klik Perbarui feed, cari dan filter berita, pilih minimal satu isu tanpa batas maksimal, lalu Salin instruksi AI + isu pilihan. Tombol Kelola feed dapat menambah, mengedit, menonaktifkan, dan menghapus sumber. Prompt standar di Editor Markdown tetap tersedia. Status pernah dipilih berarti isu sudah masuk instruksi AI, bukan sudah diterbitkan. Riwayat persisten berada di `data/feeds.sqlite3`, dan tidak ikut terhapus saat feed dihapus. Cadangkan folder data saat berpindah versi. Lihat README aplikasi untuk detail pengoperasian dan keterbatasan.

### Pemulihan sumber feed (v1.4)

Jika RSS terkena Cloudflare Challenge, lihat pesan pada Kelola feed. Isi URL alternatif resmi penerbit untuk fallback otomatis, atau klik Buka feed, ikuti verifikasi normal browser, simpan XML RSS/Atom asli, dan gunakan Impor XML (maksimal 2 MB). Cache dan riwayat tidak hilang. Tidak ada pemecahan challenge otomatis; lihat README.md untuk detail, batasan, dan pemecahan masalah.


### Kompatibilitas feed otomatis (v1.5)

Perbarui feed mengambil semua sumber aktif dengan User-Agent Chrome yang dikonfigurasi secara bawaan, dukungan gzip dan retry terbatas. Tidak diperlukan konfigurasi per sumber. Jika sumber masih menolak akses, lihat detail pada Kelola feed. URL alternatif resmi dan impor XML tetap tersedia. User-Agent tidak menjamin pemenuhan challenge Cloudflare.

### Diagnostik v1.6

Refresh mengambil feed satu per satu. Bila masih gagal, jalankan `uv run python diagnose_feeds.py` dari root proyek; gunakan `--source "Nama sumber"` untuk menguji satu sumber dan `--data-dir` jika aplikasi memakai lokasi data khusus. Diagnostik tidak mengubah riwayat.

## Kustomisasi master Word

Lihat [Panduan template](../../engine/PANDUAN_TEMPLATE.md). Master bawaan `engine/template.docx` memakai skema 3 berbasis aliran dengan rentang `{{issue_start}}`/`{{issue_end}}` dan rentang CVE opsional `{{cve_start}}`/`{{cve_end}}`. Section break boleh berada di luar prototipe isu, tetapi tidak di dalamnya. Master skema 2 (`engine/template_v2.docx`) dan legacy (`engine/template_legacy.docx`) tetap didukung otomatis saat dipakai lewat `--template`. Template asli 2027 disimpan sebagai rujukan di `engine/template_2027_source.docx`. Pertahankan nama penanda dan bentuk tabel dinamis.


## Jika clipboard tidak tersedia (v1.9.2)

Jika aplikasi dibuka melalui `http://IP-KOMPUTER:9000`, browser biasanya tidak menganggap origin tersebut sebagai secure context. Karena itu, `navigator.clipboard` dapat tidak tersedia. v1.9.2 mencoba penyalinan kompatibilitas secara sinkron dari klik, lalu Clipboard API jika tersedia. Jika keduanya ditolak, dialog **Salin teks secara manual** akan muncul. ID penyalinan dibuat sebagai UUID v4 yang valid meskipun `crypto.randomUUID()` tidak tersedia, sehingga riwayat dapat diterima backend setelah penyalinan dikonfirmasi.

Klik **Pilih semua teks**, tekan `Ctrl+C` (Windows/Linux) atau `Cmd+C` (macOS), kemudian pada instruksi AI + isu pilihan klik **Saya sudah menyalin** agar riwayat disimpan. Jika dialog ditutup, riwayat tidak dicatat. Untuk menggunakan Clipboard API modern secara penuh dari perangkat LAN, pasang HTTPS melalui reverse proxy dengan sertifikat tepercaya. Mengakses `http://127.0.0.1:9000` atau `http://localhost:9000` pada komputer server juga biasanya memenuhi secure context browser.

## Menjalankan server web pada jaringan (v1.9)

Server web secara default bind ke `0.0.0.0` pada port `9000`. Jalankan dari root proyek:

```powershell
uv venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.\.venv\Scripts\python.exe app.py --host 0.0.0.0 --port 9000
```

Akses dari komputer server melalui `http://127.0.0.1:9000`. Perangkat lain pada jaringan yang sama menggunakan `http://IP-KOMPUTER:9000`. Untuk melihat alamat IPv4 komputer Windows, jalankan `ipconfig`. Pastikan profil jaringan dan firewall hanya mengizinkan perangkat yang dipercaya.

Untuk domain DNS atau reverse proxy, daftarkan hostname secara eksplisit:

```powershell
.\.venv\Scripts\python.exe app.py --host 0.0.0.0 --port 9000 --allowed-hosts cyber-blitz.example.id
```

Beberapa hostname dipisahkan koma. Alternatifnya, set environment variable `CB_ALLOWED_HOSTS`. Aplikasi belum memiliki autentikasi, RBAC, atau audit log; jangan mengekspos server secara langsung ke internet. Gunakan reverse proxy dengan TLS dan autentikasi untuk hosting publik.

## Catatan library RSS/Atom

Generator menggunakan package Python `rss-parser==4.4.1` (import `rss_parser`) untuk RSS 2.0/0.9x, Atom 1.0, dan RDF; pengambilan jaringan menggunakan `requests==2.32.5` dengan adapter IP-pinned `urllib3`. Parser hanya memproses bytes XML yang sudah diterima dan tidak mengatasi DNS, TLS, HTTP 403/429, timeout, atau Cloudflare Challenge. Package `rss-parser` berlisensi GPL-3.0; tinjau kewajiban lisensi sebelum redistribusi.


## Generate dokumen Markdown dengan Gemini

1. Pastikan `.env` sudah diisi dengan `GEMINI_API_KEY` dari [Google AI Studio](https://aistudio.google.com/app/apikey). Jika belum ada, salin `.env.example` menjadi `.env` lalu isi key tersebut.
2. Atur `GEMINI_MODEL` sesuai model yang tersedia pada project/API key. Default adalah `gemini-3.8-flash`; alias `MODEL` juga diterima jika `GEMINI_MODEL` tidak ditetapkan. Pilih model yang tersedia pada Gemini Developer API untuk project Anda; `gemini-4-neon` saat ini tercantum pada Gemini Enterprise Agent Platform dan memerlukan kelayakan enterprise/region tertentu.
3. Restart aplikasi agar konfigurasi `.env` dimuat ulang.
4. Pada menu **Pemilihan Isu**, pilih satu atau beberapa isu, lalu klik **Generate .md menggunakan Gemini**.
5. Backend mengirim prompt dan metadata pilihan ke Gemini API. Setelah respons lengkap lolos validasi dokumen Cyber Blitz, browser otomatis mengunduh berkas `.md`.
6. Riwayat pemilihan dicatat setelah unduhan dimulai. Jika pencatatan gagal, gunakan **Coba simpan riwayat lagi** tanpa mengulang pemanggilan Gemini.

Contoh konfigurasi:

```dotenv
GEMINI_API_KEY=isi_api_key_google_ai_studio
GEMINI_MODEL=gemini-3.8-flash
```

API key hanya disimpan pada server di `.env` dan dikirim ke Google melalui header `x-goog-api-key`; jangan memasukkan key ke JavaScript, HTML, atau repositori Git. Endpoint konfigurasi hanya mengirim nama model dan status apakah API key tersedia.

Prompt berisi instruksi editorial, template Markdown, edisi/tanggal, serta metadata berita terpilih (judul, sumber, URL, tanggal publikasi, dan status pernah dipilih). Feed lokal tidak menyimpan isi artikel lengkap, sehingga Gemini tidak otomatis menerima teks artikel dan tidak boleh dianggap telah membuka URL. Analis tetap harus memeriksa sumber, memvalidasi fakta, dan menyunting dokumen sebelum publikasi. Penggunaan memerlukan koneksi internet dan kuota/billing Google AI Studio yang sesuai. Siapa pun yang dapat mengakses server pada jaringan dapat memicu penggunaan kuota Gemini; batasi akses port 9000 melalui firewall.


## Pengaturan nama berkas (Web Generator v2.2)

Menu **Pengaturan** dapat digunakan untuk mengubah pola nama berkas DOCX dan Markdown serta format tanggal. Pengaturan berlaku global untuk seluruh perangkat yang mengakses server dan disimpan di SQLite. Format tanggal mendukung token `yyyy`, `MM`/`mm`, dan `dd`, misalnya `yyyyMMdd` atau `dd-MM-yyyy`. Template nama berkas mendukung placeholder `{date}`, `{yyyy}`, `{mm}`, `{dd}`, dan `{edition}`. Halaman Settings menampilkan preview dan menolak path separator atau karakter nama file yang tidak aman.

Parameter Gemini `temperature` dan `topP` juga dapat diatur melalui Settings (rentang 0–1). Model dan API key bersifat read-only di halaman tersebut; ubah `GEMINI_MODEL` atau `GEMINI_API_KEY` pada `.env`, kemudian restart aplikasi. API key tidak disimpan di SQLite atau dikirim ke browser.

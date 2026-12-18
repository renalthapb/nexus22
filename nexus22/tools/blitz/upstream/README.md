# Cyber Blitz Generator — Aplikasi Web Lokal

**Versi 2.3.0** · Python 3.10+ · SQLite · Google Gemini API · Skema template 3

[Riwayat perubahan](CHANGELOG.md) | [Release Notes v2.3.0](docs/releases/Cyber_Blitz_Release_Notes_v2.3.0.md) | [Panduan editorial](docs/guides/Panduan.md) | [Catatan handover](docs/development/Progress_Proyek_Cyber_Blitz.md)

## Pembaruan template 2027, aliran teks, dan CVE

- Master bawaan `engine/template.docx` kini memakai **skema template 3** berbasis aliran: prototipe isu berupa rentang `{{issue_start}}` ... `{{issue_end}}` yang digandakan untuk setiap isu, dan teks ditulis pada paragraf/tabel Word normal sehingga tidak terpotong floating text box serta mengalir lintas halaman.
- Jumlah isu tetap minimal 1 dan tanpa batas maksimal. Tiga isu teratas menjadi Sorotan Utama; seluruh isu masuk Daftar Isu dan Pembahasan. Nomor halaman memakai field `PAGE`/`NUMPAGES`.
- Blok **Penilaian CVE** hanya dirender bila isu membahas kerentanan dan sumber menyediakan identitas CVE atau skor CVSS. Skor CVSS menurunkan label keparahan (KRITIS/TINGGI/SEDANG/RENDAH); CISA KEV dan EPSS menjadi konteks dan tidak mengubah skor prioritas lima aspek. Alias Markdown lama `### Rincian kerentanan` tetap diterima.
- Template asli 2027 disimpan sebagai rujukan di `engine/template_2027_source.docx`, master skema 2 lama di `engine/template_v2.docx`, dan master v1.2 di `engine/template_legacy.docx`. Generator mendeteksi skema 3 dari penanda `{{issue_start}}` dan otomatis memakai resolver skema 2 untuk master lama.
- Pratinjau web dan panduan menampilkan bagian Penilaian CVE/alias lama, serta halaman rubrik CVE statis pada hasil Word.

## Pembaruan v2.3.0

- Atur `GEMINI_READ_TIMEOUT=600` di `.env` (detik, 30–1800; restart diperlukan). Read timeout bukan durasi total request; tidak ada retry otomatis.
- Pengaturan > Template Markdown dan instruksi AI: edit `template.md`, `prompt_ai.md`, atau `contoh.md` melalui modal. Simpan membuat override global di SQLite; Batal tidak mengubah database. Reset pengaturan nama file/Gemini tidak menghapus template kustom. File bawaan tetap utuh. Pertahankan skema Markdown 2; buka kembali menu untuk memuat perubahan dari perangkat lain.
- Progres lingkaran kanan bawah: refresh RSS dihitung berdasarkan sumber selesai, sedangkan Gemini, impor, validasi dan DOCX berdasarkan tahapan (bukan estimasi waktu). Kegagalan ditampilkan tanpa mencapai 100%.
- Pertahankan folder `data/` dan `.env` saat upgrade. Batasi akses LAN; pengguna yang dapat membuka aplikasi dapat mengubah konfigurasi global.


Mulai v1.9.3, satu edisi wajib memiliki minimal satu isu dan tidak memiliki batas maksimal jumlah isu. Halaman depan tetap menampilkan hingga tiga Sorotan Utama dengan skor tertinggi, sedangkan seluruh isu masuk ke Daftar Isu dan Pembahasan. Instruksi AI meminta satu dokumen Markdown lengkap siap disimpan sebagai `.md`. Cyber Blitz mengubah Markdown terstruktur menjadi buletin Word siap ditinjau. Versi 1.9 mengadopsi package Python `rss-parser` untuk parsing RSS 2.0, RSS 0.9x, Atom 1.0, dan RSS 1.0 RDF; `requests` menangani HTTP, DNS tervalidasi, TLS, redirect, gzip, dan timeout. Server tetap secara default bind ke `0.0.0.0:9000`, dengan konfigurasi hostname yang diizinkan untuk deployment melalui domain/reverse proxy. Master Word menggunakan template baru pengguna dengan section terpisah dan pemetaan berdasarkan penanda. Fitur pemilihan isu RSS/Atom, konfigurasi feed, cache, dan riwayat persisten tetap tersedia. `rss-parser` hanya mengurai bytes XML yang sudah diambil; package ini tidak melakukan fetch dan tidak mengatasi DNS, TLS, HTTP 403/429, atau Cloudflare Challenge. Tidak memerlukan Node.js atau server database terpisah. Fitur Generate .md menggunakan Google Gemini API dari backend Python; `GEMINI_API_KEY` dan `GEMINI_MODEL` disimpan di `.env`, dan API key tidak dikirim ke browser. Halaman Pengaturan menyimpan template nama file DOCX/Markdown, format tanggal, serta parameter Gemini `temperature` dan `topP` secara global di SQLite. Model dan API key tetap dikelola melalui `.env`. Penggunaan AI memerlukan koneksi internet serta kuota/billing yang aktif pada project Google AI Studio. Internet juga diperlukan untuk memasang dependensi dan memperbarui feed publik; konversi Word dan cache berita dapat digunakan secara offline.

## Menjalankan dengan uv (Windows, Linux, macOS)

Dari folder `cyber-blitz-web`, buat environment dan pasang seluruh dependensi:

```bash
uv venv
uv pip install -r requirements.txt
```

Buat konfigurasi lokal dari contoh jika file `.env` belum ada, lalu isi API key Google AI Studio:

```powershell
Copy-Item .env.example .env
notepad .env
```

Atur `GEMINI_API_KEY` dan `GEMINI_MODEL`. Jangan commit atau membagikan file `.env`.

Jalankan pada Windows dengan `.venv\Scripts\python.exe app.py --host 0.0.0.0 --port 9000`; pada Linux/macOS gunakan `.venv/bin/python app.py --host 0.0.0.0 --port 9000`.

Secara default server mendengarkan `0.0.0.0:9000`. Buka http://127.0.0.1:9000 pada komputer server, atau `http://IP-KOMPUTER:9000` dari perangkat lain dalam jaringan. Pengujian Python dan JavaScript dikumpulkan di folder `tests/`; lihat bagian Pengujian untuk perintah terbaru.

### Pengujian v2.2.0

Jalankan seluruh unit test Python dari root proyek:

```bash
uv run python -m unittest discover -s tests/python -t .
```

Jalankan seluruh tes JavaScript:

```bash
node --test tests/javascript/test_ai_generator.js tests/javascript/test_settings.js
node tests/javascript/test_clipboard.js
```

Browser E2E opsional (memerlukan Playwright dan Chromium):

```bash
uv run python tests/e2e/browser_e2e.py
```

Empat tes integrasi parser RSS nyata dapat dilewati bila package `rss-parser` belum tersedia pada lingkungan offline. Tes lainnya menggunakan fixture dan server lokal agar tidak menghabiskan kuota Gemini atau mengakses feed eksternal.

## Upgrade ke v2.2.0

1. Hentikan aplikasi lama dan cadangkan folder `data/`.
2. Ekstrak source v2.2.0 ke folder proyek baru. Salin folder `data/` lama agar feed dan riwayat tetap ada.
3. Buat `.env` dari `.env.example` jika belum ada (`Copy-Item .env.example .env` pada PowerShell atau `cp .env.example .env` pada Linux/macOS). Isi `GEMINI_API_KEY` dengan API key dari [Google AI Studio](https://aistudio.google.com/app/apikey). Jangan membagikan atau memasukkan `.env` ke Git.
4. Pastikan `GEMINI_MODEL=gemini-3.8-flash` atau ganti dengan model yang tersedia untuk API key Anda, lalu restart aplikasi. Variabel `MODEL` juga diterima sebagai alias kompatibilitas. Tidak ada migrasi SQLite atau dependensi Python tambahan.
5. Muat ulang browser dengan `Ctrl+F5` agar JavaScript v2.2.0 dimuat.

## Menjalankan di Windows

Pastikan `uv` sudah terpasang. Dari PowerShell pada folder `cyber-blitz-web`:

```powershell
uv venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.\.venv\Scripts\python.exe app.py --host 0.0.0.0 --port 9000
```

Jika virtual environment sudah ada, lewati `uv venv`. Alternatifnya, klik `start-windows.bat`.

Server default bind ke `0.0.0.0:9000`. Buka http://127.0.0.1:9000 pada komputer server atau `http://IP-KOMPUTER:9000` dari perangkat lain dalam jaringan. Tekan Ctrl+C di terminal untuk menghentikan.

## Linux / macOS

```bash
uv venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python app.py --host 0.0.0.0 --port 9000
```

Untuk port lain, ubah `--port`. Untuk domain DNS yang diteruskan reverse proxy, masukkan hostname secara eksplisit: `.venv/bin/python app.py --host 0.0.0.0 --port 9000 --allowed-hosts cyber-blitz.example.id`. Beberapa hostname dipisahkan koma.

## Alur penggunaan

1. Pilih **Contoh edisi** untuk mencoba, atau **Template kosong** untuk mengisi sendiri. Alternatifnya impor `.md` atau tempel teks yang dihasilkan AI.
2. Di menu **Pemilihan Isu**, pilih satu atau beberapa berita. Klik **Generate .md menggunakan Gemini** untuk meminta Gemini menyusun dokumen dan mengunduh berkas `.md` otomatis, atau klik **Salin instruksi AI + isu pilihan** untuk menyalin prompt dan melanjutkan secara manual. Tombol **Salin instruksi AI** di menu Generator tetap tersedia.
3. Klik **Periksa format**. Perbaiki pesan kesalahan jika ada. Isu diurutkan otomatis berdasarkan total skor; apabila skor sama, urutan masukan dipertahankan.
4. Tinjau tab Ringkasan, Pembahasan, dan Panduan. Pratinjau adalah representasi konten, bukan hasil render Word yang identik; bagian Penilaian CVE ditampilkan sebagai catatan skor dan tabel nilai.
5. Klik **Unduh DOCX** setelah format valid. Buka Word dan periksa isi, sumber, klasifikasi TLP, serta tata letak sebelum publikasi. Tombol **Simpan .md** menyimpan berkas sumber.

Draf tidak disimpan otomatis di disk server. Opsi Simpan draf di browser menyimpan teks pada localStorage perangkat; matikan opsi untuk menghapusnya. Jangan aktifkan opsi pada perangkat bersama atau bila kebijakan organisasi melarangnya. Server mendengarkan `0.0.0.0:9000`, yaitu seluruh interface jaringan. Aplikasi bukan layanan multiuser dan belum memiliki autentikasi, manajemen peran, atau audit log. Gunakan hanya pada jaringan tepercaya dan batasi akses melalui firewall. Jangan mengekspos langsung ke internet; untuk hosting publik, wajib tempatkan di belakang reverse proxy dengan TLS dan autentikasi yang sesuai, serta batasi hostname melalui `--allowed-hosts`. Fitur Gemini mengirim prompt editorial, template Markdown, serta metadata berita terpilih (judul, sumber, URL, dan tanggal publikasi) dari server ke Google Gemini API. API key hanya berada di backend `.env`. Siapa pun yang dapat mengakses server pada jaringan tepercaya dapat memicu penggunaan kuota Gemini; batasi akses TCP 9000 melalui firewall dan jangan mengekspos aplikasi tanpa autentikasi. Feed diambil hanya setelah pengguna menekan Perbarui feed. Validasi struktur bukan pemeriksaan kebenaran informasi.

## Halaman Pengaturan (v2.2.0)

Menu **Pengaturan** menyimpan konfigurasi global di tabel `settings` pada database SQLite yang sama dengan data feed. Pengaturan berlaku bagi semua browser/perangkat yang mengakses server dan tetap tersedia setelah aplikasi restart.

Pengaturan yang dapat diubah:

- Template nama berkas DOCX dan Markdown.
- Format tanggal yang digunakan oleh kedua nama berkas. Token: `yyyy` (tahun), `MM` atau `mm` (bulan), `dd` (hari). Contoh: `yyyy-MM-dd`, `dd-MM-yyyy`, `MM-dd-yyyy`, `yyyyMMdd`, `ddMMyyyy`.
- Placeholder nama file: `{date}`, `{yyyy}`, `{mm}`, `{dd}`, `{edition}`.
- Gemini `temperature` dan `topP`, masing-masing pada rentang 0–1.

Halaman Settings menampilkan preview nama file dan memvalidasi template sebelum disimpan. Path separator, karakter nama file terlarang, placeholder yang tidak dikenal, ekstensi yang salah, serta format tanggal yang tidak lengkap akan ditolak. Tombol Kembalikan default memulihkan nilai awal.

Model Gemini dan status API key hanya ditampilkan (read-only). Untuk mengganti model atau API key, edit `.env` lalu restart aplikasi. API key tidak disimpan ke SQLite dan tidak pernah dikirim ke browser.

Default:

```text
DOCX:     Cyber-Blitz_{date}_{edition}.docx
Markdown: Cyber-Blitz_Edisi-{edition}_{date}.md
Tanggal:  yyyy-MM-dd
Temperature: 0.2
Top P:       0.9
```

## Generate Markdown menggunakan Gemini API

Pada menu **Pemilihan Isu**, tombol **Generate .md menggunakan Gemini** mengirim instruksi AI, template Markdown, dan metadata seluruh isu yang dipilih ke endpoint backend `/api/generate-markdown`. Backend Python memanggil Google Gemini `generateContent` melalui HTTPS. Browser menunggu respons lengkap, memvalidasi struktur awal dokumen, lalu mengunduh berkas `Cyber-Blitz_Edisi-<nomor>_<tanggal>.md`; jika edisi tidak diisi, nama menggunakan penanda `Draft`.

### Konfigurasi API key dan model

Buat file `.env` dari `.env.example`, lalu buat API key melalui [Google AI Studio](https://aistudio.google.com/app/apikey) dan isi nilainya. API key hanya dibaca oleh Python dan dikirim ke Google melalui header `x-goog-api-key`; key tidak pernah dikirim ke browser atau dikembalikan oleh `/api/ai-config`.

```dotenv
GEMINI_API_KEY=isi_api_key_google_ai_studio
GEMINI_MODEL=gemini-3.8-flash
```

`GEMINI_MODEL` adalah model default dan dapat diganti dengan ID model Gemini Developer API yang tersedia untuk API key/project Anda. Default `gemini-3.8-flash` dipilih untuk jalur Gemini Developer API; `gemini-4-neon` tercantum pada Gemini Enterprise Agent Platform dan memerlukan kelayakan enterprise/region tertentu, sehingga jangan gunakan kecuali project Anda memang memiliki akses tersebut. Untuk kompatibilitas dengan pola pada proyek `cyber-blitz-tools`, variabel `MODEL` juga diterima jika `GEMINI_MODEL` tidak ditetapkan. Variabel lingkungan proses memiliki prioritas di atas `.env`. Setelah mengubah `.env`, restart aplikasi. Panel Pemilihan Isu menampilkan model dan status konfigurasi tanpa menampilkan API key.

### Alur, kuota, dan data

Backend mengirim request ke `https://generativelanguage.googleapis.com/v1beta/models/<model>:generateContent` dengan `contents[].parts[].text` dan `generationConfig`. Respons diambil dari `candidates[].content.parts[].text`. Bagian reasoning/thought tidak disertakan ke dokumen. Prompt yang diblokir, respons kosong, output terpotong karena batas token, atau dokumen yang tidak lolos parser Cyber Blitz tidak diunduh dan tidak dicatat ke riwayat.

Konten yang dikirim ke Google Gemini meliputi instruksi editorial, template Markdown, nomor/tanggal edisi, dan metadata berita terpilih (judul, nama sumber, URL, tanggal publikasi, serta status pernah dipilih). Feed lokal saat ini tidak menyimpan isi lengkap artikel. Karena itu Gemini tidak otomatis menerima teks artikel; jangan menganggap model telah membuka URL. Analis tetap wajib membuka sumber, memverifikasi fakta, dan menyunting hasil sebelum impor/publikasi.

Setelah berkas Markdown berhasil dibuat dan unduhan dimulai, aplikasi mencatat riwayat isu melalui SQLite. Jika pencatatan gagal, berkas tetap sudah diunduh dan tombol **Coba simpan riwayat lagi** mengulang pencatatan tanpa menjalankan Gemini kembali. Kegagalan Gemini atau respons Markdown yang tidak valid tidak mencatat riwayat.

Panggilan Gemini dilakukan oleh backend sehingga browser tidak memuat SDK AI pihak ketiga. Penggunaan memerlukan koneksi internet dan project Google AI Studio/API key yang memiliki akses serta kuota/billing yang sesuai. Salin prompt manual dan seluruh fitur lokal tetap dapat digunakan ketika Gemini tidak dikonfigurasi.

## HTTP client dan parser RSS/Atom

Aplikasi memisahkan dua pekerjaan:

- **Pengambilan HTTP** (`fetch_feed()` di `feeds.py`): `requests==2.32.5` mengelola permintaan HTTP, header, timeout, redirect, status, dan dekompresi gzip. Adapter khusus menggunakan `urllib3>=2.2,<3` untuk menghubungkan socket ke IP publik yang telah divalidasi, sambil mempertahankan hostname asli untuk header `Host`, TLS SNI, dan verifikasi sertifikat. Proxy dari environment tidak digunakan. Jika Cloudflare menolak fingerprint TLS Python, hop tersebut diulang sekali dengan `curl-cffi` (browser impersonation) yang tetap dipin ke IP hasil validasi melalui `CURLOPT_RESOLVE`.
- **Parsing XML** (`parse_feed()` di `feeds.py`): `rss-parser==4.4.1`, diimpor sebagai `rss_parser`, mengubah bytes menjadi model bertipe. Parsing menerima RSS 2.0/0.9x, Atom 1.0, dan RSS 1.0 RDF. Aplikasi memberikan `response.content`/bytes agar deklarasi encoding XML tetap dihormati.

Contoh pola integrasi:

```python
import requests
from rss_parser import parse

response = requests.get(url, timeout=10)
response.raise_for_status()
feed = parse(response.content)
```

`rss-parser` tidak melakukan fetch sendiri. Karena itu, mengganti parser tidak memperbaiki DNS, TLS, timeout, HTTP 403/429, atau Cloudflare Challenge. Transport Cyber Blitz tetap melakukan validasi URL dan DNS, IP pinning, verifikasi TLS, redirect terbatas, batas ukuran 2 MB, serta deteksi challenge. Dokumentasi package menyatakan deklarasi DTD/entity eksternal ditolak; `test_rss_parser_contract.py` memverifikasi perilaku tersebut ketika package tersedia dan terpasang.

Untuk sumber yang dilindungi Cloudflare, `curl-cffi` dipakai sebagai fallback browser TLS. Cookie `cf_clearance` opsional hanya dibaca dari environment dan hanya dikirim ke `hackread.com`/`www.hackread.com`: `BLITZ_HACKREAD_CF_CLEARANCE` (nilai cookie) dan `BLITZ_HACKREAD_USER_AGENT` (opsional, harus cocok dengan sesi browser yang menghasilkan cookie). Jangan commit nilai cookie tersebut ke repositori.

### Fallback opsional Byparr (khusus penyedia cookie)

Jika challenge JS/Turnstile tetap muncul, Cyber Blitz dapat meminta bantuan [Byparr](https://github.com/ThePhaseless/Byparr) (atau service kompatibel FlareSolverr). Fallback ini **nonaktif secara default** dan hanya aktif jika `BLITZ_BYPARR_URL` diisi, misalnya:

```
BLITZ_BYPARR_URL=http://127.0.0.1:8191/v1
```

Cara kerjanya sengaja dibatasi:

- Byparr **tidak dipakai untuk mengambil isi feed**. Hanya `returnOnlyCookies` yang diminta, sehingga respons HTML hasil render browser tidak pernah masuk ke parser.
- Cookie hasil Byparr kemudian dipakai untuk **mengunduh ulang feed dari host yang sama** melalui jalur browser TLS yang tetap melakukan validasi URL/DNS, IP pinning (`CURLOPT_RESOLVE`), verifikasi TLS, batas 2 MB, dan deadline yang sama.
- Hanya host di allowlist internal (`hackread.com`, `www.hackread.com`) yang boleh diarahkan ke Byparr. Host lain tidak pernah menghubungi Byparr walau dikonfigurasi.
- Cookie difilter berdasarkan domain agar tidak bocor ke origin lain, dan hanya nama/nilai wajar yang diterima.
- Endpoint harus berupa URL HTTP/HTTPS tanpa kredensial, query, atau path selain `/v1`.
- Maksimal satu percobaan Byparr per `fetch_feed()`, dengan timeout dan batas respons 256 KB.
- Proxy dari environment tidak dipakai untuk koneksi ke Byparr.

Byparr menjalankan browser sungguhan, sehingga butuh Docker, RAM memori yang cukup, dan lisensi GPL-3.0. Endpoint `/v1` tidak memiliki autentikasi: bind hanya ke `127.0.0.1` atau jaringan internal, jangan diekspos ke internet. Karena Byparr membuka URL sendiri, batasi egress jaringan container agar tidak menjadi jalur SSRF ke jaringan internal. Keberhasilan challenge tidak dijamin.

**Lisensi:** package Python `rss-parser` didistribusikan di bawah GPL-3.0. Tinjau kewajiban lisensi sebelum mendistribusikan atau menggabungkan aplikasi ini di luar penggunaan internal. `requests` menggunakan Apache-2.0. Lihat halaman package dan repositori upstream: [PyPI rss-parser](https://pypi.org/project/rss-parser/) dan [dokumentasi](https://dhvcc.github.io/rss-parser/).

## Clipboard pada browser HTTP/LAN (v1.9.2)

Browser modern membatasi `navigator.clipboard.writeText()` pada secure context. `http://localhost:9000` biasanya dianggap tepercaya, tetapi `http://IP-KOMPUTER:9000` pada jaringan lokal umumnya bukan secure context sehingga `navigator.clipboard` dapat tidak tersedia. Ini bukan izin yang dapat diaktifkan hanya dengan mengubah JavaScript.

Cyber Blitz v1.9.2 menerapkan tiga lapis penanganan dan menghasilkan ID pencatatan yang kompatibel dengan backend:

1. Mencoba `document.execCommand('copy')` secara sinkron langsung dari klik pengguna. Ini merupakan fallback kompatibilitas untuk browser/HTTP LAN yang tidak menyediakan Clipboard API; API ini sudah deprecated sehingga tidak dijamin tersedia selamanya.
2. Jika fallback tersebut gagal, mencoba `navigator.clipboard.writeText()` ketika tersedia dan diizinkan browser.
3. Jika keduanya gagal, menampilkan kotak **Salin teks secara manual** dengan seluruh prompt sudah dipilih. Tekan `Ctrl+C` (Windows/Linux) atau `Cmd+C` (macOS). Pada instruksi AI + isu pilihan, klik **Saya sudah menyalin** setelah menyalin agar riwayat pemilihan dicatat. Menutup dialog tidak mencatat riwayat.
4. ID penyalinan selalu dibuat sebagai UUID v4 yang valid. Jika `crypto.randomUUID()` tidak tersedia pada HTTP/LAN, aplikasi menggunakan `crypto.getRandomValues()`; jika API itu juga tidak tersedia, digunakan fallback kompatibilitas berbasis `Math.random()`. Backend tetap memvalidasi UUID sebelum mencatat riwayat. Ini mencegah instruksi tersalin tetapi pencatatan ditolak karena format ID `cb-...` yang bukan UUID.

Tombol instruksi AI standar memuat prompt/template lebih awal saat halaman dibuka, sehingga tidak melakukan fetch jaringan sebelum memanggil clipboard dan kehilangan aktivasi klik. Untuk akses Clipboard API penuh dari perangkat lain, gunakan HTTPS melalui reverse proxy dengan sertifikat tepercaya. Header `Permissions-Policy` hanya mengizinkan clipboard untuk origin sendiri; header tersebut tidak mengubah HTTP LAN menjadi secure context.

## Pemilihan Isu

1. Klik menu **Pemilihan Isu**, lalu **Perbarui feed**. Delapan feed awal dari pengguna dibuat otomatis saat database baru pertama kali dibuka. Jika sumber gagal, lihat pesan per sumber di Kelola feed; cache yang sudah ada tetap tersedia.
2. Klik **Kelola feed** untuk menambah nama sumber dan URL RSS/Atom, mengedit, mengaktifkan, menonaktifkan, atau menghapus sumber. Maksimal 30 feed. Kolom URL alternatif resmi bersifat opsional. Tidak ada pengambilan otomatis di latar belakang.
3. Gunakan pencarian, filter sumber dan filter status. Default **Belum dipilih** menyembunyikan isu yang sudah masuk prompt. Pilih **Semua isu** untuk meninjau seluruh cache feed aktif, atau **Pernah dipilih / riwayat** untuk melihat seluruh riwayat (termasuk sumber yang dihapus/nonaktif).
4. Pilih minimal satu berita; tidak ada batas maksimal jumlah isu. Daftar pilihan dipertahankan selama berpindah menu/filter di halaman yang sama. Buka tautan berita untuk memeriksa sumber. Isu lama dapat dipilih lagi dengan konfirmasi.
5. Isi edisi dan tanggal (opsional), lalu gunakan **Generate .md menggunakan Gemini** atau **Salin instruksi AI + isu pilihan**. Kedua aksi memakai instruksi dan template yang sama serta metadata judul, sumber, URL, tanggal publikasi, status pernah dipilih, dan metadata edisi. Aksi Gemini mengirim data tersebut ke Google Gemini API melalui backend Python; aksi salin manual tidak mengirimkannya ke layanan AI dari aplikasi.
6. Setelah clipboard berhasil, aplikasi mencatat waktu pertama/terakhir dipilih dan jumlah penyalinan. Jika penyimpanan gagal, gunakan tombol Coba simpan riwayat lagi sebelum meninggalkan halaman; token penyalinan mencegah penghitungan ganda saat retry. Status ini berarti pernah masuk prompt, bukan pernah dipublikasikan. Pilihan sementara tidak disimpan saat browser direload.
7. Untuk alur manual, tempel prompt ke AI dan simpan hasil Markdown. Untuk alur Gemini, berkas `.md` akan terunduh otomatis. Impor atau tempel isinya ke menu Generator, lalu jalankan validasi seperti biasa. Tombol Salin instruksi AI tanpa berita tetap di editor.

### Pengambilan berurutan dan diagnostik (v1.6)

Referensi: [cyber-blitz-tools, src/app/api/feeds/route.ts](https://github.com/renalthapb/cyber-blitz-tools/blob/master/src/app/api/feeds/route.ts) (blob `1560d93d1be2cc4a096f553a35f50de3fa1cf8c1`). Implementasi referensi memakai `rss-parser` dengan timeout 10000 ms, loop berurutan, dan cache memori 5 menit. Kegagalan per sumber dilewati tanpa dilaporkan. Generator Python sekarang mengambil sumber aktif secara berurutan, menggunakan timeout socket 10 detik (sebelumnya 6), anggaran pengambilan nominal 30 detik per URL (DNS sistem dapat menambah waktu), dan urutan alamat dari resolver sistem. Kegagalan tetap ditampilkan dan sumber berikutnya tetap diproses. Waktu total dapat bertambah dibanding versi paralel. Tombol Perbarui feed selalu melakukan pengambilan ulang; cache SQLite tetap digunakan, bukan cache memori atau filter lima hari dari proyek referensi. Tidak memerlukan Node.js. Referensi tidak menunjukkan teknik bypass Cloudflare khusus.

Untuk memeriksa koneksi nyata pada komputer yang menjalankan aplikasi, gunakan perintah berikut dari root proyek:

```powershell
uv run python diagnose_feeds.py
uv run python diagnose_feeds.py --source "Security Week"
uv run python diagnose_feeds.py --data-dir "D:/CyberBlitzData"
```

Skrip menggunakan transport dan parser yang sama, membaca konfigurasi aktif tanpa mengubah database atau riwayat. Jika database belum ada, delapan feed awal dipakai. Hasil memuat status per sumber, jumlah artikel valid, ukuran XML, durasi, dan jenis kegagalan. Exit code 1 jika ada kegagalan. Jangan mengulang segera apabila sumber mengembalikan 429. TLS, batas ukuran, dan validasi SSRF/XXE tetap dipertahankan. Pengambilan berurutan bukan jaminan akses bila penerbit menolak klien.

### Kompatibilitas HTTP otomatis (v1.5)

Semua feed utama dan alternatif memakai User-Agent berikut (didefinisikan di `feeds.py`):

```text
Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36
```

Klik **Perbarui feed** sekali untuk menjalankan seluruh pengambilan otomatis. Tidak perlu mengatur User-Agent per sumber. Client menerima gzip dan identity dengan batas ukuran 2 MB sebelum dan setelah dekompresi, mempertahankan User-Agent pada redirect yang tervalidasi, serta mencoba ulang satu kali pada HTTP 502/503/504 non-Cloudflare tanpa Retry-After. Penolakan akses/challenge tidak memicu retry berulang. HTTP 429 dan respons gateway dengan Retry-After tidak memicu fallback. Pesan kegagalan TLS lebih spesifik. Tidak ada browser engine atau cookie sesi yang digunakan: User-Agent bukan jaminan akses apabila penerbit mewajibkan challenge JavaScript, autentikasi, atau kontrol lain. Impor XML tetap tersedia sebagai opsi cadangan, bukan bagian dari alur otomatis normal.

### Feed diblokir Cloudflare atau mengembalikan HTML

Cloudflare dapat mengembalikan halaman HTML challenge alih-alih RSS. Cyber Blitz mengenali header `cf-mitigated: challenge` sesuai [dokumentasi Cloudflare](https://developers.cloudflare.com/cloudflare-challenges/challenge-types/challenge-pages/detect-response/). HTTP 403/503 dengan header Server Cloudflare saja tidak dianggap bukti pasti challenge; HTTP 429 ditangani sebagai pembatasan laju, tanpa mencoba alternatif pada refresh tersebut. HTML yang bukan RSS/Atom ditolak; RSS/Atom yang keliru diberi Content-Type text/html diterima hanya jika lolos parsing XML aman.

**Opsi A — URL alternatif resmi (otomatis):** buka Pemilihan Isu > Kelola feed > Edit, lalu isi URL alternatif RSS/Atom yang disediakan penerbit. Simpan dan klik Perbarui feed. Jika URL utama gagal, aplikasi mencoba alternatif sekali (kecuali 429 atau respons gateway yang meminta penundaan melalui Retry-After). Jika berhasil, sumber tetap sama dan status menunjukkan URL alternatif serta alasan kegagalan utama. Kedua URL memakai validasi jaringan yang sama; tidak ada URL alternatif yang ditebak atau diisi otomatis.

**Opsi B — akses melalui browser (manual):** klik Buka feed pada sumber bermasalah. Bila penerbit meminta verifikasi, ikuti challenge normal di browser. Setelah RSS/Atom asli tersedia, simpan **respons XML mentah** (misalnya melalui Save As bila browser menyajikan XML asli, atau DevTools > Network > respons XML, lalu simpan sebagai `.xml`). Jangan menyimpan halaman challenge, halaman pembaca RSS dalam bentuk HTML, atau file HAR. Kembali ke Kelola feed > Impor XML, pilih file `.xml`, `.rss`, atau `.atom` maksimal 2 MB, lalu konfirmasi URL sumber XML untuk tautan relatif. Artikel ditambahkan ke sumber yang dipilih dan dideduplikasi; riwayat pemilihan tidak berubah. Tidak perlu menyalin cookie, token, atau kredensial browser. Status Impor XML menunjukkan waktu data lokal terakhir masuk, bukan keberhasilan refresh otomatis; kesalahan refresh terakhir tetap terlihat.

Jika browser juga tidak mendapat RSS asli, gunakan feed/API resmi yang diizinkan penerbit atau hubungi penerbit untuk meminta akses/allowlisting. Untuk feed yang dikelola sendiri, konfigurasi akses RSS yang sah di sisi Cloudflare lebih andal. Fitur ini tidak menjanjikan bypass semua challenge, tidak memecahkan CAPTCHA otomatis, tidak menyamarkan fingerprint, dan tidak menonaktifkan TLS. Jangan mencoba menghindari pembatasan akses atau laju yang ditetapkan penerbit.

### Penyimpanan lokal

`data/feeds.sqlite3` dibuat secara otomatis saat aplikasi dimulai. Berisi daftar feed, cache judul/URL/tanggal, relasi sumber, dan catatan pemilihan. Menghapus/nonaktifkan feed tidak menghapus riwayat. Deduplikasi berdasarkan URL yang dinormalisasi (fragment dan parameter pelacakan umum dihapus); artikel berbeda tentang kejadian yang sama tidak otomatis digabungkan. Tidak ada retensi otomatis atau reset riwayat. Untuk backup/migrasi, hentikan aplikasi lalu salin folder `data/` ke lokasi proyek baru; jangan menimpa database lama. Alternatif, gunakan lokasi stabil: `uv run python app.py --data-dir "D:/CyberBlitzData"`.

### Catatan upgrade historis v1.3 sampai v1.8

1. Hentikan aplikasi lama. Cadangkan folder `data/` (atau direktori yang ditentukan lewat `--data-dir`).
2. Ekstrak v1.9 ke folder baru. Salin folder `data/` lama ke folder proyek baru atau gunakan direktori eksternal yang sama; jangan menimpa database lama dengan database kosong.
3. Jalankan perintah uv di atas. Migrasi otomatis menambahkan kolom `fallback_url`, `last_method`, dan `primary_error` pada tabel feeds. Tidak menghapus atau reseed artikel, sumber, dan riwayat. Kolom baru awalnya kosong bila berasal dari v1.3. Upgrade dari v1.4 sampai v1.8 tidak memerlukan perubahan skema.
4. Uji menu Pemilihan Isu, lihat riwayat lama, dan atur URL alternatif hanya jika diperlukan. Master Word tidak berubah.

### Batas akses sumber

RSS/Atom publik melalui HTTP(S) port standar; alamat nonpublik dan multicast ditolak saat resolusi DNS dan redirect diperiksa ulang; koneksi menggunakan IP tervalidasi dengan verifikasi TLS untuk HTTPS. XML diparsing dengan rss-parser; batas 2 MB per feed, maksimal 100 entri awal per feed, pengambilan berurutan satu sumber pada satu waktu, timeout koneksi/baca dan batas redirect. Tidak menggunakan proxy lingkungan, feed autentikasi, atau pengambilan HTML artikel. Apabila jaringan organisasi mewajibkan proxy, fitur refresh perlu penyesuaian yang disetujui. Jangan menonaktifkan verifikasi TLS untuk mengatasi error. Ini tetap aplikasi lokal, bukan layanan produksi multiuser.

## API lokal (termasuk Settings v2.2.0)

- `POST /api/validate` — body JSON `{"markdown":"# Cyber Blitz\n..."}`. Respons 200 berisi edisi, tanggal, isu terurut, skor, dan prioritas. Respons 400 berisi `error` jika format salah.
- `POST /api/generate` — body JSON yang sama, respons berupa DOCX dengan `Content-Disposition`. Batas permintaan 512 KB (kecuali endpoint impor XML).
- `GET /api/feeds` — konfigurasi sumber dan artikel cache/riwayat.
- `POST /api/feeds/save` — `{ "id": null, "source": "Nama", "url": "https://example.org/feed", "is_active": true, "fallback_url": null }`; `id` numerik untuk mengedit.
- `POST /api/feeds/delete` — `{ "id": 1 }`; riwayat artikel tidak dihapus.
- `POST /api/feeds/refresh` — `{}`; hasil per sumber dan jumlah artikel baru.
- `POST /api/feeds/import` — `{ "id": 1, "xml_base64": "...", "base_url": "https://example.org/feed" }`; RSS/Atom mentah dikodekan Base64, maksimal 2 MB hasil decode; body JSON maksimal 3 MB. URL dasar opsional, default URL utama. Feed harus aktif. Tidak mengambil URL melalui jaringan.
- `POST /api/feeds/record` — `{ "ids": [1], "request_id": "UUID" }`; minimal satu ID artikel unik dan valid, tanpa batas jumlah isu di level aplikasi; idempotensi berdasarkan UUID. Batas ukuran body HTTP tetap berlaku.
- `GET /api/template`, `/api/example`, `/api/prompt`, `/api/guide` — teks referensi.
- `GET /api/ai-config` — model dan status ketersediaan API key (tanpa secret).
- `GET /api/settings` — pengaturan global dan metadata runtime Gemini tanpa API key.
- `POST /api/settings/save` — menyimpan template nama berkas, format tanggal, `temperature`, dan `topP` ke SQLite.
- `POST /api/settings/reset` — mengembalikan pengaturan ke nilai default.
- `POST /api/generate-markdown` — body JSON `{"prompt":"...", "metadata":{"edisi":"245", "tanggal":"2026-12-01"}}`; memanggil Gemini API dari backend dan mengembalikan `{ 'markdown': '...', 'model': '...', 'filename': '...' }`.

Contoh integrasi Python tanpa HTTP: `from engine.generate import generate_docx`. Gunakan `generate_docx(markdown, output_path)`.

## Struktur

```text
cyber-blitz-web/
  app.py                 Server HTTP lokal dan API
  feeds.py               RSS/Atom, cache, konfigurasi dan riwayat SQLite
  static/                HTML, CSS, JavaScript termasuk halaman Settings
  engine/                Generator DOCX, Gemini, SettingsStore dan master Word
  tests/
    README.md             Cara menjalankan unit test dan E2E
    python/              Seluruh unit test Python dan fixture
    javascript/          Seluruh unit test JavaScript
    e2e/                 Pengujian browser opsional
  docs/
    releases/            Release notes setiap versi
    guides/              Panduan editorial dan operasional
    development/         Progress dan catatan pengembangan
    superpowers/         Spesifikasi dan rencana implementasi
  data/                  Database lokal (dibuat saat runtime, tidak dikemas)
  .env.example           Contoh konfigurasi Gemini (tanpa secret)
  requirements.txt       Dependensi Python
  start-windows.bat      Peluncur Windows
  README.md              Panduan aplikasi web
  CHANGELOG.md           Riwayat perubahan aplikasi
```

## Pengujian

Pengujian unit Python:

```bash
uv run python -m unittest discover -s tests/python -t .
```

Pengujian JavaScript:

```bash
node --test tests/javascript/test_ai_generator.js tests/javascript/test_settings.js
node tests/javascript/test_clipboard.js
```

## Pengujian browser opsional

Pasang Playwright dan Chromium: `uv pip install playwright`, lalu `uv run playwright install chromium`. Jalankan `.venv\Scripts\python.exe tests\e2e\browser_e2e.py` pada Windows atau `.venv/bin/python tests/e2e/browser_e2e.py` pada Linux/macOS. Tes memakai server dan database sementara serta fixture RSS; tidak mengakses feed eksternal atau memanggil Gemini.


### Regresi v2.2.0 — Pengaturan global dan perapian proyek

- SettingsStore menggunakan tabel SQLite `settings` yang sudah ada; tidak ada migrasi skema.
- Pengaturan DOCX/Markdown filename template, format tanggal (`yyyy`, `MM`/`mm`, `dd`), Gemini temperature, dan topP dapat disimpan secara global.
- Endpoint Settings tidak mengekspos API key; model dan status key hanya metadata read-only dari `.env`.
- DOCX dan Markdown menggunakan filename template serta format tanggal yang sama dengan preview Settings.
- Seluruh tes Python dipindahkan ke `tests/python/`, JavaScript ke `tests/javascript/`, E2E ke `tests/e2e/`, release notes ke `docs/releases/`, panduan ke `docs/guides/`, dan progress ke `docs/development/`.

### Regresi v1.5

`uv run python -m unittest test_web test_feeds test_feed_recovery test_feed_http` (43 tes) dan `cd engine` lalu `uv run python -m unittest test_generate` (7 tes). Seluruh 50 tes lulus. Percobaan akses langsung delapan feed gagal pada resolusi DNS lingkungan pengujian; keberhasilan feed nyata belum terverifikasi. Browser E2E tidak dijalankan ulang pada rilis ini; tidak ada perubahan alur UI selain nomor versi.

### Regresi v1.6

`uv run python -m unittest test_gemini test_web test_feeds test_feed_recovery test_feed_http test_feed_compat test_rss_fixtures test_rss_parser_contract test_prompt_contract` (hasil v1.6: 50 tes web/feed) dan dari folder `engine`: `uv run python -m unittest test_generate` (7 tes). Total 57 lulus. Diagnostik langsung delapan feed: 0/8 berhasil akibat kegagalan DNS kode -3 di lingkungan pengujian, bukan bukti penolakan penerbit. Browser E2E tidak dijalankan ulang.

## Kustomisasi master Word (skema 3, template 2027)

Baca [panduan skema template 3](engine/PANDUAN_TEMPLATE.md). Master alir bawaan adalah `engine/template.docx`; salinan asli template yang diunggah ada di `engine/template_2027_source.docx`. Master skema 2 lama tersedia di `engine/template_v2.docx` dan master v1.2 di `engine/template_legacy.docx`; keduanya masih dapat dipakai lewat `--template` dan dideteksi otomatis. Validasi master dengan `uv run python engine/template_schema.py engine/template.docx`. Prototipe isu memakai rentang `{{issue_start}}`/`{{issue_end}}` dan rentang CVE opsional `{{cve_start}}`/`{{cve_end}}`; section break tidak boleh berada di dalam prototipe. Teks pada paragraf dan tabel alir menggantikan text box floating agar isu panjang tidak terpotong. Halaman panduan membaca asli dan halaman rubrik CVE dipertahankan statis.


### Regresi v1.9

- Web/feed: `python -m unittest test_web test_feeds test_feed_recovery test_feed_http test_feed_compat test_rss_parser_contract` — 58 tes ditemukan; 54 lulus dan 4 tes parser nyata dilewati karena package `rss-parser` tidak dapat diunduh pada lingkungan offline pengembangan. Keempat tes tersebut akan berjalan setelah dependensi dipasang dari PyPI.
- Engine DOCX: `python -m unittest discover -s engine -p 'test_*.py'` — 16 tes lulus.
- JavaScript: `node --check static/app.js` dan `node --check static/feeds.js` — lulus.
- Total: 70 lulus, 4 dilewati. Uji fetcher memakai HTTP server lokal dan fixture; akses langsung ke delapan feed eksternal dan hosting dari perangkat lain belum diverifikasi.


### Regresi v1.9.2 — UUID fallback clipboard

- Web/feed: `python -m unittest test_web test_feeds test_feed_recovery test_feed_http test_feed_compat test_rss_fixtures test_rss_parser_contract` — 60 tes ditemukan; 56 lulus dan 4 tes parser nyata dilewati karena package tidak tersedia pada lingkungan offline. Engine DOCX: 16 tes lulus. Total Python: 72 lulus, 4 dilewati.
- JavaScript: `node --check static/clipboard.js`, `node --check static/app.js`, `node --check static/feeds.js`, dan `node test_clipboard.js` — lulus; helper clipboard memiliki 8 tes Node. Smoke test lintas-runtime memastikan UUID hasil JavaScript diterima backend SQLite.
- Browser E2E fallback ditambahkan pada `browser_e2e.py`, tetapi percobaan menjalankannya dengan Chromium sistem diblokir kebijakan lingkungan (`ERR_BLOCKED_BY_ADMINISTRATOR` saat navigasi localhost). Karena itu, alur browser aktual belum terverifikasi di lingkungan ini; jalankan di komputer lokal pengguna.


### Regresi v1.9.3 — Isu tanpa batas maksimal dan keluaran Markdown

- Web/feed/prompt: `uv run python -m unittest test_gemini test_web test_feeds test_feed_recovery test_feed_http test_feed_compat test_rss_fixtures test_rss_parser_contract test_prompt_contract` — 65 tes ditemukan; 61 lulus dan 4 tes integrasi parser nyata dilewati karena package tidak tersedia pada lingkungan offline.
- Engine DOCX: `cd engine` lalu `uv run python -m unittest test_generate test_template_schema` — 18 tes lulus. Total Python: 79 lulus, 4 dilewati.
- JavaScript: `node --check static/app.js`, `node --check static/feeds.js`, `node --check static/clipboard.js`, dan `node test_clipboard.js` — sintaks lulus dan 8 tes clipboard lulus.
- Contoh delapan isu berhasil diekspor ke DOCX 10 halaman dan diperiksa secara visual melalui LibreOffice: tiga sorotan utama, delapan baris daftar isu, delapan pembahasan, serta Panduan Membaca tetap tampil. Browser E2E belum dapat dijalankan karena executable Chromium Playwright tidak tersedia pada lingkungan pengujian.


## v2.1.0 — Integrasi Google Gemini API

- Mengganti Puter.js dengan Google Gemini REST API pada backend Python melalui endpoint `generateContent`.
- Mengatur `GEMINI_API_KEY` dan `GEMINI_MODEL` di `.env`; model default `gemini-3.8-flash`. API key tidak dikirim ke browser.
- Mengirim API key melalui header `x-goog-api-key`, memproses respons kandidat Gemini, dan mengabaikan bagian `thought`.
- Menambahkan `POST /api/generate-markdown`; output harus lolos parser Cyber Blitz sebelum browser mengunduh `.md`.
- Menolak prompt yang diblokir, respons kosong, output terpotong karena `MAX_TOKENS`, atau dokumen tidak valid. Riwayat tetap dicatat setelah unduhan dan dapat di-retry tanpa mengulang Gemini.
- Menghapus Puter.js CDN dan CSP pihak ketiga. Tidak ada perubahan SQLite, feed, template Word, atau dependensi Python.
- Panggilan Gemini aktual membutuhkan API key Google AI Studio dan internet; pengujian otomatis menggunakan transport HTTP tiruan.

---

## v2.0.0 — Generate Markdown dengan Gemini melalui Puter.js

- Menambahkan tombol **Generate .md menggunakan Gemini** tepat di bawah tombol salin instruksi pada menu Pemilihan Isu.
- Menggunakan Puter.js v2 dan `puter.ai.chat()` dengan streaming; model default `gemini-4-neon` (ID Puter `google/gemini-4-neon`) dapat diubah melalui `PUTER_MODEL` di `.env`.
- Hasil diperiksa sebagai dokumen Cyber Blitz Markdown, lalu diunduh otomatis sebagai `.md`.
- Riwayat isu dicatat setelah unduhan dimulai; jika pencatatan gagal, pengguna dapat mencoba menyimpan riwayat lagi tanpa mengulang panggilan Gemini.
- Penggunaan AI membutuhkan akun Puter dan mengikuti kuota/User-Pays akun pengguna. Prompt, template, dan metadata isu terpilih dikirim ke Puter dari browser.


### v2.0.1 — Penanganan error Puter.js

- Memperbaiki tampilan error `[object Object]` ketika Puter.js mengembalikan objek error terstruktur.
- Membaca pesan dari `message`, `error`, `detail`, `description`, `reason`, `cause`, `response`, `body`, dan `result`; kode serta status HTTP ditampilkan bila tersedia.
- Menangani objek bersarang dan referensi melingkar dengan aman. Nilai prompt, token, cookie, dan payload sensitif tidak dicetak sebagai fallback diagnostik.
- Menambahkan pengujian untuk error pada stream, Promise rejection berbentuk objek, error bersarang, dan payload tanpa pesan yang dikenal.

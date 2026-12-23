# Changelog

## [2.4.0] — 2026-12-23

- Replace the DOCX export with an editable, self-contained HTML bulletin based on Format CB 2027; export to PDF through the browser print dialog.
- Save edits in the browser per edition and allow downloading the edited HTML.
- Show an optional CVE assessment per issue with a severity label derived from CVSS.
- Rename setting `docx_filename_template` to `html_filename_template`; stored custom values are migrated.
- `POST /api/generate` now returns JSON instead of a DOCX file.
- Make priority scores in the bulletin clickable (1/2/3); recalculate totals, priority labels, issue order, and Sorotan Utama on change.
- Add per-box text sizing controls (A−/A+) in the bulletin editor.
- Fit each issue to one A4 page automatically, splitting overflow onto continuation pages and warning when an issue still exceeds one page.
- Tighten AI prompt guidance with per-section length limits for one-page issues, and raise the Sorotan character limit from 150 to 250.
- Fix the Byparr fallback: reuse its User-Agent, give it a separate time budget, keep cookies across redirects, and report why it failed.

## [2.3.0]

- Add global Markdown document editor with persistent SQLite overrides and Save/Cancel modal.
- Add circular stage progress dock and per-source RSS refresh progress.
- Increase default Gemini read timeout to 600 seconds; configurable via `.env`, HTTP 504 on read timeout, no automatic retry.
- Preserve synchronized editorial instructions and existing schema 2.


## [2.2.0] — 2026-12-01

### Added
- Menambahkan halaman Pengaturan sebagai menu ketiga pada aplikasi.
- Menyimpan pengaturan global pada tabel SQLite `settings` yang sudah tersedia: template nama DOCX/Markdown, format tanggal, Gemini `temperature`, dan `topP`.
- Menambahkan preview nama file, validasi placeholder, dan tombol reset ke nilai default.
- Menampilkan model Gemini aktif dan status konfigurasi API key secara read-only tanpa mengekspos secret.
- Menambahkan endpoint `GET /api/settings`, `POST /api/settings/save`, dan `POST /api/settings/reset`.
- Menambahkan placeholder nama file `{date}`, `{yyyy}`, `{mm}`, `{dd}`, dan `{edition}`; format tanggal mendukung `yyyy`, `MM`/`mm`, dan `dd`.
- Menambahkan unit test SettingsStore, format tanggal, nama file, endpoint, dan preview JavaScript.
- Merapikan struktur proyek: tes di `tests/`, release notes di `docs/releases/`, panduan di `docs/guides/`, dan progres di `docs/development/`.

### Changed
- Nama file DOCX dan Markdown sekarang mengikuti pengaturan global SQLite.
- Parameter `temperature` dan `topP` dari Settings diteruskan ke Gemini `generateContent`.
- Markdown generator menggunakan nama file yang dihitung backend agar preview dan hasil unduhan konsisten.
- Memperbarui README, Panduan, CHANGELOG, dan release notes untuk struktur folder baru.

### Security
- API key Gemini tetap hanya dibaca dari `.env`, tidak disimpan di SQLite, dan tidak pernah dikirim ke browser.
- Validasi template menolak path separator, karakter nama file terlarang, placeholder tidak dikenal, ekstensi salah, dan format tanggal tidak lengkap.
- Pengaturan yang diterima API dibatasi pada allowlist; nilai Gemini dibatasi 0–1.

### Compatibility
- Tidak ada perubahan skema SQLite atau migrasi database.
- Folder `data/` lama tetap dapat digunakan.
- Template Word skema 2, format Markdown, RSS/Atom, riwayat isu, dan unlimited issue selection tetap dipertahankan.

### Testing
- Pengujian mencakup persistensi settings lintas instance, reset, date formatting, safe filename rendering, DOCX filename, Markdown filename, Gemini generationConfig, API key redaction, dan JavaScript preview.
- Pengujian regresi penuh dicatat pada release notes v2.2.0.

---


## v2.1.0 — Integrasi Google Gemini API (2026-12-01)

### Perubahan
- Mengganti integrasi generasi Markdown dari Puter.js menjadi Google Gemini API langsung melalui backend Python.
- Menambahkan `engine/gemini.py` untuk membaca konfigurasi, memanggil endpoint `generateContent`, memproses kandidat respons, dan memvalidasi hasil menggunakan parser Cyber Blitz.
- Menggunakan `requests` yang sudah tersedia; tidak menambah dependensi Python.
- Menambahkan `GEMINI_API_KEY` dan `GEMINI_MODEL` pada `.env`; model default `gemini-3.8-flash`. Variabel `MODEL` diterima sebagai alias kompatibilitas.
- API key dikirim melalui header `x-goog-api-key` dan tidak pernah diekspos pada HTML, JavaScript, endpoint konfigurasi, atau pesan error.
- Memperbarui `/api/ai-config` agar mengembalikan model dan status konfigurasi tanpa secret, serta menambahkan `POST /api/generate-markdown` untuk pemanggilan Gemini server-side.
- Menghapus Puter.js CDN, integrasi `puter.ai.chat()`, dan izin CSP untuk domain Puter.
- Tombol **Generate .md menggunakan Gemini** tetap berada di bawah tombol **Salin instruksi AI + isu pilihan**. Alur unduhan `.md` dan pencatatan riwayat SQLite tetap dipertahankan.
- Menolak prompt yang diblokir, respons kosong, output terpotong karena batas token, dan dokumen yang tidak lolos validasi Markdown Cyber Blitz.
- Memperbarui README, Panduan, Progress, dan release notes.

### Keamanan dan kompatibilitas
- API key hanya berada di backend `.env`; `.env` tetap diabaikan Git dan tidak dimasukkan ke paket rilis.
- Tidak ada perubahan skema SQLite, format Markdown, pemilihan isu tanpa batas maksimal, template Word skema 2, atau konfigurasi host `0.0.0.0:9000`.
- Prompt dan metadata isu dikirim ke Google Gemini API dari server. Feed cache tetap hanya menyediakan metadata, bukan isi artikel penuh.
- Karena server belum memiliki autentikasi, akses ke port 9000 harus dibatasi ke jaringan tepercaya agar pengguna lain tidak dapat menghabiskan kuota API key.

### Pengujian
- Unit test Gemini memeriksa model default/override, API key hilang, header autentikasi, struktur request, HTTP error, safety block, respons kosong, output MAX_TOKENS, filter thought part, dan validasi dokumen.
- Tes endpoint web memeriksa konfigurasi tanpa kebocoran key, endpoint generate, error konfigurasi, CSP tanpa Puter, dan kompatibilitas hosting.
- Tes JavaScript memeriksa request same-origin, parsing error, validasi respons, normalisasi Markdown, dan unduhan.
- Panggilan Gemini aktual memerlukan API key pengguna dan koneksi internet; pengujian otomatis menggunakan transport HTTP tiruan.
- Hasil verifikasi: 85 tes web/feed/Gemini dijalankan (81 lulus, 4 dilewati); 18 tes engine DOCX lulus (total Python 99 lulus, 4 dilewati); 17 tes JavaScript lulus. `node --check` dan `py_compile` lulus. Smoke test server lokal mengonfirmasi konfigurasi tanpa key, CSP same-origin, dan error 503 yang aman saat key belum diatur.

---

## [2.0.1] — 2026-12-01

### Fixed
- Memperbaiki pesan kegagalan Generate Markdown yang sebelumnya tampil sebagai `[object Object]` ketika Puter.js mengembalikan objek error, bukan string atau instance `Error`.
- Error dari stream chunk dan Promise rejection kini dinormalisasi menjadi pesan yang dapat dibaca.

### Changed
- Menambahkan formatter diagnostik untuk membaca `message`, `error`, `detail`, `description`, `reason`, `cause`, `response`, `body`, `result`, kode error, dan status HTTP.
- Menangani objek bersarang serta circular reference tanpa menyebabkan error tambahan.
- Fallback diagnostik hanya menampilkan nama field yang aman; nilai prompt, token, cookie, request, dan payload tidak dicetak.
- Notifikasi antarmuka menampilkan detail error terstruktur agar pengguna dapat membedakan masalah autentikasi, model, kuota, provider, dan jaringan jika informasi tersebut diberikan Puter.

### Testing
- JavaScript: 14 tes AI generator dan 8 tes clipboard lulus.
- Python: 87 tes lulus dan 4 tes integrasi parser dilewati karena package parser nyata tidak tersedia pada lingkungan offline.
- Panggilan Puter/Gemini aktual tetap memerlukan verifikasi pada browser berinternet dengan akun Puter.

---

## [2.0.0] — 2026-12-01

### Added
- Menambahkan tombol **Generate .md menggunakan Gemini** tepat di bawah **Salin instruksi AI + isu pilihan** pada menu Pemilihan Isu.
- Mengintegrasikan Puter.js v2 melalui CDN dan `puter.ai.chat()` dengan streaming response.
- Menambahkan konfigurasi model melalui `.env` (`PUTER_MODEL`), dengan default `gemini-4-neon` dan normalisasi ke ID Puter `google/gemini-4-neon`.
- Menambahkan endpoint `GET /api/ai-config` untuk menyampaikan model aktif ke browser tanpa mengekspos kredensial.
- Menambahkan validasi hasil Markdown, pembuatan nama berkas, unduhan otomatis `.md`, status proses, dan pesan error.

### Changed
- Riwayat pemilihan isu untuk aksi Gemini dicatat setelah hasil Markdown valid dan unduhan dimulai.
- Jika pencatatan riwayat gagal setelah berkas terunduh, tombol retry mengulang pencatatan SQLite tanpa memanggil Gemini kembali.
- Content Security Policy mengizinkan SDK dan koneksi layanan Puter yang diperlukan.
- README, Panduan, dan Progress diperbarui untuk autentikasi Puter, User-Pays, konfigurasi model, serta alur Generate Markdown.

### Security / Privacy
- Tidak ada API key Puter/Gemini yang disimpan di server atau `.env`; `.env` hanya menyimpan ID model.
- Prompt editorial, template, dan metadata isu pilihan dikirim langsung dari browser ke Puter. Pengguna harus memastikan bahan yang dikirim boleh diproses layanan eksternal.
- Penggunaan AI mengikuti akun/kuota Puter milik pengguna.

### Testing
- Suite web/feed/prompt: 73 tes (69 lulus, 4 dilewati karena package parser nyata tidak tersedia offline); engine DOCX: 18 tes lulus. Total Python: 87 lulus, 4 dilewati.
- JavaScript: 8 tes clipboard dan 9 tes AI generator lulus; `node --check` untuk seluruh skrip frontend lulus.
- Smoke test server port 9000: `/api/ai-config` mengembalikan `google/gemini-4-neon`, Puter SDK/helper/feed script terurut, dan `/ai-generator.js` merespons HTTP 200.
- Browser E2E dicoba dengan Chromium sistem, tetapi navigasi localhost diblokir kebijakan lingkungan (`ERR_BLOCKED_BY_ADMINISTRATOR`). Panggilan Puter/Gemini langsung masih perlu diuji pada browser berinternet dengan akun Puter.

---

 Cyber Blitz Web Generator

## [1.9.3] — 2026-12-01

### Changed
- Menghapus batas maksimal enam isu pada menu Pemilihan Isu, API pencatatan riwayat SQLite, validasi Markdown, dan generator DOCX. Setiap edisi tetap wajib memuat minimal satu isu.
- Label jumlah pilihan kini menampilkan jumlah dinamis tanpa penyebut batas; checkbox tetap aktif selama pemilihan berlangsung.
- Seluruh isu pilihan dikirim ke instruksi AI, seluruh isu dipertahankan pada Daftar Isu dan Pembahasan, dan hingga tiga isu dengan skor tertinggi tetap ditampilkan sebagai Sorotan Utama.
- Instruksi AI kini mewajibkan satu dokumen Markdown lengkap yang siap disimpan sebagai berkas `.md`, tanpa pagar kode atau penjelasan di luar dokumen.

### Testing
- Menambahkan regresi tujuh isu pada riwayat SQLite dan API, delapan isu pada parser dan DOCX, tiga kartu Sorotan Utama, serta kontrak prompt AI dan UI.
- Verifikasi: 65 tes web/feed/prompt ditemukan (61 lulus, 4 dilewati), 18 tes engine lulus, dan 8 tes clipboard JavaScript lulus. Contoh delapan isu dirender menjadi DOCX 10 halaman dan diperiksa secara visual.
- Batas ukuran request HTTP tetap dipertahankan sebagai perlindungan transport; tidak ada batas jumlah isu pada aturan produk. Browser E2E belum dapat dijalankan karena executable Chromium Playwright tidak tersedia pada lingkungan pengujian.

## [1.9.2] — 2026-12-01

### Fixed
- Memperbaiki error `ID penyalinan tidak valid` setelah instruksi AI berhasil disalin. Penyebabnya adalah fallback frontend `cb-...` bukan UUID, sedangkan backend mensyaratkan UUID standar.
- Memusatkan pembuatan ID penyalinan pada `CBClipboard.requestId()`: gunakan `crypto.randomUUID()` bila tersedia, fallback ke `crypto.getRandomValues()` dengan bit version/variant UUID v4 yang benar, dan fallback kompatibilitas `Math.random()` jika Web Crypto tidak tersedia.
- Frontend pemilihan isu kini selalu mengirim UUID v4 yang dapat diterima `uuid.UUID()` di backend. Mekanisme idempotensi SQLite tetap dipertahankan; retry tidak menghitung riwayat dua kali.

### Changed
- Label versi antarmuka, README, Panduan, dan dokumentasi progres diperbarui ke v1.9.2. Tidak ada perubahan skema database, API, clipboard permission, parser RSS, atau generator DOCX.

### Testing
- `node test_clipboard.js`: 8 tes lulus, termasuk randomUUID native, getRandomValues, fallback saat Web Crypto tidak tersedia, serta saat API Web Crypto tersedia tetapi melempar error; seluruh fallback memenuhi pola UUID v4. Smoke test lintas-runtime juga membuktikan UUID yang dihasilkan JavaScript diterima `FeedStore.record()` dan menaikkan `selected_count`.
- Uji regresi Python, engine DOCX, dan sintaks JavaScript dijalankan sebelum rilis. Browser E2E aktual pada HTTP LAN tetap perlu diuji di komputer pengguna.

Catatan perubahan per rilis. Versi generator web dan master Word dipisahkan; master Word v1.2 digunakan hingga v1.6; v1.7 memakai master baru pengguna (skema 2). Tanggal mengikuti catatan progres proyek. Format mengikuti kategori Added, Changed, Fixed, Security, dan Testing.

## [1.9.1] — 2026-12-01

### Fixed
- Memperbaiki tombol salin instruksi AI standar dengan memuat prompt dan template sebelum klik, sehingga fetch tidak menghilangkan aktivasi pengguna.
- Menambahkan fallback salin sinkron melalui `document.execCommand('copy')` untuk browser HTTP/LAN yang tidak menyediakan Clipboard API.
- Menambahkan dialog salin manual dengan pilihan teks otomatis, tombol pilih semua, coba salin otomatis lagi, dan konfirmasi.
- Riwayat isu pilihan hanya dicatat setelah penyalinan otomatis berhasil atau pengguna mengonfirmasi penyalinan manual.
- Menambahkan fallback request ID ketika `crypto.randomUUID()` tidak tersedia pada origin non-secure.

### Security / Compatibility
- Menambahkan `Permissions-Policy` untuk mengizinkan clipboard hanya pada origin sendiri.
- Mendokumentasikan bahwa Clipboard API modern memerlukan secure context; HTTPS diperlukan untuk akses API penuh dari alamat IP LAN.

### Testing
- Menambahkan pemeriksaan asset clipboard dan Permissions-Policy, 3 tes Node untuk helper, serta skrip browser E2E untuk alur fallback manual dan pencatatan riwayat. Browser E2E belum dapat dijalankan di lingkungan pengembangan karena navigasi localhost diblokir kebijakan Chromium.


## [1.9.0] — 2026-12-01

### Changed
- Pengambilan feed beralih ke `requests==2.32.5`; parsing beralih ke Python `rss-parser==4.4.1` (import `rss_parser`). Bytes `response.content` diproses tanpa decode manual untuk mempertahankan deklarasi encoding XML.
- Dukungan parser meliputi RSS 2.0/0.9x, Atom 1.0, dan RSS 1.0 RDF. Normalisasi mempertahankan URL canonical, GUID tidak menggantikan URL artikel, tanggal RSS/Atom/RDF, `xml:base`, dan tautan Atom `rel=alternate`.
- Adapter `requests` menggunakan `urllib3>=2.2,<3` untuk koneksi ke IP publik yang telah divalidasi, sambil mempertahankan Host header, TLS SNI, dan verifikasi hostname sertifikat. Redirect tetap divalidasi ulang; proxy environment tidak digunakan.
- Server default tetap `0.0.0.0:9000`. Peluncur Windows menggunakan uv dan secara eksplisit menjalankan host/port tersebut.
- README, Panduan, label versi UI, dan catatan lisensi diperbarui.

### Security
- Pengamanan DNS/IP pinning, validasi URL/redirect, TLS verification, batas 2 MB, timeout, dan deteksi Cloudflare/429 tetap berlaku.
- `rss-parser` menolak deklarasi DTD/entity eksternal. Dependensi `defusedxml` tidak lagi diperlukan pada jalur parsing feed.
- `rss-parser` 4.4.1 berlisensi GPL-3.0; kewajiban lisensi perlu ditinjau sebelum redistribusi aplikasi. Requests berlisensi Apache-2.0.
- Bind `0.0.0.0:9000` menerima koneksi dari semua interface; tetap gunakan firewall dan jaringan tepercaya. Aplikasi belum memiliki autentikasi/RBAC/audit log.

### Testing
- Tes transport menggunakan HTTP server lokal menguji User-Agent, Host header, gzip, redirect, retry terbatas, 429, Cloudflare Challenge, validasi redirect privat, dan pengabaian proxy environment.
- Tes kontrak parser nyata (`test_rss_parser_contract.py`) berjalan bila package terpasang. Pada lingkungan pengembangan offline saat ini package tidak dapat diunduh karena DNS PyPI gagal, sehingga empat tes integrasi parser nyata dilewati; adapter parser diuji dengan model fixture. Pasang dependensi dari PyPI melalui uv pada komputer lokal untuk menjalankan tes tersebut.
- Regresi API/feed: 54 lulus, 4 dilewati; engine DOCX diuji terpisah. Uji akses feed eksternal aktual dan deployment jaringan pengguna belum dilakukan.

## [1.8.0] — 2026-12-01

### Changed
- Server default bind ke `0.0.0.0` dan port `9000`; `--host`, `--port`, dan `--allowed-hosts` dapat dikonfigurasi. Environment variable `CB_ALLOWED_HOSTS` juga didukung.
- Validasi Host menerima alamat IP literal (untuk akses lokal/LAN/hosting berbasis IP), localhost, dan hostname DNS yang diizinkan secara eksplisit. Hostname DNS lain ditolak untuk mengurangi risiko DNS rebinding.
- Peluncur Windows, label versi UI, README, dan Panduan diperbarui.

### Security
- Bind ke `0.0.0.0` membuka listener pada seluruh interface jaringan. Aplikasi tetap belum memiliki autentikasi, RBAC, atau audit log; dokumentasi menegaskan penggunaan pada jaringan tepercaya atau di belakang reverse proxy TLS + autentikasi, dengan firewall dan allowlist hostname.
- Pemeriksaan Origin dan kontrol ukuran request tetap berlaku. Tidak ada perubahan feed, parser, database, master Word, atau format Markdown.

### Testing
- Baseline v1.7: 66 tes lulus. Empat tes konfigurasi server/validasi Host ditambahkan; total 70 tes lulus. Sintaks JavaScript lulus. Pengujian jaringan eksternal dan deployment publik tidak dilakukan.

### RSS parser note
- `rss-parser` adalah paket Node.js, bukan modul Python. README menjelaskan alternatif Python `feedparser` dan perbedaan parser vs transport HTTP. Belum mengganti `defusedxml` karena error DNS/TLS/HTTP/Cloudflare tidak dapat diperbaiki oleh library parsing.

## [1.7.0] — 2026-12-01

### Added
- `engine/template_schema.py`: resolusi 25 penanda, pemeriksaan bentuk tabel dan urutan, CLI validasi template.
- `engine/PANDUAN_TEMPLATE.md` dan `engine/template_legacy.docx` untuk kustomisasi dan kompatibilitas.
### Fixed
- Master baru pengguna memiliki 34 elemen dan dua section, sebelumnya ditolak karena pemeriksaan 33 elemen. Section break, header/footer, gambar, serta konten statis dipertahankan; tidak membuat page break ganda di awal pembahasan.
- Prototipe paragraf Analisis kini dipakai secara langsung, bukan prototipe Kaitan dengan Indonesia.
### Testing
- Baseline 57 tes lulus; 66 tes setelah perubahan, pemeriksaan JS lulus. Contoh tiga isu lima halaman diperiksa dengan LibreOffice. Seluruh 10 aset media master baru dipertahankan. Microsoft Word desktop/browser belum diuji ulang. Generator tidak melakukan tanda tangan elektronik; gambar blok tanda tangan berasal dari master.

## [1.6.0] — 2026-12-01

### Changed
- Adaptasi pola loop berurutan dari `cyber-blitz-tools/src/app/api/feeds/route.ts`; sumber berikutnya tetap diproses saat satu sumber gagal. Timeout socket 10 detik, anggaran pengambilan nominal 30 detik, urutan alamat mengikuti resolver sistem.
- Pertahankan User-Agent, gzip, retry terbatas, cache SQLite, dan fallback resmi dari versi sebelumnya. Tidak menyalin perilaku referensi yang menyembunyikan error atau membatasi data lima hari.
- Parsing tautan relatif dengan `xml:base` dan fallback tanggal saat field tanggal pertama tidak valid.

### Added
- `diagnose_feeds.py`: diagnostik live read-only berdasarkan konfigurasi database atau feed awal, filter sumber, hasil per sumber dan exit code.
- Diagnostik DNS, TLS, HTTP, XML, dan koneksi lebih spesifik.

### Security
- Validasi SSRF, DNS pinning, TLS, redirect, batas ukuran dan XML aman tetap. Tidak ada bypass challenge, perubahan dependensi, atau perubahan skema SQLite.

### Testing
- Baseline 50 tes lulus, 7 tes kompatibilitas tambahan lulus (57 total); pemeriksaan JS lulus. Diagnostik live 0/8 karena DNS gagal di lingkungan pengujian. Browser E2E belum diuji ulang; master Word dan engine tidak berubah.

## [1.5.0] — 2026-12-01

### Changed
- User-Agent HTTP default menjadi string Chrome/159 Windows yang diberikan pengguna, untuk semua URL utama dan alternatif.
- Dukungan gzip dengan batas ukuran sebelum dan sesudah dekompresi; RSS/Atom valid yang keliru dilabeli text/html tetap diproses.
- Retry maksimal sekali pada 502/503/504 non-Cloudflare tanpa Retry-After; pesan kesalahan TLS lebih informatif.
- README, Panduan, progress dan label versi diperbarui. Tidak ada dependensi, perubahan skema database, atau perubahan engine Word.

### Security
- Validasi URL, DNS/IP pinning, TLS, redirect dan XML aman tetap berlaku. HTTP 429 dan gateway dengan Retry-After tidak memicu retry/fallback. Tidak ada otomatisasi challenge atau sesi browser.

### Testing
- Baseline 38 tes lulus, 12 tes transport tambahan lulus (50 total). Pengambilan langsung delapan feed gagal pada DNS lingkungan uji; belum terverifikasi pada penerbit nyata. Browser E2E belum diuji ulang.

## [1.4.0] — 2026-12-01

### Added
- Diagnostik Cloudflare Challenge berdasarkan header `cf-mitigated: challenge`; pesan untuk HTTP 403/503 melalui Cloudflare, HTML, dan HTTP 429.
- URL RSS/Atom alternatif resmi opsional per sumber; fallback otomatis satu kali jika pengambilan utama gagal, kecuali HTTP 429. URL alternatif tidak disediakan otomatis.
- Buka feed di browser dan impor file RSS/Atom mentah (2 MB) setelah akses normal/verifikasi oleh pengguna.
- Status metode pengambilan terakhir (utama, alternatif, impor XML) dan diagnostik kegagalan utama; endpoint `POST /api/feeds/import`.
- Migrasi skema SQLite aditif untuk tiga kolom baru; riwayat dan cache v1.3 dipertahankan.
- CHANGELOG.md, dokumentasi pemulihan feed dan panduan upgrade.

### Changed
- README root, Panduan.md dan handover disesuaikan dengan fitur baru.
- Tampilan Kelola feed dan ringkasan hasil refresh diperbarui. Generator DOCX, parser Markdown, prompt standar, prompt dengan isu, dan daftar feed awal tetap.

### Security
- Fallback menggunakan fetcher dengan DNS/IP pinning, validasi URL/redirect, verifikasi TLS dan batas respons yang sama. HTTP 429 tidak memicu fallback.
- Impor lokal memakai parser XML aman, validasi Base64 dan ukuran, serta validasi Host/Origin. Tidak menjalankan HTML/XML sebagai kode, tidak memakai cookie clearance atau CAPTCHA solver, tidak menyamarkan fingerprint. Tidak menjamin akses terhadap sumber yang ditolak penerbit.

### Testing
- Baseline 26 tes lulus; 12 tes pemulihan tambahan, total 38 lulus. Pemeriksaan sintaks JS lulus.
- E2E browser belum terverifikasi (Chromium memblokir localhost); akses eksternal dan keberhasilan Cloudflare pada feed nyata belum terverifikasi. Fixture/mock digunakan untuk regresi.

## [1.3.0] — 2026-12-01

### Added
- Menu Pemilihan Isu RSS/Atom, delapan sumber awal, pengelolaan feed kustom, filter, pencarian, pagination, dan pilihan maksimal enam isu.
- Salin instruksi AI dengan isu pilihan, penanda pernah dipilih, riwayat persisten SQLite, deduplikasi URL, cache, dan token idempotensi.
- API feed, konfigurasi `--data-dir`, serta pengujian browser opsional.

### Security
- Validasi Host loopback, URL/DNS publik dan redirect, IP pinning, batas respons/timeout, TLS, dan `defusedxml` untuk XML.

### Testing
- 26 tes lulus; koneksi RSS eksternal dan browser E2E belum terverifikasi.

## [1.2.0] — 2026-11-30

### Changed
- Kembalikan gaya tabel v1.0 untuk daftar isu, rincian kerentanan, penilaian prioritas, arahan tindakan, dan rubrik penilaian.
- Pertahankan desain kartu sorotan, judul, label pembahasan, ringkasan v1.1; sesuaikan padding vertikal.

### Testing
- 12 tes lulus; contoh DOCX lima halaman diperiksa di LibreOffice.

## [1.1.0] — 2026-11-30

### Added
- `engine/design.py` untuk pengaturan desain Word.

### Changed
- Selaraskan master Word dengan pratinjau web: kartu sorotan, warna label, cakupan isu, judul, kotak ringkasan, dan tabel. Branding, parser dan struktur prototipe tetap.

### Testing
- 11 tes lulus; contoh DOCX lima halaman diperiksa di LibreOffice.

## [1.0.0] — 2026-11-30

### Added
- MVP web lokal: editor Markdown, impor/simpan, template, contoh, salin prompt, validasi, pratinjau, dan ekspor DOCX.
- Generator Python berbasis master Word, pengurutan prioritas, hyperlink internal dan eksternal, serta penyimpanan draf opsional di browser.

### Testing
- 9 tes lulus; pengujian browser E2E belum terverifikasi.

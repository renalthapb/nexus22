# Cyber Blitz - Markdown ke DOCX

Paket ini mengubah Markdown terstruktur menjadi dokumen Word Cyber Blitz memakai master alir **skema template 3**. Seluruh teks mengalir pada paragraf dan tabel Word normal sehingga isu panjang dapat berpindah halaman, jumlah isu tidak dibatasi, dan tidak ada teks yang terkurung floating text box. Identitas visual asli (logo, banner, footer, halaman panduan) dipertahankan. Tidak membutuhkan API AI, akses internet, Microsoft Word, atau LibreOffice untuk konversi. Python 3.10+ diperlukan. Word hanya untuk membuka atau mengedit hasilnya.

## Isi paket

| Berkas | Fungsi |
|---|---|
| `template.md` | Formulir Markdown kosong, salin untuk setiap edisi. |
| `template.docx` | Master alir skema 3 yang dipakai secara default. Kustomisasi mengikuti [PANDUAN_TEMPLATE.md](PANDUAN_TEMPLATE.md). |
| `template_v2.docx` | Master skema 2 sebelumnya; tetap didukung otomatis saat dipakai lewat `--template`. |
| `template_legacy.docx` | Master v1.2 untuk kompatibilitas mundur. |
| `template_2027_source.docx` | Salinan asli template 2027 yang diunggah pengguna, untuk referensi visual. |
| `assets/2027/` | Aset gambar dekoratif/banner hasil ekstraksi template 2027. |
| `build_template_2027.py` | Skrip pembangun ulang `template.docx` dari aset 2027. |
| `generate.py` | Parser, validator, dan generator DOCX; dapat diimpor sebagai modul. |
| `render_2027.py` | Renderer master alir skema 3. |
| `template_schema.py` | Resolver skema 3 dan fallback skema 2, sekaligus CLI validasi master. |
| `contoh.md` | Contoh valid dengan tiga isu ilustratif, termasuk blok Penilaian CVE. Bukan berita aktual. |
| `design.py` | Token warna dan fungsi tata letak Word; adaptasi gaya pratinjau web. |
| `prompt_ai.md` | Instruksi siap pakai bagi AI. |
| `requirements.txt` | Dependensi Python. |
| `tests/python/test_generate.py` | Pengujian parser, tahap render alir, jumlah isu tidak terbatas, dan CVE. |
| `tests/python/test_template_schema.py` | Pengujian validasi master skema 3, fallback skema 2, dan legacy. |

## Cara menggunakan

Ekstrak ZIP, buka terminal dalam folder tersebut, lalu:

```bash
python -m pip install -r requirements.txt
python generate.py contoh.md -o contoh-hasil.docx
```

Untuk edisi baru, salin `template.md` menjadi `edisi.md`, isi seluruh placeholder, dan gandakan blok mulai dari `## Judul isu` hingga `## Sumber rujukan` untuk setiap isu. Hapus bagian `### Penilaian CVE` bila isu tidak membahas kerentanan atau data CVE/CVSS tidak tersedia. Jangan menambah metadata, judul bagian, atau sintaks Markdown yang tidak didukung. Jalankan:

```bash
python generate.py edisi.md --validate
python generate.py edisi.md -o Cyber-Blitz.docx
```

Jika tidak menggunakan `-o`, berkas keluaran memiliki nama yang sama dengan input dan ekstensi `.docx`. Berkas keluaran yang sudah ada akan ditimpa. Untuk master kustom, tambahkan `--template path/ke/master.docx`.

## Aturan penilaian CVE dan jumlah isu

- Minimal satu isu, tanpa batas maksimal. Tiga isu teratas tetap menjadi Sorotan Utama; seluruh isu masuk Daftar Isu dan Pembahasan.
- Setiap isu dimulai pada halaman baru dan teks panjang mengalir lintas halaman.
- `### Penilaian CVE` hanya dirender bila isu membahas kerentanan dan sumber menyediakan identitas CVE atau skor CVSS. Jika tidak, bagian tersebut dihapus dari Word walaupun ada di Markdown. Alias lama `### Rincian kerentanan` tetap diterima.
- Skor CVSS menentukan label keparahan: 9.0-10.0 KRITIS, 7.0-8.9 TINGGI, 4.0-6.9 SEDANG, 0.1-3.9 RENDAH, 0.0 TIDAK ADA. CISA KEV dan EPSS ditampilkan sebagai konteks dan tidak mengubah skor prioritas lima aspek.

## Alur aplikasi

```python
from generate import generate_docx

markdown = open('edisi.md', encoding='utf-8').read()
jumlah_isu = generate_docx(markdown, 'Cyber-Blitz.docx')
```

Aplikasi dapat menyediakan editor Markdown atau formulir yang mengekspor Markdown dengan struktur yang sama. Panggil `parse_markdown(markdown)` untuk validasi sebelum memanggil `generate_docx`. Fungsi akan mengembalikan metadata dan daftar isu terurut; `ValueError` menandakan input tidak valid. Master kustom diberikan melalui argumen ketiga `generate_docx(markdown, path, template=Path(...))`. Untuk aplikasi web, gunakan direktori sementara dan nama file yang dibuat server untuk setiap request; terapkan batas ukuran input dan autentikasi sesuai kebutuhan. Generator tidak mengakses URL sumber atau menjalankan kode dari Markdown.

## Aturan pengisian

- Edisi maksimal 20 karakter dan tanggal format `YYYY-MM-DD`; nama hari dan bulan ditampilkan otomatis dalam bahasa Indonesia.
- Setiap edisi berisi minimal satu isu; tidak ada batas maksimal jumlah isu. Judul lengkap maksimal 180 karakter; judul singkat maksimal 85 karakter; sorotan maksimal 150 karakter. Jaga isi tetap proporsional (saran 2-4 poin perkembangan, 2-4 rekomendasi, 1-2 paragraf untuk setiap bagian naratif).
- Arahan tindakan harus salah satu dari `TANGANI SEGERA`, `TINDAK LANJUT`, `PANTAU`. Arahan dipilih analis, bukan otomatis ditentukan oleh skor.
- Cakupan: `INDONESIA`, `ASIA`, `GLOBAL`.
- Lima skor wajib diisi dengan angka 1, 2, atau 3. Total otomatis: 13-15 SANGAT TINGGI; 10-12 TINGGI; 5-9 SEDANG. Lihat Panduan Membaca pada Word untuk rubrik penilaian.
- Urutan isu otomatis berdasarkan total skor tertinggi; jika sama, urutan input dipertahankan. Hingga tiga isu dengan skor tertinggi (atau seluruh isu jika kurang dari tiga) menjadi Sorotan Utama; seluruh isu tetap masuk ke Daftar Isu dan Pembahasan.
- Bagian naratif menggunakan paragraf biasa, daftar menggunakan `- `, sumber menggunakan `[Judul](https://alamat)`. Dukungan inline terbatas pada `**tebal**`, `*miring*`, dan backtick untuk kode. Tidak mendukung gambar, HTML, tabel bebas, daftar bertingkat, atau Markdown umum lainnya.
- Penilaian CVE bersifat opsional. Jika bagian ini ada dan data CVE/CVSS tersedia, ketujuh kolom nilainya wajib diisi (nilai boleh "Belum tersedia"/"Belum diverifikasi"). Jika tidak ada CVE atau CVSS yang tersedia, seluruh bagian hilang dari keluaran Word.
- Tautan daftar isu menuju pembahasan masing-masing. Tautan sumber dapat diklik; validasi hanya memeriksa format URL, bukan kebenaran atau keterjangkauannya.
- Header, footer, kontak, gambar panduan membaca, dan halaman rubrik CVE berasal dari master. TLP:CLEAR tetap seperti master. Jangan masukkan catatan internal, data sensitif, atau materi dengan klasifikasi lebih ketat. Verifikasi isi dan persetujuan publikasi tetap tanggung jawab analis.
- Tiap isu dimulai pada halaman baru agar pembahasan tidak tercampur. Isi panjang berlanjut ke halaman berikutnya; elemen dekoratif dipertahankan sebagai gambar. Periksa hasil Word sebelum distribusi; panjang isi dan ketersediaan font dapat memengaruhi pagination.

## Uji

```bash
python -m unittest tests.python.test_generate
```

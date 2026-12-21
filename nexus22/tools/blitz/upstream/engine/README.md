# Cyber Blitz — Markdown ke HTML

Paket ini menghasilkan buletin HTML mandiri dengan desain Format CB 2027. Tidak membutuhkan API AI, akses internet, atau dependensi tambahan. Python 3.10+ diperlukan. Hasilnya dibuka, diedit, dan diekspor ke PDF melalui browser (Chrome atau Edge disarankan).

## Isi paket

| Berkas | Fungsi |
|---|---|
| `template.md` | Formulir Markdown kosong, salin untuk setiap edisi. |
| `generate.py` | Parser, validator dan antarmuka baris perintah. |
| `render_html.py`, `buletin.css`, `buletin.js`, `assets/` | Template buletin HTML. Kustomisasi mengikuti [PANDUAN_TEMPLATE.md](PANDUAN_TEMPLATE.md). |
| `contoh.md` | Contoh valid dengan tiga isu ilustratif. Bukan berita aktual. |
| `prompt_ai.md` | Instruksi siap pakai bagi AI. |
| `tests/python/test_generate.py` | Pengujian dasar parser dan hasil HTML. |

## Cara menggunakan

Ekstrak ZIP, buka terminal dalam folder tersebut, lalu:

```bash
python generate.py contoh.md -o contoh-hasil.html
```

Untuk edisi baru, salin `template.md` menjadi `edisi.md`, isi seluruh placeholder, dan gandakan blok mulai dari `## Judul isu` hingga sumber untuk setiap isu. Hapus seluruh bagian `### Rincian kerentanan` jika tidak relevan. Jangan menambah metadata, judul bagian, atau sintaks Markdown yang tidak didukung. Jalankan:

```bash
python generate.py edisi.md --validate
python generate.py edisi.md -o Cyber-Blitz.html
```

Jika tidak menggunakan `-o`, berkas keluaran memiliki nama yang sama dengan input dan ekstensi `.html`. Berkas keluaran yang sudah ada akan ditimpa.

## Alur aplikasi

```python
from pathlib import Path
from render_html import generate_html

markdown = open('edisi.md', encoding='utf-8').read()
Path('Cyber-Blitz.html').write_text(generate_html(markdown, 'Cyber-Blitz'), encoding='utf-8')
```

Aplikasi dapat menyediakan editor Markdown atau formulir yang mengekspor Markdown dengan struktur yang sama. Panggil `parse_markdown(markdown)` untuk validasi sebelum memanggil `generate_html`. Fungsi akan mengembalikan metadata dan daftar isu terurut; `ValueError` menandakan input tidak valid. Untuk aplikasi web, gunakan direktori sementara dan nama file yang dibuat server untuk setiap request; terapkan batas ukuran input dan autentikasi sesuai kebutuhan. Generator tidak mengakses URL sumber atau menjalankan kode dari Markdown.

## Aturan pengisian

- Edisi maksimal 20 karakter dan tanggal format `YYYY-MM-DD`; nama hari dan bulan ditampilkan otomatis dalam bahasa Indonesia.
- Setiap edisi berisi minimal satu isu; tidak ada batas maksimal jumlah isu. Judul lengkap maksimal 180 karakter; judul singkat maksimal 85 karakter; sorotan maksimal 150 karakter. Jaga isi tetap proporsional (saran 2–4 poin perkembangan, 2–4 rekomendasi, 1–2 paragraf untuk setiap bagian naratif).
- Arahan tindakan harus salah satu dari `TANGANI SEGERA`, `TINDAK LANJUT`, `PANTAU`. Arahan dipilih analis, bukan otomatis ditentukan oleh skor.
- Cakupan: `INDONESIA`, `ASIA`, `GLOBAL`.
- Lima skor wajib diisi dengan angka 1, 2, atau 3. Total otomatis: 13–15 SANGAT TINGGI; 10–12 TINGGI; 5–9 SEDANG. Lihat halaman Panduan Membaca untuk rubrik penilaian.
- Urutan isu otomatis berdasarkan total skor tertinggi; jika sama, urutan input dipertahankan. Hingga tiga isu dengan skor tertinggi (atau seluruh isu jika kurang dari tiga) menjadi Sorotan Utama; seluruh isu tetap masuk ke Daftar Isu dan Pembahasan.
- Bagian naratif menggunakan paragraf biasa, daftar menggunakan `- `, sumber menggunakan `[Judul](https://alamat)`. Dukungan inline terbatas pada `**tebal**`, `*miring*`, dan backtick untuk kode. Tidak mendukung gambar, HTML, tabel bebas, daftar bertingkat, atau Markdown umum lainnya. Rincian kerentanan diubah menjadi tabel otomatis dari tujuh kolom wajib jika bagian ini ada.
- Tautan daftar isu menuju pembahasan masing-masing. Tautan sumber dapat diklik; validasi hanya memeriksa format URL, bukan kebenaran atau keterjangkauannya.
- Header, footer, kontak, dan Panduan Membaca berasal dari master. TLP:CLEAR tetap seperti master. Jangan masukkan catatan internal, data sensitif, atau materi dengan klasifikasi lebih ketat. Verifikasi isi dan persetujuan publikasi tetap tanggung jawab analis.
- Tiap isu dimulai pada halaman baru agar pembahasan tidak tercampur. Isi panjang dapat berlanjut ke halaman berikutnya. Periksa hasil sebelum distribusi.

## Uji

```bash
python -m unittest tests.python.test_generate
```

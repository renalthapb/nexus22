# Panduan kustomisasi master Word — Skema template 3 (alir)

Generator memakai `engine/template.docx` sebagai master bawaan dengan **skema 3**: prototipe isu berupa satu rentang elemen Word yang dapat digandakan tanpa batas, dan seluruh isi ditulis pada paragraf/tabel alir sehingga dapat berpindah halaman tanpa terpotong floating text box.

Master lama dipertahankan sebagai rujukan:

| Berkas | Keterangan |
|---|---|
| `engine/template.docx` | Master alir skema 3 hasil `build_template_2027.py`, dipakai secara default. |
| `engine/template_2027_source.docx` | Salinan asli template 2027 yang diunggah pengguna, hanya untuk referensi visual. |
| `engine/template_v2.docx` | Master skema 2 generasi sebelumnya; masih didukung otomatis saat dipakai lewat `--template`. |
| `engine/template_legacy.docx` | Master v1.2 untuk kompatibilitas mundur. |
| `engine/assets/2027/` | Aset gambar dekoratif/banner yang diekstrak dari template 2027. |

Template kustom dapat berupa skema 3 maupun skema 2. Deteksi dilakukan dari keberadaan penanda `{{issue_start}}` di body; jika tidak ada, generator memakai resolver skema 2.

## Mengubah desain

1. Cadangkan master. Buka `engine/template.docx` di Microsoft Word, bukan `template.md`.
2. Sesuaikan header, footer, margin, latar, gambar statis, border, warna sel, dan jarak. Penambahan paragraf/gambar statis di luar prototipe didukung. Section break boleh berada sebelum `{{issue_start}}` atau sesudah `{{issue_end}}`, tetapi **tidak boleh** di dalam rentang prototipe isu (termasuk di antara `{{cve_start}}` dan `{{cve_end}}`).
3. Pertahankan penanda berikut pada body utama. Jangan mengganti nama placeholder, menduplikasi penanda, atau memindahkannya ke text box/header/footer. Placeholder boleh terpecah menjadi beberapa run oleh Word.
4. Simpan sebagai DOCX, jalankan validasi, buat contoh edisi, lalu tinjau Word pada komputer lokal.

```powershell
uv run python engine/template_schema.py engine/template.docx
uv run python engine/generate.py engine/contoh.md -o contoh-template.docx
```

Untuk memakai master kustom: `uv run python engine/generate.py edisi.md --template master-kustom.docx -o hasil.docx`. Di Python: `generate_docx(markdown, output, template=Path(...))`.

## Kontrak penanda skema 3

| Bagian | Penanda atau heading | Struktur |
|---|---|---|
| Metadata sampul | `{{edisi}}`, `{{tanggal}}` | Paragraf sampul (misalnya `EDISI {{edisi}} \| {{tanggal}}`) |
| Sorotan utama | Tabel 1 x 3 sebelum `{{issue_start}}` | Tiap sel berisi `{{judul_singkat}}`, `{{arahan}}`, dan `{{ringkasan}}`; generator mengisi 1-3 kartu sesuai jumlah isu |
| Daftar isu | Tabel 2 x 4 sebelum `{{issue_start}}` | Baris header + baris prototipe berisi `{{no}}`, `{{judul_singkat}}`, `{{arahan}}`, `{{prioritas}}`; generator menggandakan baris isu sesuai jumlah isu |
| Awal prototipe | `{{issue_start}}` | Paragraf penanda top-level; semua elemen sesudahnya hingga `{{issue_end}}` digandakan per isu |
| Identitas isu | `{{nomor}}`, `{{judul}}`, `{{arahan}}`, `{{prioritas}}`, `{{cakupan}}` | Tabel/paragraf di dalam prototipe |
| Ringkasan | `{{ringkasan}}` | Sel/paragraf alir di dalam prototipe |
| Perkembangan terkini | `{{perkembangan}}` | Sel/paragraf alir; daftar bullet diisi dari Markdown |
| Kaitan Indonesia | `{{kaitan_indonesia}}` | Sel/paragraf alir |
| Analisis | `{{analisis}}` | Sel/paragraf alir |
| Penilaian CVE (opsional) | `{{cve_start}}` ... `{{cve_end}}` dengan `{{cve}}` di dalamnya | Rentang yang dihapus seluruhnya bila isu tidak memuat data CVE/CVSS |
| Rekomendasi | `{{rekomendasi}}` | Sel/paragraf alir; daftar bullet diisi dari Markdown |
| Skor prioritas | `{{skor}}` | Tabel skor di dalam prototipe; lima aspek dan total diisi otomatis |
| Sumber | `{{sumber}}` | Paragraf alir di dalam prototipe |
| Akhir prototipe | `{{issue_end}}` | Paragraf penanda top-level penutup rentang prototipe |
| Panduan | Konten statis sesudah `{{issue_end}}` | Gambar panduan membaca asli dan halaman rubrik CVE dipertahankan apa adanya |

Urutan wajib: `{{issue_start}}` < `{{cve_start}}` < `{{cve_end}}` < `{{issue_end}}`. Seluruh placeholder yang dikenali skema 3: `{{edisi}}`, `{{tanggal}}`, `{{judul_singkat}}`, `{{arahan}}`, `{{ringkasan}}`, `{{no}}`, `{{prioritas}}`, `{{issue_start}}`, `{{issue_end}}`, `{{cve_start}}`, `{{cve_end}}`, `{{cve}}`, `{{nomor}}`, `{{judul}}`, `{{cakupan}}`, `{{perkembangan}}`, `{{kaitan_indonesia}}`, `{{analisis}}`, `{{rekomendasi}}`, `{{skor}}`, `{{sumber}}`. Placeholder asing ditolak saat validasi.

Tabel sorotan utama harus tepat 1 x 3 dan tabel daftar isu 2 x 4 tanpa sel gabungan. Tabel isi di dalam prototipe bebas tumbuh mengikuti teks. Elemen statis di dalam rentang prototipe ikut digandakan untuk setiap isu; elemen sebelum `{{issue_start}}` dan sesudah `{{issue_end}}` disalin sekali. Halaman pertama isu dimulai pada section setelah sampul; halaman panduan membaca dan rubrik CVE tetap statis.

## Aturan penilaian CVE

- Blok Penilaian CVE hanya dirender bila isu benar-benar membahas kerentanan dan sumber menyediakan identitas CVE atau skor CVSS. Jika Markdown memuat bagian tersebut tetapi semua nilai belum tersedia, blok dihapus dari DOCX.
- Skor CVSS 0-10 menentukan label keparahan: 9.0-10.0 KRITIS, 7.0-8.9 TINGGI, 4.0-6.9 SEDANG, 0.1-3.9 RENDAH, 0.0 TIDAK ADA. Versi CVSS yang didukung: 2.0, 3.0, 3.1, dan 4.0.
- CISA KEV dan EPSS ditampilkan sebagai konteks tambahan dan tidak mengubah lima aspek Penilaian Prioritas. Nilai EPSS menerima desimal 0-1 atau persen 0-100%.
- Alias Markdown lama `### Rincian kerentanan` tetap diterima, tetapi template dan panduan memakai `### Penilaian CVE`.

## Batas validasi

Validasi memastikan penanda unik dan lengkap, urutan rentang CVE, bentuk tabel sorotan/daftar isu, serta tidak adanya section break di dalam prototipe atau placeholder asing. Validasi bukan jaminan tata letak sempurna untuk semua panjang isi. Tinjau pagination di Word sebelum publikasi. Master pengguna memiliki gambar blok tanda tangan elektronik; generator hanya menyalin visual tersebut, tidak menandatangani secara kriptografis; jangan distribusikan contoh sebagai dokumen yang sudah ditandatangani. Lakukan penandatanganan yang sah sesuai prosedur organisasi.

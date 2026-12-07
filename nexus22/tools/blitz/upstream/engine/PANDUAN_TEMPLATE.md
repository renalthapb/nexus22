# Panduan kustomisasi master Word — Skema template 2

Generator v1.7 menggunakan `engine/template.docx` yang diberikan pengguna pada 1 Desember 2026. File `template_legacy.docx` adalah master v1.2 dari generator v1.6; dapat digunakan sebagai alternatif.

## Mengubah desain

1. Cadangkan master. Buka `engine/template.docx` di Microsoft Word, bukan `template.md`.
2. Sesuaikan header, footer, margin, latar, gambar statis, border, warna sel, dan jarak. Penambahan paragraf/gambar statis di antara penanda didukung. Section break halaman depan dipertahankan. Jangan memasukkan section break di tengah blok isu yang berulang. Jangan mengubah urutan bagian atau memindahkan penanda ke text box/header/footer.
3. Pertahankan penanda berikut pada body utama. Jangan mengganti nama heading yang dipakai sebagai penanda, menduplikasi prototipe isu, atau mengubah bentuk tabel dinamis. Placeholder boleh terpecah menjadi beberapa run oleh Word.
4. Simpan sebagai DOCX, jalankan validasi, buat contoh edisi, lalu tinjau Word pada komputer lokal.

```powershell
uv run python engine/template_schema.py engine/template.docx
uv run python engine/generate.py engine/contoh.md -o contoh-template.docx
```

## Kontrak penanda

| Bagian | Penanda atau heading | Struktur |
|---|---|---|
| Metadata | `{{edisi}}`, `{{tanggal}}` | Satu paragraf |
| Sorotan | `SOROTAN UTAMA`, `{{judul_singkat}}` | Tabel prototipe 2 x 3; generator menyusun satu kartu per isu |
| Daftar | `DAFTAR ISU`, `{{no}}`, `{{judul_singkat}}`, `{{arahan}}`, `{{prioritas}}` | Tabel 2 x 4, satu header dan satu baris prototipe |
| Catatan | `Cara membaca:` | Paragraf |
| Pembahasan | `PEMBAHASAN ISU` | Paragraf |
| Label isu | `{{nomor}}`, `{{arahan}}`, `{{prioritas}}` | Satu paragraf |
| Judul | `{{judul}}` | Paragraf |
| Ringkasan | `{{ringkasan}}` | Tabel 1 x 1 |
| Perkembangan | `Perkembangan terkini`, `{{perkembangan}}` | Heading dan paragraf |
| Kaitan | `Kaitan dengan Indonesia`, `{{kaitan_indonesia}}` | Heading dan paragraf |
| Analisis | `Analisis`, `{{analisis}}` | Heading dan paragraf |
| Kerentanan | `Rincian kerentanan`, `{{nilai}}` | Tabel 7 x 2, urutan kolom tetap |
| Rekomendasi | `Rekomendasi tindakan`, `{{rekomendasi}}` | Heading dan paragraf |
| Skor | `Penilaian prioritas`, `{{skor}}` | Tabel 2 x 6, satu header dan satu baris skor |
| Sumber | `Sumber rujukan`, `{{sumber}}` | Heading dan paragraf |
| Panduan | `PANDUAN MEMBACA` | Heading; seluruh konten setelahnya statis |

Semua tabel dinamis harus tanpa sel gabungan. Bagian kerentanan wajib tersedia dalam master sebagai prototipe, namun dihilangkan dari hasil bila tidak ada dalam Markdown. Dekorasi yang melekat pada blok kerentanan juga dihilangkan bersama blok tersebut. Elemen statis di blok isu akan diulang untuk setiap isu; elemen setelah sumber terakhir dan sebelum panduan hanya disalin sekali. Generator masih menetapkan sebagian font, ukuran, label warna, dan komposisi kartu melalui `generate.py` dan `design.py`; perubahan font prototipe tidak selalu diterapkan pada nilai dinamis. `style_master()` di `design.py` adalah utilitas restyling master lama, bukan bagian alur ekspor v1.7.

## Batas validasi

Validasi memastikan penanda unik, urutan bagian, bentuk tabel dinamis, dan section break yang didukung. Bukan editor Word bebas struktur dan bukan jaminan tata letak sempurna untuk semua panjang isi. Tinjau pagination di Word sebelum publikasi. Master pengguna memiliki gambar blok tanda tangan elektronik. Generator hanya menyalin visual tersebut, tidak menandatangani secara kriptografis; jangan distribusikan contoh sebagai dokumen yang sudah ditandatangani. Lakukan penandatanganan yang sah sesuai prosedur organisasi.

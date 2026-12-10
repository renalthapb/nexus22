# Nexus22 — Release Notes v0.2.3

**Versi sebelumnya:** v0.2.2  
**Versi baru:** v0.2.3  
**Tanggal:** 10 Desember 2026 (target rilis)  
**Status:** Draft rilis  
**Tema rilis:** Document Converter Enhancement & Global Theme System

## Overview

Nexus22 v0.2.3 menghadirkan peningkatan pada modul Document Converter dengan pilihan preset pemrosesan dokumen, ekspor ke beberapa format sekaligus, serta antarmuka yang lebih modern dan responsif. Rilis ini juga memperkenalkan sistem tema global Light, Dark, dan System yang berlaku pada dashboard Nexus22, Document Converter, dan Cyber Blitz Generator.

Pembaruan tetap mempertahankan arsitektur modular Nexus22, pemrosesan dokumen lokal melalui Docling CLI, dan kompatibilitas dengan konfigurasi server sebelumnya.

## What's New

### 1. Document Converter — Conversion Presets

Modul Konverter Markdown kini bernama **Document Converter**. Pengguna dapat memilih strategi pemrosesan PDF sesuai karakteristik dokumen tanpa perlu mengubah parameter CLI secara manual.

| Preset | Pipeline | OCR | Tabel | Image export |
| --- | --- | --- | --- | --- |
| Fast | Native | Nonaktif | Nonaktif | Placeholder |
| Balanced | Standard | Default | Accurate | Placeholder |
| Scanned Document | Standard | Full page | Accurate | Referenced |
| High Accuracy | Standard | PDF-aware layout regions | Accurate | Referenced |
| AI Vision | VLM | Ditangani pipeline VLM | Ditangani pipeline VLM | Referenced |
| Custom / Server defaults | Sesuai `.env` | Sesuai `.env` | Sesuai `.env` | Sesuai `.env` |

Balanced menjadi pilihan default pada `.env.example`. Preset hanya diterapkan pada PDF; DOCX menggunakan backend native Docling, sedangkan TXT UTF-8 dibaca langsung. AI Vision dapat membutuhkan waktu dan sumber daya lebih besar, terutama pada CPU.

### 2. Multi-format Export

Pengguna dapat memilih lebih dari satu format keluaran dalam satu proses konversi Docling CLI. Sebelumnya, konverter hanya menghasilkan Markdown.

| Format | Ekstensi |
| --- | --- |
| Markdown | `.md` |
| JSON | `.json` |
| YAML | `.yaml` |
| HTML | `.html` |
| HTML Split Page | `.html` |
| Plain Text | `.txt` |
| DocTags | `.doctags` |
| DocLang | `.dclg.xml` |
| DocLang Archive | `.dclx` |
| Chunks | `.chunks.jsonl` |
| LaTeX | `.tex` |

Fitur ekspor meliputi unduhan individual, unduhan ZIP untuk hasil konversi beserta aset gambar jika tersedia, dan editor Markdown apabila Markdown dipilih. Format `html` dan `html_split_page` bersifat saling eksklusif untuk mencegah benturan nama berkas. Input TXT mendukung ekspor Markdown dan Plain Text saja. Dukungan aktual setiap format Docling perlu diuji terhadap versi CLI dan jenis dokumen yang digunakan.

### 3. Modern Document Converter UI

- Preset ditampilkan sebagai selectable cards dengan deskripsi, indikator pilihan, dan label karakteristik pemrosesan.
- Format output ditampilkan sebagai selectable tiles dengan ekstensi dan indikator checkbox.
- Informasi nama dan ukuran dokumen, jumlah output terpilih, ringkasan konversi, serta teks tombol konversi diperbarui secara dinamis.
- Status pemrosesan, validasi pilihan, unduhan individual dan ZIP terintegrasi dalam alur kerja konversi.
- Pilihan yang tidak relevan dinonaktifkan sesuai jenis dokumen, dengan layout responsif dan navigasi keyboard.
- Tetap menggunakan HTML, CSS, dan vanilla JavaScript tanpa dependensi frontend baru.

### 4. Global Theme System

Nexus22 kini menyediakan tiga pilihan tema melalui header aplikasi:

- **Light:** tampilan terang dengan permukaan putih dan aksen teal.
- **Dark / Night:** tampilan gelap dengan palet navy dan cyan.
- **System:** mengikuti preferensi tema sistem operasi atau browser; merupakan pilihan default.

Preferensi disimpan pada `localStorage` menggunakan key `nexus22.theme` dan diterapkan lintas halaman pada origin yang sama. Perubahan tema tidak memerlukan reload. Sinkronisasi antartab menggunakan event `storage`, sedangkan System Mode mengikuti perubahan `prefers-color-scheme`.

Tema dikelola terpusat melalui `nexus22/static/theme.css` dan `nexus22/static/theme.js`. Cyber Blitz menggunakan aset tema yang sama tanpa mengubah mekanisme ekspor DOCX atau fungsi generator buletin.

## Improvements & Fixes

- Menambahkan cache busting pada `editor.js` berdasarkan waktu modifikasi file serta header `Cache-Control: no-cache` pada halaman konverter, untuk mengatasi pilihan preset dan output yang tidak tampil akibat JavaScript lama. Perbaikan ini telah dikonfirmasi pengguna pada server.
- Menambahkan cache busting berbasis hash konten pada aset tema global.
- Memperluas endpoint `/alat/markdown/config` agar menyediakan daftar preset, daftar format, dan pengaturan default dari server.
- Memperluas endpoint `/alat/markdown/convert` dengan parameter `preset` dan daftar `outputs` pada multipart form. URL lama tetap dipertahankan.
- Menambahkan validasi preset dan format keluaran pada backend serta pembatasan ukuran total file output sebelum encoding dan packaging (default 50 MiB).
- Mempertahankan batas unggahan 20 MiB, dua konversi bersamaan per proses server, timeout CLI, pemrosesan melalui direktori sementara, serta pembatasan remote services dan external plugins Docling.
- Menambahkan pengaturan OCR mode, OCR language, heading hierarchy, image export mode, dan chunking melalui environment.
- Memperbarui dokumentasi README dan menambahkan `nexus22/tools/converter/docs/DEVELOPMENT_PROGRESS.md` untuk handover pengembangan dan AI coding agent.
- Menambahkan pengujian preset, multi-output, dan pengumpulan berkas hasil ekspor pada `tests/test_docling_cli.py`.
- Memperbarui `uv.lock` serta aturan `.gitignore` untuk direktori backup pembaruan lokal.

## Configuration Changes

### Server environment

| Sebelum (v0.2.2) | Sesudah (v0.2.3) |
| --- | --- |
| `SEKRE_HOST` | `NEXUS_HOST` |
| `SEKRE_PORT` | `NEXUS_PORT` |

Variabel baru memiliki prioritas, sedangkan nama lama tetap didukung sebagai fallback untuk kompatibilitas. Contoh konfigurasi:

```dotenv
NEXUS_HOST=0.0.0.0
NEXUS_PORT=8000
```

Gunakan `127.0.0.1` jika akses hanya diperlukan dari server lokal. Nexus22 belum menyediakan autentikasi pengguna bawaan; batasi akses jaringan dengan kontrol yang sesuai.

### Document Converter environment

Tambahkan atau sesuaikan variabel berikut pada `.env` yang sudah ada:

```dotenv
# Default conversion preset and output formats
DOCLING_DEFAULT_PRESET=balanced
DOCLING_DEFAULT_OUTPUTS=md,json

# Custom preset and shared processing options
DOCLING_OCR_MODE=default
DOCLING_OCR_LANGUAGE=
DOCLING_HEADING_HIERARCHY=true
DOCLING_IMAGE_EXPORT_MODE=placeholder
DOCLING_CHUNKS_TYPE=hierarchical

# Output size limit (MiB)
NEXUS22_CONVERTER_MAX_OUTPUT_MB=50
```

Pengaturan preset Custom mengikuti konfigurasi manual di `.env`; device, CPU threads, model, OCR language, lokasi cache/artifacts, timeout, dan logging tetap digunakan lintas preset sesuai relevansinya. Jika variabel default baru tidak diisi, kode mempertahankan fallback `custom` dan `md` untuk kompatibilitas.

Konfigurasi Gemini, Cyber Blitz, dan direktori model yang sudah ada tidak perlu ditimpa. Lihat `.env.example` untuk daftar lengkap.

## Upgrade Guide

Setelah v0.2.3 digabungkan ke branch rilis, perbarui instalasi dari direktori repository:

1. Hentikan aplikasi dan cadangkan `.env` serta data Cyber Blitz.
2. Ambil pembaruan dan sinkronkan dependensi:

   ```bash
   git pull --ff-only
   uv sync --extra docling
   ```

3. Sesuaikan `.env` berdasarkan bagian Configuration Changes dan `.env.example`. Jangan menimpa file `.env` secara langsung.
4. Jalankan kembali aplikasi:

   ```bash
   uv run --extra docling python -m nexus22
   ```

5. Buka kembali Nexus22 dan lakukan hard refresh (`Ctrl + Shift + R`) jika diperlukan. Pastikan preset dan multi-output tersedia di Document Converter, serta pilihan tema muncul pada header.

## Compatibility & Known Limitations

- Input yang didukung tetap PDF, DOCX, dan TXT UTF-8. Preset PDF tidak diterapkan pada DOCX atau TXT.
- Format ekspor, model, dan opsi CLI bergantung pada versi Docling yang terpasang. Validasi dengan `uv run --extra docling docling convert --help` bila terjadi kesalahan.
- VLM dan OCR dokumen besar dapat membutuhkan RAM, model tambahan, serta waktu pemrosesan yang signifikan.
- Batas output 50 MiB berlaku sebelum encoding; respons Base64 dan ZIP masih dapat menambah penggunaan memori. Streaming download dan job queue belum termasuk rilis ini.
- ZIP berisi hasil ekspor awal; perubahan pada editor Markdown di browser diunduh melalui tombol Markdown hasil suntingan, bukan otomatis memperbarui ZIP atau format lain.
- Dukungan tema telah diintegrasikan pada source code; pengujian visual seluruh halaman produksi dan konversi nyata untuk seluruh format tetap diperlukan sebelum rilis final.

## Release Validation Checklist

- [x] Preset dan multi-output tersedia pada API konfigurasi di server pengguna.
- [x] Cache busting mengatasi masalah preset dan output yang tidak tampil di browser pengguna.
- [x] Source code fitur, tema, dokumentasi, dan pengujian tambahan tersedia pada branch pengembangan.
- [ ] Jalankan regression test dan smoke test seluruh aplikasi pada environment target.
- [ ] Uji PDF digital, PDF hasil scan, DOCX, TXT, serta seluruh format output yang relevan menggunakan Docling aktual.
- [ ] Verifikasi unduhan ZIP, referensi gambar, dan perilaku tema lintas halaman serta tab.
- [ ] Hapus direktori backup yang masih dilacak Git menggunakan `git rm --cached` sesuai kebutuhan; `.gitignore` tidak otomatis menghapus file yang telah dilacak.
- [ ] Ubah metadata versi pada `pyproject.toml` menjadi `0.2.3`, sinkronkan `uv.lock`, dan buat tag `v0.2.3` setelah validasi selesai.

## References

- [Nexus22 repository](https://github.com/renalthapb/nexus22)
- [Development branch: devel/preset-n-ouput](https://github.com/renalthapb/nexus22/tree/devel/preset-n-ouput)
- [Document Converter development documentation](nexus22/tools/converter/docs/DEVELOPMENT_PROGRESS.md)
- [Docling CLI reference](https://docling-project.github.io/docling/reference/cli/)

---

**Nexus22** — Modular workspace for digital productivity and cyber operations.

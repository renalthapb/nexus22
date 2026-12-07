# Desain: Isu Tanpa Batas Maksimal dan Keluaran AI Markdown

## Tujuan

Menghapus batas maksimal enam isu dari alur pemilihan feed, pencatatan riwayat, validasi Markdown, dan ekspor DOCX. Setiap edisi tetap wajib memuat minimal satu isu. Instruksi AI harus secara tegas meminta satu dokumen Markdown lengkap yang siap disimpan sebagai berkas `.md`.

## Perilaku yang disepakati

- Jumlah isu minimum adalah satu; tidak ada batas jumlah isu di level aplikasi.
- Semua isu yang dipilih masuk ke prompt, daftar isu, dan pembahasan DOCX.
- Tiga kartu Sorotan Utama tetap dipertahankan untuk menjaga desain halaman depan. Karena `parse_markdown()` mengurutkan isu berdasarkan skor total secara stabil (skor tertinggi lebih dahulu), kartu menampilkan hingga tiga isu dengan prioritas tertinggi.
- Pemilihan feed dan pencatatan riwayat menerima semua jumlah ID unik yang valid; daftar kosong, ID non-integer, duplikat, dan ID yang tidak ditemukan tetap ditolak.
- Instruksi AI meminta keluaran berupa satu dokumen Markdown lengkap sesuai `template.md`, siap disimpan sebagai `.md`; tanpa pagar kode atau penjelasan di luar dokumen.
- Batas ukuran request HTTP tetap berlaku sebagai perlindungan transport, bukan batas jumlah isu yang ditetapkan produk.

## Bukan tujuan

- Tidak mengubah desain template Word, jumlah kartu Sorotan Utama, aturan penilaian, parser RSS, atau skema SQLite.
- Tidak menambah batas maksimal pengganti.
- Tidak mengubah urutan isu selain pengurutan skor yang sudah berlaku.

## Pendekatan yang dipilih

1. Batas enam tetap dihapus pada seluruh lapisan aplikasi — dipilih karena perilaku konsisten dari UI hingga ekspor dan tidak meninggalkan validasi tersembunyi.
2. Memperbesar batas menjadi angka tertentu — ditolak karena hanya memindahkan batas dan tidak memenuhi permintaan.
3. Menghapus validasi jumlah sepenuhnya — ditolak karena edisi kosong tidak boleh lolos; minimum satu isu tetap diwajibkan.

## Kriteria penerimaan

- Pemilihan tujuh atau lebih isu tidak menonaktifkan checkbox dan jumlah pilihan tampil tanpa penyebut batas.
- API riwayat menerima lebih dari enam ID unik yang valid dan menolak daftar kosong/duplikat/ID invalid.
- Parser Markdown menerima lebih dari enam isu dan tetap menolak nol isu.
- DOCX hasil generate memuat seluruh isu pada daftar dan pembahasan; tabel sorotan maksimal tiga kolom berisi tiga isu teratas.
- Prompt standar dan prompt dari menu feed secara eksplisit meminta satu dokumen Markdown siap `.md`.
- README, Panduan, dan CHANGELOG tidak lagi menyatakan batas 1–6 sebagai aturan aktif.

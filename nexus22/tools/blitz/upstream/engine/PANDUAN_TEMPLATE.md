# Panduan template buletin 2027 (HTML)

Desain mengikuti `Format CB 2027.docx`, tetapi dibangun sebagai HTML sehingga kotak menyesuaikan panjang isi.

| Berkas | Fungsi |
|---|---|
| `render_html.py` | Struktur halaman: sampul, isu, dan panduan membaca. |
| `buletin.css` | Ukuran A4, warna, kotak, dan penempatan gambar. |
| `buletin.js` | Pembagian halaman, penyuntingan, penyimpanan, unduh HTML, dan cetak. |
| `assets/` | Judul, ikon, dan ornamen asli dari template, serta font. |

Gambar dan font ditanam ke dalam HTML, sehingga satu berkas `.html` dapat dibuka tanpa server. Setelah mengubah berkas di atas, mulai ulang aplikasi.

## Aturan tata letak

- Sorotan Utama memuat maksimal tiga isu dengan skor tertinggi. Daftar Isu dan pembahasan memuat seluruh isu tanpa batas; daftar yang panjang berlanjut ke halaman berikutnya.
- Setiap isu menempati satu halaman. Ukuran teks dipilih otomatis (80-120% dari 9 pt) agar halaman terisi, dengan ruang aman 5 mm di atas footer. Jika pada ukuran terkecil masih tidak muat, isi berlanjut ke halaman tambahan dan editor menampilkan peringatan.
- Semua banner sub judul berukuran sama (92,5 x 8,7 mm).
- Elemen dengan `data-flow` boleh dipecah antarhalaman per paragraf, butir, atau baris. Satu paragraf yang lebih panjang dari satu halaman tidak dipecah.
- Nomor isu 1-3 memakai gambar template; nomor berikutnya memakai font Anton yang serupa.
- `Cakupan` tetap wajib di Markdown, tetapi tidak ditampilkan karena tidak ada pada template 2027.

## Penilaian CVE

Bagian ini tampil bila Markdown isu memuat `### Rincian kerentanan` dengan tujuh kolomnya. Label keparahan diturunkan dari skor CVSS: Kritis 9,0-10,0; Tinggi 7,0-8,9; Sedang 4,0-6,9; Rendah 0,1-3,9. Bila ada beberapa skor, skor tertinggi yang dipakai. Label tidak memengaruhi Penilaian Prioritas.

## Halaman Panduan Membaca

Halaman terakhir adalah gambar statis dari template, termasuk visual blok tanda tangan elektronik. Generator tidak menandatangani dokumen secara kriptografis; lakukan penandatanganan sesuai prosedur organisasi.

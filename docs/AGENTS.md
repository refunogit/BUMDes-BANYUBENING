# AGENTS.md
# PRD, Panduan Implementasi, dan Standar Kerja
## Website Profil BUMDes BANYU BENING

| Metadata | Nilai |
|---|---|
| Nama produk | Website Profil BUMDes BANYU BENING |
| Dokumen | PRD + AGENTS.md (dokumen tunggal) |
| Versi dokumen | 3.0 |
| Tanggal | 23 Desember 2026 |
| Status | Baseline pengembangan; beberapa data operasional masih menunggu konfirmasi BUMDes |
| Pemilik produk | BUMDes BANYU BENING |
| Pengguna utama | Masyarakat/pengunjung, pengelola BUMDes, admin, editor, pihak yang menyetujui statistik |
| Bahasa antarmuka | Bahasa Indonesia |
| Referensi desain | `website_profil_pemerintah_desa_plipir.html` sebagai referensi pola visual dan struktur, bukan sumber identitas/data BUMDes |
| Prinsip utama | Informatif, transparan, mudah dikelola, responsif, aman, dan tidak menjadi toko online |

> **Instruksi untuk AI coding agent dan developer:** Dokumen ini adalah acuan utama proyek. Baca seluruh dokumen sebelum mengubah kode. Jangan mengarang identitas, alamat, unit usaha, harga, angka keuangan, statistik, legalitas, nama pengurus, atau data kontak. Jika data belum tersedia, gunakan placeholder yang jelas di lingkungan pengembangan dan tandai sebagai `TODO: KONFIRMASI BUMDes`. Jangan pernah mempublikasikan placeholder atau data contoh seolah-olah data resmi.

---

# 1. Ringkasan Produk

BUMDes BANYU BENING membutuhkan website profil resmi untuk memperkenalkan identitas, potensi, kelompok unit usaha, unit usaha, katalog produk, kegiatan, pengumuman, galeri, serta infografis perkembangan BUMDes.

Produk dibangun sebagai **satu aplikasi web dengan dua area**:

1. **Website publik** pada root domain, dapat diakses tanpa login.
2. **Dashboard admin** pada `/admin`, hanya dapat diakses pengguna terautentikasi dengan hak akses yang sesuai.

Website merupakan media informasi dan transparansi publik. Website **bukan** sistem e-commerce dan tidak menyediakan transaksi online, keranjang, checkout, pembayaran, atau akun pelanggan.

## 1.1 Tujuan Produk

- Menyediakan pusat informasi resmi BUMDes BANYU BENING.
- Menampilkan kelompok unit usaha secara terstruktur; setiap kelompok memiliki halaman tersendiri.
- Menampilkan detail setiap unit usaha secara terpisah.
- Menyediakan katalog produk dengan informasi dan harga yang dapat dikelola.
- Mempublikasikan kegiatan dan pengumuman BUMDes.
- Menyajikan infografis yang menarik dan mudah dipahami, termasuk grafik lingkaran/donut untuk komposisi unit usaha dan grafik keuangan agregat.
- Memungkinkan admin mengelola konten tanpa harus mengubah kode.
- Menjaga agar statistik yang tampil telah diperiksa dan disetujui.
- Meningkatkan kredibilitas dan keterbukaan informasi BUMDes.

## 1.2 Bukan Tujuan / Di Luar Cakupan MVP

Fitur berikut tidak termasuk rilis awal:

- Toko online, keranjang, checkout, pembayaran online, invoice transaksi.
- Pemesanan atau pertanyaan produk melalui tombol WhatsApp di kartu/halaman katalog.
- Akun pelanggan atau registrasi publik.
- Simpan pinjam online, data nasabah, data pinjaman, atau saldo anggota.
- Pencatatan akuntansi lengkap atau pengganti sistem keuangan internal.
- Integrasi payment gateway.
- Aplikasi mobile native.
- Multi-bahasa.
- Analitik pihak ketiga yang melacak perilaku pengunjung secara invasif.

Kontak umum BUMDes pada halaman Kontak dapat disediakan sebagai informasi institusi apabila nomor resmi telah dikonfirmasi. Hal tersebut tidak boleh diubah menjadi tombol pemesanan produk di katalog.

---

# 2. Keputusan Produk yang Telah Disetujui

Keputusan berikut berasal dari arahan dan konfirmasi pemilik produk dan harus diperlakukan sebagai requirement:

| Area | Keputusan final |
|---|---|
| Identitas | Nama resmi yang digunakan adalah **BUMDes BANYU BENING**. Nama “BUMDes Jaya” pada PRD awal hanya contoh dan harus diganti. |
| Tema visual | Konsep pedesaan dengan fokus persawahan, padi, tanaman, air, lanskap desa, dan aktivitas ekonomi masyarakat. |
| Warna | Arah Forest–Ocean hijau/biru dari referensi tetap dipertahankan, dengan hijau sebagai warna utama dan biru sebagai pendukung. |
| Unit usaha | Unit usaha dikelompokkan ke dalam kategori/kelompok. Kelompok memiliki halaman sendiri dan setiap unit usaha juga memiliki halaman detail sendiri. |
| Katalog | Produk disajikan sebagai katalog informasi, bukan toko online. Harga produk ditampilkan secara publik. |
| Tombol WhatsApp katalog | Tidak ada tombol WhatsApp untuk bertanya atau memesan produk pada katalog maupun detail produk. |
| Status produk | Produk memiliki status `Tersedia`, `Habis`, dan `Tidak Aktif`. Produk habis tetap dapat ditampilkan dengan label habis; produk tidak aktif tidak ditampilkan di publik. |
| Berita | Konten berita dibagi menjadi dua kategori utama: `Kegiatan` dan `Pengumuman`. |
| Infografis | Terdapat halaman khusus **Infografis BUMDes** pada navigasi utama. |
| Grafik unit usaha | Infografis menggunakan visualisasi yang menarik, termasuk grafik lingkaran/donut secara detail untuk komposisi kelompok/unit usaha. |
| Grafik keuangan | Omzet, pendapatan, dan laba harus menjadi indikator yang berbeda dan tidak digabung sebagai satu metrik. |
| Data keuangan publik | Hanya angka agregat/rekap per unit dan periode. Dilarang menampilkan transaksi individual atau identitas pelanggan. |
| Persetujuan statistik | Statistik wajib melalui pemeriksaan dan persetujuan Direktur/Admin sebelum tampil di website publik. |
| Filter infografis | Pengunjung dapat memfilter grafik berdasarkan unit usaha dan periode. |
| Periode statistik | Admin menginput statistik secara berkala, sekurang-kurangnya berdasarkan periode bulanan dan/atau tahunan. |
| Harga | Harga produk ditampilkan secara publik. |
| Sifat sistem | Informatif, bukan transaksional. |

## 2.1 Rekomendasi yang Belum Menjadi Keputusan Final

Jangan menganggap hal-hal berikut sudah disetujui. Terapkan sebagai konfigurasi atau tandai untuk konfirmasi:

- Tagline “Menggerakkan Potensi Desa, Membangun Ekonomi Bersama” adalah **usulan**, belum menjadi tagline resmi.
- Lokasi administratif, alamat kantor, domain, nomor telepon/WhatsApp, email, jam layanan, tautan media sosial, dan titik peta belum dikonfirmasi.
- Daftar nama kelompok unit usaha dan daftar unit usaha aktual belum diberikan.
- Tahun berdiri, jumlah kelompok, jumlah unit aktif, jumlah produk, omzet, pendapatan, dan laba resmi belum diberikan.
- Logo resmi belum diberikan. Simbol pada gambar hero yang dihasilkan AI hanya eksplorasi visual, bukan logo resmi.
- Isi legalitas, nama pengurus, foto pengurus, sambutan Direktur, visi, dan misi harus diambil dari dokumen resmi BUMDes.
- Detail hak akses final (termasuk apakah Direktur memiliki akun/role tersendiri atau menggunakan akun Admin) harus disepakati sebelum produksi.
- Kebutuhan formulir kontak dan galeri album mengikuti rekomendasi PRD awal, tetapi harus dikonfirmasi dalam tahap discovery sebelum dianggap sebagai requirement final.

---

# 3. Pengguna dan Hak Akses

## 3.1 Persona Pengguna

1. **Pengunjung publik:** masyarakat, calon mitra, konsumen, pemerintah desa, dan pihak lain yang ingin mengetahui profil serta aktivitas BUMDes.
2. **Editor:** pengelola konten yang memperbarui berita, kegiatan, pengumuman, galeri, katalog, dan informasi unit sesuai izin.
3. **Administrator:** pengelola sistem dan konten dengan hak akses administratif.
4. **Penyetuju statistik:** Direktur dan/atau Admin yang diberi kewenangan memeriksa serta menyetujui data statistik sebelum publikasi.

## 3.2 Rekomendasi Role-Based Access Control

Implementasikan otorisasi berbasis role dan policy, bukan hanya menyembunyikan menu di UI.

| Kemampuan | Pengunjung | Editor | Admin | Direktur/Penyetuju |
|---|---:|---:|---:|---:|
| Melihat website publik | Ya | Ya | Ya | Ya |
| Mengelola berita/kegiatan/pengumuman | Tidak | Ya | Ya | Sesuai kebutuhan |
| Mengelola galeri | Tidak | Ya | Ya | Sesuai kebutuhan |
| Mengelola kelompok, unit, katalog | Tidak | Ya* | Ya | Sesuai kebutuhan |
| Menginput statistik | Tidak | Ya* | Ya | Ya |
| Menyetujui/menolak statistik | Tidak | Tidak secara default | Ya | Ya |
| Mengelola identitas dan pengaturan situs | Tidak | Tidak | Ya | Sesuai kebijakan |
| Mengelola pengguna | Tidak | Tidak | Ya | Tidak secara default |
| Melihat audit log | Tidak | Tidak | Ya | Jika diberi izin |

`*` Hak Editor dapat dibatasi melalui permission granular. Editor tidak boleh menyetujui statistik yang dibuatnya sendiri kecuali kebijakan tertulis BUMDes secara eksplisit mengizinkannya.

Jika BUMDes memilih hanya dua role, kewenangan persetujuan dapat diberikan kepada Admin. Jika Direktur perlu menyetujui secara mandiri, sediakan role `director` atau permission `statistics.approve`.

## 3.3 Autentikasi

- Login admin menggunakan email atau username dan password.
- Tidak ada registrasi mandiri; route register tidak dibuat atau selalu menghasilkan 404.
- Akun pertama dibuat melalui seeder/perintah CLI yang aman.
- Akun berikutnya dibuat oleh Admin.
- Password disimpan menggunakan hashing bawaan Laravel yang aman.
- Minimum password disarankan 10 karakter; dukung password manager dan paste.
- Regenerasi session setelah login; invalidasi session saat logout.
- Rate limit login berdasarkan kombinasi IP dan identitas akun.
- Pesan login gagal bersifat generik.
- Akun nonaktif tidak dapat login.
- Sediakan reset password yang aman dan pencatatan aktivitas penting.

---

# 4. Informasi Arsitektur dan Stack Teknologi

## 4.1 Arsitektur

Gunakan satu aplikasi Laravel dengan server-side rendering menggunakan Blade. Pisahkan route, controller, middleware, policy, view, dan layout untuk area publik, autentikasi, serta admin.

```text
Browser
  |
  +-- Website Publik (/)
  |     +-- Beranda
  |     +-- Profil
  |     +-- Kelompok Unit Usaha
  |     +-- Detail Unit Usaha
  |     +-- Katalog Produk
  |     +-- Infografis BUMDes
  |     +-- Kegiatan & Pengumuman
  |     +-- Galeri
  |     +-- Kontak
  |
  +-- Dashboard Admin (/admin)
        +-- Autentikasi
        +-- Dashboard
        +-- Profil & Identitas
        +-- Kelompok Unit Usaha
        +-- Unit Usaha
        +-- Katalog Produk
        +-- Statistik & Persetujuan
        +-- Kegiatan & Pengumuman
        +-- Galeri
        +-- Legalitas
        +-- Pesan (jika formulir kontak disetujui)
        +-- Pengguna & Pengaturan

                  |
                  v
             Laravel App
                  |
          +-------+--------+
          |                |
       Database         Storage
      MySQL/MariaDB    Images/PDF
```

## 4.2 Stack Rekomendasi

Gunakan versi stabil yang masih mendapat dukungan keamanan pada saat proyek dimulai. Jangan memaksakan versi yang sudah end-of-life.

| Lapisan | Teknologi | Aturan |
|---|---|---|
| Backend | Laravel 12.x atau versi stabil lebih baru yang kompatibel | Gunakan Laravel conventions, Form Request, Policy, Eloquent, migration, seeder, queue bila diperlukan. |
| Runtime | PHP 8.3+ atau versi minimum yang diwajibkan Laravel terpilih | Periksa kompatibilitas hosting dan dependency. |
| Frontend | Blade + Tailwind CSS v4 + Vite | Build aset secara lokal; jangan memakai Tailwind Play CDN di produksi. |
| Interaksi | Alpine.js 3 | Untuk dropdown, drawer, modal, tabs, filter ringan. Jangan menambah SPA tanpa alasan kuat. |
| Grafik | Chart.js | Donut/pie, bar, line; gunakan aksesibilitas, legenda, tooltip, dan tabel data alternatif. |
| Ikon | Lucide | Pin versi dependency; jangan memakai `@latest` dari CDN. |
| Font | Inter | Self-host bila lisensi dan berkas tersedia; fallback system sans-serif. |
| Database | MySQL 8+ atau MariaDB yang kompatibel | SQLite dapat dipakai untuk development/test sesuai konfigurasi. |
| Rich text | Editor ringan yang dipelihara aktif (mis. Tiptap atau Trix) | Sanitasi HTML saat penyimpanan/rendering; jangan mempercayai HTML editor. |
| Gambar | WebP/AVIF bila pipeline mendukung; JPEG/PNG sebagai input | Validasi MIME dan dimensi, optimasi, thumbnail, lazy-load. |
| Testing | Pest atau PHPUnit | Feature, unit, policy, validation, dan browser tests bila tersedia. |
| Code quality | Pint, PHPStan/Larastan, ESLint/Prettier bila relevan | Jalankan pada CI. |

Jangan menambah dependency besar hanya untuk efek visual sederhana. Catat alasan setiap dependency baru.

## 4.3 Konvensi Proyek

- Ikuti struktur dan konvensi Laravel.
- Gunakan nama class, method, tabel, dan kolom dalam bahasa Inggris yang konsisten.
- Teks UI dan validasi untuk pengguna menggunakan Bahasa Indonesia.
- Gunakan Form Request untuk validasi request yang kompleks.
- Gunakan Policy/Gate untuk otorisasi.
- Gunakan service/action class untuk alur bisnis yang kompleks, bukan controller gemuk.
- Gunakan database transaction pada operasi multi-tabel yang harus atomik.
- Gunakan pagination pada daftar data.
- Hindari N+1 query dengan eager loading.
- Hindari mass assignment yang tidak dibatasi.
- Jangan menyimpan file upload di direktori yang dapat mengeksekusi script.
- Jangan menaruh secret, credential, atau `.env` dalam repository.
- Migration harus dapat dijalankan pada database kosong dan seeder tidak boleh memuat data fiktif yang terlihat resmi.

---

# 5. Struktur Navigasi dan Routing Website Publik

## 5.1 Navigasi Utama

Susunan navigasi yang direkomendasikan:

1. Beranda
2. Profil
3. Unit Usaha
   - Kelompok Unit Usaha
   - Detail unit di dalam kelompok
4. Katalog Produk
5. Infografis BUMDes
6. Kegiatan & Pengumuman
7. Galeri
8. Kontak

Pada desktop, menu Unit Usaha dapat menggunakan dropdown/mega-menu yang menampilkan kelompok yang aktif. Pada mobile, gunakan accordion/drawer yang mudah digunakan dengan keyboard dan touch.

## 5.2 Peta URL Publik

| URL | Halaman | Isi utama |
|---|---|---|
| `/` | Beranda | Hero, ringkasan profil, kelompok unit unggulan, katalog pilihan, infografis ringkas, kegiatan/pengumuman terbaru, CTA. |
| `/profil` | Profil BUMDes | Sejarah, sambutan, visi-misi, struktur organisasi, legalitas yang diizinkan tayang. |
| `/unit-usaha` | Daftar kelompok | Daftar kategori/kelompok unit usaha. |
| `/unit-usaha/kelompok/{slug}` | Detail kelompok | Profil kelompok, daftar unit di kelompok tersebut, ringkasan statistik yang disetujui. |
| `/unit-usaha/{slug}` | Detail unit | Deskripsi, foto, layanan, produk terkait, statistik publik yang disetujui. |
| `/katalog` | Katalog produk | Daftar produk, kategori/kelompok/unit terkait, filter, pencarian, harga, status. |
| `/katalog/{slug}` | Detail produk | Foto, nama, deskripsi, harga, status, unit pengelola. Tidak ada tombol WA/pesan/checkout. |
| `/infografis` | Infografis BUMDes | Ringkasan data, donut/pie, bar, line, filter unit dan periode, sumber/periode data. |
| `/informasi` | Daftar kegiatan dan pengumuman (opsional) | Dapat menggunakan satu route `/berita` bila lebih konsisten. |
| `/informasi/{slug}` | Detail informasi | Konten, kategori Kegiatan/Pengumuman, tanggal, gambar. |
| `/galeri` | Galeri | Album/kategori, grid, lightbox jika fitur galeri disetujui. |
| `/kontak` | Kontak | Alamat dan kontak resmi yang sudah diverifikasi; formulir kontak hanya jika disetujui. |
| `/sitemap.xml` | Sitemap | Halaman publik dan konten yang diterbitkan. |
| `/robots.txt` | Robots | Mengizinkan halaman publik dan mengecualikan admin. |
| URL tidak dikenal | 404 | Halaman tidak ditemukan dengan tautan kembali. |

Nama route boleh disesuaikan developer, tetapi jangan mengubah maksud navigasi tanpa persetujuan pemilik produk. Gunakan slug unik dan URL kanonik.

---

# 6. Spesifikasi Halaman Publik

## 6.1 Beranda

Urutan section yang direkomendasikan:

1. **Header/navbar:** logo resmi (setelah tersedia), nama BUMDes BANYU BENING, menu utama, tombol kontak institusi bila data resmi tersedia.
2. **Hero section:** visual persawahan/pedesaan, judul BUMDes BANYU BENING, deskripsi singkat, CTA “Jelajahi Unit Usaha” dan CTA sekunder menuju profil/infografis.
3. **Ringkasan identitas:** deskripsi singkat, visi/arah BUMDes atau pesan institusi.
4. **Kelompok Unit Usaha:** kartu per kelompok, bukan satu daftar unit campur.
5. **Unit Unggulan:** beberapa unit aktif pilihan, masing-masing menuju halaman detail.
6. **Katalog Produk:** produk pilihan dengan harga dan status.
7. **Infografis Ringkas:** statistik yang telah disetujui; tampilkan tanggal/periode data.
8. **Kegiatan & Pengumuman:** informasi terbaru dengan label kategori.
9. **Galeri:** dokumentasi terpilih.
10. **Kontak/footer:** alamat dan kontak resmi yang sudah dikonfirmasi, navigasi, identitas, copyright.

Jangan hardcode angka statistik dalam hero. Semua angka berasal dari database dan hanya ditampilkan bila sudah disetujui serta memenuhi aturan publikasi. Jika belum ada data, sembunyikan metrik atau tampilkan pesan “Data belum tersedia”; jangan menampilkan angka contoh.

### Hero visual

- Tema: persawahan pedesaan Indonesia.
- Elemen visual: hamparan sawah, tanaman padi, pematang, aliran air, perbukitan, aktivitas pertanian, suasana desa.
- Arah visual: realistis, profesional, cerah, tidak terlalu ramai.
- Palet: forest green sebagai dominan, ocean blue sebagai pendukung.
- Gunakan overlay/gradient yang cukup untuk menjaga kontras teks.
- Teks hero harus berupa HTML, bukan bagian dari gambar raster.
- Gambar hero harus memiliki crop responsif desktop/mobile, focal point yang dapat diatur, dan fallback.
- Gambar hasil generatif yang telah dibuat merupakan **referensi konsep**, bukan sumber logo, angka, tagline, tahun berdiri, atau informasi resmi. Jangan gunakan teks/angka yang tertanam di dalam gambar sebagai konten website.
- Optimalkan hero image (format modern, ukuran sesuai breakpoint, `preload` secara selektif, jangan lazy-load gambar LCP).

## 6.2 Profil

Konten yang direkomendasikan:

- Sejarah/latar belakang BUMDes.
- Sambutan Direktur.
- Visi dan misi.
- Struktur organisasi.
- Legalitas/dokumen pendukung yang sudah mendapat izin publikasi.

Semua konten dikelola melalui admin. Jangan menyalin nama pejabat atau isi profil dari website Pemerintah Desa Plipir karena referensi tersebut bukan identitas BUMDes BANYU BENING.

## 6.3 Unit Usaha dan Kelompok Unit

Struktur hierarki:

```text
Unit Usaha
  |
  +-- Kelompok A
  |     +-- Unit Usaha A1
  |     +-- Unit Usaha A2
  |
  +-- Kelompok B
  |     +-- Unit Usaha B1
  |     +-- Unit Usaha B2
  |
  +-- Kelompok lainnya (dikelola admin)
```

Nama kelompok di atas hanya ilustrasi struktur, bukan daftar usaha resmi.

Ketentuan:
- Setiap kelompok memiliki nama, slug, deskripsi, gambar/cover, status aktif, urutan, dan metadata SEO.
- Setiap kelompok memiliki halaman detail tersendiri.
- Setiap unit usaha terhubung ke satu kelompok utama.
- Setiap unit memiliki halaman detail sendiri.
- Detail unit memuat deskripsi, foto, informasi layanan, produk terkait, lokasi/kontak jika disetujui, serta statistik yang telah disetujui.
- Admin dapat membuat, mengubah, mengurutkan, mengaktifkan, dan menonaktifkan kelompok/unit.
- Kelompok yang tidak memiliki unit aktif tidak perlu ditampilkan ke publik kecuali memang dibutuhkan untuk informasi arsip.

## 6.4 Katalog Produk

Katalog adalah direktori produk, bukan alur transaksi.

Data yang ditampilkan:
- Nama produk.
- Foto utama dan foto tambahan (opsional).
- Deskripsi.
- Harga publik.
- Unit usaha pengelola.
- Status: Tersedia, Habis, Tidak Aktif.
- Kategori/label bila diperlukan.

Perilaku:
- Produk `Tersedia`: tampil normal.
- Produk `Habis`: tetap tampil dengan badge “Habis”.
- Produk `Tidak Aktif`: tidak muncul pada katalog publik dan tidak dapat diakses melalui halaman detail publik; URL lama memberi 404 atau redirect yang sesuai.
- Harga wajib dikelola dengan format mata uang Rupiah; dukung harga tetap dan label harga sesuai kebijakan produk.
- Jika harga berubah, catat waktu pembaruan harga di admin.
- Tidak ada tombol WhatsApp pada produk.
- Tidak ada tombol pesan, keranjang, checkout, atau pembayaran.
- Filter berdasarkan kelompok/unit, kategori, status yang boleh terlihat, dan pencarian nama produk.
- Harga harus jelas apakah per unit, per paket, atau satuan tertentu. Jangan mengasumsikan satuan.

## 6.5 Infografis BUMDes

Halaman ini menjadi fitur transparansi yang menonjol. Semua grafik harus bersumber dari data yang tersimpan, tervalidasi, dan telah disetujui.

### Ringkasan indikator

- Jumlah kelompok unit usaha aktif.
- Jumlah unit usaha aktif.
- Jumlah produk aktif/tersedia.
- Omzet.
- Pendapatan.
- Laba.

Jumlah dan angka hanya muncul jika datanya valid. Untuk indikator keuangan, tampilkan periode, satuan Rupiah, unit terkait, dan tanggal pembaruan.

### Jenis grafik

1. **Donut/pie:** komposisi jumlah unit berdasarkan kelompok atau distribusi indikator yang definisinya jelas.
2. **Bar chart:** perbandingan antar kelompok atau antar unit untuk metrik dan periode yang sama.
3. **Line chart:** tren bulanan/tahunan.
4. **Kartu KPI:** nilai ringkas omzet, pendapatan, dan laba yang dipisahkan.

Jangan menggunakan pie/donut untuk membandingkan tren waktu. Pilih visualisasi sesuai jenis data.

### Filter pengunjung

- Filter kelompok/unit usaha.
- Filter periode: bulanan dan tahunan.
- Filter rentang tanggal bila datanya mendukung.
- Default: seluruh unit dan periode terbaru yang datanya telah disetujui.
- Filter harus dapat digunakan di layar sentuh dan keyboard.
- Perubahan filter memperbarui grafik, ringkasan, label periode, dan tabel data secara konsisten.

### Definisi metrik

- **Omzet:** nilai total penjualan/peredaran usaha sesuai definisi pencatatan resmi BUMDes.
- **Pendapatan:** nilai pendapatan sesuai akun/klasifikasi pencatatan BUMDes.
- **Laba:** hasil perhitungan pendapatan dikurangi beban/biaya berdasarkan metode pembukuan yang disepakati.

Sebelum implementasi final, minta BUMDes menetapkan definisi akuntansi dan sumber data untuk masing-masing indikator. Developer tidak boleh menentukan perlakuan akuntansi sendiri. Jangan menghitung laba dari data omzet saja.

### Publikasi dan privasi

- Hanya statistik berstatus `approved` yang boleh dibaca endpoint publik.
- Statistik agregat berdasarkan unit dan periode; jangan tampilkan baris transaksi.
- Jangan menampilkan nama pelanggan, nomor identitas, nomor rekening, data pinjaman, saldo individu, atau informasi rahasia.
- Statistik yang belum disetujui, ditolak, atau ditarik kembali tidak boleh tampil.
- Jika suatu periode belum lengkap, tampilkan status/periode yang akurat atau jangan tampilkan data.
- Sediakan keterangan sumber data dan tanggal pembaruan bila relevan.
- Gunakan agregasi server-side; jangan mengirim dataset internal yang tidak diperlukan ke browser.

## 6.6 Kegiatan dan Pengumuman

Gunakan dua kategori utama:
- `Kegiatan`
- `Pengumuman`

Fitur:
- Daftar informasi terbaru.
- Filter kategori dan pencarian.
- Paginasi.
- Detail informasi berdasarkan slug.
- Status draf/terbit/arsip.
- Jadwal publikasi jika diperlukan.
- Gambar utama, ringkasan, isi, tanggal, penulis/pengelola.
- Konten draf tidak boleh dapat diakses publik walaupun URL slug diketahui.

Jangan mempertahankan kategori lama seperti `Info Unit` sebagai kategori berita utama tanpa keputusan pemilik produk.

## 6.7 Galeri

Rekomendasi:
- Galeri berbasis album/kategori.
- Upload beberapa gambar.
- Caption dan alt text.
- Urutan gambar dapat diatur admin.
- Lightbox mendukung tombol tutup, Escape, panah keyboard, dan kontrol touch.
- Gambar memiliki ukuran thumbnail dan versi tayang.
- Hindari menampilkan foto yang belum mendapat izin publikasi.

Fitur album perlu dikonfirmasi pada tahap discovery jika belum diputuskan.

## 6.8 Kontak

Tampilkan hanya data resmi yang telah dikonfirmasi:
- Alamat kantor.
- Nomor telepon/WhatsApp institusi (bila disetujui).
- Email.
- Jam layanan.
- Peta/embed lokasi.
- Tautan media sosial.

Formulir kontak merupakan rekomendasi yang perlu dikonfirmasi. Jika disetujui:
- Validasi server-side.
- Honeypot/rate limit anti-spam.
- Pesan tersimpan di dashboard.
- Retensi dan penghapusan pesan ditentukan.
- Jangan mengumpulkan data pribadi yang tidak diperlukan.
- Sediakan pemberitahuan privasi singkat.

---

# 7. Dashboard Admin

## 7.1 Prinsip UX

- Bahasa Indonesia, istilah konsisten, dan mudah digunakan pengurus non-teknis.
- Sidebar desktop dan drawer mobile.
- Form menggunakan label permanen, bukan placeholder sebagai satu-satunya label.
- Pesan validasi spesifik dan mudah dipahami.
- Tampilkan loading, success, error, empty state, dan konfirmasi aksi.
- Hindari penghapusan permanen tanpa konfirmasi.
- Sediakan pratinjau sebelum konten dipublikasikan.
- Tabel mendukung pencarian, filter, sorting yang relevan, dan pagination.

## 7.2 Menu Admin

Menu yang direkomendasikan:

- Dashboard
- Profil BUMDes
  - Identitas
  - Sejarah, visi, misi
  - Struktur organisasi
  - Legalitas
- Unit Usaha
  - Kelompok unit usaha
  - Daftar unit usaha
- Katalog Produk
- Infografis & Statistik
  - Input statistik
  - Daftar statistik
  - Menunggu persetujuan
  - Riwayat persetujuan
- Kegiatan & Pengumuman
- Galeri
- Pesan Masuk (jika formulir kontak diaktifkan)
- Pengaturan
  - Identitas website
  - Kontak dan lokasi
  - SEO
  - Pengguna dan role (Admin saja)
- Profil Saya
- Logout

## 7.3 Dashboard

Kartu ringkasan:
- Jumlah kelompok aktif.
- Jumlah unit usaha aktif.
- Jumlah produk tersedia.
- Jumlah konten terbit.
- Statistik menunggu persetujuan.
- Pesan belum dibaca (jika fitur pesan diaktifkan).

Grafik kunjungan hanya boleh digunakan bila pencatatan kunjungan benar-benar diimplementasikan dan definisinya dijelaskan. Jangan menampilkan angka dummy.

## 7.4 Pengelolaan Statistik

Alur wajib:

```text
Draft / Input
    |
    v
Submitted (diajukan untuk diperiksa)
    |
    +----> Rejected (ditolak, disertai alasan)
    |
    +----> Approved (disetujui)
                 |
                 v
           Published/Public
```

Status minimum:
- `draft`
- `submitted`
- `approved`
- `rejected`
- `withdrawn` (opsional untuk menarik data yang sudah disetujui)

Ketentuan:
- Input statistik harus memilih kelompok/unit, metrik, periode, nilai, satuan, sumber, dan catatan.
- Cegah duplikasi kombinasi unit + metrik + periode + versi.
- Persetujuan menyimpan ID penyetuju, waktu, dan catatan.
- Perubahan data yang sudah disetujui harus membuat versi baru atau mengembalikan status ke draft/submitted; jangan mengubah data publik secara diam-diam.
- Penyetuju dapat menyetujui atau menolak dan wajib memberikan alasan saat menolak.
- Catat perubahan dan persetujuan dalam audit log.
- Endpoint publik hanya mengambil data approved.
- Gunakan transaksi database saat perubahan status dan pencatatan audit.

## 7.5 CRUD dan Manajemen Konten

Semua modul mengikuti pola:
- Daftar dengan pencarian/filter/paginasi.
- Tambah.
- Edit.
- Pratinjau bila relevan.
- Aktif/nonaktif atau draf/terbit.
- Soft delete dan restore bila data perlu dipulihkan.
- Hapus permanen hanya untuk Admin dengan konfirmasi.
- Validasi server-side dan otorisasi per aksi.

## 7.6 Pengaturan

Sediakan satu sumber kebenaran untuk:
- Nama resmi website.
- Logo dan favicon.
- Tagline (jika sudah disetujui).
- Alamat.
- Nomor kontak resmi.
- Email.
- Jam layanan.
- Lokasi/peta.
- Media sosial.
- Metadata SEO default.

Jangan menyimpan nilai sensitif atau konfigurasi rahasia aplikasi di tabel settings.

---

# 8. Model Data dan Rekomendasi Database

Skema berikut adalah rancangan konseptual yang harus disesuaikan melalui ERD dan migration sebelum coding. Gunakan foreign key, index, constraint, timestamps, dan soft deletes bila sesuai.

## 8.1 Tabel Inti

### `users`
- `id`
- `name`
- `username` (unique)
- `email` (unique)
- `password`
- `role` atau relasi role/permission
- `is_active`
- `last_login_at`
- timestamps

### `settings`
- `id`
- `key` (unique)
- `value` (nullable/text/json sesuai kebutuhan)
- `group`
- timestamps

### `unit_categories`
- `id`
- `name`
- `slug` (unique)
- `description`
- `cover_image`
- `sort_order`
- `is_active`
- SEO fields
- timestamps, soft deletes

### `units`
- `id`
- `unit_category_id` (FK)
- `name`
- `slug` (unique)
- `summary`
- `description`
- `cover_image`
- `manager_name` (nullable; publikasi sesuai persetujuan)
- `contact_details` (nullable; jangan otomatis tampil)
- `sort_order`
- `is_active`
- SEO fields
- timestamps, soft deletes

### `products`
- `id`
- `unit_id` (FK)
- `name`
- `slug` (unique)
- `description`
- `price` (decimal, nullable hanya jika kebijakan harga mengizinkan)
- `price_unit` (nullable; mis. per kg/per paket)
- `currency` (default IDR)
- `status` (`available`, `out_of_stock`, `inactive`)
- `main_image`
- `sort_order`
- `price_updated_at`
- timestamps, soft deletes

### `posts`
- `id`
- `author_id` (FK users)
- `title`
- `slug` (unique)
- `category` (`activity`, `announcement`)
- `excerpt`
- `body`
- `featured_image`
- `status` (`draft`, `published`, `archived`)
- `published_at`
- SEO fields
- timestamps, soft deletes

### `galleries` dan/atau `gallery_albums`
- Album: `id`, `title`, `slug`, `description`, `sort_order`, `is_active`
- Foto: `id`, `album_id`, `title`, `image_path`, `caption`, `alt_text`, `sort_order`
- timestamps, soft deletes

### `staff`
- `id`
- `name`
- `position`
- `photo`
- `sort_order`
- `is_active`
- timestamps

### `documents`
- `id`
- `title`
- `description`
- `file_path`
- `mime_type`
- `is_public`
- `approved_by` (nullable FK users)
- `approved_at`
- timestamps

### `business_statistics`
- `id`
- `unit_id` (nullable untuk agregat tingkat BUMDes; gunakan aturan yang eksplisit)
- `unit_category_id` (nullable bila statistik tingkat kelompok)
- `metric` (`turnover`, `revenue`, `profit`, atau indikator operasional terdefinisi)
- `period_type` (`monthly`, `yearly`)
- `period_start`
- `period_end`
- `value` (decimal)
- `currency` atau `unit_label`
- `source_note`
- `status` (`draft`, `submitted`, `approved`, `rejected`, `withdrawn`)
- `created_by`
- `submitted_at`
- timestamps

### `statistic_approvals` atau `statistic_versions`
- `id`
- `business_statistic_id`
- `version`
- `reviewer_id`
- `decision` (`approved`, `rejected`)
- `note`
- `decided_at`
- `snapshot` (opsional JSON untuk jejak versi)
- timestamps

### `audit_logs`
- `id`
- `actor_id`
- `action`
- `subject_type`
- `subject_id`
- `before` / `after` (JSON yang disaring dari data sensitif)
- `ip_address` (retensi sesuai kebijakan)
- `created_at`

### `messages` (hanya jika formulir kontak disetujui)
- `id`
- `name`
- `contact`
- `subject`
- `body`
- `is_read`
- `created_at`
- `deleted_at` atau status arsip sesuai retensi

### `daily_visits` (opsional)
- `id`
- `visit_date`
- `count`
- unique index pada tanggal
- Definisikan apakah hitungan berupa request, sesi, atau pengunjung unik; jangan menyebutnya “pengunjung unik” jika sistem hanya menghitung page request.

## 8.2 Aturan Integritas

- Gunakan foreign key dan kebijakan penghapusan yang aman.
- Slug harus unik.
- Nilai uang disimpan sebagai decimal, bukan float.
- Periode statistik disimpan sebagai tanggal awal/akhir atau periode terstruktur.
- Gunakan constraint untuk status dan kombinasi periode bila relevan.
- Semua timestamp disimpan konsisten (UTC disarankan) dan ditampilkan dengan zona waktu yang dikonfigurasi.
- Jangan menyimpan transaksi individual dalam tabel statistik publik.
- Jangan memasukkan data nasabah/simpan-pinjam ke database website publik.
- Siapkan ERD sebelum migration final.

---

# 9. Keamanan, Privasi, dan Kepatuhan

Persyaratan minimum:

- HTTPS wajib di produksi.
- `APP_DEBUG=false` dan konfigurasi production benar.
- Session cookie `Secure`, `HttpOnly`, `SameSite=Lax` atau lebih ketat sesuai kebutuhan.
- CSRF protection pada seluruh form yang mengubah data.
- Validasi input server-side.
- Escape output; sanitasi HTML rich text dengan allowlist.
- Proteksi SQL injection melalui Eloquent/query binding.
- Proteksi mass assignment melalui `$fillable`/`$guarded` yang tepat.
- Rate limiting untuk login, form publik, dan endpoint sensitif.
- Validasi upload berdasarkan MIME, ukuran, ekstensi, dan bila perlu dimensi; jangan percaya nama file dari browser.
- Nama file dibuat acak; cegah path traversal.
- PDF dan gambar disimpan pada storage yang aman.
- Admin route diberi middleware auth dan policy.
- Admin tidak diindeks mesin pencari.
- Log aktivitas untuk login, perubahan role, publikasi konten, persetujuan statistik, perubahan data penting, dan penghapusan.
- Backup database harian dan file secara berkala; lakukan uji restore.
- Secret dan `.env` tidak boleh masuk version control.
- Dependensi dipantau dan diperbarui.
- Jangan menampilkan data keuangan rinci, data pelanggan, identitas individu, rekening, saldo, atau data pinjaman.
- Sediakan kebijakan retensi dan penghapusan data pesan jika formulir kontak digunakan.
- Terapkan prinsip minimisasi data pribadi.

---

# 10. UI/UX dan Design System

## 10.1 Arah Art Direction

**Tema utama: “Modern Rural – Rice Field & Community Economy”.**

Gabungkan kesan profesional dan modern dengan identitas pedesaan:
- Sawah hijau, padi, pematang, air, bukit, pepohonan, dan aktivitas masyarakat.
- Bentuk organik/gelombang yang terinspirasi kontur sawah dan aliran air.
- Ilustrasi/tekstur dekoratif tipis; jangan membuat UI terasa seperti poster wisata.
- Foto asli BUMDes dan desa lebih diutamakan setelah tersedia.
- Gunakan visual AI sebagai placeholder konsep, bukan dokumentasi faktual.

## 10.2 Palet Warna

Gunakan palet Forest–Ocean dari PRD awal sebagai titik awal:

| Token | Warna | Penggunaan |
|---|---|---|
| Forest 50 | `#f0fdf4` | Background lembut |
| Forest 100 | `#dcfce7` | Border lembut |
| Forest 200 | `#bbf7d0` | Hover/background |
| Forest 500 | `#22c55e` | Aksen hijau |
| Forest 600 | `#16a34a` | Tombol/aksi utama |
| Forest 700 | `#15803d` | Warna brand utama |
| Forest 800 | `#166534` | Heading/overlay |
| Forest 900 | `#14532d` | Hero/footer |
| Ocean 50 | `#f0f9ff` | Background pendukung |
| Ocean 100 | `#e0f2fe` | Border/background |
| Ocean 500 | `#0ea5e9` | Aksen biru |
| Ocean 600 | `#0284c7` | Aksi sekunder |
| Ocean 700 | `#0369a1` | Heading/aksen |
| Slate | Tailwind slate | Teks dan elemen netral |

Warna akhir harus diuji kontrasnya. Jangan menggunakan warna hanya karena dekoratif jika mengurangi keterbacaan.

## 10.3 Tipografi dan Komponen

- Font utama Inter atau system sans-serif fallback.
- H1 responsif, tegas, maksimal dua sampai tiga baris di desktop.
- H2/H3 mengikuti hierarki semantik.
- Container maksimum sekitar 1200–1280px.
- Grid dan spacing konsisten menggunakan token.
- Card rounded-xl/2xl, border halus, shadow secukupnya.
- Tombol memiliki hover, focus, active, disabled, dan loading states.
- Ikon Lucide dengan ukuran dan stroke konsisten.
- Hindari glassmorphism berlebihan; gunakan hanya untuk elemen overlay yang memang memerlukan efek kaca.
- Hindari animasi yang mengganggu atau menyebabkan motion sickness.

## 10.4 Aksesibilitas

Target minimal WCAG 2.2 AA:
- Kontras teks normal minimal 4.5:1, teks besar minimal 3:1.
- Semua kontrol dapat dioperasikan dengan keyboard.
- Focus indicator terlihat.
- Landmark dan heading semantik.
- Label form jelas.
- Alt text bermakna untuk gambar informatif; alt kosong untuk dekoratif.
- Jangan menyampaikan status hanya melalui warna.
- Grafik memiliki ringkasan teks dan tabel data alternatif.
- Hormati `prefers-reduced-motion`.
- Area sentuh cukup besar dan tidak terlalu rapat.
- Dropdown, dialog, drawer, dan lightbox memiliki perilaku aksesibel.

## 10.5 Responsivitas

Uji setidaknya pada lebar:
- 360px (ponsel kecil).
- 390–430px (ponsel umum).
- 768px (tablet).
- 1024px (laptop kecil).
- 1280px dan lebih (desktop).

Periksa:
- Navbar dan menu mobile.
- Hero crop dan posisi teks.
- Grid kartu.
- Tabel statistik.
- Grafik dan legenda.
- Form admin.
- Modal, dropdown, dan drawer.
- Footer.

Jangan hanya mengecilkan tampilan desktop. Susun ulang konten sesuai prioritas pada layar kecil.

---

# 11. Performa, SEO, dan Kualitas

## 11.1 Performa

Target awal:
- Core Web Vitals: usahakan LCP ≤2.5 detik, INP ≤200ms, CLS ≤0.1 pada persentil ke-75 jika pengukuran lapangan tersedia.
- Hero image dioptimalkan dan tidak menjadi file raksasa.
- Gambar non-kritis lazy-loaded.
- Set dimensi gambar untuk mencegah layout shift.
- Build dan minify CSS/JS.
- Gunakan pagination dan query yang efisien.
- Cache konfigurasi, route, view, dan data publik yang sesuai.
- Jangan mengirim semua data statistik mentah ke browser.
- Grafik hanya memuat data sesuai filter/periode yang dipilih.

## 11.2 SEO

- Title dan meta description unik.
- Canonical URL.
- Open Graph.
- Sitemap otomatis.
- Robots.txt.
- Slug yang mudah dibaca.
- Structured data sesuai konten dan benar-benar valid.
- Alt text gambar.
- Satu H1 utama per halaman.
- Konten draf, halaman admin, dan data privat tidak diindeks.
- Jangan memasukkan placeholder ke metadata publik.

## 11.3 Browser dan Perangkat

Uji versi stabil terbaru Chrome, Firefox, Safari, Edge, Android Chrome, dan Safari iOS jika perangkat tersedia.

---

# 12. Testing dan Acceptance Criteria

## 12.1 Backend dan Keamanan

- [ ] Root domain membuka website publik.
- [ ] `/admin` mengalihkan pengguna yang belum login ke halaman login.
- [ ] Registrasi publik tidak tersedia.
- [ ] Login menerima email atau username.
- [ ] Session diregenerasi setelah login dan diinvalidasi saat logout.
- [ ] Throttling login bekerja.
- [ ] Role/policy diuji di backend, bukan hanya UI.
- [ ] Pengguna nonaktif tidak dapat login.
- [ ] Validasi upload, sanitasi rich text, CSRF, dan rate limit aktif.
- [ ] Data draf tidak dapat diakses publik.
- [ ] Slug unik.
- [ ] Error produksi tidak membocorkan stack trace atau credential.

## 12.2 Unit Usaha dan Katalog

- [ ] Admin dapat membuat dan mengubah kelompok unit usaha.
- [ ] Setiap kelompok memiliki halaman publik sendiri.
- [ ] Admin dapat menghubungkan unit ke kelompok.
- [ ] Setiap unit memiliki halaman detail sendiri.
- [ ] Produk terhubung ke unit usaha.
- [ ] Harga produk tampil sesuai konfigurasi.
- [ ] Produk tersedia tampil dengan status tersedia.
- [ ] Produk habis tetap tampil dengan badge habis.
- [ ] Produk tidak aktif tidak dapat dilihat publik.
- [ ] Tidak ada tombol WhatsApp, pemesanan, checkout, atau pembayaran pada katalog.

## 12.3 Infografis dan Persetujuan

- [ ] Omzet, pendapatan, dan laba tampil sebagai metrik terpisah.
- [ ] Data agregat tidak memuat transaksi individual.
- [ ] Filter unit dan periode bekerja.
- [ ] Grafik dan tabel data menampilkan sumber/periode yang sama.
- [ ] Data draft/submitted/rejected tidak tampil pada endpoint publik.
- [ ] Hanya data approved yang tampil.
- [ ] Persetujuan mencatat penyetuju, waktu, keputusan, dan catatan.
- [ ] Perubahan pada data yang sudah disetujui menghasilkan jejak versi/audit.
- [ ] Data kosong tidak diganti dengan angka dummy.
- [ ] Grafik memiliki alternatif tabel/ringkasan yang aksesibel.
- [ ] Data sensitif tidak dikirim ke browser.

## 12.4 Konten dan UI

- [ ] Kategori informasi hanya Kegiatan dan Pengumuman.
- [ ] Semua halaman memiliki state loading, empty, error, dan success yang relevan.
- [ ] Navbar aktif dan responsif.
- [ ] Menu mobile dapat dioperasikan dengan keyboard dan touch.
- [ ] Kontras dan focus state memenuhi target aksesibilitas.
- [ ] Gambar memiliki alt text yang sesuai.
- [ ] Halaman 404 tersedia.
- [ ] Tidak ada teks atau angka placeholder yang terlihat di produksi.

## 12.5 Skenario UAT

1. Admin membuat kelompok unit usaha dan menerbitkannya; kelompok muncul di halaman `/unit-usaha`.
2. Admin menambahkan unit ke kelompok; unit tampil pada halaman kelompok dan memiliki detail sendiri.
3. Admin menambahkan produk beserta harga; produk muncul pada katalog.
4. Admin mengubah status produk menjadi Habis; badge Habis muncul di publik.
5. Admin mengubah status menjadi Tidak Aktif; produk tidak lagi muncul di katalog publik.
6. Editor memasukkan statistik dan mengajukannya; data belum muncul di infografis.
7. Direktur/Admin menyetujui statistik; data muncul pada grafik dan tabel publik.
8. Pengunjung memfilter grafik berdasarkan unit dan periode; semua visualisasi memperbarui data yang sama.
9. Editor mencoba menyetujui statistik tanpa permission; server menolak dengan 403.
10. Pengguna belum login membuka `/admin`; diarahkan ke login.
11. Pengunjung mencoba URL detail konten draf; server mengembalikan 404 atau respons aman yang setara.
12. Admin memeriksa tampilan mobile dan desktop; tidak ada overflow horizontal yang tidak disengaja.

---

# 13. Skills yang Perlu Digunakan

Bagian ini adalah daftar kompetensi/skill kerja yang perlu diaktifkan oleh developer atau AI coding agent. Jika lingkungan kerja memiliki sistem skill/plugin khusus, cari dan gunakan skill yang benar-benar tersedia. Jangan mengklaim telah memanggil skill/tool yang tidak tersedia.

## 13.1 Skill wajib

| Skill | Tujuan | Hasil yang diharapkan |
|---|---|---|
| Product Requirements Analysis | Mengubah kebutuhan pemilik menjadi requirement terukur | Requirement, asumsi, keputusan, acceptance criteria |
| Fullstack Web Development | Membangun fitur end-to-end | Route, controller, model, migration, view, validasi, test |
| Laravel Architecture | Mengikuti praktik Laravel yang aman dan maintainable | Struktur aplikasi, Eloquent, Form Request, Policy, service |
| Database Design & SQL | Merancang relasi, constraint, index, dan query | ERD, migration, query efisien |
| UI/UX Design | Merancang alur pengguna dan hierarki informasi | User flow, sitemap, wireframe, state design |
| Responsive Web Design | Menjamin pengalaman mobile/tablet/desktop | Layout adaptif dan teruji |
| Design Systems & Tailwind CSS | Menjaga konsistensi komponen dan token | Token warna, typography, spacing, reusable components |
| Data Visualization | Menampilkan data unit dan keuangan dengan benar | Grafik donut, bar, line, tabel alternatif, filter |
| Data Governance & Approval Workflow | Mengendalikan kualitas dan publikasi statistik | Draft-submit-review-approve, audit trail |
| Web Security | Mengamankan autentikasi, otorisasi, input, upload, dan data | Security controls dan test |
| Accessibility (WCAG) | Membuat UI inklusif | Keyboard navigation, contrast, semantic HTML |
| SEO & Web Performance | Meningkatkan discoverability dan kecepatan | Metadata, sitemap, optimized assets, Core Web Vitals |
| QA & Automated Testing | Memastikan fitur bekerja sesuai acceptance criteria | Unit/feature/browser tests dan UAT checklist |

## 13.2 Skill pendukung

- Technical writing dan dokumentasi developer.
- Git workflow dan code review.
- Deployment Linux/web hosting.
- Backup, restore, dan incident response dasar.
- Image optimization dan art direction.
- Content design/copywriting Bahasa Indonesia.
- Privacy-by-design dan data minimization.

## 13.3 Urutan pemakaian skill

1. **Product analysis:** validasi keputusan, data yang belum tersedia, ruang lingkup MVP.
2. **UI/UX:** sitemap, user flow, wireframe, design tokens, responsive states.
3. **Database design:** ERD, relasi, approval workflow, migration plan.
4. **Laravel architecture:** struktur route, controller, model, policy, service, dan request.
5. **Implementation:** bangun fitur secara vertikal per modul.
6. **Data visualization:** implementasi grafik setelah definisi metrik disetujui.
7. **Security & accessibility:** review sejak awal, bukan hanya sebelum rilis.
8. **QA:** jalankan test, UAT, performance, dan deployment checklist.
9. **Documentation:** perbarui README, `.env.example`, migration/seeder, dan panduan admin.

---

# 14. Instruksi Operasional untuk AI Coding Agent

## 14.1 Sebelum Mengubah Kode

1. Baca `AGENTS.md` sepenuhnya.
2. Periksa struktur repository, `composer.json`, `package.json`, route, migration, model, test, dan konfigurasi.
3. Jangan mengasumsikan proyek kosong.
4. Identifikasi versi Laravel/PHP dan dependency aktual.
5. Buat ringkasan rencana perubahan sebelum melakukan perubahan lintas modul.
6. Jika requirement bertentangan, utamakan keputusan eksplisit pada Bagian 2 dan minta klarifikasi untuk keputusan yang belum ada.
7. Jangan mengubah stack atau arsitektur utama tanpa alasan teknis dan persetujuan.

## 14.2 Cara Implementasi

- Kerjakan per modul secara vertikal: database → model → policy → request validation → controller/service → view → test.
- Gunakan komponen Blade reusable untuk navbar, footer, card, badge, breadcrumb, pagination, form field, modal, toast, dan chart wrapper.
- Pisahkan layout publik, admin, dan auth.
- Gunakan route name yang konsisten.
- Gunakan eager loading dan pagination.
- Jangan memasukkan business logic penting ke Blade.
- Jangan mengandalkan validasi JavaScript saja.
- Jangan mengandalkan UI hiding sebagai otorisasi.
- Jangan menyimpan angka statistik di source code.
- Jangan memublikasikan statistik sebelum approval.
- Jangan menambahkan tombol WhatsApp ke produk/katalog.
- Jangan mengisi nama kelompok/unit berdasarkan contoh placeholder.
- Jangan membuat data seed fiktif tampak sebagai data asli. Gunakan data demo hanya pada environment local/testing dan beri label jelas.

## 14.3 Kualitas Kode

- Kode harus terbaca, konsisten, dan tidak duplikatif.
- Hindari overengineering.
- Hindari controller besar dan query tersebar.
- Tangani error secara eksplisit.
- Jangan menelan exception tanpa logging/penanganan.
- Jangan mencatat password, token, isi pesan sensitif, atau data pribadi ke log.
- Tambahkan test untuk bug yang diperbaiki.
- Jalankan formatter, static analysis, dan test suite yang tersedia.
- Jika test tidak dapat dijalankan, jelaskan alasan dan dampaknya.

## 14.4 Definition of Done untuk Setiap Fitur

Fitur dianggap selesai bila:
- Requirement dan acceptance criteria terpenuhi.
- Validasi dan otorisasi server-side tersedia.
- Tampilan desktop dan mobile selesai.
- Loading, empty, error, success, dan disabled state relevan tersedia.
- Aksesibilitas dasar diperiksa.
- Automated test ditambahkan/diperbarui.
- Tidak ada data dummy atau placeholder yang bocor.
- Dokumentasi terkait diperbarui.
- Tidak ada regression pada fitur terkait.

## 14.5 Format Laporan Pekerjaan

Setiap penyelesaian tugas, laporkan:
1. Ringkasan perubahan.
2. File utama yang dibuat/diubah.
3. Migration/command yang perlu dijalankan.
4. Test yang dijalankan dan hasilnya.
5. Risiko, asumsi, atau keputusan yang masih dibutuhkan.
6. Langkah manual yang perlu dilakukan pemilik proyek.

---

# 15. Rencana Tahapan Pengembangan

## Fase 0 — Discovery dan Validasi

- Konfirmasi alamat, domain, kontak, tagline, logo, profil, legalitas.
- Kumpulkan daftar kelompok dan unit usaha aktual.
- Kumpulkan katalog produk, harga, satuan, foto, dan status.
- Sepakati definisi omzet, pendapatan, laba dan sumber pembukuannya.
- Sepakati siapa yang boleh menginput dan menyetujui statistik.
- Konfirmasi fitur formulir kontak, album galeri, jumlah role, dan kebijakan retensi data.
- Finalisasi sitemap, ERD, wireframe, dan design system.

**Exit criteria:** tidak ada keputusan kritis yang masih ambigu untuk modul yang akan dibangun.

## Fase 1 — Fondasi

- Setup Laravel, database, Vite, Tailwind, Alpine.
- Layout publik, admin, auth.
- Autentikasi, role/policy, logging dasar.
- Design tokens dan komponen dasar.
- CI/test baseline.

## Fase 2 — Konten dan Profil

- Profil BUMDes.
- Struktur organisasi.
- Legalitas.
- Kegiatan dan pengumuman.
- Galeri.
- SEO dasar.

## Fase 3 — Unit Usaha dan Katalog

- CRUD kelompok.
- CRUD unit.
- Halaman kelompok.
- Halaman detail unit.
- CRUD produk.
- Katalog publik dan status produk.

## Fase 4 — Infografis dan Approval

- Definisi metrik.
- Input statistik.
- Workflow persetujuan.
- Audit trail.
- Endpoint agregat.
- Filter unit dan periode.
- Donut/pie, bar, line, KPI, dan tabel alternatif.
- Pengujian privasi dan akurasi.

## Fase 5 — Penyelesaian dan Rilis

- UAT bersama BUMDes.
- Aksesibilitas dan responsive QA.
- Performance dan SEO check.
- Backup/restore test.
- Deployment dan HTTPS.
- Dokumentasi admin.
- Serah terima.

Urutan dapat disesuaikan berdasarkan prioritas, tetapi workflow persetujuan statistik dan definisi metrik harus selesai sebelum infografis keuangan dipublikasikan.

---

# 16. Checklist Informasi yang Harus Disediakan BUMDes

Jangan mengarang data berikut. Tandai statusnya dan minta dari pemilik proyek.

| Data | Status saat dokumen dibuat |
|---|---|
| Nama resmi | Terkonfirmasi: BUMDes BANYU BENING |
| Logo resmi | Belum tersedia/menunggu |
| Tagline | Usulan, belum dikonfirmasi |
| Desa, kecamatan, kabupaten | Belum dikonfirmasi |
| Alamat kantor | Belum dikonfirmasi |
| Domain | Belum dikonfirmasi |
| Nomor kontak institusi | Belum dikonfirmasi |
| Email resmi | Belum dikonfirmasi |
| Jam layanan | Belum dikonfirmasi |
| Sejarah BUMDes | Menunggu materi resmi |
| Visi dan misi | Menunggu materi resmi |
| Nama Direktur dan pengurus | Menunggu data resmi |
| Struktur organisasi | Menunggu data resmi |
| Legalitas yang boleh dipublikasikan | Menunggu persetujuan |
| Kelompok unit usaha | Menunggu daftar resmi |
| Daftar unit usaha per kelompok | Menunggu daftar resmi |
| Katalog produk | Menunggu daftar resmi |
| Harga dan satuan produk | Menunggu data resmi |
| Foto unit dan produk | Menunggu materi |
| Definisi omzet/pendapatan/laba | Perlu kesepakatan BUMDes |
| Sumber data statistik | Perlu ditentukan |
| Periode pelaporan | Bulanan/tahunan disetujui sebagai pilihan input; kalender final perlu ditentukan |
| Penyetuju statistik | Direktur/Admin disetujui; role teknis perlu ditetapkan |
| Formulir kontak | Belum diputuskan |
| Galeri berbasis album | Rekomendasi, perlu konfirmasi |
| Jumlah akun dan role final | Perlu konfirmasi |

---

# 17. Catatan Rilis dan Pemeliharaan

## Sebelum Rilis

- [ ] Domain dan DNS dikonfigurasi.
- [ ] Hosting memenuhi versi PHP dan ekstensi yang dibutuhkan.
- [ ] `APP_ENV=production`, `APP_DEBUG=false`.
- [ ] HTTPS dan redirect canonical aktif.
- [ ] Database production dibuat dengan credential terpisah.
- [ ] Migration dijalankan.
- [ ] Akun Admin pertama dibuat dengan cara aman.
- [ ] Storage permission benar dan upload diuji.
- [ ] Build frontend production selesai.
- [ ] Sitemap dan robots.txt diperiksa.
- [ ] Admin route tidak terindeks.
- [ ] Backup otomatis aktif dan restore diuji.
- [ ] Konten placeholder dibersihkan.
- [ ] Statistik publik telah mendapat persetujuan.
- [ ] Tidak ada kredensial atau data rahasia di repository.

## Pemeliharaan

- Perbarui konten kegiatan dan pengumuman secara berkala.
- Perbarui harga dan status produk sesuai kondisi aktual.
- Input dan review statistik mengikuti jadwal pelaporan.
- Audit akses akun secara berkala.
- Nonaktifkan akun pengelola yang tidak lagi bertugas.
- Perbarui dependency dan patch keamanan.
- Periksa log error dan percobaan login.
- Backup database dan file sesuai jadwal.
- Uji restore secara berkala.
- Periksa tautan, SEO, performa, dan tampilan mobile.

---

---

# 19. Addendum v3.1 — Identitas Visual, UI/UX, Pengaduan, dan Hardening (24 Desember 2026)

> Addendum ini adalah keputusan final pemilik produk; bila bertentangan dengan ketentuan terdahulu, addendum menang. Seluruh item di bawah sudah diimplementasikan pada branch kerja dan dirangkum juga di README.

## 19.1 Identitas Visual Final

| Elemen | Nilai final |
|---|---|
| Primary | Emerald-700 `#047857` (tombol utama, menu aktif, focus ring) |
| Secondary | Slate-900 `#0f172a` (judul, overlay hero) |
| Accent | Amber-600 `#d97706` — hemat, hanya badge/sorotan |
| Latar | Slate-50 `#f8fafc` |
| Font heading | Plus Jakarta Sans 600–800, tracking tight (≈ -0.02em) |
| Font teks | Inter 16px, leading ≈ 1.65 |

## 19.2 UI/UX Publik (wajib)

1. **Top Info Bar**: jadwal layanan/pengumuman berjalan di atas header (marquee CSS ~28 dtk), berhenti saat hover.
2. **Header sticky glassmorphism**: `sticky top-0 z-50 bg-white/85 backdrop-blur-md border-b border-slate-200/70`; menu aktif diberi garis bawah emerald (`border-b-2`).
3. **Hero**: gradient overlay `from-slate-900/85 via-slate-900/60 to-transparent`; dua CTA — Unit Usaha (solid hijau) dan Pengaduan (outline putih).
4. **Scroll reveal** dengan Alpine Intersect (`opacity-0 translate-y-4` → `opacity-100 translate-y-0 duration-500 ease-out`); hormati `prefers-reduced-motion`.
5. **Animated counter** pada seksi Angka Transparansi beranda; sumber datanya tabel `statistik_desa`.
6. **Kartu berita**: hover lift (`hover:-translate-y-1 hover:shadow-lg`), foto zoom (`group-hover:scale-105 duration-500`), badge kategori Hijau=Kegiatan, Biru=Berita, Kuning=Pengumuman, estimasi waktu baca (200 kata/menit); halaman detail menampilkan hitungan dibaca.
7. **FAQ accordion** halaman `/layanan` dengan animasi halus (Alpine Collapse), lengkap dengan alur layanan.
8. **Sistem Pengaduan publik**: formulir dengan focus ring emerald + counter karakter isi aduan + honeypot; tiket unik format `BMD-YYYY-NNN` dengan tombol salin (berubah "Tersalin ✓"); pelacakan publik tiga status (Menunggu/Diproses/Selesai) + balasan resmi pengurus; **identitas pelapor tidak pernah tampil di halaman publik**.
9. **Floating WhatsApp resmi** + tombol kembali ke atas setelah 300 px; WA hanya muncul bila nomor sudah dikonfirmasi (bukan placeholder).

## 19.3 UX Admin (wajib)

1. Sidebar: item aktif `bg-emerald-50 text-emerald-700 border-r-4`; di HP menjadi drawer; badge jumlah (pesan belum dibaca, statistik menunggu, pengaduan menunggu).
2. Upload gambar **drag & drop** dengan pratinjau (dimensi + ukuran KB); border emerald saat dragover.
3. Tombol simpan berstatus **loading** (disabled + spinner + "Menyimpan...") untuk mencegah double-submit.
4. **Toast** sukses: slide-in kanan atas, hilang otomatis 4 detik.
5. **Modal hapus**: backdrop blur, panel scale-95 → scale-100, peringatan penghapusan permanen (menggantikan `confirm()` browser).

## 19.4 Data (skema addendum)

| Tabel / kolom | Tujuan |
|---|---|
| `pengaduan` | kode_tiket unik, nama/kontak pelapor, kategori_aduan (Layanan Unit Usaha / Infrastruktur Desa / Saran & Aspirasi / Lainnya), isi_aduan, lampiran nullable, status, balasan_admin, ip_address |
| `layanan_faq` | pertanyaan, jawaban, urutan (FAQ halaman layanan) |
| `statistik_desa` | label, nilai, urutan (Angka Transparansi beranda) |
| `profil_bumdes` | dipetakan ke tabel `settings` yang sudah ada — tidak dibuat tabel baru |
| `posts.views_count` | hitungan dibaca per berita |
| `users.last_login_at`, `users.last_login_ip` | audit login |
| `units.kontak_unit` | kontak penanggung jawab unit (tampil di halaman unit) |

## 19.5 Storage Lifecycle

- Setiap upload gambar otomatis dikompresi: lebar maksimum 1200 px, dikonversi WebP kualitas 80, target hasil ~250 KB (Intervention Image v3/GD; SVG/GIF/AVIF dilewati; fallback simpan asli bila GD gagal).
- File fisik lama dihapus saat foto diganti dan saat record terkait dihapus.

## 19.6 Keamanan (final)

- Tetap tanpa registrasi mandiri; URL login non-standar dipilih **`/admin/masuk`** (spec mengizinkan `/bumdes-panel/masuk` atau di bawah `/admin`).
- Policy password: `Password::min(8)->mixedCase()->numbers()` (menggantikan ketentuan min-10 lama) — berlaku di validasi user, profil, dan command `bumdes:admin`.
- Throttle: login 5/menit per IP+identitas (sudah ada); pengaduan 3/10 menit per IP + honeypot.
- `SESSION_ENCRYPT=true`, `SESSION_SECURE_COOKIE=true`, `SESSION_LIFETIME=60`.
- Log `last_login_at` + IP setiap login; regenerasi sesi saat login (sudah ada).
- `.htaccess` di `public/storage`: eksekusi PHP dimatikan; file executable dilayani sebagai teks biasa.
- Header keamanan `X-Frame-Options: SAMEORIGIN` + `X-Content-Type-Options: nosniff` di `public/.htaccess`; redirect HTTPS disiapkan (diaktifkan saat produksi).
- Produksi: `APP_ENV=production`, `APP_DEBUG=false`; app inti diletakkan di luar `public_html` — hanya folder `public/` diekspos.

## 19.7 QC 4 Kategori (kriteria penerimaan addendum)

1. **Fungsional E2E**: alur publikasi konten; alur pengaduan (kirim → tiket → lacak → balas); storage (kompresi otomatis + hapus file fisik).
2. **Keamanan**: tanpa `/register`, login non-standar, throttle, honeypot, validasi MIME, sanitasi rich text, hardening sesi.
3. **Performa**: muat halaman Slow 3G < 3 detik; CSS build < 35 KB; gambar terkompresi; lazy loading.
4. **Responsivitas & aksesibilitas**: 360/768/1366 tanpa overflow horizontal; tabel admin `overflow-x-auto`; kontras ≥ 4.5:1; tombol ≥ 44×44 px.

## 19.8 Peta Implementasi (untuk developer/agent)

- **Kompresi gambar**: `app/Support/FileUpload.php` → `FileUpload::image($file,$dir,$old=null)` (scaleDown 1200 px + WebP 80%, nama acak, skip svg/gif/avif, fallback raw); konfigurasi `config/security.php` (`image_max_width`, `image_quality`) + env `IMAGE_MAX_WIDTH`/`IMAGE_QUALITY`. Hapus fisik via `FileUpload::delete()`.
- **Pengaduan**: model `App\Models\Complaint` (+`Complaint::nextTicketCode()` anti-tabrakan), enum `ComplaintStatus`/`ComplaintCategory`, `ComplaintRequest` (honeypot `website` prohibited; lampiran jpg/jpeg/png/webp ≤ upload_max_kb; isi 20–2000 karakter), controller `PublicComplaint\ComplaintController` + `Admin\ComplaintController`, policy `ComplaintPolicy`. Route publik `GET/POST /pengaduan` (throttle `complaints` 3/10 mnt) + `GET /pengaduan/lacak`; admin resource `admin/complaints`. View: `complaints/create`, `complaints/track`, `admin/complaints/index|show`.
- **FAQ & statistik desa**: model `Faq`/`VillageStatistic` + policy + controller admin; route resource `admin/faqs`, `admin/village-statistics`; halaman publik `/layanan` (`layanan/index`); counter beranda disuntik dari `PublicHome\HomeController::villageStats`.
- **Helpers baru**: `reading_minutes($html)`, `wa_number($raw)` (null bila kosong/`TODO`); komposer `layouts.admin` menyediakan `unreadCount`, `pendingCount`, `pendingComplaints`.
- **Frontend**: tema Emerald di `resources/css/app.css` (skala `forest-*` = emerald, `clay-*` = slate, `ink-900`); `resources/js/app.js` menyediakan `reveal`, `counter`, `uploader({current})` + plugin Intersect/Collapse; komponen Blade `admin/components/image-uploader` dan `admin/components/confirm-delete` dipakai di semua form admin; toast + button loading di `layouts/admin`.
- **Login**: `routes/admin.php` — `GET/POST /admin/masuk` (nama route `login`), `/login` → redirect; `LoginController` mencatat `last_login_at`/`last_login_ip`.
- **`.htaccess`**: `public/storage/.htaccess` mematikan eksekusi PHP; `public/.htaccess` berisi header keamanan + catatan redirect HTTPS produksi.
- **QC**: checklist 4 kategori ada di README §7; uji dengan `vendor/bin/pest` (Pest) setelah `composer install`.

---

---

# 20. Addendum v3.2 — Peta Perencanaan Keamanan Standar BSSN & Peran Tunggal (24 Desember 2026)

> Addendum ini melengkapi §19. **Keputusan peran dari pemilik produk (24 Des 2026) mengesampingkan usulan dua tingkat (Super Admin/Operator)** pada dokumen BSSN: hanya ada satu peran `superadmin` yang mengakses seluruh pengaturan dashboard. Kolom `users.role` dan helper RBAC dipertahankan untuk ekspansi di masa depan.

## 20.1 Keputusan Peran Tunggal (menggantikan matriks RBAC §3.2)

- Peran `Role::SuperAdmin = 'superadmin'` — satu-satunya nilai; label "Super Admin".
- Seluruh policy (BaseRolePolicy) mengarahkan semua kemampuan ke superadmin.
- `bumdes:admin`, DatabaseSeeder, UserFactory default → superadmin.
- Form pengguna tidak lagi memilih role; akun yang dibuat admin memakai sandi yang diketahui orang lain → wajib ganti sandi saat login pertama.
- Workflow statistik tetap: draft → submitted → approved (Super Admin menginput dan menyetujui); riwayat approval tetap ter-audit.

## 20.2 Peta Keamanan BSSN — Status Implementasi

**1) Keamanan Lingkungan Server & Versi PHP**
- PHP 8.3+ wajib (composer.json `php: ^8.3`); README §4 instruksi set versi di cPanel/hPanel.
- Indikator siklus hidup PHP di dashboard (`App\Support\PhpLifecycle`): hijau didukung / kuning mendekati EOL (<90 hari) / merah EOL, dengan anjuran update.
- Isolasi direktori inti di luar `public_html` — wajib di README §9 + checklist go-live.
- Produksi: `APP_DEBUG=false` (checklist + `.env.example`).

**2) Kontrol Akses Portal Admin & Jaringan**
- Login hanya di `/admin/masuk` (`/login` redirect); tanpa registrasi mandiri (404).
- HTTPS/TLS: blok redirect siap aktif di `public/.htaccess` + `SESSION_SECURE_COOKIE=true` + HSTS.
- **Pembatasan IP opsional**: env `ADMIN_IP_WHITELIST` (IP lengkap, CIDR `x.x.x.x/24`, prefix `x.x.x.`) → middleware `admin.ip` pada halaman login + seluruh panel admin; kosong = mati.

**3) Manajemen Hak Akses & Penguatan Kredensial**
- Peran tunggal superadmin (lihat 20.1).
- Password `Password::min(8)->mixedCase()->numbers()`; **wajib ganti sandi bawaan saat login pertama** — kolom `users.password_changed_at` (null = belum diganti) + middleware `password.changed` mengunci ke halaman Profil (profil & logout tetap terbuka).
- Anti brute-force: maks 5 gagal/menit per IP & identitas, kunci 60 detik.
- Session hardening: `SESSION_ENCRYPT`, `SESSION_SECURE_COOKIE`, regenerasi ID saat login, idle 60 menit.

**4) Pengurangan Permukaan Serangan & Keamanan Unggah**
- `public/.htaccess`: tolak `.env*`, `.git`, `artisan`, `composer.*`, `*.bak|old|swp|sql|sqlite|sh|log`; RedirectMatch 404 untuk `/.git`, `/node_modules`, `/storage/{app,framework,logs}`.
- Unggahan: validasi MIME (jpg/jpeg/png/webp ≤ 2 MB), re-encode piksel (Intervention v3, ≤ 1200 px, WebP 80% — menghancurkan malware metadata), nama file acak, eksekusi PHP di `public/storage` dimatikan (`ForceType text/plain` + `php_flag engine off`).
- Formulir pengaduan: `strip_tags` + decode entitas saat validasi (anti-XSS), honeypot `website`, throttle 3/10 menit/IP; render selalu di-escape.
- Security headers: `X-Frame-Options SAMEORIGIN`, `X-Content-Type-Options nosniff`, **`Strict-Transport-Security` (HSTS)**, `Referrer-Policy`, `X-XSS-Protection`.

**5) Audit Log, Pemantauan & Penanganan Insiden**
- Audit trail `audit_logs`: login berhasil **dan gagal** (identitas, IP, user-agent), CRUD konten, perubahan status pengaduan, perubahan pengguna — pelaku/waktu/IP/browser.
- **Pemantauan anomali** di Log Audit (Super Admin): kartu "Login gagal 24 jam" (merah > 10), IP paling sering gagal (7 hari), filter kelompok (login, login-gagal, pengguna, statistik, konten).
- **Isolasi cepat**: menonaktifkan akun (atau mengganti sandinya) memutus seluruh sesi aktif akun tersebut (`sessions` table) + audit `user.deactivated`; middleware `active` menolak akun nonaktif.
- **Cadangan rutin**: command `bumdes:backup` (mysqldump/copy SQLite + ZIP folder unggahan; simpan 4 terakhir; `BACKUP_MYSQLDUMP_PATH` opsional), dijadwalkan mingguan (`Schedule::command('bumdes:backup')->weeklyOn(0, '01:00')`), panduan cron & panel hosting di README §17.5.

## 20.3 Pengujian BSSN (Pest)

`tests/Feature/BssnSecurityTest.php`: indikator PHP lifecycle, IP whitelist boleh/blokir, paksaan ganti sandi pertama (terbuka setelah PUT profil), audit login gagal, isolasi sesi saat nonaktif, ringkasan anomali Log Audit, `bumdes:backup` menghasilkan dump + pruning.


## 20.4 Peta Implementasi (untuk developer/agent)

- **Peran tunggal**: `app/Enums/Role.php` (SuperAdmin saja); `BaseRolePolicy` (isAdmin/isApprover/canManageContent → superadmin); `RoleMiddleware` param opsional; `UserFactory` default superadmin + state `mustChangePassword()`; `DatabaseSeeder` satu akun; `CreateAdminCommand` tanpa `--role`, set `password_changed_at=null`.
- **Migration 000116**: `users.password_changed_at` + normalisasi role lama → `superadmin`.
- **Middleware baru**: `EnsurePasswordChanged` (alias `password.changed`, di grup admin), `EnsureAdminIpAllowed` (alias `admin.ip`, membungkus grup login/profil + grup admin; config `security.admin_ip_whitelist`).
- **PhpLifecycle**: `app/Support/PhpLifecycle.php`; dashboard menyuntik `phpLifecycle` dan merender kartu status.
- **Audit**: `LoginController` mencatat `login.failed` (identitas + IP); `AuditLogController` memberi `failed24h`, `suspiciousIps`, filter `kelompok`; view audit-logs menampilkan kartu anomali + kolom browser.
- **Isolasi sesi**: `UserController::killSessions()` dipanggil saat deaktivasi & penghapusan (`DB::table('sessions')->where('user_id')`).
- **Backup**: `app/Console/Commands/BackupCommand.php` (`bumdes:backup [--keep=4] [--quiet]`) + `Schedule::weeklyOn(0,'01:00')` di `routes/console.php`.
- **Unggah/pengaduan**: `ComplaintRequest::prepareForValidation` strip_tags; `public/.htaccess` FilesMatch + RedirectMatch + HSTS.
- **Docs**: README §17 tabel status BSSN; checklist go-live item BSSN; `.env.example` + `ADMIN_IP_WHITELIST`, `BACKUP_MYSQLDUMP_PATH`.

---

---

# 21. Addendum v3.3 — Panel Baru, Listrik Desa, Infografis Animasi, Tema Otomatis, Dark Mode (24 Desember 2026)

> Semua item diimplementasikan pada branch kerja. Rujukan penggunaan: README bagian 18 (ringkasan teknis) dan bagian 19 (bahasa sederhana).

## 21.1 URL Panel Admin Baru

- Panel: /panel-admin-bumdes, login: /panel-admin-bumdes/masuk, profil: /panel-admin-bumdes/profil.
- URL lama /admin dan /admin/* di-redirect ke panel baru; /login tetap redirect ke route login. Nama route tidak berubah (admin.*) sehingga test dan view aman.

## 21.2 Pembayaran Listrik Desa

- Skema data (privasi terbatas): electricity_customers (customer_code unik, name, tariff, is_active) disimpan sekali; electricity_bills (FK pelanggan, period YYYY-MM, usage_kwh, base_amount, admin_bank_fee, service_fee, fine_amount) dihapus otomatis tiap awal bulan.
- Hitung total: saat tampil = tagihan + admin bank + biaya layanan + (denda bila hari 21-akhir). Status dari tanggal: 1-15 aktif (ikon centang hijau), 16-20 tenggang (titik kuning), 21-akhir denda (seru merah).
- Publik /pembayaran-listrik: form nama + ID (keduanya wajib cocok; ID case-insensitive; nama dinormalisasi spasi/huruf). Pesan gagal generik. Honeypot website; regex format ID; rate limit per IP; Eloquent parameterized (anti SQL injection); render escape (anti XSS).
- Admin: CRUD pelanggan dan tagihan (input ulang periode sama = timpa); reset manual per periode (konfirmasi) + command bumdes:electricity:reset terjadwal tanggal 1 pukul 00:05; nilai bawaan admin bank dan biaya layanan dari Pengaturan.

## 21.3 Laporan Keuangan (Infografis Animasi)

- Data: financial_reports (period, report_type: laba_rugi|arus_kas|neraca|perubahan_modal, item_group, label, amount nullable, is_total, urutan) + financial_notes (period, title, description, urutan). Enum FinancialReportType.
- Admin: admin/finance CRUD lengkap + unduh admin/finance/unduh?period= -> halaman cetak (kop, tabel, catatan, TTD, auto window.print) — hanya Super Admin (policy + auth).
- Publik /infografis: seksi animasi — bar animasi berbasis IntersectionObserver (data-bar + CSS transition), donut aset Chart.js (animasi saat masuk viewport); TANPA tombol unduh di publik.
- Angka 100% diisi Super Admin dari laporan resmi (belum ada data = seksi tidak tampil).

## 21.4 Kalender Otomatis Tema Hari Besar (Zero-Maintenance)

- App\Services\SeasonalThemeService (singleton): kalender tetap Tahun Baru (31 Des-2 Jan) dan Kemerdekaan (15-19 Ags); Idul Fitri H-1 s.d. H+3 tanggal 1 Syawal via IntlDateFormatter islamic-umalqura (fallback aman bila ekstensi intl tidak ada — dua tema kalender tetap tetap berjalan). Zona Asia/Jakarta.
- Master toggle seasonal_enabled (Pengaturan, type toggle) — OFF = terkunci Default meski sedang hari besar; status blocked tampil di dashboard.
- Greeting 3 kolom (greeting_new_year / greeting_independence / greeting_eid) — bawaan otomatis bila kosong.
- Tampilan publik: partials/seasonal-banner (banner gradient + ornamen SVG ringan per tema); tercabut otomatis pada 00:00 WIB hari setelah rentang.
- QC: SeasonalThemeTest dengan Carbon::setTestNow() (1 Jan, 31 Des, 3 Jan, 17 dan 20 Ags, 10 Okt, 19/20/24 Mar 2026 untuk Idul Fitri, toggle OFF, greeting kustom).

## 21.5 UI/UX Publik

- Logo dan favicon resmi di public/brand/logo.png dan public/favicon.png (tanpa bingkai; navbar/admin h-11/h-8 w-auto object-contain); logo tetap bisa diganti via Pengaturan.
- Navbar dropdown: kelompok Profil/Layanan/Informasi; desktop hover (Alpine + transition), mobile akordeon x-collapse.
- Dark/light mode: custom-variant dark + toggle ikon (Alpine themeToggle, localStorage bumdes-theme, script anti-FOUC di head); komponen CSS (card/input/btn/badge) ber-dark:.
- Carousel pengurus pop-out di Tentang (Alpine staffCarousel: scroll-snap + panah + modal scale-95 ke scale-100).
- Bot Aduan: kartu bot (lucide bot) + tombol topik -> Google Form (complaint_google_form_url, Pengaturan) + tombol Chat CS via WhatsApp (wa.me) — keduanya gratis dan stabil.
- Running text bawah navbar (ticker_text) + info bar atas (sudah ada).
- Jam digital di hero beranda (Alpine clock, WIB, tanggal lengkap).

## 21.6 Panel Admin

- Lonceng notifikasi header (badge gabungan pengaduan+statistik+pesan; dropdown 3 tautan modul) + jam digital header.
- Kartu status tema otomatis di Dashboard (Status Saat Ini: ... aktif otomatis hingga ...) + pintasan Pengaturan.
- Sidebar: menu baru Pembayaran Listrik dan Laporan Keuangan.
- Pengaturan: type toggle (sakelar) ditambah di SettingController dan view.

## 21.7 QC dan Tests v3.3

- ElectricityTest (9 kasus): lookup cocok/gagal generik, status ikon per rentang tanggal (Carbon::setTestNow 10/18/25), honeypot + regex injection, RBAC nonaktif, updateOrCreate idempotent, reset manual dan command.
- SeasonalThemeTest (6 kasus): time-travel tema tetap dan Hijriah, toggle OFF, greeting kustom.
- FinanceAndPanelTest (7 kasus): CRUD laporan dan catatan, unduh khusus superadmin, publik tanpa unduh, redirect /admin, login /panel-admin-bumdes/masuk, RBAC nonaktif.

## 21.8 Peta Implementasi v3.3 (untuk developer/agent)

- Migration: 000117_create_electricity_tables (customers + bills; unique [customer, period]), 000118_create_financial_reports_tables (reports + notes; index [period, report_type]).
- Routes: routes/admin.php prefix panel-admin-bumdes + legacy /admin dan /admin/{any} redirect; baru: electricity-customers, electricity-bills (+reset), finance (+finance-notes, finance/unduh); routes/web.php baru: GET/POST /pembayaran-listrik.
- Controllers: PublicElectricity\ElectricityCheckController (normalisasi nama, RateLimiter 10/menit/IP), Admin\ElectricityCustomerController, Admin\ElectricityBillController (updateOrCreate idempotent + resetForm/reset), Admin\FinancialReportController (+notes +download/print view), PublicStatistic\StatisticController +data finance.
- Service: SeasonalThemeService (FIXED_RANGES + eidStart() pemindai IntlDateFormatter Februari-Juni; fallback null bila intl absen); composer view layouts.app mengirim season dan tickerText; DashboardController mengirim season.
- Frontend: resources/js/app.js + komponen clock, themeToggle, staffCarousel, financeAnim + IntersectionObserver data-bar; resources/css/app.css + custom-variant dark, .scroll-snap, [data-bar], blok .dark komponen.
- Views baru: partials/seasonal-banner, electricity/index, statistics/_finance, admin/electricity/{customers,bills,reset}, admin/finance/{index,print}; navigation ditulis ulang (dropdown + ticker + toggle tema); admin header (bell + clock + logo) dan sidebar (menu zap/landmark).
- Settings baru (SettingsSeeder): ticker_text, complaint_google_form_url, seasonal_enabled, greeting_* (3), electricity_admin_bank_default, electricity_service_fee_default; type baru toggle (SettingController + view).
- Aset: public/brand/logo.png, public/favicon.png, docs/referensi/infografis-laporan-keuangan.jpeg (referensi layout; angka contoh TIDAK dipakai sebagai data).

---

## 21.9 Peta Implementasi v3.3.1 — Layanan Digital

- Migration `000119_create_digital_services_table` (index category + is_active; urutan unsignedSmallInteger).
- Enum `App\Enums\DigitalServiceCategory` (7 kasus; label(), icon() lucide, iconClass() ber-`dark:`; options() untuk dropdown panel).
- Model `DigitalService` (casts, scopeActive, scopeOrdered, categoryEnum()); Policy superadmin via BaseRolePolicy; `DigitalServiceRequest` (Rule::in kategori, max length, is_active boolean, urutan 0-999).
- Controller `Admin\DigitalServiceController` (index/store/update/destroy + AuditLog `digital_service.{created,updated,deleted}`; redirect update dengan anchor `#digital-service-{id}`).
- Route: `Route::resource('digital-services', ...)->only(index,store,update,destroy)->parameters(['digital_service' => 'digitalService'])` di dalam prefix panel-admin-bumdes; sidebar menu `smartphone` grup Layanan.
- Publik: `partials/digital-services.blade.php` ($compact opsional) — include di `home.blade.php` (setelah produk) & `layanan/index.blade.php` (bawah); `HomeController` + `ServiceController` mengirim `digitalServices` (active+ordered) — masuk cache 'home.page' (invalidasi ≤10 menit, konsisten pola beranda).
- Seeder `DigitalServiceSeeder` updateOrCreate idempotent (urutan 10..80) + dipanggil `DatabaseSeeder`. **(DIHAPUS pada v3.3.3 — lihat 21.11; publik mulai kosong.)**
- Tests `DigitalServiceTest` (6 kasus) + QC statis route/Blade balance.

---

## 21.10 Peta Implementasi v3.3.2 — Katalog Layanan Loket

- Migration `000120_add_loket_fields_to_digital_services` (+is_popular, +is_available, default false/true).
- Enum `DigitalServiceCategory`: +kasus PdamAir (droplets/cyan) & PajakPbb (file-text/orange); +`filterGroup()` dan +`filterChips()` (listrik_air, ewallet_pulsa, internet_tv, bpjs_pajak, lainnya).
- Model `DigitalService`: fillable/casts +2 boolean, default, `scopeAvailable()`; HomeController & ServiceController memakai `active()->available()->ordered()` (layanan belum tersedia otomatis tersembunyi dari publik).
- `DigitalServiceRequest`: +rules/attributes is_popular & is_available (required boolean).
- `partials/digital-services.blade.php` REWRITE: wrapper `x-data` Alpine dengan `q`/`f`/`items` (@js: group + haystack lowercase) dan metode `visible(i)`; kartu server-rendered dengan `x-show="visible(i)"` (tanpa x-cloak agar tetap tampil tanpa JS); chip dari `filterChips()` difilter grup hadir; empty-state x-cloak; steps statis 3 langkah; `[x-cloak]` kini global di app.css.
- Admin: `_fields` +2 select (Ketersediaan di loket, Tanda Populer) + label operators jadi "Contoh nomor / penyedia"; `index` badge Populer & Tersedia/Belum Tersedia.
- Seeder rewrite: 9 item mockup-aligned (Listrik PLN & Token dan E-Wallet populer), hapus nama lama + transfer/tarik tunai; updateOrCreate idempotent.
- Tests `DigitalServiceTest` diperluas (8 kasus) + docs README 18.8/19, PRD & AGENTS 21.10.

---

## 21.11 Peta Implementasi v3.3.3

- DatabaseSeeder: panggilan DigitalServiceSeeder DIHAPUS; file seeder dihapus (publik kosong sampai superadmin input).
- SettingsSeeder: +`infographic_download_enabled` ('0', type toggle, group system).
- Route publik: `GET /infografis/unduh` → `PublicStatistic\StatisticController::downloadPdf` (throttle 30,1; name `infographic.download`): abort 404 bila setting ≠ '1' atau tak ada periode; validasi period regex YYYY-MM; fallback periode terbaru.
- View baru `statistics/print.blade.php` (A4, kop, 4 laporan + catatan, footer sumber, auto window.print, tanpa TTD); `_finance` +tombol kondisional `setting('infographic_download_enabled') === '1'`; `admin/finance/index` +badge ON/OFF pintasan Pengaturan.
- WYSIWYG: `Alpine.data('wysiwyg')` di app.js (execCommand; sync textarea hidden on input+submit; mousedown.prevent agar seleksi hilang tidak; formatBlock state) + partial `admin/components/wysiwyg.blade.php` (props name/value/placeholder/minHeight; initial = HtmlSanitizer::clean(old, value); textarea sr-only fallback tanpa-JS) + CSS `.wysiwyg-btn/.wysiwyg-editor` + dark variants.
- Form diganti ke `<x-admin.wysiwyg>`: posts body, units description, products description, gallery description, staff bio, faqs jawaban, digital-services description.
- Sanitasi server: HtmlSanitizer v2 (font→span, style whitelist) + clean di Unit/Product/Gallery/Staff (dalam prepare()) + Faq + DigitalService (di store/update, `$validated` eksplisit). PostController body sudah ada.
- Render publik raw-HTML tersanitasi: layanan FAQ jawaban, gallery index/show, products/_card, partial digital-services, about bio `x-text` → `x-html`.
- Requests: max length naik (unit/produk 20000, galeri 4000, bio 4000, FAQ 8000, loket 2000). config/security.php rich_text_allowed_tags +span,+div.
- Tests: DigitalServiceTest (empty catalog, sanitasi), FinanceAndPanelTest (sakelar ON/OFF publik).

---

## 21.12 Peta Implementasi v3.3.4

- SettingsSeeder: `site_name` & `hero_headline` value ''; +`favicon` (system, image, is_public true); label logo/favicon ditandai WAJIB diunggah.
- View kondisional: navigation ($logoUrl null → placeholder sprout; sr-only name conditional), layouts/app (favicon hanya bila `setting('favicon')`; title conditional), layouts/admin (logo placeholder, favicon conditional, sub-line "Nama belum diatur di Pengaturan"), footer (nama & copyright conditional), home hero_headline fallback 'Selamat Datang'.
- `admin/auth/login.blade.php` REWRITE: split-screen (aside lg:flex hidden + main), Alpine show/hide password (`:type`), ikon user/key-round di field, ornamen SVG, noindex.
- config/app.php & config/mail.php: default 'BUMDes' generik.
- Tests: PublicPagesTest (+tanpa identitas, +setelah diisi), AuthTest (+tampilan login profesional).
- README: ToC +§20 (uji coba development, checklist 4 kelompok) +§21 (alur linear 9 langkah, cara bumdes:admin lengkap); PRD/AGENTS §21.12.

---

## 21.13 Perbaikan QC Final v3.3.5 (peta perubahan)

- package.json: hapus devDependencies tak terpakai (axios, autoprefixer, postcss, chartjs-adapter-date-fns, date-fns).
- composer.json: description/keywords generik; +suggest ext-intl & ext-gd.
- .env.example: APP_NAME="BUMDes"; SEED_ADMIN_EMAIL=admin@bumdes.local.
- .gitignore: +`.tmp-*`.
- routes/web.php: komentar header generik (tanpa nama desa spesifik di kode aplikasi).
- resources/views/statistics/_finance.blade.php: hapus `$rowOf`; foreach ringkasan arus kas -> filter eksplisit `item_group in {ringkasan, null, ''}`.
- resources/views/admin/components/wysiwyg.blade.php: `$fontOptions` didefinisikan eksplisit via `@php` di atas (hapus `$fonts ??` fallback dengan variabel tak terdefinisi).
- resources/views/admin/settings/index.blade.php: peta judul grup diperlengkap untuk seluruh 9 grup.
- README: sinkron contoh .env (APP_NAME/MAIL_FROM_NAME "BUMDes"), baris tabel 18.5 logo/favicon (diunggah admin), +subseksi 18.6.a ringkasan audit.
- Verifikasi lolos (script QC statis): balance Blade & bracket PHP seluruh proyek, section pairing (4 flag awal = false-positive section inline ber-argumen variabel), include/extends/komponen ada, route->controller method ada, duplikat nama route nihil, kunci setting terdaftar, komponen Alpine terdefinisi.

---

# 18. Riwayat Versi

| Versi | Perubahan |
|---|---|
| 2.1 | PRD awal dengan identitas contoh BUMDes Jaya, arsitektur Laravel, dan referensi desain Pemerintah Desa Plipir. |
| 2.2 | Arah produk diperbarui berdasarkan arahan: nama BUMDes BANYU BENING, tema persawahan, kelompok unit usaha, katalog, kegiatan/pengumuman, dan infografis. |
| 2.3 | Konfirmasi: setiap kelompok memiliki halaman; harga katalog ditampilkan; omzet/pendapatan dapat ditampilkan; input statistik periodik; halaman infografis khusus. |
| 2.4 | Konfirmasi: omzet, pendapatan, laba dipisah; statistik agregat; approval Direktur/Admin; filter unit dan periode; katalog tanpa tombol WhatsApp; status produk tersedia/habis/tidak aktif. |
| 3.0 | Konsolidasi PRD dan panduan kerja developer/AI coding agent menjadi satu file `AGENTS.md`, termasuk skills, arsitektur, UI/UX, keamanan, database, acceptance criteria, dan tahapan implementasi. |
| 3.1 | Addendum final + peta implementasi: tema Emerald, komponen uploader/confirm-delete/toast, sistem pengaduan (model, request, route, view), FAQ & statistik desa, FileUpload kompresi Intervention v3, hardening keamanan, dan QC 4 kategori. |
| 3.2 | Addendum BSSN + peta implementasi: middleware admin.ip & password.changed, PhpLifecycle, AuditLog login.failed, isolasi sesi, bumdes:backup, hardening .htaccess; peran tunggal superadmin. |
| 3.3 | Addendum v3.3 + peta implementasi: migration 000117-000118, SeasonalThemeService, ElectricityCheckController, FinancialReportController, Alpine clock/themeToggle/staffCarousel/financeAnim, dark variant Tailwind, redirect panel legacy. |
| 3.3.1 | Layanan Digital: migration 000119, enum DigitalServiceCategory, model+policy+request+controller, route resource, partial publik (beranda+/layanan), seeder 8 item, DigitalServiceTest. |
| 3.3.2 | Katalog loket: migration 000120 (is_popular/is_available), enum +filterGroup/filterChips +pdam_air/pajak_pbb, partial Alpine search+filter (kartu server-rendered), admin fields/badges, seeder 9 item tanpa transfer/tarik tunai, tests 8 kasus. |
| 3.3.3 | Kosongkan seed konten; setting infographic_download_enabled + route /infografis/unduh + view print publik; Alpine wysiwyg + partial + CSS; sanitasi 6 controller; render publik raw HTML tersanitasi; tests digital/finance. |
| 3.3.4 | Identitas kosong: seeder site_name/hero '', setting favicon, view kondisional (nav/app/admin/footer), login split-screen rewrite, default config generik, tests public/auth +3, docs README 20-21. |
| 3.3.5 | Audit final: package.json/composer.json dirapikan, _finance & wysiwyg dibersihkan, label grup settings lengkap, .env.example/.gitignore generik, verifikasi statis lolos seluruhnya. |

---

## Prinsip Penutup

**Bangun sistem yang benar sebelum membangun tampilan yang ramai.** Identitas dan data BUMDes harus akurat; unit usaha harus terstruktur; katalog harus informatif; infografis harus dapat dipertanggungjawabkan; dan dashboard harus aman serta mudah digunakan. Semua keputusan yang belum dikonfirmasi harus tetap terlihat sebagai pekerjaan discovery, bukan diselesaikan dengan asumsi developer.

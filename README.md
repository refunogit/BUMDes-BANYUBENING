# Website Profil BUMDes BANYU BENING

Website profil resmi **BUMDes BANYU BENING** — informatif, transparan, mudah dikelola, responsif, dan aman. **Bukan toko online**: tidak ada keranjang, checkout, atau transaksi. Website ini memperkenalkan identitas, potensi desa, kelompok & unit usaha, katalog produk (dengan harga publik), kegiatan/pengumuman, galeri, dokumen publik, serta infografis perkembangan BUMDes yang wajib disetujui Direktur/Admin sebelum tampil di publik.

> **PENTING — Data placeholder.** Seluruh data yang bertanda **`TODO: KONFIRMASI BUMDes`** (alamat, kontak, tagline, visi/misi, sambutan, legalitas, nama pengurus, contoh unit/produk/angka demo) adalah placeholder pengembangan dan **wajib diganti dengan data resmi BUMDes** melalui panel admin sebelum go-live. Jangan pernah mempublikasikan placeholder seolah-olah data resmi.

---

## Daftar Isi

1. [Pendahuluan](#1-pendahuluan)
2. [Fitur Utama](#2-fitur-utama)
3. [Tumpukan Teknologi](#3-tumpukan-teknologi)
4. [Persyaratan Server](#4-persyaratan-server)
5. [Instalasi](#5-instalasi)
6. [Cara Membuat Password & Akun Login Admin](#6-cara-membuat-password--akun-login-admin)
7. [Cara Penggunaan (Panel Admin & Website)](#7-cara-penggunaan-panel-admin--website)
8. [Alur Kerja Statistik (Workflow Persetujuan)](#8-alur-kerja-statistik-workflow-persetujuan)
9. [Cara Hosting (Shared Hosting & VPS)](#9-cara-hosting-shared-hosting--vps)
10. [Penggunaan Domain & HTTPS](#10-penggunaan-domain--https)
11. [Pemeliharaan, Keamanan & Troubleshooting](#11-pemeliharaan-keamanan--troubleshooting)
12. [Profiling & Memory Leak (System Design)](#12-profiling--memory-leak-system-design)
13. [Pengujian & Kualitas Kode](#13-pengujian--kualitas-kode)
14. [Struktur Proyek](#14-struktur-proyek)
15. [Checklist Sebelum Go-Live](#15-checklist-sebelum-go-live)
16. [Addendum Desember 2026 — Identitas Visual, Pengaduan, FAQ, & Hardening](#16-addendum-desember-2026--identitas-visual-pengaduan-faq--hardening)
17. [Rencana Keamanan Standar BSSN — Status Implementasi](#17-rencana-keamanan-standar-bssn--status-implementasi)
18. [Fitur v3.3 — Panel Baru, Listrik Desa, Infografis Animasi, Tema Otomatis & Lain-lain](#18-fitur-v33--panel-baru-listrik-desa-infografis-animasi-tema-otomatis--lain-lain)
19. [Panduan Penggunaan Bahasa Sederhana (Untuk Semua Usia)](#19-panduan-penggunaan-bahasa-sederhana-untuk-semua-usia)
20. [Uji Coba Versi Development (WAJIB Sebelum Hosting)](#20-uji-coba-versi-development-wajib-sebelum-hosting)
21. [Alur Lengkap dari Nol: Instalasi → Akun Admin → Isi Data (Ikuti Urutan)](#21-alur-lengkap-dari-nol-instalasi--akun-admin--isi-data-ikuti-urutan)

---

## 1. Pendahuluan

Proyek ini adalah aplikasi web full-stack yang dibangun dari nol sesuai PRD & AGENTS.md BUMDes BANYU BENING:

- **Tujuan**: hadirkan profil resmi BUMDes bagi masyarakat, calon mitra, konsumen, pemerintah desa, dan pihak lain yang ingin mengetahui profil serta aktivitas BUMDes.
- **Bahasa antarmuka**: Indonesia.
- **Sifat sistem**: informatif, bukan transaksional.
- **Prinsip**: transparan (statistik hanya tampil setelah disetujui), mudah dikelola (panel admin lengkap dengan RBAC), aman (rate limit login, sanitasi rich text, audit log), responsif & aksesibel (target WCAG 2.2 AA).
- **Tema visual**: "Modern Rural" — palet Emerald (`#047857`) + Slate (`#0f172a`) dengan aksen Amber hemat (`#d97706`), heading Plus Jakarta Sans, teks Inter 16px, ikon Lucide, kartu bulat dan warna netral (Addendum Desember 2026, lihat §16).

### Peran pengguna (RBAC — peran tunggal)

> **Keputusan pemilik produk (24 Desember 2026): hanya ada SATU peran, `superadmin`** — seluruh pengaturan dashboard dikelola oleh Super Admin. Tidak ada admin/operator/editor/direktur. Kolom `users.role` dipertahankan untuk ekspansi bila kelak peran lain ditambahkan.

| Kemampuan | Pengunjung | Super Admin |
|---|:---:|:---:|
| Melihat website publik | ✅ | ✅ |
| Mengelola berita/kegiatan/pengumuman, galeri, kelompok/unit/katalog | ❌ | ✅ |
| Menginput & menyetujui/menolak statistik | ❌ | ✅ |
| Mengelola pengaduan, FAQ, Angka Transparansi | ❌ | ✅ |
| Mengelola identitas & pengaturan situs | ❌ | ✅ |
| Mengelola pengguna (aktifkan/nonaktifkan + putus sesi) | ❌ | ✅ |
| Melihat audit log & pemantauan anomali keamanan | ❌ | ✅ |

---

## 2. Fitur Utama

**Website publik**
- **Beranda** — hero gradient + dua CTA (Unit Usaha & Pengaduan), info bar berjalan, kelompok unit usaha (scroll reveal), produk ungulan, pengumuman & kegiatan terbaru, teaser galeri, **Angka Transparansi (animated counter)**.
- **Tentang** — profil, visi & misi, sambutan Direktur, pengurus (Staff), legalitas & dokumen publik (tab).
- **Unit Usaha** — daftar kelompok unit → detail unit (dengan kontak unit) → produk milik unit.
- **Katalog Produk** — pencarian + filter unit, harga ditampilkan publik, tanpa tombol beli/WhatsApp.
- **Informasi** — berita, kegiatan, pengumuman (filter kategori + pencarian); kartu dengan badge kategori berwarna & estimasi waktu baca; detail menampilkan hitungan dibaca.
- **Layanan & FAQ** (`/layanan`) — alur layanan + accordion FAQ yang dikelola admin.
- **Pengaduan & Aspirasi** (`/pengaduan`) — formulir berhoneypot, **tiket unik `BMD-YYYY-NNN`** + tombol salin, **pelacakan publik** tiga status (Menunggu/Diproses/Selesai) + balasan resmi; identitas pelapor tidak pernah tampil di halaman publik.
- **Galeri** — album foto dengan lightbox.
- **Infografis** — grafik Chart.js (tren bulanan omzet/pendapatan/laba + kontribusi per unit) dengan filter unit & tahun; **hanya data berstatus "Disetujui"**.
- **Dokumen** — daftar PDF publik (legalitas/laporan) yang bisa diunduh.
- **Kontak** — formulir pesan (rate limit + honeypot anti-spam), informasi kontak (termasuk WhatsApp resmi bila dikonfirmasi), peta embed (opsional).
- **Sitemap.xml** otomatis untuk SEO, halaman 404/403 kustom, floating WhatsApp + back-to-top.

**Panel admin** (`/panel-admin-bumdes/masuk` → `/panel-admin-bumdes`)
- Dashboard ringkasan (unit, produk, berita, pesan, statistik menunggu persetujuan, **pengaduan menunggu**, aktivitas terbaru).
- CRUD Berita/Informasi (draft → review admin → publish), upload gambar utama (drag & drop + pratinjau).
- CRUD Kelompok Unit, Unit Usaha, Produk Katalog (harga + satuan).
- CRUD Galeri (album + unggah banyak foto sekaligus, urutan, keterangan).
- CRUD Dokumen (PDF, tandai publik/privat), CRUD Pengurus (Staff).
- **Modul Pengaduan** — daftar/filter/detail, ubah status + balasan resmi (tampil di pelacakan publik).
- **Modul Layanan & FAQ** dan **Angka Transparansi** (label/nilai/urutan untuk counter beranda).
- Statistik dengan workflow persetujuan + versioning + riwayat (lihat bagian 8).
- Manajemen Pengguna (role), Pengaturan Situs (identitas/kontak/legalitas/SEO/logo/hero), Kotak Pesan, Log Audit.
- Profil pribadi (ganti nama/password).
- UX: sidebar aktif emerald + drawer mobile, toast auto-hide, button loading anti double-submit, modal hapus dengan backdrop blur, upload drag & drop.

---

## 3. Tumpukan Teknologi

| Komponen | Teknologi |
|---|---|
| Backend | Laravel 12.x, PHP 8.3+ |
| Frontend | Blade + Tailwind CSS v4 + Vite 6 |
| Interaktivitas | Alpine.js 3.14 |
| Grafik | Chart.js 4.5 |
| Ikon | Lucide 0.469 |
| Font | Inter (fontsource) |
| Database | MySQL 8+/MariaDB (produksi), SQLite (dev & testing) |
| Testing | Pest 4 |
| Kualitas kode | Laravel Pint, PHPStan |

---

## 4. Persyaratan Server

**Lokal/produksi:**
- PHP **8.3+** dengan ekstensi: `pdo_mysql` (atau `pdo_sqlite` untuk dev), `mbstring`, `openssl`, `ctype`, `json`, `fileinfo`, `gd` (opsional untuk manipulasi gambar), `curl`, `zip`.
- PHP `memory_limit` disarankan **256M+** untuk produksi (lihat [bagian 12](#12-profiling--memory-leak-system-design)).
- Composer 2.x
- Node.js 20+ & npm (hanya untuk membangun aset frontend; bisa juga dibangun di mesin lain)
- MySQL 8+ / MariaDB 10.6+ (produksi) atau SQLite (dev)

**Shared hosting (cPanel) umumnya memenuhi syarat di atas** — pastikan versi PHP bisa dipilih 8.3 dari menu "Select PHP Version".

---

## 5. Instalasi

### 5.1 Unduh kode & pasang dependensi

```bash
# clone / unggah kode proyek
git clone <URL_REPOSITORY_ANDA> bumdes-banyubening
cd bumdes-banyubening

# pasang dependensi PHP (wajib — dijalankan di server Anda)
composer install --no-dev --optimize-autoloader   # untuk produksi
# composer install                                 # untuk development

# pasang dependensi frontend
npm install
npm run build       # hasilkan aset ke public/build (wajib sebelum go-live)
```

> **Catatan:** `composer install` **harus** dijalankan di server/mesin Anda. Tanpa `vendor/`, aplikasi tidak dapat berjalan. Pada shared hosting tanpa SSH/Composer, jalankan `composer install` di komputer lokal lalu unggah folder `vendor/` beserta seluruh proyek (lihat bagian 9).

### 5.2 Siapkan file lingkungan (.env)

```bash
cp .env.example .env
php artisan key:generate
```

Edit `.env` sesuai lingkungan Anda (penjelasan lengkap di komentar file):

```ini
APP_NAME="BUMDes"
APP_ENV=production            # local untuk development
APP_DEBUG=false               # WAJIB false di produksi
APP_URL=https://bumdes.yourdomain.id

# Produksi (MySQL/MariaDB):
DB_CONNECTION=mysql
DB_HOST=127.0.0.1
DB_PORT=3306
DB_DATABASE=bumdes_banyubening
DB_USERNAME=bumdes_user
DB_PASSWORD= password yang kuat

# Development (SQLite) — buat dulu file-nya:
# DB_CONNECTION=sqlite
# DB_DATABASE=/absolute/path/ke/database/database.sqlite
# touch database/database.sqlite

MAIL_MAILER=smtp              # log hanya untuk dev
MAIL_HOST=smtp.provider.com
MAIL_PORT=587
MAIL_USERNAME=...
MAIL_PASSWORD=...
MAIL_ENCRYPTION=tls
MAIL_FROM_ADDRESS="noreply@yourdomain.id"
MAIL_FROM_NAME="BUMDes"
```

### 5.3 Migrasi & seeder

```bash
# buat struktur database
php artisan migrate

# isi pengaturan awal situs + akun admin pertama
# (password admin diambil dari SEED_ADMIN_PASSWORD di .env — lihat bagian 6)
php artisan db:seed

# aktifkan penyimpanan berkas publik (logo, foto, dokumen)
php artisan storage:link
```

Seeder **hanya** mengisi pengaturan situs (banyak di antaranya placeholder `TODO: KONFIRMASI BUMDes`) dan akun admin. Data unit usaha/produk/angka keuangan riil **tidak dikarang oleh seeder** — masukkan lewat panel admin. Untuk kebutuhan pengembangan tampilan, seeder otomatis menambahkan konten demo bertanda `[CONTOH DEV]` **hanya pada lingkungan `local`/`testing`** (lihat `DemoContentSeeder`).

### 5.4 Optimasi produksi

```bash
php artisan config:cache
php artisan route:cache
php artisan view:cache
php artisan event:cache
```

### 5.5 Development lokal (opsional)

```bash
php artisan serve            # http://localhost:8000
npm run dev                  # vite dev server (hot reload)
php artisan test             # jalankan test Pest (SQLite in-memory)
```

---

## 6. Cara Membuat Password & Akun Login Admin

Tidak ada pendaftaran mandiri (route `register` memang tidak ada dan menghasilkan 404). Akun hanya dibuat lewat CLI oleh pemilik server, atau oleh Admin lewat panel. Ada **3 cara**:

### Cara 1 — Perintah CLI interaktif (disarankan)

```bash
php artisan bumdes:admin
```

Anda akan diminta memasukkan nama, email, username (opsional), dan password secara interaktif (input password tersembunyi, boleh **paste** dari password manager).

### Cara 2 — Perintah CLI dengan parameter

```bash
php artisan bumdes:admin \
  --name="Nama Super Admin" \
  --email="admin@bumdesbanyubening.local" \
  --username=superadmin \
  --password="SandiKuat123"
```

Peran otomatis **superadmin** (satu-satunya peran). Akun yang dibuat CLI memiliki `password_changed_at = NULL` → saat login pertama Anda akan **diminta mengganti sandi** sebelum bisa memakai dashboard.

### Cara 3 — Lewat seeder dengan .env

Isi di `.env` sebelum `php artisan db:seed`:

```ini
SEED_ADMIN_EMAIL=admin@bumdesbanyubening.local
SEED_ADMIN_PASSWORD=PasswordKuatMinimal10Karakter
```

### Reset / ganti password admin

```bash
# Reset akun yang sudah ada (konfirmasi interaktif):
php artisan bumdes:admin --email=admin@bumdesbanyubening.local --force

# Reset tanpa pertanyaan:
php artisan bumdes:admin --email=admin@bumdesbanyubening.local \
  --name="Nama Admin" --password="PasswordBaruKuat123" --force
```

**Aturan password (penting, standar BSSN):**
- Minimal **8 karakter dengan kombinasi huruf besar + huruf kecil + angka** — gunakan password manager dan simpan dengan aman.
- Password disimpan dengan **hashing bcrypt** bawaan Laravel — tidak pernah tersimpan sebagai teks biasa, dan tidak bisa "dilihat kembali" oleh siapa pun. Lupa password = reset lewat perintah di atas.
- Login bisa memakai **email atau username** + password di `https://domain-anda.id/panel-admin-bumdes/masuk`.
- **Wajib ganti sandi bawaan saat login pertama** — akun baru diblok ke halaman Profil sampai sandinya diganti (BSSN: penguatan kredensial).
- Percobaan login gagal dibatasi 5×/menit per IP dan per identitas; terlampaui → terkunci sementara 60 detik (diatur `LOGIN_MAX_ATTEMPTS`). Percobaan gagal **tercatat di Log Audit**.

---

## 7. Cara Penggunaan (Panel Admin & Website)

### 7.1 Masuk ke panel

1. Buka `https://domain-anda.id/login`.
2. Masukkan **email atau username** dan password → **Masuk**.
3. Setelah login Anda diarahkan ke **Dashboard admin** (`/panel-admin-bumdes`).

### 7.2 Mengelola konten

| Menu | Cara pakai |
|---|---|
| **Berita & Informasi** | *Tulis Baru* → isi judul, kategori (Berita/Kegiatan/Pengumuman), isi (HTML sederhana; otomatis disanitasi), gambar utama (JPG/PNG/WebP ≤ 2 MB). Simpan sebagai **Draft**; Super Admin dapat menekan *Publikasikan*. |
| **Unit Usaha** | Buat **Kelompok Unit** dulu (mis. Perdagangan), lalu buat **Unit** di dalamnya (nama, deskripsi, gambar, urutan, aktif). |
| **Katalog Produk** | *Produk Baru* → pilih unit, nama, **harga (wajib, tampil publik)**, satuan (per kg/per pcs), status (Tersedia/Habis/Tidak Aktif — "Tidak Aktif" disembunyikan dari publik). |
| **Galeri** | Buat *Album Baru* → buka *Foto* → unggah banyak foto sekaligus (maks 20 file/foto 2 MB), isi keterangan & urutan. |
| **Dokumen** | *Unggah Dokumen* (PDF ≤ 2 MB) → isi judul/jenis → centang **"Tandai sebagai dokumen publik"** bila boleh diunduh masyarakat. |
| **Pengurus** | Tambah nama, jabatan, foto, biodata — **ambil dari dokumen resmi BUMDes**, jangan mengarang. |
| **Pesan** | Pesan dari formulir kontak; klik untuk membaca (otomatis "dibaca"), balas via email klien Anda, hapus bila spam. |
| **Pengaturan** *(Admin)* | Identitas (nama situs, tagline, hero), Kontak (alamat/telepon/email/jam/sosmed/peta), Legalitas, SEO, logo & gambar hero. **Ganti semua nilai `TODO: KONFIRMASI BUMDes` dengan data resmi.** |
| **Pengguna** *(Super Admin)* | Buat akun superadmin baru, aktifkan/nonaktifkan (otomatis memutus sesi akun), reset sandi, hapus. |
| **Log Audit** *(Super Admin)* | Jejak login berhasil/gagal dengan IP & browser, persetujuan statistik, perubahan, penghapusan + **ringkasan anomali keamanan** (lonjakan login gagal per IP). |

### 7.3 Mengelola statistik & infografis

Lihat [bagian 8](#8-alur-kerja-statistik-workflow-persetujuan).

### 7.4 Website publik

Pengunjung tidak perlu akun. Struktur URL:

| Halaman | URL |
|---|---|
| Beranda | `/` |
| Tentang | `/tentang` |
| Unit Usaha | `/unit-usaha` dan `/unit-usaha/{slug-unit}` |
| Katalog Produk | `/produk` dan `/produk/{slug-produk}` |
| Informasi | `/informasi` dan `/informasi/{slug-artikel}` |
| Galeri | `/galeri` dan `/galeri/{slug-album}` |
| Infografis | `/infografis` |
| Dokumen | `/dokumen` |
| Kontak | `/kontak` |
| Sitemap | `/sitemap.xml` |

---

## 8. Alur Kerja Statistik (Workflow Persetujuan)

Statistik kinerja unit usaha (omzet, pendapatan, laba) **wajib disetujui sebelum tampil di website publik**:

```
  [Draft] --ajukan--> [Diajukan (submitted)] --setujui--> [Disetujui (approved)] --> TAMPIL DI PUBLIK
                            |                                ↑
                            +--tolak (wajib isi alasan)--> [Ditolak (rejected)] --perbaiki & ajukan ulang
```

1. **Super Admin** menginput statistik (unit, periode bulanan `YYYY-MM` atau tahunan `YYYY`, omzet, pendapatan, laba, catatan) → tersimpan sebagai **Draft**.
2. Tekan **Ajukan** → status **Diajukan**.
3. **Super Admin** menekan *Setujui/Tolak* (modal atau halaman detail). Penolakan **wajib** mencantumkan alasan. Status draft → diajukan (`submitted`) → baru dapat disetujui.
4. Hanya statistik **Disetujui** yang muncul di `/infografis` dan ringkasan beranda. Data kosong → halaman infografis menampilkan keterangan elegan, bukan angka.
5. **Versioning**: mengubah statistik yang sudah *Disetujui* tidak mengubah angka yang sedang tampil — sistem otomatis membuat **versi baru (draft)**. Setelah versi baru disetujui, versi lama dinonaktifkan (soft-delete) sehingga selalu ada **satu** versi resmi per unit+periode. Riwayat lengkap tersimpan di `statistic_approvals` dan tercatat di **Log Audit**.

---

## 9. Cara Hosting (Shared Hosting & VPS)

### 9.1 Shared hosting (cPanel) — tanpa SSH

1. **Build aset** di komputer lokal: `npm install && npm run build`.
2. **Jalankan `composer install`** di komputer lokal (perlu PHP+Composer terpasang) untuk menghasilkan folder `vendor/`.
3. Buka cPanel → **File Manager** → unggah **seluruh proyek** (termasuk `vendor/` dan `public/build/`) ke luar folder `public_html`, mis. `/home/USER/bumdes-app`.
4. Buat isi `public_html` mengarah ke folder `public/` aplikasi. Dua pilihan:
   - **Subdomain/domain utama**: di cPanel → *Domains* → arahkan **Document Root** domain ke `/home/USER/bumdes-app/public`; **atau**
   - **Salin isi folder `public/`** (index.php, .htaccess, build/, storage link) ke `public_html`, lalu edit dua baris di `index.php`:
     ```php
     require __DIR__.'/../bumdes-app/vendor/autoload.php';
     require __DIR__.'/../bumdes-app/bootstrap/app.php';
     ```
5. cPanel → **MySQL Databases**: buat database + user, beri hak **ALL PRIVILEGES**. Isi kredensial di `.env`.
6. Jalankan migrasi **tanpa SSH** (bila tersedia, gunakan Terminal cPanel; bila tidak, gunakan *Laravel Kit*/upload `migrate.phar`, atau sementara buat route migrasi terlindungi lalu hapus). Paling praktis: aktifkan **SSH/Terminal cPanel** dan jalankan perintah bagian 5.3–5.4.
7. Buat symlink storage lewat Terminal cPanel: `php artisan storage:link` (atau symlink manual `public_html/storage → ../bumdes-app/storage/app/public`).
8. Pastikan folder berikut **writable** (755/775): `storage/` (seluruh subfolder), `bootstrap/cache/`.

### 9.2 Shared hosting (cPanel) — dengan SSH

```bash
cd ~/bumdes-app
composer install --no-dev --optimize-autoloader
cp .env.example .env && nano .env          # isi konfigurasi
php artisan key:generate
php artisan migrate --force
php artisan db:seed --force
php artisan storage:link
php artisan config:cache && php artisan route:cache && php artisan view:cache
```

### 9.3 VPS (Ubuntu + Nginx + PHP-FPM)

```bash
# dependensi dasar
sudo apt update && sudo apt install -y php8.3-fpm php8.3-mbstring php8.3-xml \
  php8.3-mysql php8.3-curl php8.3-zip php8.3-gd nginx mysql-server unzip git
# Composer & Node (untuk build)
curl -sS https://getcomposer.org/installer | php && sudo mv composer.phar /usr/local/bin/composer

# aplikasi
cd /var/www && sudo git clone <URL_REPOSITORY_ANDA> bumdes-app
cd bumdes-app && sudo chown -R $USER:www-data .
composer install --no-dev --optimize-autoloader
cp .env.example .env && php artisan key:generate && nano .env
php artisan migrate --force && php artisan db:seed --force && php artisan storage:link
npm ci && npm run build
php artisan config:cache && php artisan route:cache && php artisan view:cache
sudo chown -R www-data:www-data storage bootstrap/cache
```

Konfigurasi Nginx (`/etc/nginx/sites-available/bumdes`):

```nginx
server {
    listen 80;
    server_name bumdes.yourdomain.id;
    root /var/www/bumdes-app/public;   # PENTING: arahkan ke folder public/

    index index.php;
    charset utf-8;

    client_max_body_size 10M;          # unggahan gambar/PDF

    location / {
        try_files $uri $uri/ /index.php?$query_string;
    }

    location ~ \.php$ {
        fastcgi_pass unix:/var/run/php/php8.3-fpm.sock;
        fastcgi_param SCRIPT_FILENAME $realpath_root$fastcgi_script_name;
        include fastcgi_params;
    }

    location ~ /\.(?!well-known) { deny all; }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/bumdes /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

### 9.4 Penjadwal & antrean (opsional)

- **Cron** untuk scheduler (pembersihan otomatis) — tambahkan di cPanel Cron Jobs / crontab VPS:
  ```
  * * * * * cd /path/ke/bumdes-app && php artisan schedule:run >> /dev/null 2>&1
  ```
- Aplikasi ini memakai `QUEUE_CONNECTION=sync` (antrean langsung) — cukup untuk kebutuhan website profil; tidak perlu worker terpisah.

---

## 10. Penggunaan Domain & HTTPS

### 10.1 Mengarahkan domain

1. **Beli/daftarkan domain** (mis. `bumdesbanyubening.or.id` atau subdomain dari desa).
2. Di penyedia domain, buat **record A** atau **CNAME** menuju server:
   - VPS: record `A @ → IP_SERVER` dan `A www → IP_SERVER`.
   - Shared hosting: tambahkan **Addon Domain** di cPanel, catat nameserver/record yang diminta penyedia hosting.
3. Tunggu propagasi DNS (5 menit–24 jam). Cek: `ping domain-anda.id`.
4. Set **Document Root** ke folder `public/` aplikasi (lihat 9.1) — jangan pernah mengekspos root proyek.
5. Perbarui `.env`: `APP_URL=https://domain-anda.id` lalu `php artisan config:cache`.

### 10.2 HTTPS (wajib)

**cPanel:** cPanel → *SSL/TLS Status* → **Run AutoSSL** (Let's Encrypt gratis).

**VPS (Let's Encrypt + Certbot):**
```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d bumdes.yourdomain.id -d www.yourdomain.id
# certbot memasang pengalihan otomatis ke HTTPS + renew otomatis
```

Setelah HTTPS aktif, tambahkan di `.env` (opsional, memaksa cookie aman):
```ini
SESSION_SECURE_COOKIE=true
```

### 10.3 Kustomisasi domain di aplikasi

- Sitemap & metadata membaca `APP_URL` (dan `APP_URL_PUBLIC`) — pastikan sama dengan domain final.
- Logo & identitas diganti di **Panel Admin → Pengaturan** (upload logo, ubah nama/tagline).

---

## 11. Pemeliharaan, Keamanan & Troubleshooting

### Keamanan yang sudah diterapkan

- Password di-hash (bcrypt), min 10 karakter, mendukung paste dari password manager.
- Rate limit login 5×/menit (per IP & per identitas) + pesan gagal generik.
- Session regenerasi saat login/logout; cookie `httponly`+`samesite` default Laravel.
- CSRF protection pada semua form; validasi ketat di semua FormRequest.
- **Sanitasi rich text**: tag di luar daftar aman dibuang, `script`, atribut `on*`, `style`, URL `javascript:`/`data:` disanitasi (`App\Support\HtmlSanitizer`).
- Validasi unggahan: hanya JPG/PNG/WebP (gambar) & PDF (dokumen), maks 2 MB (`UPLOAD_MAX_KB`), nama file diacak.
- RBAC berbasis Policy di backend (bukan sekadar menyembunyikan menu), semua aksi penting tercatat di **audit_logs**.
- Dokumen default **privat**; hanya tampil publik bila ditandai.

### Pemeliharaan rutin

```bash
php artisan down            # mode pemeliharaan saat update
git pull && composer install --no-dev && npm ci && npm run build
php artisan migrate --force && php artisan config:cache && php artisan route:cache && php artisan view:cache
php artisan up
```

- **Backup**: rutin dump database (`mysqldump`) + folder `storage/app/public` (semua unggahan).
- **Rotasi log**: `storage/logs` otomatis harian.
- **Update dependensi**: cek `composer outdated` sesekali; uji di staging sebelum produksi.

### Troubleshooting umum

| Masalah | Penyebab & solusi |
|---|---|
| Halaman 500 | `.env` belum ada/`APP_KEY` kosong → `php artisan key:generate`. Cek `storage/logs/laravel.log`. |
| "storage link not found" (gambar 404) | jalankan `php artisan storage:link`. Di shared hosting, buat symlink manual `public/storage → ../storage/app/public`. |
| Gagal unggah file | Permission `storage/` → `chmod -R 775 storage bootstrap/cache`; cek `UPLOAD_MAX_KB` & batas `upload_max_filesize` PHP hosting. |
| CSS/JS tidak muncul | `npm run build` belum dijalankan, atau folder `public/build` tidak terunggah. |
| Kena "Terlalu banyak percobaan login" | Menunggu sesuai hitungan detik; atau naikkan `LOGIN_MAX_ATTEMPTS`. |
| Migrasi gagal foreign key (MySQL) | Pastikan engine InnoDB & `DB_FOREIGN_KEYS=true`. |
| Waktu tidak sesuai | `APP_TIMEZONE` di `.env` (mis. `Asia/Jakarta`). |
| Email kontak tidak terkirim | Set `MAIL_MAILER=smtp` + kredensial SMTP; bila `log`, email hanya ditulis ke log. |
| Halaman lambat / memori membengkak | Aktifkan `PROFILE_REQUESTS=true` → cek `storage/logs/profiling-*.log`; jalankan `php artisan bumdes:profile` (bagian 12). |

---

## 12. Profiling & Memory Leak (System Design)

Aplikasi ini dilengkapi **infrastruktur profiling ringan tanpa dependensi wajib** — menjawab dua pertanyaan klasik *system design*: *"berapa biaya memori/waktu setiap operasi?"* dan *"apakah ada kebocoran memori?"*.

### 12.1 Komponen yang tersedia

| Komponen | Fungsi | Cara aktif |
|---|---|---|
| `App\Support\Profiler` | Utilitas pengukuran memori & waktu (start/stop/measure) + otomatis log | Panggil di kode mana pun |
| `App\Http\Middleware\ProfileRequest` | Profil **per-request**: durasi, peak memori, delta memori, jumlah & waktu query | `PROFILE_REQUESTS=true` |
| `php artisan bumdes:profile` | Profil operasi kunci (agregasi home, katalog, sitemap) **berulang N iterasi** untuk mendeteksi leak | Selalu tersedia |
| Log channel `profiling` | Berkas `storage/logs/profiling-YYYY-MM-DD.log`, retensi 14 hari | Otomatis |
| Processor memori Monolog | Semua baris log `laravel.log` ikut membawa `memory_usage` & `memory_peak` | Otomatis |
| Laravel Debugbar | Panel dev di browser: memori, waktu, jumlah query per halaman | `composer install` (require-dev) + `APP_DEBUG=true` |

### 12.2 Profiling per-request (diagnosa halaman lambat/boros)

Aktifkan sementara di `.env`:

```ini
PROFILE_REQUESTS=true    # aktifkan middleware profiling
PROFILE_HEADERS=true     # opsional: header X-Debug-* pada respons
PROFILE_SLOW_MS=1000     # warn bila durasi > 1 detik
PROFILE_MEMORY_MB=128    # warn bila peak memori > 128 MB
PROFILE_MAX_QUERIES=100  # warn bila query > 100 (indikasi N+1)
```

Hasil masuk `storage/logs/profiling-*.log`:

```
[2026-12-24 09:15:02] production.INFO: PROFILE {"method":"GET","path":"/produk","route":"products.index","status":200,"duration_ms":83.24,"memory_peak_mb":14.5,"memory_delta_mb":2.1,"queries":9,"queries_time_ms":21.4}
[2026-12-24 09:15:41] production.WARNING: PROFILE SLOW/HEAVY {...,"duration_ms":2140.8,"memory_peak_mb":151.2,...}
```

Baris `WARNING: PROFILE SLOW/HEAVY` = kandidat optimasi: biasanya N+1 query (jumlah query besar), kumpulan data tak terbatas (peak memori tinggi), atau query lambat.

> ⚠️ Matikan kembali (`PROFILE_REQUESTS=false`) setelah diagnosa — middleware menambah listener query pada setiap request.

### 12.3 Deteksi memory leak dengan `bumdes:profile`

```bash
php artisan bumdes:profile                # 3 iterasi (disarankan minimal 3)
php artisan bumdes:profile --iterations=5
```

Perintah ini menjalankan operasi representatif (agregasi infografis, katalog unit, pagination produk/berita, pembacaan baris sitemap) berulang, dengan `gc_collect_cycles()` di awal setiap iterasi agar hasil tidak terkontaminasi GC. Output dua tabel:

```
+-----------------+-----+---------+----------+-----------+---------+-------+
| Operasi         | Iter| Durasi  | Mem Awal | Mem Akhir | Peak    | Query |
+-----------------+-----+---------+----------+-----------+---------+-------+
| home-aggregate  | 1   | 12.4 ms | 10.2 MB  | 10.6 MB   | 14.1 MB | 5     |
| home-aggregate  | 2   | 9.8 ms  | 10.2 MB  | 10.6 MB   | 14.1 MB | 5     |
| ...             |     |         |          |           |         |       |

+-----------------+----------------+-----------+---------------------+------------+------------+
| Operasi         | Durasi (rata²) | Peak Maks | Trend Memori (i2..iN)| Query Maks | Status     |
+-----------------+----------------+-----------+---------------------+------------+------------+
| home-aggregate  | 10.1 ms        | 14.1 MB   | +0.02 MB            | 5          | OK stabil  |
+-----------------+----------------+-----------+---------------------+------------+------------+
```

**Cara membaca:**

- **Mem Akhir stabil antar iterasi** (trend ≈ 0) → memori dibebaskan dengan benar, **tidak ada leak** pada operasi tersebut.
- **Mem Akhir terus naik** (trend > 4 MB, status `⚠ INDIKASI LEAK`, exit code `1`) → ada referensi yang menempel (mis. koleksi besar di static property, listener bertumpuk, objek yang di-cache tanpa batas). Saring `profiling-*.log` untuk melihat konteks per operasi.
- **Peak tinggi pada satu operasi** → bukan leak, tapi boros: ganti `get()` dengan `lazy()`/`chunk()` atau pagination.

Pola yang layak dicurigai bila leak terdeteksi: static cache tanpa batas, `DB::listen`/event listener yang didaftarkan berulang, koleksi Eloquent yang ditahan di variabel statis, dan closure besar yang menangkap objek lewat `use`.

### 12.4 Pola anti-leak yang sudah diterapkan di kode

- **Pagination di semua daftar** (katalog, berita, galeri, admin) — tidak pernah `get()` tanpa batas untuk data pengguna.
- **Sitemap di-stream** (`response()->stream()` + `lazy(500)`) — memori konstan berapa pun jumlah baris; respons dikirim bertahap, bukan dirakit sebagai satu string raksasa.
- **Eager loading** (`with()`) pada semua relasi yang dipakai di loop — mencegah N+1 (hemat query & memori).
- **`lazy(500)` untuk pembacaan batch** (sitemap, pembilangan) — chunk-by-chunk, bukan seluruh tabel.
- **Profiler memanggil `gc_collect_cycles()`** sebelum pengukuran — memisahkan "menunggu GC" dari kebocoran sebenarnya.
- **Log memori di setiap baris** (Monolog MemoryUsageProcessor) — pertumbuhan memori antar kejadian terlihat di `laravel.log`.

### 12.5 Higiene memori untuk proses jangka panjang (worker antrean)

Saat ini `QUEUE_CONNECTION=sync` (tidak ada worker). Bila nanti diganti ke `database`/`redis`, jalankan worker dengan pembatas — bukan worker abadi tanpa batas:

```bash
php artisan queue:work \
  --max-jobs=100 \      # proses maks 100 job lalu restart diri
  --max-time=3600 \     # maks 1 jam lalu restart diri
  --memory=192          # berhenti bila melewati 192 MB (supervisor yang restart)
```

`queue:restart` juga sudah dijadwalkan harian jam 03:00 (`routes/console.php`) dan dijalankan lewat cron `schedule:run` (bagian 9.4) — memberi sinyal restart anggun ke worker yang sedang berjalan setiap deploy.

### 12.6 Profiling lebih dalam (opsional, saat dibutuhkan saja)

- **Laravel Debugbar** (sudah di `require-dev`): aktif otomatis saat `APP_DEBUG=true` dan `APP_ENV` bukan `production`. Menampilkan memori, durasi, jumlah query, dan model yang dimuat per halaman — alat pertama saat mengembangkan fitur baru.
- **Xdebug + PHP profiling** (`php --enable-xdebug` di dev): profil fungsi-per-fungsi dengan QCacheGrind/Webgrind.
- **`php artisan tinker` + `Profiler`**: eksperimen cepat atas operasi kustom:
  ```php
  >>> App\Support\Profiler::measure('uji', fn () => \App\Models\Product::query()->public()->with('unit')->get());
  ```
- Untuk monitoring produksi berkelanjutan, pertimbangkan **Laravel Pulse** (`composer require laravel/pulse`) — opsional, butuh migrasi tabelnya sendiri; tidak diaktifkan secara bawaan di proyek ini agar dependensi tetap minimal.

---

## 13. Pengujian & Kualitas Kode

```bash
composer install          # butuh dependensi dev (termasuk Debugbar untuk profiling visual)

vendor/bin/pest           # seluruh test (SQLite in-memory, tanpa menyentuh data)
vendor/bin/pint --test    # cek gaya kode
vendor/bin/pint           # perbaiki gaya kode otomatis
vendor/bin/phpstan analyse
```

Cakupan test yang tersedia (`tests/Feature/`):

- **AuthTest** — halaman login `/panel-admin-bumdes/masuk`, login via email/username, password salah (pesan generik), akun nonaktif, rate limit, register 404, guard admin.
- **PublicPagesTest** — semua halaman publik, katalog (harga tampil, produk nonaktif disembunyikan, habis tetap informatif), berita draft tersembunyi, kontak + honeypot, statistik hanya setelah approved, sitemap.
- **StatisticWorkflowTest** — workflow statistik (draft → submitted → approved), penolakan wajib alasan, versioning versi approved, audit log login, RBAC akun nonaktif ditolak.
- **ComplaintTest** — kirim pengaduan → kode tiket `BMD-YYYY-NNN` → lacak publik (tanpa identitas pelapor bocor); honeypot ditolak; throttle 3/10 menit/IP; admin ubah status + balasan muncul di pelacakan; RBAC modul pengaduan.
- **FaqAndVillageStatisticTest** — Super Admin kelola FAQ & Angka Transparansi, FAQ tampil di `/layanan`, statistik desa tampil di beranda, RBAC akun nonaktif ditolak.
- **ProfilingTest** — middleware profiling (header debug aktif/nonaktif), command `bumdes:profile`, utilitas `Profiler` (pengukuran & validasi).
- **BssnSecurityTest** — indikator siklus hidup PHP, IP whitelist (boleh/blokir), wajib ganti sandi bawaan saat login pertama, audit login gagal, isolasi sesi saat akun dinonaktifkan, ringkasan anomali Log Audit, command `bumdes:backup`.

### QC 4 Kategori (checklist manual, hasil dicatat di bagian 16)

| Kategori | Cara menguji | Target |
|---|---|---|
| Fungsional E2E | alur publikasi konten; kirim pengaduan → tiket → lacak → balas; unggah gambar (kompresi) → ganti → hapus record (file fisik ikut hilang) | semua alur sukses tanpa error log |
| Keamanan | `/register` 404; login hanya di `/panel-admin-bumdes/masuk`; 6 login gagal diblokir; honeypot pengaduan ditolak; upload `.php` ditolak (validasi MIME); lihat sumber halaman untuk cek header | semua lolos |
| Performa | DevTools → throttling **Slow 3G** + disable cache; refresh beranda | LCP/muat < 3 detik; CSS build < 35 KB (`ls -la public/build/assets/*.css`) |
| Responsivitas & aksesibilitas | buka 360/768/1366 px tanpa overflow horizontal; tabel admin digulir (`overflow-x-auto`); cek kontras & ukuran tombol | kontras ≥ 4.5:1; tombol ≥ 44×44 px |

---

## 14. Struktur Proyek

```
├── app/
│   ├── Console/Commands/ # CreateAdminCommand, ProfileCommand, BackupCommand, ElectricityResetCommand
│   ├── Enums/            # Role, PostCategory, PostStatus, ProductStatus, StatisticPeriod, StatisticStatus, ComplaintStatus, ComplaintCategory
│   ├── Http/
│   │   ├── Controllers/  # Admin/, Auth/, Public*/ , SitemapController (streaming)
│   │   ├── Middleware/   # RoleMiddleware, EnsureUserIsActive, EnsurePasswordChanged, EnsureAdminIpAllowed, TrackDailyVisit, ProfileRequest
│   │   └── Requests/     # Validasi form (Post, Product, Statistic, User, Complaint, Faq, VillageStatistic, ...)
│   ├── Models/           # User, Setting, UnitCategory, Unit, Product, Post, Staff,
│   │   │                 # GalleryAlbum, GalleryPhoto, Document, BusinessStatistic,
│   │   │                 # StatisticApproval, AuditLog, Message, DailyVisit,
│   │   │                 # Complaint, Faq, VillageStatistic
│   │   └── Traits/GeneratesSlug.php   # slug otomatis (tanpa paket eksternal)
│   ├── Policies/         # RBAC berbasis role
│   ├── Providers/        # AppServiceProvider (rate limiter, composer view)
│   ├── Services/         # StatisticService (agregasi), SeasonalThemeService (kalender hari besar)
│   └── Support/          # HtmlSanitizer, FileUpload (kompresi Intervention), Profiler, helpers.php
├── config/               # app, auth, database, security, profiling, ...
├── database/
│   ├── factories/        # User, Unit, Product, Post, ...
│   ├── migrations/       # semua tabel
│   └── seeders/          # DatabaseSeeder, SettingsSeeder, DemoContentSeeder (dev saja)
├── resources/
│   ├── css/app.css       # tema "Modern Rural" (Tailwind v4 @theme)
│   ├── js/app.js         # Alpine.js + Chart.js + Lucide
│   └── views/            # layouts, partials, halaman publik, admin/*
├── routes/               # web.php (publik), admin.php (panel), console.php
├── tests/Feature/        # Pest
├── composer.json
├── package.json
└── vite.config.js
```

---

## 15. Checklist Sebelum Go-Live

- [ ] `composer install --no-dev` dijalankan di server.
- [ ] `npm run build` dijalankan; `public/build` ada di server.
- [ ] `.env`: `APP_ENV=production`, `APP_DEBUG=false`, `APP_URL` = domain final, DB & SMTP terisi, `php artisan key:generate`.
- [ ] `php artisan migrate --force && php artisan db:seed --force` sukses.
- [ ] Password admin awal dibuat kuat (min. 8 karakter dengan huruf besar+kecil+angka) & **diganti dari default**; akun demo dev tidak ada di produksi (seeder demo hanya jalan di `local/testing`).
- [ ] `php artisan storage:link` sukses; unggahan gambar berfungsi (kompresi WebP otomatis).
- [ ] **Semua nilai `TODO: KONFIRMASI BUMDes` di Pengaturan diganti dengan data resmi**: alamat, telepon, email, WhatsApp, jam layanan, tagline (usulan → disetujui), profil, visi/misi, sambutan, legalitas, peta.
- [ ] Pengurus, unit usaha, produk & harga riil diinput (konten `[CONTOH DEV]` dihapus).
- [ ] Statistik riil diinput dan **disetujui** Super Admin; **Angka Transparansi & FAQ diisi data resmi** (modul admin "Angka Transparansi" dan "Layanan & FAQ").
- [ ] Dokumen legalitas diunggah & ditandai publik bila memang boleh publik.
- [ ] HTTPS aktif (AutoSSL/Certbot) + `SESSION_SECURE_COOKIE=true` + `SESSION_ENCRYPT=true` + `SESSION_LIFETIME=60`.
- [ ] Redirect HTTPS di `public/.htaccess` **diaktifkan** (hapus komentar blok rewrite HTTPS) dan `public/storage/.htaccess` ter-deploy (blokir eksekusi PHP di folder unggahan).
- [ ] `php artisan config:cache && route:cache && view:cache`.
- [ ] Cron `schedule:run` terpasang.
- [ ] `PROFILE_REQUESTS=false` di produksi (aktifkan hanya saat diagnosa — bagian 12).
- [ ] Uji menyeluruh: login, input konten, unggah foto, formulir kontak terkirim, infografis tampil, unduh dokumen, tampilan mobile.
- [ ] `php artisan bumdes:profile --iterations=3` → semua operasi berstatus "OK stabil" (tanpa indikasi leak).
- [ ] QC 4 kategori lolos (bagian 13): fungsional E2E, keamanan, performa Slow 3G < 3 dtk & CSS < 35 KB, responsivitas 360/768/1366.
- [ ] **BSSN**: versi PHP hosting 8.3+ (indikator dashboard hijau), `public_html` hanya berisi folder `public/`, IP whitelist diaktifkan bila jaringan kantor statis (`ADMIN_IP_WHITELIST`), cron backup mingguan aktif (bagian 17.5), cadangan pertama diuji restore.

---

## 17. Rencana Keamanan Standar BSSN — Status Implementasi

Peta perencanaan keamanan mengacu standar BSSN, diterapkan sesuai keputusan pemilik produk. **Semua item sudah terimplementasi di kode/dokumen**; kolom "Status" menandai bentuk implementasinya.

### 17.1 Keamanan Lingkungan Server & Versi PHP

| Item BSSN | Status |
|---|---|
| Pembaruan versi PHP aktif (8.3+ di cPanel/hPanel) | ✅ `composer.json` mewajibkan PHP `^8.3`; README §4 instruksi panel hosting |
| Indikator siklus hidup PHP di dashboard | ✅ Widget **"Siklus hidup PHP"** di Dashboard — hijau (didukung), kuning (EOL < 90 hari), merah (EOL) dengan anjuran update; data tanggal EOL di `App\Support\PhpLifecycle` |
| Isolasi struktur direktori inti di luar `public_html` | ✅ Terdokumentasi wajib di README §9 (shared hosting & VPS) + checklist go-live; hanya folder `public/` diekspos |
| Penguncian mode produksi (`APP_DEBUG=false`) | ✅ Ditandai wajib di `.env.example` + checklist go-live + README §6 |

### 17.2 Kontrol Akses Portal Admin & Jaringan

| Item BSSN | Status |
|---|---|
| Penyembunyian rute masuk standar | ✅ `/login` diarahkan (redirect) ke **`/panel-admin-bumdes/masuk`**; `register` tidak ada (404) |
| Penghapusan pendaftaran mandiri | ✅ Tanpa route registrasi; akun dibuat CLI `bumdes:admin` |
| Enkripsi jalur komunikasi (HTTPS/TLS) | ✅ Blok redirect HTTPS siap aktif di `public/.htaccess` + README §10; cookie `SESSION_SECURE_COOKIE=true` |
| Pembatasan IP opsional (whitelist) | ✅ `ADMIN_IP_WHITELIST` (IP lengkap / CIDR / prefix) → middleware `admin.ip` melindungi halaman login **dan** seluruh panel; kosong = mati |

### 17.3 Manajemen Hak Akses & Penguatan Kredensial

| Item BSSN | Status |
|---|---|
| Pemisahan peran (least privilege) | ⚠️ **Disesuaikan keputusan pemilik produk (24 Des 2026): SATU peran `superadmin`** untuk seluruh dashboard; tidak ada admin/operator. Kolom role & RBAC helper dipertahankan untuk ekspansi |
| Kebijakan kata sandi ketat | ✅ `Password::min(8)->mixedCase()->numbers()` (validasi user/profil + CLI); **wajib ganti sandi bawaan saat login pertama** — middleware `password.changed` mengunci akun ke halaman Profil sampai sandi diganti (`users.password_changed_at`) |
| Anti brute-force | ✅ Maks 5 percobaan gagal/menit per IP dan per identitas; terkunci sementara 60 detik |
| Session hardening | ✅ `SESSION_ENCRYPT=true`, `SESSION_SECURE_COOKIE=true`, regenerasi ID sesi saat login, idle timeout 60 menit (`SESSION_LIFETIME=60`) |

### 17.4 Pengurangan Permukaan Serangan & Keamanan Unggah File

| Item BSSN | Status |
|---|---|
| Pembersihan berkas sisa instalasi & blokir berkas konfigurasi | ✅ `public/.htaccess` menolak `.env*`, `.git`, `artisan`, `composer.*`, backup (`*.bak/*.old/*.swp`), dump (`*.sql/*.sqlite`), dan memblokir penelusuran `/.git`, `/node_modules`, `/storage/{app,framework,logs}`; repo tidak menyimpan berkas dokumentasi bawaan |
| Validasi MIME unggahan (jpg/jpeg/png/webp ≤ 2 MB) | ✅ Semua FormRequest unggahan + pengaduan |
| Re-encoding piksel (hancurkan malware metadata) | ✅ `FileUpload::image` — Intervention Image v3 scaleDown ≤ 1200 px + WebP 80%; SVG/GIF/AVIF dilewati (disimpan apa adanya, tidak dieksekusi) |
| Nama file acak + blokir eksekusi PHP di folder unggahan | ✅ Nama `YmdHis-<random hex>`; `public/storage/.htaccess` mematikan engine PHP & `ForceType text/plain` |
| Penyaringan formulir pengaduan (anti-XSS) | ✅ `strip_tags` + decode entitas saat validasi; render selalu `{{ }}` (escape) |
| Honeypot + throttle pengaduan | ✅ Field `website` prohibited; 3 pengiriman/10 menit per IP |
| Security headers | ✅ `X-Frame-Options SAMEORIGIN`, `X-Content-Type-Options nosniff`, **`Strict-Transport-Security`**, `Referrer-Policy`, `X-XSS-Protection` di `public/.htaccess` |

### 17.5 Audit Log, Pemantauan & Penanganan Insiden

| Item BSSN | Status |
|---|---|
| Audit trail otomatis | ✅ `audit_logs` mencatat login berhasil **dan gagal** (identitas + IP + browser), CRUD konten, perubahan status pengaduan, perubahan pengguna — pelaku, waktu, IP, user-agent |
| Pemantauan anomali berkala | ✅ Panel **Log Audit** (Super Admin): kartu "Login gagal 24 jam" (merah bila > 10), daftar IP paling sering gagal 7 hari, filter kelompok (login / login-gagal / pengguna / statistik / konten) |
| Isolasi cepat akun ter-retas | ✅ Menonaktifkan akun (atau mengganti sandinya) di panel **langsung menghapus seluruh sesi aktif** akun itu (`user.deactivated` ter-audit); middleware `active` menolak akun nonaktif |
| Cadangan rutin mingguan | ✅ Command **`bumdes:backup`** (dump MySQL via mysqldump / copy SQLite + arsip ZIP folder unggahan, menyimpan 4 terakhir) dijadwalkan mingguan `routes/console.php`; aktifkan cron hosting: `* * * * * cd /path && php artisan schedule:run >> /dev/null 2>&1` |

**Panduan cadangan di shared hosting:** aktifkan fitur *Backup* cPanel/hPanel (database + home directory) mingguan **dan** cron `bumdes:backup` di atas; simpan salinan cadangan di luar hosting (Google Drive/lokal) minimal bulanan; uji restore setiap perubahan besar.

---

## 16. Addendum Desember 2026 — Identitas Visual, Pengaduan, FAQ, & Hardening

Addendum ini diimplementasikan penuh dan juga tercatat di `docs/PRD.md` §19 & `docs/AGENTS.md` §19 (sumber asli di `PRD.md`/`AGENTS.md` terpisah). Ringkasan perubahan:

**Identitas visual final**
- Primary Emerald-700 `#047857`, secondary Slate-900, aksen Amber-600 hemat, latar Slate-50.
- Heading **Plus Jakarta Sans** 600–800 (tracking tight), teks **Inter** 16px leading ~1.65.

**UI/UX publik**
- Top Info Bar berjalan (hover menjeda) di atas header sticky glassmorphism (`bg-white/85 backdrop-blur-md`); menu aktif garis bawah emerald.
- Hero gradient overlay + dua CTA; scroll reveal (Alpine Intersect); animated counter "Angka Transparansi" (tabel `statistik_desa`).
- Kartu berita: hover lift, zoom foto, badge kategori (Hijau Kegiatan / Biru Berita / Kuning Pengumuman), estimasi waktu baca; hitungan dibaca di halaman detail.
- FAQ accordion di `/layanan`; floating WhatsApp (hanya bila nomor dikonfirmasi) + back-to-top setelah 300 px.

**Sistem Pengaduan (baru)**
- Publik: `GET/POST /pengaduan` (throttle 3/10 menit/IP + honeypot `website`), tiket `BMD-YYYY-NNN` + tombol salin ("Tersalin ✓"), pelacakan `GET /pengaduan/lacak` menampilkan status Menunggu/Diproses/Selesai + balasan resmi — tanpa identitas pelapor.
- Admin: daftar + filter, detail, ubah status & balasan; badge jumlah menunggu di sidebar & dashboard.
- Lampiran: hanya jpg/jpeg/png/webp maks 2 MB.

**Modul admin baru**
- **Layanan & FAQ** (`admin/faqs`) — pertanyaan/jawaban/urutan.
- **Angka Transparansi** (`admin/village-statistics`) — label/nilai/urutan untuk counter beranda.

**Upload & storage lifecycle**
- Semua gambar otomatis dikompresi (Intervention Image v3): lebar maks 1200 px → WebP kualitas 80 (±250 KB); SVG/GIF/AVIF dilewati; fallback simpan asli bila GD gagal.
- File fisik lama dihapus saat foto diganti dan saat record dihapus (unit/produk/berita/pengurus/album/pengaduan).
- Form admin memakai komponen drag & drop + pratinjau dimensi/ukuran.

**Hardening keamanan**
- Login hanya di **`/panel-admin-bumdes/masuk`**; `/login` redirect; tanpa registrasi.
- Password: `Password::min(8)->mixedCase()->numbers()` (validasi user/profil & `bumdes:admin`).
- `SESSION_ENCRYPT=true`, `SESSION_SECURE_COOKIE=true`, `SESSION_LIFETIME=60` (di `.env.example`).
- Log `last_login_at` + IP tiap login; throttle login 5/menit; throttle pengaduan 3/10 menit.
- `public/storage/.htaccess` mematikan eksekusi PHP pada folder unggahan; `public/.htaccess` menyediakan header `X-Frame-Options`/`X-Content-Type-Options` + blok redirect HTTPS produksi (aktifkan saat go-live).
- Dokumentasi produksi: `APP_ENV=production`, `APP_DEBUG=false`, app inti di luar `public_html`.

**Kualitas**
- Test Pest baru: `ComplaintTest`, `FaqAndVillageStatisticTest` (+ suite lama).
- QC 4 kategori (fungsional, keamanan, performa, responsivitas/aksesibilitas) — checklist di bagian 13.

---

## 18. Fitur v3.3 — Panel Baru, Listrik Desa, Infografis Animasi, Tema Otomatis & Lain-lain

### 18.1 URL Panel Baru `/panel-admin-bumdes`

- Dashboard admin pindah ke **`https://domain-anda.id/panel-admin-bumdes`**, login di **`/panel-admin-bumdes/masuk`**, profil di `/panel-admin-bumdes/profil`.
- URL lama `/admin` dan `/login` **otomatis dialihkan** — tidak ada halaman kosong.

### 18.2 Pembayaran Listrik Warga

**Cara kerja ringkas:**
1. Super Admin daftarkan pelanggan **sekali saja** (nama + ID pelanggan + tarif/daya). Nama & ID tersimpan permanen, tidak perlu diketik ulang tiap bulan.
2. Tiap bulan admin cukup mengisi nominal: pemakaian (KWH), tagihan listrik, admin bank, biaya layanan, denda. **Admin bank & biaya layanan otomatis terisi dari nilai bawaan di Pengaturan.**
3. Warga membuka `/pembayaran-listrik`, mengetik **nama + ID pelanggan**, lalu total tagihan tampil otomatis.
4. **Status berubah sendiri sesuai tanggal:** tanggal 1–15 = 🟢 Masa Aktif (ikon centang hijau), 16–20 = 🟡 Masa Tenggang (lingkaran kuning), 21–akhir = 🔴 Masa Denda (tanda seru merah, denda ikut ditambah ke total).
5. **Reset otomatis tanggal 1 pukul 00:05 WIB** — tagihan bulan lama terhapus; data pelanggan tetap. Bisa juga manual: panel → Pembayaran Listrik → Reset Bulanan.

**Privasi & keamanan:** hanya **nama + ID pelanggan** yang disimpan (tanpa KTP/alamat); tagihan hanya tampil bila nama & ID **keduanya cocok** (orang lain tidak bisa mengintip); pesan gagal generik (tidak membocorkan ID mana yang benar); rate limit per IP; honeypot anti-bot; query memakai Eloquent (parameterized — aman dari SQL injection); regex membatasi format ID.

### 18.3 Laporan Keuangan (Infografis Animasi + Unduh PDF Publik Ber-Sakelar)

- Panel → **Laporan Keuangan**: CRUD lengkap 4 laporan (Laba Rugi, Arus Kas, Neraca, Perubahan Modal) + Catatan atas Laporan, per periode bulanan. Angka wajib dari laporan resmi BUMDes.
- **Publik** (`/infografis`): animasi saat di-scroll — angka & bar (balok) menyala perlahan, donut (lingkaran) aset berputar halus.
- **Unduh PDF dari PUBLIK dengan sakelar ON/OFF** (v3.3.3):
  - Pengaturan → Sistem → **"Tombol Unduh Infografis (PDF) di publik"**: ON = tombol **"Unduh Infografis (PDF)"** muncul di halaman publik; OFF = tombol seakan **tidak pernah ada** (route unduh pun 404).
  - Status sakelar juga terlihat langsung di panel Laporan Keuangan (badge ON/OFF + pintasan ke Pengaturan).
  - Halaman unduh berupa dokumen A4 rapi (kop, 4 laporan, catatan, catatan sumber) — tekan tombol **Unduh PDF** lalu pilih *Simpan sebagai PDF* di dialog cetak browser. Gratis, tanpa paket tambahan.
- **Unduh/Cetak untuk Super Admin** tetap tersedia: panel → Laporan Keuangan → tombol "Unduh / Cetak PDF" (berisi kop, keempat laporan, catatan, dan kolom tanda tangan).

### 18.4 Kalender Otomatis Tema Hari Besar (Zero-Maintenance)

- **Service** `SeasonalThemeService` menghitung sendiri (zona Asia/Jakarta, 00:00 WIB):
  - **Tahun Baru**: 31 Des – 2 Jan (kembali normal 3 Jan).
  - **Hari Kemerdekaan RI**: 15 Ags – 19 Ags (normal 20 Ags).
  - **Idul Fitri**: H-1 s.d. H+3 tanggal 1 Syawal — terdeteksi otomatis via kalender Hijriah Umm al-Qura (butuh ekstensi **php-intl** aktif di hosting; bila tidak ada, dua tema lain tetap berjalan).
- **Panel admin**: Pengaturan → sakelar ON/OFF satu tombol + 3 kolom teks ucapan (bawaan terisi otomatis, boleh diedit) + kartu status real-time di Dashboard ("Status Saat Ini: Tema Hari Kemerdekaan Aktif Otomatis hingga 19 Agustus").
- Banner ucapan + ornamen pinggir SVG ringan muncul/menghilang sendiri — tanpa sentuhan admin sepanjang tahun.

### 18.5 UI/UX Publik Baru

| Fitur | Keterangan |
|---|---|
| **Logo & favicon resmi** | **Diunggah Super Admin** di Pengaturan → Sistem: *Logo* (navbar publik & panel, tanpa bingkai) dan *Favicon* (ikon tab browser). Sebelum diunggah, aplikasi tampil polos (ikon placeholder, tanpa nama) — tidak memakai file bawaan |
| **Navbar dropdown** | Menu dikelompokkan: Profil ▾ (Tentang, Dokumen), Layanan ▾ (Unit Usaha, Katalog, **Pembayaran Listrik**, Layanan & FAQ), Informasi ▾ (Berita, Galeri, Infografis) — dropdown hover halus di desktop, akordeon di HP |
| **Dark/light mode** | Ikon bulan/matahari di navbar; tersimpan di perangkat pengunjung; seluruh halaman publik ikut menyesuaikan |
| **Carousel pengurus** | Halaman Tentang → tab Pengurus: kartu foto geser (scroll-snap) + tombol panah; **klik foto → pop-out** (kartu membesar seperti timbul) menampilkan foto besar + jabatan + bio |
| **Bot Aduan (gratis)** | Tombol bot mengambang → kartu pilihan topik → membuka **Google Form aduan** (link diisi Super Admin di Pengaturan; gratis & stabil tanpa batasan); tersedia juga tombol "Chat CS via WhatsApp" (`wa.me` — juga gratis, tanpa API berbayar) |
| **Running text bawah navbar** | Pengumuman berjalan di bawah navbar — isi di Pengaturan → "Running text pengumuman" |
| **Jam digital** | Beranda: jam-jam-menit-detik WIB live dengan tanggal lengkap |
| **Info bar atas** | Tetap ada (pengumuman/jadwal layanan) |

### 18.6 Panel Admin Baru

| Fitur | Keterangan |
|---|---|
| **Lonceng notifikasi 🔔** | Header panel: jumlah gabungan pengaduan menunggu + statistik menunggu + pesan belum dibaca; dropdown dengan tautan langsung ke modul terkait |
| **Jam digital** | Jam-menit-detik WIB live di header panel |
| **Status tema otomatis** | Kartu status kalender hari besar di Dashboard + pintasan ke Pengaturan |
| **CRUD Pembayaran Listrik** | Pelanggan & tagihan bulanan lengkap + tombol reset |
| **CRUD Laporan Keuangan** | Empat laporan + catatan per periode + unduh PDF |
| **Upload gambar/hero** | Pengaturan → Logo & Foto hero beranda (drag & drop, terkompresi otomatis) |
| **Alamat Maps** | Pengaturan → "URL peta (Google Maps embed)" — tampil di halaman Kontak |

### 18.8 Katalog Layanan Pembayaran di Loket BUMDes (Promosi)

- Seksi **"Daftar Layanan Pembayaran di Loket BUMDes"** tampil di **Beranda** (setelah Produk Unggulan) dan di halaman **Layanan & FAQ**, bergaya katalog (mengikuti desain pemilik): badge **"KATALOG LENGKAP LOKET"**, kotak **pencarian realtime** ("Cari layanan, misal PLN, DANA, BPJS"), dan **chip filter kategori** — Semua Layanan · Listrik & Air · E-Wallet & Pulsa · Internet & TV · BPJS & Pajak.
- Setiap kartu memuat: ikon kategori, nama layanan, deskripsi singkat, **contoh nomor/penyedia**, tanda **Populer** (kuning, bila ditandai admin), status **"Tersedia di Loket"**, dan tombol **"Tanya via WhatsApp"** per layanan — pesan WhatsApp otomatis menyebut nama layanan yang ditanyakan.
- Di bawah katalog ada panduan **"Cara Mudah Bertransaksi di Loket BUMDes"** 3 langkah: (1) sampaikan nomor & pilihan, (2) datang ke loket / konfirmasi WA, (3) terima struk bukti resmi.
- Layanan yang **belum ada di loket** (mis. transfer & tarik tunai) **tidak tampil di publik** — admin dapat menyiapkannya lebih dulu dengan status **"Belum Tersedia"** di panel, lalu mengubahnya ke **"Tersedia di Loket"** begitu usahanya berjalan.
- **Kelola isinya**: panel admin → **Layanan Digital** — kategori menentukan ikon, warna kartu, dan kelompok filter otomatis; plus urutan tampil dan sembunyikan/tampilkan.
- **Katalog mulai KOSONG** (v3.3.3): sebelum Super Admin mengisi data, katalog menampilkan pesan kosong — tidak ada data contoh. Seluruh isi (kategori, nama, contoh nomor, biaya) diinput lewat panel → Layanan Digital.

### 18.6.a Hasil Audit Menyeluruh (QC Final v3.3.5)

Audit penuh (routes, controller, model, view, test, package, folder, sintaks) menemukan & memperbaiki:

- **Data contoh tidak sesuai prinsip**: seeder katalog loket dihapus — publik benar-benar kosong sebelum Super Admin mengisi (lihat 18.8).
- **Dependensi frontend tak terpakai** dibuang dari `package.json` (axios, date-fns, chartjs-adapter-date-fns, autoprefixer, postcss) — build lebih ringan.
- **`composer.json`**: deskripsi digeneralisasi + `suggest ext-intl` & `ext-gd` agar admin hosting tahu ekstensi opsional (tanpa menggagalkan install).
- **`.env.example`**: APP_NAME generik; email admin contoh diganti `admin@bumdes.local`.
- **Kode mati/rapikan**: variabel tak terpakai di partial infografis keuangan dihapus; ekspresi "ringkasan arus kas" yang salah ditulis ulang; komponen editor dibersihkan (definisi font di pindah ke atas).
- **Label Pengaturan dilengkapi**: semua grup kini berjudul Indonesia jelas (Pengumuman & Running Text, Aduan, Tema Hari Besar, Layanan Listrik, dst).
- **`.gitignore`** kini mengecualikan script QC sementara (`.tmp-*`).
- **Verifikasi lolos**: 53 nama route unik tanpa duplikat; semua `[Controller::class, 'method']` di routes ada di file controller; semua `@include`/`@extends`/komponen `x-admin.*` ada; 8 komponen Alpine terdefinisi & dipakai konsisten; semua kunci `setting()` terdaftar di SettingsSeeder; balance Blade/PHP bersih di seluruh proyek.

### 18.7 Catatan Teknis v3.3

- Tabel baru: `electricity_customers`, `electricity_bills`, `financial_reports`, `financial_notes` + `users.password_changed_at`.
- Command baru: `bumdes:electricity:reset` (terjadwal tanggal 1, 00:05 WIB).
- Middleware/route: prefix panel `panel-admin-bumdes`, redirect legacy `/admin`.
- Komponen Alpine baru: `clock` (jam digital), `themeToggle` (dark mode), `staffCarousel` (carousel + pop-out), `financeAnim` (infografis).
- Tailwind: `@custom-variant dark` + komponen CSS ber-`dark:` sehingga seluruh halaman publik mendukung mode gelap.
- CDN/paket: Chart.js & Alpine tetap dibundel via Vite (lebih cepat & aman daripada CDN pihak ketiga); kalender Hijriah pakai `IntlDateFormatter` bawaan PHP (tanpa paket tambahan).

---

### 18.9 Editor Teks Ala Word (WYSIWYG)

- Semua form deskripsi/isi panjang di panel kini memakai **editor teks dengan toolbar seperti tab menu Word**: jenis & ukuran huruf, **warna huruf**, tebal/miring/garis bawah/coret, judul H2-H4 & kutipan, daftar bullet/angka, rata kiri/tengah/kanan/penuh, tautan, hapus format, undo/redo.
- Dipakai pada: isi berita, deskripsi unit usaha & produk, **deskripsi album galeri**, bio pengurus, jawaban FAQ, dan deskripsi Layanan Digital.
- Tanpa paket berbayar/tambahan (contenteditable bawaan browser); **seluruh HTML disanitasi di server** (tag/atribut berbahaya seperti `script`, `onclick`, `javascript:` dibuang otomatis) sehingga aman.

---

## 19. Panduan Penggunaan Bahasa Sederhana (Untuk Semua Usia)

> Bagian ini ditulis dengan kata-kata paling mudah. Panduan di atas lebih teknis; bagian ini cukup untuk langsung pakai.

### A. Kalau Anda **warga desa** (pengunjung website)

1. **Buka alamat website** BUMDes dengan HP atau komputer.
2. **Ingin tahu produk dan harga?** Tekan menu **Layanan ▾ → Katalog Produk**. Produk dengan tulisan **hijau "Tersedia"** masih ada; yang **merah "Habis"** sedang kosong.
3. **Ingin cek tagihan listrik?** Tekan **Layanan ▾ → Pembayaran Listrik**. Ketik **nama Anda** dan **ID pelanggan Anda** (ada di kartu anggota atau nota bulan lalu), lalu tekan tombol **"Lihat Tagihan Saya"**. Angka total langsung muncul, beserta status: **centang hijau** (masa aktif, tanggal 1–15), **titik kuning** (masa tenggang, 16–20), atau **tanda seru merah** (masa denda, 21 ke atas — denda sudah dihitung).
4. **Ingin menyampaikan keluhan/saran?** Tekan tombol **bot hijau** di pojok kanan bawah layar, pilih keluhan, isi Google Form yang terbuka. Atau tekan **tombol WhatsApp** untuk mengobrol langsung dengan petugas.
5. **Layar terasa silau di malam hari?** Tekan ikon **bulan 🌙** di pojok kanan atas — seluruh halaman berubah gelap. Tekan lagi untuk kembali terang.
6. **Melihat gambar pengurus?** Buka **Profil ▾ → Tentang Kami → tab Pengurus**. Ketuk fotonya, foto akan membesar seperti timbul.
7. **Melihat laporan uang BUMDes?** Buka **Informasi ▾ → Infografis**. Grafiknya bergerak sendiri saat halaman digulir. Bila pengurus menyalakan izin unduh, ada tombol **Unduh Infografis (PDF)**.
8. **Ingin isi pulsa, token listrik, atau top up e-wallet?** Buka **Layanan ▾ → Layanan & FAQ** — di sana ada **katalog loket**. Ketik di kotak pencarian (misal "PLN" atau "DANA"), lalu tekan **Tanya via WhatsApp** atau langsung datang ke loket BUMDes.

### B. Kalau Anda **Super Admin** (pengelola dashboard)

1. **Masuk ke dashboard**: buka `/panel-admin-bumdes/masuk`, ketik email atau username + password. Login pertama kali → **wajib ganti password** dulu.
2. **Lihat perintah penting**: angka di **lonceng 🔔** artinya ada tugas menunggu (pengaduan, statistik, pesan). Klik loncengnya untuk membuka.
3. **Isi tagihan listrik tiap bulan**: menu **Pembayaran Listrik → Kelola Tagihan**. Pilih pelanggan (namanya sudah ada), isi angkanya, simpan. *Tanggal 1 otomatis dibersihkan.*
4. **Isi laporan keuangan**: menu **Laporan Keuangan**, pilih periode, isi baris angkanya (laba rugi, arus kas, neraca, perubahan modal, catatan). Tekan **Unduh / Cetak PDF** kalau perlu arsip. Izinkan warga mengunduh infografis lewat **Pengaturan → Tombol Unduh Infografis di publik (ON/OFF)**.
5. **Kelola konten website** (berita, produk, galeri, pengurus, dokumen, FAQ, angka transparansi): semua ada di menu samping, tinggal klik **Tambah**, isi form, **Simpan**. Semua foto yang diunggah otomatis dipadatkan supaya website tetap cepat. Menulis deskripsi kini memakai **editor ala Word** (bisa tebal, warna, ukuran huruf, daftar).
6. **Kelola katalog layanan loket** (listrik PLN & token, pulsa, e-wallet, BPJS, PDAM, pajak PBB, game, dll): menu **Layanan Digital** — pilih kategori (ikon, warna & kelompok filter otomatis), tandai **Populer** bila perlu, dan pilih **Tersedia di Loket** / **Belum Tersedia**: layanan yang belum berjalan otomatis disembunyikan dari publik, tinggal diubah begitu aktif.
7. **Atur pengumuman berjalan, link Google Form aduan, nomor WhatsApp, peta, logo, foto besar beranda**: menu **Pengaturan**.
8. **Tema hari besar** (Tahun Baru, Idul Fitri, 17-an): otomatis! Kalau ingin mematikan: **Pengaturan → Mode Tema Otomatis Hari Besar → OFF**.

### C. Kalau terjadi masalah

- **Lupa password?** Jalankan `php artisan bumdes:admin --email=email-anda --force` di server (bagian 6).
- **Website error / kosong?** Pastikan `APP_DEBUG=false` lalu cek Log Audit & log server (bagian 11). Kalau masuk `/admin` lama, akan otomatis dibawa ke panel baru.
- **Tema hari besar tidak muncul?** Cek Pengaturan → sakelar ON? Kalau Idul Fitri yang tidak muncul, pastikan **php-intl** aktif di hosting (bagian 18.4).
- **Minta bantuan programmer**: semua alur yang mungkin dicari ada di bagian 5 (instalasi), 9 (hosting), dan 11 (pemeliharaan).

---

## 20. Uji Coba Versi Development (WAJIB Sebelum Hosting)

> **Aturan main:** website TIDAK boleh langsung di-hosting. Jalankan dulu di komputer sebagai **versi development**, cek semua tampilan & fitur, baru pasang di hosting. Semua yang Anda anggap kurang/bercelah bisa diperbaiki saat masih di komputer — bukan setelah publik.

### 20.1 Menjalankan Versi Development di Komputer

Syarat: PHP **8.3+** (aktifkan ekstensi `intl`, `gd`, `sqlite3`/`pdo_sqlite`, `mbstring`), Composer, dan Git.

1. Buka terminal di folder proyek, jalankan:
   ```
   composer install
   ```
2. Salin contoh konfigurasi lalu atur kunci aplikasi:
   ```
   cp .env.example .env
   php artisan key:generate
   ```
3. Untuk uji coba, gunakan database SQLite (tanpa perlu MySQL):
   ```
   set DB_CONNECTION=sqlite      (Windows CMD)
   export DB_CONNECTION=sqlite   (Linux/Mac)
   ```
   atau edit langsung `.env` → `DB_CONNECTION=sqlite`, lalu buat filenya:
   ```
   touch database/database.sqlite      (Linux/Mac)
   type nul > database\database.sqlite  (Windows)
   ```
4. Buat semua tabel:
   ```
   php artisan migrate
   ```
5. Jalankan situs versi development:
   ```
   php artisan serve
   ```
   lalu buka di browser:
   - Website publik: `http://127.0.0.1:8000`
   - Panel admin: `http://127.0.0.1:8000/panel-admin-bumdes/masuk`

Saat `APP_ENV=local` (bawaan `.env.example`), halaman error menampilkan detail untuk membantu Anda menemukan masalah. **Mode ini hanya untuk komputer Anda** — di hosting nanti wajib `APP_ENV=production` dan `APP_DEBUG=false` (lihat §21 langkah terakhir).

### 20.2 Checklist Uji Coba (Kerjakan Berurutan)

**A. Cek tampilan awal (harus kosong):**
- [ ] Beranda tampil dengan hero polos tanpa nama desa & tanpa logo (ikon placeholder) — karena nama situs, logo, favicon **wajib diisi admin** lewat panel.
- [ ] Katalog loket, galeri, berita, produk, unit, pengurus: tampil pesan "belum ada data" — **bukan data contoh**.
- [ ] Tab browser tanpa favicon khusus (favicon belum diunggah).

**B. Cek seluruh fitur lewat panel (isi data percobaan, lalu lihat hasilnya di publik):**
- [ ] Pengaturan: nama situs, tagline, logo, favicon, foto hero, kontak, WhatsApp, peta, running text, Google Form aduan, sakelar unduh infografis, sakelar tema hari besar.
- [ ] Konten: kategori unit → unit → produk → berita → galeri → pengurus → dokumen → FAQ → layanan digital.
- [ ] Pembayaran Listrik: tambah pelanggan → isi tagihan bulan berjalan → cek di `/pembayaran-listrik` dengan nama+ID.
- [ ] Laporan Keuangan: isi 4 laporan + catatan → lihat animasi di `/infografis` → coba tombol unduh dengan sakelar ON dan OFF.
- [ ] Statistik: input → submit → approve → angka baru tampil di publik.
- [ ] Mode gelap/terang, dropdown navbar, carousel pengurus, jam digital, tombol WhatsApp.

**C. Cek keamanan/celah:**
- [ ] `php artisan test` — seluruh pengujian otomatis (test Idul Fitri dilewati otomatis bila ekstensi `intl` tidak ada).
- [ ] Akses `/panel-admin-bumdes` tanpa login → dibawa ke halaman masuk.
- [ ] 5× salah password → dibatasi (rate limit); pesan kesalahan tidak membocorkan data.
- [ ] Tagihan listrik: nama benar + ID salah (atau sebaliknya) → ditolak dengan pesan generik.
- [ ] Cek log error di `storage/logs/laravel.log` setelah dipakai — tidak boleh ada error berulang.

**D. Catat semua yang kurang** (tampilan, kata-kata, fitur, kecurigaan celah) → perbaiki di development → ulangi checklist → baru lanjut ke hosting.

---

## 21. Alur Lengkap dari Nol: Instalasi → Akun Admin → Isi Data (Ikuti Urutan)

> Bagian ini adalah **satu rangkaian langkah berurutan**. Kerjakan dari nomor 1 ke bawah — jangan melompat, karena setiap langkah bergantung pada langkah sebelumnya.

**Langkah 1 — Pasang versi development di komputer.**
Ikuti seluruh langkah §20.1 (`composer install` → `.env` → `key:generate` → SQLite → `migrate` → `php artisan serve`). Pastikan checklist §20.2-A lolos (tampilan kosong).

**Langkah 2 — Buat akun Super Admin (username & password).**
Di terminal (masih di folder proyek), jalankan:
```
php artisan bumdes:admin
```
Perintah ini akan **bertanya satu per satu**: nama lengkap, email, username (boleh kosong; bila diisi, username ini bisa dipakai untuk login selain email), dan password. Aturan password: **minimal 8 karakter, harus ada huruf besar + huruf kecil + angka**.

Cara cepat tanpa ditanya-tanya (semua langsung lewat opsi):
```
php artisan bumdes:admin --name="Nama Anda" --email=admin@bumdesanda.id --username=admin --password="Rahasia123"
```
Catatan penting:
- Lupa password / mau ganti? Jalankan ulang dengan `--force`:
  ```
  php artisan bumdes:admin --email=admin@bumdesanda.id --password="RahasiaBaru123" --force
  ```
- Akun pertama otomatis berperan **superadmin** (satu-satunya peran; kuasai semua menu).
- Tidak ada pendaftaran lewat website — akun hanya bisa dibuat lewat perintah ini di server.

**Langkah 3 — Login pertama & wajib ganti password.**
Buka `http://127.0.0.1:8000/panel-admin-bumdes/masuk` → masukkan email **atau** username + password → sistem **memaksa** Anda membuat password baru (aturan sama seperti di atas) sebelum masuk dashboard. Ini wajib untuk semua akun bawaan.

**Langkah 4 — Lengkapi Pengaturan situs (menu Pengaturan, urut dari atas ke bawah).**
1. **Identitas**: nama situs (tampil di navbar/footer/tab), tagline, judul & subjudul beranda, profil/visi/misi/sambutan.
2. **Sistem**: unggah **logo** (tampil di navbar publik & panel), **favicon** (ikon tab browser), **foto hero** beranda, catatan footer.
3. **Kontak**: alamat, telepon, **WhatsApp** (menyalakan semua tombol WA), email, jam layanan, **URL peta Google Maps**, media sosial.
4. **SEO**: meta description & keywords.
5. **Pengumuman**: bilah info atas & **running text** bawah navbar.
6. **Aduan**: tautan **Google Form** untuk tombol Bot Aduan.
7. **Tema hari besar**: sakelar ON/OFF + 3 teks ucapan (boleh dikosongkan — otomatis).
8. **Layanan listrik**: biaya admin bank & biaya layanan bawaan.
Klik **Simpan Pengaturan**, lalu segarkan halaman publik untuk melihat hasilnya.

**Langkah 5 — Isi konten publik (semua lewat menu samping panel).**
1. **Kelompok Unit** (kategori) → **Unit Usaha** → **Katalog Produk**.
2. **Berita** (tulis isi dengan editor ala Word; tekan Terbitkan bila siap).
3. **Galeri** (buat album + deskripsi → unggah foto).
4. **Pengurus** (nama, jabatan, deskripsi, foto — tampil di carousel Tentang).
5. **Dokumen** (SK, profil, laporan — file publik).
6. **Layanan & FAQ** (ketentuan layanan per pertanyaan).
7. **Layanan Digital** (katalog loket: listrik PLN & token, pulsa, e-wallet, BPJS, PDAM, pajak PBB, dll; tandai Populer; yang belum ada = "Belum Tersedia" agar tidak tampil).

**Langkah 6 — Isi modul layanan warga.**
1. **Pembayaran Listrik → Pelanggan** (nama + ID sekali saja) → **Kelola Tagihan** (nominal bulan berjalan). Reset otomatis tiap tanggal 1 00:05 WIB (cron di hosting).
2. **Laporan Keuangan** (pilih periode → isi Laba Rugi, Arus Kas, Neraca, Perubahan Modal + Catatan) → bila ingin warga bisa mengunduh PDF, nyalakan **"Tombol Unduh Infografis di publik"** di Pengaturan.

**Langkah 7 — Isi & setujui statistik.**
Menu **Statistik**: tambah angka per bulan/unit → **Submit** → **Approve**. Angka baru tampil di publik **setelah** disetujui.

**Langkah 8 — Uji coba menyeluruh (ulangi checklist §20.2).**
Buka semua halaman publik sebagai pengunjung. Pastikan setiap data yang Anda input tampil benar dan tidak ada error di `storage/logs/laravel.log`.

**Langkah 9 — Pasang di hosting (production) HANYA setelah langkah 1–8 rapi.**
1. Upload source code ke hosting (tanpa folder `vendor` — jalankan `composer install --no-dev` di server; lihat §9).
2. `.env` produksi: `APP_ENV=production`, `APP_DEBUG=false`, `APP_URL=https://domainanda.id`, HTTPS aktif, database MySQL bila dipakai, `SESSION_ENCRYPT=true`, `SESSION_SECURE_COOKIE=true` (sudah tersedia di `.env.example`).
3. `php artisan migrate --force` lalu buat akun admin di server (Langkah 2, versi server). **Jangan** gunakan password yang sama dengan development.
4. Aktifkan **php-intl** (deteksi Idul Fitri) dan **cron scheduler**: `php artisan schedule:run` tiap menit (reset listrik tanggal 1, backup mingguan, pemantauan versi PHP).
5. Setelah situs online: masuk panel → Simpan Pengaturan sekali lagi (cache), lalu pantau Log Audit & Dashboard.

---

## Dokumen Acuan

- **PRD.md** v3.1 (salinan repo: `docs/PRD.md`) — kebutuhan produk (URL map, model data, workflow statistik, acceptance criteria, addendum §19).
- **AGENTS.md** v3.1 (salinan repo: `docs/AGENTS.md`) — aturan teknis & keamanan (RBAC, autentikasi, sanitasi, testing, addendum §19 + peta implementasi).

Semua keputusan desain mengikuti kedua dokumen tersebut. Data yang belum dikonfirmasi tidak pernah ditampilkan sebagai fakta.

## Lisensi

MIT — bebas digunakan dan dikembangkan untuk kebutuhan BUMDes BANYU BENING.

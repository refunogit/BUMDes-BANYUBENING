# BUMDes Banyu Bening — POS Kasir & Akuntansi

| Atribut | Nilai |
|---|---|
| Kode dokumen | PRD-BUMDES-POS-4.0 |
| Versi acuan | 4.0 — FINAL 100% |
| Tanggal | 17 Desember 2026 |
| Status dokumen | Siap development; tidak ada pertanyaan terbuka |
| Sumber kebenaran tunggal | [`docs/prd/PRD-MASTER.md`](./docs/prd/PRD-MASTER.md) |
| Aturan kerja AI/developer | [`AGENTS.md`](./AGENTS.md) |

README ini adalah **ringkasan induk yang lengkap** atas seluruh bagian PRD §0–§17, Lampiran A–I, dan
aturan AGENTS.md. Seluruh tujuan, batasan, modul, aturan bisnis, invarian, layar, format keluaran, contoh,
risiko, roadmap, dan gate QC dicakup. Jika terjadi perbedaan redaksional, **PRD-MASTER.md yang menang**;
mockup dan gambar hanya menjadi arah visual.

> **Status implementasi:** implementasi P1–P21 dan pengujian otomatis sudah tersedia, termasuk
> installer, logo Windows, manual, hardening, dan matriks UAT. Aplikasi tetap berstatus **release
> candidate** sampai UAT pada Supabase Cloud, Google Drive, printer, dan PC Windows bersih mendapat
> sign-off. Baca panduan pemula di bawah sebelum melakukan instalasi atau go-live.

---

## Panduan pemula: mulai dari sini

> **Bagian ini dibuat dengan kalimat pendek.** Baca dari atas ke bawah. Ikuti satu langkah,
> lalu lanjut ke langkah berikutnya. Jangan melompat jika belum berhasil.

**Bayangkan tiga benda ini:**

- **Aplikasi BUMDes** adalah buku kasir di komputer.
- **Supabase** adalah lemari data utama di internet. Data barang, penjualan, utang, dan jurnal disimpan di sini.
- **Google Drive** adalah map untuk menyimpan dokumen. Contohnya laporan, nota, dan arsip.

Komputer **bukan** tempat utama menyimpan data toko. Karena itu, internet harus hidup saat menyimpan
transaksi resmi. Jika internet mati, ketikan boleh disimpan sebagai **draf**. Draf belum menjadi transaksi.

### Pilih jalan yang sesuai

| Keadaan Anda | Mulai dari |
|---|---|
| Sudah mendapat file `BUMDesBanyuBening-Setup-4.0.exe` | [Instalasi aplikasi Windows](#instalasi-aplikasi-windows-langkah-demi-langkah) |
| Belum ada file `.exe`, hanya ada source code | [Build aplikasi dan installer](#build-exe-dan-installer-untuk-developer) |
| Supabase sudah siap dan aplikasi sudah terpasang | [Menghubungkan Supabase](#menghubungkan-supabase) |
| Ingin memakai laporan yang masuk ke Google Drive | [Menghubungkan Google Drive](#menghubungkan-google-drive) |
| Ingin masuk dengan Google dan kode OTP | [Masuk dengan Google + kode OTP](#masuk-dengan-google--kode-otp) |
| Sudah selesai memasang dan menghubungkan | [Pemakaian pertama kali](#pemakaian-pertama-kali) |
| Ingin menjual barang hari ini | [Cara mencatat penjualan](#cara-mencatat-penjualan) |
| Ada pesan error | [Pemecahan masalah](#pemecahan-masalah-untuk-pemula) |

---

## Instalasi aplikasi Windows langkah demi langkah

### Yang harus disiapkan

1. PC atau laptop **Windows 10/11 64-bit**.
2. Internet yang stabil.
3. File resmi **`BUMDesBanyuBening-Setup-4.0.exe`**.
4. Alamat Supabase dan **anon public key**. Cara membuatnya ada di bagian
   [Menghubungkan Supabase](#menghubungkan-supabase).
5. **Microsoft Edge WebView2 Runtime**. Windows baru biasanya sudah memilikinya.

> Jangan meminta atau memakai **service-role key**, **database password**, atau **Google Client Secret**
> untuk mengisi aplikasi kasir. Aplikasi hanya membutuhkan alamat Supabase dan anon public key.

### Cara memeriksa Windows

1. Tekan tombol **Windows + R** bersama-sama.
2. Ketik `winver`, lalu tekan **Enter**. Jendela versi Windows akan muncul.
3. Buka **Settings → System → About → System type**.
4. Pastikan tertulis **64-bit operating system**.

Jika tertulis 32-bit, aplikasi ini tidak bisa dipasang pada PC tersebut. Gunakan PC 64-bit lain.

### Cara memasang dari file Setup.exe

1. Tutup semua pekerjaan dan simpan dokumen lain.
2. Klik dua kali **`BUMDesBanyuBening-Setup-4.0.exe`**.
3. Jika muncul SmartScreen:
   - klik **More info**;
   - periksa nama file dan pastikan sumbernya memang resmi;
   - klik **Run anyway** hanya jika Anda yakin filenya benar.
4. Jika muncul pertanyaan izin Windows, pilih **Yes**.
5. Klik **Next**.
6. Biarkan lokasi instalasi seperti yang disarankan. Umumnya:
   `%LOCALAPPDATA%\Programs\BUMDesBanyuBening`.
7. Centang **Buat ikon desktop** jika menginginkannya, lalu klik **Next**.
8. Klik **Install** dan tunggu sampai selesai.
9. Klik **Finish**. Aplikasi akan terbuka jika opsi menjalankannya masih dicentang.
10. Jika belum terbuka, klik menu **Start**, ketik **BUMDes Banyu Bening**, lalu klik namanya.

Installer memakai hak pengguna biasa (`PrivilegesRequired=lowest`). Jadi, pemasangan normalnya tidak
memerlukan akun Administrator.

### Jika aplikasi mengatakan WebView2 belum ada

1. Buka halaman resmi Microsoft: <https://developer.microsoft.com/microsoft-edge/webview2/>.
2. Unduh **Evergreen Standalone Installer** untuk Windows x64.
3. Jalankan installer WebView2.
4. Setelah selesai, buka kembali aplikasi BUMDes.

Jangan mengunduh WebView2 dari situs tidak dikenal.

### Mengisi alamat Supabase pada aplikasi terpasang

Aplikasi membaca file bernama **`.env.local`**. File ini seperti kartu alamat. Isinya memberi tahu
aplikasi harus berbicara dengan Supabase yang mana.

1. Buka folder instalasi. Jika tidak tahu tempatnya, klik kanan ikon aplikasi → **Open file location**.
2. Buka **Notepad**.
3. Ketik contoh berikut, lalu ganti dua nilai di sebelah kanan tanda `=`:

```dotenv
BUMDES_ENV=production
BUMDES_SUPABASE_URL=https://PROJECT-REF.supabase.co
BUMDES_SUPABASE_ANON_KEY=TEMPEL_ANON_PUBLIC_KEY_DI_SINI
BUMDES_LOG_LEVEL=INFO
BUMDES_GOOGLE_CLIENT_ID=
```

4. Pilih **File → Save As**.
5. Simpan di folder instalasi dengan nama persis **`.env.local`**.
6. Pada **Save as type**, pilih **All Files (*.*)** agar tidak menjadi `.env.local.txt`.
7. Tutup aplikasi sepenuhnya, lalu buka lagi.

Cara cepat membuat nama file yang benar melalui PowerShell:

```powershell
$folder = "$env:LOCALAPPDATA\Programs\BUMDesBanyuBening"
notepad "$folder\.env.local"
```

Jika Notepad bertanya apakah file baru akan dibuat, pilih **Yes**. Tempel isi di atas, simpan, lalu
jalankan ulang aplikasi.

**Arti setiap baris:**

| Baris | Arti sederhana |
|---|---|
| `BUMDES_ENV=production` | Ini pemakaian sungguhan, bukan percobaan developer. HTTPS wajib. |
| `BUMDES_SUPABASE_URL` | Alamat rumah data Supabase. |
| `BUMDES_SUPABASE_ANON_KEY` | Kunci pengunjung. Boleh berada di aplikasi, tetapi tetap dilindungi RLS. |
| `BUMDES_LOG_LEVEL=INFO` | Catatan aplikasi secukupnya. Gunakan `DEBUG` hanya saat mencari masalah. |
| `BUMDES_GOOGLE_CLIENT_ID` | Boleh kosong. Konfigurasi Google yang dipakai alur saat ini dilakukan di Supabase. |

> **Jangan isi `service_role` di sini.** Kunci itu seperti kunci induk dan dapat melewati RLS.
> **Jangan isi Google Client Secret di sini.** Secret cukup disimpan pada pengaturan provider Supabase.

### Memeriksa apakah alamat sudah terbaca

Untuk **source code/developer**, jalankan:

```powershell
python -m app.main --check
```

Hasil yang diharapkan memuat:

```json
{
  "configured": true,
  "environment": "production",
  "supabase_url": "https://PROJECT-REF.supabase.co"
}
```

`configured: true` hanya berarti alamat dan kunci sudah diisi. Itu **belum** membuktikan bahwa migrasi,
login, dan RLS sudah benar. Lanjutkan ke pengujian Supabase di bawah.

### Build `.exe` dan installer untuk developer

Lakukan bagian ini hanya jika file Setup.exe belum tersedia. Build harus dilakukan di **Windows 64-bit**.

1. Pasang **Python 3.11 atau lebih baru**. Saat instalasi, centang **Add python.exe to PATH**.
2. Pasang **Node.js LTS** dari <https://nodejs.org/>.
3. Pasang **Git** dari <https://git-scm.com/download/win>.
4. Pasang **Inno Setup 6** dari <https://jrsoftware.org/isinfo.php> jika ingin membuat Setup.exe.
5. Buka **PowerShell**, lalu jalankan satu per satu:

```powershell
git clone https://github.com/refunogit/BUMDes-BANYUBENING.git
cd BUMDes-BANYUBENING
py -3.11 -m venv .venv
Set-ExecutionPolicy -Scope Process Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
npm ci
notepad .env.local
```

6. Isi `.env.local` seperti contoh sebelumnya.
7. Uji tampilan dan konfigurasi:

```powershell
npm run build:css
python -m app.main --check
python -m app.main
```

8. Jika aplikasi development terbuka, tutup aplikasi lalu bangun installer:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/build_installer.ps1
```

Hasilnya:

- aplikasi portable satu folder: `dist\BUMDesBanyuBening\BUMDesBanyuBening.exe`;
- installer: `installer-output\BUMDesBanyuBening-Setup-4.0.exe`.

Jika skrip mengatakan `iscc` tidak ditemukan, berarti Inno Setup belum terpasang atau folder `iscc.exe`
belum masuk ke `PATH`. Folder `dist` tetap dapat dipakai, tetapi Setup.exe belum dibuat.

---

## Menghubungkan Supabase

Ada dua cara. **Untuk toko sehari-hari, gunakan Supabase Cloud.** Cara lokal hanya untuk belajar atau
development dan membutuhkan Docker.

### A. Supabase Cloud untuk pemakaian toko

#### 1. Membuat proyek

1. Buka <https://supabase.com/dashboard> dan buat akun/masuk.
2. Klik **New project**.
3. Pilih organisasi.
4. Beri nama, misalnya `bumdes-banyu-bening`.
5. Buat **database password** yang kuat. Simpan di tempat aman. Password ini untuk administrasi
   database, **bukan** untuk `.env.local` aplikasi kasir.
6. Pilih wilayah server yang paling dekat dan sesuai kebijakan BUMDes.
7. Klik **Create new project** dan tunggu sampai siap.

Alamat dashboard akan terlihat seperti:

```text
https://supabase.com/dashboard/project/abcdefghijklmnop
```

Bagian `abcdefghijklmnop` adalah **project ref**. Alamat API-nya menjadi:

```text
https://abcdefghijklmnop.supabase.co
```

#### 2. Memasang Supabase CLI dan masuk

Jalankan di PowerShell pada komputer developer:

```powershell
supabase --version
supabase login
```

Jika `supabase` belum dikenal, pasang CLI dengan salah satu cara resmi berikut:

- **Scoop:** ikuti petunjuk di <https://supabase.com/docs/guides/local-development/cli/getting-started>; atau
- **npm untuk proyek:** dari folder repositori, jalankan `npm install supabase --save-dev`, lalu gunakan
  `npx supabase` pada perintah berikutnya.

Browser akan terbuka untuk memberi izin CLI. Setelah berhasil, jangan bagikan token CLI kepada siapa pun.

#### 3. Menghubungkan folder proyek ke Supabase

Dari folder repositori yang berisi `supabase/migrations`, jalankan:

```powershell
supabase link --project-ref PROJECT-REF-ANDA
```

Jika diminta database password, masukkan password database yang dibuat pada langkah pertama.

Periksa lebih dahulu tanpa mengubah data:

```powershell
supabase db push --dry-run --linked
```

Baca daftar migrasi yang akan dijalankan. Jika sudah benar dan proyek masih kosong/baru, jalankan:

```powershell
supabase db push --linked
```

Perintah ini membuat tabel, fungsi RPC, policy RLS, dan data awal skema yang dibutuhkan aplikasi.
**Jangan menjalankan `supabase db reset --linked` pada database toko yang sudah berisi data.** Perintah
itu dapat menghapus seluruh isi database.

Periksa keadaan migrasi kapan saja dengan:

```powershell
supabase migration list --linked
```

#### 4. Mengambil URL dan anon public key

1. Buka dashboard proyek Supabase.
2. Masuk ke **Project Settings → API** (nama menu dapat berubah menjadi **API Keys**).
3. Salin **Project URL**.
4. Salin **anon public key**. Pada tampilan kunci baru, gunakan kunci publik yang memang disediakan
   untuk akses klien dan kompatibel dengan konfigurasi aplikasi ini.
5. Tempel ke `.env.local`:

```dotenv
BUMDES_ENV=production
BUMDES_SUPABASE_URL=https://PROJECT-REF-ANDA.supabase.co
BUMDES_SUPABASE_ANON_KEY=ANON_PUBLIC_KEY_ANDA
BUMDES_LOG_LEVEL=INFO
BUMDES_GOOGLE_CLIENT_ID=
```

**Jangan salin `service_role`.** Jika anon key terlihat di aplikasi, itu memang pola Supabase. Keamanan
datanya tetap bergantung pada **RLS** dan policy akun+perangkat.

#### 5. Mengatur Auth dan alamat kembali

1. Di Supabase, buka **Authentication → Sign In / Providers → Email**.
2. Aktifkan provider Email.
3. Untuk pemakaian nyata, aktifkan konfirmasi email sesuai kebijakan toko.
4. Buka **Authentication → URL Configuration**.
5. Atur **Site URL**. Untuk aplikasi desktop yang selalu kembali ke loopback lokal, dapat menggunakan
   alamat lokal yang valid, misalnya `http://127.0.0.1`.
6. Periksa **Redirect URLs** untuk callback loopback aplikasi. Supabase Auth saat ini menerima alamat
   IP loopback literal `127.0.0.1` dengan port berapa pun sesuai RFC 8252. Karena aplikasi memang
   memakai `127.0.0.1`, pada versi tersebut **tidak perlu menambahkan wildcard**.

   Jika versi/self-hosted Supabase Anda mewajibkan entri allowlist, gunakan pola berikut:

```text
http://127.0.0.1:*/callback**
```

   Dua bintang di belakang `callback` mencakup query `?state=...` yang memang dipakai aplikasi untuk
   membawa state OAuth kembali. Jangan menambahkan wildcard domain internet yang luas.

> Jangan mengganti `127.0.0.1` menjadi `localhost`, karena aturan loopback dan host yang dipakai
> aplikasi berbeda. Jika memakai port loopback tetap pada build khusus, daftarkan URL lengkap beserta
> pola query state-nya. Jangan mematikan pemeriksaan redirect.

Catatan untuk pengembang: GoTrue memakai parameter `state` tingkat atas untuk hubungan dengan provider.
Aplikasi karena itu menaruh state miliknya di dalam query `redirect_to`; GoTrue mengembalikannya bersama
`code`, lalu aplikasi membandingkan state secara aman. Jangan menghapus pemeriksaan ini.

#### 6. Menyalakan provider Google

Bagian ini membutuhkan Client ID dan Client Secret dari Google. Kerjakan dahulu langkah
[Menghubungkan Google Drive](#menghubungkan-google-drive), lalu kembali ke sini.

1. Buka **Authentication → Sign In / Providers → Google**.
2. Aktifkan **Google**.
3. Tempel **Client ID** dan **Client Secret** dari Google Cloud.
4. Salin **Callback URL** yang ditampilkan Supabase, biasanya:

```text
https://PROJECT-REF-ANDA.supabase.co/auth/v1/callback
```

5. Pastikan callback tersebut juga ada di **Google Cloud → OAuth Client → Authorized redirect URIs**.
6. Simpan perubahan di Supabase.
7. Pastikan email akun sudah **terverifikasi**. Supabase otomatis menautkan identitas Google dengan
   pengguna yang memiliki email terverifikasi sama. Dengan begitu, email yang dahulu mendaftar melalui
   email/password melanjutkan toko yang sama, bukan membuat toko kedua. Jangan menonaktifkan konfirmasi
   email sembarangan karena penautan otomatis bergantung pada email yang dapat dipercaya.

#### 7. Menyiapkan OTP MFA untuk Google dan perangkat baru

Bagian ini **wajib** jika tombol **Masuk dengan Google** dan OTP akan dipakai. Lakukan setelah provider
Google aktif dan sebelum aplikasi dipakai untuk transaksi nyata.

##### 7.1 Pahami alur servernya

```text
Aplikasi desktop
  │ 1. Masuk dengan Google (PKCE + state)
  ▼
Supabase Auth ── 2. identitas Google sah, tetapi perangkat masih PENDING
  │
  │ 3. panggil Edge Function "mfa-otp" dengan JWT + device_id
  ▼
Edge Function mfa-otp
  ├─ membuat 6 angka acak
  ├─ membuat HMAC-SHA-256 hash (kode asli tidak disimpan)
  ├─ menyimpan hash + kedaluwarsa di auth_otp_challenges
  └─ mengirim kode melalui email atau WhatsApp
  │
  │ 4. pengguna memasukkan kode
  ▼
Edge Function + Postgres memeriksa hash secara atomik
  │
  └─ benar → mfa_verified_at + trusted_at + mfa_session_id terisi → RLS membuka data toko
```

Yang menjadi penjaga adalah **RLS dan fungsi database**, bukan hanya tampilan aplikasi. Selama perangkat
belum trusted, kueri transaksi/kasir ditolak walaupun seseorang membawa JWT yang sah.

`mfa_session_id` adalah pengikat antara perangkat dan **sesi login Supabase yang sedang dipakai**. Sesi
pending tidak dapat meminjam `device_id` perangkat trusted hanya dengan mengubah header permintaan.
Setiap sesi baru harus menyelesaikan OTP; sesi yang sama tetap dapat dilanjutkan tanpa OTP harian.

##### 7.2 Terapkan database dan Edge Function

> **Jangan menjalankan `supabase db reset --linked` pada database yang sudah berisi data toko.**

Dari folder repositori, dengan Supabase CLI yang sudah login dan terhubung ke proyek:

```powershell
# 1. Terapkan tabel auth_otp_challenges, fungsi verifikasi, dan RLS terbaru.
supabase db push --linked

# 2. Pasang Edge Function. JWT diverifikasi (lihat supabase/config.toml).
supabase functions deploy mfa-otp --project-ref PROJECT-REF-ANDA
```

Untuk proyek yang memakai perintah `--project-ref`, samakan semua perintah berikut dengan proyek yang
sama. Jangan memasang fungsi ini ke proyek latihan lalu mengira proyek produksi sudah terlindungi.

##### 7.3 Buat rahasia OTP

Semua nilai di bawah adalah **secret server**. Jangan menaruhnya di `.env.local` aplikasi, source code,
Git, screenshot, atau chat. Aplikasi desktop hanya mendapat URL Supabase dan anon public key.

Buat `OTP_PEPPER` minimal 32 karakter. Cara mudah di PowerShell dari folder yang memiliki Python:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Simpan hasil acak tersebut pada pengelola rahasia. Jika pepper diganti, OTP lama menjadi tidak dapat
diverifikasi; pengguna perlu meminta kode baru.

Variabel yang selalu dipakai fungsi:

| Nama | Wajib | Fungsi |
|---|---|---|
| `OTP_PEPPER` | Ya | Rahasia HMAC untuk mengacak kode sebelum disimpan. |
| `OTP_EMAIL_PROVIDER` | Untuk email | `resend` atau `brevo`. |
| `OTP_EMAIL_FROM` | Untuk email | Alamat pengirim yang sudah diverifikasi penyedia. |
| `OTP_EMAIL_FROM_NAME` | Tidak | Nama pengirim; contoh `BUMDes Banyu Bening`. |
| `OTP_WHATSAPP_PROVIDER` | Untuk WhatsApp | `fonnte`, `wablas`, atau `cloud`. |
| `OTP_WHATSAPP_TO` | Untuk WhatsApp | Nomor WhatsApp resmi toko. Boleh ditulis `0812...`; fungsi mengubahnya ke `+62...`. |
| `OTP_WHATSAPP_ALLOWED_NUMBERS` | Tidak | Pilihan tambahan berisi nomor resmi, dipisah koma. Jika hanya daftar ini yang diisi, nomor pertama menjadi tujuan saat kolom nomor dikosongkan. |

`OTP_WHATSAPP_TO` adalah pengaman penting. Jangan mengizinkan sesi pending mengetik nomor tujuan bebas,
karena orang yang mengambil alih sesi dapat mengirim OTP ke nomornya sendiri. Aplikasi hanya menerima
nomor yang sama dengan `OTP_WHATSAPP_TO` atau yang tercantum di `OTP_WHATSAPP_ALLOWED_NUMBERS`.
Jika kolom nomor pada layar dikosongkan, server memakai `OTP_WHATSAPP_TO`. Jika hanya
`OTP_WHATSAPP_ALLOWED_NUMBERS` yang diisi, server memakai nomor pertama pada daftar itu.

Isi secret berikut **hanya untuk penyedia yang dipilih**:

| Penyedia | Secret tambahan |
|---|---|
| Resend | `RESEND_API_KEY` |
| Brevo | `BREVO_API_KEY` |
| Fonnte | `FONNTE_TOKEN` |
| Wablas | `WABLAS_TOKEN` dan `WABLAS_URL` |
| WhatsApp Cloud API | `WHATSAPP_CLOUD_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, dan `WHATSAPP_CLOUD_API_VERSION`; `WHATSAPP_CLOUD_TEMPLATE_NAME` dan `WHATSAPP_CLOUD_TEMPLATE_LANGUAGE` untuk template |

`SUPABASE_URL`, `SUPABASE_ANON_KEY`, dan `SUPABASE_SERVICE_ROLE_KEY` disediakan lingkungan Supabase
Edge Functions. **Service-role key hanya boleh berada di server**, karena melewatinya dari aplikasi akan
merusak seluruh perlindungan RLS.

##### 7.4 Pilih penyedia: biaya dan kemudahan

Harga dan kuota berubah. Tabel ini adalah panduan memilih, **bukan janji harga**. Selalu periksa halaman
harga resmi sebelum go-live.

| Jalur/penyedia | Kemudahan | Gambaran biaya/kuota | Kapan dipilih |
|---|---|---|---|
| **Email — Resend** | API sederhana; cocok untuk mulai cepat. | Umumnya tersedia tingkatan gratis, lalu mengikuti paket/pemakaian. | Pilihan awal yang praktis untuk email OTP. |
| **Email — Brevo** | API email transaksional dan dashboard pengiriman tersedia. | Umumnya ada kuota gratis dengan batas harian/bulanan; cek ketentuan terbaru. | Jika sudah memakai Brevo atau membutuhkan dashboard email. |
| **WhatsApp — Fonnte** | Gateway pihak ketiga yang umumnya mudah dihubungkan. | Mengikuti paket/layanan; cek masa aktif dan batas perangkat. | Jika mengutamakan kemudahan dan sudah memahami ketentuan gateway. |
| **WhatsApp — Wablas** | Gateway pihak ketiga dengan URL dan token per akun. | Mengikuti paket/layanan; cek biaya dan dukungan. | Jika infrastruktur WhatsApp toko sudah memakai Wablas. |
| **WhatsApp — WhatsApp Cloud API** | Resmi dari Meta; paling sesuai untuk penggunaan bisnis yang tertata. | Mengikuti harga/template Meta dan negara tujuan; memerlukan penyiapan bisnis. | Jika mengutamakan jalur resmi dan siap mengurus template. |

Tautan resmi untuk memeriksa fitur dan biaya:

- Resend: <https://resend.com/pricing>
- Brevo: <https://www.brevo.com/pricing/>
- Fonnte: <https://fonnte.com/>
- Wablas: <https://wablas.com/>
- WhatsApp Cloud API: <https://developers.facebook.com/docs/whatsapp/>

**Rekomendasi sederhana:** mulai dengan email melalui Resend atau Brevo. Tambahkan WhatsApp hanya jika
petugas memang lebih mudah menerima OTP melalui WhatsApp. Jangan mengaktifkan dua jalur sekaligus tanpa
menguji pengiriman dan biayanya.

**Catatan kekuatan faktor:**

- Jika OTP dikirim ke Gmail yang sama dengan akun Google, faktor kedua terutama membuktikan akses ke
  kotak masuk yang sama pada saat itu. Ini tetap menahan token/perangkat yang belum verified, tetapi
  bukan saluran yang sepenuhnya terpisah dari Google.
- WhatsApp dapat menjadi saluran yang lebih terpisah **asalkan nomor tujuan memang dikuasai pemilik/toko**.
  Tetapkan nomor resmi dalam prosedur toko dan jangan memakai nomor pinjaman saat verifikasi.
- Untuk gateway WhatsApp pihak ketiga, periksa apakah layanan tersebut resmi/partner, bagaimana nomor
  terhubung, dan risiko pembatasan nomor. Jangan memakai nomor pribadi penting tanpa memahami risikonya.

##### 7.5 Contoh memasang Email OTP

Pilih **salah satu** penyedia. Verifikasi alamat/domain pengirim di dashboard penyedia terlebih dahulu.

**Resend:**

```powershell
supabase secrets set --project-ref PROJECT-REF-ANDA `
  OTP_PEPPER="HASIL_ACAK_MINIMAL_32_KARAKTER" `
  OTP_EMAIL_PROVIDER="resend" `
  OTP_EMAIL_FROM="otp@domain-anda.example" `
  OTP_EMAIL_FROM_NAME="BUMDes Banyu Bening" `
  RESEND_API_KEY="API_KEY_RESEND"
```

**Brevo:**

```powershell
supabase secrets set --project-ref PROJECT-REF-ANDA `
  OTP_PEPPER="HASIL_ACAK_MINIMAL_32_KARAKTER" `
  OTP_EMAIL_PROVIDER="brevo" `
  OTP_EMAIL_FROM="otp@domain-anda.example" `
  OTP_EMAIL_FROM_NAME="BUMDes Banyu Bening" `
  BREVO_API_KEY="API_KEY_BREVO"
```

Ganti seluruh contoh, termasuk `domain-anda.example`. Jangan menyalin tanda backtick (`` ` ``) bila
perintah dijalankan satu per satu; tanda itu hanya penyambung baris PowerShell.

##### 7.6 Contoh memasang WhatsApp OTP

Nomor boleh ditulis `081234567890`; fungsi mengubahnya ke format internasional `+6281234567890`.
Ganti contoh nomor dengan nomor resmi toko. Jika petugas memakai nomor cadangan, tambahkan:

```powershell
supabase secrets set --project-ref PROJECT-REF-ANDA `
  OTP_WHATSAPP_ALLOWED_NUMBERS="+628111111111,+628222222222"
```

Perintah di atas adalah tambahan; secret provider dan `OTP_WHATSAPP_TO` yang sudah dipasang tetap harus
ada. Jangan menaruh nomor nasabah sebagai tujuan OTP.

**Fonnte:**

```powershell
supabase secrets set --project-ref PROJECT-REF-ANDA `
  OTP_PEPPER="HASIL_ACAK_MINIMAL_32_KARAKTER" `
  OTP_WHATSAPP_PROVIDER="fonnte" `
  OTP_WHATSAPP_TO="081234567890" `
  FONNTE_TOKEN="TOKEN_FONNTE"
```

**Wablas:**

```powershell
supabase secrets set --project-ref PROJECT-REF-ANDA `
  OTP_PEPPER="HASIL_ACAK_MINIMAL_32_KARAKTER" `
  OTP_WHATSAPP_PROVIDER="wablas" `
  OTP_WHATSAPP_TO="081234567890" `
  WABLAS_TOKEN="TOKEN_WABLAS" `
  WABLAS_URL="https://ALAMAT-SERVER-WABLAS-ANDA"
```

**WhatsApp Cloud API:**

```powershell
supabase secrets set --project-ref PROJECT-REF-ANDA `
  OTP_PEPPER="HASIL_ACAK_MINIMAL_32_KARAKTER" `
  OTP_WHATSAPP_PROVIDER="cloud" `
  OTP_WHATSAPP_TO="081234567890" `
  WHATSAPP_CLOUD_TOKEN="TOKEN_META" `
  WHATSAPP_PHONE_NUMBER_ID="PHONE_NUMBER_ID" `
  WHATSAPP_CLOUD_API_VERSION="VERSI_GRAPH_API_YANG_MASIH_DIDUKUNG" `
  WHATSAPP_CLOUD_TEMPLATE_NAME="nama_template_otp" `
  WHATSAPP_CLOUD_TEMPLATE_LANGUAGE="id"
```

Template Meta harus disetujui dan memiliki satu parameter isi untuk kode. Jika
`WHATSAPP_CLOUD_TEMPLATE_NAME` tidak diisi, fungsi memakai pesan teks biasa. Pesan teks bebas dapat
gagal di luar jendela layanan WhatsApp; karena itu **template autentikasi yang disetujui lebih disarankan
untuk produksi**. Isi `WHATSAPP_CLOUD_API_VERSION` dengan versi Graph API yang masih didukung Meta,
misalnya format `v23.0` sesuai yang tersedia di dashboard Meta. Fungsi sengaja tidak memakai versi lama
sebagai default agar konfigurasi kedaluwarsa terlihat dan dapat diperbaiki.

Jika email dan WhatsApp akan tersedia bersamaan, masukkan variabel email dan WhatsApp dalam satu
perintah `supabase secrets set`, atau jalankan beberapa perintah tanpa menghilangkan variabel sebelumnya.

##### 7.7 Memeriksa nama secret dan mencoba OTP

```powershell
supabase secrets list --project-ref PROJECT-REF-ANDA
```

Daftar hanya menampilkan nama, bukan nilai. Periksa bahwa `OTP_PEPPER` dan variabel penyedia yang dipilih
sudah ada. Kemudian:

1. Tutup dan buka kembali aplikasi.
2. Klik **Masuk dengan Google** dengan akun pengujian.
3. Pilih email atau WhatsApp.
4. Pastikan tujuan tampil tersamar.
5. Pastikan kode datang, hitung mundur 05:00 berjalan, dan tombol kirim ulang menunggu 60 detik.
6. Masukkan kode salah tiga kali pada percobaan terpisah dan pastikan kode dibatalkan.
7. Minta kode baru, masukkan kode yang benar, dan pastikan Dashboard terbuka.
8. Tutup aplikasi lalu buka lagi: perangkat trusted tidak boleh diminta OTP setiap hari.
9. Uji **Logout**, lalu masuk lagi: OTP harus diminta.
10. Uji pencabutan perangkat dan pastikan aksesnya terputus.
11. Untuk pengujian teknis, gunakan JWT sesi pending bersama `device_id` perangkat trusted. Permintaan
    data kasir harus tetap menghasilkan nol baris karena `mfa_session_id` tidak cocok. Jangan hanya
    mengandalkan layar yang tertutup.

Jika pengiriman gagal, lihat **Supabase → Edge Functions → mfa-otp → Logs**. Log tidak boleh memuat kode
OTP atau isi secret. Pesan kegagalan untuk pengguna cukup berupa “kode belum dapat dikirim”; detail
provider disimpan di log server yang aksesnya dibatasi.

##### 7.8 Pengembangan lokal

Untuk Supabase lokal:

```powershell
supabase start
supabase db reset
supabase functions serve mfa-otp --env-file .env.functions.local
```

Isi `.env.functions.local` dengan `OTP_PEPPER` dan variabel provider. Simpan file itu hanya di komputer
pengembang, jangan commit, dan jangan gunakan data/nomor nasabah untuk pengujian. Google lokal tetap
menggunakan Client ID/Secret dan callback `http://127.0.0.1:54321/auth/v1/callback` seperti langkah
sebelumnya. Gunakan akun dan nomor pengujian yang memang milik tim.

---

#### 8. Memeriksa koneksi

1. Pastikan semua file migrasi sudah diterapkan.
2. Tutup dan buka kembali aplikasi.
3. Pilih **Daftar/Sign Up** jika ini toko baru, atau **Masuk/Sign In** jika akun sudah ada.
4. Gunakan email dan password. Password minimal 10 karakter, memiliki satu huruf besar dan satu angka.
5. Jika diminta verifikasi, buka email, klik tautannya, lalu kembali ke aplikasi.
6. Setelah masuk, selesaikan OTP pada perangkat baru. Setelah verifikasi, aplikasi harus dapat
   membuat/memanggil data toko dan mendaftarkan perangkat sebagai trusted.

Pemeriksaan teknis tambahan untuk developer:

```powershell
npm run test:db
python -m app.main --check
```

`test:db` menguji salinan skema secara lokal/otomatis; ia tidak menggantikan UAT pada proyek Supabase
Cloud yang sebenarnya.

### B. Supabase lokal untuk belajar/development

1. Pasang **Docker Desktop** dan pastikan Docker sedang berjalan.
2. Pasang Supabase CLI.
3. Dari folder repositori, jalankan:

```powershell
supabase start
supabase db reset
supabase status
```

4. Salin **API URL** dan **anon key** yang ditampilkan `supabase status`.
5. Isi `.env.local`:

```dotenv
BUMDES_ENV=development
BUMDES_SUPABASE_URL=http://127.0.0.1:54321
BUMDES_SUPABASE_ANON_KEY=ANON_KEY_DARI_SUPABASE_STATUS
BUMDES_LOG_LEVEL=DEBUG
BUMDES_GOOGLE_CLIENT_ID=
```

6. Untuk Google lokal, tambahkan konfigurasi provider pada `supabase/config.toml`:

```toml
[auth.external.google]
enabled = true
client_id = "CLIENT_ID_GOOGLE_ANDA"
secret = "env(SUPABASE_AUTH_EXTERNAL_GOOGLE_CLIENT_SECRET)"
```

7. Isi secret melalui environment PowerShell, **jangan tulis langsung ke Git**:

```powershell
$env:SUPABASE_AUTH_EXTERNAL_GOOGLE_CLIENT_SECRET = "CLIENT_SECRET_ANDA"
supabase stop
supabase start
```

8. Callback Google lokal yang harus didaftarkan di Google Cloud adalah:

```text
http://127.0.0.1:54321/auth/v1/callback
```

9. Tambahkan `http://127.0.0.1:*/callback` pada `additional_redirect_urls` di bagian `[auth]`
   `supabase/config.toml`, lalu restart Supabase lokal.

### Jika ingin mengganti Supabase

1. Logout dari aplikasi.
2. Tutup aplikasi.
3. Cadangkan `.env.local` lama.
4. Ganti URL dan anon key.
5. Jalankan `python -m app.main --check` untuk build developer.
6. Buka aplikasi dan login dengan akun pada proyek baru.

Jangan menyalin data lama dengan sembarang `INSERT`. Struktur, RLS, dan migration history harus tetap
selaras. Gunakan prosedur backup/restore Supabase atau minta pendamping teknis.

---

## Menghubungkan Google Drive

### Pahami dahulu

- **Supabase** menyimpan data yang sering dibaca dan diubah.
- **Drive** menyimpan file/dokumen.
- Aplikasi hanya meminta scope **`drive.file`**. Artinya, aplikasi bekerja dengan file yang dibuat atau
  dibuka melalui aplikasi, bukan seluruh isi Drive Anda.
- Login Google dan izin Drive dapat memakai satu persetujuan. Jika Anda mendaftar dengan email/password,
  gunakan menu **Hubungkan Drive** bila tersedia pada build produksi Anda.
- Drive harus terhubung sebelum mengandalkan unggah laporan, bukti, atau arsip. Jika status masih
  **Belum terhubung**, jangan menganggap dokumen sudah aman di Drive.

### 1. Membuat proyek Google Cloud

1. Buka <https://console.cloud.google.com/>.
2. Login dengan akun Google yang memang disetujui BUMDes untuk memiliki arsip.
3. Klik pemilih proyek di bagian atas → **New Project**.
4. Beri nama, misalnya `BUMDes Banyu Bening`.
5. Klik **Create**, lalu pastikan proyek tersebut sedang dipilih.

Gunakan akun organisasi atau akun bersama yang pengelolaannya jelas. Jangan hanya memakai akun pribadi
pegawai tanpa kesepakatan penguasaan data.

### 2. Menyalakan Google Drive API

1. Buka **APIs & Services → Library**.
2. Cari **Google Drive API**.
3. Klik **Enable**.

### 3. Mengatur layar persetujuan

1. Buka **Google Auth Platform / APIs & Services → OAuth consent screen**.
2. Pilih jenis pengguna:
   - **External** untuk akun Google biasa; atau
   - **Internal** hanya jika memakai Google Workspace organisasi dan tersedia.
3. Isi nama aplikasi, email dukungan, dan email kontak developer.
4. Tambahkan scopes berikut bila diminta:

```text
openid
https://www.googleapis.com/auth/userinfo.email
https://www.googleapis.com/auth/userinfo.profile
https://www.googleapis.com/auth/drive.file
```

5. Jika aplikasi masih berstatus **Testing**, tambahkan akun Google penguji ke **Test users**.
6. Simpan.

Untuk pemakaian rutin jangka panjang, tinjau status publikasi dan verifikasi yang diminta Google.
Pada aplikasi External yang masih Testing, masa berlaku otorisasi/refresh token dapat dibatasi Google.

### 4. Membuat OAuth Client ID

1. Buka **Google Auth Platform → Clients** atau **APIs & Services → Credentials**.
2. Klik **Create Client** / **Create Credentials → OAuth client ID**.
3. Pilih tipe **Web application**. Ini diperlukan karena alur identitas lewat callback Supabase.
4. Beri nama, misalnya `Supabase BUMDes`.
5. Pada **Authorized redirect URIs**, tambahkan callback Supabase:

```text
https://PROJECT-REF-ANDA.supabase.co/auth/v1/callback
```

Untuk Supabase lokal, tambahkan juga:

```text
http://127.0.0.1:54321/auth/v1/callback
```

6. Klik **Create**.
7. Salin Client ID dan Client Secret.
8. Masukkan keduanya ke **Supabase → Authentication → Sign In / Providers → Google**, lalu simpan.

**Jangan** menaruh Client Secret di `.env.local`, README, screenshot, atau mengirimnya melalui chat.

### 5. Memberi izin dari aplikasi

1. Pastikan konfigurasi provider Google di Supabase sudah hijau/aktif.
2. Buka aplikasi BUMDes saat internet hidup.
3. Klik **Masuk dengan Google**, atau buka **Drive & Rotasi → Hubungkan Drive** untuk akun email/password
   pada build yang menyediakan tombol tersebut.
4. Browser akan terbuka. Pilih akun Google.
5. Periksa izin yang diminta. Pastikan hanya terkait identitas dan file Drive yang dibuat/dibuka aplikasi.
6. Klik **Allow/Izinkan**.
7. Browser menampilkan bahwa otorisasi diterima. Kembali ke aplikasi.
8. Buka **Drive & Rotasi** dan periksa statusnya.
9. Lakukan uji dokumen nyata, misalnya membuat laporan/nota lalu mengunggahnya. Buka Drive dan pastikan
   file muncul pada lokasi yang dibuat aplikasi.
10. Jangan ubah atau hapus file arsip aplikasi secara sembarangan, terutama saat rotasi/kompaksi.

Jika browser berhasil tetapi status aplikasi tetap terputus, ikuti
[Pemecahan masalah Google/Drive](#google-dan-drive).

### Cara memutuskan atau mengganti akun Drive

1. Logout dari aplikasi.
2. Buka <https://myaccount.google.com/permissions>.
3. Cari aplikasi **BUMDes Banyu Bening**.
4. Pilih **Delete all connections/Hapus akses** jika memang ingin mencabut izin.
5. Buka aplikasi, login kembali, lalu hubungkan Drive dengan akun yang benar.

Mencabut akses tidak menghapus data Supabase. File yang sudah dibuat di Drive juga tidak otomatis hilang.
Hati-hati: aplikasi tidak dapat mengunggah atau memverifikasi arsip sampai izin diberikan lagi.

---

## Masuk dengan Google + kode OTP

Bagian ini menjelaskan cara masuk dengan bahasa paling sederhana. **Satu tombol yang sama** dipakai untuk
**Daftar (Sign Up)** dan **Masuk (Sign In)**. Tidak ada tombol “Daftar dengan Google” yang berbeda.

### Bayangkan dua pintu

- **Pintu pertama: Google.** Google memeriksa bahwa email itu memang milik Anda.
- **Pintu kedua: OTP.** Aplikasi mengirim enam angka ke email atau WhatsApp Anda. Angka itu menjadi
  bukti kedua sebelum data kasir dibuka.

Walaupun Google sudah berhasil, aplikasi **belum boleh membuka data kasir**. Statusnya masih
**Pending Verification** atau **Menunggu Verifikasi**. Ini disengaja. Token yang berhasil dicuri saja
tidak cukup untuk membaca atau mengubah transaksi.

### Cara masuk langkah demi langkah

1. Buka aplikasi **BUMDes Banyu Bening**.
2. Klik **Masuk dengan Google**.
3. Browser akan terbuka. Pilih akun Google yang digunakan toko.
4. Jika email itu **belum pernah terdaftar**, aplikasi otomatis membuat profil toko dan satu akun
   **Kasir**. Ini adalah proses Sign Up.
5. Jika email itu **sudah terdaftar**, aplikasi melanjutkan akun dan toko yang sama. Ini adalah proses
   Sign In. Supabase menautkan identitas Google ke pengguna dengan email terverifikasi yang sama. Tidak
   akan dibuat toko atau akun Kasir kedua.
6. Kembali ke aplikasi. Layar **Masukkan Kode OTP** akan tampil. Pilih jalur:
   - **Kirim ke Gmail/email**, atau
   - **Kirim ke WhatsApp**. Nomor tujuan sudah ditentukan server. Kosongkan kolom nomor untuk memakai
     nomor resmi utama, atau isi nomor resmi/cadangan yang memang didaftarkan pengelola.
7. Klik **Kirim Kode OTP**.
8. Tujuan akan ditampilkan dalam bentuk **tersamar**. Contohnya `ka***@gmail.com` atau
   `+62******01`. Angka lengkap tidak perlu ditampilkan lagi di layar.
9. Buka email atau WhatsApp. Cari pesan dari BUMDes Banyu Bening.
10. Ketik **6 angka** pada kolom OTP, lalu klik **Verifikasi & Buka Kasir**.
11. Jika benar, perangkat menjadi **terverifikasi dan dipercaya**. Barulah aplikasi kasir terbuka.

> Jangan berikan kode OTP kepada siapa pun. Petugas BUMDes, Supabase, Google, maupun penyedia WhatsApp
> tidak memerlukan kode Anda untuk memberi bantuan.

### Arti hitung mundur di layar OTP

| Tampilan/aturan | Artinya |
|---|---|
| **Kode berlaku 05:00** | Kode hanya berlaku **5 menit** (300 detik). Setelah nol, minta kode baru. |
| **Kirim ulang (60)** | Tunggu 60 detik sebelum meminta kode baru. Ini mencegah tombol diklik terus-menerus. |
| Salah tiga kali | Kode aktif langsung dibatalkan. Minta kode baru setelah jeda. |
| Kode hanya sekali pakai | Setelah berhasil, kode yang sama tidak dapat dipakai lagi. |
| Kode baru menggantikan kode lama | Jangan memakai kode dari pesan yang lebih lama. |
| Tujuan tersamar | Anda dapat mengenali tujuan tanpa membuka seluruh email/nomor di layar. |

Kode tidak disimpan sebagai enam angka biasa. Server hanya menyimpan **HMAC-SHA-256 hash** dengan
rahasia `OTP_PEPPER`. Jika tabel OTP terbaca, angka aslinya tetap tidak langsung terlihat.

### Kapan perlu OTP lagi?

Perangkat yang sudah dipercaya **tidak perlu OTP setiap hari**. OTP diminta lagi hanya ketika:

1. perangkat itu **pertama kali** digunakan untuk masuk;
2. pengguna memilih **Logout** secara manual;
3. perangkat dicabut melalui **Kelola Perangkat**;
4. server menyatakan sesi/perangkat sudah tidak aktif atau perlu verifikasi ulang.

Menutup aplikasi, mati listrik, atau membuka aplikasi keesokan pagi **tidak otomatis meminta OTP**
selama sesi dan perangkat masih sah serta dipercaya. Jika sesi tidak dapat dipercaya, aplikasi tetap
meminta OTP walaupun perangkat sama.

### Jika muncul “Slot Perangkat Penuh”

Batasnya adalah **tiga perangkat aktif**. Perangkat keempat tidak boleh membuka data kasir.

1. Pada layar **Slot Perangkat Penuh**, klik **Kelola Perangkat**.
2. Lihat tiga perangkat beserta nama komputer dan waktu aktif terakhir.
3. Pastikan perangkat yang akan dicabut memang sudah tidak dipakai.
4. Klik **Cabut** pada perangkat lama dan konfirmasi.
5. Tutup daftar, lalu klik **Coba Lagi**.
6. Kirim dan masukkan OTP pada perangkat baru.

Jangan mencabut perangkat orang lain yang sedang bertransaksi. Pencabutan membuat sesi perangkat itu
kehilangan akses. Data tokonya tetap ada.

### Jika salah memilih akun: klik “Ganti Akun”

Klik **Ganti Akun** pada layar OTP. Aplikasi akan membuang sesi yang masih Pending Verification, tidak
membuka data kasir, lalu kembali ke halaman masuk. Setelah itu pilih akun Google yang benar. Untuk
keamanan, login berikutnya tetap memerlukan OTP.

### Pilihan email atau WhatsApp untuk petugas

| Pilihan | Kelebihan | Hal yang perlu diperhatikan |
|---|---|---|
| **Email OTP** | Biasanya paling sederhana dan murah; alamat mengikuti email akun Google/Supabase. | Periksa Spam; pengirim dan domain harus sudah diverifikasi; kuota penyedia perlu dipantau. |
| **WhatsApp OTP** | Mudah dibaca dari ponsel; cocok jika petugas lebih aktif memakai WhatsApp. | Memerlukan nomor yang valid, penyedia, kuota/biaya, dan kadang template persetujuan. |

Perbandingan penyedia secara lengkap, termasuk biaya dan cara memasangnya, ada di bagian
[Menyiapkan penyedia OTP](#7-menyiapkan-otp-mfa-untuk-google-dan-perangkat-baru).

---

## Pemakaian pertama kali

Lakukan langkah ini sebelum transaksi nyata.

1. **Buka aplikasi.** Pastikan tulisan **Online** terlihat.
2. Klik **Masuk dengan Google** jika itu cara yang dipilih toko. Email baru otomatis membuat profil;
   email lama melanjutkan profil. Jika toko memakai email/password, gunakan form yang tersedia.
3. Selesaikan **verifikasi OTP** pada perangkat baru. Setelah itu perangkat dipercaya dan tidak perlu OTP
   setiap hari. Simpan email, password (jika ada), dan nomor tujuan OTP di tempat aman. Satu toko hanya
   memiliki satu akun dengan peran **Kasir**.
4. Isi **profil toko**: nama, alamat, telepon, dan informasi lain yang diminta.
5. **Pasang logo** pada **Pengaturan → Profil & Logo**. Logo menjadi aset tetap dan tidak ikut terhapus
   saat rotasi. Jika tidak punya logo, gunakan `assets/logo/bumdes-logo-512.png`.
6. Periksa **COA/Bagan Akun**. Jangan membuat akun ganda dengan nama dan fungsi yang sama.
7. Masukkan **saldo awal**. Total debit dan kredit harus sama. Jika belum paham, minta pendamping
   akuntansi; jangan menebak angka.
8. Masukkan **produk dan jasa**:
   - nama barang;
   - kode/barcode;
   - satuan;
   - harga beli dan harga jual;
   - stok awal;
   - stok minimum.

   Jasa tidak mengurangi stok. Contoh: jasa fotokopi atau jasa servis.
9. Atur **QRIS statis** jika dipakai. QRIS hanya ditampilkan dan penerimaannya dikonfirmasi manual;
   tidak ada tambahan biaya MDR kepada pelanggan.
10. Atur dua printer:
    - thermal 58 mm untuk struk, 32 kolom;
    - printer F4/folio untuk laporan, invoice, dan slip.
11. Klik **Tes Printer**. Jika hasil tes jelek, perbaiki dahulu sebelum berjualan.
12. Hubungkan **Google Drive** dan lakukan satu unggah percobaan.
13. Jika menggunakan **Mode Latihan**, gunakan untuk mencoba. Sebelum go-live, jalankan
    **Bersihkan Data Latihan** dan pastikan data latihan benar-benar hilang dari server.
14. Catat tanggal mulai pembukuan. Mulai sekarang, transaksi nyata hanya melalui aplikasi.

### Arti empat kartu di Dashboard

| Kartu | Arti sederhana |
|---|---|
| **Pendapatan Lancar** | Uang yang sudah benar-benar diterima pada periode itu. |
| **Pendapatan dengan Hutang** | Penjualan yang sudah terjadi, tetapi uangnya belum semua diterima. |
| **Total Pendapatan Tercatat** | Lancar + Hutang. |
| **Kas Laci** | Uang tunai yang seharusnya ada di laci. |

**Contoh:** barang seharga Rp50.000. Pembeli membayar Rp20.000 dan berjanji membayar sisanya.

- Lancar = Rp20.000.
- Hutang = Rp30.000.
- Total Tercatat = Rp50.000.

Besok pembeli membayar Rp10.000:

- Lancar menjadi Rp30.000.
- Hutang menjadi Rp20.000.
- Total tetap Rp50.000. Membayar utang **tidak dihitung sebagai penjualan baru**.

---

## Cara menggunakan aplikasi

### Menjalankan aplikasi setiap pagi

1. Nyalakan PC dan internet.
2. Buka **BUMDes Banyu Bening**.
3. Tunggu sampai status menunjukkan **Online**.
4. Jika sesi masih ada dan perangkat dipercaya, aplikasi dapat melanjutkan sesi tanpa OTP. Jika diminta
   login, masuk seperti biasa dan selesaikan OTP bila diminta. OTP tetap wajib setelah logout manual atau
   pencabutan perangkat.
5. Buka **Dashboard** untuk melihat ringkasan.
6. Siapkan uang kembalian di laci. Catat saldo awal kas bila diminta prosedur toko.

### Membuat produk atau jasa

1. Klik **Katalog & Stok**.
2. Klik **Tambah Produk/Jasa**.
3. Pilih jenisnya:
   - **Barang:** stok berkurang ketika dijual.
   - **Jasa:** stok tidak berkurang.
4. Isi nama, kode/barcode, satuan, harga beli, dan harga jual.
5. Isi stok awal hanya jika memang ada barang di rak.
6. Klik **Simpan**.
7. Cari produk tersebut untuk memastikan sudah muncul.

Jangan menghapus produk yang sudah memiliki transaksi jika hanya ingin merapikan tampilan. Gunakan
nonaktif/soft-delete sesuai menu agar riwayat lama tetap utuh.

### Menambah stok (restok)

1. Buka **Katalog & Stok → Restok**.
2. Pilih barang.
3. Masukkan jumlah dan harga beli baru.
4. Pilih sumber uang: **Kas**, **Bank**, atau **GoPay**.
5. Unggah foto/nota jika diminta.
6. Periksa perkiraan HPP moving average.
7. Klik **Simpan**.

Contoh sederhana moving average: stok lama 2 buah seharga Rp10.000. Beli lagi 2 buah seharga Rp14.000.
Rata-rata biaya menjadi `(2×10.000 + 2×14.000) ÷ 4 = Rp12.000` per buah.

### Cara mencatat penjualan

1. Klik **POS Kasir** atau **Transaksi Baru**.
2. Cari barang dengan mengetik nama, memindai barcode, atau mengeklik gambarnya.
3. Masukkan jumlah. Periksa satuan dan harga.
4. Jika ada diskon:
   - pilih diskon per barang atau per transaksi;
   - pilih nominal atau persen;
   - masukkan nilainya.

   Diskon mengurangi omzet neto dan tercatat untuk audit. Tidak ada diskon otomatis.
5. Periksa total.
6. Klik **BAYAR F2** atau tombol bayar yang tersedia.
7. Pilih cara bayar:
   - **Tunai:** masukkan uang pembeli. Aplikasi menghitung kembalian.
   - **QRIS:** tunjukkan QR, tunggu bukti pembayaran, lalu konfirmasi manual.
   - **Bon/Sebagian:** isi nama pelanggan, jatuh tempo, dan uang muka.
8. Klik **Simpan & Cetak**.
9. Berikan struk kepada pembeli. Struk ulang diberi tanda **DUPLIKAT**.

**Contoh tunai:** total Rp67.000, uang pembeli Rp100.000. Kembalian yang benar adalah **Rp33.000**.

**Contoh bon:** total Rp50.000, uang muka Rp20.000. Sisa Rp30.000 menjadi hutang pelanggan. Jangan
menganggap uang muka Rp20.000 sebagai seluruh penjualan; aplikasi mencatat keduanya tanpa menghitung
dua kali.

### Menahan dan melanjutkan transaksi (Hold/Recall)

Gunakan Hold jika pembeli harus meninggalkan kasir sebentar.

1. Klik **Hold F3** atau tombol Hold.
2. Transaksi menjadi draf. Belum menjadi penjualan resmi.
3. Untuk melanjutkan, buka daftar Hold/Recall.
4. Pilih transaksi yang benar.
5. Periksa kembali barang dan harganya.
6. Lanjutkan pembayaran.

Draf hanya boleh hilang setelah simpan resmi berhasil. Jika dua perangkat mengubah draf yang sama,
baca pilihan versi/gabung dengan teliti. Jangan asal menimpa pekerjaan orang lain.

### Mencatat cicilan

1. Buka **Piutang/Hutang**.
2. Cari nama pelanggan atau nota.
3. Periksa sisa hutang dan jatuh tempo.
4. Klik **Terima Cicilan**.
5. Masukkan nominal dan cara bayar.
6. Simpan dan cetak bukti bila diperlukan.

Cicilan memindahkan Hutang menjadi Lancar dengan nominal sama. Cicilan bukan omzet baru.

### Mencatat beban dan uang masuk lain

1. Buka modul **Kas/Beban** melalui menu yang tersedia.
2. Pilih jenis transaksi: beban, penerimaan lain, setoran modal, penarikan, atau transfer.
3. Isi tanggal, nominal, akun, dan penjelasan.
4. Unggah bukti bila tersedia.
5. Simpan.

Jangan mencatat perpindahan Kas → Bank sebagai beban. Itu hanya memindahkan uang, bukan menambah atau
mengurangi kekayaan.

### GoPay dan QRIS

- Saldo GoPay dicatat sebagai **satu akun**.
- Top-up dan biaya admin dicatat manual sesuai mutasi.
- QRIS tidak menambah surcharge MDR kepada pelanggan.
- Selalu cocokkan catatan aplikasi dengan saldo/mutasi GoPay yang sebenarnya.

### Retur, void, dan refund

1. Buka transaksi asli melalui riwayat penjualan.
2. Pilih **Retur** jika barang kembali atau **Void** jika transaksi memang harus dibatalkan.
3. Tulis alasan yang jelas.
4. Lampirkan bukti bila diminta.
5. Periksa jurnal pembalik dan stok.
6. Simpan. Nomor nota asli tidak boleh dipakai ulang.

Retur pada periode yang sudah lewat dicatat pada periode berjalan dengan merujuk nota asli. Refund QRIS
dicatat manual karena aplikasi tidak memproses refund melalui API penyedia pembayaran.

### PLN, pulsa, paket data, dan dompet digital

1. Buka **POS Kasir** dan pilih layanan digital yang sesuai.
2. Isi nomor pelanggan/IDPEL, nomor HP, nominal, atau data lain yang diminta.
3. Periksa admin, margin, dan total **sebelum** menerima uang.
4. Terima pembayaran dan simpan transaksi.
5. Untuk token listrik, masukkan token 20 digit yang diterima lalu cetak struk. Token dicetak dengan
   tinggi ganda dan lebar normal.
6. Untuk paket data, margin bawaan adalah Rp0 sehingga harga jual sama dengan nominal.

Contoh bawaan:

- pulsa/e-wallet Rp50.000 + margin Rp2.000 → pembeli membayar **Rp52.000**;
- paket data Rp30.000 + margin Rp0 → pembeli membayar **Rp30.000**;
- PLN pascabayar Rp22.240 + admin bank Rp1.900 + biaya layanan Rp2.500 = Rp26.640, lalu dibulatkan
  menjadi **Rp27.000**. Selisih pembulatan Rp360 dan layanan menjadi omzet sesuai aturan.

Nilai yang boleh diubah adalah nilai yang memang disediakan pada master produk. Jangan mengubah jurnal
secara langsung untuk membuat angka berbeda.

### Mencetak banner dan pekerjaan unit khusus

1. Buka unit **Banner/Printing** melalui POS.
2. Masukkan panjang dan lebar. Harga dasar dihitung `P × L × Rp35.000`.
3. Biaya desain Rp25.000 dan mata ayam Rp2.000 per titik mengikuti pengaturan produk.
4. Periksa apakah angka tersebut boleh diubah pada transaksi dan masukkan perubahan bila diperlukan.
5. Simpan dan cetak bukti.

### Aset dan penyusutan

1. Buka **Aset Tetap**.
2. Klik **Tambah Aset**.
3. Isi nama, tanggal perolehan, biaya, jenis, dan umur manfaat.
4. Pilih **Tanah** jika asetnya tanah. **Tanah tidak disusutkan.**
5. Simpan. Jalankan penyusutan bulanan atau catch-up bila ada bulan yang terlewat.
6. Untuk menjual/melepaskan aset, gunakan menu **Pelepasan Aset**. Aplikasi menghitung untung/rugi.

Contoh: aset Rp2.400.000 dengan umur 48 bulan memiliki penyusutan **Rp50.000 per bulan**. Konvensi bulan
penuh dipakai, sehingga bulan perolehan tetap mengikuti aturan aplikasi dan tidak dihitung harian.

### Gaji karyawan (payroll)

1. Buka **Payroll/Gaji**.
2. Tambahkan karyawan dan status aktifnya.
3. Gaji pokok bawaan Rp500.000, lalu sesuaikan bila keputusan BUMDes memang berbeda.
4. Tambahkan tunjangan dan potongan.
5. Pilih periode.
6. Periksa daftar gaji. Satu karyawan hanya boleh punya satu payroll pada periode yang sama.
7. Simpan, bayar manual, lalu cetak slip F4.

### Jurnal umum manual

1. Buka **Akuntansi → Jurnal Umum**.
2. Pilih tanggal dan tulis alasan.
3. Tambahkan akun debit dan kredit.
4. Pastikan total debit = total kredit.
5. Simpan hanya jika periode masih terbuka.

Gunakan jurnal manual untuk kejadian yang memang tidak memiliki modul khusus, bukan untuk menutup selisih
yang belum diketahui penyebabnya.

### Opname stok

1. Buka **Katalog & Stok → Opname**.
2. Hitung barang secara nyata.
3. Masukkan jumlah fisik.
4. Periksa selisih dengan stok aplikasi.
5. Tulis alasan, misalnya rusak, hilang, atau salah hitung.
6. Simpan. Aplikasi membuat penyesuaian dan dokumen yang diperlukan.

Jangan mengubah angka fisik agar cocok. Tujuannya adalah menemukan kebenaran, bukan membuat laporan
terlihat bagus.

### Laporan, pajak, dan LPJ

1. Buka **Laporan**.
2. Pilih jenis laporan dan periode.
3. Periksa apakah statusnya seimbang.
4. Unduh **PDF F4** atau **Excel dengan rumus**.
5. Jika perlu, unggah ke Drive.

Pajak bulanan dihitung otomatis sebesar **0,5% × omzet usaha neto**. Bagi hasil mengikuti omzet:

- Rp0 → Rp0;
- di bawah Rp4.000.000 → 1%;
- Rp4.000.000 atau lebih → 10%.

Pembayaran pajak/bagi hasil tetap dicatat manual bersama tanggal lapor dan BPE/NTPN. LPJ tahunan terdiri
dari **28 halaman sesuai format aplikasi**, tanpa sampul dan tanpa lampiran bukti.

### Tutup buku

1. Pastikan semua transaksi bulan itu sudah masuk.
2. Cocokkan kas, bank, GoPay, stok, piutang, dan hutang.
3. Buka menu **Tutup Buku**.
4. Ikuti pemeriksaan dan approval yang diminta.
5. Setelah periode terkunci, jangan mengubah transaksi lama.

Jika harus membuka kembali periode, gunakan prosedur **Reopen** dengan approval. Jangan menghapus atau
mengubah jurnal secara langsung di database.

### Drive, rotasi, kompaksi, dan cleaner

1. Buka **Drive & Rotasi** untuk melihat status sambungan dan tahun buku.
2. Jangan menekan rotasi/kompaksi berulang-ulang karena merasa lambat. Tunggu dan baca statusnya.
3. Saat pertama kali dibuka online pada tahun baru, aplikasi dapat menjalankan pemeriksaan otomatis.
4. Biarkan aplikasi menyelesaikan verifikasi. Urutannya: tutup tahun/catch-up, pastikan rekap tahun lalu
   utuh di Drive, baru hapus/arsipkan sesuai aturan, lalu kompaksi.
5. Tahun berjalan dan tahun sebelumnya dipertahankan. Logo/aset tetap bersifat permanen.
6. Tahun yang sudah dikompaksi dibaca dari arsip secara baca-saja.

Cleaner berjalan otomatis setiap 30 menit. Ia tidak boleh menghapus token, `device_id`, draf aktif, atau
workspace. Jika ingin menjalankannya sendiri, buka **Pengaturan → Cache & Diagnostik**, lalu klik tombol
cleaner. File yang sedang dipakai/terkunci akan dilewati.

### Tema, template, dan pengaturan lain

- Gunakan tombol tema untuk terang/gelap. Jika tulisan sulit dibaca, kembali ke tema terang.
- **Profil & Logo** mengubah identitas toko dan gambar pada dokumen. Setelah mengganti logo, periksa
  pratinjau struk/invoice.
- **Printer** untuk thermal 58 mm, printer F4, dan tes cetak.
- **QRIS Statis** untuk gambar QR yang ditampilkan kepada pelanggan.
- **Cache & Diagnostik** untuk cleaner dan informasi diagnosis.
- **About** untuk versi aplikasi. Sebutkan versi ini ketika meminta bantuan.

### Kunci layar dan logout

- **Kunci Layar:** gunakan saat meninggalkan PC sebentar. Sesi tetap ada.
- **Logout:** gunakan saat selesai. Aplikasi mencoba mengirim draf dahulu.
- Jika offline saat logout, aplikasi meminta konfirmasi untuk menyimpan draf lokal. Pilih dengan sadar.
- Kunci layar otomatis aktif setelah waktu idle. Bawaan 15 menit, minimum 1 menit, dan tidak dapat
  dimatikan.

### Jika internet mati

1. Jangan panik.
2. Jangan paksa menyimpan transaksi resmi.
3. Lanjutkan ketikan hanya sebagai draf jika aplikasi mengizinkan.
4. Setelah internet kembali, klik **Coba pulih**.
5. Periksa sinkronisasi sebelum melanjutkan transaksi resmi.

### Jika listrik mati

1. Nyalakan PC kembali setelah listrik aman.
2. Buka aplikasi.
3. Hot Exit akan mencoba memulihkan halaman, draf, dan posisi terakhir.
4. Periksa transaksi yang sedang dibuat. Jangan menganggap transaksi resmi berhasil hanya karena form
   kembali muncul. Lihat status dan daftar transaksi resmi.

### Menggunakan tiga perangkat

- Satu akun toko boleh aktif pada maksimal **3 perangkat**.
- Perangkat keempat akan ditolak.
- Buka **Kasir/Profil → Kelola Perangkat** untuk melihat dan mencabut perangkat lama.
- Mencabut perangkat membuat sesinya tidak berlaku. Jangan mencabut perangkat yang sedang dipakai orang
  lain tanpa memberi tahu.

---

## Pintasan dan kebiasaan baik

| Tombol/menu | Kegunaan |
|---|---|
| **F2** | Membayar transaksi pada layar POS. |
| **F3** | Hold, yaitu menahan transaksi sebagai draf. |
| **Esc** | Membatalkan aksi/kembali sesuai konteks layar. |
| **F4** | Ukuran kertas dokumen 215×330 mm. Ini bukan kertas struk thermal dan bukan tombol wajib. |
| **Kelola Perangkat** | Melihat atau mencabut tiga slot perangkat. |
| **Kunci Layar** | Mengunci tampilan tanpa mengakhiri sesi. |

Jika shortcut tidak bekerja karena fokus berada di kolom isian, klik dahulu area yang sesuai atau gunakan
mouse. Label tombol pada layar selalu menjadi acuan.

Kebiasaan yang wajib dijaga:

- selalu hitung uang kembalian di hadapan pembeli;
- jangan memakai akun bersama di luar tiga perangkat resmi;
- jangan menonaktifkan RLS;
- jangan mengedit jurnal langsung melalui SQL;
- jangan membagikan password, service-role key, atau Google Client Secret;
- URL dan anon key boleh dipakai aplikasi klien, tetapi jangan disebar tanpa keperluan;
- cocokkan kas dan stok secara berkala;
- buka notifikasi untuk melihat unggah, rotasi, cleaner, dan perangkat baru.

---

## Logo dan ikon aplikasi

Logo baru sudah disediakan. Bentuknya memakai huruf **BB**, tetes air untuk **Banyu Bening**, dan daun
untuk usaha desa yang tumbuh.

![Logo BUMDes Banyu Bening](assets/logo/bumdes-logo-256.png)

| File | Kegunaan |
|---|---|
| `assets/logo/bumdes-logo.svg` | Sumber vektor untuk disunting. |
| `assets/logo/bumdes-logo-1024.png` | Logo besar/master. |
| `assets/logo/bumdes-logo-512.png` | Logo untuk profil toko dan dokumen. |
| `assets/logo/bumdes-logo-256.png` | Logo untuk README/dokumentasi. |
| `assets/logo/bumdes.ico` | Ikon Windows berisi ukuran 16–256 px untuk `.exe`, shortcut, dan installer. |
| `app/ui/static/logo.png` | Logo yang tampil di sidebar dan layar kunci aplikasi. |

Integrasi yang sudah dipasang:

- `bumdes.spec` memakai `assets/logo/bumdes.ico` sebagai ikon `BUMDesBanyuBening.exe`;
- `installer.iss` memakai ikon yang sama untuk Setup.exe;
- `app/ui/index.html` memakai logo pada sidebar dan layar kunci;
- `app/ui/static/logo.png` ikut masuk ke build PyInstaller karena seluruh folder UI disertakan.

Untuk membuat ulang seluruh ukuran logo:

```powershell
python scripts/build_logo.py
```

Untuk mengganti dengan logo resmi BUMDes:

1. Simpan logo resmi sebagai PNG persegi, idealnya 1024×1024 dan latar transparan.
2. Buat versi `.ico` yang memuat ukuran 16, 24, 32, 48, 64, 128, dan 256 piksel.
3. Simpan dengan nama yang sama: `assets/logo/bumdes.ico`.
4. Ganti `app/ui/static/logo.png` dengan versi 128×128.
5. Ganti file PNG dan SVG lain agar dokumentasi tidak menampilkan logo lama.
6. Jalankan `npm run build:css` jika tampilan berubah, lalu build ulang installer.
7. Periksa ikon di File Explorer, shortcut, title bar, dan daftar aplikasi Windows. Windows dapat
   menyimpan cache ikon; restart Explorer atau PC jika ikon lama masih terlihat.

Jangan mengganti `.ico` dengan file PNG yang hanya diganti namanya. File harus benar-benar berformat ICO.

---

## Pemecahan masalah untuk pemula

### Aplikasi tidak mau terbuka

1. Restart PC.
2. Pastikan Windows 64-bit.
3. Pasang/perbaiki WebView2 Runtime.
4. Buka dari folder instalasi untuk melihat pesan error.
5. Periksa `.env.local`: nama file harus tepat, URL harus diawali `https://` untuk produksi.
6. Jalankan build developer dengan `python -m app.main --check` untuk melihat kesalahan konfigurasi.

### Supabase: `configured` masih `false`

- `.env.local` belum berada di folder yang dibaca aplikasi; atau
- namanya menjadi `.env.local.txt`; atau
- URL/anon key masih kosong; atau
- anon key masih berisi `ganti-dengan`.

Perbaiki, simpan, lalu buka ulang aplikasi.

### Supabase: login gagal

1. Periksa internet.
2. Pastikan URL dan anon key berasal dari proyek yang sama.
3. Pastikan migrasi sudah di-push.
4. Pastikan provider Email/Google aktif.
5. Jika email belum diverifikasi, cek inbox dan spam.
6. Jika terlalu sering mencoba, tunggu jeda keamanan.
7. Jangan mematikan RLS untuk “mencoba login”.

### Supabase: `permission denied`, HTTP 401, atau 403

- 401 biasanya berkaitan dengan sesi/token yang hilang atau kedaluwarsa;
- 403 biasanya berkaitan dengan hak akses, RLS, atau perangkat yang tidak aktif.

Coba logout/login. Jika perangkat sudah dicabut, minta perangkat aktif lain memulihkan slot melalui
**Kelola Perangkat**. Jangan mengganti anon key dengan service-role key.

### Supabase: migrasi gagal atau tidak sinkron

1. Jangan menghapus tabel secara manual.
2. Jalankan `supabase migration list --linked`.
3. Baca pesan error pertama, bukan hanya baris terakhir.
4. Jika proyek sudah memiliki skema buatan tangan, konsultasikan `supabase db pull` dengan pendamping
   teknis agar riwayat migrasi tidak bentrok.
5. Jangan menjalankan `db reset --linked` pada data nyata.

### Google dan Drive

| Pesan/gejala | Yang dilakukan |
|---|---|
| `redirect_uri_mismatch` | Samakan callback di Google Cloud dengan callback yang ditampilkan Supabase, termasuk `http/https` dan port. |
| `Access blocked` / aplikasi belum diverifikasi | Tambahkan akun ke Test users saat Testing, atau selesaikan verifikasi/publikasi Google. |
| Browser kembali tetapi aplikasi tidak terhubung | Pastikan aplikasi memakai callback `http://127.0.0.1:<port>/callback`, bukan `localhost`; periksa Client ID/Secret dan provider Supabase. Supabase modern menerima IP loopback literal dengan port dinamis. |
| `State OAuth tidak cocok` / batas waktu otorisasi habis | Tutup alur lama, klik **Masuk dengan Google** sekali lagi, dan jangan memakai ulang URL callback. Pastikan hanya satu proses aplikasi yang menunggu login serta jam Windows benar. |
| Izin Drive tidak muncul | Pastikan scope `drive.file` ditambahkan pada OAuth consent screen dan provider/alur login meminta scope tersebut. |
| Drive dulu bisa, sekarang gagal | Buka izin akun Google, berikan ulang consent, dan periksa apakah aplikasi masih Testing. |
| `storage quota` / kuota penuh | Periksa kuota Supabase dan Drive. Jangan menghapus file lama sebelum rekap/arsip terverifikasi. |
| File tidak terlihat | Pastikan memakai akun Google yang sama dan lihat file buatan aplikasi, bukan mengira aplikasi dapat membaca seluruh Drive. |

### OTP dan perangkat trusted

| Pesan/gejala | Penyebab yang mungkin | Yang dilakukan |
|---|---|---|
| **Kode tidak muncul di email/WhatsApp** | Salah jalur, provider belum dikonfigurasi, domain pengirim belum diverifikasi, nomor salah, atau kuota habis. | Periksa tujuan tersamar, Spam/folder promosi, log Edge Function, dan dashboard provider. Jangan meminta kode berkali-kali saat cooldown. |
| **Kode berlaku 00:00 / EXPIRED** | Sudah lewat 5 menit. | Klik **Kirim Ulang Kode** setelah cooldown dan gunakan pesan terbaru. |
| **Tiga kali salah / INVALIDATED / TOO_MANY_ATTEMPTS** | Kode aktif sudah dibatalkan oleh sistem. | Minta kode baru setelah jeda 60 detik. Jangan mencoba kode lama. |
| **Kirim ulang belum dapat diklik** | Cooldown 60 detik masih berjalan. | Tunggu angka hitung mundur sampai nol. Ini perlindungan, bukan kerusakan. |
| **DELIVERY_FAILED / SERVER_NOT_CONFIGURED** | Secret provider/pepper/`OTP_WHATSAPP_TO` belum lengkap atau provider menolak permintaan. | Periksa `supabase secrets list`, deploy ulang fungsi setelah perbaikan, dan baca log `mfa-otp`. Jangan menaruh secret di aplikasi. |
| **INVALID_DESTINATION / DESTINATION_NOT_ALLOWED** | Nomor WhatsApp tidak valid atau berbeda dari nomor resmi server. | Kosongkan kolom untuk memakai `OTP_WHATSAPP_TO`, atau masukkan nomor yang terdaftar di `OTP_WHATSAPP_ALLOWED_NUMBERS`. Jangan memakai nomor bebas. |
| **AUTH_REQUIRED / 401** | JWT tidak ada, kedaluwarsa, atau fungsi tidak menerima token. | Kembali ke Sign In, periksa URL/anon key proyek yang sama, dan pastikan `verify_jwt = true` serta fungsi terpasang. |
| **AUTH_SESSION_REQUIRED** | JWT tidak memiliki klaim `session_id` yang dikenali. | Masuk kembali. Jika berulang, perbarui Supabase Auth/CLI proyek dan pastikan fungsi terpasang dari versi P21 terbaru. Jangan menonaktifkan pengikat sesi. |
| **DEVICE_MISMATCH** | `device_id` pada body tidak sama dengan header. | Gunakan aplikasi resmi dan jangan mengubah request. Jika tetap terjadi, hapus identitas perangkat hanya melalui prosedur pemulihan resmi, bukan mengedit database. |
| **Slot Perangkat Penuh / DEVICE_LIMIT** | Sudah ada tiga perangkat verified+trusted. | Buka **Kelola Perangkat**, cabut perangkat lama, lalu **Coba Lagi** dan selesaikan OTP. |
| **Setiap hari diminta OTP** | Perangkat dicabut, logout manual dilakukan, sesi tidak sah, atau server menyatakan perangkat tidak trusted. | Periksa riwayat perangkat. Jika semua normal tetapi berulang, periksa waktu sistem Windows dan status `touch_my_device` di log/server. |
| **Kode benar tetapi kasir tetap tertutup** | RLS masih menolak karena perangkat belum trusted/terdaftar, atau migrasi P21 belum diterapkan. | Periksa hasil registrasi perangkat, kolom `mfa_verified_at`/`trusted_at` melalui prosedur admin, dan pastikan migrasi terakhir sudah di-push. Jangan mengganti anon key dengan service-role key. |
| **Nomor WhatsApp ditolak** | Format tidak valid, nomor tidak aktif di WhatsApp, atau bukan nomor resmi server. | Gunakan nomor resmi yang sudah diatur dan pastikan nomor dapat menerima pesan. Jika perlu nomor cadangan, daftarkan dahulu di `OTP_WHATSAPP_ALLOWED_NUMBERS`. |
| **Cloud API menolak pesan teks** | Pesan dikirim di luar jendela layanan atau template belum disetujui. | Gunakan template autentikasi yang disetujui melalui `WHATSAPP_CLOUD_TEMPLATE_NAME`. |
| **Semua perangkat hilang/dicuri dan tidak ada yang bisa mencabut** | Tidak ada sesi aktif untuk membuka Kelola Perangkat. | Hubungi pengelola/pendamping. Setelah identitas pemilik dipastikan, admin melakukan pemulihan dengan mencabut perangkat melalui prosedur server. Jangan mematikan RLS dan jangan membagikan service-role key. Setelah itu masuk dengan Google dan OTP. |

Jika baru mengubah secret, deploy ulang Edge Function bila diperlukan dan ulangi satu pengujian. Jangan
memeriksa keberhasilan hanya dari tampilan tombol; pastikan kode benar-benar diterima dan akses data baru
terbuka setelah verifikasi.

---

### Printer

1. Nyalakan printer sebelum aplikasi.
2. Pastikan driver Windows sudah terpasang.
3. Jalankan **Tes Printer**.
4. Untuk thermal, gunakan lebar 58 mm dan format 32 kolom.
5. Untuk F4, pilih ukuran kertas 215×330 mm.
6. Jika gagal, biarkan pekerjaan di antrean dan gunakan **Retry** setelah printer siap. Jangan membuat
   transaksi baru hanya karena struk belum keluar; cek dahulu apakah transaksi sudah tersimpan.

### Notifikasi

- Banner hilang setelah 4 detik **bukan berarti notifikasi terhapus**.
- Arahkan kursor ke banner untuk menjeda hitung mundur.
- Klik lonceng untuk melihat log.
- Klik **Tandai semua dibaca** jika sudah diperiksa.

### Logo `.exe` masih tampak seperti ikon lama

1. Pastikan build ulang dilakukan setelah `assets/logo/bumdes.ico` diganti.
2. Hapus shortcut lama lalu buat lagi dari `.exe` baru.
3. Restart Windows Explorer atau PC untuk membersihkan cache ikon.
4. Jangan hanya mengganti nama file PNG menjadi `.ico`.

### Uninstall dan pasang ulang

1. Logout dan tutup aplikasi.
2. Simpan salinan `.env.local` jika masih diperlukan.
3. Uninstall melalui **Settings → Apps**.
4. Pasang ulang dengan installer terbaru.
5. Kembalikan `.env.local` ke folder instalasi.
6. Login dan periksa perangkat.

Uninstall tidak otomatis menghapus proyek Supabase atau file Google Drive. Jangan menghapus keduanya
sebelum backup dan persetujuan pengelola.

---

## Daftar periksa sebelum benar-benar dipakai

Centang semua baris ini. Jika ada yang belum, jangan go-live.

- [ ] Windows 64-bit dan WebView2 bekerja.
- [ ] Supabase Cloud dibuat dan seluruh migrasi termasuk P21 MFA/OTP berhasil.
- [ ] `.env.local` hanya berisi URL dan anon key, bukan service-role/Client Secret/OTP secret.
- [ ] Edge Function `mfa-otp` sudah terpasang dengan JWT verification dan secret server lengkap.
- [ ] RLS tetap aktif; akses pending ditolak walaupun JWT dipasangkan dengan `device_id` trusted.
- [ ] Login email dan/atau Google berhasil; Google selalu dilanjutkan OTP pada perangkat baru.
- [ ] Email OTP dan/atau WhatsApp OTP teruji; tujuan tersamar tampil benar. Nomor WhatsApp bebas ditolak
      jika `OTP_WHATSAPP_TO`/`OTP_WHATSAPP_ALLOWED_NUMBERS` sudah dipasang.
- [ ] TTL 5 menit, single-use, tiga kali salah, cooldown 60 detik, dan rate limit sudah diuji.
- [ ] Batas tiga perangkat sudah dicoba; perangkat keempat ditolak lalu dapat masuk setelah revoke + OTP.
- [ ] Perangkat trusted tidak meminta OTP setiap hari; logout manual/revoke wajib OTP lagi.
- [ ] Profil toko dan logo sudah benar.
- [ ] COA dan saldo awal seimbang.
- [ ] Produk, jasa, satuan, dan stok sudah benar.
- [ ] Printer thermal 58 mm dan printer F4 lulus tes.
- [ ] Tunai, QRIS, bon, dan cicilan sudah dicoba.
- [ ] Lancar + Hutang = Total telah diperiksa dengan contoh nyata.
- [ ] Google Drive berhasil menerima satu dokumen percobaan.
- [ ] Hot Exit dan pemulihan setelah mati listrik sudah diuji.
- [ ] Mode offline mengunci posting dan memulihkan draf.
- [ ] Bell, cache cleaner, rotasi, dan kompaksi sudah diuji sesuai `docs/uat/UAT-P20.md`.
- [ ] Data latihan sudah dibersihkan.
- [ ] Backup/prosedur pemulihan dipahami.
- [ ] Ketua, Kasir, dan pendamping teknis telah memberi sign-off.

---

## Tautan dokumen penting

- [Manual pengguna](docs/manual/MANUAL-PENGGUNA.md) — ringkasan operasional dan troubleshooting.
- [UAT P20](docs/uat/UAT-P20.md) — matriks QC Q1–Q13 dan daftar sign-off produksi.
- [UAT P21 MFA/OTP](docs/uat/UAT-P21-MFA-OTP.md) — verifikasi Google, OTP, trusted device, dan provider.
- [PRD utama](docs/prd/PRD-MASTER.md) — aturan bisnis lengkap dan menjadi acuan jika ada perbedaan.
- [Status implementasi](docs/development/PROGRESS.md) — perkembangan implementasi.
- [Supabase: Google login](https://supabase.com/docs/guides/auth/social-login/auth-google)
- [Supabase: Redirect URLs](https://supabase.com/docs/guides/auth/redirect-urls)
- [Supabase: Local development](https://supabase.com/docs/guides/local-development/cli-workflows)
- [Google Drive: memilih scope](https://developers.google.com/drive/api/guides/api-specific-auth)

**Ingat tiga kalimat ini:**

1. **Draf bukan transaksi resmi.**
2. **Internet mati berarti jangan posting.**
3. **Jangan hapus data/arsip sebelum backup atau verifikasi.**

---

## Ringkasan teknis dan aturan lengkap

---

## Daftar isi

0. [Panduan pemula: mulai dari sini](#panduan-pemula-mulai-dari-sini)
   - [Instalasi aplikasi Windows](#instalasi-aplikasi-windows-langkah-demi-langkah)
   - [Menghubungkan Supabase](#menghubungkan-supabase)
   - [Menghubungkan Google Drive](#menghubungkan-google-drive)
   - [Masuk dengan Google + kode OTP](#masuk-dengan-google--kode-otp)
   - [Pemakaian pertama kali](#pemakaian-pertama-kali)
   - [Cara menggunakan aplikasi](#cara-menggunakan-aplikasi)
   - [Logo dan ikon aplikasi](#logo-dan-ikon-aplikasi)
   - [Pemecahan masalah untuk pemula](#pemecahan-masalah-untuk-pemula)
   - [Daftar periksa sebelum go-live](#daftar-periksa-sebelum-benar-benar-dipakai)
1. [Ringkasan produk dan keputusan yang tidak dapat ditawar](#1-ringkasan-produk-dan-keputusan-yang-tidak-dapat-ditawar)
2. [Tujuan sukses](#2-tujuan-sukses)
3. [Ruang lingkup](#3-ruang-lingkup)
4. [Arsitektur, stack, platform, dan peran](#4-arsitektur-stack-platform-dan-peran)
5. [Keputusan terkunci dari seluruh Q&A](#5-keputusan-terkunci-dari-seluruh-qa)
6. [Keamanan: auth, sesi, perangkat, dan RLS](#6-keamanan-auth-sesi-perangkat-dan-rls)
7. [Hot Exit, draf, dan workspace lintas perangkat](#7-hot-exit-draf-dan-workspace-lintas-perangkat)
8. [Google Drive, rotasi first-open, dan kompaksi](#8-google-drive-rotasi-first-open-dan-kompaksi)
9. [Cache cleaner otomatis 30 menit](#9-cache-cleaner-otomatis-30-menit)
10. [Kasir, kalkulator, diskon, Lancar/Hutang, dan piutang](#10-kasir-kalkulator-diskon-lancarhutang-dan-piutang)
11. [Bell Badge dan log notifikasi](#11-bell-badge-dan-log-notifikasi)
12. [Offline guard](#12-offline-guard)
13. [Modul fungsional M1–M24](#13-modul-fungsional-m1m24)
14. [Aturan bisnis BR-01–BR-44](#14-aturan-bisnis-br-01br-44)
15. [Kebutuhan nonfungsional](#15-kebutuhan-nonfungsional)
16. [Metrik dan invarian QC](#16-metrik-dan-invarian-qc)
17. [Roadmap P1–P21 dan gate](#17-roadmap-p1p21-dan-gate)
18. [Daftar uji QC Q1–Q13](#18-daftar-uji-qc-q1q13)
19. [Go-live, sign-off, dan maintenance](#19-go-live-sign-off-dan-maintenance)
20. [Pemetaan jurnal double-entry](#20-pemetaan-jurnal-double-entry)
21. [COA default](#21-coa-default)
22. [Laporan F4, Excel, SPT, dan LPJ](#22-laporan-f4-excel-spt-dan-lpj)
23. [Enam struk thermal 58 mm](#23-enam-struk-thermal-58-mm)
24. [Invoice dan slip gaji F4](#24-invoice-dan-slip-gaji-f4)
25. [Design system](#25-design-system)
26. [Spesifikasi layar L01–L25](#26-spesifikasi-layar-l01l25)
27. [ERD dan glosarium](#27-erd-dan-glosarium)
28. [Contoh terverifikasi](#28-contoh-terverifikasi)
29. [Risk register](#29-risk-register)
30. [Aturan engineering dari AGENTS.md](#30-aturan-engineering-dari-agentsmd)
31. [Perintah development dan Definition of Done](#31-perintah-development-dan-definition-of-done)
32. [Catatan isi repositori saat ini](#32-catatan-isi-repositori-saat-ini)

---

## 1. Ringkasan produk dan keputusan yang tidak dapat ditawar

Produk ini adalah **POS kasir PC sekaligus aplikasi akuntansi BUMDes Banyu Bening**, dirancang untuk
Windows dan beroperasi **100% online** dengan biaya layanan seminimal mungkin melalui Supabase dan
Google Drive.

Enam fondasi utama:

1. **Supabase adalah satu-satunya sumber kebenaran**: Postgres, Auth, RLS, dan Edge Functions menyimpan
   katalog, transaksi, stok, jurnal, piutang/cicilan, perangkat, draf, workspace, dan notifikasi.
2. **Google Drive adalah brankas dokumen** dengan scope `drive.file`, hanya untuk file buatan aplikasi:
   laporan, invoice, logo, arsip, dan dokumen besar. Jangan menaruh blob dokumen di Postgres.
3. **Penyimpanan lokal hanya buffer draf tipis Hot Exit**, terenkripsi, berisi draf dan status workspace;
   bukan salinan database toko dan bukan sistem sinkronisasi multi-master.
4. **Hanya ada satu akun login per toko**, yaitu **Kasir**, dengan kewenangan penuh. UI memakai label
   `Kasir: <nama akun>` dan struk memakai `Ksr : <nama akun>`. Tidak ada sub-akun, undangan pengguna,
   atau role lain. Satu akun dapat dipakai pada maksimal tiga perangkat.
5. **Draf tidak pernah sama dengan transaksi resmi.** Auto-save tidak menjalankan validasi final dan
   tidak mengubah transaksi/stok resmi. Penghapusan draf hanya boleh terjadi bersama keberhasilan simpan
   resmi; kegagalan di tengah simpan harus rollback dengan draf tetap utuh.
6. **Posting membutuhkan internet.** Offline hanya mengamankan ketikan di buffer lokal, menampilkan banner,
   dan mengunci semua aksi simpan/posting sampai koneksi pulih.

Prinsip tata kelola: tidak menambah fitur di luar scope, tidak mengarang aturan bisnis baru, dan setiap
perubahan aturan harus dilakukan pengguna melalui pembaruan PRD terlebih dahulu.

---

## 2. Tujuan sukses

| ID | Tujuan |
|---|---|
| G1 | Satu input kasir menghasilkan jurnal double-entry di server, laporan, dan arsip Drive secara otomatis. |
| G2 | LPJ tahunan F4 siap unduh/unggah, berisi rekap 12 bulan, pajak, dan bagi hasil. |
| G3 | Neraca dan Laba Rugi F4 untuk SPT Coretax siap unggah; pajak 0,5% per bulan terhitung otomatis. |
| G4 | Hot Exit mencegah kehilangan ketikan saat mati listrik tanpa UPS dan memulihkan halaman serta kursor. |
| G5 | Data, tab, draf, dan notifikasi identik lintas perangkat; batas tiga perangkat ditegakkan server. |
| G6 | Kuota gratis tetap aman melalui dokumen Drive, rotasi first-open, kompaksi, dan cleaner 30 menit. |
| G7 | Kasir cepat melalui kalkulator, shortcut, barcode, dan hold, sekaligus akurat dalam pembulatan, margin, serta pencatatan Lancar/Hutang tanpa double count. |

---

## 3. Ruang lingkup

### 3.1 Termasuk (IN)

- POS, kalkulator terintegrasi, diskon manual Kasir, hold/recall, serta pembayaran lunas, sebagian, dan hutang.
- Cicilan hutang, piutang lama Pemdes dan hutang pelanggan baru dalam satu modul, aging, dan invoice Pemdes.
- Persediaan, restok tunai tanpa supplier, opname, HPP moving average, dan valuasi stok.
- Satu saldo GoPay yang dicatat manual, kas, bank, beban manual, penerimaan lain, dan transfer antar-saldo.
- Aset dan penyusutan, payroll, akuntansi double-entry, jurnal umum manual, COA editable, dan Tambah Akun.
- Tutup buku bulanan/tahunan, grace period, catch-up, serta rantai saldo.
- LPJ, pajak bulanan 0,5%, dan bagi hasil berdasarkan tier omzet.
- Arsip Drive, rotasi dan kompaksi first-open, retensi tahun berjalan dan tahun sebelumnya.
- Hot Exit auto-save dan workspace lintas perangkat.
- Auth Google/email, Windows Credential Manager, batas tiga perangkat, dan RLS akun+device.
- Bell Badge empat detik beserta log, cache cleaner 30 menit, serta offline guard.
- Cetak thermal 58 mm dan F4, antrean cetak, laporan manajerial, Excel, PDF, dan mode latihan.

### 3.2 Dikunci di luar scope (OUT)

Duplikasi database lokal penuh; sinkronisasi multi-master; promo/loyalty; e-commerce; multi-cabang;
supplier dan utang supplier; honor pengurus; shift; akun demo; lampiran bukti pada LPJ; surcharge MDR
ke pelanggan; integrasi API PPOB; role/sub-akun selain Kasir tunggal; serta segala bentuk diskon otomatis.

---

## 4. Arsitektur, stack, platform, dan peran

### 4.1 Pembagian tanggung jawab

| Lapisan | Tanggung jawab |
|---|---|
| Supabase Postgres | Sumber kebenaran katalog, transaksi, stok, jurnal, subledger, periode, perangkat, draf, workspace, notifikasi, metadata Drive, ringkasan tahun, pajak/bagi hasil, dan audit. |
| Supabase Auth + RLS | Identitas akun toko, autentikasi, serta kewajiban setiap request memiliki akun, `device_id` trusted, dan `session_id` Auth yang terikat ke OTP. |
| Supabase Edge Functions | Prosedur resmi atomik dan idempoten, lock, penomoran nota, jurnal, tutup buku, pajak/bagi hasil, rotasi/kompaksi first-open, dengan zona waktu server WIB. |
| Google Drive `drive.file` | Laporan, invoice, logo, bukti, dan arsip detail tahun terkompaksi. Logo/aset tetap bersifat permanen. |
| PC lokal | Hanya buffer draf terenkripsi dan workspace tipis; kunci berada di Windows Credential Manager. |

Tidak ada cron kalender tetap untuk rotasi/kompaksi. Pekerjaan terjadwal wajib idempoten dan menggunakan
lock; pekerjaan yang terlewat dijalankan sebagai **catch-up dengan timestamp nyata saat aplikasi dibuka**.

### 4.2 Stack klien dan server

- **Klien:** Python 3.11+, PyWebView dengan WebView2, HTML dan Tailwind yang dibuild lokal tanpa CDN,
  printer thermal ESC/POS, serta PDF F4 yang dibuat di klien lalu diunggah ke Drive.
- **Server:** Supabase Postgres + Auth + RLS + Edge Functions; prosedur idempoten, transaksi/lock,
  dan zona WIB.
- **Target:** Windows 10 64-bit atau lebih baru, layar minimum 1366×768, baseline Intel i3/RAM 8 GB/SSD.
- **Jaringan:** wajib untuk posting dan operasi resmi; startup ditargetkan kurang dari lima detik.
- **Peran AI/developer:** senior fullstack, data analyst, dan QC; patuh pada PRD dan AGENTS.md.

### 4.3 Peran tunggal dan batas perangkat

- Satu toko memiliki tepat satu akun pengguna dengan peran **Kasir** dan kewenangan penuh tanpa batas.
- Tidak ada fitur tambah/undang pengguna atau pengaturan role.
- Akun yang sama boleh login pada maksimal **tiga perangkat**; perangkat keempat harus ditolak server.
- Panel **Akun & Password** hanya mengelola akun sendiri: password, email, tautan Google, dan recovery email.
- Approval berpassword untuk tindakan destruktif memakai password akun tunggal tersebut.

---

## 5. Keputusan terkunci dari seluruh Q&A

| Topik | Keputusan final |
|---|---|
| Arsitektur | 100% online Supabase+Drive; lokal hanya buffer draf tipis, bukan database penuh. |
| Hot Exit | Draf≠resmi; autosave tanpa validasi; lokal sekitar 10 ms dan coalesced; remote debounce 1–2 detik; indikator titik; restore halaman/tab/fokus/kursor; fallback kasir; draf hanya terhapus saat simpan resmi sukses; mati listrik saat simpan menyebabkan rollback+draf utuh; version counter anti-overwrite. |
| Perangkat | Maksimal tiga per toko dengan akun sama; pemeriksaan server atomik; perangkat keempat menuju Kelola Perangkat; pencabutan membebaskan slot; sesi perangkat tercabut invalid secara real-time. |
| Sesi | Token sesi, refresh token, dan device berada di Windows Credential Manager; auto-resume setelah mati listrik. |
| Google OAuth | Browser OS, PKCE+state, loopback ditutup setelah otorisasi; satu consent untuk identitas dan `drive.file`. |
| Logout | Melalui panel profil: flush draf dahulu; sesi hanya berakhir pada perangkat ini; Kunci Layar tidak memutus sesi; token dan memori dibersihkan. |
| Rotasi Drive | First-open online pada tahun baru dengan waktu nyata, bukan cron tetap; verifikasi rekap tahun lalu terlebih dahulu; hapus permanen non-aset tahun ≤ current−2; aset permanen aman; current+previous dipertahankan. |
| Kompaksi | Detail tahun ≤ current−2 diarsipkan ke Drive dan diverifikasi, lalu baris Postgres dihapus; simpan `year_summaries`; tahun lama menjadi baca-saja dari arsip. |
| Cleaner | Berjalan 30 menit; melindungi token/device/draf aktif/workspace; melewati siklus saat cetak/unggah dan file terkunci; transparan serta memiliki tombol manual. |
| Kalkulator/diskon | Kalkulator masuk draf; diskon hanya manual oleh Kasir dalam nominal/% per item dan transaksi; mengurangi omzet neto; cukup teraudit tanpa approval; tanpa diskon otomatis. |
| Lancar/Hutang | Diterima ≥ total menjadi lunas+kembalian; di bawah total menjadi hutang penuh atau DP; Lancar=kas masuk lunas+DP+cicilan; Hutang=omzet tertahan+count; Total=Lancar+Hutang tanpa double count; cicilan memindahkan Hutang ke Lancar dengan nominal sama. |
| Piutang | Piutang lama Pemdes dan hutang pelanggan baru tersatu, memiliki cicilan dan aging; invoice Pemdes tetap tersedia. |
| Bell Badge | Lencana hilang pada nol dan menampilkan `99+` di atas 99; lonceng berayun; banner tepat empat detik dengan countdown; hover pause/resume; auto-hide tetap unread; klik membuka log dan menutup banner; mark-all-read; log Supabase lintas perangkat. |
| Offline | Banner jelas, simpan/posting terkunci, ketikan aman di buffer lokal, sinkronisasi setelah pulih. |
| Auth/password | Minimal sepuluh karakter, satu huruf besar, satu angka; error netral; jeda bertahap; reset melalui email. |
| Akun/peran | Satu akun login per toko; label UI Kasir dan struk Ksr; tanpa sub-akun/role lain; tersedia Akun & Password; ERD `stores(1)─(1)users`. |
| Approval | Password hanya untuk aksi destruktif: void besar, hapus master, buka periode, dan override stok negatif. Diskon cukup teraudit. |
| Mode latihan | Flag per toko dan alur Bersihkan Data Latihan yang melakukan purge server sebelum go-live. |
| Bisnis retained | Pajak 0,5%×omzet bulanan otomatis; tier bagi hasil <4 juta 1%, ≥4 juta 10%, nol=0, editable dengan approval; omzet adalah usaha neto diskon, pokok PPOB dan 4-900 bukan omzet; semua beban manual kecuali pajak; satu akun GoPay manual+admin manual; tanpa surcharge QRIS; pembulatan 500 hanya pascabayar; margin pulsa/e-wallet Rp2.000 dan paket data nol; footer PLN/token dua baris; enam struk 32 kolom, token tinggi ganda, DUPLIKAT; F4 laporan/invoice/slip; LPJ 28 halaman tanpa cover/bukti; lampiran SPT tanpa logo; COA+Tambah Akun; jurnal umum manual; HPP moving average; stok negatif diblokir+override; soft-delete; nota unik; jam 00:00–23:59 tanpa shift; tutup buku bulanan 23:59 dan tahunan 31 Des 23:59→grace 1 Jan 00:00–01:00→01:00 LPJ dengan catch-up timestamp nyata; tanah tidak disusutkan; jasa non-stok; payroll unik per periode. |
| Jadwal | Zona server WIB; catch-up memakai timestamp nyata; job idempoten dan ber-lock. |

### Dua puluh dua keputusan final v4.0

1. 100% online Supabase+Drive; lokal hanya buffer draf.
2. Hot Exit ala VS Code.
3. Maksimal tiga perangkat secara atomik, Kelola Perangkat, dan RLS device.
4. Credential Manager dan auto-resume.
5. Google OAuth PKCE melalui browser OS dengan `drive.file`.
6. Panel logout dengan flush draf, sesi per perangkat, dan Kunci Layar.
7. Rotasi/kompaksi Drive saat first-open online tahun baru; verifikasi sebelum hapus permanen ≤ current−2;
   aset permanen aman; current+previous dipertahankan.
8. Cleaner 30 menit dengan protected list dan skip saat cetak/unggah.
9. Kalkulator dan diskon manual Kasir yang teraudit, lunas/sebagian/hutang, Lancar/Hutang/Total tanpa
   double count, serta cicilan yang memindahkan saldo.
10. Bell Badge empat detik dengan hover-pause dan log Supabase.
11. Banner offline dan kunci simpan.
12. Password minimal sepuluh karakter, error netral, dan jeda bertahap.
13. Satu akun per toko, peran Kasir, label struk Ksr, tanpa sub-akun, serta menu Akun & Password.
14. GoPay dan QRIS manual.
15. Piutang/hutang tersatu dan invoice Pemdes.
16. Kompaksi untuk kuota gratis setelah arsip terverifikasi; tahun lama baca-saja.
17. Mode latihan dengan flag per toko dan purge server.
18. Seluruh aturan bisnis retained pada tabel Q&A tetap berlaku.
19. Diskon mengurangi omzet neto.
20. Jadwal server WIB dan catch-up timestamp nyata.
21. Version counter draf anti-overwrite.
22. Approval berpassword hanya untuk aksi destruktif.

---

## 6. Keamanan: auth, sesi, perangkat, dan RLS

### 6.1 Sign In, Sign Up, dan pemulihan

- **Sign In:** tombol “Masuk dengan Google”, form email+password, tautan pemulihan password melalui email,
  dan tautan Sign Up. Semua kegagalan memakai pesan netral agar tidak membocorkan apakah akun terdaftar.
- Kegagalan beruntun mendapat **jeda bertahap/lockout**. Password minimal sepuluh karakter, mengandung
  minimal satu huruf besar dan satu angka.
- **Sign Up:** Google satu langkah atau form nama toko, email, password, konfirmasi, dan verifikasi email.
  Pendaftaran membuat toko sekaligus **satu akun Kasir**.
- Pengguna email/password tetap mendapat tombol untuk menghubungkan Google Drive.
- Reset password menggunakan email Supabase, bukan pertanyaan keamanan atau Recovery Key.

### 6.2 Google OAuth + OTP MFA

- Satu tombol **Masuk dengan Google** menangani Sign Up dan Sign In. Email baru otomatis membuat profil
  toko dan satu akun Kasir; email lama melanjutkan akun yang sama tanpa duplikasi.
- Otorisasi dibuka di browser bawaan OS, bukan WebView tertanam. Wajib menggunakan **PKCE S256** dan
  `state` acak untuk mencegah pembajakan/CSRF.
- Redirect loopback lokal bersifat sementara dan ditutup segera setelah otorisasi. Satu consent mencakup
  identitas dan scope Google Drive `drive.file`.
- Google hanya menjadi faktor identitas. Setelah OAuth berhasil, sesi berada dalam **Pending
  Verification** sampai OTP berhasil. Backend/RLS belum membuka data kasir pada tahap ini.

#### Alur status yang tidak boleh dilewati

```text
BELUM LOGIN
  → Google OAuth berhasil
  → profil dibuat/dilanjutkan + perangkat terdaftar sebagai PENDING
  → OTP dikirim
  → OTP benar
  → mfa_verified_at, trusted_at, dan mfa_session_id terisi
  → sesi disimpan di Credential Manager
  → aplikasi kasir terbuka
```

Jika perangkat baru ditolak karena sudah ada tiga perangkat aktif, alurnya menjadi:

```text
PENDING → DEVICE_LIMIT → Kelola Perangkat → cabut perangkat lama
        → Coba Lagi → OTP → VERIFIED/TRUSTED
```

Tidak ada tombol atau parameter yang boleh melompat dari `PENDING` ke `VERIFIED`.

#### Pembuatan dan pemeriksaan OTP

- Edge Function `mfa-otp` membuat **enam angka acak** dengan `crypto.getRandomValues`, bukan angka urut
  atau generator yang mudah ditebak.
- Masa berlaku default **300 detik (5 menit)**. Database hanya menerima TTL 180–300 detik agar tetap
  dalam kebijakan 3–5 menit.
- Kode asli tidak disimpan. Yang disimpan adalah **HMAC-SHA-256** dengan `OTP_PEPPER`, yang terikat pada
  `challenge_id`, `user_id`, `device_id`, dan kode. Tabel tantangan tidak dapat dibaca langsung oleh
  klien anon/authenticated.
- Jalur email memakai alamat akun yang sudah diverifikasi Auth. Jalur WhatsApp dinormalisasi ke format
  internasional dan **hanya boleh menuju nomor resmi yang dikonfigurasi server** (`OTP_WHATSAPP_TO`
  atau `OTP_WHATSAPP_ALLOWED_NUMBERS`). Ini mencegah sesi pending dipakai mengirim OTP ke nomor bebas
  milik orang lain. Layar hanya menampilkan tujuan tersamar.
- Verifikasi dan konsumsi kode berjalan dalam transaksi database dengan penguncian baris. Kode bersifat
  **single-use**; kode baru menginvalidasi kode aktif sebelumnya.
- **Tiga kali salah** menginvalidasi kode aktif. Permintaan berikutnya membutuhkan kode baru setelah
  jeda.
- **Resend cooldown 60 detik** dihitung dari pengiriman terakhir. Maksimal **5 tantangan per 15 menit**
  per pengguna/perangkat. Maksimal 10 baris perangkat pending membantu membatasi penyalahgunaan.
- Edge Function memeriksa JWT Supabase, kecocokan `device_id` pada body dan header, membaca klaim
  `session_id` dari JWT yang sudah divalidasi, serta memanggil fungsi OTP yang hanya boleh dieksekusi
  `service_role`.
- Tantangan dan perangkat sama-sama diikat ke `session_id`. OTP yang dibuat pada sesi pending tidak dapat
  dipakai oleh sesi lain, dan sesi pending tidak dapat membaca data hanya dengan menyalin `device_id`
  perangkat trusted. RLS memeriksa `mfa_session_id = session_id` pada setiap request.
- Service-role key, pepper, dan API key provider hanya berada di Edge Function/Supabase Secrets, tidak
  pernah dikirim ke aplikasi atau disimpan di Git.

#### Lapisan anti-bot dan anti-penyalahgunaan

1. Google/Supabase Auth memeriksa identitas sebelum fungsi OTP dapat dipanggil.
2. JWT tanpa identitas valid ditolak; fungsi challenge tidak dapat dipanggil langsung oleh anon.
3. Cooldown, batas percobaan, TTL, single-use, HMAC, dan rate limit 15 menit membuat kode sulit ditebak
   atau dikirim berulang secara otomatis.
4. Tujuan WhatsApp terikat pada nomor resmi di Supabase Secrets, bukan nomor bebas dari klien. Perubahan
   tujuan oleh pembawa sesi pending ditolak server.
5. Pesan login dan pemulihan tidak membocorkan apakah email terdaftar. Jeda login email/password tetap
   berlaku.
6. Pencatatan audit dilakukan ketika OTP berhasil dan perangkat menjadi trusted. Jangan mencatat kode
   OTP, token, atau rahasia provider dalam log.
7. Rate limit bawaan Supabase Auth harus tetap aktif. Jika terjadi serangan pendaftaran otomatis, CAPTCHA
   atau bot protection dapat ditambahkan pada lapisan Auth yang didukung proyek; CAPTCHA **bukan**
   pengganti OTP dan bukan alasan untuk mematikan RLS.

| Serangan | Pengaman yang berlaku |
|---|---|
| Program mencoba password terus-menerus | Jeda bertahap login, pesan netral, dan rate limit Supabase Auth. |
| Bot membuat akun/profil massal | Rate limit Auth; CAPTCHA/bot protection dapat diaktifkan pada proyek jika diperlukan. |
| Kode OTP ditebak | Enam angka acak, maksimal tiga salah, TTL 5 menit, dan maksimal 5 tantangan per 15 menit per pengguna/perangkat. |
| Kode OTP dipakai ulang | `consumed_at` menandai kode yang sudah berhasil; tantangan juga terikat ke pengguna, perangkat, dan sesi Auth. |
| OTP diminta berulang untuk mengganggu pemilik | Cooldown 60 detik dan batas 15 menit. |
| Penyerang mengganti nomor tujuan WhatsApp | Server hanya menerima `OTP_WHATSAPP_TO` atau nomor resmi dalam `OTP_WHATSAPP_ALLOWED_NUMBERS`. |
| URL callback OAuth dibajak | Browser OS, PKCE S256, `state` acak, pemeriksaan Host loopback, dan server loopback sekali pakai. |
| Token/perangkat tiruan membaca kasir | RLS mewajibkan `device_id` verified+trusted dan `mfa_session_id` sama dengan `session_id` JWT. |
| Service-role key dicuri dari aplikasi | Kunci itu tidak pernah dikirim ke aplikasi; hanya Edge Function/Supabase Secrets yang menyimpannya. |

CAPTCHA tidak otomatis aktif dan tidak disebutkan sebagai syarat go-live pada versi ini. Jika diaktifkan,
uji aplikasi desktop dan aksesibilitasnya. Jangan menganggap CAPTCHA sebagai pengganti OTP, RLS, atau
pembatasan perangkat.

Penyedia email/WhatsApp, biaya, secret, deployment, dan pengujian operasionalnya dijelaskan pada
[Menyiapkan OTP MFA](#7-menyiapkan-otp-mfa-untuk-google-dan-perangkat-baru).
### 6.3 Kredensial dan resume sesi

- Token sesi, refresh token Google, dan `device_id` disimpan di **Windows Credential Manager**, bukan
  file teks atau konfigurasi plaintext.
- Sesi yang masih Pending Verification **tidak disimpan** sebagai sesi aktif di Credential Manager. Token
  hanya berada di memori sementara agar dapat menyelesaikan OTP. Setelah berhasil, barulah sesi verified
  disimpan. Ini mencegah sesi pending hidup kembali setelah aplikasi ditutup.
- Setelah mati listrik, aplikasi melakukan auto-resume langsung ke halaman input terakhir tanpa tertahan
  di Sign In, selama sesi masih sah dan perangkat masih trusted.
- Buffer lokal dienkripsi dengan kunci di Credential Manager dan hanya memuat draf serta workspace.

### 6.4 Batas tiga perangkat secara atomik

1. Setelah login, server memeriksa jumlah perangkat **verified + trusted** dalam transaksi terkunci
   menggunakan advisory lock atau `FOR UPDATE`. Baris pending tidak dihitung sebagai slot aktif.
2. Jika slot kurang dari tiga, perangkat didaftarkan sebagai pending lalu wajib OTP. Setelah OTP benar,
   barulah perangkat dihitung aktif.
3. Jika sudah tiga, login ditolak dan pengguna dibawa ke layar **Slot Perangkat Penuh/Kelola Perangkat**
   yang menampilkan tiga perangkat beserta waktu aktif terakhir.
4. Pencabutan perangkat membebaskan slot dan pengganti boleh **Coba Lagi**, tetapi tetap wajib OTP.
5. Perangkat yang dicabut kehilangan validitas sesi secara real-time; `trusted_at` dan `mfa_verified_at`
   dikembalikan ke `NULL`.
6. Pemeriksaan harus aman terhadap login/verifikasi bersamaan; invariant perangkat aktif trusted tidak
   boleh pernah melebihi tiga.

### 6.5 RLS dan perlindungan token bocor

- Setiap request wajib membawa identitas akun/toko, `device_id` aktif, dan `session_id` Auth yang sama
  dengan sesi yang sudah lolos OTP (`mfa_session_id`).
- Perangkat tidak tercatat, perangkat pending, atau sesi login baru yang belum OTP ditolak membaca maupun
  menulis, meskipun memiliki token valid atau menyalin aplikasi.
- `device_id` bukan rahasia. Karena itu RLS tidak hanya mencocokkan header `x-device-id`, tetapi juga
  mengikatnya ke sesi Auth. Sesi pending yang mengetahui UUID perangkat trusted tetap memperoleh nol
  baris data kasir.
- Log notifikasi juga dilindungi oleh akun dan device sehingga tetap selaras tanpa membuka data toko lain.

### 6.6 Panel profil, Kunci Layar, dan Logout

Panel profil adalah panel, bukan halaman penuh, dan memuat status koneksi, status sinkronisasi draf,
status Drive, informasi akun tunggal, pelepasan slot perangkat, Kunci Layar, dan Logout.

- **Kunci Layar:** overlay buka kunci dengan password/PIN tanpa mengakhiri sesi. Idle-lock otomatis default
  15 menit, minimum satu menit, dan tidak dapat dimatikan.
- **Logout online:** flush draf terakhir ke Supabase dahulu, kemudian akhiri sesi hanya pada perangkat ini,
  bersihkan token lokal dan memori, lalu kembali ke Sign In. Perangkat lain tidak terpengaruh. Status
  trusted perangkat ini dicabut sehingga login berikutnya wajib OTP.
- **Logout offline:** pengguna mendapat konfirmasi untuk menyimpan draf secara lokal; perilaku dan risiko
  lokal harus jelas sebelum keluar.

---

## 7. Hot Exit, draf, dan workspace lintas perangkat

### 7.1 Draf bukan data resmi

Ketikan pada form produk, perubahan harga, transaksi, pembelian, kalkulator, dan diskon hanya berada di
ruang draf. Data tersebut tidak menyentuh tabel transaksi atau stok resmi sampai finalisasi.

- Auto-save berjalan **tanpa error validasi**: harga kosong atau qty nol tetap boleh tersimpan sebagai draf.
- Indikator titik kecil muncul di samping judul tab/halaman yang memiliki perubahan belum final dan hilang
  setelah simpan resmi berhasil.
- Draf hanya dihapus bersamaan dengan keberhasilan simpan resmi.
- Jika mati listrik terjadi di tengah proses simpan, transaksi resmi rollback dan draf tetap utuh.

### 7.2 Auto-save berlapis

- Perubahan pertama-tama ditulis ke buffer lokal sekitar **10 ms secara coalesced**.
- Setelah berhenti mengetik selama **1–2 detik**, salinan draf dikirim ke Supabase dengan debounce.
- Workspace di Supabase membuat isi draf tersedia pada perangkat lain dengan akun sama.
- Setiap draf memiliki **version counter**. Version mismatch tidak boleh menyebabkan overwrite diam-diam;
  pengguna harus mendapat prompt untuk memilih atau merge.

### 7.3 Pemulihan dan fallback

- Workspace mencatat halaman/tab terakhir, ID draf, susunan tab, kolom fokus, dan posisi kursor.
- Aplikasi dibuka ulang langsung pada halaman input terakhir dengan isian, kursor, dan titik belum
  tersimpan, bukan pada beranda.
- Jika halaman tidak dikenali atau draf sudah diproses, fallback adalah halaman utama kasir tanpa error.
- Draf yatim yang sudah posting/batal menjadi sasaran cleaner, tetapi draf aktif dan workspace dilindungi.

---

## 8. Google Drive, rotasi first-open, dan kompaksi

### 8.1 Klasifikasi dan retensi

- Setiap file diberi label tahun buku dan kategori: laporan, invoice, logo, atau aset.
- Logo dan aset tetap merupakan **aset permanen** dan tidak boleh ikut terhapus.
- Retensi dokumen aktif adalah tahun berjalan dan satu tahun buku sebelumnya secara penuh.
- Metadata file disimpan di Supabase; isi dokumen besar disimpan di Drive, bukan sebagai blob Postgres.

### 8.2 Pemicu

Rotasi dan kompaksi dipicu **saat pertama kali aplikasi dibuka secara online pada tahun baru**. Ini bukan
cron kalender tetap. Tanggal, jam, bulan, dan tahun eksekusi adalah waktu nyata saat aplikasi dibuka.
Prosedur server wajib idempoten dan menggunakan lock.

### 8.3 Urutan wajib

1. Jalankan catch-up tutup buku tahunan bila terlewat sehingga LPJ/rekap tahun lalu terbit.
2. **Verifikasi rekap tahun lalu sudah terunggah utuh ke Drive**, termasuk checksum/size yang cocok.
3. Setelah verifikasi berhasil, hapus **permanen**, bukan ke trash, file non-aset dengan tahun buku
   ≤ `tahun_berjalan − 2`. Penghapusan permanen melalui API Drive diperlukan agar kuota langsung lega;
   trash masih menahan data hingga 30 hari.
4. Kompaksikan detail Postgres tahun ≤ current−2 ke arsip Drive CSV/JSON yang terverifikasi, lalu hapus
   baris detail dan simpan saldo awal ringkas per akun per tahun di `year_summaries`.
5. Sambungkan rantai saldo melalui ringkasan tahunan. Laporan tahun terkompaksi menjadi **baca-saja dari
   arsip Drive**.
6. Catat riwayat rotasi berisi tahun, jumlah file, bytes freed, status verifikasi, dan waktu nyata;
   kirim notifikasi.

Verifikasi sebelum penghapusan adalah invariant mutlak. Aset permanen selalu aman.

---

## 9. Cache cleaner otomatis 30 menit

### Sasaran pembersihan

- File sementara cetak/ekspor yang berusia lebih dari 30 menit.
- Cache gambar dan WebView agar berada di bawah batas kecil yang ditetapkan.
- Log diagnostik lama.
- Draf yatim yang sudah posting atau batal.
- Notifikasi yang sudah terbaca lebih dari 30 hari.
- Memori tidak terpakai.

### Yang dilindungi (PROTECTED)

Token sesi, `device_id`, buffer draf Hot Exit aktif, dan catatan halaman/tab terakhir. Cleaner tidak boleh
menyentuh satu pun objek tersebut.

### Perilaku

- Berjalan dengan prioritas rendah setiap 30 menit dan tersedia tombol bersih manual.
- Melewati satu siklus jika aplikasi sedang mencetak nota atau mengunggah Drive.
- File yang terkunci OS/driver dilewati tanpa error dan dicoba lagi pada siklus berikutnya.
- Pengaturan menampilkan waktu bersih terakhir, bytes freed, tombol manual, serta daftar protected
  read-only untuk transparansi.

---

## 10. Kasir, kalkulator, diskon, Lancar/Hutang, dan piutang

### 10.1 Kalkulator dan diskon manual

Kalkulator berada di area transaksi dan menangani jumlah barang, operasi ×/+, subtotal, diskon, dan total
tanpa aplikasi terpisah. Seluruh angka masuk buffer draf Hot Exit.

Diskon hanya diberikan manual oleh Kasir:

- dalam nominal atau persentase;
- per item dan/atau per transaksi;
- mengurangi omzet neto;
- wajib teraudit dengan pengguna, waktu, nilai, dan alasan opsional;
- **tanpa approval**, karena approval hanya untuk aksi destruktif;
- tanpa promo, diskon otomatis, atau loyalty.

### 10.2 Uang diterima dan status pembayaran

Kasir memasukkan uang diterima, memakai pecahan cepat, atau memilih uang pas.

- Jika diterima ≥ total: selisih adalah kembalian dan transaksi **LUNAS**.
- Jika diterima < total: selisih menjadi hutang tertahan. Nol berarti hutang penuh; sebagian berarti
  uang muka/DP.
- Metode dapat berupa Tunai, QRIS, atau Bon/Sebagian sesuai layar pembayaran.

### 10.3 Tiga kartu pendapatan

| Kartu | Definisi |
|---|---|
| Pendapatan Lancar | Kas yang benar-benar masuk pada periode terpilih: pembayaran lunas + uang muka + cicilan diterima. |
| Pendapatan dengan Hutang | Omzet yang sudah diakui tetapi belum dibayar, disertai jumlah nota/pelanggan tanggungan. |
| Total Pendapatan Tercatat | Lancar + Hutang, tanpa double count. |

Cicilan adalah riwayat pelunasan terpisah yang terhubung ke nota asal. Saat cicilan dibayar, **Hutang
berkurang dan Lancar bertambah dengan nominal yang sama**, sementara Total Tercatat tidak berubah.

### 10.4 Piutang/hutang tersatu

Piutang lama milik Pemdes dan hutang pelanggan baru berada dalam satu modul dengan bon terdaftar, uang
muka, cicilan, aging **lancar/1–30/31–60/>60 hari**, pengingat H-3 dan jatuh tempo yang editable, serta
rekap penagihan. Invoice Pemdes F4 tetap tersedia dan dapat dibuka melalui browser OS untuk dibagikan.

---

## 11. Bell Badge dan log notifikasi

- Ikon lonceng berada di sudut atas dengan lencana jumlah belum dibaca.
- Lencana disembunyikan saat nol dan menampilkan `99+` jika jumlahnya lebih dari 99.
- Kejadian baru memicu ayunan singkat, penambahan lencana, dan banner pratinjau berisi judul+ringkasan di
  samping ikon tanpa menutupi area kasir.
- Banner bertahan **tepat empat detik**, dengan cincin/garis hitung mundur tipis.
- Hover menghentikan countdown pada sisa waktu; ketika kursor menjauh, countdown dilanjutkan.
- Banner menutup dengan halus setelah waktunya habis, tetapi **tidak menghapus notifikasi dan tidak
  mengurangi lencana**.
- Klik lonceng membuka panel log terbaru→terlama dan menutup banner jika masih tampil. Panel memuat waktu,
  kategori, status unread, dan tombol tandai semua dibaca.
- Mark-all-read mengosongkan lencana.
- Log terpusat di Supabase dengan perlindungan akun+device sehingga status unread selaras lintas perangkat.

Kejadian yang wajib masuk log: penjualan/pembelian baru (lunas/sebagian/hutang), cicilan yang memindahkan
Hutang→Lancar, pemulihan Hot Exit, status unggah Drive, ringkasan rotasi/kompaksi, hasil cleaner 30 menit,
dan peringatan perangkat baru.

---

## 12. Offline guard

- Banner offline harus muncul jelas dalam target kurang dari dua detik setelah koneksi hilang.
- Semua tombol/prosedur simpan dan posting resmi dikunci.
- Ketikan tetap aman di buffer lokal tanpa validasi final.
- Setelah koneksi pulih, draf disinkronkan dan indikator status diperbarui.
- Offline tidak boleh menghasilkan transaksi resmi lokal yang kemudian disinkronkan sebagai multi-master.

---

## 13. Modul fungsional M1–M24

| Modul | Kebutuhan lengkap |
|---|---|
| **M1 — POS** | Kalkulator dan diskon manual Kasir; grid/pencarian/barcode HID; hold/recall; price override teraudit; shortcut F12/F2/F3/F4/F8/Esc; panduan on-screen dan numpad-friendly; stok negatif diblokir kecuali override berpassword; nota unik dari server sequence dan nomor void tidak pernah dipakai ulang. |
| **M2 — Master produk** | Kode auto-rollover ATK/PR/LB/CT; layanan digital tanpa kode stok; jasa non-stok; satuan dan konversi (1 rim=500); stok minimum dua; barcode Code128; import/export Excel; cetak katalog PDF/Excel; soft-delete. |
| **M3 — Restok dan opname** | Restok tunai tanpa supplier; unggah nota ke Drive; HPP moving average di server; sumber Kas/GoPay/Bank; opname dan Berita Acara; konsumsi kertas fotocopy/print dihitung per lembar. |
| **M4 — Unit khusus** | Banner: P×L×Rp35.000 + desain Rp25.000 + mata ayam×Rp2.000, editable. PLN pascabayar dibulatkan ke atas ke kelipatan Rp500; omzet=layanan+selisih; GoPay dipotong pokok+admin bank. PLN token nominal+admin dan input token 20 digit tanpa pembulatan. Pulsa/e-wallet bermargin Rp2.000; paket data nol; parameter editable per produk. |
| **M5 — Piutang/hutang** | Bon terdaftar, uang muka, cicilan terkait nota asal, aging, pengingat H-3 dan jatuh tempo editable, rekap penagihan, serta invoice Pemdes F4 dalam satu modul tersatu. |
| **M6 — GoPay** | Satu saldo/akun GoPay; top-up dan admin manual (default Rp1.500; promo dua gratis awal bulan hanya keterangan opsional tanpa counter); rekonsiliasi manual terhadap mutasi dan jurnal selisih beralasan. |
| **M7 — Kas dan beban** | Kas dan beban manual berkategori, termasuk 5-311 admin bank/top-up; penerimaan hibah/bunga; setoran dan penarikan modal; transfer Kas↔GoPay↔Bank; kas harian; opname harian dan awal bulan. |
| **M8 — Retur/void** | Alasan wajib, jurnal pembalik, dan bukti RETUR; retur lintas periode dicatat pada periode berjalan dengan referensi nota asal; refund QRIS dicatat manual. |
| **M9 — Aset** | Garis lurus, konvensi bulan penuh, nilai sisa nol; tanah dikecualikan; penyusutan bulanan dan catch-up; pelepasan dengan untung/rugi; daftar aset PDF/Excel. |
| **M10 — Payroll** | CRUD karyawan dengan gaji default Rp500.000, tunjangan, potongan, dan status; unik per karyawan+periode; slip F4; pembayaran manual; jurnal gaji; riwayat. |
| **M11 — Akuntansi/laporan** | Double-entry server; jurnal umum manual beralasan dan teraudit serta tunduk period lock; COA+Tambah Akun dengan tipe+induk→kode otomatis, saldo normal otomatis, dan mengalir ke laporan. Laporan wajib: Rekap Transaksi Bulanan, COA, Neraca, Laba Rugi, Arus Kas, Neraca Saldo, Perubahan Ekuitas, Katalog Barang, plus Jurnal dan Buku Besar. PDF F4, Excel rumus hidup, unggah Drive; tahun terkompaksi baca-saja. |
| **M11b — Manajerial** | Margin per produk/unit, best seller, kartu stok dan valuasi, rekap pembelian, rekap kas per Kasir, daftar aset, rekap GoPay dan rekonsiliasi, serta aging. |
| **M12 — Tutup buku** | Bulanan pukul 23:59 plus catch-up; tahunan 31 Des 23:59→grace 1 Jan 00:00–01:00 untuk input susulan teraudit→pukul 01:00 kunci dan LPJ terbit. Jika aplikasi tertutup/offline, catch-up berurutan saat pertama dibuka dengan timestamp nyata. Rantai saldo dan rekalkulasi reopen; opname awal bulan dengan selisih beralasan; Berita Acara Tutup Buku F4 terarsip; rotasi/kompaksi first-open. |
| **M13 — Arsip Drive** | Nota restok, bukti top-up, bukti pajak, dan bukti lapor diberi tag tahun+kategori; metadata di Supabase; dokumen tidak dilampirkan ke LPJ. |
| **M14 — Pajak** | 0,5%×omzet bulanan otomatis di server: Dr 5-601/Cr 2-202; tampilkan omzet setelah pajak dan laba setelah pajak; pembayaran manual dengan tanggal lapor, BPE/NTPN, dan bukti Drive; akumulasi 12 bulan=Σ12; checklist Coretax berupa Neraca+LR F4 tanpa logo. |
| **M15 — Bagi hasil** | Tier omzet bulanan <Rp4 juta=1%, ≥Rp4 juta=10%, nol=0; editable; accrual Dr 5-701/Cr 2-201; bayar manual; approval password; rekap tahunan; berdasarkan kesepakatan Pemdes tanpa Perdes. |
| **M16 — LPJ** | Bundel F4: 12×(Laba Rugi+Neraca), Rekap Pajak 12 bulan, Rekap Bagi Hasil 12 bulan, serta LR dan Neraca tahunan; total 28 halaman; tanpa cover/pengesahan/daftar isi/bukti; terbit 1 Jan pukul 01:00 atau saat catch-up; unggah Drive. |
| **M17 — Cetak** | Enam struk 58 mm sesuai Lampiran D, invoice F4, slip F4; DUPLIKAT dan log; dua jenis printer dan tes; antrean lokal persisten dengan retry; temp dibersihkan cleaner 30 menit. |
| **M18 — Sistem/Pengaturan** | Profil dan logo satu sumber, logo Drive sebagai aset permanen; tema terang/gelap; About versi+changelog; Template Teks editable teraudit; QRIS statis upload tervalidasi, toggle, preview 220; mode latihan dengan purge server; ambang notifikasi editable termasuk deposit tipis Rp50.000; Akun & Password untuk satu Kasir. |
| **M19** | Auth, perangkat, dan sesi sesuai bagian keamanan. |
| **M20** | Hot Exit dan workspace sesuai bagian Hot Exit. |
| **M21** | Rotasi Drive first-open, verifikasi, dan kompaksi sesuai bagian Drive. |
| **M22** | Cache cleaner otomatis 30 menit sesuai bagian cleaner. |
| **M23** | Bell Badge empat detik dan log Supabase sesuai bagian notifikasi. |
| **M24** | Offline guard: banner, kunci simpan/posting, draf lokal aman, dan sync setelah pulih. |

---

## 14. Aturan bisnis BR-01–BR-44

| ID | Aturan |
|---|---|
| BR-01 | Jam layanan 00:00–23:59 tanpa shift atau label di luar jam. |
| BR-02 | HPP menggunakan moving average. |
| BR-03 | Penyusutan garis lurus, bulan penuh, nilai sisa nol; tanah dikecualikan. |
| BR-04 | Tidak ada surcharge QRIS; admin GoPay dicatat manual. |
| BR-05 | Omzet=pendapatan usaha neto diskon manual (4-1xx+4-2xx+4-201); pokok PPOB dan 4-900 bukan omzet pajak/bagi hasil. |
| BR-06 | Stok minimum dua. |
| BR-07 | Rantai saldo wajib tersambung dan reopen memicu rekalkulasi. |
| BR-08 | Saldo awal wizard=setoran modal, Dr aset/Cr 3-101, termasuk subledger; anti double-count saat import. |
| BR-09 | Pembulatan ke atas kelipatan Rp500 hanya untuk PLN pascabayar. |
| BR-10 | Pajak=0,5%×omzet bulanan, dibulatkan ke rupiah terdekat. |
| BR-11 | Bagi hasil memakai tier 1%/10%/0 dari omzet bulanan, rupiah terdekat. |
| BR-12 | Margin per produk editable. |
| BR-13 | Semua beban manual kecuali pajak. |
| BR-14 | Nomor nota unik dan tidak dapat digunakan ulang. |
| BR-15 | Konsumsi kertas fotocopy/print per lembar; tinta/toner/material banner merupakan beban manual; jasa non-stok. |
| BR-16 | Penyusutan memakai konvensi bulan penuh. |
| BR-17 | Payroll unik per karyawan dan periode. |
| BR-18 | Reset akun melalui email. |
| BR-19 | Template teks editable dan teraudit. |
| BR-20 | QRIS statis tervalidasi, memiliki toggle dan preview. |
| BR-21 | Draf≠resmi; auto-save tanpa validasi. |
| BR-22 | Buffer lokal sekitar 10 ms dan coalesced; debounce remote 1–2 detik. |
| BR-23 | Draf hanya terhapus saat simpan resmi sukses; mati listrik saat simpan menyebabkan rollback dan draf utuh. |
| BR-24 | Restore halaman/tab/fokus/kursor terakhir; fallback ke kasir. |
| BR-25 | Offline menampilkan banner, mengunci simpan/posting, dan menjaga draf lokal tetap aman. |
| BR-26 | Maksimal tiga perangkat per toko dengan cek atomik; perangkat keempat ke Kelola Perangkat; cabut membebaskan slot; sesi tercabut invalid real-time. |
| BR-27 | RLS mewajibkan akun dan device aktif. |
| BR-28 | Token/refresh/device di Credential Manager; auto-resume. |
| BR-29 | Logout flush draf dahulu; sesi hanya pada perangkat ini; token dan memori dibersihkan. |
| BR-30 | Rotasi Drive first-open online tahun baru dengan waktu nyata; verifikasi rekap tahun lalu sebelum hapus permanen non-aset ≤ current−2; aset permanen aman. |
| BR-31 | Cleaner 30 menit memiliki sasaran dan protected list; skip saat cetak/unggah dan file terkunci; transparan. |
| BR-32 | Kalkulator masuk draf; diterima≥total menjadi lunas+kembalian; di bawah total menjadi hutang penuh/DP. |
| BR-33 | Lancar=kas masuk periode (lunas+DP+cicilan); Hutang=omzet tertahan+count; Total=Lancar+Hutang tanpa double count; cicilan memindahkan Hutang→Lancar dengan nominal sama. |
| BR-34 | Bell menyembunyikan nol/`99+`, berayun, banner empat detik+countdown, hover pause/resume, auto-hide tetap unread, klik membuka log+menutup banner, dan mark-all-read. |
| BR-35 | Log Supabase selaras lintas perangkat. |
| BR-36 | Password minimal sepuluh karakter; error netral; jeda bertahap. |
| BR-37 | Google OAuth melalui browser OS dengan PKCE+state; loopback ditutup setelahnya; satu consent identitas+`drive.file`. |
| BR-38 | Kompaksi first-open tahun ≤ current−2 ke Drive terverifikasi, lalu hapus baris Postgres dan simpan `year_summaries`; tahun lama baca-saja. |
| BR-39 | Diskon hanya manual Kasir nominal/% per item dan transaksi, mengurangi omzet neto, cukup teraudit, tanpa diskon otomatis. |
| BR-40 | Jadwal/prosedur server memakai WIB; catch-up memakai timestamp nyata. |
| BR-41 | Version counter draf; konflik memunculkan prompt pilih/merge. |
| BR-42 | Peran tunggal Kasir, satu akun per toko dengan kewenangan penuh; struk Ksr; tanpa role/sub-akun lain. |
| BR-43 | Approval password hanya untuk aksi destruktif: void besar, hapus master, buka periode, override stok negatif. |
| BR-44 | Google Sign Up/Sign In memakai satu tombol; sesi pending terkunci sampai OTP. OTP enam angka acak, TTL 3–5 menit, hanya HMAC hash, sekali pakai, tiga salah menginvalidasi, dan resend cooldown 60 detik. Hanya perangkat verified+trusted yang dihitung aktif, maksimal tiga. |

---

## 15. Kebutuhan nonfungsional

- Operasi inti online dan posting membutuhkan jaringan.
- Startup <5 detik; ketikan→buffer ≤10 ms; debounce remote 1–2 detik; banner offline <2 detik.
- Hot Exit memulihkan halaman dan kursor; data/tab/draf/notifikasi identik lintas perangkat.
- Batas tiga perangkat atomik; RLS akun+device; kredensial di Credential Manager.
- Kuota gratis aman: DB kecil, dokumen Drive, rotasi first-open, kompaksi, cleaner, dan pagination;
  retensi Drive current+previous.
- Cleaner 30 menit melindungi objek protected; Bell empat detik presisi dengan hover pause.
- Transaksi resmi atomik di server.
- Audit append-only dengan hash-chain dan verifikasi.
- Printer offline detection, antrean persisten, dan retry.
- Shortcut, undo, serta toast “Urungkan” selama lima detik; F4 konsisten.
- Kompresi gambar sehingga LPJ idealnya ≤±50 MB.
- Kapasitas minimal 5.000 produk dan 500 transaksi per hari.
- Tersedia panduan manual SmartScreen serta changelog/About.

---

## 16. Metrik dan invarian QC

### 16.1 Definisi metrik

| Metrik | Definisi |
|---|---|
| Omzet | Pendapatan usaha neto diskon manual dari 4-1xx + 4-2xx + 4-201. |
| Pendapatan Lancar periode | Σ kas masuk dari lunas + DP + cicilan. |
| Pendapatan dengan Hutang | Σ omzet yang diakui tetapi belum dibayar + count nota/pelanggan. |
| Total Tercatat | Lancar + Hutang. |
| Kas Laci | Saldo kas tunai. |
| Saldo GoPay | Saldo akun GoPay tunggal. |
| Perubahan dibanding kemarin | Perbandingan persentase dengan guard pembagi nol. |
| Unit terlaris | Argmax omzet. |
| Margin | `(harga − HPP snapshot) / harga`. |
| Valuasi | Σ qty × HPP. |
| Aging | Hari ini − jatuh tempo. |
| Pajak | `round(0,005 × omzet)`. |
| PADes/bagi hasil | `tier × omzet`. |
| Saldo akun | Σ(debit − kredit) sesuai saldo normal. |

### 16.2 Invariant wajib

| ID | Invariant |
|---|---|
| I1 | Setiap jurnal memiliki Σdebit=Σkredit. |
| I2 | Neraca dan Neraca Saldo balance. |
| I3 | Rantai saldo antartahun/periode tersambung. |
| I4 | Akumulasi tahunan=Σ12 bulan. |
| I5 | Nomor nota unik. |
| I6 | Subledger sama dengan General Ledger. |
| I7 | Snapshot HPP pada item penjualan immutable. |
| I8 | Audit hash-chain terverifikasi. |
| I9 | Drive selalu verify-before-delete. |
| I10 | Period lock menolak tulis kecuali reopen/grace resmi. |
| I11 | Stok≥0 kecuali override berpassword yang teraudit. |
| I12 | Payroll unik. |
| I13 | Draf tidak pernah menjadi data resmi sebelum finalisasi. |
| I14 | Perangkat aktif≤3. |
| I15 | Rotasi selalu verify-before-delete. |
| I16 | Cleaner tidak menyentuh protected. |
| I17 | Lancar+Hutang=Total tanpa double count. |
| I18 | Bell unread konsisten lintas perangkat. |
| I19 | Version counter mencegah overwrite draf. |
| I20 | Hanya satu akun per toko, peran Kasir, label struk Ksr. |
| I21 | Diskon hanya manual Kasir, mengurangi omzet neto, dan teraudit. |
| I22 | Kompaksi hanya setelah arsip terverifikasi dan `year_summaries` tersedia. |

---

## 17. Roadmap P1–P21 dan gate

| Tahap | Deliverable |
|---|---|
| P1 | Scaffold, skema Supabase, RLS, dan klien. |
| P2 | Auth Google/email, Credential Manager, dan batas tiga perangkat. |
| P3 | Hot Exit draf dan workspace. |
| P4 | Onboarding, COA, dan saldo awal subledger. |
| P5 | Mesin jurnal server dan Tambah Akun. |
| P6 | POS, kalkulator, diskon manual, dan hold. |
| P7 | Pembayaran lunas/sebagian/hutang, pembulatan, dan margin. |
| P8 | Enam struk, print lokal, dan temp. |
| P9 | GoPay, beban manual, dan penerimaan lain. |
| P10 | Persediaan dan opname. |
| P11 | Piutang/hutang tersatu, cicilan, dan invoice F4. |
| P12 | Delapan laporan, Excel, dan unggah Drive. |
| P13 | Tutup buku, grace, dan catch-up. |
| P14 | Pajak, bagi hasil, LPJ, dan Drive. |
| P15 | Aset dan payroll. |
| P16 | Rotasi Drive first-open, verifikasi, dan kompaksi. |
| P17 | Cache cleaner. |
| P18 | Bell Badge dan log sync. |
| P19 | UI shell, kartu dashboard, banner offline, Kunci Layar, panel logout, Kelola Perangkat. |
| P20 | Hardening, installer, manual, dan UAT online. |
| P21 | Google Sign Up/Sign In satu tombol, OTP MFA, trusted device, RLS pending gate, dan panduan penyedia email/WhatsApp. |

Sebelum lanjut atau beroperasi, wajib lulus Q1–Q13 dan gate bisnis: balance, rantai saldo, pajak, tier,
LPJ, struk 32 kolom, printer ganda, installer pada PC bersih, serta OTP MFA/trusted device. Tahap tidak
boleh dilompati.

---

## 18. Daftar uji QC Q1–Q13

| ID | Skenario dan hasil wajib |
|---|---|
| Q1 | Mati listrik tanpa UPS saat setengah form/kalkulator terisi dan kolom wajib masih kosong→putus paksa→buka ulang harus mendarat di halaman input terakhir dengan nilai, kursor, dan titik belum tersimpan utuh, tanpa error validasi. |
| Q2 | Dua perangkat identik untuk data/tab/draf/notifikasi; login keempat ditolak server dan menuju Kelola Perangkat; setelah cabut, pengganti wajib OTP lalu boleh masuk. |
| Q3 | Jaringan putus→banner muncul, simpan terkunci, dan ketikan tetap aman di buffer lokal sampai pulih. |
| Q4 | Simulasi first-open online pada 2028→rekap 2027 diverifikasi terunggah dahulu, baru non-aset ≤2026 dihapus permanen; logo/aset tetap utuh; waktu eksekusi adalah waktu nyata saat dibuka. |
| Q5 | Cleaner 30 menit otomatis dan manual mengurangi sampah tanpa menghapus draf aktif, token, atau `device_id`. |
| Q6 | Skenario lunas, sebagian, hutang penuh, dan beberapa cicilan menghasilkan kartu Lancar/Hutang tepat serta total tidak double count. |
| Q7 | Bell berayun, lencana +1, banner tepat empat detik dengan hover-pause lalu resume saat keluar, banner hilang tetapi pesan tetap utuh di log. |
| Q8 | Konflik draf dua perangkat memicu version mismatch→prompt pilih/merge, bukan overwrite. |
| Q9 | Logout offline melakukan flush/konfirmasi simpan lokal dan tidak mengganggu sesi perangkat lain. |
| Q10 | Token bocor ditambah perangkat tak terdaftar→seluruh baca/tulis ditolak oleh RLS. |
| Q11 | Kompaksi tahun ≤ current−2 mengarsipkan ke Drive secara terverifikasi, menghapus baris Postgres, menyambungkan `year_summaries`, membuat laporan lama baca-saja, dan menjaga rantai saldo benar. |
| Q12 | Diskon manual nominal/% per item dan transaksi mengurangi omzet neto serta teraudit; tanpa diskon otomatis dan tanpa approval—approval hanya untuk aksi destruktif lain. |
| Q13 | Google satu tombol membuat/melanjutkan profil; sesi pending ditolak RLS sampai OTP benar. JWT pending yang dipasangkan dengan `device_id` trusted juga ditolak melalui pengikat `session_id`. TTL 5 menit, single-use, tiga salah, cooldown 60 detik, trusted device, dan batas tiga perangkat diuji. |

Hasil pengujian harus dilaporkan apa adanya. Kegagalan ditindaklanjuti dengan perbaikan targeted, bukan
ditutupi atau dilewati ke tahap berikutnya.

---

## 19. Go-live, sign-off, dan maintenance

### Checklist go-live

- Data latihan sudah di-purge dari server.
- Saldo awal dan subledger balance.
- Profil dan logo sudah diset; logo tersimpan sebagai aset permanen Drive.
- Drive terhubung dan rotasi/kompaksi sudah teruji.
- Printer thermal dan F4 lulus tes.
- Batas perangkat, cleaner, Bell, dan Hot Exit sudah teruji.
- Tier serta tarif sudah dikonfirmasi.
- Manual dibaca dan sign-off dilakukan.

| Peran | Nama | Tanggal | Tanda tangan |
|---|---|---|---|
| Pengelola BUMDes (Ketua) |  |  |  |
| Kasir (operator) |  |  |  |
| Pengembang/AI operator |  |  |  |

### Maintenance

- Uji rotasi/kompaksi first-open dengan simulasi tahun baru.
- Uji Hot Exit secara berkala.
- Pantau kuota Supabase dan Drive.
- Perbarui changelog setiap versi.
- Perubahan aturan dilakukan dengan memperbarui dokumen terlebih dahulu, kemudian prompt targeted.

---

## 20. Pemetaan jurnal double-entry

| Transaksi | Debit | Kredit |
|---|---|---|
| Pembukaan saldo awal termasuk subledger | 1-100/1-101/1-105/1-110/1-200/1-210/1-220 | 3-101 “Setoran Saldo Awal” |
| Penjualan tunai/QRIS/bon | 1-100/1-101/1-110 | 4-1xx per unit, neto diskon manual |
| HPP penjualan | 5-100 | 1-200 |
| PLN pascabayar | 1-100 sebesar total bulat | 1-101 pokok+admin bank + 4-201 layanan+selisih |
| PLN token/pulsa/paket data/e-wallet | 1-100 nominal+admin | 1-101 nominal + 4-2xx margin; paket data nol |
| Top-up GoPay | 1-101 | 1-100/1-105 |
| Admin top-up/bank manual | 5-311 | 1-100/1-101/1-105 |
| Transfer GoPay↔Bank↔Kas | 1-105/1-100 | 1-101/1-100 |
| Restok tunai | 1-200 | 1-100/1-101/1-105 |
| Adjust stok rugi | 5-200 | 1-200 |
| Beban manual | 5-3xx/5-900 | 1-100/1-101/1-105 |
| Hibah/bunga | 1-100/1-105 | 4-900 |
| Sewa>1 periode/amortisasi | 1-130 / 5-307 | 1-100 / 1-130 |
| Beli aset/penyusutan | 1-210/1-220 / 5-309 | 1-100 / 1-290 |
| Pelepasan aset | 1-100+1-290, dan 5-900 bila rugi | 1-210/1-220, dan 4-900 bila untung |
| Setoran/penarikan modal | 1-100 / 3-200 | 3-101 / 1-100 |
| Gaji | 5-301 | 1-100/1-105 |
| Pajak 0,5% bulanan otomatis | 5-601 | 2-202 |
| Bayar pajak manual | 2-202 | 1-100/1-105 |
| Bagi hasil accrual | 5-701 | 2-201 |
| Bayar PADes | 2-201 | 1-100/1-105 |
| Cicilan pelunasan | 1-100/1-101/1-105 | 1-110 |
| Retur/void | Pembalikan penjualan dan HPP | Kas/piutang/GoPay + persediaan |
| Selisih opname | 5-900 jika kurang / 4-900 jika lebih | 1-100 |
| Tutup buku | 4-xxx→3-900→3-300 | 5-xxx→3-900 |

Saldo akun selalu merupakan turunan dari `journal_lines`; transaksi resmi dan jurnalnya harus atomik.

---

## 21. COA default

### Aset

- **1-100** Kas Tunai
- **1-101** Saldo GoPay tunggal
- **1-105** Bank
- **1-110** Piutang
- **1-130** Dibayar di Muka
- **1-200** Persediaan
- **1-210** Tanah/Bangunan; tanah tidak disusutkan
- **1-220** Aset Tetap Lain
- **1-290** Akumulasi Penyusutan, akun kontra

### Kewajiban

- **2-101** Hutang Lancar
- **2-201** Utang PADes
- **2-202** Utang Pajak
- **2-301** Hutang Jangka Panjang

### Ekuitas

- **3-101** Modal Disetor
- **3-200** Penarikan Modal/Distribusi Laba
- **3-300** Laba Ditahan
- **3-900** Ikhtisar Laba sementara

### Pendapatan

- **4-1xx** pendapatan per unit
- **4-201** jasa PLN
- **4-2xx** margin digital
- **4-900** lain-lain, bukan omzet pajak/bagi hasil

### Beban

- **5-100** HPP
- **5-200** kerugian persediaan
- **5-301** gaji
- **5-302** ATK
- **5-303** konsumsi
- **5-304** transport
- **5-305** listrik/air sendiri
- **5-306** internet
- **5-307** sewa
- **5-308** perawatan
- **5-309** penyusutan
- **5-310** perlengkapan
- **5-311** admin bank/top-up
- **5-601** pajak
- **5-701** bagi hasil
- **5-900** lain-lain

Akun baru melalui **Tambah Akun** harus memilih tipe dan induk, memperoleh kode otomatis dan saldo normal
otomatis, serta mengalir ke laporan sesuai tipe/induknya.

---

## 22. Laporan F4, Excel, SPT, dan LPJ

### 22.1 Tata letak F4 profesional

- Ukuran F4 **215×330 mm**, margin 15/20/15/15 mm.
- Font Arial: tubuh 10 pt, judul 12 pt bold, catatan 9 pt italic; angka tabular rata kanan dan negatif
  dalam kurung.
- Indentasi 0/5/10 mm. Kepala empat baris di tengah: entitas→judul uppercase→periode→“(Disajikan dalam
  Rupiah, kecuali dinyatakan lain)”.
- Kolom Uraian, Referensi 15 mm, periode kini 30 mm, dan pembanding 30 mm dengan toggle.
- Dot leader aktif pada Neraca dan Laba Rugi.
- Garis tunggal 0,75 pt di atas subtotal dan garis ganda 1,5 pt di bawah total akhir.
- PDF selectable dan memiliki bookmark. Tahun terkompaksi diberi badge arsip dan dibaca sebagai arsip.

### 22.2 Struktur setiap laporan

- **Laba Rugi:** pendapatan per unit→OMZET→HPP→Laba Kotor→beban manual→jumlah beban→Laba Usaha→pos
  lain→Sebelum Pajak→Pajak 0,5%×OMZET→**LABA BERSIH SETELAH PAJAK** bergaris ganda→informasi bagi
  hasil→laba ditahan.
- **Neraca:** Aset Lancar (Kas & Setara = 1-100+1-101+1-105, Piutang, Persediaan, Dibayar di Muka)→Aset
  Tidak Lancar (aset tetap dan akumulasi penyusutan dalam kurung)→JUMLAH ASET. Liabilitas (lancar
  2-101+2-201+2-202; jangka panjang 2-301)→Ekuitas (3-101, (3-200), 3-300, laba berjalan)→JUMLAH
  LIABILITAS+EKUITAS disertai badge balance.
- **Arus Kas:** operasi/investasi/pendanaan, rantai saldo, dan rekonsiliasi.
- **Perubahan Ekuitas:** matriks.
- **Neraca Saldo:** debit=kredit.
- **Jurnal & Buku Besar:** saldo berjalan dan filter.
- **Rekap Transaksi Bulanan:** per hari/unit dengan kolom pajak dan bagi hasil.
- **Katalog Barang:** kode/nama/kategori/satuan/HPP/harga/stok/minimum/barcode.
- Tanda tangan memakai tempat+tanggal dari profil, **Kasir | Ketua**, ruang 25 mm, dan stempel opsional.
- Versi SPT tidak memakai logo atau kop.

### 22.3 Excel

Excel harus memiliki rumus hidup antar-sheet, format angka `#.##0`, header proteksi, dan freeze pane.
Laporan dapat diunggah ke Drive dan tahun terkompaksi dibaca dari arsip secara read-only.

### 22.4 LPJ dan SPT

- LPJ F4 terdiri dari 12×(Laba Rugi+Neraca) = 24 halaman, Rekap Pajak 12 bulan = satu halaman, Rekap
  Bagi Hasil 12 bulan = satu halaman, serta Laba Rugi dan Neraca tahunan = dua halaman: **total 28 halaman**.
- Tidak ada cover, pengesahan, daftar isi, atau lampiran bukti.
- LPJ terbit 1 Januari pukul 01:00 atau melalui catch-up dan diunggah ke Drive.
- Checklist Coretax menggunakan Neraca dan Laba Rugi F4 tanpa logo; pajak dan bagi hasil tahunan harus
  sama dengan jumlah 12 bulan.

---

## 23. Enam struk thermal 58 mm

### Kepala bersama

Lebar 58 mm, 32 kolom, Font A 12×24, logo raster di tengah. Urutan kepala: logo→“BUMDES BANYU BENING”→
alamat→telepon→garis putus→No TRX+tanggal | `Ksr : <nama akun>`+jam→garis putus. Cetak ulang selalu diberi
label **DUPLIKAT** dan dicatat dalam log.

| No | Struk | Isi wajib |
|---|---|---|
| 1 | **Penjualan** | Item wrap≤32 kolom, harga×qty+satuan, subtotal kanan; diskon manual per item/transaksi tampil; kiri kebijakan retur sekitar 16 kolom; kanan TOTAL tinggi-ganda, metode, dan KEMBALI; footer terima kasih. |
| 2 | **Tagihan Listrik** | IDPEL, NAMA, TRF DAYA, TAGIHAN, PEMAKAIAN, BL TH, ADM BANK, BIAYA LYN, DENDA→TOTAL BAYAR tinggi-ganda dan “(dibulatkan ke kelipatan Rp500)”; footer dua baris berisi klaim PLN dan “Bukti pembayaran loket BUMDes Banyu Bening”; terima kasih. |
| 3 | **Token Listrik** | IDPEL, NAMA, TRF DAYA, NOMINAL, BIAYA LYN→TOTAL BAYAR; bagian “--- TOKEN ---” dan token 20 digit **tinggi-ganda tetapi lebar normal**, 24 karakter dalam satu baris; footer dua baris; terima kasih. |
| 4 | **Pulsa** | NO HP, PEMBELIAN, NOMINAL, BIAYA LYN→TOTAL BAYAR; “Mohon konfirmasi jika pulsa telah masuk”; terima kasih. |
| 5 | **Paket Data** | NO HP, PEMBELIAN wrap, NOMINAL, BIAYA LYN Rp0→TOTAL BAYAR; “Mohon konfirmasi jika paket telah masuk”; terima kasih. |
| 6 | **Top Up E-Wallet** | E-WALLET, NO AKUN, NOMINAL, BIAYA LYN→TOTAL BAYAR; “Mohon konfirmasi jika saldo telah masuk”; terima kasih. |

---

## 24. Invoice dan slip gaji F4

### Invoice F4 berlogo

- Kepala kiri: logo 25 mm, nama 14 pt, alamat/telepon/email 9 pt.
- Kepala kanan: INVOICE 24 pt, Referensi, Tanggal, Jatuh Tempo, dan Status pill.
- Garis 1 pt; INFO PERUSAHAAN dan TAGIHAN UNTUK 10 pt bold dengan garis bawah 0,75 pt.
- Tabel dengan header gelap teks putih 9 pt: No 8 mm/Kode 30 mm/Nama 72 mm/QTY 15 mm/Harga 25 mm/Total
  25 mm.
- Blok total di kanan selebar 60 mm: Subtotal, Diskon, Total, Terbayar, dan Sisa bold merah.
- Kiri: Keterangan dan Syarat bernomor. Kanan: tempat+tanggal, nama bold, ruang 20 mm, “Stempel BUMDes”,
  dan “( Pengurus BUMDes )”.
- Editor layar memakai split 40/60 dengan pratinjau F4 live serta aksi unduh, cetak, dan kirim WhatsApp
  melalui browser OS.

### Slip gaji F4

- Logo 20 mm, nama 12 pt, alamat 9 pt.
- Judul “SLIP GAJI KARYAWAN” 12 pt dengan garis bawah dan periode.
- Informasi dua kolom; tabel tiga kolom 20/90/40 mm untuk PENGHASILAN dan POTONGAN, dengan potongan
  dalam kurung merah.
- TOTAL DITERIMA 10 pt dalam kotak 1 pt; Terbilang 9 pt italic.
- Tanda tangan Kasir | Penerima dengan ruang 25 mm; footer 8 pt.

---

## 25. Design system

### 25.1 Warna wajib

| Fungsi | Warna |
|---|---|
| Primary/sky | `#0EA5E9`, hover `#0284C7` |
| Navy sidebar/topbar | `#0C4A6E` |
| Hold/siaga | yellow `#FACC15` |
| Warning | amber `#F59E0B` |
| Sukses | green `#22C55E`, teks `#15803D` |
| Bahaya | red `#EF4444`, teks `#B91C1C` |
| QRIS | teal `#14B8A6` |
| Pajak/LPJ | violet `#8B5CF6` |
| Netral | paper `#F5F9FC`, kartu `#FFFFFF`, border `#E2E8F0`, ink `#0F172A`, slate `#64748B` |
| Dark | background `#0B1220`, kartu `#101A2C`, border `#243247`, teks `#E6EEF7` |

Palet sky/yellow/green/red wajib hadir pada setiap layar. Kontras minimum 4,5:1. Tidak boleh memakai CDN
atau font remote; semua aset bersifat lokal.

### 25.2 Tipografi dan dimensi

- Inter: dasar 14, judul 20 semibold, subjudul 12, label tabel 11 uppercase, isi tabel 13; angka tabular.
- Grid 8 px, gap 16, padding kartu 16.
- Radius kartu 8, tombol 6 (auth 8), pill 9999, input 6 (auth 8); bayangan lembut.
- Topbar tinggi 56; sidebar lebar 240 navy, item 38, ikon 16, dan garis aktif kiri 3 px sky.
- Footer: “Jam 00:00–23:59 · Tutup Buku Akhir Bulan 23:59”.

### 25.3 Komponen dan status

- Tombol primary sky tinggi 36 (auth 44), secondary, outline, danger, success, dan hold yellow.
- Pill: LUNAS-Tunai hijau, LUNAS-QRIS teal, BON-PIUTANG kuning, VOID merah, Habis merah, Sisa n amber,
  Unpaid merah, Paid hijau.
- KPI memiliki border kiri empat aksen dan sparkline. Grafik memakai enam hue, label langsung, serta
  sumbu/bulan dinamis.
- Tabel: header `#F5F9FC`, baris 44, pagination.
- Modal 420/560 dengan overlay `rgba(15,23,42,.45)` dan Esc untuk menutup.
- Toast kanan bawah dengan Urungkan lima detik; tersedia empty/loading/error inline.
- State global mencakup offline banner+kunci simpan, titik Hot Exit, Bell empat detik, overlay Kunci
  Layar, lockout banner, grace banner, badge periode terkunci, dark mode, ring validasi merah, konfirmasi
  destruktif+approval password, input diskon manual Kasir, dan badge peran Kasir.

---

## 26. Spesifikasi layar L01–L25

Ukuran acuan 1366×768 dengan sidebar 240 dan topbar 56.

| ID | Layar dan spesifikasi |
|---|---|
| **L01 Sign In** | Split 50:50; kiri form 440, logo 40, heading 26, sub 13, Google full-width, divider “atau”, email+password tinggi 44 radius 8 dengan toggle mata, “Lupa password?” sky, error netral inline 12 merah, banner jeda bertahap, tautan Sign Up, footer v4.0 © 2026. Kanan gradasi sky→navy dengan tiga chip: 100% Online, LPJ Otomatis, Struk 58mm. Tanpa akun demo. |
| **L01-A OTP** | Kartu verifikasi setelah Google/login: pilihan email/WhatsApp, tujuan tersamar, input enam angka, hitung mundur 5 menit, resend dengan cooldown 60 detik, tombol Verifikasi & Buka Kasir, dan Ganti Akun. Tiga salah menonaktifkan input sampai kode baru diminta. |
| **L02 Sign Up** | Form kiri: nama toko, email, password min 10+meter, konfirmasi, info verifikasi email, Google satu langkah, dan tautan Sign In. Setelah daftar email→layar verifikasi. |
| **L03 Verifikasi/Reset** | Kartu center untuk status verifikasi, form reset email, atau form password baru min 10. |
| **L04 Kelola Perangkat** | Kartu center berisi maksimal tiga perangkat: nama komputer, device_id pendek, waktu aktif terakhir, badge “perangkat ini”; Cabut merah+konfirmasi; catatan slot penuh; setelah cabut dapat lanjut masuk. |
| **L05 Panel Profil** | Status koneksi+sync draf, Drive, lepas slot, Kunci Layar, Logout merah; info akun tunggal berisi nama, email, peran Kasir, status Drive/perangkat. |
| **L06 Kunci Layar** | Overlay navy blur, logo, password/PIN, tombol Buka Kunci sky; sesi tetap hidup. |
| **L07 Onboarding** | Stepper Profil→COA & Saldo Awal subledger→Tes printer & QRIS→Hubungkan Drive→Data latihan opsional→Ringkasan. Tidak balance→blokir. |
| **L08 Dashboard** | Empat KPI utama: Pendapatan Lancar hijau, Pendapatan dengan Hutang kuning, Total Tercatat sky, Kas Laci navy. KPI sekunder: Saldo GoPay, Piutang outstanding, Omzet hari ini, Stok rendah. Grafik enam bulan dinamis+label langsung; kartu restok; tabel transaksi terakhir; kartu Lancar/Hutang dapat diklik untuk rincian. |
| **L09 POS+Kalkulator+Diskon** | Kiri 70%: grid produk 120×110, pencarian, chip kategori. Kanan 30%: keranjang dan kalkulator qty, ×/+, subtotal, diskon manual nominal/% per item dan transaksi, total; uang diterima, pecahan cepat, uang pas; kembalian otomatis atau hutang tertahan; Hold F3 kuning, Batal Esc merah, BAYAR F2 hijau; titik belum disimpan; panduan shortcut; numpad-friendly; topbar `Kasir: <nama>`. |
| **L10 Modal Bayar** | Lebar 420; tab Tunai/QRIS/Bon-Sebagian; Tunai diterima+kembali; QRIS QR 220+konfirmasi; Bon/Sebagian pelanggan, jatuh tempo, uang muka; ringkasan Lancar vs Hutang live; Simpan & Cetak hijau. |
| **L11 Hold/Recall** | Drawer 360 berisi daftar hold+Recall/Hapus; empty state saat kosong. |
| **L12 Katalog** | Tab filter; tabel Kode/Nama dengan thumbnail/Kategori/Stok atau “Jasa”/HPP/Harga Jual/Aksi; Import/Export Excel; Cetak Katalog; pagination; soft-delete; pill stok. |
| **L13 Produk/Restok/Opname** | Modal 560 atau halaman; field lengkap+unggah nota Drive; preview HPP; opname sistem vs fisik+alasan→jurnal+Berita Acara. |
| **L14 Riwayat** | Toolbar filter+Export; tabel dengan VOID strikethrough; drawer 380 untuk rincian+jurnal+Cetak Ulang DUPLIKAT/Retur/Void; toast undo. |
| **L15 Piutang/Hutang+Invoice** | Daftar aging dan riwayat cicilan terkait nota asal; editor split 40/60 dengan pratinjau F4 live+Unduh/Cetak/Kirim WhatsApp melalui browser OS; cicilan memindahkan Hutang→Lancar. |
| **L16 Laporan** | Submenu delapan laporan+katalog+jurnal/buku besar; toolbar periode+komparatif+Unduh PDF F4+Excel rumus; kanvas F4+badge balance; unggah Drive; badge “arsip” untuk tahun terkompaksi. |
| **L17 COA** | Tabel+Tambah Akun tipe+induk→kode auto dan mengalir ke laporan. |
| **L18 Pajak/Bagi Hasil/LPJ** | KPI omzet/pajak/laba setelah pajak; banner tier; tabel 12 bulan; akumulasi=Σ12; Generate LPJ F4+unggah Drive; grace banner; checklist Coretax+BPE/NTPN. |
| **L19 Pengaturan** | Kartu Akun & Password akun tunggal Kasir, COA, Pajak & Bagi Hasil stepper, Drive & Rotasi, Cache & Diagnostik, Printer, Profil & Logo, QRIS Statis, Template Teks, Tema, About; footer Simpan hijau. |
| **L20 Setup Printer** | Kartu thermal 58 mm: driver/port/32 kolom/logo/cut/tes; kartu F4: printer/ukuran/margin/silent/tes; Antrean Cetak dengan status+Retry. |
| **L21 Profil & Logo** | Form entitas+logo sebagai aset permanen Drive; pratinjau struk/invoice/LPJ; banner SPT tanpa logo. |
| **L22 Drive & Rotasi** | Status sambung+hubungkan; daftar tahun buku current+previous; jadwal rotasi first-open; riwayat hapus permanen berisi tahun/jumlah file/bytes freed/verifikasi/waktu nyata; tombol rotasi manual verify-before-delete; status kompaksi. |
| **L23 Cache & Diagnostik** | Waktu bersih terakhir+bytes freed+tombol manual; daftar protected read-only; log diagnostik. |
| **L24 Bell Panel** | Dropdown 320, terbaru→terlama, waktu/kategori/unread, tandai semua dibaca; banner pratinjau empat detik dengan countdown dan hover-pause di samping lonceng. |
| **L25 State Global** | Offline banner+kunci simpan; titik Hot Exit; grace banner; lockout; Kunci Layar; dark; empty/error/loading; prompt konflik draf pilih/merge; input diskon manual Kasir. |

---

## 27. ERD dan glosarium

### 27.1 Relasi utama

- `stores (1)─(1) users`: akun tunggal dengan peran Kasir.
- `stores (1)─(N) devices`.
- `stores (1)─(1) profiles`.
- `stores (1)─(N) coa_accounts`.
- `journals (1)─(N) journal_lines`; `journals (N)─(1) periods`.
- `products (1)─(N) stock_moves` dan `sale_items`.
- `sales (1)─(N) sale_items`.
- `sales (1)─(0..1) receivables`; `receivables (1)─(N) installments`.
- `drafts (1)─(1) store+device+version`.
- `workspace_state (1)─(1) store+device`.
- `notifications (N)─(1) store`.
- `drive_files (N)─(1) store+tahun+kategori`.
- `assets (1)─(N) depreciation`.
- `employees (1)─(N) payrolls`.
- `tax_months` dan `pades_months (1)─(1) periods`.
- `audit_log` append-only hash-chain dengan user=akun tunggal.
- `print_queue` lokal; `year_summaries` menyimpan saldo awal ringkas hasil kompaksi.

Saldo akun diturunkan dari `journal_lines`; `sale_items` menyimpan snapshot HPP immutable; `drafts` tidak
menyentuh tabel resmi.

### 27.2 Glosarium

| Istilah | Arti |
|---|---|
| Supabase | Sumber kebenaran utama. |
| RLS | Row Level Security berbasis akun dan device. |
| `drive.file` | Scope Drive hanya untuk file buatan aplikasi. |
| Hot Exit | Pemulihan draf ala VS Code. |
| Buffer draf | Penyangga lokal tipis, bukan database penuh. |
| Credential Manager | Brankas kredensial Windows. |
| `device_id` | Identitas instalasi/perangkat. |
| Kelola Perangkat | Panel pengelolaan tiga slot perangkat. |
| Pendapatan Lancar | Kas masuk dalam periode. |
| Pendapatan dengan Hutang | Omzet tertahan. |
| Total Tercatat | Lancar+Hutang tanpa double count. |
| Bell Badge | Lonceng, lencana, dan banner empat detik. |
| Cleaner 30 menit | Pembersih cache otomatis/manual dengan protected list. |
| Rotasi first-open | Saat pertama dibuka online pada tahun baru, setelah verifikasi, hapus permanen non-aset ≤ current−2. |
| Kompaksi | Arsipkan detail tahun lama ke Drive terverifikasi, lalu hapus baris Postgres dan simpan ringkasan. |
| Kasir | Peran tunggal dengan hak penuh; satu akun per toko. |
| Ksr | Label peran pada struk. |
| LPJ | Laporan Pertanggungjawaban. |
| COA | Chart of Accounts/Bagan Akun. |
| HPP | Harga Pokok Penjualan/Pembelian sesuai konteks persediaan. |
| Omzet | Pendapatan usaha neto diskon yang menjadi dasar pajak/bagi hasil sesuai aturan. |
| Aging | Pengelompokan umur piutang/hutang. |
| Subledger | Buku pembantu yang harus sama dengan GL. |
| Hash-chain | Rantai hash audit append-only yang dapat diverifikasi. |
| F4 | Kertas 215×330 mm untuk laporan, invoice, dan slip. |
| ESC/POS | Protokol printer thermal. |
| DUPLIKAT | Label cetak ulang. |
| IDPEL | ID pelanggan listrik. |
| BL-TH | Bulan/tahun tagihan. |
| Token | Kode listrik 20 digit. |
| BPE/NTPN | Bukti penerimaan elektronik/Nomor Transaksi Penerimaan Negara sesuai konteks pelaporan pajak. |
| Coretax | Sistem administrasi pajak yang menjadi tujuan checklist keluaran. |

---

## 28. Contoh terverifikasi

| Kasus | Hasil yang harus dipenuhi |
|---|---|
| PLN pascabayar Rp22.240 + Rp1.900 + Rp2.500 | Total sebelum bulat Rp26.640→dibulatkan Rp27.000; selisih Rp360; omzet Rp2.860; GoPay terpotong Rp24.140. |
| Token/pulsa/e-wallet Rp50.000 + Rp2.000 | Total Rp52.000. |
| Paket data Rp30.000 | Admin/margin Rp0 sehingga total Rp30.000. |
| Retail Rp67.000, dibayar Rp100.000 | Kembali Rp33.000; HPP Rp57.932; laba kotor Rp9.068. |
| Omzet Rp1.000.000 | Pajak 0,5%=Rp5.000. |
| Bagi hasil omzet Rp500.000 | 1%=Rp5.000. |
| Bagi hasil omzet Rp3.500.000 | 1%=Rp35.000. |
| Bagi hasil omzet Rp4.000.000 | 10%=Rp400.000. |
| Bagi hasil omzet Rp0 | Rp0. |
| Rantai saldo | Rp1.250.000→Rp1.750.000→Rp2.200.000→Rp2.700.000. |
| Akumulasi 12 bulan | Omzet Rp30.800.000; pajak Rp154.000; bagi hasil Rp308.000 sesuai data contoh. |
| Penyusutan Rp2.400.000 selama 48 bulan | Rp50.000 per bulan. |
| LPJ | 28 halaman. |
| Cicilan Rp100.000 dari hutang Rp300.000 | Hutang menjadi Rp200.000; Lancar bertambah Rp100.000; Total tetap. |
| Diskon manual 10% dari Rp67.000 | Diskon Rp6.700; omzet neto Rp60.300. |

Contoh-contoh ini menjadi fixture/test case minimum, bukan pengganti pengujian edge case dan pembulatan.

---

## 29. Risk register

| Risiko | Mitigasi wajib |
|---|---|
| Jaringan hilang | Banner+kunci simpan/posting dan draf lokal tetap aman. |
| Mati listrik | Hot Exit dan pemulihan workspace/kursor; transaksi rollback dengan draf utuh. |
| Kuota gratis habis | Dokumen Drive, rotasi first-open, kompaksi terverifikasi, cleaner, dan pagination. |
| Token bocor | RLS mewajibkan akun + device trusted + sesi Auth terikat; perangkat tak terdaftar/pending ditolak. |
| Login bersamaan | Pemeriksaan perangkat secara atomik. |
| Konflik draf | Version counter dan prompt pilih/merge; tanpa overwrite diam-diam. |
| Driver printer bermasalah | Uji matriks printer dan antrean persisten dengan retry. |
| SmartScreen | Manual penggunaan dan opsi signing. |
| AI menyimpang dari scope/aturan | Gate, AGENTS.md, satu tahap per sesi, dan perbaikan targeted. |
| Klaim/footer PLN | Keputusan sadar pengguna serta baris bukti pembayaran loket BUMDes. |
| Penyalahgunaan diskon manual | Audit pengguna/waktu/nilai/alasan opsional dan pengurangan omzet neto; tanpa approval tetapi tidak tanpa pengawasan. |

---

## 30. Aturan engineering dari AGENTS.md

### Aturan keras implementasi

1. Online penuh; dilarang membuat duplikasi DB lokal penuh.
2. Hot Exit harus menjaga draf≠resmi, autosave tanpa validasi, buffer lokal cepat, debounce remote,
   indikator per tab, restore penuh, fallback kasir, penghapusan hanya saat resmi sukses, rollback aman,
   dan version counter.
3. Offline menampilkan banner dan mengunci simpan/posting.
4. Auth lengkap dengan error netral, jeda bertahap, verifikasi/reset email, OAuth PKCE+state, dan satu akun.
5. Maksimal tiga perangkat dengan pemeriksaan atomik dan invalidasi real-time.
6. Semua akses tunduk pada RLS akun+device.
7. Kredensial hanya di Credential Manager; auto-resume setelah listrik pulih.
8. Panel profil menyediakan status sync/Drive, lepas slot, Kunci Layar, dan Logout yang benar; idle-lock
   default 15 menit dan minimum satu menit.
9. Password min 10+huruf besar+angka; tidak ada fitur tambah pengguna atau role lain.
10. Drive memakai label tahun/kategori, aset permanen, current+previous, first-open, verifikasi sebelum
    hapus permanen, kompaksi terverifikasi, `year_summaries`, dan arsip read-only.
11. Cleaner 30 menit menaati sasaran, protected list, skip cetak/unggah/file terkunci, dan transparansi.
12. Kalkulator masuk draf; diskon manual teraudit tanpa approval; pembayaran dan Lancar/Hutang/Total tanpa
    double count; cicilan memindahkan Hutang→Lancar; piutang/hutang tersatu.
13. Bell Badge menaati seluruh perilaku empat detik dan log Supabase.
14. Seluruh aturan bisnis retained pada PRD tetap berlaku, termasuk pajak, bagi hasil, omzet, GoPay/QRIS,
    pembulatan, margin, enam struk, F4, LPJ 28 halaman, SPT tanpa logo, HPP, stok, nota unik, jam tanpa
    shift, tutup buku+grace, tanah, jasa non-stok, dan payroll unik.
15. Seluruh invariant I1–I22 dijaga.
16. Metrik mengikuti PRD §14; ambiguitas harus ditanyakan, bukan diisi dengan aturan rekaan.
17. UI berbahasa Indonesia, memakai Lampiran F/G, label Kasir/Ksr, dan grafik dinamis enam hue.
18. Tidak ada CDN/font remote; aset lokal; dua printer; antrean persisten+retry.
19. Mode latihan adalah flag per toko dengan purge server.
20. Gate QC dan gate bisnis wajib lulus; tidak boleh loncat tahap.
21. Perubahan aturan hanya oleh pengguna melalui pembaruan PRD.
22. Jaga kuota gratis, pantau usage, dan jangan menyimpan blob di Postgres.
23. Satu akun per toko; jangan pernah membuat sub-akun, role lain, atau fitur undang/tambah pengguna.
24. Approval password hanya untuk aksi destruktif; diskon cukup teraudit tanpa approval.

### Gaya kode

- Identifier menggunakan bahasa Inggris; komentar bahasa Indonesia diperbolehkan.
- Gunakan type hints, fungsi kecil, dan error handling eksplisit.
- Transaksi resmi atomik di server; saldo akun berasal dari `journal_lines`.
- Jangan hardcode identitas entitas; ambil dari profil.
- Setiap modul baru wajib disertai pytest dan uji RLS.
- Jangan melakukan refactor besar di luar tahap yang sedang dikerjakan.

### Alur kerja satu sesi

- Satu sesi mengerjakan satu prompt/tahap P1–P21.
- Pembuka kerja: “Baca AGENTS.md + docs/prd/PRD-MASTER.md. Kerjakan HANYA P<n>.”
- Setelah selesai: jalankan pytest, uji RLS, dan cek gate; laporkan hasil apa adanya.
- Lulus→commit. Gagal→perbaikan targeted.
- Resume sesi baru dengan status tahap dan `git log --oneline -5`.
- Jika menyimpang, kutip aturan PRD dan lakukan perbaikan targeted.
- Iterasi UI dimulai dari pembaruan Lampiran F/G lalu prompt targeted per layar.

### Format commit

Conventional commits (`feat`, `fix`, `test`, `docs`, `chore`); pesan bahasa Indonesia diperbolehkan dan
wajib menyertakan nomor tahap `P<num>` pada pekerjaan implementasi.

---

## 31. Perintah development dan Definition of Done

Perintah berikut adalah perintah target dari AGENTS.md dan menjadi berlaku setelah scaffold P1 tersedia:

```bash
# Instalasi dependensi
pip install -r requirements.txt
npm ci

# Menjalankan aplikasi development
python -m app.main

# Pengujian
pytest -q

# Supabase lokal/development
supabase start
supabase migration up
supabase db reset

# Build Tailwind lokal
npm run build:css

# Packaging Windows
pyinstaller bumdes.spec
iscc installer.iss
```

### Definition of Done setiap tahap

- Ruang lingkup hanya sesuai P<n> dan tidak menambah fitur di luar PRD.
- Type hints, fungsi kecil, error handling eksplisit, dan transaksi server atomik diterapkan.
- Skema baru memiliki migration, kebijakan RLS, dan pengujian akses akun+device.
- Seluruh invariant terkait tetap terjaga dan contoh terverifikasi dijadikan test case.
- `pytest -q` dan uji RLS dijalankan; hasilnya dilaporkan apa adanya.
- Tidak ada klaim “selesai”, “aman”, atau “siap produksi” tanpa bukti pengujian.
- Gate bisnis dan Q1–Q13 yang relevan lulus sebelum lanjut; UAT go-live mencakup keseluruhan.
- Dokumentasi, changelog, dan status tahap diperbarui bila diperlukan.

Untuk memulai implementasi sesuai alur AGENTS.md, prompt tahap berikutnya adalah:

```text
Baca AGENTS.md + docs/prd/PRD-MASTER.md. Kerjakan HANYA P1.
```

---

## 32. Catatan isi repositori saat ini

Branch ini difokuskan pada aplikasi **BUMDes Banyu Bening**. Folder proyek lama
`automated-comic-translator/` telah dihapus dari branch dan bukan bagian dari aplikasi POS/akuntansi.
Jangan memakai salinan lama proyek tersebut sebagai dasar arsitektur, dependensi, atau panduan build.

Yang menjadi sumber kerja utama:

- `app/` — aplikasi desktop, UI, layanan bisnis, dan integrasi;
- `supabase/migrations/` — skema, RLS, fungsi RPC, dan gate database;
- `tests/` dan `scripts/` — pengujian serta alat bantu build;
- `assets/logo/` — logo dan ikon Windows;
- `docs/` — PRD, manual, UAT, dan status pengembangan;
- `bumdes.spec`, `installer.iss`, dan `scripts/build_installer.ps1` — pembuatan aplikasi Windows.

---

- **Dokumen kanonis:** [`docs/prd/PRD-MASTER.md`](./docs/prd/PRD-MASTER.md)
- **Aturan agen:** [`AGENTS.md`](./AGENTS.md)

**Prinsip akhir:** dokumen menang, satu akun Kasir, satu sumber kebenaran online, draf bukan transaksi,
verifikasi sebelum menghapus, dan tidak ada kelulusan tanpa pengujian.
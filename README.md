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

> **Status implementasi:** P1 (scaffold/skema/RLS/klien), P2 (auth/Credential Manager/perangkat), P3
> (Hot Exit/workspace), dan P4 (onboarding/COA/saldo awal) sudah memiliki implementasi serta pengujian
> awal. P5–P20 belum selesai. Aplikasi tidak boleh dianggap siap produksi sampai seluruh gate
> bisnis dan Q1–Q12 lulus. Status rinci tersedia di
> [`docs/development/PROGRESS.md`](./docs/development/PROGRESS.md).

---

## Daftar isi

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
14. [Aturan bisnis BR-01–BR-43](#14-aturan-bisnis-br-01br-43)
15. [Kebutuhan nonfungsional](#15-kebutuhan-nonfungsional)
16. [Metrik dan invarian QC](#16-metrik-dan-invarian-qc)
17. [Roadmap P1–P20 dan gate](#17-roadmap-p1p20-dan-gate)
18. [Daftar uji QC Q1–Q12](#18-daftar-uji-qc-q1q12)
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
| Supabase Auth + RLS | Identitas akun toko, autentikasi, dan kewajiban setiap request memiliki akun serta `device_id` aktif. |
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

### 6.2 Google OAuth

- Otorisasi dibuka di browser bawaan OS, bukan WebView tertanam.
- Wajib menggunakan PKCE dan state acak untuk mencegah pembajakan/CSRF.
- Redirect loopback lokal bersifat sementara dan ditutup segera setelah otorisasi.
- Satu consent mencakup identitas dan scope `drive.file`.

### 6.3 Kredensial dan resume sesi

- Token sesi, refresh token Google, dan `device_id` disimpan di **Windows Credential Manager**, bukan
  file teks atau konfigurasi plaintext.
- Setelah mati listrik, aplikasi melakukan auto-resume langsung ke halaman input terakhir tanpa tertahan
  di Sign In, selama sesi masih sah.
- Buffer lokal dienkripsi dengan kunci di Credential Manager dan hanya memuat draf serta workspace.

### 6.4 Batas tiga perangkat secara atomik

1. Setelah login, server memeriksa jumlah perangkat aktif dalam transaksi terkunci menggunakan advisory
   lock atau `FOR UPDATE`.
2. Jika slot kurang dari tiga, `device_id` unik dan nama komputer didaftarkan lalu diizinkan.
3. Jika sudah tiga, login ditolak dan pengguna dibawa ke **Kelola Perangkat** yang menampilkan tiga
   perangkat beserta waktu aktif terakhir.
4. Pencabutan perangkat membebaskan slot dan pengganti boleh langsung masuk.
5. Perangkat yang dicabut kehilangan validitas sesi secara real-time.
6. Pemeriksaan harus aman terhadap login bersamaan; invariant perangkat aktif tidak boleh pernah melebihi tiga.

### 6.5 RLS dan perlindungan token bocor

- Setiap request wajib membawa identitas akun/toko dan `device_id` yang terdaftar aktif.
- Perangkat tidak tercatat ditolak membaca maupun menulis, meskipun memiliki token valid atau menyalin aplikasi.
- Log notifikasi juga dilindungi oleh akun dan device sehingga tetap selaras tanpa membuka data toko lain.

### 6.6 Panel profil, Kunci Layar, dan Logout

Panel profil adalah panel, bukan halaman penuh, dan memuat status koneksi, status sinkronisasi draf,
status Drive, informasi akun tunggal, pelepasan slot perangkat, Kunci Layar, dan Logout.

- **Kunci Layar:** overlay buka kunci dengan password/PIN tanpa mengakhiri sesi. Idle-lock otomatis default
  15 menit, minimum satu menit, dan tidak dapat dimatikan.
- **Logout online:** flush draf terakhir ke Supabase dahulu, kemudian akhiri sesi hanya pada perangkat ini,
  bersihkan token lokal dan memori, lalu kembali ke Sign In. Perangkat lain tidak terpengaruh.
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

## 14. Aturan bisnis BR-01–BR-43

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

## 17. Roadmap P1–P20 dan gate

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

Sebelum lanjut atau beroperasi, wajib lulus Q1–Q12 dan gate bisnis: balance, rantai saldo, pajak, tier,
LPJ, struk 32 kolom, printer ganda, serta installer pada PC bersih. Tahap tidak boleh dilompati.

---

## 18. Daftar uji QC Q1–Q12

| ID | Skenario dan hasil wajib |
|---|---|
| Q1 | Mati listrik tanpa UPS saat setengah form/kalkulator terisi dan kolom wajib masih kosong→putus paksa→buka ulang harus mendarat di halaman input terakhir dengan nilai, kursor, dan titik belum tersimpan utuh, tanpa error validasi. |
| Q2 | Dua perangkat identik untuk data/tab/draf/notifikasi; login keempat ditolak server dan menuju Kelola Perangkat; setelah cabut, pengganti langsung boleh masuk. |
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
| Token bocor | RLS mewajibkan akun+device aktif sehingga perangkat tak terdaftar ditolak. |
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

- Satu sesi mengerjakan satu prompt/tahap P1–P20.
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
- Gate bisnis dan Q1–Q12 yang relevan lulus sebelum lanjut; UAT go-live mencakup keseluruhan.
- Dokumentasi, changelog, dan status tahap diperbarui bila diperlukan.

Untuk memulai implementasi sesuai alur AGENTS.md, prompt tahap berikutnya adalah:

```text
Baca AGENTS.md + docs/prd/PRD-MASTER.md. Kerjakan HANYA P1.
```

---

## 32. Catatan isi repositori saat ini

Repositori ini juga masih memuat proyek lama **Automated Comic Translator** pada subfolder
[`automated-comic-translator/`](./automated-comic-translator/). Folder tersebut dipertahankan dan tidak
diubah oleh penyiapan dokumentasi BUMDes ini. Dokumentasi proyek lama tetap tersedia di
[`automated-comic-translator/README.md`](./automated-comic-translator/README.md).

Proyek Automated Comic Translator **bukan bagian dari scope PRD BUMDes** dan tidak boleh dijadikan dasar
arsitektur atau fitur aplikasi POS/akuntansi. Quick start historisnya adalah:

```bash
# Linux/macOS
cd automated-comic-translator
./install.sh
./run.sh
```

```bat
:: Windows Command Prompt
cd automated-comic-translator
install.bat
run.bat
```

```powershell
# Windows PowerShell
cd automated-comic-translator
powershell -ExecutionPolicy Bypass -File .\install.ps1
powershell -ExecutionPolicy Bypass -File .\run.ps1
```

---

- **Dokumen kanonis:** [`docs/prd/PRD-MASTER.md`](./docs/prd/PRD-MASTER.md)
- **Aturan agen:** [`AGENTS.md`](./AGENTS.md)

**Prinsip akhir:** dokumen menang, satu akun Kasir, satu sumber kebenaran online, draf bukan transaksi,
verifikasi sebelum menghapus, dan tidak ada kelulusan tanpa pengujian.
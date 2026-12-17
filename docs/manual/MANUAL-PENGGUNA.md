# Manual Pengguna — POS Kasir & Akuntansi BUMDes Banyu Bening

Versi aplikasi: 4.0  
Peran: **Kasir** (satu akun per toko)  
Platform: Windows 10/11 64-bit, layar minimum 1366×768  
Prinsip: **100% online**; lokal hanya buffer draf Hot Exit terenkripsi.

> **Panduan paling lengkap untuk pemula** ada di
> [`README.md` bagian “Panduan pemula”](../../README.md#panduan-pemula-mulai-dari-sini).
> Bagian itu menjelaskan instalasi Windows langkah demi langkah, pembuatan Supabase Cloud/lokal,
> konfigurasi Google Drive OAuth, pengisian `.env.local`, logo/`.exe`, pemakaian harian, dan pemecahan
> masalah. Manual ini adalah ringkasan operasional; jika ingin panduan dari nol, mulailah dari README.

## 1. Instalasi

1. Pastikan Windows sudah 64-bit dan **Microsoft Edge WebView2 Runtime** tersedia.
2. Jalankan `BUMDesBanyuBening-Setup-4.0.exe`.
3. Jika SmartScreen menampilkan peringatan karena installer belum memiliki reputasi/tanda tangan:
   - pilih **More info**;
   - pastikan nama berkas dan sumber installer benar;
   - pilih **Run anyway** hanya untuk installer resmi BUMDes Banyu Bening.
4. Buka aplikasi dari Start Menu atau ikon desktop.
5. Pada penggunaan pertama, siapkan URL dan anon key Supabase melalui konfigurasi lingkungan resmi.
   Jangan membagikan service-role key atau menaruhnya di aplikasi klien.

> Build pengembang: `pip install -r requirements-dev.txt`, `npm ci`, lalu
> `powershell -ExecutionPolicy Bypass -File scripts/build_installer.ps1`.
> Skrip menjalankan build CSS, PyInstaller, dan Inno Setup (`iscc`) bila tersedia.

## 2. Masuk dan perangkat

- **Masuk dengan Google** adalah satu tombol untuk Daftar dan Masuk. Email baru membuat profil toko dan
  satu akun **Kasir**; email lama melanjutkan profil yang sama.
- Setelah Google, perangkat baru berada dalam **Pending Verification**. Pilih **email** atau **WhatsApp**,
  klik **Kirim Kode OTP**, lalu masukkan enam angka. Untuk WhatsApp, tujuan harus nomor resmi yang sudah
  diatur server; kolom boleh dikosongkan. Data kasir baru terbuka setelah OTP benar.
- Kode berlaku 5 menit, sekali pakai, dan menjadi tidak aktif setelah tiga kali salah. Tombol kirim ulang
  memiliki cooldown 60 detik. Tujuan pengiriman ditampilkan tersamar, misalnya `ka***@gmail.com`.
- Perangkat trusted tidak meminta OTP setiap hari. OTP diminta lagi setelah logout manual, pencabutan
  perangkat, sesi tidak sah, atau pada perangkat pertama kali.
- **Ganti Akun** membuang sesi pending dan kembali ke halaman masuk tanpa membuka data kasir.
- Maksimal **3 perangkat aktif**. Perangkat keempat harus membuka **Kelola Perangkat**, lalu mencabut salah
  satu perangkat lama dan menyelesaikan OTP.
- Mencabut perangkat langsung memutus sesi perangkat tersebut. Perangkat yang sedang dipakai tidak perlu
  dicabut untuk memasukkan perangkat baru jika slot masih tersedia.
- Password email minimal 10 karakter, satu huruf besar, dan satu angka. Token, refresh token, dan
  `device_id` disimpan di **Windows Credential Manager**, bukan berkas teks. Sesi pending tidak disimpan
  sebagai sesi aktif.

## 3. Shell dan dashboard

- Sidebar berisi Dashboard, POS Kasir, Piutang/Hutang, Katalog & Stok, Laporan, Pajak & LPJ, Drive & Rotasi,
  dan Pengaturan.
- Empat KPI utama: **Pendapatan Lancar**, **Pendapatan dengan Hutang**, **Total Pendapatan Tercatat**, dan
  **Kas Laci**.
- Total Tercatat = Lancar + Hutang; cicilan memindahkan Hutang menjadi Lancar tanpa menambah total.
- Lonceng menampilkan badge jumlah belum dibaca. Angka di atas 99 tampil sebagai `99+`.
- Banner notifikasi tampil **4 detik**. Arahkan kursor ke banner untuk menjeda hitung mundur; jauhkan
  kursor untuk melanjutkan. Banner yang tertutup tidak menghapus notifikasi.
- Klik **Tandai semua dibaca** untuk mengosongkan badge.

## 4. Transaksi harian

1. Buka **POS Kasir** dan pilih produk/jasa. Jasa tidak mengurangi stok.
2. Periksa jumlah, satuan, harga, dan subtotal. Kalkulator dan diskon masuk ke draf.
3. Diskon diberikan manual oleh Kasir, per item atau per transaksi, dalam nominal atau persen. Diskon
   mengurangi omzet neto dan teraudit; tidak memerlukan approval.
4. Tekan **BAYAR F2**:
   - **Tunai**: masukkan uang diterima. Jika cukup, kembalian dihitung otomatis.
   - **QRIS**: tampilkan QR statis dan konfirmasi penerimaan secara manual. Tidak ada surcharge QRIS.
   - **Bon/Sebagian**: isi pelanggan, jatuh tempo, dan uang muka. Kekurangan menjadi hutang.
5. Jika jaringan terputus, simpan/posting resmi terkunci. Ketikan tetap aman di buffer lokal. Pulihkan
   koneksi lalu sinkronkan draf.
6. Cetak nota thermal 58 mm. Cetak ulang diberi tanda **DUPLIKAT** dan tetap tercatat di log cetak.

### Hold/Recall

- **Hold F3** menyimpan transaksi sebagai draf, bukan transaksi resmi.
- **Recall** mengembalikan draf untuk dilanjutkan. Draf baru dihapus ketika simpan resmi berhasil.
- Dua perangkat tidak boleh menimpa draf yang sama secara diam-diam. Jika versi berbeda, pilih atau gabungkan
  perubahan melalui dialog konflik.

## 5. Piutang dan cicilan

- Bon pelanggan dan piutang Pemdes berada dalam modul yang sama.
- Aging dihitung dari tanggal berjalan terhadap jatuh tempo.
- Penerimaan cicilan otomatis mengurangi Hutang dan menambah Lancar dengan nominal yang sama.
- Total Pendapatan Tercatat tidak berubah ketika cicilan diterima.
- Invoice F4 dapat diunduh/dicetak; pengiriman melalui WhatsApp menggunakan browser OS.

## 6. Persediaan, kas, GoPay, aset, dan payroll

- Restok tunai memakai HPP **moving average**. Nota restok dapat diunggah ke Drive.
- Stok negatif diblokir; override memerlukan approval password.
- Opname membandingkan stok sistem dan fisik, memerlukan alasan, serta menghasilkan jurnal dan Berita Acara.
- Beban, penerimaan lain, setoran/penarikan modal, dan transfer Kas/Bank/GoPay dicatat melalui modul kas.
- Saldo GoPay adalah satu akun. Top-up dan biaya admin dicatat manual sesuai mutasi.
- Aset selain tanah disusutkan garis lurus dengan konvensi bulan penuh. **Tanah tidak disusutkan.**
- Payroll unik per karyawan per periode. Gaji default Rp500.000 dan komponennya dapat disesuaikan.

## 7. Laporan, pajak, dan tutup buku

- Laporan tersedia dalam PDF F4 dan Excel dengan rumus hidup: Neraca Saldo, Laba Rugi, Neraca, Arus Kas,
  Perubahan Ekuitas, Rekap Transaksi, COA, Katalog, serta Jurnal & Buku Besar.
- Pajak bulanan otomatis = **0,5% × omzet usaha neto**, dibulatkan ke rupiah terdekat.
- Bagi hasil: omzet `< Rp4.000.000` = 1%; `≥ Rp4.000.000` = 10%; omzet `0` = 0%. Tarif manual memerlukan
  approval password.
- Pembayaran pajak/bagi hasil dicatat manual. Simpan tanggal lapor dan BPE/NTPN.
- LPJ terdiri dari tepat **28 halaman**: 12 Laba Rugi bulanan + 12 Neraca bulanan + rekap pajak +
  rekap bagi hasil + Laba Rugi tahunan + Neraca tahunan. Tidak ada cover, pengesahan, atau lampiran bukti.
- Tutup buku bulanan pukul 23:59. Tutup tahun dilanjutkan grace 1 Januari 00:00–01:00, lalu LPJ diterbitkan
  atau dikejar melalui catch-up dengan timestamp nyata.
- Periode tertutup menolak penulisan. Reopen memerlukan approval dan membuat jurnal pembalik sesuai
  prosedur.

## 8. Drive, rotasi, kompaksi, dan cleaner

- File Drive diberi label tahun buku dan kategori. Logo dan aset tetap bersifat permanen.
- Rotasi hanya terjadi saat **first-open online di tahun baru**, atau melalui tombol manual terkontrol.
- Urutan wajib: catch-up tutup tahun → verifikasi rekap tahun sebelumnya → hapus permanen non-aset
  `≤ tahun berjalan−2` → arsipkan dan verifikasi → kompaksi. Aset permanen tidak dihapus.
- Tahun yang telah dikompaksi dibaca sebagai arsip read-only. `year_summaries` menjaga rantai saldo.
- Cleaner otomatis berjalan 30 menit dan tidak menyentuh token sesi, `device_id`, draf aktif, atau workspace.
  File yang terkunci OS dilewati dan dicoba pada siklus berikutnya.
- Cleaner juga dapat dijalankan manual melalui **Pengaturan → Cache & Diagnostik**.

## 9. Kunci Layar dan logout

- **Kunci Layar** mempertahankan sesi dan meminta password/PIN saat dibuka.
- Idle-lock default 15 menit; minimum 1 menit dan tidak dapat dimatikan.
- **Logout** selalu mencoba mengirim draf terakhir. Jika offline, aplikasi meminta konfirmasi untuk
  menyimpan draf lokal sebelum mengakhiri sesi hanya pada perangkat ini.

## 10. Pemecahan masalah

| Gejala | Tindakan |
|---|---|
| Banner offline muncul | Periksa jaringan. Jangan posting; lanjutkan ketikan di draf, lalu pulihkan koneksi. |
| Login ditolak karena slot penuh | Buka Kelola Perangkat dan cabut perangkat lama. |
| OTP tidak diterima | Periksa tujuan tersamar, Spam/folder promosi, nomor WhatsApp, kuota penyedia, dan log Edge Function `mfa-otp`. |
| OTP kedaluwarsa/tiga kali salah | Tunggu cooldown 60 detik dan minta kode baru; kode lama tidak dapat dipakai. |
| Perangkat tiba-tiba kembali ke Sign In | Perangkat mungkin dicabut atau sesi kedaluwarsa; masuk lagi dengan OTP. |
| Setiap hari diminta OTP | Periksa apakah perangkat dicabut atau logout manual. Perangkat trusted yang masih aktif seharusnya tidak diminta OTP harian. |
| Printer thermal tidak mencetak | Periksa daya, port/driver, lebar 58 mm/32 kolom, lalu gunakan Tes Printer dan Retry antrean. |
| LPJ belum terbit | Jalankan catch-up tutup buku dan pastikan Drive terhubung serta terverifikasi. |
| SmartScreen memperingatkan installer | Verifikasi sumber resmi, lalu ikuti panduan SmartScreen di atas. |
| Notifikasi tidak muncul | Periksa koneksi dan buka panel lonceng untuk sinkronisasi log terbaru. |

## 11. Pemeliharaan

- Uji Hot Exit secara berkala, termasuk skenario mati listrik.
- Simulasikan rotasi first-open dan kompaksi pada pergantian tahun.
- Pantau kuota Supabase dan Google Drive.
- Jalankan `pytest -q` dan `npm run test:db` sebelum deployment.
- Catat perubahan pada changelog/About dan minta sign-off UAT sebelum go-live.
# PRD-MASTER Aplikasi POS Kasir & Akuntansi BUMDes

| Item | Keterangan |
|---|---|
| Kode Dokumen | PRD-BUMDES-POS-4.0 |
| Versi | 4.0 (FINAL 100%; menyatukan v2.6 bisnis + v3.0 online + v3.1 + v3.2 + label Kasir/Ksr) |
| Status | FINAL 100% — siap development; tidak ada pertanyaan terbuka |
| Tanggal | 17 Desember 2026 |
| Arsitektur | 100% ONLINE: Supabase (Postgres+Auth+RLS+Edge) sumber kebenaran tunggal; Google Drive (drive.file) brankas dokumen; lokal HANYA buffer draf tipis Hot Exit |
| Peran | TUNGGAL Kasir (satu akun per toko, kewenangan penuh tanpa batas); di struk berlabel Ksr |
| Sumber kebenaran | Dokumen ini. Mockup/gambar = arah visual; bila berbeda, DOKUMEN MENANG |
| Tambahan resmi | P21 Google Sign Up/Sign In + OTP MFA dan trusted device, atas permintaan pemilik |

## 0. Riwayat keputusan terkunci (seluruh Q&A)
| Topik | Keputusan final |
|---|---|
| Arsitektur | 100% online Supabase+Drive; lokal hanya buffer draf tipis (bukan DB penuh) |
| Hot Exit | draf≠resmi; auto-save tanpa validasi; lokal ~10ms coalesced; remote debounce 1–2s; titik belum disimpan; restore halaman/tab/fokus/kursor; fallback kasir; draf hapus hanya saat simpan resmi sukses; mati listrik tengah simpan→rollback+draf utuh; version counter anti-overwrite |
| Perangkat | maks 3 per toko (akun sama); cek server atomik; ke-4→Kelola Perangkat; cabut→slot bebas; dicabut→sesi invalid real-time |
| Sesi | token/refresh/device di Windows Credential Manager; auto-resume setelah mati listrik |
| Google OAuth | browser OS, PKCE+state, loopback ditutup setelah; satu consent identitas+drive.file |
| Logout | panel profil: flush draf dulu; sesi hanya perangkat ini; Kunci Layar tanpa putus sesi; bersihkan token+memori |
| Drive rotasi | first-open online di tahun baru (waktu nyata, bukan cron tetap); verifikasi rekap tahun lalu DULU; hapus PERMANEN non-aset ≤ current−2; aset permanen aman; current+previous dipertahankan |
| Kompaksi | demi kuota gratis: detail tahun ≤ current−2 → arsip Drive terverifikasi lalu hapus baris Postgres; simpan year_summaries; laporan tahun lama BACA-SAJA arsip |
| Cleaner | 30 menit; protected (token/device/draf aktif/workspace); skip saat cetak/unggah; skip file terkunci; transparansi + tombol manual |
| Kalkulator/diskon | terintegrasi (masuk draf); diskon MANUAL oleh Kasir (nominal/% per item & transaksi), net omzet, CUKUP TERAUDIT (tanpa approval); tanpa diskon otomatis |
| Lancar/Hutang | diterima≥total→lunas+kembali; <total→hutang (0 penuh/sebagian DP); Lancar=kas masuk(lunas+DP+cicilan); Hutang=omzet tertahan+count; Total=Lancar+Hutang tanpa double count; cicilan memindahkan Hutang→Lancar nominal sama |
| Piutang | piutang lama (Pemdes)+hutang pelanggan baru TERSATU + cicilan + aging; invoice Pemdes tetap |
| Bell Badge | lencana hide 0/99+; ayun; banner tahan TEPAT 4 detik + countdown; hover pause/resume; auto-hide tetap unread; klik buka log+tutup banner; mark-all-read; log Supabase lintas perangkat |
| Offline | banner jelas + KUNCI simpan/posting; ketikan aman di buffer lokal; pulih→sync |
| Auth/password | min 10 + 1 huruf besar + 1 angka; error netral; jeda bertahap; reset via email |
| Akun/peran | SATU akun login per toko; label peran Kasir (kewenangan penuh tanpa batas); di struk Ksr; tanpa sub-akun/role lain; menu Akun & Password; ERD stores(1)─(1)users |
| Approval | berpassword HANYA aksi destruktif (void besar, hapus master, buka periode, override stok negatif); diskon cukup teraudit |
| Mode latihan | flag per toko + alur Bersihkan Data Latihan (purge server) sebelum go-live |
| Bisnis retained | pajak 0,5%×omzet bulanan otomatis; bagi hasil tier <4jt 1%/≥4jt 10%/0=0 editable+approval; omzet=usaha net diskon (pokok PPOB & 4-900 bukan omzet); semua beban manual kecuali pajak; GoPay SATU akun dicatat manual+admin manual; tanpa surcharge QRIS; bulat 500 hanya pascabayar; margin pulsa/e-wallet 2.000, paket data 0; footer struk PLN/token DUA baris; 6 struk 32 kolom+token tinggi-ganda+DUPLIKAT; F4 laporan/invoice/slip; LPJ 28 hal tanpa cover/bukti; lampiran SPT tanpa logo; COA+Tambah Akun; jurnal umum manual; HPP moving average; stok negatif blokir+override; soft-delete; nota unik; jam 00:00–23:59 tanpa shift; tutup buku bulanan 23:59 + tahunan 31 Des 23:59→grace 1 Jan 00:00–01:00→01:00 LPJ (catch-up timestamp nyata); tanah tidak disusutkan; jasa non-stok; payroll unik per periode |
| Jadwal | server zona WIB; catch-up timestamp nyata; job idempoten+lock |

## 1. Konteks, platform, peran
- Produk: POS kasir PC + akuntansi BUMDes Banyu Bening; 100% online; paket gratis Supabase + Google Drive.
- Supabase = sumber kebenaran tunggal: katalog, transaksi penjualan, pembelian stok, cicilan hutang,
  draf pemulihan, status ruang kerja terakhir (tab/halaman/fokus), daftar perangkat, log notifikasi.
- Google Drive = brankas dokumen (laporan, invoice, logo, berkas besar) scope drive.file (hanya file
  buatan aplikasi) agar kuota DB Supabase kecil di bawah batas gratis.
- Lokal PC = SATU buffer draf sangat kecil (Hot Exit), BUKAN duplikat database toko.
- Offline: banner peringatan + kunci tombol simpan/posting; ketikan aman di buffer lokal.
- Lintas perangkat (desktop/laptop, akun sama): data toko, tab terbuka, halaman terakhir, isi draf,
  riwayat notifikasi identik.
- Peran: TUNGGAL Kasir = SATU akun login per toko; operator kasir dengan kewenangan penuh tanpa batas.
  Label peran di UI = "Kasir"; topbar `Kasir: <nama akun>`; struk `Ksr : <nama akun>` (sesuai gambar contoh).
  Tidak ada sub-akun / pengguna tambahan / role lain. Batas 3 perangkat per toko = akun sama di maks 3 perangkat.
- Stack klien: Python 3.11+ + PyWebView (WebView2) + HTML/Tailwind build lokal; printer thermal lokal
  ESC/POS; PDF F4 generate klien lalu unggah Drive.
- Stack server: Supabase Postgres + Auth + RLS + Edge Functions (prosedur idempoten + lock; zona WIB;
  TANPA cron kalender tetap untuk rotasi/kompaksi).
- Target: Windows 10 64-bit+; layar min 1366×768; baseline i3/8GB/SSD; internet wajib untuk posting.
- Peran AI: senior fullstack + data analyst + QC; patuh AGENTS.md; jangan menambah fitur di luar scope.

## 2. Tujuan sukses
G1 satu input kasir → jurnal double-entry server + laporan + arsip Drive otomatis.
G2 LPJ tahunan F4 siap unduh/unggah (rekap 12 bulan + pajak + bagi hasil).
G3 SPT Coretax: Neraca+LR F4 siap unggah; pajak 0,5%/bulan terhitung otomatis.
G4 Hot Exit: mati listrik tanpa UPS tidak menghilangkan ketikan; pemulihan ke halaman terakhir + kursor.
G5 lintas perangkat identik; batas 3 perangkat ditegakkan server.
G6 kuota gratis aman: DB kecil (dokumen Drive), rotasi first-open, kompaksi, cache cleaner 30 menit.
G7 kasir cepat (kalkulator, shortcut, barcode, hold) & akurat (pembulatan, margin, lancar/hutang tanpa double count).

## 3. Scope
IN: POS + kalkulator + diskon manual Kasir; lunas/sebagian/hutang + cicilan; persediaan & restok tunai;
piutang/hutang tersatu + invoice Pemdes; Saldo GoPay tunggal (catat manual); kas & beban manual; aset &
penyusutan; payroll; akuntansi + jurnal umum manual + COA editable; tutup buku + grace + rantai saldo;
LPJ; pajak 0,5% bulanan; bagi hasil tier; arsip Drive + rotasi first-open + kompaksi; Hot Exit autosave +
workspace lintas perangkat; auth Google/email + Credential Manager + batas 3 perangkat + RLS device;
Bell Badge 4 detik + log; cache cleaner 30 menit; offline guard; cetak thermal 58mm + F4; manajerial.
OUT (terkunci): duplikasi DB lokal penuh, sinkronisasi multi-master, promo/loyalty, e-commerce,
multi-cabang, supplier & utang supplier, honor pengurus, shift, akun demo, lampiran bukti pada LPJ,
surcharge MDR ke pelanggan, integrasi API PPOB, role/sub-akun selain Kasir tunggal, diskon otomatis.

## 4. Auth, sesi, perangkat (Cyber Security)
- Sign In: tombol "Masuk dengan Google"; form email+password; tautan pemulihan kata sandi (email);
  tautan Sign Up; pesan error NETRAL; jeda percobaan bertahap setelah gagal beruntun.
- Sign Up: Google satu langkah ATAU form nama toko, email, password min 10, konfirmasi, verifikasi email;
  membuat toko + AKUN TUNGGAL (Kasir). Pengguna email/password tetap diberi tombol hubungkan Drive.
- Google OAuth: browser bawaan OS; PKCE + state acak anti-pembajakan; loopback redirect lokal sementara
  ditutup segera setelah otorisasi; satu consent = identitas + drive.file. Satu tombol "Masuk dengan
  Google" menangani Sign Up (profil baru) dan Sign In (profil lama) secara otomatis.
- P21 OTP MFA: setelah OAuth/identity berhasil, sesi tetap Pending Verification; data kasir/transaksi
  DITOLAK server sampai OTP sah. Edge Function membuat 6 angka acak, TTL 300 detik (kebijakan 3–5 menit),
  hanya HMAC-SHA-256 hash yang disimpan, dikirim via email (Resend/Brevo) atau WhatsApp
  (Fonnte/Wablas/Cloud API). Kode sekali pakai; 3 salah menginvalidasi; resend cooldown 60 detik.
- Sesi: token sesi, refresh token Google, device_id → Windows Credential Manager (bukan file teks).
  Sesi Pending Verification tidak disimpan sebagai sesi aktif. Setelah mati listrik, resume langsung ke
  halaman input terakhir tanpa tertahan Sign In hanya jika sesi dan trusted device masih sah.
- Batas 3 perangkat verified+trusted per toko: device_id unik + nama komputer; setelah login dan OTP
  server cek jumlah perangkat dalam transaksi terkunci (advisory lock/FOR UPDATE). Slot <3 → pending lalu
  OTP; slot =3 → Kelola Perangkat (daftar 3 + waktu aktif terakhir) untuk cabut; dicabut → sesi invalid
  real-time + wajib OTP. Trusted device tidak OTP harian; wajib OTP pada perangkat pertama, logout manual,
  dan setelah revoke.
- RLS: setiap request wajib identitas akun (toko) + device_id terdaftar verified+trusted + session_id
  Auth yang terikat di mfa_session_id; perangkat pending/tak tercatat DITOLAK meski token bocor,
  device_id disalin, atau aplikasi disalin ilegal. OTP dan verifikasi juga diikat ke sesi yang sama.
- Panel profil (bukan halaman penuh): status koneksi & sync draf; status Drive; lepas slot perangkat;
  Kunci Layar (jeda tanpa putus sesi); Logout.
- Logout: flush draf terakhir ke Supabase dulu (bila offline: konfirmasi simpan-draf-lokal); akhiri sesi
  HANYA perangkat ini; bersihkan token lokal + memori; kembali Sign In.
- Kunci Layar: overlay buka-kunci password/PIN tanpa mengakhiri sesi; idle-lock otomatis default 15 menit
  (minimum 1, tidak bisa dimatikan).
- Password min 10 + 1 huruf besar + 1 angka; reset via email (Supabase), bukan pertanyaan keamanan/Recovery Key.
- SATU akun per toko (Kasir, kewenangan penuh). Menu Pengaturan → Akun & Password (ganti password
  sendiri, email, tautkan Google, recovery email). Tidak ada tambah/undang pengguna. Approval berpassword
  untuk aksi destruktif = password akun tunggal itu.

## 5. Hot Exit auto-save & pemulihan (ala VS Code)
- Draf ≠ resmi: ketikan form produk/ubah harga/transaksi/pembelian/kalkulator/diskon hanya ke ruang draf;
  TIDAK menyentuh tabel transaksi/stok resmi sampai finalisasi.
- Auto-save TANPA error validasi (harga kosong / qty 0 boleh di draf).
- Berlapis: buffer draf lokal ~10 ms (coalesced); debounce 1–2 detik setelah berhenti mengetik → kirim
  salinan draf ke Supabase.
- Titik kecil di samping judul tab/halaman ber-perubahan belum final; hilang begitu resmi tersimpan.
- Pemulihan: catat halaman/tab terakhir, id draf, susunan tab, kolom fokus; buka ulang → langsung halaman
  input terakhir dengan isian + posisi kursor + titik belum tersimpan, bukan beranda.
- Jalur pengaman: halaman terakhir tak dikenali / draf sudah diproses → halaman utama kasir tanpa error.
- Draf dihapus HANYA bersamaan simpan resmi sukses; mati listrik tengah simpan → rollback + draf utuh.
- Draf lintas perangkat di Supabase; version counter; konflik edit bersamaan → prompt pilih/merge, jangan
  overwrite diam. Buffer lokal terenkripsi (kunci di Credential Manager); hanya draf + workspace.

## 6. Google Drive, rotasi tahunan & kompaksi (kuota gratis)
- Label tiap file: tahun buku + kategori (laporan/invoice/logo/aset). Logo & aset tetap = aset permanen.
- Siklus: pertahankan tahun berjalan + satu tahun buku sebelumnya penuh.
- Pemicu rotasi & kompaksi: PERTAMA KALI aplikasi dibuka online di tahun baru (bukan cron kalender tetap);
  tanggal/jam/bulan/tahun eksekusi = waktu nyata saat dibuka; prosedur server idempoten + lock.
- Urutan wajib: (1) catch-up tutup buku tahunan bila terlewat → LPJ/rekap tahun lalu terbit; (2) VERIFIKASI
  rekap tahun lalu terunggah utuh ke Drive (checksum/size cocok); (3) hapus PERMANEN (bukan trash) non-aset
  tahun buku ≤ tahun_berjalan−2; (4) kompaksi detail Postgres tahun ≤ current−2 → arsip Drive (CSV/JSON
  terverifikasi) lalu hapus baris, simpan saldo awal ringkas per akun per tahun (year_summaries).
- Hapus permanen via API Drive agar kuota langsung lega (trash menahan 30 hari).
- Laporan tahun terkompaksi = BACA-SAJA dari arsip Drive; rantai saldo tersambung via year_summaries.
- Riwayat rotasi (tahun, jumlah file, bytes freed, status verifikasi, waktu nyata) tercatat + notifikasi.

## 7. Cache cleaner otomatis 30 menit
- Sasaran: temp cetak/ekspor >30 menit; pangkas cache gambar & webview di bawah batas kecil; log diagnostik
  lama; draf yatim (sudah posting/batal); notifikasi terbaca >30 hari; lepas memori tak terpakai.
- PROTECTED (dilarang sentuh): token sesi, device_id, buffer draf Hot Exit aktif, catatan halaman/tab terakhir.
- Prioritas rendah; lewati satu siklus bila sedang cetak nota / unggah Drive; file terkunci OS/driver
  dilewati tenang, dibersihkan siklus berikutnya.
- Pengaturan: waktu bersih terakhir + bytes freed + tombol bersih manual + daftar protected read-only.

## 8. Kalkulator kasir, diskon manual & pemisahan pendapatan/hutang
- Kalkulator terintegrasi area transaksi: jumlah barang, ×/+, subtotal, diskon, total; tanpa aplikasi
  terpisah; seluruh angka masuk buffer draf Hot Exit.
- Diskon DIBERIKAN MANUAL OLEH KASIR: nominal atau persentase, per item & per transaksi; tanpa diskon
  otomatis/promo; mengurangi omzet (net); CUKUP TERAUDIT (user, waktu, nilai, alasan opsional), tanpa approval.
- Uang diterima + pecahan cepat + uang pas. Diterima ≥ total → selisih = kembalian, LUNAS. Diterima < total
  (0 = hutang penuh; sebagian = uang muka) → selisih = hutang tertahan.
- Kartu Pendapatan Lancar = kas benar-benar masuk periode terpilih (lunas + uang muka + cicilan diterima).
- Kartu Pendapatan dengan Hutang = omzet diakui belum dibayar + jumlah nota/pelanggan tanggungan.
- Total Pendapatan Tercatat = Lancar + Hutang, tanpa double count.
- Cicilan = riwayat pelunasan terpisah terhubung nota asal; saat dibayar, Hutang berkurang & Lancar bertambah
  nominal sama; total tercatat TIDAK berubah / tidak double count.
- Piutang lama (Pemdes) & hutang pelanggan baru SATU modul (aging lancar/1–30/31–60/>60, pengingat H-3 &
  jatuh tempo editable, rekap penagihan); invoice Pemdes F4 tetap ada.

## 9. Bell Badge notifikasi (tahan 4 detik + log)
- Ikon lonceng sudut atas + lencana angka belum dibaca; sembunyi bila 0; "99+" bila >99.
- Kejadian baru: lonceng berayun singkat; lencana +1; banner pratinjau mengembang di samping ikon (judul +
  ringkasan), tanpa menutupi area kasir; tahan TEPAT 4 detik + cincin/garis hitung mundur tipis.
- Hover kursor → hitung mundur BERHENTI pada sisa waktu; kursor menjauh → lanjut.
- Setelah 4 detik → banner menutup halus; TIDAK menghapus notifikasi / TIDAK mengurangi lencana.
- Klik lonceng → panel log (terbaru→terlama; waktu, kategori, unread, tandai semua dibaca → lencana kosong);
  bila banner masih tampil → ditutup, panel dibuka.
- Kejadian: penjualan/pembelian baru (lunas/sebagian/hutang); cicilan (Hutang→Lancar); pemulihan Hot Exit;
  status unggah Drive + ringkasan rotasi/kompaksi; hasil cleaner 30 menit; peringatan perangkat baru.
- Log terpusat Supabase (perlindungan akun + device) → selaras lintas perangkat.

## 10. Modul & kebutuhan fungsional (online)
M1 POS + kalkulator + diskon manual Kasir; grid/pencarian/barcode HID; hold/recall; price override teraudit;
   shortcut F12/F2/F3/F4/F8/Esc + panduan on-screen + numpad-friendly; stok negatif blokir + override
   berpassword; nota unik server sequence (void tidak reuse).
M2 Master: kode auto-rollover ATK/PR/LB/CT; layanan digital tanpa kode stok; jasa NON-STOK; satuan+konversi
   (1 rim=500); stok min 2; barcode Code128; import/export Excel; Cetak Katalog PDF/Excel; soft-delete.
M3 Restok tunai tanpa supplier + unggah nota→Drive; HPP moving average server; sumber Kas/GoPay/Bank;
   opname + Berita Acara; konsumsi kertas fotocopy/print per lembar.
M4 Unit khusus: banner (P×L×35.000+desain 25.000+mata ayam×2.000 editable); PLN pascabayar bulat 500 ke
   atas, omzet=layanan+selisih, GoPay potong pokok+adm bank; PLN token nominal+admin + input token 20 digit
   tanpa pembulatan; pulsa/e-wallet margin 2.000; paket data 0; editable per produk.
M5 Piutang/hutang TERSATU: bon terdaftar, uang muka, cicilan (riwayat terhubung nota asal), aging,
   pengingat H-3 & jatuh tempo editable, rekap penagihan; invoice Pemdes F4.
M6 Saldo GoPay SATU akun; top-up + admin manual (default 1.500; promo 2 gratis awal bulan = keterangan
   opsional tanpa counter); rekonsiliasi manual vs mutasi + jurnal selisih beralasan.
M7 Kas & beban MANUAL berkategori (5-311 admin bank/top-up); penerimaan lain (hibah/bunga); setoran modal;
   penarikan modal; transfer Kas↔GoPay↔Bank; kas harian; opname harian+awal bulan.
M8 Retur & void beralasan + jurnal pembalik + bukti RETUR; retur lintas periode di periode berjalan ref
   nota asal; refund QRIS manual dicatat.
M9 Aset garis lurus konvensi bulan penuh nilai sisa 0; tanah dikecualikan; penyusutan bulanan+catch-up;
   pelepasan untung/rugi; daftar aset PDF/Excel.
M10 Payroll CRUD karyawan (gaji default 500.000, tunjangan, potongan, status); unik per karyawan+periode;
   slip F4; bayar manual; jurnal gaji; riwayat.
M11 Akuntansi: double-entry server; jurnal umum manual beralasan teraudit tunduk period lock; COA +
   Tambah Akun (tipe+induk→kode auto, saldo normal auto, mengalir ke laporan); laporan wajib: Rekap
   Transaksi Bulanan, COA, Neraca, Laba Rugi, Arus Kas, Neraca Saldo, Perubahan Ekuitas, Katalog Barang
   (+Jurnal & Buku Besar); PDF F4 + Excel rumus hidup; unggah Drive; tahun terkompaksi = baca-saja arsip.
M11b Manajerial: margin per produk/unit, best seller, kartu stok & valuasi, rekap pembelian, rekap kas per
   Kasir, daftar aset, rekap GoPay & rekonsiliasi, aging.
M12 Tutup buku: bulanan 23:59 + catch-up; tahunan 31 Des 23:59 → grace 1 Jan 00:00–01:00 (input susulan
   teraudit) → 01:00 kunci + LPJ terbit; bila tertutup/offline → catch-up berurutan saat pertama dibuka
   (timestamp nyata); rantai saldo + rekalkulasi reopen; opname awal bulan selisih beralasan; Berita Acara
   Tutup Buku F4 terarsip; rotasi & kompaksi first-open (§6).
M13 Arsip Drive: nota restok/bukti top-up/bukti pajak/bukti lapor → Drive bertagging (tahun+kategori),
   metadata Supabase; TIDAK dilampirkan ke LPJ.
M14 Pajak 0,5%×omzet bulanan otomatis server (Dr 5-601/Cr 2-202); tampil omzet-setelah-pajak &
   laba-setelah-pajak; dibayar manual + tanggal lapor + BPE/NTPN + bukti Drive; akumulasi 12 = Σ12;
   checklist Coretax (Neraca+LR F4 tanpa logo).
M15 Bagi hasil omzet bulanan <4jt 1% / ≥4jt 10% / 0=0 editable; accrual Dr 5-701/Cr 2-201; bayar manual;
   approval berpassword; rekap tahunan; kesepakatan Pemdes tanpa Perdes.
M16 LPJ bundel F4 = 12×(LR+Neraca) + Rekap Pajak 12 + Rekap Bagi Hasil 12 + LR & Neraca tahunan (28 hal);
   tanpa cover/pengesahan/daftar isi/bukti; terbit 1 Jan 01:00 (atau catch-up); unggah Drive.
M17 Cetak: 6 struk 58mm (Lampiran D) + invoice F4 + slip F4; DUPLIKAT + log; printer ganda + tes; antrean
   lokal persist + retry; temp dibersihkan cleaner 30 menit.
M18 Sistem/Pengaturan: profil & logo satu sumber (logo→Drive aset permanen); tema light/dark; About versi+
   changelog; Template Teks editable teraudit; QRIS statis upload tervalidasi + toggle + preview 220;
   mode latihan flag per toko + alur Bersihkan Data Latihan (purge server); ambang notifikasi editable
   (deposit tipis 50.000); Akun & Password (akun tunggal Kasir).
M19 Auth/perangkat/sesi (§4). M20 Hot Exit + workspace (§5). M21 Drive rotasi first-open + verifikasi +
   kompaksi (§6). M22 Cache cleaner 30 menit (§7). M23 Bell Badge 4 detik + log (§9). M24 Offline guard
   (banner + kunci simpan/posting; draf lokal aman; pulih → sync).

## 11. Aturan bisnis (BR)
BR-01 jam 00:00–23:59 tanpa shift/label luar jam. BR-02 HPP moving average. BR-03 penyusutan garis lurus
bulan penuh nilai sisa 0 tanah dikecualikan. BR-04 tanpa surcharge QRIS; admin GoPay manual. BR-05 omzet =
pendapatan usaha net diskon manual (4-1xx+4-2xx+4-201); pokok PPOB & 4-900 bukan omzet pajak/bagi hasil.
BR-06 stok min 2. BR-07 rantai saldo + reopen rekalkulasi. BR-08 saldo awal wizard = setoran modal Dr
aset/Cr 3-101 termasuk subledger (anti double-count import). BR-09 bulat 500 ke atas hanya pascabayar.
BR-10 pajak 0,5%×omzet bulanan rupiah terdekat. BR-11 bagi hasil tier 1/10/0 omzet bulanan rupiah terdekat.
BR-12 margin per produk editable. BR-13 semua beban manual kecuali pajak. BR-14 nota unik tidak reuse.
BR-15 konsumsi kertas fotocopy/print per lembar; tinta/toner/material banner beban manual; jasa non-stok.
BR-16 penyusutan bulan penuh. BR-17 payroll unik per karyawan+periode. BR-18 reset email. BR-19 template
teks editable teraudit. BR-20 QRIS statis tervalidasi+toggle+preview. BR-21 draf ≠ resmi; auto-save tanpa
validasi. BR-22 lokal ~10ms coalesced; remote debounce 1–2s. BR-23 draf hapus hanya saat simpan resmi
sukses; mati listrik tengah simpan → rollback + draf utuh. BR-24 restore halaman/tab/fokus/kursor terakhir;
fallback kasir. BR-25 offline banner + kunci simpan/posting; draf lokal aman. BR-26 maks 3 perangkat per
toko cek server atomik; ke-4 → Kelola Perangkat; cabut → slot bebas; dicabut → sesi invalid real-time.
BR-27 RLS wajib akun + device aktif. BR-28 token/refresh/device di Credential Manager; auto-resume.
BR-29 logout flush draf dulu; sesi hanya perangkat ini; bersihkan token+memori. BR-30 Drive rotasi first-open online di tahun baru (waktu nyata); verifikasi rekap tahun lalu sebelum hapus permanen non-aset ≤ current−2; aset permanen aman. BR-31 cleaner 30 menit sasaran+protected; skip saat cetak/unggah; skip file terkunci; transparansi. BR-32 kalkulator masuk draf; diterima≥total→
lunas+kembali; <total→hutang (0 penuh / sebagian DP). BR-33 Lancar = kas masuk (lunas+DP+cicilan) periode;
Hutang = omzet tertahan + count; Total = Lancar+Hutang tanpa double count; cicilan memindahkan Hutang→Lancar
nominal sama. BR-34 bell hide 0/99+; ayun; banner 4 detik + countdown; hover pause/resume; auto-hide tetap
unread; klik buka log + tutup banner; mark-all-read. BR-35 log Supabase selaras lintas perangkat. BR-36
password min 10; error netral; jeda bertahap. BR-37 Google OAuth browser OS PKCE+state loopback ditutup
setelah; satu consent identitas+drive.file. BR-38 kompaksi first-open tahun ≤ current−2 → Drive terverifikasi
lalu hapus baris Postgres, simpan year_summaries; laporan tahun lama baca-saja arsip. BR-39 diskon MANUAL
Kasir (nominal/% per item & per transaksi) mengurangi omzet net; CUKUP TERAUDIT; tanpa diskon otomatis.
BR-40 jadwal/prosedur server zona WIB; catch-up timestamp nyata. BR-41 draf version counter; konflik →
prompt pilih/merge. BR-42 peran TUNGGAL Kasir (satu akun per toko, kewenangan penuh; label struk Ksr;
tanpa role/sub-akun lain). BR-43 approval berpassword HANYA aksi destruktif (void besar, hapus master,
buka periode, override stok negatif). BR-44 Google Sign Up/Sign In memakai satu tombol; sesi pending
terkunci sampai OTP; OTP 6 angka acak TTL 3–5 menit, HMAC hash, sekali pakai, 3 salah invalidasi, resend
60 detik; hanya perangkat verified+trusted yang dihitung aktif (maksimal 3).

## 12. NFR
Online inti; posting butuh jaringan; startup <5s; ketikan→buffer ≤10ms; debounce remote 1–2s; banner
offline <2s; pemulihan Hot Exit ke halaman+kursor; lintas perangkat identik; batas 3 perangkat atomik;
RLS akun+device; Credential Manager; kuota gratis aman (DB kecil, dokumen Drive, rotasi first-open,
kompaksi, cleaner); cleaner 30 menit protected; bell 4 detik presisi + hover pause; transaksi resmi atomic
server; audit append-only + hash-chain + verifikasi; printer offline detection + antrean retry; shortcut +
undo + toast Urungkan; F4 konsisten; kompresi gambar (LPJ ≤±50MB); pagination; kapasitas 5.000 produk /
500 trx per hari; retensi Drive current+previous; manual SmartScreen guidance; changelog/About.

## 13. Keputusan terkunci v4.0
1 100% online Supabase+Drive; lokal hanya buffer draf. 2 Hot Exit ala VS Code. 3 Maks 3 perangkat per toko
atomik + Kelola Perangkat + RLS device. 4 Credential Manager + auto-resume. 5 Google OAuth PKCE browser OS
+ drive.file. 6 Logout panel (flush draf, sesi perangkat ini, Kunci Layar). 7 Drive rotasi & kompaksi
FIRST-OPEN online di tahun baru (waktu nyata), verifikasi sebelum hapus permanen ≤ current−2; aset permanen
aman; current+previous. 8 Cleaner 30 menit + protected + skip cetak/unggah. 9 Kalkulator + diskon MANUAL
Kasir (cukup teraudit) + lunas/sebagian/hutang + Lancar/Hutang/Total tanpa double count + cicilan memindahkan.
10 Bell Badge 4 detik hover-pause + log Supabase. 11 Offline banner + kunci simpan. 12 Password min 10 +
error netral + jeda bertahap. 13 SATU akun per toko, label peran Kasir (kewenangan penuh), struk Ksr;
tanpa sub-akun; menu Akun & Password. 14 GoPay/QRIS manual. 15 Piutang/hutang tersatu + invoice Pemdes.
16 Kompaksi demi kuota gratis (hapus detail lama setelah arsip terverifikasi); tahun lama baca-saja arsip.
17 Mode latihan flag per toko + purge server. 18 Bisnis retained (pajak, bagi hasil, LPJ, struk, F4, COA,
mapping, HPP, stok blokir, soft-delete, nota unik, jam, tutup buku+grace, beban manual, tanpa surcharge,
footer ganda, margin 0 paket data, bulat 500 pascabayar, tanah, jasa non-stok, payroll unik). 19 Diskon net
omzet. 20 Jadwal server WIB + catch-up timestamp nyata. 21 Draf version anti-overwrite. 22 Approval
berpassword HANYA aksi destruktif.

## 14. Definisi metrik & invarian (QC / Data Analyst)
Metrik: Omzet = pendapatan usaha net diskon manual (4-1xx+4-2xx+4-201); Pendapatan Lancar periode = Σ kas
masuk (lunas+DP+cicilan); Pendapatan dengan Hutang = Σ omzet diakui belum dibayar + count nota/pelanggan;
Total Tercatat = Lancar+Hutang; Kas Laci = saldo kas tunai; Saldo GoPay = saldo akun GoPay; % vs kemarin
guard nol; unit terlaris argmax omzet; margin = (harga−HPP snapshot)/harga; valuasi = Σ qty×HPP; aging =
hari ini−jatuh tempo; pajak = round(0,005×omzet); PADes = tier×omzet; saldo akun = Σ(debit−kredit) normal.
Invarian: I1 jurnal Σd=Σk; I2 neraca & neraca saldo balance; I3 rantai saldo; I4 akumulasi=Σ12; I5 nota
unik; I6 subledger=GL; I7 HPP snapshot immutable; I8 audit chain verified; I9 Drive verify-before-delete;
I10 period lock menolak tulis kecuali reopen/grace; I11 stok≥0 kecuali override; I12 payroll unik; I13
draf≠resmi; I14 perangkat aktif ≤3; I15 rotasi verify-before-delete; I16 cleaner tidak sentuh protected;
I17 Lancar+Hutang=Total tanpa double count; I18 bell unread konsisten lintas perangkat; I19 draf version
anti-overwrite; I20 hanya SATU akun per toko (peran Kasir kewenangan penuh; label struk Ksr); I21 diskon
hanya manual Kasir & net omzet & teraudit; I22 kompaksi hanya setelah arsip terverifikasi + year_summaries.

## 15. Roadmap & gate (online)
P1 scaffold + skema Supabase + RLS + klien; P2 auth Google/email + Credential Manager + batas 3 perangkat;
P3 Hot Exit draf + workspace; P4 onboarding + COA + saldo awal subledger; P5 mesin jurnal server + COA add;
P6 POS + kalkulator + diskon manual + hold; P7 bayar lunas/sebagian/hutang + pembulatan + margin; P8 struk 6
+ print lokal + temp; P9 GoPay + beban manual + penerimaan lain; P10 persediaan + opname; P11 piutang/hutang
tersatu + cicilan + invoice F4; P12 laporan 8 + Excel + unggah Drive; P13 tutup buku + grace + catch-up;
P14 pajak + bagi hasil + LPJ + Drive; P15 aset + payroll; P16 Drive rotasi first-open + verifikasi + kompaksi;
P17 cache cleaner; P18 Bell Badge + log sync; P19 UI shell + dashboard cards + offline banner + Kunci Layar +
panel logout + Kelola Perangkat; P20 hardening + installer + manual + UAT online; P21 Google + OTP MFA,
trusted device, Edge Function, dan panduan penyedia email/WhatsApp.
Gate QC §16 (Q1–Q13) + gate bisnis (balance, rantai, pajak, tier, LPJ, struk 32 kolom, printer ganda,
installer PC bersih, OTP MFA/trusted device) wajib lulus sebelum lanjut/operasional.

## 16. Daftar uji QC & keandalan (wajib lulus)
Q1 Mati listrik tanpa UPS: setengah form/kalkulator kolom wajib kosong → putus paksa → buka ulang mendarat
   halaman input terakhir, nilai+kursor+titik belum tersimpan utuh, TANPA error validasi.
Q2 Dua perangkat identik (data/tab/draf/notif); login ke-4 DITOLAK server → Kelola Perangkat; cabut →
   pengganti langsung boleh.
Q3 Putus jaringan: banner muncul; simpan terkunci; ketikan aman di buffer lokal sampai pulih.
Q4 Rotasi first-open: simulasi buka online pertama di 2028 → rekap 2027 terverifikasi terunggah DULU, baru
   non-aset ≤2026 dihapus permanen; logo/aset utuh; waktu eksekusi = waktu nyata dibuka.
Q5 Cleaner 30 menit (auto+manual): sampah berkurang TANPA menghapus draf aktif/token/device_id.
Q6 Akurasi Lancar/Hutang: lunas, sebagian, hutang penuh, beberapa cicilan → kartu tepat, total tidak double.
Q7 Bell 4 detik: ayun + lencana +1 + banner tahan 4 detik (pause hover, lanjut keluar) lalu hilang; pesan
   utuh di log.
Q8 Konflik draf dua perangkat: version mismatch → prompt pilih/merge, tidak overwrite.
Q9 Logout offline: flush draf / konfirmasi simpan-lokal; sesi perangkat lain tidak terganggu.
Q10 RLS device: token bocor + perangkat tak terdaftar → baca/tulis DITOLAK.
Q11 Kompaksi: tahun ≤ current−2 diarsip Drive terverifikasi → baris Postgres dihapus; year_summaries
   tersambung; laporan tahun lama baca-saja arsip; rantai saldo tetap benar.
Q12 Diskon manual Kasir: nominal/% per item & per transaksi mengurangi omzet net; teraudit; tanpa diskon
   otomatis; tanpa approval (approval hanya aksi destruktif lain).
Q13 Google satu tombol membuat/melanjutkan profil; pending ditolak RLS; OTP TTL/single-use/3 salah/
   cooldown 60 detik; trusted device tanpa OTP harian; logout/revoke wajib OTP; perangkat ke-4 ditolak
   sampai pencabutan + OTP.

## 17. Go-live, sign-off, maintenance
Go-live: data latihan di-purge; saldo awal subledger balance; profil+logo (Drive aset permanen); Drive
terhubung + rotasi/kompaksi teruji; printer thermal+F4 tes; batas perangkat teruji; cleaner teruji; Bell
teruji; Hot Exit teruji; tier & tarif dikonfirmasi; manual dibaca; sign-off.
| Peran | Nama | Tanggal | Tanda tangan |
|---|---|---|---|
| Pengelola BUMDes (Ketua) | | | |
| Kasir (operator) | | | |
| Pengembang/AI operator | | | |
Maintenance: uji rotasi/kompaksi first-open (simulasi tahun baru); uji Hot Exit berkala; pantau kuota
Supabase/Drive; changelog tiap versi; perubahan aturan = update dokumen dulu baru prompt targeted.

## Lampiran A — Journal mapping (server)
| Transaksi | Debit | Kredit |
|---|---|---|
| Pembukaan saldo awal (incl subledger) | 1-100/1-101/1-105/1-110/1-200/1-210/1-220 | 3-101 "Setoran Saldo Awal" |
| Penjualan tunai/QRIS/bon | 1-100/1-101/1-110 | 4-1xx per unit (net diskon manual) |
| HPP penjualan | 5-100 | 1-200 |
| PLN pascabayar | 1-100 total bulat | 1-101 (pokok+adm bank) + 4-201 (layanan+selisih) |
| PLN token/pulsa/paket data/e-wallet | 1-100 nominal+admin | 1-101 nominal + 4-2xx margin (paket data 0) |
| Top-up GoPay | 1-101 | 1-100/1-105 |
| Admin top-up/bank manual | 5-311 | 1-100/1-101/1-105 |
| Transfer GoPay↔Bank↔Kas | 1-105/1-100 | 1-101/1-100 |
| Restok tunai | 1-200 | 1-100/1-101/1-105 |
| Adjust stok rugi | 5-200 | 1-200 |
| Beban manual | 5-3xx/5-900 | 1-100/1-101/1-105 |
| Hibah/bunga | 1-100/1-105 | 4-900 |
| Sewa>1 periode/amortisasi | 1-130 / 5-307 | 1-100 / 1-130 |
| Beli aset/penyusutan | 1-210/1-220 / 5-309 | 1-100 / 1-290 |
| Pelepasan aset | 1-100+1-290 (+5-900 rugi) | 1-210/1-220 (+4-900 untung) |
| Setoran/penarikan modal | 1-100 / 3-200 | 3-101 / 1-100 |
| Gaji | 5-301 | 1-100/1-105 |
| Pajak 0,5% bulanan otomatis | 5-601 | 2-202 |
| Bayar pajak manual | 2-202 | 1-100/1-105 |
| Bagi hasil accrual | 5-701 | 2-201 |
| Bayar PADes | 2-201 | 1-100/1-105 |
| Cicilan pelunasan | 1-100/1-101/1-105 | 1-110 |
| Retur/void | pembalikan penjualan & HPP | kas/piutang/GoPay + persediaan |
| Selisih opname | 5-900 kurang / 4-900 lebih | 1-100 |
| Tutup buku | 4-xxx→3-900→3-300 | 5-xxx→3-900 |

## Lampiran B — COA default
Aset: 1-100 Kas Tunai; 1-101 Saldo GoPay tunggal; 1-105 Bank; 1-110 Piutang; 1-130 Dibayar di Muka;
1-200 Persediaan; 1-210 Tanah/Bangunan (tanah tidak disusutkan); 1-220 Aset Tetap Lain; 1-290 Akum
Penyusutan kontra. Kewajiban: 2-101 Hutang Lancar; 2-201 Utang PADes; 2-202 Utang Pajak; 2-301 Hutang
Jangka Panjang. Ekuitas: 3-101 Modal Disetor; 3-200 Penarikan Modal/Distribusi Laba; 3-300 Laba Ditahan;
3-900 Ikhtisar Laba sementara. Pendapatan: 4-1xx per unit; 4-201 jasa PLN; 4-2xx margin digital; 4-900
lain-lain (bukan omzet pajak/bagi hasil). Beban: 5-100 HPP; 5-200 kerugian persediaan; 5-301 gaji; 5-302
ATK; 5-303 konsumsi; 5-304 transport; 5-305 listrik/air sendiri; 5-306 internet; 5-307 sewa; 5-308
perawatan; 5-309 penyusutan; 5-310 perlengkapan; 5-311 admin bank/top-up; 5-601 pajak; 5-701 bagi hasil;
5-900 lain-lain. Akun baru via Tambah Akun mengalir ke laporan sesuai tipe/induk.

## Lampiran C — Format laporan F4 profesional
F4 215×330mm margin 15/20/15/15; Arial 10pt tubuh/12pt bold judul/9pt italic catatan; angka tabular kanan;
negatif dalam kurung; indent 0/5/10mm; kepala 4 baris center (entitas→judul uppercase→periode→"(Disajikan
dalam Rupiah, kecuali dinyatakan lain)"); kolom Uraian|Ref 15mm|kini 30mm|pembanding 30mm toggle; dot
leader ON Neraca&LR; garis tunggal 0,75pt atas subtotal, ganda 1,5pt bawah total akhir. LR: pendapatan per
unit→OMZET→HPP→Laba Kotor→beban manual→jumlah beban→Laba Usaha→lain→Sebelum Pajak→Pajak 0,5%×OMZET→LABA
BERSIH SETELAH PAJAK (ganda)→info bagi hasil→laba ditahan. Neraca: Aset Lancar (Kas&Setara [1-100+1-101+
1-105], Piutang, Persediaan, Dibayar di Muka)→Tidak Lancar (aset tetap, akum kurung)→JUMLAH ASET;
Liabilitas (lancar 2-101+2-201+2-202; panjang 2-301)→Ekuitas (3-101,(3-200),3-300,laba berjalan)→JUMLAH
LIABILITAS+EKUITAS; badge balance. Arus Kas operasi/investasi/pendanaan + rantai saldo + rekonsiliasi.
Ekuitas matriks. Neraca Saldo debit=kredit. Jurnal&Buku Besar saldo berjalan+filter. Rekap Transaksi
Bulanan per hari/unit + kolom pajak & bagi hasil. Katalog kode/nama/kategori/satuan/HPP/harga/stok/min/
barcode. Tanda tangan tempat+tanggal profil; Kasir | Ketua; ruang 25mm; stempel opsional; versi SPT
TANPA logo/kop. Excel rumus hidup antar sheet + #.##0 + header proteksi + freeze. PDF selectable +
bookmark. LPJ 28 halaman tanpa cover/pengesahan/bukti. Tahun terkompaksi = baca-saja arsip Drive.

## Lampiran D — Keluarga struk 58mm (32 kolom Font A 12×24, logo raster tengah)
Kepala: logo→"BUMDES BANYU BENING"→alamat→telp→garis putus→No TRX+tanggal | Ksr : <nama akun>+jam→
garis putus. (Label peran di struk = Ksr, sesuai gambar contoh.)
1 PENJUALAN: item wrap ≤32 + harga×qty+satuan→subtotal kanan; diskon manual per item/transaksi tampil;
  kiri kebijakan retur (±16 kolom) | kanan TOTAL tinggi-ganda + metode + KEMBALI; footer terima kasih.
2 TAGIHAN LISTRIK: IDPEL/NAMA/TRF DAYA/TAGIHAN/PEMAKAIAN/BL TH/ADM BANK/BIAYA LYN/DENDA→TOTAL BAYAR
  tinggi-ganda + "(dibulatkan ke kelipatan Rp500)"; footer DUA BARIS klaim PLN + "Bukti pembayaran loket
  BUMDes Banyu Bening"; terima kasih.
3 TOKEN LISTRIK: IDPEL/NAMA/TRF DAYA/NOMINAL/BIAYA LYN→TOTAL BAYAR; "--- TOKEN ---" + token 20 digit
  TINGGI-GANDA LEBAR NORMAL (24 char 1 baris); footer dua baris; terima kasih.
4 PULSA: NO HP/PEMBELIAN/NOMINAL/BIAYA LYN→TOTAL BAYAR; "Mohon konfirmasi jika pulsa telah masuk"; terima kasih.
5 PAKET DATA: NO HP/PEMBELIAN wrap/NOMINAL/BIAYA LYN Rp 0→TOTAL BAYAR; "Mohon konfirmasi jika paket telah
  masuk"; terima kasih.
6 TOP UP E-WALLET: E-WALLET/NO AKUN/NOMINAL/BIAYA LYN→TOTAL BAYAR; "Mohon konfirmasi jika saldo telah
  masuk"; terima kasih. Cetak ulang = DUPLIKAT + log.

## Lampiran E — Invoice & Slip F4 (berlogo)
Invoice: kepala kiri logo 25mm+nama 14pt+alamat/telp/email 9pt; kanan INVOICE 24pt + Referensi/Tanggal/
Jatuh Tempo/Status pill; garis 1pt; INFO PERUSAHAAN & TAGIHAN UNTUK (10pt bold garis bawah 0,75pt); tabel
header gelap putih 9pt (No 8/Kode 30/Nama 72/QTY 15/Harga 25/Total 25mm); total kanan 60mm (Subtotal/
Diskon/Total/Terbayar/Sisa bold merah); kiri Keterangan+Syarat bernomor; kanan tempat+tanggal+nama bold+
ruang 20mm+"Stempel BUMDes"+"( Pengurus BUMDes )".
Slip: logo 20mm+nama 12pt+alamat 9pt; judul SLIP GAJI KARYAWAN 12pt garis bawah+periode; info dua kolom;
tabel 3 kolom (20/90/40mm) PENGHASILAN&POTONGAN (kurung merah); TOTAL DITERIMA 10pt kotak 1pt; Terbilang
9pt italic; tanda tangan Kasir | Penerima ruang 25mm; footer 8pt.

## Lampiran F — Design system
Palet wajib tiap layar: sky #0EA5E9 (hover #0284C7); navy #0C4A6E sidebar/topbar; yellow #FACC15 Hold/
siaga; amber #F59E0B warning; green #22C55E/teks #15803D sukses; red #EF4444/teks #B91C1C bahaya; teal
#14B8A6 QRIS; violet #8B5CF6 pajak/LPJ; netral paper #F5F9FC/kartu #FFF/border #E2E8F0/ink #0F172A/slate
#64748B; dark bg #0B1220/kartu #101A2C/border #243247/teks #E6EEF7. Kontras ≥4.5:1. Inter 14 dasar/judul
20 semibold/sub 12/label tabel 11 uppercase/isi 13; angka tabular. Grid 8px; gap 16; padding kartu 16;
radius kartu 8/tombol 6(auth 8)/pill 9999/input 6(auth 8); bayangan lembut; topbar 56; sidebar 240 navy
item 38 ikon 16 aktif garis kiri 3 sky; footer "Jam 00:00–23:59 · Tutup Buku Akhir Bulan 23:59". Komponen:
tombol primary sky 36(auth 44)/secondary/outline/danger/success/hold yellow; pill LUNAS-Tunai green/
LUNAS-QRIS teal/BON-PIUTANG yellow/VOID red/Habis red/Sisa n amber/Unpaid red/Paid green; KPI border-kiri
4 aksen + sparkline; grafik 6 hue + label langsung + sumbu/bulan dinamis; tabel header #F5F9FC baris 44
pagination; modal 420/560 overlay rgba(15,23,42,.45) Esc; toast kanan-bawah + Urungkan 5s; empty/loading/
error inline. State: offline banner + kunci simpan; hot-exit titik belum disimpan; bell badge + banner 4s
countdown; Kunci Layar overlay; lockout banner; grace banner; periode terkunci badge; dark; validasi ring
red; konfirmasi destruktif + approval password; diskon manual input Kasir; badge peran Kasir.

## Lampiran G — Spesifikasi layar (px @1366×768; sidebar 240 + topbar 56)
L01 Sign In: split 50:50; kiri form 440 (logo 40; heading 26; sub 13; tombol Google full-width; divider
  "atau"; email+password 44 radius 8 + toggle mata; "Lupa password?" sky; error netral inline 12 red; jeda
  bertahap banner; tautan Sign Up; footer v4.0 © 2026). Kanan gradasi sky→navy + 3 chip (100% Online, LPJ
  Otomatis, Struk 58mm). Tanpa akun demo. L01-A OTP: tujuan tersamar, countdown 5 menit, resend 60 detik,
  input 6 angka, Ganti Akun, dan layar batas perangkat dengan Kelola Perangkat/Coba Lagi.
L02 Sign Up: kiri form (nama toko, email, password min 10 + meter, konfirmasi, info verifikasi email;
  tombol Google satu langkah; tautan Sign In). Setelah daftar email → layar verifikasi.
L03 Verifikasi/Reset: kartu center (status verifikasi / form reset email / form password baru min 10).
L04 Kelola Perangkat: kartu center daftar maks 3 (nama komputer, device_id pendek, waktu aktif terakhir,
  badge "perangkat ini"); Cabut red + konfirmasi; catatan slot penuh; setelah cabut → lanjut masuk.
L05 Panel Profil: status koneksi + sync draf; status Drive; lepas slot perangkat; Kunci Layar; Logout red;
  info akun tunggal (nama, email, peran Kasir, status Drive/perangkat).
L06 Kunci Layar: overlay navy blur + logo + password/PIN + sky Buka Kunci (sesi tetap).
L07 Onboarding Wizard: stepper (Profil→COA & Saldo Awal subledger→Tes printer & QRIS→Hubungkan Drive→Data
  latihan opsional→Ringkasan). Tidak balance → blokir.
L08 Dashboard: KPI utama 4 (Pendapatan Lancar green, Pendapatan dengan Hutang yellow, Total Tercatat sky,
  Kas Laci navy) + sekunder (Saldo GoPay, Piutang outstanding, Omzet hari ini, Stok rendah); grafik 6 bulan
  dinamis + label langsung; kartu restok; tabel transaksi terakhir; kartu Lancar/Hutang klik → rincian.
L09 POS + Kalkulator + Diskon: kiri 70% grid produk 120×110 + pencarian + chip kategori; kanan 30%
  keranjang + kalkulator (qty, ×/+, subtotal, diskon manual nominal/% per item & transaksi, total); uang
  diterima + pecahan cepat + uang pas; kembali otomatis atau hutang tertahan; Hold F3 yellow / Batal Esc
  red / BAYAR F2 green; titik belum disimpan; overlay panduan shortcut; numpad-friendly; topbar
  `Kasir: <nama>`.
L10 Modal Bayar 420: tab Tunai/QRIS/Bon-Sebagian; Tunai diterima+kembali; QRIS QR 220 + konfirmasi;
  Bon/Sebagian pelanggan + jatuh tempo + uang muka; ringkas Lancar vs Hutang live; Simpan & Cetak green.
L11 Hold/Recall drawer 360 (daftar hold + Recall/Hapus); kosong empty state.
L12 Katalog: tab filter; tabel Kode/Nama(thumbnail)/Kategori/Stok("Jasa")/HPP/Harga Jual/Aksi; Import/
  Export Excel; Cetak Katalog; pagination; soft-delete; pill stok.
L13 Form Produk/Restok/Opname (modal 560 / halaman): field lengkap + unggah nota→Drive; preview HPP;
  opname sistem vs fisik + alasan → jurnal + Berita Acara.
L14 Riwayat: toolbar filter + Export; tabel + VOID strikethrough; drawer 380 (rincian + jurnal + Cetak
  Ulang DUPLIKAT / Retur / Void); toast undo.
L15 Piutang/Hutang tersatu + cicilan + Editor Invoice: daftar aging + riwayat cicilan terhubung nota asal;
  editor split 40/60 pratinjau F4 live + Unduh/Cetak/Kirim WhatsApp(browser OS); cicilan memindahkan
  Hutang→Lancar.
L16 Laporan: sub-menu 8 laporan + katalog + jurnal/buku besar; toolbar periode + komparatif + Unduh PDF F4
  + Excel rumus; kanvas F4 + badge balance; unggah Drive; tahun terkompaksi badge "arsip".
L17 COA: tabel + Tambah Akun (tipe+induk→kode auto) mengalir ke laporan.
L18 Pajak/Bagi Hasil/LPJ: KPI omzet/pajak/laba setelah pajak; banner tier; tabel 12 bulan; akumulasi = Σ12;
  Generate LPJ F4 + unggah Drive; grace banner; checklist Coretax + BPE/NTPN.
L19 Pengaturan hub: kartu Akun & Password (akun tunggal Kasir), COA, Pajak & Bagi Hasil (stepper),
  Drive & Rotasi, Cache & Diagnostik, Printer, Profil & Logo, QRIS Statis, Template Teks, Tema, About;
  footer Simpan green.
L20 Setup Printer: kartu thermal 58mm (driver/port/32 kolom/logo/cut/tes) + kartu F4 (printer/ukuran/
  margin/silent/tes); Antrean Cetak (status + Retry).
L21 Profil & Logo: form entitas + logo (Drive aset permanen) + pratinjau struk/invoice/LPJ; banner SPT
  tanpa logo.
L22 Drive & Rotasi: status sambung + hubungkan; daftar tahun buku (current+previous); jadwal rotasi
  first-open + riwayat hapus permanen (tahun, jumlah file, bytes freed, verifikasi, waktu nyata); tombol
  rotasi manual (verify-before-delete); status kompaksi.
L23 Cache & Diagnostik: waktu bersih terakhir + bytes freed + tombol manual; daftar protected read-only;
  log diagnostik.
L24 Bell panel: dropdown 320 (terbaru→terlama; waktu/kategori/unread; tandai semua dibaca); banner
  pratinjau 4s countdown hover-pause di samping lonceng.
L25 State global: offline banner + kunci simpan; hot-exit titik; grace banner; lockout; Kunci Layar; dark;
  empty/error/loading; konflik draf prompt pilih/merge; input diskon manual Kasir.

## Lampiran H — Glosarium & ERD ringkas
Glosarium: Supabase=sumber kebenaran; RLS=row level security akun+device; drive.file=scope Drive file
buatan aplikasi; Hot Exit=draf pemulihan ala VS Code; buffer draf=penyangga lokal tipis; Credential
Manager=brankas kredensial Windows; device_id=identitas instalasi; Kelola Perangkat=panel slot 3;
Pendapatan Lancar=kas masuk periode; Pendapatan dengan Hutang=omzet tertahan; Total Tercatat=Lancar+
Hutang; Bell Badge=lonceng+lencana+banner 4s; cleaner 30 menit=pembersih cache; rotasi first-open=hapus
permanen non-aset ≤ current−2 saat pertama dibuka online di tahun baru setelah verifikasi; kompaksi=arsip
detail tahun lama ke Drive lalu hapus baris; Kasir=peran tunggal hak penuh (satu akun per toko);
Ksr=label peran di struk; LPJ/COA/HPP/omzet/aging/subledger/hash-chain/F4/ESC/POS/DUPLIKAT/IDPEL/
BL-TH/token/BPE-NTPN/Coretax = seperti sebelumnya.
ERD: stores(1)─(1)users (akun tunggal, peran Kasir); stores(1)─(N)devices; stores(1)─(1)profiles;
stores(1)─(N)coa_accounts; journals(1)─(N)journal_lines; journals(N)─(1)periods; products(1)─(N)
stock_moves & sale_items; sales(1)─(N)sale_items; sales(1)─(0..1)receivables; receivables(1)─(N)
installments; drafts(1)─(1)store+device+version; workspace_state(1)─(1)store+device; notifications(N)─(1)
store; drive_files(N)─(1)store+tahun+kategori; assets(1)─(N)depreciation; employees(1)─(N)payrolls;
tax_months & pades_months(1)─(1)periods; audit_log append-only hash-chain (user=akun tunggal); print_queue
lokal; year_summaries (saldo awal ringkas hasil kompaksi). Saldo akun = turunan journal_lines; sale_items
snapshot HPP; drafts tidak menyentuh tabel resmi.

## Lampiran I — Contoh terverifikasi & risk register
Contoh: PLN 22.240+1.900+2.500=26.640→27.000 selisih 360 omzet 2.860 GoPay 24.140; token/pulsa/e-wallet
50.000+2.000=52.000; paket data 30.000+0; retail 67.000 kembali 33.000 HPP 57.932 laba kotor 9.068; pajak
1.000.000→5.000; bagi hasil 500.000→5.000 / 3.500.000→35.000 / 4.000.000→400.000 / 0→0; rantai 1.250.000→
1.750.000→2.200.000→2.700.000; akumulasi 12 = 30.800.000/154.000/308.000; penyusutan 2.400.000/48=50.000;
LPJ 28 halaman; cicilan 100.000 dari hutang 300.000 → Hutang 200.000 Lancar +100.000 Total tetap; diskon
manual 10% dari 67.000 = 6.700 → omzet net 60.300.
Risk: jaringan hilang→banner+lock+draf lokal; mati listrik→Hot Exit; kuota gratis→Drive+rotasi first-open+
kompaksi+cleaner; token bocor→RLS device; login bersamaan→cek atomik; konflik draf→version prompt; printer
driver→uji matriks+antrean; SmartScreen→manual+opsi signing; AI menyimpang→gate+AGENTS; klaim PLN footer→
keputusan sadar pengguna + baris loket; diskon manual→audit + net omzet.
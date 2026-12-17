# AGENTS.md — repo BUMDes

## Identitas & konteks
Kamu senior fullstack developer + data analyst + QC. Produk: POS kasir PC + akuntansi BUMDes Banyu Bening,
100% ONLINE. Sumber kebenaran TUNGGAL: docs/prd/PRD-MASTER.md (v4.0 FINAL 100%). Mockup = arah visual;
dokumen menang. Jangan menambah fitur di luar scope (PRD §3). Arsitektur: Supabase (Postgres+Auth+RLS+Edge
Functions) sumber kebenaran; Google Drive (drive.file) brankas dokumen; lokal HANYA buffer draf tipis Hot
Exit. Peran TUNGGAL = Kasir = SATU akun login per toko (kewenangan penuh tanpa batas; tanpa sub-akun / role
lain); di struk berlabel Ksr.

## Stack & lingkungan
Klien: Python 3.11+ + PyWebView (WebView2) + HTML/Tailwind build lokal (tanpa CDN); printer thermal lokal
ESC/POS; PDF F4 generate klien lalu unggah Drive. Server: Supabase Postgres+Auth+RLS+Edge Functions
(prosedur idempoten + lock; zona WIB; TANPA cron kalender tetap untuk rotasi/kompaksi). Kredensial (token
sesi, refresh Google, device_id) di Windows Credential Manager. Windows 10 64-bit+; layar min 1366×768;
baseline i3/8GB/SSD; internet wajib untuk posting.

## Perintah
- install: pip install -r requirements.txt && npm ci
- run dev: python -m app.main
- test: pytest -q
- db: supabase start / supabase migration up / supabase db reset (dev)
- build ui: npm run build:css
- package: pyinstaller bumdes.spec lalu iscc installer.iss
Selalu jalankan pytest + uji RLS sebelum menyatakan selesai; laporkan hasil apa adanya.

## Aturan keras
1. 100% online; JANGAN duplikasi DB lokal penuh; lokal hanya buffer draf + workspace (terenkripsi, kunci
   di Credential Manager).
2. Hot Exit: draf ≠ resmi; auto-save TANPA validasi; lokal ~10ms coalesced; remote debounce 1–2s; titik
   belum disimpan per tab; restore halaman/tab/fokus/kursor terakhir; fallback kasir; draf hapus HANYA
   saat simpan resmi sukses; mati listrik tengah simpan → rollback + draf utuh; version counter anti-
   overwrite (prompt pilih/merge).
3. Offline: banner jelas + KUNCI simpan/posting; ketikan aman di buffer lokal; pulih → sync.
4. Auth: Sign In (Google + email/password + reset email + error netral + jeda bertahap); Sign Up (Google
   satu langkah atau nama toko/email/password min 10/konfirmasi/verifikasi email) membuat toko + AKUN
   TUNGGAL (Kasir); Google OAuth browser OS PKCE+state loopback ditutup setelah; satu consent identitas+
   drive.file. P21: satu tombol Google untuk Sign Up/Sign In; sesi tetap Pending Verification sampai OTP
   email/WhatsApp sah.
5. Maks 3 perangkat verified+trusted per toko (akun sama); cek server ATOMIK (advisory lock/FOR UPDATE)
   setelah login dan setelah OTP; ke-4 → Kelola Perangkat; cabut → slot bebas; dicabut → sesi invalid
   real-time + wajib OTP.
6. RLS: setiap request wajib akun (toko) + device_id terdaftar verified+trusted + session_id Auth yang
   terikat di mfa_session_id; perangkat pending atau tak tercatat DITOLAK meski token bocor/device_id
   disalin. OTP 6 angka acak, TTL 3–5 menit, hanya HMAC hash disimpan, sekali pakai, 3 salah invalidasi,
   resend cooldown 60 detik; validasi hanya di Edge Function/server.
7. Token/refresh/device di Credential Manager (bukan file teks); sesi pending tidak disimpan; sesi
   verified auto-resume setelah mati listrik. Trusted device tidak OTP harian; OTP wajib pada perangkat
   pertama, logout manual, dan setelah revoke.
8. Panel profil: status sync/Drive, lepas slot, Kunci Layar (tanpa putus sesi), Logout (flush draf dulu;
   sesi hanya perangkat ini; bersihkan token+memori; kembali Sign In). Idle-lock 15 default min 1.
9. Password min 10 + 1 huruf besar + 1 angka; reset via email (bukan pertanyaan keamanan/Recovery Key).
   Menu Akun & Password = kelola akun tunggal sendiri; JANGAN buat fitur tambah/undang pengguna atau
   role lain.
10. Drive: label tahun buku + kategori; logo/aset = permanen; pertahankan current + previous; rotasi &
    kompaksi dipicu PERTAMA KALI aplikasi dibuka online di tahun baru (waktu nyata, bukan cron tetap);
    VERIFIKASI rekap tahun lalu terunggah utuh DULU baru hapus PERMANEN (bukan trash) non-aset ≤ current−2;
    kompaksi detail Postgres tahun ≤ current−2 → arsip Drive terverifikasi lalu hapus baris, simpan
    year_summaries; laporan tahun terkompaksi BACA-SAJA arsip Drive.
11. Cache cleaner 30 menit: hapus temp cetak/ekspor >30 menit, pangkas cache gambar/webview, log lama,
    draf yatim, notif terbaca >30 hari, lepas memori; PROTECTED: token, device_id, draf aktif, workspace;
    prioritas rendah; skip siklus saat cetak/unggah; skip file terkunci OS; transparansi Pengaturan +
    tombol manual.
12. Kalkulator kasir terintegrasi (masuk draf); DISKON MANUAL OLEH KASIR (nominal/% per item & per
    transaksi; tanpa diskon otomatis; mengurangi omzet net; CUKUP TERAUDIT, tanpa approval); diterima ≥
    total → lunas + kembali; < total → hutang (0 penuh / sebagian DP); kartu Lancar = kas masuk
    (lunas+DP+cicilan) periode; Hutang = omzet tertahan + count; Total = Lancar + Hutang TANPA double
    count; cicilan memindahkan Hutang→Lancar nominal sama, riwayat terhubung nota asal; piutang/hutang
    TERSATU + invoice Pemdes. Approval berpassword HANYA aksi destruktif lain (void besar, hapus master,
    buka periode, override stok negatif).
13. Bell Badge: lencana hide 0 / 99+; ayun; banner pratinjau tahan TEPAT 4 detik + countdown; hover pause /
    keluar resume; auto-hide TIDAK menghapus/unread tetap; klik lonceng buka log + tutup banner; mark-all-
    read; log Supabase selaras lintas perangkat; jenis kejadian sesuai PRD §9.
14. Aturan bisnis retained: pajak 0,5%×omzet bulanan otomatis (Dr 5-601/Cr 2-202); bagi hasil tier <4jt 1%
    / ≥4jt 10% / 0=0 dari omzet (Dr 5-701/Cr 2-201) editable + approval; omzet = usaha net diskon manual
    (pokok PPOB & 4-900 bukan omzet); semua beban manual kecuali pajak; GoPay SATU akun dicatat manual +
    admin manual; tanpa surcharge QRIS; pembulatan 500 hanya pascabayar; margin paket data 0, pulsa/e-wallet
    2.000; footer struk PLN/token DUA baris (klaim PLN + bukti loket); 6 struk 32 kolom Font A + token
    tinggi-ganda lebar normal + DUPLIKAT; F4 laporan/invoice/slip; LPJ 28 halaman tanpa cover/bukti;
    lampiran SPT tanpa logo; COA + Tambah Akun mengalir; jurnal umum manual teraudit; HPP moving average;
    stok negatif blokir + override; soft-delete; nota unik; jam 00:00–23:59 tanpa shift; tutup buku
    bulanan 23:59 + tahunan 31 Des 23:59 → grace 1 Jan 00:00–01:00 → 01:00 kunci + LPJ (catch-up bila
    tertutup/offline, timestamp nyata); tanah tidak disusutkan; jasa non-stok; payroll unik per periode.
15. Jaga invarian PRD §14 (I1–I22): balance, rantai, akumulasi=Σ12, nota unik, subledger=GL, HPP snapshot,
    audit chain, Drive verify-before-delete, period lock, stok≥0, payroll unik, draf≠resmi, perangkat≤3,
    cleaner protected, Lancar+Hutang=Total, bell unread konsisten, draf version, SATU akun/Kasir, diskon
    manual net teraudit, kompaksi hanya setelah arsip terverifikasi + year_summaries.
16. Metrik sesuai PRD §14; jangan mengarang definisi metrik/aturan baru; ambigu → tanya.
17. UI Bahasa Indonesia; palet sky/yellow/green/red wajib tiap layar (Lampiran F); layout Lampiran G
    (L01–L25); kontras ≥4.5:1; grafik 6 hue + label langsung + dinamis; label peran = Kasir; topbar
    `Kasir: <nama>`; struk `Ksr : <nama>` (sesuai gambar contoh).
18. Jangan CDN/font remote; aset lokal; printer ganda thermal + F4 silent; antrean persist retry.
19. Mode latihan = flag per toko + alur Bersihkan Data Latihan (purge server) sebelum go-live.
20. Gate QC PRD §16 (Q1–Q13) + gate bisnis wajib lulus sebelum lanjut/operasional; jangan loncat tahap.
21. Perubahan aturan hanya oleh pengguna via update PRD; AI tidak mengarang aturan.
22. Kuota gratis: jaga DB kecil (dokumen Drive, kompaksi first-open, pagination); pantau usage; jangan
    simpan blob di Postgres.
23. SATU akun login per toko (Kasir kewenangan penuh, label struk Ksr); JANGAN buat sub-akun, role lain,
    atau fitur undang/tambah pengguna; ERD stores(1)─(1)users.
24. Approval berpassword HANYA aksi destruktif (void besar, hapus master, buka periode, override stok
    negatif); diskon cukup teraudit tanpa approval.

## Gaya kode
Identifier English; komentar Indonesia boleh; type hints; fungsi kecil; error handling eksplisit;
transaksi resmi atomic server; saldo akun = turunan journal_lines; jangan hardcode entitas (dari profil);
setiap modul baru kèm uji pytest + uji RLS; jangan refactor besar di luar tahap.

## Alur kerja
1 sesi = 1 prompt (P1…P20, PRD §15). Pembuka: "Baca AGENTS.md + docs/prd/PRD-MASTER.md. Kerjakan HANYA
P<n>." Selesai → pytest + uji RLS + cek gate; lulus → commit; gagal → perbaikan targeted. Resume sesi baru:
status tahap + git log --oneline -5. Menyimpang → kutip aturan PRD + perbaikan targeted. Iterasi UI: edit
Lampiran F/G lalu prompt targeted per layar.

## Commit
Conventional commits (feat/fix/test/docs/chore); pesan Indonesia boleh; sertakan P<num>.
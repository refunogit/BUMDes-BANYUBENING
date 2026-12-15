# BUMDes Banyu Bening — Kasir & Akuntansi (100% Offline)

Aplikasi desktop Windows untuk **BUMDes Banyu Bening, Unit Usaha Terpadu, Desa Plipir**.
Seluruh data disimpan lokal di SQLite (`data/bumdes.db`). Aplikasi berjalan **tanpa internet**,
tanpa langganan, dan tanpa layanan pihak ketiga.

| | |
|---|---|
| Stack | Python 3.10–3.12 · PyWebView · HTML/Tailwind CSS lokal · SQLite |
| Dokumen | PDF **F4 (215 × 330 mm)** ber-kop (logo diunggah sendiri); Excel `.xlsx` dengan formula hidup |
| Struk | Thermal 58 mm **32 karakter** (RongTa/WOYA, driver V2.64, raw ESC/POS) |
| Login | `admin` / `admin123` (role tunggal Admin + Kasir, akses penuh) |
| Jam operasional | 08.00–15.00 WIB (transaksi luar jam tetap tercatat, berlabel *Luar Jam Operasional*) |

---

## 1. Menjalankan aplikasi

### Cara cepat (Windows)
1. Pasang **Python 3.10–3.12** (centang *Add Python to PATH*).
2. Buka folder aplikasi, jalankan `install.bat` satu kali (membuat `.venv` + memasang dependensi).
3. Klik dua kali **`BUMDes Banyu Bening.exe`** (hasil build) atau `run.bat`.

### Cara manual (semua OS)
```bash
python -m venv .venv
.venv\Scripts\activate           # Windows
pip install -r requirements.txt
python -m bumdes.app             # jendela PyWebView
python -m bumdes.app --no-webview --no-browser   # server saja (uji coba)
```

Bila PyWebView tidak tersedia, aplikasi otomatis beralih ke mode browser lokal
(`http://127.0.0.1:8765`).

---

## 2. Membuat installer `.exe`

```bat
pip install -r requirements.txt pyinstaller
python -m PyInstaller bumdes.spec --noconfirm --clean
```

Hasil ada di `dist\BUMDes Banyu Bening\`. Salin seluruh folder tersebut ke komputer kasir.
Database & backup dibuat otomatis di subfolder `data\` di samping `.exe`.

---

## 3. Struktur layar

- **Dashboard** — 4 KPI (Omzet Hari Ini, Kas Laci, Saldo QRIS, Piutang), grafik batang omzet
  12 bulan per unit usaha, tabel restok (stok < 2), dan transaksi hari ini.
- **Kasir (F12)** — tab unit usaha (ATK, Fotocopy, Banner, Listrik & Pulsa), keranjang,
  pembayaran **Tunai / QRIS / Bon**, pintasan `F2` cari produk, `F9` bayar.
  - Banner: `(P × L m² × Rp 35.000) + desain Rp 25.000 + Rp 2.000 × mata ayam`; tarif dapat diubah.
  - Listrik PLN: tagihan + denda + admin bank Rp 1.900 + biaya layanan Rp 2.500,
    pembulatan ke atas Rp 500; omzet = biaya layanan + selisih pembulatan.
  - Pulsa: omzet = margin di atas modal saldo.
- **Produk & Master** — katalog + impor/ekspor Excel, kode otomatis per unit
  (`ATK-0001`, `PR-0001`, `LB-001`, `CT-0001`; pulsa & listrik tanpa kode).
- **Transaksi & Riwayat** — riwayat penjualan (batal/void ber-audit), buku piutang per
  pelanggan, **Invoice Pemdes** (editor split: form | pratinjau F4), kas & operasional
  (pengeluaran, setor/ambil deposit PPOB, restok, utang dagang).
- **Laporan & Akuntansi** — Jurnal Umum & Buku Besar, Neraca Saldo, Laba Rugi & Neraca,
  Perubahan Ekuitas & Arus Kas, Pajak & Bagi Hasil, Slip Gaji. Semua dapat diekspor
  **PDF F4** dan **Excel**.
- **Pengaturan** — Profil & Logo, Template Struk/Invoice + tarif, Printer & QRIS, Akun & Password
  (termasuk backup database dan reset data demo).

**Identitas visual.** Aplikasi memakai empat warna tetap — **hijau daun (green plant)**,
**biru langit (sky blue)**, **emas (gold)**, dan **kuning (yellow)** — yang dirangkai
menjadi pita gradien pada bilah atas dan layar muat. Setiap warna punya peran: hijau untuk
aksi & navigasi, biru untuk informasi & QRIS, emas untuk nilai uang, kuning untuk penanda.
Sebanyak **106 ikon** SVG buatan sendiri dipakai di seluruh layar, termasuk ikon khas per
unit usaha (ATK, Fotocopy, Laminating, Banner, Listrik, Pulsa). Detail teknis dan aturan
kontras ada di `docs/PANDUAN-TEKNIS.md` bab 11.

---

## 4. Siklus akuntansi otomatis

Setiap transaksi membuat jurnal *double-entry* otomatis:

| Kejadian | Debit | Kredit |
|---|---|---|
| Penjualan tunai | 1-100 Kas Tunai | 4-xxx Pendapatan, 2-120 Utang PPN? (tanpa PPN), 5-xxx HPP |
| Penjualan QRIS | 1-101 Kas Bank/QRIS | 4-xxx Pendapatan |
| Penjualan Bon | 1-110 Piutang Usaha | 4-xxx Pendapatan |
| Pembayaran piutang | 1-100 / 1-101 | 1-110 Piutang Usaha |
| Belanja PPOB | 1-130 Deposit PPOB | 1-100 Kas Tunai |
| Gaji | 6-100 Beban Gaji | 2-130 Utang Gaji → 1-100 saat dibayar |
| Tutup tahun | 6-150 Beban PPh, 6-160 Beban PADes | 2-150 Utang PPh, 2-160 Utang PADes |

**Tutup buku tahunan** (otomatis 31 Desember 23.59 → 00.00):
PPh Final UMKM **0,5 %** dari omzet · PADes (default **10 %**, mode *persen* / *nominal tetap
Rp 100.000* / *kas terealisasi*) · Cadangan Kas BUMDes (default **8 %**, alokasi laba).

---

## 5. Printer thermal 58 mm

1. Pasang driver **RongTa V2.64**, pilih port USB yang muncul.
2. *Pengaturan → Printer & QRIS* → pilih printer → **Uji Cetak**.
3. Struk dirender sebagai bitmap 384 dot lalu dikirim sebagai perintah ESC/POS
   (`GS v 0`) melalui Windows Print Spooler (`win32print`).
4. Di luar Windows, cetak berjalan dalam **mode simulasi** (menghasilkan berkas `.bin`).

---

## 6. Data, backup, dan serah terima

- Database: `data/bumdes.db` (SQLite). Backup harian otomatis di `data/backup/`.
- Unggahan logo & QRIS: `data/uploads/`.

> **Logo tidak dibundel.** Aplikasi sengaja tidak menyertakan logo apa pun.
> Unggah **Logo BUMDes** dan **Logo PLN** sendiri lewat *Pengaturan → Profil & Logo*
> (PNG/JPG/WEBP, maks. 4 MB — PNG transparan paling rapi). Selama belum diunggah,
> struk, kop laporan F4, invoice, dan slip gaji tetap tercetak rapi tanpa gambar,
> dan UI memakai placeholder ikon. Logo bisa dilepas kembali kapan saja dari halaman
> yang sama.
- Ekspor dokumen: `data/exports/` (tersedia juga tombol unduh di UI).

**Sebelum dipakai produksi:** masuk *Pengaturan → Akun & Password* →
**Reset Data Demo** untuk menghapus seluruh contoh, lalu ganti password `admin`.

---

## 7. Uji cepat

```bash
python -m compileall bumdes         # cek sintaks modul Python
node scripts/test_api.js            # uji 51 endpoint API (server harus berjalan)
node scripts/test_ui.js             # uji render 20 halaman (jsdom)
node scripts/test_security.js       # uji 41 pemeriksaan keamanan & integritas data
node scripts/test_tokens.js         # uji 37 pemeriksaan ikon, palet & kontras AA
node scripts/test_hardening.js      # uji 28 pemeriksaan validasi & ketahanan data
```

`test_security.js` membuktikan proteksi benar-benar aktif: database tidak dapat
diunduh, API wajib sesi, CORS origin asing ditolak, CSP ketat, integritas SQLite,
jurnal seimbang, tidak ada akun bersaldo negatif, dan query memakai indeks.

`test_tokens.js` menjaga identitas visual: setiap `data-icon` yang dipakai wajib punya
bentuk ikon (106 ikon), warna unit wajib berasal dari palet merek, kelas identitas harus
benar-benar ter-generate ke CSS, dan 12 pasangan teks/latar wajib lolos kontras WCAG AA.

`test_hardening.js` mengunci hasil audit menyeluruh: kuantitas/harga/HPP tidak dapat
dimanipulasi dari browser, tanggal masa depan ditolak, kas dan deposit tidak boleh minus,
transaksi rollback utuh, 10 permintaan nomor bersamaan tetap unik, 8 pembeli bersamaan
tidak membuat stok minus, dan unggahan SVG/HTML palsu ditolak.

---

## 8. Keamanan & keandalan data

| Lapisan | Perlindungan |
|---|---|
| Kata sandi | PBKDF2-SHA256, 200.000 iterasi, salt acak per akun |
| Login | Dibatasi 5 percobaan gagal → terkunci 60 detik (per username + IP) |
| Sesi | Token acak 256-bit; kedaluwarsa otomatis setelah 12 jam idle |
| Jembatan native | PyWebView memakai validasi sesi & kedaluwarsa yang sama dengan HTTP |
| Berkas | `/files/` hanya menyajikan folder `uploads/`; `.db`, `.py`, `.log` ditolak 403 |
| API | Seluruh data wajib sesi login; `GET` tanpa sesi ditolak |
| CORS | Hanya `localhost`/`127.0.0.1`/PyWebView; origin asing ditolak 403 |
| CSP | `script-src 'self'` (tanpa CDN, tanpa eval), `frame-ancestors 'self'` |
| Audit | Login, login gagal, logout, backup, VACUUM, ekspor tercatat |
| Database | WAL + `busy_timeout`, `quick_check` saat buka, `foreign_keys=ON` |
| Backup | Harian otomatis + manual, **diverifikasi `quick_check`** sebelum dianggap sah |
| Integritas | `PRAGMA integrity_check`, keseimbangan jurnal, akun bersaldo negatif, query plan |
| Transaksi | `BEGIN IMMEDIATE` + `SAVEPOINT`; validasi stok ulang di dalam transaksi |
| Validasi Input | Kuantitas/harga/HPP/diskon diperiksa; HPP selalu dari katalog |
| Tanggal | Tolak tanggal masa depan dan tanggal sebelum tahun 2020 |
| Kas | Pengeluaran & penarikan deposit tidak boleh melebihi saldo |
| Penomoran | Penghitung atomik di `app_state` — nomor tidak pernah kembar |
| Unggahan | Ekstensi ditentukan dari isi berkas (magic bytes); SVG ditolak |
| Data Ganda | 7 indeks `UNIQUE` pada slip gaji, pajak, dan nomor dokumen |

Pantau semuanya dari dalam aplikasi: **Pengaturan → Database & Keamanan**
(stok minus, tanggal masa depan, dokumen ganda, dan jumlah indeks unik
tampil di sana dan berubah merah bila ada masalah).

### Temuan audit & perbaikannya

Audit menyeluruh menemukan delapan masalah nyata yang seluruhnya sudah diperbaiki
dan dikunci dengan uji regresi (`test_hardening.js`):

| # | Masalah | Dampak | Perbaikan |
|---|---|---|---|
| 1 | Kuantitas negatif diterima | Total jadi positif & stok bertambah | `qty` wajib > 0 dan wajar |
| 2 | Harga & HPP bisa ditimpa browser | Jual Rp 1 untuk barang Rp 10.000; laba palsu | HPP dari katalog, harga tak boleh naik |
| 3 | Tanggal masa depan diterima | Laporan periode bergeser | `valid_date()` di semua jalur |
| 4 | Kas bisa minus | Saldo kas/QRIS/deposit negatif | Cek saldo sebelum pengeluaran |
| 5 | `db.tx()` tidak memulai transaksi | Rollback tidak bekerja, data bisa separuh | `BEGIN IMMEDIATE` + SAVEPOINT |
| 6 | Nomor dokumen `MAX+1` | Nomor kembar saat konkuren → oversell | Penghitung atomik + 7 indeks UNIQUE |
| 7 | Pajak/`payroll` bisa ganda | Jurnal PPh & PADes dobel | Cek ulang di transaksi + UNIQUE |
| 8 | Unggah SVG berisi `<script>` | Stored XSS dari origin sendiri | Tolak SVG, deteksi magic bytes |

Selain itu diperbaiki: stok bisa minus saat dua kasir bersamaan, 21 tombol ikon
tanpa label aksesibel, 3 gambar tanpa `alt`, dan beberapa variabel mati.

---

## 9. Lisensi

Dibuat untuk BUMDes Banyu Bening. Bebas digunakan dan dimodifikasi oleh Pemerintah Desa Plipir.

# BUMDes Banyu Bening — Aplikasi Kasir & Akuntansi Offline

Dokumentasi teknis ringkas untuk pengelolaan, pengujian, dan serah terima aplikasi.

## 1. Arsitektur

```
┌──────────────────────────────┐        ┌───────────────────────────────┐
│  Jendela desktop (PyWebView) │  HTTP  │  Server lokal (http.server)   │
│  HTML + Tailwind (offline)   │◄──────►│  bumdes/server.py  :8765      │
│  web/js/*.js                 │  JSON  │  bumdes/api.py  (70+ metode)  │
└──────────────────────────────┘        └──────────────┬────────────────┘
                                                       │
                        ┌──────────────────────────────┼──────────────────┐
                        │                              │                  │
                  ┌─────▼─────┐   ┌────────────▼──┐  ┌─▼──────────┐  ┌────▼────────┐
                  │  SQLite   │   │ PDF F4        │  │ Excel .xlsx│  │ ESC/POS 58mm│
                  │ bumdes.db │   │ reportlab     │  │ openpyxl   │  │ Pillow+win32│
                  └───────────┘   └───────────────┘  └────────────┘  └─────────────┘
```

Mode cadangan: bila `pywebview` tidak tersedia, aplikasi otomatis membuka browser
lokal di `http://127.0.0.1:8765` dengan antarmuka yang sama.

## 2. Modul Python

| Modul | Tanggung jawab |
|---|---|
| `config.py` | Path data, pengaturan bawaan, baca/tulis `settings` (JSON). |
| `db.py` | Pembungkus SQLite (`query`, `one`, `scalar`, transaksi). |
| `schema.py` | Skema tabel + seed akun (COA) & unit usaha. |
| `security.py` | Hash password (PBKDF2), token sesi. |
| `ledger.py` | Jurnal double-entry, buku besar, neraca saldo, laporan. |
| `catalog.py` | Produk, kategori, kode otomatis, tarif banner, PLN, pulsa. |
| `sales.py` | Keranjang → penjualan, pembayaran, piutang, nomor nota. |
| `cash.py` | Kas, pengeluaran, restok, utang dagang, deposit PPOB, shift. |
| `invoice.py` | Invoice Pemdes: build dari BON, simpan, PDF F4. |
| `payroll.py` | Slip gaji pengurus + jurnal beban gaji. |
| `closing.py` | Tutup buku bulanan/tahunan, PPh Final, PADes, cadangan kas. |
| `thermal.py` | Render struk bitmap 384 dot + perintah ESC/POS. |
| `receipt.py` | Dokumen struk retail & PLN. |
| `pdf_base.py` | Kop, font, tabel, kanvas bernomor halaman (F4). |
| `pdf_reports.py` | 8 laporan F4: jurnal, buku besar, neraca saldo, laba rugi, neraca, arus kas, ekuitas, pajak. |
| `pdf_invoice.py` | Invoice Pemdes F4. |
| `excel_export.py` | Ekspor .xlsx dengan formula hidup. |
| `api.py` | Lapisan JSON-RPC (metode publik). |
| `server.py` | HTTP server + autentikasi token. |
| `app.py` | Entry point: siapkan DB, jalankan server, worker tutup buku, buka PyWebView. |

## 3. Frontend

```
web/
├── index.html          # kerangka 3 zona (topbar | sidebar | viewport) + layar login
├── assets/tailwind.css # hasil build Tailwind (lokal, tanpa CDN)
├── assets/favicon.png  # favicon netral (bukan logo BUMDes)
├── fonts/inter-latin.woff2
└── js/
    ├── vendor.js   # fmt (rupiah/tanggal), toast, modal, api.post, localStorage
    ├── icons.js    # 90+ ikon SVG inline
    ├── ui.js       # table, kpi, card, formModal, barChart, donutChart, periodBar
    ├── pages.js    # /dashboard /produk /kategori /pelanggan /pln
    ├── pages2.js   # /riwayat /piutang /kas + editor invoice F4
    ├── pages3.js   # /jurnal /neraca-saldo /laba-rugi /ekuitas /pajak /gaji
    ├── pages4.js   # /pengaturan/{profil,template,printer,akun}
    ├── kasir.js    # /kasir (POS) + pratinjau struk
    └── app.js      # router hash, sidebar akordeon, topbar, tema, sesi
```

**Membangun ulang CSS** (hanya bila mengubah kelas Tailwind):

```bash
npx tailwindcss -c tailwind.config.js -i web/src/input.css -o web/assets/tailwind.css --minify
```

## 4. Pengujian

| Skrip | Cakupan |
|---|---|
| `scripts/test_api.js` | 51 pemeriksaan endpoint: dashboard, POS, invoice, gaji, 8 laporan PDF+XLSX, struk. |
| `scripts/test_ui.js` | Render 19 halaman via jsdom, deteksi error runtime & modal CRUD. |
| `scripts/test_interact.js` | Interaksi: tambah produk, checkout, detail riwayat, editor invoice, form kas, buku besar. |
| `scripts/test_flow.js` | Alur BON, QRIS, PLN, banner, shift, invoice → PDF. |

Jalankan server lebih dahulu:

```bash
.venv/bin/python -m bumdes.app --port 8765 --no-webview --no-browser &
node scripts/test_api.js
node scripts/test_ui.js
```

Pemeriksaan sintaks: `python -m compileall bumdes` dan `node --check web/js/*.js`.

Uji otomatis (server harus berjalan):

| Perintah | Cakupan |
|---|---|
| `node scripts/test_api.js` | 51 endpoint API (CRUD, penjualan, PDF, xlsx) |
| `node scripts/test_ui.js` | 20 halaman dirender di jsdom, cek error runtime |
| `node scripts/test_security.js` | 35 pemeriksaan keamanan & integritas data |

## 5. Printer thermal

- Default: printer Windows (driver RongTa V2.64), lebar **32 karakter** / 384 dot.
- Struk dirender sebagai **bitmap 1-bit** agar logo dan kolom kiri/kanan presisi,
  lalu dikirim ke spooler sebagai perintah `GS v 0` (raw ESC/POS).
- **Logo tidak dibundel.** Semua logo (BUMDes, PLN) diunggah pengguna lewat
  *Pengaturan → Profil & Logo* dan disimpan di `data/uploads/`; nilai path-nya ada di
  setelan `logo_path`, `logo_pln_path`, `invoice_logo_path`. Bila kosong, renderer
  melewati blok logo (tata letak tetap rapi, tanpa gambar rusak).
- Di Linux/macOS atau saat printer tidak tersedia, hasil disimpan ke `data/spool/*.bin`
  (mode simulasi) dan tercatat pada riwayat cetak.
- Uji dari **Pengaturan → Printer & QRIS → Uji Cetak**.

## 6. Akuntansi otomatis

| Transaksi | Debit | Kredit |
|---|---|---|
| Penjualan tunai | 1-100 Kas Tunai | 4-xxx, 5-xxx HPP |
| Penjualan QRIS | 1-101 Kas Bank | 4-xxx, 5-xxx HPP |
| Penjualan BON | 1-110 Piutang | 4-xxx, 5-xxx HPP |
| Pelunasan piutang | 1-100/1-101 | 1-110 Piutang |
| Belanja PPOB | 1-130 Deposit PPOB | 1-100 Kas Tunai |
| Penjualan PLN/pulsa | 1-130 Deposit PPOB | 4-140 / 4-150 |
| Gaji (buat) | 6-100 Beban Gaji | 2-130 Utang Gaji |
| Gaji (bayar) | 2-130 Utang Gaji | 1-100 Kas Tunai |
| Tutup tahun | 6-150 PPh, 6-160 PADes | 2-150 Utang PPh, 2-160 Utang PADes |

Cadangan Kas BUMDes (alokasi laba, bukan beban): `3-100 Laba Ditahan → 3-121 Cadangan Kas`.

## 7. Tutup buku

- **Bulanan**: otomatis pada akhir bulan 23:59 WIB; bila aplikasi dibuka tanggal 1,
  bulan sebelumnya tetap ditutup.
- **Tahunan**: PPh Final UMKM 0,5 % omzet, PADes (persen / nominal / kas terealisasi),
  cadangan kas BUMDes — semuanya membuat jurnal otomatis tanggal 31 Desember 23:59.
- Worker latar belakang memeriksa setiap 60 detik; tombol manual tersedia di
  **Pajak & Bagi Hasil Desa**.

## 8. Keamanan & operasional

- Login username + password (PBKDF2-SHA256, 120.000 iterasi); token sesi di memori API.
- Role tunggal *Admin & Kasir* (akses penuh) sesuai kebutuhan operasional BUMDes.
- Audit log mencatat setiap mutasi (`audit_log`).
- Backup otomatis harian di `data/backup/`; backup manual + reset demo di Pengaturan.
- Jam operasional 08:00–15:00 WIB: transaksi di luar jam tetap tersimpan dan diberi
  label **Luar Jam Operasional** pada struk dan riwayat.

## 9. Serah terima

1. `pip install -r requirements.txt` (sekali, butuh internet saat instalasi).
2. `python -m PyInstaller bumdes.spec --noconfirm --clean` → `dist/BUMDes Banyu Bening/`.
3. Salin folder hasil build ke komputer kasir; jalankan `.exe`.
4. Dari dalam aplikasi: *Pengaturan → Akun & Password* → **Reset Data Demo**, ganti password,
   sesuaikan profil, **unggah logo BUMDes & logo PLN**, tarif unit, rekening invoice,
   printer, dan QRIS. Aplikasi tidak membawa logo bawaan — tanpa unggahan, dokumen
   tercetak tanpa gambar namun tetap rapi.


## 10. Keamanan & keandalan data

### Model ancaman
Aplikasi berjalan lokal di komputer kasir, tetapi tetap membuka port HTTP
(`127.0.0.1`/`0.0.0.0`). Ancaman nyata: proses lain di mesin yang sama,
situs berbahaya di browser kasir yang mencoba memanggil API lewat CORS, dan
unduhan tak sengaja berkas database.

| Lapisan | Implementasi | Berkas |
|---|---|---|
| Kata sandi | PBKDF2-SHA256 200.000 iterasi + salt 16 byte | `security.py` |
| Anti brute force | 5 gagal → kunci 60 dtk per `username|IP` | `server.py` |
| Sesi | Token `secrets.token_urlsafe(32)`, TTL idle 12 jam, sliding renewal | `server.py`, `api.py` |
| Isolasi berkas | `/files/` → hanya `data/uploads/`, suffix allowlist; `.db/.py/.log` → 403 | `server.py` |
| Otorisasi | Semua metode data wajib sesi; `PUBLIC_GET = {health,status,ping}` | `server.py` |
| CORS | Hanya origin lokal/PyWebView; preflight asing → 403 | `server.py` |
| CSP | `script-src 'self'`, `object-src 'none'`, `frame-ancestors 'self'` | `server.py` |
| Header | `nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: SAMEORIGIN` | `server.py` |
| Audit | `login`, `login_gagal`, `logout`, `backup`, `db_vacuum`, `report_export` | `api.py` |
| Konkurensi DB | WAL, `busy_timeout=15s`, `foreign_keys=ON`, `wal_autocheckpoint` | `db.py` |
| Deteksi korupsi | `PRAGMA quick_check` saat buka; gagal → aplikasi berhenti dengan pesan jelas | `db.py` |
| Backup | `wal_checkpoint` → salin → **verifikasi `quick_check`** pada salinan | `bootstrap.py` |
| Integritas | `integrity_check`, `foreign_key_check`, keseimbangan jurnal, saldo negatif, query plan | `schema.py` |

### Indeks basis data
Selain indeks bawaan skema, `create_extra_indexes()` menambahkan 13 indeks pada
jalur query panas (piutang, invoice, penggajian, pengeluaran, mutasi stok, audit,
sesi). Sebelumnya `SELECT ... FROM receivables WHERE status=...` melakukan
`SCAN`; kini `SEARCH ... USING INDEX`. Dampak terukur pada 40 baris demo kecil,
tetapi penting saat data bertahun-tahun menumpuk.

### Rumus laba kotor (penting)
`omzet` pada tabel `sales` **bukan** harga jual untuk transaksi PLN/pulsa — kolom
itu hanya berisi margin/biaya layanan. Karena itu:

```
laba_kotor = Σ (sale_items.subtotal − sale_items.hpp × qty)
```

Rumus ini benar untuk retail (barang), PLN, dan pulsa sekaligus, dan telah
diverifikasi **cocok persis** dengan `ledger.income_statement()` (selisih Rp 0).

### Data demo
Saldo awal demo (modal Rp 38.500.000) sengaja dibuat cukup besar agar menutup
seluruh transaksi enam bulan. Tanpa itu, akun Persediaan dan Kas QRIS akan
bersaldo negatif — kondisi yang mustahil secara akuntansi.
`db_health` akan menandai setiap akun aset bersaldo negatif sebagai anomali.

## 11. Identitas visual: palet & ikon

### Palet warna
Empat warna sesuai identitas BUMDes Banyu Bening, masing-masing punya **peran tetap**
supaya tampilan konsisten dan tidak acak:

| Token | Warna | Hex utama | Peran |
|---|---|---|---|
| `brand` | Green plant (daun) | `#047857` / `#059669` | Aksi utama, navigasi aktif, status lunas |
| `sky` | Sky blue (air) | `#0aabf0` / `#086da5` | Informasi, QRIS, data sekunder, tautan |
| `gold` | Gold (kemakmuran) | `#d69e27` / `#935c19` | Nilai uang, total, KPI keuangan, PADes |
| `sun` | Yellow (penanda) | `#facc15` / `#a16207` | Perhatian, stok menipis, status menunggu |
| `ink` | Netral kebiruan | `#101c2b` … `#f7f9fb` | Teks & permukaan |

Kombinasi identitas dipakai sebagai **pita gradien** (`bg-brand-ribbon`):
hijau → sky → gold, terlihat di bilah atas, layar muat, dan tempat logo.

**Aturan kontras (WCAG AA):** teks putih di atas `brand-600` hanya 3.77:1, jadi tombol
utama memakai `brand-700` (5.48:1). Navigasi aktif memakai gradien `#047857 → #086da5`
(≥5.48:1). Semua pasangan teks/latar diuji; lihat `## 4. Pengujian`.

### Ikon
- Berkas tunggal `web/js/icons.js`; set stroke 1.7 px milik sendiri (bukan pustaka luar).
- Total **106 ikon**, dipakai di seluruh layar; `svg(nama)` selalu mengembalikan ikon
  yang ada — nama tak dikenal jatuh ke `info`, sehingga tak pernah muncul kotak kosong.
- **Ikon unit usaha** khas, dipetakan dari kode unit: `ATK → atk` (pensil),
  `FOTOCPY → fotocopy` (mesin kopi), `LAMINATING → laminating` (lembaran),
  `BANNER → banner`, `LISTRIK → listrik` (petir), `PULSA → pulsa` (telepon).
- Warna unit di `units.color` memakai token palet: `emerald`, `sky`, `sun`, `gold`,
  `bronze`, `amber` — tidak ada warna di luar palet merek.
- Logo BUMDes/PLN/QRIS **tidak dibawa** dalam aplikasi; seluruhnya diunggah pengguna.
  Bila belum ada, ditampilkan monogram pita identitas, bukan logo buatan.

### Memeriksa ikon
```bash
node -e "const s=require('fs').readFileSync('web/js/icons.js','utf8');
const b=s.slice(s.indexOf('const P ='),s.indexOf('const ALIASES'));
console.log('ikon:',[...b.matchAll(/^\s{4}\"?([a-z0-9-]+)\"?:/gm)].length)"
```

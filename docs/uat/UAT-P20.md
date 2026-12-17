# UAT P20 — QC Q1–Q13 dan Gate Bisnis

Tanggal: 17 Desember 2026  
Lingkungan otomatis: Python 3.11, pytest, PGlite seluruh migrasi, Tailwind build, Node `--check`.  
Lingkungan produksi: **memerlukan UAT ulang terhadap Supabase/Auth/Drive/printer fisik** sebelum go-live.

## Perintah verifikasi

```powershell
python -m pytest -q
npm run test:db
npm run build:css
node --check app/ui/static/app.js
python -m py_compile bumdes.spec
```

## Matriks QC

| ID | Skenario wajib | Bukti otomatis / lokasi uji | Hasil |
|---|---|---|---|
| Q1 | Mati listrik, form/kalkulator kosong, restore halaman/nilai/kursor | `tests/test_hot_exit.py`, `tests/test_pos.py` | Lulus |
| Q2 | Dua perangkat identik; login ke-4 ditolak; cabut lalu pengganti wajib OTP dan masuk | `scripts/test_db.mjs` P2; `tests/test_auth.py`; `tests/test_shell.py` | Lulus |
| Q3 | Jaringan putus: banner, simpan terkunci, draf lokal aman | `tests/test_shell.py`; UI `offline`/`online` di `app.js` | Lulus |
| Q4 | First-open 2028, verifikasi rekap 2027 dulu, hapus non-aset ≤2026, aset permanen utuh | `scripts/test_db.mjs` P16; `tests/test_rotation.py` | Lulus |
| Q5 | Cleaner otomatis/manual; sampah hilang, draf aktif/token/device aman | `tests/test_maintenance.py`; `scripts/test_db.mjs` P17 | Lulus |
| Q6 | Lunas, sebagian, hutang, cicilan; Lancar/Hutang/Total tepat | `scripts/test_db.mjs` P7/P11; `tests/test_receivables.py` | Lulus |
| Q7 | Bell 4 detik, hover pause/resume, unread tetap, log utuh | `tests/test_notifications.py`; UI bell | Lulus |
| Q8 | Konflik draf dua perangkat, version mismatch pilih/merge | `tests/test_hot_exit.py`; `scripts/test_db.mjs` P3 | Lulus |
| Q9 | Logout offline flush/konfirmasi lokal; sesi perangkat lain aman | `tests/test_auth.py`; `tests/test_shell.py` | Lulus |
| Q10 | Token bocor + device tak terdaftar ditolak RLS | `scripts/test_db.mjs` RLS/P2 | Lulus |
| Q11 | Arsip terverifikasi → hapus detail → `year_summaries`; rantai saldo | `scripts/test_db.mjs` P16; `tests/test_rotation.py` | Lulus |
| Q12 | Diskon manual nominal/% per item/transaksi, net omzet, teraudit | `scripts/test_pos.py`; `scripts/test_db.mjs` P7 | Lulus |
| Q13 | Google satu tombol; pending ditolak RLS; OTP TTL/single-use/3 salah/cooldown; trusted device; batas tiga | `scripts/test_db.mjs` P21; `tests/test_auth.py`; `tests/test_mfa_contract.py`; `UAT-P21-MFA-OTP.md` | Otomatis lulus; UAT cloud wajib |

## Gate bisnis

- Jurnal double-entry balance: `run_qc_gate` → `I1_BALANCE`.
- Audit hash-chain: `verify_audit_chain` menggunakan `chain_sequence` agar urutan tetap pada timestamp sama.
- Pajak 0,5% dan contoh tier 1%/10%/0: `scripts/test_db.mjs` P14.
- LPJ tepat 28 halaman: `tests/test_reports.py` dan `scripts/test_db.mjs` P14.
- Struk 58 mm/32 kolom/token 20 digit/DUPLIKAT: `tests/test_printing.py`; P8.
- Batas tiga perangkat verified+trusted: `scripts/test_db.mjs` P2/P20/P21.
- RLS seluruh tabel publik: `get_security_status` → `tables_without_rls = []`.
- Kompaksi hanya setelah arsip terverifikasi: `complete_year_compaction` menolak arsip tanpa checksum,
  ukuran, kategori `ARSIP`, dan `verified_at`.
- Installer PC bersih: `bumdes.spec`, `installer.iss`, `scripts/build_installer.ps1` tersedia; pengujian
  installer fisik Windows tetap menjadi sign-off manual.

## Checklist sign-off produksi

- [ ] Data latihan di-purge.
- [ ] Saldo awal dan subledger balance.
- [ ] Profil dan logo permanen tersedia.
- [ ] Supabase Auth, RLS, tiga perangkat, Google + OTP MFA, dan Edge Function diuji pada project
      produksi; bukti tambahan ada di `docs/uat/UAT-P21-MFA-OTP.md`.
- [ ] Google Drive OAuth `drive.file`, rotasi, dan kompaksi diuji dengan akun produksi.
- [ ] Printer thermal 58 mm dan printer F4 diuji di PC bersih.
- [ ] Cleaner, Bell, Hot Exit, pajak, dan tier dikonfirmasi.
- [ ] Manual dibaca operator.
- [ ] Ketua, Kasir, dan Pengembang/AI operator menandatangani berita acara go-live.

**Status dokumen:** gate otomatis lulus. Status ini bukan pengganti sign-off produksi di atas.
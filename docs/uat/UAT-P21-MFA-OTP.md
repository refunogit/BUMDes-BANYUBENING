# UAT P21 — Google Sign Up/Sign In + OTP MFA

Tanggal: 17 Desember 2026
Lingkungan otomatis: Python 3.11, pytest, PGlite seluruh migrasi, pemeriksaan JavaScript/CSS.
Lingkungan produksi: **wajib UAT dengan Google OAuth, Supabase Edge Function, penyedia email/WhatsApp,
dan PC Windows bersih**. Dokumen ini tidak menyatakan layanan eksternal sudah diuji tanpa bukti.

## Cakupan

- Satu tombol **Masuk dengan Google** untuk membuat profil baru atau melanjutkan akun lama.
- Sesi Pending Verification tidak dapat membaca/menulis data kasir.
- OTP enam angka, TTL 5 menit, HMAC hash, single-use, tiga kali salah, cooldown 60 detik.
- Email (Resend/Brevo) dan WhatsApp (Fonnte/Wablas/Cloud API).
- Trusted device, logout/revoke, batas tiga perangkat, serta pemulihan perangkat keempat.

## Perintah verifikasi otomatis

```powershell
python -m pytest -q
npm run test:db
npm run build:css
node --check app/ui/static/app.js
```

Bukti otomatis utama:

| ID | Skenario | Bukti |
|---|---|---|
| A1 | Perangkat baru tidak menyimpan sesi verified dan wajib OTP | `tests/test_auth.py` |
| A2 | OTP salah tetap Pending Verification; challenge dapat dicoba ulang | `tests/test_auth.py` |
| A3 | Logout manual memaksa OTP berikutnya dan membersihkan sesi lokal | `tests/test_auth.py` |
| A4 | Resume perangkat yang tidak trusted tidak memulihkan sesi aktif | `tests/test_auth.py` |
| A5 | Cooldown 60 detik, tiga salah, TTL, single-use, trusted device | `scripts/test_db.mjs` P21 |
| A6 | RLS menolak akses pending/tak terdaftar; batas tiga perangkat atomik | `scripts/test_db.mjs` RLS/P2/P21 |
| A7 | Baris perangkat pending tidak dihitung sebagai slot aktif pada gate keamanan | `scripts/test_db.mjs` P21 |
| A8 | JWT sesi pending + `device_id` trusted tetap memperoleh nol baris; logout palsu ditolak | `scripts/test_db.mjs` P21 |

## UAT produksi wajib

Centang hanya setelah benar-benar dilakukan pada proyek produksi/staging yang terpisah.

### Google dan Pending Verification

- [ ] Email Google baru membuat tepat satu profil dan satu akun Kasir.
- [ ] Email Google lama melanjutkan profil yang sama, tanpa duplikasi toko/akun.
- [ ] Browser memakai PKCE + state dan loopback tertutup setelah callback.
- [ ] Sebelum OTP, Dashboard/transaksi tidak terbuka dan akses langsung dengan JWT + device pending
      ditolak RLS.
- [ ] JWT sesi pending yang dipasangkan dengan `device_id` trusted juga memperoleh nol baris karena
      `mfa_session_id` tidak cocok.
- [ ] `Ganti Akun` membersihkan sesi pending dan kembali ke Sign In.

### Pengiriman OTP

- [ ] Email diterima dari pengirim terverifikasi; alamat tampil tersamar.
- [ ] WhatsApp diterima pada nomor resmi yang benar; nomor tampil tersamar. Nomor di luar
      `OTP_WHATSAPP_TO`/`OTP_WHATSAPP_ALLOWED_NUMBERS` ditolak server.
- [ ] TTL/hitung mundur 5 menit sesuai dan kode kedaluwarsa ditolak.
- [ ] Resend 60 detik berjalan; maksimal tiga salah menginvalidasi kode.
- [ ] Kode hanya dapat dipakai sekali; kode baru menginvalidasi kode sebelumnya.
- [ ] Provider yang tidak dipakai tidak perlu diisi; provider aktif memiliki kuota cukup.

### Perangkat dan RLS

- [ ] OTP benar mengisi `mfa_verified_at`, `trusted_at`, dan `mfa_session_id`, lalu membuka kasir.
- [ ] Tutup/buka aplikasi dan buka keesokan hari tidak meminta OTP selama trusted dan sesi sah.
- [ ] Logout manual mewajibkan OTP pada login berikutnya.
- [ ] Cabut perangkat memutuskan aksesnya dan mewajibkan OTP setelah registrasi ulang.
- [ ] Dengan tiga perangkat trusted, perangkat keempat mendapat `DEVICE_LIMIT`.
- [ ] Dari layar batas perangkat, `Kelola Perangkat` dapat mencabut perangkat lama.
- [ ] Setelah pencabutan, `Coba Lagi` + OTP berhasil dan jumlah trusted tetap maksimal tiga.
- [ ] Sesi pending tidak tersimpan di Credential Manager; token hanya ada di memori sementara.

### Penyedia dan operasional

- [ ] `supabase secrets list` memuat `OTP_PEPPER`, tujuan WhatsApp resmi, dan variabel provider tanpa
      membocorkan nilainya.
- [ ] Log `mfa-otp` tidak memuat kode OTP/token/API key.
- [ ] Kegagalan provider menampilkan pesan aman dan tercatat di log server.
- [ ] Kontak, eskalasi, kuota, biaya, dan prosedur semua perangkat hilang sudah disepakati.
- [ ] Jika memakai WhatsApp Cloud API, template autentikasi sudah disetujui Meta.

## Sign-off produksi

| Pemeriksa | Hasil/catatan | Tanggal |
|---|---|---|
| Kasir |  |  |
| Pengelola BUMDes |  |  |
| Pendamping teknis |  |  |

**Status:** menunggu UAT layanan nyata. Kelulusan otomatis bukan pengganti sign-off ini.

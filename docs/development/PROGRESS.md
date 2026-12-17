# Status pengembangan

Terakhir diperbarui: 17 Desember 2026

| Tahap | Status | Bukti terakhir |
|---|---|---|
| P1 — Scaffold, skema Supabase, RLS, klien | SELESAI (fondasi) | `pytest`: 15 lulus; `npm run test:db`: migration dan RLS lulus |
| P2 — Auth, Credential Manager, batas 3 perangkat | SELESAI (fondasi) | `pytest`: 28 lulus; `npm run test:db`: batas 3 perangkat, revoke, jeda login lulus |
| P3 — Hot Exit dan workspace | SELESAI (fondasi) | `pytest`: 39 lulus; `npm run test:db`: version conflict, workspace, hapus setelah posting lulus |
| P4 — Onboarding, COA, saldo awal | SELESAI (fondasi) | `pytest`: 45 lulus; `npm run test:db`: COA default, saldo awal subledger, jurnal balance lulus |
| P5 — Mesin jurnal server | SELESAI (release candidate) | `pytest` + `npm run test:db`: gate P5 lulus |
| P6 — POS, kalkulator, diskon, hold | SELESAI (release candidate) | `pytest` + `npm run test:db`: gate P6 lulus |
| P7 — Pembayaran, pembulatan, margin | SELESAI (release candidate) | `pytest` + `npm run test:db`: gate P7 lulus |
| P8 — Enam struk dan print lokal | SELESAI (release candidate) | `pytest` + `npm run test:db`: gate P8 lulus |
| P9 — GoPay, beban, penerimaan lain | SELESAI (release candidate) | `pytest` + `npm run test:db`: gate P9 lulus |
| P10 — Persediaan dan opname | SELESAI (release candidate) | `pytest` + `npm run test:db`: gate P10 lulus |
| P11 — Piutang/hutang, cicilan, invoice | SELESAI (release candidate) | `pytest` + `npm run test:db`: gate P11 lulus |
| P12 — Laporan, Excel, Drive | SELESAI (release candidate) | `pytest` + `npm run test:db`: gate P12 lulus |
| P13 — Tutup buku, grace, catch-up | SELESAI (release candidate) | `pytest` + `npm run test:db`: gate P13 lulus |
| P14 — Pajak, bagi hasil, LPJ | SELESAI (release candidate) | `pytest` + `npm run test:db`: gate P14 lulus |
| P15 — Aset dan payroll | SELESAI (release candidate) | `pytest` + `npm run test:db`: gate P15 lulus |
| P16 — Rotasi dan kompaksi first-open | SELESAI (release candidate) | `pytest` + `npm run test:db`: gate P16 lulus |
| P17 — Cache cleaner | SELESAI (release candidate) | `pytest` + `npm run test:db`: gate P17 lulus |
| P18 — Bell Badge dan log sync | SELESAI (release candidate) | `pytest` + `npm run test:db`: gate P18 lulus |
| P19 — UI shell dan state global | SELESAI (release candidate) | `pytest` + `npm run test:db`: gate P19 lulus |
| P20 — Hardening, installer, manual, UAT | SELESAI (release candidate) | `pytest` + `npm run test:db`: gate P20 lulus |

Status SELESAI berarti implementasi dan pengujian otomatis tahap tersebut tersedia. Verifikasi gabungan
terakhir: **89 pytest lulus** dan seluruh migrasi/gate `npm run test:db` lulus. Status release candidate
bukan pernyataan siap go-live: UAT produksi pada Supabase Cloud, Google Drive, printer, dan PC Windows
bersih tetap wajib memperoleh sign-off. Panduan lengkap untuk pengguna dan installer tersedia di
`README.md`, `docs/manual/MANUAL-PENGGUNA.md`, dan `docs/uat/UAT-P20.md`.

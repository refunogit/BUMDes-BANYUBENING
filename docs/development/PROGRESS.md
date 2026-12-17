# Status pengembangan

Terakhir diperbarui: 17 Desember 2026

| Tahap | Status | Bukti terakhir |
|---|---|---|
| P1 — Scaffold, skema Supabase, RLS, klien | SELESAI (fondasi) | `pytest`: 15 lulus; `npm run test:db`: migration dan RLS lulus |
| P2 — Auth, Credential Manager, batas 3 perangkat | SELESAI (fondasi) | `pytest`: 28 lulus; `npm run test:db`: batas 3 perangkat, revoke, jeda login lulus |
| P3 — Hot Exit dan workspace | SELESAI (fondasi) | `pytest`: 39 lulus; `npm run test:db`: version conflict, workspace, hapus setelah posting lulus |
| P4 — Onboarding, COA, saldo awal | SELESAI (fondasi) | `pytest`: 45 lulus; `npm run test:db`: COA default, saldo awal subledger, jurnal balance lulus |
| P5 — Mesin jurnal server | BELUM | — |
| P6 — POS, kalkulator, diskon, hold | BELUM | — |
| P7 — Pembayaran, pembulatan, margin | BELUM | — |
| P8 — Enam struk dan print lokal | BELUM | — |
| P9 — GoPay, beban, penerimaan lain | BELUM | — |
| P10 — Persediaan dan opname | BELUM | — |
| P11 — Piutang/hutang, cicilan, invoice | BELUM | — |
| P12 — Laporan, Excel, Drive | BELUM | — |
| P13 — Tutup buku, grace, catch-up | BELUM | — |
| P14 — Pajak, bagi hasil, LPJ | BELUM | — |
| P15 — Aset dan payroll | BELUM | — |
| P16 — Rotasi dan kompaksi first-open | BELUM | — |
| P17 — Cache cleaner | BELUM | — |
| P18 — Bell Badge dan log sync | BELUM | — |
| P19 — UI shell dan state global | BELUM | — |
| P20 — Hardening, installer, manual, UAT | BELUM | — |

Status SELESAI pada tahap awal berarti ruang lingkup tahap tersebut memiliki implementasi dan pengujian
awal. Status ini bukan pernyataan bahwa aplikasi sudah siap go-live. Gate bisnis dan Q1–Q12 tetap harus
lulus sebelum operasional.

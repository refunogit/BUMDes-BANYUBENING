# Struktur data (runtime)

Folder ini berisi data runtime aplikasi dan **tidak perlu di-commit** ke Git.

| Path | Isi |
|---|---|
| `bumdes.db` | Database SQLite utama (transaksi, jurnal, master, pengaturan). |
| `backup/` | Backup harian otomatis (`bumdes-YYYY-MM-DD.db`), maksimum 14 berkas terakhir. |
| `uploads/` | Logo BUMDes, logo PLN, logo invoice, stempel & gambar QRIS yang diunggah pengguna dari Pengaturan (tidak ada logo bawaan). |
| `exports/` | Hasil ekspor PDF F4 & Excel yang dibuat dari UI. |
| `struk/` | Pratinjau struk thermal (PNG) dan spool cetak simulasi (`.bin`). |
| `previews/` | Pratinjau struk/ invoice berbasis HTML bila diperlukan. |
| `spool/` | Keluaran mode simulasi printer di luar Windows. |

## Serah terima produksi

1. Tutup aplikasi.
2. Hapus folder `data/` (atau pindahkan sebagai arsip).
3. Jalankan aplikasi → database baru dibuat beserta data contoh.
4. Masuk **Pengaturan → Akun & Password → Reset Data Demo** bila ingin database benar-benar kosong.
5. Ganti password `admin`, sesuaikan profil, unggah logo BUMDes & PLN, tarif, dan rekening invoice.

Jangan menghapus folder ini saat aplikasi berjalan — SQLite memegang berkas `.db`, `-wal`, dan `-shm`.

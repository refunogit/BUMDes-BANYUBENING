#!/usr/bin/env python3
"""Tambah 21.9 Layanan Digital ke docs/PRD.md & docs/AGENTS.md + baris versi 3.3.1."""
import pathlib

SECTION_PRD = """
## 21.9 Layanan Digital Harian — Promosi Publik (Addendum v3.3.1)

- **Tujuan**: promosi layanan digital harian BUMDes di publik — pulsa & paket data all operator, token listrik PLN, top up e-wallet (DANA, GoPay, OVO, GrabPay, ShopeePay), pembayaran BPJS, internet/TV kabel, top up game, dll.
- **Sifat INFORMASI, BUKAN transaksi**: tidak ada keranjang/tombol pesan; pembayaran dilakukan langsung di kios BUMDes; seksi mencantumkan penegasan ini; CTA "Tanyakan via WhatsApp" (wa.me, muncul hanya bila nomor resmi diisi di Pengaturan).
- **Data dikelola Super Admin**: tabel `digital_services` (category, name, operators, description, price_note, is_active, urutan) — CRUD panel "Layanan Digital", lengkap audit log, policy superadmin.
- **Kategori enum** `DigitalServiceCategory` (pulsa_data, token_listrik, ewallet, bpjs, internet_tv, game, lainnya) — mengikat ikon lucide + warna kartu, admin cukup memilih kategori.
- **Letak publik**: seksi gradient hijau-teal di beranda (setelah Produk Unggulan) dan di halaman /layanan (versi ringkas) — ikon besar, chip operator, efek pop saat hover, responsif 1-4 kolom.
- **Seeder** `DigitalServiceSeeder` (terpanggil dari DatabaseSeeder): 8 item awal sesuai daftar pemilik; catatan biaya memakai placeholder generik "TODO: KONFIRMASI BUMDes" — TIDAK ada angka karangan.
- **QC**: `DigitalServiceTest` (6 kasus) — tampil beranda & /layanan, nonaktif tersembunyi, CRUD + audit, validasi kategori, RBAC nonaktif, seeder tanpa angka karangan.
"""

SECTION_AGENTS = """
## 21.9 Peta Implementasi v3.3.1 — Layanan Digital

- Migration `000119_create_digital_services_table` (index category + is_active; urutan unsignedSmallInteger).
- Enum `App\\Enums\\DigitalServiceCategory` (7 kasus; label(), icon() lucide, iconClass() ber-`dark:`; options() untuk dropdown panel).
- Model `DigitalService` (casts, scopeActive, scopeOrdered, categoryEnum()); Policy superadmin via BaseRolePolicy; `DigitalServiceRequest` (Rule::in kategori, max length, is_active boolean, urutan 0-999).
- Controller `Admin\\DigitalServiceController` (index/store/update/destroy + AuditLog `digital_service.{created,updated,deleted}`; redirect update dengan anchor `#digital-service-{id}`).
- Route: `Route::resource('digital-services', ...)->only(index,store,update,destroy)->parameters(['digital_service' => 'digitalService'])` di dalam prefix panel-admin-bumdes; sidebar menu `smartphone` grup Layanan.
- Publik: `partials/digital-services.blade.php` ($compact opsional) — include di `home.blade.php` (setelah produk) & `layanan/index.blade.php` (bawah); `HomeController` + `ServiceController` mengirim `digitalServices` (active+ordered) — masuk cache 'home.page' (invalidasi ≤10 menit, konsisten pola beranda).
- Seeder `DigitalServiceSeeder` updateOrCreate idempotent (urutan 10..80) + dipanggil `DatabaseSeeder`.
- Tests `DigitalServiceTest` (6 kasus) + QC statis route/Blade balance.
"""

VER_ROW = {
    'PRD.md': "| 3.3.1 | Addendum Layanan Digital: promosi publik pulsa/paket data, token listrik, top up e-wallet, BPJS, internet/TV kabel, top up game — informatif (bukan transaksi), CRUD superadmin + audit, seeder 8 item, seksi beranda & /layanan. |",
    'AGENTS.md': "| 3.3.1 | Layanan Digital: migration 000119, enum DigitalServiceCategory, model+policy+request+controller, route resource, partial publik (beranda+/layanan), seeder 8 item, DigitalServiceTest. |",
}

for name, section in (('PRD.md', SECTION_PRD), ('AGENTS.md', SECTION_AGENTS)):
    p = pathlib.Path('docs') / name
    text = p.read_text()
    assert '21.9' not in text, name
    anchor = '# 18. Riwayat Versi'
    assert anchor in text, name
    text = text.replace(anchor, section.strip('\n') + '\n\n---\n\n' + anchor, 1)
    lines = text.split('\n')
    idxs = [i for i, l in enumerate(lines) if l.startswith('| 3.3 |')]
    assert idxs, name
    lines.insert(max(idxs) + 1, VER_ROW[name])
    p.write_text('\n'.join(lines))
    print('updated', p)

# README: 18.8 + contoh penggunaan di bagian 19 (Super Admin)
p = pathlib.Path('README.md')
s = p.read_text()
readme_section = """### 18.8 Layanan Digital Harian (Promosi)

- Seksi promosi **Layanan Digital** kini tampil di **Beranda** (setelah Produk Unggulan) dan di halaman **Layanan & FAQ**: pulsa & paket data all operator, token listrik PLN, top up e-wallet (DANA, GoPay, OVO, GrabPay, ShopeePay), pembayaran BPJS, internet/TV kabel, top up game, dll.
- **Sifatnya informasi** — bukan transaksi online. Warga dilayani langsung di kios BUMDes; tombol "Tanyakan via WhatsApp" muncul setelah nomor WhatsApp diisi di Pengaturan.
- **Kelola isinya**: panel admin → **Layanan Digital** (tambah/ubah/hapus/sembunyikan, atur urutan, pilih kategori — ikon & warna kartu otomatis).
- Data awal terisi otomatis (8 layanan umum) saat instalasi; **catatan biaya masih placeholder \u201cTODO: KONFIRMASI BUMDes\u201d** — nominal resmi diisi pengurus lewat panel.

"""
anchor18 = '### 18.7 Catatan Teknis v3.3'
assert anchor18 in s
s = s.replace(anchor18, readme_section + anchor18, 1)

p19 = "6. **Kelola konten website** (berita, produk, galeri, pengurus, dokumen, FAQ, angka transparansi): semua ada di menu samping, tinggal klik **Tambah**, isi form, **Simpan**. Semua foto yang diunggah otomatis dipadatkan supaya website tetap cepat."
new_p19 = p19 + "\n7. **Kelola daftar layanan digital** (pulsa, token listrik, e-wallet, BPJS, game, dll): menu **Layanan Digital** — pilih kategori, ikon & warna kartu otomatis menyesuaikan; matikan lewat \u201cSembunyikan\u201d bila layanan sedang tidak tersedia."
assert p19 in s
s = s.replace(p19, new_p19, 1)
p.write_text(s)
print('updated README')

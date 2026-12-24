<?php

namespace Database\Seeders;

use App\Models\Setting;
use Illuminate\Database\Seeder;

/**
 * Pengaturan situs awal. Nilai yang BELUM dikonfirmasi BUMDes
 * diisi placeholder dan wajib diupdate via panel admin sebelum go-live.
 */
class SettingsSeeder extends Seeder
{
    public function run(): void
    {
        $settings = [
            // group, key, value, label, type, is_public
            ['identity', 'site_name', '', 'Nama situs (WAJIB diisi Super Admin — tampil di navbar, footer, tab browser & dokumen)', 'text', true],
            ['identity', 'tagline', 'Menggerakkan Potensi Desa, Membangun Ekonomi Bersama', 'Tagline (USULAN - belum resmi, TODO: KONFIRMASI BUMDes)', 'text', true],
            ['identity', 'hero_headline', '', 'Judul besar beranda (kosong = tampil teks Selamat Datang saja)', 'text', true],
            ['identity', 'hero_subheadline', 'Website profil resmi: potensi desa, unit usaha, katalog produk, kegiatan, dan transparansi perkembangan BUMDes.', 'Subjudul beranda', 'textarea', true],
            ['identity', 'about_profile', 'TODO: KONFIRMASI BUMDes — isi profil BUMDes (pendirian, legalitas, kepengurusan) dari dokumen resmi sebelum dipublikasikan.', 'Profil singkat', 'textarea', true],
            ['identity', 'about_vision', 'TODO: KONFIRMASI BUMDes — visi dari dokumen resmi BUMDes.', 'Visi', 'textarea', true],
            ['identity', 'about_mission', 'TODO: KONFIRMASI BUMDes — misi dari dokumen resmi BUMDes.', 'Misi', 'textarea', true],
            ['identity', 'about_welcome', 'TODO: KONFIRMASI BUMDes — sambutan Direktur dari dokumen resmi BUMDes.', 'Sambutan Direktur', 'textarea', true],
            ['contact', 'contact_address', 'TODO: KONFIRMASI BUMDes — alamat kantor', 'Alamat kantor', 'textarea', true],
            ['contact', 'contact_phone', 'TODO: KONFIRMASI BUMDes — nomor telepon', 'Nomor telepon', 'text', true],
            ['contact', 'contact_whatsapp', '', 'Nomor WhatsApp resmi (format 08xx atau 62xx) — tombol WA muncul setelah diisi', 'text', true],
            ['contact', 'contact_email', 'TODO: KONFIRMASI BUMDes — email', 'Email', 'email', true],
            ['contact', 'contact_hours', 'TODO: KONFIRMASI BUMDes — jam layanan', 'Jam layanan', 'text', true],
            ['announcement', 'info_bar_text', '', 'Bilah info atas (pengumuman penting/jadwal pelayanan; kosongkan bila tidak ada)', 'textarea', true],
            ['announcement', 'ticker_text', '', 'Running text pengumuman di bawah navbar (marquee); kosongkan bila tidak ada', 'textarea', true],
            ['complaint', 'complaint_google_form_url', '', 'Tautan Google Form aduan warga (gratis) — dipakai tombol Bot Aduan di publik; isi seperti https://forms.gle/xxxx', 'url', true],
            ['contact', 'social_facebook', '', 'URL Facebook (isi bila ada)', 'url', true],
            ['contact', 'social_instagram', '', 'URL Instagram (isi bila ada)', 'url', true],
            ['contact', 'social_youtube', '', 'URL YouTube (isi bila ada)', 'url', true],
            ['contact', 'map_embed_url', '', 'URL peta (Google Maps embed) - TODO: KONFIRMASI BUMDes', 'url', true],
            ['legal', 'legal_badan_hukum', 'TODO: KONFIRMASI BUMDes — nomor & tahun SK badan hukum', 'Badan hukum', 'text', true],
            ['legal', 'legal_nib', 'TODO: KONFIRMASI BUMDes — NIB', 'NIB', 'text', true],
            ['seo', 'seo_description', 'Website profil resmi BUMDes: unit usaha, katalog produk, kegiatan, dan infografis perkembangan.', 'Meta description', 'textarea', true],
            ['seo', 'seo_keywords', 'BUMDes, Banyu Bening, unit usaha desa, katalog produk desa', 'Meta keywords', 'text', true],
            ['system', 'logo', '', 'Logo navbar & panel admin (PNG/SVG, WAJIB diunggah Super Admin; bila kosong tampil ikon placeholder tanpa nama)', 'image', true],
            ['system', 'favicon', '', 'Favicon / ikon tab browser (PNG 64x64 atau lebih besar, WAJIB diunggah Super Admin; bila kosong tab tanpa ikon khusus)', 'image', true],
            ['system', 'hero_image', '', 'Foto hero beranda (diunggah)', 'image', true],
            ['system', 'footer_note', 'Website profil resmi - bukan toko online. Data statistik hanya ditampilkan setelah disetujui.', 'Catatan footer', 'textarea', true],
            ['system', 'infographic_download_enabled', '0', 'Tombol Unduh Infografis (PDF) di halaman publik /infografis — ON = tombol muncul untuk pengunjung, OFF = seakan tidak pernah ada', 'toggle', false],
            // Tema otomatis hari besar (Zero-Maintenance Auto-Calendar)
            ['seasonal', 'seasonal_enabled', '1', 'Mode Tema Otomatis Hari Besar (ON=1 / OFF=0): Tahun Baru, Idul Fitri, Hari Kemerdekaan', 'toggle', false],
            ['seasonal', 'greeting_new_year', '', 'Teks ucapan Tahun Baru (bawaan otomatis bila kosong)', 'textarea', true],
            ['seasonal', 'greeting_independence', '', 'Teks ucapan Hari Kemerdekaan (bawaan otomatis bila kosong)', 'textarea', true],
            ['seasonal', 'greeting_eid', '', 'Teks ucapan Idul Fitri (bawaan otomatis bila kosong)', 'textarea', true],
            // Pembayaran Listrik Desa — nilai bawaan biaya
            ['electricity', 'electricity_admin_bank_default', '2500', 'Biaya admin bank bawaan (Rp, terisi otomatis saat input tagihan)', 'text', false],
            ['electricity', 'electricity_service_fee_default', '0', 'Biaya layanan bawaan (Rp, terisi otomatis saat input tagihan)', 'text', false],
        ];

        foreach ($settings as [$group, $key, $value, $label, $type, $isPublic]) {
            Setting::query()->updateOrCreate(
                ['key' => $key],
                ['group' => $group, 'value' => $value, 'label' => $label, 'type' => $type, 'is_public' => $isPublic],
            );
        }
    }
}

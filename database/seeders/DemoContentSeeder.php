<?php

namespace Database\Seeders;

use App\Enums\StatisticStatus;
use App\Models\BusinessStatistic;
use App\Models\GalleryAlbum;
use App\Models\Post;
use App\Models\Product;
use App\Models\Staff;
use App\Models\Unit;
use App\Models\UnitCategory;
use Illuminate\Database\Seeder;
use Illuminate\Support\Str;

/**
 * Isi DEMO untuk lingkungan development (local/testing saja).
 * Semua nama unit/produk/angka di sini adalah CONTOH — tandai ke user bahwa
 * data ini bukan data resmi. Untuk produksi: kosongkan tabel-tabel ini lalu
 * input data riil via panel admin.
 */
class DemoContentSeeder extends Seeder
{
    public function run(): void
    {
        if (UnitCategory::query()->exists()) {
            return; // Jangan dobel saat re-seed.
        }

        $categories = [
            ['Perdagangan & Distribusi', 'Kelompok unit jual-beli dan distribusi barang.'],
            ['Pertanian & Peternakan', 'Kelompok unit hasil tani dan ternak desa.'],
            ['Pariwisata & Jasa', 'Kelompok unit layanan wisata dan jasa desa.'],
        ];

        foreach ($categories as [$name, $desc]) {
            UnitCategory::query()->create([
                'name' => $name.' [CONTOH DEV]',
                'slug' => Str::slug($name),
                'description' => $desc,
                'sort_order' => 0,
            ]);
        }

        $trade = UnitCategory::query()->where('slug', 'like', 'perdagangan%')->first();
        $agri = UnitCategory::query()->where('slug', 'like', 'pertanian%')->first();

        $unitTrade = Unit::query()->create([
            'unit_category_id' => $trade->id,
            'name' => 'Unit Warung Desa [CONTOH DEV]',
            'slug' => 'unit-warung-desa-contoh-dev',
            'short_description' => 'Warung serba ada milik bersama desa.',
            'description' => 'Contoh data development. Isi deskripsi unit dari data resmi BUMDes.',
        ]);

        $unitAgri = Unit::query()->create([
            'unit_category_id' => $agri->id,
            'name' => 'Unit Pertanian [CONTOH DEV]',
            'slug' => 'unit-pertanian-contoh-dev',
            'short_description' => 'Pengolahan hasil tani organik.',
            'description' => 'Contoh data development. Isi deskripsi unit dari data resmi BUMDes.',
        ]);

        Product::query()->create([
            'unit_id' => $unitTrade->id,
            'name' => 'Gula Pasir 1 kg [CONTOH DEV]',
            'slug' => 'gula-pasir-1kg-contoh-dev',
            'description' => 'Contoh produk development.',
            'price' => 17500,
            'price_note' => 'per kg',
            'unit_measure' => 'kg',
        ]);

        Product::query()->create([
            'unit_id' => $unitAgri->id,
            'name' => 'Beras Organik 5 kg [CONTOH DEV]',
            'slug' => 'beras-organik-5kg-contoh-dev',
            'description' => 'Contoh produk development.',
            'price' => 78000,
            'price_note' => 'per sak',
            'unit_measure' => 'sak',
        ]);

        for ($i = 1; $i <= 2; $i++) {
            Post::query()->create([
                'category' => 'kegiatan',
                'title' => 'Kegiatan Contoh Development #'.$i,
                'slug' => 'kegiatan-contoh-development-'.$i,
                'excerpt' => 'Contoh kegiatan untuk pengembangan tampilan (bukan kegiatan resmi).',
                'body' => '<p>Ini adalah contoh konten development. Ganti dengan kegiatan resmi BUMDes melalui panel admin.</p>',
                'status' => 'published',
                'published_at' => now()->subDays($i * 3),
                'author_id' => 1,
            ]);
        }

        GalleryAlbum::query()->create([
            'title' => 'Album Contoh Development',
            'slug' => 'album-contoh-development',
            'description' => 'Album contoh untuk pengembangan tampilan galeri.',
        ]);

        Staff::query()->create([
            'name' => 'Nama Pengurus [TODO: KONFIRMASI BUMDes]',
            'position' => 'Direktur',
            'bio' => 'Isi biodata pengurus dari dokumen resmi.',
        ]);

        // Statistik contoh: langsung approved agar halaman infografis tidak kosong saat dev.
        foreach (range(1, 6) as $month) {
            BusinessStatistic::query()->create([
                'unit_id' => $unitTrade->id,
                'period_type' => 'monthly',
                'period' => now()->format('Y').'-'.sprintf('%02d', $month),
                'omzet' => 5_000_000 * $month,
                'revenue' => 2_500_000 * $month,
                'profit' => 1_200_000 * $month,
                'status' => StatisticStatus::Approved->value,
                'submitted_at' => now()->subDays(10),
                'approved_at' => now()->subDays(9),
                'version' => 1,
            ]);
        }
    }
}

<?php

use App\Models\BusinessStatistic;
use App\Models\GalleryAlbum;
use App\Models\Post;
use App\Models\Product;
use App\Models\Setting;
use App\Models\Unit;
use App\Models\UnitCategory;
use Database\Factories\BusinessStatisticFactory;
use Database\Factories\UnitFactory;

it('halaman beranda tampil dan berisi identitas situs', function () {
    Setting::factory()->create(['key' => 'hero_headline', 'value' => 'Selamat Datang di BUMDes Contoh']);

    $this->get(route('home'))
        ->assertOk()
        ->assertSee('Selamat Datang di BUMDes Contoh');
});

it('publik tanpa identitas: navbar placeholder tanpa nama dan tanpa favicon sebelum superadmin mengatur', function () {
    $this->get(route('home'))
        ->assertOk()
        ->assertDontSee('BANYU BENING')
        ->assertDontSee('rel="icon"', false)
        ->assertDontSee('/brand/logo.png', false);
});

it('nama situs & favicon tampil setelah superadmin mengisi Pengaturan', function () {
    Setting::factory()->create(['key' => 'site_name', 'value' => 'BUMDes Contoh']);
    Setting::factory()->create(['key' => 'favicon', 'value' => 'favicon/contoh.png']);
    Setting::factory()->create(['key' => 'logo', 'value' => 'logo/contoh.png']);

    $this->get(route('home'))
        ->assertOk()
        ->assertSee('BUMDes Contoh')
        ->assertSee('rel="icon"', false)
        ->assertSee('favicon/contoh.png', false)
        ->assertSee('logo/contoh.png', false);
});

it('halaman utama publik semuanya dapat diakses', function () {
    $routes = [
        'about', 'units.index', 'products.index', 'posts.index',
        'gallery.index', 'statistics.index', 'documents.index', 'contact',
    ];

    foreach ($routes as $name) {
        $this->get(route($name))->assertOk();
    }
});

it('unit usaha tampil di daftar & detail, produk miliknya terlihat', function () {
    $unit = UnitFactory::new()->create(['name' => 'Unit Warung Contoh']);
    Product::factory()->create(['unit_id' => $unit->id, 'name' => 'Produk Contoh A', 'price' => 15000]);

    $this->get(route('units.index'))->assertOk()->assertSee('Unit Warung Contoh');
    $this->get(route('units.show', $unit))->assertOk()->assertSee('Produk Contoh A');
});

it('produk tidak aktif disembunyikan dari katalog publik', function () {
    $unit = UnitFactory::new()->create();
    Product::factory()->hidden()->create(['unit_id' => $unit->id, 'name' => 'Produk Nonaktif']);

    $this->get(route('products.index'))->assertOk()->assertDontSee('Produk Nonaktif');
});

it('produk habis tetap tampil dengan label habis', function () {
    $unit = UnitFactory::new()->create();
    Product::factory()->outOfStock()->create(['unit_id' => $unit->id, 'name' => 'Produk Habis Contoh']);

    $this->get(route('products.index'))->assertOk()->assertSee('Produk Habis Contoh')->assertSee('Habis');
});

it('katalog produk menampilkan harga', function () {
    $unit = UnitFactory::new()->create();
    Product::factory()->create(['unit_id' => $unit->id, 'name' => 'Produk Berharga', 'price' => 25000]);

    $this->get(route('products.index'))->assertOk()->assertSee('Produk Berharga')->assertSee('Rp 25.000');
});

it('berita draft & scheduled tidak tampil di publik', function () {
    Post::factory()->draft()->create(['title' => 'Judul Rahasia Draft']);

    $this->get(route('posts.index'))->assertOk()->assertDontSee('Judul Rahasia Draft');
});

it('berita terpublikasi tampil beserta detailnya', function () {
    $post = Post::factory()->create(['title' => 'Kegiatan Gotong Royong Seru']);

    $this->get(route('posts.index'))->assertOk()->assertSee('Kegiatan Gotong Royong Seru');
    $this->get(route('posts.show', $post))->assertOk()->assertSee('Kegiatan Gotong Royong Seru');
});

it('album galeri aktif tampil di daftar', function () {
    GalleryAlbum::factory()->create(['title' => 'Album Panen Raya']);

    $this->get(route('gallery.index'))->assertOk()->assertSee('Album Panen Raya');
});

it('kontak dapat dikirim dan tersimpan di database', function () {
    $response = $this->post(route('contact.store'), [
        'name' => 'Pengunjung Baik',
        'email' => 'pengunjung@example.test',
        'phone' => '0812-3456-7890',
        'subject' => 'Kerja sama',
        'body' => 'Saya ingin menanyakan kerja sama dengan unit usaha BUMDes.',
    ]);

    $response->assertRedirect(route('contact'));
    $this->assertDatabaseHas('messages', ['name' => 'Pengunjung Baik']);
});

it('kontak menolak honeypot terisi (bot)', function () {
    $this->post(route('contact.store'), [
        'name' => 'Bot Spam',
        'email' => 'bot@example.test',
        'body' => 'Pesan spam dari bot otomatis.',
        'website' => 'http://spam.example',
    ])->assertInvalid('website');
});

it('halaman infografis tetap tampil walau belum ada statistik approved', function () {
    $this->get(route('statistics.index'))->assertOk();
});

it('statistik tampil publik hanya setelah approved', function () {
    $unit = UnitFactory::new()->create();

    // Draft: tidak dihitung/ditampilkan.
    BusinessStatistic::factory()->for($unit)->create(['period' => now()->year.'-01', 'omzet' => 999999]);
    $this->get(route('statistics.index'))->assertOk()->assertDontSee('999999');

    // Approved: angka masuk deret data grafik.
    BusinessStatistic::query()->update(['status' => 'approved', 'approved_at' => now()]);
    $this->get(route('statistics.index'))->assertOk()->assertSee('999999');
});

it('statistik tahunan masuk ringkasan beranda', function () {
    $unit = UnitFactory::new()->create();
    BusinessStatisticFactory::new()->for($unit)->yearly()->approved()->create([
        'period' => (string) now()->year,
        'omzet' => 12000000,
    ]);

    $this->get(route('home'))->assertOk()->assertSee('Rp 12.000.000');
});

it('unit nonaktif menghasilkan 404', function () {
    $unit = UnitFactory::new()->create(['is_active' => false]);

    $this->get(route('units.show', $unit))->assertNotFound();
});

it('sitemap dapat diakses dan berisi URL unit', function () {
    $unit = UnitFactory::new()->create(['name' => 'Unit Sitemap']);

    $this->get('/sitemap.xml')->assertOk()->assertSee('/unit-usaha/'.$unit->slug);
});

<?php

use App\Http\Controllers\AboutController;
use App\Http\Controllers\PublicContact\ContactController;
use App\Http\Controllers\PublicDocument\DocumentController;
use App\Http\Controllers\PublicGallery\GalleryController;
use App\Http\Controllers\PublicHome\HomeController;
use App\Http\Controllers\PublicPost\PostController;
use App\Http\Controllers\PublicProduct\ProductController;
use App\Http\Controllers\PublicStatistic\StatisticController;
use App\Http\Controllers\PublicUnit\UnitController;
use Illuminate\Support\Facades\Route;

/*
|--------------------------------------------------------------------------
| Route Publik (website profil BUMDes BANYU BENING)
|--------------------------------------------------------------------------
| Semua halaman informasi publik. Tidak ada transaksi/toko online.
*/

Route::middleware(['track-visit'])->group(function () {
    Route::get('/', [HomeController::class, 'index'])->name('home');

    Route::get('/tentang', [AboutController::class, 'index'])->name('about');

    Route::get('/unit-usaha', [UnitController::class, 'index'])->name('units.index');
    Route::get('/unit-usaha/{unit:slug}', [UnitController::class, 'show'])->name('units.show');

    Route::get('/produk', [ProductController::class, 'index'])->name('products.index');
    Route::get('/produk/{product:slug}', [ProductController::class, 'show'])->name('products.show');

    Route::get('/informasi', [PostController::class, 'index'])->name('posts.index');
    Route::get('/informasi/{post:slug}', [PostController::class, 'show'])->name('posts.show');

    Route::get('/galeri', [GalleryController::class, 'index'])->name('gallery.index');
    Route::get('/galeri/{album:slug}', [GalleryController::class, 'show'])->name('gallery.show');

    Route::get('/infografis', [StatisticController::class, 'index'])->name('statistics.index');
    // Unduh infografis keuangan (PDF via dialog cetak) — tombol di publik hanya
    // muncul bila Super Admin mengaktifkan sakelar di Pengaturan; bila OFF,
    // route ini 404 sehingga seakan tidak pernah ada.
    Route::get('/infografis/unduh', [StatisticController::class, 'downloadPdf'])
        ->name('infographic.download')
        ->middleware('throttle:30,1');

    Route::get('/dokumen', [DocumentController::class, 'index'])->name('documents.index');
    Route::get('/dokumen/{document}/unduh', [AboutController::class, 'downloadDocument'])->name('documents.download');

    Route::get('/kontak', [ContactController::class, 'index'])->name('contact');
    Route::post('/kontak', [ContactController::class, 'store'])
        ->middleware('throttle:contact')
        ->name('contact.store');

    // Layanan & FAQ (accordion)
    Route::get('/layanan', [\App\Http\Controllers\PublicService\ServiceController::class, 'index'])->name('services.index');

    // Pembayaran Listrik Warga (lookup nama + ID pelanggan)
    Route::get('/pembayaran-listrik', [\App\Http\Controllers\PublicElectricity\ElectricityCheckController::class, 'index'])->name('electricity.check');
    Route::post('/pembayaran-listrik', [\App\Http\Controllers\PublicElectricity\ElectricityCheckController::class, 'check'])
        ->middleware('throttle:contact')
        ->name('electricity.submit');

    // Pengaduan & Aspirasi: anti-spam 3 pengiriman per 10 menit per IP.
    Route::get('/pengaduan', [\App\Http\Controllers\PublicComplaint\ComplaintController::class, 'create'])->name('complaints.create');
    Route::post('/pengaduan', [\App\Http\Controllers\PublicComplaint\ComplaintController::class, 'store'])
        ->middleware('throttle:complaints')
        ->name('complaints.store');
    Route::get('/pengaduan/lacak', [\App\Http\Controllers\PublicComplaint\ComplaintController::class, 'track'])
        ->middleware('throttle:contact')
        ->name('complaints.track');
});

Route::get('/sitemap.xml', [\App\Http\Controllers\SitemapController::class, 'index'])->name('sitemap');

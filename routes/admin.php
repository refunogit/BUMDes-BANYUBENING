<?php

use App\Http\Controllers\Admin\AuditLogController;
use App\Http\Controllers\Admin\DashboardController;
use App\Http\Controllers\Admin\DigitalServiceController;
use App\Http\Controllers\Admin\DocumentController;
use App\Http\Controllers\Admin\ElectricityBillController;
use App\Http\Controllers\Admin\ElectricityCustomerController;
use App\Http\Controllers\Admin\FaqController;
use App\Http\Controllers\Admin\FinancialReportController;
use App\Http\Controllers\Admin\GalleryAlbumController;
use App\Http\Controllers\Admin\GalleryPhotoController;
use App\Http\Controllers\Admin\MessageController;
use App\Http\Controllers\Admin\PostController;
use App\Http\Controllers\Admin\ProductController;
use App\Http\Controllers\Admin\SettingController;
use App\Http\Controllers\Admin\StaffController;
use App\Http\Controllers\Admin\StatisticController;
use App\Http\Controllers\Admin\UnitCategoryController;
use App\Http\Controllers\Admin\UnitController;
use App\Http\Controllers\Admin\UserController;
use App\Http\Controllers\Admin\VillageStatisticController;
use App\Http\Controllers\Admin\ComplaintController;
use App\Http\Controllers\Auth\LoginController;
use App\Http\Controllers\Auth\ProfileController;
use Illuminate\Support\Facades\Route;

/*
|--------------------------------------------------------------------------
| Panel Admin (dashboard pengelolaan)
|--------------------------------------------------------------------------
| URL panel: /panel-admin-bumdes (keputusan pemilik produk, 24 Des 2026).
| Login via email/username. Register tidak ada (404) sesuai AGENTS.md.
*/

// URL lama /admin dan /login diarahkan ke panel baru (tanpa blank page).
Route::get('/admin', fn () => redirect('/panel-admin-bumdes'))->name('admin.legacy');
Route::get('/admin/{any}', fn () => redirect('/panel-admin-bumdes'))->where('any', '.*')->name('admin.legacy.any');
Route::get('/login', fn () => redirect()->route('login'))->name('login.legacy');

// Pembatasan IP opsional (BSSN): aktif hanya bila ADMIN_IP_WHITELIST di-set.
Route::middleware('admin.ip')->group(function () {
    Route::middleware('guest')->group(function () {
        Route::get('/panel-admin-bumdes/masuk', [LoginController::class, 'create'])->name('login');
        // Rate limit login ditangani manual di LoginController (per IP + per identitas).
        Route::post('/panel-admin-bumdes/masuk', [LoginController::class, 'store'])->name('login.attempt');
    });

    // Logout & profil tetap memerlukan auth.
    Route::middleware(['auth', 'active'])->group(function () {
        Route::post('/logout', [LoginController::class, 'destroy'])->name('logout');
        Route::get('/panel-admin-bumdes/profil', [ProfileController::class, 'edit'])->name('admin.profile');
        Route::put('/panel-admin-bumdes/profil', [ProfileController::class, 'update'])->name('admin.profile.update');
    });
});

Route::prefix('panel-admin-bumdes')->name('admin.')->middleware(['auth', 'active', 'admin.ip', 'password.changed'])->group(function () {
    Route::get('/', [DashboardController::class, 'index'])->name('dashboard');

    // Konten
    Route::resource('posts', PostController::class)->except('show');
    Route::post('posts/{post}/publish', [PostController::class, 'publish'])->name('posts.publish');

    Route::resource('unit-categories', UnitCategoryController::class)
        ->only('index', 'store', 'update', 'destroy')
        ->parameters(['unit_category' => 'unitCategory']);

    Route::resource('units', UnitController::class)->except('show');

    Route::resource('products', ProductController::class)->except('show');

    Route::resource('gallery', GalleryAlbumController::class)->except('show')
        ->parameters(['gallery' => 'album']);
    Route::get('gallery/{album}/foto', [GalleryPhotoController::class, 'show'])->name('gallery.edit-photos');
    Route::post('gallery/{album}/foto', [GalleryPhotoController::class, 'store'])->name('gallery.photos.store');
    Route::put('foto/{photo}', [GalleryPhotoController::class, 'update'])->name('gallery.photos.update');
    Route::delete('foto/{photo}', [GalleryPhotoController::class, 'destroy'])->name('gallery.photos.destroy');

    Route::resource('staff', StaffController::class)->except('show');

    Route::resource('documents', DocumentController::class)->except('show');

    // Layanan & FAQ + Angka Transparansi (statistik_desa)
    Route::resource('faqs', FaqController::class)->only('index', 'store', 'update', 'destroy');
    Route::resource('village-statistics', VillageStatisticController::class)->only('index', 'store', 'update', 'destroy');
    Route::resource('digital-services', DigitalServiceController::class)
        ->only('index', 'store', 'update', 'destroy')
        ->parameters(['digital_service' => 'digitalService']);

    // Pengaduan & Aspirasi Masyarakat
    Route::resource('complaints', ComplaintController::class)->only('index', 'show', 'update', 'destroy');

    // Pembayaran Listrik Desa (pelanggan & tagihan bulanan)
    Route::resource('electricity-customers', ElectricityCustomerController::class)
        ->only('index', 'store', 'update', 'destroy')
        ->parameters(['electricity_customer' => 'customer']);
    Route::get('electricity-bills/reset', [ElectricityBillController::class, 'resetForm'])->name('electricity-bills.reset-form');
    Route::post('electricity-bills/reset', [ElectricityBillController::class, 'reset'])->name('electricity-bills.reset');
    Route::resource('electricity-bills', ElectricityBillController::class)
        ->only('index', 'store', 'update', 'destroy')
        ->parameters(['electricity_bill' => 'bill']);

    // Laporan Keuangan (infografis animasi) + unduh (khusus Super Admin)
    Route::get('finance/unduh', [FinancialReportController::class, 'download'])->name('finance.download');
    Route::resource('finance', FinancialReportController::class)->only('index', 'store', 'update', 'destroy')
        ->parameters(['finance' => 'report']);
    Route::post('finance-notes', [FinancialReportController::class, 'storeNote'])->name('finance-notes.store');
    Route::put('finance-notes/{note}', [FinancialReportController::class, 'updateNote'])->name('finance-notes.update');
    Route::delete('finance-notes/{note}', [FinancialReportController::class, 'destroyNote'])->name('finance-notes.destroy');

    // Statistik (workflow persetujuan)
    Route::resource('statistics', StatisticController::class);
    Route::post('statistics/{statistic}/submit', [StatisticController::class, 'submit'])->name('statistics.submit');
    Route::post('statistics/{statistic}/approve', [StatisticController::class, 'approve'])->name('statistics.approve');
    Route::post('statistics/{statistic}/reject', [StatisticController::class, 'reject'])->name('statistics.reject');

    // Sistem (superadmin saja)
    Route::resource('users', UserController::class)->except('show');
    Route::get('settings', [SettingController::class, 'index'])->name('settings.index');
    Route::put('settings', [SettingController::class, 'update'])->name('settings.update');
    Route::get('messages', [MessageController::class, 'index'])->name('messages.index');
    Route::get('messages/{message}', [MessageController::class, 'show'])->name('messages.show');
    Route::delete('messages/{message}', [MessageController::class, 'destroy'])->name('messages.destroy');
    Route::get('audit-logs', [AuditLogController::class, 'index'])->name('audit-logs.index');
});

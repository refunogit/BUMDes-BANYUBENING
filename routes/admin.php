<?php

use App\Http\Controllers\Admin\AuditLogController;
use App\Http\Controllers\Admin\DashboardController;
use App\Http\Controllers\Admin\DocumentController;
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
use App\Http\Controllers\Auth\LoginController;
use App\Http\Controllers\Auth\ProfileController;
use Illuminate\Support\Facades\Route;

/*
|--------------------------------------------------------------------------
| Panel Admin (dashboard pengelolaan)
|--------------------------------------------------------------------------
| Login via email/username. Register tidak ada (404) sesuai AGENTS.md.
*/

/*
| Security by obscurity: URL login khusus /admin/masuk. URL lama /login
| diarahkan ke URL khusus. Rute /register tidak ada (404).
*/
Route::get('/login', fn () => redirect()->route('login'))->name('login.legacy');

// Pembatasan IP opsional (BSSN): aktif hanya bila ADMIN_IP_WHITELIST di-set.
Route::middleware('admin.ip')->group(function () {
    Route::middleware('guest')->group(function () {
        Route::get('/admin/masuk', [LoginController::class, 'create'])->name('login');
        // Rate limit login ditangani manual di LoginController (per IP + per identitas).
        Route::post('/admin/masuk', [LoginController::class, 'store'])->name('login.attempt');
    });

    // Logout & profil tetap memerlukan auth.
    Route::middleware(['auth', 'active'])->group(function () {
        Route::post('/logout', [LoginController::class, 'destroy'])->name('logout');
        Route::get('/admin/profil', [ProfileController::class, 'edit'])->name('admin.profile');
        Route::put('/admin/profil', [ProfileController::class, 'update'])->name('admin.profile.update');
    });
});

Route::prefix('admin')->name('admin.')->middleware(['auth', 'active', 'admin.ip', 'password.changed'])->group(function () {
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
    Route::resource('faqs', \App\Http\Controllers\Admin\FaqController::class)->only('index', 'store', 'update', 'destroy');
    Route::resource('village-statistics', \App\Http\Controllers\Admin\VillageStatisticController::class)->only('index', 'store', 'update', 'destroy');

    // Pengaduan & Aspirasi Masyarakat
    Route::resource('complaints', \App\Http\Controllers\Admin\ComplaintController::class)->only('index', 'show', 'update', 'destroy');

    // Statistik (workflow persetujuan)
    Route::resource('statistics', StatisticController::class);
    Route::post('statistics/{statistic}/submit', [StatisticController::class, 'submit'])->name('statistics.submit');
    Route::post('statistics/{statistic}/approve', [StatisticController::class, 'approve'])->name('statistics.approve');
    Route::post('statistics/{statistic}/reject', [StatisticController::class, 'reject'])->name('statistics.reject');

    // Sistem (admin saja)
    Route::resource('users', UserController::class)->except('show');
    Route::get('settings', [SettingController::class, 'index'])->name('settings.index');
    Route::put('settings', [SettingController::class, 'update'])->name('settings.update');
    Route::get('messages', [MessageController::class, 'index'])->name('messages.index');
    Route::get('messages/{message}', [MessageController::class, 'show'])->name('messages.show');
    Route::delete('messages/{message}', [MessageController::class, 'destroy'])->name('messages.destroy');
    Route::get('audit-logs', [AuditLogController::class, 'index'])->name('audit-logs.index');
});

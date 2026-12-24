<?php

namespace App\Providers;

use App\Models\BusinessStatistic;
use App\Models\Complaint;
use App\Models\Message;
use App\Models\Setting;
use Illuminate\Cache\RateLimiting\Limit;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\RateLimiter;
use Illuminate\Support\ServiceProvider;
use Illuminate\View\View;

class AppServiceProvider extends ServiceProvider
{
    public function register(): void
    {
        // Kalender otomatis tema hari besar (Zero-Maintenance Auto-Calendar).
        $this->app->singleton(\App\Services\SeasonalThemeService::class);
    }

    public function boot(): void
    {
        // Alias kelas helper agar dapat dipakai langsung di template Blade.
        if (! class_exists('FileUpload', false)) {
            class_alias(\App\Support\FileUpload::class, 'FileUpload');
        }

        // Bagikan identitas & pengaturan situs ke seluruh view publik.
        view()->composer(['layouts.app', 'partials.footer', 'partials.navigation', 'contact.index'], function (View $view) {
            // Tema hari besar otomatis + running text bawah navbar.
            $view->with('season', app(\App\Services\SeasonalThemeService::class)->current());
            $view->with('tickerText', \App\Models\Setting::get('ticker_text', ''));
            $settings = Setting::all()->filter(fn ($s) => $s->is_public);
            $view->with('siteSettings', $settings->mapWithKeys(fn ($s) => [$s->key => $s->value]));
        });

        // Badge sidebar admin: pesan belum dibaca, statistik & pengaduan menunggu.
        view()->composer('layouts.admin', function (View $view) {
            $view->with('unreadCount', Message::query()->whereNull('read_at')->count());
            $view->with('pendingCount', BusinessStatistic::query()->where('status', \App\Enums\StatisticStatus::Submitted->value)->count());
            $view->with('pendingComplaints', Complaint::query()->where('status', \App\Enums\ComplaintStatus::Pending->value)->count());
        });

        // Rate limiter login: kombinasi IP + identitas akun (AGENTS.md §3.3).
        RateLimiter::for('login', function (Request $request) {
            $identity = mb_strtolower((string) $request->input('identity'));
            $maxAttempts = (int) config('security.login_max_attempts', env('LOGIN_MAX_ATTEMPTS', 5));

            return [
                Limit::perMinute($maxAttempts)->by('login-ip:'.$request->ip()),
                Limit::perMinute($maxAttempts)->by('login-user:'.$identity.'|'.$request->ip()),
            ];
        });

        // Rate limiter formulir kontak publik.
        RateLimiter::for('contact', function (Request $request) {
            return Limit::perMinute(5)->by('contact:'.$request->ip());
        });

        // Anti-spam pengaduan: maks 3 pengiriman per 10 menit per alamat IP.
        RateLimiter::for('complaints', function (Request $request) {
            return Limit::perMinutes(10, 3)->by('complaints:'.$request->ip());
        });
    }
}

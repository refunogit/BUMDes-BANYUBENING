<?php

namespace App\Providers;

use Illuminate\Cache\RateLimiting\Limit;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\RateLimiter;
use Illuminate\Support\ServiceProvider;
use Illuminate\View\View;

class AppServiceProvider extends ServiceProvider
{
    public function register(): void
    {
        //
    }

    public function boot(): void
    {
        // Alias kelas helper agar dapat dipakai langsung di template Blade.
        if (! class_exists('FileUpload', false)) {
            class_alias(\App\Support\FileUpload::class, 'FileUpload');
        }

        // Bagikan identitas & pengaturan situs ke seluruh view publik.
        view()->composer(['layouts.app', 'partials.footer', 'partials.navigation', 'contact.index'], function (View $view) {
            $settings = \App\Models\Setting::all()->filter(fn ($s) => $s->is_public);
            $view->with('siteSettings', $settings->mapWithKeys(fn ($s) => [$s->key => $s->value]));
        });

        // Badge sidebar admin: pesan belum dibaca & statistik menunggu persetujuan.
        view()->composer('layouts.admin', function (View $view) {
            $view->with('unreadCount', \App\Models\Message::query()->whereNull('read_at')->count());
            $view->with('pendingCount', \App\Models\BusinessStatistic::query()->where('status', \App\Enums\StatisticStatus::Submitted->value)->count());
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
    }
}

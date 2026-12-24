<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/**
 * BSSN — Penguatan Kredensial: wajib penggantian sandi bawaan saat pertama kali masuk.
 * Akun dengan password_changed_at = null diarahkan ke halaman Profil sampai
 * sandinya diganti (profil, keluar, tetap diizinkan agar tidak terkunci).
 */
class EnsurePasswordChanged
{
    public function handle(Request $request, Closure $next): Response
    {
        $user = $request->user();

        if ($user !== null && $user->mustChangePassword()) {
            $routeName = $request->route()?->getName();

            $allowed = ['admin.profile', 'admin.profile.update', 'logout'];

            if (! in_array($routeName, $allowed, true)) {
                return redirect()
                    ->route('admin.profile')
                    ->with('status', 'Keamanan akun: ganti sandi bawaan Anda terlebih dahulu sebelum menggunakan dashboard.');
            }
        }

        return $next($request);
    }
}

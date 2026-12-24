<?php

namespace App\Http\Controllers\Auth;

use App\Http\Controllers\Controller;
use App\Models\AuditLog;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;
use Illuminate\Support\Facades\RateLimiter;
use Illuminate\Validation\ValidationException;

/**
 * Login admin: email ATAU username + password.
 * - Tanpa registrasi mandiri (AGENTS.md §3.3).
 * - Rate limit 5x/menit per IP dan per identitas.
 * - Pesan gagal generik; session diregenerasi setelah login.
 */
class LoginController extends Controller
{
    public function create()
    {
        if (Auth::check()) {
            return redirect()->route('admin.dashboard');
        }

        return view('admin.auth.login');
    }

    public function store(Request $request): RedirectResponse
    {
        $credentials = $request->validate([
            'identity' => ['required', 'string', 'max:150'],
            'password' => ['required', 'string', 'max:64'],
        ], [
            'identity.required' => 'Email atau username wajib diisi.',
        ]);

        $identity = mb_strtolower(trim($credentials['identity']));
        $maxAttempts = (int) config('security.login_max_attempts', 5);

        foreach (['login-user:'.$identity.'|'.$request->ip(), 'login-ip:'.$request->ip()] as $key) {
            if (RateLimiter::tooManyAttempts($key, $maxAttempts)) {
                $seconds = RateLimiter::availableIn($key);

                throw ValidationException::withMessages([
                    'identity' => 'Terlalu banyak percobaan login. Coba lagi dalam '.$seconds.' detik.',
                ]);
            }
        }

        $field = filter_var($identity, FILTER_VALIDATE_EMAIL) ? 'email' : 'username';
        $user = \App\Models\User::query()->where($field, $identity)->first();

        if (! $user || ! Auth::attempt([$field => $identity, 'password' => $credentials['password']], $request->boolean('remember'))) {
            RateLimiter::hit('login-user:'.$identity.'|'.$request->ip(), 60);
            RateLimiter::hit('login-ip:'.$request->ip(), 60);

            // BSSN Audit Trail: catat percobaan login gagal (tanpa menyimpan password).
            AuditLog::record([
                'user_id' => $user?->id,
                'action' => 'login.failed',
                'subject_type' => 'user',
                'subject_id' => $user?->id,
                'description' => 'Percobaan login gagal untuk identitas: '.$identity,
            ]);

            // Pesan generik: tidak membocorkan apakah akun ada.
            throw ValidationException::withMessages([
                'identity' => 'Kombinasi email/username dan password tidak cocok.',
            ]);
        }

        if (! $user->is_active) {
            Auth::logout();
            $request->session()->invalidate();
            $request->session()->regenerateToken();

            AuditLog::record([
                'user_id' => $user->id,
                'action' => 'login.failed',
                'subject_type' => 'user',
                'subject_id' => $user->id,
                'description' => 'Login ditolak: akun dinonaktifkan ('.$identity.').',
            ]);

            throw ValidationException::withMessages([
                'identity' => 'Akun Anda dinonaktifkan. Hubungi administrator.',
            ]);
        }

        RateLimiter::clear('login-user:'.$identity.'|'.$request->ip());
        RateLimiter::clear('login-ip:'.$request->ip());

        // Regenerasi session setelah login untuk mencegah session fixation (AGENTS.md §3.3).
        $request->session()->regenerate();

        // Audit trail sederhana: waktu & IP login terakhir.
        $user->forceFill(['last_login_at' => now(), 'last_login_ip' => $request->ip()])->save();

        AuditLog::record([
            'user_id' => $user->id,
            'action' => 'login',
            'subject_type' => 'user',
            'subject_id' => $user->id,
            'description' => 'Login berhasil.',
        ]);

        return redirect()->intended(route('admin.dashboard'));
    }

    public function destroy(Request $request): RedirectResponse
    {
        Auth::logout();
        $request->session()->invalidate();
        $request->session()->regenerateToken();

        return redirect()->route('login')->with('status', 'Anda telah keluar.');
    }
}

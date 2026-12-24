<?php

namespace App\Http\Controllers\Auth;

use App\Http\Controllers\Controller;
use App\Models\AuditLog;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Hash;
use Illuminate\Validation\Rules\Password;
use Illuminate\View\View;

/**
 * Profil pribadi: ubah nama, password (min 8: huruf besar+kecil+angka).
 * Mengganti sandi di sini menuntaskan paksaan "ganti sandi bawaan" (BSSN).
 */
class ProfileController extends Controller
{
    public function edit(Request $request): View
    {
        return view('admin.profile', ['user' => $request->user()]);
    }

    public function update(Request $request): RedirectResponse
    {
        $user = $request->user();

        $data = $request->validate([
            'name' => ['required', 'string', 'min:3', 'max:120'],
            'current_password' => ['required', 'current_password'],
            'password' => ['required', 'confirmed', Password::min(8)->mixedCase()->numbers()->max(64)],
        ], [
            'current_password.current_password' => 'Password saat ini tidak cocok.',
            'password.min' => 'Password minimal 8 karakter.',
            'password.mixedCase' => 'Password harus mengandung huruf besar dan huruf kecil.',
            'password.numbers' => 'Password harus mengandung angka.',
        ]);

        $user->forceFill([
            'name' => $data['name'],
            'password' => Hash::make($data['password']),
            // BSSN: tandai sandi bawaan sudah diganti -> lepas paksaan ganti sandi.
            'password_changed_at' => now(),
        ])->save();

        AuditLog::record([
            'user_id' => $user->id,
            'action' => 'profile.updated',
            'subject_type' => 'user',
            'subject_id' => $user->id,
            'description' => 'Pengguna memperbarui profil/password sendiri.',
        ]);

        return redirect()->route('admin.profile')->with('status', 'Profil berhasil diperbarui.');
    }
}

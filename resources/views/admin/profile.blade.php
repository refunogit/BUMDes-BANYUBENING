@extends('layouts.admin')

@section('title', 'Profil & Password')

@section('content')
    @if ($user->mustChangePassword())
        <div class="mb-6 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900" role="alert">
            <p class="font-bold"><i data-lucide="alert-triangle" class="mr-1.5 inline h-4 w-4" aria-hidden="true"></i> Anda masih memakai sandi bawaan.</p>
            <p class="mt-1">Ganti sandi di bawah sebelum mengelola dashboard. Sandi baru minimal 8 karakter dengan huruf besar, huruf kecil, dan angka.</p>
        </div>
    @endif
    <h1 class="text-2xl font-extrabold">Profil Saya</h1>
    <p class="mt-1 text-sm text-ink-500">Perbarui nama dan password. Disarankan minimal 10 karakter; gunakan password manager.</p>

    <form method="POST" action="{{ route('admin.profile.update') }}" class="mt-6 max-w-2xl">
        @csrf @method('PUT')

        <div class="card space-y-5 p-6">
            <div>
                <label for="name" class="label">Nama <span class="text-red-600">*</span></label>
                <input id="name" name="name" value="{{ old('name', $user->name) }}" required minlength="3" maxlength="120" class="input" aria-required="true">
            </div>
            <div class="grid gap-4 sm:grid-cols-2">
                <div>
                    <label class="label">Email</label>
                    <p class="rounded-lg bg-clay-50 px-3 py-2.5 text-sm text-ink-500">{{ $user->email }} <span class="text-xs">(hanya Admin yang dapat mengubah email)</span></p>
                </div>
                <div>
                    <label class="label">Role</label>
                    <p class="rounded-lg bg-clay-50 px-3 py-2.5 text-sm text-ink-500">{{ $user->roleLabel() }}</p>
                </div>
            </div>
            <div>
                <label for="current_password" class="label">Password saat ini <span class="text-red-600">*</span></label>
                <input id="current_password" name="current_password" type="password" required autocomplete="current-password" class="input" aria-required="true">
            </div>
            <div class="grid gap-4 sm:grid-cols-2">
                <div>
                    <label for="password" class="label">Password baru <span class="text-red-600">*</span></label>
                    <input id="password" name="password" type="password" required minlength="10" maxlength="64" autocomplete="new-password" class="input" aria-required="true">
                </div>
                <div>
                    <label for="password_confirmation" class="label">Ulangi password baru <span class="text-red-600">*</span></label>
                    <input id="password_confirmation" name="password_confirmation" type="password" required minlength="10" maxlength="64" autocomplete="new-password" class="input" aria-required="true">
                </div>
            </div>
        </div>

        <button type="submit" class="btn-primary mt-6"><i data-lucide="save" class="h-4 w-4"></i> Simpan Perubahan</button>
    </form>
@endsection

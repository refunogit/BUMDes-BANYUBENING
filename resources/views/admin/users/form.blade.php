@extends('layouts.admin')

@section('title', $user->exists ? 'Edit Pengguna' : 'Pengguna Baru')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <h1 class="text-2xl font-extrabold">{{ $user->exists ? 'Edit Pengguna' : 'Pengguna Baru' }}</h1>
        <a href="{{ route('admin.users.index') }}" class="btn-ghost"><i data-lucide="arrow-left" class="h-4 w-4"></i> Kembali</a>
    </div>

    <form method="POST" action="{{ $user->exists ? route('admin.users.update', $user) : route('admin.users.store') }}" class="mt-6 max-w-3xl">
        @csrf
        @if ($user->exists) @method('PUT') @endif

        <div class="card space-y-5 p-6">
            <div class="grid gap-4 sm:grid-cols-2">
                <div>
                    <label for="name" class="label">Nama <span class="text-red-600">*</span></label>
                    <input id="name" name="name" value="{{ old('name', $user->name) }}" required minlength="3" maxlength="120" class="input" aria-required="true">
                </div>
                <div>
                    <label for="username" class="label">Username <span class="font-normal text-ink-500">(opsional, untuk login)</span></label>
                    <input id="username" name="username" value="{{ old('username', $user->username) }}" maxlength="40" pattern="[a-zA-Z0-9_-]{3,}" placeholder="huruf, angka, - atau _" class="input">
                </div>
            </div>
            <div>
                <label for="email" class="label">Email <span class="text-red-600">*</span></label>
                <input id="email" name="email" type="email" value="{{ old('email', $user->email) }}" required maxlength="150" autocomplete="email" class="input" aria-required="true">
            </div>
            <div class="grid gap-4 sm:grid-cols-2">
                <div>
                    <label for="role" class="label">Role <span class="text-red-600">*</span></label>
                    <select id="role" name="role" required class="select" aria-required="true">
                        @foreach ($roles as $role)
                            <option value="{{ $role->value }}" @selected(old('role', $user->role) === $role->value)>{{ $role->label() }}</option>
                        @endforeach
                    </select>
                    <p class="mt-2 text-xs text-ink-500">Editor tidak dapat menyetujui statistik &amp; tidak mengelola pengguna/pengaturan.</p>
                </div>
                <div>
                    <label for="password" class="label">
                        @if ($user->exists)
                            Password baru <span class="font-normal text-ink-500">(kosongkan bila tidak diubah)</span>
                        @else
                            Password <span class="text-red-600">*</span>
                        @endif
                    </label>
                    <input id="password" name="password" type="password" {{ $user->exists ? '' : 'required' }} minlength="10" maxlength="64" autocomplete="new-password" class="input" aria-required="{{ $user->exists ? 'false' : 'true' }}">
                    <p class="mt-2 text-xs text-ink-500">Minimal 10 karakter. Gunakan password manager; tempel/ paste didukung.</p>
                </div>
            </div>
            <label class="flex items-center gap-2 text-sm font-semibold">
                <input type="checkbox" name="is_active" value="1" @checked(old('is_active', $user->is_active ?? true)) class="h-4 w-4 rounded border-clay-300 text-forest-700">
                Akun aktif
            </label>
        </div>

        <div class="mt-6 flex gap-3">
            <button type="submit" class="btn-primary"><i data-lucide="save" class="h-4 w-4"></i> Simpan</button>
            <a href="{{ route('admin.users.index') }}" class="btn-ghost">Batal</a>
        </div>
    </form>
@endsection

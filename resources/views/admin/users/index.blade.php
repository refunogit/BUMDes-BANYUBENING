@extends('layouts.admin')

@section('title', 'Pengguna')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
            <h1 class="text-2xl font-extrabold">Pengguna</h1>
            <p class="mt-1 text-sm text-ink-500">Akun panel admin: Admin (penuh), Editor (konten), Direktur (persetujuan statistik).</p>
        </div>
        <a href="{{ route('admin.users.create') }}" class="btn-primary"><i data-lucide="plus" class="h-4 w-4"></i> Pengguna Baru</a>
    </div>

    <div class="card mt-6 overflow-x-auto">
        <table class="w-full text-sm">
            <thead class="bg-clay-100 text-left text-xs uppercase tracking-wider text-ink-500">
                <tr>
                    <th class="px-4 py-3">Nama</th>
                    <th class="px-4 py-3">Email / Username</th>
                    <th class="px-4 py-3">Role</th>
                    <th class="px-4 py-3">Status</th>
                    <th class="px-4 py-3 text-right">Aksi</th>
                </tr>
            </thead>
            <tbody class="divide-y divide-clay-200">
                @forelse ($users as $user)
                    <tr class="hover:bg-clay-50">
                        <td class="px-4 py-3 font-semibold">
                            {{ $user->name }}
                            @if ($user->id === auth()->id()) <span class="badge-info ml-1">Anda</span> @endif
                        </td>
                        <td class="px-4 py-3">
                            <p>{{ $user->email }}</p>
                            @if ($user->username) <p class="text-xs text-ink-500">@{{ $user->username }}</p> @endif
                        </td>
                        <td class="px-4 py-3"><span class="{{ ['admin' => 'badge-success', 'editor' => 'badge-info', 'director' => 'badge-warning'][$user->role->value] }}">{{ $user->role->label() }}</span></td>
                        <td class="px-4 py-3"><span class="{{ $user->is_active ? 'badge-success' : 'badge-danger' }}">{{ $user->is_active ? 'Aktif' : 'Nonaktif' }}</span></td>
                        <td class="px-4 py-3">
                            <div class="flex justify-end gap-2">
                                <a href="{{ route('admin.users.edit', $user) }}" class="btn-ghost btn-sm" title="Edit"><i data-lucide="pencil" class="h-4 w-4"></i></a>
                                @if ($user->id !== auth()->id())
                                    <form method="POST" action="{{ route('admin.users.destroy', $user) }}" onsubmit="return confirm('Hapus pengguna ini?')">
                                        @csrf @method('DELETE')
                                        <button type="submit" class="btn-ghost btn-sm text-red-700" title="Hapus"><i data-lucide="trash-2" class="h-4 w-4"></i></button>
                                    </form>
                                @endif
                            </div>
                        </td>
                    </tr>
                @empty
                    <tr><td colspan="5" class="px-4 py-8 text-center text-ink-500">Belum ada pengguna.</td></tr>
                @endforelse
            </tbody>
        </table>
    </div>
    <div class="mt-6">{{ $users->links() }}</div>
@endsection

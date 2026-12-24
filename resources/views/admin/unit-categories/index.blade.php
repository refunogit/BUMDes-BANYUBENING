@extends('layouts.admin')

@section('title', 'Kelompok Unit')

@section('content')
    <h1 class="text-2xl font-extrabold">Kelompok Unit Usaha</h1>
    <p class="mt-1 text-sm text-ink-500">Kategorisasi unit usaha yang tampil di website publik.</p>

    <div class="mt-6 grid gap-6 lg:grid-cols-3">
        <div class="lg:col-span-2">
            <div class="card overflow-x-auto">
                <table class="w-full text-sm">
                    <thead class="bg-clay-100 text-left text-xs uppercase tracking-wider text-ink-500">
                        <tr>
                            <th class="px-4 py-3">Nama</th>
                            <th class="px-4 py-3">Jumlah Unit</th>
                            <th class="px-4 py-3">Status</th>
                            <th class="px-4 py-3 text-right">Aksi</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-clay-200">
                        @forelse ($categories as $category)
                            <tr class="hover:bg-clay-50">
                                <td class="px-4 py-3">
                                    <p class="font-semibold">{{ $category->name }}</p>
                                    <p class="text-xs text-ink-500">/{{ $category->slug }}</p>
                                </td>
                                <td class="px-4 py-3">{{ $category->units_count }}</td>
                                <td class="px-4 py-3">
                                    <span class="{{ $category->is_active ? 'badge-success' : 'badge-neutral' }}">{{ $category->is_active ? 'Aktif' : 'Nonaktif' }}</span>
                                </td>
                                <td class="px-4 py-3">
                                    <div class="flex justify-end gap-2">
                                        <a href="#edit-{{ $category->id }}" class="btn-ghost btn-sm">Edit</a>
                                        <form method="POST" action="{{ route('admin.unit-categories.destroy', $category) }}" onsubmit="return confirm('Hapus kelompok ini?')">
                                            @csrf @method('DELETE')
                                            <button type="submit" class="btn-ghost btn-sm text-red-700" title="Hapus"><i data-lucide="trash-2" class="h-4 w-4"></i></button>
                                        </form>
                                    </div>
                                </td>
                            </tr>
                        @empty
                            <tr><td colspan="4" class="px-4 py-8 text-center text-ink-500">Belum ada kelompok unit.</td></tr>
                        @endforelse
                    </tbody>
                </table>
            </div>
            <div class="mt-6">{{ $categories->links() }}</div>
        </div>

        <div class="space-y-6">
            <div class="card p-6">
                <h2 class="font-bold">Tambah Kelompok</h2>
                <form method="POST" action="{{ route('admin.unit-categories.store') }}" class="mt-4 space-y-4">
                    @csrf
                    @include('admin.unit-categories._fields')
                    <button type="submit" class="btn-primary w-full"><i data-lucide="plus" class="h-4 w-4"></i> Tambah</button>
                </form>
            </div>

            @foreach ($categories as $category)
                <div class="card p-6" id="edit-{{ $category->id }}">
                    <h2 class="font-bold">Edit: {{ $category->name }}</h2>
                    <form method="POST" action="{{ route('admin.unit-categories.update', $category) }}" class="mt-4 space-y-4">
                        @csrf @method('PUT')
                        @include('admin.unit-categories._fields', ['category' => $category])
                        <div class="flex gap-2">
                            <button type="submit" class="btn-primary flex-1"><i data-lucide="save" class="h-4 w-4"></i> Simpan</button>
                        </div>
                    </form>
                </div>
            @endforeach
        </div>
    </div>
@endsection

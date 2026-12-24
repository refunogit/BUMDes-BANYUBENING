@extends('layouts.admin')

@section('title', 'Unit Usaha')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
            <h1 class="text-2xl font-extrabold">Unit Usaha</h1>
            <p class="mt-1 text-sm text-ink-500">Kelola daftar unit usaha beserta kelompoknya.</p>
        </div>
        <a href="{{ route('admin.units.create') }}" class="btn-primary"><i data-lucide="plus" class="h-4 w-4"></i> Unit Baru</a>
    </div>

    <form method="GET" class="card mt-6 flex flex-col gap-3 p-4 sm:flex-row">
        <input name="q" value="{{ request('q') }}" type="search" placeholder="Cari unit..." class="input sm:max-w-xs">
        <select name="category" class="select sm:w-56">
            <option value="">Semua kelompok</option>
            @foreach ($categories as $category)
                <option value="{{ $category->id }}" @selected(request('category') == $category->id)>{{ $category->name }}</option>
            @endforeach
        </select>
        <button type="submit" class="btn-outline shrink-0">Filter</button>
    </form>

    <div class="card mt-6 overflow-x-auto">
        <table class="w-full text-sm">
            <thead class="bg-clay-100 text-left text-xs uppercase tracking-wider text-ink-500">
                <tr>
                    <th class="px-4 py-3">Unit</th>
                    <th class="px-4 py-3">Kelompok</th>
                    <th class="px-4 py-3">Produk</th>
                    <th class="px-4 py-3">Status</th>
                    <th class="px-4 py-3 text-right">Aksi</th>
                </tr>
            </thead>
            <tbody class="divide-y divide-clay-200">
                @forelse ($units as $unit)
                    <tr class="hover:bg-clay-50">
                        <td class="px-4 py-3">
                            <div class="flex items-center gap-3">
                                @if ($unit->image)
                                    <img src="{{ FileUpload::url($unit->image) }}" alt="" class="h-10 w-10 rounded-lg object-cover">
                                @else
                                    <span class="flex h-10 w-10 items-center justify-center rounded-lg bg-forest-50 text-forest-400"><i data-lucide="store" class="h-4 w-4"></i></span>
                                @endif
                                <div>
                                    <p class="font-semibold">{{ $unit->name }}</p>
                                    <p class="text-xs text-ink-500">/{{ $unit->slug }}</p>
                                </div>
                            </div>
                        </td>
                        <td class="px-4 py-3">{{ $unit->unitCategory?->name }}</td>
                        <td class="px-4 py-3">{{ $unit->products_count }}</td>
                        <td class="px-4 py-3"><span class="{{ $unit->is_active ? 'badge-success' : 'badge-neutral' }}">{{ $unit->is_active ? 'Aktif' : 'Nonaktif' }}</span></td>
                        <td class="px-4 py-3">
                            <div class="flex justify-end gap-2">
                                <a href="{{ route('units.show', $unit) }}" target="_blank" rel="noopener" class="btn-ghost btn-sm" title="Lihat publik"><i data-lucide="external-link" class="h-4 w-4"></i></a>
                                <a href="{{ route('admin.products.index', ['unit' => $unit->id]) }}" class="btn-ghost btn-sm" title="Kelola produk"><i data-lucide="package" class="h-4 w-4"></i></a>
                                <a href="{{ route('admin.units.edit', $unit) }}" class="btn-ghost btn-sm" title="Edit"><i data-lucide="pencil" class="h-4 w-4"></i></a>
                                <form method="POST" action="{{ route('admin.units.destroy', $unit) }}" onsubmit="return confirm('Hapus unit ini? Seluruh produk di dalamnya juga akan terhapus.')">
                                    @csrf @method('DELETE')
                                    <button type="submit" class="btn-ghost btn-sm text-red-700" title="Hapus"><i data-lucide="trash-2" class="h-4 w-4"></i></button>
                                </form>
                            </div>
                        </td>
                    </tr>
                @empty
                    <tr><td colspan="5" class="px-4 py-8 text-center text-ink-500">Belum ada unit usaha.</td></tr>
                @endforelse
            </tbody>
        </table>
    </div>
    <div class="mt-6">{{ $units->links() }}</div>
@endsection

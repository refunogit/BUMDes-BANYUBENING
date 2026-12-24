@extends('layouts.admin')

@section('title', 'Katalog Produk')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
            <h1 class="text-2xl font-extrabold">Katalog Produk</h1>
            <p class="mt-1 text-sm text-ink-500">Produk tampil publik dengan harga. Hanya informasi — tanpa transaksi.</p>
        </div>
        <a href="{{ route('admin.products.create', array_filter(['unit' => request('unit')])) }}" class="btn-primary"><i data-lucide="plus" class="h-4 w-4"></i> Produk Baru</a>
    </div>

    <form method="GET" class="card mt-6 flex flex-col gap-3 p-4 sm:flex-row">
        <input name="q" value="{{ request('q') }}" type="search" placeholder="Cari produk..." class="input sm:max-w-xs">
        <select name="unit" class="select sm:w-56">
            <option value="">Semua unit</option>
            @foreach ($units as $unit)
                <option value="{{ $unit->id }}" @selected(request('unit') == $unit->id)>{{ $unit->name }}</option>
            @endforeach
        </select>
        <select name="status" class="select sm:w-44">
            <option value="">Semua status</option>
            @foreach ($statuses as $status)
                <option value="{{ $status->value }}" @selected(request('status') === $status->value)>{{ $status->label() }}</option>
            @endforeach
        </select>
        <button type="submit" class="btn-outline shrink-0">Filter</button>
    </form>

    <div class="card mt-6 overflow-x-auto">
        <table class="w-full text-sm">
            <thead class="bg-clay-100 text-left text-xs uppercase tracking-wider text-ink-500">
                <tr>
                    <th class="px-4 py-3">Produk</th>
                    <th class="px-4 py-3">Unit</th>
                    <th class="px-4 py-3">Harga</th>
                    <th class="px-4 py-3">Status</th>
                    <th class="px-4 py-3 text-right">Aksi</th>
                </tr>
            </thead>
            <tbody class="divide-y divide-clay-200">
                @forelse ($products as $product)
                    <tr class="hover:bg-clay-50">
                        <td class="px-4 py-3">
                            <div class="flex items-center gap-3">
                                @if ($product->image)
                                    <img src="{{ FileUpload::url($product->image) }}" alt="" class="h-10 w-10 rounded-lg object-cover">
                                @else
                                    <span class="flex h-10 w-10 items-center justify-center rounded-lg bg-clay-100 text-clay-300"><i data-lucide="package" class="h-4 w-4"></i></span>
                                @endif
                                <div>
                                    <p class="font-semibold">{{ $product->name }}</p>
                                    <p class="text-xs text-ink-500">/{{ $product->slug }}</p>
                                </div>
                            </div>
                        </td>
                        <td class="px-4 py-3">{{ $product->unit?->name }}</td>
                        <td class="px-4 py-3 font-semibold">{{ rupiah($product->price) }} <span class="text-xs font-normal text-ink-500">{{ $product->price_note ? '/ '.$product->price_note : '' }}</span></td>
                        <td class="px-4 py-3"><span class="{{ ['tersedia' => 'badge-success', 'habis' => 'badge-warning', 'tidak_aktif' => 'badge-neutral'][$product->status->value] }}">{{ $product->status->label() }}</span></td>
                        <td class="px-4 py-3">
                            <div class="flex justify-end gap-2">
                                <a href="{{ route('products.show', $product) }}" target="_blank" rel="noopener" class="btn-ghost btn-sm" title="Lihat publik"><i data-lucide="external-link" class="h-4 w-4"></i></a>
                                <a href="{{ route('admin.products.edit', $product) }}" class="btn-ghost btn-sm" title="Edit"><i data-lucide="pencil" class="h-4 w-4"></i></a>
                                <form method="POST" action="{{ route('admin.products.destroy', $product) }}" onsubmit="return confirm('Hapus produk ini?')">
                                    @csrf @method('DELETE')
                                    <button type="submit" class="btn-ghost btn-sm text-red-700" title="Hapus"><i data-lucide="trash-2" class="h-4 w-4"></i></button>
                                </form>
                            </div>
                        </td>
                    </tr>
                @empty
                    <tr><td colspan="5" class="px-4 py-8 text-center text-ink-500">Belum ada produk.</td></tr>
                @endforelse
            </tbody>
        </table>
    </div>
    <div class="mt-6">{{ $products->links() }}</div>
@endsection

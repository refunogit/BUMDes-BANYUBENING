@extends('layouts.app')

@section('title', 'Katalog Produk')
@section('meta_description', 'Katalog produk unit usaha beserta harga.')

@section('content')
    <section class="bg-forest-900 py-14 text-white">
        <div class="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <h1 class="text-3xl font-extrabold sm:text-4xl">Katalog Produk</h1>
            <p class="mt-3 max-w-2xl text-forest-100">Daftar produk unit usaha beserta harga. Informasi katalog — bukan toko online; pembelian dilakukan langsung di unit usaha.</p>
        </div>
    </section>

    <div class="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        {{-- Filter & pencarian --}}
        <form method="GET" action="{{ route('products.index') }}" class="card flex flex-col gap-3 p-4 sm:flex-row sm:items-end">
            <div class="flex-1">
                <label for="q" class="label">Cari produk</label>
                <input id="q" name="q" type="search" value="{{ $search }}" placeholder="mis. beras, keripik, air..." class="input">
            </div>
            <div class="sm:w-64">
                <label for="unit" class="label">Unit usaha</label>
                <select id="unit" name="unit" class="select">
                    <option value="">Semua unit</option>
                    @foreach ($units as $unit)
                        <option value="{{ $unit->id }}" @selected($selectedUnit === (int) $unit->id)>{{ $unit->name }}</option>
                    @endforeach
                </select>
            </div>
            <button type="submit" class="btn-primary"><i data-lucide="search" class="h-4 w-4"></i> Filter</button>
        </form>

        @if ($products->isEmpty())
            <div class="todo-placeholder mt-8">
                @if ($search || $selectedUnit)
                    Tidak ada produk yang cocok dengan filter. Coba kata kunci lain.
                @else
                    Produk belum tersedia — <strong>TODO: KONFIRMASI BUMDes</strong>. Daftar produk resmi diinput via panel admin.
                @endif
            </div>
        @else
            <div class="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                @foreach ($products as $product)
                    @include('products._card', ['product' => $product])
                @endforeach
            </div>
            <div class="mt-8">{{ $products->links() }}</div>
        @endif
    </div>
@endsection

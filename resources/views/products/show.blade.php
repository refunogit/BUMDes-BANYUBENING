@extends('layouts.app')

@section('title', $product->name)
@section('meta_description', mb_substr(strip_tags((string) $product->description), 0, 150))

@section('content')
    <nav class="mx-auto max-w-7xl px-4 pt-6 text-sm sm:px-6 lg:px-8" aria-label="Breadcrumb">
        <ol class="flex flex-wrap items-center gap-2 text-ink-500 dark:text-slate-400">
            <li><a href="{{ route('home') }}" class="hover:underline">Beranda</a></li>
            <li aria-hidden="true">/</li>
            <li><a href="{{ route('products.index') }}" class="hover:underline">Katalog</a></li>
            <li aria-hidden="true">/</li>
            <li class="font-semibold text-ink-700 dark:text-slate-200">{{ $product->name }}</li>
        </ol>
    </nav>

    <article class="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <div class="grid gap-10 lg:grid-cols-2">
            @if ($product->image)
                <img src="{{ FileUpload::url($product->image) }}" alt="{{ $product->name }}" class="w-full rounded-3xl object-cover">
            @else
                <div class="flex aspect-[4/3] items-center justify-center rounded-3xl bg-clay-100 dark:bg-slate-800 text-clay-300">
                    <i data-lucide="package" class="h-16 w-16"></i>
                </div>
            @endif

            <div>
                <p class="text-sm font-semibold uppercase tracking-wide text-ocean-700">
                    <a href="{{ route('units.show', $product->unit) }}" class="hover:underline">{{ $product->unit?->name }}</a>
                </p>
                <h1 class="mt-2 text-3xl font-extrabold sm:text-4xl">{{ $product->name }}</h1>
                <p class="mt-5 text-3xl font-extrabold text-forest-700">
                    {{ rupiah($product->price) }}
                    @if ($product->price_note)
                        <span class="text-sm font-medium text-ink-500 dark:text-slate-400">/ {{ $product->price_note }}</span>
                    @endif
                </p>
                <div class="prose-content mt-6">
                    {!! $product->description !!}
                </div>

                <div class="mt-6 rounded-2xl border border-clay-200 dark:border-slate-700 bg-white dark:bg-slate-900 p-5 text-sm text-ink-700 dark:text-slate-200">
                    <p class="flex items-center gap-2 font-semibold"><i data-lucide="info" class="h-4 w-4 text-ocean-600"></i> Cara mendapatkan produk ini</p>
                    <p class="mt-2 leading-relaxed text-ink-500 dark:text-slate-400">Katalog ini bersifat informatif (bukan toko online). Pembelian/pemesanan dilakukan langsung di lokasi unit usaha. Detail kontak: <a href="{{ route('contact') }}" class="font-semibold text-forest-700 underline underline-offset-2">halaman kontak</a>.</p>
                </div>
            </div>
        </div>

        @if ($related->isNotEmpty())
            <section class="mt-16" aria-labelledby="judul-produk-terkait">
                <h2 id="judul-produk-terkait" class="section-title">Produk Lain dari Unit Ini</h2>
                <div class="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
                    @foreach ($related as $item)
                        @include('products._card', ['product' => $item])
                    @endforeach
                </div>
            </section>
        @endif
    </article>
@endsection

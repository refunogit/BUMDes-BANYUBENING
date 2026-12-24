@extends('layouts.app')

@section('title', $unit->name)
@section('meta_description', $unit->short_description ?? $unit->description)

@section('content')
    <nav class="mx-auto max-w-7xl px-4 pt-6 text-sm sm:px-6 lg:px-8" aria-label="Breadcrumb">
        <ol class="flex flex-wrap items-center gap-2 text-ink-500 dark:text-slate-400">
            <li><a href="{{ route('home') }}" class="hover:underline">Beranda</a></li>
            <li aria-hidden="true">/</li>
            <li><a href="{{ route('units.index') }}" class="hover:underline">Unit Usaha</a></li>
            <li aria-hidden="true">/</li>
            <li class="font-semibold text-ink-700 dark:text-slate-200">{{ $unit->name }}</li>
        </ol>
    </nav>

    <article class="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <header class="grid gap-8 lg:grid-cols-3">
            <div class="lg:col-span-2">
                <p class="text-sm font-semibold uppercase tracking-wide text-ocean-700">{{ $unit->unitCategory?->name }}</p>
                <h1 class="mt-2 text-3xl font-extrabold sm:text-4xl">{{ $unit->name }}</h1>
                <p class="mt-4 text-lg text-ink-700 dark:text-slate-200">{{ $unit->short_description }}</p>
                <div class="prose-content mt-6">
                    {!! $unit->description !!}
                </div>
            </div>
            <aside>
                @if ($unit->image)
                    <img src="{{ FileUpload::url($unit->image) }}" alt="Gambar {{ $unit->name }}" class="w-full rounded-2xl object-cover">
                @endif
                <div class="card mt-4 p-5">
                    <h2 class="font-bold">Butuh informasi?</h2>
                    @if ($unit->kontak_unit)
                        <p class="mt-2 text-sm text-ink-700 dark:text-slate-200"><i data-lucide="phone" class="mr-1.5 inline h-4 w-4 text-forest-700" aria-hidden="true"></i> Kontak unit: <strong>{{ $unit->kontak_unit }}</strong></p>
                    @else
                        <p class="mt-2 text-sm text-ink-500 dark:text-slate-400">Hubungi pengelola BUMDes untuk detail layanan unit ini.</p>
                    @endif
                    <a href="{{ route('contact') }}" class="btn-primary mt-4 w-full"><i data-lucide="mail" class="h-4 w-4"></i> Hubungi Kami</a>
                </div>
            </aside>
        </header>

        <section class="mt-14" aria-labelledby="judul-produk-unit">
            <h2 id="judul-produk-unit" class="section-title">Produk dari Unit Ini</h2>
            @forelse ($products as $product)
                <div class="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                    @include('products._card', ['product' => $product])
                </div>
            @empty
                <p class="mt-4 text-sm text-ink-500 dark:text-slate-400">Belum ada produk yang terdaftar untuk unit ini.</p>
            @endforelse
        </section>

        @if ($related->isNotEmpty())
            <section class="mt-14" aria-labelledby="judul-unit-terkait">
                <h2 id="judul-unit-terkait" class="section-title">Unit Usaha Lain dalam Kelompok Ini</h2>
                <div class="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                    @foreach ($related as $other)
                        <a href="{{ route('units.show', $other) }}" class="card p-5 transition-shadow hover:shadow-md">
                            <h3 class="font-bold hover:text-forest-700">{{ $other->name }}</h3>
                            <p class="mt-2 text-sm text-ink-500 dark:text-slate-400 line-clamp-2">{{ $other->short_description }}</p>
                        </a>
                    @endforeach
                </div>
            </section>
        @endif
    </article>
@endsection

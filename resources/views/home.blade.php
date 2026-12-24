@extends('layouts.app')

@section('title', 'Beranda')
@section('meta_description', setting('seo_description', 'Website profil resmi BUMDes.'))

@section('content')
    {{-- HERO: foto + gradient overlay agar teks putih terbaca tajam --}}
    <section class="relative overflow-hidden bg-slate-900 text-white">
        @if (setting('hero_image'))
            <img src="{{ FileUpload::url(setting('hero_image')) }}" alt="" class="absolute inset-0 h-full w-full object-cover" aria-hidden="true">
            <div class="absolute inset-0 bg-gradient-to-r from-slate-900/85 via-slate-900/60 to-transparent" aria-hidden="true"></div>
        @else
            <div class="absolute inset-0 bg-gradient-to-br from-forest-900 via-forest-800 to-slate-900" aria-hidden="true"></div>
        @endif
        <div class="relative mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8 lg:py-28">
            <div class="max-w-3xl">
                <p class="mb-3 inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs font-semibold uppercase tracking-wider">
                    <i data-lucide="sprout" class="h-4 w-4" aria-hidden="true"></i> Profil Resmi
                </p>
                <h1 class="text-balance text-3xl font-extrabold leading-tight tracking-tight sm:text-4xl lg:text-5xl">
                    {{ setting('hero_headline', 'Selamat Datang di BUMDes BANYU BENING') }}
                </h1>
                <p class="mt-4 max-w-2xl text-base leading-relaxed text-forest-100 sm:text-lg">
                    {{ setting('hero_subheadline') }}
                </p>
                <div class="mt-8 flex flex-wrap gap-3">
                    <a href="{{ route('units.index') }}" class="btn bg-forest-600 text-white hover:bg-forest-700">
                        <i data-lucide="layout-grid" class="h-4 w-4" aria-hidden="true"></i> Lihat Unit Usaha &amp; Layanan
                    </a>
                    <a href="{{ route('complaints.create') }}" class="btn border border-white/60 text-white hover:bg-white/10">
                        <i data-lucide="megaphone" class="h-4 w-4" aria-hidden="true"></i> Sampaikan Pengaduan / Aspirasi
                    </a>
                </div>

                {{-- Jam digital langsung (WIB) --}}
                <div class="mt-8 inline-flex items-center gap-3 rounded-2xl bg-white/10 px-5 py-3 backdrop-blur" x-data="clock" aria-label="Waktu Indonesia Barat">
                    <i data-lucide="clock" class="h-5 w-5 text-emerald-300" aria-hidden="true"></i>
                    <div>
                        <p class="font-mono text-2xl font-bold tabular-nums tracking-wider" x-text="time">00:00:00</p>
                        <p class="text-[11px] uppercase tracking-widest text-forest-100/80"><span x-text="date">—</span> · WIB</p>
                    </div>
                </div>
            </div>

            {{-- Ringkasan statistik approved (angka riil hanya setelah disetujui) --}}
            <dl class="relative mt-14 grid grid-cols-1 gap-4 sm:grid-cols-3">
                <div class="rounded-2xl bg-white/10 p-5 backdrop-blur">
                    <dt class="text-sm text-forest-100">Total Omzet {{ $summary['year'] }}</dt>
                    <dd class="mt-1 text-2xl font-bold">{{ rupiah($summary['omzet']) }}</dd>
                </div>
                <div class="rounded-2xl bg-white/10 p-5 backdrop-blur">
                    <dt class="text-sm text-forest-100">Total Pendapatan {{ $summary['year'] }}</dt>
                    <dd class="mt-1 text-2xl font-bold">{{ rupiah($summary['revenue']) }}</dd>
                </div>
                <div class="rounded-2xl bg-white/10 p-5 backdrop-blur">
                    <dt class="text-sm text-forest-100">Total Laba {{ $summary['year'] }}</dt>
                    <dd class="mt-1 text-2xl font-bold">{{ rupiah($summary['profit']) }}</dd>
                </div>
            </dl>
            <p class="mt-3 text-xs text-forest-100/70">Angka di atas adalah akumulasi statistik yang telah disetujui. <a href="{{ route('statistics.index') }}" class="underline underline-offset-2">Lihat infografis lengkap</a>.</p>
        </div>
    </section>

    {{-- ANGKA TRANSPARANSI (Animated Counter) --}}
    @if ($villageStats->isNotEmpty())
        <section class="border-b border-clay-200 dark:border-slate-700 bg-white dark:bg-slate-900 py-14" x-data aria-labelledby="judul-transparansi">
            <div class="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
                <h2 id="judul-transparansi" class="section-title section-accent">Angka Transparansi</h2>
                <div class="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
                    @foreach ($villageStats as $stat)
                        <div class="card reveal p-6 text-center"
                             x-data="counter({{ $stat->nilai }})"
                             x-intersect.once="shown = true; run()"
                             :class="shown ? 'reveal-shown' : 'reveal-hidden'">
                            <p class="font-heading text-4xl font-extrabold text-forest-700"><span x-text="value.toLocaleString('id-ID')">0</span></p>
                            <p class="mt-2 text-sm font-semibold text-ink-500 dark:text-slate-400">{{ $stat->label }}</p>
                        </div>
                    @endforeach
                </div>
            </div>
        </section>
    @endif

    {{-- KELOMPOK UNIT --}}
    <section class="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8" aria-labelledby="judul-kelompok"
             x-data="reveal" x-intersect.once="shown = true" :class="shown ? 'reveal-shown' : 'reveal-hidden'">
        <div class="flex items-end justify-between gap-4">
            <div>
                <h2 id="judul-kelompok" class="section-title">Kelompok Unit Usaha</h2>
                <p class="mt-2 max-w-2xl text-ink-500 dark:text-slate-400">Potensi desa yang dikelola bersama melalui berbagai kelompok unit usaha.</p>
            </div>
            <a href="{{ route('units.index') }}" class="hidden shrink-0 btn-outline sm:inline-flex">Semua unit <i data-lucide="arrow-right" class="h-4 w-4"></i></a>
        </div>

        <div class="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            @forelse ($unitCategories as $category)
                <article class="card p-6 transition-shadow hover:shadow-md">
                    <span class="flex h-11 w-11 items-center justify-center rounded-xl bg-forest-50 text-forest-700">
                        <i data-lucide="boxes" class="h-5 w-5" aria-hidden="true"></i>
                    </span>
                    <h3 class="mt-4 font-bold text-lg">{{ $category->name }}</h3>
                    <p class="mt-2 text-sm text-ink-500 dark:text-slate-400 line-clamp-2">{{ $category->description }}</p>
                    <ul class="mt-4 space-y-1.5">
                        @foreach ($category->units->take(4) as $unit)
                            <li>
                                <a href="{{ route('units.show', $unit) }}" class="inline-flex items-center gap-1.5 text-sm font-semibold text-forest-700 hover:underline underline-offset-2">
                                    <i data-lucide="chevron-right" class="h-3.5 w-3.5"></i> {{ $unit->name }}
                                </a>
                            </li>
                        @endforeach
                    </ul>
                </article>
            @empty
                <div class="col-span-full todo-placeholder">
                    Kelompok unit usaha belum tersedia — <strong>TODO: KONFIRMASI BUMDes</strong> untuk daftar unit resmi. Isi melalui panel admin → Unit Usaha.
                </div>
            @endforelse
        </div>
    </section>

    {{-- PRODUK TERBARU --}}
    @if ($featuredProducts->isNotEmpty())
        <section class="bg-white dark:bg-slate-900 py-16" aria-labelledby="judul-produk"
                 x-data="reveal" x-intersect.once="shown = true" :class="shown ? 'reveal-shown' : 'reveal-hidden'">
            <div class="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
                <div class="flex items-end justify-between gap-4">
                    <div>
                        <h2 id="judul-produk" class="section-title">Produk Unggulan</h2>
                        <p class="mt-2 text-ink-500 dark:text-slate-400">Katalog produk unit usaha — informasi harga, bukan toko online.</p>
                    </div>
                    <a href="{{ route('products.index') }}" class="hidden shrink-0 btn-outline sm:inline-flex">Katalog lengkap <i data-lucide="arrow-right" class="h-4 w-4"></i></a>
                </div>

                <div class="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                    @foreach ($featuredProducts as $product)
                        @include('products._card', ['product' => $product])
                    @endforeach
                </div>
            </div>
        </section>
    @endif

    {{-- PENGUMUMAN + KEGIATAN --}}
    {{-- PROMOSI: Layanan digital harian (pulsa, token listrik, e-wallet, BPJS, dll) --}}
    @include('partials.digital-services')

    <section class="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8" aria-labelledby="judul-informasi">
        <h2 id="judul-informasi" class="section-title">Informasi Terbaru</h2>
        <div class="mt-8 grid gap-10 lg:grid-cols-2">
            <div>
                <h3 class="flex items-center gap-2 text-lg font-bold text-forest-800">
                    <i data-lucide="megaphone" class="h-5 w-5"></i> Pengumuman
                </h3>
                @forelse ($announcements as $announcement)
                    <a href="{{ route('posts.show', $announcement) }}" class="mt-4 flex gap-4 rounded-xl border border-clay-200 dark:border-slate-700 bg-white dark:bg-slate-900 p-4 transition-shadow hover:shadow-md">
                        <span class="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-forest-50 text-forest-700">
                            <i data-lucide="bell" class="h-4 w-4"></i>
                        </span>
                        <span>
                            <span class="block font-semibold leading-snug">{{ $announcement->title }}</span>
                            <span class="mt-1 block text-xs text-ink-500 dark:text-slate-400">{{ indonesian_date($announcement->published_at) }}</span>
                        </span>
                    </a>
                @empty
                    <p class="mt-4 text-sm text-ink-500 dark:text-slate-400">Belum ada pengumuman.</p>
                @endforelse
            </div>
            <div>
                <h3 class="flex items-center gap-2 text-lg font-bold text-forest-800">
                    <i data-lucide="calendar-days" class="h-5 w-5"></i> Kegiatan
                </h3>
                @forelse ($latestActivities as $activity)
                    <a href="{{ route('posts.show', $activity) }}" class="mt-4 flex gap-4 rounded-xl border border-clay-200 dark:border-slate-700 bg-white dark:bg-slate-900 p-4 transition-shadow hover:shadow-md">
                        @if ($activity->featured_image)
                            <img src="{{ FileUpload::url($activity->featured_image) }}" alt="" class="h-14 w-20 shrink-0 rounded-lg object-cover">
                        @else
                            <span class="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-forest-50 text-forest-700">
                                <i data-lucide="activity" class="h-4 w-4"></i>
                            </span>
                        @endif
                        <span>
                            <span class="block font-semibold leading-snug">{{ $activity->title }}</span>
                            <span class="mt-1 block text-xs text-ink-500 dark:text-slate-400">{{ indonesian_date($activity->published_at) }}</span>
                        </span>
                    </a>
                @empty
                    <p class="mt-4 text-sm text-ink-500 dark:text-slate-400">Belum ada kegiatan.</p>
                @endforelse
            </div>
        </div>
    </section>

    {{-- GALERI --}}
    @if ($galleryAlbums->isNotEmpty())
        <section class="bg-white dark:bg-slate-900 py-16" aria-labelledby="judul-galeri">
            <div class="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
                <div class="flex items-end justify-between gap-4">
                    <h2 id="judul-galeri" class="section-title">Galeri Kegiatan</h2>
                    <a href="{{ route('gallery.index') }}" class="hidden shrink-0 btn-outline sm:inline-flex">Semua album <i data-lucide="arrow-right" class="h-4 w-4"></i></a>
                </div>
                <div class="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                    @foreach ($galleryAlbums as $album)
                        <a href="{{ route('gallery.show', $album) }}" class="card group overflow-hidden transition-shadow hover:shadow-md">
                            @if ($album->cover_image)
                                <img src="{{ FileUpload::url($album->cover_image) }}" alt="Album {{ $album->title }}" class="h-44 w-full object-cover transition-transform group-hover:scale-[1.02]">
                            @else
                                <div class="flex h-44 items-center justify-center bg-forest-50 text-forest-300">
                                    <i data-lucide="images" class="h-10 w-10"></i>
                                </div>
                            @endif
                            <div class="p-4">
                                <h3 class="font-bold">{{ $album->title }}</h3>
                                <p class="mt-1 text-xs text-ink-500 dark:text-slate-400">{{ $album->photos->count() }} foto</p>
                            </div>
                        </a>
                    @endforeach
                </div>
            </div>
        </section>
    @endif

    {{-- CTA KONTAK --}}
    <section class="mx-auto max-w-7xl px-4 pb-20 pt-4 sm:px-6 lg:px-8">
        <div class="rounded-3xl bg-ocean-600 px-6 py-12 text-center text-white sm:px-12">
            <h2 class="text-2xl font-bold sm:text-3xl">Tertarik bekerja sama?</h2>
            <p class="mx-auto mt-3 max-w-xl text-ocean-50">Kami terbuka untuk kolaborasi mitra usaha dan dukungan pemerintah desa. Hubungi kami melalui halaman kontak.</p>
            <a href="{{ route('contact') }}" class="btn mt-6 bg-white dark:bg-slate-900 text-ocean-800 hover:bg-ocean-50">
                <i data-lucide="mail" class="h-4 w-4"></i> Hubungi Kami
            </a>
        </div>
    </section>
@endsection

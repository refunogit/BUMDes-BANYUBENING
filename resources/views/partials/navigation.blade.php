@php
    $siteName = setting('site_name', '');
    $logoUrl = setting('logo') ? FileUpload::url(setting('logo')) : null;

    // Menu dikelompokkan: [label, url|null, key-group, ikon, children[]]
    $menu = [
        ['Beranda', route('home'), 'home', null],
        ['Profil', null, 'profil', [
            ['Tentang Kami', route('about'), 'about'],
            ['Dokumen Publik', route('documents.index'), 'documents'],
        ]],
        ['Layanan', null, 'units', [
            ['Unit Usaha', route('units.index'), 'units'],
            ['Katalog Produk', route('products.index'), 'products'],
            ['Pembayaran Listrik', route('electricity.check'), 'electricity'],
            ['Layanan & FAQ', route('services.index'), 'services'],
        ]],
        ['Informasi', null, 'posts', [
            ['Berita & Kegiatan', route('posts.index'), 'posts'],
            ['Galeri', route('gallery.index'), 'gallery'],
            ['Infografis', route('statistics.index'), 'statistics'],
        ]],
        ['Pengaduan', route('complaints.create'), 'complaints', null],
        ['Kontak', route('contact'), 'contact', null],
    ];
    $currentRoute = request()->route()->getName() ?? '';
    $currentPrefix = \Illuminate\Support\Str::before($currentRoute, '.');
@endphp

{{-- Top Info Bar: pengumuman penting / jadwal pelayanan (marquee, hover-pause) --}}
@if (setting('info_bar_text'))
    <div class="bg-forest-900 text-forest-50" role="note">
        <div class="marquee max-w-7xl overflow-hidden">
            <span class="py-1.5 text-xs font-medium">
                <i data-lucide="megaphone" class="mr-1.5 inline h-3.5 w-3.5 align-[-2px]" aria-hidden="true"></i>
                {{ setting('info_bar_text') }}
            </span>
        </div>
    </div>
@endif

{{-- Sticky header glassmorphism --}}
<header class="sticky top-0 z-50 border-b border-slate-200/70 bg-white/85 backdrop-blur-md transition-all duration-300 dark:border-slate-700/70 dark:bg-slate-900/85">
    <nav class="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8" aria-label="Navigasi utama">
        <a href="{{ route('home') }}" class="flex shrink-0 items-center gap-2.5">
            {{-- Logo tanpa bingkai: WAJIB diunggah Super Admin; bila belum ada, tampil ikon placeholder tanpa nama --}}
            @if ($logoUrl)
                <img src="{{ $logoUrl }}" alt="Logo {{ $siteName }}" class="h-11 w-auto max-w-56 object-contain object-left">
            @else
                <span class="flex h-10 w-10 items-center justify-center rounded-xl bg-forest-100 text-forest-700 dark:bg-slate-800 dark:text-emerald-400" aria-hidden="true">
                    <i data-lucide="sprout" class="h-6 w-6"></i>
                </span>
            @endif
            @if ($siteName) <span class="sr-only">{{ $siteName }}</span> @endif
        </a>

        {{-- Menu desktop: dropdown dengan hover halus --}}
        <ul class="hidden items-stretch gap-0.5 self-stretch lg:flex">
            @foreach ($menu as [$label, $url, $key, $children])
                <li class="group relative flex items-stretch" x-data="{ open: false }" @mouseleave="open = false">
                    @if ($children)
                        <button type="button" @mouseenter="open = true" @focusin="open = true" :aria-expanded="open"
                                @click="open = !open"
                                class="flex items-center gap-1 border-b-2 px-2.5 text-sm font-semibold transition-colors {{ in_array($currentPrefix, collect($children)->pluck(2)->all()) ? 'border-forest-600 text-forest-700 dark:text-emerald-400' : 'border-transparent text-ink-700 dark:text-slate-200 hover:text-forest-700 dark:text-slate-200 dark:hover:text-emerald-400' }}">
                            {{ $label }}
                            <i data-lucide="chevron-down" class="h-3.5 w-3.5 transition-transform duration-300" :class="open && 'rotate-180'" aria-hidden="true"></i>
                        </button>
                        <div x-show="open" x-cloak x-transition.opacity.duration.200ms
                             class="absolute left-0 top-full z-50 w-56 pt-1"
                             @mouseenter="open = true">
                            <ul class="overflow-hidden rounded-xl border border-clay-200 dark:border-slate-700 bg-white dark:bg-slate-900 p-1.5 shadow-xl dark:border-slate-700 dark:bg-slate-800">
                                @foreach ($children as [$cLabel, $cUrl, $cKey])
                                    <li>
                                        <a href="{{ $cUrl }}" @click="open = false"
                                           class="flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-semibold transition-colors {{ $currentRoute === $cKey ? 'bg-emerald-50 text-emerald-800 dark:bg-slate-700 dark:text-emerald-400' : 'text-ink-700 dark:text-slate-200 hover:bg-forest-50 hover:text-forest-800 dark:text-slate-200 dark:hover:bg-slate-700' }}">
                                            {{ $cLabel }}
                                        </a>
                                    </li>
                                @endforeach
                            </ul>
                        </div>
                    @else
                        <a href="{{ $url }}"
                           @if ($currentRoute === $key) aria-current="page" @endif
                           class="flex items-center border-b-2 px-2.5 text-sm font-semibold transition-colors {{ ($currentRoute === $key) ? 'border-forest-600 text-forest-700 dark:text-emerald-400' : 'border-transparent text-ink-700 dark:text-slate-200 hover:text-forest-700 dark:text-slate-200 dark:hover:text-emerald-400' }}">
                            {{ $label }}
                        </a>
                    @endif
                </li>
            @endforeach
        </ul>

        <div class="flex items-center gap-2">
            {{-- Sakelar gelap/terang (tersimpan di perangkat pengunjung) --}}
            <button type="button" x-data="themeToggle" @click="toggle()" class="btn-ghost btn-sm" :aria-label="dark ? 'Aktifkan mode terang' : 'Aktifkan mode gelap'">
                <i data-lucide="sun" class="hidden h-5 w-5 dark:block" aria-hidden="true"></i>
                <i data-lucide="moon" class="h-5 w-5 dark:hidden" aria-hidden="true"></i>
                <span class="sr-only">Mode gelap/terang</span>
            </button>
            <a href="{{ route('complaints.create') }}" class="btn-primary btn-sm hidden sm:inline-flex" title="Sampaikan pengaduan atau aspirasi">
                <i data-lucide="megaphone" class="h-4 w-4" aria-hidden="true"></i> Pengaduan
            </a>
            <a href="{{ route('login') }}" class="btn-ghost btn-sm hidden sm:inline-flex">Masuk</a>
            <button type="button" class="btn-ghost btn-sm lg:hidden" x-data="{ open: false }" @click="open = !open" :aria-expanded="open" aria-controls="menu-mobile">
                <i data-lucide="menu" class="h-6 w-6" aria-hidden="true"></i>
                <span class="sr-only">Buka menu</span>
            </button>
        </div>
    </nav>

    {{-- Menu mobile: akordeon per kelompok --}}
    <div id="menu-mobile" class="border-t border-clay-200 dark:border-slate-700 bg-white dark:bg-slate-900 lg:hidden dark:border-slate-700 dark:bg-slate-900" x-data="{ open: false, sub: null }" x-show="open" x-cloak>
        <ul class="mx-auto max-w-7xl space-y-1 px-4 py-3 sm:px-6">
            @foreach ($menu as [$label, $url, $key, $children])
                @if ($children)
                    <li>
                        <button type="button" class="flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-sm font-semibold text-ink-700 dark:text-slate-200 hover:bg-forest-50 dark:text-slate-200 dark:hover:bg-slate-800" @click="sub = sub === '{{ $key }}' ? null : '{{ $key }}'" :aria-expanded="sub === '{{ $key }}'">
                            {{ $label }}
                            <i data-lucide="chevron-down" class="h-4 w-4 transition-transform" :class="sub === '{{ $key }}' && 'rotate-180'" aria-hidden="true"></i>
                        </button>
                        <div x-show="sub === '{{ $key }}'" x-collapse x-cloak>
                            <ul class="ml-3 space-y-1 border-l-2 border-forest-100 pl-3 dark:border-slate-700">
                                @foreach ($children as [$cLabel, $cUrl, $cKey])
                                    <li><a href="{{ $cUrl }}" class="block rounded-lg px-3 py-2 text-sm text-ink-700 dark:text-slate-200 hover:bg-forest-50 dark:text-slate-300 dark:hover:bg-slate-800" @click="open = false">{{ $cLabel }}</a></li>
                                @endforeach
                            </ul>
                        </div>
                    </li>
                @else
                    <li>
                        <a href="{{ $url }}" class="block rounded-lg px-3 py-2.5 text-sm font-semibold text-ink-700 dark:text-slate-200 hover:bg-forest-50 hover:text-forest-800 dark:text-slate-200 dark:hover:bg-slate-800" @click="open = false">
                            {{ $label }}
                        </a>
                    </li>
                @endif
            @endforeach
            <li>
                <a href="{{ route('login') }}" class="block rounded-lg px-3 py-2.5 text-sm font-semibold text-ink-500 hover:bg-clay-100 dark:text-slate-400 dark:hover:bg-slate-800" @click="open = false">Masuk pengelola</a>
            </li>
        </ul>
    </div>

    {{-- Running text pengumuman di bawah navbar (isi diatur admin) --}}
    @if ($tickerText ?? setting('ticker_text'))
        <div class="border-t border-emerald-100 bg-emerald-50/70 dark:border-slate-700 dark:bg-slate-800" role="note">
            <div class="marquee max-w-7xl overflow-hidden">
                <span class="flex items-center gap-2 py-2 text-xs font-semibold text-forest-800 dark:text-emerald-300">
                    <i data-lucide="radio" class="h-3.5 w-3.5 shrink-0" aria-hidden="true"></i>
                    {{ $tickerText ?? setting('ticker_text') }}
                </span>
            </div>
        </div>
    @endif
</header>

<style>[x-cloak]{display:none!important}</style>

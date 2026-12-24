@php
    $siteName = setting('site_name', 'BUMDes BANYU BENING');
    $navItems = [
        ['Beranda', route('home'), 'home'],
        ['Tentang', route('about'), 'about'],
        ['Unit Usaha', route('units.index'), 'units'],
        ['Produk', route('products.index'), 'products'],
        ['Informasi', route('posts.index'), 'posts'],
        ['Galeri', route('gallery.index'), 'gallery'],
        ['Infografis', route('statistics.index'), 'statistics'],
        ['Kontak', route('contact'), 'contact'],
    ];
    $currentRoute = request()->route()->getName() ?? '';
    $currentPrefix = \Illuminate\Support\Str::before($currentRoute, '.');
@endphp

<header class="sticky top-0 z-40 border-b border-clay-200 bg-white/95 backdrop-blur">
    <nav class="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8" aria-label="Navigasi utama">
        <a href="{{ route('home') }}" class="flex items-center gap-2.5 font-bold text-forest-800">
            @if (setting('logo'))
                <img src="{{ FileUpload::url(setting('logo')) }}" alt="Logo {{ $siteName }}" class="h-9 w-9 rounded-lg object-contain">
            @else
                <span class="flex h-9 w-9 items-center justify-center rounded-lg bg-forest-700 text-white" aria-hidden="true">
                    <i data-lucide="sprout" class="h-5 w-5"></i>
                </span>
            @endif
            <span class="max-w-52 truncate text-sm uppercase tracking-wide sm:text-base">{{ $siteName }}</span>
        </a>

        <ul class="hidden items-center gap-1 lg:flex">
            @foreach ($navItems as [$label, $url, $key])
                <li>
                    <a href="{{ $url }}"
                       @if ($currentRoute === $key || $currentPrefix === $key) aria-current="page" @endif
                       class="rounded-lg px-3 py-2 text-sm font-semibold transition-colors hover:bg-forest-50 hover:text-forest-800 {{ ($currentRoute === $key || $currentPrefix === $key) ? 'bg-forest-50 text-forest-800' : 'text-ink-700' }}">
                        {{ $label }}
                    </a>
                </li>
            @endforeach
        </ul>

        <div class="flex items-center gap-2">
            <a href="{{ route('products.index') }}" class="btn-primary btn-sm hidden sm:inline-flex" title="Lihat katalog produk">
                <i data-lucide="store" class="h-4 w-4" aria-hidden="true"></i> Katalog
            </a>
            <a href="{{ route('login') }}" class="btn-ghost btn-sm hidden sm:inline-flex">Masuk</a>
            <button type="button" class="btn-ghost lg:hidden" x-data="{ open: false }" @click="open = !open" :aria-expanded="open" aria-controls="menu-mobile">
                <i data-lucide="menu" class="h-6 w-6" aria-hidden="true"></i>
                <span class="sr-only">Buka menu</span>
            </button>
        </div>
    </nav>

    {{-- Menu mobile --}}
    <div id="menu-mobile" class="border-t border-clay-200 bg-white lg:hidden" x-data="{ open: false }" :class="!open && 'hidden'">
        <ul class="mx-auto max-w-7xl space-y-1 px-4 py-3 sm:px-6">
            @foreach ($navItems as [$label, $url, $key])
                <li>
                    <a href="{{ $url }}" class="block rounded-lg px-3 py-2.5 text-sm font-semibold text-ink-700 hover:bg-forest-50 hover:text-forest-800" @click="open = false">
                        {{ $label }}
                    </a>
                </li>
            @endforeach
            <li>
                <a href="{{ route('login') }}" class="block rounded-lg px-3 py-2.5 text-sm font-semibold text-ink-500 hover:bg-clay-100" @click="open = false">Masuk pengelola</a>
            </li>
        </ul>
    </div>
</header>

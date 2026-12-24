<!DOCTYPE html>
<html lang="id" class="min-h-full">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="csrf-token" content="{{ csrf_token() }}">
    <title>@yield('title', 'Dashboard') | Panel Admin</title>
    @vite(['resources/css/app.css', 'resources/js/app.js'])
</head>
<body class="min-h-full bg-clay-50" x-data="{ sidebarOpen: false }">
    <div class="flex min-h-full">
        {{-- Sidebar: laci geser (slide-over drawer) di HP, tetap di desktop --}}
        <aside id="sidebar" class="fixed inset-y-0 left-0 z-40 w-64 -translate-x-full border-r border-clay-200 bg-white transition-transform duration-300 lg:translate-x-0"
               :class="sidebarOpen && '!translate-x-0'" aria-label="Menu admin">
            <div class="flex h-16 items-center gap-2.5 border-b border-clay-200 px-5">
                <span class="flex h-9 w-9 items-center justify-center rounded-lg bg-forest-700 text-white" aria-hidden="true">
                    <i data-lucide="sprout" class="h-5 w-5"></i>
                </span>
                <div class="leading-tight">
                    <p class="font-heading text-sm font-bold">Panel Admin</p>
                    <p class="text-xs text-ink-500">{{ setting('site_name', 'BUMDes') }}</p>
                </div>
            </div>

            <nav class="space-y-1 overflow-y-auto px-3 py-4 text-sm" aria-label="Navigasi admin">
                @php
                    $menu = [
                        ['dashboard', 'layout-dashboard', 'Dashboard', ['admin.dashboard']],
                        ['complaints.index', 'megaphone', 'Pengaduan', ['admin.complaints.*']],
                        ['posts.index', 'newspaper', 'Berita & Informasi', ['admin.posts.*']],
                        ['units.index', 'store', 'Unit Usaha', ['admin.units.*', 'admin.unit-categories.index']],
                        ['products.index', 'package', 'Katalog Produk', ['admin.products.*']],
                        ['faqs.index', 'life-buoy', 'Layanan & FAQ', ['admin.faqs.*']],
                        ['statistics.index', 'bar-chart-3', 'Statistik', ['admin.statistics.*']],
                        ['village-statistics.index', 'trending-up', 'Angka Transparansi', ['admin.village-statistics.*']],
                        ['gallery.index', 'images', 'Galeri', ['admin.gallery.*']],
                        ['documents.index', 'file-text', 'Dokumen', ['admin.documents.*']],
                        ['staff.index', 'users', 'Pengurus', ['admin.staff.*']],
                        ['messages.index', 'inbox', 'Pesan', ['admin.messages.*']],
                    ];
                    $sysMenu = [
                        ['users.index', 'user-cog', 'Pengguna', ['admin.users.*']],
                        ['settings.index', 'settings', 'Pengaturan', ['admin.settings.index']],
                        ['audit-logs.index', 'scroll-text', 'Log Audit', ['admin.audit-logs.index']],
                    ];
                    $routeName = request()->route()->getName() ?? '';
                    $isActive = fn (array $patterns) => collect($patterns)->some(fn ($p) => str_contains($p, '*') ? str_starts_with($routeName, rtrim($p, '*')) : $routeName === $p);
                @endphp

                @foreach ($menu as [$route, $icon, $label, $patterns])
                    <a href="{{ route($route) }}"
                       @if ($isActive($patterns)) aria-current="page" @endif
                       class="flex items-center gap-3 rounded-l-lg px-3 py-2 font-semibold transition-colors {{ $isActive($patterns) ? 'border-r-4 border-forest-600 bg-emerald-50 text-emerald-700' : 'text-ink-700 hover:bg-clay-100' }}">
                        <i data-lucide="{{ $icon }}" class="h-4.5 w-4.5 shrink-0"></i>
                        {{ $label }}
                        @if ($route === 'messages.index' && ($unreadCount ?? 0) > 0)
                            <span class="ml-auto rounded-full bg-red-600 px-2 py-0.5 text-xs font-bold text-white">{{ $unreadCount }}</span>
                        @endif
                        @if ($route === 'statistics.index' && ($pendingCount ?? 0) > 0)
                            <span class="ml-auto rounded-full bg-amber-500 px-2 py-0.5 text-xs font-bold text-forest-950">{{ $pendingCount }}</span>
                        @endif
                        @if ($route === 'complaints.index' && ($pendingComplaints ?? 0) > 0)
                            <span class="ml-auto rounded-full bg-amber-500 px-2 py-0.5 text-xs font-bold text-forest-950">{{ $pendingComplaints }}</span>
                        @endif
                    </a>
                @endforeach

                @if (auth()->user()?->isAdmin())
                    <p class="px-3 pb-1 pt-5 text-xs font-bold uppercase tracking-wider text-ink-500">Sistem</p>
                    @foreach ($sysMenu as [$route, $icon, $label, $patterns])
                        <a href="{{ route($route) }}"
                           @if ($isActive($patterns)) aria-current="page" @endif
                           class="flex items-center gap-3 rounded-l-lg px-3 py-2 font-semibold transition-colors {{ $isActive($patterns) ? 'border-r-4 border-forest-600 bg-emerald-50 text-emerald-700' : 'text-ink-700 hover:bg-clay-100' }}">
                            <i data-lucide="{{ $icon }}" class="h-4.5 w-4.5 shrink-0"></i>
                            {{ $label }}
                        </a>
                    @endforeach
                @endif
            </nav>

            <div class="border-t border-clay-200 px-3 py-3">
                <a href="{{ route('home') }}" class="flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-semibold text-ink-700 hover:bg-clay-100">
                    <i data-lucide="external-link" class="h-4 w-4"></i> Lihat Website
                </a>
            </div>
        </aside>

        {{-- Overlay mobile --}}
        <div class="fixed inset-0 z-30 bg-slate-900/40 lg:hidden" x-show="sidebarOpen" x-cloak @click="sidebarOpen = false" aria-hidden="true"></div>

        {{-- Konten --}}
        <div class="flex min-w-0 flex-1 flex-col lg:pl-64">
            <header class="sticky top-0 z-20 flex h-16 items-center justify-between gap-4 border-b border-clay-200 bg-white/85 px-4 backdrop-blur-md sm:px-6">
                <button type="button" class="btn-ghost btn-sm lg:hidden" @click="sidebarOpen = !sidebarOpen" aria-controls="sidebar" :aria-expanded="sidebarOpen">
                    <i data-lucide="menu" class="h-6 w-6"></i><span class="sr-only">Menu</span>
                </button>

                <div class="ml-auto flex items-center gap-3" x-data="{ open: false }">
                    <span class="hidden text-right sm:block">
                        <span class="block text-sm font-bold">{{ auth()->user()?->name }}</span>
                        <span class="block text-xs text-ink-500">{{ auth()->user()?->roleLabel() }}</span>
                    </span>
                    <button type="button" class="flex h-11 w-11 items-center justify-center rounded-full bg-emerald-50 font-heading text-sm font-bold text-emerald-700" @click="open = !open" aria-haspopup="true" :aria-expanded="open">
                        {{ mb_substr(auth()->user()?->name ?? '?', 0, 1) }}
                        <span class="sr-only">Menu akun</span>
                    </button>
                    <div x-show="open" x-cloak @click.outside="open = false" class="absolute right-4 top-14 w-44 rounded-xl border border-clay-200 bg-white p-1.5 shadow-lg" role="menu">
                        <a href="{{ route('admin.profile') }}" class="block rounded-lg px-3 py-2 text-sm font-semibold hover:bg-emerald-50" role="menuitem">Profil & Password</a>
                        <form method="POST" action="{{ route('logout') }}" role="menuitem">
                            @csrf
                            <button type="submit" class="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm font-semibold text-red-700 hover:bg-red-50">
                                <i data-lucide="log-out" class="h-4 w-4"></i> Keluar
                            </button>
                        </form>
                    </div>
                </div>
            </header>

            <main class="flex-1 p-4 sm:p-6 lg:p-8">
                @yield('content')
            </main>
        </div>
    </div>

    {{-- Toast notification: geser dari kanan atas, hilang otomatis 4 detik --}}
    @if (session('status'))
        <div class="fixed right-5 top-5 z-50 flex items-center gap-3 rounded-xl border border-forest-200 bg-white px-4 py-3 shadow-lg animate-toast-in"
             x-data="{ show: true }" x-show="show" x-init="setTimeout(() => show = false, 4000)" role="status">
            <span class="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-forest-100 text-forest-700">
                <i data-lucide="check" class="h-4 w-4" aria-hidden="true"></i>
            </span>
            <p class="text-sm font-semibold text-ink-700">{{ session('status') }}</p>
            <button type="button" @click="show = false" class="btn-ghost btn-sm" aria-label="Tutup notifikasi">
                <i data-lucide="x" class="h-4 w-4"></i>
            </button>
        </div>
    @endif

    {{-- Button loading state: anti double-submit saat koneksi desa lambat --}}
    <script>
        document.addEventListener('submit', (event) => {
            const form = event.target;
            if (form.dataset.loadingLocked === 'true') return;
            form.dataset.loadingLocked = 'true';

            form.querySelectorAll('button[type="submit"]').forEach((button) => {
                if (button.dataset.noLoading === 'true') return;
                button.disabled = true;
                button.dataset.originalHtml = button.innerHTML;
                button.innerHTML = '<svg class="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none" aria-hidden="true"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 0 1 8-8v4a4 4 0 0 0-4 4H4z"></path></svg> Menyimpan...';
            });
        }, true);
    </script>

    @yield('scripts')
    <style>[x-cloak]{display:none!important}</style>
</body>
</html>

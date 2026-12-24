<!DOCTYPE html>
<html lang="id" class="min-h-full">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="csrf-token" content="{{ csrf_token() }}">
    <title>@yield('title', 'Dashboard') | Panel Admin</title>
    @vite(['resources/css/app.css', 'resources/js/app.js'])
</head>
<body class="min-h-full bg-clay-100" x-data="{ sidebarOpen: false }">
    <div class="flex min-h-full">
        {{-- Sidebar --}}
        <aside id="sidebar" class="fixed inset-y-0 left-0 z-40 w-64 -translate-x-full border-r border-forest-800 bg-forest-900 text-forest-50 transition-transform lg:translate-x-0"
               :class="sidebarOpen && '!translate-x-0'" aria-label="Menu admin">
            <div class="flex h-16 items-center gap-2.5 border-b border-forest-800 px-5">
                <span class="flex h-9 w-9 items-center justify-center rounded-lg bg-forest-700 text-white" aria-hidden="true">
                    <i data-lucide="sprout" class="h-5 w-5"></i>
                </span>
                <div class="leading-tight">
                    <p class="text-sm font-bold">Panel Admin</p>
                    <p class="text-xs text-forest-200">{{ setting('site_name', 'BUMDes') }}</p>
                </div>
            </div>

            <nav class="space-y-1 overflow-y-auto px-3 py-4 text-sm" aria-label="Navigasi admin">
                @php
                    $menu = [
                        ['dashboard', 'layout-dashboard', 'Dashboard', ['admin.dashboard']],
                        ['posts.index', 'newspaper', 'Berita & Informasi', ['admin.posts.*']],
                        ['units.index', 'store', 'Unit Usaha', ['admin.units.*', 'admin.unit-categories.index']],
                        ['products.index', 'package', 'Katalog Produk', ['admin.products.*']],
                        ['statistics.index', 'bar-chart-3', 'Statistik', ['admin.statistics.*']],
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
                       class="flex items-center gap-3 rounded-lg px-3 py-2 font-semibold transition-colors {{ $isActive($patterns) ? 'bg-forest-700 text-white' : 'text-forest-100 hover:bg-forest-800' }}">
                        <i data-lucide="{{ $icon }}" class="h-4.5 w-4.5 shrink-0"></i>
                        {{ $label }}
                        @if ($route === 'messages.index' && ($unreadCount ?? 0) > 0)
                            <span class="ml-auto rounded-full bg-red-600 px-2 py-0.5 text-xs font-bold text-white">{{ $unreadCount }}</span>
                        @endif
                        @if ($route === 'statistics.index' && ($pendingCount ?? 0) > 0)
                            <span class="ml-auto rounded-full bg-amber-500 px-2 py-0.5 text-xs font-bold text-forest-950">{{ $pendingCount }}</span>
                        @endif
                    </a>
                @endforeach

                @if (auth()->user()?->isAdmin())
                    <p class="px-3 pb-1 pt-5 text-xs font-bold uppercase tracking-wider text-forest-300">Sistem</p>
                    @foreach ($sysMenu as [$route, $icon, $label, $patterns])
                        <a href="{{ route($route) }}"
                           @if ($isActive($patterns)) aria-current="page" @endif
                           class="flex items-center gap-3 rounded-lg px-3 py-2 font-semibold transition-colors {{ $isActive($patterns) ? 'bg-forest-700 text-white' : 'text-forest-100 hover:bg-forest-800' }}">
                            <i data-lucide="{{ $icon }}" class="h-4.5 w-4.5 shrink-0"></i>
                            {{ $label }}
                        </a>
                    @endforeach
                @endif
            </nav>

            <div class="border-t border-forest-800 px-3 py-3">
                <a href="{{ route('home') }}" class="flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-semibold text-forest-100 hover:bg-forest-800">
                    <i data-lucide="external-link" class="h-4 w-4"></i> Lihat Website
                </a>
            </div>
        </aside>

        {{-- Overlay mobile --}}
        <div class="fixed inset-0 z-30 bg-black/40 lg:hidden" x-show="sidebarOpen" x-cloak @click="sidebarOpen = false" aria-hidden="true"></div>

        {{-- Konten --}}
        <div class="flex min-w-0 flex-1 flex-col lg:pl-64">
            <header class="sticky top-0 z-20 flex h-16 items-center justify-between gap-4 border-b border-clay-200 bg-white px-4 sm:px-6">
                <button type="button" class="btn-ghost lg:hidden" @click="sidebarOpen = !sidebarOpen" aria-controls="sidebar" :aria-expanded="sidebarOpen">
                    <i data-lucide="menu" class="h-6 w-6"></i><span class="sr-only">Menu</span>
                </button>

                <div class="ml-auto flex items-center gap-3" x-data="{ open: false }">
                    <span class="hidden text-right sm:block">
                        <span class="block text-sm font-bold">{{ auth()->user()?->name }}</span>
                        <span class="block text-xs text-ink-500">{{ auth()->user()?->roleLabel() }}</span>
                    </span>
                    <button type="button" class="flex h-9 w-9 items-center justify-center rounded-full bg-forest-100 text-sm font-bold text-forest-800" @click="open = !open" aria-haspopup="true" :aria-expanded="open">
                        {{ mb_substr(auth()->user()?->name ?? '?', 0, 1) }}
                        <span class="sr-only">Menu akun</span>
                    </button>
                    <div x-show="open" x-cloak @click.outside="open = false" class="absolute right-4 top-14 w-44 rounded-xl border border-clay-200 bg-white p-1.5 shadow-lg" role="menu">
                        <a href="{{ route('admin.profile') }}" class="block rounded-lg px-3 py-2 text-sm font-semibold hover:bg-forest-50" role="menuitem">Profil & Password</a>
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
                @if (session('status'))
                    <div class="mb-6 rounded-xl border border-forest-200 bg-forest-50 px-4 py-3 text-sm font-semibold text-forest-900" role="status">{{ session('status') }}</div>
                @endif
                @if ($errors->any())
                    <div class="mb-6 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800" role="alert">
                        <p class="font-bold">Periksa kembali input Anda:</p>
                        <ul class="mt-1 list-disc pl-5">
                            @foreach ($errors->all() as $error)
                                <li>{{ $error }}</li>
                            @endforeach
                        </ul>
                    </div>
                @endif
                @yield('content')
            </main>
        </div>
    </div>

    @yield('scripts')
    <style>[x-cloak]{display:none!important}</style>
</body>
</html>

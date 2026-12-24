<!DOCTYPE html>
<html lang="id" class="min-h-full">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="csrf-token" content="{{ csrf_token() }}">
    <title>@yield('title', 'Beranda')@if (setting('site_name')) | {{ setting('site_name') }}@endif</title>
    <meta name="description" content="@yield('meta_description', setting('seo_description', 'Website profil resmi BUMDes.'))">
    {{-- Favicon WAJIB diunggah Super Admin; bila belum, tab tanpa ikon khusus --}}
    @if (setting('favicon'))
        @php($favicon = FileUpload::url(setting('favicon')))
        <link rel="icon" href="{{ $favicon }}" type="image/png">
        <link rel="apple-touch-icon" href="{{ $favicon }}">
    @endif
    {{-- Mode gelap/terang: terapkan sebelum render agar tidak berkedip --}}
    <script>
        (function () {
            var theme = localStorage.getItem('bumdes-theme');
            if (theme === 'dark' || (theme === null && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
                document.documentElement.classList.add('dark');
            }
        })();
    </script>
    @vite(['resources/css/app.css', 'resources/js/app.js'])
</head>
<body class="flex min-h-full flex-col bg-white dark:bg-slate-900 text-ink-900 dark:bg-slate-950 dark:text-slate-100">
    @include('partials.navigation')

    {{-- Banner tema hari besar otomatis (Tahun Baru / Idul Fitri / Kemerdekaan) --}}
    @include('partials.seasonal-banner')

    <main id="konten-utama" class="flex-1">
        @if (session('status'))
            <div class="mx-auto max-w-7xl px-4 pt-6 sm:px-6 lg:px-8">
                <div class="rounded-xl border border-forest-200 bg-forest-50 px-4 py-3 text-sm text-forest-900" role="status">
                    {{ session('status') }}
                </div>
            </div>
        @endif
        @yield('content')
    </main>

    @include('partials.footer')

    @include('partials.floating-actions')

    @stack('scripts')
</body>
</html>

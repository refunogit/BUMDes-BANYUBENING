<!DOCTYPE html>
<html lang="id" class="min-h-full">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="csrf-token" content="{{ csrf_token() }}">
    <title>@yield('title', 'Beranda') | {{ setting('site_name', 'BUMDes BANYU BENING') }}</title>
    <meta name="description" content="@yield('meta_description', setting('seo_description', 'Website profil resmi BUMDes BANYU BENING.'))">
    <link rel="icon" href="{{ FileUpload::url(setting('logo')) ?? '/favicon.svg' }}" type="image/svg+xml">
    @vite(['resources/css/app.css', 'resources/js/app.js'])
</head>
<body class="flex min-h-full flex-col">
    @include('partials.navigation')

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

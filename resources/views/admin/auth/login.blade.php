<!DOCTYPE html>
<html lang="id" class="min-h-full">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Masuk | Panel Admin {{ setting('site_name', 'BUMDes') }}</title>
    @vite(['resources/css/app.css', 'resources/js/app.js'])
</head>
<body class="flex min-h-full items-center justify-center bg-forest-900 px-4 py-12">
    <div class="w-full max-w-md">
        <div class="mb-8 text-center text-white">
            <span class="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-forest-700" aria-hidden="true">
                <i data-lucide="sprout" class="h-7 w-7"></i>
            </span>
            <h1 class="mt-4 text-2xl font-extrabold">Panel Pengelola</h1>
            <p class="mt-1 text-sm text-forest-200">{{ setting('site_name', 'BUMDes BANYU BENING') }}</p>
        </div>

        <div class="card p-6 sm:p-8">
            @if (session('status'))
                <div class="mb-5 rounded-xl border border-forest-200 bg-forest-50 px-4 py-3 text-sm font-semibold text-forest-900" role="status">{{ session('status') }}</div>
            @endif

            @if ($errors->any())
                <div class="mb-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-800" role="alert">
                    @foreach ($errors->all() as $error)
                        <p>{{ $error }}</p>
                    @endforeach
                </div>
            @endif

            <form method="POST" action="{{ route('login.attempt') }}" class="space-y-5">
                @csrf
                <div>
                    <label for="identity" class="label">Email atau Username</label>
                    <input id="identity" name="identity" type="text" value="{{ old('identity') }}" required maxlength="150" autocomplete="username" autofocus class="input" aria-required="true">
                </div>
                <div>
                    <label for="password" class="label">Password</label>
                    <input id="password" name="password" type="password" required maxlength="64" autocomplete="current-password" class="input" aria-required="true">
                </div>
                <label class="flex items-center gap-2 text-sm font-semibold text-ink-700">
                    <input type="checkbox" name="remember" value="1" class="h-4 w-4 rounded border-clay-300 text-forest-700 focus:ring-forest-300">
                    Ingat saya di perangkat ini
                </label>
                <button type="submit" class="btn-primary w-full"><i data-lucide="log-in" class="h-4 w-4"></i> Masuk</button>
            </form>

            <p class="mt-6 text-center text-xs text-ink-500">
                Tidak ada pendaftaran mandiri. Akun dibuat oleh administrator melalui perintah CLI <code class="rounded bg-clay-100 px-1 py-0.5">php artisan bumdes:admin</code>.
            </p>
        </div>

        <p class="mt-6 text-center text-sm">
            <a href="{{ route('home') }}" class="font-semibold text-forest-100 hover:underline underline-offset-2">&larr; Kembali ke website publik</a>
        </p>
    </div>
</body>
</html>

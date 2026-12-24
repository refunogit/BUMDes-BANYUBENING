{{--
    Halaman login Panel Pengelola (Super Admin) — desain profesional layar terbagi:
    panel kiri = identitas & keunggulan sistem, panel kanan = formulir masuk.
    - Tanpa pendaftaran mandiri; akun dibuat via `php artisan bumdes:admin`.
    - Rate limit 5 percobaan/menit (IP + identitas), pesan kesalahan generik.
    - Nama situs & logo tampil bila sudah diatur Super Admin di Pengaturan.
--}}
<!DOCTYPE html>
<html lang="id" class="min-h-full">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="robots" content="noindex, nofollow">
    <title>Masuk — Panel Pengelola@if (setting('site_name')) · {{ setting('site_name') }}@endif</title>
    @vite(['resources/css/app.css', 'resources/js/app.js'])
</head>
<body class="min-h-full bg-slate-100 dark:bg-slate-950">
    <div class="flex min-h-screen">
        {{-- ===== Panel kiri: identitas & keunggulan (disembunyikan di HP) ===== --}}
        <aside class="relative hidden w-1/2 overflow-hidden bg-forest-900 text-white lg:flex lg:flex-col lg:justify-between" aria-hidden="true">
            {{-- Ornamen latar --}}
            <div class="pointer-events-none absolute inset-0 opacity-25">
                <svg class="absolute -left-24 -top-24 h-96 w-96" viewBox="0 0 200 200" fill="currentColor"><circle cx="100" cy="100" r="90"/></svg>
                <svg class="absolute -bottom-32 -right-24 h-[28rem] w-[28rem]" viewBox="0 0 200 200" fill="currentColor"><circle cx="100" cy="100" r="90"/></svg>
                <svg class="absolute left-1/3 top-1/2 h-64 w-64" viewBox="0 0 200 200" fill="currentColor"><circle cx="100" cy="100" r="90"/></svg>
            </div>

            <div class="relative px-12 pt-12">
                @if (setting('logo'))
                    <img src="{{ FileUpload::url(setting('logo')) }}" alt="" class="h-14 w-auto max-w-56 object-contain object-left">
                @else
                    <span class="flex h-14 w-14 items-center justify-center rounded-2xl bg-white/10 ring-1 ring-white/25">
                        <i data-lucide="sprout" class="h-8 w-8"></i>
                    </span>
                @endif
                <h1 class="mt-8 font-heading text-4xl font-extrabold leading-tight tracking-tight">
                    Panel Pengelola<br><span class="text-emerald-300">BUMDes</span>
                </h1>
                @if (setting('site_name'))
                    <p class="mt-3 text-lg font-semibold text-forest-100">{{ setting('site_name') }}</p>
                @endif
                <p class="mt-4 max-w-md text-base leading-relaxed text-forest-100/80">
                    Satu pintu kendali untuk seluruh website: konten, layanan warga, keuangan,
                    dan pengaturan — semua hanya boleh diubah oleh Super Admin.
                </p>
            </div>

            <ul class="relative space-y-5 px-12 text-base">
                <li class="flex items-start gap-3">
                    <span class="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-white/10 ring-1 ring-white/20"><i data-lucide="shield-check" class="h-5 w-5 text-emerald-300"></i></span>
                    <div><p class="font-bold">Keamanan berlapis</p><p class="text-sm text-forest-100/70">Pembatasan percobaan masuk, password wajib diganti, log audit semua aktivitas.</p></div>
                </li>
                <li class="flex items-start gap-3">
                    <span class="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-white/10 ring-1 ring-white/20"><i data-lucide="layout-dashboard" class="h-5 w-5 text-emerald-300"></i></span>
                    <div><p class="font-bold">Kelola tanpa coding</p><p class="text-sm text-forest-100/70">Berita, galeri, katalog loket, tagihan listrik, laporan keuangan — tinggal isi formulir.</p></div>
                </li>
                <li class="flex items-start gap-3">
                    <span class="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-white/10 ring-1 ring-white/20"><i data-lucide="lock" class="h-5 w-5 text-emerald-300"></i></span>
                    <div><p class="font-bold">Data warga dijaga</p><p class="text-sm text-forest-100/70">Tagihan listrik privat, sesi terenkripsi, dan unduhan yang hanya bisa dibuka dengan izin.</p></div>
                </li>
            </ul>

            <p class="relative px-12 pb-10 text-xs text-forest-100/50">
                Akses terbatas. Seluruh percobaan masuk dicatat (alamat IP, waktu, hasil).
            </p>
        </aside>

        {{-- ===== Panel kanan: formulir masuk ===== --}}
        <main class="flex w-full flex-col items-center justify-center px-4 py-12 lg:w-1/2">
            <div class="w-full max-w-md">
                {{-- Kop kecil (mobile / kanan) --}}
                <div class="mb-8 text-center">
                    @if (setting('logo'))
                        <img src="{{ FileUpload::url(setting('logo')) }}" alt="" class="mx-auto h-12 w-auto max-w-48 object-contain">
                    @else
                        <span class="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-forest-700 text-white" aria-hidden="true">
                            <i data-lucide="sprout" class="h-7 w-7"></i>
                        </span>
                    @endif
                    <h2 class="mt-4 font-heading text-2xl font-extrabold text-forest-900 dark:text-slate-100">Masuk ke Panel Pengelola</h2>
                    <p class="mt-1 text-sm text-ink-500 dark:text-slate-400">
                        @if (setting('site_name')) {{ setting('site_name') }} @else Khusus Super Admin @endif
                    </p>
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
                            <div class="relative">
                                <i data-lucide="user" class="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-400" aria-hidden="true"></i>
                                <input id="identity" name="identity" type="text" value="{{ old('identity') }}" required maxlength="150" autocomplete="username" autofocus
                                       class="input pl-10" aria-required="true" placeholder="mis. admin@bumdesanda.id">
                            </div>
                        </div>
                        <div>
                            <label for="password" class="label">Password</label>
                            <div class="relative" x-data="{ show: false }">
                                <i data-lucide="key-round" class="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-400" aria-hidden="true"></i>
                                <input id="password" name="password" :type="show ? 'text' : 'password'" required maxlength="64" autocomplete="current-password"
                                       class="input pl-10 pr-12" aria-required="true" placeholder="Password Anda">
                                <button type="button" @click="show = !show" :aria-pressed="show"
                                        class="absolute right-2 top-1/2 -translate-y-1/2 rounded-lg px-2 py-1.5 text-xs font-bold text-forest-700 hover:bg-forest-50 dark:text-emerald-400 dark:hover:bg-slate-800"
                                        aria-label="Lihat sandi">
                                    <span x-show="!show" class="inline-flex items-center gap-1"><i data-lucide="eye" class="h-4 w-4" aria-hidden="true"></i> Lihat</span>
                                    <span x-show="show" x-cloak class="inline-flex items-center gap-1"><i data-lucide="eye-off" class="h-4 w-4" aria-hidden="true"></i> Tutup</span>
                                </button>
                            </div>
                        </div>
                        <div class="flex items-center justify-between">
                            <label class="flex items-center gap-2 text-sm font-semibold text-ink-700 dark:text-slate-300">
                                <input type="checkbox" name="remember" value="1" class="h-4 w-4 rounded border-clay-300 text-forest-700 focus:ring-forest-300">
                                Ingat saya di perangkat ini
                            </label>
                        </div>
                        <button type="submit" class="btn-primary w-full py-3 text-base"><i data-lucide="log-in" class="h-4 w-4"></i> Masuk</button>
                    </form>

                    <div class="mt-6 rounded-xl bg-clay-50 px-4 py-3 text-xs leading-relaxed text-ink-500 dark:bg-slate-800 dark:text-slate-400">
                        <p class="flex items-start gap-2">
                            <i data-lucide="info" class="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true"></i>
                            <span>Tidak ada pendaftaran mandiri. Akun dibuat administrator melalui perintah
                            <code class="rounded bg-white px-1 py-0.5 font-mono dark:bg-slate-900">php artisan bumdes:admin</code>
                            (panduan: README §21).</span>
                        </p>
                    </div>
                </div>

                <p class="mt-6 text-center text-sm">
                    <a href="{{ route('home') }}" class="inline-flex items-center gap-1.5 font-semibold text-forest-700 hover:underline underline-offset-2 dark:text-emerald-400">
                        <i data-lucide="arrow-left" class="h-4 w-4" aria-hidden="true"></i> Kembali ke website publik
                    </a>
                </p>
            </div>
        </main>
    </div>
</body>
</html>

@extends('layouts.app')

@section('title', 'Pengaduan & Aspirasi')
@section('meta_description', 'Sampaikan pengaduan layanan, aspirasi, dan saran Anda dengan nomor tiket yang dapat dilacak.')

@section('content')
    <section class="bg-forest-900 py-14 text-white">
        <div class="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <h1 class="text-3xl font-extrabold sm:text-4xl">Pengaduan &amp; Aspirasi</h1>
            <p class="mt-3 max-w-2xl text-forest-100">Sampaikan pengaduan layanan unit usaha, keluhan, atau saran Anda. Setiap pengaduan mendapat <strong>nomor tiket</strong> yang bisa dilacak kapan saja.</p>
        </div>
    </section>

    <div class="mx-auto max-w-3xl px-4 py-10 sm:px-6 lg:px-8">

        {{-- Kartu konfirmasi sukses dengan kode tiket --}}
        @if ($ticket)
            <div class="card border-2 border-forest-200 p-8 text-center" x-data="{ copied: false }" role="status">
                <span class="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-forest-100 text-forest-700">
                    <i data-lucide="badge-check" class="h-7 w-7" aria-hidden="true"></i>
                </span>
                <h2 class="mt-4 font-heading text-xl font-bold">Pengaduan Anda Terkirim!</h2>
                <p class="mt-2 text-sm text-ink-500 dark:text-slate-400">Simpan nomor tiket berikut untuk melacak status pengaduan Anda.</p>
                <p class="mt-5 rounded-xl bg-clay-100 dark:bg-slate-800 px-6 py-4 font-heading text-2xl font-extrabold tracking-wide text-forest-800">{{ $ticket }}</p>
                <div class="mt-4 flex flex-wrap items-center justify-center gap-3">
                    <button type="button"
                            @click="navigator.clipboard.writeText('{{ $ticket }}').then(() => { copied = true; setTimeout(() => copied = false, 2000) })"
                            class="btn-outline">
                        <i data-lucide="copy" class="h-4 w-4" aria-hidden="true"></i>
                        <span x-text="copied ? 'Tersalin ✓' : 'Salin Kode'">Salin Kode</span>
                    </button>
                    <a href="{{ route('complaints.track', ['kode' => $ticket]) }}" class="btn-primary">
                        <i data-lucide="search" class="h-4 w-4" aria-hidden="true"></i> Lacak Sekarang
                    </a>
                </div>
            </div>
            <div class="my-8 border-t border-dashed border-clay-300 dark:border-slate-600"></div>
        @endif

        <div class="card p-6 sm:p-8">
            <h2 class="font-heading text-lg font-bold">Formulir Pengaduan</h2>
            <p class="mt-1 text-sm text-ink-500 dark:text-slate-400">Maksimal 3 pengiriman per 10 menit. Lampiran foto opsional (JPG/PNG/WebP, maks 2 MB).</p>

            @if ($errors->any())
                <div class="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800" role="alert">
                    <p class="font-bold">Periksa kembali input Anda:</p>
                    <ul class="mt-1 list-disc pl-5">
                        @foreach ($errors->all() as $error)
                            <li>{{ $error }}</li>
                        @endforeach
                    </ul>
                </div>
            @endif

            <form method="POST" action="{{ route('complaints.store') }}" enctype="multipart/form-data" class="mt-6 space-y-5">
                @csrf
                {{-- honeypot anti-spam: disembunyikan dari manusia, diisi bot --}}
                <input type="text" name="website" value="" class="hidden" tabindex="-1" autocomplete="off" aria-hidden="true">

                <div class="grid gap-5 sm:grid-cols-2">
                    <div>
                        <label for="nama_pelapor" class="label">Nama lengkap <span class="text-red-600" aria-hidden="true">*</span></label>
                        <input id="nama_pelapor" name="nama_pelapor" type="text" value="{{ old('nama_pelapor') }}" required minlength="3" maxlength="100" autocomplete="name"
                               class="input focus:border-forest-600 focus:ring-2 focus:ring-forest-500/30" aria-required="true">
                    </div>
                    <div>
                        <label for="kontak_pelapor" class="label">No. HP/WhatsApp atau Email <span class="text-red-600" aria-hidden="true">*</span></label>
                        <input id="kontak_pelapor" name="kontak_pelapor" type="text" value="{{ old('kontak_pelapor') }}" required minlength="5" maxlength="100" autocomplete="tel"
                               class="input focus:border-forest-600 focus:ring-2 focus:ring-forest-500/30" aria-required="true">
                    </div>
                </div>

                <div>
                    <label for="kategori_aduan" class="label">Kategori <span class="text-red-600" aria-hidden="true">*</span></label>
                    <select id="kategori_aduan" name="kategori_aduan" required class="select" aria-required="true">
                        <option value="">— Pilih kategori —</option>
                        @foreach ($categories as $category)
                            <option value="{{ $category->value }}" @selected(old('kategori_aduan') === $category->value)>{{ $category->label() }}</option>
                        @endforeach
                    </select>
                </div>

                <div x-data="{ len: {{ mb_strlen((string) old('isi_aduan')) }}, max: 2000 }">
                    <label for="isi_aduan" class="label">Isi pengaduan <span class="text-red-600" aria-hidden="true">*</span></label>
                    <textarea id="isi_aduan" name="isi_aduan" x-ref="isi" @input="len = $refs.isi.value.length" required minlength="20" maxlength="2000" rows="6"
                              class="textarea focus:border-forest-600 focus:ring-2 focus:ring-forest-500/30" aria-required="true"
                              aria-describedby="counter-isi">{{ old('isi_aduan') }}</textarea>
                    <p id="counter-isi" class="mt-1.5 text-right text-xs font-semibold" :class="max - len < 100 ? 'text-amber-700' : 'text-ink-500 dark:text-slate-400'">
                        <span x-text="Math.max(max - len, 0).toLocaleString('id-ID')">2000</span> karakter tersisa
                    </p>
                </div>

                <div>
                    <label for="lampiran" class="label">Lampiran foto (opsional)</label>
                    <input id="lampiran" type="file" name="lampiran" accept=".jpg,.jpeg,.png,.webp"
                           class="w-full text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-forest-100 file:px-3 file:py-2 file:text-sm file:font-semibold file:text-forest-800">
                    <p class="mt-2 text-xs text-ink-500 dark:text-slate-400">Hanya .jpg, .jpeg, .png, .webp — maksimal 2 MB.</p>
                </div>

                <button type="submit" class="btn-primary w-full">
                    <i data-lucide="send" class="h-4 w-4"></i> Kirim Pengaduan
                </button>
            </form>
        </div>

        {{-- Lacak tiket --}}
        <div class="card mt-8 p-6 sm:p-8">
            <h2 class="font-heading text-lg font-bold">Lacak Status Pengaduan</h2>
            <p class="mt-1 text-sm text-ink-500 dark:text-slate-400">Masukkan kode tiket (contoh: BMD-2026-084) untuk melihat status dan balasan resmi.</p>
            <form method="GET" action="{{ route('complaints.track') }}" class="mt-4 flex flex-col gap-3 sm:flex-row">
                <input type="text" name="kode" value="{{ request()->query('kode') }}" placeholder="BMD-2026-084" required
                       class="input uppercase focus:border-forest-600 focus:ring-2 focus:ring-forest-500/30" aria-label="Kode tiket">
                <button type="submit" class="btn-primary shrink-0">
                    <i data-lucide="search" class="h-4 w-4"></i> Lacak
                </button>
            </form>
        </div>
    </div>
@endsection

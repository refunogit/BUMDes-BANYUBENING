@extends('layouts.app')

@section('title', 'Pembayaran Listrik Warga')
@section('meta_description', 'Cek tagihan listrik desa: ketik nama dan ID pelanggan, total tagihan tampil otomatis beserta status masa aktif, tenggang, atau denda.')

@section('content')
    <section class="bg-forest-900 py-14 text-white">
        <div class="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <h1 class="text-3xl font-extrabold sm:text-4xl">Pembayaran Listrik Warga</h1>
            <p class="mt-3 max-w-2xl text-forest-100">
                Layanan unit Pembayaran Listrik Desa. Ketik <strong>nama</strong> dan <strong>ID pelanggan</strong> Anda,
                lalu total tagihan tampil otomatis — sudah termasuk biaya admin bank, biaya layanan, dan denda bila melewati masa tenggang.
            </p>
        </div>
    </section>

    <div class="mx-auto max-w-3xl px-4 py-10 sm:px-6 lg:px-8">

        {{-- Kartu hasil lookup --}}
        @if ($bill)
            @php($status = $bill->status())
            @php($statusMeta = match ($status) {
                'aktif' => ['Masa Aktif — segera lunasi sebelum tanggal 16', 'check-circle', 'text-forest-700', 'border-forest-300 bg-forest-50', 'hijau'],
                'tenggang' => ['Masa Tenggang — lunasi sebelum tanggal 21 untuk hindari denda', 'circle', 'text-amber-700', 'border-amber-300 bg-amber-50', 'kuning'],
                default => ['Masa Denda — denda sudah ditambahkan ke total', 'alert-circle', 'text-red-700', 'border-red-300 bg-red-50', 'merah'],
            })

            <div class="card mb-10 overflow-hidden {{ $statusMeta[3] }}" role="status">
                <div class="border-b border-black/10 px-6 py-4">
                    <div class="flex flex-wrap items-center justify-between gap-3">
                        <div>
                            <p class="text-xs font-bold uppercase tracking-wider text-ink-500 dark:text-slate-400">Tagihan Listrik Periode {{ implode('/', array_reverse(explode('-', $period))) }}</p>
                            <p class="font-heading text-xl font-extrabold">{{ $customer->name }}</p>
                            <p class="text-sm text-ink-500 dark:text-slate-400">ID Pelanggan <span class="font-mono font-bold">{{ $customer->customer_code }}</span> @if($customer->tariff) · {{ $customer->tariff }} @endif</p>
                        </div>
                        <span class="inline-flex items-center gap-1.5 rounded-full bg-white px-3 py-1.5 text-sm font-bold {{ $statusMeta[2] }} shadow-sm">
                            <i data-lucide="{{ $statusMeta[1] }}" class="h-4 w-4 {{ $status === 'aktif' ? 'fill-forest-100' : '' }}" aria-hidden="true"></i>
                            {{ ['aktif' => 'Masa Aktif', 'tenggang' => 'Masa Tenggang', 'denda' => 'Masa Denda'][$status] }}
                        </span>
                    </div>
                </div>

                <dl class="divide-y divide-black/5 px-6">
                    <div class="flex items-center justify-between py-2.5 text-sm"><dt class="text-ink-500 dark:text-slate-400">Pemakaian (KWH)</dt><dd class="font-semibold">{{ number_format($bill->usage_kwh, 0, ',', '.') }} KWH</dd></div>
                    <div class="flex items-center justify-between py-2.5 text-sm"><dt class="text-ink-500 dark:text-slate-400">Tagihan Listrik</dt><dd class="font-semibold">Rp {{ number_format($bill->base_amount, 0, ',', '.') }}</dd></div>
                    <div class="flex items-center justify-between py-2.5 text-sm"><dt class="text-ink-500 dark:text-slate-400">Biaya Admin Bank</dt><dd class="font-semibold">Rp {{ number_format($bill->admin_bank_fee, 0, ',', '.') }}</dd></div>
                    <div class="flex items-center justify-between py-2.5 text-sm"><dt class="text-ink-500 dark:text-slate-400">Biaya Layanan</dt><dd class="font-semibold">Rp {{ number_format($bill->service_fee, 0, ',', '.') }}</dd></div>
                    <div class="flex items-center justify-between py-2.5 text-sm {{ $bill->isInDendaWindow() ? '' : 'opacity-60' }}">
                        <dt class="text-ink-500 dark:text-slate-400">Denda @unless($bill->isInDendaWindow()) <em class="text-xs">(belum berlaku)</em> @endunless</dt>
                        <dd class="font-semibold {{ $bill->isInDendaWindow() && $bill->fine_amount > 0 ? 'text-red-700' : '' }}">Rp {{ number_format($bill->isInDendaWindow() ? $bill->fine_amount : 0, 0, ',', '.') }}</dd>
                    </div>
                    <div class="flex items-center justify-between px-2 py-4">
                        <dt class="font-heading font-extrabold">TOTAL TAGIHAN</dt>
                        <dd class="font-heading text-2xl font-extrabold {{ $status === 'denda' ? 'text-red-700' : 'text-forest-700' }}">Rp {{ number_format($bill->total(), 0, ',', '.') }}</dd>
                    </div>
                </dl>

                @if ($wa = wa_number(setting('contact_whatsapp')))
                    <div class="px-6 pb-5">
                        <a href="https://wa.me/{{ $wa }}?text={{ rawurlencode('Halo, saya '.$customer->name.' (ID '.$customer->customer_code.'), ingin konfirmasi pembayaran listrik periode '.$period) }}"
                           target="_blank" rel="noopener noreferrer" class="btn-primary w-full">
                            <i data-lucide="message-circle" class="h-4 w-4" aria-hidden="true"></i> Konfirmasi Pembayaran via WhatsApp
                        </a>
                        <p class="mt-2 text-center text-xs text-ink-500 dark:text-slate-400">Pembayaran dilakukan langsung di kantor BUMDes atau petugas pemegang kas — bukan melalui website.</p>
                    </div>
                @endif
            </div>
        @endif

        {{-- Form pencarian tagihan --}}
        <div class="card p-6 sm:p-8">
            <h2 class="font-heading text-lg font-bold">Cek Tagihan Anda</h2>
            <p class="mt-1 text-sm text-ink-500 dark:text-slate-400">Isi persis seperti saat mendaftar ke petugas BUMDes.</p>

            @if ($errors->any())
                <div class="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800" role="alert">
                    <ul class="list-disc pl-5">
                        @foreach ($errors->all() as $error)
                            <li>{{ $error }}</li>
                        @endforeach
                    </ul>
                </div>
            @endif

            <form method="POST" action="{{ route('electricity.submit') }}" class="mt-6 space-y-5">
                @csrf
                <input type="text" name="website" value="" class="hidden" tabindex="-1" autocomplete="off" aria-hidden="true">

                <div>
                    <label for="name" class="label">Nama Lengkap <span class="text-red-600" aria-hidden="true">*</span></label>
                    <input id="name" name="name" type="text" value="{{ old('name') }}" required minlength="3" maxlength="120" autocomplete="off"
                           class="input focus:border-forest-600 focus:ring-2 focus:ring-forest-500/30" aria-required="true">
                </div>
                <div>
                    <label for="customer_code" class="label">ID Pelanggan <span class="text-red-600" aria-hidden="true">*</span></label>
                    <input id="customer_code" name="customer_code" type="text" value="{{ old('customer_code') }}" required minlength="3" maxlength="30" autocomplete="off"
                           class="input font-mono uppercase focus:border-forest-600 focus:ring-2 focus:ring-forest-500/30" aria-required="true">
                    <p class="mt-2 text-xs text-ink-500 dark:text-slate-400">ID pelanggan tercantum pada kartu anggota / nota pembayaran bulan sebelumnya.</p>
                </div>

                <button type="submit" class="btn-primary w-full">
                    <i data-lucide="search" class="h-4 w-4" aria-hidden="true"></i> Lihat Tagihan Saya
                </button>
            </form>

            <div class="mt-6 grid gap-3 rounded-xl border border-clay-200 dark:border-slate-700 bg-clay-50 dark:bg-slate-800 p-4 text-xs text-ink-500 dark:text-slate-400 sm:grid-cols-3">
                <p class="flex items-start gap-2"><i data-lucide="shield-check" class="h-4 w-4 shrink-0 text-forest-700 dark:text-emerald-400" aria-hidden="true"></i> Tagihan hanya tampil untuk pemiliknya (nama + ID harus cocok).</p>
                <p class="flex items-start gap-2"><i data-lucide="calendar-refresh" class="h-4 w-4 shrink-0 text-forest-700 dark:text-emerald-400" aria-hidden="true"></i> Tanggal 1–15 masa aktif, 16–20 masa tenggang, 21–akhir masa denda.</p>
                <p class="flex items-start gap-2"><i data-lucide="refresh-cw" class="h-4 w-4 shrink-0 text-forest-700 dark:text-emerald-400" aria-hidden="true"></i> Data tagihan bulan lama terhapus otomatis tiap awal bulan (privasi warga terjaga).</p>
            </div>
        </div>
    </div>
@endsection

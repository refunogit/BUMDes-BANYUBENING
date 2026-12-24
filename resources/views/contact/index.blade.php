@extends('layouts.app')

@section('title', 'Kontak')
@section('meta_description', 'Kontak ' . setting('site_name', 'BUMDes'))

@section('content')
    <section class="bg-forest-900 py-14 text-white">
        <div class="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <h1 class="text-3xl font-extrabold sm:text-4xl">Kontak</h1>
            <p class="mt-3 max-w-2xl text-forest-100">Hubungi pengelola {{ setting('site_name', 'BUMDes BANYU BENING') }} untuk kerja sama, pertanyaan, atau informasi.</p>
        </div>
    </section>

    <div class="mx-auto grid max-w-7xl gap-10 px-4 py-12 sm:px-6 lg:grid-cols-3 lg:px-8">
        <div class="space-y-6 lg:col-span-1">
            <div class="card p-6">
                <h2 class="font-bold text-lg">Informasi Kontak</h2>
                <ul class="mt-4 space-y-4 text-sm">
                    <li class="flex gap-3">
                        <i data-lucide="map-pin" class="h-5 w-5 shrink-0 text-forest-700" aria-hidden="true"></i>
                        <span class="text-ink-700 dark:text-slate-200">{{ setting('contact_address', 'Alamat belum dikonfirmasi — TODO: KONFIRMASI BUMDes') }}</span>
                    </li>
                    <li class="flex gap-3">
                        <i data-lucide="phone" class="h-5 w-5 shrink-0 text-forest-700" aria-hidden="true"></i>
                        <span class="text-ink-700 dark:text-slate-200">{{ setting('contact_phone', 'Telepon belum dikonfirmasi') }}</span>
                    </li>
                    @if (wa_number(setting('contact_whatsapp')))
                        <li class="flex gap-3">
                            <i data-lucide="message-circle" class="h-5 w-5 shrink-0 text-forest-700" aria-hidden="true"></i>
                            <span class="text-ink-700 dark:text-slate-200">WhatsApp: {{ setting('contact_whatsapp') }}</span>
                        </li>
                    @endif
                    <li class="flex gap-3">
                        <i data-lucide="mail" class="h-5 w-5 shrink-0 text-forest-700" aria-hidden="true"></i>
                        <span class="text-ink-700 dark:text-slate-200">{{ setting('contact_email', 'Email belum dikonfirmasi') }}</span>
                    </li>
                    <li class="flex gap-3">
                        <i data-lucide="clock" class="h-5 w-5 shrink-0 text-forest-700" aria-hidden="true"></i>
                        <span class="text-ink-700 dark:text-slate-200">{{ setting('contact_hours', 'Jam layanan belum dikonfirmasi') }}</span>
                    </li>
                </ul>
            </div>

            @if (setting('map_embed_url'))
                <div class="overflow-hidden rounded-2xl border border-clay-200 dark:border-slate-700">
                    <iframe src="{{ setting('map_embed_url') }}" class="h-72 w-full" title="Peta lokasi" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
                </div>
            @endif
        </div>

        <div class="lg:col-span-2">
            <div class="card p-6 sm:p-8">
                <h2 class="font-bold text-lg">Kirim Pesan</h2>
                <p class="mt-1 text-sm text-ink-500 dark:text-slate-400">Kami akan merespons pesan Anda secepatnya.</p>

                <form method="POST" action="{{ route('contact.store') }}" class="mt-6 grid gap-5 sm:grid-cols-2">
                    @csrf
                    {{-- honeypot anti-spam: disembunyikan dari manusia, diisi bot --}}
                    <input type="text" name="website" value="" class="hidden" tabindex="-1" autocomplete="off" aria-hidden="true">

                    <div>
                        <label for="name" class="label">Nama lengkap <span class="text-red-600" aria-hidden="true">*</span></label>
                        <input id="name" name="name" type="text" value="{{ old('name') }}" required minlength="3" maxlength="100" autocomplete="name" class="input" aria-required="true">
                        @error('name') <p class="mt-1.5 text-xs font-semibold text-red-600">{{ $message }}</p> @enderror
                    </div>
                    <div>
                        <label for="email" class="label">Email <span class="text-red-600" aria-hidden="true">*</span></label>
                        <input id="email" name="email" type="email" value="{{ old('email') }}" required maxlength="150" autocomplete="email" class="input" aria-required="true">
                        @error('email') <p class="mt-1.5 text-xs font-semibold text-red-600">{{ $message }}</p> @enderror
                    </div>
                    <div>
                        <label for="phone" class="label">No. telepon / WhatsApp</label>
                        <input id="phone" name="phone" type="tel" value="{{ old('phone') }}" maxlength="25" autocomplete="tel" class="input" placeholder="08xx-xxxx-xxxx">
                        @error('phone') <p class="mt-1.5 text-xs font-semibold text-red-600">{{ $message }}</p> @enderror
                    </div>
                    <div>
                        <label for="subject" class="label">Perihal</label>
                        <input id="subject" name="subject" type="text" value="{{ old('subject') }}" maxlength="150" class="input">
                        @error('subject') <p class="mt-1.5 text-xs font-semibold text-red-600">{{ $message }}</p> @enderror
                    </div>
                    <div class="sm:col-span-2">
                        <label for="body" class="label">Pesan <span class="text-red-600" aria-hidden="true">*</span></label>
                        <textarea id="body" name="body" required minlength="20" maxlength="2000" rows="6" class="textarea" aria-required="true">{{ old('body') }}</textarea>
                        @error('body') <p class="mt-1.5 text-xs font-semibold text-red-600">{{ $message }}</p> @enderror
                    </div>
                    <div class="sm:col-span-2">
                        <button type="submit" class="btn-primary w-full sm:w-auto"><i data-lucide="send" class="h-4 w-4"></i> Kirim Pesan</button>
                    </div>
                </form>
            </div>
        </div>
    </div>
@endsection

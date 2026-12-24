@extends('layouts.app')

@section('title', 'Layanan & FAQ')
@section('meta_description', 'Alur layanan dan pertanyaan umum seputar sewa peralatan desa, PAMSIMAS, dan kemitraan UMKM.')

@section('content')
    <section class="bg-forest-900 py-14 text-white">
        <div class="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <h1 class="text-3xl font-extrabold sm:text-4xl">Layanan &amp; FAQ</h1>
            <p class="mt-3 max-w-2xl text-forest-100">Alur dan ketentuan layanan BUMDes — dirangkum agar ringkas dan mudah dipahami semua usia.</p>
        </div>
    </section>

    <div class="mx-auto max-w-3xl px-4 py-10 sm:px-6 lg:px-8">
        {{-- Smooth accordion FAQ --}}
        <div class="card divide-y divide-clay-200 overflow-hidden" x-data="{ open: null }">
            @forelse ($faqs as $index => $faq)
                <div>
                    <button type="button"
                            @click="open = open === {{ $index }} ? null : {{ $index }}"
                            :aria-expanded="open === {{ $index }}"
                            class="flex w-full items-center justify-between gap-4 p-5 text-left transition-colors hover:bg-forest-50">
                        <span class="font-heading font-semibold">{{ $faq->pertanyaan }}</span>
                        <i data-lucide="chevron-down" class="h-4 w-4 shrink-0 text-ink-500 dark:text-slate-400 transition-transform duration-300"
                           :class="open === {{ $index }} && 'rotate-180'" aria-hidden="true"></i>
                    </button>
                    <div x-show="open === {{ $index }}" x-collapse x-cloak>
                        <div class="prose-content px-5 pb-5 text-ink-700 dark:text-slate-200">{!! $faq->jawaban !!}</div>
                    </div>
                </div>
            @empty
                <div class="p-8 todo-placeholder text-center">
                    Daftar FAQ belum tersedia — <strong>TODO: KONFIRMASI BUMDes</strong>. Tambahkan ketentuan layanan resmi melalui panel admin → Layanan &amp; FAQ.
                </div>
            @endforelse
        </div>

        <div class="mt-8 rounded-2xl border border-clay-200 dark:border-slate-700 bg-white dark:bg-slate-900 p-6">
            <h2 class="font-heading font-bold">Pertanyaan Anda belum terjawab?</h2>
            <p class="mt-2 text-sm text-ink-500 dark:text-slate-400">
                Kirim pertanyaan melalui <a href="{{ route('contact') }}" class="font-semibold text-forest-700 underline underline-offset-2">halaman kontak</a>,
                atau sampaikan sebagai aspirasi lewat <a href="{{ route('complaints.create') }}" class="font-semibold text-forest-700 underline underline-offset-2">formulir pengaduan &amp; aspirasi</a>.
            </p>
        </div>
    </div>

    {{-- PROMOSI: layanan digital harian (pulsa, token listrik, e-wallet, BPJS, dll) --}}
    @include('partials.digital-services', ['compact' => true])

    <style>[x-cloak]{display:none!important}</style>
@endsection

@extends('layouts.app')

@section('title', 'Tentang Kami')
@section('meta_description', 'Profil, visi misi, pengurus, dan legalitas ' . setting('site_name', 'BUMDes'))

@section('content')
    <section class="bg-forest-900 py-14 text-white">
        <div class="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <h1 class="text-3xl font-extrabold sm:text-4xl">Tentang Kami</h1>
            <p class="mt-3 max-w-2xl text-forest-100">Profil, visi &amp; misi, pengurus, serta legalitas {{ setting('site_name', 'BUMDes BANYU BENING') }}.</p>
        </div>
    </section>

    <div class="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8" x-data="{ tab: 'profil' }">
        {{-- Tab navigasi --}}
        <div class="flex flex-wrap gap-2 border-b border-clay-200 pb-3" role="tablist">
            <button type="button" @click="tab = 'profil'" :class="tab === 'profil' ? 'bg-forest-700 text-white' : 'bg-white text-ink-700 hover:bg-forest-50'" class="btn btn-sm" role="tab">Profil &amp; Visi Misi</button>
            <button type="button" @click="tab = 'pengurus'" :class="tab === 'pengurus' ? 'bg-forest-700 text-white' : 'bg-white text-ink-700 hover:bg-forest-50'" class="btn btn-sm" role="tab">Pengurus</button>
            <button type="button" @click="tab = 'legalitas'" :class="tab === 'legalitas' ? 'bg-forest-700 text-white' : 'bg-white text-ink-700 hover:bg-forest-50'" class="btn btn-sm" role="tab">Legalitas &amp; Dokumen</button>
        </div>

        {{-- Tab: Profil --}}
        <section x-show="tab === 'profil'" class="mt-8 grid gap-10 lg:grid-cols-3">
            <div class="lg:col-span-2">
                <h2 class="section-title">Profil BUMDes</h2>
                <div class="prose-content mt-4">
                    <p>{{ setting('about_profile') }}</p>
                </div>
                @if (setting('map_embed_url'))
                    <div class="mt-6 overflow-hidden rounded-2xl border border-clay-200">
                        <iframe src="{{ setting('map_embed_url') }}" class="h-72 w-full" title="Peta lokasi kantor" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
                    </div>
                @endif
            </div>
            <div class="space-y-6">
                <div class="card p-6">
                    <h3 class="flex items-center gap-2 font-bold text-forest-800"><i data-lucide="eye" class="h-5 w-5"></i> Visi</h3>
                    <p class="mt-3 text-sm leading-relaxed text-ink-700">{{ setting('about_vision') }}</p>
                </div>
                <div class="card p-6">
                    <h3 class="flex items-center gap-2 font-bold text-forest-800"><i data-lucide="target" class="h-5 w-5"></i> Misi</h3>
                    <p class="mt-3 text-sm leading-relaxed text-ink-700 whitespace-pre-line">{{ setting('about_mission') }}</p>
                </div>
                <div class="card p-6">
                    <h3 class="flex items-center gap-2 font-bold text-forest-800"><i data-lucide="message-square-quote" class="h-5 w-5"></i> Sambutan Direktur</h3>
                    <p class="mt-3 text-sm leading-relaxed text-ink-700 whitespace-pre-line">{{ setting('about_welcome') }}</p>
                </div>
            </div>
        </section>

        {{-- Tab: Pengurus --}}
        <section x-show="tab === 'pengurus'" x-cloak class="mt-8">
            <h2 class="section-title">Pengurus</h2>
            @forelse ($staff as $person)
                <article class="mt-6 flex flex-col items-start gap-5 rounded-2xl border border-clay-200 bg-white p-5 sm:flex-row sm:items-center">
                    @if ($person->photo)
                        <img src="{{ FileUpload::url($person->photo) }}" alt="Foto {{ $person->name }}" class="h-20 w-20 rounded-2xl object-cover">
                    @else
                        <span class="flex h-20 w-20 items-center justify-center rounded-2xl bg-forest-50 text-forest-300">
                            <i data-lucide="user-round" class="h-9 w-9"></i>
                        </span>
                    @endif
                    <div>
                        <h3 class="font-bold text-lg">{{ $person->name }}</h3>
                        <p class="text-sm font-semibold text-ocean-700">{{ $person->position }}</p>
                        <p class="mt-2 text-sm text-ink-500">{{ $person->bio }}</p>
                    </div>
                </article>
            @empty
                <div class="mt-6 todo-placeholder">Daftar pengurus belum tersedia — <strong>TODO: KONFIRMASI BUMDes</strong>. Nama, jabatan, dan foto pengurus diambil dari dokumen resmi BUMDes.</div>
            @endforelse
        </section>

        {{-- Tab: Legalitas --}}
        <section x-show="tab === 'legalitas'" x-cloak class="mt-8">
            <h2 class="section-title">Legalitas</h2>
            <dl class="mt-6 grid gap-4 sm:grid-cols-2">
                <div class="card p-5">
                    <dt class="text-sm font-semibold text-ink-500">Badan Hukum</dt>
                    <dd class="mt-1 font-semibold">{{ setting('legal_badan_hukum') }}</dd>
                </div>
                <div class="card p-5">
                    <dt class="text-sm font-semibold text-ink-500">NIB</dt>
                    <dd class="mt-1 font-semibold">{{ setting('legal_nib') }}</dd>
                </div>
            </dl>

            <h3 class="mt-10 text-xl font-bold">Dokumen Publik</h3>
            @php
                $publicDocuments = \App\Models\Document::query()->public()->whereNotNull('published_at')->latest('published_at')->limit(6)->get();
            @endphp
            @forelse ($publicDocuments as $document)
                <a href="{{ route('documents.download', $document) }}" class="mt-4 flex items-center gap-4 rounded-xl border border-clay-200 bg-white p-4 transition-shadow hover:shadow-md">
                    <span class="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-red-50 text-red-600">
                        <i data-lucide="file-text" class="h-5 w-5"></i>
                    </span>
                    <span class="flex-1">
                        <span class="block font-semibold">{{ $document->title }}</span>
                        <span class="block text-xs text-ink-500">{{ $document->type }} · {{ indonesian_date($document->published_at) }}</span>
                    </span>
                    <i data-lucide="download" class="h-4 w-4 text-ink-500"></i>
                </a>
            @empty
                <div class="mt-4 todo-placeholder">Dokumen publik belum tersedia — <strong>TODO: KONFIRMASI BUMDes</strong>. Unggah dokumen legalitas/laporan via panel admin.</div>
            @endforelse
            @if ($publicDocuments->isNotEmpty())
                <a href="{{ route('documents.index') }}" class="mt-4 inline-flex btn-outline btn-sm">Semua dokumen <i data-lucide="arrow-right" class="h-4 w-4"></i></a>
            @endif
        </section>
    </div>

    <style>[x-cloak]{display:none!important}</style>
@endsection

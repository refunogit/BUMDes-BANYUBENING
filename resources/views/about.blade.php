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
        <div class="flex flex-wrap gap-2 border-b border-clay-200 dark:border-slate-700 pb-3" role="tablist">
            <button type="button" @click="tab = 'profil'" :class="tab === 'profil' ? 'bg-forest-700 text-white' : 'bg-white dark:bg-slate-900 text-ink-700 dark:text-slate-200 hover:bg-forest-50'" class="btn btn-sm" role="tab">Profil &amp; Visi Misi</button>
            <button type="button" @click="tab = 'pengurus'" :class="tab === 'pengurus' ? 'bg-forest-700 text-white' : 'bg-white dark:bg-slate-900 text-ink-700 dark:text-slate-200 hover:bg-forest-50'" class="btn btn-sm" role="tab">Pengurus</button>
            <button type="button" @click="tab = 'legalitas'" :class="tab === 'legalitas' ? 'bg-forest-700 text-white' : 'bg-white dark:bg-slate-900 text-ink-700 dark:text-slate-200 hover:bg-forest-50'" class="btn btn-sm" role="tab">Legalitas &amp; Dokumen</button>
        </div>

        {{-- Tab: Profil --}}
        <section x-show="tab === 'profil'" class="mt-8 grid gap-10 lg:grid-cols-3">
            <div class="lg:col-span-2">
                <h2 class="section-title">Profil BUMDes</h2>
                <div class="prose-content mt-4">
                    <p>{{ setting('about_profile') }}</p>
                </div>
                @if (setting('map_embed_url'))
                    <div class="mt-6 overflow-hidden rounded-2xl border border-clay-200 dark:border-slate-700">
                        <iframe src="{{ setting('map_embed_url') }}" class="h-72 w-full" title="Peta lokasi kantor" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
                    </div>
                @endif
            </div>
            <div class="space-y-6">
                <div class="card p-6">
                    <h3 class="flex items-center gap-2 font-bold text-forest-800"><i data-lucide="eye" class="h-5 w-5"></i> Visi</h3>
                    <p class="mt-3 text-sm leading-relaxed text-ink-700 dark:text-slate-200">{{ setting('about_vision') }}</p>
                </div>
                <div class="card p-6">
                    <h3 class="flex items-center gap-2 font-bold text-forest-800"><i data-lucide="target" class="h-5 w-5"></i> Misi</h3>
                    <p class="mt-3 text-sm leading-relaxed text-ink-700 dark:text-slate-200 whitespace-pre-line">{{ setting('about_mission') }}</p>
                </div>
                <div class="card p-6">
                    <h3 class="flex items-center gap-2 font-bold text-forest-800"><i data-lucide="message-square-quote" class="h-5 w-5"></i> Sambutan Direktur</h3>
                    <p class="mt-3 text-sm leading-relaxed text-ink-700 dark:text-slate-200 whitespace-pre-line">{{ setting('about_welcome') }}</p>
                </div>
            </div>
        </section>

        {{-- Tab: Pengurus --}}
        <section x-show="tab === 'pengurus'" x-cloak class="mt-8">
            <h2 class="section-title">Pengurus</h2>

            @if ($staff->isNotEmpty())
                {{-- Carousel pengurus: kartu geser; klik foto -> efek timbul (pop-out) --}}
                <div x-data="staffCarousel({ staff: {{ $staff->map(fn ($p) => ['name' => $p->name, 'position' => $p->position, 'bio' => (string) $p->bio, 'photo' => $p->photo ? FileUpload::url($p->photo) : null])->toJson() }} })">
                    <div class="relative">
                        <div class="scroll-snap flex gap-5 overflow-x-auto pb-4" x-ref="track">
                            @foreach ($staff as $person)
                                <button type="button" class="card group w-60 shrink-0 snap-start overflow-hidden text-left transition-all duration-300 hover:-translate-y-1 hover:shadow-lg"
                                        @click="open = {{ $loop->index }}" aria-haspopup="dialog">
                                    @if ($person->photo)
                                        <img src="{{ FileUpload::url($person->photo) }}" alt="Foto {{ $person->name }}" loading="lazy"
                                             class="h-44 w-full object-cover transition-transform duration-500 group-hover:scale-105">
                                    @else
                                        <span class="flex h-44 w-full items-center justify-center bg-forest-50 text-forest-300 dark:bg-slate-800">
                                            <i data-lucide="user-round" class="h-10 w-10" aria-hidden="true"></i>
                                        </span>
                                    @endif
                                    <span class="block p-4">
                                        <span class="block truncate font-bold">{{ $person->name }}</span>
                                        <span class="block text-xs font-semibold uppercase tracking-wide text-emerald-700 dark:text-emerald-400">{{ $person->position }}</span>
                                        <span class="mt-2 inline-flex items-center gap-1 text-[11px] font-semibold text-ink-500 dark:text-slate-400">
                                            <i data-lucide="maximize-2" class="h-3 w-3" aria-hidden="true"></i> Klik untuk profil
                                        </span>
                                    </span>
                                </button>
                            @endforeach
                        </div>

                        @if ($staff->count() > 3)
                            <button type="button" @click="prev()" class="absolute left-0 top-1/2 flex h-9 w-9 -translate-y-1/2 items-center justify-center rounded-full bg-white/90 shadow-md hover:bg-forest-50 dark:bg-slate-800 dark:hover:bg-slate-700" aria-label="Sebelumnya">
                                <i data-lucide="chevron-left" class="h-5 w-5"></i>
                            </button>
                            <button type="button" @click="next()" class="absolute right-0 top-1/2 flex h-9 w-9 -translate-y-1/2 items-center justify-center rounded-full bg-white/90 shadow-md hover:bg-forest-50 dark:bg-slate-800 dark:hover:bg-slate-700" aria-label="Berikutnya">
                                <i data-lucide="chevron-right" class="h-5 w-5"></i>
                            </button>
                        @endif
                    </div>

                    {{-- Modal pop-out: kartu membesar seperti timbul --}}
                    <div x-show="open !== null" x-cloak class="fixed inset-0 z-50 flex items-center justify-center p-4"
                         @click.self="open = null" @keydown.escape.window="open = null"
                         role="dialog" aria-modal="true">
                        <div class="absolute inset-0 bg-slate-900/60 backdrop-blur-sm" aria-hidden="true"></div>
                        <div class="card relative w-full max-w-md overflow-hidden transition-all duration-300"
                             :class="open !== null ? 'scale-100 opacity-100 shadow-2xl' : 'scale-95 opacity-0'">
                            <template x-if="open !== null && staff[open]">
                                <div>
                                    <div class="relative">
                                        <img :src="staff[open].photo" alt="" class="h-72 w-full object-cover" x-show="staff[open].photo">
                                        <span x-show="!staff[open].photo" class="flex h-72 w-full items-center justify-center bg-forest-50 text-forest-300 dark:bg-slate-800">
                                            <i data-lucide="user-round" class="h-16 w-16"></i>
                                        </span>
                                        <button type="button" class="absolute right-3 top-3 flex h-9 w-9 items-center justify-center rounded-full bg-white/90 text-ink-700 shadow-md hover:bg-white dark:bg-slate-800/90 dark:text-slate-200" @click="open = null" aria-label="Tutup">
                                            <i data-lucide="x" class="h-5 w-5"></i>
                                        </button>
                                    </div>
                                    <div class="p-6">
                                        <h3 class="font-heading text-xl font-extrabold" x-text="staff[open].name"></h3>
                                        <p class="mt-0.5 text-sm font-bold uppercase tracking-wide text-emerald-700 dark:text-emerald-400" x-text="staff[open].position"></p>
                                        <p class="mt-3 text-sm leading-relaxed text-ink-700 dark:text-slate-300" x-html="staff[open].bio || ''"></p>
                                    </div>
                                </div>
                            </template>
                        </div>
                    </div>
                </div>
            @else
                <div class="mt-6 todo-placeholder">Daftar pengurus belum tersedia — <strong>TODO: KONFIRMASI BUMDes</strong>. Nama, jabatan, dan foto pengurus diambil dari dokumen resmi BUMDes.</div>
            @endif
        </section>

        {{-- Tab: Legalitas --}}
        <section x-show="tab === 'legalitas'" x-cloak class="mt-8">
            <h2 class="section-title">Legalitas</h2>
            <dl class="mt-6 grid gap-4 sm:grid-cols-2">
                <div class="card p-5">
                    <dt class="text-sm font-semibold text-ink-500 dark:text-slate-400">Badan Hukum</dt>
                    <dd class="mt-1 font-semibold">{{ setting('legal_badan_hukum') }}</dd>
                </div>
                <div class="card p-5">
                    <dt class="text-sm font-semibold text-ink-500 dark:text-slate-400">NIB</dt>
                    <dd class="mt-1 font-semibold">{{ setting('legal_nib') }}</dd>
                </div>
            </dl>

            <h3 class="mt-10 text-xl font-bold">Dokumen Publik</h3>
            @php
                $publicDocuments = \App\Models\Document::query()->public()->whereNotNull('published_at')->latest('published_at')->limit(6)->get();
            @endphp
            @forelse ($publicDocuments as $document)
                <a href="{{ route('documents.download', $document) }}" class="mt-4 flex items-center gap-4 rounded-xl border border-clay-200 dark:border-slate-700 bg-white dark:bg-slate-900 p-4 transition-shadow hover:shadow-md">
                    <span class="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-red-50 text-red-600">
                        <i data-lucide="file-text" class="h-5 w-5"></i>
                    </span>
                    <span class="flex-1">
                        <span class="block font-semibold">{{ $document->title }}</span>
                        <span class="block text-xs text-ink-500 dark:text-slate-400">{{ $document->type }} · {{ indonesian_date($document->published_at) }}</span>
                    </span>
                    <i data-lucide="download" class="h-4 w-4 text-ink-500 dark:text-slate-400"></i>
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

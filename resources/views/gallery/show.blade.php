@extends('layouts.app')

@section('title', $album->title)
@section('meta_description', $album->description)

@section('content')
    <nav class="mx-auto max-w-7xl px-4 pt-6 text-sm sm:px-6 lg:px-8" aria-label="Breadcrumb">
        <ol class="flex flex-wrap items-center gap-2 text-ink-500 dark:text-slate-400">
            <li><a href="{{ route('home') }}" class="hover:underline">Beranda</a></li>
            <li aria-hidden="true">/</li>
            <li><a href="{{ route('gallery.index') }}" class="hover:underline">Galeri</a></li>
            <li aria-hidden="true">/</li>
            <li class="font-semibold text-ink-700 dark:text-slate-200">{{ $album->title }}</li>
        </ol>
    </nav>

    <div class="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <header>
            <h1 class="text-3xl font-extrabold sm:text-4xl">{{ $album->title }}</h1>
            <div class="prose-content mt-3 max-w-3xl text-ink-500 dark:text-slate-400">{!! $album->description !!}</div>
        </header>

        @if ($album->photos->isEmpty())
            <div class="todo-placeholder mt-8">Album ini belum memiliki foto.</div>
        @else
            <div class="mt-8 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4" x-data="{ lightbox: null, caption: '' }">
                @foreach ($album->photos as $photo)
                    <figure>
                        <button type="button" class="block w-full overflow-hidden rounded-2xl focus-visible:outline-forest-700" @click="lightbox = '{{ FileUpload::url($photo->image) }}'; caption = @js($photo->caption)">
                            <img src="{{ FileUpload::url($photo->image) }}" alt="{{ $photo->caption ?? $album->title }}" loading="lazy" class="h-48 w-full object-cover transition-transform hover:scale-[1.03]">
                        </button>
                        @if ($photo->caption)
                            <figcaption class="mt-2 text-xs text-ink-500 dark:text-slate-400">{{ $photo->caption }}</figcaption>
                        @endif
                    </figure>
                @endforeach

                {{-- Lightbox sederhana --}}
                <div x-show="lightbox" x-cloak class="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4" @click="lightbox = null" role="dialog" aria-modal="true" aria-label="Pratinjau foto">
                    <button type="button" class="absolute right-4 top-4 rounded-full bg-white/10 p-2 text-white hover:bg-white/20" @click="lightbox = null" aria-label="Tutup">
                        <i data-lucide="x" class="h-6 w-6"></i>
                    </button>
                    <img :src="lightbox" :alt="caption" class="max-h-[85vh] max-w-full rounded-xl object-contain">
                    <p x-show="caption" x-text="caption" class="absolute bottom-6 text-sm text-white/90"></p>
                </div>
            </div>
        @endif
    </div>

    <style>[x-cloak]{display:none!important}</style>
@endsection

@extends('layouts.app')

@section('title', 'Galeri')
@section('meta_description', 'Galeri kegiatan BUMDes.')

@section('content')
    <section class="bg-forest-900 py-14 text-white">
        <div class="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <h1 class="text-3xl font-extrabold sm:text-4xl">Galeri</h1>
            <p class="mt-3 max-w-2xl text-forest-100">Dokumentasi foto kegiatan dan unit usaha BUMDes.</p>
        </div>
    </section>

    <div class="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        @if ($albums->isEmpty())
            <div class="todo-placeholder">Belum ada album — <strong>TODO: KONFIRMASI BUMDes</strong>. Unggah foto kegiatan via panel admin.</div>
        @else
            <div class="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                @foreach ($albums as $album)
                    <a href="{{ route('gallery.show', $album) }}" class="card group overflow-hidden transition-shadow hover:shadow-md">
                        @if ($album->cover_image)
                            <img src="{{ FileUpload::url($album->cover_image) }}" alt="Album {{ $album->title }}" class="h-48 w-full object-cover transition-transform group-hover:scale-[1.02]">
                        @elseif ($album->photos->first())
                            <img src="{{ FileUpload::url($album->photos->first()->image) }}" alt="Album {{ $album->title }}" class="h-48 w-full object-cover transition-transform group-hover:scale-[1.02]">
                        @else
                            <div class="flex h-48 items-center justify-center bg-clay-100 dark:bg-slate-800 text-clay-300">
                                <i data-lucide="images" class="h-10 w-10"></i>
                            </div>
                        @endif
                        <div class="p-5">
                            <h2 class="font-bold group-hover:text-forest-700">{{ $album->title }}</h2>
                            <div class="prose-content mt-1 text-sm text-ink-500 dark:text-slate-400 line-clamp-2">{!! $album->description !!}</div>
                            <p class="mt-3 text-xs font-semibold text-ocean-700">{{ $album->photos->count() }} foto</p>
                        </div>
                    </a>
                @endforeach
            </div>
            <div class="mt-8">{{ $albums->links() }}</div>
        @endif
    </div>
@endsection

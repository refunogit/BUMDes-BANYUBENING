@extends('layouts.app')

@section('title', 'Informasi')
@section('meta_description', 'Berita, kegiatan, dan pengumuman ' . setting('site_name', 'BUMDes'))

@php
    $tabs = [
        null => 'Semua',
        \App\Enums\PostCategory::Activity->value => 'Kegiatan',
        \App\Enums\PostCategory::News->value => 'Berita',
        \App\Enums\PostCategory::Announcement->value => 'Pengumuman',
    ];
@endphp

@section('content')
    <section class="bg-forest-900 py-14 text-white">
        <div class="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <h1 class="text-3xl font-extrabold sm:text-4xl">Informasi</h1>
            <p class="mt-3 max-w-2xl text-forest-100">Berita, kegiatan, dan pengumuman resmi BUMDes.</p>
        </div>
    </section>

    <div class="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <form method="GET" action="{{ route('posts.index') }}" class="card flex flex-col gap-3 p-4 sm:flex-row sm:items-end">
            <input type="hidden" name="kategori" value="{{ $selectedCategory }}">
            <div class="flex-1">
                <label for="q" class="label">Cari informasi</label>
                <input id="q" name="q" type="search" value="{{ $search }}" placeholder="Kata kunci..." class="input">
            </div>
            <button type="submit" class="btn-primary"><i data-lucide="search" class="h-4 w-4"></i> Cari</button>
        </form>

        <div class="mt-6 flex flex-wrap gap-2" role="tablist">
            @foreach ($tabs as $value => $label)
                <a href="{{ route('posts.index', array_filter(['kategori' => $value, 'q' => $search])) }}"
                   @if (($selectedCategory ?? null) === $value) aria-current="page" @endif
                   class="btn btn-sm {{ ($selectedCategory ?? null) === $value ? 'bg-forest-700 text-white' : 'bg-white border border-clay-200 text-ink-700 hover:bg-forest-50' }}">
                    {{ $label }}
                </a>
            @endforeach
        </div>

        @if ($posts->isEmpty())
            <div class="todo-placeholder mt-8">Belum ada informasi yang diterbitkan pada kategori ini.</div>
        @else
            <div class="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                @foreach ($posts as $post)
                    <article class="card group flex flex-col overflow-hidden transition-shadow hover:shadow-md">
                        @if ($post->featured_image)
                            <img src="{{ FileUpload::url($post->featured_image) }}" alt="{{ $post->title }}" class="h-44 w-full object-cover transition-transform group-hover:scale-[1.02]">
                        @else
                            <div class="flex h-44 items-center justify-center bg-forest-50 text-forest-300">
                                <i data-lucide="newspaper" class="h-10 w-10"></i>
                            </div>
                        @endif
                        <div class="flex flex-1 flex-col p-5">
                            <span class="{{ $post->category === \App\Enums\PostCategory::Announcement->value ? 'badge-warning' : ($post->category === \App\Enums\PostCategory::News->value ? 'badge-info' : 'badge-success') }}">
                                {{ $post->category->label() }}
                            </span>
                            <h2 class="mt-3 font-bold leading-snug group-hover:text-forest-700">
                                <a href="{{ route('posts.show', $post) }}" class="hover:underline underline-offset-2">{{ $post->title }}</a>
                            </h2>
                            <p class="mt-2 text-sm text-ink-500 line-clamp-3">{{ $post->excerpt }}</p>
                            <p class="mt-auto pt-4 text-xs text-ink-500">{{ indonesian_date($post->published_at) }}</p>
                        </div>
                    </article>
                @endforeach
            </div>
            <div class="mt-8">{{ $posts->links() }}</div>
        @endif
    </div>
@endsection

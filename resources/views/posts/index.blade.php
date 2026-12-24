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
                   class="btn btn-sm {{ ($selectedCategory ?? null) === $value ? 'bg-forest-700 text-white' : 'bg-white dark:bg-slate-900 border border-clay-200 dark:border-slate-700 text-ink-700 dark:text-slate-200 hover:bg-forest-50' }}">
                    {{ $label }}
                </a>
            @endforeach
        </div>

        @if ($posts->isEmpty())
            <div class="todo-placeholder mt-8">Belum ada informasi yang diterbitkan pada kategori ini.</div>
        @else
            <div class="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                @foreach ($posts as $post)
                    @include('posts._card', ['post' => $post])
                @endforeach
            </div>
            <div class="mt-8">{{ $posts->links() }}</div>
        @endif
    </div>
@endsection

@extends('layouts.app')

@section('title', $post->title)
@section('meta_description', mb_substr((string) $post->excerpt, 0, 150))

@section('content')
    <nav class="mx-auto max-w-7xl px-4 pt-6 text-sm sm:px-6 lg:px-8" aria-label="Breadcrumb">
        <ol class="flex flex-wrap items-center gap-2 text-ink-500 dark:text-slate-400">
            <li><a href="{{ route('home') }}" class="hover:underline">Beranda</a></li>
            <li aria-hidden="true">/</li>
            <li><a href="{{ route('posts.index') }}" class="hover:underline">Informasi</a></li>
            <li aria-hidden="true">/</li>
            <li class="max-w-64 truncate font-semibold text-ink-700 dark:text-slate-200">{{ $post->title }}</li>
        </ol>
    </nav>

    <article class="mx-auto max-w-4xl px-4 py-8 sm:px-6 lg:px-8">
        <header>
            <span class="{{ $post->category === \App\Enums\PostCategory::Announcement->value ? 'badge-warning' : ($post->category === \App\Enums\PostCategory::News->value ? 'badge-info' : 'badge-success') }}">
                {{ $post->category->label() }}
            </span>
            <h1 class="mt-4 text-3xl font-extrabold leading-tight sm:text-4xl">{{ $post->title }}</h1>
            <p class="mt-3 text-sm text-ink-500 dark:text-slate-400">
                Diterbitkan {{ indonesian_date($post->published_at) }} @if($post->author) oleh {{ $post->author->name }} @endif
                · {{ reading_minutes($post->body) }} menit baca
                @if ($post->views_count) · dibaca {{ number_format($post->views_count, 0, ',', '.') }} kali @endif
            </p>
        </header>

        @if ($post->featured_image)
            <img src="{{ FileUpload::url($post->featured_image) }}" alt="{{ $post->title }}" class="mt-8 w-full rounded-3xl object-cover">
        @endif

        <div class="prose-content mt-8">
            {!! $post->body !!}
        </div>

        @if ($related->isNotEmpty())
            <section class="mt-14 border-t border-clay-200 dark:border-slate-700 pt-8" aria-labelledby="judul-terkait">
                <h2 id="judul-terkait" class="text-xl font-bold">Informasi Terkait</h2>
                <ul class="mt-4 space-y-3">
                    @foreach ($related as $item)
                        <li>
                            <a href="{{ route('posts.show', $item) }}" class="flex items-center justify-between gap-4 rounded-xl border border-clay-200 dark:border-slate-700 bg-white dark:bg-slate-900 p-4 transition-shadow hover:shadow-md">
                                <span class="font-semibold">{{ $item->title }}</span>
                                <span class="shrink-0 text-xs text-ink-500 dark:text-slate-400">{{ indonesian_date($item->published_at) }}</span>
                            </a>
                        </li>
                    @endforeach
                </ul>
            </section>
        @endif
    </article>
@endsection

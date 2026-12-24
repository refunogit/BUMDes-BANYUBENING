@php($badge = match ($post->category->value) {
    'berita' => 'badge-info',
    'pengumuman' => 'badge-warning',
    default => 'badge-success',
})

<article class="card group flex flex-col overflow-hidden transition-all duration-300 hover:-translate-y-1 hover:shadow-lg">
    @if ($post->featured_image)
        <img src="{{ FileUpload::url($post->featured_image) }}" alt="{{ $post->title }}" loading="lazy" class="h-44 w-full object-cover duration-500 group-hover:scale-105 transition-transform">
    @else
        <div class="flex h-44 items-center justify-center overflow-hidden bg-forest-50 text-forest-300">
            <i data-lucide="newspaper" class="h-10 w-10 duration-500 group-hover:scale-105 transition-transform"></i>
        </div>
    @endif
    <div class="flex flex-1 flex-col p-5">
        <span class="{{ $badge }}">{{ $post->category->label() }}</span>
        <h2 class="mt-3 font-heading font-bold leading-snug group-hover:text-forest-700">
            <a href="{{ route('posts.show', $post) }}" class="hover:underline underline-offset-2">{{ $post->title }}</a>
        </h2>
        <p class="mt-2 text-sm text-ink-500 dark:text-slate-400 line-clamp-3">{{ $post->excerpt }}</p>
        <p class="mt-auto pt-4 text-xs text-ink-500 dark:text-slate-400">
            {{ indonesian_date($post->published_at) }} · {{ reading_minutes($post->body) }} menit baca
            @if ($post->views_count) · dibaca {{ number_format($post->views_count, 0, ',', '.') }} kali @endif
        </p>
    </div>
</article>

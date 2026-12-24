@extends('layouts.admin')

@section('title', 'Berita & Informasi')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
            <h1 class="text-2xl font-extrabold">Berita & Informasi</h1>
            <p class="mt-1 text-sm text-ink-500">Kelola kegiatan, berita, dan pengumuman.</p>
        </div>
        <a href="{{ route('admin.posts.create') }}" class="btn-primary"><i data-lucide="plus" class="h-4 w-4"></i> Tulis Baru</a>
    </div>

    <form method="GET" class="card mt-6 flex flex-col gap-3 p-4 sm:flex-row">
        <input name="q" value="{{ request('q') }}" type="search" placeholder="Cari judul..." class="input sm:max-w-xs">
        <select name="status" class="select sm:w-44">
            <option value="">Semua status</option>
            @foreach ($statuses as $status)
                <option value="{{ $status->value }}" @selected(request('status') === $status->value)>{{ $status->label() }}</option>
            @endforeach
        </select>
        <select name="category" class="select sm:w-44">
            <option value="">Semua kategori</option>
            @foreach ($categories as $category)
                <option value="{{ $category->value }}" @selected(request('category') === $category->value)>{{ $category->label() }}</option>
            @endforeach
        </select>
        <button type="submit" class="btn-outline shrink-0">Filter</button>
    </form>

    <div class="card mt-6 overflow-x-auto">
        <table class="w-full text-sm">
            <thead class="bg-clay-100 text-left text-xs uppercase tracking-wider text-ink-500">
                <tr>
                    <th class="px-4 py-3">Judul</th>
                    <th class="px-4 py-3">Kategori</th>
                    <th class="px-4 py-3">Status</th>
                    <th class="px-4 py-3">Terbit</th>
                    <th class="px-4 py-3">Penulis</th>
                    <th class="px-4 py-3 text-right">Aksi</th>
                </tr>
            </thead>
            <tbody class="divide-y divide-clay-200">
                @forelse ($posts as $post)
                    <tr class="hover:bg-clay-50">
                        <td class="max-w-md px-4 py-3">
                            <p class="truncate font-semibold">{{ $post->title }}</p>
                            <p class="truncate text-xs text-ink-500">/{{ $post->slug }}</p>
                        </td>
                        <td class="px-4 py-3">{{ $post->category->label() }}</td>
                        <td class="px-4 py-3">
                            <span class="{{ ['published' => 'badge-success', 'draft' => 'badge-neutral', 'archived' => 'badge-warning'][$post->status->value] }}">{{ $post->status->label() }}</span>
                        </td>
                        <td class="px-4 py-3 text-xs text-ink-500">{{ $post->published_at ? indonesian_date($post->published_at) : '—' }}</td>
                        <td class="px-4 py-3">{{ $post->author?->name ?? '—' }}</td>
                        <td class="px-4 py-3">
                            <div class="flex justify-end gap-2">
                                @if ($post->status->value === 'published')
                                    <a href="{{ route('posts.show', $post) }}" target="_blank" rel="noopener" class="btn-ghost btn-sm" title="Lihat publik"><i data-lucide="external-link" class="h-4 w-4"></i></a>
                                @elseif (auth()->user()?->isAdmin())
                                    <form method="POST" action="{{ route('admin.posts.publish', $post) }}">
                                        @csrf
                                        <button type="submit" class="btn-outline btn-sm" title="Publikasikan"><i data-lucide="send" class="h-4 w-4"></i> Publikasikan</button>
                                    </form>
                                @endif
                                <a href="{{ route('admin.posts.edit', $post) }}" class="btn-ghost btn-sm" title="Edit"><i data-lucide="pencil" class="h-4 w-4"></i></a>
                                <form method="POST" action="{{ route('admin.posts.destroy', $post) }}" onsubmit="return confirm('Hapus berita ini?')" >
                                    @csrf @method('DELETE')
                                    <button type="submit" class="btn-ghost btn-sm text-red-700" title="Hapus"><i data-lucide="trash-2" class="h-4 w-4"></i></button>
                                </form>
                            </div>
                        </td>
                    </tr>
                @empty
                    <tr><td colspan="6" class="px-4 py-8 text-center text-ink-500">Belum ada berita.</td></tr>
                @endforelse
            </tbody>
        </table>
    </div>
    <div class="mt-6">{{ $posts->links() }}</div>
@endsection

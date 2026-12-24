@extends('layouts.admin')

@section('title', 'Galeri')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
            <h1 class="text-2xl font-extrabold">Galeri</h1>
            <p class="mt-1 text-sm text-ink-500">Kelola album &amp; foto kegiatan.</p>
        </div>
        <a href="{{ route('admin.gallery.create') }}" class="btn-primary"><i data-lucide="plus" class="h-4 w-4"></i> Album Baru</a>
    </div>

    <div class="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        @forelse ($albums as $album)
            <article class="card overflow-hidden">
                @if ($album->cover_image)
                    <img src="{{ FileUpload::url($album->cover_image) }}" alt="" class="h-40 w-full object-cover">
                @else
                    <div class="flex h-40 items-center justify-center bg-clay-100 text-clay-300"><i data-lucide="images" class="h-10 w-10"></i></div>
                @endif
                <div class="p-5">
                    <h2 class="font-bold">{{ $album->title }}</h2>
                    <p class="mt-1 text-xs text-ink-500">{{ $album->photos_count }} foto · {{ $album->is_active ? 'Aktif' : 'Nonaktif' }}</p>
                    <div class="mt-4 flex flex-wrap gap-2">
                        <a href="{{ route('admin.gallery.edit-photos', $album) }}" class="btn-primary btn-sm"><i data-lucide="upload" class="h-3.5 w-3.5"></i> Foto</a>
                        <a href="{{ route('admin.gallery.edit', $album) }}" class="btn-outline btn-sm">Edit</a>
                        <a href="{{ route('gallery.show', $album) }}" target="_blank" rel="noopener" class="btn-ghost btn-sm">Lihat</a>
                        <form method="POST" action="{{ route('admin.gallery.destroy', $album) }}" onsubmit="return confirm('Hapus album beserta semua fotonya?')">
                            @csrf @method('DELETE')
                            <button type="submit" class="btn-ghost btn-sm text-red-700">Hapus</button>
                        </form>
                    </div>
                </div>
            </article>
        @empty
            <div class="col-span-full todo-placeholder">Belum ada album. Buat album pertama, lalu unggah foto ke dalamnya.</div>
        @endforelse
    </div>
    <div class="mt-6">{{ $albums->links() }}</div>
@endsection

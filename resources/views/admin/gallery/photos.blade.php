@extends('layouts.admin')

@section('title', 'Foto Album: '.$album->title)

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
            <h1 class="text-2xl font-extrabold">Foto Album</h1>
            <p class="mt-1 text-sm text-ink-500">{{ $album->title }} — {{ $album->photos->count() }} foto</p>
        </div>
        <div class="flex gap-2">
            <a href="{{ route('admin.gallery.edit', $album) }}" class="btn-outline btn-sm"><i data-lucide="pencil" class="h-3.5 w-3.5"></i> Edit Album</a>
            <a href="{{ route('admin.gallery.index') }}" class="btn-ghost btn-sm"><i data-lucide="arrow-left" class="h-3.5 w-3.5"></i> Kembali</a>
        </div>
    </div>

    <div class="mt-6 grid gap-6 lg:grid-cols-3">
        {{-- Unggah --}}
        <div class="card p-6">
            <h2 class="font-bold">Unggah Foto</h2>
            <form method="POST" action="{{ route('admin.gallery.photos.store', $album) }}" enctype="multipart/form-data" class="mt-4 space-y-4">
                @csrf
                <input type="file" name="images[]" multiple required accept=".jpg,.jpeg,.png,.webp"
                       class="w-full text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-forest-100 file:px-3 file:py-2 file:text-sm file:font-semibold file:text-forest-800">
                <p class="text-xs text-ink-500">Bisa pilih beberapa foto sekaligus (maks 20 per unggahan, 2 MB/foto).</p>
                <button type="submit" class="btn-primary w-full"><i data-lucide="upload" class="h-4 w-4"></i> Unggah</button>
            </form>
        </div>

        {{-- Daftar foto --}}
        <div class="lg:col-span-2">
            @if ($album->photos->isEmpty())
                <div class="card p-8 text-center text-sm text-ink-500">Belum ada foto di album ini.</div>
            @else
                <div class="grid gap-4 sm:grid-cols-2">
                    @foreach ($album->photos as $photo)
                        <div class="card overflow-hidden" x-data="{ editing: false }">
                            <img src="{{ FileUpload::url($photo->image) }}" alt="{{ $photo->caption ?? '' }}" class="h-40 w-full object-cover">
                            <div class="p-4">
                                <form method="POST" action="{{ route('admin.gallery.photos.update', $photo) }}" class="space-y-3">
                                    @csrf @method('PUT')
                                    <div>
                                        <label for="caption-{{ $photo->id }}" class="label">Keterangan</label>
                                        <input id="caption-{{ $photo->id }}" name="caption" value="{{ old('caption', $photo->caption) }}" maxlength="150" class="input">
                                    </div>
                                    <div class="flex items-center gap-2">
                                        <div class="flex-1">
                                            <label for="order-{{ $photo->id }}" class="label">Urutan</label>
                                            <input id="order-{{ $photo->id }}" name="sort_order" type="number" min="0" max="999" value="{{ old('sort_order', $photo->sort_order) }}" class="input">
                                        </div>
                                        <button type="submit" class="btn-outline btn-sm mt-6"><i data-lucide="save" class="h-3.5 w-3.5"></i></button>
                                    </div>
                                </form>
                                <form method="POST" action="{{ route('admin.gallery.photos.destroy', $photo) }}" onsubmit="return confirm('Hapus foto ini?')" class="mt-3">
                                    @csrf @method('DELETE')
                                    <button type="submit" class="btn-ghost btn-sm w-full text-red-700"><i data-lucide="trash-2" class="h-3.5 w-3.5"></i> Hapus Foto</button>
                                </form>
                            </div>
                        </div>
                    @endforeach
                </div>
            @endif
        </div>
    </div>
@endsection

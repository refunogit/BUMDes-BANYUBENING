@extends('layouts.admin')

@section('title', $album->exists ? 'Edit Album' : 'Album Baru')

@section('content')
    <div class="flex flex-wrap items-center justify-between gap-4">
        <h1 class="text-2xl font-extrabold">{{ $album->exists ? 'Edit Album' : 'Album Baru' }}</h1>
        <a href="{{ route('admin.gallery.index') }}" class="btn-ghost"><i data-lucide="arrow-left" class="h-4 w-4"></i> Kembali</a>
    </div>

    <form method="POST" action="{{ $album->exists ? route('admin.gallery.update', $album) : route('admin.gallery.store') }}" enctype="multipart/form-data" class="mt-6 max-w-3xl">
        @csrf
        @if ($album->exists) @method('PUT') @endif

        <div class="card space-y-5 p-6">
            <div>
                <label for="title" class="label">Judul Album <span class="text-red-600">*</span></label>
                <input id="title" name="title" value="{{ old('title', $album->title) }}" required minlength="3" maxlength="120" class="input" aria-required="true">
            </div>
            <div>
                <label for="description" class="label">Deskripsi</label>
                <textarea id="description" name="description" rows="3" maxlength="1000" class="textarea min-h-16">{{ old('description', $album->description) }}</textarea>
            </div>
            <div>
                <label for="cover_image" class="label">Sampul Album</label>
                @if ($album->cover_image)
                    <img src="{{ FileUpload::url($album->cover_image) }}" alt="Sampul saat ini" class="mt-1 h-40 w-full rounded-xl object-cover">
                @endif
                <input id="cover_image" type="file" name="cover_image" accept=".jpg,.jpeg,.png,.webp" class="mt-2 w-full text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-forest-100 file:px-3 file:py-2 file:text-sm file:font-semibold file:text-forest-800">
            </div>
            <div class="grid grid-cols-2 gap-4">
                <div>
                    <label for="sort_order" class="label">Urutan</label>
                    <input id="sort_order" name="sort_order" type="number" min="0" max="999" value="{{ old('sort_order', $album->sort_order ?? 0) }}" class="input">
                </div>
                <label class="flex items-center gap-2 pt-7 text-sm font-semibold">
                    <input type="checkbox" name="is_active" value="1" @checked(old('is_active', $album->is_active ?? true)) class="h-4 w-4 rounded border-clay-300 text-forest-700">
                    Aktif (tampil publik)
                </label>
            </div>
        </div>

        <div class="mt-6 flex gap-3">
            <button type="submit" class="btn-primary"><i data-lucide="save" class="h-4 w-4"></i> Simpan</button>
            <a href="{{ route('admin.gallery.index') }}" class="btn-ghost">Batal</a>
        </div>
    </form>
@endsection
